"""Analytic endpoint calibration; no native/reference plugin or file access."""
import copy
import json
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100_mix import (compare_endpoint_mix, measure_endpoint_mix,
                              mix_hypotheses)


class MixEndpointDiagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Distinct endpoint tones; distinct L/R levels and phases make
        # channel swaps/asymmetric coefficients observable without randomness.
        t = np.arange(48000, dtype=np.float64) / 48000
        cls.dry = np.column_stack((.2 * np.cos(2 * np.pi * 125 * t),
                                   .07 * np.sin(2 * np.pi * 250 * t))).astype(np.float32)
        cls.wet = np.column_stack((.11 * np.sin(2 * np.pi * 187 * t),
                                   .16 * np.cos(2 * np.pi * 375 * t))).astype(np.float32)
        cls.bounds = (12000, 36000)

    def measure(self, mixed, percent, dry=None, wet=None, **kwargs):
        return measure_endpoint_mix(self.dry if dry is None else dry, mixed,
                                    self.wet if wet is None else wet, percent,
                                    self.bounds, **kwargs)

    def test_linear_coefficients_all_declared_mix_values_and_input_immutability(self):
        before = (self.dry.copy(), self.wet.copy())
        for percent in (0, 10, 25, 50, 75, 90, 100):
            amount = percent / 100
            mixed = (self.dry * (1 - amount) + self.wet * amount).astype(np.float32)
            original = mixed.copy()
            report = self.measure(mixed, percent)
            endpoint = report['endpoint_identification']
            self.assertEqual(endpoint['status'], 'measured')
            self.assertAlmostEqual(endpoint['dry_coefficient'], 1 - amount, delta=5e-8)
            self.assertAlmostEqual(endpoint['wet_coefficient'], amount, delta=5e-8)
            self.assertLess(report['hypotheses']['linear']['global_residual']['rms_linear'], 1e-8)
            for row in report['channel_endpoint_identification']:
                self.assertAlmostEqual(row['dry_coefficient'], 1 - amount, delta=5e-8)
                self.assertAlmostEqual(row['wet_coefficient'], amount, delta=5e-8)
            np.testing.assert_array_equal(mixed, original)
            json.dumps(report, allow_nan=False)
        np.testing.assert_array_equal(self.dry, before[0])
        np.testing.assert_array_equal(self.wet, before[1])

    def test_equal_power_is_distinguished_from_linear(self):
        coefficients = mix_hypotheses(50)['equal_power_sine_cosine']
        mixed = (self.dry * coefficients['dry'] + self.wet * coefficients['wet']).astype(np.float32)
        report = self.measure(mixed, 50)
        self.assertAlmostEqual(report['endpoint_identification']['dry_coefficient'], 2 ** -.5, delta=5e-8)
        equal = report['hypotheses']['equal_power_sine_cosine']['global_residual']
        linear = report['hypotheses']['linear']['global_residual']
        self.assertLess(equal['rms_dbfs'], -150)
        self.assertGreater(linear['rms_dbfs'], -40)
        self.assertGreater(linear['rms_linear'], equal['rms_linear'] * 1e5)

    def test_unconstrained_identification_preserves_over_unity_and_polarity(self):
        mixed = (self.dry * 1.3 - self.wet * .4).astype(np.float32)
        report = self.measure(mixed, 50)
        self.assertAlmostEqual(report['endpoint_identification']['dry_coefficient'], 1.3, delta=1e-7)
        self.assertAlmostEqual(report['endpoint_identification']['wet_coefficient'], -.4, delta=1e-7)
        self.assertGreater(report['hypotheses']['linear']['global_residual']['rms_linear'], .1)

    def test_channel_disagreement_is_visible(self):
        mixed = np.column_stack((.2 * self.dry[:, 0] + .8 * self.wet[:, 0],
                                 .7 * self.dry[:, 1] + .3 * self.wet[:, 1])).astype(np.float32)
        report = self.measure(mixed, 50)
        for row, expected in zip(report['channel_endpoint_identification'], (.2, .7)):
            self.assertAlmostEqual(row['dry_coefficient'], expected, delta=1e-7)
        self.assertGreater(report['endpoint_identification']['residual_rms_dbfs'], -50)

    def test_rank_deficient_endpoints_are_inconclusive(self):
        report = self.measure(self.dry.copy(), 50, wet=self.dry)
        self.assertEqual(report['endpoint_identification']['status'], 'inconclusive_rank_deficient')
        compared = compare_endpoint_mix(report, report)
        self.assertEqual(compared['coefficient_delta_status'], 'inconclusive_rank_deficient_basis')
        zero = np.zeros_like(self.dry)
        silent = self.measure(zero, 50, dry=zero, wet=zero)
        self.assertEqual(silent['endpoint_identification']['endpoint_basis_rank'], 0)
        self.assertIsNone(silent['endpoint_identification']['endpoint_basis_condition'])
        self.assertIsNone(silent['hypotheses']['linear']['global_residual']['relative_to_output_db'])
        json.dumps(silent, allow_nan=False)

    def test_unmodelled_energy_remains_in_residual_without_dc_removal(self):
        mixed = (.5 * self.dry + .5 * self.wet + .003).astype(np.float32)
        report = self.measure(mixed, 50)
        self.assertAlmostEqual(report['hypotheses']['linear']['global_residual']['rms_linear'], .003, delta=2e-9)
        self.assertGreater(report['endpoint_identification']['residual_rms_dbfs'], -51)
        endpoint_mean = .5 * np.mean(self.dry[self.bounds[0]:self.bounds[1], 1], dtype=np.float64)
        endpoint_mean += .5 * np.mean(self.wet[self.bounds[0]:self.bounds[1], 1], dtype=np.float64)
        self.assertAlmostEqual(report['raw_window_levels']['mixed']['dc_linear_per_channel'][1] - endpoint_mean,
                               .003, delta=1e-8)

    def test_common_explicit_delay_is_used_once_without_per_case_fit(self):
        delay = 1024
        def shifted(array):
            result = np.zeros_like(array)
            result[delay:] = array[:-delay]
            return result
        mixed = (.4 * self.dry + .6 * self.wet).astype(np.float32)
        expected = self.measure(mixed, 60)
        observed = self.measure(shifted(mixed), 60, dry=shifted(self.dry),
                                wet=shifted(self.wet), neutral_delay=delay)
        self.assertEqual(observed['observed_frames'], [13024, 37024])
        self.assertEqual(observed['raw_window_levels'], expected['raw_window_levels'])
        self.assertEqual(observed['endpoint_identification'], expected['endpoint_identification'])
        # Move only the mixed recording by13 samples. The helper must retain
        # the mismatch instead of searching for a better correlation delay.
        wrong = np.roll(mixed, 13, axis=0)
        mismatch = self.measure(wrong, 60)
        self.assertGreater(mismatch['hypotheses']['linear']['global_residual']['rms_linear'], .01)

    def test_absolute_levels_are_not_normalized_and_deltas_keep_the_sign(self):
        mixed = (.5 * self.dry + .5 * self.wet).astype(np.float32)
        ref = self.measure(mixed, 50)
        candidate = self.measure(mixed * 2, 50, dry=self.dry * 2, wet=self.wet * 2)
        before = copy.deepcopy((ref, candidate))
        report = compare_endpoint_mix(ref, candidate)
        for value in report['raw_mixed_rms_dbfs_delta_per_channel']:
            self.assertAlmostEqual(value, 6.020599913, places=8)
        self.assertEqual(report['dry_coefficient_delta'], 0)
        self.assertEqual(report['wet_coefficient_delta'], 0)
        self.assertEqual((ref, candidate), before)
        json.dumps(report, allow_nan=False)

    def test_rejects_bad_percent_shape_dtype_nonfinite_and_window(self):
        mixed = (self.dry * .5 + self.wet * .5).astype(np.float32)
        for percent in (True, -1, 101, float('nan'), float('inf'), None):
            with self.assertRaises(ValueError):
                self.measure(mixed, percent)
        for invalid in (mixed.astype(np.float64), mixed[:, 0], mixed[:-1],
                        np.full_like(mixed, np.nan), np.empty((0, 2), np.float32)):
            with self.assertRaises(ValueError):
                self.measure(invalid, 50)
        for bounds in ((-1, 20), (1, 1), (0, 48001), (True, 10), (0., 10), [0]):
            with self.assertRaises(ValueError):
                measure_endpoint_mix(self.dry, mixed, self.wet, 50, bounds)
        for delay in (-1, 1.5, True, 20000):
            with self.assertRaises(ValueError):
                self.measure(mixed, 50, neutral_delay=delay)

    def test_comparison_rejects_unmatched_window_setting_or_schema(self):
        mixed = (.5 * self.dry + .5 * self.wet).astype(np.float32)
        source = self.measure(mixed, 50)
        for field, value in (('source_time_frames', [0, 4800]),
                             ('mix_percent', 25), ('schema', 'other')):
            changed = copy.deepcopy(source)
            changed[field] = value
            with self.assertRaises(ValueError):
                compare_endpoint_mix(source, changed)


if __name__ == '__main__':
    unittest.main()
