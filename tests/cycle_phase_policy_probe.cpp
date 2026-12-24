// Focused complex-coefficient checks only; no engine or audio rendering.
#include "CyclePhasePolicy.h"
#include <algorithm>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <new>

namespace {
using Policy = vox::CyclePhasePolicy;
using Complex = Policy::Complex;
using Stereo = Policy::StereoC1;
using Generation = Policy::TargetGeneration;
using Status = Policy::Status;
bool countAllocations = false;
std::size_t allocations = 0, deallocations = 0;
constexpr double tolerance = 2.e-14;
Complex phase(double cycles) { return {std::cos(Policy::tau * cycles), std::sin(Policy::tau * cycles)}; }
Stereo stereo(Complex l, Complex r) { return {{l, r}, {std::abs(l), std::abs(r)}}; }
double phaseError(double a, double b) { return std::abs(std::remainder(a - b, 1.)); }
bool aligned(const Stereo& old, const Stereo& raw, double offset) {
    for (std::size_t ch = 0; ch < 2; ++ch) {
        const Complex a = old.coefficient[ch], b = raw.coefficient[ch] * phase(offset);
        if (std::abs(a) == 0. && std::abs(b) == 0.) continue;
        const Complex ratio = (a / std::abs(a)) * std::conj(b / std::abs(b));
        if (std::abs(ratio.imag()) > tolerance || ratio.real() <= 0.) return false;
    }
    return true;
}
}

void* operator new(std::size_t n) { if (countAllocations) ++allocations; if (void* p = std::malloc(n ? n : 1)) return p; throw std::bad_alloc(); }
void* operator new[](std::size_t n) { return ::operator new(n); }
void operator delete(void* p) noexcept { if (countAllocations && p) ++deallocations; std::free(p); }
void operator delete[](void* p) noexcept { ::operator delete(p); }
void operator delete(void* p, std::size_t) noexcept { ::operator delete(p); }
void operator delete[](void* p, std::size_t) noexcept { ::operator delete(p); }

int main() {
    bool exactSine = true, stationary = true, excursion = true, antiphase = true, stereoPhase = true;
    bool incoherent = true, missing = true, blend = true, bounds = true;
    const Stereo axis = stereo({0., -1.}, {0., -1.});
    const auto exact = Policy::align(axis, axis);
    exactSine = exact.qualified() && exact.targetOffset == 0. && exact.coherence == 1.;

    double sourceOld = 0., sourceNew = 0.;
    stationary &= Policy::sourceOffset(960., 686., 240., 0., sourceOld);
    stationary &= Policy::sourceOffset(1200., 926., 240., 0., sourceNew) && sourceOld == sourceNew;
    const auto raw = stereo(Complex{0., -1.} * phase(686. / 240.), Complex{0., -1.} * phase(686. / 240.));
    const Generation previous{raw, sourceOld, true};
    Stereo old{};
    stationary &= Policy::audible({}, previous, 1., old);
    const auto fixed = Policy::align(old, raw);
    stationary &= fixed.qualified() && phaseError(fixed.targetOffset, sourceOld) < tolerance;
    stationary &= aligned(old, raw, fixed.targetOffset);
    // Same exact 240-sample periods at capture endpoints; 48 samples tracked
    // at250 instead of200Hz add .05 input-clock cycles (audit006).
    excursion &= Policy::sourceOffset(1200., 926., 240., .05, sourceNew);
    excursion &= phaseError(sourceNew - sourceOld, -.05) < tolerance;
    const auto corrected = Policy::align(old, raw);
    excursion &= corrected.qualified() && phaseError(corrected.targetOffset, sourceOld) < tolerance;
    const Complex a = old.coefficient[0];
    const double wrongMid = std::abs(.5 * a + .5 * raw.coefficient[0] * phase(sourceNew));
    const double correctMid = std::abs(.5 * a + .5 * raw.coefficient[0] * phase(corrected.targetOffset));
    excursion &= std::abs(wrongMid / std::abs(a) - .9876883405951378) < tolerance;
    excursion &= std::abs(correctMid / std::abs(a) - 1.) < tolerance;

    const Stereo antiRaw = stereo({1., 0.}, {-1., 0.});
    Stereo antiOld{};
    antiphase &= Policy::audible({}, {antiRaw, .18, true}, 1., antiOld);
    const Stereo antiNew = stereo(phase(.31), -phase(.31));
    const auto anti = Policy::align(antiOld, antiNew);
    antiphase &= anti.qualified() && anti.contributingChannels == 2 && anti.coherence > 1. - tolerance;
    antiphase &= phaseError(anti.targetOffset, .87) < tolerance && aligned(antiOld, antiNew, anti.targetOffset);
    // Coherence uses per-channel products, so opposite-polarity audio does
    // not cancel Q. This makes no F0 tracker/acquisition claim.
    const auto quadRaw = stereo({1., 0.}, {0., 2.});
    Stereo quadOld{};
    stereoPhase &= Policy::audible({}, {quadRaw, .27, true}, 1., quadOld);
    const auto quadNew = stereo(phase(.42), Complex{0., 2.} * phase(.42));
    const auto quad = Policy::align(quadOld, quadNew);
    stereoPhase &= quad.qualified() && aligned(quadOld, quadNew, quad.targetOffset);
    const Complex rotatedRatio = (quadNew.coefficient[1] * phase(quad.targetOffset)) /
        (quadNew.coefficient[0] * phase(quad.targetOffset));
    stereoPhase &= std::abs(rotatedRatio - Complex{0., 2.}) < tolerance;

    const auto unit = stereo({1., 0.}, {1., 0.});
    const auto opposed = Policy::align(unit, stereo({1., 0.}, {-1., 0.}));
    incoherent &= !opposed.qualified() && opposed.status == Status::incoherentChannels;
    const auto unequal = Policy::align(stereo({1., 0.}, {.01, 0.}), stereo({1., 0.}, {0., .01}));
    incoherent &= !unequal.qualified() && unequal.status == Status::incoherentChannels;
    incoherent &= unequal.coherence > Policy::minimumCoherence; // Per-channel guard matters.
    const auto within = Policy::align(unit, stereo(phase(-.01), phase(.01)));
    incoherent &= within.qualified();
    const auto excessive = Policy::align(unit, stereo(phase(-.04), phase(.04)));
    incoherent &= !excessive.qualified();

    missing &= !Policy::align({}, {}).qualified();
    auto noC1 = unit; noC1.coefficient[0] = {}; // Other harmonics can still be present.
    missing &= Policy::align(unit, noC1).status == Status::missingFundamental;
    auto weak = unit; weak.coefficient[0] = {.000999, 0.};
    missing &= !Policy::align(unit, weak).qualified();
    weak.coefficient[0] = {.001, 0.};
    missing &= Policy::align(unit, weak).qualified(); // Inclusive relative threshold.
    const auto floor = stereo({Policy::minimumMagnitude, 0.}, {});
    missing &= !Policy::align(floor, floor).qualified(); // Strict absolute threshold.
    const auto mono = stereo({1., 0.}, {});
    missing &= Policy::align(mono, mono).qualified(); // Exactly silent paired channel.
    missing &= !Policy::align(mono, unit).qualified(); // Newly active unmatched channel.

    const Generation p{stereo(phase(.05), Complex{0., 2.} * phase(.05)), .12, true};
    const Generation c{stereo(phase(.41), Complex{0., 2.} * phase(.41)), .09, true};
    constexpr double w = .35;
    Stereo audible{};
    blend &= Policy::audible(p, c, w, audible);
    const Complex independent = (1. - w) * phase(.17) + w * phase(.50);
    blend &= std::abs(audible.coefficient[0] - independent) < tolerance;
    blend &= std::abs(audible.coefficient[1] - Complex{0., 2.} * independent) < tolerance;
    const auto replacement = stereo(phase(.88), Complex{0., 2.} * phase(.88));
    const auto blended = Policy::align(audible, replacement);
    blend &= blended.qualified() && aligned(audible, replacement, blended.targetOffset);
    blend &= phaseError(blended.targetOffset, std::arg(independent) / Policy::tau - .88) < tolerance;
    blend &= phaseError(blended.targetOffset, .12) > .01 && phaseError(blended.targetOffset, .09) > .01;
    Stereo cancelled{};
    blend &= Policy::audible({unit, 0., true}, {stereo({-1., 0.}, {-1., 0.}), 0., true}, .5, cancelled);
    blend &= !Policy::align(cancelled, unit).qualified();
    blend &= Policy::audible(p, {}, 0., audible) && Policy::audible({}, c, 1., audible);

    const double nan = std::numeric_limits<double>::quiet_NaN();
    Stereo unchanged = unit;
    bounds &= !Policy::audible(p, c, -.01, unchanged) && unchanged.coefficient == unit.coefficient;
    bounds &= !Policy::audible(p, c, 1.01, unchanged) && !Policy::audible(p, c, nan, unchanged);
    bounds &= !Policy::audible({}, {}, .5, unchanged);
    auto bad = unit; bad.coefficient[0] = {nan, 0.};
    bounds &= Policy::align(unit, bad).status == Status::invalidInput;
    bad = unit; bad.peakMagnitude[0] = .5;
    bounds &= Policy::align(unit, bad).status == Status::invalidInput;
    double sentinel = 7.;
    bounds &= !Policy::sourceOffset(1., 0., 0., 0., sentinel) && sentinel == 7.;
    bounds &= !Policy::sourceOffset(nan, 0., 1., 0., sentinel) && sentinel == 7.;
    bounds &= !Policy::sourceOffset(1., 0., 1., nan, sentinel) && sentinel == 7.;
    // Shared positive FFT scale must not change the phase decision.
    for (double scale : {1.e-6, 1., 1.e100}) {
        auto scaledOld = antiOld, scaledNew = antiNew;
        for (std::size_t ch = 0; ch < 2; ++ch) {
            scaledOld.coefficient[ch] *= scale; scaledOld.peakMagnitude[ch] *= scale;
            scaledNew.coefficient[ch] *= scale; scaledNew.peakMagnitude[ch] *= scale;
        }
        const auto scaled = Policy::align(scaledOld, scaledNew);
        bounds &= scaled.qualified() && phaseError(scaled.targetOffset, anti.targetOffset) < tolerance;
    }

    countAllocations = true;
    for (int i = 0; i < 1024; ++i) {
        bounds &= Policy::audible(p, c, w, audible);
        bounds &= Policy::align(audible, replacement).qualified();
        bounds &= Policy::sourceOffset(1200., 926., 240., .05, sourceNew);
    }
    countAllocations = false;
    const bool allocationFree = allocations == 0 && deallocations == 0;
    countAllocations = true; void* memory = ::operator new(16); ::operator delete(memory); countAllocations = false;
    const bool allocationControl = allocations == 1 && deallocations == 1;
    const bool passed = exactSine && stationary && excursion && antiphase && stereoPhase && incoherent && missing && blend && bounds && allocationFree && allocationControl;
    std::cout << std::boolalpha << std::setprecision(17)
        << "{\"exact_axis_sine\":" << exactSine << ",\"stationary_exact_period_sine\":" << stationary
        << ",\"tracker_excursion_counterexample\":" << excursion << ",\"antiphase_stereo_coherent\":" << antiphase
        << ",\"stereo_phase_relation_preserved\":" << stereoPhase << ",\"incoherent_channels_rejected\":" << incoherent
        << ",\"missing_and_unreliable_c1_rejected\":" << missing << ",\"audible_blend_phase\":" << blend
        << ",\"bounds_and_transactional_failure\":" << bounds << ",\"allocation_free\":" << allocationFree
        << ",\"allocation_hook_positive_control\":" << allocationControl
        << ",\"wrong_shared_source_offset_midpoint_amplitude\":" << wrongMid / std::abs(a)
        << ",\"aligned_target_midpoint_amplitude\":" << correctMid / std::abs(a)
        << ",\"stereo_coherence\":" << anti.coherence << ",\"blend_target_offset_cycles\":" << blended.targetOffset
        << ",\"passed\":" << passed << "}\n";
    return passed ? 0 : 1;
}
