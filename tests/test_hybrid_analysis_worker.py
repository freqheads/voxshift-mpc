"""Compile and build-planning contracts for the opt-in detached YIN path."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import unittest

from dsp_lab.cpp import get_include

ROOT = Path(__file__).resolve().parents[1]
BASE = dict(VOXSHIFT_STUDIO_RENDERER=0, VOXSHIFT_GUIDED_STEREO_RENDERER=0,
            VOXSHIFT_RUNTIME_PROFILE=3, VOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1,
            VOXSHIFT_RESEARCH_CACHED_READ_SESSION=1, VOXSHIFT_RESEARCH_PITCH_BACKEND=6,
            VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1, VOXSHIFT_HYBRID_ANALYSIS_WORKER=1)


class HybridAnalysisWorkerContracts(unittest.TestCase):
    def compile(self, overrides):
        values = dict(BASE, **overrides)
        command = [*shlex.split(os.environ.get('CXX', 'c++')), '-std=c++17', '-fsyntax-only',
                   *['-D' + key + '=' + str(value) for key, value in values.items()],
                   '-I' + str(ROOT / 'plugins/VoxShift/src'), '-I' + str(ROOT / 'framework'),
                   '-I' + str(get_include()), '-x', 'c++', '-']
        return subprocess.run(command, input='#include "VoxShiftRenderer.h"\n',
                              capture_output=True, text=True, timeout=60)

    def test_supported_and_rejected_compositions(self):
        supported = self.compile({})
        self.assertEqual(supported.returncode, 0, supported.stderr)
        for override, message in (
            ({'VOXSHIFT_HYBRID_ANALYSIS_WORKER': 2}, 'Hybrid_analysis_worker_requires_0_or_1'),
            ({'VOXSHIFT_STUDIO_RENDERER': 1}, 'Hybrid analysis requires the common rolling renderer'),
            ({'VOXSHIFT_GUIDED_STEREO_RENDERER': 1}, 'Hybrid analysis requires the common rolling renderer'),
            ({'VOXSHIFT_RESEARCH_PITCH_BACKEND': 5}, 'Hybrid_analysis_requires_profile3_and_blocked_pitch_backend6')):
            with self.subTest(override=override):
                result = self.compile(override)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)

    def test_build_request_and_guard_do_not_generate_or_build(self):
        command = [sys.executable, str(ROOT / 'BUILD_VOXSHIFT.py'), '--print-build-policy']
        original = json.loads(subprocess.check_output(command, text=True))
        self.assertFalse(original['hybrid_analysis_worker'])
        self.assertEqual(original['requested_definitions'], [])
        result = subprocess.run(command + ['--hybrid-analysis-worker'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        request = json.loads(subprocess.check_output(command + ['--hybrid-analysis-worker', '--renderer', 'rolling',
            '--runtime-profile', 'paired-session'], text=True))
        self.assertIn('VOXSHIFT_HYBRID_ANALYSIS_WORKER=1', request['requested_definitions'])
        self.assertIn('VOXSHIFT_RESEARCH_PITCH_BACKEND=6', request['requested_definitions'])
        self.assertFalse(request['compiled_policy_verified'])


if __name__ == '__main__':
    unittest.main()
