"""Compile-only consumer guards; backends3/4/5 require matching shared27/29/30 APIs.

Uses the selected interpreter's DSP Lab headers and the caller's coherent
compiler. Audio, wrapper, device and callback qualification are separate.
"""
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import unittest

from dsp_lab.cpp import get_include

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'plugins/VoxShift/src'
BASE = {
    'VOXSHIFT_STUDIO_RENDERER': 0,
    'VOXSHIFT_GUIDED_STEREO_RENDERER': 0,
    'VOXSHIFT_RUNTIME_PROFILE': 3,
    'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT': 1,
    'VOXSHIFT_RESEARCH_CACHED_READ_SESSION': 1,
    'VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION': 2,
    'VOXSHIFT_RESEARCH_PITCH_BACKEND': 3,
    'VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP': 0,
    'VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR': 0,
}


@unittest.skipUnless(shutil.which(os.environ.get('CXX', 'c++')), 'C++17 compiler unavailable')
class FftPitchBackendCompileGuards(unittest.TestCase):
    def compile(self, definitions, source):
        command = [os.environ.get('CXX', 'c++'), '-std=c++17', '-O2', '-Wall', '-Wextra',
                   '-Werror', '-pedantic', *shlex.split(os.environ.get('CXXFLAGS', '')),
                   '-I' + str(SOURCE), '-I' + str(get_include()),
                   *['-D' + key + '=' + str(value) for key, value in definitions.items()],
                   '-fsyntax-only', '-x', 'c++', '-']
        return subprocess.run(command, input=source, capture_output=True, text=True, timeout=90)

    def require_fft_api(self):
        if not (get_include() / 'dsp_lab/runtime_fft_yin.hpp').is_file():
            self.skipTest('Explicit matching published shared27 FFT YIN API required; no consumer pin upgrade is implicit')

    def test_existing_backend_aliases_need_no_fft_api(self):
        source = '#include "VoxShiftRuntimePolicy.h"\nint main(){vox::runtime_policy::PitchTracker p;return p.prepared();}\n'
        for backend in (0, 1, 2):
            with self.subTest(backend=backend):
                definitions = dict(BASE, VOXSHIFT_RESEARCH_PITCH_BACKEND=backend)
                if backend == 0:
                    del definitions['VOXSHIFT_RESEARCH_PITCH_BACKEND']  # Default remains zero.
                result = self.compile(definitions, source)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_fft_owner_supported_composition(self):
        self.require_fft_api()
        source = '''#include "VoxShiftRuntimePolicy.h"
#include <type_traits>
static_assert(std::is_same<vox::runtime_policy::PitchTracker,vox::runtime_policy::FftPitchSetupOwner>::value,"explicit FFT owner");
int main(){
  vox::runtime_policy::PitchTracker p;
  dsp_lab::runtime::RollingYinConfig c;
  c.sampleRate=44100.;c.minHz=65.;c.maxHz=1000.;c.windowSamples=704;c.estimateCadence=29;
  p.prepare(c);p.reset();(void)p.push(.125);(void)p.result();
  (void)p.ready();(void)p.minimumLag();(void)p.maximumLag();(void)p.requiredHistorySamples();
  (void)p.normalizedDifferenceAtLag(1);(void)p.suspendedFftTracker();
  return 0;
}
'''
        result = self.compile(BASE, source)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_fft_rejects_incompatible_compositions(self):
        self.require_fft_api()
        cases = (
            ({'VOXSHIFT_RESEARCH_PITCH_BACKEND': 6}, 'VOXSHIFT_RESEARCH_PITCH_BACKEND_requires_'),
            ({'VOXSHIFT_RUNTIME_PROFILE': 0}, 'requires runtime profile3'),
            ({'VOXSHIFT_STUDIO_RENDERER': 1}, 'requires the common rolling renderer'),
            ({'VOXSHIFT_GUIDED_STEREO_RENDERER': 1}, 'requires the common rolling renderer'),
            ({'VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP': 1}, 'FFT_pitch_backend_requires_batched_Neumaier_startup_0'),
            ({'VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR': 1}, 'FFT_pitch_backend_cannot_use_Neumaier_negative_difference_repair'),
            ({'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT': 0}, 'Research_pitch_backend_requires_paired_real_FFT_1_and_cached_read_session_1'),
            ({'VOXSHIFT_RESEARCH_CACHED_READ_SESSION': 0}, 'Research_pitch_backend_requires_paired_real_FFT_1_and_cached_read_session_1'),
            ({'VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION': 1}, 'Research_pitch_backend_requires_ordinary_cache0_or_Estrin_power2'),
        )
        source = '#include "VoxShiftRenderer.h"\n'
        for override, expected in cases:
            with self.subTest(override=override):
                result = self.compile(dict(BASE, **override), source)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(expected, result.stdout + result.stderr)

    def test_deferred_soa_twosum_supported_composition(self):
        source = '''#include "VoxShiftRenderer.h"
#include <type_traits>
#include <utility>
namespace vox {
struct RealtimeEngineTestAccess {
  using ActualPitchTracker=decltype(std::declval<RealtimeEngine&>().pitchTracker_);
};
}
using Tracker=vox::runtime_policy::PitchTracker;
using Expected=dsp_lab::runtime::NeumaierRollingYin<
    dsp_lab::runtime::RollingYinBackend::neon4SoATwoSum,
    dsp_lab::runtime::RollingYinLagUpdate::deferred8,
    dsp_lab::runtime::RollingYinStartupLagUpdate::deferred8>;
static_assert(std::is_same<Tracker,Expected>::value,"selector4 exact shared tracker type");
static_assert(std::is_same<vox::RealtimeEngineTestAccess::ActualPitchTracker,Expected>::value,"actual engine member uses selector4 tracker");
static_assert(int(dsp_lab::runtime::RollingYinBackend::neon4SoATwoSum)==4,"shared29 appended enum4");
static_assert(Tracker::requestedBackend==dsp_lab::runtime::RollingYinBackend::neon4SoATwoSum,"requested SoA TwoSum backend4");
static_assert(int(Tracker::requestedBackend)==4,"requested backend is4");
#if defined(__aarch64__)
static_assert(Tracker::compiledBackend()==dsp_lab::runtime::RollingYinBackend::neon4TwoSum,"ARM compiles physical TwoSum SIMD backend");
static_assert(int(Tracker::compiledBackend())==2,"ARM compiled backend is2");
#else
static_assert(Tracker::compiledBackend()==dsp_lab::runtime::RollingYinBackend::scalar,"non-ARM uses scalar fallback");
#endif
static_assert(Tracker::lagStoragePolicy==dsp_lab::runtime::RollingYinLagStorage::separate,"separate lag storage");
static_assert(Tracker::lagUpdatePolicy==dsp_lab::runtime::RollingYinLagUpdate::deferred8,"deferred8 lag updates");
static_assert(Tracker::startupLagUpdatePolicy==dsp_lab::runtime::RollingYinStartupLagUpdate::deferred8,"deferred8 startup");
static_assert(Tracker::maximumPendingSamples==7,"at most seven pending samples");
int main(){return 0;}
'''
        definitions = dict(BASE, VOXSHIFT_RESEARCH_PITCH_BACKEND=4,
                           VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1,
                           VOXSHIFT_REALTIME_TEST_ACCESS=1)
        result = self.compile(definitions, source)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_deferred_soa_twosum_rejects_incompatible_public_compositions(self):
        definitions = dict(BASE, VOXSHIFT_RESEARCH_PITCH_BACKEND=4,
                           VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1)
        cases = (
            ({'VOXSHIFT_STUDIO_RENDERER': 1}, 'Candidate_runtime_profile_requires_common_tracker_rolling_renderer'),
            ({'VOXSHIFT_GUIDED_STEREO_RENDERER': 1}, 'Candidate_runtime_profile_requires_common_tracker_rolling_renderer'),
            *[({'VOXSHIFT_RUNTIME_PROFILE': profile}, 'Research_pitch_backend_requires_profile3_doubleFma')
              for profile in (0, 1, 2)],
            ({'VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP': 0}, 'Deferred8_SoA_TwoSum_first_trial_requires_batched_startup1'),
            ({'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT': 0}, 'Research_pitch_backend_requires_paired_real_FFT_1_and_cached_read_session_1'),
            ({'VOXSHIFT_RESEARCH_CACHED_READ_SESSION': 0}, 'Research_pitch_backend_requires_paired_real_FFT_1_and_cached_read_session_1'),
        )
        source = '#include "VoxShiftRenderer.h"\n'
        for override, expected in cases:
            with self.subTest(override=override):
                result = self.compile(dict(definitions, **override), source)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(expected, result.stdout + result.stderr)

    def test_interleaved_twosum_uses_actual_engine_member(self):
        source = '''#include "VoxShiftRenderer.h"
#include <type_traits>
#include <utility>
namespace vox {
struct RealtimeEngineTestAccess {
  using ActualPitchTracker=decltype(std::declval<RealtimeEngine&>().pitchTracker_);
};
}
using Tracker=vox::runtime_policy::PitchTracker;
using Expected=dsp_lab::runtime::NeumaierRollingYin<
    dsp_lab::runtime::RollingYinBackend::neon4SoATwoSumInterleaved4,
    dsp_lab::runtime::RollingYinLagUpdate::deferred8,
    dsp_lab::runtime::RollingYinStartupLagUpdate::deferred8>;
static_assert(std::is_same<Tracker,Expected>::value,"selector5 exact shared type");
static_assert(std::is_same<vox::RealtimeEngineTestAccess::ActualPitchTracker,Expected>::value,"actual engine member uses selector5");
static_assert(int(Tracker::requestedBackend)==5,"requested backend5");
static_assert(Tracker::requestedReplayOrder==dsp_lab::runtime::RollingYinReplayOrder::interleaved4,"four-lag replay requested");
static_assert(Tracker::lagStoragePolicy==dsp_lab::runtime::RollingYinLagStorage::separate,"separate storage");
static_assert(Tracker::maximumPendingSamples==7,"pending bound unchanged");
#if defined(__aarch64__)
static_assert(int(Tracker::compiledBackend())==2,"physical TwoSum SIMD");
static_assert(Tracker::compiledReplayOrder()==dsp_lab::runtime::RollingYinReplayOrder::interleaved4,"ARM four-lag replay");
#else
static_assert(Tracker::compiledBackend()==dsp_lab::runtime::RollingYinBackend::scalar,"scalar fallback");
static_assert(Tracker::compiledReplayOrder()==dsp_lab::runtime::RollingYinReplayOrder::serialPairs,"portable serial fallback");
#endif
int main(){return 0;}
'''
        definitions = dict(BASE, VOXSHIFT_RESEARCH_PITCH_BACKEND=5,
                           VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1,
                           VOXSHIFT_REALTIME_TEST_ACCESS=1)
        result = self.compile(definitions, source)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_interleaved_twosum_rejects_unsupported_compositions(self):
        definitions = dict(BASE, VOXSHIFT_RESEARCH_PITCH_BACKEND=5,
                           VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1)
        cases = (
            ({'VOXSHIFT_STUDIO_RENDERER': 1}, 'Candidate_runtime_profile_requires_common_tracker_rolling_renderer'),
            ({'VOXSHIFT_GUIDED_STEREO_RENDERER': 1}, 'Candidate_runtime_profile_requires_common_tracker_rolling_renderer'),
            *[({'VOXSHIFT_RUNTIME_PROFILE': profile}, 'Research_pitch_backend_requires_profile3_doubleFma')
              for profile in (0, 1, 2, 4)],
            ({'VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP': 0}, 'Interleaved_SoA_TwoSum_requires_batched_startup1'),
            ({'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT': 0}, 'Research_pitch_backend_requires_paired_real_FFT_1_and_cached_read_session_1'),
            ({'VOXSHIFT_RESEARCH_CACHED_READ_SESSION': 0}, 'Research_pitch_backend_requires_paired_real_FFT_1_and_cached_read_session_1'),
        )
        for override, expected in cases:
            with self.subTest(override=override):
                result = self.compile(dict(definitions, **override), '#include "VoxShiftRenderer.h"\n')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(expected, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
