// VoxShift voiced-cycle transform research policy. SPDX-License-Identifier: MIT
#pragma once
#include <dsp_lab/runtime_fft.hpp>
#include <dsp_lab/runtime_prepared_fft.hpp>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
// FINITE_RENDER28_BEGIN finite_include
#ifndef VOXSHIFT_RESEARCH_FINITE_RENDER_FFT
#define VOXSHIFT_RESEARCH_FINITE_RENDER_FFT 0
#endif
#ifndef VOXSHIFT_RESEARCH_RENDER_FFT_BANK
#define VOXSHIFT_RESEARCH_RENDER_FFT_BANK 0
#endif
#if (VOXSHIFT_RESEARCH_FINITE_RENDER_FFT != 0 && VOXSHIFT_RESEARCH_FINITE_RENDER_FFT != 1) || (VOXSHIFT_RESEARCH_RENDER_FFT_BANK != 0 && VOXSHIFT_RESEARCH_RENDER_FFT_BANK != 1)
#error Render_FFT_policy_flags_require_0_or_1
#endif
#if VOXSHIFT_RESEARCH_FINITE_RENDER_FFT && VOXSHIFT_RESEARCH_RENDER_FFT_BANK
#error Render_FFT_policies_are_mutually_exclusive_until_separately_qualified
#endif
#if VOXSHIFT_RESEARCH_FINITE_RENDER_FFT || VOXSHIFT_RESEARCH_RENDER_FFT_BANK
#if !defined(VOXSHIFT_STUDIO_RENDERER) || VOXSHIFT_STUDIO_RENDERER != 0 || \
    !defined(VOXSHIFT_GUIDED_STEREO_RENDERER) || VOXSHIFT_GUIDED_STEREO_RENDERER != 0 || \
    !defined(VOXSHIFT_RUNTIME_PROFILE) || VOXSHIFT_RUNTIME_PROFILE != 3 || \
    !defined(VOXSHIFT_RESEARCH_PAIRED_REAL_FFT) || VOXSHIFT_RESEARCH_PAIRED_REAL_FFT != 1 || \
    !defined(VOXSHIFT_RESEARCH_CACHED_READ_SESSION) || VOXSHIFT_RESEARCH_CACHED_READ_SESSION != 1
#error Render_FFT_policies_require_common_profile3_paired1_session1
#endif
#if !defined(VOXSHIFT_RESEARCH_PITCH_BACKEND) || VOXSHIFT_RESEARCH_PITCH_BACKEND != 2 || \
    !defined(VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP) || VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP != 1
#error Render_FFT_first_trials_require_backend2_startup1
#endif
#if defined(__FAST_MATH__) || (defined(__FINITE_MATH_ONLY__) && __FINITE_MATH_ONLY__ > 0)
#error Render_FFT_policies_require_ordinary_FP_semantics
#endif
#endif
#if VOXSHIFT_RESEARCH_FINITE_RENDER_FFT
#include <dsp_lab/runtime_finite_prepared_fft.hpp>
#elif VOXSHIFT_RESEARCH_RENDER_FFT_BANK
#include <dsp_lab/runtime_prepared_fft_bank.hpp>
#endif
// FINITE_RENDER28_END finite_include

#ifndef VOXSHIFT_RESEARCH_PAIRED_REAL_FFT
#define VOXSHIFT_RESEARCH_PAIRED_REAL_FFT 0
#endif
#if VOXSHIFT_RESEARCH_PAIRED_REAL_FFT
#include <dsp_lab/runtime_paired_real_fft.hpp>
#endif

namespace vox {

enum class CycleTransformMode { fixed2048, adaptiveSourceOversampled };

// Detached, opt-in policy; no engine/default, history, capture, reader or
// scheduling changes. Selection uses the CAPTURED source F0, not output F0.
// Keep the returned N with each generation and pass it on every transform.
class CycleTransformPolicy {
public:
    using Complex = std::complex<double>;
    static constexpr std::size_t commonSize = 2048;
    static constexpr std::size_t minimumSize = 64, maximumSize = 8192;
    static constexpr double minimumSampleRate = 8000., maximumSampleRate = 192000.;
    static constexpr double minimumSourceHz = 65., maximumSourceHz = 1000.;
    using MaxArray = std::array<Complex, maximumSize>;
// FINITE_RENDER28_BEGIN finite_plan_alias
#if VOXSHIFT_RESEARCH_FINITE_RENDER_FFT
    using AdaptivePlan = dsp_lab::runtime::FinitePreparedRadix2FFT<maximumSize,double>;
#elif VOXSHIFT_RESEARCH_RENDER_FFT_BANK
    using AdaptivePlan = dsp_lab::runtime::PreparedRadix2FFTBank<minimumSize,maximumSize,double>;
#endif
#if VOXSHIFT_RESEARCH_FINITE_RENDER_FFT || VOXSHIFT_RESEARCH_RENDER_FFT_BANK
    using AdaptivePaired = dsp_lab::runtime::PairedRealFFT<maximumSize,double,AdaptivePlan>;
#endif
// FINITE_RENDER28_END finite_plan_alias

    // Size selection does not change a plan or any generation. Invalid input
    // preserves output. Fixed mode deliberately retains N2048, including its
    // historical source-band limit at high rates / low F0. Adaptive mode uses
    // max(64,nextPow2(ceil(2*sampleRate/capturedSourceHz))), bounded at 8192.
    // N*F0 >=2*Fs provides phase-reader oversampling without raw-cycle
    // decimation; finite-sinc response/seams and playback aliasing still need
    // separate consumer checks. No source-band low-pass is substituted here.
    static bool chooseSize(double sampleRate, double capturedSourceHz,
                           CycleTransformMode mode, std::size_t& output) noexcept {
        if (!validMode(mode) || !std::isfinite(sampleRate) ||
            !std::isfinite(capturedSourceHz) || sampleRate < minimumSampleRate ||
            sampleRate > maximumSampleRate || capturedSourceHz < minimumSourceHz ||
            capturedSourceHz > maximumSourceHz) return false;
        std::size_t n = commonSize;
        if (mode == CycleTransformMode::adaptiveSourceOversampled) {
            const double required = std::ceil(2. * sampleRate / capturedSourceHz);
            n = minimumSize;
            while (double(n) < required && n < maximumSize) n *= 2;
            // An exact power-of-two quotient can round downward. Preserve the
            // physical oversampling bound even in that boundary case.
            if (double(n) * capturedSourceHz < 2. * sampleRate && n < maximumSize) n *= 2;
            if (double(n) * capturedSourceHz < 2. * sampleRate) return false;
        }
        output = n;
        return true;
    }

// FINITE_RENDER28_BEGIN bank_setup_comment
#if VOXSHIFT_RESEARCH_RENDER_FFT_BANK
    // Setup only: the shared bank prepares its supported logical-size children
    // here. Processing selects an already prepared child through runPrefix.
    // Invalid mode preserves previous preparation; serialize all use.
#else
    // Setup only; serialize against all transforms. Fixed-plan construction
    // prepares its tables; adaptive setup prepares ONE maximum-size shared
    // plan. Audio-time N changes use prefixes, never table regeneration.
    // No allocation occurs. Invalid mode preserves the previous preparation.
#endif
// FINITE_RENDER28_END bank_setup_comment
    bool prepare(CycleTransformMode mode = CycleTransformMode::fixed2048) noexcept {
        if (!validMode(mode)) return false;
        if (mode == CycleTransformMode::adaptiveSourceOversampled &&
            !adaptive_.prepare(maximumSize)) return false;
        mode_ = mode;
        prepared_ = true;
        return true;
    }
    // No signal history exists. Reset invalidates preparation only.
    void reset() noexcept { prepared_ = false; }
    bool prepared() const noexcept { return prepared_; }
    CycleTransformMode mode() const noexcept { return mode_; }

    // Natural-order complex input/output. Forward coefficients at every N use
    // the original unnormalized N2048 scale: FFT(input)*2048/N. Thus C1 and
    // peak metadata can be compared/blended between different-size generations.
    // All bins, including DC and negative frequencies, receive the same scale.
    bool forwardCommon(const Complex* input, std::size_t inputAvailable,
                       Complex* output, std::size_t outputAvailable,
                       std::size_t activeSize) noexcept {
        return transform(input, inputAvailable, output, outputAvailable, activeSize, false);
    }
    // Copy common-scale coefficients, multiply the copy by N/2048, then use
    // the shared 1/N inverse. A separate input remains unchanged. Own member
    // scratch supports in-place/overlapping input and output without alias casts.
    bool inverseCommon(const Complex* input, std::size_t inputAvailable,
                       Complex* output, std::size_t outputAvailable,
                       std::size_t activeSize) noexcept {
        return transform(input, inputAvailable, output, outputAvailable, activeSize, true);
    }
    bool forwardCommon(Complex* values, std::size_t available, std::size_t activeSize) noexcept {
        return forwardCommon(values, available, values, available, activeSize);
    }
    bool inverseCommon(Complex* values, std::size_t available, std::size_t activeSize) noexcept {
        return inverseCommon(values, available, values, available, activeSize);
    }
    bool forwardCommon(MaxArray& values, std::size_t activeSize) noexcept {
        return forwardCommon(values.data(), values.size(), activeSize);
    }
    bool inverseCommon(MaxArray& values, std::size_t activeSize) noexcept {
        return inverseCommon(values.data(), values.size(), activeSize);
    }
    bool forwardCommon(const MaxArray& input, MaxArray& output, std::size_t activeSize) noexcept {
        return forwardCommon(input.data(), input.size(), output.data(), output.size(), activeSize);
    }
    bool inverseCommon(const MaxArray& input, MaxArray& output, std::size_t activeSize) noexcept {
        return inverseCommon(input.data(), input.size(), output.data(), output.size(), activeSize);
    }

#if VOXSHIFT_RESEARCH_PAIRED_REAL_FFT
    // Optional two-real route. All N/history/cadence/common-scale choices are
    // unchanged. A rejected range/shape uses the literal old route in caller.
    bool forwardRealPair(MaxArray& left,MaxArray& right,std::size_t n) noexcept {
        if(mode_!=CycleTransformMode::adaptiveSourceOversampled||
           !validRun(left.data(),left.size(),right.data(),right.size(),n))return false;
// FINITE_RENDER28_BEGIN paired_forward
#if VOXSHIFT_RESEARCH_FINITE_RENDER_FFT || VOXSHIFT_RESEARCH_RENDER_FFT_BANK
        if(!AdaptivePaired::forward(
#else
        if(!dsp_lab::runtime::PairedRealFFT<maximumSize,double>::forward(
#endif
// FINITE_RENDER28_END paired_forward
            adaptive_,left.data(),right.data(),maximumSize,left.data(),right.data(),
            adaptiveScratch_.data(),maximumSize,n,16777216.))return false;
        if(n!=commonSize){const double scale=double(commonSize)/double(n);
            for(std::size_t i=0;i<n;++i){left[i]*=scale;right[i]*=scale;}}
        return true;
    }
    bool inverseRealPair(MaxArray& left,MaxArray& right,std::size_t n) noexcept {
        if(mode_!=CycleTransformMode::adaptiveSourceOversampled||
           !validRun(left.data(),left.size(),right.data(),right.size(),n))return false;
// FINITE_RENDER28_BEGIN paired_inverse
#if VOXSHIFT_RESEARCH_FINITE_RENDER_FFT || VOXSHIFT_RESEARCH_RENDER_FFT_BANK
        return AdaptivePaired::inverse(
#else
        return dsp_lab::runtime::PairedRealFFT<maximumSize,double>::inverse(
#endif
// FINITE_RENDER28_END paired_inverse
            adaptive_,left.data(),right.data(),maximumSize,left.data(),right.data(),
            adaptiveScratch_.data(),maximumSize,n,16777216.,
            n==commonSize?1.:double(n)/double(commonSize));
    }
#endif

// FINITE_RENDER28_BEGIN suspended_statistics
#if VOXSHIFT_RESEARCH_FINITE_RENDER_FFT
    // Suspended/serialized only: actual shared finite-plan statistics by value.
    auto suspendedFiniteRenderFftStatistics() const noexcept { return adaptive_.statistics(); }
#endif
#if VOXSHIFT_RESEARCH_RENDER_FFT_BANK
    // Ascending logical sizes 64..8192; these are actual shared per-size counts.
    auto suspendedRenderFftBankStatistics() const noexcept { return adaptive_.statistics(); }
#endif
// FINITE_RENDER28_END suspended_statistics
private:
    static bool validMode(CycleTransformMode mode) noexcept {
        return mode == CycleTransformMode::fixed2048 || mode == CycleTransformMode::adaptiveSourceOversampled;
    }
    bool validRun(const Complex* input, std::size_t inputAvailable,
                  const Complex* output, std::size_t outputAvailable, std::size_t n) const noexcept {
        return prepared_ && input && output && n >= minimumSize && n <= maximumSize &&
            (n & (n - 1)) == 0 && inputAvailable >= n && outputAvailable >= n &&
            (mode_ == CycleTransformMode::fixed2048 ? n == commonSize : adaptive_.prepared());
    }
    // All preconditions are checked before scratch OR caller writes. Entries
    // output[N..outputAvailable) are untouched. Finite sample/coefficients are
    // the caller's precondition; this adapter does not sanitize FFT arithmetic.
    // Runtime calls allocate nothing, use no transcendentals/locks/I/O and add
    // no audio queue. Scratch makes one policy instance non-reentrant; keep it
    // off the callback stack and serialize use across channels/generations.
    bool transform(const Complex* input, std::size_t inputAvailable,
                   Complex* output, std::size_t outputAvailable,
                   std::size_t n, bool inverse) noexcept {
        if (!validRun(input, inputAvailable, output, outputAvailable, n)) return false;
        if (mode_ == CycleTransformMode::fixed2048) {
            for (std::size_t i = 0; i < commonSize; ++i) fixedScratch_[i] = input[i];
            // Do not replace this combined fixed-plan boundary, reinterpret
            // an 8192-element array as 2048, or add identity scale arithmetic.
            fixed_.run(fixedScratch_, inverse);
            for (std::size_t i = 0; i < commonSize; ++i) output[i] = fixedScratch_[i];
            return true;
        }
        if (inverse && n != commonSize) {
            const double scale = double(n) / double(commonSize);
            for (std::size_t i = 0; i < n; ++i) adaptiveScratch_[i] = input[i] * scale;
        } else {
            for (std::size_t i = 0; i < n; ++i) adaptiveScratch_[i] = input[i];
        }
        if (!adaptive_.runPrefix(adaptiveScratch_, n, inverse)) return false;
        if (!inverse && n != commonSize) {
            const double scale = double(commonSize) / double(n);
            for (std::size_t i = 0; i < n; ++i) adaptiveScratch_[i] *= scale;
        }
        for (std::size_t i = 0; i < n; ++i) output[i] = adaptiveScratch_[i];
        return true;
    }

    dsp_lab::runtime::Radix2FFT<int(commonSize), double> fixed_;
// FINITE_RENDER28_BEGIN adaptive_member
#if VOXSHIFT_RESEARCH_FINITE_RENDER_FFT || VOXSHIFT_RESEARCH_RENDER_FFT_BANK
    AdaptivePlan adaptive_;
#else
    dsp_lab::runtime::PreparedRadix2FFT<maximumSize, double> adaptive_;
#endif
// FINITE_RENDER28_END adaptive_member
    std::array<Complex, commonSize> fixedScratch_{};
    MaxArray adaptiveScratch_{};
    CycleTransformMode mode_ = CycleTransformMode::fixed2048;
    bool prepared_ = false;
};

} // namespace vox
