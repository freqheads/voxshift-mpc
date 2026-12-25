// Differential witness: qualification32 expands the prepared source before execution.
// Build the identical source against frozen30, proposal flag0 and flag1 trees.
#include "AdaptiveVoiceTracker.h"
#include <cfenv>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <limits>

namespace {
bool writeFailed = false;
void word(std::uint64_t value) {
    if (std::fwrite(&value, sizeof value, 1, stdout) != 1) writeFailed = true;
}
void bits(double value) {
    std::uint64_t raw = 0;
    static_assert(sizeof raw == sizeof value, "binary64 witness required");
    std::memcpy(&raw, &value, sizeof raw);
    word(raw);
}
void crossing(const dsp_lab::runtime::CrossingPeriodResult& r) {
    word(r.updated); word(r.crossingDetected); word(r.samplesSeen);
    word(r.crossingEndingSample); bits(r.crossingFraction);
    bits(r.lastIntervalSamples); bits(r.meanIntervalSamples);
    bits(r.relativeIntervalSpread); word(r.intervalCount); word(r.candidateCount);
    // Include all eight entries, including inactive/default-NaN tail entries.
    for (const auto& c : r.candidates) {
        bits(c.periodSamples); bits(c.frequencyHz); word(c.periodMultiple);
        word(c.supportingIntervals); word(c.crossingSupported);
        bits(c.crossingConfidence); word(c.requiredComparisonPairs);
        word(c.comparedPairs); word(c.requiredHistorySamples);
        word(c.waveformReady); bits(c.normalizedDifference); bits(c.waveformConfidence);
    }
}
void evidence(const vox::AdaptivePitchEvidence& e) {
    word(e.available); word(static_cast<std::uint64_t>(e.source));
    bits(e.frequencyHz); bits(e.periodSamples); bits(e.yinConfidence);
    bits(e.crossingConsistency); bits(e.waveformAgreement);
    word(e.evidenceSample); word(e.evidenceAgeSamples);
    word(e.waveformRequiredHistorySamples); word(e.crossingHistorySamples);
    word(e.totalRequiredHistorySamples); bits(e.crossingObservedSpanSamples);
    bits(e.supportOldestAgeSamples); bits(e.supportNewestAgeSamples);
    word(e.periodMultiple); word(e.supportingIntervals); word(e.agreeingCandidates);
    word(e.integerMultipleAmbiguity); word(e.lowerFundamentalUnexcluded);
}
void yin(const dsp_lab::runtime::RollingYinResult& y) {
    word(y.ready); word(y.voiced); word(y.updated);
    bits(y.frequencyHz); bits(y.periodSamples); bits(y.confidence); bits(y.rms);
    word(y.samplesSeen); word(y.estimateSample);
}
void result(const vox::AdaptiveVoiceResult& r) {
    word(r.updated); word(r.samplesSeen);
    evidence(r.provisional); evidence(r.confirmed); evidence(r.selected);
    crossing(r.crossings); yin(r.fullRange); yin(r.fullRangeSelection);
    bits(r.yinGlobalMinimum); word(r.yinSelectedLag); word(r.yinNearMinimumTroughs);
    word(r.fullRangeRequiredHistorySamples); word(r.fullRangeWindowSamples);
    word(r.stableYinEstimates); word(r.strongCrossingCandidates);
    word(r.crossingYinConflict); word(r.confirmedDespiteCrossingConflict);
}
void snapshot(vox::AdaptiveVoiceTracker& tracker, int tickFlags) {
    word(static_cast<unsigned>(tickFlags)); result(tracker.result());
    word(tracker.prepared()); word(tracker.minimumYinLag()); word(tracker.maximumYinLag());
    if (tracker.result().fullRange.updated) {
        // Preserve the complete published curve and endpoint neighbors.
        const auto first = tracker.minimumYinLag(), last = tracker.maximumYinLag();
        for (auto lag = first ? first - 1 : 0; lag <= last + 1; ++lag)
            bits(tracker.normalizedDifferenceAtLag(lag));
    }
    word(static_cast<unsigned>(std::fetestexcept(FE_ALL_EXCEPT)));
}
}

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    const unsigned rate = static_cast<unsigned>(std::strtoul(argv[1], nullptr, 10));
    if (rate != 8000 && rate != 44100 && rate != 48000 && rate != 96000 && rate != 192000) return 2;
    std::fenv_t caller;
    if (std::fegetenv(&caller) != 0) return 3;
    vox::AdaptiveVoiceSettings settings;
    settings.sampleRate = rate;
    settings.preferStableYinOnCrossingConflict = true;
    vox::AdaptiveVoiceTracker tracker;
    const auto setupAllocationBefore = allocation[1], setupFreeBefore = deallocation[1];
    { RtScope scope(RtKind::tick); tracker.prepare(settings); }
    const auto setupAllocations = allocation[1] - setupAllocationBefore;
    const auto setupFrees = deallocation[1] - setupFreeBefore;
    const auto tickAllocationBefore = allocation[1], tickFreeBefore = deallocation[1];
    const auto resetAllocationBefore = allocation[2], resetFreeBefore = deallocation[2];
    word(setupAllocations); word(setupFrees);
    word(sizeof tracker); word(alignof(decltype(tracker)));
    word(sizeof(vox::AdaptiveVoiceResult)); word(sizeof(dsp_lab::runtime::CrossingPeriodResult));
    std::feclearexcept(FE_ALL_EXCEPT); snapshot(tracker, std::fetestexcept(FE_ALL_EXCEPT));
    std::uint64_t ordinary = 0, events = 0, expiry = 0, eightCandidates = 0;
    const unsigned frames = rate / 5;
    for (unsigned n = 0; n < frames; ++n) {
        // Generated diagnostics only; no recordings or audio files are read.
        const double t = double(n) / rate;
        const double hz = n < frames / 4 ? 800. : 110.5;
        const double phase = 6.283185307179586476925286766559 * hz * t;
        double x = n < frames / 2 ? .12 * std::sin(phase) + .03 * std::sin(3. * phase + .17) : 0.;
        if (n >= 3 * frames / 4) x = (n & 1) ? .0015 : -.0015;
        // Clear only after source generation; observe tracker flags before tracing.
        std::feclearexcept(FE_ALL_EXCEPT);
        { RtScope scope(RtKind::tick); tracker.tick(x); }
        const int flags = std::fetestexcept(FE_ALL_EXCEPT);
        const auto& c = tracker.result().crossings;
        ordinary += !c.updated && !c.crossingDetected;
        events += c.crossingDetected;
        expiry += c.updated && !c.crossingDetected;
        eightCandidates += c.candidateCount == 8;
        snapshot(tracker, flags);
    }
    // Invalid wrapper inputs reset BOTH trackers; first following tick must sync.
    const double special[] = {std::numeric_limits<double>::quiet_NaN(),
        std::numeric_limits<double>::infinity(), -std::numeric_limits<double>::infinity(),
        16.000000000000004, -16.000000000000004};
    for (double x : special) {
        std::feclearexcept(FE_ALL_EXCEPT); { RtScope scope(RtKind::tick); tracker.tick(x); }
        snapshot(tracker, std::fetestexcept(FE_ALL_EXCEPT));
        for (double y : {-.002, -.0005, .0001, .0002, .002, 0., -0.,
                         std::numeric_limits<double>::denorm_min()}) {
            std::feclearexcept(FE_ALL_EXCEPT); { RtScope scope(RtKind::tick); tracker.tick(y); }
            snapshot(tracker, std::fetestexcept(FE_ALL_EXCEPT));
        }
    }
    // Test-only access is opened in the wrapper, using the maintained access seam pattern.
    // Mutate only actual nonconst test-owned objects at suspended boundaries.
    tracker.crossings_.reset();
    std::feclearexcept(FE_ALL_EXCEPT); { RtScope scope(RtKind::tick); tracker.tick(.002); }
    snapshot(tracker, std::fetestexcept(FE_ALL_EXCEPT));
    const_cast<dsp_lab::runtime::CrossingPeriodResult&>(tracker.crossings_.result()).samplesSeen =
        std::numeric_limits<std::uint64_t>::max();
    std::feclearexcept(FE_ALL_EXCEPT); { RtScope scope(RtKind::tick); tracker.tick(-.002); }
    snapshot(tracker, std::fetestexcept(FE_ALL_EXCEPT));
    tracker.result_.crossings.samplesSeen = 77; // Deliberately stale cached clock.
    std::feclearexcept(FE_ALL_EXCEPT); { RtScope scope(RtKind::tick); tracker.tick(.002); }
    snapshot(tracker, std::fetestexcept(FE_ALL_EXCEPT));
    tracker.result_.samplesSeen = std::numeric_limits<std::uint64_t>::max();
    std::feclearexcept(FE_ALL_EXCEPT); { RtScope scope(RtKind::tick); tracker.tick(-.002); }
    snapshot(tracker, std::fetestexcept(FE_ALL_EXCEPT));
    std::feclearexcept(FE_ALL_EXCEPT); { RtScope scope(RtKind::reset); tracker.reset(); }
    snapshot(tracker, std::fetestexcept(FE_ALL_EXCEPT));
    const auto tickAllocations = allocation[1] - tickAllocationBefore;
    const auto tickFrees = deallocation[1] - tickFreeBefore;
    const auto resetAllocations = allocation[2] - resetAllocationBefore;
    const auto resetFrees = deallocation[2] - resetFreeBefore;
    word(tickAllocations); word(tickFrees); word(resetAllocations); word(resetFrees);
    word(ordinary); word(events); word(expiry); word(eightCandidates);
    // Coverage is reported; root must admit the complete planned cohort's union.
    std::fprintf(stderr, "ordinary=%llu crossing=%llu expiry=%llu eight=%llu\n",
        static_cast<unsigned long long>(ordinary), static_cast<unsigned long long>(events),
        static_cast<unsigned long long>(expiry), static_cast<unsigned long long>(eightCandidates));
    const int restore = std::fesetenv(&caller);
    if (tickAllocations || tickFrees || resetAllocations || resetFrees) return 5;
    return writeFailed || restore != 0 ? 4 : 0;
}
