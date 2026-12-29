"""Authored guard-observation contracts; no compiler, tracker or audio."""
from pathlib import Path
import copy
import importlib.util
import json
import sys
import unittest

import numpy as np

SPEC = importlib.util.spec_from_file_location('authored75_audit',Path(__file__).with_name('audit75.py'))
POLICY = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = POLICY
SPEC.loader.exec_module(POLICY)


def example(state=1):
    columns = ['full_range_updated','yin_selected_lag','original_earliest_eligible_lag',
        'selection_period_samples','selection_hz','selection_confidence','samples_seen',
        'full_range_estimate_sample','harmonic_reranked_publications',
        'full_range_window_samples','full_range_required_history_samples']
    ix = {name:i for i,name in enumerate(columns)}
    off = np.zeros((2000,len(columns)),dtype=np.float64)
    frame = 1500
    off[:,ix['samples_seen']] = np.arange(1,2001)
    off[:,ix['full_range_window_samples']] = 704
    off[:,ix['full_range_required_history_samples']] = 1502
    for key,value in dict(full_range_updated=1,yin_selected_lag=436,
            original_earliest_eligible_lag=109,selection_period_samples=436.4,
            selection_hz=48000./436.4,selection_confidence=.99,full_range_estimate_sample=1501).items():
        off[frame,ix[key]] = value
    off[frame:,ix['harmonic_reranked_publications']] = 1
    on = off.copy()
    if state != 1:
        for key,value in dict(yin_selected_lag=109,selection_period_samples=109.1,
                selection_hz=48000./109.1,selection_confidence=.98).items():
            on[frame,ix[key]] = value
    ages = [8+i*687//31 for i in range(32)]
    short = .0128 if state!=2 else 1.e-8
    energy = 32. if state!=6 else 32.*1.e-10
    record = dict(frame=frame,samples_seen=1501,estimate_sample=1501,disposition=state,
        proposed_by71=True,earliest_lag=109,proposed_lag=436,period_multiple=4,
        earliest_period=109.1,proposed_long_period=436.4,derived_short_period=436.4/4.,
        earliest_hz=48000./109.1,proposed_hz=48000./436.4,
        earliest_confidence=.98,proposed_confidence=.99,
        reference_pairs=32,written_history_samples=1501,first_reference_age=8,
        last_reference_age=695,maximum_readable_age=1493,read_requests=96,successful_reads=96,
        minimum_tap_age=1,maximum_tap_age=1139,residual_status=0,
        completed_pairs=32,residual_read_calls=96,reference_energy=energy,
        short_squared_error=short,long_squared_error=.00064,
        normalized_short=short/(2.*energy),normalized_long=.00064/(2.*energy))
    counts = dict.fromkeys(POLICY.COUNTERS,0)
    counts.update(proposed_publications=1,proposed71_publications=1,read_requests=96,successful_reads=96)
    if state==1:
        counts['accepted_publications'] = 1
    elif state==2:
        counts['vetoed_publications'] = 1
    else:
        counts['refused_publications'] = 1
        counts[{3:'refused_family_publications',4:'refused_support_publications',
                5:'refused_scorer_publications',6:'refused_reference_energy_publications'}[state]] = 1
    if state==5:
        record.update(residual_status=5)
        record.update(dict.fromkeys(POLICY.SCORES,None))
    meta = dict(guard_diagnostics=counts,guard_initial_reset_zero=True,guard_final_reset_zero=True,
        guard_observation_records=1,diagnostics=dict(reranked_publications=1),
        extension_diagnostics=dict(accepted_publications=0),guard_reference_ages=ages,
        guard_history_capacity=1504,guard_sinc_taps=16,guard_sinc_phases=256,
        guard_sinc_cutoff=1.,guard_reference_pair_count=32,guard_filtered_analysis_only=True,
        guard_fixed_output_queue_samples=0,guard_prior_counters_are_proposal_stage=True,
        guard_dispositions=POLICY.DISPOSITIONS,guard_residual_statuses=POLICY.STATUSES,
        guard_period_multiple_proposals=[0,0,1,0,0,0,0])
    return [record],on,off,columns,meta,dict(frames=2000,rate=48000)


class GuardAccounting(unittest.TestCase):
    def test_accepted_vetoed_low_energy_and_zero_scorer_routes(self):
        for state in (1,2,5,6):
            with self.subTest(state=state):
                args = example(state)
                # Standard finite JSON, including null refusal fields, survives
                # the same type boundary that failed the previous study.
                args = (json.loads(json.dumps(args[0],allow_nan=False)),*args[1:])
                result = POLICY.audit_records(*args)
                self.assertTrue(result['passed'],result['checks'])
                self.assertIs(type(result['passed']),bool)
                json.dumps(result,allow_nan=False)
                self.assertEqual(result['changed_publications'],int(state!=1))

    def test_no_proposal_is_available_without_fake_scores(self):
        records,on,off,columns,meta,recipe = example()
        on[:] = off[:] = 0.
        for matrix in (on,off):
            matrix[:,columns.index('full_range_window_samples')] = 704
            matrix[:,columns.index('full_range_required_history_samples')] = 1502
        meta['guard_diagnostics'] = dict.fromkeys(POLICY.COUNTERS,0)
        meta['guard_observation_records'] = 0
        meta['diagnostics']['reranked_publications'] = 0
        meta['guard_period_multiple_proposals'] = [0]*7
        result = POLICY.audit_records([],on,off,columns,meta,recipe)
        self.assertTrue(result['passed'],result['checks'])
        self.assertEqual(result['changed_publications'],0)
        meta['guard_reference_ages'][0] = 7
        self.assertFalse(POLICY.audit_records([],on,off,columns,meta,recipe)['passed'])

    def test_changed_support_clock_score_or_restore_is_rejected(self):
        for key,value in (('samples_seen',1500),('maximum_tap_age',1502),
                          ('derived_short_period',110.),('normalized_short',0.),
                          ('read_requests',97)):
            with self.subTest(key=key):
                args = example()
                args[0][0][key] = value
                self.assertFalse(POLICY.audit_records(*args)['passed'])
        args = example(2)
        args[1][1500,args[3].index('selection_confidence')] = .99
        self.assertFalse(POLICY.audit_records(*args)['passed'])

    def test_refused_zero_scores_are_not_optimistic_agreement(self):
        args = example(5)
        args[0][0]['normalized_short'] = 0.
        self.assertFalse(POLICY.audit_records(*args)['passed'])
        args = example(5)
        args[0][0]['residual_status'] = 77
        self.assertFalse(POLICY.audit_records(*args)['passed'])

    def test_mixed_case_nonproposal_publication_must_remain_exact(self):
        args = example(2)
        for matrix in (args[1],args[2]):
            matrix[1600,args[3].index('full_range_updated')] = 1
            matrix[1600,args[3].index('yin_selected_lag')] = 109
            matrix[1600,args[3].index('original_earliest_eligible_lag')] = 109
        args[1][1600,args[3].index('selection_period_samples')] = 110.
        self.assertFalse(POLICY.audit_records(*args)['passed'])

    def test_missing_or_duplicate_proposals_are_not_ignored(self):
        args = example()
        self.assertFalse(POLICY.audit_records([], *args[1:])['passed'])
        rows = copy.deepcopy(args[0]+args[0])
        self.assertFalse(POLICY.audit_records(rows,*args[1:])['passed'])


if __name__ == '__main__':
    unittest.main()
