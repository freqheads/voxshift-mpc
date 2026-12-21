"""Bounded read-only P100 neutral audit; stored audio is never modified.

Run with the root's pinned DSP Lab interpreter. New scalar curves stay local;
only anonymous compact evidence is written beside this file. No hosting.
"""
import copy
import json
from pathlib import Path
import sys

import numpy as np

from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import band_energy_db, db, harmonic_components, rms
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100 import checked_file
from parameter100_features import _pitch_observation, windows
from parameter100_drive import measure_220_window

BASE = Path('/private/tmp/voxshift-p100-runs/baseline-001')
SS = Path('/private/tmp/voxshift-p100-runs/SS220-001')
BASE_SHA = 'b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'
SS_SHA = 'c1493b6e8d23f9bc925f19383b7350355a4761f92848238eb007dc72e8acbfab'
DELAYS = {'input': 0, 'native': 2048, 'reference': 2419}
PAD_DB = -2.708
PAD = 10 ** (PAD_DB / 20)
PROFILES = ('H125', 'H250', 'D220', 'D001', 'D002', 'D003', 'D004')
DEFAULTS = {'Output': 0., 'Pitch': 0., 'Formant': 0., 'Link': 0,
            'Mode': 0, 'Drive': 0., 'Mix': 100., 'Bypass': 0}
records = []


def load(record):
    path = checked_file(record)
    records.append(record)
    return json.loads(path.read_text())


def audio(record):
    values = read_float32_stereo(checked_file(record), 48000)
    checked_file(record)
    records.append(record)
    values.setflags(write=False)
    return values


def stats(values):
    return {'frames': len(values),
            'rms_dbfs_per_channel': [db(rms(values[:, c], dtype=np.float64)) for c in (0, 1)],
            'peak_per_channel': np.max(np.abs(values), axis=0).astype(float).tolist(),
            'dc_per_channel': np.mean(values, axis=0, dtype=np.float64).tolist(),
            'nonzero_frames': int(np.count_nonzero(np.any(values != 0, axis=1)))}


def residual(actual, predicted):
    error = actual.astype(float) - predicted.astype(float)
    error_rms, value_rms = rms(error), rms(actual, dtype=np.float64)
    corr = None
    if np.std(actual) > 0 and np.std(predicted) > 0:
        corr = float(np.corrcoef(actual.ravel(), predicted.ravel())[0, 1])
    return {'rms_dbfs': db(error_rms),
            'relative_to_actual_db': db(error_rms) - db(value_rms) if value_rms else None,
            'maximum_absolute_error': float(np.max(np.abs(error))), 'correlation': corr}


def delayed(source, delay):
    result = np.zeros_like(source)
    result[delay:] = source[:len(source) - delay] if delay else source
    return result


def bands(values, policy):
    spec = policy['analysis']['bands']
    result = band_energy_db(values, 48000, spec['edges_hz'], nperseg=spec['nperseg'],
                           noverlap=spec['noverlap'], power_floor=spec['power_floor'])
    return 10 * np.log10(np.mean(10 ** (result / 10), axis=-1))


def band_response(a, b, policy):
    spec = policy['analysis']['bands']
    indices = spec['shape_band_indices']
    a, b = a[indices], b[indices]
    mask_a = (a >= spec['active_absolute_floor_dbfs']) & (a >= np.max(a, axis=0) - spec['active_within_each_output_peak_db'])
    mask_b = (b >= spec['active_absolute_floor_dbfs']) & (b >= np.max(b, axis=0) - spec['active_within_each_output_peak_db'])
    mask = mask_a | mask_b
    delta = (np.maximum(b, spec['shape_floor_dbfs']) - np.maximum(a, spec['shape_floor_dbfs']))[mask]
    return {'active_band_channel_cells': int(np.sum(mask)),
            'gain_delta_db_min_max': [float(np.min(delta)), float(np.max(delta))] if len(delta) else None,
            'absolute_gain_error_rms_db': float(np.sqrt(np.mean(delta ** 2))) if len(delta) else None,
            'fixed_minus2_708dB_diagnostic_residual_rms_db': float(np.sqrt(np.mean((delta - PAD_DB) ** 2))) if len(delta) else None}


def pitch_summary(observations, source=None):
    freqs = [x['frequency_hz'] for x in observations if x['frequency_hz']]
    result = {'frames': len(observations), 'voiced_frames': sum(x['voiced'] for x in observations),
              'with_selected_period_frames': len(freqs),
              'first_minimum_hz_min_median_max': [float(np.min(freqs)), float(np.median(freqs)), float(np.max(freqs))] if freqs else None,
              'frames_with_multiple_candidates': sum(len(x['candidates']) > 1 for x in observations),
              'unvoiced_reasons': {reason: sum(x['reason'] == reason for x in observations)
                                  for reason in sorted({x['reason'] for x in observations if not x['voiced']})}}
    if source is not None:
        matched = [(a, b) for a, b in zip(source, observations) if a['frequency_hz'] and b['frequency_hz']]
        cents = [abs(1200 * np.log2(b['frequency_hz'] / a['frequency_hz'])) for a, b in matched]
        result.update(jointly_selected_frames=len(matched),
                      voiced_disagreement_frames=sum(a['voiced'] != b['voiced'] for a, b in zip(source, observations)),
                      first_minimum_absolute_cents_median_p95=[float(np.median(cents)), float(np.percentile(cents, 95))] if cents else None)
    return result


def public_row(row):
    """Selected scalar anchors only; complete scalar curves remain local."""
    complete = row['complete_recordings']
    result = {'profile': row['profile'], 'full_input': complete['input']['full'],
              'whole_native_delayed_input_null': complete['native']['delayed_input_null_full'],
              'whole_native_vs_reference_raw': row['native_vs_reference_raw_full'],
              'whole_native_vs_reference_fixed_delay': row['native_vs_reference_fixed_delay_full_preserving_every_sample'],
              'processor': {}, 'windows': []}
    for side in ('native', 'reference'):
        data = complete[side]
        if side == 'native':
            result['processor'][side] = {'full': data['full'],
                'raw_preroll_peak_per_channel': data['raw_preroll_0_12000']['peak_per_channel'],
                'first100ms_body_rms_dbfs_per_channel': data['first100ms_of_body_after_fixed_delay']['rms_dbfs_per_channel'],
                'tail_peak_per_channel': data['tail_after_delayed_source_end']['peak_per_channel'],
                'preroll_equals_zero_capture_exactly': data['preroll_equals_zero_capture_exactly']}
        else:
            result['processor'][side] = {key: data[key] for key in (
                'full', 'raw_preroll_0_12000', 'first100ms_of_body_after_fixed_delay',
                'tail_after_delayed_source_end', 'preroll_equals_zero_capture_exactly')}
    for win in row['windows']:
        output = {'source_time_frames': win['source_time_frames'],
                  'input_rms_dbfs_per_channel': win['rms_dbfs_per_channel']['input'],
                  'input_first_YIN_hz': win['input_first_YIN_hz'], 'processor': {}}
        for side in ('native', 'reference'):
            source = win['processor'][side]
            names = ['rms_gain_db_per_channel', 'bands_vs_input', 'first_YIN_hz', 'YIN_voiced', 'YIN_candidate_count']
            if side == 'reference':
                names.append('fixed_pad_diagnostic')
            output['processor'][side] = {key: source[key] for key in names}
            if 'known_harmonic_response' in source:
                output['processor'][side]['known_harmonic_response'] = {key: value
                    for key, value in source['known_harmonic_response'].items()
                    if side == 'reference' or key != 'selected_harmonics'}
            if 'known_220Hz_response' in win:
                output['processor'][side]['known220Hz'] = [{k: c[k] for k in (
                    'h1_gain_db', 'rms_gain_db', 'thd_h2_h8_db', 'dc_linear')}
                    for c in win['known_220Hz_response'][side]]
        result['windows'].append(output)
    if 'voicing' in row:
        result['voicing'] = row['voicing']
    return result


def main():
    baseline = load({'path': str(BASE / 'report.json'), 'sha256': BASE_SHA})
    supplement = load({'path': str(SS / 'report.json'), 'sha256': SS_SHA})
    assert baseline['status'] == 'complete_measured_baseline' and baseline['completed_audio_outputs'] == 338
    assert supplement['completed_audio_outputs'] == 14
    plan = load({'path': str(BASE / 'plan.json'), 'sha256': baseline['plan_sha256']})
    policy = plan['policy']
    zero = {side: audio(baseline['captures'][side]['SILENCE']['output']) for side in ('native', 'reference')}
    rows, detailed = [], []
    for profile in PROFILES:
        row = next(x for x in baseline['rows'] if x['profile'] == profile and x['controls'] == DEFAULTS)
        values = {'input': audio(baseline['inputs'][profile])}
        feature = {}
        for side in ('native', 'reference'):
            capture = baseline['captures'][side][row[side + '_id']]
            assert capture['controls'] == DEFAULTS
            manifest = load(capture['manifest'])
            assert manifest['sample_rate'] == 48000 and manifest['block_size'] == 128
            feature[side] = load(capture['measurement'])
            assert feature[side]['fixed_neutral_time']['measured_neutral_delay_added_frames'] == DELAYS[side]
            values[side] = audio(capture['output'])
        body_end = 12000 + round(policy['profiles'][profile]['body_seconds'] * 48000)
        out = {'profile': profile, 'complete_recordings': {}, 'windows': []}
        for side, value in values.items():
            delay = DELAYS[side]
            out['complete_recordings'][side] = {'full': stats(value),
                'raw_preroll_0_12000': stats(value[:12000]),
                'source_body_after_fixed_delay': stats(value[12000 + delay:body_end + delay]),
                'first100ms_of_body_after_fixed_delay': stats(value[12000 + delay:16800 + delay]),
                'last100ms_of_body_after_fixed_delay': stats(value[body_end + delay - 4800:body_end + delay]),
                'tail_after_delayed_source_end': stats(value[body_end + delay:])}
            if side != 'input':
                prediction = delayed(values['input'], delay)
                out['complete_recordings'][side]['delayed_input_null_full'] = residual(value, prediction)
                out['complete_recordings'][side]['fixed_pad_diagnostic_full'] = residual(value, prediction.astype(float) * PAD)
                out['complete_recordings'][side]['preroll_equals_zero_capture_exactly'] = bool(np.array_equal(value[:12000], zero[side][:12000]))
        n, r = values['native'], values['reference']
        extended_n, extended_r = np.zeros((len(n) + 371, 2)), np.zeros((len(n) + 371, 2))
        extended_n[371:] = n
        extended_r[:len(r)] = r
        out['native_vs_reference_raw_full'] = residual(r, n)
        out['native_vs_reference_fixed_delay_full_preserving_every_sample'] = residual(extended_r, extended_n)
        local = {'profile': profile, 'full_feature_records': copy.deepcopy(feature), 'input_pitch_observations': [], 'harmonic_curves': []}
        for index, (start, stop) in enumerate(windows(profile, policy)):
            segments = {s: v[start + DELAYS[s]:stop + DELAYS[s]] for s, v in values.items()}
            levels = {s: [db(rms(v[:, c], dtype=np.float64)) for c in (0, 1)] for s, v in segments.items()}
            input_bands = bands(segments['input'], policy)
            inpitch = _pitch_observation(values['input'], start, stop, policy)
            local['input_pitch_observations'].append(inpitch)
            win = {'index': index, 'source_time_frames': [start, stop], 'rms_dbfs_per_channel': levels,
                   'input_first_YIN_hz': inpitch['frequency_hz'], 'processor': {}}
            for side in ('native', 'reference'):
                f = feature[side]['fixed_neutral_time']['windows'][index]
                win['processor'][side] = {'rms_gain_db_per_channel': (np.array(levels[side]) - levels['input']).tolist(),
                    'delayed_input_null': residual(segments[side], segments['input']),
                    'fixed_pad_diagnostic': residual(segments[side], segments['input'].astype(float) * PAD),
                    'bands_vs_input': band_response(input_bands, np.asarray(f['band_mean_power_dbfs']), policy),
                    'first_YIN_hz': f['pitch']['frequency_hz'], 'YIN_voiced': f['pitch']['voiced'],
                    'YIN_candidate_count': len(f['pitch']['candidates'])}
            if profile in ('H125', 'H250'):
                f0 = policy['profiles'][profile]['f0_hz']
                count = int(8000 // f0)
                components = {s: harmonic_components(v, f0, 48000, start_frame=start + DELAYS[s],
                              stop_frame=stop + DELAYS[s], max_harmonics=count) for s, v in values.items()}
                input_db = np.asarray([db(abs(c)) for c in components['input']])
                active = (input_db >= -80) & (input_db >= np.max(input_db) - 50)
                curve = {'frequency_hz': (np.arange(1, count + 1) * f0).tolist(), 'input_harmonic_dbfs': input_db.tolist(), 'processor': {}}
                for side in ('native', 'reference'):
                    gain = np.asarray([db(abs(c)) for c in components[side]]) - input_db
                    phase = np.angle(components[side] / components['input'] * np.exp(2j * np.pi * np.arange(1, count + 1) * f0 * DELAYS[side] / 48000), deg=True)
                    curve['processor'][side] = {'gain_db': gain.tolist(), 'fixed_delay_corrected_phase_degrees': phase.tolist()}
                    win['processor'][side]['known_harmonic_response'] = {'active_harmonics': int(np.sum(active)),
                        'gain_db_min_max': [float(np.min(gain[active])), float(np.max(gain[active]))],
                        'fixed_pad_diagnostic_gain_residual_rms_db': float(np.sqrt(np.mean((gain[active] - PAD_DB) ** 2))),
                        'fixed_delay_corrected_phase_degrees_min_max': [float(np.min(phase[active])), float(np.max(phase[active]))],
                        'selected_harmonics': [{'hz': (k + 1) * f0, 'gain_db': float(gain[k]), 'phase_degrees': float(phase[k])}
                            for k in range(count) if (k + 1) * f0 in (125, 250, 500, 750, 1000, 1500, 3000, 6000, 8000)]}
                local['harmonic_curves'].append(curve)
            if profile == 'D220':
                peak = policy['profiles'][profile]['plateau_peak_dbfs'][index]
                win['known_220Hz_response'] = {s: measure_220_window(v, peak, start + DELAYS[s], stop + DELAYS[s], policy)['channels']
                                              for s, v in values.items()}
            out['windows'].append(win)
        if profile.startswith('D00'):
            first, last = policy['analysis']['natural_pitch_source_body_frames']
            length, hop = (policy['analysis'][name] for name in ('natural_pitch_frames', 'natural_pitch_hop'))
            observations = [_pitch_observation(values['input'], start, start + length, policy)
                            for start in range(first, last - length + 1, hop)]
            local['input_pitch_trajectory'] = observations
            out['voicing'] = {'input': pitch_summary(observations)}
            quiet = [index for index, observation in enumerate(observations) if observation['reason'] == 'below_rms_floor']
            out['voicing']['input']['source_below_floor_frame_count'] = len(quiet)
            if quiet:
                out['voicing']['input']['source_below_floor_rms_min_median_max'] = [
                    float(f([observations[index]['rms'] for index in quiet])) for f in (np.min, np.median, np.max)]
            for side in ('native', 'reference'):
                recorded = [x['observation'] for x in feature[side]['fixed_neutral_time']['pitch_frames']]
                out['voicing'][side] = pitch_summary(recorded, observations)
                if quiet:
                    out['voicing'][side]['at_source_below_floor_frames_rms_min_median_max'] = [
                        float(f([recorded[index]['rms'] for index in quiet])) for f in (np.min, np.median, np.max)]
        rows.append(out)
        detailed.append(local)
    zero_report = {s: {'full': stats(v), 'preroll': stats(v[:12000]),
                       'source_body_clock': stats(v[12000 + DELAYS[s]:108000 + DELAYS[s]]),
                       'tail_after_source_clock': stats(v[108000 + DELAYS[s]:]),
                       'first_nonzero_frame': int(np.flatnonzero(np.any(v != 0, axis=1))[0]) if np.any(v) else None,
                       'consecutive_halfsecond_windows': [stats(v[start:min(start + 24000, len(v))]) for start in range(0, len(v), 24000)]}
                   for s, v in zero.items()}
    ss_rows = []
    for side in ('native', 'reference'):
        capture = next(c for c in supplement['captures'][side] if c['controls'] == DEFAULTS)
        measurement = load(capture['measurement'])
        ss_rows.append({'processor': side, 'complete_recording_statistics': stats(audio(capture['output'])),
                        'windows': copy.deepcopy(measurement)})
    # Recheck every file read. Only counts and parent report hashes go public.
    for record in records:
        checked_file(record)
    local_path = BASE.parent / 'agent019-actual-neutral-full-scalars.json'
    write_json(local_path, {'complete_rows': rows, 'full_feature_and_harmonic_curves': detailed, 'SS220': ss_rows, 'zero': zero_report})
    public_zero = {side: {key: value for key, value in report.items() if key != 'consecutive_halfsecond_windows'}
                   for side, report in zero_report.items()}
    public_zero['reference']['selected_zero_level_anchors'] = [
        {'recording_frames': [index * 24000, min((index + 1) * 24000, 156000)],
         **zero_report['reference']['consecutive_halfsecond_windows'][index]}
        for index in (0, 1, 2, 6)]
    result = {'schema': 'voxshift-p100-agent019-actual-neutral-v1',
        'status': 'measured_source_driven_neutral_baseline_no_changes',
        'baseline_report_sha256': BASE_SHA, 'SS220_report_sha256': SS_SHA,
        'reproducer_sha256': sha256(Path(__file__)),
        'controls': DEFAULTS, 'sample_rate': 48000, 'block_size': 128,
        'fixed_measured_delays_frames': DELAYS,
        'diagnostic_constant_gain': {'db': PAD_DB, 'linear': PAD,
            'selection': 'fixed prior220Hz H1 approximation; same value for every profile/level/channel; never fitted or applied to stored PCM'},
        'scope': {'anonymous_natural_profiles': ['D001','D002','D003','D004'], 'verified_file_record_reads_including_duplicates': len(records),
            'all_read_files_rehashed_after_analysis': True, 'hosts': 0, 'renders': 0, 'heldout_reads': 0, 'source_changes': [],
            'production_contract': 'preserve transparent native2048-frame delayed null; no neutral pad or generated startup/noise'},
        'method': {'full_comparison': 'Raw full recordings; fixed comparison pads only coordinates to retain every sample including preroll/tail; no fitted gain/delay/polarity/DC',
            'fixed_diagnostic': 'Compare unchanged output against source times fixed minus2.708dB only as separate diagnostic',
            'bands': 'Existing P100 active-union mask/floors and DSP Lab band_energy_db; no profiled per-case mean offset',
            'pitch': 'Existing target-independent YIN helper, all alternatives local; first minimum is not an adjudicated F0 family',
            'harmonics': 'DSP Lab exact known-excitation projection with fixed impulse delay phase correction; no fitted phase/delay',
            'readback': 'Root-verified controls/manifests retained; native Output readback differs from0 by7.15e-7dB'},
        'zero_capture': public_zero, 'rows': [public_row(row) for row in rows],
        'SS220_neutral': [{'processor': row['processor'], 'windows': [
            {'input_peak_dbfs': w['input_peak_dbfs'], 'channels': [
                {key: c[key] for key in ('h1_gain_db', 'rms_gain_db', 'dc_linear', 'thd_h2_h8_db')}
                for c in w['channels']]}
            for w in row['windows']['fixed_neutral_time']['windows']]} for row in ss_rows],
        'limits': ['No fidelity pass threshold or listening verdict.',
            'A fixed peak delay does not remove frequency-dependent phase or processing.',
            'Neutral reference ZERO has measurable input-independent output; it remains in every raw metric and is never subtracted.',
            'Quiet D002 is retained; missing/ambiguous YIN estimates remain inconclusive.',
            'Single48kHz/block128/fresh-instance neutral captures; not a universal reference transfer function.',
            'Full scalar/harmonic/pitch curves stay local; no private source manifest, names, individual PCM hashes or audio are public.']}
    write_json(ROOT / 'evidence/parameter-100/agent019-actual-neutral.json', result)
    print(json.dumps({'status': result['status'], 'rows': len(rows), 'verified_reads': len(records), 'evidence_bytes': (ROOT / 'evidence/parameter-100/agent019-actual-neutral.json').stat().st_size}))


if __name__ == '__main__':
    main()
