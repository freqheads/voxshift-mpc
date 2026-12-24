// Header-only synthetic analysis contracts; no engine/audio rendering/timing.
#include "VoiceAnalysisReference.h"
#include <cstdlib>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>
#include <new>

namespace {
using Reference = vox::VoiceAnalysisReference;
using Settings = vox::VoiceAnalysisReferenceSettings;
using Policy = vox::VoiceAnalysisReferencePolicy;
using Channel = vox::VoiceAnalysisReferenceChannel;
constexpr double tau = 6.283185307179586476925286766559;
bool countAllocations = false;
std::size_t allocations = 0, deallocations = 0;
bool exact(double a, double b) { return std::memcmp(&a, &b, sizeof(a)) == 0; }
double sine(int n, double hz = 220., double rate = 48000.) { return std::sin(tau * hz * n / rate); }
double noise(std::uint32_t& state) { state = state * 1664525u + 1013904223u; return double(state >> 8) / 8388608. - 1.; }
Settings stable() { Settings s; s.policy = Policy::stableEnergyChannel; return s; }
}

void* operator new(std::size_t n) { if (countAllocations) ++allocations; if (void* p = std::malloc(n ? n : 1)) return p; throw std::bad_alloc(); }
void* operator new[](std::size_t n) { return ::operator new(n); }
void operator delete(void* p) noexcept { if (countAllocations && p) ++deallocations; std::free(p); }
void operator delete[](void* p) noexcept { ::operator delete(p); }
void operator delete(void* p, std::size_t) noexcept { ::operator delete(p); }
void operator delete[](void* p, std::size_t) noexcept { ::operator delete(p); }

int main() {
    bool legacy = true, mono = true, anti = true, oneSided = true, silence = true;
    bool hold = true, interrupted = true, invalid = true, setup = true, reset = true;
    bool pan = true, crossfade = true, noiseStable = true, dualF0 = true, dcLimit = true;
    bool sourceClock = true, history = true, discontinuity = true, residualLimit = true;
    bool antiReferenceExact = true, antiMidCancels = true;
    int firstAntiMismatch = -1;
    double antiActual = 0., antiExpected = 0.;

    Reference mid;
    legacy &= mid.prepare() && mid.settings().policy == Policy::legacyMid;
    const double values[] = {0., -0., 8., -8., 1., -1., 1.e-12, -1.e-12,
        std::numeric_limits<double>::denorm_min(), -std::numeric_limits<double>::denorm_min()};
    for (double l : values) for (double r : values) legacy &= exact(mid.tick(l, r), .5 * (l + r));
    std::uint32_t seed = 7531;
    for (int n = 0; n < 10000; ++n) {
        const double l = 8. * noise(seed), r = 8. * noise(seed);
        legacy &= exact(mid.tick(l, r), .5 * (l + r));
    }
    legacy &= mid.observation().midSamples == 10100 && mid.observation().sourceSamples == 10100;
    legacy &= mid.observation().selected == Channel::none && mid.observation().leftMeanSquare == 0.;

    Reference m, a, lOnly, rOnly;
    mono &= m.prepare(stable()); anti &= a.prepare(stable());
    oneSided &= lOnly.prepare(stable()) && rOnly.prepare(stable());
    for (int n = 0; n < 12000; ++n) {
        // Materialize a raw source sample: fixture generation must not contract
        // back into cancellation/reference expressions in a different context.
        volatile double supplied = .2 * sine(n);
        const double x = supplied;
        mono &= exact(m.tick(x, x), x);
        const double antiY = a.tick(x, -x);
        if (!exact(antiY, x) && firstAntiMismatch < 0) { firstAntiMismatch = n; antiActual = antiY; antiExpected = x; }
        antiReferenceExact &= exact(antiY, x);
        antiMidCancels &= .5 * (x - x) == 0.;
        oneSided &= exact(lOnly.tick(x, 0.), x) && exact(rOnly.tick(0., x), x);
    }
    anti &= antiReferenceExact && antiMidCancels && a.observation().selected == Channel::left && a.observation().channelSwitches == 0;
    oneSided &= lOnly.observation().selected == Channel::left && rOnly.observation().selected == Channel::right;
    oneSided &= lOnly.observation().initialSelections == 1 && rOnly.observation().initialSelections == 1;
    oneSided &= lOnly.observation().channelSwitches == 0 && rOnly.observation().channelSwitches == 0;
    oneSided &= rOnly.observation().initialSelectionSample == 2;

    Reference quiet;
    silence &= quiet.prepare(stable());
    for (int n = 0; n < 100; ++n) silence &= quiet.tick(0., 0.) == 0.;
    silence &= !quiet.observation().initialized && quiet.observation().leftSamples == 100;
    silence &= quiet.observation().selected == Channel::left && quiet.observation().initialSelectionSample == 0;
    quiet.tick(0., .2);
    for (int n = 0; n < 48000; ++n) silence &= quiet.tick(0., 0.) == 0.;
    silence &= quiet.observation().selected == Channel::right && quiet.observation().channelSwitches == 0;
    silence &= quiet.observation().initialSelectionSample == 101;

    Reference step;
    hold &= step.prepare(stable());
    for (int n = 0; n < 4800; ++n) step.tick(.2, 0.);
    for (int n = 0; n < 4800 && step.observation().channelSwitches == 0; ++n) step.tick(0., .2);
    const auto switchObservation = step.observation();
    hold &= switchObservation.channelSwitches == 1 && switchObservation.selected == Channel::right;
    hold &= switchObservation.lastSwitchSample == switchObservation.lastSwitchDominanceStartSample + step.switchHoldSamples() - 1;
    hold &= switchObservation.lastSwitchSelectedMeanSquare < switchObservation.lastSwitchAlternateMeanSquare * step.selectedToAlternateSwitchRatio();
    hold &= switchObservation.pendingSwitchSamples == 0 && switchObservation.dominanceStartSample == 0;
    // The returned reference is a hard channel change, with no interpolation.
    discontinuity &= step.tick(.01, -.2) == -.2;
    discontinuity &= switchObservation.lastSwitchSample > 4800 + step.switchHoldSamples();

    Reference broken;
    Settings fast = stable(); fast.energyTimeSeconds = .0001;
    Reference hardSwitch;
    discontinuity &= hardSwitch.prepare(fast);
    for (int n = 0; n < 100; ++n) hardSwitch.tick(.05, 0.);
    double beforeSwitch = .05, afterSwitch = .05;
    for (int n = 0; n < 4096 && hardSwitch.observation().channelSwitches == 0; ++n) {
        beforeSwitch = afterSwitch;
        afterSwitch = hardSwitch.tick(.05, -.2);
    }
    discontinuity &= beforeSwitch == .05 && afterSwitch == -.2 && afterSwitch - beforeSwitch == -.25;
    interrupted &= broken.prepare(fast);
    for (int n = 0; n < 100; ++n) broken.tick(.2, 0.);
    for (int n = 0; n < 4096 && broken.observation().pendingSwitchSamples < 100; ++n) broken.tick(0., .2);
    interrupted &= broken.observation().pendingSwitchSamples == 100;
    for (int n = 0; n < 100; ++n) broken.tick(.2, 0.);
    interrupted &= broken.observation().pendingSwitchSamples == 0 && broken.observation().channelSwitches == 0;
    for (int n = 0; n < 4096 && broken.observation().channelSwitches == 0; ++n) broken.tick(0., .2);
    interrupted &= broken.observation().channelSwitches == 1;
    interrupted &= broken.observation().lastSwitchSample == broken.observation().lastSwitchDominanceStartSample + broken.switchHoldSamples() - 1;

    // A switch during raw silence is a declared energy-history limitation.
    Reference residual;
    residualLimit &= residual.prepare(fast);
    for (int n = 0; n < 100; ++n) residual.tick(.2, 0.);
    for (int n = 0; n < 4096 && residual.observation().pendingSwitchSamples < residual.switchHoldSamples() - 1; ++n) residual.tick(0., .2);
    residualLimit &= residual.observation().pendingSwitchSamples == residual.switchHoldSamples() - 1;
    residualLimit &= residual.tick(0., 0.) == 0. && residual.observation().selected == Channel::right;
    residualLimit &= residual.observation().channelSwitches == 1;

    const double nan = std::numeric_limits<double>::quiet_NaN(), inf = std::numeric_limits<double>::infinity();
    Reference badFrame;
    invalid &= badFrame.prepare(fast);
    for (int n = 0; n < 100; ++n) badFrame.tick(.2, 0.);
    for (int n = 0; n < 4096 && badFrame.observation().pendingSwitchSamples < 100; ++n) badFrame.tick(0., .2);
    invalid &= badFrame.observation().pendingSwitchSamples == 100;
    const auto beforeInvalid = badFrame.observation();
    for (double bad : {nan, inf, -inf, 8.0001, -8.0001}) {
        invalid &= badFrame.tick(bad, 0.) == 0. && badFrame.tick(0., bad) == 0.;
    }
    const auto afterInvalid = badFrame.observation();
    invalid &= afterInvalid.pendingSwitchSamples == 0 && afterInvalid.channelSwitches == 0;
    invalid &= exact(beforeInvalid.leftMeanSquare, afterInvalid.leftMeanSquare) && exact(beforeInvalid.rightMeanSquare, afterInvalid.rightMeanSquare);
    invalid &= afterInvalid.sourceSamples == beforeInvalid.sourceSamples + 10 && afterInvalid.invalidFrames == 10;
    sourceClock &= afterInvalid.sourceSamples == afterInvalid.leftSamples + afterInvalid.rightSamples + afterInvalid.midSamples + afterInvalid.invalidFrames;
    Reference unprepared;
    invalid &= !unprepared.prepared() && unprepared.tick(.2, .2) == 0. && unprepared.observation().invalidFrames == 1;

    for (double rate : {8000., 44100., 48000., 96000., 192000.}) {
        Reference rateReference; auto s = stable(); s.sampleRate = rate; s.switchHoldSeconds = .01001;
        setup &= rateReference.prepare(s) && rateReference.switchHoldSamples() == std::uint64_t(std::ceil(rate * s.switchHoldSeconds));
        setup &= rateReference.energyCoefficient() > 0. && rateReference.energyCoefficient() <= 1.;
        setup &= rateReference.latencySamples() == 0;
    }
    const auto previousSettings = badFrame.settings();
    const auto previousHistory = badFrame.observation();
    for (int field = 0; field < 6; ++field) for (double bad : {nan, inf, -inf, -1., 0., 1.e9}) {
        auto s = stable();
        if (field == 0) s.sampleRate = bad;
        if (field == 1) s.energyTimeSeconds = bad;
        if (field == 2) s.switchAdvantageDb = bad;
        if (field == 3) s.switchHoldSeconds = bad;
        if (field == 4) s.silenceRms = bad;
        if (field == 5) s.policy = static_cast<Policy>(99);
        setup &= !badFrame.prepare(s);
    }
    setup &= badFrame.settings().energyTimeSeconds == previousSettings.energyTimeSeconds;
    setup &= badFrame.observation().sourceSamples == previousHistory.sourceSamples;
    setup &= exact(badFrame.observation().rightMeanSquare, previousHistory.rightMeanSquare);
    // Explicit filtered-input domain accepts overshoot without clipping or
    // rescaling. Default8 and transactional invalid-setup behavior stay intact.
    Reference filteredDomain;auto filteredSettings=stable();filteredSettings.maximumInputMagnitude=64.;
    setup &= filteredDomain.prepare(filteredSettings);
    setup &= exact(filteredDomain.tick(12.,-12.),12.) && filteredDomain.observation().invalidFrames==0;
    const auto filteredHistory=filteredDomain.observation();
    for(double bound:{nan,inf,-inf,-1.,0.,std::numeric_limits<double>::max()}){
        auto invalidSettings=filteredSettings;invalidSettings.maximumInputMagnitude=bound;
        setup &= !filteredDomain.prepare(invalidSettings);
        setup &= filteredDomain.settings().maximumInputMagnitude==64.;
        setup &= filteredDomain.observation().sourceSamples==filteredHistory.sourceSamples;
    }
    const double lower[] = {8000., .0001, 1., .001, 1.e-12};
    const double upper[] = {192000., 1., 60., 1., 1.};
    for (int field = 0; field < 5; ++field) for (int side = 0; side < 4; ++side) {
        auto s = stable();
        const double value = side == 0 ? lower[field] : side == 1 ? upper[field] : side == 2 ?
            std::nextafter(lower[field], -inf) : std::nextafter(upper[field], inf);
        if (field == 0) s.sampleRate = value;
        if (field == 1) s.energyTimeSeconds = value;
        if (field == 2) s.switchAdvantageDb = value;
        if (field == 3) s.switchHoldSeconds = value;
        if (field == 4) s.silenceRms = value;
        Reference boundary;
        setup &= boundary.prepare(s) == (side < 2);
    }
    auto callerSettings = stable(); Reference independentA, independentB;
    history &= independentA.prepare(callerSettings) && independentB.prepare(callerSettings);
    callerSettings.policy = Policy::legacyMid;
    history &= independentA.settings().policy == Policy::stableEnergyChannel;
    for (int n = 0; n < 1000; ++n) independentA.tick(0., .2);
    history &= independentA.observation().selected == Channel::right && independentB.observation().sourceSamples == 0;
    independentA.reset();
    reset &= independentA.prepared() && independentA.observation().selected == Channel::left;
    reset &= independentA.observation().sourceSamples == 0 && independentA.observation().rightMeanSquare == 0.;
    reset &= !independentA.observation().initialized && independentA.tick(.2, -.2) == .2;

    Reference panning, linear;
    pan &= panning.prepare(stable()); crossfade &= linear.prepare(stable());
    for (int n = 0; n < 96000; ++n) {
        const double t = double(n) / 95999., x = .2 * sine(n);
        const double l = x * std::cos(tau * .25 * t), r = x * std::sin(tau * .25 * t);
        const double y = panning.tick(l, r);
        pan &= exact(y, panning.observation().selected == Channel::right ? r : l);
        const double aL = (1. - t) * x, aR = -t * x;
        const double aY = linear.tick(aL, aR);
        crossfade &= exact(aY, linear.observation().selected == Channel::right ? aR : aL);
    }
    pan &= panning.observation().channelSwitches == 1 && panning.observation().selected == Channel::right;
    crossfade &= linear.observation().channelSwitches == 1 && linear.observation().selected == Channel::right;
    Reference antiMidpoint; crossfade &= antiMidpoint.prepare(stable());
    crossfade &= antiMidpoint.tick(.1, -.1) == .1 && .5 * (.1 - .1) == 0.;

    Reference random, twoNotes, dc;
    noiseStable &= random.prepare(stable()); dualF0 &= twoNotes.prepare(stable()); dcLimit &= dc.prepare(stable());
    std::uint32_t seedL = 391, seedR = 1271;
    for (int n = 0; n < 96000; ++n) {
        const double l = .2 * noise(seedL), r = .2 * noise(seedR), y = random.tick(l, r);
        noiseStable &= exact(y, random.observation().selected == Channel::right ? r : l);
        // Equal peak/RMS, unrelated fundamentals. Initial phase favors right.
        const double fL = .2 * sine(n, 220.), fR = .2 * std::cos(tau * 330. * n / 48000.);
        const double fY = twoNotes.tick(fL, fR);
        dualF0 &= exact(fY, fR);
        dcLimit &= dc.tick(.25, .1 * sine(n)) == .25;
    }
    noiseStable &= random.observation().channelSwitches == 0;
    dualF0 &= twoNotes.observation().selected == Channel::right && twoNotes.observation().channelSwitches == 0;
    dcLimit &= dc.observation().selected == Channel::left && dc.observation().channelSwitches == 0;

    countAllocations = true;
    Reference realtime;
    bool allocationCalls = realtime.prepare(stable());
    for (int n = 0; n < 4096; ++n) {
        allocationCalls &= std::isfinite(realtime.tick(n % 2 ? .2 : -.2, n % 3 ? .1 : -.1));
        if (n % 127 == 0) realtime.reset();
    }
    countAllocations = false;
    const bool allocationFree = allocationCalls && allocations == 0 && deallocations == 0;
    countAllocations = true; void* memory = ::operator new(16); ::operator delete(memory); countAllocations = false;
    const bool allocationControl = allocations == 1 && deallocations == 1;
    const bool bounded = sizeof(Reference) <= 256;
    const bool passed = legacy && mono && anti && oneSided && silence && hold && interrupted && invalid && setup && reset && pan && crossfade && noiseStable && dualF0 && dcLimit && sourceClock && history && discontinuity && residualLimit && allocationFree && allocationControl && bounded;
    std::cout << std::boolalpha << std::setprecision(17)
        << "{\"contracts\":{\"legacy_mid_bitwise\":" << legacy << ",\"mono_identity\":" << mono
        << ",\"antiphase_uncancelled\":" << anti << ",\"one_sided_no_half_gain\":" << oneSided
        << ",\"silence_and_initialization\":" << silence << ",\"exact_ratio_hold_clock\":" << hold
        << ",\"interrupted_hold_restarts\":" << interrupted << ",\"invalid_frame_containment\":" << invalid
        << ",\"bounded_setup_transactional_failure\":" << setup << ",\"reset\":" << reset
        << ",\"slow_equal_power_pan\":" << pan << ",\"opposed_linear_energy_crossfade\":" << crossfade
        << ",\"equal_energy_uncorrelated_noise_no_hopping\":" << noiseStable
        << ",\"dual_f0_one_reference_limit\":" << dualF0 << ",\"raw_dc_selection_limit\":" << dcLimit
        << ",\"source_clock_accounting\":" << sourceClock << ",\"copied_settings_independent_history\":" << history
        << ",\"hard_switch_no_blend\":" << discontinuity << ",\"silent_residual_switch_limit\":" << residualLimit
        << ",\"allocation_free\":" << allocationFree << ",\"allocation_positive_control\":" << allocationControl
        << ",\"bounded_storage\":" << bounded << "},\"observations\":{\"object_bytes\":" << sizeof(Reference)
        << ",\"hold_samples_48k\":" << step.switchHoldSamples() << ",\"step_dominance_start_sample\":" << switchObservation.lastSwitchDominanceStartSample
        << ",\"step_switch_sample\":" << switchObservation.lastSwitchSample << ",\"pan_switch_sample\":" << panning.observation().lastSwitchSample
        << ",\"opposed_crossfade_switch_sample\":" << linear.observation().lastSwitchSample
        << ",\"noise_switches\":" << random.observation().channelSwitches
        << ",\"anti_reference_exact\":" << antiReferenceExact << ",\"anti_mid_cancels\":" << antiMidCancels
        << ",\"first_anti_mismatch_sample\":" << firstAntiMismatch << ",\"anti_actual\":" << antiActual << ",\"anti_expected\":" << antiExpected
        << ",\"anti_selected_channel\":" << int(a.observation().selected)
        << ",\"dual_f0_selected_hz\":330,\"unselected_f0_hz\":220,\"dc_reference_value\":0.25,\"latency_samples\":0},\"passed\":" << passed << "}\n";
    return passed ? 0 : 1;
}
