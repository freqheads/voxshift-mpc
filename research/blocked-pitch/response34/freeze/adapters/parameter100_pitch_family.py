"""P100 stationary harmonic-family policy over shared/core observations.

The caller supplies verified audio and the matching existing core YIN/spectral
record. DSP Lab owns YIN and harmonic projections; this module owns only the
VoxShift diagnostic floors, candidate interpretation and comparison. It neither
hosts plugins nor searches for captures, fits a frequency, or changes samples.
"""
import copy
import math

import numpy as np

from dsp_lab.metrics import harmonic_levels

SCHEMA = 'voxshift-p100-pitch-family-v1'
POLICY = {
    'analysis_ceiling_hz': 8000.,
    'harmonic_absolute_floor_dbfs': -80.,
    'harmonic_relative_floor_db': -40.,
    'spectral_absolute_floor_dbfs_per_hz': -100.,
    'spectral_relative_floor_db': -40.,
    'grid_match_radius_bins': 1.5,
    'grid_rms_residual_limit_bins': 1.25,
    'minimum_matched_spectral_power_fraction': .95,
    'minimum_prominent_harmonics': 2,
    'minimum_matched_spectral_peaks': 2,
    'equivalent_family_tolerance_cents': 5.,
}


def _number(value, name, *, positive=False):
    if isinstance(value, (bool, np.bool_)):
        raise ValueError(name + ' must be finite')
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(name + ' must be finite') from error
    if not math.isfinite(result) or (positive and result <= 0):
        raise ValueError(name + ' must be finite' + (' and positive' if positive else ''))
    return result


def _cents(left, right):
    return 1200 * math.log2(left / right)


def _db_power(value):
    return 10 * math.log10(max(value, 1e-24))


def _grid(audio, rate, start, stop, channel, frequency, peaks, policy):
    ceiling = min(policy['analysis_ceiling_hz'], rate / 2 - 1)
    levels = harmonic_levels(audio, frequency, rate, start_frame=start,
                             stop_frame=stop, channel=channel,
                             max_harmonics=int(ceiling // frequency))
    top = max(levels, default=-240.)
    indices = [n for n, level in enumerate(levels, 1)
               if level >= policy['harmonic_absolute_floor_dbfs']
               and level >= top + policy['harmonic_relative_floor_db']]
    powers = [10 ** (level / 10) / 2 for level in levels]
    odd, even = sum(powers[::2]), sum(powers[1::2])
    gcd = math.gcd(*indices) if indices else None
    bin_width = rate / (stop - start)
    residuals = []
    peak_top = max((p['power_dbfs_per_hz'] for p in peaks), default=0.)
    for peak in peaks:
        hz = peak['frequency_hz']
        n = max(1, int(math.floor(hz / frequency + .5)))
        residual = hz - n * frequency
        residuals.append({**peak, 'nearest_harmonic': n,
                          'residual_hz': residual,
                          'residual_bins': residual / bin_width,
                          'residual_cents': _cents(hz, n * frequency),
                          'on_grid': bool(abs(residual / bin_width) <= policy['grid_match_radius_bins']),
                          'relative_power_weight': 10 ** ((peak['power_dbfs_per_hz'] - peak_top) / 10)})
    total = sum(row['relative_power_weight'] for row in residuals)
    matched = [row for row in residuals if row['on_grid']]
    fraction = sum(row['relative_power_weight'] for row in matched) / total if total else None
    rms_bins = (math.sqrt(sum(row['relative_power_weight'] * row['residual_bins'] ** 2
                              for row in residuals) / total) if total else None)
    coherent = (fraction is not None
                and fraction >= policy['minimum_matched_spectral_power_fraction']
                and rms_bins <= policy['grid_rms_residual_limit_bins']
                and len(matched) >= policy['minimum_matched_spectral_peaks'])
    primitive = (coherent and gcd == 1
                 and len(indices) >= policy['minimum_prominent_harmonics'])
    return {'frequency_hz': frequency, 'period_samples': rate / frequency,
            'harmonic_levels_dbfs': levels, 'prominent_harmonic_indices': indices,
            'prominent_index_gcd': gcd, 'fundamental_prominent': 1 in indices,
            'raw_odd_h1_h3_etc_mean_square': odd,
            'raw_even_h2_h4_etc_mean_square': even,
            'raw_odd_minus_even_db': _db_power(odd) - _db_power(even),
            'max_odd_harmonic_db_relative_to_strongest_grid_harmonic':
                max(levels[::2], default=-240.) - top,
            'spectral_grid_residuals': residuals,
            'matched_retained_spectral_power_fraction': fraction,
            'weighted_spectral_grid_rms_residual_bins': rms_bins,
            'spectral_grid_coherent': bool(coherent),
            'primitive_family_supported': bool(primitive),
            'status': ('supported_present_fundamental' if primitive and 1 in indices
                       else 'unresolved_missing_fundamental' if primitive
                       else 'nonprimitive_submultiple_grid' if coherent and gcd and gcd > 1
                       else 'unresolved_insufficient_or_offgrid_evidence')}


def measure_pitch_family(audio, sample_rate, *, pitch_observation,
                         start_frame=0, stop_frame=None, channel=0,
                         intended_frequency_hz=None):
    """Interpret every retained YIN candidate without intended-pitch selection.

    Audio is finite float32 stereo ``(frames, 2)``; rate/frequencies are Hz and
    bounds are integer frame indices. ``pitch_observation`` is the matching core
    stationary record containing ``voiced``, ``reason``, ``frequency_hz``,
    ``period_samples``, ``confidence``, ``rms``, all ``candidates`` from DSP Lab
    YIN, and existing ``dominant_spectral_partials`` from the core Hann density
    periodogram. The caller binds these records to the audio/window/provenance.

    Each YIN alternative gets DSP Lab Hann H1..floor(8000/f0) peak-amplitude
    projections and retained-peak frequency-grid residuals. Harmonic floors are
    -80 dBFS and -40 dB relative to the strongest projected harmonic; spectral
    peak floors are -100 dBFS/Hz and -40 dB relative to the strongest retained
    peak. These are prospective diagnostic floors, not a listening criterion.
    A supported primitive family needs at least two prominent projected
    harmonics with index gcd=1, at least two matching retained spectral peaks,
    >=95% of retained prominent peak power on grid (within 1.5 bins), and <=1.25
    bins weighted RMS residual. No frequencies are fitted or target-corrected.

    Fundamental absence leaves the result unresolved even for a supported
    primitive grid. Multiple distinct supported families, sparse evidence,
    off-grid spectra and unvoiced YIN remain unresolved. A pure even family
    supports its higher primitive grid; its lower submultiple is recorded as
    nonprimitive. Intended frequency is projected in a SEPARATE witness after
    observed-family interpretation; it never enters the candidate roster or
    decision. A grid match alone does not establish a fundamental at that grid.

    Returns detached finite JSON-friendly data; owns no files/resources and
    mutates no inputs. Invalid shape/dtype/bounds/numbers/records raise ValueError
    (missing required fields raise KeyError). This stationary diagnostic does
    not establish perceived pitch, reference fidelity or sonic equivalence.
    """
    values = np.asarray(audio)
    rate = _number(sample_rate, 'sample_rate', positive=True)
    stop = (values.shape[0] if values.ndim else 0) if stop_frame is None else stop_frame
    if (values.dtype != np.float32 or values.ndim != 2 or values.shape[1] != 2
            or not np.isfinite(values).all()
            or any(isinstance(n, (bool, np.bool_)) or not isinstance(n, (int, np.integer))
                   for n in (start_frame, stop, channel))
            or not 0 <= start_frame < stop <= len(values) or not 0 <= channel < 2
            or stop - start_frame < 3):
        raise ValueError('Finite float32 stereo audio and valid integer region/channel required')
    observation = copy.deepcopy(pitch_observation)
    if not isinstance(observation['voiced'], bool):
        raise ValueError('Boolean YIN voiced observation required')
    for key in ('frequency_hz', 'period_samples', 'confidence', 'rms', 'reason'):
        observation[key]
    for key in ('frequency_hz', 'period_samples', 'confidence', 'rms'):
        if observation[key] is not None:
            _number(observation[key], 'YIN ' + key)
    frequencies = []
    for candidate in observation['candidates']:
        frequency = _number(candidate['frequency_hz'], 'candidate frequency', positive=True)
        period = _number(candidate['period_samples'], 'candidate period', positive=True)
        if not 0 < frequency < min(rate / 2, POLICY['analysis_ceiling_hz']) or not math.isclose(
                frequency * period, rate, rel_tol=1e-7):
            raise ValueError('In-range reciprocal YIN frequency/period required')
        for key in ('normalized_difference', 'confidence'):
            _number(candidate[key], 'candidate ' + key)
        frequencies.append(frequency)
    raw_peaks = []
    for peak in observation['dominant_spectral_partials']:
        hz = _number(peak['frequency_hz'], 'spectral frequency', positive=True)
        power = _number(peak['power_dbfs_per_hz'], 'spectral power')
        if hz <= min(POLICY['analysis_ceiling_hz'], rate / 2 - 1):
            raw_peaks.append({'frequency_hz': hz, 'power_dbfs_per_hz': power})
    top = max((p['power_dbfs_per_hz'] for p in raw_peaks), default=-math.inf)
    peaks = [p for p in raw_peaks if p['power_dbfs_per_hz'] >= POLICY['spectral_absolute_floor_dbfs_per_hz']
             and p['power_dbfs_per_hz'] >= top + POLICY['spectral_relative_floor_db']]
    grids = [_grid(values, rate, start_frame, stop, channel, frequency, peaks, POLICY)
             for frequency in frequencies]
    supported = [row for row in grids if row['primitive_family_supported']]
    distinct = []
    for row in supported:
        if not any(abs(_cents(row['frequency_hz'], hz)) <= POLICY['equivalent_family_tolerance_cents']
                   for hz in distinct):
            distinct.append(row['frequency_hz'])
    selected = None
    if not observation['voiced']:
        status = 'unresolved_no_voiced_periodicity'
    elif len(distinct) > 1:
        status = 'unresolved_multiple_primitive_families'
    elif supported and not all(row['fundamental_prominent'] for row in supported):
        status = 'unresolved_missing_fundamental'
    elif supported:
        status = 'supported_present_fundamental'
        selected = supported[0]['frequency_hz']
    else:
        status = 'unresolved_insufficient_or_offgrid_evidence'
    intended = None
    if intended_frequency_hz is not None:
        hz = _number(intended_frequency_hz, 'intended frequency', positive=True)
        if hz >= min(rate / 2, POLICY['analysis_ceiling_hz']):
            raise ValueError('Intended frequency must be below analysis ceiling/Nyquist')
        intended = _grid(values, rate, start_frame, stop, channel, hz, peaks, POLICY)
        intended['role'] = 'separate_intended_behavior_witness_never_used_for_selection'
    return {'schema': SCHEMA, 'sample_rate': rate, 'channel': int(channel),
            'observed_frames': [int(start_frame), int(stop)], 'policy': copy.deepcopy(POLICY),
            'yin_observation': observation, 'prominent_retained_spectral_peaks': peaks,
            'all_yin_candidate_grids': grids, 'supported_primitive_family_candidates_hz': distinct,
            'status': status, 'adjudicated_fundamental_hz': selected,
            'intended_grid_witness': intended,
            'limits': 'Stationary retained-peak/harmonic evidence only; missing or weak fundamentals and ambiguous grids remain unresolved. No perceived-pitch or fidelity verdict.'}


def compare_pitch_families(reference, candidate):
    """Compare matching diagnostics; report a delta only for two resolved rows.

    Windows may differ by independently measured neutral delays, so only their
    lengths, rate, channel and exact policy must agree. Neither row is changed.
    Caller owns source-time/control matching. Signed delta is candidate minus
    reference; no intended-grid frequency is substituted for unresolved data.
    """
    for row in (reference, candidate):
        if row['schema'] != SCHEMA:
            raise ValueError('Pitch-family schema required')
    if (reference['sample_rate'] != candidate['sample_rate']
            or reference['channel'] != candidate['channel']
            or reference['policy'] != candidate['policy']
            or np.diff(reference['observed_frames']).tolist() != np.diff(candidate['observed_frames']).tolist()):
        raise ValueError('Matching rates/channels/policies/window lengths required')
    left, right = (row['adjudicated_fundamental_hz'] for row in (reference, candidate))
    return {'schema': SCHEMA, 'reference': copy.deepcopy(reference),
            'candidate': copy.deepcopy(candidate),
            'candidate_minus_reference_cents': _cents(right, left) if left and right else None,
            'status': 'descriptive_two_supported_fundamentals' if left and right else 'unresolved_one_or_both_fundamentals',
            'acceptance': 'No sonic-equivalence gate; intended-grid witnesses remain separate.'}
