// VoxShift voiced-cycle phase-origin research policy. SPDX-License-Identifier: MIT
#pragma once
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>

namespace vox {

// Detached, opt-in policy: no engine/default changes and no quality claim.
// C1 uses the forward-FFT convention exp(-i*2*pi*q). Reading a real table at
// q+offset therefore multiplies its positive C1 by exp(+i*2*pi*offset).
class CyclePhasePolicy {
public:
    using Complex = std::complex<double>;
    struct StereoC1 {
        std::array<Complex, 2> coefficient{};
        // Largest non-DC target-bin magnitude per channel, in the SAME FFT
        // normalization as coefficient. All generations share this scale.
        std::array<double, 2> peakMagnitude{};
    };
    struct TargetGeneration {
        StereoC1 raw{};
        double targetOffset = 0.; // Cycles; separate from source prediction.
        bool valid = false;
    };
    enum class Status { qualified, invalidInput, missingFundamental, incoherentChannels };
    struct Alignment {
        Status status = Status::missingFundamental;
        // Meaningful ONLY when qualified(); zero is not a fallback policy.
        double targetOffset = 0., coherence = 0.;
        unsigned contributingChannels = 0;
        bool qualified() const noexcept { return status == Status::qualified; }
    };

    // Explicit research acceptance bounds; not inferred from arg(0).
    static constexpr double minimumMagnitude = 1.e-12;
    static constexpr double minimumFundamentalToPeak = .001; // -60 dB amplitude.
    static constexpr double minimumCoherence = .99;
    static constexpr double maximumChannelPhaseErrorCycles = 1. / 36.; // 10 degrees.
    static constexpr double tau = 6.283185307179586476925286766559;

    // Present-input prediction only. sample/start are sample positions, period
    // is samples/cycle, inputPhase is cycles. Failure preserves output. There
    // is deliberately no pitch ratio and no wrapped-source-offset target law.
    static bool sourceOffset(double sample, double start, double period,
                             double inputPhase, double& output) noexcept {
        if (!std::isfinite(sample) || !std::isfinite(start) ||
            !std::isfinite(period) || !(period > 0.) || !std::isfinite(inputPhase)) return false;
        const double phase = (sample - start) / period - inputPhase;
        if (!std::isfinite(phase)) return false;
        output = wrap(phase);
        return true;
    }

    // Compose the actually audible old target BEFORE replacing a generation.
    // currentWeight is the audible sample's [0,1] linear blend weight, not a
    // blend index or the next sample's weight. Ignore a generation only when
    // its weight is exactly zero. Offsets and weights are included exactly once.
    // The peak bound is conservative under a linear table blend. No phase
    // qualification is implied by success; align() performs that check.
    // Failure preserves output. Inactive generations need not be valid.
    static bool audible(const TargetGeneration& previous, const TargetGeneration& current,
                        double currentWeight, StereoC1& output) noexcept {
        if (!std::isfinite(currentWeight) || currentWeight < 0. || currentWeight > 1.) return false;
        StereoC1 result{};
        if (currentWeight < 1. && !add(previous, 1. - currentWeight, result)) return false;
        if (currentWeight > 0. && !add(current, currentWeight, result)) return false;
        if (!valid(result)) return false;
        output = result;
        return true;
    }

    // oldAudible already includes its generations' offsets and blend weights.
    // Q=sum(oldAudible[ch]*conj(newRaw[ch])); offset=wrap(arg(Q)/tau).
    // One offset serves BOTH channels, preserving their raw phase relation.
    // Positive common scaling of Q below prevents overflow without changing
    // its argument or normalized coherence. No harmonic is synthesized and
    // there is no higher-harmonic phase guess, history, allocation or latency.
    // Missing/unreliable C1 or incoherent channel deltas return unqualified;
    // the caller must explicitly reject/defer or declare its own fallback.
    static Alignment align(const StereoC1& oldAudible, const StereoC1& newRaw) noexcept {
        Alignment result;
        if (!valid(oldAudible) || !valid(newRaw)) { result.status = Status::invalidInput; return result; }
        const double oldScale = maxPeak(oldAudible), newScale = maxPeak(newRaw);
        if (!(oldScale > minimumMagnitude) || !(newScale > minimumMagnitude)) return result;
        Complex q{};
        double weight = 0.;
        std::array<Complex, 2> direction{};
        std::array<bool, 2> used{};
        for (std::size_t ch = 0; ch < 2; ++ch) {
            const double a = std::abs(oldAudible.coefficient[ch]), b = std::abs(newRaw.coefficient[ch]);
            const bool oldSilent = oldAudible.peakMagnitude[ch] <= minimumMagnitude;
            const bool newSilent = newRaw.peakMagnitude[ch] <= minimumMagnitude;
            if (oldSilent && newSilent) continue;
            if (oldSilent || newSilent || !reliable(a, oldAudible.peakMagnitude[ch]) ||
                !reliable(b, newRaw.peakMagnitude[ch])) return result;
            const double w = (a / oldScale) * (b / newScale);
            if (!(w > 0.) || !std::isfinite(w)) return result;
            direction[ch] = (oldAudible.coefficient[ch] / a) * std::conj(newRaw.coefficient[ch] / b);
            q += direction[ch] * w;
            weight += w;
            used[ch] = true;
            ++result.contributingChannels;
        }
        const double magnitude = std::abs(q);
        if (!(weight > 0.)) return result;
        if (!(magnitude > 0.) || !std::isfinite(magnitude)) {
            result.status = Status::incoherentChannels; return result;
        }
        result.coherence = magnitude / weight;
        if (result.coherence < minimumCoherence) { result.status = Status::incoherentChannels; return result; }
        const Complex reference = q / magnitude;
        const double minimumAgreement = std::cos(tau * maximumChannelPhaseErrorCycles);
        for (std::size_t ch = 0; ch < 2; ++ch) if (used[ch] &&
            (direction[ch] * std::conj(reference)).real() < minimumAgreement) {
            result.status = Status::incoherentChannels; return result;
        }
        result.targetOffset = wrap(std::arg(q) / tau);
        result.status = Status::qualified;
        return result;
    }

private:
    static double wrap(double x) noexcept { return x - std::floor(x); }
    static double maxPeak(const StereoC1& value) noexcept {
        return value.peakMagnitude[0] > value.peakMagnitude[1] ? value.peakMagnitude[0] : value.peakMagnitude[1];
    }
    static bool valid(const StereoC1& value) noexcept {
        for (std::size_t ch = 0; ch < 2; ++ch) {
            const auto c = value.coefficient[ch];
            const double magnitude = std::abs(c), peak = value.peakMagnitude[ch];
            if (!std::isfinite(c.real()) || !std::isfinite(c.imag()) || !std::isfinite(magnitude) ||
                !std::isfinite(peak) || peak < 0. || magnitude > peak * (1. + 1.e-12)) return false;
        }
        return true;
    }
    static bool reliable(double magnitude, double peak) noexcept {
        return magnitude > minimumMagnitude && magnitude / peak >= minimumFundamentalToPeak;
    }
    static bool add(const TargetGeneration& generation, double weight, StereoC1& result) noexcept {
        if (!generation.valid || !std::isfinite(generation.targetOffset) || !valid(generation.raw)) return false;
        const Complex rotation = std::polar(1., tau * wrap(generation.targetOffset));
        for (std::size_t ch = 0; ch < 2; ++ch) {
            result.coefficient[ch] += generation.raw.coefficient[ch] * rotation * weight;
            result.peakMagnitude[ch] += generation.raw.peakMagnitude[ch] * weight;
        }
        return true;
    }
};

} // namespace vox
