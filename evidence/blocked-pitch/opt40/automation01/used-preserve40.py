"""Fresh Opt40 SDK-native preservation using published shared build/transport APIs.

The mandatory cohorts are the existing seventeen lifecycle/noise cases and all
twenty original static-control observer cases. There is no paced timing, device,
package, installation or default-promotion entrypoint in this recipe.
"""
from pathlib import Path
import argparse
import contextlib
import gzip
import importlib.util
import json
import os
import resource
import shlex
import shutil
import subprocess
import sys
import tarfile
import time

import numpy as np
from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import log_sweep, normal_noise, stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace

REPO = Path(__file__).resolve().parents[3]
OWN = Path('/private/tmp/voxshift-opt40-harness')
BASE = '8461d98d44b6f38079de960490bcc28a0468def8'
PIN = '3ef60db5648d3bdf6fcd728e77b0e7751f8469e3'
COMPOSITION = REPO / 'evidence/blocked-pitch/budget36/pilot/build36-zero-final-aligned-final-nominal-final.json'
CASES17 = REPO / 'research/blocked-pitch/host38/native-preservation-cases.json'
FIXTURE = REPO / 'research/blocked-pitch/practical35/native/practical35.py'
PROBE17 = FIXTURE.with_name('lifecycle35_probe.cpp')
HOST = REPO / 'scripts/host-sim/host_sim.cpp'
CASES20 = REPO / 'evidence/blocked-pitch/qualification34/bindings-and-processes/native-plan34.json'
GENERATORS20 = REPO / 'research/blocked-pitch/qualification34/capture/compare_blocked34.py'
QUALITY20 = GENERATORS20.with_name('alternative_quality30.py')
PROBE20 = REPO / 'research/blocked-pitch/device34/capture/alternative_telemetry_probe.cpp'
EXPECTED = {
    COMPOSITION: '943c4dcb664e46d20b6a3065ec6c2c713b2909507ce1d0716ab98043a6896405',
    CASES17: '9b300000a94bfaf98c32d489f29078d02def211a7029e2b307f2c845e3de75a1',
    FIXTURE: '02b8a97e0508f15184a73f31fb3dd536302d7005d1722a1877119e5d911f1221',
    PROBE17: '1250dcab8aa20ff69b1c4be502b0ee3db8b9ced501ec08089951818a92e7512b',
    HOST: 'e6b78d1bee9b58683df2a91bcc94163d6710da9ca6789b3eb71bb9306b534346',
    GENERATORS20: '768fcb02f6ace76155c902633431ab03bb3f702ec8028074f2894467439884c0',
    QUALITY20: '9038384bdbb4b701164253a3dd519b9df04c6074dcb09009456a6382159780b5',
    PROBE20: '1e812c80cc56c9891d12c355d6b0d3121f84693f5f57297a5cdd696aad133f21',
}
CACHE = 'VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO'
MIRROR = 'dsp_lab/runtime_paired_real_fft.hpp'


def inventory(root):
    result = {}
    for path in sorted(Path(root).rglob('*')):
        if path.is_symlink():
            raise ValueError('Symlink in bound input tree: ' + str(path))
        if path.is_file():
            result[str(path.relative_to(root))] = dict(sha256=sha256(path), bytes=path.stat().st_size)
    return result


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def digest(audio):
    return __import__('hashlib').sha256(np.ascontiguousarray(audio, dtype='<f4').tobytes()).hexdigest()


def dependencies(path, selected, expected):
    text = path.read_text().replace('\\\n', ' ')
    tokens = shlex.split(text.partition(':')[2])
    selected = selected.resolve()
    found = {}
    for token in tokens:
        dependency = Path(token).resolve()
        if 'dsp_lab' not in dependency.parts:
            continue
        if not dependency.is_relative_to(selected):
            raise ValueError('DSP Lab dependency escaped selected snapshot: ' + str(dependency))
        relative = str(dependency.relative_to(selected))
        assert relative in expected and sha256(dependency) == expected[relative]['sha256']
        found[relative] = expected[relative]
    assert {'dsp_lab/runtime_blocked_yin.hpp', MIRROR} <= set(found), 'Missing actual DSP Lab dependency proof'
    return dict(depfile_sha256=sha256(path), selected_include=str(selected), actual_dsp_lab_headers=found,
                every_dsp_lab_dependency_in_selected_snapshot=True)


def compressed_json(path, value):
    body = (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()
    with path.open('wb') as raw:
        with gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as stream:
            stream.write(body)
    return dict(path=str(path), sha256=sha256(path), uncompressed_bytes=len(body))


def export_source(workspace, working):
    archive = workspace / 'source.tar'
    git_env = dict(os.environ, GIT_NO_LAZY_FETCH='1')
    paths = ['plugins/VoxShift/src', 'plugins/VoxShift/plugin.json', 'framework', 'scripts', 'VERSION']
    with archive.open('wb') as stream:
        subprocess.run(['git', '-C', str(REPO), 'archive', '--format=tar', BASE, '--', *paths],
                       stdout=stream, stderr=subprocess.PIPE, env=git_env, check=True, timeout=60)
    exported = workspace / 'sdk'
    exported.mkdir()
    with tarfile.open(archive) as source:
        for member in source:
            relative = Path(member.name)
            assert not relative.is_absolute() and '..' not in relative.parts
            if member.isdir():
                continue
            assert member.isfile(), 'Only regular exported source files are allowed'
            target = exported / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.extractfile(member).read())
    if working:
        changed = subprocess.check_output(['git', '-C', str(REPO), 'diff', '--name-only', BASE, '--',
                                           'plugins/VoxShift/src'], text=True, env=git_env).splitlines()
        assert set(changed) <= {'plugins/VoxShift/src/AdaptiveVoiceTracker.h'}, changed
        untracked = subprocess.check_output(['git', '-C', str(REPO), 'ls-files', '--others', '--exclude-standard',
                                             '--', 'plugins/VoxShift/src'], text=True, env=git_env)
        assert not untracked, 'Untracked production source requires explicit review'
        shutil.rmtree(exported / 'plugins/VoxShift/src')
        shutil.copytree(REPO / 'plugins/VoxShift/src', exported / 'plugins/VoxShift/src')
    return exported


def main():
    if sys.flags.optimize:
        raise RuntimeError('Run without Python optimization; preservation assertions are required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--zig-python', type=Path, required=True)
    parser.add_argument('--candidate-include', type=Path)
    parser.add_argument('--candidate-define', action='append', choices=[CACHE + '=1'], default=[])
    parser.add_argument('--working-source', action='store_true', help='Bind the frozen guarded cache source edit against BASE')
    parser.add_argument('--working-source-sha256', help='Required frozen AdaptiveVoiceTracker.h hash with --working-source')
    parser.add_argument('--preflight-only', action='store_true', help='Prove include routing only; no plugin build or captures')
    parser.add_argument('--retain-native-libraries', action='store_true', help='Keep qualified native libraries and the two compiled probes')
    args = parser.parse_args()
    output = args.output.resolve()
    assert output.is_relative_to(OWN) and output != OWN, 'Output must be a fresh child of this owned scratch root'
    output.mkdir(parents=True, exist_ok=False)
    record = dict(schema='voxshift-opt40-full-consumer-preservation-v1', status='preflight',
                  started_unix=time.time(), arguments=sys.argv, recipe_sha256=sha256(__file__),
                  source_base=BASE, tools=toolchain(), builds={}, routing={}, captures17=[], captures20=[],
                  scope='Fresh native full-consumer preservation only; no paced timing, device, package, install or production admission')
    previous = dict(os.environ)
    core_limit = resource.getrlimit(resource.RLIMIT_CORE)
    workspace = None
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, core_limit[1]))
        assert sys.platform == 'darwin'
        assert record['tools']['source_commit'] == PIN and not record['tools'].get('editable_install')
        assert subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip() == BASE
        assert all(path.is_file() and sha256(path) == expected for path, expected in EXPECTED.items())
        assert len(args.candidate_define) == len(set(args.candidate_define)) <= 1
        assert not args.candidate_define or args.working_source, 'Cache candidate requires explicit common working-source snapshot'
        assert bool(args.working_source_sha256) == args.working_source
        if args.working_source:
            assert len(args.working_source_sha256) == 64 and all(c in '0123456789abcdef' for c in args.working_source_sha256)
            assert sha256(REPO / 'plugins/VoxShift/src/AdaptiveVoiceTracker.h') == args.working_source_sha256
        sys.path.insert(0, str(REPO / 'plugins/VoxShift/scripts'))
        import runtime_build
        assert runtime_build.check_installed(runtime_build.select('paired-session', 'rolling'), REPO) == record['tools']
        installed = get_include().resolve()
        candidate = (args.candidate_include or installed).resolve(strict=True)
        baseline_headers, candidate_headers = inventory(installed), inventory(candidate)
        assert set(baseline_headers) == set(candidate_headers), 'Candidate must provide the complete matching include tree'
        changed_headers = [name for name in baseline_headers if baseline_headers[name] != candidate_headers[name]]
        assert set(changed_headers) <= {MIRROR}, 'Only the explicitly scoped paired-FFT header override is allowed'
        record.update(shared_include_sources=dict(baseline=str(installed), candidate=str(candidate)),
                      shared_header_differences=changed_headers, shared_header_inventories=dict(baseline=baseline_headers, candidate=candidate_headers),
                      fixed_inputs={str(p): dict(sha256=sha256(p), bytes=p.stat().st_size) for p in [*EXPECTED, CASES20]},
                      compiler=dict(path=str(args.compiler.absolute()), sha256=sha256(args.compiler),
                                    version=subprocess.check_output([str(args.compiler), '--version'], text=True)))
        definitions = json.loads(COMPOSITION.read_text())['roles']['zero-final']['flags']
        assert len(definitions) == 28 and '-DVOXSHIFT_RESEARCH_PITCH_BACKEND=6' in definitions
        cases17 = json.loads(CASES17.read_text())['cases']
        original20 = json.loads(CASES20.read_text())
        assert len(cases17) == 17 and sum(case['frames'] for case in cases17) == 9881216
        assert len(original20['cases']) == 20
        record['declared_cases17'] = cases17
        record['declared_cases20'] = original20['cases']
        record['comparison_policy'] = dict(rate=44100, block=128, complete_frames17=9881216,
            complete_frames20_per_case=293120, original_warmup_callbacks_retained=242,
            pcm_bytes_exact=True, controls_exact=True, caller_fp_exact=True, offset_samples=0,
            fitting='none', paced=False, elapsed_idle_waits=False, timing_scored=False,
            incidental_unpaced_clock_rows='Inherited lifecycle probe records clocks; these are retained but never scored as performance')
        record['coverage_limits'] = [
            'The frozen17 use fixed control settings with signal, transport, skipped-idle and suspend/resume transitions.',
            'The original20 use fixed controls per fresh instance. Neither cohort automates parameters within a stream.',
            'An actual-native in-stream automation/reset/Link probe is a separate required preservation gate.',
            'No elapsed-idle, CPU/deadline, ARM/device, physical latency or listening qualification is performed here.',
        ]
        record['source_mode'] = 'working snapshot with explicit patch' if args.working_source else 'exact BASE Git export'
        patch = subprocess.check_output(['git', '-C', str(REPO), 'diff', '--binary', BASE, '--', 'plugins/VoxShift/src']) if args.working_source else b''
        (output / 'working-source.patch').write_bytes(patch)
        record['working_source_patch_sha256'] = sha256(output / 'working-source.patch')
        shutil.copyfile(__file__, output / 'used-preserve40.py')
        write_json(output / 'plan.json', record)
        with audio_workspace() as workspace:
            sdk = export_source(workspace, args.working_source)
            source = sdk / 'plugins/VoxShift/src'
            if args.working_source:
                assert sha256(source / 'AdaptiveVoiceTracker.h') == args.working_source_sha256
            record['source_snapshot'] = inventory(source)
            record['sdk_snapshot'] = {name: inventory(sdk / name) for name in ('framework', 'scripts')}
            shutil.copytree(source, output / 'source')
            include = {}
            for role, origin in [('baseline', installed), ('candidate', candidate)]:
                include[role] = workspace / ('include-' + role)
                shutil.copytree(origin, include[role])
                assert inventory(include[role]) == record['shared_header_inventories'][role]
            for name in changed_headers:
                for role in include:
                    target = output / 'changed-headers' / role / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(include[role] / name, target)
            record['role_definitions'] = {role: definitions + ['-DVOXSHIFT_HOST_PROFILE=0', '-DVOXSHIFT_HYBRID_ANALYSIS_WORKER=0',
                '-D' + CACHE + '=' + str(int(role == 'candidate' and bool(args.candidate_define)))] for role in include}
            write_json(output / 'plan.json', record)  # Frozen before compile or any plugin output.
            smoke = workspace / 'include-routing.cpp'
            smoke.write_text('#include <dsp_lab/runtime_blocked_yin.hpp>\n#include <dsp_lab/runtime_paired_real_fft.hpp>\nint main(){return 0;}\n')
            for role in include:
                dep = output / ('routing-' + role + '.d')
                command = [str(args.compiler), '-std=c++17', '-O2', '-fno-fast-math', '-I' + str(installed),
                           '-I' + str(include[role]), '-isystem', str(installed), '-fsyntax-only', '-MD', '-MF', str(dep), str(smoke)]
                ran = subprocess.run(command, capture_output=True, text=True, timeout=120)
                record['routing'][role] = dict(argv=command, returncode=ran.returncode, stdout=ran.stdout, stderr=ran.stderr)
                write_json(output / 'result.json', record)
                ran.check_returncode()
                record['routing'][role]['dependencies'] = dependencies(dep, include[role], record['shared_header_inventories'][role])
            write_json(output / 'result.json', record)
            if args.preflight_only:
                record['status'] = 'include_routing_preflight_passed_no_plugin_build_or_capture'
            else:
                run_preservation(args, output, workspace, sdk, source, include, record)
            assert inventory(source) == record['source_snapshot']
            assert inventory(installed) == baseline_headers and inventory(candidate) == candidate_headers
            for role in include:
                assert inventory(include[role]) == record['shared_header_inventories'][role]
        record['owned_workspace_removed'] = not workspace.exists()
    except BaseException as error:
        record.update(status='failure_retained', error=repr(error))
        raise
    finally:
        record.update(ended_unix=time.time(), owned_workspace_removed=workspace is not None and not workspace.exists(),
                      audio_retained=False, core_dump_soft_limit=0, device_action=False)
        write_json(output / 'result.json', record)
        os.environ.clear()
        os.environ.update(previous)
        resource.setrlimit(resource.RLIMIT_CORE, core_limit)


def run_preservation(args, output, workspace, sdk, source, include, record):
    installed = get_include().resolve()
    os.environ.update(ZIG_GLOBAL_CACHE_DIR=str(workspace / 'global'), ZIG_LOCAL_CACHE_DIR=str(workspace / 'local'),
                      PIP_NO_INDEX='1', PATH=str(args.compiler.absolute().parent) + os.pathsep + os.environ.get('PATH', ''))
    libraries, parameters = {}, None
    for role in include:
        project = workspace / ('project-' + role)
        shutil.copytree(source, project / 'src')
        shutil.copyfile(sdk / 'plugins/VoxShift/plugin.json', project / 'plugin.json')
        dep = output / (role + '-native.d')
        arguments = [str(project), '--target', 'native', '--toolchain', 'zig', '--native-toolchain', 'system',
                     '--zig', str(args.zig_python.absolute()), '--no-presets', '--no-ui', '--no-validate', '--verbose']
        extra = [*record['role_definitions'][role], '-I' + str(include[role]), '-isystem', str(installed)]
        record['builds'][role] = dict(arguments=arguments, extra_flags=extra)
        write_json(output / 'result.json', record)
        with (output / (role + '-build.log')).open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            code = run_mpc_build(sdk, arguments, extra_flags=extra, target_flags={'native': ['-MD', '-MF', str(dep)]})
        record['builds'][role]['returncode'] = code
        write_json(output / 'result.json', record)
        assert code == 0
        record['builds'][role]['dependencies'] = dependencies(dep, include[role], record['shared_header_inventories'][role])
        libraries[role] = project / 'build/native/voxshift.dylib'
        record['builds'][role]['library_sha256'] = sha256(libraries[role])
        metadata = json.loads((project / 'build/params.json').read_text())
        assert len(metadata['params']) == 13 and metadata['numPrograms'] == 7
        if parameters is None:
            parameters = metadata
        else:
            assert metadata == parameters, 'Native parameter/program metadata changed'
        write_json(output / (role + '-params.json'), metadata)
    probes = {}
    for label, original in [('lifecycle', PROBE17), ('original20', PROBE20)]:
        binary, dep = workspace / ('probe-' + label), output / ('probe-' + label + '.d')
        command = [str(args.compiler), '-std=c++17', '-O2', '-I' + str(installed), '-MD', '-MF', str(dep), str(original), '-o', str(binary)]
        compiled = subprocess.run(command, capture_output=True, text=True, timeout=120)
        record.setdefault('probe_builds', {})[label] = dict(argv=command, returncode=compiled.returncode, stdout=compiled.stdout, stderr=compiled.stderr)
        write_json(output / 'result.json', record)
        compiled.check_returncode()
        record['probe_builds'][label].update(binary_sha256=sha256(binary), dependencies_sha256=sha256(dep))
        assert str(HOST) in dep.read_text().replace('\\ ', ' ')
        probes[label] = binary
    factory = load(FIXTURE, 'opt40_existing_lifecycle_fixture')
    q = load(QUALITY20, 'opt40_existing_original20_quality')
    expected20 = json.loads(CASES20.read_text())
    assert q.source_binding() == expected20['quality_source_binding']
    generators = q.functions(GENERATORS20, ('source', 'cases'), dict(np=np, RATE=44100, FRAMES=293120,
        time_axis=time_axis, tone=tone, stereo=stereo, normal_noise=normal_noise, log_sweep=log_sweep))
    cases20 = generators['cases']()
    assert len(cases20) == 20
    for case, expected in zip(cases20, expected20['cases']):
        assert case == {k: v for k, v in expected.items() if k != 'generated_synthetic_sha256'}
    quality = q.Quality(workspace / 'quality', 44100, expected20['quality_source_binding'])
    assert quality.calibration['pass']
    record['observer_calibration'] = compressed_json(output / 'observer-calibration.json.gz', quality.calibration)
    record['observer_spectral_calibration'] = compressed_json(output / 'observer-spectral-calibration.json.gz',
        json.loads((workspace / 'quality/spectral-calibration/calibration.json').read_text()))
    write_json(output / 'result.json', record)
    for cohort, cases in [(17, record['declared_cases17']), (20, cases20)]:
        for index, case in enumerate(cases):
            with audio_workspace() as scratch:
                audio = ((normal_noise(case['standard_deviation'], (case['frames'], 2), seed=case['seed']).astype('<f4')
                          if case.get('source_kind') == 'shared-normal-noise' else factory.source(case))
                         if cohort == 17 else generators['source'](case))
                expected_input = case['generated_input_sha256'] if cohort == 17 else expected20['cases'][index]['generated_synthetic_sha256']
                assert digest(audio) == expected_input
                row = dict(case=case['id'], input_sha256=digest(audio), frames=len(audio), captures=[])
                record['captures' + str(cohort)].append(row)
                reference = reference_metadata = None
                for role, library in libraries.items():
                    meta_path = scratch / (role + '.json')
                    argv = ([str(probes['lifecycle']), str(library), '44100', '128', str(meta_path), str(case['pitch']), str(case['formant']),
                             case['kind'], str(case['event_callback']), str(case['end_callback']), str(case['nominal_elapsed_idle_seconds']), '0', '0']
                            if cohort == 17 else [str(probes['original20']), str(library), '44100', '128', str(meta_path),
                             str(case['pitch']), str(case['formant']), '0', str(case['drive']), str(case['mode']), str(case['mix']),
                             str(case['bypass']), str(case['link']), str(case['output'])])
                    capture = dict(role=role, argv=argv, status='started')
                    row['captures'].append(capture)
                    write_json(output / 'result.json', record)
                    try:
                        rendered = render_float32(argv, audio, timeout=125)
                    except BaseException as error:
                        capture.update(status='capture_failed', error=repr(error))
                        if meta_path.exists():
                            failure = output / (str(cohort) + '-' + case['id'] + '-' + role + '.failure-metadata.json')
                            shutil.copyfile(meta_path, failure)
                            capture['failure_metadata'] = dict(path=str(failure), sha256=sha256(failure), bytes=failure.stat().st_size)
                        write_json(output / 'result.json', record)
                        raise
                    meta = json.loads(meta_path.read_text())
                    capture['metadata'] = compressed_json(output / (str(cohort) + '-' + case['id'] + '-' + role + '.metadata.json.gz'), meta)
                    assert len(rendered) == len(audio) and np.isfinite(rendered).all() and meta['latency_samples'] == 0
                    assert (meta['rate'], meta['block'], meta['frames']) == (44100, 128, len(audio))
                    if cohort == 17:
                        assert meta['status'] == 'completed' and meta['callbacks'] * 128 == len(audio)
                        assert meta['paced'] is False and meta['elapsed_idles_enabled'] is False
                        assert len(meta['rows']) == meta['callbacks']
                        assert all(entry[4] == n * 128 for n, entry in enumerate(meta['rows']))
                        assert (meta['kind'], meta['event_callback'], meta['end_callback']) == (case['kind'], case['event_callback'], case['end_callback'])
                        assert meta['fp_environment']['all_callback_caller_FP_preserved'] is True
                        controls = meta['controls']
                    else:
                        assert meta['timed'] is False
                        assert len(meta['callbacks']) * 128 == len(audio)
                        assert len(meta['cpu_boundaries']) == len(meta['callbacks'])
                        assert meta['fp_environment']['all_observed_round_to_nearest'] and meta['fp_environment']['observed_caller_fpcr_preserved']
                        controls = meta['normalized_controls']
                    capture.update(status='completed', output_sha256=digest(rendered))
                    stable = dict(controls=controls, fp=meta['fp_environment'])
                    if reference is None:
                        reference, reference_metadata = rendered, stable
                        if cohort == 20:
                            quality.accept(case, 'reference', audio, rendered, dict(normalized_controls=controls))
                            row['original_reference_context'] = compressed_json(output / ('20-' + case['id'] + '-reference-context.json.gz'),
                                json.loads((workspace / 'quality' / (case['id'] + '-reference-context.json')).read_text()))
                    else:
                        capture['complete_pcm_bytes_exact'] = reference.tobytes() == rendered.tobytes()
                        capture['controls_and_fp_exact'] = stable == reference_metadata
                        assert capture['complete_pcm_bytes_exact'] and capture['controls_and_fp_exact'], case['id']
                        if cohort == 20:
                            quality.accept(case, 'candidate', audio, rendered, dict(normalized_controls=controls))
                            report = json.loads((workspace / 'quality' / (case['id'] + '-quality.json')).read_text())
                            row['original_policy_report'] = compressed_json(output / ('20-' + case['id'] + '-quality.json.gz'), report)
                            assert report['pass'], 'Unchanged original20 observer gate failed'
                    write_json(output / 'result.json', record)
                del audio, reference, rendered
    assert len(record['captures17']) == 17 and len(record['captures20']) == 20
    assert sum(row['frames'] for row in record['captures17']) == 9881216
    if args.retain_native_libraries:
        record['retained_artifacts'] = {}
        for role, library in libraries.items():
            target = output / 'native-libraries' / (role + '.dylib')
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(library, target)
            assert sha256(target) == record['builds'][role]['library_sha256']
            record['retained_artifacts'][role] = dict(path=str(target), sha256=sha256(target), bytes=target.stat().st_size)
        for label, binary in probes.items():
            target = output / 'native-libraries' / ('probe-' + label)
            shutil.copyfile(binary, target)
            target.chmod(binary.stat().st_mode & 0o777)
            assert sha256(target) == record['probe_builds'][label]['binary_sha256']
            record['retained_artifacts']['probe-' + label] = dict(path=str(target), sha256=sha256(target), bytes=target.stat().st_size)
    record.update(status='all17_and_all20_full_consumer_outputs_controls_fp_exact',
                  complete_frames20_per_role=sum(row['frames'] for row in record['captures20']),
                  retained_native_libraries=bool(args.retain_native_libraries), performance_qualified=False)


if __name__ == '__main__':
    main()
