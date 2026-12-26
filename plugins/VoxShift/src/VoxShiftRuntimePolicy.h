// VoxShift build composition; reusable implementations remain in DSP Lab. SPDX-License-Identifier: MIT
#pragma once
// Diagnostic-only native host observation. This does not select a DSP engine
// or add audio latency; clocks and thread/CPU queries perturb measured cost.
#ifndef VOXSHIFT_HOST_PROFILE
#define VOXSHIFT_HOST_PROFILE 0
#endif
#if VOXSHIFT_HOST_PROFILE != 0 && VOXSHIFT_HOST_PROFILE != 1
#error Host_profile_requires_0_or_1
#endif
// Hybrid37 keeps audible rendering and crossings local, and moves only the
// complete YIN curve to a bounded DSP Lab worker. Explicit research opt-in;
// worker lifecycle belongs to the suspended native/VST3 adapter, never tick.
#ifndef VOXSHIFT_HYBRID_ANALYSIS_WORKER
#define VOXSHIFT_HYBRID_ANALYSIS_WORKER 0
#endif
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER != 0 && VOXSHIFT_HYBRID_ANALYSIS_WORKER != 1
#error Hybrid_analysis_worker_requires_0_or_1
#endif
#if VOXSHIFT_HOST_PROFILE && VOXSHIFT_HYBRID_ANALYSIS_WORKER
#error First_host_profile_requires_synchronous_renderer
#endif
// Optional bounded complex magnitude for the Natural envelope composition.
// The shared helper retains literal hypot outside its explicitly normal domain.
#ifndef VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE
#define VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE 0
#endif
#if VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE != 0 && VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE != 1
#error Bounded_complex_magnitude_requires_0_or_1
#endif
#ifndef VOXSHIFT_RUNTIME_PROFILE
#define VOXSHIFT_RUNTIME_PROFILE 0
#endif
#if VOXSHIFT_RUNTIME_PROFILE < 0 || VOXSHIFT_RUNTIME_PROFILE > 4
#error VOXSHIFT_RUNTIME_PROFILE_must_be_0_strict_1_eager_2_deferred8_3_cachedDouble_or_4_cachedFloat
#endif
// Opt-in arithmetic repair; enabled builds need the additive DSP Lab API.
// With zero, no new shared API type/member/call is referenced anywhere locally.
#ifndef VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR
#define VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR 0
#endif
#if VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR != 0 && VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR != 1
#error VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR && VOXSHIFT_RUNTIME_PROFILE == 0
#error Negative_difference_repair_requires_nonzero_runtime_profile_and_common_rolling_renderer
#endif
// Opt-in prepared coefficient differences; setup and every rendering thread
// must retain FE_TONEAREST for the reader lifetime. No per-read FP-mode query.
#ifndef VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS
#define VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS 0
#endif
#if VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS != 0 && VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS != 1
#error VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS && VOXSHIFT_RUNTIME_PROFILE == 0
#error Prepared_float_deltas_require_nonzero_runtime_profile_and_common_rolling_renderer
#endif
// Opt-in paired-step evaluation of the existing double cache basis. With zero,
// no PairedEvaluationView type/member/call is referenced by the consumer.
#ifndef VOXSHIFT_RESEARCH_PAIRED_CACHE_EVALUATION
#define VOXSHIFT_RESEARCH_PAIRED_CACHE_EVALUATION 0
#endif
#if VOXSHIFT_RESEARCH_PAIRED_CACHE_EVALUATION != 0 && VOXSHIFT_RESEARCH_PAIRED_CACHE_EVALUATION != 1
#error VOXSHIFT_RESEARCH_PAIRED_CACHE_EVALUATION_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_PAIRED_CACHE_EVALUATION
#if VOXSHIFT_RUNTIME_PROFILE != 3
#error Paired_cache_evaluation_requires_profile3_doubleFma
#endif
#if !defined(VOXSHIFT_RESEARCH_CACHED_READ_SESSION) || VOXSHIFT_RESEARCH_CACHED_READ_SESSION != 1
#error Paired_cache_evaluation_requires_cached_read_session_1
#endif
#endif
// Compile-only power-basis experiment; requires the separate shared owner.
// 0 keeps the ordinary cache literally; 1 selects Horner FMA, 2 Estrin FMA.
// Setup and every processing thread must retain FE_TONEAREST for its lifetime.
#ifndef VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION
#define VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION 0
#endif
#if VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION < 0 || VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION > 2
#error VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION_requires_0_ordinary_1_Horner_or_2_Estrin
#endif
#if VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION
#if VOXSHIFT_RUNTIME_PROFILE != 3
#error Power_cache_evaluation_requires_profile3_doubleFma
#endif
#if !defined(VOXSHIFT_RESEARCH_CACHED_READ_SESSION) || VOXSHIFT_RESEARCH_CACHED_READ_SESSION != 1
#error Power_cache_evaluation_requires_cached_read_session_1
#endif
#if VOXSHIFT_RESEARCH_PAIRED_CACHE_EVALUATION
#error Power_cache_evaluation_does_not_support_paired_cache_view
#endif
#if VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS || VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR || \
    (defined(VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT) && VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT) || \
    (defined(VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC) && VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC) || \
    (defined(VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS) && VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS) || \
    (defined(VOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY) && VOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY)
#error Power_cache_evaluation_requires_other_research_paths_0_until_separately_qualified
#endif
#if defined(VOXSHIFT_RESEARCH_PAIRED_REAL_FFT) && VOXSHIFT_RESEARCH_PAIRED_REAL_FFT != 0 && VOXSHIFT_RESEARCH_PAIRED_REAL_FFT != 1
#error Power_cache_evaluation_requires_paired_real_FFT_0_or_1
#endif
#if defined(__FAST_MATH__) || (defined(__FINITE_MATH_ONLY__) && __FINITE_MATH_ONLY__)
#error Power_cache_evaluation_requires_no_fast_math_or_finite_only_assumptions
#endif
#endif
// Optional research composition only; arithmetic and storage stay in DSP Lab.
// 0 keeps the established policy literally. Nonzero modes use the additive
// shared API in the pinned DSP Lab version; see docs/RUNTIME_DSP.md.
// 1 also changes deferred8 to eager: it is NOT an isolated arithmetic test.
#ifndef VOXSHIFT_RESEARCH_PITCH_BACKEND
#define VOXSHIFT_RESEARCH_PITCH_BACKEND 0
#endif
#if VOXSHIFT_RESEARCH_PITCH_BACKEND != 0 && VOXSHIFT_RESEARCH_PITCH_BACKEND != 1 && VOXSHIFT_RESEARCH_PITCH_BACKEND != 2 && VOXSHIFT_RESEARCH_PITCH_BACKEND != 3 && VOXSHIFT_RESEARCH_PITCH_BACKEND != 4 && VOXSHIFT_RESEARCH_PITCH_BACKEND != 5 && VOXSHIFT_RESEARCH_PITCH_BACKEND != 6
#error VOXSHIFT_RESEARCH_PITCH_BACKEND_requires_0_ordinary_1_eagerTwoSum_2_deferred8SoA_3_experimentalFFT_4_deferred8SoATwoSum_or_5_interleavedSoATwoSum
#endif
#if VOXSHIFT_RESEARCH_PITCH_BACKEND
#if VOXSHIFT_RUNTIME_PROFILE != 3
#error Research_pitch_backend_requires_profile3_doubleFma
#endif
#if VOXSHIFT_RESEARCH_PITCH_BACKEND == 3 && VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR
#error FFT_pitch_backend_cannot_use_Neumaier_negative_difference_repair
#endif
#if !defined(VOXSHIFT_RESEARCH_PAIRED_REAL_FFT) || VOXSHIFT_RESEARCH_PAIRED_REAL_FFT != 1 || \
    !defined(VOXSHIFT_RESEARCH_CACHED_READ_SESSION) || VOXSHIFT_RESEARCH_CACHED_READ_SESSION != 1
#error Research_pitch_backend_requires_paired_real_FFT_1_and_cached_read_session_1
#endif
#if VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION != 0 && VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION != 2
#error Research_pitch_backend_requires_ordinary_cache0_or_Estrin_power2
#endif
#if (defined(VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY) && VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY != 0 && VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY != 1) || \
    (defined(VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS) && VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS != 0 && VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS != 1) || \
    (defined(VOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE) && VOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE != 0 && VOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE != 1) || \
    (defined(VOXSHIFT_RESEARCH_SKIP_NON_R4_METADATA) && VOXSHIFT_RESEARCH_SKIP_NON_R4_METADATA != 0 && VOXSHIFT_RESEARCH_SKIP_NON_R4_METADATA != 1)
#error Research_pitch_backend_composition_controls_require_0_or_1
#endif
#if VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS || VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR || VOXSHIFT_RESEARCH_PAIRED_CACHE_EVALUATION || \
    (defined(VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT) && VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT) || \
    (defined(VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC) && VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC) || \
    (defined(VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS) && VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS) || \
    (defined(VOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY) && VOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY)
#error Research_pitch_backend_requires_other_research_paths_0_until_separately_qualified
#endif
#if defined(__FAST_MATH__) || (defined(__FINITE_MATH_ONLY__) && __FINITE_MATH_ONLY__)
#error Research_pitch_backend_requires_no_fast_math_or_finite_only_assumptions
#endif
#endif
// Startup scheduling is separate from pitch/history/publication policy. The
// opt-in shared implementation batches only observed pairs and flushes before
// the original first estimate; ordinary builds retain eager startup.
#ifndef VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP
#define VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP 0
#endif
#if VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP != 0 && VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP != 1
#error VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_PITCH_BACKEND == 3 && VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP
#error FFT_pitch_backend_requires_batched_Neumaier_startup_0
#endif
#if VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP && \
    (VOXSHIFT_RUNTIME_PROFILE < 2 || VOXSHIFT_RESEARCH_PITCH_BACKEND == 1)
#error Batched_pitch_startup_requires_a_deferred8_runtime_tracker
#endif
// TWOSUM29_BEGIN composition
#if VOXSHIFT_RESEARCH_PITCH_BACKEND == 4 && !VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP
#error Deferred8_SoA_TwoSum_first_trial_requires_batched_startup1
#endif
// TWOSUM29_END composition
#if VOXSHIFT_RESEARCH_PITCH_BACKEND == 5 && !VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP
#error Interleaved_SoA_TwoSum_requires_batched_startup1
#endif
#if VOXSHIFT_RESEARCH_PITCH_BACKEND == 6 && !VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP
#error Experimental_blocked8_requires_startup1_caller_composition
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 0
#if !defined(VOXSHIFT_STUDIO_RENDERER) || VOXSHIFT_STUDIO_RENDERER || !defined(VOXSHIFT_GUIDED_STEREO_RENDERER) || VOXSHIFT_GUIDED_STEREO_RENDERER
#error Candidate_runtime_profile_requires_common_tracker_rolling_renderer
#endif
#include <dsp_lab/runtime_pitch_neumaier.hpp>
#if VOXSHIFT_RESEARCH_PITCH_BACKEND == 6
#include <dsp_lab/runtime_blocked_yin.hpp>
#endif
#if VOXSHIFT_RESEARCH_PITCH_BACKEND == 3
#include <dsp_lab/runtime_fft_yin.hpp>
#include <cstdint>
#include <limits>
#include <memory>
#include <stdexcept>
#endif
#include <dsp_lab/runtime_resampling_float.hpp>
#include <dsp_lab/runtime_certified_history.hpp>
#if VOXSHIFT_RUNTIME_PROFILE >= 3
#include <dsp_lab/runtime_cached_chebyshev_history.hpp>
#if VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION
#include <dsp_lab/runtime_cached_power9_history.hpp>
#endif
#endif
namespace vox { namespace runtime_policy {
#if VOXSHIFT_RESEARCH_PITCH_BACKEND == 1 || VOXSHIFT_RESEARCH_PITCH_BACKEND == 2
// Bind the appended shared enum contract without touching ordinary builds.
static_assert(int(dsp_lab::runtime::RollingYinBackend::scalar)==0 &&
              int(dsp_lab::runtime::RollingYinBackend::neon4)==1 &&
              int(dsp_lab::runtime::RollingYinBackend::neon4TwoSum)==2 &&
              int(dsp_lab::runtime::RollingYinBackend::neon4SoA)==3,
              "Research pitch backend requires the matching additive DSP Lab API");
#endif
#if VOXSHIFT_RESEARCH_PITCH_BACKEND == 1
using PitchTracker=dsp_lab::runtime::NeumaierRollingYin<dsp_lab::runtime::RollingYinBackend::neon4TwoSum,dsp_lab::runtime::RollingYinLagUpdate::eager>;
#elif VOXSHIFT_RESEARCH_PITCH_BACKEND == 2
#if VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP
using PitchTracker=dsp_lab::runtime::NeumaierRollingYin<dsp_lab::runtime::RollingYinBackend::neon4SoA,dsp_lab::runtime::RollingYinLagUpdate::deferred8,dsp_lab::runtime::RollingYinStartupLagUpdate::deferred8>;
#else
using PitchTracker=dsp_lab::runtime::NeumaierRollingYin<dsp_lab::runtime::RollingYinBackend::neon4SoA,dsp_lab::runtime::RollingYinLagUpdate::deferred8>;
#endif
// TWOSUM29_BEGIN shared_alias
#elif VOXSHIFT_RESEARCH_PITCH_BACKEND == 4
static_assert(int(dsp_lab::runtime::RollingYinBackend::neon4SoATwoSum)==4,
              "Deferred8 SoA TwoSum requires matching immutable DSP Lab29 API");
using PitchTracker=dsp_lab::runtime::NeumaierRollingYin<dsp_lab::runtime::RollingYinBackend::neon4SoATwoSum,dsp_lab::runtime::RollingYinLagUpdate::deferred8,dsp_lab::runtime::RollingYinStartupLagUpdate::deferred8>;
// TWOSUM29_END shared_alias
#elif VOXSHIFT_RESEARCH_PITCH_BACKEND == 6
// Deliberately nonexact block accumulation; no old backend/ABI trait reuse.
using PitchTracker=dsp_lab::runtime::experimental::BlockedRollingYin8;
#elif VOXSHIFT_RESEARCH_PITCH_BACKEND == 5
// Explicit replay ordering only. The three-argument shared type preserves the
// established lag/window/publication arithmetic; no audio history is shortened.
static_assert(int(dsp_lab::runtime::RollingYinBackend::neon4SoATwoSumInterleaved4)==5,
              "Interleaved SoA TwoSum requires matching immutable DSP Lab30 API");
using PitchTracker=dsp_lab::runtime::NeumaierRollingYin<dsp_lab::runtime::RollingYinBackend::neon4SoATwoSumInterleaved4,dsp_lab::runtime::RollingYinLagUpdate::deferred8,dsp_lab::runtime::RollingYinStartupLagUpdate::deferred8>;
static_assert(PitchTracker::requestedReplayOrder==dsp_lab::runtime::RollingYinReplayOrder::interleaved4,
              "Interleaved tracker replay request mismatch");
#elif VOXSHIFT_RESEARCH_PITCH_BACKEND == 3
// Only setup/lifetime and explicit VoxShift trial policy live here. The shared
// FFT tracker owns history, curve construction, resolution and input handling.
// This is an alternate algorithm, not a Neumaier SIMD/storage specialization.
class FftPitchSetupOwner {
public:
    using Shared=dsp_lab::runtime::experimental::FftYinTracker<8192,8192,4096,
        dsp_lab::runtime::experimental::DoubleNeumaierSum>;
    void prepare(const dsp_lab::runtime::RollingYinConfig& config){
        using namespace dsp_lab::runtime::experimental;
        FftYinOptions base;
        base.curve.inputMagnitudeBound=1024.;
        base.curve.centering=FftYinCentering::newestSample;
        base.curve.pairedMagnitudeRatio=16777216.;
        base.curve.pairDecline=FftYinPairDeclineAction::independentTransforms;
        base.curve.literalPolicy=FftYinLiteralPolicy::suspiciousLags;
        // Caller work policy: exactly 16384 pairs/query at the 44.1 kHz W704
        // target; scale the same per-window allowance at other valid rates.
        constexpr std::uint64_t targetBudget=16384,targetWindow=704;
        if(config.windowSamples>(std::numeric_limits<std::uint64_t>::max()-(targetWindow-1))/targetBudget)
            throw std::length_error("FFT pitch literal work budget overflow");
        base.curve.literalPairBudget=(targetBudget*std::uint64_t(config.windowSamples)+targetWindow-1)/targetWindow;
        base.curve.nearZeroAbsolute=1.e-12;
        base.curve.nearZeroRelativeEnergy=1.e-12;
        base.uncertified=FftYinUncertifiedCurveUse::diagnosticOptIn;
        FftYinOptions options;
        if(!configureFftYinOptions<8192,8192,4096>(config,base,options))
            throw std::invalid_argument("Unsupported experimental FFT pitch setup");
        // Allocate and prepare before publishing. Invalid/failed setup leaves
        // the prior prepared owner intact; destruction/free occurs only here.
        auto next=std::make_unique<Shared>(options);
        next->prepare(config);
        tracker_.swap(next);
    }
    void reset()noexcept{if(tracker_)tracker_->reset();}
    bool prepared()const noexcept{return tracker_&&tracker_->prepared();}
    bool ready()const noexcept{return tracker_&&tracker_->ready();}
    dsp_lab::runtime::RollingYinResult push(double sample)noexcept{
        return tracker_?tracker_->push(sample):unpreparedResult_;
    }
    const dsp_lab::runtime::RollingYinResult& result()const noexcept{
        return tracker_?tracker_->result():unpreparedResult_;
    }
    std::size_t minimumLag()const noexcept{return tracker_?tracker_->minimumLag():0;}
    std::size_t maximumLag()const noexcept{return tracker_?tracker_->maximumLag():0;}
    std::size_t requiredHistorySamples()const noexcept{return tracker_?tracker_->requiredHistorySamples():0;}
    double normalizedDifferenceAtLag(std::size_t lag)const noexcept{
        return tracker_?tracker_->normalizedDifferenceAtLag(lag):std::numeric_limits<double>::quiet_NaN();
    }
    // Validation only: caller must suspend processing and serialize queries.
    // Borrowed owner/options/raw error/status evidence must not outlive this
    // setup owner or cross reprepare. Never log/query it on another audio thread.
    const Shared* suspendedFftTracker()const noexcept{return tracker_.get();}
private:
    std::unique_ptr<Shared> tracker_;
    dsp_lab::runtime::RollingYinResult unpreparedResult_{};
};
using PitchTracker=FftPitchSetupOwner;
#else
#if VOXSHIFT_RUNTIME_PROFILE == 1
using PitchTracker=dsp_lab::runtime::NeumaierRollingYin<dsp_lab::runtime::RollingYinBackend::neon4,dsp_lab::runtime::RollingYinLagUpdate::eager>;
#else
#if VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP
using PitchTracker=dsp_lab::runtime::NeumaierRollingYin<dsp_lab::runtime::RollingYinBackend::neon4,dsp_lab::runtime::RollingYinLagUpdate::deferred8,dsp_lab::runtime::RollingYinStartupLagUpdate::deferred8>;
#else
using PitchTracker=dsp_lab::runtime::NeumaierRollingYin<dsp_lab::runtime::RollingYinBackend::neon4,dsp_lab::runtime::RollingYinLagUpdate::deferred8>;
#endif
#endif
#endif
#if VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP && VOXSHIFT_RESEARCH_PITCH_BACKEND != 6
static_assert(PitchTracker::startupLagUpdatePolicy==dsp_lab::runtime::RollingYinStartupLagUpdate::deferred8,
              "Batched pitch startup requires the matching shared policy");
#endif
#if VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS
using SincReader=dsp_lab::runtime::PreparedFloatDeltaSincReader<double,64,1024,256>;
#else
using SincReader=dsp_lab::runtime::FloatStoredSincReader<double,64,1024,256>;
#endif
using History=dsp_lab::runtime::CertifiedDelayHistory<float>;
#if VOXSHIFT_RUNTIME_PROFILE >= 3
#if VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION == 1
using CachedSource=dsp_lab::runtime::CachedPower9History<
    dsp_lab::runtime::CachedPower9Evaluation::hornerFma,dsp_lab::runtime::CachedChebyshevBackend::neon>;
#elif VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION == 2
using CachedSource=dsp_lab::runtime::CachedPower9History<
    dsp_lab::runtime::CachedPower9Evaluation::estrinFma,dsp_lab::runtime::CachedChebyshevBackend::neon>;
#else
using CachedSource=dsp_lab::runtime::CachedChebyshevHistory<9,
#if VOXSHIFT_RUNTIME_PROFILE == 3
    dsp_lab::runtime::CachedChebyshevPrecision::doubleFma,
#else
    dsp_lab::runtime::CachedChebyshevPrecision::float32Fma,
#endif
    dsp_lab::runtime::CachedChebyshevBackend::neon>;
#endif
#if defined(__aarch64__)
static_assert(CachedSource::compiledBackend()==dsp_lab::runtime::CachedChebyshevBackend::neon,"ARM cache backend mismatch");
#endif
#endif
// ARM qualification must observe the requested ISA, while other targets retain
// the public scalar/portableFma semantic fallback and need their own qualification.
#if defined(__aarch64__) || defined(_M_ARM64)
#if VOXSHIFT_RESEARCH_PITCH_BACKEND == 1
static_assert(PitchTracker::compiledBackend()==dsp_lab::runtime::RollingYinBackend::neon4TwoSum,"ARM TwoSum tracker backend mismatch");
#elif VOXSHIFT_RESEARCH_PITCH_BACKEND == 2
// SoA is the requested storage policy; compiledBackend reports physical SIMD.
static_assert(PitchTracker::compiledBackend()==dsp_lab::runtime::RollingYinBackend::neon4,"ARM SoA physical tracker backend mismatch");
static_assert(PitchTracker::requestedBackend==dsp_lab::runtime::RollingYinBackend::neon4SoA,"SoA tracker request mismatch");
static_assert(PitchTracker::lagStoragePolicy==dsp_lab::runtime::RollingYinLagStorage::separate,"SoA tracker storage mismatch");
// TWOSUM29_BEGIN actual_arm_backend
#elif VOXSHIFT_RESEARCH_PITCH_BACKEND == 4
static_assert(PitchTracker::compiledBackend()==dsp_lab::runtime::RollingYinBackend::neon4TwoSum,"ARM deferred8 SoA TwoSum arithmetic mismatch");
static_assert(PitchTracker::requestedBackend==dsp_lab::runtime::RollingYinBackend::neon4SoATwoSum,"Deferred8 SoA TwoSum request mismatch");
static_assert(PitchTracker::lagStoragePolicy==dsp_lab::runtime::RollingYinLagStorage::separate,"Deferred8 SoA TwoSum storage mismatch");
static_assert(PitchTracker::lagUpdatePolicy==dsp_lab::runtime::RollingYinLagUpdate::deferred8,"Deferred8 SoA TwoSum update mismatch");
static_assert(PitchTracker::startupLagUpdatePolicy==dsp_lab::runtime::RollingYinStartupLagUpdate::deferred8,"Deferred8 SoA TwoSum startup mismatch");
// TWOSUM29_END actual_arm_backend
#elif VOXSHIFT_RESEARCH_PITCH_BACKEND == 5
static_assert(PitchTracker::requestedBackend==dsp_lab::runtime::RollingYinBackend::neon4SoATwoSumInterleaved4,"Interleaved tracker request mismatch");
static_assert(PitchTracker::compiledBackend()==dsp_lab::runtime::RollingYinBackend::neon4TwoSum,"Interleaved tracker ARM arithmetic mismatch");
static_assert(PitchTracker::lagStoragePolicy==dsp_lab::runtime::RollingYinLagStorage::separate,"Interleaved tracker storage mismatch");
static_assert(PitchTracker::lagUpdatePolicy==dsp_lab::runtime::RollingYinLagUpdate::deferred8,"Interleaved tracker update mismatch");
static_assert(PitchTracker::startupLagUpdatePolicy==dsp_lab::runtime::RollingYinStartupLagUpdate::deferred8,"Interleaved tracker startup mismatch");
static_assert(PitchTracker::compiledReplayOrder()==dsp_lab::runtime::RollingYinReplayOrder::interleaved4,"Interleaved tracker ARM replay mismatch");
#elif VOXSHIFT_RESEARCH_PITCH_BACKEND == 6
static_assert(PitchTracker::blockSize==8 && PitchTracker::compiledLaneCount()==4,
              "Experimental blocked8 ARM implementation mismatch");
#elif VOXSHIFT_RESEARCH_PITCH_BACKEND == 3
// The FFT owner has no Neumaier backend/storage/startup traits. Its actual
// transform paths, fallback and error/status evidence need separate validation.
#else
static_assert(PitchTracker::compiledBackend()==dsp_lab::runtime::RollingYinBackend::neon4,"ARM tracker backend mismatch");
#endif
static_assert(SincReader::compiledBackend<dsp_lab::runtime::SincMixedBackend::neon4>()==dsp_lab::runtime::SincMixedBackend::neon4,"ARM sinc backend mismatch");
#endif
} }
#endif
