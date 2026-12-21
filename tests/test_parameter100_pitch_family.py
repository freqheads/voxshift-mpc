"""Prospective P100 family-policy calibration; generated math, no plugins."""
import copy
import json
from pathlib import Path
import sys
import unittest

import numpy as np
from dsp_lab.signals import normal_noise, tone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100_features import _pitch_observation
from parameter100_pitch_family import (compare_pitch_families,
                                        measure_pitch_family)

RATE = 48000
FRAMES = 19200
YIN_POLICY = {'sample_rate': RATE, 'analysis': {'yin': {
    'fmin_hz': 30, 'fmax_hz': 2200, 'threshold': .15, 'rms_floor': 1e-6}}}


def signal(partials):
    time = np.arange(FRAMES) / RATE
    mono = sum((tone(time, hz, amplitude) for hz, amplitude in partials),
               np.zeros(FRAMES))
    return np.column_stack((mono, mono)).astype(np.float32)


def calibration_cases():
    noise = normal_noise(.02, FRAMES, seed=12012)
    return {
        'harmonics_strongest_is_h6': (signal([(125,.01),(250,.03),(375,.05),(750,.2)]), 125),
        'attenuated_fundamental': (signal([(125,.004),(250,.2),(375,.15),(500,.12)]), 125),
        'absent_fundamental': (signal([(250,.2),(375,.15),(500,.12)]), 125),
        'subfloor_fundamental': (signal([(125,.00001),(250,.2),(375,.15),(500,.12)]), 125),
        'pure_even_family': (signal([(250,.2),(500,.15),(750,.12)]), 125),
        'real_subharmonic': (signal([(62.5,.01),(125,.2),(187.5,.015),(250,.15)]), 62.5),
        'retained_input_family_on_half_target': (signal([(125,.1),(250,.2),(375,.15),(500,.12)]), 62.5),
        'offgrid': (signal([(125,.2),(250,.15),(391,.2)]), 125),
        'noise': (np.column_stack((noise,noise)).astype(np.float32), 125),
        'single_sinusoid': (signal([(250,.2)]), 125),
        'silence': (np.zeros((FRAMES,2), np.float32), 125),
    }


def observe(audio, intended=None):
    pitch = _pitch_observation(audio, 0, len(audio), YIN_POLICY)
    return measure_pitch_family(audio, RATE, pitch_observation=pitch,
                                intended_frequency_hz=intended)


class PitchFamily(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audio = calibration_cases()
        cls.rows = {name: observe(audio, target)
                    for name, (audio, target) in cls.audio.items()}

    def test_strongest_partial_does_not_choose_the_family(self):
        row = self.rows['harmonics_strongest_is_h6']
        self.assertAlmostEqual(row['yin_observation']['dominant_spectral_partials'][0]['frequency_hz'],750)
        self.assertEqual(row['status'], 'supported_present_fundamental')
        self.assertAlmostEqual(row['adjudicated_fundamental_hz'],125,delta=.03)

    def test_attenuated_fundamental_remains_supported_above_prospective_floors(self):
        row = self.rows['attenuated_fundamental']
        self.assertEqual(row['status'], 'supported_present_fundamental')
        self.assertAlmostEqual(row['adjudicated_fundamental_hz'],125,delta=.03)

    def test_absent_and_subfloor_fundamental_explicitly_unresolved(self):
        for name in ('absent_fundamental', 'subfloor_fundamental'):
            row = self.rows[name]
            self.assertEqual(row['status'], 'unresolved_missing_fundamental',name)
            self.assertIsNone(row['adjudicated_fundamental_hz'])
            self.assertAlmostEqual(row['supported_primitive_family_candidates_hz'][0],125,delta=.03)

    def test_pure_even_family_supports_higher_primitive_grid(self):
        row = self.rows['pure_even_family']
        self.assertEqual(row['status'], 'supported_present_fundamental')
        self.assertAlmostEqual(row['adjudicated_fundamental_hz'],250,delta=.03)
        witness = row['intended_grid_witness']
        self.assertEqual(witness['prominent_index_gcd'],2)
        self.assertEqual(witness['status'],'nonprimitive_submultiple_grid')
        self.assertLess(witness['max_odd_harmonic_db_relative_to_strongest_grid_harmonic'],-100)

    def test_real_subharmonic_has_prominent_odd_primitive_family(self):
        row = self.rows['real_subharmonic']
        self.assertEqual(row['status'],'supported_present_fundamental')
        self.assertAlmostEqual(row['adjudicated_fundamental_hz'],62.5,delta=.03)
        witness = row['intended_grid_witness']
        self.assertEqual(witness['prominent_index_gcd'],1)
        self.assertTrue(witness['fundamental_prominent'])

    def test_target_half_grid_cannot_override_measured_input_family(self):
        name = 'retained_input_family_on_half_target'
        row = self.rows[name]
        self.assertAlmostEqual(row['adjudicated_fundamental_hz'],125,delta=.03)
        witness = row['intended_grid_witness']
        self.assertEqual(witness['prominent_index_gcd'],2)
        self.assertFalse(witness['fundamental_prominent'])
        untargeted = observe(self.audio[name][0])
        for key in ('status','adjudicated_fundamental_hz','all_yin_candidate_grids',
                    'supported_primitive_family_candidates_hz'):
            self.assertEqual(row[key],untargeted[key])

    def test_offgrid_noise_single_partial_and_silence_remain_unresolved(self):
        for name in ('offgrid','noise','single_sinusoid','silence'):
            row = self.rows[name]
            self.assertTrue(row['status'].startswith('unresolved'),name)
            self.assertIsNone(row['adjudicated_fundamental_hz'],name)

    def test_all_period_candidates_and_grid_residuals_are_retained(self):
        row = self.rows['retained_input_family_on_half_target']
        self.assertEqual(len(row['all_yin_candidate_grids']),len(row['yin_observation']['candidates']))
        self.assertGreater(len(row['all_yin_candidate_grids']),1)
        for grid,candidate in zip(row['all_yin_candidate_grids'],row['yin_observation']['candidates']):
            self.assertEqual(grid['frequency_hz'],candidate['frequency_hz'])
            self.assertEqual(len(grid['spectral_grid_residuals']),len(row['prominent_retained_spectral_peaks']))
            self.assertIn('raw_odd_minus_even_db',grid)

    def test_comparison_delta_requires_two_supported_fundamentals(self):
        ref,cand = self.rows['attenuated_fundamental'],self.rows['pure_even_family']
        result = compare_pitch_families(ref,cand)
        self.assertAlmostEqual(result['candidate_minus_reference_cents'],1200,delta=.1)
        result['reference']['policy']['analysis_ceiling_hz'] = 999
        self.assertEqual(ref['policy']['analysis_ceiling_hz'],8000)
        self.assertIsNone(compare_pitch_families(ref,self.rows['absent_fundamental'])['candidate_minus_reference_cents'])

    def test_float32_audio_and_records_are_not_modified_and_json_is_finite(self):
        audio,target = self.audio['retained_input_family_on_half_target']
        before_audio = audio.copy()
        pitch = _pitch_observation(audio,0,len(audio),YIN_POLICY)
        before_pitch = copy.deepcopy(pitch)
        row = measure_pitch_family(audio,RATE,pitch_observation=pitch,intended_frequency_hz=target)
        row['yin_observation']['candidates'][0]['frequency_hz'] = 1
        self.assertEqual(pitch,before_pitch)
        np.testing.assert_array_equal(audio,before_audio)
        for row in self.rows.values():
            json.dumps(row,allow_nan=False)

    def test_invalid_inputs_and_incompatible_comparisons_raise(self):
        audio,_ = self.audio['attenuated_fundamental']
        pitch = self.rows['attenuated_fundamental']['yin_observation']
        for samples,kw in ((np.array(0,np.float32),{}),(audio.astype(float),{}),(audio,{'start_frame':True}),
                           (audio,{'stop_frame':len(audio)+1}),(audio,{'intended_frequency_hz':float('nan')})):
            with self.assertRaises(ValueError):
                measure_pitch_family(samples,RATE,pitch_observation=pitch,**kw)
        bad = copy.deepcopy(pitch)
        bad['candidates'][0]['period_samples'] *= 2
        with self.assertRaises(ValueError):
            measure_pitch_family(audio,RATE,pitch_observation=bad)
        bad = copy.deepcopy(self.rows['attenuated_fundamental'])
        bad['sample_rate'] = 44100
        with self.assertRaises(ValueError):
            compare_pitch_families(self.rows['attenuated_fundamental'],bad)


if __name__ == '__main__':
    unittest.main()
