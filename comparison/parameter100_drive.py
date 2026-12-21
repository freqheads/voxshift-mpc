"""P100 Drive-only analytic predictions and fixed SS220 diagnostics.

This is VoxShift policy, not a second DSP/host implementation. Predictions are
derived from OWN ``VoiceEngine.h`` and do not identify Little AlterBoy's DSP.
Measurements compose the published DSP Lab RMS, harmonic and band primitives.
They read finite stereo float32 arrays without mutating/normalizing them and
own no files, processes, plugins or temporary workspaces. Callers own capture
provenance/retention and supply the independently measured neutral delay.
"""
import math

import numpy as np

from dsp_lab.metrics import band_energy_db, harmonic_levels, rms
from dsp_lab.signals import stereo, time_axis, tone

SS220_ID = 'P100-SS220-v1'
SS220_RATE = 48000
SS220_HZ = 220.0
DRIVE_PERCENT = (0, 5, 10, 25, 50, 75, 100)
SS220_PEAK_DBFS = (-72, -60, -48, -36)
SS220_SOURCE_WINDOWS = ((40800, 60000), (88800, 108000),
                        (136800, 156000), (184800, 204000))


def _finite(value, name):
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(name + ' must be finite') from error
    if not math.isfinite(value):
        raise ValueError(name + ' must be finite')
    return value


def source_small_signal(drive_percent, *, sample_rate=SS220_RATE,
                        frequency_hz=SS220_HZ):
    """Return OWN-source settled-control, infinitesimal-signal prediction.

    Drive is physical percent [0,100]; frequency/rate are Hz. Frequency may be
    DC through Nyquist, with rate in the engine's8000..192000Hz range.
    Return detached finite JSON scalars; no source/audio
    is rendered. The complex gain includes the real 10 Hz high-pass blend.
    Finite-amplitude distortion, smoothing, STFT error and reference behavior
    require separate actual native/reference measurements. Invalid settings
    raise ValueError. ``positive_branch_peak_limit`` is the input peak below
    which the biased rational branch does not cross v=0; Drive0 is identity.
    """
    drive = _finite(drive_percent, 'drive_percent')
    rate = _finite(sample_rate, 'sample_rate')
    frequency = _finite(frequency_hz, 'frequency_hz')
    if not 0 <= drive <= 100 or not 8000 <= rate <= 192000 or not 0 <= frequency <= rate / 2:
        raise ValueError('Require Drive0..100, rate8000..192000Hz and frequency0..Nyquist')
    amount = drive / 100
    pre_gain, bias, compensation = 1 + 24 * amount, .12 * amount, 1 + 2 * amount
    rational_slope = pre_gain / (compensation * (1 + bias) ** 2)
    inner_slope = (1 - amount) + amount * rational_slope
    pole = math.exp(-2 * math.pi * 10 / rate)
    z_inverse = complex(math.cos(-2 * math.pi * frequency / rate),
                        math.sin(-2 * math.pi * frequency / rate))
    highpass = (1 - z_inverse) / (1 - pole * z_inverse)
    gain = (1 - amount) + amount * highpass * inner_slope
    magnitude = abs(gain)
    return {
        'kind': 'own_source_analytic_prediction_not_native_or_reference_measurement',
        'drive_percent': drive, 'amount': amount, 'frequency_hz': frequency,
        'sample_rate': rate, 'pre_gain': pre_gain, 'bias': bias,
        'compensation_denominator': compensation, 'rational_slope_at_zero': rational_slope,
        'inner_saturate_slope_at_zero': inner_slope,
        'highpass_pole': pole,
        'highpass_complex': {'real': highpass.real, 'imag': highpass.imag},
        'total_gain_complex': {'real': gain.real, 'imag': gain.imag},
        'total_gain_linear': magnitude,
        'total_gain_db': 20 * math.log10(magnitude) if magnitude else None,
        'total_gain_phase_degrees': math.degrees(math.atan2(gain.imag, gain.real)),
        'unity_highpass_limit_gain': 1 - amount ** 2 + amount ** 2 * rational_slope,
        'steady_dc_input_gain': 1 - amount,
        'nonlinear_weight_when_highpass_is_unity': amount ** 2,
        'positive_branch_peak_limit': bias / pre_gain,
        'drive0_identity': amount == 0,
    }


def supplement_spec():
    """Return detached fixed SS220 stimulus policy; all frame indices at48kHz."""
    return {
        'profile_id': SS220_ID, 'sample_rate': SS220_RATE, 'f0_hz': SS220_HZ,
        'body_seconds': 4, 'preroll_frames': 12000, 'tail_frames': 48000,
        'frames': 252000, 'channels': 2, 'dtype': 'float32',
        'plateau_seconds': 1, 'transition_seconds': .005,
        'plateau_peak_dbfs': list(SS220_PEAK_DBFS),
        'source_time_windows': [list(window) for window in SS220_SOURCE_WINDOWS],
        'plateau_input_peaks_linear': [10 ** (level / 20) for level in SS220_PEAK_DBFS],
        'plateau_input_rms_linear': [10 ** (level / 20) / math.sqrt(2) for level in SS220_PEAK_DBFS],
        'cycles_per_analysis_window': 88,
        'drive_percent': list(DRIVE_PERCENT),
        'normalization': 'Input design levels only; no output normalization or gain/delay fitting',
        'level_history': 'Ascending level ladder; fresh instance per Drive, not per plateau',
    }


def supplement_fixture():
    """Generate only the approved input: finite stereo float32 (252000,2).

    The220Hz sine has phase0 at body start. Forward240-frame linear amplitude
    ramps connect the four one-second levels; no additional fade is applied.
    This creates a synthetic test input, not native/reference plugin output.
    """
    rate = SS220_RATE
    time = time_axis(rate, 4 * rate)
    peaks = 10 ** (np.asarray(SS220_PEAK_DBFS, dtype=float) / 20)
    amplitude = np.repeat(peaks, rate)
    for index in range(1, 4):
        start = index * rate
        amplitude[start:start + 240] = np.linspace(peaks[index - 1], peaks[index],
                                                  240, endpoint=False)
    body = tone(time, SS220_HZ, 1) * amplitude
    audio = np.zeros((252000, 2), np.float32)
    audio[12000:204000] = stereo(body)
    return audio


def measure_220_window(audio, input_peak_dbfs, start_frame, stop_frame, policy):
    """Measure a declared Drive-only220Hz window using shared primitives.

    ``audio`` is complete finite stereo float32; bounds are integer recording
    frames, input level is dBFS PEAK, and the rate/bands/floors come from P100
    policy. At least4096 frames are needed by the declared band descriptor.
    Returns per-channel raw RMS/DC/peak, input-referred RMS/H1 gain, H1..H8
    peak amplitudes in dBFS, H2..H8 THD proxy and absolute mean band powers.
    H1 projection is a known-excitation response, not an F0 estimator. Below
    the protocol's absolute harmonic floor, H1 gain/THD are inconclusive.
    Band STFT boundary padding and finite-window leakage remain descriptive;
    these bands are not an alias/THD+N pass threshold. Invalid data/settings
    raise ValueError. No audio is changed or owned by this function.
    """
    values = np.asarray(audio)
    if (values.dtype != np.float32 or values.ndim != 2 or values.shape[1] != 2
            or not len(values) or not np.isfinite(values).all()):
        raise ValueError('Expected finite stereo float32 audio')
    if (any(isinstance(value, bool) or not isinstance(value, int)
            for value in (start_frame, stop_frame))
            or not 0 <= start_frame < stop_frame <= len(values)):
        raise ValueError('Valid integer window bounds required')
    rate = policy['sample_rate']
    if rate != SS220_RATE:
        raise ValueError('SS220-v1 is defined only at48000Hz')
    bands = policy['analysis']['bands']
    if stop_frame - start_frame < bands['nperseg']:
        raise ValueError('Window too short for the declared band analysis')
    input_level = _finite(input_peak_dbfs, 'input_peak_dbfs')
    try:
        input_peak = 10 ** (input_level / 20)
    except OverflowError as error:
        raise ValueError('Input peak must be finite and positive') from error
    if not math.isfinite(input_peak) or input_peak <= 0:
        raise ValueError('Input peak must be finite and positive')
    input_rms = input_peak / math.sqrt(2)
    region = values[start_frame:stop_frame]
    band_db = band_energy_db(region, rate, bands['edges_hz'],
                             nperseg=bands['nperseg'], noverlap=bands['noverlap'],
                             power_floor=bands['power_floor'])
    mean_band_db = 10 * np.log10(np.mean(10 ** (band_db / 10), axis=-1))
    result = {'input_peak_dbfs': input_level, 'input_peak_linear': input_peak,
              'input_rms_linear': input_rms, 'observed_frames': [start_frame, stop_frame],
              'cycles_in_window': (stop_frame - start_frame) * SS220_HZ / rate,
              'mean_band_power_dbfs': mean_band_db.tolist(), 'channels': []}
    floor = policy['analysis']['drive_harmonics']['active_absolute_floor_dbfs']
    for channel in range(2):
        selected = region[:, channel]
        output_rms = rms(selected, dtype=np.float64)
        harmonics = harmonic_levels(values, SS220_HZ, rate,
                                    start_frame=start_frame, stop_frame=stop_frame,
                                    max_harmonics=8, channel=channel)
        measurable = harmonics[0] >= floor
        thd_power_ratio = float(np.sum(10 ** ((np.asarray(harmonics[1:]) - harmonics[0]) / 10)))
        result['channels'].append({
            'rms_linear': output_rms, 'dc_linear': float(np.mean(selected, dtype=np.float64)),
            'peak_linear': float(np.max(np.abs(selected))),
            'rms_gain_db': 20 * math.log10(output_rms / input_rms) if output_rms else None,
            'harmonic_levels_dbfs': harmonics,
            'h1_measurable_at_protocol_floor': measurable,
            'h1_gain_db': harmonics[0] - input_level if measurable else None,
            'thd_h2_h8_db': 10 * math.log10(thd_power_ratio) if measurable and thd_power_ratio > 0 else None,
            'limits': 'H1..H8 finite-window projections, -240dBFS shared amplitude floor; not total THD+N or a pitch verdict',
        })
    return result


def measure_supplement(audio, policy, *, neutral_delay=0):
    """Measure all four fixed SS220 windows after one neutral impulse delay.

    Delay is an independently measured integer number of frames; it is never
    optimized per case. Full output must have252000 frames. Caller retains
    whole recordings/startup/tails separately; this result covers steady gains.
    """
    if np.asarray(audio).shape != (252000, 2):
        raise ValueError('Complete SS220 recording must have252000stereo frames')
    if isinstance(neutral_delay, bool) or not isinstance(neutral_delay, int):
        raise ValueError('Integer measured neutral delay required')
    return {'profile_id': SS220_ID, 'measured_neutral_delay_frames': neutral_delay,
            'windows': [measure_220_window(audio, level, start + neutral_delay,
                                           stop + neutral_delay, policy)
                        for level, (start, stop) in zip(SS220_PEAK_DBFS, SS220_SOURCE_WINDOWS)]}


def interpret_core_d220(measurements, policy):
    """Add input-referred Drive response to EXISTING core D220 feature records.

    This consumes agent004's detached ``measure_audio`` dictionary. It loads no
    audio and calls no measurement/host method, so core baseline windows are
    not remeasured by this helper. The fixed core input peaks and source windows
    come from the supplied adopted policy. H1..H8 are channel0 in that schema;
    both raw channel RMS values remain visible. Missing/malformed fields raise
    KeyError/ValueError. Native versus reference identity belongs to the caller.
    """
    levels = policy['profiles']['D220']['plateau_peak_dbfs']
    windows = measurements['windows']
    declared = policy['analysis']['D220_source_time_plateau_frames']
    if (measurements['full']['sample_rate'] != SS220_RATE or len(windows) != 3
            or len(levels) != 3 or len(declared) != 3):
        raise ValueError('Complete48kHz three-plateau core D220 features required')
    floor = policy['analysis']['drive_harmonics']['active_absolute_floor_dbfs']
    result = []
    for window, level, source_window in zip(windows, levels, declared):
        if window['source_time_frames'] != source_window:
            raise ValueError('Core D220 source-time window differs from adopted policy')
        harmonics = np.asarray(window['drive_harmonic_levels_dbfs'], dtype=float)
        output_rms = np.asarray(window['rms_per_channel'], dtype=float)
        if (harmonics.shape != (8,) or output_rms.shape != (2,)
                or not np.isfinite(harmonics).all() or not np.isfinite(output_rms).all()
                or np.any(output_rms < 0)):
            raise ValueError('Finite H1..H8 and two nonnegative channel RMS values required')
        input_rms = 10 ** (level / 20) / math.sqrt(2)
        measurable = bool(harmonics[0] >= floor)
        thd_ratio = float(np.sum(10 ** ((harmonics[1:] - harmonics[0]) / 10)))
        result.append({'input_peak_dbfs': level, 'source_time_frames': list(source_window),
                       'observed_frames': list(window['observed_frames']),
                       'raw_rms_per_channel': output_rms.tolist(),
                       'rms_gain_db_per_channel': [20 * math.log10(value / input_rms) if value else None for value in output_rms],
                       'channel0_harmonic_levels_dbfs': harmonics.tolist(),
                       'channel0_h1_measurable': measurable,
                       'channel0_h1_gain_db': float(harmonics[0] - level) if measurable else None,
                       'channel0_thd_h2_h8_db': 10 * math.log10(thd_ratio) if measurable and thd_ratio > 0 else None})
    return {'kind': 'interpretation_of_existing_core_D220_features_no_audio_reads',
            'known_excitation_hz': SS220_HZ, 'harmonic_channel': 0, 'windows': result}
