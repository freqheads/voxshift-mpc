"""Audit the declared VoxShift guard publications, not physical pitch truth.

The JSONL records are producer observations. This audit checks their clocks,
decision arithmetic, support and final-counter correspondence against complete
tracker traces. It does not recompute sinc reads or prove an interpolation bound.
"""
from collections import Counter
import json
import math

import numpy as np

COUNTERS = ('proposed_publications','proposed71_publications','proposed74_publications',
    'accepted_publications','vetoed_publications','refused_publications',
    'refused_family_publications','refused_support_publications',
    'refused_scorer_publications','refused_reference_energy_publications',
    'read_requests','successful_reads')
SCORES = ('reference_energy','short_squared_error','long_squared_error',
          'normalized_short','normalized_long')
SELECTION = ('yin_selected_lag','selection_period_samples','selection_hz','selection_confidence')
DISPOSITIONS = ['notProposed','accepted','vetoedResidual','refusedFamily','refusedSupport','refusedScorer','refusedReferenceEnergy']
STATUSES = ['usable','invalidArguments','readFailure','nonfiniteSample','numericalFailure','zeroReferenceEnergy']


def audit_records(records, on, off, columns, meta, recipe):
    ix = {name:i for i,name in enumerate(columns)}
    tests = {}
    def check(ok, label):
        tests[label] = bool(ok) and tests.get(label,True)
    check(on.shape == off.shape and on.shape[0] == recipe['frames'], 'complete_matching_traces')
    if not tests['complete_matching_traces']:
        return dict(passed=False,checks=tests,changed_publications=0)
    publication = on[:,ix['full_range_updated']] == 1.
    expected = np.flatnonzero(publication & (off[:,ix['yin_selected_lag']] != off[:,ix['original_earliest_eligible_lag']]))
    changed = np.flatnonzero(publication & (on[:,ix['yin_selected_lag']] != off[:,ix['yin_selected_lag']]))
    nonproposal = publication & (off[:,ix['yin_selected_lag']] == off[:,ix['original_earliest_eligible_lag']])
    check(np.array_equal(on[np.ix_(nonproposal,[ix[name] for name in SELECTION])],
                         off[np.ix_(nonproposal,[ix[name] for name in SELECTION])]), 'nonproposal_publications_unchanged')
    check([r['frame'] for r in records] == expected.tolist(), 'every_actual_proposal_once_in_source_order')
    counts = meta['guard_diagnostics']
    check(set(counts) == set(COUNTERS) and all(type(v) is int and v >= 0 for v in counts.values()), 'finite_integer_counter_schema')
    check(meta['guard_initial_reset_zero'] is True and meta['guard_final_reset_zero'] is True, 'all_guard_state_reset')
    check(meta['guard_observation_records'] == len(records) == counts['proposed_publications'], 'record_count')
    check(counts['proposed_publications'] == counts['proposed71_publications']+counts['proposed74_publications']
          == counts['accepted_publications']+counts['vetoed_publications']+counts['refused_publications'], 'proposal_partition')
    check(counts['refused_publications'] == sum(counts[name] for name in COUNTERS[6:10]), 'refusal_partition')
    check(counts['refused_support_publications'] == 0, 'no_additional_support_wait_after_existing_readiness')
    check(counts['proposed71_publications'] == meta['diagnostics']['reranked_publications']
          and counts['proposed74_publications'] == meta['extension_diagnostics']['accepted_publications'], 'original_stages_are_proposals')
    ages = np.asarray(meta['guard_reference_ages'],dtype=np.float64)
    capacity = meta['guard_history_capacity']
    check(ages.shape == (32,) and np.isfinite(ages).all() and np.all(ages == np.floor(ages))
          and np.all(np.diff(ages)>0), 'thirty_two_distinct_integer_reference_ages')
    window = int(on[0,ix['full_range_window_samples']])
    required = int(on[0,ix['full_range_required_history_samples']])
    expected_ages = np.asarray([8+i*(window-17)//31 for i in range(32)],dtype=np.float64)
    check(window >= 48 and required >= window and type(capacity) is int and capacity == required+2
          and np.array_equal(ages,expected_ages)
          and np.all(on[:,ix['full_range_window_samples']] == window)
          and np.all(on[:,ix['full_range_required_history_samples']] == required), 'prepared_geometry_even_without_proposals')
    check(meta['guard_dispositions'] == DISPOSITIONS and meta['guard_residual_statuses'] == STATUSES, 'declared_enum_schemas')
    check(meta['guard_sinc_taps'] == 16 and meta['guard_sinc_phases'] == 256
          and meta['guard_sinc_cutoff'] == 1. and meta['guard_reference_pair_count'] == 32
          and meta['guard_filtered_analysis_only'] is True and meta['guard_fixed_output_queue_samples'] == 0
          and meta['guard_prior_counters_are_proposal_stage'] is True, 'declared_reader_and_feed')
    by_disposition = Counter()
    multiples = Counter()
    veto_frames = []
    requests = successes = old71 = 0
    witnessed = []
    old_deltas = np.diff(off[:,ix['harmonic_reranked_publications']],prepend=0.)
    for record in records:
        frame = record['frame']
        if type(frame) is not int or not 0 <= frame < len(on):
            check(False,'valid_frame')
            continue
        state = record['disposition']
        check(type(record['residual_status']) is int and record['residual_status'] in range(6), 'declared_residual_status')
        check(type(state) is int and 1 <= state <= 6, 'valid_disposition')
        if state not in range(1,7):
            continue
        by_disposition[state] += 1
        check(record['samples_seen'] == frame+1 == on[frame,ix['samples_seen']]
              and record['estimate_sample'] == on[frame,ix['full_range_estimate_sample']]
              and publication[frame], 'actual_publication_clock')
        check(record['earliest_lag'] == off[frame,ix['original_earliest_eligible_lag']]
              and record['proposed_lag'] == off[frame,ix['yin_selected_lag']], 'observed_lag_correspondence')
        check(record['proposed_long_period'] == off[frame,ix['selection_period_samples']]
              and record['proposed_hz'] == off[frame,ix['selection_hz']]
              and record['proposed_confidence'] == off[frame,ix['selection_confidence']], 'observed_proposal_values')
        check(type(record['proposed_by71']) is bool and record['proposed_by71'] == bool(old_deltas[frame]>0), 'actual71_proposal_route')
        old71 += int(record['proposed_by71'])
        if state == 1:
            check(all(on[frame,ix[name]] == off[frame,ix[name]] for name in SELECTION), 'accepted_proposal_exact')
        else:
            veto_frames.append(frame)
            check(on[frame,ix['yin_selected_lag']] == record['earliest_lag']
                  and on[frame,ix['selection_period_samples']] == record['earliest_period']
                  and on[frame,ix['selection_hz']] == record['earliest_hz']
                  and on[frame,ix['selection_confidence']] == record['earliest_confidence'], 'rejected_proposal_restores_original_values')
        multiple = record['period_multiple']
        if multiple:
            check(type(multiple) is int and 2 <= multiple <= 8, 'bounded_integer_family')
            if 2 <= multiple <= 8:
                multiples[multiple] += 1
            check(multiple == math.floor(record['proposed_long_period']/record['earliest_period']+.5)
                  and record['derived_short_period'] == record['proposed_long_period']/multiple, 'coupled_period_arithmetic')
        check(type(record['read_requests']) is int and type(record['successful_reads']) is int
              and 0 <= record['successful_reads'] <= record['read_requests'] <= 96, 'bounded_observed_reads')
        requests += record['read_requests']
        successes += record['successful_reads']
        if state in (1,2,6):
            check(multiple in range(2,9) and record['residual_status'] == 0
                  and record['reference_pairs'] == record['completed_pairs'] == 32
                  and record['read_requests'] == record['successful_reads'] == record['residual_read_calls'] == 96,
                  'usable_comparison_all_pairs_and_reads')
            finite = all(type(record[name]) in (int,float) and math.isfinite(record[name]) for name in SCORES)
            check(finite,'usable_scores_are_finite')
            if finite:
                energy,short_error,long_error,short_score,long_score = [record[name] for name in SCORES]
                check(energy > 0. and short_error >= 0. and long_error >= 0.
                      and short_score == short_error/(2.*energy) and long_score == long_error/(2.*energy), 'common_unfitted_reference_denominator')
                energetic = energy > 32.*1.e-10
                accepts = energetic and short_score > 1.e-6 and short_score > 4.*long_score
                check((state==6 and not energetic) or (state==1 and accepts)
                      or (state==2 and energetic and not accepts), 'fixed_energy_floor_and_factor_decision')
            window = int(on[frame,ix['full_range_window_samples']])
            expected_ages = np.asarray([8+i*(window-9-8)//31 for i in range(32)],dtype=np.float64)
            written = min(frame+1,capacity-2)
            check(np.array_equal(ages,expected_ages) and record['first_reference_age'] == ages[0]
                  and record['last_reference_age'] == ages[-1], 'actual_fixed_reference_grid')
            check(capacity == int(on[frame,ix['full_range_required_history_samples']])+2
                  and record['written_history_samples'] == written
                  and record['maximum_readable_age'] == written-8, 'written_history_clock_and_existing_capacity')
            youngest = math.floor(ages[0])-7
            oldest = math.floor(ages[-1]+record['proposed_long_period'])+8
            check(record['minimum_tap_age'] == youngest >= 1
                  and record['maximum_tap_age'] == oldest <= written
                  and ages[-1]+record['proposed_long_period'] <= record['maximum_readable_age'], 'every_tap_within_actual_written_support')
        elif state in (3,4,5):
            check(all(record[name] is None for name in SCORES) and record['residual_status'] != 0,
                  'refused_scores_unavailable_not_zero')
            if state in (3,4):
                check(record['read_requests'] == record['successful_reads'] == record['residual_read_calls'] == 0,
                      'preflight_refusal_reads_nothing')
            else:
                check(record['residual_read_calls'] == record['read_requests'], 'scorer_failure_read_count')
        if len(witnessed)<12:
            witnessed.append({key:record[key] for key in ('frame','disposition','period_multiple','normalized_short','normalized_long')})
    check(changed.tolist() == veto_frames, 'every_actual_veto_matches_changed_publication')
    check(int(np.count_nonzero(publication & (on[:,ix['yin_selected_lag']] != on[:,ix['original_earliest_eligible_lag']])))
          == counts['accepted_publications'], 'actual_final_reranks_equal_verified_acceptances')
    check(counts['accepted_publications'] == by_disposition[1]
          and counts['vetoed_publications'] == by_disposition[2]
          and counts['refused_family_publications'] == by_disposition[3]
          and counts['refused_support_publications'] == by_disposition[4]
          and counts['refused_scorer_publications'] == by_disposition[5]
          and counts['refused_reference_energy_publications'] == by_disposition[6]
          and counts['read_requests'] == requests and counts['successful_reads'] == successes
          and counts['proposed71_publications'] == old71, 'all_producer_counters_match_observed_routes')
    check(meta['guard_period_multiple_proposals'] == [multiples[m] for m in range(2,9)], 'all_integer_family_counts_match')
    check(sum(meta['guard_period_multiple_proposals']) == counts['proposed_publications']-counts['refused_family_publications'], 'integer_family_partition')
    return dict(passed=all(tests.values()),checks=tests,changed_publications=len(changed),
        dispositions={str(k):by_disposition[k] for k in range(1,7)},first12_witnesses=witnessed,
        independent_sinc_arithmetic_recomputed=False,observation_limit='Producer scores/support records and restoration snapshot checked against public clocks/decisions; earliest lag has an independent existing trace bridge. No independent earliest-period or sinc-sample recomputation, physical interpolation-error bound or uninstrumented-consumer claim')


def audit(path,on,off,columns,meta,recipe):
    def invalid_constant(value):
        raise ValueError('Nonfinite JSON constant: '+value)
    with path.open() as source:
        records = [json.loads(line,parse_constant=invalid_constant) for line in source]
    return audit_records(records,on,off,columns,meta,recipe)
