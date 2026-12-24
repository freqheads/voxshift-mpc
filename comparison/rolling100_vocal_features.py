"""Input-frozen relative pitch diagnostic for existing private native vocals.

``prepare`` freezes one explicitly named development clip's windows and source
observations before any output WAV is read. ``analyze`` checks the immutable
native capture/build/control bindings and measures all nine complete captures.
DSP Lab owns YIN, signals, audio I/O, metrics, provenance and scratch storage.
VoxShift owns this cohort, qualification policy and native capture semantics.
No command renders, exports, fits, installs or promotes audio or a plugin.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import warnings

import numpy as np

from dsp_lab.audio import read_float32_stereo, read_stereo
from dsp_lab.metrics import rms
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import sha256, write_json
from dsp_lab.signals import time_axis, tone
from dsp_lab.workspace import audio_workspace

from pitch_guard_vocals import identity
from realtime_vocals import (GRID, SOURCE_FILES, control_cases,
    decoded_hash, host_checks, meter_summary, require_ready, validate_frozen,
    worker_configuration)

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / 'tests/fixtures/rolling100-vocal-features-policy.json'
PIN = 'c9708385e89e8054c9dfe0c6010d3214826f5036'
ALLOWED = tuple(f'splice-{i:02d}' for i in range(1, 7)) + ('existing-vocal-0', 'existing-vocal-1')
RESERVED = ('splice-07', 'splice-08')


def clip_id(value):
    """Reject reserved/unknown IDs before resolving any supplied audio path."""
    if value not in ALLOWED:
        raise ValueError('Only an explicit development clip ID is permitted; reserved clips are blocked')
    return value


def policy():
    result = json.loads(POLICY.read_text())
    if (result.get('schema') != 'voxshift-rolling100-vocal-features-policy-v1' or
            result['allowed_clip_ids'] != list(ALLOWED) or
            result['reserved_clip_ids'] != list(RESERVED) or
            result['pitch_formant_grid_st'] != [list(row) for row in GRID]):
        raise ValueError('Unexpected vocal diagnostic policy/cohort')
    return result


def qualified(estimate, rules):
    return (estimate['voiced'] and estimate['confidence'] is not None and
            estimate['confidence'] >= rules['minimum_confidence'])


def cents(observed, reference):
    return float(1200. * np.log2(observed / reference))


def competitive_alternatives(estimate, rules):
    """Local interpretation of retained YIN candidates; never change selection."""
    if not estimate['voiced']:
        return []
    limits = rules['source_ambiguity']
    selected = estimate['candidates'][0]
    result = []
    for alternative in estimate['candidates'][1:]:
        ratio = alternative['period_samples'] / selected['period_samples']
        nearest = max(1, round(ratio))
        deviation = abs(cents(ratio, nearest))
        if (alternative['confidence'] >= selected['confidence'] - limits['competitive_confidence_gap_max'] and
                deviation > limits['integer_multiple_tolerance_cents']):
            result.append({'lag_samples': alternative['lag_samples'],
                           'period_multiple': ratio, 'integer_multiple_deviation_cents': deviation,
                           'confidence': alternative['confidence']})
    return result


def source_window(audio, rate, channel, start, stop, rules):
    middle = (start + stop) // 2
    estimates = [yin_f0(audio, rate, channel=channel, start_frame=a, stop_frame=b,
                      **rules['source_observer'])
                 for a, b in ((start, stop), (start, middle), (middle, stop))]
    observations_qualified = all(qualified(item, rules) for item in estimates)
    spread = (max(abs(cents(a['frequency_hz'], b['frequency_hz']))
                  for i, a in enumerate(estimates) for b in estimates[i + 1:])
              if observations_qualified else None)
    alternatives = [competitive_alternatives(item, rules) for item in estimates]
    reasons = []
    if not observations_qualified:
        reasons.append('source_unvoiced_or_low_confidence')
    if spread is not None and spread > rules['source_stationarity']['maximum_pairwise_cents']:
        reasons.append('source_nonstationary')
    if any(alternatives):
        reasons.append('source_competitive_noninteger_alternative')
    return {'channel': channel, 'start_frame': start, 'stop_frame': stop,
            'qualification': 'qualified_relative_source' if not reasons else 'source_inconclusive',
            'inconclusive_reasons': reasons, 'pairwise_spread_cents': spread,
            'competitive_noninteger_alternatives': alternatives,
            'full': estimates[0], 'first_half': estimates[1], 'second_half': estimates[2]}


def rich_source(rate, frames, fundamental, pitch, formant, channel, rules):
    """Named VoxShift source/ideal fixture; construction uses shared signals."""
    time = time_axis(rate, frames)
    signal = np.zeros(frames, dtype=np.float64)
    for harmonic in range(1, rules['calibration']['harmonics'] + 1):
        frequency = harmonic * fundamental * pitch
        if frequency >= rate / 2:
            continue
        mapped = frequency / formant
        envelope = (0.2 + np.exp(-0.5 * ((mapped - 700.) / 300.) ** 2) +
                    0.7 * np.exp(-0.5 * ((mapped - 1700.) / 500.) ** 2) +
                    0.4 * np.exp(-0.5 * ((mapped - 3000.) / 700.) ** 2))
        phase = 0.17 * harmonic * harmonic + 0.37 * channel
        signal += tone(time + phase / (2. * np.pi * frequency), frequency,
                       amplitude=0.12 / harmonic ** 1.1 * envelope)
    return signal


def calibrate(rate, frames, rules, destination):
    """Rich known-period ideal controls; does not invoke a plugin/renderer."""
    raw_rows, ideal_rows, error_rows = [], [], []
    for frequency in rules['calibration']['source_hz']:
        for channel in rules['windows']['channels']:
            source = rich_source(rate, frames, frequency, 1., 1., channel, rules)
            observed = source_window(source, rate, 0, 0, frames, rules)
            raw_rows.append({'source_hz': frequency, 'channel_phase': channel,
                             'observation': observed,
                             'error_cents': (cents(observed['full']['frequency_hz'], frequency)
                                             if observed['full']['voiced'] else None)})
            for p, f in GRID:
                pitch, formant = 2. ** (p / 12.), 2. ** (f / 12.)
                ideal = rich_source(rate, frames, frequency, pitch, formant, channel, rules)
                estimate = yin_f0(ideal, rate, **rules['output_observer'])
                error = cents(estimate['frequency_hz'], frequency * pitch) if estimate['voiced'] else None
                ideal_rows.append({'source_hz': frequency, 'channel_phase': channel,
                    'pitch_st': p, 'formant_st': f, 'observation': estimate, 'error_cents': error,
                    'within_25_cent_known_period_control': bool(qualified(estimate, rules) and
                        abs(error) <= rules['relative_pitch_criterion_cents'])})
    frequency = rules['calibration']['error_control_source_hz']
    for shift in rules['calibration']['error_control_cents']:
        signal = rich_source(rate, frames, frequency, 2. ** (shift / 1200.), 1., 0, rules)
        estimate = yin_f0(signal, rate, **rules['output_observer'])
        error = cents(estimate['frequency_hz'], frequency) if estimate['voiced'] else None
        error_rows.append({'declared_error_cents': shift, 'observation': estimate,
                           'observed_error_cents': error,
                           'out_of_25_cent_control_detected': bool(qualified(estimate, rules) and
                               abs(error) > rules['relative_pitch_criterion_cents'])})
    raw_ok = [row['observation']['qualification'] == 'qualified_relative_source' and
              row['error_cents'] is not None and abs(row['error_cents']) <= rules['relative_pitch_criterion_cents']
              for row in raw_rows]
    ideal_ok = [row['within_25_cent_known_period_control'] for row in ideal_rows]
    error_ok = [row['out_of_25_cent_control_detected'] for row in error_rows]
    summary = {'rich_source_controls': len(raw_rows), 'rich_source_controls_pass': sum(raw_ok),
               'rich_ideal_controls': len(ideal_rows), 'rich_ideal_controls_pass': sum(ideal_ok),
               'error_controls': len(error_rows), 'error_controls_detected': sum(error_ok),
               'all_known_period_controls_pass': all(raw_ok + ideal_ok + error_ok),
               'maximum_abs_rich_ideal_error_cents': max(abs(row['error_cents']) for row in ideal_rows
                                                          if row['error_cents'] is not None),
               'scope': 'Known-period rich synthetic observer controls only; no natural-vocal F0 oracle.'}
    write_json(destination, {'summary': summary, 'rich_sources': raw_rows,
                             'rich_ideals': ideal_rows, 'error_controls': error_rows})
    return summary


def native_bindings(native_path, ready_path, selected):
    """Reuse the existing native adapter's exact build/manifest/setup checks."""
    clip_id(selected)
    native = json.loads(native_path.read_text())
    if native.get('schema') != 'voxshift-realtime-natural-freeze-v3' or native.get('partition') != 'development':
        raise ValueError('Require the actual observer2 development native freeze')
    manifest = validate_frozen(native)
    ready = require_ready(ready_path, native, sha256(native_path))
    if native['dsp_lab'].get('source_commit') != PIN:
        raise ValueError('Unexpected native capture DSP Lab pin')
    originals = [row for row in manifest['records'] if row['id'] == selected]
    clips = [row for row in native['clips'] if row['id'] == selected]
    if len(originals) != 1 or len(clips) != 1:
        raise ValueError('Clip missing or duplicated in frozen development cohort')
    return native, ready, originals[0], clips[0]


def prepare(args):
    selected = clip_id(args.clip_id)
    rules = policy()
    runtime = identity(expected_pin=PIN)
    native_path, ready_path = args.native_freeze.resolve(strict=True), args.ready_flag.resolve(strict=True)
    native, ready, original, clip = native_bindings(native_path, ready_path, selected)
    rate = clip['rate']
    width = round(rate * rules['windows']['milliseconds'] / 1000.)
    hop = round(rate * rules['windows']['hop_milliseconds'] / 1000.)
    windows = [{'index': i, 'start_frame': start, 'stop_frame': start + width}
               for i, start in enumerate(range(0, clip['source_frames'] - width + 1, hop))]
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    sources = [Path(__file__).resolve(), POLICY, *SOURCE_FILES]
    freeze = {'schema': 'voxshift-rolling100-vocal-features-freeze-v1', 'status': 'input_windows_frozen',
        'created_at_utc': datetime.now(timezone.utc).isoformat(), 'clip_id': selected,
        'policy': rules, 'policy_path': str(POLICY), 'policy_sha256': sha256(POLICY),
        'adapter_sources_sha256': {str(path): sha256(path) for path in sources},
        'native_freeze_path': str(native_path), 'native_freeze_sha256': sha256(native_path),
        'ready_path': str(ready_path), 'ready_sha256': sha256(ready_path),
        'engine_source_sha256': native['engine_source_sha256'], 'profile_sha256': native['profile_sha256'],
        'library_sha256': native['build']['library_sha256'], 'clip': clip, 'dsp_lab': runtime,
        'window_frames': width, 'hop_frames': hop, 'windows': windows,
        'uncovered_trailing_frames': clip['source_frames'] - windows[-1]['stop_frame'],
        'no_output_audio_read': True, 'input_only_freeze_before_source_decode': True}
    # Durable prospective bounds and policy are written BEFORE source decoding.
    write_json(folder / 'input-window-freeze.json', freeze)
    try:
        path = Path(original['local_path']).resolve(strict=True)
        if sha256(path) != clip['source_sha256']:
            raise ValueError('Selected original source identity changed')
        with warnings.catch_warnings(record=True) as caught:
            audio = np.asarray(read_stereo(path, sample_rate=rate), dtype=np.float32)
        if audio.shape != (clip['source_frames'], 2):
            raise ValueError('Selected complete source frame/channel count changed')
        rows = [dict(index=window['index'], **source_window(audio, rate, channel,
                    window['start_frame'], window['stop_frame'], rules))
                for window in windows for channel in rules['windows']['channels']]
        source_file, calibration_file = folder / 'input-observations.json', folder / 'calibration.json'
        write_json(source_file, {'clip_id': selected, 'observations': rows,
                                'decode_warnings': [str(row.message) for row in caught]})
        calibration = calibrate(rate, width, rules, calibration_file)
        transport = np.concatenate((np.zeros((round(rate * .1), 2), dtype=np.float32), audio,
                                     np.zeros((rate, 2), dtype=np.float32)))
        freeze.update({'status': 'ready_for_output_analysis',
            'input_window_freeze_path': str(folder / 'input-window-freeze.json'),
            'input_window_freeze_sha256': sha256(folder / 'input-window-freeze.json'),
            'source_path': str(path), 'decoded_float32_sha256': decoded_hash(audio),
            'transport_float32_sha256': decoded_hash(transport), 'transport_frames': len(transport),
            'source_observations_path': str(source_file), 'source_observations_sha256': sha256(source_file),
            'calibration_path': str(calibration_file), 'calibration_sha256': sha256(calibration_file),
            'calibration_summary': calibration, 'source_channel_rms': [float(rms(audio[:, ch])) for ch in (0, 1)],
            'source_qualification_counts': dict(Counter(row['qualification'] for row in rows)),
            'source_inconclusive_reason_counts': dict(Counter(reason for row in rows for reason in row['inconclusive_reasons']))})
        if sha256(path) != clip['source_sha256']:
            raise ValueError('Selected original changed during input freeze')
        write_json(folder / 'freeze.json', freeze)
    except Exception as error:
        write_json(folder / 'failure.json', {'stage': 'input_only_prepare', 'error': repr(error),
                                            'no_output_audio_read': True})
        raise
    print(selected, 'input-only freeze ready', 'windows_per_channel=' + str(len(windows)), flush=True)


def validate_analysis_freeze(path, selected):
    clip_id(selected)
    freeze = json.loads(path.read_text())
    if (freeze.get('schema') != 'voxshift-rolling100-vocal-features-freeze-v1' or
            freeze.get('status') != 'ready_for_output_analysis' or freeze.get('clip_id') != selected):
        raise ValueError('Require a matching completed input-only freeze for the explicit clip ID')
    identity(expected_pin=PIN)
    for name, expected in freeze['adapter_sources_sha256'].items():
        if sha256(name) != expected:
            raise ValueError('Analysis adapter/policy/native adapter changed after freeze')
    for name in ('native_freeze', 'ready', 'input_window_freeze', 'source_observations', 'calibration'):
        if sha256(freeze[name + '_path']) != freeze[name + '_sha256']:
            raise ValueError('Frozen input-only dependency changed: ' + name)
    if freeze['policy'] != policy() or sha256(freeze['source_path']) != freeze['clip']['source_sha256']:
        raise ValueError('Input-only policy/original source changed')
    native, ready, original, clip = native_bindings(Path(freeze['native_freeze_path']), Path(freeze['ready_path']), selected)
    if (clip != freeze['clip'] or native['profile_sha256'] != freeze['profile_sha256'] or
            native['engine_source_sha256'] != freeze['engine_source_sha256'] or
            native['build']['library_sha256'] != freeze['library_sha256']):
        raise ValueError('Input-only freeze and actual native identities differ')
    return freeze, native


def validate_capture(summary, freeze, native, summary_path):
    """Bind a completed actual capture, not a renamed/unrelated audio file."""
    expected = {'schema': 'voxshift-realtime-natural-report-v3',
        'freeze_sha256': freeze['native_freeze_sha256'], 'policy_sha256': native['policy_sha256'],
        'manifest_sha256': native['manifest_sha256'], 'build': native['build'],
        'dsp_lab': native['dsp_lab'], 'ready_flag_sha256': freeze['ready_sha256'],
        'expected_latency_samples': 0, 'partition': 'development', 'cohort_ids': list(ALLOWED),
        'native_observer_version': 2, 'setup_settings': native['setup_settings'],
        'profile_sha256': native['profile_sha256'], 'retained_audio': True,
        'completed_cases': 72, 'all_signal_host_checks_pass': True}
    if any(summary.get(key) != value for key, value in expected.items()):
        raise ValueError('Native capture summary differs from input-frozen build/profile/transport')
    if Path(summary['freeze_path']).resolve() != Path(freeze['native_freeze_path']):
        raise ValueError('Capture freeze path mismatch')
    source = [row for row in summary['clips'] if row['id'] == freeze['clip_id']]
    if len(source) != 1:
        raise ValueError('Capture source identity missing/duplicated')
    for key in ('decoded_float32_sha256', 'transport_float32_sha256'):
        if source[0].get(key) != freeze[key]:
            raise ValueError('Capture source decoded/transport hash mismatch')
    if any(source[0].get(key) != value for key, value in freeze['clip'].items()):
        raise ValueError('Capture source metadata/hash mismatch')
    rows = [row for row in summary['cases'] if row['clip_id'] == freeze['clip_id']]
    expected_ids = [freeze['clip_id'] + '--' + row['id'] for row in control_cases()]
    if [row['id'] for row in rows] != expected_ids:
        raise ValueError('Require exactly nine original-order Pitch/Formant captures for this clip')
    with audio_workspace() as scratch:
        for row, controls in zip(rows, control_cases()):
            if (row['status'] != 'rendered' or row['controls'] != controls['controls'] or
                    row['rate'] != freeze['clip']['rate'] or row['signal']['frames'] != freeze['transport_frames'] or
                    row['signal']['declared_alignment_samples'] != 0 or not row['all_signal_host_checks_pass'] or
                    not all(row['checks'].values())):
                raise ValueError('Capture case control/rate/length/zero-alignment binding mismatch')
            config = scratch / 'expected-native-configuration.json'
            write_json(config, worker_configuration(native['build']['library'], row['rate'], row['controls'], 2))
            if sha256(config) != row['configuration_sha256']:
                raise ValueError('Actual host configuration hash mismatch')
            observation_path = summary_path.parent / row['observation_file']
            if sha256(observation_path) != row['observation_sha256']:
                raise ValueError('Actual native observation file changed')
            observed = json.loads(observation_path.read_text())
            checks = host_checks(observed, row['controls'], row['rate'], freeze['transport_frames'], 0,
                                 meter_summary(observed), 2, native['setup_settings'])
            if (not all(checks.values()) or observed.get('plugin_sha256') != native['build']['library_sha256'] or
                    observed.get('readback') != row['actual_readback'] or
                    observed.get('native_observation') != row['native_observation']):
                raise ValueError('Actual native library/readback/profile/rate/latency checks failed')
    return rows


def support_union_frames(rows):
    """VoxShift observation supports, not fitted delays or audible durations."""
    intervals = sorted((row['start_frame'], row['stop_frame']) for row in rows)
    merged = []
    for start, stop in intervals:
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(stop, merged[-1][1])
        else:
            merged.append([start, stop])
    return sum(stop - start for start, stop in merged)


def analyze(args):
    selected = clip_id(args.clip_id)
    freeze_path = args.freeze.resolve(strict=True)
    freeze, native = validate_analysis_freeze(freeze_path, selected)
    summary_path = args.capture_summary.resolve(strict=True)
    capture = json.loads(summary_path.read_text())
    cases = validate_capture(capture, freeze, native, summary_path)
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    source_rows = json.loads(Path(freeze['source_observations_path']).read_text())['observations']
    rules, rate = freeze['policy'], freeze['clip']['rate']
    preroll = round(rate * rules['transport']['preroll_milliseconds'] / 1000.)
    compact = {'schema': 'voxshift-rolling100-vocal-features-scalars-v1', 'clip_id': selected,
        'objective': rules['objective'], 'window_ms': 120, 'hop_ms': 60, 'channels': [0, 1],
        'source_qualification_counts': freeze['source_qualification_counts'],
        'source_inconclusive_reason_counts': freeze['source_inconclusive_reason_counts'],
        'source_frames': freeze['clip']['source_frames'], 'rate': rate,
        'windows_per_channel': len(freeze['windows']),
        'uncovered_trailing_frames': freeze['uncovered_trailing_frames'],
        'calibration': freeze['calibration_summary'], 'cases': [],
        'scope': 'Relative pitch consistency diagnostic; natural source/target F0 and sound quality are unproven. Dynamic/unqualified source windows are inconclusive. No formant/listening/latency/stereo-independence/default qualification.'}
    local = {'schema': 'voxshift-rolling100-vocal-features-local-v1', 'status': 'analyzing',
        'clip_id': selected, 'freeze_path': str(freeze_path), 'freeze_sha256': sha256(freeze_path),
        'capture_summary_path': str(summary_path), 'capture_summary_sha256': sha256(summary_path),
        'policy_sha256': freeze['policy_sha256'], 'engine_source_sha256': freeze['engine_source_sha256'],
        'library_sha256': freeze['library_sha256'], 'profile_sha256': freeze['profile_sha256'],
        'dsp_lab': freeze['dsp_lab'], 'cases': []}
    write_json(folder / 'local-report.json', local)
    try:
        for case in cases:
            wav = summary_path.parent / (case['id'] + '.wav')
            # Complete stereo native payload: no crop, resample or level change.
            audio = read_float32_stereo(wav, sample_rate=rate)
            if audio.shape != (freeze['transport_frames'], 2) or decoded_hash(audio) != case['signal']['output_sha256_float32']:
                raise ValueError('Complete actual native output payload/length changed')
            file_hash = sha256(wav)
            pitch = 2. ** (case['controls']['Pitch'] / 12.)
            rows = []
            for source in source_rows:
                start, stop = source['start_frame'], source['stop_frame']
                estimate = yin_f0(audio, rate, channel=source['channel'], start_frame=preroll + start,
                                  stop_frame=preroll + stop, **rules['output_observer'])
                source_ok = source['qualification'] == 'qualified_relative_source'
                output_ok = qualified(estimate, rules)
                expected = source['full']['frequency_hz'] * pitch if source['full']['voiced'] else None
                error = cents(estimate['frequency_hz'], expected) if estimate['voiced'] and expected else None
                ambiguity = competitive_alternatives(estimate, rules)
                if not source_ok:
                    outcome = 'source_inconclusive'
                elif not estimate['voiced']:
                    outcome = 'output_unvoiced_inconclusive'
                elif not output_ok:
                    outcome = 'output_low_confidence_inconclusive'
                elif ambiguity:
                    outcome = 'output_competitive_alternative_inconclusive'
                elif abs(error) <= rules['relative_pitch_criterion_cents']:
                    outcome = 'within_relative_25_cents'
                else:
                    outcome = 'outside_relative_25_cents'
                rows.append({'index': source['index'], 'channel': source['channel'],
                    'start_frame': start, 'stop_frame': stop,
                    'output_start_frame': preroll + start, 'output_stop_frame': preroll + stop,
                    'source_qualification': source['qualification'], 'outcome': outcome,
                    'source_observed_hz': source['full']['frequency_hz'], 'observed_source_times_pitch_hz': expected,
                    'relative_error_cents': error, 'output_competitive_noninteger_alternatives': ambiguity,
                    'output': estimate})
            outcomes = Counter(row['outcome'] for row in rows)
            comparable = [row for row in rows if row['outcome'] in ('within_relative_25_cents', 'outside_relative_25_cents')]
            errors = np.asarray([abs(row['relative_error_cents']) for row in comparable], dtype=float)
            per_channel = []
            for channel in (0, 1):
                selected_rows = [row for row in rows if row['channel'] == channel]
                eligible = [row for row in selected_rows if row['source_qualification'] == 'qualified_relative_source']
                per_channel.append({'channel': channel, 'outcome_counts': dict(Counter(row['outcome'] for row in selected_rows)),
                    'qualified_source_support_union_seconds': support_union_frames(eligible) / rate,
                    'outside_relative_support_union_seconds': support_union_frames([row for row in selected_rows if row['outcome'] == 'outside_relative_25_cents']) / rate})
            scalars = {'pitch_st': case['controls']['Pitch'], 'formant_st': case['controls']['Formant'],
                'outcome_counts': dict(outcomes), 'comparable_channel_windows': len(comparable),
                'comparable_fraction_all_channel_windows': len(comparable) / len(rows),
                'comparable_abs_cents_median': float(np.median(errors)) if len(errors) else None,
                'comparable_abs_cents_p95': float(np.percentile(errors, 95)) if len(errors) else None,
                'comparable_abs_cents_max': float(np.max(errors)) if len(errors) else None,
                'per_channel': per_channel}
            traces = folder / (case['id'] + '--windows.json')
            write_json(traces, {'clip_id': selected, 'pitch_st': case['controls']['Pitch'],
                                'formant_st': case['controls']['Formant'], 'windows': rows})
            if sha256(wav) != file_hash:
                raise ValueError('Native output changed while analyzing it')
            local['cases'].append({'id': case['id'], 'wav_path': str(wav), 'wav_sha256': file_hash,
                'native_float32_payload_sha256': case['signal']['output_sha256_float32'],
                'windows_path': str(traces), 'windows_sha256': sha256(traces),
                'channel_rms': [float(rms(audio[:, ch])) for ch in (0, 1)], 'scalars': scalars})
            compact['cases'].append(scalars)
            write_json(folder / 'local-report.json', local)
            write_json(folder / 'scalar-report.json', compact)
            print(selected, 'P=' + str(case['controls']['Pitch']), 'F=' + str(case['controls']['Formant']),
                  'outcomes=' + json.dumps(dict(outcomes), sort_keys=True), flush=True)
        validate_analysis_freeze(freeze_path, selected)
        if sha256(summary_path) != local['capture_summary_sha256']:
            raise ValueError('Capture summary changed during analysis')
        local['status'] = 'complete_relative_pitch_diagnostic'
        write_json(folder / 'local-report.json', local)
        compact['status'] = local['status']
        write_json(folder / 'scalar-report.json', compact)
    except Exception as error:
        local.update(status='analysis_aborted', error=repr(error))
        write_json(folder / 'local-report.json', local)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('prepare', help='Freeze one development clip input only; no output WAV is read')
    p.add_argument('--clip-id', required=True, choices=ALLOWED)
    p.add_argument('--native-freeze', required=True, type=Path)
    p.add_argument('--ready-flag', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    p.set_defaults(function=prepare)
    p = commands.add_parser('analyze', help='Measure all nine existing native files using an immutable input freeze')
    p.add_argument('--clip-id', required=True, choices=ALLOWED)
    p.add_argument('--freeze', required=True, type=Path)
    p.add_argument('--capture-summary', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    p.set_defaults(function=analyze)
    args = parser.parse_args()
    args.function(args)


if __name__ == '__main__':
    main()
