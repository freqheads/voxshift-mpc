// VoxShift cycle-envelope research policy. SPDX-License-Identifier: MIT
#pragma once
#include "VoxShiftRuntimePolicy.h"
#include <dsp_lab/runtime_smoothing.hpp>
#include <dsp_lab/runtime_spline.hpp>
#if VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE
#include <dsp_lab/runtime_bounded_hypot.hpp>
#endif
#if defined(VOXSHIFT_RESEARCH_BOUNDED_NATURAL_EXP) && VOXSHIFT_RESEARCH_BOUNDED_NATURAL_EXP
#include <dsp_lab/runtime_bounded_exp.hpp>
#endif
#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <limits>

// Optional extended-envelope capture optimization. No arithmetic approximation.
#ifndef VOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE
#define VOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE 0
#endif
#if VOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE != 0 && VOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE != 1
#error VOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE_requires_0_or_1
#endif

// Optional exact ordered coefficients for full vocal-envelope windows.
#ifndef VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS
#define VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS 0
#endif
#if VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS != 0 && VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS != 1
#error VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS_requires_0_or_1
#endif

// Optional capture composition: report the exact accepted peak, never floor/ratio.
#ifndef VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE
#define VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE 0
#endif
#if VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE != 0 && VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE != 1
#error VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE_requires_0_or_1
#endif

// Optional natural-envelope normalization approximation. The ordinary public
// targetCoefficient contract remains literal; only the explicitly preconditioned
// analysed-source entry point may replace exp(log(magnitude)) with magnitude.
#ifndef VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE
#define VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE 0
#endif
#if VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE != 0 && VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE != 1
#error VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE
#if VOXSHIFT_RUNTIME_PROFILE != 3
#error Natural_source_magnitude_requires_research_runtime_profile3
#endif
#if defined(__FAST_MATH__) || (defined(__FINITE_MATH_ONLY__) && __FINITE_MATH_ONLY__)
#error Natural_source_magnitude_requires_no_fast_math_or_finite_only_assumptions
#endif
#endif

// Optional Natural target scaling regrouping. This changes floating rounding.
// The caller retains the analysed-source/RNE contract; all other paths are literal.
#ifndef VOXSHIFT_RESEARCH_NATURAL_SINGLE_DIVIDE
#define VOXSHIFT_RESEARCH_NATURAL_SINGLE_DIVIDE 0
#endif
#if VOXSHIFT_RESEARCH_NATURAL_SINGLE_DIVIDE != 0 && VOXSHIFT_RESEARCH_NATURAL_SINGLE_DIVIDE != 1
#error VOXSHIFT_RESEARCH_NATURAL_SINGLE_DIVIDE_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_NATURAL_SINGLE_DIVIDE && !VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE
#error Natural_single_divide_requires_Natural_source_magnitude
#endif

// Optional caller-local reuse of the exact original source-bin magnitude.
#ifndef VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE
#define VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE 0
#endif
#if VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE != 0 && VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE != 1
#error VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE_requires_0_or_1
#endif

// Optional compact exact RNE index factors; generic arithmetic lives in DSP Lab.
#ifndef VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
#define VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS 0
#endif
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS != 0 && VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS != 1
#error VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
#if VOXSHIFT_RUNTIME_PROFILE != 3
#error Compact_RNE_spline_factors_require_research_runtime_profile3
#endif
#if defined(__FAST_MATH__) || (defined(__FINITE_MATH_ONLY__) && __FINITE_MATH_ONLY__)
#error Compact_RNE_spline_factors_require_no_fast_math_or_finite_only_assumptions
#endif
#endif

namespace vox {

#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
// Immutable caller-owned setup; lifetime and RNE promise are explicit at call sites.
using NaturalSplineFactors = dsp_lab::runtime::UniformNaturalCubicSplineCompactRneFactors<16, double>;
#endif

// This policy is deliberately detached from RealtimeEngine. R4 remains the
// default selection. The two vocal widths are prospective design profiles,
// not measured vocal-quality presets or a replacement for engine acceptance.
#ifndef VOXSHIFT_RESEARCH_BOUNDED_NATURAL_EXP
#define VOXSHIFT_RESEARCH_BOUNDED_NATURAL_EXP 0
#endif
#if VOXSHIFT_RESEARCH_BOUNDED_NATURAL_EXP != 0 && VOXSHIFT_RESEARCH_BOUNDED_NATURAL_EXP != 1
#error Bounded_Natural_exp_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_BOUNDED_NATURAL_EXP
#if VOXSHIFT_RUNTIME_PROFILE != 3 || !VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE
#error Bounded_Natural_exp_requires_profile3_and_Natural_source_magnitude
#endif
#endif
enum class CycleEnvelopeProfile { r4SignificantLines, vocal180Hz2F0, vocal300Hz3F0, sourceLineNaturalCubic };

#if VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE
#if VOXSHIFT_RUNTIME_PROFILE != 3 || !VOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE || !VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE || !VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE || !VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE
#error Bounded_complex_magnitude_requires_profile3_and_the_complete_Natural_magnitude_reuse_composition
#endif
// VoxShift selects where the shared approximation is admitted. Only Natural
// source/target measurements participate; other profiles retain literal abs.
// Caller promises stable binary64 RNE and masked traps, including ARM FZ0/1.
// Value accuracy is bounded; library errno/status/trap parity is not promised.
inline double cycleEnvelopeMeasuredMagnitude(const std::complex<double>& value,
        CycleEnvelopeProfile profile) noexcept {
    if (profile == CycleEnvelopeProfile::sourceLineNaturalCubic)
        return dsp_lab::runtime::experimental::boundedNormalHypot(value.real(), value.imag(),
            dsp_lab::runtime::experimental::HypotRnePolicy{}).value;
    return std::abs(value);
}
#endif

template<int Capacity>
class BasicCycleEnvelopePolicy {
public:
    using Complex = std::complex<double>;
    static_assert(Capacity >= 1, "A cycle envelope needs at least one harmonic");
    static constexpr int maximumHarmonics = Capacity; // Excludes DC/Nyquist bins.
    static constexpr double minimumSourceHz = 65., maximumSourceHz = 1000.;
    static constexpr double minimumPitchRatio = .125, maximumPitchRatio = 8.;
    static constexpr double minimumFormantRatio = .25, maximumFormantRatio = 4.;
    static constexpr double r4FloorRatio = .001; // -60 dB amplitude; R4 carrier gate.
    static constexpr double vocalFloorRatio = .0001; // -80 dB amplitude; no carrier gate.

    // Setup/reset are allocation-free; fixed-capacity storage belongs outside
    // the callback stack. Reprepare when changing profile; access is serialized.
    bool prepare(CycleEnvelopeProfile profile = CycleEnvelopeProfile::r4SignificantLines) noexcept {
        if (profile != CycleEnvelopeProfile::r4SignificantLines &&
            profile != CycleEnvelopeProfile::vocal180Hz2F0 &&
            profile != CycleEnvelopeProfile::vocal300Hz3F0 &&
            profile != CycleEnvelopeProfile::sourceLineNaturalCubic) return false;
        profile_ = profile;
        reset();
        return true;
    }
    void reset() noexcept {
#if VOXSHIFT_RUNTIME_PROFILE != 0
        // Extended engine metadata gates every read; analyse overwrites live entries.
        if constexpr (Capacity != 4095) {
            logMagnitude_.fill(0.); scratchLog_.fill(0.); significant_.fill(0);
        }
#else
        logMagnitude_.fill(0.); scratchLog_.fill(0.); significant_.fill(0);
#endif
        count_ = maximum_ = 0;
        sourceHz_ = radiusHz_ = floor_ = logFloor_ = 0.;
        valid_ = false;
        spline_.reset();
    }

#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
    // The owner is borrowed only for this call. Ordinary entry points retain
    // their exact typed signatures. A non-ready owner uses ordinary prepare.
    bool analyseWithCompactRneFactors(const NaturalSplineFactors& factors,
            const Complex* spectrum, std::size_t bins, int maximum, double sourceHz) noexcept {
#if VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
        return analyseReportingPeak(spectrum, bins, maximum, sourceHz, nullptr, &factors);
#else
        return analyseForCompactRneFactors(spectrum, bins, maximum, sourceHz, &factors);
#endif
    }
#if VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
    bool analyseWithCompactRneFactors(const NaturalSplineFactors& factors,
            const Complex* spectrum, std::size_t bins, int maximum, double sourceHz,
            double& acceptedPeak) noexcept {
        return analyseReportingPeak(spectrum, bins, maximum, sourceHz, &acceptedPeak, &factors);
    }
#endif
#endif

    // Source bins are an unnormalized complex cycle FFT (any common finite
    // scale works). Read only bins 1..maximum; DC and negative bins are ignored.
    // F0 is captured-cycle Hz, not output F0 or a later tracker estimate.
    // maximum is 1..Capacity, bins >= maximum+1, sourceHz is 65..1000 Hz.
    // Invalid input returns false and preserves the previous accepted model.
    // Silence (peak <= 1e-12) succeeds and clears model validity. No history,
    // temporal smoothing, sample queue, allocations, locks, I/O or FFT occurs.
#if VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
    bool analyse(const Complex* spectrum, std::size_t bins, int maximum, double sourceHz) noexcept {
        return analyseReportingPeak(spectrum, bins, maximum, sourceHz, nullptr);
    }
    // Output changes only on success, including the exact sub-threshold peak
    // when silence clears model validity. No persistent peak field is added.
    bool analyse(const Complex* spectrum, std::size_t bins, int maximum, double sourceHz,
                 double& acceptedPeak) noexcept {
        return analyseReportingPeak(spectrum, bins, maximum, sourceHz, &acceptedPeak);
    }
private:
    bool analyseReportingPeak(const Complex* spectrum, std::size_t bins, int maximum,
                              double sourceHz, double* acceptedPeak
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
                              , const NaturalSplineFactors* naturalFactors = nullptr
#endif
                              ) noexcept {
#else
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
    bool analyse(const Complex* spectrum, std::size_t bins, int maximum, double sourceHz) noexcept {
        return analyseForCompactRneFactors(spectrum, bins, maximum, sourceHz, nullptr);
    }
private:
    bool analyseForCompactRneFactors(const Complex* spectrum, std::size_t bins, int maximum,
                                    double sourceHz, const NaturalSplineFactors* naturalFactors) noexcept {
#else
    bool analyse(const Complex* spectrum, std::size_t bins, int maximum, double sourceHz) noexcept {
#endif
#endif
#if VOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE && VOXSHIFT_RUNTIME_PROFILE != 0
        if constexpr (Capacity == 4095)
#if VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
            return analyseCachedMagnitude(spectrum, bins, maximum, sourceHz, acceptedPeak
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
                , naturalFactors
#endif
                );
#else
            return analyseCachedMagnitude(spectrum, bins, maximum, sourceHz
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
                , naturalFactors
#endif
                );
#endif
#endif
        if (!spectrum || maximum < 1 || maximum > maximumHarmonics ||
            bins <= std::size_t(maximum) || !std::isfinite(sourceHz) ||
            sourceHz < minimumSourceHz || sourceHz > maximumSourceHz) return false;
        double peak = 0.;
        for (int h = 1; h <= maximum; ++h) {
            const auto& value = spectrum[std::size_t(h)];
            const double magnitude = std::abs(value);
            if (!std::isfinite(value.real()) || !std::isfinite(value.imag()) || !std::isfinite(magnitude)) return false;
            peak = std::max(peak, magnitude);
        }
#if VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
        if (!(peak > 1.e-12)) { reset(); if (acceptedPeak) *acceptedPeak = peak; return true; }
#else
        if (!(peak > 1.e-12)) { reset(); return true; }
#endif
        const bool natural = profile_ == CycleEnvelopeProfile::sourceLineNaturalCubic;
        const bool r4 = profile_ == CycleEnvelopeProfile::r4SignificantLines || natural;
        const double floor = peak * (r4 ? r4FloorRatio : vocalFloorRatio);
        const double logFloor = std::log(floor);
        // Bound the experimental width in physical Hz AND source harmonics.
        // Triangular radius is half support: max(180 Hz, 2 F0), or
        // max(300 Hz, 3 F0). F0 >=65 keeps ceil(radius/F0) <=5.
        const double radiusHz = r4 ? 0. : profile_ == CycleEnvelopeProfile::vocal180Hz2F0 ?
            std::max(180., 2. * sourceHz) : std::max(300., 3. * sourceHz);
        for (int h = 1; h <= maximum; ++h) {
            const double magnitude = std::abs(spectrum[std::size_t(h)]);
            scratchLog_[std::size_t(h)] = r4 ? (magnitude >= floor ? std::log(magnitude) : 0.) :
                std::log(std::max(magnitude, floor));
        }
        // All possible failures were checked above. Commit with bounded arrays.
        count_ = 0;
        if (r4) {
#if VOXSHIFT_RUNTIME_PROFILE != 0
            // Only fresh significant indices are queried in the extended engine.
            if constexpr (Capacity != 4095) logMagnitude_.fill(0.);
#else
            logMagnitude_.fill(0.);
#endif
            for (int h = 1; h <= maximum; ++h) if (std::abs(spectrum[std::size_t(h)]) >= floor) {
                logMagnitude_[std::size_t(h)] = scratchLog_[std::size_t(h)];
                significant_[std::size_t(count_++)] = h;
            }
            if (natural) {
                spline_.reset();
                // Keep every significant source knot exactly. Missing lines
                // become uniform knots using R4's existing log-linear bridge;
                // no below-floor measurement is fitted as a new resonance.
                // The shared fitter invalidates itself on every attempt: this
                // policy must be prepared in an unpublished generation.
                const int first = significant_[0], last = significant_[std::size_t(count_ - 1)];
                int segment = 0;
                for (int h = first; h <= last; ++h) {
                    while (segment + 1 < count_ && significant_[std::size_t(segment + 1)] <= h) ++segment;
                    const int a = significant_[std::size_t(segment)];
                    double value = logMagnitude_[std::size_t(a)];
                    if (h != a) {
                        const int b = significant_[std::size_t(segment + 1)];
                        const double fraction = (h - a) / double(b - a);
                        value += fraction * (logMagnitude_[std::size_t(b)] - value);
                    }
                    scratchLog_[std::size_t(h - first)] = value;
                }
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
                if (last > first && !prepareNaturalSpline(naturalFactors, scratchLog_.data(), std::size_t(last - first + 1), double(first))) {
#else
                if (last > first && !spline_.prepare(scratchLog_.data(), std::size_t(last - first + 1), double(first), 1.)) {
#endif
                    valid_ = false;
                    return false;
                }
            }
        } else {
            const double radius = radiusHz / sourceHz;
            const int reach = int(std::ceil(radius)); // <=5; at most11 visits/harmonic.
#if VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS
            // Interior windows have the same integer offsets in the same order.
            // Prepare only when such a window exists; edges retain the literal
            // available-bin accumulation and its original delta-smooth call.
            std::array<double, 11> interiorCoefficients{};
            const bool hasInterior = maximum >= 2 * reach + 1;
            if (hasInterior) {
                double weight = 0.;
                for (int offset = -reach; offset <= reach; ++offset) {
                    const double w = std::max(0., 1. - std::abs(double(offset)) / radius);
                    if (w > 0.) {
                        weight += w;
                        interiorCoefficients[std::size_t(offset + reach)] = w / weight;
                    }
                }
            }
#endif
            for (int h = 1; h <= maximum; ++h) {
                double sum = 0., weight = 0.;
#if VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS
                if (hasInterior && h > reach && h <= maximum - reach) {
                    for (int j = h - reach; j <= h + reach; ++j) {
                        const double coefficient = interiorCoefficients[std::size_t(j - h + reach)];
                        if (coefficient > 0.)
                            sum = dsp_lab::runtime::smooth(sum, scratchLog_[std::size_t(j)], coefficient);
                    }
                } else
#endif
                for (int j = std::max(1, h - reach); j <= std::min(maximum, h + reach); ++j) {
                    const double w = std::max(0., 1. - std::abs(double(j - h)) / radius);
                    // Compose the maintained delta-smoothing arithmetic as an
                    // online weighted log mean. Edge weights renormalize over
                    // real measured bins; no fictitious low/high source lines.
                    if (w > 0.) {
                        weight += w;
                        sum = dsp_lab::runtime::smooth(sum, scratchLog_[std::size_t(j)], w / weight);
                    }
                }
                logMagnitude_[std::size_t(h)] = std::max(logFloor, sum);
            }
        }
        maximum_ = maximum; sourceHz_ = sourceHz; radiusHz_ = radiusHz;
        floor_ = floor; logFloor_ = logFloor; valid_ = true;
#if VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
        if (acceptedPeak) *acceptedPeak = peak;
#endif
        return true;
    }
#if (VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0) || VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
public:
#endif

    // Query units are SOURCE harmonic index; the formant law queries h*P/F.
    // R4 retains significant-line interpolation and constant endpoint tails.
    // Vocal profiles interpolate the smooth log grid; below h=1 hold first,
    // above maximum taper in log amplitude to the -80 dB floor over one radius.
    // This floor is an envelope denominator/support policy, not added audio.
    double logEnvelope(double harmonic) const noexcept {
        if (!valid_) return 0.;
        if (!std::isfinite(harmonic)) return logFloor_;
        if (profile_ == CycleEnvelopeProfile::sourceLineNaturalCubic) {
            const int first = significant_[0], last = significant_[std::size_t(count_ - 1)];
            if (harmonic <= first) return logMagnitude_[std::size_t(first)];
            if (harmonic >= last) return logMagnitude_[std::size_t(last)];
            double value = 0.;
            return spline_.evaluate(harmonic, value) ? value : std::numeric_limits<double>::quiet_NaN();
        }
        if (profile_ == CycleEnvelopeProfile::r4SignificantLines) {
            const int first = significant_[0], last = significant_[std::size_t(count_ - 1)];
            if (harmonic <= first) return logMagnitude_[std::size_t(first)];
            if (harmonic >= last) return logMagnitude_[std::size_t(last)];
            int low = 0, high = count_ - 1;
            while (high - low > 1) {
                const int middle = (low + high) / 2;
                if (significant_[std::size_t(middle)] <= harmonic) low = middle; else high = middle;
            }
            const int a = significant_[std::size_t(low)], b = significant_[std::size_t(high)];
            const double fraction = (harmonic - a) / double(b - a);
            // Preserve R4 arithmetic rather than replacing it by another form.
            return logMagnitude_[std::size_t(a)] + fraction * (logMagnitude_[std::size_t(b)] - logMagnitude_[std::size_t(a)]);
        }
        if (harmonic <= 1.) return logMagnitude_[1];
        if (harmonic >= maximum_) {
            const double fraction = std::min(1., (harmonic - maximum_) * sourceHz_ / radiusHz_);
            if (fraction >= 1.) return logFloor_;
            return dsp_lab::runtime::smooth(logMagnitude_[std::size_t(maximum_)], logFloor_, fraction);
        }
        const int a = int(harmonic);
        return dsp_lab::runtime::smooth(logMagnitude_[std::size_t(a)], logMagnitude_[std::size_t(a + 1)], harmonic - a);
    }

    // Form a target bin from the ORIGINAL complex source bin. P and F are
    // finite ratios P in [.125,8] (automatic correction clamps at +/-36st)
    // and F in [.25,4] (legacy effective formant clamps at +/-24st). The
    // nominal UI ratios remain [.5,2]; h is the original index1..maximum.
    // The source-envelope query h*P/F reaches 32*h without integer indexing
    // outside the model. Physical OUTPUT Nyquist and packing are caller policies.
    // R4 retains its -60dB gate and C/E*E arithmetic. Vocal modes preserve all
    // nonzero carriers, including their phase; P==F is exact complex identity.
    // No fundamental injection, gain fitting, normalization or limiter exists.
    // Invalid input or nonfinite arithmetic returns false with output untouched;
    // silent models return exact complex zero. The accepted model never changes.
    bool targetCoefficient(const Complex& source, int h, double P, double F, Complex& output) const noexcept {
        if (!std::isfinite(source.real()) || !std::isfinite(source.imag()) ||
            !std::isfinite(P) || !std::isfinite(F) ||
            P < minimumPitchRatio || P > maximumPitchRatio ||
            F < minimumFormantRatio || F > maximumFormantRatio ||
            h < 1 || h > maximumHarmonics || (valid_ && h > maximum_)) return false;
        Complex value{};
        if (valid_) {
            const bool r4 = profile_ == CycleEnvelopeProfile::r4SignificantLines ||
                profile_ == CycleEnvelopeProfile::sourceLineNaturalCubic;
            const double magnitude = std::abs(source);
            if (!std::isfinite(magnitude)) return false;
            if (r4 && magnitude >= floor_) {
                const double sourceEnvelope = std::max(std::exp(logEnvelope(h)), floor_);
                const double targetEnvelope = std::exp(logEnvelope(h * P / F));
                value = (source / sourceEnvelope) * targetEnvelope;
            } else if (!r4) {
                if (P == F || magnitude == 0.) value = source;
                else value = source * std::exp(logEnvelope(h * P / F) - logEnvelope(h));
            }
        }
        if (!std::isfinite(value.real()) || !std::isfinite(value.imag())) return false;
        output = value;
        return true;
    }

#if VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE
    // Explicit caller precondition: source is exactly spectrum[h] from the most
    // recent successful analyse(), unchanged since analysis, and magnitude is
    // the same measured magnitude result. By default this is std::abs(source);
    // bounded-complex-magnitude builds use cycleEnvelopeMeasuredMagnitude for
    // the extended Capacity4095 Natural analysis and its engine caller together.
    // Other capacities keep literal analysis and require its literal result.
    // The caller retains FE_TONEAREST.
    // This does NOT accept an arbitrary carrier or a later-generation source.
    // Natural significant integer h is an exact copied log(magnitude) knot.
    // A bounded, declared roundoff approximation removes only its exp/log-knot
    // roundtrip. Other profiles, silent models and unsupported scales retain the
    // ordinary method. The optional single-divide selector below may regroup bounded target scaling.
    bool targetCoefficientFromAnalysedSource(const Complex& source, double magnitude,
            int h, double P, double F, Complex& output) const noexcept {
        if (profile_ != CycleEnvelopeProfile::sourceLineNaturalCubic || !valid_ ||
            !(magnitude >= 0x1p-48 && magnitude <= 0x1p48) || magnitude < floor_) {
#if VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
            // Composition: exact caller-magnitude fallback outside 082 eligibility.
            return targetCoefficientWithOriginalMagnitude(source, magnitude, h, P, F, output);
#else
            return targetCoefficient(source, h, P, F, output);
#endif
        }
        if (!std::isfinite(source.real()) || !std::isfinite(source.imag()) ||
            !std::isfinite(P) || !std::isfinite(F) ||
            P < minimumPitchRatio || P > maximumPitchRatio ||
            F < minimumFormantRatio || F > maximumFormantRatio ||
            h < 1 || h > maximumHarmonics || h > maximum_) return false;
#if VOXSHIFT_RESEARCH_BOUNDED_NATURAL_EXP
        const double targetLogEnvelope = logEnvelope(h * P / F);
        double targetEnvelope;
        if (!dsp_lab::runtime::experimental::tryNormalDomainExp<9>(targetLogEnvelope, targetEnvelope))
            targetEnvelope = std::exp(targetLogEnvelope);
#else
        const double targetEnvelope = std::exp(logEnvelope(h * P / F));
#endif
#if VOXSHIFT_RESEARCH_NATURAL_SINGLE_DIVIDE
        // Both positive scales are bounded normal doubles. Ratio is within
        // [2^-96,2^96]; retain the original expression outside this domain.
        // Source components may underflow differently; complex relative error
        // and complete-consumer gates qualify this declared approximation.
        const Complex value = targetEnvelope >= 0x1p-48 && targetEnvelope <= 0x1p48
            ? source * (targetEnvelope / magnitude)
            : (source / magnitude) * targetEnvelope;
#else
        const Complex value = (source / magnitude) * targetEnvelope;
#endif
        if (!std::isfinite(value.real()) || !std::isfinite(value.imag())) return false;
        output = value;
        return true;
    }
#endif

#if VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
    // Caller contract: originalMagnitude is the exact same selected measurement
    // from this ORIGINAL, same-channel/same-index bin in the same
    // serialized operation and rounding environment. No intervening source
    // mutation, scaling, phase replacement, profile/model change or stale read
    // is permitted. Finite nonnegative magnitude alone cannot prove that
    // relation without repeating it: a finite mismatch is out of contract.
    // Selection is literal std::abs, except the explicitly opted-in extended
    // Capacity4095 Natural engine composition uses cycleEnvelopeMeasuredMagnitude.
    // The caller may pass a nonfinite measured result so the retained rejection
    // can run; all original source/control/bounds/output validation remains.
    // Validity, floor and profile are always read from this accepted policy.
    bool targetCoefficientWithOriginalMagnitude(const Complex& source, double originalMagnitude, int h, double P, double F, Complex& output) const noexcept {
        if (!std::isfinite(source.real()) || !std::isfinite(source.imag()) ||
            !std::isfinite(P) || !std::isfinite(F) ||
            P < minimumPitchRatio || P > maximumPitchRatio ||
            F < minimumFormantRatio || F > maximumFormantRatio ||
            h < 1 || h > maximumHarmonics || (valid_ && h > maximum_)) return false;
        Complex value{};
        if (valid_) {
            const bool r4 = profile_ == CycleEnvelopeProfile::r4SignificantLines ||
                profile_ == CycleEnvelopeProfile::sourceLineNaturalCubic;
            const double magnitude = originalMagnitude;
            if (!std::isfinite(magnitude) || magnitude < 0.) return false;
            if (r4 && magnitude >= floor_) {
                const double sourceEnvelope = std::max(std::exp(logEnvelope(h)), floor_);
                const double targetEnvelope = std::exp(logEnvelope(h * P / F));
                value = (source / sourceEnvelope) * targetEnvelope;
            } else if (!r4) {
                if (P == F || magnitude == 0.) value = source;
                else value = source * std::exp(logEnvelope(h * P / F) - logEnvelope(h));
            }
        }
        if (!std::isfinite(value.real()) || !std::isfinite(value.imag())) return false;
        output = value;
        return true;
    }
#endif

    CycleEnvelopeProfile profile() const noexcept { return profile_; }
    bool valid() const noexcept { return valid_; }
    int maximumHarmonic() const noexcept { return maximum_; }
    double sourceHz() const noexcept { return sourceHz_; }
    double radiusHz() const noexcept { return radiusHz_; }
    double magnitudeFloor() const noexcept { return floor_; }

private:
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
    // Called only from the two existing Natural preparation sites. The bank
    // supplies index factors; all numeric fitting/evaluation stays in DSP Lab.
    bool prepareNaturalSpline(const NaturalSplineFactors* factors, const double* values,
                              std::size_t count, double origin) noexcept {
        if (factors && factors->ready())
            return spline_.prepareWithCompactRneFactors(*factors, values, count, origin, 1.);
        return spline_.prepare(values, count, origin, 1.);
    }
#endif
#if VOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE && VOXSHIFT_RUNTIME_PROFILE != 0
    // Extended, optional path: reuse existing scratch storage for validated
    // magnitudes, then logs/knots. The original public analyse body stays below
    // its guarded dispatch and remains the detached/default implementation.
#if VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
    bool analyseCachedMagnitude(const Complex* spectrum, std::size_t bins, int maximum,
                                double sourceHz, double* acceptedPeak
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
                                , const NaturalSplineFactors* naturalFactors
#endif
                                ) noexcept {
#else
    bool analyseCachedMagnitude(const Complex* spectrum, std::size_t bins, int maximum, double sourceHz
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
                                , const NaturalSplineFactors* naturalFactors
#endif
                                ) noexcept {
#endif
        if (!spectrum || maximum < 1 || maximum > maximumHarmonics ||
            bins <= std::size_t(maximum) || !std::isfinite(sourceHz) ||
            sourceHz < minimumSourceHz || sourceHz > maximumSourceHz) return false;
        double peak = 0.;
        for (int h = 1; h <= maximum; ++h) {
            const auto& value = spectrum[std::size_t(h)];
#if VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE
            const double magnitude = cycleEnvelopeMeasuredMagnitude(value, profile_);
#else
            const double magnitude = std::abs(value);
#endif
            if (!std::isfinite(value.real()) || !std::isfinite(value.imag()) || !std::isfinite(magnitude)) return false;
            // Scratch is not part of the accepted model; invalid input below
            // may overwrite it without changing queries or the copied spline.
            scratchLog_[std::size_t(h)] = magnitude;
            peak = std::max(peak, magnitude);
        }
#if VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
        if (!(peak > 1.e-12)) { reset(); if (acceptedPeak) *acceptedPeak = peak; return true; }
#else
        if (!(peak > 1.e-12)) { reset(); return true; }
#endif
        const bool natural = profile_ == CycleEnvelopeProfile::sourceLineNaturalCubic;
        const bool r4 = profile_ == CycleEnvelopeProfile::r4SignificantLines || natural;
        const double floor = peak * (r4 ? r4FloorRatio : vocalFloorRatio);
        const double logFloor = std::log(floor);
        // Bound the experimental width in physical Hz AND source harmonics.
        // Triangular radius is half support: max(180 Hz, 2 F0), or
        // max(300 Hz, 3 F0). F0 >=65 keeps ceil(radius/F0) <=5.
        const double radiusHz = r4 ? 0. : profile_ == CycleEnvelopeProfile::vocal180Hz2F0 ?
            std::max(180., 2. * sourceHz) : std::max(300., 3. * sourceHz);
        if (!r4) for (int h = 1; h <= maximum; ++h) {
            const double magnitude = scratchLog_[std::size_t(h)];
            scratchLog_[std::size_t(h)] = std::log(std::max(magnitude, floor));
        }
        // Complete input finite validation precedes all accepted-model writes.
        // Natural-spline preparation retains its established failure policy.
        count_ = 0;
        if (r4) {
#if VOXSHIFT_RUNTIME_PROFILE != 0
            // Only fresh significant indices are queried in the extended engine.
            if constexpr (Capacity != 4095) logMagnitude_.fill(0.);
#else
            logMagnitude_.fill(0.);
#endif
            for (int h = 1; h <= maximum; ++h) {
                const double magnitude = scratchLog_[std::size_t(h)];
                if (magnitude >= floor) {
                    logMagnitude_[std::size_t(h)] = std::log(magnitude);
                    significant_[std::size_t(count_++)] = h;
                }
            }
            if (natural) {
                spline_.reset();
                // Keep every significant source knot exactly. Missing lines
                // become uniform knots using R4's existing log-linear bridge;
                // no below-floor measurement is fitted as a new resonance.
                // The shared fitter invalidates itself on every attempt: this
                // policy must be prepared in an unpublished generation.
                const int first = significant_[0], last = significant_[std::size_t(count_ - 1)];
                int segment = 0;
                for (int h = first; h <= last; ++h) {
                    while (segment + 1 < count_ && significant_[std::size_t(segment + 1)] <= h) ++segment;
                    const int a = significant_[std::size_t(segment)];
                    double value = logMagnitude_[std::size_t(a)];
                    if (h != a) {
                        const int b = significant_[std::size_t(segment + 1)];
                        const double fraction = (h - a) / double(b - a);
                        value += fraction * (logMagnitude_[std::size_t(b)] - value);
                    }
                    scratchLog_[std::size_t(h - first)] = value;
                }
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
                if (last > first && !prepareNaturalSpline(naturalFactors, scratchLog_.data(), std::size_t(last - first + 1), double(first))) {
#else
                if (last > first && !spline_.prepare(scratchLog_.data(), std::size_t(last - first + 1), double(first), 1.)) {
#endif
                    valid_ = false;
                    return false;
                }
            }
        } else {
            const double radius = radiusHz / sourceHz;
            const int reach = int(std::ceil(radius)); // <=5; at most11 visits/harmonic.
#if VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS
            // Interior windows have the same integer offsets in the same order.
            // Prepare only when such a window exists; edges retain the literal
            // available-bin accumulation and its original delta-smooth call.
            std::array<double, 11> interiorCoefficients{};
            const bool hasInterior = maximum >= 2 * reach + 1;
            if (hasInterior) {
                double weight = 0.;
                for (int offset = -reach; offset <= reach; ++offset) {
                    const double w = std::max(0., 1. - std::abs(double(offset)) / radius);
                    if (w > 0.) {
                        weight += w;
                        interiorCoefficients[std::size_t(offset + reach)] = w / weight;
                    }
                }
            }
#endif
            for (int h = 1; h <= maximum; ++h) {
                double sum = 0., weight = 0.;
#if VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS
                if (hasInterior && h > reach && h <= maximum - reach) {
                    for (int j = h - reach; j <= h + reach; ++j) {
                        const double coefficient = interiorCoefficients[std::size_t(j - h + reach)];
                        if (coefficient > 0.)
                            sum = dsp_lab::runtime::smooth(sum, scratchLog_[std::size_t(j)], coefficient);
                    }
                } else
#endif
                for (int j = std::max(1, h - reach); j <= std::min(maximum, h + reach); ++j) {
                    const double w = std::max(0., 1. - std::abs(double(j - h)) / radius);
                    // Compose the maintained delta-smoothing arithmetic as an
                    // online weighted log mean. Edge weights renormalize over
                    // real measured bins; no fictitious low/high source lines.
                    if (w > 0.) {
                        weight += w;
                        sum = dsp_lab::runtime::smooth(sum, scratchLog_[std::size_t(j)], w / weight);
                    }
                }
                logMagnitude_[std::size_t(h)] = std::max(logFloor, sum);
            }
        }
        maximum_ = maximum; sourceHz_ = sourceHz; radiusHz_ = radiusHz;
        floor_ = floor; logFloor_ = logFloor; valid_ = true;
#if VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
        if (acceptedPeak) *acceptedPeak = peak;
#endif
        return true;
    }
#endif

    std::array<double, maximumHarmonics + 1> logMagnitude_{}, scratchLog_{};
    std::array<int, maximumHarmonics + 1> significant_{};
    dsp_lab::runtime::UniformNaturalCubicSpline<(Capacity > 1 ? Capacity : 2), double> spline_;
    CycleEnvelopeProfile profile_ = CycleEnvelopeProfile::r4SignificantLines;
    int maximum_ = 0, count_ = 0;
    double sourceHz_ = 0., radiusHz_ = 0., floor_ = 0., logFloor_ = 0.;
    bool valid_ = false;
};

// Preserve the detached N2048 public profile and its accepted input domain.
using CycleEnvelopePolicy = BasicCycleEnvelopePolicy<1023>;
// Extended storage is an engine composition policy for N up to8192.
using ExtendedCycleEnvelopePolicy = BasicCycleEnvelopePolicy<4095>;

} // namespace vox
