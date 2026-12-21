#!/usr/bin/env python3
"""Verify retained Quantize data and interpret the declared static windows."""
import argparse
import copy
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))

from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256, write_json
import parameter100 as core
import parameter100_features as features
import parameter100_pitch_family as families


def midi(hz):
    return 69 + 12 * math.log2(hz / 440) if hz is not None else None


def nearest(value):
    if value is None:
        return []
    lower = math.floor(value)
    if value - lower == .5:
        return [lower, lower + 1]
    return [math.floor(value + .5)]


def family(audio, window, policy, offset, intended_hz=None):
    start, stop = (value + offset for value in window)
    observed = features._pitch_observation(audio, start, stop, policy)
    return families.measure_pitch_family(audio, policy['sample_rate'], pitch_observation=observed,
        start_frame=start, stop_frame=stop, channel=0, intended_frequency_hz=intended_hz)


def compact(value):
    hz = value['adjudicated_fundamental_hz']
    return {'status': value['status'], 'fundamental_hz': hz, 'midi_A440': midi(hz),
            'nearest_note_options': nearest(midi(hz)),
            'supported_primitive_family_candidates_hz': value['supported_primitive_family_candidates_hz'],
            'yin_candidate_count': len(value['yin_observation']['candidates']),
            'rms': value['yin_observation']['rms']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--plan-sha', required=True)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--report-sha', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    diagnostic_path = args.report.parent / 'agent045-full-boundary-diagnostics.json'
    for path in (args.output, diagnostic_path):
        if path.exists():
            raise FileExistsError(path)
    plan = core.read(core.checked_file({'path': str(args.plan), 'sha256': args.plan_sha}))
    report = core.read(core.checked_file({'path': str(args.report), 'sha256': args.report_sha}))
    if (report['status'] != 'complete_measured_baseline' or report['plan_sha256'] != args.plan_sha
            or report['execution_backend'] != 'normal_licensed_interfaces'
            or report['completed_audio_outputs'] != 26 or report['unavailable_states'] != 0
            or report['auxiliary_outputs_executed_by_this_driver'] != 0
            or len(report['rows']) != 8 or not report['source_runtime_inputs_unchanged']):
        raise ValueError('Require the complete exact26-output normal capture report')
    for record in [plan['protocol'], plan['preparation_source'], *plan['source_records'],
                   *plan['analysis_source_records']]:
        core.checked_file(record)
    policy = plan['policy']
    method = policy['quantize_boundary_measurement_policy']
    if sorted(row['profile'] for row in report['rows']) != ['BURST','D001','D002','D003','D004','QBOUND','QGLIDE','QVIB']:
        raise ValueError('Exact prospective eight-row matrix required')
    verified_files = 0
    for item in report['inputs'].values():
        core.checked_file(item)
        verified_files += 1
    for kind in ('captures', 'calibrations'):
        for bank in report[kind].values():
            for capture in bank.values():
                if capture['status'] != 'captured' or not capture['audio_retained']:
                    raise ValueError('Every prospective capture must be retained')
                keys = ['output','manifest','host_manifest','config']
                if kind == 'captures':
                    if not capture['independent_second_read_and_feature_recomputation']:
                        raise ValueError('Every sonic/silence capture requires independent core recomputation')
                    keys.append('measurement')
                for key in keys:
                    core.checked_file(capture[key])
                    verified_files += 1
                if kind == 'calibrations':
                    first = read_float32_stereo(core.checked_file(capture['output']), policy['sample_rate'])
                    second = read_float32_stereo(core.checked_file(capture['output']), policy['sample_rate'])
                    if first.tobytes() != second.tobytes():
                        raise ValueError('Independent impulse WAV reads differ')
                    delays = [int(np.argmax(np.abs(first[:, ch]))) - 12000 for ch in range(2)]
                    peaks = np.max(np.abs(first), axis=0).astype(float).tolist()
                    if delays != capture['impulse_peak_delay_samples_per_channel'] or peaks != capture['peak_per_channel']:
                        raise ValueError('Fresh impulse delay/peak recomputation differs')
    tag = next(row for row in report['rows'] if row['profile'] == 'QBOUND')
    source = read_float32_stereo(core.checked_file(report['inputs']['QBOUND']), policy['sample_rate'])
    audio, calibration = {}, {}
    for processor, key in (('reference','reference_id'),('native','native_id')):
        captured = report['captures'][processor][tag[key]]
        audio[processor] = read_float32_stereo(core.checked_file(captured['output']), policy['sample_rate'])
        delay = report['calibrations'][processor]['neutral']['impulse_peak_delay_samples_per_channel'][0]
        measured = core.read(core.checked_file(captured['measurement']))
        recomputed = {view: features.measure_audio(audio[processor], 'QBOUND', policy, offset)
            for view, offset in (('raw',0),('fixed_neutral_time',delay))}
        if recomputed != measured:
            raise ValueError('Fresh QBOUND PCM read/core feature recomputation differs')
        calibration[processor] = {
            'neutral_delay_samples_per_channel': report['calibrations'][processor]['neutral']['impulse_peak_delay_samples_per_channel'],
            'reported_latency_samples': captured['reported_latency_samples'],
            'full_raw_levels_timing': measured['raw']['full']}
    diagnostics = {'private': True, 'plan_sha256': args.plan_sha,
                   'capture_report_sha256': args.report_sha, 'source': [], 'rows': []}
    rows = []
    for index, (known_midi, window) in enumerate(zip(method['QBOUND']['midi_A440'], method['QBOUND']['source_time_plateau_frames'])):
        expected = nearest(known_midi)
        expected_hz = 440 * 2 ** ((expected[0] - 69) / 12) if len(expected) == 1 else None
        source_family = family(source, window, policy, 0)
        source_compact = compact(source_family)
        source_identified = (source_compact['status'] == 'supported_present_fundamental'
                             and source_compact['nearest_note_options'] == expected)
        diagnostics['source'].append(source_family)
        row = {'plateau_index': index, 'source_midi_A440': known_midi,
               'source_time_frames': window, 'nominal_nearest_note_options': expected,
               'nominal_boundary_margin_cents': abs(known_midi - 57.5) * 100,
               'independently_measured_source': source_compact,
               'source_family_matches_nominal_nearest_note': source_identified, 'views': {}}
        detail = {'plateau_index': index, 'views': {}}
        for view in ('raw','fixed_neutral_time'):
            observed, measured_families = {}, {}
            for processor in ('reference','native'):
                offset = calibration[processor]['neutral_delay_samples_per_channel'][0] if view == 'fixed_neutral_time' else 0
                value = family(audio[processor], window, policy, offset, expected_hz)
                without_witness = {key: val for key, val in value.items() if key != 'intended_grid_witness'}
                independent = family(audio[processor], window, policy, offset)
                if without_witness != {key: val for key, val in independent.items() if key != 'intended_grid_witness'}:
                    raise ValueError('Intended witness altered target-independent family interpretation')
                measured_families[processor] = value
                hz = value['adjudicated_fundamental_hz']
                error = 1200 * math.log2(hz / expected_hz) if hz and expected_hz else None
                entry = {**compact(value), 'observed_frames': [f + offset for f in window],
                         'nominal_expected_error_cents': error,
                         'error_cents_to_MIDI57': 100 * (midi(hz) - 57) if hz else None,
                         'error_cents_to_MIDI58': 100 * (midi(hz) - 58) if hz else None,
                         'identified_nominal_20cent_screen': abs(error) <= 20 if source_identified and error is not None else None,
                         'detector_decision_unobserved': True}
                observed[processor] = entry
            comparison = families.compare_pitch_families(measured_families['reference'], measured_families['native'])
            observed['candidate_minus_reference_cents'] = comparison['candidate_minus_reference_cents']
            row['views'][view] = observed
            detail['views'][view] = measured_families
        diagnostics['rows'].append(detail)
        rows.append(row)
    write_json(diagnostic_path, diagnostics)
    counts = {}
    for processor in ('reference','native'):
        values = [row['views']['fixed_neutral_time'][processor] for row in rows]
        errors = [abs(value['nominal_expected_error_cents']) for value in values
                  if value['nominal_expected_error_cents'] is not None]
        counts[processor] = {'resolved_static_plateaus': sum(v['fundamental_hz'] is not None for v in values),
            'nominal_screen_true': sum(v['identified_nominal_20cent_screen'] is True for v in values),
            'nominal_screen_false': sum(v['identified_nominal_20cent_screen'] is False for v in values),
            'nominal_screen_inconclusive': sum(v['identified_nominal_20cent_screen'] is None for v in values),
            'max_nominal_error_cents_where_resolved': max(errors, default=None)}
    summary = {'schema': 'voxshift-p100-quantize-boundary-observations-v1',
        'status': 'verified_retained_actual_audio_no_new_render',
        'protocol_sha256': plan['protocol']['sha256'], 'plan_sha256': args.plan_sha,
        'capture_report_sha256': args.report_sha, 'analysis_source_sha256': sha256(__file__),
        'native_binary_sha256': plan['native_binary']['sha256'],
        'completed_outputs': 26, 'sonic_pairs': 8, 'auxiliary_outputs': 0,
        'host_loads_by_analysis': 0, 'verified_capture_and_input_files': verified_files,
        'full_diagnostics_sha256': sha256(diagnostic_path),
        'calibration': calibration, 'fixed_neutral_time_summary': counts,
        'family_policy': copy.deepcopy(families.POLICY), 'static_rows': rows,
        'interpretation': 'Each screen is output against the known nominal fixture nearest note with independent source/output family support. Neither input YIN nor its nominal frequency reveals the native internal tracker decision. In particular1/5/10-cent boundary margins preserve detector uncertainty; wrong nominal-side output is a measured discrepancy, not by itself proof of a quantization-law defect. Reference screens are descriptive.',
        'limits': 'Only QBOUND late200ms stationary observations interpreted here. All vibrato,glide,BURST and four natural outputs are retained for later roles046-050 under the prospective schedules. Generic changing-profile H-window features are not stationary verdicts. No delay/gain/polarity/frequency fits, listening verdict or sonic-equivalence claim.',
    }
    write_json(args.output, summary)
    print(json.dumps({'summary': core.record(args.output), 'private_diagnostics': core.record(diagnostic_path),
                      'fixed_neutral_time_summary': counts,
                      'rows': [{'midi': row['source_midi_A440'], **{
                          processor: {key: row['views']['fixed_neutral_time'][processor][key] for key in
                              ('status','midi_A440','nominal_expected_error_cents','identified_nominal_20cent_screen')}
                          for processor in ('reference','native')}} for row in rows]}, indent=2))


if __name__ == '__main__':
    main()
