"""Reject misleading queue/stem evidence without rendering or reading vocals."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'comparison'))
from realtime_validation import check_capture_contract, queue_policy


class CaptureContracts(unittest.TestCase):
    def policy(self, delay=0):
        return {**queue_policy(delay), 'thresholds': {
            'wet_reconstruction_max_absolute_error': 4 * float(np.finfo(np.float32).eps),
            'output_stem_max_absolute_error': 0.,
        }}

    def metadata(self, delay=0):
        return {'latency_samples': delay, 'wet_reconstruction_max_absolute_error': 0.,
                'output_stem_max_absolute_error': 0.}

    def test_r4_capture_rejects_inherited64_queue_label(self):
        with self.assertRaisesRegex(ValueError, 'queue'):
            check_capture_contract(self.metadata(0), self.policy(64))
        check_capture_contract(self.metadata(0), self.policy(0))
        check_capture_contract(self.metadata(64), self.policy(64))

    def test_missing_or_nonfinite_stem_evidence_cannot_pass(self):
        for field in ('wet_reconstruction_max_absolute_error', 'output_stem_max_absolute_error'):
            for value in (None, float('nan'), float('inf'), -1., 1.):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    metadata = self.metadata()
                    metadata[field] = value
                    check_capture_contract(metadata, self.policy())

    def test_wet_float_rounding_bound_does_not_relax_final_output_equality(self):
        metadata = self.metadata()
        metadata['wet_reconstruction_max_absolute_error'] = self.policy()['thresholds']['wet_reconstruction_max_absolute_error']
        check_capture_contract(metadata, self.policy())
        metadata['output_stem_max_absolute_error'] = float(np.finfo(np.float32).eps)
        with self.assertRaisesRegex(ValueError, 'output_stem'):
            check_capture_contract(metadata, self.policy())

    def test_unsupported_queue_is_rejected_before_freezing(self):
        for value in (-1, 32, 2048):
            with self.subTest(value=value), self.assertRaises(ValueError):
                queue_policy(value)


if __name__ == '__main__':
    unittest.main()
