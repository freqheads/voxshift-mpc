"""P100 Mix interpretation of unchanged, matched processor endpoint captures.

VoxShift owns the physical Mix mapping and prospective model hypotheses.  The
frozen P100 endpoint diagnostic owns least-squares identification; DSP Lab owns
RMS/dB primitives and callers use its reader/provenance/retention mechanisms.
This module owns no files, plugins, subprocesses, timing fit or normalization.
"""
import math

import numpy as np

from dsp_lab.metrics import db, rms
from parameter100_features import mix_diagnostics


SCHEMA = 'voxshift-p100-endpoint-mix-v1'


def _percent(value):
    if isinstance(value, (bool, np.bool_)):
        raise ValueError('Physical Mix must be finite percent0..100')
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError('Physical Mix must be finite percent0..100') from error
    if not math.isfinite(value) or not 0 <= value <= 100:
        raise ValueError('Physical Mix must be finite percent0..100')
    return value


def mix_hypotheses(mix_percent):
    """Return explicit coefficient hypotheses at physical Mix percent0..100.

    ``linear`` is the current OWN-source settled-control contract.  The
    equal-power sine/cosine hypothesis is a comparison descriptor, never an
    assertion about the reference implementation.  No data are fitted here.
    Invalid/nonfinite/bool/out-of-range percentages raise ``ValueError``.
    """
    amount = _percent(mix_percent) / 100
    if amount in (0, 1):
        equal = (1 - amount, amount)
    else:
        equal = (math.cos(math.pi * amount / 2), math.sin(math.pi * amount / 2))
    return {'linear': {'dry': 1 - amount, 'wet': amount},
            'equal_power_sine_cosine': {'dry': equal[0], 'wet': equal[1]}}


def _window(frames, count, neutral_delay):
    if (not isinstance(frames, (tuple, list)) or len(frames) != 2
            or any(isinstance(value, bool) or not isinstance(value, int)
                   for value in (*frames, neutral_delay))):
        raise ValueError('Two integer source-time bounds and integer delay required')
    first, last = frames
    if not 0 <= first < last or neutral_delay < 0 or last + neutral_delay > count:
        raise ValueError('Source-time window plus measured delay must fit all complete recordings')
    return first + neutral_delay, last + neutral_delay


def _residual(values, prediction):
    error = rms(values - prediction, dtype=np.float64)
    output_rms = rms(values, dtype=np.float64)
    return {'rms_linear': error, 'rms_dbfs': db(error),
            'relative_to_output_db': db(error) - db(output_rms) if output_rms > 1e-12 else None}


def measure_endpoint_mix(dry, mixed, wet, mix_percent, source_frames, *, neutral_delay=0):
    """Describe one processor's Mix against its OWN Mix0/Mix100 endpoints.

    Arrays must be complete finite stereo float32 recordings of identical
    shape.  All controls apart from Mix, source samples, rate/block, fresh/reset
    policy and host path must match; the caller verifies those identities.
    ``source_frames`` is an explicit half-open integer source-time window.
    ``neutral_delay`` is the processor's independently measured nonnegative
    impulse delay, added ONCE to all three arrays.  No endpoint-specific/per-case
    delay, gain, polarity, DC or channel fit is performed.

    The core diagnostic returns unconstrained dry/wet least-squares coefficients,
    rank/condition and residual; deficient rank is inconclusive.  Global and
    individual-channel results remain separate.  Fixed linear/equal-power model
    waveform residuals and raw endpoint/output RMS/DC/peaks remain visible.
    Coefficient identification is labeled fitting, never applied to stored audio.
    Conditioning has no new confidence/pass threshold.  RMS dB uses DSP Lab's
    -240dB amplitude floor; linear values preserve exact zero.  Silent relative
    residual is ``None``.  The result is detached finite JSON data.

    No inputs are mutated/retained.  Invalid arrays, percentage, bounds or delay
    raise ``ValueError``.  This does not verify capture provenance, infer a vendor
    algorithm or establish listening acceptance; caller owns those obligations.
    """
    arrays = [np.asarray(value) for value in (dry, mixed, wet)]
    if (any(value.dtype != np.float32 or value.ndim != 2 or value.shape[1] != 2
            or not len(value) or not np.isfinite(value).all() for value in arrays)
            or len({value.shape for value in arrays}) != 1):
        raise ValueError('Three complete finite equal-shape stereo float32 recordings required')
    percent = _percent(mix_percent)
    observed = _window(source_frames, len(arrays[0]), neutral_delay)
    hypotheses = mix_hypotheses(percent)
    first, last = observed
    regions = [value[first:last].astype(np.float64) for value in arrays]
    endpoint = mix_diagnostics(*arrays, observed)
    channels = [mix_diagnostics(*(value[:, channel:channel + 1] for value in arrays), observed)
                for channel in range(2)]
    models = {}
    for name, coefficients in hypotheses.items():
        prediction = regions[0] * coefficients['dry'] + regions[2] * coefficients['wet']
        models[name] = {
            'coefficients': coefficients,
            'global_residual': _residual(regions[1], prediction),
            'channel_residuals': [_residual(regions[1][:, channel], prediction[:, channel])
                                  for channel in range(2)],
            'identified_minus_hypothesis_coefficients': {
                'dry': endpoint['dry_coefficient'] - coefficients['dry'],
                'wet': endpoint['wet_coefficient'] - coefficients['wet']},
            'coefficient_comparison_status': endpoint['status'],
        }
    raw = {}
    for name, region in zip(('dry_endpoint', 'mixed', 'wet_endpoint'), regions):
        levels = [rms(region[:, channel], dtype=np.float64) for channel in range(2)]
        raw[name] = {'rms_linear_per_channel': levels,
                     'rms_dbfs_per_channel': [db(value) for value in levels],
                     'dc_linear_per_channel': np.mean(region, axis=0).tolist(),
                     'peak_linear_per_channel': np.max(np.abs(region), axis=0).tolist()}
    return {
        'schema': SCHEMA, 'mix_percent': percent,
        'source_time_frames': list(source_frames), 'observed_frames': list(observed),
        'measured_neutral_delay_frames': neutral_delay,
        'endpoint_identification': endpoint, 'channel_endpoint_identification': channels,
        'raw_window_levels': raw, 'hypotheses': models,
        'kind': 'explicit_endpoint_coefficient_identification_and_unfitted_hypothesis_residuals',
        'timing': 'Same measured neutral delay for all three endpoints; no per-case alignment',
        'scope': 'Matched fresh processor endpoints only; no normalization, source-gain inference, fidelity pass or listening verdict',
    }


def compare_endpoint_mix(reference, candidate):
    """Compare two verified ``measure_endpoint_mix`` results, without audio IO.

    Settings/source-time windows must match; measured delays may differ.  Return
    signed candidate-minus-reference coefficient and raw mixed-level deltas.
    Identified coefficients remain inconclusive when either basis is deficient;
    raw values are retained.  No cross-processor delay/gain fit or pooled score
    is created.  Caller verifies identical stimuli, physical controls and all
    capture provenance.  Missing fields raise ``KeyError``; different schema,
    percentages or source windows raise ``ValueError``.  Inputs are not mutated.
    """
    if (reference['schema'] != SCHEMA or candidate['schema'] != SCHEMA
            or reference['mix_percent'] != candidate['mix_percent']
            or reference['source_time_frames'] != candidate['source_time_frames']):
        raise ValueError('Matched P100 endpoint-mix schema, setting and source window required')
    ref, cand = reference['endpoint_identification'], candidate['endpoint_identification']
    identified = ref['status'] == cand['status'] == 'measured'
    def delta(left, right):
        return None if left is None or right is None else left - right
    models = {}
    for name in reference['hypotheses']:
        models[name] = {
            'unfitted_waveform_residual_rms_dbfs_delta':
                candidate['hypotheses'][name]['global_residual']['rms_dbfs']
                - reference['hypotheses'][name]['global_residual']['rms_dbfs']}
    return {
        'schema': SCHEMA, 'mix_percent': reference['mix_percent'],
        'source_time_frames': list(reference['source_time_frames']),
        'signed_error': 'candidate_minus_reference',
        'dry_coefficient_delta': cand['dry_coefficient'] - ref['dry_coefficient'],
        'wet_coefficient_delta': cand['wet_coefficient'] - ref['wet_coefficient'],
        'coefficient_delta_status': 'measured' if identified else 'inconclusive_rank_deficient_basis',
        'endpoint_residual_relative_to_output_db_delta':
            delta(cand['residual_relative_to_output_db'], ref['residual_relative_to_output_db']),
        'raw_mixed_rms_dbfs_delta_per_channel':
            [a - b for a, b in zip(candidate['raw_window_levels']['mixed']['rms_dbfs_per_channel'],
                                  reference['raw_window_levels']['mixed']['rms_dbfs_per_channel'])],
        'unfitted_hypotheses': models,
        'scope': 'Descriptive matched-setting feature deltas; no pooled score or pass threshold',
    }
