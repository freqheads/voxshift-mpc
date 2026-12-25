// VoxShift cycle-envelope research policy. SPDX-License-Identifier: MIT
#pragma once
#include "VoxShiftRuntimePolicy.h"
#include <dsp_lab/runtime_smoothing.hpp>
#include <dsp_lab/runtime_spline.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <limits>

namespace vox {

// This policy is deliberately detached from RealtimeEngine. R4 remains the
// default selection. The two vocal widths are prospective design profiles,
// not measured vocal-quality presets or a replacement for engine acceptance.
enum class CycleEnvelopeProfile { r4SignificantLines, vocal180Hz2F0, vocal300Hz3F0, sourceLineNaturalCubic };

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

    // Source bins are an unnormalized complex cycle FFT (any common finite
    // scale works). Read only bins 1..maximum; DC and negative bins are ignored.
    // F0 is captured-cycle Hz, not output F0 or a later tracker estimate.
    // maximum is 1..Capacity, bins >= maximum+1, sourceHz is 65..1000 Hz.
    // Invalid input returns false and preserves the previous accepted model.
    // Silence (peak <= 1e-12) succeeds and clears model validity. No history,
    // temporal smoothing, sample queue, allocations, locks, I/O or FFT occurs.
    bool analyse(const Complex* spectrum, std::size_t bins, int maximum, double sourceHz) noexcept {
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
        if (!(peak > 1.e-12)) { reset(); return true; }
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
                if (last > first && !spline_.prepare(scratchLog_.data(), std::size_t(last - first + 1), double(first), 1.)) {
                    valid_ = false;
                    return false;
                }
            }
        } else {
            const double radius = radiusHz / sourceHz;
            const int reach = int(std::ceil(radius)); // <=5; at most11 visits/harmonic.
            for (int h = 1; h <= maximum; ++h) {
                double sum = 0., weight = 0.;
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
        return true;
    }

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

    CycleEnvelopeProfile profile() const noexcept { return profile_; }
    bool valid() const noexcept { return valid_; }
    int maximumHarmonic() const noexcept { return maximum_; }
    double sourceHz() const noexcept { return sourceHz_; }
    double radiusHz() const noexcept { return radiusHz_; }
    double magnitudeFloor() const noexcept { return floor_; }

private:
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
