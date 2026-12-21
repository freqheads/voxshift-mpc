"""Analytic-signal verification of P100 Drive diagnostics; no plugin hosting."""
import copy
import json
import math
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100_drive import (interpret_core_d220, measure_220_window, measure_supplement,
                                source_small_signal, supplement_fixture,
                                supplement_spec)


class DriveDiagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = json.loads((ROOT / 'evidence/parameter-100/protocol-v2.json').read_text())

    def test_fixed_input_levels_windows_and_no_audio_mutation(self):
        audio = supplement_fixture()
        before = audio.copy()
        report = measure_supplement(audio, self.policy)
        self.assertEqual(audio.shape, (252000, 2))
        self.assertEqual(audio.dtype, np.float32)
        self.assertEqual(np.count_nonzero(audio[:12000]), 0)
        self.assertEqual(np.count_nonzero(audio[204000:]), 0)
        for window, peak in zip(report['windows'], (-72, -60, -48, -36)):
            self.assertEqual(window['input_peak_dbfs'], peak)
            self.assertEqual(window['cycles_in_window'], 88)
            for channel in window['channels']:
                self.assertAlmostEqual(channel['h1_gain_db'], 0, delta=2e-5)
                self.assertAlmostEqual(channel['rms_gain_db'], 0, delta=2e-5)
                self.assertLess(channel['thd_h2_h8_db'], -100)
        np.testing.assert_array_equal(audio, before)
        json.dumps(report, allow_nan=False)

    def test_gain_and_channel_ownership(self):
        source = supplement_fixture()
        source[:, 0] *= .5
        source[:, 1] *= 2
        report = measure_supplement(source, self.policy)
        for window in report['windows']:
            self.assertAlmostEqual(window['channels'][0]['h1_gain_db'], -6.020599913, delta=2e-5)
            self.assertAlmostEqual(window['channels'][1]['h1_gain_db'], 6.020599913, delta=2e-5)

    def test_known_polynomial_h2_h3_and_dc_remain_separate(self):
        rate, peak = 48000, .2
        time = np.arange(rate) / rate
        source = peak * np.sin(2 * np.pi * 220 * time)
        # Closed-form independent harmonic identities: sin^2=(1-cos2t)/2,
        # sin^3=(3sin t-sin3t)/4. This is not a VoxShift shaper emulation.
        output = (.8 * source + .3 * source ** 2 + .2 * source ** 3 + .001)
        audio = np.column_stack((output, output)).astype(np.float32)
        report = measure_220_window(audio, 20 * math.log10(peak), 0, rate, self.policy)
        channel = report['channels'][0]
        h1 = .8 * peak + 3 * .2 * peak ** 3 / 4
        h2, h3 = .3 * peak ** 2 / 2, .2 * peak ** 3 / 4
        for index, amplitude in enumerate((h1, h2, h3)):
            self.assertAlmostEqual(channel['harmonic_levels_dbfs'][index], 20 * math.log10(amplitude), delta=.001)
        self.assertAlmostEqual(channel['dc_linear'], .001 + .3 * peak ** 2 / 2, delta=1e-8)
        self.assertAlmostEqual(channel['thd_h2_h8_db'], 10 * math.log10((h2 ** 2 + h3 ** 2) / h1 ** 2), delta=.001)
        self.assertEqual(np.asarray(report['mean_band_power_dbfs']).shape, (29, 2))

    def test_silence_is_inconclusive_not_a_fabricated_thd(self):
        report = measure_supplement(np.zeros((252000, 2), np.float32), self.policy)
        for window in report['windows']:
            for channel in window['channels']:
                self.assertFalse(channel['h1_measurable_at_protocol_floor'])
                self.assertIsNone(channel['h1_gain_db'])
                self.assertIsNone(channel['thd_h2_h8_db'])
                self.assertEqual(channel['rms_linear'], 0)
        json.dumps(report, allow_nan=False)

    def test_explicit_delay_moves_windows_without_alignment_fit(self):
        source = supplement_fixture()
        delay = 2048
        audio = np.zeros_like(source)
        audio[delay:] = source[:-delay]
        report = measure_supplement(audio, self.policy, neutral_delay=delay)
        self.assertEqual(report['windows'][0]['observed_frames'], [40800 + delay, 60000 + delay])
        self.assertAlmostEqual(report['windows'][0]['channels'][0]['h1_gain_db'], 0, delta=2e-5)

    def test_source_prediction_identity_dc_and_invalid_inputs(self):
        for frequency in (0, 10, 220, 24000):
            row = source_small_signal(0, frequency_hz=frequency)
            self.assertEqual(row['total_gain_linear'], 1)
            self.assertEqual(row['total_gain_db'], 0)
        for drive in (0, 5, 10, 25, 50, 75, 100):
            row = source_small_signal(drive, frequency_hz=0)
            self.assertAlmostEqual(row['total_gain_linear'], 1 - drive / 100)
            json.dumps(row, allow_nan=False)
        for drive, kwargs in ((-1, {}), (101, {}), (float('nan'), {}),
                              (20, {'frequency_hz': 24001}), (20, {'sample_rate': 0}),
                              (20, {'sample_rate': 1e308})):
            with self.assertRaises(ValueError):
                source_small_signal(drive, **kwargs)

    def test_rejects_malformed_audio_bounds_levels_and_rate(self):
        good = supplement_fixture()
        for audio in (good.astype(np.float64), good[:, 0], np.full_like(good, np.nan)):
            with self.assertRaises(ValueError):
                measure_supplement(audio, self.policy)
        for first, last in ((-1, 4800), (1.5, 4800), (True, 4800), (0, 50), (0, len(good) + 1)):
            with self.assertRaises(ValueError):
                measure_220_window(good, -72, first, last, self.policy)
        with self.assertRaises(ValueError):
            measure_220_window(good, float('inf'), 40800, 60000, self.policy)
        with self.assertRaises(ValueError):
            measure_220_window(good, 1e8, 40800, 60000, self.policy)
        changed = copy.deepcopy(self.policy)
        changed['sample_rate'] = 44100
        with self.assertRaises(ValueError):
            measure_220_window(good, -72, 40800, 60000, changed)

    def test_existing_core_features_are_interpreted_without_audio(self):
        rows = []
        for level, bounds in zip((-30, -18, -6), self.policy['analysis']['D220_source_time_plateau_frames']):
            source_rms = 10 ** (level / 20) / math.sqrt(2)
            rows.append({'source_time_frames': bounds, 'observed_frames': [value + 2048 for value in bounds],
                         'rms_per_channel': [source_rms * 2, source_rms * .5],
                         'drive_harmonic_levels_dbfs': [level + 20 * math.log10(2)] + [-240] * 7})
        core = {'full': {'sample_rate': 48000}, 'windows': rows}
        before = copy.deepcopy(core)
        result = interpret_core_d220(core, self.policy)
        for row in result['windows']:
            self.assertAlmostEqual(row['channel0_h1_gain_db'], 6.020599913, delta=1e-8)
            self.assertAlmostEqual(row['rms_gain_db_per_channel'][1], -6.020599913, delta=1e-8)
        self.assertEqual(core, before)
        core['windows'][0]['source_time_frames'] = [0, 100]
        with self.assertRaises(ValueError):
            interpret_core_d220(core, self.policy)


if __name__ == '__main__':
    unittest.main()
