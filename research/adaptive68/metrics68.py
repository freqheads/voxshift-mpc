"""VoxShift-specific known-F0 classification, without fitting or acceptance.

Every input/startup/tail frame is counted. Empty and unavailable pitch output
is kept separate from wrong estimates; an unmodelled frame still has audio.
"""
import hashlib
import json
import numpy as np
from fixtures68 import BODY, RATE

STREAMS = {
    'raw_YIN': ('full_range_voiced', 'full_range_hz'),
    'near_global_selection': ('selection_voiced', 'selection_hz'),
    'provisional': ('provisional_available', 'provisional_hz'),
    'confirmed': ('confirmed_available', 'confirmed_hz'),
    'selected': ('selected_available', 'selected_hz'),
    'smoothed_carrier': ('pitch_voiced', 'source_hz'),
    'model_carrier': ('model_valid', 'source_hz'),
}


def error_cents(hz, truth):
    return 1200. * np.log2(hz / truth)


def distribution(values):
    values = np.asarray(values, dtype=np.float64)
    return dict(count=len(values), median=float(np.quantile(values, .5, method='linear')) if len(values) else None,
        p95=float(np.quantile(values, .95, method='linear')) if len(values) else None,
        p99=float(np.quantile(values, .99, method='linear')) if len(values) else None,
        maximum=float(np.max(values)) if len(values) else None)


def first_stable(mask, samples=441):
    starts = np.flatnonzero(mask & ~np.r_[False, mask[:-1]])
    stops = np.flatnonzero(mask & ~np.r_[mask[1:], False]) + 1
    qualified = starts[(stops - starts) >= samples]
    return int(qualified[0]) if len(qualified) else None


def classify(hz, available, truth, where):
    active = where & (truth > 0.)
    inactive = where & (truth == 0.)
    invalid = available & (~np.isfinite(hz) | (hz <= 0.))
    valid = active & available & ~invalid
    errors = error_cents(hz[valid], truth[valid])
    absolute = np.abs(errors)
    return dict(total_frames=int(np.count_nonzero(where)), truth_active_frames=int(np.count_nonzero(active)),
        truth_inactive_frames=int(np.count_nonzero(inactive)),
        pitch_available_on_active_frames=int(np.count_nonzero(active & available)),
        pitch_unavailable_on_active_frames=int(np.count_nonzero(active & ~available)),
        pitch_available_on_inactive_frames=int(np.count_nonzero(inactive & available)),
        invalid_available_frequency_frames=int(np.count_nonzero(where & invalid)),
        correct_within20c_frames=int(np.count_nonzero(absolute <= 20.)),
        wrong_over20c_frames=int(np.count_nonzero(absolute > 20.)),
        correct_within35c_frames=int(np.count_nonzero(absolute <= 35.)),
        wrong_over35c_frames=int(np.count_nonzero(absolute > 35.)),
        legacy_single_octave1050_1350c_frames=int(np.count_nonzero((absolute >= 1050.) & (absolute <= 1350.))),
        octave_up1200_plusminus35c_frames=int(np.count_nonzero(np.abs(errors - 1200.) <= 35.)),
        octave_down1200_plusminus35c_frames=int(np.count_nonzero(np.abs(errors + 1200.) <= 35.)),
        two_octaves_up2400_plusminus35c_frames=int(np.count_nonzero(np.abs(errors - 2400.) <= 35.)),
        two_octaves_down2400_plusminus35c_frames=int(np.count_nonzero(np.abs(errors + 2400.) <= 35.)),
        absolute_error_cents=distribution(absolute))


def summarize(trace, columns, truth, recipe):
    index = {name:i for i,name in enumerate(columns)}
    c = lambda name: np.asarray(trace[:,index[name]])
    frames = len(trace)
    rate = float(recipe.get('rate', RATE))
    body = int(recipe.get('body_frames', BODY))
    stable_samples = int(round(.01*rate))
    n = np.arange(frames)
    ready = np.flatnonzero(c('full_range_ready') == 1.)
    first_ready = int(ready[0]) if len(ready) else None
    partitions = {'whole_transport':np.ones(frames, dtype=bool), 'body':n < body,
        'tail_and_framing':n >= body,
        'before_first_full_range_ready':n < (first_ready if first_ready is not None else frames),
        'from_first_full_range_ready':n >= (first_ready if first_ready is not None else frames)}
    def available_for(label, availability):
        available = c(availability) == 1.
        if label in ('raw_YIN','near_global_selection'):
            available &= c('full_range_ready') == 1.
        if label in ('smoothed_carrier','model_carrier'):
            # A default/pre-acquisition carrier is not a pitch output. Count
            # this state only while the actual current model is rendered.
            available &= ((c('model_valid') == 1.) & (c('pitch_voiced') == 1.)
                & (c('render_eligible') == 1.) & (c('render_active') == 1.) & (c('voiced_weight') > 0.))
        return available
    streams = {}
    for label,(availability,frequency) in STREAMS.items():
        available = available_for(label,availability)
        hz = c(frequency)
        streams[label] = {name:classify(hz, available, truth, mask) for name,mask in partitions.items()}
    selected = c('selected_available') == 1.
    selected_hz = c('selected_hz')
    wrong_selected = selected & (truth > 0.) & np.isfinite(selected_hz) & (selected_hz > 0.)
    wrong_selected[wrong_selected] &= np.abs(error_cents(selected_hz[wrong_selected], truth[wrong_selected])) > 35.
    withdrawal = (c('confirmed_available') != 1.) & np.r_[False, c('confirmed_available')[:-1] == 1.]
    events = []
    declared = recipe['events']
    for i,event in enumerate(declared):
        start = event['frame']
        stop = declared[i+1]['frame'] if i+1 < len(declared) else frames
        row = dict(**event, stop_frame=stop, streams={})
        for label,(availability,frequency) in STREAMS.items():
            available = available_for(label,availability)[start:stop]
            hz = c(frequency)[start:stop]
            target = truth[start:stop]
            good = available & (target > 0.) & np.isfinite(hz) & (hz > 0.)
            good[good] &= np.abs(error_cents(hz[good], target[good])) <= 35.
            if event['after_hz'] == 0.:
                good = ~available
            found = np.flatnonzero(good)
            stable = first_stable(good, samples=stable_samples)
            bad = np.flatnonzero(~good)
            last_bad = int(bad[-1]) if len(bad) else None
            final_start = (last_bad+1) if last_bad is not None else 0
            if len(good)-final_start < stable_samples:
                final_start = None
            row['streams'][label] = dict(first_correct_or_unavailable_offset_frames=int(found[0]) if len(found) else None,
                first_correct_or_unavailable_offset_ms=float(found[0] * 1000. / rate) if len(found) else None,
                first_10ms_stable_offset_frames=stable,
                first_10ms_stable_offset_ms=stable * 1000. / rate if stable is not None else None,
                last_wrong_or_unavailable_before_next_event_offset_frames=last_bad,
                final_correct_run_at_least10ms_offset_frames=final_start,
                final_correct_run_at_least10ms_offset_ms=final_start*1000./rate if final_start is not None else None,
                interpretation='Unavailable pitch' if event['after_hz'] == 0. else 'Current-frame truth within35c; no fitted timing')
        events.append(row)
    groups = {}
    for label,source in [('provisional',1),('full_range_YIN',2)]:
        groups[label] = classify(selected_hz, selected & (c('pitch_source') == source), truth, n < body)
    wrong_publication = wrong_selected & (c('full_range_updated') == 1.)
    withdrawals_on_publication = withdrawal & (c('full_range_updated') == 1.)
    flip_counts = {label:0 for label in ('tracks_truth_change','moves_away_from_truth','corrects_prior_error','other_ratio_transition')}
    flip_examples = []
    previous = None
    ratios = np.asarray([.25,1./3.,.5,2./3.,.75,4./3.,1.5,2.,3.,4.])
    for frame in np.flatnonzero(c('local_updated') == 1.):
        if not selected[frame] or truth[frame] <= 0. or selected_hz[frame] <= 0.:
            previous = None
            continue
        if previous is not None:
            jump = float(error_cents(selected_hz[frame], selected_hz[previous]))
            distances = np.abs(jump - 1200.*np.log2(ratios))
            nearest = int(np.argmin(distances))
            if distances[nearest] <= 35.:
                before = float(error_cents(selected_hz[previous], truth[previous]))
                after = float(error_cents(selected_hz[frame], truth[frame]))
                truth_jump = float(error_cents(truth[frame], truth[previous]))
                label = 'tracks_truth_change' if abs(jump-truth_jump) <= 35. else (
                    'moves_away_from_truth' if abs(before) <= 35. and abs(after) > 35. else
                    'corrects_prior_error' if abs(before) > 35. and abs(after) <= 35. else 'other_ratio_transition')
                flip_counts[label] += 1
                if len(flip_examples) < 24:
                    flip_examples.append(dict(previous_frame=int(previous),frame=int(frame),
                        selected_jump_cents=jump,truth_jump_cents=truth_jump,
                        nearest_declared_ratio=float(ratios[nearest]),
                        before_error_cents=before,after_error_cents=after,classification=label))
        previous = frame
    model = available_for('model_carrier','model_valid')
    raw_peak = {name:float(np.max(c(name))) for name in ('model_failures','filter_failures','future_read_attempts','stale_read_attempts')}
    return dict(streams=streams, selected_by_engine_source=groups, events=events,
        first_raw_YIN_ready_frame=first_ready,
        first_raw_YIN_ready_ms=(first_ready+1)*1000./rate if first_ready is not None else None,
        model_unavailable_on_active_frames=int(np.count_nonzero((truth > 0.) & ~model)),
        model_unavailable_on_confirmed_below_render_floor=int(np.count_nonzero((truth > 0.)
            & (c('confirmed_available') == 1.) & (c('confirmed_hz') < 110.) & ~model)),
        model_unavailable_on_confirmed_above_render_ceiling=int(np.count_nonzero((truth > 0.)
            & (c('confirmed_available') == 1.) & (c('confirmed_hz') > 1000.) & ~model)),
        both_audio_outputs_exact_zero_on_active_frames=int(np.count_nonzero((truth > 0.)
            & (c('output_l') == 0.) & (c('output_r') == 0.))),
        confirmation_withdrawals=int(np.count_nonzero(withdrawal)),
        confirmation_withdrawals_at_raw_publication=int(np.count_nonzero(withdrawals_on_publication)),
        selected_wrong35_publications=int(np.count_nonzero(wrong_publication)),
        selected_ratio_transitions=dict(counts=flip_counts, first24_chronological=flip_examples,
            examples_not_retained=sum(flip_counts.values())-len(flip_examples),
            declared_ratios=[float(r) for r in ratios], classification_bound_cents=35.),
        diagnostic_wrong_frames=[int(x) for x in np.flatnonzero(wrong_publication)[:12]],
        diagnostic_withdrawal_frames=[int(x) for x in np.flatnonzero(withdrawal)[:12]],
        raw_publication_count=int(np.count_nonzero(c('full_range_updated') == 1.)),
        safety=raw_peak,
        raw_levels={name:dict(peak=float(np.max(np.abs(c(name)))),rms=float(np.sqrt(np.mean(c(name)**2))))
            for name in ('dry_l','dry_r','periodic_l','periodic_r','wet_l','wet_r','output_l','output_r')},
        no_quality_acceptance=True)


def trough_summary(path, metadata, trace, columns, truth, quality, schema, publication_observer=None):
    """Validate the producer's complete const-observer contract, not a ranker.

    Raw JSONL and dense curves remain disposable. Hash all curve rows using a
    declared canonical Float64 NaN for JSON null; preserve the raw JSONL hash
    separately in the caller. Retain every trough only at prospective witnesses.
    Optional consumer publication_observer(row, curve) receives each validated
    record and a read-only canonical curve; it must not mutate row. The default
    returns the established result unchanged and never changes engine state.
    """
    index = {name:i for i,name in enumerate(columns)}
    publications = np.flatnonzero(trace[:,index['full_range_updated']] == 1.)
    wrong = set(quality['diagnostic_wrong_frames'])
    withdrawals = set(quality['diagnostic_withdrawal_frames'])
    witnesses = {'first12_wrong35_publications':[], 'first12_confirmation_withdrawals':[]}
    curve_hash = hashlib.sha256()
    totals = dict(publication_records=0, all_trough_records=0, eligible_trough_records=0,
        normalized_curve_queries=0, nonfinite_curve_values=0)
    context_names = ['frame','source_hz','full_range_hz','full_range_confidence','full_range_rms',
        'selection_hz','selection_confidence','stable_yin_estimates','confirmed_available','confirmed_hz',
        'selected_available','selected_hz','render_eligible','voiced_weight','model_valid',
        'yin_integer_global_minimum','yin_selected_integer_lag','yin_near_minimum_troughs']
    def need(value, message):
        if not value:
            raise ValueError(message)
    def context(frame):
        if frame < 0:
            return None
        return {name:(float(value) if np.isfinite(value) else None)
            for name in context_names for value in [trace[frame,index[name]]]}
    previous_frame = None
    discontinuities = 0
    with path.open() as stream:
        for ordinal,line in enumerate(stream):
            row = json.loads(line)
            frame = int(row['frame'])
            need(ordinal < len(publications) and frame == int(publications[ordinal]),
                'Trough68 must cover every actual raw publication once, in order')
            need(row['schema'] == schema['record_schema']
                and all(name in row for name in schema['top_level_fields']), 'Trough68 record schema changed')
            first,last = row['minimum_lag'],row['maximum_lag']
            values = np.asarray([float('nan') if x is None else x for x in row['curve']], dtype='<f8')
            need(first == metadata['minimum_lag'] and last == metadata['maximum_lag']
                and row['curve_first_lag'] == 0 and row['curve_last_lag'] == last+1
                and row['curve_complete'] is True and len(values) == last+2,
                'Complete bounded curve geometry changed; no truncation permitted')
            need(int(np.count_nonzero(~np.isfinite(values))) == row['nonfinite_curve_values']
                and int(np.count_nonzero(~np.isfinite(values[first:last+1]))) == row['nonfinite_search_values'],
                'Full curve nonfinite accounting changed')
            need(row['engine_clock_after_tick'] == trace[frame,index['h56_clock']]
                and row['engine_reset_epoch'] == trace[frame,index['h56_reset_epoch']]
                and row['post_tick_source_hz'] == trace[frame,index['source_hz']]
                and row['selection']['selected_hz'] == trace[frame,index['selected_hz']]
                and row['selection']['confirmed_available'] == bool(trace[frame,index['confirmed_available']])
                and row['selection']['stable_estimates'] == trace[frame,index['stable_yin_estimates']],
                'Sidecar/169 observer source, confirmation or clock disagreement')
            troughs = row['troughs']
            need(row['trough_count'] == len(troughs)
                and len(troughs) <= last-first+1
                and row['eligible_trough_count'] == sum(t['original_eligible'] for t in troughs)
                and all(set(t) == set(schema['trough_fields']) for t in troughs),
                'Complete trough/accounting fields changed')
            expected_lags = [lag for lag in range(first,last+1)
                if (lag == first or values[lag] <= values[lag-1])
                and (lag == last or values[lag] < values[lag+1])]
            need([t['lag'] for t in troughs] == expected_lags,
                'All boundary-aware local troughs must be retained without cap')
            finite_search = bool(np.isfinite(values[first:last+1]).all())
            minimum = float(np.min(values[first:last+1])) if finite_search else float('nan')
            policy = row['policy']
            raw_rms = row['raw']['rms'] if row['raw']['rms'] is not None else float('nan')
            outer = bool(row['raw']['ready'] and not raw_rms <= policy['silence_rms']
                and finite_search and not 1.-minimum < policy['integer_confidence_minimum'])
            for trough in troughs:
                lag = trough['lag']
                for name,value in zip(('a','b','c'), values[lag-1:lag+2]):
                    need(trough[name] is None if not np.isfinite(value) else trough[name] == value,
                        'Trough neighbor value differs from complete curve')
                b = values[lag]
                confidence = bool(np.isfinite(b) and not 1.-b < policy['integer_confidence_minimum'])
                # Preserve the source's addition/comparison boundary; do not
                # substitute the algebraic (b-minimum)<=gap expression.
                near = bool(finite_search and not b > minimum+policy['near_global_absolute_gap'])
                need(trough['integer_confidence_pass'] == confidence
                    and trough['near_global_gap_pass'] == near
                    and trough['original_outer_pass'] == outer
                    and trough['original_eligible'] == bool(outer and confidence and near),
                    'Literal confidence/global-gap predicate differs from source policy')
            need(row['selected_lag_reconstruction_matches'] and row['eligible_count_reconstruction_matches'],
                'Original integer predicate reconstruction differs; interpretation blocked')
            if row['epoch_changed_since_last_publication'] or row['analysis_clock_discontinuity_since_previous_publication']:
                need(row['previous_publication'] is None and row['last_confirmed_publication'] is None,
                    'Discontinuous analysis history must not retain observer witnesses')
                previous_frame = None
            if previous_frame is not None:
                need(row['previous_publication']['frame'] == previous_frame,
                    'Previous-publication chain changed')
            previous_frame = frame
            discontinuities += row['analysis_clock_discontinuities_since_previous_publication']
            need(discontinuities == row['analysis_clock_discontinuities_total'],
                'Analysis-clock discontinuity accounting changed')
            curve_hash.update(values.tobytes())
            totals['publication_records'] += 1
            totals['all_trough_records'] += len(troughs)
            totals['eligible_trough_records'] += row['eligible_trough_count']
            totals['normalized_curve_queries'] += len(values)
            totals['nonfinite_curve_values'] += row['nonfinite_curve_values']
            if publication_observer is not None:
                values.flags.writeable = False
                publication_observer(row,values)
            if frame in wrong or frame in withdrawals:
                retained = {k:v for k,v in row.items() if k != 'curve'}
                retained.update(truth_hz=float(truth[frame]), preceding_169=context(frame-1),
                    current_169=context(frame),
                    complete_curve_canonical_Float64_sha256=hashlib.sha256(values.tobytes()).hexdigest(),
                    dense_curve_retained=False)
                if frame in wrong:
                    witnesses['first12_wrong35_publications'].append(retained)
                if frame in withdrawals:
                    witnesses['first12_confirmation_withdrawals'].append(retained)
    need(totals['publication_records'] == len(publications)
        and all(totals[k] == metadata[k] for k in totals), 'Full sidecar aggregate counts differ')
    need(discontinuities+metadata['pending_analysis_clock_discontinuities'] == metadata['analysis_clock_discontinuities'],
        'Pending analysis-clock discontinuity accounting changed')
    return dict(**totals, complete_curve_canonical_Float64_sha256=curve_hash.hexdigest(),
        curve_hash_policy='Concatenate all actual-publication curves little-endian Float64; JSON null maps to NumPy canonical quiet NaN. Raw JSONL SHA is retained separately.',
        bounded_witnesses=witnesses,
        requested_wrong_frames=quality['diagnostic_wrong_frames'],
        requested_withdrawal_frames=quality['diagnostic_withdrawal_frames'],
        withdrawal_frames_without_raw_publication=[n for n in quality['diagnostic_withdrawal_frames'] if n not in set(publications)],
        analysis_clock_discontinuities=metadata['analysis_clock_discontinuities'],
        full_curve_and_all_troughs_accounted=True, truth_input=False)
