"""VoxShift adaptive71 known-F0 decisions and joint regression policy.

Every transport frame is classified, including cold history, active body,
internal zero intervals, and appended tail/framing. Truth is analysis-only.
Results contain counts, bounded frame indices and event-response times, never
waveforms, stems, dense score curves or per-frame frequency sequences.
"""
from __future__ import annotations

import math
import numpy as np


SPEC = dict(error_limit_cents=35., error_boundary='correct <=35c; wrong >35c',
            stable_duration_seconds=.01,
            stable_samples='max(1, round(.01 * actual sampleRate)); Python round semantics',
            no_error_or_time_trimming=True, no_fitted_truth_alignment=True,
            truth_sent_to_processor=False,
            invalid_and_unavailable_separate=True,
            hard_joint_masks='Zero newly wrong, lost correct, newly invalid and newly available inactive frames on whole transport, for every stream and case.',
            event_response='For tonal events, first correct, first >=10ms correct run, and final >=10ms correct run cannot be later than a finite OFF result. OFF finite to ON unavailable fails.')

STREAMS = {
    'raw': ('full_range_voiced', 'full_range_hz', 'full_range_ready'),
    'selection': ('selection_voiced', 'selection_hz', 'selection_ready'),
    'provisional': ('provisional_available', 'provisional_hz', None),
    'confirmed': ('confirmed_available', 'confirmed_hz', None),
    'selected': ('selected_available', 'selected_hz', None),
}
ERROR_LIMIT_CENTS = 35.
FIRST_EXAMPLES = 12


def _need(value, message):
    if not value:
        raise ValueError(message)


def _arrays(hz, available, truth, where):
    hz = np.asarray(hz, dtype=np.float64)
    available = np.asarray(available, dtype=bool)
    truth = np.asarray(truth, dtype=np.float64)
    where = np.asarray(where, dtype=bool)
    _need(hz.ndim == 1 and hz.shape == available.shape == truth.shape == where.shape,
          'Pitch classification requires matching one-dimensional arrays')
    _need(np.isfinite(truth).all() and np.all(truth >= 0.), 'Finite nonnegative authored F0 required')
    return hz, available, truth, where


def _masks(hz, available, truth):
    active = truth > 0.
    invalid = available & (~np.isfinite(hz) | (hz <= 0.))
    valid_active = active & available & ~invalid
    correct = np.zeros(len(truth), dtype=bool)
    wrong = np.zeros(len(truth), dtype=bool)
    with np.errstate(over='ignore', under='ignore', divide='ignore', invalid='ignore'):
        # Preserve the established consumer ratio/log expression. Infinite
        # cents from extreme positive ratios are wrong, never serialized.
        cents = np.abs(1200. * np.log2(hz[valid_active] / truth[valid_active]))
    correct[valid_active] = cents <= ERROR_LIMIT_CENTS
    wrong[valid_active] = cents > ERROR_LIMIT_CENTS
    return dict(active=active, inactive=~active, available=available, invalid=invalid,
                correct=correct, wrong=wrong, unavailable_active=active & ~available,
                available_inactive=~active & available)


def classify(hz, available, truth, where):
    """Count one stream over an explicit partition without favorable exclusions.

    ``available`` already includes raw/selection readiness where applicable.
    Invalid available frequency is neither correct nor ordinary unavailable.
    Counts of available active frames therefore include invalid active frames;
    their valid/invalid subcounts are supplied explicitly.
    """
    hz, available, truth, where = _arrays(hz, available, truth, where)
    return _count_masks(_masks(hz, available, truth), where)


def _count_masks(masks, where):
    count = lambda key: int(np.count_nonzero(where & masks[key]))
    invalid_active = where & masks['active'] & masks['invalid']
    invalid_inactive = where & masks['inactive'] & masks['invalid']
    available_active = where & masks['active'] & masks['available']
    return dict(total_frames=int(np.count_nonzero(where)),
                truth_active_frames=count('active'), truth_inactive_frames=count('inactive'),
                pitch_available_on_active_frames=int(np.count_nonzero(available_active)),
                valid_pitch_available_on_active_frames=int(np.count_nonzero(available_active & ~masks['invalid'])),
                pitch_unavailable_on_active_frames=count('unavailable_active'),
                invalid_available_frequency_frames=count('invalid'),
                invalid_available_frequency_on_active_frames=int(np.count_nonzero(invalid_active)),
                invalid_available_frequency_on_inactive_frames=int(np.count_nonzero(invalid_inactive)),
                correct_within35c_frames=count('correct'), wrong_over35c_frames=count('wrong'),
                pitch_available_on_inactive_frames=count('available_inactive'))


def _bool_column(trace, index, name):
    values = trace[:, index[name]]
    _need(np.isfinite(values).all() and np.all((values == 0.) | (values == 1.)),
          'Boolean observation column must be exactly zero/one: '+name)
    return values == 1.


def _context(trace, columns, truth, recipe):
    trace = np.asarray(trace)
    truth = np.asarray(truth, dtype=np.float64)
    _need(trace.ndim == 2 and len(trace) > 0 and trace.shape[1] == len(columns)
          and truth.shape == (len(trace),), 'Complete trace/truth/column geometry required')
    index = {name: ordinal for ordinal, name in enumerate(columns)}
    _need(len(index) == len(columns), 'Observation column names must be unique')
    required = {'full_range_ready'} | {
        name for names in STREAMS.values() for name in names if name is not None}
    _need(required <= index.keys(), 'Adaptive71 stream observation column missing')
    _need(np.isfinite(truth).all() and np.all(truth >= 0.), 'Finite nonnegative authored F0 required')
    rate = float(recipe['rate'])
    body = int(recipe['body_frames'])
    _need(math.isfinite(rate) and rate > 0. and body == recipe['body_frames']
          and 0 <= body <= len(trace), 'Actual positive rate and valid body frame count required')
    if 'frames' in recipe:
        _need(recipe['frames'] == len(trace), 'Recipe transport length differs from trace')
    ready = _bool_column(trace, index, 'full_range_ready')
    found = np.flatnonzero(ready)
    first_ready = int(found[0]) if len(found) else None
    frame = np.arange(len(trace))
    first = first_ready if first_ready is not None else len(trace)
    partitions = dict(whole_transport=np.ones(len(trace), dtype=bool),
                      before_first_full_range_ready=frame < first,
                      body=frame < body, tail_and_framing=frame >= body,
                      from_first_full_range_ready=frame >= first)
    streams = {}
    for name, (availability, frequency, readiness) in STREAMS.items():
        available = _bool_column(trace, index, availability)
        if readiness is not None:
            available &= _bool_column(trace, index, readiness)
        streams[name] = (np.asarray(trace[:, index[frequency]], dtype=np.float64), available)
    stable_samples = max(1, int(round(.01 * rate)))
    events = recipe['events']
    _need(isinstance(events, list), 'Declared event list required')
    previous = -1
    for event in events:
        start = int(event['frame'])
        after = float(event['after_hz'])
        _need(start == event['frame'] and previous < start < len(trace)
              and math.isfinite(after) and after >= 0., 'Events must be finite, chronological source-frame boundaries')
        previous = start
    return dict(trace=trace, truth=truth, index=index, rate=rate, body=body,
                first_ready=first_ready, stable_samples=stable_samples,
                partitions=partitions, streams=streams, events=events)


def _first_stable(mask, samples):
    starts = np.flatnonzero(mask & ~np.r_[False, mask[:-1]])
    stops = np.flatnonzero(mask & ~np.r_[mask[1:], False]) + 1
    long_enough = starts[(stops-starts) >= samples]
    return int(long_enough[0]) if len(long_enough) else None


def _withdrawals(available, where):
    released = np.r_[False, available[:-1] & ~available[1:]]
    frames = np.flatnonzero(released & where)
    return dict(count=int(len(frames)), first12_frame_indices=[int(x) for x in frames[:FIRST_EXAMPLES]])


def _event_summary(context):
    rows = []
    # Reuse each stream's classification across its declared event windows;
    # changing a partition never changes the error expression or any frame.
    correct = {name: _masks(hz, available, context['truth'])['correct']
               for name, (hz, available) in context['streams'].items()}
    for ordinal, event in enumerate(context['events']):
        start = int(event['frame'])
        stop = (int(context['events'][ordinal+1]['frame'])
                if ordinal+1 < len(context['events']) else len(context['truth']))
        row = dict(event)
        row.update(stop_frame=stop, streams={})
        for name, (hz, available) in context['streams'].items():
            good = (correct[name] if event['after_hz'] > 0. else ~available)[start:stop]
            found = np.flatnonzero(good)
            first = int(found[0]) if len(found) else None
            first_stable = _first_stable(good, context['stable_samples'])
            bad = np.flatnonzero(~good)
            final = int(bad[-1]+1) if len(bad) else 0
            if len(good)-final < context['stable_samples']:
                final = None
            value = dict(first_correct_offset_frames=first,
                         first_10ms_correct_offset_frames=first_stable,
                         final_10ms_correct_offset_frames=final,
                         first_correct_offset_ms=first*1000./context['rate'] if first is not None else None,
                         first_10ms_correct_offset_ms=first_stable*1000./context['rate'] if first_stable is not None else None,
                         final_10ms_correct_offset_ms=final*1000./context['rate'] if final is not None else None,
                         semantics='Known source F0 within35c' if event['after_hz'] > 0. else 'Unavailable pitch; this is not a silent-audio claim',
                         tail_time_to_unavailable_frames=first if event['after_hz'] == 0. else None,
                         tail_time_to_unavailable_ms=first*1000./context['rate'] if first is not None and event['after_hz'] == 0. else None)
            row['streams'][name] = value
        rows.append(row)
    return rows


def summarize(trace, columns, truth, recipe):
    """Return compact per-stream classifications and declared-event responses."""
    context = _context(trace, columns, truth, recipe)
    streams = {}
    withdrawals = {}
    for name, (hz, available) in context['streams'].items():
        masks = _masks(hz, available, context['truth'])
        streams[name] = {partition: _count_masks(masks, where)
                         for partition, where in context['partitions'].items()}
        withdrawals[name] = {partition: _withdrawals(available, where)
                             for partition, where in context['partitions'].items()}
    return dict(spec=dict(SPEC), rate=context['rate'], frames=len(context['trace']),
                body_frames=context['body'], stable_run_samples=context['stable_samples'],
                first_full_range_ready_frame=context['first_ready'],
                first_full_range_ready_ms=((context['first_ready']+1)*1000./context['rate']
                    if context['first_ready'] is not None else None),
                streams=streams, withdrawals=withdrawals, events=_event_summary(context),
                arrays_or_waveform_samples_retained=False, truth_sent_to_processor=False)


def joint_compare(before, after, columns, truth, recipe):
    """Compare paired OFF/ON masks without letting corrected errors cancel new ones.

    All hard masks cover the complete transport for every stream and every
    authored fixture, including intended weak-fundamental improvement cases.
    Separate partitions are descriptive overlapping projections, not a sum.
    """
    off = _context(before, columns, truth, recipe)
    on = _context(after, columns, truth, recipe)
    _need(off['trace'].shape == on['trace'].shape, 'OFF/ON complete trace geometry differs')
    hard = ('newly_wrong_any_frames', 'lost_correct_frames',
            'newly_invalid_frames', 'new_availability_on_inactive_frames')
    results, failures = {}, []
    for name in STREAMS:
        previous_hz, previous_available = off['streams'][name]
        current_hz, current_available = on['streams'][name]
        a = _masks(previous_hz, previous_available, off['truth'])
        b = _masks(current_hz, current_available, on['truth'])
        masks = dict(newly_wrong_any_frames=b['wrong'] & ~a['wrong'],
                     lost_correct_frames=a['correct'] & ~b['correct'],
                     newly_correct_frames=b['correct'] & ~a['correct'],
                     correct_to_wrong_frames=a['correct'] & b['wrong'],
                     unavailable_to_wrong_frames=~a['available'] & b['wrong'],
                     newly_invalid_frames=b['invalid'] & ~a['invalid'],
                     new_availability_on_inactive_frames=b['available_inactive'] & ~a['available_inactive'],
                     newly_unavailable_on_active_frames=b['unavailable_active'] & ~a['unavailable_active'])
        results[name] = {}
        for partition, where in off['partitions'].items():
            row = {label: int(np.count_nonzero(where & mask)) for label, mask in masks.items()}
            bad = where & np.logical_or.reduce([masks[label] for label in hard])
            row.update(first12_failing_frame_indices=[int(x) for x in np.flatnonzero(bad)[:FIRST_EXAMPLES]],
                       OFF_withdrawals=_withdrawals(previous_available, where),
                       ON_withdrawals=_withdrawals(current_available, where))
            results[name][partition] = row
        whole = results[name]['whole_transport']
        for label in hard:
            if whole[label]:
                failures.append(dict(stream=name, gate=label, frames=whole[label],
                                     first12_failing_frame_indices=whole['first12_failing_frame_indices']))
    off_events, on_events = _event_summary(off), _event_summary(on)
    response_rows, response_failures = [], []
    fields = ('first_correct_offset_frames', 'first_10ms_correct_offset_frames',
              'final_10ms_correct_offset_frames')
    for previous, current in zip(off_events, on_events):
        # Tail time-to-unavailable remains fully reported in summarize(); joint
        # inactive masks above gate new false availability at individual frames.
        if previous['after_hz'] == 0.:
            continue
        for name in STREAMS:
            for field in fields:
                old = previous['streams'][name][field]
                new = current['streams'][name][field]
                passed = old is None or (new is not None and new <= old)
                row = dict(event_frame=int(previous['frame']), kind=previous['kind'],
                           stream=name, metric=field, OFF_offset_frames=old,
                           ON_offset_frames=new, OFF_available=old is not None,
                           passed=passed,
                           interpretation='No baseline recovery; candidate outcome retained, not an improvement claim'
                               if old is None else 'Finite baseline recovery may not become missing or later')
                response_rows.append(row)
                if not passed:
                    response_failures.append(row)
    return dict(passed=not failures and not response_failures, spec=dict(SPEC),
                streams=results, mask_gate_passed=not failures, mask_failures=failures,
                response_gate=dict(passed=not response_failures, comparisons=response_rows,
                                   failures=response_failures,
                                   missing_baseline_recovery_is_not_counted_as_candidate_success=True),
                OFF_events=off_events, ON_events=on_events,
                arrays_or_waveform_samples_retained=False, truth_sent_to_processor=False)
