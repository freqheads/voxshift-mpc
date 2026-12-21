"""VoxShift P100 Output-trim contract; no reference counterpart or hosting.

The native control is dB amplitude gain after Drive and dry/wet mixing, before
the Bypass crossfade. This module concerns static, Bypass-off captures only.
DSP Lab supplies RMS/dB primitives; this module supplies the expected control
law, adopted screening budget and interpretation. Callers own input/build/
readback identity, explicit timing, audio retention and provenance verification.
"""
import math

import numpy as np

from dsp_lab.metrics import db, rms


OUTPUT_DB = (-24, -12, -6, 0, 6, 12)
SCHEMA = 'voxshift-p100-output-gain-v1'


def _finite(value, name):
    if isinstance(value, (bool, np.bool_)):
        raise ValueError(name + ' must be a finite number')
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(name + ' must be a finite number') from error
    if not math.isfinite(result):
        raise ValueError(name + ' must be a finite number')
    return result


def output_gain(output_db):
    """Return ideal linear amplitude gain for physical Output dB in [-24,12].

    Nonfinite, boolean and out-of-range values raise ``ValueError``. The result
    is an analytic law, not a measured native gain or a float32 ``powf`` oracle.
    """
    value = _finite(output_db, 'output_db')
    if not -24 <= value <= 12:
        raise ValueError('Output must be in -24..12 dB')
    return 10 ** (value / 20)


def _budget(policy):
    value = _finite(policy['proposed_screening_budgets']['output_gain_delta_db'],
                    'output_gain_delta_db')
    if value < 0:
        raise ValueError('Output gain screening budget must be nonnegative')
    return value


def _rms_observation(zero, trimmed, value, budget):
    zero = _finite(zero, 'zero_trim_rms')
    trimmed = _finite(trimmed, 'trimmed_rms')
    if min(zero, trimmed) < 0:
        raise ValueError('RMS values cannot be negative')
    gain = output_gain(value)
    measured = db(trimmed / zero, floor=np.finfo(float).tiny) if zero and trimmed else None
    error = measured - value if measured is not None else None
    status = ('inconclusive_zero_reference_rms' if zero == 0 else
              'zero_output_from_nonzero_reference' if trimmed == 0 else 'measured')
    return {
        'zero_trim_rms_linear': zero,
        'trimmed_rms_linear': trimmed,
        'expected_trimmed_rms_linear': zero * gain,
        'measured_rms_gain_db': measured,
        'rms_gain_error_db': error,
        'status': status,
        'within_adopted_rms_gain_screen': abs(error) <= budget if error is not None else None,
    }


def interpret_output_measurements(zero_trim, trimmed, output_db, policy):
    """Compare two existing core ``measure_audio`` records without audio reads.

    Both arguments are a single view (``raw`` or ``fixed_neutral_time``) from
    the core's detached measurement JSON. They must share sample rate, complete
    frame count and source/observed windows. The caller must verify identical
    input/build/settings except Output, with Bypass=0, zero-trim Output=0 and
    the same fixed neutral delay. No inferred alignment or gain fit is used.

    Returns per-channel full-record/window RMS gain, signed dB error and the
    prospectively adopted RMS-only screening result. A zero baseline is
    inconclusive; a zero trimmed output from nonzero baseline is explicitly
    reported. Silence does not receive an invented dB gain. RMS-only agreement
    cannot establish waveform, phase, polarity, latency or listening agreement.
    Supplied records are not mutated. Missing fields raise ``KeyError``;
    malformed/nonfinite/mismatched data raise ``ValueError``.
    """
    value = _finite(output_db, 'output_db')
    gain = output_gain(value)
    budget = _budget(policy)
    rate = policy['sample_rate']
    for record in (zero_trim, trimmed):
        if record['full']['sample_rate'] != rate:
            raise ValueError('Output records must use the adopted sample rate')
    if zero_trim['full']['frames'] != trimmed['full']['frames']:
        raise ValueError('Matched complete frame counts required')
    left_windows, right_windows = zero_trim['windows'], trimmed['windows']
    if len(left_windows) != len(right_windows):
        raise ValueError('Matched Output measurement windows required')

    def channels(left, right):
        a, b = left['rms_per_channel'], right['rms_per_channel']
        if len(a) != 2 or len(b) != 2:
            raise ValueError('Existing stereo RMS features required')
        return [_rms_observation(x, y, value, budget) for x, y in zip(a, b)]

    windows = []
    for left, right in zip(left_windows, right_windows):
        for key in ('source_time_frames', 'observed_frames'):
            if list(left[key]) != list(right[key]):
                raise ValueError('Matched source/observed Output windows required')
        windows.append({
            'source_time_frames': list(left['source_time_frames']),
            'observed_frames': list(left['observed_frames']),
            'channels': channels(left, right),
        })
    return {
        'schema': SCHEMA,
        'kind': 'existing_output_features_no_audio_read_or_fit',
        'output_db': value,
        'expected_linear_gain': gain,
        'sample_rate': rate,
        'full_frames': zero_trim['full']['frames'],
        'full_channels': channels(zero_trim['full'], trimmed['full']),
        'windows': windows,
        'adopted_rms_gain_screen_budget_db': budget,
        'screen_scope': 'RMS gain only; no waveform, polarity, delay or sonic-equivalence verdict',
        'reference_counterpart': None,
    }


def measure_output_gain(zero_trim_audio, trimmed_audio, output_db, policy, *,
                        observed_frames=None):
    """Measure a known scalar-gain Output contract on finite stereo float32.

    Arrays are complete same-length recordings at the adopted rate; no samples
    are modified, normalized or aligned. ``observed_frames`` optionally gives
    the same explicit [start,stop) integer frame interval in both recordings;
    omitted means full capture, retaining startup and tail. Callers verify the
    same provenance/control contract documented by ``interpret_output_measurements``.

    Expected samples are exactly ``zero_trim_audio * 10**(output_db/20)`` using
    float64 arithmetic. Returned per-channel RMS/peak residuals are against
    that declared law, never a best-fit gain or delay. Relative residual dB is
    undefined for zero expected RMS, and exact-zero residual is represented as
    ``None`` plus ``residual_exact_zero=True`` instead of negative infinity.
    Counts above +/-1 describe floating headroom, not clipping. The adopted
    0.05 dB (policy-supplied) screen concerns RMS gain only; no new residual pass
    threshold or overall sonic-equivalence verdict is created. Malformed data,
    invalid bounds/settings or nonfinite arithmetic raise ``ValueError``.
    The function owns no files, processes, plugins or audio buffers after return.
    """
    first, second = np.asarray(zero_trim_audio), np.asarray(trimmed_audio)
    for audio in (first, second):
        if (audio.dtype != np.float32 or audio.ndim != 2 or audio.shape[1] != 2
                or not len(audio) or not np.isfinite(audio).all()):
            raise ValueError('Finite nonempty stereo float32 recordings required')
    if first.shape != second.shape:
        raise ValueError('Matched complete Output recording shapes required')
    value = _finite(output_db, 'output_db')
    gain, budget = output_gain(value), _budget(policy)
    if observed_frames is None:
        start, stop = 0, len(first)
    else:
        if len(observed_frames) != 2:
            raise ValueError('Explicit [start,stop) frame bounds required')
        start, stop = observed_frames
        if (any(isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, np.integer))
                for v in (start, stop)) or not 0 <= start < stop <= len(first)):
            raise ValueError('Valid integer Output frame bounds required')
        start, stop = int(start), int(stop)
    first, second = first[start:stop].astype(np.float64), second[start:stop].astype(np.float64)
    expected = first * gain
    residual = second - expected
    if not np.isfinite(expected).all() or not np.isfinite(residual).all():
        raise ValueError('Nonfinite Output-contract arithmetic')
    channels = []
    for index in range(2):
        a, b, e, r = (data[:, index] for data in (first, second, expected, residual))
        expected_rms, residual_rms = rms(e, dtype=np.float64), rms(r, dtype=np.float64)
        row = _rms_observation(rms(a, dtype=np.float64), rms(b, dtype=np.float64), value, budget)
        row.update(
            channel=index,
            expected_peak_linear=float(np.max(np.abs(e))),
            trimmed_peak_linear=float(np.max(np.abs(b))),
            trimmed_samples_abs_above_one=int(np.count_nonzero(np.abs(b) > 1)),
            residual_rms_linear=residual_rms,
            residual_peak_linear=float(np.max(np.abs(r))),
            residual_exact_zero=residual_rms == 0,
            residual_relative_to_expected_rms_db=(
                db(residual_rms / expected_rms, floor=np.finfo(float).tiny)
                if expected_rms and residual_rms else None),
        )
        channels.append(row)
    return {
        'schema': SCHEMA,
        'kind': 'known_output_scalar_law_no_gain_delay_or_polarity_fit',
        'output_db': value,
        'expected_linear_gain': gain,
        'sample_rate': policy['sample_rate'],
        'full_frames': len(zero_trim_audio),
        'observed_frames': [start, stop],
        'channels': channels,
        'adopted_rms_gain_screen_budget_db': budget,
        'screen_scope': 'RMS gain only; inspect known-law residual separately; no sonic-equivalence verdict',
        'reference_counterpart': None,
    }
