#!/usr/bin/env python3
"""Bounded retained QVIB audit; no host, render, fit or source mutation."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, write_json
import parameter100 as core
import parameter100_features as features
import parameter100_pitch_family as families

DATA = Path('/private/tmp/voxshift-p100-runs/agent045-quantize-boundaries-002')
REPORT_SHA = '22a61914087b05dd5cb607eb69e16b2b4d7600904a71acc89a6062d56e451af2'
PLAN_SHA = '7e7d9b0b45b50ba17e04c52ae5a2f3911faf140ae6adf8a42d73ff90fac8b0dd'
ARCHIVE_SHA = 'b1763e2137a8de30c618c6bf1b429fef1bfd2cfba6ec4ef16062f9d8443c0f02'


def midi(hz):
    return 69 + 12 * math.log2(hz / 440) if hz is not None else None


def nearest(value):
    if value is None:
        return []
    lower = math.floor(value)
    return [lower, lower + 1] if abs(value - lower - .5) <= 1e-12 else [math.floor(value + .5)]


def stats(values):
    return ({'count': len(values), 'min': float(min(values)),
             'p05': float(np.quantile(values, .05)), 'median': float(np.median(values)),
             'p95': float(np.quantile(values, .95)), 'max': float(max(values))}
            if values else {'count': 0, 'min': None, 'p05': None, 'median': None,
                            'p95': None, 'max': None})


def observe(audio, window, policy, offset):
    start, stop = (n + offset for n in window)
    observation = features._pitch_observation(audio, start, stop, policy)
    family = families.measure_pitch_family(audio, policy['sample_rate'],
        pitch_observation=observation, start_frame=start, stop_frame=stop, channel=0)
    hz = family['adjudicated_fundamental_hz']
    value = midi(hz)
    note_options = nearest(value)
    segment = audio[start:stop]
    compact = {'status': family['status'], 'adjudicated_fundamental_hz': hz,
        'adjudicated_midi_A440': value, 'nearest_note_options': note_options,
        'own_nearest_note_residual_cents': (100 * (value - note_options[0])
            if len(note_options) == 1 else None),
        'yin_voiced': observation['voiced'], 'yin_reason': observation['reason'],
        'all_yin_frequency_hypotheses_hz': [c['frequency_hz'] for c in observation['candidates']],
        'supported_primitive_family_candidates_hz': family['supported_primitive_family_candidates_hz'],
        'observed_frames': [start, stop],
        'rms_per_channel': [rms(segment[:, ch], dtype=np.float64) for ch in range(2)],
        'peak_per_channel': np.max(np.abs(segment), axis=0).astype(float).tolist(),
        'dc_per_channel': np.mean(segment.astype(float), axis=0).tolist()}
    return compact, family


def summarize(curve):
    resolved = [row for row in curve if row['adjudicated_fundamental_hz'] is not None]
    residuals = [row['own_nearest_note_residual_cents'] for row in resolved
                 if row['own_nearest_note_residual_cents'] is not None]
    adjacent = [(a, b) for a, b in zip(curve, curve[1:])
                if len(a['nearest_note_options']) == len(b['nearest_note_options']) == 1]
    note_counts = Counter(str(row['nearest_note_options'][0]) for row in resolved
                          if len(row['nearest_note_options']) == 1)
    return {'total_windows': len(curve), 'resolved_windows': len(resolved),
        'unresolved_windows': len(curve) - len(resolved),
        'status_counts': dict(Counter(row['status'] for row in curve)),
        'yin_voiced_windows': sum(row['yin_voiced'] for row in curve),
        'yin_reason_counts': dict(Counter(row['yin_reason'] for row in curve)),
        'yin_candidate_count': stats([len(row['all_yin_frequency_hypotheses_hz']) for row in curve]),
        'supported_primitive_family_candidate_count': stats([
            len(row['supported_primitive_family_candidates_hz']) for row in curve]),
        'resolved_nearest_note_window_counts': dict(sorted(note_counts.items())),
        'resolved_midi_A440': stats([row['adjudicated_midi_A440'] for row in resolved]),
        'own_nearest_note_residual_cents': stats(residuals),
        'absolute_own_nearest_note_residual_cents': stats([abs(value) for value in residuals]),
        'adjacent_resolved_note_pair_count': len(adjacent),
        'adjacent_resolved_nearest_note_change_count': sum(
            a['nearest_note_options'] != b['nearest_note_options'] for a, b in adjacent),
        'rms_per_channel': [stats([row['rms_per_channel'][ch] for row in curve]) for ch in range(2)],
        'peak_per_channel': [stats([row['peak_per_channel'][ch] for row in curve]) for ch in range(2)],
        'interpretation': 'Window counts overlap and are not time occupancy. Nearest-note residuals describe resolved output families only. No stationary pitch or timing pass.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--method', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--diagnostics', required=True, type=Path)
    args = parser.parse_args()
    for path in (args.output, args.diagnostics):
        if path.exists():
            raise FileExistsError(path)
    method = core.read(args.method)
    if method['analysis_source_sha256'] != sha256(__file__):
        raise ValueError('Prospective analysis source digest differs')
    report = core.read(core.checked_file({'path': str(DATA / 'report.json'), 'sha256': REPORT_SHA}))
    plan = core.read(core.checked_file({'path': str(DATA / 'plan.json'), 'sha256': PLAN_SHA}))
    archive = core.read(core.checked_file({'path': str(DATA / 'artifacts.json'), 'sha256': ARCHIVE_SHA}))
    if (report['status'] != 'complete_measured_baseline' or report['plan_sha256'] != PLAN_SHA
            or report['execution_backend'] != 'normal_licensed_interfaces'
            or report['completed_audio_outputs'] != 26 or report['unavailable_states'] != 0
            or report['auxiliary_outputs_executed_by_this_driver'] != 0
            or not report['source_runtime_inputs_unchanged']):
        raise ValueError('Complete unchanged26-output licensed capture required')
    for relative, digest in archive['files'].items():
        core.checked_file({'path': str(DATA / relative), 'sha256': digest})
    for record in [plan['protocol'], plan['preparation_source'], *plan['source_records'],
                   *plan['analysis_source_records']]:
        core.checked_file(record)
    policy = plan['policy']
    schedule = policy['quantize_boundary_measurement_policy']['dynamic_frame_schedule']['source_time_frames']
    assert schedule == [[12000 + 960 * j, 16096 + 960 * j] for j in range(96)]
    assert policy['analysis']['yin'] == method['core_yin_policy']
    assert families.POLICY == policy['quantize_boundary_measurement_policy']['family_policy']
    nominal = np.repeat(policy['profiles']['QVIB']['midi_A440'], 240)
    assert nominal.shape == (96000,)
    source = read_float32_stereo(core.checked_file(report['inputs']['QVIB']), policy['sample_rate'])
    tag = next(row for row in report['rows'] if row['profile'] == 'QVIB')
    audio, calibration, full_levels = {}, {}, {}
    for processor, key in (('reference', 'reference_id'), ('native', 'native_id')):
        capture = report['captures'][processor][tag[key]]
        assert capture['audio_retained'] and capture['independent_second_read_and_feature_recomputation']
        audio[processor] = read_float32_stereo(core.checked_file(capture['output']), policy['sample_rate'])
        second = read_float32_stereo(core.checked_file(capture['output']), policy['sample_rate'])
        if audio[processor].tobytes() != second.tobytes():
            raise ValueError('Independent retained WAV reads differ')
        neutral = report['calibrations'][processor]['neutral']
        impulse = read_float32_stereo(core.checked_file(neutral['output']), policy['sample_rate'])
        delay = [int(np.argmax(np.abs(impulse[:, ch]))) - 12000 for ch in range(2)]
        if delay != neutral['impulse_peak_delay_samples_per_channel']:
            raise ValueError('Neutral calibration recomputation differs')
        calibration[processor] = {'neutral_delay_samples_per_channel': delay,
                                 'reported_latency_samples': capture['reported_latency_samples']}
        measured = core.read(core.checked_file(capture['measurement']))
        recomputed = {view: features.measure_audio(audio[processor], 'QVIB', policy, offset)
            for view, offset in (('raw', 0), ('fixed_neutral_time', delay[0]))}
        if measured != recomputed:
            raise ValueError('Retained QVIB core feature recomputation differs')
        full_levels[processor] = measured['raw']['full']
    assert calibration['native']['neutral_delay_samples_per_channel'] == [2048, 2048]
    assert calibration['reference']['neutral_delay_samples_per_channel'] == [2419, 2419]
    diagnostics = {'private': True, 'method_sha256': sha256(args.method),
        'capture_report_sha256': REPORT_SHA, 'source_curve': [], 'views': {}}
    curves = {'source': []}
    nominal_reference = []
    for index, window in enumerate(schedule):
        compact, detail = observe(source, window, policy, 0)
        curves['source'].append(compact)
        diagnostics['source_curve'].append(detail)
        values = nominal[window[0] - 12000:window[1] - 12000]
        options = Counter(','.join(map(str, nearest(float(value)))) for value in values)
        nominal_reference.append({'index': index, 'source_time_frames': window,
            'center_source_seconds': (sum(window) / 2 - .5 - 12000) / 48000,
            'nominal_midi_min': float(min(values)), 'nominal_midi_max': float(max(values)),
            'ideal_nearest_note_sample_counts': dict(options),
            'role': 'input_reference_only_not_output_family_or_target'})
    comparisons = {}
    for view in ('raw', 'fixed_neutral_time'):
        diagnostics['views'][view] = {}
        families_by_processor = {}
        for processor in ('reference', 'native'):
            offset = calibration[processor]['neutral_delay_samples_per_channel'][0] if view == 'fixed_neutral_time' else 0
            compact_curve, detailed_curve = [], []
            for index, window in enumerate(schedule):
                compact, detail = observe(audio[processor], window, policy, offset)
                compact['index'] = index
                compact_curve.append(compact)
                detailed_curve.append(detail)
            curves[view + '/' + processor] = compact_curve
            families_by_processor[processor] = detailed_curve
            diagnostics['views'][view][processor] = detailed_curve
            print(view, processor, len(compact_curve), 'windows analyzed', flush=True)
        comparisons[view] = []
        for index, (left, right) in enumerate(zip(families_by_processor['reference'], families_by_processor['native'])):
            value = families.compare_pitch_families(left, right)
            comparisons[view].append({'index': index, 'status': value['status'],
                'candidate_minus_reference_cents': value['candidate_minus_reference_cents']})
    diagnostics.update(compact_curves=curves, nominal_input_reference_curve=nominal_reference,
                       time_aligned_comparison_curves=comparisons)
    write_json(args.diagnostics, diagnostics)
    pair_summary = {}
    for view, comparison in comparisons.items():
        deltas = [row['candidate_minus_reference_cents'] for row in comparison
                  if row['candidate_minus_reference_cents'] is not None]
        joint = [(a, b) for a, b in zip(curves[view + '/reference'], curves[view + '/native'])
                 if len(a['nearest_note_options']) == len(b['nearest_note_options']) == 1]
        pair_summary[view] = {'joint_resolved_windows': len(deltas),
            'unresolved_one_or_both_windows': len(schedule) - len(deltas),
            'native_minus_reference_cents': stats(deltas),
            'absolute_native_minus_reference_cents': stats([abs(value) for value in deltas]),
            'joint_resolved_same_nearest_note_windows': sum(a['nearest_note_options'] == b['nearest_note_options'] for a, b in joint),
            'joint_resolved_different_nearest_note_windows': sum(a['nearest_note_options'] != b['nearest_note_options'] for a, b in joint)}
    summary = {'schema': 'voxshift-p100-agent047-quantize-vibrato-v1',
        'status': 'actual_retained_audio_descriptive_audit_complete',
        'capture_report_sha256': REPORT_SHA, 'plan_sha256': PLAN_SHA,
        'original_archive_index_sha256': ARCHIVE_SHA, 'original_archive_files_verified': len(archive['files']),
        'analysis_source_sha256': sha256(__file__), 'method_sha256': sha256(args.method),
        'full_private_diagnostics_sha256': sha256(args.diagnostics),
        'dsp_lab_commit': policy['dsp_lab_commit'], 'native_binary_sha256': plan['native_binary']['sha256'],
        'profile': 'QVIB', 'controls': tag['controls'], 'sample_rate': policy['sample_rate'],
        'block_size': policy['block_size'], 'window_count': 96, 'window_frames': 4096,
        'window_ms': 4096 / 48, 'hop_frames': 960, 'hop_ms': 20,
        'new_audio_outputs': 0, 'host_loads': 0, 'audio_fits': 0,
        'calibration': calibration, 'full_raw_levels': full_levels,
        'curve_summaries': {key: summarize(value) for key, value in curves.items()},
        'time_aligned_native_reference_comparison': pair_summary,
        'nominal_input_reference': {'midi_range': [float(min(nominal)), float(max(nominal))],
            'half_note_tie_tolerance_semitones': 1e-12,
            'mixed_nominal_nearest_note_windows': sum(len(row['ideal_nearest_note_sample_counts']) > 1 for row in nominal_reference),
            'role': 'Descriptive input witness only. All per-window ideal occupancy retained privately; it never chooses an output family.'},
        'limits': method['limits']}
    write_json(args.output, summary)
    print(json.dumps({'summary_path': str(args.output), 'summary_sha256': sha256(args.output),
                      'summary_bytes': args.output.stat().st_size,
                      'private_diagnostics_bytes': args.diagnostics.stat().st_size,
                      'curve_summaries': summary['curve_summaries'], 'comparisons': pair_summary}, indent=2))


if __name__ == '__main__':
    main()
