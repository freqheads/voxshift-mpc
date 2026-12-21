#!/usr/bin/env python3
"""C033 own-law functional checks only; no plugin loads or audio reads."""
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'comparison'))
import parameter100_drive_bias as candidate


class DriveBiasSourceChecks(unittest.TestCase):
    def test_exact_real_law_orientation_across_transfer_kinks(self):
        for drive in candidate.DRIVE_PERCENT:
            a = drive / 100
            kink = .12 * a / (1 + 24 * a)
            x = np.r_[np.linspace(-8, 8, 32769), -kink, kink,
                      kink - 1.e-12, kink + 1.e-12, 0.]
            np.testing.assert_array_equal(candidate.source_transfer(x, drive),
                                          -candidate.source_transfer(-x, drive, bias_sign=1))

    def test_zero_reference_and_drive0_identity(self):
        for drive in np.linspace(0, 100, 101):
            self.assertEqual(float(candidate.source_transfer(0., drive)), 0.)
        x = np.r_[np.linspace(-8, 8, 101), 1.e-24, -1.e-24]
        np.testing.assert_array_equal(candidate.source_transfer(x, 0), x)

    def test_wrong_negative_bias_zero_reference_is_detectably_wrong(self):
        # Prevent regression to the old positive-bias-only b/(1+b) anchor.
        for drive in candidate.DRIVE_PERCENT[1:]:
            a, b = drive / 100, -.12 * drive / 100
            wrong = a * (b / (1 + abs(b)) - b / (1 + b)) / (1 + 2 * a)
            self.assertGreater(abs(wrong), 1.e-8)
            self.assertEqual(float(candidate.source_transfer(0., drive)), 0.)

    def test_finite_grid_and_small_signal_derivative(self):
        report = candidate.analytic_calibration(phase_points=4096)
        for row in report['source_law_checks']:
            self.assertTrue(row['all_finite'])
            self.assertEqual(row['symmetry_max_abs_error'], 0.)
            self.assertLess(row['slope_absolute_error'], 2.e-8)
            self.assertEqual(row['steady_dc_input_gain'], 1 - row['drive_percent'] / 100)

    def test_all_levels_preserved_and_sine_even_odd_law(self):
        report = candidate.analytic_calibration(phase_points=4096)
        rows = report['all_drive_and_level_rows']
        self.assertEqual(len(rows), 21)
        self.assertEqual({(r['drive_percent'], r['input_peak_dbfs']) for r in rows},
                         {(d, l) for d in candidate.DRIVE_PERCENT for l in candidate.INPUT_PEAK_DBFS})
        for row in rows:
            self.assertLess(row['same_sine_even_reversal_max_complex_error'], 1.e-14)
            self.assertLess(row['same_sine_odd_preservation_max_complex_error'], 1.e-14)
            self.assertLess(abs(sum(row['static_shaper_mean_baseline_candidate'])), 1.e-14)
            self.assertEqual(row['steady_output_dc_linear'], 0.)

    def test_inputs_are_detached_and_unchanged(self):
        original = np.linspace(-1, 1, 32).reshape(16, 2)
        saved = original.copy()
        result = candidate.source_transfer(original, 75)
        np.testing.assert_array_equal(original, saved)
        self.assertEqual(result.shape, original.shape)
        self.assertFalse(np.shares_memory(original, result))
        neutral = candidate.source_transfer(original, 0)
        self.assertFalse(np.shares_memory(original, neutral))

    def test_invalid_parameters_and_nonfinite_arithmetic(self):
        for drive in (-1, 101, float('nan'), float('inf'), True, None, 'bad'):
            with self.assertRaises(ValueError):
                candidate.source_transfer(0., drive)
        for samples in ([0, np.nan], [np.inf], [np.finfo(float).max], np.array([1 + 2j])):
            with self.assertRaises(ValueError):
                candidate.source_transfer(samples, 100)
        for sign in (0, 2, True, float('nan')):
            with self.assertRaises(ValueError):
                candidate.source_transfer(0., 50, bias_sign=sign)
        for points in (True, 4095, 4096.5):
            with self.assertRaises(ValueError):
                candidate.analytic_calibration(phase_points=points)

    def test_existing_project_is_never_replaced(self):
        with tempfile.TemporaryDirectory(prefix='voxshift-c033-source-check-') as directory:
            path = Path(directory) / 'sentinel'
            path.write_text('retained')
            with self.assertRaises(FileExistsError):
                candidate.generate_project(directory)
            self.assertEqual(path.read_text(), 'retained')


if __name__ == '__main__':
    unittest.main(verbosity=2)
