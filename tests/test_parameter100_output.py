"""Analytic Output law/measurement checks; no native or reference hosting."""
import copy
import json
import math
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100_output import (OUTPUT_DB, interpret_output_measurements,
                                 measure_output_gain, output_gain)


class OutputGainDiagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = json.loads((ROOT / 'evidence/parameter-100/protocol-v2.json').read_text())
        # Independent nonperiodic and asymmetric source: errors cannot hide in
        # a tone's period or a duplicated channel. Amplitudes deliberately >1.
        random = np.random.default_rng(75001)
        cls.source = np.column_stack((random.uniform(-.4, .4, 8192),
                                      random.uniform(-.01, .01, 8192))).astype(np.float32)
        cls.source[:128] = 0
        cls.source[-128:] = 0

    def test_six_required_values_and_physical_gain_endpoints(self):
        self.assertEqual(OUTPUT_DB, (-24, -12, -6, 0, 6, 12))
        self.assertEqual(output_gain(0), 1)
        self.assertAlmostEqual(output_gain(-24), .06309573444801933, places=15)
        self.assertAlmostEqual(output_gain(12), 3.9810717055349722, places=14)
        self.assertAlmostEqual(output_gain(-6) * output_gain(6), 1, places=14)
        for value in OUTPUT_DB:
            audio = (self.source.astype(float) * 10 ** (value / 20)).astype(np.float32)
            report = measure_output_gain(self.source, audio, value, self.policy)
            for channel in report['channels']:
                self.assertAlmostEqual(channel['measured_rms_gain_db'], value, delta=1e-6)
                self.assertTrue(channel['within_adopted_rms_gain_screen'])
                if value:
                    self.assertLess(channel['residual_relative_to_expected_rms_db'], -145)
                else:
                    self.assertTrue(channel['residual_exact_zero'])
                    self.assertIsNone(channel['residual_relative_to_expected_rms_db'])
            json.dumps(report, allow_nan=False)

    def test_inputs_are_not_mutated_and_headroom_is_not_clipped(self):
        original = self.source.copy()
        boosted = (self.source.astype(float) * 10 ** (12 / 20)).astype(np.float32)
        boosted_before = boosted.copy()
        report = measure_output_gain(self.source, boosted, 12, self.policy)
        np.testing.assert_array_equal(self.source, original)
        np.testing.assert_array_equal(boosted, boosted_before)
        self.assertGreater(report['channels'][0]['trimmed_samples_abs_above_one'], 0)
        self.assertEqual(report['channels'][1]['trimmed_samples_abs_above_one'], 0)
        self.assertGreater(report['channels'][0]['trimmed_peak_linear'], 1)

    def test_polarity_and_one_sample_delay_do_not_hide_in_rms_screen(self):
        polarity = measure_output_gain(self.source, -self.source, 0, self.policy)
        self.assertTrue(polarity['channels'][0]['within_adopted_rms_gain_screen'])
        self.assertAlmostEqual(polarity['channels'][0]['residual_relative_to_expected_rms_db'],
                               20 * math.log10(2), places=12)
        delayed = np.roll(self.source, 1, axis=0)
        report = measure_output_gain(self.source, delayed, 0, self.policy)
        self.assertTrue(report['channels'][0]['within_adopted_rms_gain_screen'])
        self.assertGreater(report['channels'][0]['residual_relative_to_expected_rms_db'], 2)
        self.assertGreater(report['channels'][1]['residual_relative_to_expected_rms_db'], 2)

    def test_wrong_gain_clipping_and_channel_swap_are_visible(self):
        wrong = (self.source * np.float32(10 ** (.1 / 20))).astype(np.float32)
        report = measure_output_gain(self.source, wrong, 0, self.policy)
        self.assertFalse(report['channels'][0]['within_adopted_rms_gain_screen'])
        boosted = (self.source.astype(float) * 10 ** (12 / 20)).astype(np.float32)
        report = measure_output_gain(self.source, np.clip(boosted, -1, 1), 12, self.policy)
        self.assertFalse(report['channels'][0]['within_adopted_rms_gain_screen'])
        self.assertGreater(report['channels'][0]['residual_peak_linear'], .5)
        swapped = self.source[:, ::-1].copy()
        report = measure_output_gain(self.source, swapped, 0, self.policy)
        self.assertFalse(report['channels'][0]['within_adopted_rms_gain_screen'])
        self.assertFalse(report['channels'][1]['within_adopted_rms_gain_screen'])

    def test_silence_and_zero_trimmed_output_are_explicitly_inconclusive(self):
        silent = np.zeros_like(self.source)
        report = measure_output_gain(silent, silent, 12, self.policy)
        for channel in report['channels']:
            self.assertEqual(channel['status'], 'inconclusive_zero_reference_rms')
            self.assertIsNone(channel['measured_rms_gain_db'])
            self.assertIsNone(channel['within_adopted_rms_gain_screen'])
        report = measure_output_gain(self.source, silent, -24, self.policy)
        self.assertEqual(report['channels'][0]['status'], 'zero_output_from_nonzero_reference')
        self.assertIsNone(report['channels'][0]['rms_gain_error_db'])
        self.assertEqual(report['channels'][0]['residual_relative_to_expected_rms_db'], 0)
        json.dumps(report, allow_nan=False)

    def test_explicit_identical_windows_never_fit_a_delay(self):
        altered = self.source.copy()
        altered[:400] += .5
        full = measure_output_gain(self.source, altered, 0, self.policy)
        window = measure_output_gain(self.source, altered, 0, self.policy,
                                     observed_frames=(400, 7000))
        self.assertGreater(full['channels'][0]['residual_peak_linear'], .49)
        self.assertTrue(window['channels'][0]['residual_exact_zero'])
        self.assertEqual(window['observed_frames'], [400, 7000])

    def test_existing_core_measurements_gain_and_no_mutation(self):
        def record(gain):
            values = [.2 * gain, .02 * gain]
            return {'full': {'sample_rate': 48000, 'frames': 8192, 'rms_per_channel': values},
                    'windows': [{'source_time_frames': [100, 4000],
                                 'observed_frames': [2148, 6048], 'rms_per_channel': values.copy()}]}
        baseline, trimmed = record(1), record(10 ** (-12 / 20))
        before = copy.deepcopy((baseline, trimmed))
        result = interpret_output_measurements(baseline, trimmed, -12, self.policy)
        self.assertEqual((baseline, trimmed), before)
        for group in (result['full_channels'], result['windows'][0]['channels']):
            for channel in group:
                self.assertAlmostEqual(channel['rms_gain_error_db'], 0, places=12)
                self.assertTrue(channel['within_adopted_rms_gain_screen'])
        self.assertIsNone(result['reference_counterpart'])
        json.dumps(result, allow_nan=False)

    def test_rejects_invalid_controls_audio_and_bounds(self):
        for value in (-25, 13, float('nan'), float('inf'), True, np.bool_(False), 'bad'):
            with self.assertRaises(ValueError):
                output_gain(value)
        bad_audio = (self.source.astype(float), self.source[:, 0],
                     np.zeros((0, 2), np.float32), np.full_like(self.source, np.nan))
        for audio in bad_audio:
            with self.assertRaises(ValueError):
                measure_output_gain(audio, self.source, 0, self.policy)
        with self.assertRaises(ValueError):
            measure_output_gain(self.source, self.source[:-1], 0, self.policy)
        for window in ((-1, 10), (0, len(self.source) + 1), (3, 3), (0., 100),
                       (False, 100), (0, 10, 20)):
            with self.assertRaises(ValueError):
                measure_output_gain(self.source, self.source, 0, self.policy,
                                    observed_frames=window)

    def test_rejects_mismatched_existing_records_and_negative_rms(self):
        original = {'full': {'sample_rate': 48000, 'frames': 8192, 'rms_per_channel': [.2, .02]},
                    'windows': [{'source_time_frames': [100, 4000],
                                 'observed_frames': [2148, 6048], 'rms_per_channel': [.2, .02]}]}
        mutations = [lambda r: r['full'].update(sample_rate=44100),
                     lambda r: r['full'].update(frames=100),
                     lambda r: r.update(windows=[]),
                     lambda r: r['windows'][0].update(source_time_frames=[101, 4000]),
                     lambda r: r['windows'][0].update(observed_frames=[2149, 6048]),
                     lambda r: r['full'].update(rms_per_channel=[-.2, .02]),
                     lambda r: r['full'].update(rms_per_channel=[float('nan'), .02]),
                     lambda r: r['full'].update(rms_per_channel=[.2])]
        for mutate in mutations:
            changed = copy.deepcopy(original)
            mutate(changed)
            with self.assertRaises(ValueError):
                interpret_output_measurements(original, changed, 0, self.policy)


if __name__ == '__main__':
    unittest.main()
