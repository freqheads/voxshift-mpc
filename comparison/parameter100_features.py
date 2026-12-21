"""P100 fixture equations and signal descriptors; DSP Lab owns primitives.

This module owns VoxShift's named stimulus/measurement policy. It does not
host plugins, normalize captured output, select a fundamental by its target,
or assert perceptual equivalence. Frequencies are Hz, levels dBFS, times frames.
"""
import math

import numpy as np
from scipy.signal import find_peaks, periodogram

from dsp_lab.metrics import band_energy_db, db, harmonic_levels, rms
from dsp_lab.pitch import yin_f0
from dsp_lab.signals import linear_fade, stereo, time_axis, tone


def envelope(frequency):
    """The declared synthetic H-family magnitude envelope, arbitrary units."""
    v = np.asarray(frequency, dtype=float)
    return (.03 * np.exp(-v / 9000) + np.exp(-.5 * ((v - 800) / 180) ** 2)
            + .7 * np.exp(-.5 * ((v - 1600) / 240) ** 2)
            + .5 * np.exp(-.5 * ((v - 3200) / 360) ** 2))


def _harmonic_body(f0, seconds, rate, level_db):
    time = time_axis(rate, round(seconds * rate))
    harmonics = np.arange(1, math.floor(.45 * rate / f0) + 1)
    amplitudes = envelope(harmonics * f0)
    gain = 10 ** (level_db / 20) / np.sqrt(.5 * np.sum(amplitudes ** 2))
    body = sum(tone(time + 1 / (4 * k * f0), k * f0, amplitude)
               for k, amplitude in zip(harmonics, amplitudes)) * gain
    return body, float(gain)


def fixture(name, policy, natural_body=None):
    """Return declared stereo float32 input and detached preparation metadata.

    Natural bodies must already be finite 48 kHz stereo float32 with exactly
    two seconds; they are copied unchanged into the common preroll/tail.
    Synthetic gains are input design constants, never fitted to target output.
    """
    rate = policy['sample_rate']
    spec = policy['profiles'][name]
    kind = spec['kind']
    before, after = (round(policy[key] * rate) for key in ('preroll_seconds', 'tail_seconds'))
    seconds = spec.get('body_seconds', 0)
    count = round(seconds * rate)
    meta = {'profile': name, 'kind': kind, 'sample_rate': rate,
            'preparation': 'P100 profile; input gain only; no captured-output normalization'}
    if kind == 'impulse':
        data = np.zeros((spec['frames'], 2), np.float32)
        data[spec['impulse_frame']] = spec['amplitudes']
        return data, meta
    time = time_axis(rate, count)
    if kind == 'known_harmonic_envelope':
        body, gain = _harmonic_body(spec['f0_hz'], seconds, rate, spec['body_rms_dbfs_before_fade'])
        body *= linear_fade(time, seconds, spec['edge_fade_seconds'])
        meta['fixed_input_gain'] = gain
    elif kind == 'gated_H125':
        body, gain = _harmonic_body(125, seconds, rate, -18)
        gate = np.zeros(count)
        for start, stop in spec['body_on_intervals_seconds']:
            selected = (time >= start) & (time < stop)
            local = time[selected] - start
            gate[selected] = linear_fade(local, stop - start, spec['edge_fade_seconds'])
        body *= gate
        meta['fixed_input_gain'] = gain
    elif kind == 'phase_continuous_sine_level_ladder':
        levels = 10 ** (np.asarray(spec['plateau_peak_dbfs']) / 20)
        amplitude = np.repeat(levels, round(spec['plateau_seconds'] * rate))[:count].copy()
        ramp = round(spec['transition_seconds'] * rate)
        for step in range(1, len(levels)):
            start = round(step * spec['plateau_seconds'] * rate)
            amplitude[start:start + ramp] = np.linspace(levels[step - 1], levels[step], ramp, endpoint=False)
        body = tone(time, spec['f0_hz']) * amplitude
        meta['level_transition_policy'] = 'forward linear amplitude ramp at each one-second boundary; sine phase0'
    elif kind == 'phase_continuous_harmonic_note_steps':
        frequencies = 440 * 2 ** ((np.asarray(spec['midi_A440']) - 69) / 12)
        f0 = np.repeat(frequencies, round(spec['plateau_seconds'] * rate))[:count]
        phase = 2 * np.pi * np.concatenate(([0.], np.cumsum(f0[:-1]))) / rate
        harmonics = np.arange(1, math.floor(.45 * rate / max(frequencies)) + 1)
        gain = 10 ** (spec['body_rms_dbfs_before_fade'] / 20) / np.sqrt(.5 * np.sum(envelope(harmonics * frequencies[0]) ** 2))
        body = sum(envelope(k * f0) * np.cos(k * phase) for k in harmonics) * gain
        body *= linear_fade(time, seconds, spec['edge_fade_seconds'])
        meta.update(fixed_input_gain=float(gain), harmonic_count=len(harmonics),
                    gain_reference='analytic first-plateau harmonic energy; same gain for every plateau',
                    phase_policy='phase[0]=0; integrate previous-sample f0; harmonics bounded by maximum f0')
    elif kind == 'asymmetric_fixed_stereo':
        body = stereo(tone(time, spec['left_f0_hz'], spec['left_peak']),
                      tone(time, spec['right_f0_hz'], spec['right_peak']))
    elif kind == 'zero':
        body = np.zeros(count)
    elif kind == 'private_clean_monophonic_vocal':
        body = np.asarray(natural_body)
        if body.dtype != np.float32 or body.shape != (count, 2) or not np.isfinite(body).all():
            raise ValueError('Natural body must be exact finite stereo float32 at the declared frame count')
        meta['preparation'] = 'prepared natural body preserved byte-for-byte; common silence padding only'
    else:
        raise ValueError('Unsupported P100 profile kind: ' + kind)
    body = stereo(body) if body.ndim == 1 else body.astype(np.float32, copy=False)
    data = np.zeros((before + count + after, 2), np.float32)
    data[before:before + count] = body
    if data.shape != (spec['frames'], 2) or not np.isfinite(data).all():
        raise ValueError('Fixture frame/rate/finite contract mismatch: ' + name)
    return data, meta


def shape_fit(frequencies, levels_dbfs, policy):
    """Profile one common dB offset in the declared synthetic shape diagnostic.

    The offset never changes captured audio or absolute features. Full losses,
    levels and near-minimum width are returned without an uncalibrated pass flag.
    """
    spec = policy['analysis']['shape_fixture_fit']
    frequencies, levels = np.asarray(frequencies, float), np.asarray(levels_dbfs, float)
    if frequencies.ndim != 1 or frequencies.shape != levels.shape or not np.isfinite(frequencies).all() or not np.isfinite(levels).all():
        raise ValueError('Matching finite 1-D harmonic Hz and dBFS arrays required')
    low, high = spec['frequency_band_hz']
    selected = (frequencies >= low) & (frequencies <= high)
    frequencies, levels = frequencies[selected], levels[selected]
    start, stop, step = spec['shift_grid_st']
    grid = np.arange(round((stop - start) / step) + 1) * step + start
    result = {'harmonic_count': len(levels), 'frequencies_hz': frequencies.tolist(),
              'raw_levels_dbfs': levels.tolist(), 'shift_st': None,
              'profiled_level_offset_db': None, 'fit_rms_db': None,
              'near_minimum_width_st': None, 'near_minimum_delta_db2': .25,
              'shift_grid_st': grid.tolist(), 'loss_curve_db2': [],
              'confidence': 'descriptive; identifiability calibration/interpretation is separate'}
    if len(levels) < 2:
        return result
    clamped = np.maximum(levels, policy['analysis']['bands']['shape_floor_dbfs'])
    predicted = 20 * np.log10(envelope(frequencies[None, :] / 2 ** (grid[:, None] / 12)))
    offsets = np.mean(clamped[None, :] - predicted, axis=1)
    losses = np.mean((clamped[None, :] - predicted - offsets[:, None]) ** 2, axis=1)
    best = int(np.argmin(losses))
    near = grid[losses <= losses[best] + .25]
    result.update(shift_st=float(grid[best]), profiled_level_offset_db=float(offsets[best]),
                  fit_rms_db=float(np.sqrt(losses[best])),
                  near_minimum_width_st=float(near[-1] - near[0]), loss_curve_db2=losses.tolist())
    return result


def _pitch_observation(audio, start, stop, policy):
    spec = policy['analysis']['yin']
    result = yin_f0(audio, policy['sample_rate'], fmin=spec['fmin_hz'], fmax=spec['fmax_hz'],
                    threshold=spec['threshold'], rms_floor=spec['rms_floor'],
                    start_frame=start, stop_frame=stop, channel=0)
    compact = {key: result[key] for key in ('voiced', 'reason', 'frequency_hz', 'period_samples', 'rms', 'confidence', 'candidates')}
    # Broad spectral observations are not target-guided fundamental selection.
    frequency, power = periodogram(audio[start:stop, 0], fs=policy['sample_rate'], window='hann',
                                   detrend=False, scaling='density')
    peaks = find_peaks(power)[0]
    peaks = [int(i) for i in peaks if 30 <= frequency[i] <= 8000]
    peaks = sorted(peaks, key=lambda i: float(power[i]), reverse=True)[:12]
    compact['dominant_spectral_partials'] = [{'frequency_hz': float(frequency[i]),
                                            'power_dbfs_per_hz': float(10 * np.log10(max(float(power[i]), 1e-30)))} for i in peaks]
    compact['interpretation'] = 'First YIN minimum and strongest partial are observations, not an adjudicated fundamental family.'
    return compact


def windows(profile_id, policy):
    spec = policy['profiles'][profile_id]
    if profile_id == 'D220':
        return policy['analysis']['D220_source_time_plateau_frames']
    if profile_id == 'CSTEP':
        return policy['analysis']['CSTEP_source_time_plateau_frames']
    if spec['kind'] == 'private_clean_monophonic_vocal':
        return [policy['analysis'].get('natural_feature_source_time_frames',
                                       policy['analysis']['natural_pitch_source_body_frames'])]
    return [policy['analysis']['H_source_time_frames']]


def measure_audio(audio, profile_id, policy, neutral_delay=0):
    """Measure complete raw audio and source-time windows shifted by one delay.

    ``neutral_delay`` is the independently measured neutral impulse peak delay,
    never a fitted per-case offset. Full peaks/levels include startup and tails.
    YIN curves are summarized by all candidate periods; original audio remains
    available for selected detailed diagnostics under the capture retention rule.
    """
    spec, rate = policy['profiles'][profile_id], policy['sample_rate']
    if audio.dtype != np.float32 or audio.shape != (spec['frames'], 2) or not np.isfinite(audio).all():
        raise ValueError('Complete finite stereo float32 output required')
    if not isinstance(neutral_delay, int):
        raise ValueError('Integer measured neutral delay required')
    before = round(policy['preroll_seconds'] * rate)
    body_end = before + round(spec.get('body_seconds', 0) * rate)
    full = {'frames': len(audio), 'sample_rate': rate,
            'peak_per_channel': np.max(np.abs(audio), axis=0).astype(float).tolist(),
            'rms_per_channel': [rms(audio[:, channel], dtype=np.float64) for channel in range(2)],
            'dc_per_channel': np.mean(audio.astype(float), axis=0).tolist(),
            'at_or_above_unit_full_scale_samples': np.sum(np.abs(audio) >= 1, axis=0).astype(int).tolist(),
            'leading_peak': float(np.max(np.abs(audio[:before]))),
            'tail_peak': float(np.max(np.abs(audio[body_end:]))) if body_end < len(audio) else 0.,
            'left_right_max_difference': float(np.max(np.abs(audio[:, 0] - audio[:, 1])))}
    bands = policy['analysis']['bands']
    result = {'full': full, 'measured_neutral_delay_added_frames': neutral_delay, 'windows': []}
    for index, (source_start, source_stop) in enumerate(windows(profile_id, policy)):
        start, stop = source_start + neutral_delay, source_stop + neutral_delay
        if not 0 <= start < stop <= len(audio):
            raise ValueError('Declared source-time analysis window exceeds retained output')
        segment = audio[start:stop]
        band_db = band_energy_db(segment, rate, bands['edges_hz'], nperseg=bands['nperseg'],
                                 noverlap=bands['noverlap'], power_floor=bands['power_floor'])
        mean_band = 10 * np.log10(np.mean(10 ** (band_db / 10), axis=-1))
        pitch = _pitch_observation(audio, start, stop, policy)
        item = {'index': index, 'source_time_frames': [source_start, source_stop],
                'observed_frames': [start, stop], 'band_mean_power_dbfs': mean_band.tolist(),
                'rms_per_channel': [rms(segment[:, ch], dtype=np.float64) for ch in range(2)],
                'pitch': pitch}
        if profile_id == 'D220':
            item['drive_harmonic_levels_dbfs'] = harmonic_levels(audio, 220, rate, start_frame=start,
                                                               stop_frame=stop, max_harmonics=8, channel=0)
        if profile_id in ('H125', 'H250') and pitch['frequency_hz'] is not None:
            f0 = pitch['frequency_hz']
            levels = harmonic_levels(audio, f0, rate, start_frame=start, stop_frame=stop,
                                      max_harmonics=min(256, int(8000 // f0)), channel=0)
            item['harmonic_frequencies_hz'] = (np.arange(1, len(levels) + 1) * f0).tolist()
            item['harmonic_levels_dbfs'] = levels
            item['shape_fit'] = shape_fit(item['harmonic_frequencies_hz'], levels, policy)
        result['windows'].append(item)
    if spec['kind'] == 'private_clean_monophonic_vocal':
        first, last = policy['analysis']['natural_pitch_source_body_frames']
        length, hop = (policy['analysis'][name] for name in ('natural_pitch_frames', 'natural_pitch_hop'))
        result['pitch_frames'] = [
            {'source_time_frames': [start, start + length],
             'observation': _pitch_observation(audio, start + neutral_delay,
                                               start + length + neutral_delay, policy)}
            for start in range(first, last - length + 1, hop)]
    return result


def compare_features(reference, candidate, policy):
    """Compare declared features; absolute errors and shape-only offset stay separate."""
    if len(reference['windows']) != len(candidate['windows']):
        raise ValueError('Reference and candidate window rosters differ')
    spec = policy['analysis']['bands']
    results = []
    for ref, cand in zip(reference['windows'], candidate['windows']):
        a, b = np.asarray(ref['band_mean_power_dbfs']), np.asarray(cand['band_mean_power_dbfs'])
        indices = spec['shape_band_indices']
        a, b = a[indices], b[indices]
        active_a = (a >= spec['active_absolute_floor_dbfs']) & (a >= np.max(a, axis=0) - spec['active_within_each_output_peak_db'])
        active_b = (b >= spec['active_absolute_floor_dbfs']) & (b >= np.max(b, axis=0) - spec['active_within_each_output_peak_db'])
        active = active_a | active_b
        delta = np.maximum(b, spec['shape_floor_dbfs']) - np.maximum(a, spec['shape_floor_dbfs'])
        selected = delta[active]
        offset = float(np.mean(selected)) if len(selected) else None
        ra, rb = ref['pitch']['frequency_hz'], cand['pitch']['frequency_hz']
        results.append({'index': ref['index'], 'active_band_channel_cells': int(np.sum(active)),
                        'candidate_only_active_band_channel_cells': int(np.sum(active_b & ~active_a)),
                        'absolute_band_rms_error_db': float(np.sqrt(np.mean(selected ** 2))) if len(selected) else None,
                        'shape_only_profiled_level_offset_db': offset,
                        'shape_only_rms_error_db': float(np.sqrt(np.mean((selected - offset) ** 2))) if len(selected) else None,
                        'rms_level_delta_db_per_channel': [db(bv) - db(av) for av, bv in zip(ref['rms_per_channel'], cand['rms_per_channel'])],
                        'first_YIN_frequency_delta_cents': float(1200 * np.log2(rb / ra)) if ra and rb else None,
                        'pitch_interpretation': 'Unadjudicated first-minimum comparison; consult retained alternatives and spectral witnesses.'})
    trajectory = None
    if 'pitch_frames' in reference or 'pitch_frames' in candidate:
        left, right = reference.get('pitch_frames', []), candidate.get('pitch_frames', [])
        if len(left) != len(right):
            raise ValueError('Natural pitch-frame rosters differ')
        pairs = []
        for a, b in zip(left, right):
            if a['source_time_frames'] != b['source_time_frames']:
                raise ValueError('Natural pitch-frame source times differ')
            fa, fb = a['observation']['frequency_hz'], b['observation']['frequency_hz']
            pairs.append({'source_time_frames': a['source_time_frames'],
                          'reference_voiced': a['observation']['voiced'],
                          'candidate_voiced': b['observation']['voiced'],
                          'first_minimum_delta_cents': float(1200 * np.log2(fb / fa)) if fa and fb else None})
        deltas = [abs(row['first_minimum_delta_cents']) for row in pairs if row['first_minimum_delta_cents'] is not None]
        trajectory = {'frames': pairs, 'jointly_selected_period_count': len(deltas), 'total_frame_count': len(pairs),
                      'first_minimum_median_absolute_cents': float(np.median(deltas)) if deltas else None,
                      'first_minimum_p95_absolute_cents': float(np.percentile(deltas, 95)) if deltas else None,
                      'interpretation': 'Unadjudicated first-period diagnostic; missing/unvoiced coverage retained, all hypotheses remain in per-processor observations.'}
    return {'windows': results, 'natural_pitch_comparison': trajectory,
            'qualification': 'descriptive vector; no pooled waveform score or sonic-identity verdict'}


def mix_diagnostics(dry, mixed, wet, frames):
    """Measure the declared endpoint-basis Mix diagnostic without changing audio."""
    first, last = frames
    basis = np.column_stack((dry[first:last].ravel(), wet[first:last].ravel())).astype(float)
    values = mixed[first:last].ravel().astype(float)
    coefficients, _, rank, _ = np.linalg.lstsq(basis, values, rcond=None)
    residual = values - basis @ coefficients
    condition = float(np.linalg.cond(basis))
    return {'endpoint_basis_rank': int(rank), 'endpoint_basis_condition': condition if np.isfinite(condition) else None,
            'dry_coefficient': float(coefficients[0]), 'wet_coefficient': float(coefficients[1]),
            'residual_rms_dbfs': db(rms(residual)),
            'residual_relative_to_output_db': db(rms(residual)) - db(rms(values)) if rms(values) > 1e-12 else None,
            'status': 'measured' if rank == 2 else 'inconclusive_rank_deficient',
            'scope': 'Endpoint system identification only; coefficients are not applied to output audio.'}
