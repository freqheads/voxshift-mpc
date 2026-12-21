"""Known analytic records/signals, never native or reference plugin output."""
import copy
import json
import math
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))

from parameter100_compression import compare_d220_level_response, interpret_d220_level_response
from parameter100_features import fixture, measure_audio

POLICY = json.loads((ROOT / 'evidence/parameter-100/protocol-v2.json').read_text())


def analytic_records(*, h1_slope=1, h1_intercept=0, rms_slopes=(1, 1),
                     rms_intercepts=(0, 0), harmonic_ratios=None):
    """Exact feature identities, not synthesized or captured plugin responses."""
    windows = []
    ratios = harmonic_ratios or [-20, -30, -240, -240, -240, -240, -240]
    for index, (level, source_window) in enumerate(zip(POLICY['profiles']['D220']['plateau_peak_dbfs'], POLICY['analysis']['D220_source_time_plateau_frames'])):
        h1 = h1_intercept + h1_slope * level
        row_ratios = ratios[index] if isinstance(ratios[0], list) else ratios
        windows.append({
            'source_time_frames': list(source_window),
            'observed_frames': [value + 2048 for value in source_window],
            'rms_per_channel': [10 ** ((intercept + slope * level) / 20) / math.sqrt(2)
                                for slope, intercept in zip(rms_slopes, rms_intercepts)],
            'drive_harmonic_levels_dbfs': [h1] + [max(-240, h1 + ratio) for ratio in row_ratios],
            'band_mean_power_dbfs': [[-100., -100.] for _ in POLICY['analysis']['bands']['edges_hz'][1:]],
        })
    return {'full': {'sample_rate': 48000}, 'windows': windows}


class CompressionInterpretationTests(unittest.TestCase):
    def test_known_proportional_gain_and_sine_peak_rms_units(self):
        response = interpret_d220_level_response(analytic_records(h1_intercept=-6,
                            rms_intercepts=(-6, -6)), POLICY)
        for row in response['windows']:
            self.assertAlmostEqual(row['channel0_h1_gain_db'], -6)
            for value in row['rms_gain_db_per_channel']:
                self.assertAlmostEqual(value, -6)
            self.assertAlmostEqual(row['input_rms_dbfs'], row['input_peak_dbfs'] - 3.010299956639812)
        for row in response['intervals']:
            self.assertAlmostEqual(row['channel0_h1_output_per_input_slope'], 1)
            self.assertAlmostEqual(row['channel0_h1_gain_reduction_db'], 0)

    def test_known_compression_and_independent_rms_channels(self):
        response = interpret_d220_level_response(analytic_records(h1_slope=.5,
                            rms_slopes=(.25, .75)), POLICY)
        for row in response['intervals']:
            self.assertAlmostEqual(row['channel0_h1_output_per_input_slope'], .5)
            self.assertAlmostEqual(row['channel0_h1_gain_reduction_db'], row['input_level_span_db'] * .5)
            self.assertAlmostEqual(row['rms_output_per_input_slope_per_channel'][0], .25)
            self.assertAlmostEqual(row['rms_output_per_input_slope_per_channel'][1], .75)

    def test_known_expansion_and_decreasing_output(self):
        response = interpret_d220_level_response(analytic_records(h1_slope=1.5,
                            rms_slopes=(0, -.25)), POLICY)
        for row in response['intervals']:
            self.assertAlmostEqual(row['channel0_h1_output_per_input_slope'], 1.5)
            self.assertLess(row['channel0_h1_gain_reduction_db'], 0)
            self.assertAlmostEqual(row['rms_output_per_input_slope_per_channel'][0], 0)
            self.assertAlmostEqual(row['rms_output_per_input_slope_per_channel'][1], -.25)

    def test_constant_output_gain_and_compression_are_distinct(self):
        reference = analytic_records()
        candidate = analytic_records(h1_intercept=3, rms_intercepts=(3, 3))
        result = compare_d220_level_response(reference, candidate, POLICY)
        for row in result['windows']:
            self.assertAlmostEqual(row['channel0_h1_gain_delta_db'], 3)
            self.assertAlmostEqual(row['prominent_absolute_level_rms_delta_db'], 3)
            self.assertAlmostEqual(row['prominent_ratio_rms_delta_db'], 0)
        for row in result['intervals']:
            self.assertAlmostEqual(row['channel0_h1_slope_delta'], 0)
            self.assertAlmostEqual(row['channel0_h1_gain_reduction_delta_db'], 0)

    def test_compression_delta_sign_and_span(self):
        result = compare_d220_level_response(analytic_records(), analytic_records(h1_slope=.5,
                       rms_slopes=(.5, .5)), POLICY)
        for row, span in zip(result['intervals'], (12, 12, 24)):
            self.assertAlmostEqual(row['channel0_h1_slope_delta'], -.5)
            self.assertAlmostEqual(row['channel0_h1_gain_reduction_delta_db'], span * .5)

    def test_level_dependent_ratios_are_not_pooled(self):
        records = analytic_records(harmonic_ratios=[[-30] * 7, [-20] * 7, [-10] * 7])
        response = interpret_d220_level_response(records, POLICY)
        for row, ratio in zip(response['windows'], (-30, -20, -10)):
            self.assertEqual(row['channel0_h2_h8_dbc'], [ratio] * 7)

    def test_union_preserves_candidate_only_and_reference_only_harmonics(self):
        reference = analytic_records(harmonic_ratios=[-20, -70, -240, -240, -240, -240, -240])
        candidate = analytic_records(harmonic_ratios=[-70, -20, -240, -240, -240, -240, -240])
        result = compare_d220_level_response(reference, candidate, POLICY)
        for row in result['windows']:
            self.assertEqual(row['union_prominent_count'], 2)
            self.assertTrue(row['harmonics'][0]['reference_only_prominent'])
            self.assertTrue(row['harmonics'][1]['candidate_only_prominent'])

    def test_both_absolute_and_relative_prominence_floors_are_required(self):
        records = analytic_records(h1_intercept=-10, harmonic_ratios=[-40, -41, -240, -240, -240, -240, -240])
        row = interpret_d220_level_response(records, POLICY)['windows'][0]
        self.assertEqual(row['channel0_harmonic_levels_dbfs'][1], -80)
        self.assertEqual(row['channel0_h2_h8_prominent'][:2], [True, False])
        records['windows'][0]['drive_harmonic_levels_dbfs'][1] = -80.01
        self.assertFalse(interpret_d220_level_response(records, POLICY)['windows'][0]['channel0_h2_h8_prominent'][0])

    def test_h1_floor_and_zero_rms_are_explicitly_inconclusive(self):
        records = analytic_records()
        for row in records['windows']:
            row['rms_per_channel'] = [0, 0]
            row['drive_harmonic_levels_dbfs'] = [-240] * 8
        response = interpret_d220_level_response(records, POLICY)
        self.assertIsNone(response['windows'][0]['channel0_h1_gain_db'])
        self.assertEqual(response['windows'][0]['rms_gain_db_per_channel'], [None, None])
        self.assertEqual(response['windows'][0]['channel0_h2_h8_dbc'], [0] * 7)
        self.assertEqual(response['windows'][0]['channel0_h2_h8_prominent'], [False] * 7)
        self.assertIsNone(response['intervals'][0]['channel0_h1_output_per_input_slope'])
        result = compare_d220_level_response(analytic_records(), records, POLICY)
        self.assertEqual(result['windows'][0]['prominent_comparison_status'], 'inconclusive_h1_below_floor')
        self.assertIsNone(result['windows'][0]['prominent_ratio_rms_delta_db'])
        json.dumps(result, allow_nan=False)

    def test_caller_owns_input_and_returned_data_are_detached(self):
        records = analytic_records()
        before = copy.deepcopy(records)
        result = compare_d220_level_response(records, records, POLICY)
        self.assertEqual(records, before)
        result['reference']['windows'][0]['existing_band_mean_power_dbfs'][0][0] = 7
        result['candidate']['windows'][0]['channel0_harmonic_levels_dbfs'][0] = 9
        result['intervals'][0]['window_indices'][0] = 5
        self.assertEqual(records, before)

    def test_rejects_malformed_or_nonfinite_records(self):
        for mutate in (
            lambda records: records['full'].update(sample_rate=44100),
            lambda records: records['windows'][0].update(source_time_frames=[0, 1]),
            lambda records: records['windows'][0].update(band_mean_power_dbfs=[]),
            lambda records: records['windows'][0]['band_mean_power_dbfs'][0].__setitem__(0, float('nan')),
            lambda records: records['windows'][0].update(drive_harmonic_levels_dbfs=[0] * 7),
            lambda records: records['windows'][0].update(rms_per_channel=[-1, 0]),
        ):
            records = analytic_records()
            mutate(records)
            with self.assertRaises(ValueError):
                interpret_d220_level_response(records, POLICY)
        policy = copy.deepcopy(POLICY)
        policy['profiles']['D220']['plateau_peak_dbfs'] = [-6, -18, -30]
        with self.assertRaises(ValueError):
            interpret_d220_level_response(analytic_records(), policy)

    def test_actual_analytic_power_law_signal_gives_expected_half_slope(self):
        # Only a generated mathematical signal; neither plugin is instantiated.
        source, _ = fixture('D220', POLICY)
        signal = (np.sign(source) * np.sqrt(np.abs(source))).astype(np.float32)
        measured = measure_audio(signal, 'D220', POLICY)
        response = interpret_d220_level_response(measured, POLICY)
        for row in response['intervals']:
            self.assertAlmostEqual(row['channel0_h1_output_per_input_slope'], .5, places=6)
            for slope in row['rms_output_per_input_slope_per_channel']:
                self.assertAlmostEqual(slope, .5, places=6)


if __name__ == '__main__':
    unittest.main(verbosity=2)
