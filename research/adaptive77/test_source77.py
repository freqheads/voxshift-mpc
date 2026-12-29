"""Source derivation and bounded-policy controls; no compiler or DSP execution."""
import importlib.util
from pathlib import Path
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('source77', HERE/'source77.py')
source77 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(source77)


class Source77Controls(unittest.TestCase):
    def test_generated_source_is_current(self):
        self.assertEqual((HERE/'src/AdaptiveVoiceTracker.h').read_text(), source77.build())

    def test_nested_grid_has_same_endpoints_and_contains_old_pairs(self):
        for window in (704, 768):
            old = [8 + i * (window - 9 - 8) // 31 for i in range(32)]
            nested = []
            for i, age in enumerate(old):
                nested.append(age)
                if i + 1 < len(old):
                    nested.append((age + old[i+1]) // 2)
            self.assertEqual(len(nested), 63)
            self.assertEqual(len(set(nested)), 63)
            self.assertEqual(nested[::2], old)
            self.assertEqual((nested[0], nested[-1]), (old[0], old[-1]))

    def test_changed_baseline_is_rejected_before_generation(self):
        with mock.patch.object(source77, 'BASE_SHA', '0'*64):
            with self.assertRaisesRegex(ValueError, 'sealed tracker75 source changed'):
                source77.build()


if __name__ == '__main__':
    unittest.main()
