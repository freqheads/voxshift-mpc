"""Preserve first-case failure and capture only the three never-hosted cases.

Original target policy and frozen analysis remain unchanged. The original first
case is measured offline from its retained full output/trace. Its lost native
snapshots are explicitly unavailable. No first-case retry or screen adjustment.
"""
import json
from pathlib import Path
import sys
import traceback

import numpy as np
from scipy.io import wavfile
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import write_json, sha256, toolchain

import agent079_meter_binding as frozen

ROOT, RUN, EVIDENCE = frozen.ROOT, frozen.RUN, frozen.EVIDENCE
PLAN = EVIDENCE / 'agent079-continuation-plan.json'
REPORT = RUN / 'continuation-report.json'
core = frozen.core


def finite_json(path, value):
    # Only convert NumPy scalar results; DSP Lab still owns atomic finite JSON.
    value = json.loads(json.dumps(value, default=lambda scalar: scalar.item()))
    write_json(path, value)


def offline_first(plan, failed):
    row = plan['cases'][0]
    output_path = RUN / 'left-only-output.wav'
    output = read_float32_stereo(output_path, frozen.RATE)
    trace = failed['accessible_partial_trace']
    channels = []
    for channel, parameter in enumerate((8, 9)):
        events = [x for x in trace if x['parameter'] == parameter]
        static = [x for x in events if x['consumed_frames_interval'][0] >= frozen.PRE + frozen.BODY - frozen.RATE // 2
                  and x['consumed_frames_interval'][1] <= frozen.PRE + frozen.BODY]
        peak = float(np.max(np.abs(output[frozen.PRE + frozen.BODY - frozen.RATE // 2:frozen.PRE + frozen.BODY, channel])))
        expected = float(frozen.normalized_peak(peak))
        error = max(abs(x['normalized'] - expected) for x in static)
        nonzero = np.flatnonzero(output[:, channel] != 0)
        last = int(nonzero[-1]) if len(nonzero) else None
        release = [x for x in events if last is not None and x['consumed_frames_interval'][0] > last + 1 and x['normalized'] >= .02]
        decay = {'applicable': bool(len(nonzero)), 'last_nonzero_output_sample_index': last}
        if len(release) >= 2:
            first, end = release[0], release[-1]
            log_ratio = (first['normalized'] - end['normalized']) * 60 * np.log(10) / 20
            lo = (end['consumed_frames_interval'][0] - first['consumed_frames_interval'][1]) / frozen.RATE / log_ratio
            hi = (end['consumed_frames_interval'][1] - first['consumed_frames_interval'][0]) / frozen.RATE / log_ratio
            decay.update(events=len(release), first=first, last=end, tau_seconds_midpoint=(lo + hi) / 2,
                         tau_seconds_interval=[lo, hi], pass_release=.247 <= lo <= hi <= .253)
        channels.append({'parameter': parameter, 'stable_output_peak': peak, 'expected_normalized_peak': expected,
                         'static_events': len(static), 'static_normalized_max_error': error, 'static_pass': error <= .001,
                         'notification_count': len(events), 'notification_count_pass': len(events) == frozen.FRAMES // 1600,
                         'release': decay, 'last_notified_meter_zero': events[-1]['normalized'] == 0.})
    return {'id': row['id'], 'input': row['input'], 'output': core.record(output_path),
            'capture_status': 'full_audio_and_trace_retained_from_failed_original_execution_no_rerender',
            'native_initial_final_snapshots': 'unavailable: original detail serialization failed before persistence; no inferred replacement',
            'lost_checks': ['native metadata snapshot', 'native protected-control initial/final snapshot comparison', 'final getParameter readback'],
            'channels': channels, 'meter_trace': trace, 'frozen_count_screen_pass': False}


def prepare():
    if PLAN.exists() or REPORT.exists():
        raise FileExistsError('Never replace continuation evidence')
    original = core.read(frozen.PLAN)
    failed_path = RUN / 'report.json'
    failed = core.read(failed_path)
    assert failed['status'] == 'failed_preserved_no_retry' and failed['accessible_partial_processed_frames'] == frozen.FRAMES
    assert all(not (RUN / (row['id'] + '-output.wav')).exists() for row in original['cases'][1:])
    plan = {'schema': 'voxshift-p100-meter-continuation-plan-v1',
            'original_plan': core.record(frozen.PLAN), 'original_failed_report': core.record(failed_path),
            'continuation_source': core.record(Path(__file__)),
            'remaining_case_ids': [row['id'] for row in original['cases'][1:]],
            'retained_first_output': core.record(RUN / 'left-only-output.wav'),
            'retained_partial_duplicate': failed['accessible_partial_output'],
            'change': 'Serialize NumPy scalar measurement outputs through their ordinary Python scalar item() before unchanged DSP Lab finite JSON. Preserve original driver/plan/failed report. Run only never-hosted remaining three cases once with exact original source, inputs, helper lifecycle, controls, writes, block schedule, static/release/count/audio screens. First-case native snapshots lost; never reconstructed or claimed.',
            'notification_count_observation': 'Original first trace contains158 callbacks/channel, including firstblock zero pair; frozen157 count screen remains unchanged and fails. No adaptive acceptance or source change.',
            'host_loads_before_this_continuation': 1, 'additional_host_loads': 3,
            'no_retry_first_case': True, 'additional_output_directory': str(RUN),
            'authorization': 'Exact continuation plan SHA root authorization required; mode agent079-native-meters-continuation.'}
    write_json(PLAN, plan)
    print(json.dumps(core.record(PLAN), indent=2))


def execute(plan_sha, permission_path):
    continuation = core.read(core.checked_file({'path': str(PLAN), 'sha256': plan_sha}))
    permission = core.read(permission_path)
    if permission.get('status') != 'authorized_parameter100_signal_capture' or permission.get('mode') != 'agent079-native-meters-continuation' or permission.get('plan_sha256') != plan_sha:
        raise PermissionError('Exact continuation plan/mode authorization required')
    if REPORT.exists():
        raise FileExistsError('No continuation retry')
    original = core.read(core.checked_file(continuation['original_plan']))
    failed = core.read(core.checked_file(continuation['original_failed_report']))
    runtime = core.read(core.checked_file(original['runtime']))
    if runtime['python'] != sys.executable or runtime['dsp_lab'] != toolchain():
        raise ValueError('Pinned runtime mismatch')
    for record in [continuation['continuation_source'], continuation['retained_first_output'],
                   continuation['retained_partial_duplicate'], original['build'], original['protocol'],
                   *original['build_records'], *original['source_records'], *runtime['guard_records'],
                   *[row['input'] for row in original['cases']]]:
        core.checked_file(record)
    report = {'schema': 'voxshift-p100-native-meter-continuation-report-v1',
              'continuation_plan': core.record(PLAN), 'original_plan': continuation['original_plan'],
              'original_failed_report': continuation['original_failed_report'], 'native_binary': original['native_binary'],
              'authorization': core.record(permission_path), 'cases': [offline_first(original, failed)],
              'total_audio_outputs_retained': 1, 'additional_host_loads_completed': 0, 'reference_host_loads': 0,
              'status': 'running', 'original_screens_unchanged': True}
    finite_json(REPORT, report)
    active, processed = None, 0
    try:
        for row in original['cases'][1:]:
            core._guard(original, RUN, frozen.FRAMES * 8 + 1048576)
            source = read_float32_stereo(core.checked_file(row['input']), frozen.RATE)
            output = np.zeros_like(source)
            active, processed = row['id'], 0
            trace, writes = [], []
            with frozen.native.loaded(path=original['native_binary']['path'], rate=frozen.RATE, block=frozen.BLOCK) as (effect, dispatch, events, cache):
                for index, (name, low, high) in enumerate(frozen.PARAMETERS):
                    effect.contents.setParameter(effect, index, (frozen.DEFAULTS[name] - low) / (high - low))
                initial = frozen.snapshot(effect, dispatch)
                if row['manual_meter_writes']:
                    writes.append(frozen.meter_write(effect, dispatch, {8: .123456, 9: .987654}, 0))
                events.clear()
                cache.clear()
                for start, stop in original['block_schedule']:
                    if start == frozen.MID and row['manual_meter_writes']:
                        writes.append(frozen.meter_write(effect, dispatch, {8: .912345, 9: .234567}, start))
                    before = len(events)
                    output[start:stop] = frozen.native.process(effect, source[start:stop], frozen.BLOCK)
                    processed = stop
                    trace.extend({'parameter': int(index), 'normalized': float(value),
                                  'consumed_frames_interval': [start + 1, stop]} for index, value in events[before:])
                final = frozen.snapshot(effect, dispatch)
            path = RUN / (row['id'] + '-output.wav')
            if path.exists():
                raise FileExistsError('Never overwrite a native output')
            wavfile.write(path, frozen.RATE, output)
            checked = read_float32_stereo(path, frozen.RATE)
            if not np.array_equal(checked, output):
                raise ValueError('Retained output readback differs')
            detail = {'id': row['id'], 'input': row['input'], 'output': core.record(path),
                      'initial_native_snapshot': initial, 'final_native_snapshot': final,
                      'manual_meter_writes': writes, 'meter_trace': trace,
                      'measurements': frozen.analyze(checked, trace, initial, final, writes)}
            detail_path = RUN / (row['id'] + '-native-evidence.json')
            finite_json(detail_path, detail)
            report['cases'].append({'id': row['id'], 'output': detail['output'], 'evidence': core.record(detail_path),
                                    'measurements': detail['measurements']})
            report['total_audio_outputs_retained'] += 1
            report['additional_host_loads_completed'] += 1
            finite_json(REPORT, report)
            active = None
        a = read_float32_stereo(RUN / 'asymmetric-output.wav', frozen.RATE)
        b = read_float32_stereo(RUN / 'asymmetric-meter-writes-output.wav', frozen.RATE)
        delta = float(np.max(np.abs(a.astype(float) - b.astype(float))))
        report['meter_write_audio'] = {'identical_input_hashes': original['cases'][2]['input']['sha256'] == original['cases'][3]['input']['sha256'],
                                       'identical_samples': bool(np.array_equal(a, b)),
                                       'maximum_absolute_sample_delta': delta, 'frozen_peak_delta_screen_pass': delta <= 1e-7}
        report['status'] = 'complete_four_retained_native_outputs_with_frozen_count_failure_and_first_snapshot_limit'
        core._guard(original, RUN)
    except BaseException:
        report['status'] = 'continuation_failed_preserved_no_retry'
        report['exception'] = traceback.format_exc()
        if active is not None:
            partial = RUN / (active + '-continuation-accessible-partial-output.wav')
            wavfile.write(partial, frozen.RATE, output[:processed])
            report.update(accessible_partial_output=core.record(partial), accessible_partial_processed_frames=processed,
                          accessible_partial_trace=trace)
        finite_json(REPORT, report)
        raise
    finite_json(REPORT, report)
    compact = {key: value for key, value in report.items() if key != 'cases'}
    compact['retained_report'] = core.record(REPORT)
    compact['cases'] = [{key: value for key, value in row.items() if key != 'meter_trace'} for row in report['cases']]
    finite_json(EVIDENCE / 'agent079-native-meters.json', compact)
    print(json.dumps({'report': core.record(REPORT), 'status': report['status'],
                      'compact_evidence': core.record(EVIDENCE / 'agent079-native-meters.json')}, indent=2))


if __name__ == '__main__':
    if sys.argv[1:] == ['prepare']:
        prepare()
    elif len(sys.argv) == 4 and sys.argv[1] == 'execute':
        execute(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit('prepare | execute CONTINUATION_SHA AUTHORIZATION_JSON')
