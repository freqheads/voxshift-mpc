"""Synthetic fixture/estimator policy checks; no plugin renders or private data."""
import unittest

import numpy as np

import native75 as gate


class Native75PolicyTests(unittest.TestCase):
    def test_static_fixture_retains_duration_levels_silence_and_channel_policy(self):
        for f0 in gate.FREQUENCIES:
            source=gate.profile(f0)
            self.assertEqual(source.shape,(204000,2))
            self.assertEqual(source.dtype,np.float32)
            self.assertTrue(np.array_equal(source[:,0],source[:,1]))
            self.assertFalse(np.any(source[:12000]))
            self.assertFalse(np.any(source[156000:]))
            self.assertAlmostEqual(20*np.log10(np.sqrt(np.mean(source[48000:144000,0].astype(float)**2))),-18,places=5)

    def test_envelope_estimator_finds_signed_shift_and_rejects_sparse_confidence(self):
        frequencies=np.arange(2,65)*125.
        for shift in (-12,-6,0,6):
            levels=20*np.log10(gate.envelope(frequencies/2**(shift/12)))-12.
            result=gate.shape_measure(frequencies,levels)
            self.assertTrue(result['confidence_pass'])
            self.assertAlmostEqual(result['shift_st'],shift,places=5)
            self.assertLess(result['shape_rms_db'],1e-10)
            self.assertEqual(len(result['loss_curve_db2']),3601)
        # Retain the approved conservative confidence failure even for a
        # mathematically exact high-up shape; it is inconclusive, not wrong DSP.
        result=gate.shape_measure(frequencies,20*np.log10(gate.envelope(frequencies/2))-12.)
        self.assertAlmostEqual(result['shift_st'],12,places=5)
        self.assertGreater(result['near_optimal_width_st'],1.)
        self.assertFalse(result['confidence_pass'])
        result=gate.shape_measure(frequencies[:4],np.full(4,-30.))
        self.assertFalse(result['confidence_pass'])

    def test_broad_audio_search_does_not_replace_wrong_pitch_with_expected(self):
        source=np.zeros((204000,2),np.float32)
        time=np.arange(144000)/48000
        source[12000:156000]=(.1*np.sin(2*np.pi*375*time))[:,None]
        result=gate.measure_audio(source,500,0,0)
        self.assertAlmostEqual(result['yin']['frequency_hz'],375,delta=.1)
        self.assertFalse(result['selected_f0_pitch_gate'])
        self.assertLess(result['selected_f0_error_cents'],-400)
        self.assertTrue(result['time']['same_duration'])
        self.assertEqual(result['time']['output_seconds'],4.25)
        self.assertIn('unavailable',result['time']['source_cursor_increment'])

    def test_policy_is_detached_from_control_defaults(self):
        declared=gate.policy()
        declared['controls']['Pitch']=12
        self.assertEqual(gate.DEFAULTS['Pitch'],0)

    def test_complete_matrix_is_mandatory_and_sparse_shape_inputs_fail(self):
        with self.assertRaises(ValueError):gate.aggregate([])
        with self.assertRaises(ValueError):gate.shape_measure([250,125],[0,0])
        with self.assertRaises(ValueError):gate.shape_measure([125,250],[0,np.nan])
        with self.assertRaises(ValueError):gate.profile(187.5)


if __name__=='__main__':unittest.main()
