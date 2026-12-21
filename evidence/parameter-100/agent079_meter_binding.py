"""Four prospectively frozen native auxiliary-meter cases; no reference hosting.

The existing concept-test loader/process/chunk helpers own the native lifecycle
and audio ABI. This file owns only VoxShift meter cases and their interpretation.
"""
from datetime import datetime, timezone
import ctypes as C
import json
from pathlib import Path
import shutil
import sys
import traceback

import numpy as np
from scipy.io import wavfile
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import time_axis, tone, stereo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
sys.path.insert(0, str(ROOT / 'mpc-skin/tests'))
import parameter100 as core
from candidate_host import DEFAULTS, PARAMETERS
import test_concept_ui as native

EVIDENCE = ROOT / 'evidence/parameter-100'
PLAN = EVIDENCE / 'agent079-prospective-plan.json'
RUN = Path('/private/tmp/voxshift-p100-runs/agent079-meters-001')
RATE, BLOCK = 48000, 128
PRE, BODY, TAIL, EXTRA = 12000, 96000, 48000, 96000
FRAMES = PRE + BODY + TAIL + EXTRA
MID = PRE + BODY // 2
CASES = [('left-only', .5, 0., False), ('right-only', 0., .5, False),
         ('asymmetric', .5, .125, False), ('asymmetric-meter-writes', .5, .125, True)]


def normalized_peak(value):
    return 0. if value <= .001 else min(1., max(0., (20 * np.log10(value) + 60) / 60))


def schedule():
    # Both asymmetric cases intentionally share every short block/segment edge.
    edges = sorted(set(range(0, FRAMES, BLOCK)) | {0, PRE, MID, PRE + BODY, PRE + BODY + TAIL, FRAMES})
    return list(zip(edges[:-1], edges[1:]))


def prepare():
    if PLAN.exists() or RUN.exists():
        raise FileExistsError('Never replace a prior plan or retained case directory')
    build_path = EVIDENCE / 'agent011-tracker-build.json'
    build = core.read(build_path)
    records = core._build_records(build)
    policy = core.read(EVIDENCE / 'protocol-v2.json')
    guard_plan = {'native_binary': build['binary'], 'source_records': [],
                  'capture_storage_root': str(RUN.parent), 'policy': policy}
    core._guard(guard_plan, RUN.parent, 8 * FRAMES * 8 + 1048576)
    RUN.mkdir()
    rows = []
    unit = tone(time_axis(RATE, BODY), 997., 1.)
    for name, left, right, writes in CASES:
        source = np.zeros((FRAMES, 2), dtype=np.float32)
        source[PRE:PRE + BODY] = stereo(unit * left, unit * right)
        path = RUN / (name + '-input.wav')
        wavfile.write(path, RATE, source)
        rows.append({'id': name, 'amplitudes_left_right': [left, right],
                     'manual_meter_writes': writes, 'input': core.record(path)})
    methods = [Path(__file__), Path(native.__file__), ROOT / 'comparison/candidate_host.py',
               Path(core.__file__)]
    plan = {
        'schema': 'voxshift-p100-native-meter-plan-v1',
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'objective': 'Actual native auxiliary-meter metadata/state/channel binding, -60..0 dB normalized peak contract, approximately 30 Hz notification cadence, 250 ms amplitude release, and meter-write audio independence. No DSP/reference match, pixel preview, listening or hardware claim.',
        'execution_authorization': 'No plugin loading before root authorizes this exact plan SHA256.',
        'build': core.record(build_path), 'build_records': records,
        'native_binary': build['binary'],
        'runtime': core.record(EVIDENCE / 'runtime-attestation.json'),
        'runtime_python': sys.executable, 'runtime_dsp_lab': toolchain(),
        'protocol': core.record(EVIDENCE / 'protocol-v2.json'),
        'source_records': [core.record(p) for p in methods],
        'policy': {'retention': policy['retention']},
        'capture_storage_root': str(RUN.parent), 'retained_directory': str(RUN),
        'sample_rate': RATE, 'maximum_block_frames': BLOCK,
        'segments': {'preroll_frames': PRE, 'body_frames': BODY, 'usual_tail_frames': TAIL,
                     'additional_fixed_tail_frames': EXTRA,
                     'extra_tail_reason': 'Prospectively fixed two seconds on all four cases to observe meter release to floor; no result-dependent extension.'},
        'block_schedule': schedule(), 'source_body_frequency_hz': 997.,
        'controls': DEFAULTS, 'program': 0,
        'lifecycle': 'Fresh native.loaded instance per case, existing double-open/prepare/program-zero/resume helper; explicitly set all eight neutral sonic controls before processing; no warmup discarded; no latency compensation or normalization. Existing native.process helper per scheduled block.',
        'meter_writes': {'before_frame_0': {'8': .123456, '9': .987654},
                         'before_frame_60000': {'8': .912345, '9': .234567},
                         'scope': 'Only asymmetric-meter-writes; both asymmetric inputs and all block boundaries identical.'},
        'timestamp_policy': 'Notification callback provides no native sample timestamp. Annotate every callback with consumed-frame interval [block_start+1,block_stop]; no invented exact callback time. Midpoint estimates and interval uncertainty retained.',
        'acceptance': {
            'native_metadata': '11 parameters, 7 programs, names/order from existing adapter; sonic indices 0..7 automatable, auxiliary 8/9/10 not automatable.',
            'state': 'All eight explicit neutral controls, preset normalized zero and program zero retained across manual writes and entire stream; pre/mid write meter readbacks within 1e-6 of requested values.',
            'notifications': 'After setup, exactly floor(total_frames/1600)=157 callbacks per meter; no callback to 0..7 or 10; each adjacent callback interval must admit 1600 frames; paired L/R callbacks share interval.',
            'static': 'Every meter event wholly within final 0.5 s of source body differs <=0.001 normalized from the -60..0 dB mapping of that channel measured stable output peak. Silent channel equals zero; left-only/right-only and asymmetric ordering bind channels.',
            'release': 'After each channel actual last nonzero output frame, use all positive meter events with normalized value >=0.02 wholly in silence. First/last values give unfitted amplitude-release tau and conservative time-interval tau bounds; the entire interval must lie within [0.247,0.253] seconds. Final meter readback/cache zero. Silent channels release not applicable.',
            'meter_write_audio_peak_delta': 1e-7,
            'meter_write_audio_extra': 'Also report exact sample equality and output file hashes; both asymmetric cases use identical boundaries.'},
        'cases': rows, 'planned_retained_audio_outputs': 4,
        'planned_input_plus_output_bytes': 8 * FRAMES * 8 + 8 * 64,
        'failure_policy': 'Preserve every input, accessible partial output, trace and failed report. No retry, overwrite, adaptive source/threshold change or deletion.',
        'plugin_host_loads': 0, 'audio_renders': 0,
    }
    write_json(PLAN, plan)
    print(json.dumps({'plan': core.record(PLAN), 'driver': core.record(Path(__file__)),
                      'retained_directory': str(RUN), 'plugin_host_loads': 0}, indent=2))


def snapshot(effect, dispatch):
    e = effect.contents
    parameters = []
    for index in range(e.numParams):
        item = {'index': index, 'normalized': float(e.getParameter(effect, index)),
                'automatable': int(dispatch(26, index=index))}
        for key, opcode in [('name', 8), ('display', 7), ('unit', 6)]:
            value = C.create_string_buffer(128)
            dispatch(opcode, index=index, ptr=C.cast(value, C.c_void_p))
            item[key] = value.value.decode()
        parameters.append(item)
    return {'num_parameters': e.numParams, 'num_programs': e.numPrograms,
            'program': int(dispatch(3)), 'reported_latency_samples': e.initialDelay,
            'parameters': parameters}


def meter_write(effect, dispatch, values, frame):
    before = snapshot(effect, dispatch)
    before_chunk = native.chunk(dispatch)
    for index, value in values.items():
        effect.contents.setParameter(effect, index, value)
    after = snapshot(effect, dispatch)
    after_chunk = native.chunk(dispatch)
    protected = list(range(8)) + [10]
    return {'frame_boundary': frame, 'requested': values, 'before': before, 'after': after,
            'before_state_bytes': len(before_chunk), 'after_state_bytes': len(after_chunk),
            'state_bytes_changed': before_chunk != after_chunk,
            'protected_control_state_unchanged': before['program'] == after['program'] and all(
                before['parameters'][i]['normalized'] == after['parameters'][i]['normalized'] for i in protected),
            'write_readback_pass': all(abs(after['parameters'][i]['normalized'] - value) <= 1e-6
                                       for i, value in values.items())}


def analyze(output, trace, initial, final, writes):
    stable = output[PRE + BODY - RATE // 2:PRE + BODY]
    peaks = np.max(np.abs(stable), axis=0).astype(float)
    channels = []
    for channel, parameter in enumerate((8, 9)):
        events = [x for x in trace if x['parameter'] == parameter]
        static = [x for x in events if x['consumed_frames_interval'][0] >= PRE + BODY - RATE // 2
                  and x['consumed_frames_interval'][1] <= PRE + BODY]
        expected = normalized_peak(peaks[channel])
        error = max(abs(x['normalized'] - expected) for x in static)
        nonzero = np.flatnonzero(output[:, channel] != 0)
        last = int(nonzero[-1]) if len(nonzero) else None
        release = [x for x in events if last is not None and x['consumed_frames_interval'][0] > last + 1
                   and x['normalized'] >= .02]
        decay = {'applicable': bool(len(nonzero)), 'last_nonzero_output_sample_index': last}
        if len(release) >= 2:
            first, end = release[0], release[-1]
            log_ratio = (first['normalized'] - end['normalized']) * 60 * np.log(10) / 20
            lo = (end['consumed_frames_interval'][0] - first['consumed_frames_interval'][1]) / RATE / log_ratio
            hi = (end['consumed_frames_interval'][1] - first['consumed_frames_interval'][0]) / RATE / log_ratio
            decay.update(events=len(release), first=first, last=end, tau_seconds_midpoint=(lo + hi) / 2,
                         tau_seconds_interval=[lo, hi], pass_release=.247 <= lo <= hi <= .253)
        elif len(nonzero):
            decay.update(events=len(release), pass_release=False)
        cadence = all(b['consumed_frames_interval'][0] - a['consumed_frames_interval'][1] <= 1600 <=
                      b['consumed_frames_interval'][1] - a['consumed_frames_interval'][0]
                      for a, b in zip(events, events[1:]))
        channels.append({'parameter': parameter, 'stable_output_peak': peaks[channel],
                         'expected_normalized_peak': expected, 'static_events': len(static),
                         'static_normalized_max_error': error, 'static_pass': error <= .001,
                         'notification_count': len(events), 'cadence_admits_1600_frames': cadence,
                         'notification_count_pass': len(events) == FRAMES // 1600,
                         'release': decay, 'final_meter_zero': final['parameters'][parameter]['normalized'] == 0.})
    expected_names = [x[0] for x in PARAMETERS] + ['Output Meter L', 'Output Meter R', 'Preset']
    metadata = initial['num_parameters'] == 11 and initial['num_programs'] == 7 and all(
        x['name'] == expected_names[x['index']] and x['automatable'] == int(x['index'] < 8)
        for x in initial['parameters'])
    protected = list(range(8)) + [10]
    expected_controls = [(DEFAULTS[name] - low) / (high - low) for name, low, high in PARAMETERS] + [0.]
    state = initial['program'] == final['program'] == 0 and all(
        abs(initial['parameters'][i]['normalized'] - expected) <= 1e-6 and
        initial['parameters'][i]['normalized'] == final['parameters'][i]['normalized']
        for i, expected in zip(protected, expected_controls))
    telemetry = set(x['parameter'] for x in trace) == {8, 9}
    paired = all(a['parameter'] == 8 and b['parameter'] == 9 and
                 a['consumed_frames_interval'] == b['consumed_frames_interval']
                 for a, b in zip(trace[::2], trace[1::2]))
    passed = metadata and state and telemetry and paired and all(
        c['static_pass'] and c['notification_count_pass'] and c['cadence_admits_1600_frames']
        and c['final_meter_zero'] and (not c['release']['applicable'] or c['release']['pass_release'])
        for c in channels) and all(x['protected_control_state_unchanged'] and x['write_readback_pass'] for x in writes)
    return {'channels': channels, 'native_metadata_pass': metadata, 'protected_state_pass': state,
            'only_meter_indices_notified': telemetry, 'left_right_notifications_paired': paired,
            'all_functional_checks_pass': passed}


def execute(plan_sha, authorization_path):
    plan = core.read(core.checked_file({'path': str(PLAN), 'sha256': plan_sha}))
    authorization = core.read(authorization_path)
    if authorization.get('plan_sha256') != plan_sha or authorization.get('status') != 'authorized_parameter100_signal_capture' or authorization.get('mode') != 'agent079-native-meters':
        raise PermissionError('Exact root plan/mode authorization required')
    if (RUN / 'report.json').exists():
        raise FileExistsError('Never retry/replace a prior run')
    runtime = core.read(plan['runtime']['path'])
    if runtime['python'] != sys.executable or runtime['dsp_lab'] != toolchain():
        raise ValueError('Pinned runtime mismatch')
    for record in [plan['build'], plan['runtime'], plan['protocol'], *plan['build_records'],
                   *plan['source_records'], *runtime['guard_records'], *[x['input'] for x in plan['cases']]]:
        core.checked_file(record)
    report = {'schema': 'voxshift-p100-native-meter-report-v1', 'plan': core.record(PLAN),
              'authorization': core.record(authorization_path), 'native_binary': plan['native_binary'],
              'runtime': plan['runtime'], 'cases': [], 'completed_audio_outputs': 0,
              'status': 'running', 'reference_host_loads': 0}
    write_json(RUN / 'report.json', report)
    active_case = None
    processed = 0
    try:
        for row in plan['cases']:
            core._guard(plan, RUN, FRAMES * 8 + 1048576)
            source = read_float32_stereo(core.checked_file(row['input']), RATE)
            output = np.zeros_like(source)
            active_case, processed = row['id'], 0
            trace, writes = [], []
            with native.loaded(path=plan['native_binary']['path'], rate=RATE, block=BLOCK) as (effect, dispatch, events, cache):
                for index, (name, low, high) in enumerate(PARAMETERS):
                    effect.contents.setParameter(effect, index, (DEFAULTS[name] - low) / (high - low))
                initial = snapshot(effect, dispatch)
                if row['manual_meter_writes']:
                    writes.append(meter_write(effect, dispatch, {8: .123456, 9: .987654}, 0))
                events.clear()
                cache.clear()
                for start, stop in plan['block_schedule']:
                    if start == MID and row['manual_meter_writes']:
                        writes.append(meter_write(effect, dispatch, {8: .912345, 9: .234567}, start))
                    before = len(events)
                    output[start:stop] = native.process(effect, source[start:stop], BLOCK)
                    processed = stop
                    trace.extend({'parameter': int(index), 'normalized': float(value),
                                  'consumed_frames_interval': [start + 1, stop]}
                                 for index, value in events[before:])
                final = snapshot(effect, dispatch)
            path = RUN / (row['id'] + '-output.wav')
            wavfile.write(path, RATE, output)
            # Independently read retained output; preserve full waveform unmodified.
            checked = read_float32_stereo(path, RATE)
            if not np.array_equal(checked, output):
                raise ValueError('Retained output readback differs')
            detail = {'id': row['id'], 'input': row['input'], 'output': core.record(path),
                      'initial_native_snapshot': initial, 'final_native_snapshot': final,
                      'manual_meter_writes': writes, 'meter_trace': trace,
                      'measurements': analyze(checked, trace, initial, final, writes)}
            detail_path = RUN / (row['id'] + '-native-evidence.json')
            write_json(detail_path, detail)
            report['cases'].append({'id': row['id'], 'output': detail['output'],
                                    'evidence': core.record(detail_path), 'measurements': detail['measurements']})
            report['completed_audio_outputs'] += 1
            write_json(RUN / 'report.json', report)
            active_case = None
        a = read_float32_stereo(RUN / 'asymmetric-output.wav', RATE)
        b = read_float32_stereo(RUN / 'asymmetric-meter-writes-output.wav', RATE)
        delta = float(np.max(np.abs(a.astype(float) - b.astype(float))))
        report['meter_write_audio'] = {'identical_input_hashes': plan['cases'][2]['input']['sha256'] == plan['cases'][3]['input']['sha256'],
                                       'identical_samples': bool(np.array_equal(a, b)),
                                       'maximum_absolute_sample_delta': delta, 'pass': delta <= 1e-7}
        measurements = {x['id']: x['measurements']['channels'] for x in report['cases']}
        report['channel_binding_pass'] = (measurements['left-only'][0]['stable_output_peak'] > 0 and measurements['left-only'][1]['stable_output_peak'] == 0
                                         and measurements['right-only'][0]['stable_output_peak'] == 0 and measurements['right-only'][1]['stable_output_peak'] > 0
                                         and measurements['asymmetric'][0]['expected_normalized_peak'] > measurements['asymmetric'][1]['expected_normalized_peak'])
        report['status'] = 'complete_native_functional_pass' if (all(x['measurements']['all_functional_checks_pass'] for x in report['cases'])
                                                               and report['meter_write_audio']['pass'] and report['channel_binding_pass']) else 'complete_native_functional_failure'
        core._guard(plan, RUN)
    except BaseException:
        report['status'] = 'failed_preserved_no_retry'
        report['exception'] = traceback.format_exc()
        if active_case is not None:
            partial = RUN / (active_case + '-accessible-partial-output.wav')
            wavfile.write(partial, RATE, output[:processed])
            report['accessible_partial_output'] = core.record(partial)
            report['accessible_partial_processed_frames'] = processed
            report['accessible_partial_trace'] = trace
        write_json(RUN / 'report.json', report)
        raise
    write_json(RUN / 'report.json', report)
    compact = {k: v for k, v in report.items() if k != 'cases'}
    compact['cases'] = report['cases']
    compact['retained_report'] = core.record(RUN / 'report.json')
    write_json(EVIDENCE / 'agent079-native-meters.json', compact)
    print(json.dumps({'report': core.record(RUN / 'report.json'), 'status': report['status'],
                      'completed_audio_outputs': report['completed_audio_outputs'],
                      'compact_evidence': core.record(EVIDENCE / 'agent079-native-meters.json')}, indent=2))


if __name__ == '__main__':
    if sys.argv[1:] == ['prepare']:
        prepare()
    elif len(sys.argv) == 4 and sys.argv[1] == 'execute':
        execute(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit('prepare | execute EXACT_PLAN_SHA ROOT_AUTHORIZATION_JSON')
