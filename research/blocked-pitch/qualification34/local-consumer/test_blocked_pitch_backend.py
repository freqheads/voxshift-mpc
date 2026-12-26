"""Compile guards for the optional blocked rolling pitch tracker."""
import os
import shutil
import unittest

from dsp_lab.cpp import get_include
from test_fft_pitch_backend import BASE, FftPitchBackendCompileGuards


@unittest.skipUnless(shutil.which(os.environ.get('CXX', 'c++')), 'C++17 compiler unavailable')
class BlockedPitchBackendCompileGuards(unittest.TestCase):
    compile = FftPitchBackendCompileGuards.compile

    def require_api(self):
        if not (get_include() / 'dsp_lab/runtime_blocked_yin.hpp').is_file():
            self.skipTest('The explicit published DSP Lab blocked YIN API is required')

    def definitions(self):
        return dict(BASE, VOXSHIFT_RESEARCH_PITCH_BACKEND=6,
                    VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1,
                    VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT=1)

    def test_supported_common_renderer_and_exact_shared_type(self):
        self.require_api()
        source = '''#include "VoxShiftRenderer.h"
#include <type_traits>
using Tracker = vox::runtime_policy::PitchTracker;
static_assert(std::is_same<Tracker,
    dsp_lab::runtime::experimental::BlockedRollingYin8>::value,
    "selector6 must select the distinct blocked class");
static_assert(Tracker::blockSize == 8, "eight-sample update grid");
static_assert(!Tracker::preservesAccumulatorSequence,
    "blocked accumulation is intentionally nonexact");
#if defined(__aarch64__)
static_assert(Tracker::compiledLaneCount() == 4, "AArch64 lane count");
#else
static_assert(Tracker::compiledLaneCount() == 1, "scalar lane count");
#endif
static_assert(std::is_same<voxshift_detail::SelectedEngine,
    vox::RealtimeEngine>::value, "common rolling renderer");
int main() { return sizeof(voxshift_detail::SelectedEngine) == 0; }
'''
        result = self.compile(self.definitions(), source)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_incompatible_compositions_reject_at_the_public_entry(self):
        self.require_api()
        cases = [
            ({'VOXSHIFT_STUDIO_RENDERER': 1},
             'Candidate_runtime_profile_requires_common_tracker_rolling_renderer'),
            ({'VOXSHIFT_GUIDED_STEREO_RENDERER': 1},
             'Candidate_runtime_profile_requires_common_tracker_rolling_renderer'),
            ({'VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP': 0},
             'Experimental_blocked8_requires_startup1_caller_composition'),
            ({'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT': 0},
             'Research_pitch_backend_requires_paired_real_FFT_1_and_cached_read_session_1'),
            ({'VOXSHIFT_RESEARCH_CACHED_READ_SESSION': 0},
             'Research_pitch_backend_requires_paired_real_FFT_1_and_cached_read_session_1'),
            ({'VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION': 1},
             'Research_pitch_backend_requires_ordinary_cache0_or_Estrin_power2'),
            ({'VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR': 1},
             'Research_pitch_backend_requires_other_research_paths_0_until_separately_qualified'),
        ]
        cases += [({'VOXSHIFT_RUNTIME_PROFILE': profile},
                   'Research_pitch_backend_requires_profile3_doubleFma')
                  for profile in (0, 1, 2, 4)]
        for override, message in cases:
            with self.subTest(override=override):
                result = self.compile(dict(self.definitions(), **override),
                                      '#include "VoxShiftRenderer.h"\n')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
