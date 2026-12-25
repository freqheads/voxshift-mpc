// Actual rolling-engine detector filters and full-band audible-path regression.
// DSP Lab supplies compilation, bounded scratch storage and byte comparison.
#include "VoxShiftRenderer.h"
#include <array>
#include <cmath>
#include <complex>
#include <cstdio>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <vector>

#ifndef VOXSHIFT_TEST_BLOCK
#define VOXSHIFT_TEST_BLOCK 128
#endif

namespace vox {
struct RealtimeEngineTestAccess {
    using Coefficients = std::array<double, 5>;
    static Coefficients coefficients(const RealtimeEngine& e, int chain, bool high) {
        const auto& s = chain == 0 ? (high ? e.pitchHighpass_ : e.pitchLowpass_) :
            (high ? e.referenceHighpass_[std::size_t(chain - 1)] : e.referenceLowpass_[std::size_t(chain - 1)]);
        return {s.b0, s.b1, s.b2, s.a1, s.a2};
    }
    static double mono(RealtimeEngine& e, double x) {
        return e.pitchLowpass_.tick(e.pitchHighpass_.tick(x));
    }
    static double stable(RealtimeEngine& e, double l, double r) {
        return e.stableFilteredAnalysis(l, r);
    }
    static double channel(RealtimeEngine& e, int chain, double x) {
        if (!chain) return mono(e, x);
        return e.referenceLowpass_[std::size_t(chain - 1)].tick(
            e.referenceHighpass_[std::size_t(chain - 1)].tick(x));
    }
    static std::array<double, 12> states(const RealtimeEngine& e) {
        return {e.pitchHighpass_.z1, e.pitchHighpass_.z2, e.pitchLowpass_.z1, e.pitchLowpass_.z2,
            e.referenceHighpass_[0].z1, e.referenceHighpass_[0].z2,
            e.referenceLowpass_[0].z1, e.referenceLowpass_[0].z2,
            e.referenceHighpass_[1].z1, e.referenceHighpass_[1].z2,
            e.referenceLowpass_[1].z1, e.referenceLowpass_[1].z2};
    }
    static auto reference(const RealtimeEngine& e) { return e.analysisReference_.observation(); }
    static double raw(const RealtimeEngine& e, int channel, int age = 1) {
#if VOXSHIFT_RUNTIME_PROFILE != 0
        return e.channels_[std::size_t(channel)].raw.underlying().read(float(age));
#else
        return e.channels_[std::size_t(channel)].raw.read(double(age));
#endif
    }
    static bool search(const RealtimeEngine& e, int rate) {
        const auto& adaptive = e.adaptivePitchTracker_.result();
        return e.pitchTracker_.minimumLag() == std::size_t(std::ceil(rate / 1000.)) &&
            e.pitchTracker_.maximumLag() == std::size_t(std::floor(rate / 65.)) &&
            adaptive.fullRangeRequiredHistorySamples - adaptive.fullRangeWindowSamples - 1 ==
                std::size_t(std::floor(rate / 65.));
    }
};
}

namespace {
using Access = vox::RealtimeEngineTestAccess;
constexpr double Tau = 6.283185307179586476925286766559;
constexpr double LowCutoff = 70.;
constexpr std::array<int, 7> Rates{8000, 22050, 32000, 44100, 48000, 96000, 192000};
std::uint64_t checks = 0, failures = 0;
void check(bool ok, const char* message) {
    ++checks;
    if (!ok && ++failures <= 16) std::cerr << "FAIL: " << message << '\n';
}
template<class T> void emit(const T& value) {
    if (std::fwrite(&value, sizeof value, 1, stdout) != 1) std::exit(3);
}
double amplitude(int rate, double frequency, std::size_t n) {
    return .125 * std::sin(Tau * frequency * double(n) / rate + .31);
}
bool stablePoles(const Access::Coefficients& c) {
    for (double v : c) if (!std::isfinite(v)) return false;
    const auto root = std::sqrt(std::complex<double>(c[3] * c[3] - 4. * c[4], 0.));
    return std::abs((-c[3] + root) * .5) < 1. && std::abs((-c[3] - root) * .5) < 1.;
}
double measuredDb(vox::RealtimeEngine& e, int rate, double frequency, int chain) {
    e.reset();
    const auto settle = std::size_t(std::ceil(rate * .15));
    const auto count = std::size_t(std::ceil(rate * .30));
    double in = 0., out = 0.;
    for (std::size_t n = 0; n < settle + count; ++n) {
        const double x = amplitude(rate, frequency, n), y = Access::channel(e, chain, x);
        check(std::isfinite(y), "finite measured filter response");
        if (n >= settle) { in += x * x; out += y * y; }
    }
    return 10. * std::log10(out / in);
}
void response(vox::RealtimeEngine& e, int rate) {
    const double upper = std::min(15000., rate * .475);
    for (int chain = 0; chain < 3; ++chain) {
        check(Access::coefficients(e, chain, true) == Access::coefficients(e, 0, true), "all three HP coefficient sets match");
        check(Access::coefficients(e, chain, false) == Access::coefficients(e, 0, false), "all three LP coefficient sets match");
        check(stablePoles(Access::coefficients(e, chain, true)), "stable highpass poles");
        check(stablePoles(Access::coefficients(e, chain, false)), "stable lowpass poles");
        const double low = measuredDb(e, rate, LowCutoff, chain);
        const double high = measuredDb(e, rate, upper, chain);
        const double mid = measuredDb(e, rate, 1000., chain);
        const double below = measuredDb(e, rate, 20., chain);
        const double above = measuredDb(e, rate, std::min(upper * 1.20, rate * .49), chain);
        check(low >= -3.2 && low <= -2.8, "70 Hz is the actual -3 dB boundary");
        check(high >= -3.2 && high <= -2.8, "effective upper cutoff is the actual -3 dB boundary");
        check(std::abs(mid) < .1, "1 kHz passband remains near unity");
        check(below < -20. && below > -80., "low out-of-band material rolls off without a brick wall");
        check(above < -3.8 && above > -80., "high out-of-band material rolls off without a brick wall");
        for (double v : {low, high, mid, below, above}) emit(v);
        std::cerr << "{\"kind\":\"response\",\"rate\":" << rate << ",\"chain\":" << chain
            << ",\"low_hz\":" << LowCutoff << ",\"upper_hz\":" << upper
            << ",\"low_db\":" << low << ",\"upper_db\":" << high
            << ",\"mid_db\":" << mid << ",\"below_db\":" << below << ",\"above_db\":" << above << "}\n";
    }
}
void references(vox::RealtimeEngine& e, int rate) {
    // The same engine's independent mono/reference states start at zero. Exact
    // equality observes actual Section::tick calls, including contraction.
    for (int layout = 0; layout < 3; ++layout) {
        e.reset();
        for (std::size_t n = 0; n < 1024; ++n) {
            const double x = amplitude(rate, 70., n) + amplitude(rate, 1000., n) * .25;
            const double mono = Access::mono(e, x);
            const double selected = Access::stable(e, layout == 2 ? 0. : x, layout == 1 ? -x : x);
            check(mono == selected, "coherent/antiphase/right-only reference is filtered exactly once");
            const auto o = Access::reference(e);
            check(o.invalidFrames == 0 && o.sourceSamples == n + 1, "one reference selection per source sample");
            if (n > 16) check(o.selected == (layout == 2 ? vox::VoiceAnalysisReferenceChannel::right :
                vox::VoiceAnalysisReferenceChannel::left), "deterministic stereo analysis selection");
            emit(selected);
        }
    }
    e.reset();
    for (std::size_t n = 0; n < std::size_t(rate / 5); ++n)
        (void)Access::stable(e, amplitude(rate, 20., n) * 2., amplitude(rate, 1000., n));
    check(Access::reference(e).selected == vox::VoiceAnalysisReferenceChannel::right,
        "selection compares filtered energy rather than stronger raw off-band audio");
}
void resetAndReprepare(vox::RealtimeEngine& e, int rate, const vox::RealtimeSettings& settings) {
    std::array<double, 257> expected{};
    e.reset();
    for (std::size_t n = 0; n < expected.size(); ++n)
        expected[n] = Access::stable(e, amplitude(rate, 70., n), -amplitude(rate, 70., n));
    for (int pass = 0; pass < 3; ++pass) {
        if (pass == 0) e.reset();
        else {
            if (pass == 2) e.prepare(float(rate == 8000 ? 192000 : 8000), settings);
            e.prepare(float(rate), settings);
        }
        for (std::size_t n = 0; n < expected.size(); ++n)
            check(Access::stable(e, amplitude(rate, 70., n), -amplitude(rate, 70., n)) == expected[n],
                "reset/same-rate/cross-rate reprepare retains deterministic filter state");
    }
}
struct Input { float left, right; };
Input fullBand(int rate, std::size_t n) {
    const double upper = rate > 36000 ? 18000. : rate * .4;
    return {float(amplitude(rate, 40., n) + amplitude(rate, upper, n) * .5),
        float(-amplitude(rate, 40., n) * .75 + amplitude(rate, upper, n) * .25)};
}
void fullBandTick(vox::RealtimeEngine& e, int rate, const vox::RealtimeSettings& settings) {
    for (int path = 0; path < 3; ++path) {
        vox::Controls c;
        if (path) { c.pitch = 7.; c.formant = -3.; }
        if (path == 1) c.mix = 0.;
        if (path == 2) { c.bypass = true; c.drive = .7f; c.gain = .3f; }
        std::vector<Input> first;
        for (int repeat = 0; repeat < 3; ++repeat) {
            if (repeat == 2) e.prepare(float(rate), settings);
            e.reset(c);
            Input previous{};
            for (std::size_t begin = 0; begin < 513; begin += VOXSHIFT_TEST_BLOCK) {
                for (std::size_t n = begin; n < std::min<std::size_t>(513, begin + VOXSHIFT_TEST_BLOCK); ++n) {
                    const auto input = fullBand(rate, n);
                    float l = 0, r = 0; e.tick(input.left, input.right, l, r, c);
                    check(l == input.left && r == input.right, "neutral/dry/bypass output is the exact current full-band sample");
                    check(Access::raw(e, 0) == input.left && Access::raw(e, 1) == input.right,
                        "actual audible raw history retains the exact unfiltered current sample");
                    if (n) check(Access::raw(e, 0, 2) == previous.left && Access::raw(e, 1, 2) == previous.right,
                        "actual raw history retains the previous unfiltered sample");
                    check(e.latencySamples() == 0, "no output queue");
                    if (!repeat) first.push_back({l, r});
                    else check(l == first[n].left && r == first[n].right, "actual engine reset/reprepare deterministic output");
                    previous = input; emit(l); emit(r);
                }
            }
        }
    }
    vox::Controls c; e.reset(c);
    for (int n = 0; n < 513; ++n) {
        const Input input = n ? Input{0, 0} : Input{.25f, -.125f};
        float l = 0, r = 0; e.tick(input.left, input.right, l, r, c);
        check(l == input.left && r == input.right, "same-sample impulse with no queued output tail");
    }
    std::cerr << "{\"kind\":\"fullband\",\"rate\":" << rate
        << ",\"low_hz\":40,\"high_hz\":" << (rate > 36000 ? 18000. : rate * .4)
        << ",\"paths\":3,\"repetitions\":3,\"frames_per_path\":513}\n";
}
void actualTickAnalysis(vox::RealtimeEngine& e, vox::RealtimeEngine& expected, int rate,
        const vox::RealtimeSettings& settings) {
    for (bool adaptive : {false, true}) for (bool stable : {false, true}) {
        auto selected = settings; selected.adaptivePitchAnalysis = adaptive;
        selected.minimumRenderPitchHz = adaptive ? 110. : 0.;
        selected.analysisReference = stable ? vox::VoiceAnalysisReferencePolicy::stableEnergyChannel :
            vox::VoiceAnalysisReferencePolicy::legacyMid;
        e.prepare(float(rate), selected); expected.prepare(float(rate), selected);
        vox::Controls c; c.mix = 0.; e.reset(c); expected.reset(c);
        for (std::size_t n = 0; n < 129; ++n) {
            const auto input = fullBand(rate, n);
            if (stable) (void)Access::stable(expected, input.left, input.right);
            else (void)Access::mono(expected, .5 * (double(input.left) + double(input.right)));
            float l = 0, r = 0; e.tick(input.left, input.right, l, r, c);
            check(Access::states(e) == Access::states(expected), "actual adaptive/legacy tick filters the chosen reference exactly once");
            check(l == input.left && r == input.right, "analysis branch does not replace audible samples");
        }
    }
}
void sanitation(vox::RealtimeEngine& e, vox::RealtimeEngine& expected, int rate,
        const vox::RealtimeSettings& settings) {
    e.prepare(float(rate), settings); expected.prepare(float(rate), settings);
    vox::Controls c; c.mix = 0.; e.reset(c); expected.reset(c);
    const std::array<float, 7> bad{std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(), -std::numeric_limits<float>::infinity(), 9.f, -9.f, .125f, 0.f};
    for (std::size_t n = 0; n < 257; ++n) {
        const float l = n < bad.size() ? bad[n] : fullBand(rate, n).left;
        const float r = n < bad.size() ? bad[bad.size() - 1 - n] : fullBand(rate, n).right;
        const float cleanL = std::isfinite(l) ? std::clamp(l, -8.f, 8.f) : 0.f;
        const float cleanR = std::isfinite(r) ? std::clamp(r, -8.f, 8.f) : 0.f;
        float a = 0, b = 0, x = 0, y = 0;
        e.tick(l, r, a, b, c); expected.tick(cleanL, cleanR, x, y, c);
        check(a == cleanL && b == cleanR && a == x && b == y, "real tick sanitizes invalid input and recovers exact full-band output");
        check(Access::states(e) == Access::states(expected), "invalid input cannot poison detector state");
        check(Access::raw(e, 0) == cleanL && Access::raw(e, 1) == cleanR, "sanitized current samples reach actual history");
        emit(a); emit(b);
    }
}
}

int main() {
    std::cerr << std::setprecision(12);
    auto engine = std::make_unique<vox::RealtimeEngine>();
    auto expected = std::make_unique<vox::RealtimeEngine>();
    const auto settings = voxshift_detail::rollingSettings();
    check(settings.minimumRenderPitchHz == 110., "110 Hz rendering threshold is unchanged");
    for (int rate : Rates) {
        engine->prepare(float(rate), settings);
        check(Access::search(*engine, rate), "actual legacy/adaptive pitch search retains 65..1000 Hz support");
        response(*engine, rate); references(*engine, rate); resetAndReprepare(*engine, rate, settings);
        fullBandTick(*engine, rate, settings);
        actualTickAnalysis(*engine, *expected, rate, settings);
        sanitation(*engine, *expected, rate, settings);
    }
    std::cerr << "{\"kind\":\"summary\",\"passed\":" << (failures ? "false" : "true")
        << ",\"checks\":" << checks << ",\"failures\":" << failures
        << ",\"rates\":7,\"filter_chains\":3,\"low_hz\":" << LowCutoff
        << ",\"upper_hz\":15000,\"search_min_hz\":65,\"search_max_hz\":1000,\"render_min_hz\":110}\n";
    return failures ? 1 : 0;
}
