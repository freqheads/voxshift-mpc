"""Plugin-owned interpretation of P100's fixed Drive input-level ladder.

This module consumes existing ``parameter100_features.measure_audio`` records;
it never opens audio, hosts a plugin, recomputes a descriptor, fits a delay/gain,
or changes supplied dictionaries. DSP Lab owns those shared mechanisms. The
caller owns provenance, control/readback verification and evidence retention.
An arbitrary dictionary is not qualified native/reference evidence.
"""
import math

from parameter100_drive import interpret_core_d220

SCHEMA = 'voxshift-p100-d220-level-response-v1'
_RMS_SINE_OFFSET_DB = 20 * math.log10(math.sqrt(2))


def _difference(left, right):
    return None if left is None or right is None else left - right


def _finite(value):
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError('Finite numeric feature values required') from error
    if not math.isfinite(result):
        raise ValueError('Finite numeric feature values required')
    return result


def _bands(window, policy):
    values = window['band_mean_power_dbfs']
    if len(values) != len(policy['analysis']['bands']['edges_hz']) - 1:
        raise ValueError('Existing core band roster differs from adopted policy')
    result = []
    for pair in values:
        if len(pair) != 2:
            raise ValueError('Existing stereo band powers required')
        result.append([_finite(value) for value in pair])
    return result


def interpret_d220_level_response(measurements, policy):
    """Describe one Drive setting's three existing D220 feature windows.

    ``measurements`` is the unmodified detached core ``measure_audio`` result
    at 48 kHz. ``policy`` is the adopted P100 policy, including source-time
    windows, input PEAK dBFS levels and harmonic floors. Output is detached JSON
    data with per-level H1 peak gain, two-channel RMS gain, raw H1..H8 and band
    observations, H2..H8 ratios, and adjacent/full-span output/input slopes.
    A slope is dB output change per dB input change. Gain reduction is lower
    level gain minus higher level gain; positive means compressive growth.

    H1 gain/ratios/compression are inconclusive below the adopted absolute H1
    floor. Raw ratios are retained with that status. Zero RMS produces ``None``
    for logarithmic RMS gain and dependent slopes rather than a fitted floor.
    These fixed steady observations do not establish dynamics, total THD+N,
    vendor implementation, reference similarity or listening acceptance.

    Missing fields raise ``KeyError``; malformed/nonfinite values, wrong rate,
    window/band rosters or nonincreasing input levels raise ``ValueError``.
    Supplied records are neither mutated nor retained by reference.
    """
    base = interpret_core_d220(measurements, policy)
    absolute_floor = _finite(policy['analysis']['drive_harmonics']['active_absolute_floor_dbfs'])
    relative_floor = _finite(policy['analysis']['drive_harmonics']['active_relative_floor_dbc'])
    windows = []
    for original, row in zip(measurements['windows'], base['windows']):
        level = _finite(row['input_peak_dbfs'])
        harmonics = row['channel0_harmonic_levels_dbfs']
        ratios = [value - harmonics[0] for value in harmonics[1:]]
        h1_valid = row['channel0_h1_measurable']
        windows.append({
            **row,
            'input_rms_dbfs': level - _RMS_SINE_OFFSET_DB,
            'output_rms_dbfs_per_channel': [20 * math.log10(value) if value else None
                                          for value in row['raw_rms_per_channel']],
            'channel0_h2_h8_dbc': ratios,
            'channel0_harmonic_ratio_status': 'measurable' if h1_valid else 'inconclusive_h1_below_floor',
            'channel0_h2_h8_prominent': [bool(h1_valid and value >= absolute_floor and ratio >= relative_floor)
                                       for value, ratio in zip(harmonics[1:], ratios)],
            'existing_band_mean_power_dbfs': _bands(original, policy),
        })
    levels = [row['input_peak_dbfs'] for row in windows]
    if not all(right > left for left, right in zip(levels, levels[1:])):
        raise ValueError('D220 input levels must be strictly increasing')
    intervals = []
    for low_index, high_index in ((0, 1), (1, 2), (0, 2)):
        low, high = windows[low_index], windows[high_index]
        span = high['input_peak_dbfs'] - low['input_peak_dbfs']
        h1_gain_reduction = _difference(low['channel0_h1_gain_db'], high['channel0_h1_gain_db'])
        rms_reduction = [_difference(a, b) for a, b in zip(low['rms_gain_db_per_channel'], high['rms_gain_db_per_channel'])]
        intervals.append({
            'window_indices': [low_index, high_index],
            'input_peak_levels_dbfs': [low['input_peak_dbfs'], high['input_peak_dbfs']],
            'input_level_span_db': span,
            'channel0_h1_output_per_input_slope': 1 - h1_gain_reduction / span if h1_gain_reduction is not None else None,
            'channel0_h1_gain_reduction_db': h1_gain_reduction,
            'rms_output_per_input_slope_per_channel': [1 - value / span if value is not None else None for value in rms_reduction],
            'rms_gain_reduction_db_per_channel': rms_reduction,
        })
    return {
        'schema': SCHEMA,
        'kind': 'existing_D220_feature_interpretation_no_audio_reads_or_measurements',
        'known_excitation_hz': base['known_excitation_hz'],
        'harmonic_channel': 0,
        'harmonic_indices': list(range(2, 9)),
        'harmonic_floors': {'absolute_dbfs': absolute_floor, 'relative_dbc': relative_floor},
        'windows': windows,
        'intervals': intervals,
        'slope_interpretation': '1 proportional; 0 constant output; 0..1 compressive; >1 expansive; <0 decreasing output; no pass tolerance assigned',
        'level_history': 'Ascending source ladder; one fresh instance per Drive, not per plateau; no attack/release/hysteresis identification',
    }


def compare_d220_level_response(reference, candidate, policy):
    """Compare verified matched-setting D220 records without fitting anything.

    Arguments have the same contract as ``interpret_d220_level_response``.
    Every signed error is candidate minus reference. Per-level absolute H1/RMS
    gain errors remain separate from interval compression errors and H2..H8
    dBc errors. Prominent harmonic summaries use the adopted union mask; a
    harmonic active in only one processor is retained. Raw harmonic errors,
    below-floor ratios and band descriptors remain in the returned records.
    No level pooling, control-taper fit, confidence or fidelity pass is created.
    The caller must verify identical input, physical controls and provenance.
    Missing/malformed data have the errors documented on the interpreter.
    """
    reference = interpret_d220_level_response(reference, policy)
    candidate = interpret_d220_level_response(candidate, policy)
    rows = []
    for ref, cand in zip(reference['windows'], candidate['windows']):
        if (ref['input_peak_dbfs'] != cand['input_peak_dbfs']
                or ref['source_time_frames'] != cand['source_time_frames']):
            raise ValueError('Matched D220 input levels and source windows required')
        h1_valid = ref['channel0_h1_measurable'] and cand['channel0_h1_measurable']
        harmonics = []
        for index in range(7):
            active_ref = ref['channel0_h2_h8_prominent'][index]
            active_cand = cand['channel0_h2_h8_prominent'][index]
            harmonics.append({
                'harmonic': index + 2,
                'reference_prominent': active_ref,
                'candidate_prominent': active_cand,
                'union_prominent': active_ref or active_cand,
                'candidate_only_prominent': active_cand and not active_ref,
                'reference_only_prominent': active_ref and not active_cand,
                'absolute_level_delta_db': cand['channel0_harmonic_levels_dbfs'][index + 1] - ref['channel0_harmonic_levels_dbfs'][index + 1],
                'raw_ratio_delta_db': cand['channel0_h2_h8_dbc'][index] - ref['channel0_h2_h8_dbc'][index],
                'ratio_delta_status': 'measurable' if h1_valid else 'inconclusive_h1_below_floor',
            })
        prominent = [row for row in harmonics if row['union_prominent']]
        comparable = prominent if h1_valid else []
        rows.append({
            'input_peak_dbfs': ref['input_peak_dbfs'],
            'source_time_frames': list(ref['source_time_frames']),
            'channel0_h1_gain_delta_db': _difference(cand['channel0_h1_gain_db'], ref['channel0_h1_gain_db']),
            'rms_gain_delta_db_per_channel': [_difference(a, b) for a, b in zip(cand['rms_gain_db_per_channel'], ref['rms_gain_db_per_channel'])],
            'harmonics': harmonics,
            'union_prominent_count': len(prominent),
            'prominent_comparison_status': ('inconclusive_h1_below_floor' if not h1_valid else 'measured' if prominent else 'no_prominent_h2_h8'),
            'prominent_absolute_level_rms_delta_db': math.sqrt(sum(row['absolute_level_delta_db'] ** 2 for row in comparable) / len(comparable)) if comparable else None,
            'prominent_ratio_rms_delta_db': math.sqrt(sum(row['raw_ratio_delta_db'] ** 2 for row in comparable) / len(comparable)) if comparable else None,
        })
    intervals = []
    for ref, cand in zip(reference['intervals'], candidate['intervals']):
        intervals.append({
            'window_indices': list(ref['window_indices']),
            'input_peak_levels_dbfs': list(ref['input_peak_levels_dbfs']),
            'channel0_h1_slope_delta': _difference(cand['channel0_h1_output_per_input_slope'], ref['channel0_h1_output_per_input_slope']),
            'channel0_h1_gain_reduction_delta_db': _difference(cand['channel0_h1_gain_reduction_db'], ref['channel0_h1_gain_reduction_db']),
            'rms_slope_delta_per_channel': [_difference(a, b) for a, b in zip(cand['rms_output_per_input_slope_per_channel'], ref['rms_output_per_input_slope_per_channel'])],
            'rms_gain_reduction_delta_db_per_channel': [_difference(a, b) for a, b in zip(cand['rms_gain_reduction_db_per_channel'], ref['rms_gain_reduction_db_per_channel'])],
        })
    return {
        'schema': SCHEMA,
        'kind': 'matched_setting_D220_comparison_no_gain_delay_or_polarity_fit',
        'signed_error_convention': 'candidate_minus_reference',
        'reference': reference,
        'candidate': candidate,
        'windows': rows,
        'intervals': intervals,
        'acceptance': 'Descriptive; no new compression or sonic-identity threshold',
    }
