"""Source-prepared candidate04 SDK build adapter; no action without approval.

Reuses the heap bridge, gate65 SDK/binary proof, maintained DSP Lab builder,
workspaces and existing SDK observer. Only candidate04's two complete headers
overlay the qualified b27+heap/shared58 role. Native or all-target correctness
builds are separate from signal, listening, loading and release qualification.
No packaging, pin/default change, device operation or historical-plan mutation.
"""
from pathlib import Path
import argparse
import contextlib
import difflib
import gzip
import importlib.util
import json
import os
import resource
import shlex
import shutil
import subprocess
import sys
import time

from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
INPUT_PLAN = HERE / 'candidate04-build/PROSPECTIVE_PLAN.json'
BASE = 'b27b59324434160e18bab48422ba5090aed27d95'
PIN = '58b0d3df78611089b80d910fad3a3295360c69d2'
TARGET_HEADERS = ('AdaptiveVoiceTracker.h', 'LowLatencyVoiceEngine.h')
QUALIFIED = REPO / 'evidence/blocked-pitch/worker41/loading-bridge-native03/result.json'
BASELINE_NATIVE = REPO / 'evidence/blocked-pitch/dropout42/baseline-native01/result.json'
ARM_TARGETS = {'arm32': ('arm-linux-gnueabihf.2.31', 'cortex_a17'),
               'arm64': ('aarch64-linux-gnu.2.31', 'cortex_a55')}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def identity(path):
    path = Path(path).absolute()
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def verify_inputs(expected_plan_sha):
    require(sha256(INPUT_PLAN) == expected_plan_sha, 'Exact reviewed candidate04 input plan required')
    plan = json.loads(INPUT_PLAN.read_text())
    for name, expected in plan['bound_files'].items():
        path = REPO / name
        require(sha256(path) == expected['sha256'] and path.stat().st_size == expected['bytes'],
                'Bound input changed; candidate revision needs a new reviewed input plan: ' + name)
    require(sha256(__file__) == plan['recipe']['sha256'] and Path(__file__).stat().st_size == plan['recipe']['bytes'],
            'Build adapter changed after source-plan review')
    require(set(plan['candidate_headers']) == set(TARGET_HEADERS), 'Exactly two candidate headers required')
    return plan


def candidate_overlay(sdk, baseline, plan, preserve):
    source = sdk / 'plugins/VoxShift/src'
    expected = json.loads(json.dumps(baseline.source_inventory))
    reconstructed = ''
    for name in TARGET_HEADERS:
        declared = plan['candidate_headers'][name]
        candidate = REPO / declared['path']
        require(sha256(candidate) == declared['sha256'] and candidate.stat().st_size == declared['bytes'],
                'Candidate04 header revision changed')
        before, after = (source / name).read_text(), candidate.read_text()
        relative = 'plugins/VoxShift/src/' + name
        reconstructed += ''.join(difflib.unified_diff(before.splitlines(keepends=True), after.splitlines(keepends=True),
            fromfile='a/' + relative, tofile='b/' + relative))
        shutil.copyfile(candidate, source / name)
        expected[name] = dict(sha256=declared['sha256'], bytes=declared['bytes'])
    patch = REPO / plan['complete_patch']['path']
    require(sha256(patch) == plan['complete_patch']['sha256'] and patch.read_text() == reconstructed,
            'Complete candidate04 patch differs from the exact two-header overlay')
    require(preserve.inventory(source) == expected and
            {name for name in expected if expected[name] != baseline.source_inventory[name]} == set(TARGET_HEADERS),
            'Candidate changes more than the declared two headers')
    return expected


def native_sanity(library, baseline_artifacts, output):
    """Reuse the existing SDK observer, not a new host or a sound-quality test."""
    import numpy as np
    from dsp_lab.hosts import render_float32
    for value in baseline_artifacts.values():
        require(identity(value['path']) == value, 'Qualified native SDK baseline/observer changed')
    controls = [dict(id='neutral', output=0., pitch=0., formant=0., drive=0., mix=100., bypass=0.),
        dict(id='deep-house55', output=-3., pitch=-12., formant=-3., drive=15., mix=55., bypass=0.),
        dict(id='wet100', output=-3., pitch=-12., formant=-3., drive=15., mix=100., bypass=0.),
        dict(id='own-bypass', output=-3., pitch=-12., formant=-3., drive=15., mix=55., bypass=1.)]
    result = dict(schema='voxshift-candidate04-native-sdk-sanity-v1', cases=[], rate=44100, block=128,
        frames=512, source='Exact zero stereo float32; reported queue/controls only, not measured audio latency or quality',
        complete_metadata_compared_separately=True, all13_dynamic_readbacks_compared_to_baseline=False,
        loading41_self_oracle_planned_separately=True)
    result['status'] = 'started'
    report_path = output / 'native-sanity.json'
    write_json(report_path, result)
    source = np.zeros((512, 2), dtype='<f4')
    for case in controls:
        row = dict(id=case['id'], controls=case, captures=[], status='started')
        result['cases'].append(row)
        write_json(report_path, result)
        scratch = None
        try:
            with audio_workspace() as scratch:
                for name, active_library in [('baseline', Path(baseline_artifacts['library']['path'])), ('candidate04', library)]:
                    meta_path = scratch / (name + '.json')
                    argv = [baseline_artifacts['probe']['path'], str(active_library), '44100', '128', str(meta_path),
                        str(case['pitch']), str(case['formant']), '0', str(case['drive']), '0', str(case['mix']),
                        str(case['bypass']), '0', str(case['output'])]
                    capture = dict(role=name, argv=argv, status='started')
                    row['captures'].append(capture)
                    write_json(report_path, result)
                    try:
                        pcm = render_float32(argv, source, timeout=60)
                        meta = json.loads(meta_path.read_text())
                        capture['metadata'] = {key: value for key, value in meta.items() if key not in ('callbacks', 'cpu_boundaries')}
                        write_json(report_path, result)
                        require(pcm.shape == source.shape and np.isfinite(pcm).all() and (pcm == 0.).all() and
                                meta['rate'] == 44100 and meta['block'] == 128 and meta['frames'] == len(source) and
                                meta['latency_samples'] == 0 and meta['timed'] is False and
                                meta['fp_environment']['all_observed_round_to_nearest'] and
                                meta['fp_environment']['observed_caller_fpcr_preserved'], 'Actual SDK controls/zero-queue sanity failed')
                        require(len(meta['normalized_controls']) == 8 and all(np.isfinite(meta['normalized_controls'])) and
                                all(0. <= value <= 1. for value in meta['normalized_controls']), 'Finite accepted8 controls required')
                        capture.update(status='complete', zero_pcm_exact=True)
                    except BaseException as error:
                        capture.update(status='failure_retained', error_type=type(error).__name__, error=repr(error))
                        if meta_path.exists() and 'metadata' not in capture:
                            capture['failed_metadata_text'] = meta_path.read_text()[:16384]
                        write_json(report_path, result)
                        raise
                require(np.asarray(row['captures'][0]['metadata']['normalized_controls'], dtype='<f4').tobytes() ==
                        np.asarray(row['captures'][1]['metadata']['normalized_controls'], dtype='<f4').tobytes(),
                        'Candidate accepted8 controls differ from the same-control actual SDK baseline')
            row.update(status='complete', accepted8_float_bits_equal=True)
        except BaseException as error:
            row.update(status='failure_retained', error=repr(error))
            result['status'] = 'failure_retained_no_retry'
            raise
        finally:
            row['owned_workspace_removed'] = scratch is None or not scratch.exists()
            write_json(report_path, result)
    result['status'] = 'four_same_control_sets_reported_zero_queue_and_accepted8_exact'
    write_json(report_path, result)
    return result


def individual_frames(target, actual, workspace, output, role, bridge,
                      zig_python, environment, project_source):
    """Record individual ARM compiler frames; no execution or call-stack bound.

    This diagnostic invocation derives from the actual production compile argv.
    Only link/output/dependency tokens are removed; arithmetic, target and CPU
    flags remain in their original order. Production libraries are not rebuilt.
    """
    require(target in ARM_TARGETS, 'Unknown individual-frame target')
    actual = list(actual)
    workspace, output = Path(workspace), Path(output)
    project_source = Path(project_source)
    triple, cpu = ARM_TARGETS[target]
    require(actual.count('-target') == 1 and
            actual[actual.index('-target') + 1] == triple and
            actual.count('-mcpu=' + cpu) == 1,
            'Actual production ARM target/CPU differs')
    require(str(project_source / 'VoxShift.cpp') in actual,
            'Actual production translation unit is required')

    directory = workspace / ('individual-frames-' + target)
    directory.mkdir(exist_ok=False)
    tiny = directory / 'capability.cpp'
    tiny_source = ('int stack_capability(int x){volatile int a[16]{};'
                   'a[x&15]=x;return a[x&15];}\n')
    tiny.write_text(tiny_source)
    capability_su = directory / 'capability.su'
    capability = [str(Path(zig_python).absolute()), '-B', '-m', 'ziglang',
        'c++', '-target', triple, '-mcpu=' + cpu, '-std=c++17', '-O2',
        '-fstack-usage', '-S', str(tiny), '-Xclang', '-stack-usage-file',
        '-Xclang', str(capability_su), '-o', str(directory / 'capability.s')]

    derived, removed, production_outputs = [], [], []
    index = 0
    while index < len(actual):
        token = actual[index]
        if token in ('-o', '-MF', '-MT', '-MQ'):
            require(index + 1 < len(actual), 'Incomplete production output option')
            pair = actual[index:index + 2]
            if token == '-o':
                production_outputs.append(Path(pair[1]))
            removed.extend(pair)
            index += 2
            continue
        if token in ('-shared', '-dynamiclib', '-MD', '-MMD') or token.startswith('-Wl,'):
            removed.append(token)
            index += 1
            continue
        derived.append(token)
        index += 1
    require(len(production_outputs) == 1 and production_outputs[0].is_file(),
            'One existing actual production library is required')
    production_library = production_outputs[0]
    library_before = dict(path=str(production_library),
        sha256=sha256(production_library), bytes=production_library.stat().st_size)
    source_before = sha256(project_source / 'VoxShift.cpp')
    explicit_su = directory / 'plugin.su'
    diagnostic_dep = output / (target + '-frames.d')
    derived += ['-S', '-fstack-usage', '-Xclang', '-stack-usage-file',
        '-Xclang', str(explicit_su), '-Wframe-larger-than=131072',
        '-MD', '-MF', str(diagnostic_dep), '-o', str(directory / 'plugin.s')]
    plan = dict(schema='voxshift-candidate04-individual-frames-plan-v1',
        target=target, triple=triple, cpu=cpu, role=bridge.role_record(role),
        original_production_argv=actual, derived_diagnostic_argv=derived,
        removed_link_output_dependency_tokens=removed,
        capability_source=tiny_source, capability_source_sha256=sha256(tiny),
        capability_argv=capability, explicit_stack_report=str(explicit_su),
        diagnostic_depfile=str(diagnostic_dep), production_library=library_before,
        warning_threshold_bytes=131072, arithmetic_flags_changed=False,
        output_policy='Exactly one new explicit .su report; assembly is optional under Zig',
        scope='Individual static compiler frames only; no call-chain maximum or runtime stack bound',
        production_library_rebuilt=False, target_execution=False, device_action=False)
    plan_path = output / (target + '-frames-plan.json')
    report_path = output / (target + '-frames.json')
    write_json(plan_path, plan)
    report = dict(schema='voxshift-candidate04-individual-frames-v1',
        status='plan_frozen_before_diagnostic_compile', target=target,
        plan_sha256=sha256(plan_path), target_execution=False,
        production_library_rebuilt=False, device_action=False,
        individual_frames_only=True, runtime_stack_bound=False)
    write_json(report_path, report)

    def snapshot():
        return {str(path): sha256(path)
            for pattern in ('*.s', '*.su') for path in workspace.rglob(pattern)}

    def retain_changed(before):
        emitted = sorted(path for pattern in ('*.s', '*.su')
            for path in workspace.rglob(pattern)
            if before.get(str(path)) != sha256(path))
        retained = []
        for number, path in enumerate(emitted):
            stem = target + '-frames-emitted-' + str(number)
            if path.suffix == '.su':
                destination = output / (stem + '.su')
                shutil.copyfile(path, destination)
            else:
                destination = output / (stem + '.s.gz')
                with path.open('rb') as source, gzip.open(destination, 'wb') as sink:
                    shutil.copyfileobj(source, sink)
            retained.append(dict(original=str(path), source_sha256=sha256(path),
                source_bytes=path.stat().st_size, retained=str(destination),
                retained_sha256=sha256(destination), retained_bytes=destination.stat().st_size))
        report['emitted_outputs'] = retained
        return emitted

    before_production = None
    try:
        capability_before = snapshot()
        ran = run_case(capability, env=environment,
                       capture_output=True, text=True, check=False, timeout=120)
        capability_reports = sorted(path for path in workspace.rglob('*.su')
            if capability_before.get(str(path)) != sha256(path))
        report['capability'] = dict(returncode=ran.returncode,
            stdout=ran.stdout, stderr=ran.stderr,
            actual_new_reports={str(path): dict(sha256=sha256(path),
                bytes=path.stat().st_size, text=path.read_text())
                for path in capability_reports})
        write_json(report_path, report)
        require(ran.returncode == 0 and len(capability_reports) == 1 and
                capability_reports[0] == capability_su and
                stack_helper.rows(capability_su.read_text()),
                'Explicit compiler stack-output capability did not emit one parsed report')

        before_production = snapshot()
        ran = run_case(derived, env=environment,
                       capture_output=True, text=True, check=False, timeout=240)
        report.update(returncode=ran.returncode, stdout=ran.stdout, stderr=ran.stderr)
        emitted = retain_changed(before_production)
        write_json(report_path, report)
        require(ran.returncode == 0, 'Individual-frame diagnostic compile failed')
        stack_reports = [path for path in emitted if path.suffix == '.su']
        assemblies = [path for path in emitted if path.suffix == '.s']
        require(len(stack_reports) == 1 and stack_reports[0] == explicit_su and
                len(assemblies) <= 1,
                'Expected one new explicit production .su and at most one assembly')
        frames = sorted(stack_helper.rows(explicit_su.read_text()),
                        key=lambda row: row['bytes'], reverse=True)
        require(frames, 'Production stack report contained no parsed frame rows')
        retained_su = output / (target + '-frames.su')
        shutil.copyfile(explicit_su, retained_su)
        proof = bridge.prove_dependencies(diagnostic_dep, role,
                                         project_source=project_source)
        require('VoxShift.cpp' in proof['actual_dependencies']['source'],
                'Diagnostic production translation-unit dependency proof missing')
        require(sha256(production_library) == library_before['sha256'] and
                production_library.stat().st_size == library_before['bytes'] and
                sha256(project_source / 'VoxShift.cpp') == source_before,
                'Production library or translation unit changed during diagnostics')
        require(sha256(plan_path) == report['plan_sha256'],
                'Frozen individual-frame diagnostic plan changed')
        report.update(status='individual_static_compiler_frames_retained',
            dependency_proof=proof, stack_report_sha256=sha256(retained_su),
            stack_report_path=str(retained_su), frame_count=len(frames),
            largest_individual_frames=frames[:30],
            prepare_frames=[row for row in frames if 'prepare' in row['symbol']],
            all_frames_static=all(row['kind'] == 'static' for row in frames),
            assembly_materialized=bool(assemblies),
            assembly_sha256=sha256(assemblies[0]) if assemblies else None)
        return report
    except BaseException as error:
        report.update(status='failure_retained', error=repr(error))
        if before_production is not None:
            retain_changed(before_production)
        raise
    finally:
        report['production_library_unchanged'] = (
            production_library.is_file() and
            sha256(production_library) == library_before['sha256'] and
            production_library.stat().st_size == library_before['bytes'])
        report['production_translation_unit_unchanged'] = (
            sha256(project_source / 'VoxShift.cpp') == source_before)
        write_json(report_path, report)



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--approved-inputs-sha256', required=True)
    parser.add_argument('--target', choices=('native', 'all'), default='native')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--candidate-python', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--zig-python', type=Path, required=True)
    args = parser.parse_args()
    inputs = verify_inputs(args.approved_inputs_sha256)
    require(args.execute, 'Source-only adapter: explicit root execution approval is required')
    require(inputs['execution'].get('blocked') is False,
            'Candidate04 is blocked by its quality-direction failure; no query/build/load is authorized by this source plan')
    require(sys.platform == 'darwin' and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
            'Use qualified native isolated -I -B tools')
    output = args.output.resolve()
    require(output == REPO / ('evidence/blocked-pitch/dropout42/candidate04-' + args.target + '-build01') and not output.exists(),
            'Use the exact fresh target-specific candidate04 evidence directory')
    active = Path('/private/tmp/voxshift-dropout42-candidate04-' + args.target + '-active01')
    require(not active.exists(), 'Active candidate dependency root must be fresh')
    bridge = load('candidate04_existing_heap_bridge', REPO / 'research/blocked-pitch/worker41/heap_bridge41.py')
    legacy = load('candidate04_existing_gate65_identity', HERE / 'gate65_build42.py')
    global stack_helper
    stack_helper = load('candidate04_existing_frame_rows', REPO / 'research/blocked-pitch/worker41/diagnose_loading41.py')
    preserve = bridge.historical()
    qualified = json.loads(QUALIFIED.read_text())
    require(qualified['status'] == 'all_original17_and20_two_edges_two_fp_complete_exact', 'Qualified heap baseline required')
    built = next(item for item in qualified['builds'] if item['role']['name'] == 'heap1' and item['contraction'] == 'default')
    require(len(built['role']['source_inventory']) == 16 and len(built['role']['flags']) == 32 and
            sum(map(len, built['role']['support_inventory'].values())) == 34 and len(built['role']['header_inventory']) == 64,
            'Qualified16-source/34-support/64-shared/32-definition closure changed')
    live_source = REPO / 'plugins/VoxShift/src'
    require(preserve.inventory(live_source) == built['role']['source_inventory'] and
            toolchain()['source_commit'] == bridge.FROZEN_PIN, 'Exact installed heap source and a788 tools required')
    prior_arm = json.loads((REPO / 'evidence/blocked-pitch/worker41/loading-arm02/plan.json').read_text())
    for supplied, expected in [(args.compiler, prior_arm['tools']['compiler']),
                               (args.zig_python, prior_arm['tools']['lexical_zig_python'])]:
        require(identity(supplied) == {key: expected[key] for key in ('path', 'sha256', 'bytes')},
                'Qualified lexical compiler/Zig interpreter identity changed')
    require(str(args.candidate_python.absolute()) == prior_arm['installed_candidate']['query_argv'][0],
            'Use the qualified candidate58 interpreter path')
    require(subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip() == BASE,
            'Frozen Git checkpoint changed')
    statement = ('import json;from dsp_lab.cpp import get_include;from dsp_lab.provenance import toolchain;'
                 'print(json.dumps(dict(toolchain=toolchain(),include=str(get_include().resolve()))))')
    query_argv = [str(args.candidate_python.absolute()), '-I', '-B', '-c', statement]
    query = run_case(query_argv, capture_output=True, text=True, timeout=30); query.check_returncode()
    candidate = json.loads(query.stdout)
    require(candidate['toolchain']['source_commit'] == PIN and not candidate['toolchain'].get('editable_install'),
            'Exact published noneditable58 headers required')
    include_source = Path(candidate['include']).resolve(strict=True)
    require(preserve.inventory(include_source) == built['role']['header_inventory'], 'Selected64 shared headers changed')
    zig_version = run_case([str(args.zig_python.absolute()), '-B', '-m', 'ziglang', 'version'],
        capture_output=True, text=True, timeout=30)
    zig_version.check_returncode()
    require(zig_version.stdout.strip() == prior_arm['tools']['zig_version'] == '0.13.0', 'Qualified Zig version changed')
    compiler_version = run_case([str(args.compiler.absolute()), '--version'], capture_output=True, text=True, timeout=30)
    compiler_version.check_returncode()
    baseline_record = json.loads(BASELINE_NATIVE.read_text())
    require(baseline_record['role']['source_inventory'] == built['role']['source_inventory'] and
            baseline_record['role']['flags'] == built['role']['flags'], 'Actual native baseline role differs')
    baseline_artifacts = baseline_record['artifacts']
    output.mkdir(parents=True)
    report = dict(schema='voxshift-release85-candidate04-sdk-build-v1', status='preflight', started_unix=time.time(),
        input_plan=identity(INPUT_PLAN), recipe=identity(__file__), source_checkpoint=BASE, shared_pin=PIN,
        target=args.target, candidate_headers=inputs['candidate_headers'], complete_patch=inputs['complete_patch'],
        tools=toolchain(), candidate_install=candidate, candidate_query_argv=query_argv,
        compiler_version=compiler_version.stdout, zig_version=zig_version.stdout.strip(),
        qualified_heap_result=identity(QUALIFIED), builds={}, diagnostics={}, artifacts={},
        quality_qualified=False, release_qualified=False, device_action=False, timing_scored=False,
        loading41_executed=False, package_created=False, assets_or_installed_payload_changed=False)
    previous_environment = dict(os.environ); previous_core = resource.getrlimit(resource.RLIMIT_CORE)
    workspace = None
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, previous_core[1]))
        shutil.copyfile(__file__, output / Path(__file__).name)
        shutil.copyfile(INPUT_PLAN, output / 'source-input-plan.json')
        shutil.copyfile(REPO / inputs['complete_patch']['path'], output / 'candidate04-complete.patch')
        with audio_workspace() as workspace:
            report['owned_workspace'] = str(workspace)
            os.environ.update(PIP_NO_INDEX='1', PYTHONDONTWRITEBYTECODE='1',
                ZIG_GLOBAL_CACHE_DIR=str(workspace / 'zig-global'), ZIG_LOCAL_CACHE_DIR=str(workspace / 'zig-local'),
                PATH=str(args.compiler.absolute().parent) + os.pathsep + previous_environment.get('PATH', ''))
            preserve.BASE = BASE  # Existing private exporter instance; no historical helper-file mutation.
            sdk = preserve.export_source(workspace, False)
            shutil.copyfile(live_source / bridge.TARGET, sdk / 'plugins/VoxShift/src' / bridge.TARGET)
            include = workspace / 'include58'; shutil.copytree(include_source, include)
            baseline = bridge.bind_role('heap1', sdk, include, shared_pin=PIN, candidate_pin=PIN,
                candidate_headers=built['role']['header_inventory'])
            require(baseline.source_inventory == built['role']['source_inventory'] and
                    baseline.support_inventory == built['role']['support_inventory'] and
                    list(baseline.flags) == built['role']['flags'], 'Unchanged baseline closure proof failed')
            expected_source = candidate_overlay(sdk, baseline, inputs, preserve)
            role = bridge.Role('release85-candidate04', sdk, include, PIN, baseline.flags,
                expected_source, baseline.header_inventory, baseline.support_inventory)
            project = workspace / ('project-candidate04-' + args.target)
            shutil.copytree(sdk / 'plugins/VoxShift/src', project / 'src')
            shutil.copyfile(sdk / 'plugins/VoxShift/plugin.json', project / 'plugin.json')
            targets = ('native',) if args.target == 'native' else ('native', 'arm32', 'arm64')
            deps = {target: output / (target + '.d') for target in targets}
            installed_tools = get_include().resolve(strict=True)
            flags = [*role.flags, '-I' + str(include), '-isystem', str(installed_tools)]
            arguments = [str(project), '--target', args.target, '--toolchain', 'zig', '--native-toolchain', 'system',
                '--zig', str(args.zig_python.absolute()), '--no-presets', '--no-ui', '--no-validate', '--verbose']
            target_flags = {target: ['-MD', '-MF', str(deps[target])] for target in targets}
            layout = preserve.load(sdk / 'scripts/build.py', 'candidate04_frozen_sdk_layout')
            manifest = json.loads((project / 'plugin.json').read_text())
            folder = layout.output_folder_name(manifest)
            report.update(role=bridge.role_record(role), source_inventory=expected_source,
                sdk_support_inventory=baseline.support_inventory, header_inventory=baseline.header_inventory,
                sdk_manifest_sha256=sha256(sdk / 'plugins/VoxShift/plugin.json'), sdk_version_sha256=sha256(sdk / 'VERSION'),
                build_arguments=arguments, extra_flags=flags, target_flags=target_flags, sdk_output_folder=folder,
                compiler=identity(args.compiler), zig_python=identity(args.zig_python),
                planned_post_build_loading=inputs['loading41_planned_separately'],
                status='candidate04_complete_closure_frozen_before_sdk_compile')
            write_json(output / 'plan.json', report); write_json(output / 'result.json', report)
            require(sha256(INPUT_PLAN) == args.approved_inputs_sha256, 'Reviewed input plan changed before compilation')
            log_path = output / 'sdk-build.log'
            with log_path.open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                code = run_mpc_build(sdk, arguments, extra_flags=flags, target_flags=target_flags)
            report.update(build_returncode=code, sdk_build_log_sha256=sha256(log_path))
            write_json(output / 'result.json', report)
            require(code == 0, 'Actual SDK build failed')
            metadata = json.loads((project / 'build/params.json').read_text())
            require(metadata == built['metadata'] and len(metadata['params']) == 13 and metadata['numPrograms'] == 7,
                    'Complete actual SDK metadata/13params/7programs/UID/control definitions changed')
            write_json(output / 'parameters.json', metadata)
            report['native_metadata_exact_to_qualified_heap_sdk'] = True
            assembled = project / 'build' / folder
            libraries = {'native': project / 'build/native/voxshift.dylib'}
            if args.target == 'all':
                libraries.update(arm32=assembled / manifest['file32'], arm64=assembled / manifest['file64'])
            commands = [shlex.split(line.strip()[2:]) for line in log_path.read_text().splitlines() if line.strip().startswith('$ ')]
            for target, library in libraries.items():
                actual = [cmd for cmd in commands if str(deps[target]) in cmd]
                require(len(actual) == 1 and '-I' + str(include) in actual[0] and '-isystem' in actual[0] and
                        str(installed_tools) in actual[0], 'Actual compiler selected-header/depfile proof missing')
                proof = bridge.prove_dependencies(deps[target], role, project_source=project / 'src')
                require('VoxShift.cpp' in proof['actual_dependencies']['source'] and
                        'framework/mpc_plugin.h' in proof['actual_dependencies']['support'], 'Actual production TU/SDK support proof missing')
                report['builds'][target] = dict(library_sha256=sha256(library), library_bytes=library.stat().st_size,
                    actual_compiler_argv=actual[0], dependencies=proof, binary_identity=legacy.binary_identity(library, target))
                write_json(output / 'result.json', report)
                if target in ARM_TARGETS:
                    report['diagnostics'][target] = individual_frames(target, actual[0], workspace, output, role, bridge,
                        args.zig_python, dict(os.environ), project / 'src')
                    write_json(output / 'result.json', report)
            report['native_controls_zero_queue_sanity'] = native_sanity(libraries['native'], baseline_artifacts, output)
            require(preserve.inventory(sdk / 'plugins/VoxShift/src') == expected_source and
                    preserve.inventory(include) == baseline.header_inventory, 'Candidate source/header bytes mutated')
            active.mkdir(parents=True)
            for target, library in libraries.items():
                destination = active / ('voxshift-native.dylib' if target == 'native' else 'voxshift-' + target + '.so')
                shutil.copyfile(library, destination)
                require(sha256(destination) == report['builds'][target]['library_sha256'], 'Retained candidate artifact differs')
                report['artifacts'][target] = dict(**identity(destination), reason='Active candidate04 whole-consumer/quality/loading dependency; not a release')
            report['status'] = 'candidate04_sdk_libraries_built_bound_not_quality_qualified'
        report['owned_workspace_removed'] = not workspace.exists()
    except BaseException as error:
        report.update(status='failure_retained', error=repr(error))
        raise
    finally:
        report.update(ended_unix=time.time(), owned_workspace_removed=workspace is not None and not workspace.exists(),
            live_source_unchanged=preserve.inventory(live_source) == built['role']['source_inventory'],
            loading41_executed=False, generated_audio_retained=False, package_created=False, installed_assets_changed=False)
        if report['status'] != 'candidate04_sdk_libraries_built_bound_not_quality_qualified' and active.exists():
            require(set(item.name for item in active.iterdir()) <= {'voxshift-native.dylib', 'voxshift-arm32.so', 'voxshift-arm64.so'},
                    'Unexpected active dependency cleanup entry')
            for item in active.iterdir():
                require(item.is_file() and not item.is_symlink(), 'Unexpected active dependency file type')
                item.unlink()
            active.rmdir(); report['failed_partial_active_artifacts_removed'] = True
        write_json(output / 'result.json', report)
        os.environ.clear(); os.environ.update(previous_environment)
        resource.setrlimit(resource.RLIMIT_CORE, previous_core)


if __name__ == '__main__': main()
