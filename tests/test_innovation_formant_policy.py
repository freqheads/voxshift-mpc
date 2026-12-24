"""Check actual compiled innovation evidence; opt in with --report SUMMARY_JSON.

Run comparison/innovation_formant_study.py prepare/run first. Quality failures
remain evidence and never become skipped/passing formant transformations.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import unittest

OPTIONS = None


class InnovationFormantStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if OPTIONS is None:
            raise unittest.SkipTest('Opt-in actual compiled study: --report SUMMARY_JSON')
        cls.report = json.loads(OPTIONS.report.read_text())

    def test_actual_component_builds_and_outputs(self):
        report = self.report
        self.assertEqual(report['status'], 'complete')
        self.assertEqual({b['arithmetic'] for b in report['builds']},
                         {'production-default', 'contract-off'})
        self.assertTrue(all(b['returncode'] == 0 and b['binary_sha256'] for b in report['builds']))
        self.assertEqual(len(report['spectral']), 6 * len(report['policy']['profiles']))
        self.assertTrue(all(row['output_sha256'] for row in report['spectral']))
        self.assertTrue(report['functional_passed'])

    def test_original_baseline_and_failed_source_are_preserved(self):
        report = self.report
        self.assertTrue(report['u1_preserved'])
        self.assertTrue(report['sources_unchanged'])
        self.assertEqual(report['fixture']['channel_source_qualified'],
                         {'noise': True, 'voice110Hz': False})
        u1 = next(row for row in report['profile_quality'] if row['profile'] == 'u1')
        self.assertFalse(u1['qualified_noise_literal_gate_passed'])
        self.assertFalse(u1['all_channel_literal_gate_passed'])

    def test_actual_held_transfer_and_neutral_sample_outputs(self):
        self.assertEqual(len(self.report['held_oracle']), 6 * len(self.report['policy']['profiles']))
        for row in self.report['held_oracle']:
            with self.subTest(arithmetic=row['arithmetic'], profile=row['profile'], ratio=row['ratio']):
                self.assertTrue(row['passed'])
                self.assertLessEqual(max(row['max_abs_error']), 1e-6)
        for row in self.report['spectral']:
            if row['ratio'] == 1:
                self.assertTrue(row['neutral_float_exact'])
                self.assertEqual(row['output_sha256'], self.report['fixture']['source_sha256'])

    def test_sample_adapter_safety_and_failure_recovery(self):
        self.assertEqual(len(self.report['lifecycle']), 2 * len(self.report['policy']['profiles']))
        self.assertEqual(len(self.report['sample_adapter_safety']), 2 * len(self.report['policy']['profiles']))
        for key in ['lifecycle', 'sample_adapter_safety']:
            for row in self.report[key]:
                with self.subTest(check=key, profile=row['profile'], arithmetic=row['arithmetic']):
                    self.assertEqual(row['returncode'], 0)
                    self.assertTrue(row['result']['passed'])
        for row in self.report['spectral']:
            for channel in row['stats'].values():
                self.assertEqual(channel['audio_failures'], 0)
                self.assertEqual(channel['replay_failures'], 0)

    def test_literal_and_warp_results_keep_failed_and_unqualified_rows(self):
        for row in self.report['spectral']:
            self.assertEqual([c['name'] for c in row['channels']], ['noise', 'voice110Hz'])
            for channel in row['channels']:
                self.assertEqual(len(channel['literal_error_semitones']), 3)
                self.assertEqual(len(channel['independent_warp_error_semitones']), 3)
                self.assertIn('raw_tail_peak_last_2048', channel)
            self.assertFalse(row['channels'][1]['source_qualified'])
            self.assertGreaterEqual(min(row['raw_peak']), 0)

    def test_opt_in_u3_design_and_unchanged_u2_control(self):
        report = self.report
        if report['policy']['schema'] != 'voxshift-innovation-u3-policy-v1':
            return
        self.assertTrue(report['u2_preserved'])
        profiles = report['policy']['profiles']
        self.assertEqual([p['id'] for p in profiles], ['u1', 'u2-w512', 'u3-w512-d0-r9995'])
        self.assertEqual({k: profiles[2][k] for k in profiles[1] if k not in ['id', 'role']},
                         {k: profiles[1][k] for k in profiles[1] if k not in ['id', 'role']})
        for row in report['settings_readback']:
            design = row['model_design']
            self.assertEqual(design['relative_diagonal_load'], 0 if row['profile'].startswith('u3-') else .001)
            self.assertEqual(design['reflection_limit'], .9995 if row['profile'].startswith('u3-') else .98)


    def test_opt_in_u4_analyzer_only_and_historical_controls(self):
        report = self.report
        if report['policy']['schema'] != 'voxshift-innovation-u4-policy-v1':
            return
        self.assertTrue(report['u2_preserved'])
        self.assertTrue(report['u3_preserved'])
        self.assertEqual(report['dsp_lab']['source_commit'],
                         '08e6f0a53e0aeff956e5cfc98a2dee27fa943d75')
        profiles = report['policy']['profiles']
        candidate = profiles[-1]
        self.assertEqual(candidate['id'], 'u4-burg-w512-d0-r9995')
        for key in ['window_samples', 'order', 'hop_samples', 'replay_samples',
                    'crossfade_samples', 'relative_diagonal_load', 'reflection_limit']:
            self.assertEqual(candidate[key], profiles[-2][key])
        self.assertEqual(candidate['relative_diagonal_load_usage'], 'unused; zero declared')
        self.assertEqual(report['legacy_header_preservation'],
                         report['policy']['analyzer_runtime']['legacy_header_sha256'])
        for row in report['settings_readback']:
            burg = row['profile'] == candidate['id']
            self.assertEqual(row['analyzer']['VOXSHIFT_INNOVATION_BURG_ANALYSIS'], int(burg))
            self.assertEqual(row['analyzer']['strategy'],
                             'burg' if burg else 'autocorrelation-yule-walker')
        for row in report['spectral']:
            if row['profile'] != candidate['id']:
                continue
            for channel in row['stats'].values():
                detail = channel['burg']
                self.assertGreater(detail['fits'], 0)
                self.assertEqual(len(detail['last_reflection']), 25)
                self.assertGreaterEqual(detail['maximum_absolute_raw_reflection'], 0)

    def test_opt_in_u4_strict_candidate_qualification(self):
        if self.report['policy']['schema'] != 'voxshift-innovation-u4-policy-v1':
            return
        result = self.report['candidate_qualification']
        self.assertTrue(result['runtime_functional_passed'])
        self.assertTrue(result['qualified_noise_literal_gate_passed'])
        self.assertTrue(result['qualified_noise_warp_gate_passed'])
        self.assertTrue(result['qualified_noise_passed'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    OPTIONS, remaining = parser.parse_known_args()
    unittest.main(argv=[__file__, *remaining])
