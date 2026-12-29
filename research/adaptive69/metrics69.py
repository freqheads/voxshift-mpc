"""VoxShift-only range-boundary diagnostics for validated actual publications.

``Publication69`` is the consumer callback for ``metrics68.trough_summary``.
It observes the complete read-only curve and never writes detector, audio,
truth, trace or sidecar state.  Raw/rank equality and refined-pitch precision
are deliberately separate: confirmation/stability may change downstream of
the one allowed displacement change.
"""
import hashlib
import json
import math

import numpy as np


# Explicit original169 fields whose values cannot be changed by the new
# displacement bound.  Refined selection Hz/period, aggregate evidence,
# stability/confirmation, carrier/render and audio fields are not invariants.
# The unavailable refined-global-minimum field remains the original NaN marker.
PROTECTED_COLUMNS = (
    'frame', 'callback', 'callback_offset', 'observation_samples',
    'analysis_reference_channel', 'analysis_reference_switches',
    'analysis_reference_invalid_frames',
    'full_range_hz', 'full_range_confidence', 'full_range_ready',
    'full_range_voiced', 'full_range_updated', 'full_range_rms',
    'full_range_estimate_sample',
    'selection_confidence', 'selection_voiced', 'selection_updated',
    'yin_integer_global_minimum', 'yin_refined_global_minimum',
    'yin_selected_integer_lag', 'yin_near_minimum_troughs',
    'h56_pre_clock', 'h56_clock', 'h56_reset_epoch',
)

_TOP_INVARIANTS = (
    'schema', 'frame', 'engine_clock_after_tick', 'engine_reset_epoch',
    'epoch_changed_since_last_publication',
    'analysis_clock_discontinuity_since_previous_publication',
    'analysis_clock_discontinuities_since_previous_publication',
    'analysis_clock_discontinuities_total',
    'analysis_reference_channel', 'analysis_reference_switches',
    'minimum_lag', 'maximum_lag', 'curve_first_lag', 'curve_last_lag',
    'nonfinite_curve_values', 'nonfinite_search_values', 'curve_complete',
    'outer_gates', 'observed_search_minimum', 'troughs', 'trough_count',
    'eligible_trough_count', 'first_eligible_lag',
    'selected_lag_reconstruction_matches', 'eligible_count_reconstruction_matches',
)
_INTEGER_SELECTION = (
    'confidence', 'voiced', 'integer_global_minimum',
    'selected_integer_lag', 'near_minimum_troughs',
)
_PREVIOUS_INVARIANTS = ('frame', 'estimate_sample')
_STREAMS = {
    'near_global_selection': ('selection_voiced', 'selection_hz'),
    'selected': ('selected_available', 'selected_hz'),
    'confirmed': ('confirmed_available', 'confirmed_hz'),
}
_EXAMPLES = 12


def _need(value, message):
    if not value:
        raise ValueError(message)


def _canonical(value):
    """Finite canonical JSON, with framing supplied by each trailing newline."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=True, allow_nan=False).encode('ascii')


def _number(value):
    return value is not None and math.isfinite(float(value))


def _positive(value):
    return _number(value) and float(value) > 0.


def _clamp(value, lower, upper):
    # Same comparison order as std::clamp for the finite values admitted here.
    return lower if value < lower else upper if upper < value else value


def _distribution(values, unavailable, invalid, denominator):
    values = np.asarray(values, dtype=np.float64)
    return dict(count=int(len(values)), eligible_publications=int(denominator),
        unavailable_publications=int(unavailable),
        invalid_available_frequency_publications=int(invalid),
        median_absolute_error_cents=float(np.quantile(values, .5, method='linear')) if len(values) else None,
        maximum_absolute_error_cents=float(np.max(values)) if len(values) else None,
        all_eligible_publications_accounted=int(len(values))+unavailable+invalid == denominator)


class Publication69:
    """Stream range69 metrics after the existing full sidecar validation.

    Args:
        rate: Actual sample rate in Hz.
        truth: One authored F0 per trace frame; zero marks inactive truth.
        trace: Original169 Float64 frame matrix, owned by the caller.
        columns: Exact original169 column names.
        primary: True only for the prospective pure1000Hz/44100Hz cells.

    Call once per actual raw publication, in order, with the validated sidecar
    object and its read-only complete Float64 curve.  ``result()`` contains
    finite scalar JSON, hashes and at most twelve chronological examples in
    each diagnostic category.  No dense curves or audio are retained here.
    """

    def __init__(self, rate, truth, trace, columns, primary=False):
        self.rate = float(rate)
        _need(math.isfinite(self.rate) and self.rate > 1000., 'Actual finite rate required')
        self.truth, self.trace = np.asarray(truth), trace
        self.index = {name: i for i, name in enumerate(columns)}
        _need(len(self.index) == len(columns) == 169, 'Exact unique original169 columns required')
        _need(len(self.truth) == len(trace) and trace.ndim == 2 and trace.shape[1] == 169,
              'Truth/trace geometry differs')
        _need(np.isfinite(self.truth).all() and np.all(self.truth >= 0.), 'Finite nonnegative truth required')
        required = set(PROTECTED_COLUMNS) | {
            'selection_hz', 'selection_period_samples', 'selected_available',
            'selected_hz', 'confirmed_available', 'confirmed_hz',
            'provisional_available', 'provisional_hz',
        }
        _need(required <= self.index.keys(), 'Original169 diagnostic fields unavailable')
        self.primary = bool(primary)
        if self.primary:
            _need(self.rate == 44100. and np.any(self.truth > 0.)
                  and np.all(self.truth[self.truth > 0.] == 1000.),
                  'Primary precision applies only to pure1000Hz at44100Hz')
        self._projection = hashlib.sha256()
        self._curves = hashlib.sha256()
        self._last_frame = -1
        self._counts = {name: 0 for name in (
            'publication_records', 'truth_active_publications', 'truth_inactive_publications',
            'cold_not_ready_publications', 'no_integer_lag_selected_publications',
            'first_lag_selected_publications', 'eligible_first_lag_publications',
            'later_lag_selected_publications', 'near_global_voiced_publications',
            'selected_available_publications', 'confirmed_available_publications',
            'provisional_available_publications',
            'actual_refinement_activation_publications',
            'selected_first_lag_without_finite_neighbors_publications',
            'period_matches_literal_exact_publications',
            'period_matches_candidate_exact_publications',
            'period_matches_neither_exact_publications',
            'previous_publication_history_records', 'last_confirmed_history_records',
        )}
        self._primary_denominator = 0
        self._errors = {name: [] for name in _STREAMS}
        self._unavailable = {name: 0 for name in _STREAMS}
        self._invalid = {name: 0 for name in _STREAMS}
        self._examples = []
        self._unavailable_examples = []
        self._period_error = dict(literal=0., candidate=0.)

    def _value(self, frame, name):
        return self.trace[frame, self.index[name]]

    def __call__(self, row, curve):
        frame = int(row['frame'])
        _need(self._last_frame < frame < len(self.truth), 'Publications must be strictly chronological')
        _need(not curve.flags.writeable and curve.ndim == 1, 'Validated read-only complete curve required')
        self._last_frame = frame
        first, last = int(row['minimum_lag']), int(row['maximum_lag'])
        _need(first > 0 and last >= first and len(curve) == last+2, 'Complete curve geometry differs')
        chosen = int(row['selection']['selected_integer_lag'])
        _need(chosen == 0 or first <= chosen <= last, 'Selected integer lag outside declared search')
        _need(row['selection']['period_samples'] == self._value(frame, 'selection_period_samples')
              and row['selection']['hz'] == self._value(frame, 'selection_hz'),
              'Sidecar and original169 refined selection differ')
        previous = row['previous_publication']
        projection = {name: row[name] for name in _TOP_INVARIANTS}
        projection.update(raw=dict(row['raw']), policy=dict(row['policy']),
            selection={name: row['selection'][name] for name in _INTEGER_SELECTION},
            previous_publication=None if previous is None else
                {name: previous[name] for name in _PREVIOUS_INVARIANTS})
        self._projection.update(_canonical(projection)+b'\n')
        self._curves.update(np.asarray(curve, dtype='<f8').tobytes())
        counts = self._counts
        counts['publication_records'] += 1
        active = self.truth[frame] > 0.
        counts['truth_active_publications' if active else 'truth_inactive_publications'] += 1
        counts['cold_not_ready_publications'] += int(not row['raw']['ready'])
        counts['no_integer_lag_selected_publications'] += int(chosen == 0)
        counts['first_lag_selected_publications'] += int(chosen == first)
        counts['later_lag_selected_publications'] += int(chosen > first)
        counts['near_global_voiced_publications'] += int(bool(row['selection']['voiced']))
        for name in ('selected', 'confirmed', 'provisional'):
            counts[name+'_available_publications'] += int(self._value(frame, name+'_available') == 1.)
        counts['previous_publication_history_records'] += int(previous is not None)
        counts['last_confirmed_history_records'] += int(row['last_confirmed_publication'] is not None)
        first_trough = next((item for item in row['troughs'] if item['lag'] == first), None)
        eligible = bool(chosen == first and first_trough is not None
                        and first_trough['original_eligible'] and first_trough['actual_selected'])
        counts['eligible_first_lag_publications'] += int(eligible)
        if chosen == first:
            neighbors = curve[first-1:first+2]
            if np.isfinite(neighbors).all():
                a, b, c = (float(value) for value in neighbors)
                denominator = a-2.*b+c
                raw_displacement = .5*(a-c)/denominator if denominator > 0. else 0.
                _need(math.isfinite(raw_displacement), 'Nonfinite displacement cannot be interpreted')
                minimum = min(-.5, max(-1., self.rate/1000.-float(first)))
                old = _clamp(float(first)+_clamp(raw_displacement, -.5, .5), self.rate/1000., self.rate/65.)
                new = _clamp(float(first)+_clamp(raw_displacement, minimum, .5), self.rate/1000., self.rate/65.)
                actual = row['selection']['period_samples']
                _need(_positive(actual), 'Selected first-lag period must be finite and positive')
                actual = float(actual)
                counts['period_matches_literal_exact_publications'] += int(actual == old)
                counts['period_matches_candidate_exact_publications'] += int(actual == new)
                counts['period_matches_neither_exact_publications'] += int(actual != old and actual != new)
                self._period_error['literal'] = max(self._period_error['literal'], abs(actual-old))
                self._period_error['candidate'] = max(self._period_error['candidate'], abs(actual-new))
                # Being at the first lag alone is not an activation: both
                # displacement clamps and the final physical clamp apply.
                if old != new:
                    counts['actual_refinement_activation_publications'] += 1
                    if len(self._examples) < _EXAMPLES:
                        self._examples.append(dict(frame=frame, truth_hz=float(self.truth[frame]),
                            selected_integer_lag=chosen, a=a, b=b, c=c, denominator=denominator,
                            unclipped_displacement=raw_displacement, new_minimum_displacement=minimum,
                            literal_period_samples=old, candidate_period_samples=new,
                            actual_period_samples=actual, literal_hz=self.rate/old,
                            candidate_hz=self.rate/new, actual_hz=float(row['selection']['hz'])))
            else:
                counts['selected_first_lag_without_finite_neighbors_publications'] += 1
        if self.primary and active and eligible:
            self._primary_denominator += 1
            missing = []
            for name, (availability, frequency) in _STREAMS.items():
                available = self._value(frame, availability) == 1.
                hz = self._value(frame, frequency)
                if not available:
                    self._unavailable[name] += 1
                    missing.append(name)
                elif not _positive(hz):
                    self._invalid[name] += 1
                    missing.append(name+'_invalid')
                else:
                    self._errors[name].append(abs(1200.*math.log2(float(hz)/float(self.truth[frame]))))
            if missing and len(self._unavailable_examples) < _EXAMPLES:
                self._unavailable_examples.append(dict(frame=frame, unavailable_or_invalid=missing,
                    stable_estimates=int(row['selection']['stable_estimates'])))

    def result(self):
        """Return a fresh finite JSON object; no population or error trimming."""
        active = self.truth > 0.
        ready = np.asarray(self.trace[:, self.index['full_range_ready']]) == 1.
        found = np.flatnonzero(ready)
        first_ready = int(found[0]) if len(found) else None
        frame_coverage = dict(total_frames=len(self.truth),
            truth_active_frames=int(np.count_nonzero(active)),
            truth_inactive_frames=int(np.count_nonzero(~active)),
            first_full_range_ready_frame=first_ready,
            frames_before_first_full_range_ready=first_ready if first_ready is not None else len(self.truth),
            active_not_ready_frames=int(np.count_nonzero(active & ~ready)))
        for name, availability in (('near_global_selection', 'selection_voiced'),
                ('selected', 'selected_available'), ('confirmed', 'confirmed_available'),
                ('provisional', 'provisional_available')):
            available = np.asarray(self.trace[:, self.index[availability]]) == 1.
            if name == 'near_global_selection':
                available = available & ready
            frame_coverage[name] = dict(available_on_active_frames=int(np.count_nonzero(active & available)),
                unavailable_on_active_frames=int(np.count_nonzero(active & ~available)),
                available_on_inactive_frames=int(np.count_nonzero(~active & available)))
        precision = dict(enabled=self.primary, rate_hz=self.rate,
            truth_hz=1000. if self.primary else None,
            population='Every active actual publication selecting the original-eligible first integer lag; no time/error trimming.',
            eligible_publications=self._primary_denominator,
            declared_strict_maximum_error_cents=5.,
            unavailable_is_not_correct=True,
            **{name: _distribution(self._errors[name], self._unavailable[name], self._invalid[name],
                    self._primary_denominator) for name in _STREAMS})
        result = dict(raw_rank_projection_sha256=self._projection.hexdigest(),
            raw_rank_projection_policy='Canonical finite sorted-key compact ASCII JSON plus newline per actual publication; includes full raw provider, integer selection, complete trough list, policy, outer gates, geometry, analysis/reference clocks and previous raw-publication frame/stamp. Excludes refined selection Hz/period, stability, confirmation history and carrier/audio state.',
            complete_curve_canonical_Float64_sha256=self._curves.hexdigest(),
            curve_hash_policy='Concatenate every validated actual-publication complete curve as canonical little-endian Float64; canonical NaN comes from metrics68 validation.',
            actual_refinement_activation_publications=self._counts['actual_refinement_activation_publications'],
            activation_policy='Count only selected-first-lag publications whose literal old/new displacement and final physical clamps produce different periods; not merely lag==first.',
            publication_coverage=dict(self._counts), frame_coverage=frame_coverage,
            primary_first_lag_precision=precision,
            selected_first_lag_formula_maximum_absolute_period_error_samples=dict(self._period_error),
            first12_refinement_activation_examples=list(self._examples),
            refinement_activation_examples_not_retained=self._counts['actual_refinement_activation_publications']-len(self._examples),
            first12_primary_eligible_unavailable_examples=list(self._unavailable_examples),
            no_pitch_or_quality_acceptance_inferred=True, truth_sent_to_processor=False)
        _canonical(result)
        return result
