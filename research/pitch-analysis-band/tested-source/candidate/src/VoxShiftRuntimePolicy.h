// VoxShift build composition; reusable implementations remain in DSP Lab. SPDX-License-Identifier: MIT
#pragma once
#ifndef VOXSHIFT_RUNTIME_PROFILE
#define VOXSHIFT_RUNTIME_PROFILE 0
#endif
#if VOXSHIFT_RUNTIME_PROFILE < 0 || VOXSHIFT_RUNTIME_PROFILE > 4
#error VOXSHIFT_RUNTIME_PROFILE_must_be_0_strict_1_eager_2_deferred8_3_cachedDouble_or_4_cachedFloat
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 0
#if !defined(VOXSHIFT_STUDIO_RENDERER) || VOXSHIFT_STUDIO_RENDERER || !defined(VOXSHIFT_GUIDED_STEREO_RENDERER) || VOXSHIFT_GUIDED_STEREO_RENDERER
#error Candidate_runtime_profile_requires_common_tracker_rolling_renderer
#endif
#include <dsp_lab/runtime_pitch_neumaier.hpp>
#include <dsp_lab/runtime_resampling_float.hpp>
#include <dsp_lab/runtime_certified_history.hpp>
#if VOXSHIFT_RUNTIME_PROFILE >= 3
#include <dsp_lab/runtime_cached_chebyshev_history.hpp>
#endif
namespace vox { namespace runtime_policy {
#if VOXSHIFT_RUNTIME_PROFILE == 1
using PitchTracker=dsp_lab::runtime::NeumaierRollingYin<dsp_lab::runtime::RollingYinBackend::neon4,dsp_lab::runtime::RollingYinLagUpdate::eager>;
#else
using PitchTracker=dsp_lab::runtime::NeumaierRollingYin<dsp_lab::runtime::RollingYinBackend::neon4,dsp_lab::runtime::RollingYinLagUpdate::deferred8>;
#endif
using SincReader=dsp_lab::runtime::FloatStoredSincReader<double,64,1024,256>;
using History=dsp_lab::runtime::CertifiedDelayHistory<float>;
#if VOXSHIFT_RUNTIME_PROFILE >= 3
using CachedSource=dsp_lab::runtime::CachedChebyshevHistory<9,
#if VOXSHIFT_RUNTIME_PROFILE == 3
    dsp_lab::runtime::CachedChebyshevPrecision::doubleFma,
#else
    dsp_lab::runtime::CachedChebyshevPrecision::float32Fma,
#endif
    dsp_lab::runtime::CachedChebyshevBackend::neon>;
#if defined(__aarch64__)
static_assert(CachedSource::compiledBackend()==dsp_lab::runtime::CachedChebyshevBackend::neon,"ARM cache backend mismatch");
#endif
#endif
// ARM qualification must observe the requested ISA, while other targets retain
// the public scalar/portableFma semantic fallback and need their own qualification.
#if defined(__aarch64__) || defined(_M_ARM64)
static_assert(PitchTracker::compiledBackend()==dsp_lab::runtime::RollingYinBackend::neon4,"ARM tracker backend mismatch");
static_assert(SincReader::compiledBackend<dsp_lab::runtime::SincMixedBackend::neon4>()==dsp_lab::runtime::SincMixedBackend::neon4,"ARM sinc backend mismatch");
#endif
} }
#endif
