"""Opt-in U5 evidence checks; keep aggregate historical failures visible.

Run with --report the full study summary and --verification the independently
traced/threshold-tested verification.json. No audio or hardware is loaded here.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import unittest

OPTIONS = None
CANDIDATE = 'u5-burg-raw-activity'

class InnovationU5Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if OPTIONS is None:
            raise unittest.SkipTest('Opt-in U5 actual compiled evidence')
        cls.report = json.loads(OPTIONS.report.read_text())
        cls.verification = json.loads(OPTIONS.verification.read_text())

    def test_single_change_and_explicit_analyzer_gate_readback(self):
        d=self.report
        self.assertEqual(d['policy']['schema'],'voxshift-innovation-u5-policy-v1')
        self.assertEqual(d['dsp_lab']['source_commit'],'08e6f0a53e0aeff956e5cfc98a2dee27fa943d75')
        self.assertFalse(d['dsp_lab'].get('editable_install',False))
        previous,candidate=d['policy']['profiles'][-2:]
        self.assertEqual(candidate,{**previous,'id':CANDIDATE,'role':'only prospectively declared U5 candidate','raw_activity_gate':True})
        for row in d['settings_readback']:
            self.assertEqual(row['eligibility']['VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE'],int(row['profile']==CANDIDATE))
            self.assertEqual(row['eligibility']['minimum_raw_window_energy'],1e-12)

    def test_historical_results_and_failures_are_retained(self):
        for key in ['u1_preserved','u2_preserved','u3_preserved','u4_preserved','sources_unchanged']:
            self.assertTrue(self.report[key],key)
        self.assertFalse(self.report['functional_passed'])
        u4=[r for r in self.report['spectral'] if r['profile'].startswith('u4-')]
        self.assertEqual(len(u4),6)
        self.assertGreater(sum(ch['replay_failures']+ch['audio_failures'] for r in u4 for ch in r['stats'].values()),0)

    def test_candidate_original_runtime_and_noise_gates(self):
        d=self.report
        result=d['candidate_qualification']
        self.assertEqual(result['profile'],CANDIDATE)
        for key in ['runtime_functional_passed','qualified_noise_literal_gate_passed','qualified_noise_warp_gate_passed','qualified_noise_passed']:
            self.assertTrue(result[key],key)
        for name in ['lifecycle','sample_adapter_safety']:
            rows=[r for r in d[name] if r['profile']==CANDIDATE]
            self.assertEqual(len(rows),2)
            for row in rows:
                self.assertEqual(row['returncode'],0)
                self.assertTrue(row['result']['passed'])
        rows=[r for r in d['spectral'] if r['profile']==CANDIDATE]
        self.assertEqual(len(rows),6)
        for row in rows:
            for ch in row['stats'].values():
                self.assertEqual(ch['replay_failures'],0)
                self.assertEqual(ch['audio_failures'],0)
                self.assertEqual(ch['raw_quiet_models'],743)
                self.assertEqual(ch['burg']['fits'],1500)
                self.assertEqual(ch['raw_fallback_samples'],0 if row['ratio']==1 else 511)
            if row['ratio']==1:self.assertTrue(row['neutral_float_exact'])
        self.assertEqual(d['fixture']['channel_source_qualified'],{'noise':True,'voice110Hz':False})
        self.assertIn('inconclusive',result['voiced_transform_qualification'])

    def test_trace_observes_actual_study_output_and_cutoff_is_preserved(self):
        d=self.verification
        self.assertTrue(d['passed'])
        self.assertEqual(len(d['cases']),6)
        for case in d['cases']:
            self.assertTrue(case['trace_plain_and_original_output_exact'])
            self.assertTrue(case['trace_plain_stats_exact'])
            self.assertTrue(case['active_96000_frames_exact_u4'])
            events=case['events']
            self.assertFalse(any(e['replay_failure'] or e['audio_failure'] for e in events))
            raw=[e for e in events if e['raw_quiet_rejection']]
            self.assertEqual(len(raw),2)
            for event in raw:
                self.assertEqual(event['sample_one_based'],96512)
                self.assertEqual(event['raw_window_mse'],0)
                self.assertGreater(event['analysis_energy'],1e-12)
                self.assertEqual(event['pre_model_capture_sample'],event['post_model_capture_sample'])
            if case['ratio']==2:
                large=[e for e in events if e['output_over_one']]
                self.assertEqual(len(large),2)
                self.assertEqual([e['sample_one_based'] for e in large],[96004,96004])
                self.assertTrue(all(e['raw_window_mse']>1e-12 for e in large))

    def test_threshold_equality_hold_and_reset_contracts(self):
        rows=self.verification['focused_eligibility']
        self.assertEqual(len(rows),2)
        for row in rows:
            self.assertEqual(row['build_returncode'],0)
            self.assertEqual(row['returncode'],0)
            self.assertEqual(len(row['results']),6)
            self.assertTrue(all(r.get('passed',True) for r in row['results']))
            self.assertTrue(row['results'][-2]['held_model_preserved_while_filtered_window_active'])
            self.assertTrue(row['results'][-1]['reset_clears_eligibility_observations'])
            equal=row['results'][2]
            self.assertEqual(equal['raw_window_energy'],.015625)
            self.assertEqual(equal['raw_quiet_models'],0)
            self.assertEqual(equal['burg_fits'],1)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',type=Path,required=True)
    parser.add_argument('--verification',type=Path,required=True)
    OPTIONS,remaining=parser.parse_known_args()
    unittest.main(argv=[__file__,*remaining])
