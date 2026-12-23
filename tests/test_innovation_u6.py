"""Opt-in checks of actual U6 measurements; no candidate promotion.

Use --report FULL_SUMMARY --verification VERIFICATION_JSON. These evidence
checks preserve the failed controls and candidates, rather than making every
experiment a required success. The original acceptance gates remain in report.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import unittest

OPTIONS=None

class InnovationU6Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if OPTIONS is None:
            raise unittest.SkipTest('Opt-in actual compiled U6 evidence')
        cls.report=json.loads(OPTIONS.report.read_text())
        cls.verification=json.loads(OPTIONS.verification.read_text())

    def test_prospective_fixed_design_and_immutable_runtime(self):
        r=self.report
        self.assertEqual(r['policy']['schema'],'voxshift-innovation-u6-policy-v1')
        self.assertEqual(r['dsp_lab']['source_commit'],'d533560456ee45ed2e0fec42f0d69d6f63b47753')
        self.assertFalse(r['dsp_lab'].get('editable_install',False))
        self.assertEqual([p['added_bandwidth_hz']for p in r['policy']['profiles'][-4:]],[0,50,100,200])
        self.assertEqual(len(r['spectral']),54)
        self.assertEqual(len(r['builds']),8)
        for value in r['settings_readback']:
            self.assertTrue(value['matched'])
            self.assertEqual(value['conditioning']['VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING'],int(value['profile'].startswith('u6-')))

    def test_historical_failures_and_zero_bandwidth_identity_preserved(self):
        r=self.report
        for key in ['u1_preserved','u2_preserved','u3_preserved','u4_preserved','u5_preserved','u6_zero_bandwidth_identity','sources_unchanged']:
            self.assertTrue(r[key],key)
        self.assertFalse(r['functional_passed'])
        self.assertEqual(r['fixture']['channel_source_qualified'],{'noise':True,'voice110Hz':False})
        self.assertEqual([p['qualified_noise_passed']for p in r['u6_candidate_qualifications']],[True,True,False,False])

    def test_actual_runtime_neutral_and_cutoff_outcomes_retained(self):
        r=self.report
        self.assertTrue(all(p['runtime_functional_passed']for p in r['u6_candidate_qualifications']))
        for row in r['spectral']:
            if not row['profile'].startswith('u6-'):continue
            if row['ratio']==1:self.assertTrue(row['neutral_float_exact'])
            for channel in row['stats'].values():
                self.assertEqual(channel['audio_failures'],0)
                self.assertEqual(channel['replay_failures'],0)
                self.assertEqual(channel['conditioning']['failures'],0)
            if row['ratio']==2:
                self.assertTrue(row['actual_model_trace']['output_and_counters_exact'])
                # All fixed choices retain voiced cutoff amplification. This
                # is an observed negative witness, not a new acceptance limit.
                self.assertGreater(row['raw_peak'][1],3.)

    def test_independent_actual_mapping_and_failure_contracts(self):
        v=self.verification
        self.assertTrue(v['passed'],v['checks'])
        self.assertTrue(all(v['checks'].values()))
        self.assertEqual(len(v['actual_bank_mappings']),160)
        for row in v['actual_bank_mappings']:
            self.assertTrue(row['coefficients_exact'])
            self.assertTrue(row['capture_equal'])
        self.assertEqual(len(v['setup_and_fault_contracts']),2)
        for row in v['setup_and_fault_contracts']:
            self.assertEqual(row['returncode'],0)
            self.assertTrue(row['result']['passed'])
            self.assertEqual(row['result']['actual_models_compared'],15)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',type=Path,required=True)
    parser.add_argument('--verification',type=Path,required=True)
    OPTIONS,remaining=parser.parse_known_args()
    unittest.main(argv=[__file__,*remaining])
