"""Source-only Handoff48 scalar observations; caller must qualify complete PCM.

No file/host access, renderer control, fitting or acceptance verdict occurs here.
The caller supplies only the original 5.0 s body + 0.2 s tail trace prefix,
after its actual-SDK/observer PCM guards pass. Optional observer seams may be
NaN when compiled out; audio must remain finite. Returned values are detached
JSON-safe scalars, not audio/trace arrays. This file has not been import-tested.
"""
import math
import operator

import numpy as np

from dsp_lab.metrics import harmonic_trajectory_projection, rms
from dsp_lab.signals import stereo, time_axis, tone


RATE = 44100
BODY = 5 * RATE
TAIL = RATE // 5
FRAMES = BODY + TAIL
RMS_FRAMES = 4410
PROJECTION_FRAMES = 8820
STEADY = (
    ('steady1', 17640, 61740),
    ('steady2', 79380, 123480),
    ('steady3', 149940, 194040),
)
EDGES = (
    ('request_on', 11025),
    ('script_down', 66167),
    ('script_up', 132323),
    ('request_off', BODY),
)
STRICT_HARMONICS = (1, 2, 4)  # 55, 110, 220 Hz on the independent 55 Hz basis.
LONG_HARMONICS = (1, 2, 3, 4, 6, 8)  # Explicitly limited: through 440 Hz.
SIDEBAND_BINS = (48, 55, 62, 103, 110, 117, 213, 220, 227)
STEMS = ('dry', 'periodic', 'innovation', 'wet', 'final', 'correction')
CORE_STATE = (
    'source_hz', 'confirmed_hz', 'selected_hz', 'model_gain_l', 'model_gain_r',
    'input_phase', 'output_phase', 'phase_table_size', 'table_generation',
    'table_blend_weight', 'model_valid', 'render_eligible', 'render_active',
    'voiced_weight', 'last_capture_sample', 'blend_position', 'blend_length',
    'model_updates', 'model_failures', 'filter_failures',
    'capture_schedule_attempts', 'capture_schedule_commits',
    'capture_schedule_failures', 'capture_schedule_missed_busy',
    'canonical_capture_due', 'canonical_capture_serial',
)
BOUNDARY_STATE = CORE_STATE + (
    'h48_actual_hz', 'h48_actual_period', 'h48_view_requested',
    'h48_view_synthetic', 'h48_view_target_hz', 'h48_view_target_period',
    'h48_read_tables', 'h48_separate_reads_available', 'h48_read_weight',
    'h48_new_valid', 'h48_old_valid', 'h48_new_id', 'h48_old_id',
    'h48_new_N', 'h48_old_N', 'h48_new_capture_sample',
    'h48_old_capture_sample', 'h48_new_target_sample', 'h48_old_target_sample',
)


def _integer(value, name):
    if isinstance(value, (bool, np.bool_)):
        raise ValueError(name + ' must be an integer')
    try:
        return operator.index(value)
    except TypeError as error:
        raise ValueError(name + ' must be an integer') from error


def _finite_or_none(value):
    value = float(value)
    return value if math.isfinite(value) else None


def _complex_pair(value):
    return [float(value.real), float(value.imag)]


def _scalar_summary(values, predecessor=None):
    finite = np.isfinite(values)
    kept = values[finite]
    result = {'frames': len(values), 'finite_frames': int(np.count_nonzero(finite)),
              'unavailable_nonfinite_frames': int(np.count_nonzero(~finite))}
    if not len(kept):
        return dict(result, first=None, last=None, minimum=None, maximum=None,
                    mean=None, rms=None, changed_edges=0,
                    positive_increment_sum=0.0, negative_jump_count=0)
    result.update(first=_finite_or_none(values[0]), last=_finite_or_none(values[-1]),
                  minimum=float(np.min(kept)), maximum=float(np.max(kept)),
                  mean=float(np.mean(kept, dtype=np.float64)),
                  rms=rms(kept, dtype=np.float64))
    # Right-frame ownership includes an incoming edge at the support start.
    left = np.concatenate(([predecessor], values[:-1])) if predecessor is not None else values[:-1]
    right = values if predecessor is not None else values[1:]
    valid_edges = np.isfinite(left) & np.isfinite(right)
    differences = right[valid_edges] - left[valid_edges]
    result.update(changed_edges=int(np.count_nonzero(differences != 0)),
                  positive_increment_sum=float(np.sum(differences[differences > 0], dtype=np.float64)),
                  negative_jump_count=int(np.count_nonzero(differences < 0)))
    return result


def _audio_summary(audio):
    return [{'rms': rms(audio[:, channel], dtype=np.float64),
             'absolute_peak': float(np.max(np.abs(audio[:, channel]))),
             'mean_including_DC': float(np.mean(audio[:, channel], dtype=np.float64)),
             'above_1FS_frames': int(np.count_nonzero(np.abs(audio[:, channel]) > 1))}
            for channel in (0, 1)]


def _relative_db(numerator, denominator):
    if numerator <= 0 or denominator <= 0:
        return None
    return 20 * math.log10(numerator / denominator)


def _projection(audio, phase, start, stop, harmonics, basis_id, bases):
    channels = []
    for channel in (0, 1):
        measured = harmonic_trajectory_projection(
            audio, phase, RATE, harmonic_indices=harmonics,
            start_frame=start, stop_frame=stop, channel=channel, window='rectangular')
        if basis_id not in bases:
            bases[basis_id] = {
                'start_frame': start, 'stop_frame': stop, 'frames': stop-start,
                'harmonic_indices': list(harmonics),
                'window': measured.window, 'window_sum': measured.window_sum,
                'window_sum_squares': measured.window_sum_squares,
                'coherent_gain': measured.coherent_gain,
                'effective_frames': measured.effective_frames,
                'component_scale': measured.component_scale,
                'phase_span_cycles': measured.phase_span_cycles,
                'step_frequency_range_hz': list(measured.step_frequency_range_hz),
                'signed_harmonics': list(measured.signed_harmonics),
                'basis_gram': [[_complex_pair(z) for z in row] for row in measured.basis_gram],
                'basis_rank': measured.basis_rank,
                'condition_number': measured.condition_number,
                'max_basis_leakage': measured.max_basis_leakage,
                'image_leakage': list(measured.image_leakage),
            }
        # Direct residual of raw known-basis projections. No DC removal, basis
        # inversion, least-squares solve, gain/delay/phase fit or power shortcut.
        reconstructed = np.zeros(stop-start, dtype=np.float64)
        for harmonic, component in zip(harmonics, measured.components):
            reconstructed += np.real(component * np.exp(2j*np.pi*harmonic*phase[start:stop]))
        residual = audio[start:stop, channel] - reconstructed
        channels.append({
            'channel': channel,
            'complex_sums': [_complex_pair(z) for z in measured.complex_sums],
            'components': [_complex_pair(z) for z in measured.components],
            'magnitudes': list(measured.magnitudes),
            'sinusoidal_power_proxies_not_additive': list(measured.powers),
            'fixed_basis_residual_rms': rms(residual, dtype=np.float64),
            'fixed_basis_residual_mean_including_DC': float(np.mean(residual, dtype=np.float64)),
        })
    return {'basis_id': basis_id, 'channels': channels}


def summarize_trace(data, index, case):
    """Summarize a qualified Handoff48 original prefix, without changing it.

    ``data`` is real Float64 (229320, columns); ``index`` maps trace field names
    to integer columns. ``case`` supplies id/native_rate/frames/body_frames/
    tail_frames/source_family/phase_cycles/arm and explicit masks with id,
    start_frame and stop_frame. Only finite audio is accepted. Optional NaN seam
    fields are counted as unavailable, never replaced with favorable zeros.

    The fixed three steady supports use distinct 100 ms RMS and 200 ms
    55/110/220 Hz complex projections. One-second observations add the explicit
    limited harmonic basis and fixed +/-7 Hz sidebands. All source phase comes
    from absolute recording frame zero, independently of tracker/renderer state.
    Event supports and state deltas are descriptive, not stationary estimates.
    Caller owns actual PCM guard, source/FP identities, tolerances and acceptance.
    """
    frames = _integer(case['frames'], 'frames')
    if (_integer(case['native_rate'], 'native_rate') != RATE
            or frames != FRAMES or _integer(case['body_frames'], 'body_frames') != BODY
            or _integer(case['tail_frames'], 'tail_frames') != TAIL):
        raise ValueError('Only the declared 44100 Hz, 5.0 s body + 0.2 s tail prefix is permitted')
    if (not isinstance(data, np.ndarray) or data.ndim != 2 or data.shape[0] != frames
            or data.dtype.kind != 'f' or data.dtype.itemsize != 8):
        raise ValueError('Expected the original-prefix Float64 trace, not framing suffix or converted data')

    def column(name):
        position = _integer(index[name], 'column '+name)
        if not 0 <= position < data.shape[1]:
            raise ValueError('Trace column outside data: '+name)
        return data[:, position]

    if not np.array_equal(column('frame'), np.arange(frames, dtype=np.float64)):
        raise ValueError('Trace must start at original frame zero and preserve chronology')
    masks = []
    seen = set()
    for mask in case['masks']:
        name = mask['id']
        start = _integer(mask['start_frame'], 'mask start')
        stop = _integer(mask['stop_frame'], 'mask stop')
        if not isinstance(name, str) or not name or name in seen or not 0 <= start < stop <= frames:
            raise ValueError('Masks need unique ids and explicit nonempty bounds within the prefix')
        masks.append({'id': name, 'start_frame': start, 'stop_frame': stop, 'frames': stop-start})
        seen.add(name)
    if not masks:
        raise ValueError('Explicit named masks are required')
    phase55 = 55.0 * time_axis(RATE, frames)
    phase1 = time_axis(RATE, frames)
    dry = np.column_stack((column('dry_l'), column('dry_r')))
    if not np.isfinite(dry).all():
        raise ValueError('Nonfinite dry audio')
    state_names = tuple(dict.fromkeys(CORE_STATE + tuple(n for n in index if n.startswith('h48_'))))

    def state_summary(start, stop):
        result = {}
        for name in state_names:
            if name not in index:
                result[name] = {'available': False}
                continue
            values = column(name)
            result[name] = dict(available=True, **_scalar_summary(
                values[start:stop], values[start-1] if start else None))
        return result

    result = {
        'schema': 'voxshift-handoff48-scalar-observations-v1',
        'case': {name: case.get(name) for name in
                 ('id', 'source_family', 'phase_cycles', 'arm', 'physical_output_hz_metrics_only')},
        'sample_rate': RATE, 'frames': frames, 'body_frames': BODY, 'tail_frames': TAIL,
        'rms_window_frames': RMS_FRAMES, 'strict_projection_frames': PROJECTION_FRAMES,
        'known_phase_basis': '55*n/44100 cycles, recording frame zero; no measured pitch supplied',
        'sideband_policy': 'Fixed observational +/-7 Hz bins around55/110/220; not a modulation-rate search',
        'projection_policy': 'Raw complex rectangular projections, no alignment/gain/DC/phase fit or basis inversion',
        'residual_policy': 'Direct audio minus limited raw-projection reconstruction; DC and legitimate omitted H20 harmonics remain. Powers are not assumed additive.',
        'interpretation': 'Descriptive only; overlapping event/mask exposures are correlated, not independent trials or durations. No pitch-truth/AM/sonic/CPU acceptance.',
        'state_summary_semantics': 'Raw finite scalar values and right-owned changes; phase wraps, gain smoothing and counter resets are descriptive, not interchangeable update events. Nonfinite seam values remain unavailable.',
        'masks': [dict(mask, state=state_summary(mask['start_frame'], mask['stop_frame']), stems={}) for mask in masks],
        'steady': [{'id': name, 'start_frame': start, 'stop_frame': stop, 'frames': stop-start, 'stems': {}}
                   for name, start, stop in STEADY],
        'events': [], 'basis_observations': {},
    }
    for name, edge in EDGES:
        start, stop = max(0, edge-RMS_FRAMES), min(frames, edge+RMS_FRAMES)
        states = {}
        for offset in (-1, 0, 1):
            frame = edge+offset
            if not 0 <= frame < frames:
                continue
            states[str(frame)] = {field: _finite_or_none(column(field)[frame])
                                  for field in BOUNDARY_STATE if field in index}
        result['events'].append({
            'id': name, 'edge_frame': edge, 'start_frame': start, 'stop_frame': stop,
            'frames': stop-start, 'descriptive_only': True,
            'schedule_edge_applicable': (case.get('arm') == 'script' if name.startswith('script_')
                                         else case.get('arm') in ('always220', 'always110', 'script')),
            'state': state_summary(start, stop), 'boundary_samples': states, 'stems': {},
        })

    for stem in STEMS:
        if stem == 'dry':
            audio = dry
        elif stem == 'correction':
            audio = np.column_stack((column('wet_l'), column('wet_r'))) - dry
        else:
            prefix = 'output' if stem == 'final' else stem
            audio = np.column_stack((column(prefix+'_l'), column(prefix+'_r')))
        if not np.isfinite(audio).all():
            raise ValueError('Nonfinite audio stem: '+stem)
        for mask in result['masks']:
            mask['stems'][stem] = _audio_summary(audio[mask['start_frame']:mask['stop_frame']])
        for event in result['events']:
            event['stems'][stem] = _audio_summary(audio[event['start_frame']:event['stop_frame']])
        for support in result['steady']:
            start, stop = support['start_frame'], support['stop_frame']
            rms_rows, projection_rows = [], []
            for begin in range(start, stop, RMS_FRAMES):
                end = begin+RMS_FRAMES
                assert end <= stop
                levels = _audio_summary(audio[begin:end])
                for channel in (0, 1):
                    levels[channel]['relative_to_dry_db'] = _relative_db(
                        levels[channel]['rms'], rms(dry[begin:end, channel], dtype=np.float64))
                rms_rows.append({'start_frame': begin, 'stop_frame': end, 'channels': levels})
            for begin in range(start, stop, PROJECTION_FRAMES):
                end = begin+PROJECTION_FRAMES
                assert end <= stop
                projection_rows.append(dict(start_frame=begin, stop_frame=end, **_projection(
                    audio, phase55, begin, end, STRICT_HARMONICS,
                    f'55Hz-H124-{begin}-{end}', result['basis_observations'])))
            support['stems'][stem] = {
                'rms_100ms': rms_rows,
                'complex_55_110_220_200ms': projection_rows,
                'limited_harmonics_1s': _projection(
                    audio, phase55, start, stop, LONG_HARMONICS,
                    f'55Hz-H123468-{start}-{stop}', result['basis_observations']),
                'fixed_7Hz_sidebands_1s': _projection(
                    audio, phase1, start, stop, SIDEBAND_BINS,
                    f'1Hz-sidebands7-{start}-{stop}', result['basis_observations']),
            }
    return result


def metric_controls():
    """Measure generated one-second null/known-AM controls; no renderer axis.

    Basic shared signals generate A=.1 sine220 and (1+.1*sin(2*pi*7*t))*source.
    The exact mathematical +/-7 Hz sideband magnitudes are .005. A supplied
    1 Hz phase makes bins213/220/227 coherent on one second. Stereo narrows the
    fixtures to Float32; report raw measured deviations, without inventing a
    pass tolerance or fitting a gain. Caller must predeclare its numeric gate.
    """
    time = time_axis(RATE, RATE)
    carrier = tone(time, 220.0, .1)
    null = stereo(carrier)
    positive = stereo((1.0 + tone(time, 7.0, .1)) * carrier)
    bases = {}
    controls = []
    for name, audio, expected in (
        ('constant-envelope-null', null, (.0, .1, .0)),
        ('known-7Hz-10percent-AM', positive, (.005, .1, .005)),
    ):
        measured = _projection(audio, time, 0, RATE, (213, 220, 227),
                               'metric-control-1Hz-213-220-227', bases)
        controls.append({'id': name, 'source_rms': _audio_summary(audio),
                         'expected_mathematical_magnitudes': list(expected),
                         'measurement': measured,
                         'magnitude_error_per_channel': [
                             [value-target for value, target in zip(c['magnitudes'], expected)]
                             for c in measured['channels']]})
    return {'schema': 'voxshift-handoff48-metric-only-AM-controls-v1',
            'sample_rate': RATE, 'frames': RATE, 'controls': controls,
            'basis_observations': bases, 'renderer_executed': False,
            'fitting_or_normalization': False,
            'acceptance': 'Raw metric control observations only; no listener or renderer verdict'}
