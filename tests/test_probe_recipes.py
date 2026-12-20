"""VoxShift-specific fixture contracts remain with its comparison harness."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'comparison'))
import probe_recipes


class ComparisonProbeRecipes(unittest.TestCase):
    def test_selected_inputs_keep_rate_duration_and_stereo_contract(self):
        self.assertEqual(probe_recipes.SR, 48000)
        for name in ('tone_250_-12', 'burst', 'stereo'):
            audio = probe_recipes.probe(name)
            self.assertEqual(audio.shape, (144000, 2))
            self.assertEqual(audio.dtype, np.float32)
            self.assertTrue(np.isfinite(audio).all())
        stereo = probe_recipes.probe('stereo')
        self.assertFalse(np.array_equal(stereo[:, 0], stereo[:, 1]))

    def test_burst_gate_is_silent_outside_its_original_windows(self):
        audio = probe_recipes.probe('burst')
        np.testing.assert_array_equal(audio[4800:24000], 0)
        self.assertGreater(float(np.max(np.abs(audio[:3840]))), .1)
        with self.assertRaises(ValueError): probe_recipes.probe('not-a-fixture')


if __name__ == '__main__': unittest.main()
