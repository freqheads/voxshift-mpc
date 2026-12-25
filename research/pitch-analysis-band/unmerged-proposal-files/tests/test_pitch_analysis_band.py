"""Actual detector rolloffs and full-band rolling audio; bounded synthetic input."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import unittest

from dsp_lab.cpp import compare_programs, get_include

ROOT = Path(__file__).resolve().parents[1]
RATES = {8000, 22050, 32000, 44100, 48000, 96000, 192000}


@unittest.skipUnless(shutil.which(os.environ.get('CXX', 'c++')), 'C++17 compiler unavailable')
class PitchAnalysisBand(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location(
            'pitch_band_runtime_build', ROOT / 'plugins/VoxShift/scripts/runtime_build.py')
        runtime_build = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runtime_build)
        request = runtime_build.select('paired-session', 'rolling', explicit=True)
        runtime_build.check_installed(request, ROOT)
        flags = ['-std=c++17', '-O2', '-Wall', '-Wextra', '-pedantic',
                 '-DVOXSHIFT_STUDIO_RENDERER=0', '-DVOXSHIFT_GUIDED_STEREO_RENDERER=0',
                 '-DVOXSHIFT_REALTIME_TEST_ACCESS=1']
        flags += ['-D' + value for value in runtime_build.definitions(request)]
        if platform.system() == 'Darwin':
            sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
            flags += ['-isystem', str(sdk / 'usr/include/c++/v1')]
        headers = ROOT / 'plugins/VoxShift/src'
        try:
            cls.comparison = compare_programs(
                ROOT / 'tests/pitch_analysis_band_probe.cpp',
                [headers, get_include()], [headers, get_include()],
                compiler=os.environ.get('CXX', 'c++'),
                flags=flags + ['-DVOXSHIFT_TEST_BLOCK=1'],
                candidate_flags=flags + ['-DVOXSHIFT_TEST_BLOCK=128'], timeout=180)
        except subprocess.CalledProcessError as error:
            stderr = error.stderr.decode(errors='replace') if isinstance(error.stderr, bytes) else error.stderr
            raise AssertionError(stderr or str(error)) from error
        cls.records = [[json.loads(line) for line in variant['stderr'].splitlines()]
                       for variant in cls.comparison['variants']]

    def test_actual_filter_rolloffs_and_low_rate_clamp(self):
        for records in self.records:
            rows = [row for row in records if row['kind'] == 'response']
            self.assertEqual(len(rows), len(RATES) * 3)
            self.assertEqual({row['rate'] for row in rows}, RATES)
            for row in rows:
                with self.subTest(rate=row['rate'], chain=row['chain']):
                    self.assertEqual(row['low_hz'], 70)
                    self.assertEqual(row['upper_hz'], min(15000, row['rate'] * .475))
                    self.assertGreaterEqual(row['low_db'], -3.2)
                    self.assertLessEqual(row['low_db'], -2.8)
                    self.assertGreaterEqual(row['upper_db'], -3.2)
                    self.assertLessEqual(row['upper_db'], -2.8)
                    self.assertLess(abs(row['mid_db']), .1)
                    self.assertLess(row['below_db'], -20)
                    self.assertGreater(row['below_db'], -80)
                    self.assertLess(row['above_db'], -3.8)
                    self.assertGreater(row['above_db'], -80)

    def test_real_tick_history_stereo_lifecycle_and_sanitation(self):
        for records in self.records:
            summary = records[-1]
            self.assertEqual(summary['kind'], 'summary')
            self.assertTrue(summary['passed'], summary)
            self.assertEqual(summary['failures'], 0)
            self.assertGreater(summary['checks'], 100000)
            self.assertEqual((summary['search_min_hz'], summary['search_max_hz'], summary['render_min_hz']),
                             (65, 1000, 110))
            rows = [row for row in records if row['kind'] == 'fullband']
            self.assertEqual({row['rate'] for row in rows}, RATES)
            self.assertTrue(all(row['low_hz'] == 40 and row['paths'] == 3 and row['repetitions'] == 3
                                for row in rows))
            self.assertTrue(all(row['high_hz'] == 18000 for row in rows if row['rate'] > 36000))

    def test_one_and_128_tick_groupings_are_identical(self):
        self.assertTrue(self.comparison['equal'], self.comparison)
        self.assertIsNone(self.comparison['first_differing_byte'])
        self.assertGreater(self.comparison['variants'][0]['bytes'], 0)


if __name__ == '__main__':
    unittest.main()
