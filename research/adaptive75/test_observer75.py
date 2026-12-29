"""Source-generation contracts; no C++ compilation or DSP execution."""
from pathlib import Path
import importlib.util
import sys
import unittest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('observer75_source_contract', HERE/'observer75.py')
ADAPTER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = ADAPTER
SPEC.loader.exec_module(ADAPTER)


class GuardObserverSource(unittest.TestCase):
    def test_generated_source_matches_reviewable_adapter(self):
        self.assertEqual((HERE/'probe75.cpp').read_text(), ADAPTER.build())

    def test_original_field_expressions_remain_literal(self):
        before = ADAPTER.BASE.read_text().split('void observe(',1)[1].split('void writeCounts(',1)[0]
        after = ADAPTER.build().split('void observe(',1)[1].split('void writeCounts(',1)[0]
        self.assertEqual(before, after)

    def test_json_literal_escapes_and_null_policy_are_preserved(self):
        source = ADAPTER.build()
        self.assertIn(r'<<"{\"frame\":"', source)
        self.assertIn(r'out<<"}\n";return true;', source)
        self.assertIn(r'<<",\"guard_schema\":\"voxshift-adaptive75-metadata-v1\"', source)
        self.assertIn('if(std::isfinite(value))out<<value;else out<<"null";', source)
        self.assertIn(r"<<'\n';", source)
        self.assertNotIn('<<"{"frame":', source)
        self.assertNotIn('out<<"}n"', source)

    def test_all_guard_counter_names_are_unique(self):
        self.assertEqual(len(ADAPTER.NAMES), 12)
        self.assertEqual(len(set(ADAPTER.NAMES)), 12)


if __name__ == '__main__':
    unittest.main()
