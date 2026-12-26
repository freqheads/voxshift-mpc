"""Explicit development-source test of DSP Lab prepared YIN inputs in VoxShift.

This separate candidate keeps synchronous pitch publication. The existing
pinned package supplies build/host/workspace APIs and all other shared headers;
one explicit, hashed development header supplies the new optional kernel API.
No dependency fallback, vendoring, production pin/default or device mutation.
"""
from pathlib import Path
import argparse
import contextlib
import importlib.util
import json
import os
import shutil
import subprocess
import time

import numpy as np
from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import normal_noise
from dsp_lab.workspace import audio_workspace

REPO = Path(__file__).resolve().parents[3]
OLD = Path('/private/tmp/voxshift-blocked34-sdk-successor')
FIXTURES = Path('/private/tmp/voxshift-practical35-recovery')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--header', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--default-route', action='store_true', help='Matched reference using same header with ordinary prepare')
    args = parser.parse_args()
    header = args.header.resolve(strict=True)
    assert 'prepareWithPreparedInputs(' in header.read_text()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    assert toolchain()['source_commit'] == '8ab2dd68f2c4a01ec5f209355d6c2ea31759b7ec'
    controls = json.loads((OLD / 'build34.json').read_text())['candidate34']['definitions']
    assert len(controls) == 28
    flags = ['-D' + key + '=' + str(value) for key, value in controls.items()]
    source = output / 'src'
    shutil.copytree(REPO / 'plugins/VoxShift/src', source)
    policy = source / 'VoxShiftRuntimePolicy.h'
    text = policy.read_text()
    before = '#include <dsp_lab/runtime_blocked_yin.hpp>'
    assert text.count(before) == 1
    policy.write_text(text.replace(before, '#include "' + header.as_posix() + '"'))
    tracker = source / 'AdaptiveVoiceTracker.h'
    text = tracker.read_text()
    assert text.count('fullRange_.prepare(y);') == 1
    if not args.default_route:
        tracker.write_text(text.replace('fullRange_.prepare(y);', 'fullRange_.prepareWithPreparedInputs(y);'))
    shutil.copyfile(REPO / 'plugins/VoxShift/plugin.json', output / 'plugin.json')
    sdk = output / 'sdk'
    shutil.copytree(OLD / 'sdk/candidate34', sdk, symlinks=True)
    os.utime(sdk / '.sdk-tools/host_sim', None)
    dependencies = output / 'dependencies'
    dependencies.mkdir()
    arguments = [str(output), '--target', 'arm64', '--toolchain', 'zig', '--native-toolchain', 'system',
                 '--zig', '/private/tmp/voxshift-interleave30-published-env/bin/python',
                 '--no-presets', '--no-ui', '--no-validate', '--verbose']
    target_flags = {target: ['-MD', '-MF', str(dependencies / (target + '.d'))] for target in ('native', 'arm64')}
    plan = json.loads((FIXTURES / 'plan35-f391.json').read_text())
    spec = importlib.util.spec_from_file_location('prepared37_frozen_fixture', FIXTURES / 'practical35.py')
    factory = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(factory)
    cases = list(plan['cases'])
    for name, pitch, formant, seed in (('guard-noise-primary', -12, 12, 36023), ('guard-noise-secondary', 12, -12, 36024)):
        case = dict(cases[0])
        case.update(id=name, pitch=pitch, formant=formant, source_kind='shared-normal-noise', seed=seed, standard_deviation=.05)
        cases.append(case)
    record = dict(schema='voxshift-prepared-inputs37-complete-consumer-v1', status='prepared_before_build_or_output',
        started_unix=time.time(), driver_sha256=sha256(__file__), tools=toolchain(),
        shared_development_header=dict(path=str(header), sha256=sha256(header)),
        source={p.name: sha256(p) for p in sorted(source.iterdir()) if p.is_file()},
        selected_route='default' if args.default_route else 'prepared',
        source_transformation='Explicit shared blocked header include; AdaptiveVoiceTracker ' + ('prepare default' if args.default_route else 'prepareWithPreparedInputs') + '; hybrid flag stays0',
        definitions=controls, flags=flags, arguments=arguments, target_flags=target_flags,
        fixture_plan_sha256=sha256(FIXTURES / 'plan35-f391.json'), fixture_source_sha256=sha256(FIXTURES / 'practical35.py'),
        declared_cases=cases, captures=[], policy=dict(rate=44100, block=128, all_frames=True,
        complete_pcm_exact=True, controls_and_fp_exact=True, fit='none', timing='not scored', private_audio=False,
        scope='Development native/A55 build and Mac full SDK output preservation only; no CPU admission or default/pin/install change'))
    write_json(output / 'plan.json', record)
    cache = None
    keys = ('PATH', 'ZIG_GLOBAL_CACHE_DIR', 'ZIG_LOCAL_CACHE_DIR', 'PIP_NO_INDEX')
    previous = {key: os.environ.get(key) for key in keys}
    try:
        with audio_workspace() as cache:
            os.environ.update(ZIG_GLOBAL_CACHE_DIR=str(cache / 'global'), ZIG_LOCAL_CACHE_DIR=str(cache / 'local'), PIP_NO_INDEX='1',
                PATH='/private/tmp/voxshift-interleave30-published-env/bin' + os.pathsep + os.environ.get('PATH', ''))
            with (output / 'build.log').open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                code = run_mpc_build(sdk, arguments, extra_flags=flags, target_flags=target_flags)
            record['build_returncode'] = code
            assert code == 0
            libraries = dict(baseline=OLD / 'projects34/candidate34/build/native/voxshift.dylib',
                             prepared=output / 'build/native/voxshift.dylib')
            record['libraries'] = {role: dict(path=str(path), sha256=sha256(path)) for role, path in libraries.items()}
            record['arm64'] = dict(path=str(output / 'build/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so'),
                                  sha256=sha256(output / 'build/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so'))
            metadata = json.loads((output / 'build/params.json').read_text())
            baseline_metadata = json.loads((OLD / 'projects34/candidate34/build/params.json').read_text())
            assert metadata == baseline_metadata and len(metadata['params']) == 13 and metadata['numPrograms'] == 7
            record['parameters13_programs7_exact'] = True
            record['dependency_proof'] = {}
            for target in target_flags:
                dependency = dependencies / (target + '.d')
                text = dependency.read_text()
                assert str(header) in text and str(source / 'AdaptiveVoiceTracker.h') in text
                record['dependency_proof'][target] = dict(sha256=sha256(dependency), explicit_development_header=True)
            write_json(output / 'execution-binding.json', record)
            with audio_workspace() as scratch:
                probe = scratch / 'native-lifecycle'
                command = ['/private/tmp/dsp-lab-magnitude25-tools/c++', '-std=c++17', '-O2',
                           '-I' + str(get_include()), str(FIXTURES / 'lifecycle35_probe.cpp'), '-o', str(probe)]
                built = subprocess.run(command, capture_output=True, text=True, timeout=120)
                record['probe_build'] = dict(argv=command, returncode=built.returncode, stdout=built.stdout, stderr=built.stderr)
                built.check_returncode()
                record['probe_build']['binary_sha256'] = sha256(probe)
                for case in cases:
                    with audio_workspace() as case_scratch:
                        audio = (normal_noise(case['standard_deviation'], (case['frames'], 2), seed=case['seed']).astype('<f4')
                                 if case.get('source_kind') == 'shared-normal-noise' else factory.source(case))
                        if case.get('source_kind') != 'shared-normal-noise':
                            assert factory.digest(audio) == case['generated_input_sha256']
                        row = dict(case=case['id'], input_sha256=factory.digest(audio), captures=[])
                        reference = reference_meta = None
                        for role, library in libraries.items():
                            meta_path = case_scratch / (role + '.json')
                            argv = [str(probe), str(library), '44100', '128', str(meta_path), str(case['pitch']), str(case['formant']),
                                    case['kind'], str(case['event_callback']), str(case['end_callback']), str(case['nominal_elapsed_idle_seconds']), '0', '0']
                            rendered = render_float32(argv, audio, timeout=125)
                            meta = json.loads(meta_path.read_text())
                            assert len(rendered) == case['frames'] and np.isfinite(rendered).all() and meta['latency_samples'] == 0
                            result = dict(role=role, argv=argv, output_sha256=factory.digest(rendered), frames=len(rendered),
                                          controls=meta['controls'], fp_environment=meta['fp_environment'])
                            if reference is None:
                                reference, reference_meta = rendered, meta
                            else:
                                result['complete_pcm_bytes_exact'] = reference.tobytes() == rendered.tobytes()
                                result['controls_and_fp_exact'] = all(meta[key] == reference_meta[key] for key in ('controls', 'fp_environment'))
                                assert result['complete_pcm_bytes_exact'] and result['controls_and_fp_exact'], case['id']
                            row['captures'].append(result)
                        record['captures'].append(row)
                        write_json(output / 'result.json', record)
                        print(case['id'] + ' complete SDK output exact', flush=True)
                        del audio, reference, rendered
            assert sha256(header) == record['shared_development_header']['sha256']
            record['status'] = 'all17_complete_sdk_outputs_exact_native_and_a55_built'
    except BaseException as error:
        record.update(status='failure_retained', error=repr(error))
        raise
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(sdk)
        record.update(ended_unix=time.time(), owned_sdk_view_removed=not sdk.exists(), compiler_cache_removed=cache is not None and not cache.exists(),
            active_binary_retention='Native and A55 candidate binaries retained only for the next bounded CPU diagnostic; source/metrics retained separately')
        write_json(output / 'result.json', record)


if __name__ == '__main__':
    main()
