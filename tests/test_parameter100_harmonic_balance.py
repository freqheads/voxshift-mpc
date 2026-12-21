"""Prospective Drive balance/phase checks on mathematics, never plugin output."""
import copy
import json
import math
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100_features import fixture, measure_audio
from parameter100_harmonic_balance import (compare_d220_balance,
    interpret_d220_balance, measure_d220_relative_phase)

POLICY = json.loads((ROOT / 'evidence/parameter-100/protocol-v2.json').read_text())


def records(levels=None, delay=0):
    levels = [-18, -38, -43] + [-240] * 5 if levels is None else levels
    return {'full': {'sample_rate': 48000}, 'windows': [
        {'source_time_frames': list(bounds),
         'observed_frames': [n + delay for n in bounds],
         'drive_harmonic_levels_dbfs': list(levels),
         'rms_per_channel': [.1, .1],
         'band_mean_power_dbfs': [[-40., -40.] for _ in range(29)]}
        for bounds in POLICY['analysis']['D220_source_time_plateau_frames']]}


def generated_harmonics(phases=(.43, -.7, 2.4), delay=0, scale=1):
    time = np.arange(204000) / 48000
    signal = sum(amplitude * np.cos(2 * np.pi * 220 * n * time + phase)
                 for n, (amplitude, phase) in enumerate(zip((.2, .02, .01), phases), 1))
    if delay:
        signal[delay:] = signal[:-delay].copy()
        signal[:delay] = 0
    return np.column_stack((signal, signal)).astype(np.float32) * np.float32(scale)


class HarmonicBalance(unittest.TestCase):
    def test_existing_magnitudes_give_known_h2_h3_and_even_odd_balance(self):
        row = interpret_d220_balance(records(), POLICY)['windows'][0]
        self.assertEqual(row['raw_h2_minus_h3_db'], 5)
        self.assertAlmostEqual(row['raw_even_minus_odd_db'], 5)
        self.assertEqual(row['prominent_even_harmonics'], [2])
        self.assertEqual(row['prominent_odd_harmonics'], [3])
        self.assertEqual(row['h2_h3_balance_status'], 'descriptive_both_prominent')

    def test_groups_sum_h2_h8_and_exclude_h1_dc(self):
        amplitudes = [.8, .02, .03, .04, .05, .06, .07, .08]
        source = records([20 * math.log10(x) for x in amplitudes])
        row = interpret_d220_balance(source, POLICY)['windows'][0]
        even, odd = sum(x*x/2 for x in amplitudes[1::2]), sum(x*x/2 for x in amplitudes[2::2])
        self.assertAlmostEqual(row['raw_even_h2_h8_mean_square'], even)
        self.assertAlmostEqual(row['raw_odd_h3_h7_mean_square'], odd)
        self.assertAlmostEqual(row['raw_even_minus_odd_db'], 10 * math.log10(even/odd))

    def test_unilateral_magnitudes_remain_in_union(self):
        ref, cand = records(), records([-18, -100, -38] + [-240]*5)
        result = compare_d220_balance(ref, cand, POLICY)
        row = result['magnitude_comparison']['windows'][0]
        self.assertTrue(row['harmonics'][0]['reference_only_prominent'])
        self.assertTrue(row['harmonics'][0]['union_prominent'])
        self.assertLess(result['windows'][0]['raw_even_mean_square_delta'], 0)
        self.assertGreater(result['windows'][0]['raw_odd_mean_square_delta'], 0)

    def test_known_complex_phases_and_400ms_88cycle_windows(self):
        audio = generated_harmonics()
        before = audio.copy()
        result = measure_d220_relative_phase(audio, POLICY)
        expected = [math.degrees(-.7 - 2*.43), math.degrees(2.4 - 3*.43)]
        for row in result['windows']:
            self.assertEqual(row['cycles_in_window'], 88)
            self.assertEqual(row['observed_frames'][1] - row['observed_frames'][0], 19200)
            for actual, target in zip(row['raw_relative_phase_h2_h3_degrees'], expected):
                self.assertAlmostEqual(actual, target, delta=1e-5)
            for component, amplitude, phase in zip(row['complex_peak_amplitudes_h1_h3'], (.2, .02, .01), (.43, -.7, 2.4)):
                self.assertAlmostEqual(component['real'], amplitude*math.cos(phase), delta=1e-8)
                self.assertAlmostEqual(component['imag'], amplitude*math.sin(phase), delta=1e-8)
        np.testing.assert_array_equal(audio, before)
        json.dumps(result, allow_nan=False)

    def test_absolute_phase_and_neutral_delay_are_explicit(self):
        delay = 1234
        ref = measure_d220_relative_phase(generated_harmonics(), POLICY)
        cand = measure_d220_relative_phase(generated_harmonics(delay=delay), POLICY, neutral_delay=delay)
        for a, b in zip(ref['windows'], cand['windows']):
            self.assertEqual(b['observed_frames'], [n+delay for n in a['observed_frames']])
            for left, right in zip(a['raw_relative_phase_h2_h3_degrees'], b['raw_relative_phase_h2_h3_degrees']):
                self.assertAlmostEqual(left, right, delta=1e-5)
            self.assertGreater(abs(a['complex_peak_amplitudes_h1_h3'][0]['real'] - b['complex_peak_amplitudes_h1_h3'][0]['real']), .01)
        result = compare_d220_balance(records(), records(delay=delay), POLICY,
                                      reference_phase=ref, candidate_phase=cand)
        self.assertTrue(result['windows'][0]['phase'][0]['jointly_prominent'])

    def test_positive_gain_retains_phase_without_gain_fit(self):
        a = measure_d220_relative_phase(generated_harmonics(), POLICY)
        b = measure_d220_relative_phase(generated_harmonics(scale=2), POLICY)
        for left, right in zip(a['windows'], b['windows']):
            self.assertEqual(left['raw_relative_phase_h2_h3_degrees'], right['raw_relative_phase_h2_h3_degrees'])
            self.assertEqual(2*left['complex_peak_amplitudes_h1_h3'][0]['real'], right['complex_peak_amplitudes_h1_h3'][0]['real'])

    def test_polarity_is_not_fitted_away(self):
        a = measure_d220_relative_phase(generated_harmonics(), POLICY)
        b = measure_d220_relative_phase(generated_harmonics(scale=-1), POLICY)
        row = compare_d220_balance(records(), records(), POLICY,
                                  reference_phase=a, candidate_phase=b)['windows'][0]
        self.assertAlmostEqual(abs(row['phase'][0]['raw_delta_degrees']), 180)
        self.assertAlmostEqual(row['phase'][1]['raw_delta_degrees'], 0)

    def test_phase_requires_joint_prominence_but_keeps_raw_complex_observation(self):
        phase = measure_d220_relative_phase(generated_harmonics(), POLICY)
        result = compare_d220_balance(records(), records([-18, -100, -43]+[-240]*5), POLICY,
                                      reference_phase=phase, candidate_phase=phase)
        h2, h3 = result['windows'][0]['phase']
        self.assertFalse(h2['jointly_prominent'])
        self.assertIsNone(h2['qualified_descriptive_delta_degrees'])
        self.assertEqual(h2['raw_delta_degrees'], 0)
        self.assertTrue(h3['jointly_prominent'])
        self.assertIsNotNone(result['candidate_phase']['windows'][0]['complex_peak_amplitudes_h1_h3'][1])

    def test_absolute_and_relative_floor_boundaries_are_inclusive(self):
        phase = measure_d220_relative_phase(generated_harmonics(), POLICY)
        for levels, expected in (([-40,-80,-80]+[-240]*5, True),
                                 ([-40,-80.001,-80]+[-240]*5, False),
                                 ([-18,-58.001,-43]+[-240]*5, False),
                                 ([-90,-50,-50]+[-240]*5, False)):
            row = compare_d220_balance(records(levels), records(levels), POLICY,
                                       reference_phase=phase, candidate_phase=phase)['windows'][0]
            self.assertEqual(row['phase'][0]['jointly_prominent'], expected)

    def test_circular_delta_crosses_wrap_boundary_by_two_degrees(self):
        left = measure_d220_relative_phase(generated_harmonics(phases=(.43, math.radians(179)+.86, 2.4)), POLICY)
        right = measure_d220_relative_phase(generated_harmonics(phases=(.43, math.radians(-179)+.86, 2.4)), POLICY)
        row = compare_d220_balance(records(), records(), POLICY,
                                  reference_phase=left, candidate_phase=right)['windows'][0]
        self.assertAlmostEqual(row['phase'][0]['raw_delta_degrees'], 2, delta=1e-5)

    def test_silence_weak_fundamental_and_zero_components_are_inconclusive(self):
        phase = measure_d220_relative_phase(np.zeros((204000,2), np.float32), POLICY)
        self.assertEqual(phase['windows'][0]['raw_relative_phase_h2_h3_degrees'], [None, None])
        result = compare_d220_balance(records([-240]*8), records([-240]*8), POLICY,
                                      reference_phase=phase, candidate_phase=phase)
        self.assertIsNone(result['windows'][0]['phase'][0]['raw_delta_degrees'])
        self.assertIn('inconclusive', result['windows'][0]['reference_balance']['even_odd_balance_status'])
        json.dumps(result, allow_nan=False)

    def test_polynomial_sine_has_analytic_harmonics_balance_and_relative_phase(self):
        source, _ = fixture('D220', POLICY)
        signal = (.8*source + .3*source**2 + .2*source**3 + .001).astype(np.float32)
        core = measure_audio(signal, 'D220', POLICY)
        phase = measure_d220_relative_phase(signal, POLICY)
        result = interpret_d220_balance(core, POLICY)
        for row, observation, level in zip(result['windows'], phase['windows'], (-30,-18,-6)):
            peak = 10**(level/20)
            h2, h3 = .3*peak**2/2, .2*peak**3/4
            self.assertAlmostEqual(row['raw_h2_minus_h3_db'], 20*math.log10(h2/h3), delta=.04)
            for angle in observation['raw_relative_phase_h2_h3_degrees']:
                self.assertAlmostEqual(angle, 0, delta=.1)

    def test_inputs_remain_unchanged_and_outputs_are_detached(self):
        core = records()
        phase = measure_d220_relative_phase(generated_harmonics(), POLICY)
        before_core, before_phase = copy.deepcopy(core), copy.deepcopy(phase)
        result = compare_d220_balance(core, core, POLICY, reference_phase=phase, candidate_phase=phase)
        result['reference_phase']['windows'][0]['observed_frames'][0] = 99
        result['magnitude_comparison']['reference']['windows'][0]['channel0_harmonic_levels_dbfs'][0] = 99
        self.assertEqual(core, before_core)
        self.assertEqual(phase, before_phase)

    def test_rejects_invalid_phase_audio_delay_and_mismatched_windows(self):
        for audio, delay in ((np.zeros((204000,2)),0),
                             (np.zeros((10,2),np.float32),0),
                             (generated_harmonics(),True),
                             (generated_harmonics(),-1),
                             (generated_harmonics(),60000)):
            with self.assertRaises(ValueError):
                measure_d220_relative_phase(audio, POLICY, neutral_delay=delay)
        audio = generated_harmonics()
        audio[0,0] = np.nan
        with self.assertRaises(ValueError):
            measure_d220_relative_phase(audio, POLICY)
        phase = measure_d220_relative_phase(generated_harmonics(), POLICY)
        with self.assertRaises(ValueError):
            compare_d220_balance(records(), records(), POLICY, reference_phase=phase)
        phase['windows'][0]['observed_frames'][0] += 1
        with self.assertRaises(ValueError):
            compare_d220_balance(records(), records(), POLICY, reference_phase=phase, candidate_phase=phase)
        phase = measure_d220_relative_phase(generated_harmonics(), POLICY)
        phase['windows'][0]['complex_peak_amplitudes_h1_h3'][0]['real'] = float('nan')
        with self.assertRaises(ValueError):
            compare_d220_balance(records(), records(), POLICY, reference_phase=phase, candidate_phase=phase)


if __name__ == '__main__':
    unittest.main(verbosity=2)
