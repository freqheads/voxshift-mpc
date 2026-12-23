// Synthetic complex-coefficient contracts only: no engine/audio/timing.
#include "CycleResidualPhasePolicy.h"
#include <algorithm>
#include <array>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <new>

namespace {
using Policy = vox::CycleResidualPhasePolicy;
using Complex = vox::CyclePhasePolicy::Complex;
using Stereo = Policy::StereoC1;
using Observation = Policy::SourceObservation;
using Status = Policy::Status;
constexpr double tau = 6.283185307179586476925286766559;
constexpr double tolerance = 2.e-12;
bool countAllocations = false;
std::size_t allocations = 0, deallocations = 0;
Complex phase(double cycles) { return {std::cos(tau * cycles), std::sin(tau * cycles)}; }
double periodicError(double a, double b) { return std::abs(std::remainder(a - b, 1.)); }
double canonical(double x) { return x - std::floor(x); }
Observation observed(double beta, double offset, std::uint64_t clock,
                     Complex rightRelation = Complex{0., 2.}) {
    const Complex left = phase(beta - offset);
    return {{{left, left * rightRelation}, {1., std::abs(rightRelation)}}, offset, clock};
}
Complex effective(const Observation& source, const Policy::Result& result, std::size_t channel = 0) {
    return source.sourceC1.coefficient[channel] * phase(result.targetOffset);
}
bool samePhase(Complex measured, double independentCycles) {
    return std::abs(measured / std::abs(measured) - phase(independentCycles)) < tolerance;
}
}

void* operator new(std::size_t n) {
    if (countAllocations) ++allocations;
    if (void* p = std::malloc(n ? n : 1)) return p;
    throw std::bad_alloc();
}
void* operator new[](std::size_t n) { return ::operator new(n); }
void operator delete(void* p) noexcept { if (countAllocations && p) ++deallocations; std::free(p); }
void operator delete[](void* p) noexcept { ::operator delete(p); }
void operator delete(void* p, std::size_t) noexcept { ::operator delete(p); }
void operator delete[](void* p, std::size_t) noexcept { ::operator delete(p); }
void* operator new(std::size_t n, std::align_val_t alignment) {
    if (countAllocations) ++allocations;
    void* p = nullptr;
    if (posix_memalign(&p, static_cast<std::size_t>(alignment), n ? n : 1) == 0) return p;
    throw std::bad_alloc();
}
void* operator new[](std::size_t n, std::align_val_t alignment) { return ::operator new(n, alignment); }
void operator delete(void* p, std::align_val_t) noexcept { ::operator delete(p); }
void operator delete[](void* p, std::align_val_t) noexcept { ::operator delete(p); }
void operator delete(void* p, std::size_t, std::align_val_t) noexcept { ::operator delete(p); }
void operator delete[](void* p, std::size_t, std::align_val_t) noexcept { ::operator delete(p); }

int main() {
    bool manual = true, exactP1 = true, trackerExcursion = true, vibratoLag = true;
    bool dynamic = true, absolute = true, stereo = true, wraps = true;
    bool failures = true, recovery = true, stateContract = true, bounds = true;
    double maximumManualError = 0., maximumVibratoError = 0., maximumAbsoluteError = 0.;
    unsigned manualObservations = 0, vibratoObservations = 0, absoluteObservations = 0;

    // Closed-form constant-ratio expectation, not a recursive implementation
    // of the incremental law. Prediction offsets vary independently of beta.
    constexpr std::array<double, 9> betas{{.37, .41, .48, .56, .71, .79, .94, 1.06, 1.13}};
    const std::array<double, 9> offsets{{.91, 0., .31, .98, .13, .66, .49,
                                       std::nextafter(1., 0.), .001}};
    for (double p : {.5, 1., 2.}) {
        Policy policy({600, .2});
        auto source = observed(betas[0], offsets[0], 100);
        auto result = policy.seed(source);
        manual &= result.qualified() && result.targetOffset == source.sourceOffset;
        for (std::size_t i = 1; i < betas.size(); ++i) {
            source = observed(betas[i], offsets[i], 100 + 480 * i);
            result = policy.advance(source, p);
            const double expectedKappa = (p - 1.) * (betas[i] - betas[0]);
            const double expectedPhase = betas[0] + p * (betas[i] - betas[0]);
            const double error = std::abs(effective(source, result) - phase(expectedPhase));
            maximumManualError = std::max(maximumManualError, error);
            manual &= result.qualified() && error < tolerance;
            manual &= std::abs(result.logicalKappaCycles - expectedKappa) < tolerance;
            manual &= periodicError(result.targetOffset, source.sourceOffset + expectedKappa) < tolerance;
            if (p == 1.) exactP1 &= result.targetOffset == source.sourceOffset &&
                                   result.logicalKappaCycles == 0. && policy.logicalKappaCycles() == 0.;
            ++manualObservations;
        }
    }

    // Tracker-only +50Hz for 48 samples at48k adds .05 input-clock cycles;
    // true source is unchanged. End-point source residual is therefore -.05.
    for (double p : {.5, 1., 2.}) {
        Policy policy({600, .2});
        const auto before = observed(.20, .30, 0);
        const auto after = observed(.15, .25, 480);
        const auto seed = policy.seed(before);
        const auto result = policy.advance(after, p);
        // The expected final source-derived target error is exactly zero.
        const Complex clockError = phase(p * .05);
        const Complex actual = clockError * effective(after, result) / effective(before, seed);
        trackerExcursion &= result.qualified() && std::abs(actual - Complex{1., 0.}) < tolerance;
        if (p == 1.) exactP1 &= result.targetOffset == after.sourceOffset;
    }

    // Analytic true vibrato with a delayed tracker. Their phase integrals are
    // independent closed forms in seconds, and psi=P*trackerPhase. Synthetic
    // source C1 reports their residual; no actual F0 estimator is being tested.
    constexpr double omega = tau * 5., lag = .027, beta0 = .173;
    for (double p : {.5, 1., 2.}) {
        Policy policy({600, .2});
        auto first = observed(beta0, .61, 0);
        vibratoLag &= policy.seed(first).qualified();
        for (unsigned i = 1; i <= 200; ++i) {
            const double t = i * .01;
            const double truePhase = 200. * t + 18. / omega * (1. - std::cos(omega * t));
            const double trackerPhase = 200. * t + 18. / omega *
                (std::cos(-omega * lag) - std::cos(omega * (t - lag)));
            const double beta = beta0 + truePhase - trackerPhase;
            const auto source = observed(beta, canonical(.61 + .137 * i), 480 * i);
            const auto result = policy.advance(source, p);
            const Complex actual = phase(p * trackerPhase - beta0) * effective(source, result);
            const double error = std::abs(actual - phase(p * truePhase));
            maximumVibratoError = std::max(maximumVibratoError, error);
            vibratoLag &= result.qualified() && error < tolerance;
            if (p == 1.) exactP1 &= result.targetOffset == source.sourceOffset && result.logicalKappaCycles == 0.;
            ++vibratoObservations;
        }
    }

    // Changing P while beta is fixed must not produce beta*dP. Coefficients
    // and prediction origin are unchanged, so this is also an EXACT witness.
    Policy fixedBeta({600, .2});
    auto fixed = observed(.25, .70, 0);
    dynamic &= fixedBeta.seed(fixed).qualified();
    std::uint64_t clock = 0;
    for (double meanS : {1., 2., .5, 0., 4., 1.}) {
        fixed.sampleClock = clock += 100;
        const auto result = fixedBeta.advance(fixed, meanS);
        dynamic &= result.qualified() && result.targetOffset == fixed.sourceOffset && result.logicalKappaCycles == 0.;
    }
    // The same constant effective beta with moving/wrapping SOURCE origins
    // must also remain stationary while P changes; raw C1 compensates them.
    Policy movingOrigins({600, .2});
    dynamic &= movingOrigins.seed(observed(.25, .70, 0)).qualified();
    constexpr std::array<double, 6> movingOffsets{{.01, .999, .26, .75, .33, .95}};
    constexpr std::array<double, 6> changingScales{{1., 2., .5, 0., 4., 1.}};
    for (std::size_t i = 0; i < movingOffsets.size(); ++i) {
        const auto source = observed(.25, movingOffsets[i], 100 * (i + 1));
        const auto result = movingOrigins.advance(source, changingScales[i]);
        dynamic &= result.qualified() && std::abs(result.logicalKappaCycles) < tolerance;
        dynamic &= samePhase(effective(source, result), .25);
    }
    // beta(t)=.1+.2t, S(t)=1+2t. Here beta-dot is constant, so the true time
    // mean S=1+t0+t1 gives analytic kappa(t)=.2t^2 at each capture.
    Policy ramp({1000, .2});
    dynamic &= ramp.seed(observed(.1, .8, 0)).qualified();
    constexpr std::array<double, 5> times{{0., .1, .4, .7, 1.}};
    for (std::size_t i = 1; i < times.size(); ++i) {
        const double t = times[i];
        const auto source = observed(.1 + .2 * t, .13 * i, static_cast<std::uint64_t>(1000 * t));
        const auto result = ramp.advance(source, 1. + times[i - 1] + t);
        dynamic &= result.qualified() && std::abs(result.logicalKappaCycles - .2 * t * t) < tolerance;
        dynamic &= samePhase(effective(source, result), .1 + .2 * t + .2 * t * t);
    }
    // Returning to P1 retains earlier logical history; only reset clears it.
    const double history = ramp.logicalKappaCycles();
    const auto returnSource = observed(.4, .4, 1100);
    const auto returned = ramp.advance(returnSource, 1.);
    dynamic &= returned.qualified() && returned.logicalKappaCycles == history;

    // Absolute note has its own clock220Hz; true207/tracked200 makes beta
    // advance7 cycles/second. S0 must hold effective target C1 phase fixed.
    for (auto mode : {Policy::PitchMode::absoluteQuantize, Policy::PitchMode::robot}) {
        double s = -1.;
        absolute &= Policy::scaleForMode(mode, 2., s) && s == 0.;
        Policy policy({300, .2});
        absolute &= policy.seed(observed(.13, .83, 0)).qualified();
        for (unsigned i = 1; i <= 100; ++i) {
            const double t = .005 * i;
            const auto source = observed(.13 + 7. * t, canonical(.83 + .113 * i), 240 * i);
            const auto result = policy.advance(source, s);
            const Complex actual = phase(220. * t) * effective(source, result);
            const double error = std::abs(actual - phase(220. * t + .13));
            maximumAbsoluteError = std::max(maximumAbsoluteError, error);
            absolute &= result.qualified() && error < tolerance;
            ++absoluteObservations;
        }
    }
    for (double p : {.5, 1., 2.}) {
        double mapped = -1.;
        absolute &= Policy::scaleForMode(Policy::PitchMode::transpose, p, mapped) && mapped == p;
    }

    // Source channel phase relation is retained; no L+R sum can erase an
    // antiphase source. A single common correction also supports quadrature.
    for (Complex relation : {Complex{-2., 0.}, Complex{0., 2.}, Complex{0., 0.}}) {
        Policy policy({600, .2});
        const auto a = observed(.91, .30, 0, relation);
        const auto b = observed(1.03, .70, 480, relation);
        stereo &= policy.seed(a).qualified();
        const auto result = policy.advance(b, 2.);
        stereo &= result.qualified() && result.coherence > 1. - tolerance;
        stereo &= result.contributingChannels == (std::abs(relation) == 0. ? 1U : 2U);
        stereo &= samePhase(effective(b, result), 1.15);
        if (std::abs(relation) > 0.)
            stereo &= std::abs(effective(b, result, 1) / effective(b, result) - relation) < tolerance;
    }
    Policy incoherent({600, .2});
    incoherent.seed(observed(.1, .2, 0, {1., 0.}));
    auto disagreed = observed(.14, .2, 100, phase(-.08));
    stereo &= incoherent.advance(disagreed, 2.).status == Status::incoherentChannels;

    // Large positive/negative logical histories stay unwrapped while the final
    // periodic read origin crosses many wraps. Closed-form expected phase.
    for (double p : {.5, 2.}) for (double direction : {-1., 1.}) {
        Policy policy({100, .2});
        wraps &= policy.seed(observed(.13, .10, 0)).qualified();
        for (unsigned i = 1; i <= 96; ++i) {
            const double beta = .13 + direction * .173 * i;
            const auto source = observed(beta, canonical(.10 + .113 * i), 100 * i);
            const auto result = policy.advance(source, p);
            const double expectedKappa = (p - 1.) * direction * .173 * i;
            wraps &= result.qualified() && std::abs(result.logicalKappaCycles - expectedKappa) < tolerance;
            wraps &= samePhase(effective(source, result), .13 + p * direction * .173 * i);
        }
        wraps &= std::abs(policy.logicalKappaCycles()) > 8.;
    }

    Policy base({600, .2});
    const auto initial = observed(.10, .20, 100);
    const auto good = observed(.22, .30, 200);
    stateContract &= base.advance(initial, 2.).status == Status::unseeded;
    stateContract &= base.seed(initial).qualified();
    stateContract &= base.seed(initial).status == Status::invalidState && base.hasAnchor();
    stateContract &= base.advance(good, 2.).qualified();
    const double savedKappa = base.logicalKappaCycles();
    auto next = observed(.24, .40, 300);
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double infinity = std::numeric_limits<double>::infinity();
    auto rejected = [&](const Observation& source, double s, Status expected) {
        Policy candidate = base;
        const auto failed = candidate.advance(source, s);
        bool ok = !failed.qualified() && failed.status == expected;
        ok &= candidate.logicalKappaCycles() == savedKappa && !candidate.hasAnchor() && candidate.recoveryRequired();
        ok &= candidate.advance(next, 2.).status == Status::reseedRequired;
        ok &= candidate.seed(next).status == Status::reseedRequired;
        auto badSeed = next; badSeed.sourceC1.coefficient[0] = {};
        ok &= !candidate.reseed(badSeed, Policy::Recovery::resetLogicalKappa).qualified();
        ok &= candidate.recoveryRequired() && candidate.logicalKappaCycles() == savedKappa;
        // No delta across the unknown interval; keep/reset is caller-explicit.
        const auto newAnchor = observed(.76, .51, 5);
        const auto kept = candidate.reseed(newAnchor, Policy::Recovery::keepLogicalKappa);
        ok &= kept.qualified() && kept.deltaBetaCycles == 0. && kept.logicalKappaCycles == savedKappa;
        ok &= periodicError(kept.targetOffset, .51 + savedKappa) < tolerance;
        const auto moved = candidate.advance(observed(.78, .63, 105), 2.);
        ok &= moved.qualified() && std::abs(moved.logicalKappaCycles - (savedKappa + .02)) < tolerance;
        candidate.requireReseed();
        const auto fresh = candidate.reseed(newAnchor, Policy::Recovery::resetLogicalKappa);
        ok &= fresh.qualified() && fresh.targetOffset == newAnchor.sourceOffset && fresh.logicalKappaCycles == 0.;
        recovery &= ok;
        return ok;
    };
    auto invalid = next; invalid.sourceC1.coefficient[0] = {};
    failures &= rejected(invalid, 2., Status::missingFundamental);
    invalid = next; invalid.sourceC1.coefficient[0] *= .000999;
    failures &= rejected(invalid, 2., Status::missingFundamental);
    invalid = next; invalid.sourceC1.coefficient[0] = {nan, 0.};
    failures &= rejected(invalid, 2., Status::invalidInput);
    invalid = next; invalid.sourceC1.coefficient[1] = {0., infinity};
    failures &= rejected(invalid, 2., Status::invalidInput);
    invalid = next; invalid.sourceC1.peakMagnitude[0] = nan;
    failures &= rejected(invalid, 2., Status::invalidInput);
    invalid = next; invalid.sourceC1.peakMagnitude[0] = -.1;
    failures &= rejected(invalid, 2., Status::invalidInput);
    invalid = next; invalid.sourceC1.peakMagnitude[0] = .5;
    failures &= rejected(invalid, 2., Status::invalidInput);
    for (double offset : {nan, infinity, -.1, 1.}) {
        invalid = next; invalid.sourceOffset = offset;
        failures &= rejected(invalid, 2., Status::invalidInput);
    }
    for (double s : {nan, infinity, -.1}) failures &= rejected(next, s, Status::invalidInput);
    for (std::uint64_t badClock : {std::uint64_t{0}, std::uint64_t{199}, std::uint64_t{200}}) {
        invalid = next; invalid.sampleClock = badClock;
        failures &= rejected(invalid, 2., Status::nonMonotonicClock);
    }
    invalid = next; invalid.sampleClock = 801;
    failures &= rejected(invalid, 2., Status::excessiveGap);
    failures &= rejected(observed(.421, .4, 300), 2., Status::excessivePhaseIncrement);
    failures &= rejected(observed(.72, .4, 300), 2., Status::excessivePhaseIncrement);

    // The declared gap bound is inclusive, and unsigned-clock rollover is a
    // failed monotonic epoch rather than an accidental small positive gap.
    Policy inclusive = base;
    bounds &= inclusive.advance(observed(.24, .4, 800), 2.).qualified();
    Policy rollover({20, .2});
    const auto maxClock = std::numeric_limits<std::uint64_t>::max();
    bounds &= rollover.seed(observed(.1, .2, maxClock - 10)).qualified();
    bounds &= rollover.advance(observed(.11, .3, maxClock - 1), 2.).qualified();
    bounds &= rollover.advance(observed(.12, .4, 0), 2.).status == Status::nonMonotonicClock;
    for (Policy::Bounds badBounds : {Policy::Bounds{0, .2}, {600, 0.}, {600, -.1},
                                     {600, .5}, {600, 1.}, {600, nan}, {600, infinity}}) {
        Policy invalidPolicy(badBounds);
        bounds &= invalidPolicy.seed(initial).status == Status::invalidBounds && !invalidPolicy.hasAnchor();
    }
    Policy missingSeed({600, .2});
    Observation noSource{};
    stateContract &= missingSeed.seed(noSource).status == Status::missingFundamental && !missingSeed.hasAnchor();
    stateContract &= missingSeed.seed(initial).qualified();
    stateContract &= missingSeed.reseed(initial, Policy::Recovery::keepLogicalKappa).status == Status::invalidState;
    missingSeed.requireReseed();
    stateContract &= missingSeed.reseed(initial, static_cast<Policy::Recovery>(-1)).status == Status::invalidInput;
    stateContract &= missingSeed.recoveryRequired();
    missingSeed.reset();
    stateContract &= !missingSeed.hasAnchor() && !missingSeed.recoveryRequired() && missingSeed.logicalKappaCycles() == 0.;
    stateContract &= missingSeed.seed(initial).targetOffset == initial.sourceOffset;
    double sentinel = 7.;
    for (double invalidP : {nan, infinity, 0., -1.})
        bounds &= !Policy::scaleForMode(Policy::PitchMode::transpose, invalidP, sentinel) && sentinel == 7.;
    bounds &= !Policy::scaleForMode(static_cast<Policy::PitchMode>(-1), 1., sentinel) && sentinel == 7.;

    // Explicit impossibility witness: an actual+.60 and observed-.40 have
    // identical endpoints. This deliberately VIOLATES the caller's .45 bound;
    // endpoint acceptance cannot establish a missing-turn oracle.
    Policy ambiguous({600, .45});
    ambiguous.seed(observed(.10, .2, 0));
    const auto aliased = ambiguous.advance(observed(.70, .3, 100), 1.5);
    const bool hiddenTurnLimit = aliased.qualified() &&
        std::abs(aliased.deltaBetaCycles + .4) < tolerance &&
        periodicError(aliased.logicalKappaCycles, .5 * .6) > .49;

    countAllocations = true;
    bool allocationOperations = true;
    for (unsigned i = 0; i < 1024; ++i) {
        Policy policy({600, .2});
        allocationOperations &= policy.seed(initial).qualified();
        allocationOperations &= policy.advance(good, 2.).qualified();
        allocationOperations &= !policy.advance(noSource, 1.).qualified();
        allocationOperations &= policy.reseed(next, Policy::Recovery::keepLogicalKappa).qualified();
        policy.requireReseed();
        allocationOperations &= policy.reseed(next, Policy::Recovery::resetLogicalKappa).qualified();
        policy.reset();
        double s = 0.;
        allocationOperations &= Policy::scaleForMode(Policy::PitchMode::transpose, .5, s);
    }
    countAllocations = false;
    const std::size_t measuredAllocations = allocations, measuredDeallocations = deallocations;
    const bool allocationFree = allocationOperations && allocations == 0 && deallocations == 0;
    countAllocations = true;
    void* memory = ::operator new(16); ::operator delete(memory);
    void* alignedMemory = ::operator new(64, std::align_val_t{64}); ::operator delete(alignedMemory, std::align_val_t{64});
    countAllocations = false;
    const bool allocationControl = allocations == 2 && deallocations == 2;
    const bool passed = manual && exactP1 && trackerExcursion && vibratoLag && dynamic && absolute && stereo &&
        wraps && failures && recovery && stateContract && bounds && hiddenTurnLimit && allocationFree && allocationControl;
    std::cout << std::boolalpha << std::setprecision(17)
        << "{\"manual_ratios_closed_form\":" << manual << ",\"exact_p1_source_origin\":" << exactP1
        << ",\"tracker_only_excursion\":" << trackerExcursion << ",\"analytic_vibrato_tracking_lag\":" << vibratoLag
        << ",\"dynamic_ratio_no_beta_dP\":" << dynamic << ",\"absolute_note_s0\":" << absolute
        << ",\"stereo_common_phase\":" << stereo << ",\"multiple_wraps_unwrapped_kappa\":" << wraps
        << ",\"failed_intervals_require_reseed\":" << failures << ",\"explicit_keep_reset_recovery\":" << recovery
        << ",\"seed_reset_state_contract\":" << stateContract << ",\"bounds_clock_and_mode_mapping\":" << bounds
        << ",\"hidden_turn_limit_demonstrated\":" << hiddenTurnLimit
        << ",\"allocation_free\":" << allocationFree << ",\"allocation_hook_positive_control\":" << allocationControl
        << ",\"cpp_allocations\":" << measuredAllocations << ",\"cpp_deallocations\":" << measuredDeallocations
        << ",\"manual_observations\":" << manualObservations << ",\"vibrato_observations\":" << vibratoObservations
        << ",\"absolute_observations\":" << absoluteObservations << ",\"maximum_manual_complex_error\":" << maximumManualError
        << ",\"maximum_vibrato_complex_error\":" << maximumVibratoError
        << ",\"maximum_absolute_complex_error\":" << maximumAbsoluteError << ",\"passed\":" << passed << "}\n";
    return passed ? 0 : 1;
}
