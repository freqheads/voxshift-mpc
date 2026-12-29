"""Explicit Worker41 heap-setup native qualification; never installs a plugin.

Default operation freezes a reviewable plan without compiling. Execution also
requires --execute, a prior plan path/hash, and the explicit heap-staged research
selection. The three roles retain both complete original17/original20 cohorts.
No pacing, affinity, device or production-default operation is implemented.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os
import resource
import shutil
import subprocess
import sys
import time

import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import log_sweep, normal_noise, stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace

# A fixed explicit sibling binding also works under isolated ``-I -B`` Python;
# it cannot fall back to PYTHONPATH, the current directory or another checkout.
_BRIDGE_PATH = Path(__file__).with_name('heap_bridge41.py')
_BRIDGE_NAME = 'voxshift_worker41_heap_bridge'
_BRIDGE_SPEC = importlib.util.spec_from_file_location(_BRIDGE_NAME, _BRIDGE_PATH)
bridge = importlib.util.module_from_spec(_BRIDGE_SPEC)
sys.modules[_BRIDGE_NAME] = bridge  # dataclass resolves its declared module.
_BRIDGE_SPEC.loader.exec_module(bridge)


REPO = bridge.REPO
OWN = REPO / 'evidence/blocked-pitch/worker41'
ROLE_ORDER = ('frozen', 'default0', 'heap1')
EDGES = (('frozen', 'default0'), ('default0', 'heap1'))
CONTRACTIONS = ('default', 'off')
EXPECTED_FRAMES = 15743616
CANDIDATE_PIN = '58b0d3df78611089b80d910fad3a3295360c69d2'


def require(value, reason):
    bridge.require(value, reason)


def candidate_install(python, expected_pin):
    """Query only the selected installed package; no pip/network/build action."""
    statement = ('import json; from dsp_lab.cpp import get_include; '
                 'from dsp_lab.provenance import toolchain; '
                 'print(json.dumps(dict(toolchain=toolchain(), include=str(get_include().resolve()))))')
    command = [str(Path(python).absolute()), '-I', '-c', statement]
    ran = subprocess.run(command, capture_output=True, text=True, timeout=30)
    ran.check_returncode()
    result = json.loads(ran.stdout)
    require(result['toolchain']['source_commit'] == expected_pin and
            not result['toolchain'].get('editable_install'), 'Candidate must be the exact immutable installed pin')
    result['query_argv'] = command
    result['query_stderr'] = ran.stderr
    return result


def analysis_preflight():
    """Fail before C++ if the explicitly verified offline observer tools are absent."""
    import scipy
    from scipy.signal import stft
    from dsp_lab.metrics import band_energy_db
    require(sys.flags.isolated and sys.dont_write_bytecode,
            'Use isolated -I -B Python; no PYTHONPATH/user-site or bytecode fallback')
    require((np.__version__, scipy.__version__) == ('2.5.5', '1.18.1'),
            'Qualified NumPy2.5.5/SciPy1.18.1 analysis versions required')
    prefix = Path(sys.prefix).resolve(strict=True)
    require(prefix == Path('/private/tmp/voxshift-worker41-loading-tools-env'),
            'Use the new explicitly inventoried offline analysis snapshot')
    receipt_root = OWN / 'loading-environment01'
    receipts = {name: dict(path=str(receipt_root / name), sha256=sha256(receipt_root / name))
                for name in ('environment.json', 'resolution.json')}
    resolution = json.loads((receipt_root / 'resolution.json').read_text())
    require(resolution['status'] == 'verified' and resolution['sys_prefix'] == str(prefix) and
            resolution['stft_and_band_energy_smoke_pass'] and
            resolution['original_unchanged_observer_calibration']['pass'],
            'Offline observer environment qualification receipt failed')
    _, _, transformed = stft(np.zeros(256), fs=44100, nperseg=128, noverlap=64)
    bands = band_energy_db(np.zeros((256, 2)), 44100, [0., 1000., 15000.],
                           nperseg=128, noverlap=64, power_floor=1e-14)
    require(np.isfinite(transformed).all() and np.isfinite(bands).all(), 'Analysis smoke call failed')
    actual = {}
    for name, module in tuple(sys.modules.items()):
        if name == 'dsp_lab' or name.startswith(('dsp_lab.', 'numpy', 'scipy')):
            path = getattr(module, '__file__', None)
            if not path:
                continue
            path = Path(path).resolve(strict=True)
            require(path.is_relative_to(prefix), 'Actual observer package import escaped offline snapshot')
            actual[name] = dict(path=str(path), sha256=sha256(path))
    return dict(numpy_version=np.__version__, scipy_version=scipy.__version__,
        actual_package_modules=actual, actual_package_module_count=len(actual),
        receipts=receipts, stft_and_band_energy_smoke_pass=True,
        no_package_fallback=True, method='offline snapshot, NOT fresh Git installation')


def binding(args):
    """Freeze identities before any SDK compile or returned audio is observed."""
    require(not sys.flags.optimize, 'Python assertion optimization is not permitted')
    require(sys.platform == 'darwin', 'This first bridge plan is native macOS only')
    require(args.setup_selection == 'heap-staged', 'Explicit research setup selection required')
    require(len(args.candidate_pin) == 40 and all(c in '0123456789abcdef' for c in args.candidate_pin),
            'Candidate must be a full published immutable commit')
    require(args.candidate_pin == CANDIDATE_PIN, 'This loading-repair experiment is bound to the qualified58b0d3 setup pin')
    analysis = analysis_preflight()
    source = json.loads(bridge.PLAN.read_text())
    preserve = bridge.historical()
    tools = toolchain()
    require(tools['source_commit'] == bridge.FROZEN_PIN and not tools.get('editable_install'),
            'Run this wrapper in the separately bound a788 tools/NumPy environment')
    require(subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip() == bridge.BASE,
            'Frozen source checkpoint changed')
    installed = get_include().resolve(strict=True)
    old_headers = preserve.inventory(installed)
    require(old_headers == source['frozen_header_inventory'], 'Installed a788 complete header snapshot changed')
    candidate = candidate_install(args.candidate_python, args.candidate_pin)
    selected = Path(candidate['include']).resolve(strict=True)
    candidate_headers = preserve.inventory(selected)
    expected_changes = {'dsp_lab/runtime_resampling.hpp', 'dsp_lab/runtime_resampling_float.hpp',
                        'dsp_lab/runtime_cached_chebyshev_history.hpp', 'dsp_lab/runtime_cached_power9_history.hpp'}
    require(set(candidate_headers) == set(old_headers), 'Setup-only candidate complete header names changed')
    actual_changes = {name for name in old_headers if old_headers[name] != candidate_headers[name]}
    require(actual_changes == expected_changes, 'Candidate differs outside exactly the four setup headers')
    expected_source = json.loads(json.dumps(source['frozen_source_inventory']))
    expected_source[bridge.TARGET] = dict(sha256=source['independent_source_review']['target_after_sha256'],
        bytes=expected_source[bridge.TARGET]['bytes'] + bridge._patch_added_bytes())
    live_source = preserve.inventory(REPO / 'plugins/VoxShift/src')
    require(live_source == expected_source, 'Live production source differs from exact reviewed patch')
    for path, identity in source['fixture_identities'].items():
        require(sha256(REPO / path) == identity['sha256'], 'Bound historical fixture changed: ' + path)
    compiler = Path(args.compiler).absolute()
    return dict(schema='voxshift-worker41-heap-bridge-execution-binding-v1',
        source_checkpoint=bridge.BASE, wrapper_sha256=sha256(__file__),
        bridge_helper_sha256=sha256(bridge.__file__), source_plan_sha256=sha256(bridge.PLAN),
        setup_selection=args.setup_selection, default_setup_selection=0,
        analysis_preflight=analysis,
        tool_environment=dict(python=str(Path(sys.executable).absolute()), toolchain=tools,
                              role='offline tools/NumPy snapshot; no fresh Git-install claim for this environment'),
        frozen_pin=bridge.FROZEN_PIN, frozen_include=str(installed), frozen_header_inventory=old_headers,
        candidate_install=candidate, candidate_pin=args.candidate_pin, candidate_header_inventory=candidate_headers,
        changed_shared_headers=sorted(actual_changes),
        frozen_source_inventory=source['frozen_source_inventory'], patched_source_inventory=expected_source,
        fixture_identities=source['fixture_identities'], qualified_definitions31=source['qualified_definitions31'],
        compiler=dict(path=str(compiler), sha256=sha256(compiler),
            version=subprocess.check_output([str(compiler), '--version'], text=True)),
        zig_python=dict(path=str(Path(args.zig_python).absolute()), sha256=sha256(args.zig_python)),
        roles=list(ROLE_ORDER), comparison_edges=[list(edge) for edge in EDGES], contractions=list(CONTRACTIONS),
        active_component_library=(str(args.retain_heap_library.absolute()) if args.retain_heap_library else None),
        comparison=dict(original17=17, original20=20, frames17_per_role=9881216,
            frames20_per_role=5862400, frames_per_role_per_fp=EXPECTED_FRAMES,
            original20_warmup_callbacks_retained=242, pcm_bytes_exact=True, controls_exact=True,
            caller_fp_exact=True, offset_samples=0, fitting='none', no_case_exclusions=True,
            pacing=False, timing_scored=False),
        source_export='Existing preserve40 safe exporter, private loaded module bound only to immutable b27; working=False. Historical file unchanged.',
        probe_relocation='One absolute host include redirected to byte-identical isolated SDK host; retain original/relocated hashes and diff.',
        remaining_release_gates=['separate automation/compile guard/consumer allocation-failure qualification',
            'whole worker native02 functional capture', 'actual publication/deadline/project-load qualification',
            'MPC loading incident investigation, hardware validation and listening'],
        device_action=False, production_default_changed=False)


def _prepare_roles(workspace, frozen_binding):
    """Compose plugin-specific exports through the unchanged historical exporter."""
    preserve = bridge.historical()
    # This private module instance has no active main/session. Bind the same
    # exporter already used by component41 to an explicit immutable checkpoint;
    # never call its working-source branch or relax its historical main checks.
    preserve.BASE = bridge.BASE
    old = preserve.export_source(workspace, False)
    require(preserve.inventory(old / 'plugins/VoxShift/src') == frozen_binding['frozen_source_inventory'],
            'Exact Git export source differs')
    new = workspace / 'sdk-patched'
    shutil.copytree(old, new)
    shutil.copyfile(REPO / 'plugins/VoxShift/src' / bridge.TARGET,
                    new / 'plugins/VoxShift/src' / bridge.TARGET)
    require(preserve.inventory(new / 'plugins/VoxShift/src') == frozen_binding['patched_source_inventory'],
            'Isolated reviewed source copy differs')
    includes = {}
    for label, source, expected in [
        ('frozen', frozen_binding['frozen_include'], frozen_binding['frozen_header_inventory']),
        ('candidate', frozen_binding['candidate_install']['include'], frozen_binding['candidate_header_inventory']),
    ]:
        includes[label] = workspace / ('include-' + label)
        shutil.copytree(source, includes[label])
        require(preserve.inventory(includes[label]) == expected, 'Complete copied shared include differs')
    roles = {}
    for name in ROLE_ORDER:
        pin = bridge.FROZEN_PIN if name == 'frozen' else frozen_binding['candidate_pin']
        roles[name] = bridge.bind_role(name, old if name == 'frozen' else new,
            includes['frozen' if name == 'frozen' else 'candidate'], shared_pin=pin,
            candidate_pin=frozen_binding['candidate_pin'], candidate_headers=frozen_binding['candidate_header_inventory'])
    return roles


def _fixtures(workspace):
    preserve = bridge.historical()
    factory = preserve.load(preserve.FIXTURE, 'heap41_original_lifecycle_fixture')
    quality_module = preserve.load(preserve.QUALITY20, 'heap41_original_quality')
    expected20 = json.loads(preserve.CASES20.read_text())
    require(quality_module.source_binding() == expected20['quality_source_binding'], 'Original quality source changed')
    generators = quality_module.functions(preserve.GENERATORS20, ('source', 'cases'),
        dict(np=np, RATE=44100, FRAMES=293120, time_axis=time_axis, tone=tone,
             stereo=stereo, normal_noise=normal_noise, log_sweep=log_sweep))
    cases17 = json.loads(preserve.CASES17.read_text())['cases']
    cases20 = generators['cases']()
    require(len(cases17) == 17 and sum(case['frames'] for case in cases17) == 9881216, 'Original17 closure changed')
    require(len(cases20) == 20, 'Original20 count changed')
    for case, expected in zip(cases20, expected20['cases']):
        require(case == {key: value for key, value in expected.items() if key != 'generated_synthetic_sha256'},
                'Original20 static-control recipe changed')
    return preserve, factory, quality_module, generators, cases17, cases20, expected20


def compile_guard_cases():
    """Consumer-owned selection matrix; generating it performs no compilation."""
    cases = [dict(id='heap-nonbinary-' + str(value), changes={'VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP': value},
                  error='VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP_requires_0_or_1') for value in (-1, 2)]
    first_trial = 'Heap_staged_setup_first_trial_requires_common_rolling_profile3_backend6_nohybrid'
    for value in (0, 1, 2, 4):
        cases.append(dict(id='heap-profile-' + str(value), changes={'VOXSHIFT_RUNTIME_PROFILE': value}, error=first_trial))
    for value in range(6):
        cases.append(dict(id='heap-backend-' + str(value), changes={'VOXSHIFT_RESEARCH_PITCH_BACKEND': value}, error=first_trial))
    cases.append(dict(id='heap-hybrid1', changes={'VOXSHIFT_HYBRID_ANALYSIS_WORKER': 1}, error=first_trial))
    for name in ('VOXSHIFT_STUDIO_RENDERER', 'VOXSHIFT_GUIDED_STEREO_RENDERER'):
        for value in (None, 1):
            cases.append(dict(id=name.lower() + ('-missing' if value is None else '-nonzero'),
                              changes={name: value}, error=first_trial))
    cases.extend([
        dict(id='existing-prepared-deltas-backend6', changes={'VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS': 1},
             error='Research_pitch_backend_requires_other_research_paths_0_until_separately_qualified'),
        dict(id='existing-power1-backend6', changes={'VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION': 1},
             error='Research_pitch_backend_requires_ordinary_cache0_or_Estrin_power2'),
    ])
    return cases


def _changed_flags(flags, changes):
    keys = {'-D' + name + '=' for name in changes}
    result = [flag for flag in flags if not any(flag.startswith(key) for key in keys)]
    result.extend('-D' + name + '=' + str(value) for name, value in changes.items() if value is not None)
    return result


def run_compile_guards(args, roles, workspace, output, record):
    """Syntax-only selector qualification, before actual SDK builds/captures."""
    source = workspace / 'heap-selection-syntax.cpp'
    source.write_text('#include "' + str(roles['heap1'].sdk / 'plugins/VoxShift/src/LowLatencyVoiceEngine.h') + '"\nint main(){return 0;}\n')
    source_hash = sha256(source)
    positive = []
    for headers in ('frozen', 'heap1'):
        for value in (None, 0):
            positive.append(dict(id='default-' + ('omitted' if value is None else 'explicit0') + '-' + headers,
                include_role=headers, changes={'VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP': value}, error=None))
    positive.extend([
        dict(id='heap1-power2', include_role='heap1', changes={}, error=None),
        dict(id='heap1-power0', include_role='heap1', changes={'VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION': 0}, error=None),
    ])
    for case in [*positive, *[dict(case, include_role='heap1') for case in compile_guard_cases()]]:
        headers = roles[case['include_role']]
        # Source is always the reviewed patched consumer, even when testing
        # omitted/default0 without the new APIs in the old header snapshot.
        selected = bridge.Role('guard-' + case['id'], roles['heap1'].sdk, headers.include,
            headers.shared_pin, roles['heap1'].flags, roles['heap1'].source_inventory,
            headers.header_inventory, roles['heap1'].support_inventory)
        flags = _changed_flags(roles['heap1'].flags, case['changes'])
        dep = output / ('guard-' + case['id'] + '.d')
        command = [str(Path(args.compiler).absolute()), '-std=c++17', '-O2', '-fno-fast-math',
            '-fsyntax-only', '-ferror-limit=0', '-I' + str(selected.sdk / 'framework'),
            '-I' + str(selected.include), *flags,
            '-MD', '-MF', str(dep), str(source)]
        ran = subprocess.run(command, capture_output=True, text=True, timeout=120)
        result = dict(case=case, argv=command, returncode=ran.returncode,
                      stdout=ran.stdout, stderr=ran.stderr, syntax_only=True)
        record.setdefault('compile_guards', []).append(result)
        write_json(output / 'result.json', record)
        if case['error'] is None:
            require(ran.returncode == 0, 'Positive selector control failed: ' + case['id'])
            result['dependencies'] = bridge.prove_dependencies(dep, selected, extra_sources={source: source_hash})
        else:
            require(ran.returncode != 0 and case['error'] in ran.stderr,
                    'Expected specific selector rejection absent: ' + case['id'])
            result['expected_error_seen'] = True
        write_json(output / 'result.json', record)


def run_original_cohorts(args, output, record):
    """Three actual SDK roles, both original cohorts, both exact bridge edges."""
    with audio_workspace() as workspace:
        record['owned_workspace'] = str(workspace)
        previous = dict(os.environ)
        os.environ.update(PIP_NO_INDEX='1', PYTHONDONTWRITEBYTECODE='1',
            ZIG_GLOBAL_CACHE_DIR=str(workspace / 'zig-global'), ZIG_LOCAL_CACHE_DIR=str(workspace / 'zig-local'),
            PATH=str(Path(args.compiler).absolute().parent) + os.pathsep + previous.get('PATH', ''))
        try:
            roles = _prepare_roles(workspace, record['binding'])
            record['role_records'] = {name: bridge.role_record(role) for name, role in roles.items()}
            run_compile_guards(args, roles, workspace, output, record)
            preserve, factory, q, generators, cases17, cases20, expected20 = _fixtures(workspace)
            qualified_heap_library = None
            for contraction in CONTRACTIONS:
                builds, probes = {}, {}
                metadata = None
                for name, role in roles.items():
                    library, build = bridge.build_sdk_role(role, workspace, output,
                        zig_python=args.zig_python, contraction=contraction)
                    if metadata is None:
                        metadata = build['metadata']
                    else:
                        require(build['metadata'] == metadata, '13-parameter/7-program SDK metadata differs')
                    builds[name] = library
                    if name == 'heap1' and contraction == 'default':
                        qualified_heap_library = (library, build)
                    record['builds'].append(build)
                    probes[name] = {}
                    for label in ('lifecycle', 'original20'):
                        copied, relocation = bridge.relocate_probe(label, role.sdk,
                            workspace / 'probes' / name / contraction / (label + '.cpp'))
                        binary, compiled = bridge.compile_observer(role, label, copied, output,
                            compiler=args.compiler, contraction=contraction)
                        probes[name][label] = binary
                        record['probe_builds'].append(dict(role=name, contraction=contraction,
                            label=label, relocation=relocation, compile=compiled))
                    write_json(output / 'result.json', record)
                observers = {}
                for reference, candidate in EDGES:
                    label = reference + '-to-' + candidate + '-' + contraction
                    quality = q.Quality(workspace / ('quality-' + label), 44100, expected20['quality_source_binding'])
                    require(quality.calibration['pass'], 'Original unchanged observer calibration failed')
                    observers[(reference, candidate)] = quality
                    record['calibrations'].append(dict(edge=[reference, candidate], contraction=contraction,
                        calibration=preserve.compressed_json(output / (label + '-calibration.json.gz'), quality.calibration),
                        spectral=preserve.compressed_json(output / (label + '-spectral-calibration.json.gz'),
                            json.loads((workspace / ('quality-' + label) / 'spectral-calibration/calibration.json').read_text()))))
                for cohort, cases in ((17, cases17), (20, cases20)):
                    for index, case in enumerate(cases):
                        with audio_workspace() as scratch:
                            audio = ((normal_noise(case['standard_deviation'], (case['frames'], 2),
                                seed=case['seed']).astype('<f4') if case.get('source_kind') == 'shared-normal-noise'
                                else factory.source(case)) if cohort == 17 else generators['source'](case))
                            expected_hash = case['generated_input_sha256'] if cohort == 17 else expected20['cases'][index]['generated_synthetic_sha256']
                            captures = {}
                            row = dict(cohort=cohort, case=case['id'], contraction=contraction,
                                frames=len(audio), input_sha256=preserve.digest(audio), captures=[], edges=[])
                            record['cases'].append(row)
                            for name, role in roles.items():
                                pcm, stable, capture = bridge.capture_case(role, builds[name],
                                    probes[name]['lifecycle' if cohort == 17 else 'original20'], cohort,
                                    case, audio, scratch, output, contraction=contraction,
                                    expected_input_sha256=expected_hash)
                                captures[name] = (pcm, stable)
                                row['captures'].append(capture)
                                write_json(output / 'result.json', record)
                            for reference, candidate in EDGES:
                                result = bridge.exact_edge(*[captures[reference][0], captures[candidate][0],
                                    captures[reference][1], captures[candidate][1]])
                                result.update(reference=reference, candidate=candidate)
                                row['edges'].append(result)
                                write_json(output / 'result.json', record)
                                require(result['complete_pcm_bytes_exact'] and result['controls_and_fp_exact'],
                                        'Complete source-aligned bridge failed: ' + str((cohort, case['id'], reference, candidate)))
                                if cohort == 20:
                                    quality = observers[(reference, candidate)]
                                    for quality_role, name in [('reference', reference), ('candidate', candidate)]:
                                        quality.accept(case, quality_role, audio, captures[name][0],
                                            dict(normalized_controls=captures[name][1]['controls']))
                                    report = json.loads((workspace / ('quality-' + reference + '-to-' + candidate + '-' + contraction) /
                                        (case['id'] + '-quality.json')).read_text())
                                    result['original_quality_policy'] = preserve.compressed_json(output /
                                        ('20-' + case['id'] + '-' + reference + '-to-' + candidate + '-' + contraction + '-quality.json.gz'), report)
                                    require(report['pass'], 'Unchanged original20 quality gate failed')
                            write_json(output / 'result.json', record)
                            del audio, pcm, captures
            require(len(record['cases']) == 74, 'Incomplete original17+20 × both FP recipes')
            for contraction in CONTRACTIONS:
                rows = [row for row in record['cases'] if row['contraction'] == contraction]
                require(sum(row['frames'] for row in rows) == EXPECTED_FRAMES, 'Complete source frame count changed')
                require(len([row for row in rows if row['cohort'] == 17]) == 17 and
                        len([row for row in rows if row['cohort'] == 20]) == 20, 'Case coverage changed')
            for role in roles.values():
                require(preserve.inventory(role.sdk / 'plugins/VoxShift/src') == role.source_inventory and
                        preserve.inventory(role.include) == role.header_inventory, 'Bound source/header mutated during run')
            record.update(status='all_original17_and20_two_edges_two_fp_complete_exact',
                frames_per_role_per_fp=EXPECTED_FRAMES, original_quality_policy_pass=True,
                native02_worker_qualified=False, timing_scored=False, release_qualified=False)
            if args.retain_heap_library:
                require(qualified_heap_library is not None, 'Qualified default-FP heap SDK library missing')
                library, build = qualified_heap_library
                target = args.retain_heap_library.absolute()
                require(target.is_relative_to(Path('/private/tmp/voxshift-worker41-loading-active01')) and
                        not target.exists(), 'Use the explicit fresh owned component dependency path')
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(library, target)
                require(sha256(target) == build['library_sha256'], 'Retained component library differs')
                record['active_component_library'] = dict(path=str(target), sha256=sha256(target),
                    bytes=target.stat().st_size, build_record='heap1-default-build.json',
                    reason='Root-requested active dependency for the separate whole-SDK Worker41 component',
                    root_must_cleanup_after_component=True, preserved_only_after_all_original_cohorts_pass=True)
        finally:
            os.environ.clear()
            os.environ.update(previous)
    record['owned_workspace_removed'] = not workspace.exists()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--candidate-python', type=Path, required=True)
    parser.add_argument('--candidate-pin', required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--zig-python', type=Path, required=True)
    parser.add_argument('--setup-selection', choices=['heap-staged'], required=True,
                        help='Explicit research-only crash-fix qualification; ordinary builds remain default0')
    parser.add_argument('--execute', action='store_true', help='Build/capture only after independent root approval of the plan')
    parser.add_argument('--approved-plan', type=Path)
    parser.add_argument('--approved-plan-sha256')
    parser.add_argument('--retain-heap-library', type=Path,
                        help='Explicit temporary active dependency requested by the separate Worker41 component owner')
    args = parser.parse_args()
    require(bool(args.approved_plan) == bool(args.approved_plan_sha256) == args.execute,
            'Execution requires both previously reviewed plan path and exact hash; plan-only accepts neither')
    output = args.output.resolve()
    require(output.is_relative_to(OWN) and output != OWN, 'Use a fresh Worker41 evidence child')
    output.mkdir(parents=True, exist_ok=False)
    previous_core = resource.getrlimit(resource.RLIMIT_CORE)
    resource.setrlimit(resource.RLIMIT_CORE, (0, previous_core[1]))
    record = dict(schema='voxshift-worker41-heap-bridge-run-v1', status='preflight',
        started_unix=time.time(), argv=sys.argv, builds=[], probe_builds=[], calibrations=[], cases=[],
        executes_cpp=args.execute, device_action=False, timing_scored=False, release_qualified=False,
        owned_workspace_removed=None)
    try:
        record['binding'] = binding(args)
        write_json(output / 'plan.json', {'binding': record['binding'], 'builds_or_captures_run': False})
        shutil.copyfile(__file__, output / Path(__file__).name)
        shutil.copyfile(bridge.__file__, output / Path(bridge.__file__).name)
        if not args.execute:
            record['status'] = 'frozen_plan_only_no_cpp_build_or_capture'
        else:
            require(sha256(args.approved_plan) == args.approved_plan_sha256, 'Approved plan hash changed')
            approved = json.loads(args.approved_plan.read_text())
            require(approved['binding'] == record['binding'] and approved['builds_or_captures_run'] is False,
                    'Current identities differ from reviewed pre-build plan')
            record['approved_plan'] = dict(path=str(args.approved_plan.resolve()), sha256=args.approved_plan_sha256)
            write_json(output / 'result.json', record)
            run_original_cohorts(args, output, record)
    except BaseException as error:
        record.update(status='failure_retained', error=repr(error))
        raise
    finally:
        record['ended_unix'] = time.time()
        if 'owned_workspace' in record:
            record['owned_workspace_removed'] = not Path(record['owned_workspace']).exists()
        write_json(output / 'result.json', record)
        resource.setrlimit(resource.RLIMIT_CORE, previous_core)


if __name__ == '__main__':
    main()
