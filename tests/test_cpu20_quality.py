"""Fixed-study acceptance separates actual state from callback provenance."""
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'comparison'))
from cpu20 import fixed_state_comparison, quality_comparison
from cpu20_mpc import smoke_comparison


def output(legacy=False):
    return {'sha256': 'a'*64, 'bytes': 8192,
        'readback': {'schema': 'voxshift-cpu20-sample-v1', 'case': 'neutral',
            'sample_rate': 48000, 'block_size': 128, 'iterations': 128,
            'warmup_iterations': 32, 'timed': False, 'wall_seconds': 0,
            'cpu_seconds': 0, 'latency_samples': 2048,
            'latency_policy_api': 0 if legacy else 1,
            'latency_policy': 'legacy_as_built' if legacy else 'fixed',
            'latency_policy_readback': None if legacy else 0,
            'applied_latency_samples': None if legacy else 2048,
            'audio_parameters_normalized': [2/3, .5, .5, 0, 0, 0, 1, 0],
            'last_block_energy': .125, 'last_block_peak': .25,
            'host_notifications': 24 if legacy else 52}}


class CPUQualityPolicy(unittest.TestCase):
    def test_callback_counts_and_selection_provenance_do_not_replace_signal_checks(self):
        reference, candidate = output(True), output()
        before = copy.deepcopy((reference, candidate))
        result = quality_comparison(reference, candidate)
        self.assertTrue(result['equal'])
        self.assertEqual(result['fixed_policy_evidence'], {'reference': True, 'candidate': True})
        self.assertEqual((reference, candidate), before)
        self.assertNotEqual(reference['readback']['host_notifications'], candidate['readback']['host_notifications'])
        self.assertNotEqual(reference['readback']['latency_policy'], candidate['readback']['latency_policy'])

    def test_actual_audio_control_change_fails(self):
        candidate = output()
        candidate['readback']['audio_parameters_normalized'][1] += .001
        result = quality_comparison(output(True), candidate)
        self.assertFalse(result['equal'])
        self.assertFalse(result['audio_controls_equal'])

    def test_audio_or_terminal_audio_change_fails(self):
        for key, value in (('sha256', 'b'*64), ('bytes', 8196)):
            candidate = output();candidate[key] = value
            with self.subTest(field=key):
                self.assertFalse(quality_comparison(output(True), candidate)['equal'])
        candidate = output();candidate['readback']['last_block_peak'] += .001
        self.assertFalse(quality_comparison(output(True), candidate)['equal'])

    def test_reported_or_applied_latency_change_fails(self):
        for field in ('latency_samples', 'applied_latency_samples'):
            candidate = output();candidate['readback'][field] = 0
            with self.subTest(field=field):
                self.assertFalse(quality_comparison(output(True), candidate)['equal'])

    def test_adaptive_and_unknown_policies_are_rejected(self):
        for field, value in (('latency_policy', 'adaptive'), ('latency_policy_readback', 1),
                             ('latency_policy_api', 99)):
            candidate = output();candidate['readback'][field] = value
            with self.subTest(field=field):
                self.assertFalse(quality_comparison(output(True), candidate)['equal'])
        legacy = output(True);legacy['readback']['latency_policy'] = 'adaptive'
        self.assertFalse(quality_comparison(legacy, output())['equal'])

    def test_missing_or_invalid_snapshots_are_not_silently_accepted(self):
        for values in (None, [.5]*7, [.5]*7+[float('nan')], [.5]*7+[1.01]):
            candidate = output();candidate['readback']['audio_parameters_normalized'] = values
            with self.subTest(values=values), self.assertRaises(ValueError):
                quality_comparison(output(True), candidate)
        candidate = output();del candidate['readback']['applied_latency_samples']
        with self.assertRaisesRegex(ValueError, 'Rebuild'):
            quality_comparison(output(True), candidate)
        candidate = output();candidate['readback']['last_block_energy'] = float('inf')
        with self.assertRaisesRegex(ValueError, 'finite'):
            quality_comparison(output(True), candidate)

    def test_timed_data_and_mismatched_workloads_are_not_quality_evidence(self):
        for field, value in (('timed', True), ('wall_seconds', .1), ('sample_rate', 96000)):
            candidate = output();candidate['readback'][field] = value
            with self.subTest(field=field):
                self.assertFalse(quality_comparison(output(True), candidate)['equal'])

    def test_timed_fixed_state_gate_accepts_different_timings_and_callback_counts(self):
        reference, candidate = output(True)['readback'], output()['readback']
        reference.update(timed=True, wall_seconds=.1, cpu_seconds=.08)
        candidate.update(timed=True, wall_seconds=.09, cpu_seconds=.07)
        before = copy.deepcopy((reference, candidate))
        result = fixed_state_comparison(reference, candidate)
        self.assertTrue(result['equal'])
        self.assertNotIn('audio_bytes_equal', result)
        self.assertNotIn('untimed', result)
        self.assertEqual((reference, candidate), before)

    def test_timed_fixed_state_gate_still_rejects_actual_state_changes(self):
        reference, candidate = output(True)['readback'], output()['readback']
        reference.update(timed=True, wall_seconds=.1, cpu_seconds=.08)
        candidate.update(timed=True, wall_seconds=.09, cpu_seconds=.07)
        for field, value in (('sample_rate', 96000), ('last_block_peak', .251),
                             ('latency_samples', 0), ('applied_latency_samples', 0),
                             ('latency_policy_readback', 1),
                             ('audio_parameters_normalized', [.5]*8)):
            changed = copy.deepcopy(candidate);changed[field] = value
            with self.subTest(field=field):
                self.assertFalse(fixed_state_comparison(reference, changed)['equal'])

    def test_mpc_smoke_uses_remote_dump_hash_and_byte_count(self):
        reference, candidate = output(True)['readback'], output()['readback']
        for row in (reference, candidate):
            row.update(output_sha256='a'*64, output_bytes=8192)
        before = copy.deepcopy((reference, candidate))
        self.assertTrue(smoke_comparison(reference, candidate)['equal'])
        self.assertEqual((reference, candidate), before)
        for field, value in (('output_sha256', 'b'*64), ('output_bytes', 8196),
                             ('timed', True)):
            changed = copy.deepcopy(candidate);changed[field] = value
            with self.subTest(field=field):
                self.assertFalse(smoke_comparison(reference, changed)['equal'])
        del candidate['output_bytes']
        with self.assertRaisesRegex(ValueError, 'byte count'):
            smoke_comparison(reference, candidate)


if __name__ == '__main__':
    unittest.main()
