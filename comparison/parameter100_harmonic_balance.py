"""VoxShift P100 Drive even/odd balance and descriptive H2/H3 phase policy.

Existing core Hann harmonic levels remain the magnitude evidence, interpreted
through agent030's level-response helper. New phase observations compose DSP
Lab's rectangular, absolute-time ``harmonic_components`` primitive. This module
does not host plugins, open files, fit any parameter or mutate supplied audio.
The caller owns verified capture provenance, retention and control matching.
"""
import copy
import math

import numpy as np

from dsp_lab.metrics import harmonic_components
from parameter100_compression import (compare_d220_level_response,
                                      interpret_d220_level_response)

SCHEMA = 'voxshift-p100-d220-harmonic-balance-v1'
PHASE_SCHEMA = 'voxshift-p100-d220-relative-phase-v1'
EVEN_HARMONICS = (2, 4, 6, 8)
ODD_HARMONICS = (3, 5, 7)


def _wrap(degrees):
    return (degrees + 180) % 360 - 180


def _balance(row):
    levels = row['channel0_harmonic_levels_dbfs']
    # Sum peak-amplitude squared / 2, the sinusoidal mean-square convention.
    # The core -240 dBFS projection floor remains in these raw truncated sums.
    powers = [sum(10 ** (levels[n - 1] / 10) / 2 for n in indices)
              for indices in (EVEN_HARMONICS, ODD_HARMONICS)]
    flags = row['channel0_h2_h8_prominent']
    prominent = [[n for n in indices if flags[n - 2]]
                 for indices in (EVEN_HARMONICS, ODD_HARMONICS)]
    return {
        'raw_h2_minus_h3_db': levels[1] - levels[2],
        'h2_h3_balance_status': ('descriptive_both_prominent' if flags[0] and flags[1]
                                 else 'inconclusive_one_or_both_harmonics_weak'),
        'raw_even_h2_h8_mean_square': powers[0],
        'raw_odd_h3_h7_mean_square': powers[1],
        'raw_even_minus_odd_db': 10 * math.log10(powers[0] / powers[1]),
        'prominent_even_harmonics': prominent[0],
        'prominent_odd_harmonics': prominent[1],
        'even_odd_balance_status': ('descriptive_both_groups_present' if all(prominent)
                                   else 'inconclusive_one_or_both_groups_weak'),
    }


def interpret_d220_balance(measurements, policy):
    """Add truncated even/odd Drive balance to existing three-window records.

    Arguments/errors have agent030 ``interpret_d220_level_response`` semantics.
    Levels are H1..H8 peak dBFS. Even energy uses H2/H4/H6/H8; odd energy uses
    H3/H5/H7, excluding H1 and DC. Raw sums retain the core projection floor;
    they are neither total distortion nor a claim about a symmetric shaper.
    Both absolute -80 dBFS and relative -40 dBc policy floors qualify each
    harmonic. Weak groups retain raw ratios with an inconclusive status.
    Returns detached JSON-friendly data; owns no resources.
    """
    base = interpret_d220_level_response(measurements, policy)
    return {'schema': SCHEMA, 'kind': 'existing_core_feature_interpretation',
            'harmonic_channel': 0, 'level_response': base,
            'windows': [{'input_peak_dbfs': row['input_peak_dbfs'],
                         'source_time_frames': list(row['source_time_frames']),
                         **_balance(row)} for row in base['windows']],
            'limits': 'H2..H8 only; DC, higher harmonics and nonharmonic energy remain separate. No new acceptance gate.'}


def measure_d220_relative_phase(audio, policy, *, neutral_delay=0):
    """Observe complex H1..H3 in the fixed core D220 windows, channel zero.

    ``audio`` must be the complete finite stereo float32 (204000,2) output at
    48 kHz; source bounds come from the adopted policy. ``neutral_delay`` is
    one independently measured nonnegative integer sample delay, added once
    to all bounds. Every region is exactly 19200 samples/400 ms/88 cycles.
    DSP Lab rectangular projections reference absolute recording frame zero;
    no window/DC subtraction, delay, gain, polarity or frequency fit occurs.
    Complex peak amplitudes are encoded as real/imaginary JSON scalars. Raw
    relative phase is wrap(arg(Hn)-n*arg(H1)) in [-180,180) degrees; zero
    complex H1/Hn produces None. Standalone raw phase has no floor qualification.

    Core magnitude levels use Hann windows, so these rectangular components
    must not replace those levels or be forced to agree for nonstationary
    signals. Bad dtype/shape/rate/bounds/delay raises ValueError; missing policy
    fields raise KeyError. Caller owns the audio; no resources are retained.
    """
    values = np.asarray(audio)
    if (values.dtype != np.float32 or values.shape != (204000, 2)
            or not np.isfinite(values).all() or policy['sample_rate'] != 48000):
        raise ValueError('Complete finite stereo float32 core D220 at48000Hz required')
    if isinstance(neutral_delay, bool) or not isinstance(neutral_delay, int) or neutral_delay < 0:
        raise ValueError('Nonnegative integer independently measured neutral delay required')
    source_windows = policy['analysis']['D220_source_time_plateau_frames']
    if source_windows != [[40800, 60000], [88800, 108000], [136800, 156000]]:
        raise ValueError('Fixed adopted core D220 windows required')
    rows = []
    for source in source_windows:
        start, stop = (n + neutral_delay for n in source)
        components = harmonic_components(values, 220, 48000, start_frame=start,
                                         stop_frame=stop, max_harmonics=3, channel=0)
        phase = [math.degrees(math.atan2(c.imag, c.real)) if abs(c) else None
                 for c in components]
        rows.append({'source_time_frames': list(source), 'observed_frames': [start, stop],
                     'cycles_in_window': 88,
                     'complex_peak_amplitudes_h1_h3': [{'real': float(c.real), 'imag': float(c.imag)}
                                                       for c in components],
                     'raw_phase_h1_h3_degrees': phase,
                     'raw_relative_phase_h2_h3_degrees': [
                         _wrap(phase[n - 1] - n * phase[0])
                         if phase[0] is not None and phase[n - 1] is not None else None
                         for n in (2, 3)]})
    return {'schema': PHASE_SCHEMA, 'sample_rate': 48000, 'harmonic_channel': 0,
            'measured_neutral_delay_added_frames': neutral_delay, 'windows': rows,
            'projection': 'DSP Lab harmonic_components; rectangular; absolute frame-zero phase',
            'interpretation': 'Raw descriptive observations; compare jointly against existing core magnitude floors.'}


def _checked_phase(phase, core):
    if (phase['schema'] != PHASE_SCHEMA or phase['sample_rate'] != 48000
            or phase['harmonic_channel'] != 0 or len(phase['windows']) != 3):
        raise ValueError('Matching core D220 phase schema/rate/channel/windows required')
    for observed, existing in zip(phase['windows'], core['windows']):
        if (observed['source_time_frames'] != existing['source_time_frames']
                or observed['observed_frames'] != existing['observed_frames']):
            raise ValueError('Phase and magnitude source/observed windows must match')
        angles = observed['raw_relative_phase_h2_h3_degrees']
        if len(angles) != 2 or any(x is not None and (not math.isfinite(x) or not -180 <= x < 180)
                                    for x in angles):
            raise ValueError('Two finite wrapped relative phases or None required')
        components = observed['complex_peak_amplitudes_h1_h3']
        if len(components) != 3 or any(not math.isfinite(c[key]) for c in components
                                       for key in ('real', 'imag')):
            raise ValueError('Three finite complex peak-amplitude observations required')
    return phase['windows']


def compare_d220_balance(reference, candidate, policy, *, reference_phase=None,
                         candidate_phase=None):
    """Compare matched Drive records; optionally qualify raw H2/H3 phase.

    Reuses agent030's magnitude/union-mask comparison, retaining unilateral
    harmonic energy. Signed errors are candidate minus reference. Both phase
    records or neither are required. Phase must use exactly the core observed
    windows. A harmonic's phase delta is descriptive only when H1 and Hn are
    prominent/measurable in BOTH processors at the adopted floors. Otherwise
    qualified delta is None while raw phases/complex amplitudes remain visible.
    Wrapped deltas have no universal pass gate and cannot establish identity.
    No fit, pooling across input levels or output normalization is performed.
    Errors mirror the interpreters; incompatible phase records raise ValueError.
    """
    if (reference_phase is None) != (candidate_phase is None):
        raise ValueError('Both phase observations or neither required')
    base = compare_d220_level_response(reference, candidate, policy)
    phase_rows = (None, None) if reference_phase is None else (
        _checked_phase(reference_phase, base['reference']),
        _checked_phase(candidate_phase, base['candidate']))
    rows = []
    for index, (ref, cand) in enumerate(zip(base['reference']['windows'], base['candidate']['windows'])):
        a, b = _balance(ref), _balance(cand)
        row = {'input_peak_dbfs': ref['input_peak_dbfs'],
               'source_time_frames': list(ref['source_time_frames']),
               'reference_balance': a, 'candidate_balance': b,
               'raw_h2_h3_balance_delta_db': b['raw_h2_minus_h3_db'] - a['raw_h2_minus_h3_db'],
               'raw_even_odd_balance_delta_db': b['raw_even_minus_odd_db'] - a['raw_even_minus_odd_db'],
               'raw_even_mean_square_delta': b['raw_even_h2_h8_mean_square'] - a['raw_even_h2_h8_mean_square'],
               'raw_odd_mean_square_delta': b['raw_odd_h3_h7_mean_square'] - a['raw_odd_h3_h7_mean_square']}
        if reference_phase is not None:
            row['phase'] = []
            for n in (2, 3):
                left = phase_rows[0][index]['raw_relative_phase_h2_h3_degrees'][n - 2]
                right = phase_rows[1][index]['raw_relative_phase_h2_h3_degrees'][n - 2]
                raw = _wrap(right - left) if left is not None and right is not None else None
                joint = (ref['channel0_h2_h8_prominent'][n - 2]
                         and cand['channel0_h2_h8_prominent'][n - 2] and raw is not None)
                row['phase'].append({'harmonic': n, 'raw_delta_degrees': raw,
                                     'jointly_prominent': bool(joint),
                                     'qualified_descriptive_delta_degrees': raw if joint else None,
                                     'status': 'descriptive_no_pass_gate' if joint else 'inconclusive_weak_or_zero_component'})
        rows.append(row)
    return {'schema': SCHEMA, 'signed_error_convention': 'candidate_minus_reference',
            'magnitude_comparison': base, 'windows': rows,
            'reference_phase': copy.deepcopy(reference_phase),
            'candidate_phase': copy.deepcopy(candidate_phase),
            'acceptance': 'Descriptive harmonic balance and phase only; no new sonic-identity gate.'}
