// VoxShift source-C1 residual phase research policy. SPDX-License-Identifier: MIT
#pragma once
#include "CyclePhasePolicy.h"
#include <cmath>
#include <cstdint>

namespace vox {

// Detached target-origin policy; no engine integration or audio-quality claim.
// A source observation MUST contain the original source C1, before target
// processing or audible blending, and its own source-prediction offset. Its
// common effective phase is beta=arg(sourceC1)/tau+sourceOffset (cycles).
// For qualified consecutive observations:
//   deltaKappa=(intervalMeanS-1)*unwrap(betaNew-betaOld)
//   targetOffset=wrap(sourceOffset+kappa).
// kappa is unwrapped logical correction, NEVER the current audible blend phase.
//
// S=manual pitch ratio for Transpose; S=0 for absolute Quantize/Robot targets.
// intervalMeanS is EXPLICIT caller input over the accepted source interval.
// An ordinary time mean approximates integral((S-1)*d beta) unless S is constant
// or beta-dot is constant. Endpoint captures cannot recover within-interval
// motion or its correlation with S. Mode changes must use that same interval
// policy, rather than applying the latest control to accumulated beta.
//
// The caller warrants that true residual motion, INCLUDING estimation error,
// obeys the declared <half-cycle bound. Nearest-branch agreement cannot prove
// absence of an extra turn. Likewise C1 motion is a model residual, not proof
// of true F0. Phase-preserving target transforms and an uncapped output clock
// are caller preconditions. This policy does not promise inter-capture phase
// velocity or audible continuity: use a separately qualified slew/blend policy.
class CycleResidualPhasePolicy {
public:
    using StereoC1 = CyclePhasePolicy::StereoC1;
    struct Bounds {
        std::uint64_t maximumGapSamples;
        // Inclusive observed bound, strictly between 0 and .5 cycles. Include
        // phase-estimation uncertainty when choosing the bound/margin.
        double maximumAbsPhaseIncrementCycles;
    };
    struct SourceObservation {
        StereoC1 sourceC1{};
        // Finite canonical [0,1) cycles, from this source's prediction only.
        double sourceOffset = 0.;
        // Same sample-clock convention for every observation in one anchor
        // epoch. Strictly increases; wrap/reset requires explicit reseeding.
        std::uint64_t sampleClock = 0;
    };
    enum class PitchMode { transpose, absoluteQuantize, robot };
    enum class Recovery { keepLogicalKappa, resetLogicalKappa };
    enum class Status {
        qualified, unseeded, reseedRequired, invalidState, invalidBounds,
        invalidInput, missingFundamental, incoherentChannels,
        nonMonotonicClock, excessiveGap, excessivePhaseIncrement, arithmeticFailure
    };
    struct Result {
        Status status = Status::unseeded;
        // Phase fields are meaningful ONLY when qualified(); never a fallback.
        double targetOffset = 0.;
        double logicalKappaCycles = 0.;
        double deltaBetaCycles = 0.; // Zero on seed/reseed, not a measured gap.
        double coherence = 0.;
        unsigned contributingChannels = 0;
        bool qualified() const noexcept { return status == Status::qualified; }
    };

    explicit CycleResidualPhasePolicy(Bounds bounds) noexcept : bounds_(bounds) {}

    // Reset starts a NEW phase history: kappa=0 and no source anchor. It does
    // not generate an offset. In particular P==1 from reset keeps kappa EXACTLY
    // zero and returns targetOffset==sourceOffset, including Formant-only use.
    void reset() noexcept {
        previous_ = {};
        kappa_ = 0.;
        state_ = State::unseeded;
    }
    bool hasAnchor() const noexcept { return state_ == State::tracking; }
    bool recoveryRequired() const noexcept { return state_ == State::recovery; }
    double logicalKappaCycles() const noexcept { return kappa_; }

    // Use when the caller knows the source trajectory has become discontinuous
    // (e.g. voicing/period reacquisition), even before a new C1 is available.
    // Logical history survives; no residual is inferred over the lost interval.
    void requireReseed() noexcept {
        if (state_ == State::tracking) state_ = State::recovery;
    }

    // Convenience mapping only; advance() always takes the explicit INTERVAL
    // mean S, so it never mistakes a changed endpoint P for an interval mean.
    // Finite positive manualP is required in every mode. Failure keeps output.
    static bool scaleForMode(PitchMode mode, double manualP, double& output) noexcept {
        if (!std::isfinite(manualP) || !(manualP > 0.)) return false;
        switch (mode) {
        case PitchMode::transpose: output = manualP; return true;
        case PitchMode::absoluteQuantize:
        case PitchMode::robot: output = 0.; return true;
        }
        return false;
    }

    // Initial anchor ONLY, after construction/reset. A qualified seed certifies
    // this source anchor, not any preceding motion. Failure leaves it unseeded.
    Result seed(const SourceObservation& source) noexcept {
        if (state_ != State::unseeded)
            return failure(state_ == State::recovery ? Status::reseedRequired : Status::invalidState);
        return anchor(source, 0.);
    }

    // EVERY failed advance drops temporal qualification and requires reseed;
    // kappa is preserved and neither endpoint is silently accepted. Retrying a
    // later observation cannot bridge missing/weak C1, a bad clock or a gap.
    Result advance(const SourceObservation& source, double intervalMeanS) noexcept {
        if (state_ == State::unseeded) return failure(Status::unseeded);
        if (state_ == State::recovery) return failure(Status::reseedRequired);
        if (!std::isfinite(intervalMeanS) || intervalMeanS < 0.) return lose(Status::invalidInput);
        if (source.sampleClock <= previous_.sampleClock) return lose(Status::nonMonotonicClock);
        if (source.sampleClock - previous_.sampleClock > bounds_.maximumGapSamples)
            return lose(Status::excessiveGap);
        if (!validOffset(source.sourceOffset)) return lose(Status::invalidInput);

        // align(new,old) measures new*conj(old) PER CHANNEL. Antiphase stereo
        // therefore does not cancel. It also independently checks both source
        // C1/peak scales and rejects unequal reliable channel phase motion.
        const auto pair = CyclePhasePolicy::align(source.sourceC1, previous_.sourceC1);
        if (!pair.qualified()) return lose(convert(pair.status));
        const double delta = std::remainder(pair.targetOffset + source.sourceOffset -
                                            previous_.sourceOffset, 1.);
        if (!std::isfinite(delta)) return lose(Status::arithmeticFailure);
        if (std::abs(delta) > bounds_.maximumAbsPhaseIncrementCycles)
            return lose(Status::excessivePhaseIncrement);
        const double increment = (intervalMeanS - 1.) * delta;
        const double nextKappa = kappa_ + increment;
        if (!std::isfinite(increment) || !std::isfinite(nextKappa)) return lose(Status::arithmeticFailure);
        const double offset = targetOffset(source.sourceOffset, nextKappa);
        if (!std::isfinite(offset)) return lose(Status::arithmeticFailure);
        previous_ = source;
        kappa_ = nextKappa;
        return qualified(offset, delta, pair);
    }

    // Recovery is an explicit branch choice, NOT qualification of the missing
    // interval. keepLogicalKappa retains earlier correction but integrates no
    // unknown motion; resetLogicalKappa begins a fresh local origin. Neither
    // promises audible continuity. Invalid reseeds retain the recovery state.
    Result reseed(const SourceObservation& source, Recovery recovery) noexcept {
        if (state_ != State::recovery) return failure(Status::invalidState);
        if (recovery != Recovery::keepLogicalKappa && recovery != Recovery::resetLogicalKappa)
            return failure(Status::invalidInput);
        return anchor(source, recovery == Recovery::keepLogicalKappa ? kappa_ : 0.);
    }

private:
    enum class State { unseeded, tracking, recovery };
    Bounds bounds_;
    SourceObservation previous_{};
    double kappa_ = 0.;
    State state_ = State::unseeded;

    static bool validOffset(double x) noexcept { return std::isfinite(x) && x >= 0. && x < 1.; }
    bool validBounds() const noexcept {
        return bounds_.maximumGapSamples > 0 && std::isfinite(bounds_.maximumAbsPhaseIncrementCycles) &&
               bounds_.maximumAbsPhaseIncrementCycles > 0. && bounds_.maximumAbsPhaseIncrementCycles < .5;
    }
    static double wrap(double x) noexcept { return x - std::floor(x); }
    static double targetOffset(double sourceOffset, double kappa) noexcept {
        // Preserve exact P1-from-reset origin; reduce only for periodic output,
        // never the logical accumulator. Reducing kappa first also avoids
        // discarding sourceOffset bits when its unwrapped magnitude is large.
        return kappa == 0. ? sourceOffset : wrap(sourceOffset + wrap(kappa));
    }
    static Status convert(CyclePhasePolicy::Status status) noexcept {
        switch (status) {
        case CyclePhasePolicy::Status::invalidInput: return Status::invalidInput;
        case CyclePhasePolicy::Status::missingFundamental: return Status::missingFundamental;
        case CyclePhasePolicy::Status::incoherentChannels: return Status::incoherentChannels;
        case CyclePhasePolicy::Status::qualified: return Status::qualified;
        }
        return Status::invalidInput;
    }
    static Result failure(Status status) noexcept { Result result; result.status = status; return result; }
    Result lose(Status status) noexcept { state_ = State::recovery; return failure(status); }
    Result qualified(double offset, double delta, const CyclePhasePolicy::Alignment& pair) const noexcept {
        return {Status::qualified, offset, kappa_, delta, pair.coherence, pair.contributingChannels};
    }
    Result anchor(const SourceObservation& source, double kappa) noexcept {
        if (!validBounds()) return failure(Status::invalidBounds);
        if (!validOffset(source.sourceOffset)) return failure(Status::invalidInput);
        const auto self = CyclePhasePolicy::align(source.sourceC1, source.sourceC1);
        if (!self.qualified()) return failure(convert(self.status));
        const double offset = targetOffset(source.sourceOffset, kappa);
        if (!std::isfinite(offset)) return failure(Status::arithmeticFailure);
        previous_ = source;
        kappa_ = kappa;
        state_ = State::tracking;
        return qualified(offset, 0., self);
    }
};

} // namespace vox
