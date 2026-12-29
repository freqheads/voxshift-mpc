// Scalar policy contracts only. No tracker samples, audio, renderer or device.
#if !defined(VOXSHIFT_PARABOLIC47_POLICY_UNITS) || VOXSHIFT_PARABOLIC47_POLICY_UNITS != 1
#error Explicit_parabolic47_scalar_policy_unit_role_required
#endif
#define VOXSHIFT_REALTIME_TEST_ACCESS 1
#include "AdaptiveVoiceTracker.h"
#include <array>
#include <cfenv>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <utility>

namespace vox {
struct AdaptiveVoiceTrackerTestAccess {
    static double score(double rate, std::size_t lag, double a, double b, double c) noexcept {
        AdaptiveVoiceTracker tracker;
        tracker.settings_.sampleRate = rate;
        return tracker.refinedTroughRankingScore(lag, a, b, c);
    }
    template<class Getter>
    static AdaptiveVoiceResult select(double rate, std::size_t first, std::size_t last,
                                      double rawMinimum, Getter&& get, bool sentinels = false) noexcept {
        AdaptiveVoiceTracker tracker;
        tracker.settings_.sampleRate = rate;
        tracker.settings_.yinSelection = VoiceYinSelection::earliestNearRefinedGlobalMinimum;
        tracker.result_ = {};
        auto& y = tracker.result_.fullRangeSelection;
        y.ready = y.updated = true;
        y.rms = .125;
        y.samplesSeen = 1234;
        y.estimateSample = 1200;
        tracker.result_.fullRange = y;
        tracker.result_.yinGlobalMinimum = rawMinimum;
        if (sentinels) {
            tracker.result_.stableYinEstimates = 2;
            tracker.result_.confirmed.available = true;
            tracker.result_.confirmed.source = VoicePitchSource::fullRangeYin;
            tracker.result_.confirmed.frequencyHz = 123.;
            tracker.result_.confirmed.lowerFundamentalUnexcluded = true;
            tracker.result_.selected.available = true;
            tracker.result_.selected.source = VoicePitchSource::crossingProvisional;
            tracker.result_.selected.frequencyHz = 234.;
            tracker.result_.selected.lowerFundamentalUnexcluded = true;
        }
        // Direct new-branch unit entry only. The caller promises a finite
        // scalar curve and supplies the raw diagnostic as a separate sentinel.
        // This does not execute or replace selectFullCurve's outer finite scan.
        tracker.selectRefinedFullCurve(first, last, std::forward<Getter>(get));
        return tracker.result_;
    }
    static void seedDiagnostic(AdaptiveVoiceTracker& tracker) noexcept {
        tracker.result_.yinRefinedGlobalMinimum = .25;
        tracker.result_.yinGlobalMinimum = .5;
        tracker.result_.yinSelectedLag = 60;
        tracker.result_.yinNearMinimumTroughs = 3;
    }
};
}

namespace {
using Access = vox::AdaptiveVoiceTrackerTestAccess;
struct Checks {
    const char* id;
    std::size_t count = 0;
    void need(bool condition, const char* message) {
        ++count;
        if (!condition) throw std::runtime_error(std::string(id) + ": " + message);
    }
};
bool bits(double a, double b) noexcept { return std::memcmp(&a, &b, sizeof(double)) == 0; }
struct Curve {
    std::array<double, 800> values{};
    std::size_t first = 48, last = 80;
    Curve() { values.fill(1.); }
    void triple(std::size_t lag, double a, double b, double c) {
        values.at(lag - 1) = a; values.at(lag) = b; values.at(lag + 1) = c;
    }
    vox::AdaptiveVoiceResult run(double rate, double rawMinimum, bool sentinels = false) const noexcept {
        return Access::select(rate, first, last, rawMinimum,
            [this](std::size_t lag) noexcept { return values[lag]; }, sentinels);
    }
};
void oldModesAndDefault(Checks& check) {
    check.need(int(vox::VoiceYinSelection::firstThreshold) == 0, "old enum0");
    check.need(int(vox::VoiceYinSelection::earliestNearGlobalMinimum) == 1, "old enum1");
    check.need(int(vox::VoiceYinSelection::earliestNearRefinedGlobalMinimum) == 2, "appended enum2");
    const vox::AdaptiveVoiceSettings settings;
    check.need(settings.yinSelection == vox::VoiceYinSelection::earliestNearGlobalMinimum, "literal old default");
    check.need(bits(settings.minimumYinConfidence, .90), "original confidence threshold");
    check.need(bits(settings.yinGlobalMinimumAbsoluteGap, .01), "original absolute gap");
    check.need(std::fegetround() == FE_TONEAREST, "declared original component rounding scope");
    vox::AdaptiveVoiceTracker tracker;
    check.need(std::isnan(tracker.result().yinRefinedGlobalMinimum), "new diagnostic initiallyNaN");
}
void integerConfidenceBoundary(Checks& check) {
    // Fixed finite ULP neighborhood. The oracle is the ORIGINAL subtraction,
    // deliberately not the non-equivalent algebraic comparison b<=.1.
    double center = .1;
    for (int i = 0; i < 8; ++i) center = std::nextafter(center, 0.);
    bool sawAlgebraicCounterexample = false, sawRejection = false;
    for (int i = 0; i < 17; ++i) {
        Curve curve; curve.triple(60, .25, center, .25);
        const auto result = curve.run(48000., center);
        const bool expected = !(1. - center < .90);
        check.need(result.fullRangeSelection.voiced == expected, "literal confidence admission");
        if (expected) {
            check.need(result.yinSelectedLag == 60, "boundary selected lag");
            check.need(bits(result.fullRangeSelection.confidence, std::clamp(1. - center, 0., 1.)), "raw confidence subtraction");
            sawAlgebraicCounterexample = sawAlgebraicCounterexample || center > .1;
        } else sawRejection = true;
        center = std::nextafter(center, std::numeric_limits<double>::infinity());
    }
    check.need(sawAlgebraicCounterexample && sawRejection, "ULP table straddles literal/algebraic boundary");
    Curve curve;
    curve.triple(60, .125, .0859375, .125);
    curve.triple(70, .25, .1015625, .109375);
    check.need(Access::score(48000., 70, .25, .1015625, .109375) < .0859375, "ineligible trough has attractive fit");
    const auto result = curve.run(48000., .0859375);
    check.need(result.yinSelectedLag == 60 && result.yinNearMinimumTroughs == 1, "refined score never promotes raw-ineligible trough");
    check.need(bits(result.yinRefinedGlobalMinimum, .0859375), "raw-ineligible trough never poisons eligible global minimum");
}
void noEligible(Checks& check) {
    const Curve curve; const auto result = curve.run(48000., 1.);
    check.need(!result.fullRangeSelection.voiced, "unvoiced");
    check.need(result.yinSelectedLag == 0 && result.yinNearMinimumTroughs == 0, "empty selection counters");
    check.need(std::isnan(result.yinRefinedGlobalMinimum), "empty eligible minimumNaN");
    check.need(bits(result.yinGlobalMinimum, 1.), "raw diagnostic preserved");
}
void rawBandTrap(Checks& check) {
    Curve curve; curve.triple(60, .1, .08, .1); curve.triple(70, .3, .095, .0951);
    const auto result = curve.run(48000., .08);
    check.need(.095 > .08 + .01, "later center outside old raw band");
    check.need(result.yinSelectedLag == 70, "all eligible troughs enter refined competition");
    check.need(result.yinNearMinimumTroughs == 1, "only refined-band alternative counted");
    check.need(result.yinRefinedGlobalMinimum < .08 - .01, "global refined minimum computed before earliest choice");
    check.need(bits(result.yinGlobalMinimum, .08), "raw global diagnostic preserved");
    check.need(bits(result.fullRangeSelection.confidence, std::clamp(1. - .095, 0., 1.)), "raw integer confidence published");
}
void earliestNotArgmin(Checks& check) {
    Curve curve; curve.triple(60, .125, .0625, .125);
    curve.triple(65, .125, .0546875, .125); curve.triple(70, .125, .05859375, .125);
    const auto result = curve.run(48000., .0546875);
    check.need(result.yinSelectedLag == 60, "earliest within gap rather than argmin");
    check.need(result.yinNearMinimumTroughs == 3, "count alternatives after earliest winner");
    check.need(bits(result.yinRefinedGlobalMinimum, .0546875), "eligible global minimum");
    check.need(bits(result.fullRangeSelection.periodSamples, 60.), "unchanged symmetric selected period");
}
void exactGapBoundary(Checks& check) {
    Curve edge; edge.triple(60, .125, .01, .125); edge.triple(70, .125, 0., .125);
    const auto included = edge.run(48000., 0.);
    check.need(included.yinSelectedLag == 60 && included.yinNearMinimumTroughs == 2, "exact gap equality admitted");
    Curve outside; outside.triple(60, .125, std::nextafter(.01, 1.), .125); outside.triple(70, .125, 0., .125);
    const auto excluded = outside.run(48000., 0.);
    check.need(excluded.yinSelectedLag == 70 && excluded.yinNearMinimumTroughs == 1, "immediate successor excluded");
}
void negativeCenter(Checks& check) {
    const double center = -.03125;
    check.need(bits(Access::score(48000., 60, .125, center, .0625), center), "negative raw center fallback");
    Curve curve; curve.triple(60, .125, center, .0625);
    const auto result = curve.run(48000., center);
    check.need(result.yinSelectedLag == 60 && result.fullRangeSelection.voiced, "no unrelated negative-center rejection");
    check.need(bits(result.yinRefinedGlobalMinimum, center), "negative ranking minimum retained");
    check.need(bits(result.fullRangeSelection.confidence, 1.), "original confidence clamp");
    check.need(bits(result.fullRangeSelection.periodSamples, 60.125), "old period arithmetic retained");
}
void negativeFit(Checks& check) {
    constexpr double center = 1. / 1024.;
    check.need(bits(Access::score(48000., 60, 1., center, 1. / 512.), center), "negative fit falls back raw instead of zero");
    Curve curve; curve.triple(60, 1., center, 1. / 512.);
    const auto result = curve.run(48000., center);
    check.need(result.yinSelectedLag == 60, "fallback candidate selected");
    check.need(bits(result.fullRangeSelection.periodSamples, 60.4990234375), "fallback does not replace old displacement by zero");
    check.need(bits(result.fullRangeSelection.confidence, 1. - center), "raw confidence preserved");
}
void badFitClasses(Checks& check) {
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const double inf = std::numeric_limits<double>::infinity();
    const double high = std::numeric_limits<double>::max();
    const double tiny = std::numeric_limits<double>::denorm_min();
    constexpr double center = .0625;
    const std::array<std::array<double, 3>, 9> triples{{
        {{center, center, center}}, {{.03125, center, .03125}},
        {{nan, center, .125}}, {{inf, center, .125}}, {{-.125, center, .125}},
        {{high, center, high}}, {{high, center, .125}},
        {{tiny, center, .25}}, {{-tiny, center, .25}}
    }};
    for (const auto& t : triples)
        check.need(bits(Access::score(48000., 60, t[0], t[1], t[2]), center), "bad/subnormal/unsupported-magnitude fit raw fallback");
    check.need(bits(Access::score(48000., 60, high, high, high), high), "unsupported high center raw fallback");
    // Nonfinite in-range raw curves are OUTSIDE this direct ranker contract:
    // selectFullCurve's unchanged complete finite scan rejects them separately.
}
void boundedOffsetFullQuadratic(Checks& check) {
    check.need(bits(Access::score(22050., 23, .03125, .0625, .25), 7. / 256.), "negative clamped offset uses full quadratic");
    check.need(bits(Access::score(22050., 100, .25, .0625, .03125), 7. / 256.), "positive clamped offset uses full quadratic");
    check.need(!bits(Access::score(22050., 23, .03125, .0625, .25), 9. / 256.), "invalid vertex shortcut excluded");
}
void lowerPhysicalEndpoint(Checks& check) {
    check.need(bits(Access::score(48000., 48, .03125, .0625, .25), .0625), "out-of-range fitted coordinate uses raw score");
    Curve curve; curve.last = 60; curve.triple(48, .03125, .0625, .25);
    const auto result = curve.run(48000., .0625);
    check.need(result.yinSelectedLag == 48, "endpoint trough admitted");
    check.need(bits(result.fullRangeSelection.periodSamples, 48.), "old physical period clamp retained");
    check.need(bits(result.fullRangeSelection.frequencyHz, 1000.), "old endpoint frequency");
}
void upperPhysicalEndpoint(Checks& check) {
    check.need(bits(Access::score(22050., 339, .25, .0625, .03125), .0625), "upper endpoint raw score fallback");
    Curve curve; curve.first = 330; curve.last = 339; curve.triple(339, .25, .0625, .03125);
    const auto result = curve.run(22050., .0625);
    check.need(result.yinSelectedLag == 339, "last descending endpoint admitted");
    check.need(bits(result.fullRangeSelection.periodSamples, 22050. / 65.), "old upper period clamp retained");
}
void exactEndpointBoundaryPair(Checks& check) {
    check.need(bits(Access::score(47750., 48, .09375, .0625, .15625), 15. / 256.), "exact physical bound keeps fit");
    const double rateAbove = std::nextafter(47750., std::numeric_limits<double>::infinity());
    check.need(rateAbove / 1000. > 47.75, "adjacent rate changes actual period clamp");
    check.need(bits(Access::score(rateAbove, 48, .09375, .0625, .15625), .0625), "exact changed period uses raw fallback without epsilon");
}
void stateAndGuidanceSeparation(Checks& check) {
    Curve curve; curve.triple(60, .125, .0625, .125);
    const auto result = curve.run(48000., .375, true);
    check.need(result.yinSelectedLag == 60, "new policy updated only full-range selection");
    check.need(bits(result.yinGlobalMinimum, .375), "ranker does not overwrite raw minimum sentinel");
    check.need(result.fullRangeSelection.samplesSeen == 1234 && result.fullRangeSelection.estimateSample == 1200, "raw publication clocks retained");
    check.need(result.fullRange.samplesSeen == 1234 && result.fullRange.estimateSample == 1200, "raw result clocks untouched");
    check.need(result.confirmed.available && bits(result.confirmed.frequencyHz, 123.) && result.confirmed.lowerFundamentalUnexcluded, "ranker does not compose confirmation");
    check.need(result.selected.source == vox::VoicePitchSource::crossingProvisional && bits(result.selected.frequencyHz, 234.) && result.selected.lowerFundamentalUnexcluded, "selection state distinct from confirmed/audible guidance");
    check.need(result.stableYinEstimates == 2, "ranker does not advance stability");
    vox::AdaptiveVoiceTracker tracker; Access::seedDiagnostic(tracker); tracker.reset();
    check.need(std::isnan(tracker.result().yinRefinedGlobalMinimum) && std::isnan(tracker.result().yinGlobalMinimum), "reset restores separate NaN diagnostics");
    check.need(tracker.result().yinSelectedLag == 0 && tracker.result().yinNearMinimumTroughs == 0, "reset counters");
}
}

int main() {
    try {
        const std::array<std::pair<const char*, void (*)(Checks&)>, 14> units{{
            {"old_modes_and_default", oldModesAndDefault},
            {"integer_confidence_boundary", integerConfidenceBoundary},
            {"no_eligible", noEligible}, {"raw_band_trap", rawBandTrap},
            {"earliest_not_argmin_count_all", earliestNotArgmin}, {"gap_boundary", exactGapBoundary},
            {"negative_center", negativeCenter}, {"negative_fit", negativeFit},
            {"bad_fit_classes", badFitClasses}, {"bounded_offset_full_quadratic", boundedOffsetFullQuadratic},
            {"lower_physical_endpoint", lowerPhysicalEndpoint}, {"upper_physical_endpoint", upperPhysicalEndpoint},
            {"exact_endpoint_boundary_pair", exactEndpointBoundaryPair}, {"state_and_guidance", stateAndGuidanceSeparation}
        }};
        std::ostringstream output;
        output << "{\"schema\":\"voxshift-parabolic47-scalar-policy-v1\",\"case_count\":14,\"cases\":[";
        bool comma = false; std::size_t total = 0;
        for (const auto& item : units) {
            Checks check{item.first}; item.second(check); total += check.count;
            if (comma) output << ','; comma = true;
            output << "{\"id\":\"" << item.first << "\",\"passed\":true,\"assertions\":" << check.count << '}';
        }
        output << "],\"total_assertions\":" << total
            << ",\"scope\":\"scalar_policy_contracts_only\",\"raw_backend_samples_processed\":0"
            << ",\"outer_finite_scan_executed\":false,\"guidance_or_render_executed\":false"
            << ",\"audio_generated\":false,\"device_action\":false}\n";
        const auto text = output.str(); std::cout << text; std::cerr << text;
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "parabolic47 scalar policy: " << error.what() << '\n';
        return 2;
    }
}
