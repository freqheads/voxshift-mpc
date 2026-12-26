"""Build the separate Host38 diagnostic and compare complete native outputs.

DSP Lab owns the SDK build adapter, native transport, generated signals,
workspaces and provenance. This recipe owns the frozen VoxShift composition,
fixture selection and exact preservation requirements. It performs no device
operation, installation, timing admission or default promotion.
"""
from pathlib import Path
import argparse
import contextlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time

import numpy as np
from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import normal_noise
from dsp_lab.workspace import audio_workspace

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
FOLDER = 'FreqHeads - VST - VoxShift'
COMPOSITION = REPO / 'evidence/blocked-pitch/budget36/pilot/build36-zero-final-aligned-final-nominal-final.json'
FIXTURE = REPO / 'research/blocked-pitch/practical35/native/practical35.py'
PROBE = FIXTURE.with_name('lifecycle35_probe.cpp')
HOST = REPO / 'scripts/host-sim/host_sim.cpp'
CASES = HERE / 'native-preservation-cases.json'
EXPECTED = {
    COMPOSITION: '943c4dcb664e46d20b6a3065ec6c2c713b2909507ce1d0716ab98043a6896405',
    FIXTURE: '02b8a97e0508f15184a73f31fb3dd536302d7005d1722a1877119e5d911f1221',
    PROBE: '1250dcab8aa20ff69b1c4be502b0ee3db8b9ced501ec08089951818a92e7512b',
    CASES: '9b300000a94bfaf98c32d489f29078d02def211a7029e2b307f2c845e3de75a1',
    HOST: 'e6b78d1bee9b58683df2a91bcc94163d6710da9ca6789b3eb71bb9306b534346',
}
SDK34_NATIVE_SHA256 = '76d1cd66e71ec30979a601fd2d594417c067adebf07330ddf54cc0403a3353ab'


def files(root):
    """Identity of this experiment's explicit source/package tree."""
    return {str(p.relative_to(root)): dict(sha256=sha256(p), bytes=p.stat().st_size)
            for p in sorted(root.rglob('*')) if p.is_file()}


def main():
    if sys.flags.optimize:
        raise RuntimeError('Run without -O/PYTHONOPTIMIZE; preservation assertions are required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--zig-python', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--reference-library', type=Path, required=True,
                        help='Previously qualified SDK34 native library; never overwritten')
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    record = dict(schema='voxshift-host38-build-and-preservation-v1',
                  status='preflight', started_unix=time.time(), captures=[], builds={},
                  driver_sha256=sha256(__file__), entry_arguments=sys.argv,
                  qualification='Offline output preservation and package preparation only; no device, CPU admission, install or default change')
    cache = sdk = None
    previous = {key: os.environ.get(key) for key in
                ('PATH', 'ZIG_GLOBAL_CACHE_DIR', 'ZIG_LOCAL_CACHE_DIR', 'PIP_NO_INDEX')}
    try:
        if sys.platform != 'darwin':
            raise ValueError('This execution recipe qualifies the declared Mac native / MPC ARM artifacts only')
        compiler = args.compiler.resolve(strict=True)
        # Preserve the venv's lexical interpreter path; resolving its symlink
        # selects the base Python and loses the installed Zig package.
        zig_python = args.zig_python.absolute()
        if not zig_python.is_file():
            raise FileNotFoundError(zig_python)
        # Delivery may use only the published, non-editable matching consumer pin.
        sys.path.insert(0, str(REPO / 'plugins/VoxShift/scripts'))
        import runtime_build
        request = runtime_build.select('paired-session', 'rolling')
        record['tools'] = runtime_build.check_installed(request, REPO)
        assert (get_include() / 'dsp_lab/runtime_thread_observation.hpp').is_file()
        assert 'writeSidecarJson(' in (get_include() / 'dsp_lab/runtime_profile.hpp').read_text()
        record.update(driver_sha256=sha256(__file__), plan_sha256=sha256(HERE / 'plan.json'),
                      composition_receipt_sha256=sha256(COMPOSITION), fixture_sha256=sha256(FIXTURE),
                      probe_sha256=sha256(PROBE), shared_headers=files(get_include()),
                      actual_probe_framework=files(REPO / 'framework'),
                      compiler_version=subprocess.check_output([str(compiler), '--version'], text=True),
                      compiler_wrapper=dict(path=str(compiler), sha256=sha256(compiler)),
                      zig_version=subprocess.check_output([str(zig_python),
                                                           '-B', '-m', 'ziglang', 'version'], text=True),
                      voxshift_head=subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip(),
                      reference_library=dict(path=str(args.reference_library.resolve(strict=True)),
                                             sha256=sha256(args.reference_library)))
        record['identity_checks'] = [dict(path=str(path), expected_sha256=expected,
                                          actual_sha256=sha256(path), passed=sha256(path) == expected)
                                     for path, expected in EXPECTED.items()]
        record['identity_checks'].append(dict(path=str(args.reference_library),
            expected_sha256=SDK34_NATIVE_SHA256, actual_sha256=sha256(args.reference_library),
            passed=sha256(args.reference_library) == SDK34_NATIVE_SHA256))
        write_json(output / 'result.json', record)
        assert all(item['passed'] for item in record['identity_checks']), 'Frozen source/fixture/reference identity changed'
        assert '#include "' + str(HOST) + '"' in PROBE.read_text(), 'Frozen probe names a different actual host checkout'
        flags = json.loads(COMPOSITION.read_text())['roles']['zero-final']['flags']
        assert len(flags) == 28 and '-DVOXSHIFT_RESEARCH_PITCH_BACKEND=6' in flags
        assert '-DVOXSHIFT_STUDIO_RENDERER=0' in flags
        record['composition_definitions28'] = flags
        record['reference_library']['qualified_sdk34_build_receipt_sha256'] = (
            json.loads(COMPOSITION.read_text())['baseline_sdk34_build_sha256'])
        fixture_spec = importlib.util.spec_from_file_location('host38_frozen_voxshift_fixture', FIXTURE)
        factory = importlib.util.module_from_spec(fixture_spec)
        fixture_spec.loader.exec_module(factory)
        cases = json.loads(CASES.read_text())['cases']
        assert len(cases) == 17
        record['declared_cases'] = cases
        amendment_path = HERE / 'implementation-amendment.json'
        amendment = json.loads(amendment_path.read_text())
        assert amendment['status'].startswith('FROZEN_ADDITIVE_IMPLEMENTATION_BINDING_')
        assert amendment['original_plan']['sha256'] == record['plan_sha256']
        record['implementation_amendment'] = dict(path=str(amendment_path), sha256=sha256(amendment_path))
        record['comparison_policy'] = dict(rate=44100, block=128, all_frames=True,
            complete_pcm_bytes_exact=True, controls_and_fp_exact=True, offset=0,
            gain_phase_polarity_fit=False, elapsed_idles=False, paced=False,
            timing_scored=False, private_audio=False)
        sources = output / 'source'
        shutil.copytree(REPO / 'plugins/VoxShift/src', sources)
        record['source'] = files(sources)
        for item in amendment['observed_native_sources']:
            copied = sources / Path(item['path']).relative_to('plugins/VoxShift/src')
            assert sha256(copied) == item['sha256'], 'Snapshot differs from frozen implementation amendment'
        sdk = output / 'sdk'
        for name in ('framework', 'scripts'):
            shutil.copytree(REPO / name, sdk / name,
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        shutil.copyfile(REPO / 'VERSION', sdk / 'VERSION')
        record['sdk_source'] = files(sdk)
        write_json(output / 'result.json', record)
        with audio_workspace() as cache:
            os.environ.update(ZIG_GLOBAL_CACHE_DIR=str(cache / 'global'),
                              ZIG_LOCAL_CACHE_DIR=str(cache / 'local'), PIP_NO_INDEX='1',
                              PATH=str(args.compiler.absolute().parent) + os.pathsep + os.environ.get('PATH', ''))
            libraries = dict(sdk34=args.reference_library.resolve())
            for role, enabled, target in (('disabled', 0, 'native'), ('profile', 1, 'all')):
                project = output / role
                shutil.copytree(sources, project / 'src')
                shutil.copyfile(REPO / 'plugins/VoxShift/plugin.json', project / 'plugin.json')
                if enabled:
                    # Approved skin is copied verbatim, never regenerated here.
                    shutil.copytree(REPO / 'plugins/VoxShift/skins', project / 'skins')
                definitions = flags + ['-DVOXSHIFT_HYBRID_ANALYSIS_WORKER=0',
                                       '-DVOXSHIFT_HOST_PROFILE=' + str(enabled)]
                if enabled:
                    definitions += ['-DVOXSHIFT_HOST_PROFILE_TAG="voxshift-host38"']
                arguments = [str(project), '--target', target, '--toolchain', 'zig',
                             '--native-toolchain', 'system', '--zig', str(zig_python),
                             '--no-presets', '--no-ui', '--no-validate', '--verbose']
                dependencies = output / 'dependencies' / role
                dependencies.mkdir(parents=True)
                targets = ('native',) if not enabled else ('native', 'arm32', 'arm64')
                target_flags = {name: ['-MD', '-MF', str(dependencies / (name + '.d'))]
                                for name in targets}
                if enabled:
                    for name in targets:
                        directory = output / 'native-profile-reports' if name == 'native' else Path('/tmp/voxshift-host-profile38')
                        target_flags[name].append('-DVOXSHIFT_HOST_PROFILE_DIRECTORY="' + str(directory) + '"')
                build = dict(arguments=arguments, definitions=definitions, target_flags=target_flags)
                record['builds'][role] = build
                write_json(output / 'result.json', record)
                with (output / (role + '-build.log')).open('w') as log, \
                        contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                    build['returncode'] = run_mpc_build(sdk, arguments, extra_flags=definitions,
                                                       target_flags=target_flags)
                assert build['returncode'] == 0, role
                library = project / 'build/native/voxshift.dylib'
                libraries[role] = library
                build['native_sha256'] = sha256(library)
                build['dependencies'] = {}
                for name in targets:
                    path = dependencies / (name + '.d')
                    text = path.read_text()
                    assert str(project / 'src/VoxShift.cpp') in text
                    assert str(get_include() / 'dsp_lab/runtime_blocked_yin.hpp') in text
                    profile_header = str(get_include() / 'dsp_lab/runtime_thread_observation.hpp')
                    assert (profile_header in text) == bool(enabled)
                    build['dependencies'][name] = dict(sha256=sha256(path),
                                                       installed_profile_header=bool(enabled))
                metadata = json.loads((project / 'build/params.json').read_text())
                assert len(metadata['params']) == 13 and metadata['numPrograms'] == 7
                if enabled:
                    assert metadata == json.loads((output / 'disabled/build/params.json').read_text())
                    build['parameters13_programs7_exact'] = True
                write_json(output / 'result.json', record)
            with audio_workspace() as scratch:
                probe = scratch / 'native-lifecycle38'
                probe_dependencies = output / 'probe-native.d'
                command = [str(compiler), '-std=c++17', '-O2', '-I' + str(get_include()),
                           '-MD', '-MF', str(probe_dependencies), str(PROBE), '-o', str(probe)]
                built = subprocess.run(command, capture_output=True, text=True, timeout=120)
                record['probe_build'] = dict(argv=command, returncode=built.returncode,
                                            stdout=built.stdout, stderr=built.stderr)
                built.check_returncode()
                record['probe_build']['binary_sha256'] = sha256(probe)
                assert PROBE.name in probe_dependencies.read_text() and HOST.name in probe_dependencies.read_text()
                record['probe_build']['dependency_file_sha256'] = sha256(probe_dependencies)
                for case in cases:
                    with audio_workspace() as case_scratch:
                        audio = (normal_noise(case['standard_deviation'], (case['frames'], 2),
                                              seed=case['seed']).astype('<f4')
                                 if case.get('source_kind') == 'shared-normal-noise' else factory.source(case))
                        row = dict(case=case['id'], input_sha256=factory.digest(audio), captures=[])
                        row['expected_input_sha256'] = case['generated_input_sha256']
                        record['captures'].append(row)
                        write_json(output / 'result.json', record)
                        assert row['input_sha256'] == row['expected_input_sha256'], 'Frozen input changed: ' + case['id']
                        reference = reference_meta = None
                        for role, library in libraries.items():
                            metadata_path = case_scratch / (role + '.json')
                            argv = [str(probe), str(library), '44100', '128', str(metadata_path),
                                    str(case['pitch']), str(case['formant']), case['kind'],
                                    str(case['event_callback']), str(case['end_callback']),
                                    str(case['nominal_elapsed_idle_seconds']), '0', '0']
                            result = dict(role=role, argv=argv, status='render_started')
                            row['captures'].append(result)
                            write_json(output / 'result.json', record)
                            rendered = render_float32(argv, audio, timeout=125)
                            metadata = json.loads(metadata_path.read_text())
                            result.update(status='render_completed', output_sha256=factory.digest(rendered),
                                          frames=len(rendered), controls=metadata.get('controls'),
                                          fp_environment=metadata.get('fp_environment'),
                                          metadata_status=metadata.get('status'),
                                          metadata_frames=metadata.get('frames'),
                                          metadata_callbacks=metadata.get('callbacks'),
                                          finite=bool(np.isfinite(rendered).all()),
                                          latency_samples=metadata.get('latency_samples'))
                            write_json(output / 'result.json', record)
                            assert len(rendered) == case['frames'] and result['finite']
                            assert metadata['latency_samples'] == 0 and metadata['status'] == 'completed'
                            assert metadata['rate'] == 44100 and metadata['block'] == 128
                            assert metadata['frames'] == case['frames'] and metadata['callbacks'] == case['frames'] // 128
                            assert metadata['fp_environment']['all_callback_caller_FP_preserved'] is True
                            if reference is None:
                                reference, reference_meta = rendered, metadata
                            else:
                                result['complete_pcm_bytes_exact'] = reference.tobytes() == rendered.tobytes()
                                result['controls_and_fp_exact'] = all(metadata[key] == reference_meta[key]
                                                                      for key in ('controls', 'fp_environment'))
                                if not result['complete_pcm_bytes_exact']:
                                    different = np.flatnonzero(reference.view('<u4').reshape(-1) != rendered.view('<u4').reshape(-1))
                                    result['different_interleaved_samples'] = int(len(different))
                                    result['first_different_frame'] = int(different[0] // 2)
                                    result['first_different_channel'] = int(different[0] % 2)
                                write_json(output / 'result.json', record)
                                assert result['complete_pcm_bytes_exact'] and result['controls_and_fp_exact'], case['id']
                        write_json(output / 'result.json', record)
                        print(case['id'] + ': all three complete SDK outputs exact', flush=True)
                        del audio, reference, rendered
            assert files(sources) == record['source'], 'Frozen source changed during build'
            assert files(REPO / 'framework') == record['actual_probe_framework'], 'Actual host framework changed during run'
            assert sha256(HOST) == EXPECTED[HOST], 'Actual SDK host changed during run'
            package = output / 'profile/build' / FOLDER
            validation = [sys.executable, str(sdk / 'scripts/validate.py'), str(package),
                          '--params', str(output / 'profile/build/params.json'), '--strict']
            checked = subprocess.run(validation, capture_output=True, text=True, timeout=120)
            record['package_validation'] = dict(argv=validation, returncode=checked.returncode,
                                                stdout=checked.stdout, stderr=checked.stderr)
            checked.check_returncode()
            package_command = [sys.executable, str(sdk / 'scripts/package.py'), str(output / 'profile')]
            packaged = subprocess.run(package_command, capture_output=True, text=True, timeout=120)
            record['package_build'] = dict(argv=package_command, returncode=packaged.returncode,
                                           stdout=packaged.stdout, stderr=packaged.stderr)
            packaged.check_returncode()
            record['approved_skin_files_unchanged'] = (
                files(package / 'Plugin Skins') == files(REPO / 'plugins/VoxShift/skins'))
            assert record['approved_skin_files_unchanged'], 'Diagnostic unexpectedly changed the approved skin'
            record['package_files'] = files(package)
            record['package_archives'] = files(output / 'profile/dist')
            record['status'] = 'all17_complete_outputs_exact_native_arm32_arm64_and_complete_package_prepared'
    except BaseException as error:
        record.update(status='failure_retained', error=repr(error))
        raise
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        if sdk is not None and sdk.exists():
            shutil.rmtree(sdk)
        record.update(ended_unix=time.time(), owned_sdk_removed=sdk is not None and not sdk.exists(),
                      compiler_cache_removed=cache is not None and not cache.exists(),
                      retained_artifact_reason='Exact separately prepared diagnostic package, source and build evidence pending reviewed MPC trial; no install has occurred')
        write_json(output / 'result.json', record)


if __name__ == '__main__':
    main()
