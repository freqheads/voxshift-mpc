"""VoxShift practical35 native output-oracle preparation; no device entrypoint."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import os
import platform
import sys
import time

import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import stereo, time_axis, tone
from dsp_lab.waveform import stats
from dsp_lab.workspace import audio_workspace, run_case

HERE = Path(__file__).resolve().parent
REPO = Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')
PACING = Path('/private/tmp/voxshift-practical35-pacing')
CADENCE = PACING / 'src/dsp_lab/include/dsp_lab/callback_cadence.hpp'
HOSTS = PACING / 'src/dsp_lab/hosts.py'
RATE, BLOCK = 44100, 128
PIN = 'f3918c06f135b2a4a621f492a584627b6115c55f'
PLAN = HERE / 'plan35-f391.json'
COMPILER = Path('/private/tmp/voxshift-interleave30-published-env/bin/c++')
BUILDS = {'reference': Path('/private/tmp/voxshift-snapshot32-sdk-preparation/build32.json'),
          'candidate': Path('/private/tmp/voxshift-blocked34-sdk-successor/build34.json')}


def ident(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def digest(audio):
    return hashlib.sha256(memoryview(np.ascontiguousarray(audio, dtype='<f4')).cast('B')).hexdigest()


def aligned(seconds):
    return math.ceil(seconds * RATE / BLOCK) * BLOCK


def declarations():
    cases = []
    def add(name, hz=220., pitch=-12, formant=12, before=0, zero=0, after=2,
            kind='none', gap=0):
        pre, zeros, post = aligned(before), aligned(zero), aligned(after)
        cases.append({'id': name, 'hz': hz, 'pitch': pitch, 'formant': formant,
                      'kind': kind, 'nominal_pre_seconds': before,
                      'nominal_zero_seconds': zero, 'nominal_post_seconds': after,
                      'nominal_elapsed_idle_seconds': gap,
                      'pre_frames': pre, 'zero_frames': zeros, 'post_frames': post,
                      'frames': pre + zeros + post,
                      'event_callback': pre // BLOCK if kind != 'none' else 0,
                      'end_callback': (pre + zeros) // BLOCK if kind == 'transport' else 0,
                      'controls': {'Output': 0, 'Pitch': pitch, 'Formant': formant,
                                   'Link': 0, 'Mode': 0, 'Drive': 0, 'Mix': 100, 'Bypass': 0}})
    for number in range(6):
        add(f'primary-fresh-{number + 1}')
    add('primary-continuous20', after=20)
    for seconds in (1, 60):
        add(f'primary-silence{seconds}', before=2, zero=seconds, after=2)
    add('primary-transport-false1', before=2, zero=1, after=2, kind='transport')
    for seconds in (1, 60):
        add(f'primary-idle{seconds}', before=2, after=2, kind='idle', gap=seconds)
    add('primary-mains-resume1', before=2, after=20, kind='suspend', gap=1)
    add('secondary-continuous20', hz=110.5, pitch=12, formant=-12, after=20)
    add('secondary-silence60', hz=110.5, pitch=12, formant=-12, before=2, zero=60, after=2)
    assert len(cases) == 15
    return cases


def source(case):
    """Original rich diagnostic transfer, new explicitly declared envelopes."""
    axis = time_axis(RATE, case['frames'])
    left = np.zeros(case['frames'], dtype=np.float64)
    for harmonic in range(1, min(96, int(18000. / case['hz'])) + 1):
        frequency = harmonic * case['hz']
        weight = (.05 + np.exp(-.5 * ((frequency - 800.) / 170.) ** 2)
                  + .65 * np.exp(-.5 * ((frequency - 1600.) / 240.) ** 2)
                  + .4 * np.exp(-.5 * ((frequency - 3200.) / 400.) ** 2)) / harmonic
        left += tone(axis, frequency, .13 * weight)
    if case['zero_frames']:
        left[case['pre_frames']:case['pre_frames'] + case['zero_frames']] = 0
    audio = stereo(left, .7 * left).astype('<f4')
    if audio.shape != (case['frames'], 2) or not np.isfinite(audio).all() or np.max(np.abs(audio)) > 1:
        raise ValueError('Declared synthetic input domain failed')
    return audio


def current_libraries():
    result = {}
    for role, path in BUILDS.items():
        value = json.loads(path.read_text())
        project = value['candidate32' if role == 'reference' else 'candidate34']
        artifacts = {}
        for relative, expected in project['binaries'].items():
            item = Path(project['path']) / relative
            if sha256(item) != expected:
                raise ValueError('Existing qualified library changed')
            artifacts['native' if relative.endswith('.dylib') else 'arm64'] = ident(item)
        result[role] = {'build': ident(path), 'source14': project['source14'],
                        'definitions28': project['definitions'], 'artifacts': artifacts}
    assert all(len(row['source14']) == 14 and len(row['definitions28']) == 28 for row in result.values())
    return result


def prepare(args):
    if PLAN.exists():
        raise FileExistsError(PLAN)
    expected = {'package': 'freqheads-dsp-lab', 'version': '1.2.0.dev32', 'source_commit': PIN}
    runtime_path = Path('/private/tmp/voxshift-blocked34-sdk-successor/runtime32-binding.json')
    runtime = json.loads(runtime_path.read_text())
    if toolchain() != expected or runtime['package'] != expected or Path(sys.prefix).resolve() != Path(runtime['environment']).resolve():
        raise ValueError('Actual f391 successor environment required; got ' + json.dumps(toolchain()))
    if ident(runtime['direct_url']['path']) != runtime['direct_url'] or get_include().resolve() != Path(runtime['include']).resolve():
        raise ValueError('Installed f391 dist metadata/include differs')
    validation = Path(args.shared_validation).resolve(strict=True)
    validated = json.loads(validation.read_text())
    if validated.get('pass') is not True or validated.get('header') != ident(CADENCE):
        raise ValueError('Completed exact shared cadence validation required')
    transport_validation = Path(args.transport_validation).resolve(strict=True)
    transport_proof = json.loads(transport_validation.read_text())
    if transport_proof.get('pass') is not True or transport_proof.get('hosts') != ident(HOSTS):
        raise ValueError('Completed exact shared timeout transport validation required')
    host_module = importlib.util.spec_from_file_location('practical35_shared_hosts_signature', HOSTS)
    module = importlib.util.module_from_spec(host_module)
    host_module.loader.exec_module(module)
    import inspect
    if 'timeout' not in inspect.signature(module.render_float32).parameters:
        raise ValueError('Reviewed shared timeout API required')
    cases = declarations()
    for case in cases:
        audio = source(case)
        case['generated_input_sha256'] = digest(audio)
        case['actual_processed_seconds'] = case['frames'] / RATE
        del audio
    shared = {'header': ident(CADENCE), 'hosts_module': ident(HOSTS),
              'validation': ident(validation), 'transport_validation': ident(transport_validation),
              'installed_runtime_binding': ident(runtime_path), 'installed_direct_url': runtime['direct_url'],
              'base_runtime': PIN,
              'development_tool_scope': 'Frozen local-development cadence header and hosts timeout module; explicitly separate from the published runtime32 library implementations. Not a published shared-tool promotion.'}
    inputs = [Path(__file__), HERE / 'lifecycle35_probe.cpp', COMPILER,
              REPO / 'scripts/host-sim/host_sim.cpp',
              *sorted((REPO / 'framework').rglob('*.h')),
              get_include() / 'dsp_lab/benchmark.hpp',
              Path(__import__('dsp_lab.workspace', fromlist=['']).__file__),
              Path(__import__('dsp_lab.provenance', fromlist=['']).__file__),
              Path(__import__('dsp_lab.signals', fromlist=['']).__file__)]
    value = {'schema': 'voxshift-practical35-recovery-diagnostic-plan-v1',
             'status': 'native_preparation_only_device_requires_root_release',
             'rate': RATE, 'block': BLOCK, 'cost_deadline_seconds': BLOCK / RATE,
             'cadence_period_nanoseconds_ceil': math.ceil(1.e9 * BLOCK / RATE),
             'timing_policy': 'Every full in-place processReplacing uses measure_batch(callback,0,1); all cold and transition rows remain. No fitted timer overhead. API/setup costs and cadence arrival/finish deadlines are separate.',
             'failure_policy': 'Continue every declared cell despite deadline misses. Abort on crash/nonfinite/control/FP/own-output failure or declared time budget; retain failure evidence without retry.',
             'source_and_tool_files': [ident(path) for path in inputs], 'shared': shared,
             'toolchain': toolchain(), 'libraries': current_libraries(), 'cases': cases,
             'native': {'own_replays_per_role_case': 2, 'paced': False,
                        'elapsed_idles': False, 'capture_timeout_seconds': 120,
                        'whole_study_budget_seconds': 900,
                        'scope': 'Unpaced output-oracle preparation only; skipped elapsed waits are not elapsed-idle or device CPU evidence.'},
             'prospective_device': {'role_cells': 30, 'own_extra_replays': 0,
                 'nominal_paced_elapsed_seconds_both_roles': 564,
                 'hard_whole_window_seconds': 900, 'paced': True, 'elapsed_idles': True,
                 'transport': 'Existing SDK VerifiedRemote only after separate root release and fresh device ACKs; no device entrypoint in this driver.'},
             'alignment': 'Each nominal processed segment is rounded upward to complete128-frame callbacks. Exact frame counts/actual durations are recorded; no onset is shortened. Idle wall durations are separate from processed frames.',
             'scope': 'Synthetic SDK standalone lifecycle diagnostic, not hardware xrun/audible/actual app Stop/Play or physical latency. No private audio, plugin edits, install, device or Git operation.'}
    write_json(PLAN, value)
    print(json.dumps({'plan': str(PLAN), 'cases_per_role': len(cases), 'native_observations': 60}))


def verify_plan():
    plan = json.loads(PLAN.read_text())
    for row in [*plan['source_and_tool_files'], plan['shared']['header'], plan['shared']['hosts_module'], plan['shared']['validation'], plan['shared']['transport_validation'], plan['shared']['installed_runtime_binding'], plan['shared']['installed_direct_url']]:
        if ident(row['path']) != row:
            raise ValueError('Practical35 source/tool binding changed')
    if plan['libraries'] != current_libraries() or plan['toolchain'] != toolchain():
        raise ValueError('Practical35 library/runtime origins changed')
    if plan['toolchain'] != {'package': 'freqheads-dsp-lab', 'version': '1.2.0.dev32', 'source_commit': PIN}:
        raise ValueError('Use existing f391 successor environment; got ' + json.dumps(toolchain()))
    return plan


def native(args):
    if not args.root_authorized_native or platform.system() != 'Darwin':
        raise ValueError('Root-authorized local Mac native preflight required')
    plan = verify_plan()
    out = HERE / 'native35'
    out.mkdir(exist_ok=False)
    report = {'schema': 'voxshift-practical35-native-output-oracle-report-v1',
              'status': 'running', 'plan': ident(PLAN), 'started_unix': time.time(),
              'cases': [], 'deadline_misses_abort': False, 'audio_retained': False,
              'scope': plan['native']['scope']}
    write_json(out / 'summary.json', report)
    spec = importlib.util.spec_from_file_location('practical35_shared_hosts', plan['shared']['hosts_module']['path'])
    hosts = importlib.util.module_from_spec(spec);spec.loader.exec_module(hosts)
    scratch_path = None
    try:
        with audio_workspace() as scratch:
            scratch_path = scratch
            binary = scratch / 'lifecycle35-native'
            dependency = scratch / 'lifecycle35-native.d'
            command = [str(COMPILER), '-std=c++17', '-O2',
                       '-I' + str(CADENCE.parent.parent), '-I' + str(get_include()),
                       '-MD', '-MF', str(dependency), str(HERE / 'lifecycle35_probe.cpp'), '-o', str(binary)]
            build = run_case(command, capture_output=True, text=True, timeout=120)
            build_record = {'argv': command, 'actual_args': list(build.args), 'returncode': build.returncode,
                            'stdout': build.stdout, 'stderr': build.stderr,
                            'finalized_after_build_workspace_cleanup': True}
            if binary.exists():build_record['binary'] = ident(binary)
            if dependency.exists():
                (out / 'native-dependencies.d').write_text(dependency.read_text())
                build_record['dependency'] = ident(out / 'native-dependencies.d')
            write_json(out / 'build.json', build_record);build.check_returncode()
            report['build'] = ident(out / 'build.json')
            for case in plan['cases']:
                audio = source(case)
                if digest(audio) != case['generated_input_sha256']:
                    raise ValueError('Declared synthetic bytes changed')
                for role in ('reference', 'candidate'):
                    verify_plan()
                    outputs, observations, hashes = [], [], []
                    for replay in range(2):
                        if time.time() - report['started_unix'] >= plan['native']['whole_study_budget_seconds']:
                            raise TimeoutError('Native whole-study time budget exhausted')
                        metadata = out / f'{case["id"]}-{role}-own{replay}.json'
                        argv = [str(binary), plan['libraries'][role]['artifacts']['native']['path'],
                                str(RATE), str(BLOCK), str(metadata), str(case['pitch']), str(case['formant']),
                                case['kind'], str(case['event_callback']), str(case['end_callback']),
                                str(case['nominal_elapsed_idle_seconds']), '0', '0']
                        result = hosts.render_float32(argv, audio, timeout=plan['native']['capture_timeout_seconds'])
                        observation = json.loads(metadata.read_text())
                        if (observation['status'] != 'completed' or observation['rate'] != RATE
                            or observation['block'] != BLOCK or observation['frames'] != len(audio)
                            or observation['paced'] or observation['elapsed_idles_enabled']
                            or not observation['in_place'] or not observation['fp_environment']['all_callback_caller_FP_preserved']):
                            raise ValueError('Native lifecycle observation contract failed')
                        outputs.append(result);observations.append(observation);hashes.append(digest(result))
                        report['active_capture'] = {'case': case['id'], 'role': role, 'replay': replay,
                                                    'argv': argv, 'metadata': ident(metadata),
                                                    'output_sha256': hashes[-1]}
                        write_json(out / 'summary.json', report)
                    if not np.array_equal(outputs[0].view(np.uint32), outputs[1].view(np.uint32)):
                        raise ValueError('Own complete output replay mismatch')
                    raw = np.asarray(observations[0]['rows'], dtype=np.float64)
                    timing_summaries = []
                    for observed in observations:
                        values = np.asarray(observed['rows'], dtype=np.float64)
                        timing_summaries.append({'callback_count': len(values),
                            'cost_misses': int(np.count_nonzero(values[:, 11])),
                            'maximum_cost_seconds': float(values[:, 0].max())})
                    row = {'case': case, 'role': role, 'own_output_exact': True,
                           'output_sha256': hashes[0], 'raw_output_stats_unfitted': stats(outputs[0]),
                           'metadata': [ident(out / f'{case["id"]}-{role}-own{i}.json') for i in range(2)],
                           'callback_count_each': len(raw), 'unpaced_timing_by_replay': timing_summaries,
                           'paced_or_elapsed_idle_claim': False}
                    report['cases'].append(row);write_json(out / 'summary.json', report)
                    del outputs, observations, raw
                del audio
            report['source_and_libraries_unchanged'] = verify_plan() == plan
            report['status'] = 'completed_native_output_oracles_no_elapsed_or_device_admission'
            report['qualified_role_cases'] = len(report['cases'])
            report['capture_count'] = len(report['cases']) * 2
            report['native_binary_sha256_before_cleanup'] = sha256(binary)
    except BaseException as error:
        report.update(status='aborted_hard_failure_retained', error_type=type(error).__name__, error=str(error))
        raise
    finally:
        report.update(ended_unix=time.time(), owned_scratch_removed=scratch_path is None or not scratch_path.exists(),
                      native_binary_removed_after_scalar_retention=scratch_path is None or not scratch_path.exists())
        write_json(out / 'summary.json', report)
    print(json.dumps({'status': report['status'], 'role_cases': len(report['cases']),
                      'captures': report['capture_count'], 'scratch_removed': report['owned_scratch_removed']}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    prep = commands.add_parser('prepare');prep.add_argument('--shared-validation', required=True);prep.add_argument('--transport-validation', required=True)
    run = commands.add_parser('native');run.add_argument('--root-authorized-native', action='store_true')
    arguments = parser.parse_args()
    prepare(arguments) if arguments.command == 'prepare' else native(arguments)
