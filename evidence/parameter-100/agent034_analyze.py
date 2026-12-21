"""Describe the prospectively declared P100 amplitude/polarity transients.

Target-specific equations only. Frozen core and DSP Lab retain ownership of
hosting, archive validation, audio reads and provenance. No target audio is
created or modified here; no fitted alignment/gain or recovery pass gate.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
import parameter100 as core

RATE = 48000
EVENT = 12000
LANDMARKS_MS = [10, 25, 50, 100, 250, 500, 1000, 2000]
PROFILES = {'TP025': (.25, 'positive'), 'TN025': (.25, 'negative'),
            'TP001': (.001, 'positive'), 'TN001': (.001, 'negative')}


def value_stats(values):
    data = np.asarray(values, dtype=np.float64)
    energy = np.sum(data * data, axis=0) / RATE
    return {'frames': len(data), 'dc_per_channel': np.mean(data, axis=0).tolist(),
            'rms_per_channel': np.sqrt(np.mean(data * data, axis=0)).tolist(),
            'absolute_peak_per_channel': np.max(np.abs(data), axis=0).tolist(),
            'energy_sample2_seconds_per_channel': energy.tolist()}


def descriptors(audio, offset):
    """Raw/fixed descriptors of one156000frame stereo output or odd/even array."""
    if audio.shape != (156000, 2) or not np.isfinite(audio).all():
        raise ValueError('Require full finite156000frame stereo output')
    start = EVENT + offset
    data = np.asarray(audio, dtype=np.float64)
    post = data[start:]
    squared = post * post
    total = np.sum(squared, axis=0)
    time = np.arange(len(post), dtype=np.float64) / RATE
    peak_index = np.argmax(np.abs(post), axis=0)
    centroid, quantiles, remaining = [], [], []
    for channel in range(2):
        if total[channel] == 0:
            centroid.append(None)
            quantiles.append([None, None, None])
            remaining.append([None] * len(LANDMARKS_MS))
        else:
            centroid.append(float(np.sum(time * squared[:, channel]) / total[channel]))
            cumulative = np.cumsum(squared[:, channel])
            quantiles.append([int(np.searchsorted(cumulative, fraction * total[channel], side='left')) / RATE
                              for fraction in (.5, .9, .99)])
            remaining.append([float(np.sum(squared[round(ms * RATE / 1000):, channel]) / total[channel])
                              for ms in LANDMARKS_MS])
    windows = []
    endpoints = [0, *LANDMARKS_MS]
    for first, last in zip(endpoints[:-1], endpoints[1:]):
        lo, hi = start + round(first * RATE / 1000), start + round(last * RATE / 1000)
        windows.append({'fixed_source_time_ms': [first, last], 'raw_frames': [lo, hi],
                        **value_stats(data[lo:hi])})
    windows.append({'fixed_source_time_ms': [(len(data) - 24000 - start) * 1000 / RATE,
                                            (len(data) - start) * 1000 / RATE],
                    'raw_frames': [len(data) - 24000, len(data)],
                    'name': 'final500ms', **value_stats(data[-24000:])})
    envelope = []
    for lo in range(0, len(data), 480):
        hi = min(lo + 480, len(data))
        envelope.append({'raw_frames': [lo, hi],
                         'fixed_source_time_ms': [(lo - start) * 1000 / RATE, (hi - start) * 1000 / RATE],
                         **value_stats(data[lo:hi])})
    return {'fixed_neutral_delay_frames': offset, 'source_event_frame': EVENT,
            'whole_record': {**value_stats(data),
                             'at_or_above_unit_full_scale_samples_per_channel': np.sum(np.abs(data) >= 1, axis=0).astype(int).tolist(),
                             'left_right_max_absolute_difference': float(np.max(np.abs(data[:, 0] - data[:, 1])))},
            'pre_zero': value_stats(data[:start]),
            'final100ms_before_zero': value_stats(data[start - 4800:start]),
            'whole_transient': {**value_stats(post), 'raw_frames': [start, len(data)],
                                'absolute_peak_time_seconds_per_channel': (peak_index / RATE).tolist(),
                                'signed_peak_per_channel': [float(post[peak_index[ch], ch]) for ch in range(2)],
                                'energy_centroid_seconds_per_channel': centroid,
                                'energy_quantile_fractions': [.5, .9, .99],
                                'energy_quantile_seconds_per_channel': quantiles,
                                'remaining_energy_landmarks_ms': LANDMARKS_MS,
                                'remaining_energy_fraction_per_channel': remaining},
            'fixed_windows': windows, 'raw_complete10ms_envelope': envelope}


def checked_audio(captured, input_record, processor, plan):
    for key in ('output', 'manifest', 'host_manifest', 'config', 'measurement'):
        if key in captured:
            core.checked_file(captured[key])
    config = core.read(captured['config']['path'])
    core.validate_capture_archive(core.checked_file(captured['manifest']), core.checked_file(input_record),
        core.checked_file(captured['output']), plugin_path=config['plugin'],
        expected={'settings': config['controls'], 'sample_rate': RATE,
                  'block_size': plan['policy']['block_size'], 'dsp_lab': plan['dsp_lab'],
                  'host_latency_compensation': False, 'normalization': 'none',
                  'control_application_order': plan['policy']['static_setting_order']},
        readback=config['controls'], numeric_atol=1e-4 if processor == 'native' else .05)
    return core.read_float32_stereo(core.checked_file(captured['output']), RATE)


def compact_row(row):
    d, t = row['descriptors'], row['descriptors']['whole_transient']
    return {key: row[key] for key in ('processor', 'id', 'profile', 'drive_percent', 'amplitude', 'polarity') if key in row} | {
        'whole_peak_ch0': t['absolute_peak_per_channel'][0],
        'peak_time_ms_ch0': 1000 * t['absolute_peak_time_seconds_per_channel'][0],
        'whole_energy_ch0': t['energy_sample2_seconds_per_channel'][0],
        'energy_centroid_ms_ch0': 1000 * t['energy_centroid_seconds_per_channel'][0] if t['energy_centroid_seconds_per_channel'][0] is not None else None,
        'energy_quantile_ms_ch0': [1000 * v if v is not None else None for v in t['energy_quantile_seconds_per_channel'][0]],
        'remaining_energy_fraction_ch0': t['remaining_energy_fraction_per_channel'][0],
        'window_dc_ch0': [window['dc_per_channel'][0] for window in d['fixed_windows']],
        'window_rms_ch0': [window['rms_per_channel'][0] for window in d['fixed_windows']],
        'pre_zero_rms_ch0': d['pre_zero']['rms_per_channel'][0],
        'pre_zero_peak_ch0': d['pre_zero']['absolute_peak_per_channel'][0],
        'clipping_counts': d['whole_record']['at_or_above_unit_full_scale_samples_per_channel'],
        'stereo_max_absolute_difference': d['whole_record']['left_right_max_absolute_difference']}


def analyze(report_path, report_sha, output, summary_path):
    for path in (output, summary_path):
        if path.exists():
            raise FileExistsError(path)
    report_record = {'path': str(report_path), 'sha256': report_sha}
    report = core.read(core.checked_file(report_record))
    if report['status'] != 'complete_measured_baseline' or report['completed_audio_outputs'] != 34:
        raise ValueError('Require complete34output baseline')
    plan_record = {'path': str(report_path.parent / 'plan.json'), 'sha256': report['plan_sha256']}
    plan = core.read(core.checked_file(plan_record))
    protocol = core.read(core.checked_file(plan['protocol']))
    for item in [*plan['source_records'], *report['inputs'].values()]:
        core.checked_file(item)
    result = {'schema': 'voxshift-p100-agent034-full-transient-v1', 'private': True,
              'baseline_report': report_record, 'plan': plan_record, 'protocol': plan['protocol'],
              'analysis_source': core.record(__file__), 'method': protocol['agent034_prospective'],
              'calibrations': {}, 'neutral_silence': {}, 'rows': [], 'polarity_components': [],
              'verified_retained_outputs': 0, 'sonic_identity_verdict': None}
    for processor in ('reference', 'native'):
        calibration = report['calibrations'][processor]
        result['calibrations'][processor] = {}
        for name, captured in calibration.items():
            data = checked_audio(captured, report['inputs']['IMPULSE'], processor, plan)
            second = checked_audio(captured, report['inputs']['IMPULSE'], processor, plan)
            if data.tobytes() != second.tobytes():
                raise ValueError('Calibration second WAV read differs')
            delays = [int(np.argmax(np.abs(data[:, ch]))) - EVENT for ch in range(2)]
            if delays != captured['impulse_peak_delay_samples_per_channel']:
                raise ValueError('Calibration peak delay differs')
            result['calibrations'][processor][name] = {
                'peak_delay_frames_per_channel': delays, 'full_record': value_stats(data)}
            result['verified_retained_outputs'] += 1
        offset = calibration['neutral']['impulse_peak_delay_samples_per_channel'][0]
        silence = report['captures'][processor]['SILENCE']
        data = checked_audio(silence, report['inputs']['ZERO'], processor, plan)
        first = descriptors(data, offset)
        second = checked_audio(silence, report['inputs']['ZERO'], processor, plan)
        if first != descriptors(second, offset) or data.tobytes() != second.tobytes():
            raise ValueError('Silence second read/descriptors differ')
        result['neutral_silence'][processor] = first
        result['verified_retained_outputs'] += 1
        bank = {}
        for captured in report['captures'][processor].values():
            if captured['id'] == 'SILENCE':
                continue
            amplitude, polarity = PROFILES[captured['profile']]
            data = checked_audio(captured, report['inputs'][captured['profile']], processor, plan)
            first = descriptors(data, offset)
            second = checked_audio(captured, report['inputs'][captured['profile']], processor, plan)
            if first != descriptors(second, offset) or data.tobytes() != second.tobytes():
                raise ValueError('Sonic output second read/descriptors differ')
            drive = captured['controls']['Drive']
            result['rows'].append({'processor': processor, 'id': captured['id'], 'profile': captured['profile'],
                                   'drive_percent': drive, 'amplitude': amplitude, 'polarity': polarity,
                                   'output': captured['output'], 'descriptors': first})
            bank[drive, amplitude, polarity] = data.astype(np.float64)
            result['verified_retained_outputs'] += 1
        for drive in (0., 50., 100.):
            for amplitude in (.25, .001):
                plus, minus = bank[drive, amplitude, 'positive'], bank[drive, amplitude, 'negative']
                for name, data in [('odd', (plus - minus) / 2), ('even', (plus + minus) / 2)]:
                    result['polarity_components'].append({'processor': processor, 'drive_percent': drive,
                        'amplitude': amplitude, 'polarity': name, 'descriptors': descriptors(data, offset)})
    if result['verified_retained_outputs'] != 34:
        raise ValueError('Retained output count differs')
    core.checked_file(report_record)
    core.write_json(output, result)
    summary = {'schema': 'voxshift-p100-agent034-transient-summary-v1',
               'status': 'complete_measured_descriptor_baseline',
               'baseline_report_sha256': report_sha, 'plan_sha256': report['plan_sha256'],
               'protocol_sha256': plan['protocol']['sha256'], 'analysis_source_sha256': core.sha256(__file__),
               'full_local_report': core.record(output),
               'retained_outputs': result['verified_retained_outputs'], 'auxiliary_outputs': 0,
               'calibrations': {processor: {name: row['peak_delay_frames_per_channel'] for name, row in bank.items()}
                                for processor, bank in result['calibrations'].items()},
               'remaining_energy_landmarks_ms': LANDMARKS_MS,
               'energy_quantile_fractions': [.5, .9, .99],
               'window_ms': [[a, b] for a, b in zip([0, *LANDMARKS_MS[:-1]], LANDMARKS_MS)] + ['final500ms'],
               'scalar_channel_policy': 'Compact energy/time/window values show channel0; full independent stereo scalars and complete curves remain in the hashed local report. Clipping counts and maximum stereo difference remain stereo witnesses.',
               'rows': [compact_row(row) for row in result['rows']],
               'polarity_components': [compact_row(row) for row in result['polarity_components']],
               'no_recovery_acceptance_threshold': True, 'sonic_identity_verdict': None,
               'scope': 'Input-amplitude-dependent nonlinear transient descriptors. Shared startup is retained and can contaminate small-amplitude even components. No LTI, inferred mechanism, C035-r2, fitted delay/gain, waveform-parity or listening verdict.'}
    core.write_json(summary_path, summary)
    print(json.dumps({'status': summary['status'], 'verified_retained_outputs': result['verified_retained_outputs'],
                      'summary_sha256': core.sha256(summary_path), 'summary_bytes': summary_path.stat().st_size,
                      'full_report_sha256': core.sha256(output)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--baseline-sha', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--summary', type=Path, required=True)
    args = parser.parse_args()
    analyze(args.baseline, args.baseline_sha, args.output, args.summary)
