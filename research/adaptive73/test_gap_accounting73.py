"""Authored interval checks of evidence-gap accounting, not DSP tests."""
from pathlib import Path
import importlib.util
import unittest

import numpy as np

SPEC = importlib.util.spec_from_file_location('gap_accounting73',Path(__file__).with_name('diagnose73.py'))
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class GapAccounting(unittest.TestCase):
    def test_closed_and_censored_runs(self):
        result = MODULE.confirmation_gaps(np.array([0,0,1,1,0,0,1,0,0,0],dtype=bool),1000,8)
        self.assertEqual(result['cold_unconfirmed_prefix_frames'],2)
        self.assertEqual(result['gap_runs_after_prior_availability'],2)
        self.assertEqual(result['runs_right_censored_at_transport_end'],1)
        whole = result['partitions']['whole_transport']
        self.assertEqual(whole['gap_total_frames'],5)
        self.assertEqual(whole['gap_maximum_frames'],3)
        self.assertEqual(result['partitions']['active_body']['gap_total_frames'],3)
        tail = result['partitions']['appended_tail_and_framing']
        self.assertEqual(tail['gap_total_frames'],2)
        self.assertEqual(tail['gap_runs_overlapping_here'],1)
        self.assertEqual(tail['gap_runs_started_here'],0)

    def test_gap_crossing_body_boundary(self):
        result = MODULE.confirmation_gaps(np.array([0,0,1,1,0,0,0,1,1,0],dtype=bool),1000,6)
        body = result['partitions']['active_body']
        tail = result['partitions']['appended_tail_and_framing']
        self.assertEqual(body['gap_total_frames'],2)
        self.assertEqual(body['runs_continuing_past_partition_end'],1)
        self.assertEqual(tail['gap_runs_overlapping_here'],2)
        self.assertEqual(tail['gap_runs_started_here'],1)
        self.assertEqual(tail['gap_total_frames'],2)

    def test_no_acquisition_is_not_a_zero_gap_pass(self):
        result = MODULE.confirmation_gaps(np.zeros(10,dtype=bool),1000,6)
        self.assertTrue(result['never_acquired'])
        self.assertIsNone(result['first_available_frame'])
        self.assertEqual(result['cold_unconfirmed_prefix_frames'],10)
        self.assertEqual(result['gap_runs_after_prior_availability'],0)
        self.assertFalse(result['quality_acceptance'])

    def test_continuously_available(self):
        result = MODULE.confirmation_gaps(np.ones(10,dtype=bool),1000,6)
        self.assertFalse(result['never_acquired'])
        self.assertEqual(result['first_available_frame'],0)
        self.assertEqual(result['cold_unconfirmed_prefix_frames'],0)
        self.assertEqual(result['gap_runs_after_prior_availability'],0)


if __name__ == '__main__':
    unittest.main()
