"""Boundary checks for VoxShift's sparse pitch-diagnostic evidence adapter."""
from pathlib import Path
import sys
import unittest

import numpy as np
from dsp_lab.workspace import audio_workspace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'comparison'))
from pitch_guard_vocals import trace_summary


class NaturalTraceEvidence(unittest.TestCase):
    def write_trace(self, directory, times):
        rows = np.zeros((len(times), 32), dtype=np.float64)
        rows[:, 0] = times
        path = directory / 'control-trace.f64'
        return path, rows

    def test_body_boundaries_clip_both_crossing_intervals(self):
        # Body is [100,600). Voicing crosses both edges; trust fills its middle.
        with audio_workspace() as scratch:
            path, rows = self.write_trace(scratch, [0, 90, 110, 590, 620, 1599])
            rows[[1, 3], 21] = 1
            rows[2, 22] = 1
            rows.tofile(path)
            result = trace_summary(path, 1000, 1600)
        self.assertEqual(result['body_frames'], 500)
        self.assertEqual(result['voiced_frames'], 20)
        self.assertEqual(result['trusted_frames'], 480)
        self.assertEqual(result['voiced_body_fraction'], .04)
        self.assertEqual(result['trusted_body_fraction'], .96)

    def test_invalid_event_clocks_do_not_generate_coverage(self):
        for times in ([1, 100, 1599], [0, 100, 100], [0, 90, 1600], [0, 90.5, 1599]):
            with self.subTest(times=times), audio_workspace() as scratch:
                path, rows = self.write_trace(scratch, times)
                rows.tofile(path)
                with self.assertRaises(ValueError):
                    trace_summary(path, 1000, 1600)


if __name__ == '__main__':
    unittest.main()
