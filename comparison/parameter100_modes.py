"""VoxShift Mode semantics over independently measured P100 pitch families.

This adapter owns note targets and compact interpretation only. DSP Lab and
parameter100_pitch_family own measurements and the unchanged family policy.
Intended targets never supply a missing or ambiguous observed fundamental.
"""
import copy
import math

try:
    from .parameter100_pitch_family import SCHEMA as FAMILY_SCHEMA
except ImportError:
    from parameter100_pitch_family import SCHEMA as FAMILY_SCHEMA

SCHEMA = 'voxshift-p100-mode-window-v1'
MODE_NAMES = ('Transpose', 'Quantize', 'Robot')


def _finite(value):
    if isinstance(value, bool):
        raise ValueError('Finite numeric note or offset required')
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError('Finite numeric note or offset required') from error
    if not math.isfinite(result):
        raise ValueError('Finite numeric note or offset required')
    return result


def intended_note(source_midi, mode, pitch, *, robot_note=60):
    """Return A440 MIDI source-law target, without examining audio.

    Mode is the integral physical index 0/1/2. Pitch and notes are semitones.
    Quantize uses C++ round's half-away-from-zero law before adding Pitch.
    Robot defaults to corrected MIDI60; use explicit robot_note=72 solely for
    the frozen original native source-law diagnostic. No quantization scale,
    hysteresis or tracker policy is inferred from these stationary targets.
    """
    source, offset, robot = map(_finite, (source_midi, pitch, robot_note))
    if isinstance(mode, bool) or mode not in (0, 1, 2) or int(mode) != mode:
        raise ValueError('Physical Mode index 0, 1 or 2 required')
    if mode == 0:
        base = source
    elif mode == 1:
        base = math.copysign(math.floor(abs(source) + .5), source)
    else:
        base = robot
    return base + offset


def interpret_mode_window(family, source_midi, mode, pitch, *, robot_note=60):
    """Detach one family record and attach a separately declared note target.

    ``family`` is a matching unchanged measure_pitch_family result from verified
    audio. All YIN alternatives, candidate-grid statuses, primitive candidates,
    spectral witnesses and missing/ambiguous status survive in compact output.
    Only the separately adjudicated supported fundamental yields observed MIDI
    and cents-to-target; otherwise both remain None. No pass threshold, fitting,
    capture I/O, target-guided selection or reference-equivalence claim occurs.
    Caller owns matching source-time windows, controls, provenance and policy.
    """
    if family['schema'] != FAMILY_SCHEMA:
        raise ValueError('P100 pitch-family record required')
    note = intended_note(source_midi, mode, pitch, robot_note=robot_note)
    observed = family['adjudicated_fundamental_hz']
    if observed is not None:
        observed = _finite(observed)
        if observed <= 0 or family['status'] != 'supported_present_fundamental':
            raise ValueError('Observed fundamental requires resolved positive family')
    compact = {
        'schema': SCHEMA, 'mode': MODE_NAMES[int(mode)], 'mode_index': int(mode),
        'pitch_semitones': float(pitch), 'source_midi_A440': float(source_midi),
        'intended_midi_A440': note, 'intended_hz': 440 * 2 ** ((note - 69) / 12),
        'target_role': 'Separate declared source-law target; never fundamental selection',
        'family_status': family['status'], 'adjudicated_fundamental_hz': observed,
        'adjudicated_midi_A440': 69 + 12 * math.log2(observed / 440) if observed else None,
        'adjudicated_minus_intended_cents': 100 * (69 + 12 * math.log2(observed / 440) - note) if observed else None,
        'observed_frames': family['observed_frames'],
        'supported_primitive_family_candidates_hz': family['supported_primitive_family_candidates_hz'],
        'yin_observation': family['yin_observation'],
        'prominent_retained_spectral_peaks': family['prominent_retained_spectral_peaks'],
        'all_yin_candidate_grid_summaries': [{key: grid[key] for key in (
            'frequency_hz', 'status', 'prominent_index_gcd', 'fundamental_prominent',
            'primitive_family_supported', 'matched_retained_spectral_power_fraction',
            'weighted_spectral_grid_rms_residual_bins', 'prominent_harmonic_indices',
            'raw_odd_minus_even_db')} for grid in family['all_yin_candidate_grids']],
        'limits': family['limits'],
    }
    return copy.deepcopy(compact)
