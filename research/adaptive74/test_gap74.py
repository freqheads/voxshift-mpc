"""Authored interval controls for the prospective truth-masked quality gate."""
from pathlib import Path
import importlib.util
import sys
import unittest

import numpy as np

PATH = Path(__file__).resolve().with_name('qualify74.py')
SPEC = importlib.util.spec_from_file_location('test74_qualification_policy', PATH)
POLICY = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = POLICY
SPEC.loader.exec_module(POLICY)


class TruthActiveGaps(unittest.TestCase):
    def summarize(self, available, truth, body=None):
        return POLICY.truth_active_gaps(available,truth,
            dict(frames=len(truth),body_frames=len(truth) if body is None else body,rate=1000))

    def test_cold_prefix_is_separate(self):
        row = self.summarize([0,0,1,1,0,1],[110]*6)
        self.assertEqual(row['cold_prefix_truth_active_unavailable_frames'],2)
        self.assertEqual((row['gap_total_frames'],row['gap_maximum_frames'],row['gap_runs']),(1,1,1))

    def test_internal_silence_excludes_and_splits_runs(self):
        row = self.summarize([1,0,0,0,0,0,1],[110,110,110,0,220,220,220])
        self.assertEqual((row['gap_total_frames'],row['gap_maximum_frames'],row['gap_runs']),(4,2,2))
        self.assertEqual(row['first12_gap_intervals'],[dict(start=1,stop=3),dict(start=4,stop=6)])

    def test_silence_release_is_not_a_quality_gap(self):
        row = self.summarize([1,1,0,0,1,1],[110,110,0,0,220,220])
        self.assertEqual((row['gap_total_frames'],row['gap_runs']),(0,0))

    def test_never_acquired_is_cold_and_unavailability_stays_visible(self):
        row = self.summarize([0]*6,[110,110,0,220,220,0])
        self.assertTrue(row['never_acquired'])
        self.assertIsNone(row['first_available_frame'])
        self.assertEqual((row['body_truth_active_unavailable_frames'],row['cold_prefix_truth_active_unavailable_frames']),(4,4))
        self.assertEqual((row['gap_total_frames'],row['gap_maximum_frames']),(0,0))

    def test_body_end_clips_a_gap_even_if_tail_truth_is_positive(self):
        row = self.summarize([1,0,0,0,0],[110]*5,body=3)
        self.assertEqual((row['gap_total_frames'],row['gap_maximum_frames']),(2,2))
        self.assertEqual(row['first12_gap_intervals'],[dict(start=1,stop=3)])

    def test_truth_inactive_transport_has_no_false_gap(self):
        row = self.summarize([0,1,0,0],[0]*4)
        self.assertEqual((row['body_truth_active_frames'],row['gap_total_frames']),(0,0))


if __name__ == '__main__':
    unittest.main()
