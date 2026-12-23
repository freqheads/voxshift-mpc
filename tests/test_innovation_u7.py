"""Opt-in verification of compiled U7 order experiments, without promotion.

Use --report FULL_SUMMARY --verification VERIFICATION_JSON. Candidate center
failures are retained outcomes; these tests check declaration, actual order,
runtime evidence, preservation and truthful aggregate/qualification reporting.
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
from pathlib import Path
import unittest

OPTIONS = None
ROOT = Path(__file__).resolve().parents[1]
IDS = ['u7-burg-order6', 'u7-burg-order8', 'u7-burg-order10', 'u7-burg-order12']


class InnovationU7Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if OPTIONS is None:
            raise unittest.SkipTest('Opt-in actual compiled U7 evidence')
        cls.report = json.loads(OPTIONS.report.read_text())
        cls.verification = json.loads(OPTIONS.verification.read_text())
        spec = importlib.util.spec_from_file_location(
            'innovation_study_u7_test', ROOT / 'comparison/innovation_formant_study.py')
        cls.adapter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.adapter)

    def test_prospective_fixed_orders_and_original_fixture(self):
        r = self.report
        self.assertEqual(r['policy']['schema'], 'voxshift-innovation-u7-policy-v1')
        self.assertEqual(r['dsp_lab']['source_commit'],
                         'd533560456ee45ed2e0fec42f0d69d6f63b47753')
        self.assertFalse(r['dsp_lab'].get('editable_install', False))
        self.assertEqual([(p['id'], p['order']) for p in r['policy']['profiles'][-4:]],
                         list(zip(IDS, [6, 8, 10, 12])))
        self.assertEqual(r['fixture']['source_sha256'],
                         '1b8969e5292d418afe9e81fddd2d5080f1633365f22d5387d0acad529399b3ab')
        self.assertEqual(r['fixture']['channel_source_qualified'],
                         {'noise': True, 'voice110Hz': False})
        self.assertEqual(len(r['spectral']), 78)
        self.assertEqual(len(r['builds']), 8)

    def test_actual_compiled_and_active_model_order(self):
        r = self.report
        for order, name in zip([6, 8, 10, 12], IDS):
            readbacks = [row for row in r['settings_readback'] if row['profile'] == name]
            self.assertEqual(len(readbacks), 2)
            for row in readbacks:
                self.assertTrue(row['matched'])
                self.assertEqual(row['actual']['order'], order)
                self.assertEqual(row['eligibility']['VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE'], 1)
                self.assertEqual(row['analyzer']['VOXSHIFT_INNOVATION_BURG_ANALYSIS'], 1)
                self.assertEqual(row['conditioning'],
                                 {'VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING': 0})
            rows = [row for row in r['spectral']
                    if row['profile'] == name and row['ratio'] == 2]
            self.assertEqual(len(rows), 2)
            for row in rows:
                trace = row['actual_model_trace']
                self.assertTrue(trace['output_and_counters_exact'])
                for snapshot in trace['actual_f2_models']:
                    for channel in ['left', 'right']:
                        for bank in snapshot[channel]['banks']:
                            if bank['valid']:
                                self.assertEqual(bank['order'], order)
                                self.assertEqual(len(bank['a']), order + 1)

    def test_preservation_and_outcomes_remain_separate(self):
        r = self.report
        for key in ['u1_preserved', 'u2_preserved', 'u3_preserved', 'u4_preserved',
                    'u5_preserved', 'u6_preserved', 'u6_zero_bandwidth_identity',
                    'sources_unchanged']:
            self.assertTrue(r[key], key)
        # The aggregate still includes failed historical controls.
        self.assertFalse(r['functional_passed'])
        self.assertEqual(len(r['u7_candidate_qualifications']), 4)
        for result in r['u7_candidate_qualifications']:
            self.assertEqual(result['qualified_noise_passed'],
                             result['runtime_functional_passed']
                             and result['qualified_noise_literal_gate_passed']
                             and result['qualified_noise_warp_gate_passed'])
            self.assertIn('inconclusive', result['voiced_transform_qualification'])
            self.assertIn('descriptive', result['level_or_transient_acceptance'])

    def test_independent_artifact_and_actual_order_checks(self):
        v = self.verification
        self.assertTrue(v['passed'], v['checks'])
        self.assertTrue(all(v['checks'].values()))
        self.assertEqual(len(v['actual_bank_orders']), 160)
        self.assertTrue(all(row['matched'] for row in v['actual_bank_orders']))

    def test_policy_rejects_undeclared_or_favorable_changes(self):
        policy = self.report['policy']
        self.assertEqual(self.adapter.validate_policy(policy), IDS)
        changes = [
            lambda p: p['profiles'][-4].update(order=7),
            lambda p: p['profiles'][-1].update(window_samples=256),
            lambda p: p['profiles'][-1].update(added_bandwidth_hz=50),
            lambda p: p['quality'].update(literal_formant_center_max_semitones=2),
            lambda p: p['historical'].update(u6_reference_sha256='0' * 64),
        ]
        for change in changes:
            changed = copy.deepcopy(policy)
            change(changed)
            with self.assertRaises(ValueError):
                self.adapter.validate_policy(changed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--verification', type=Path, required=True)
    OPTIONS, remaining = parser.parse_known_args()
    unittest.main(argv=[__file__, *remaining])
