// Focused hybrid detector correctness; CONTROL waits below are never callback
// operations or performance measurements. SPDX-License-Identifier: MIT
#define VOXSHIFT_HYBRID_TEST_ACCESS 1
#include "HybridVoiceTracker.h"
#include <cstring>
#include <iostream>
#include <new>
#include <vector>

namespace allocation_probe { thread_local bool active = false; thread_local std::uint64_t count = 0; }
void* operator new(std::size_t n) {
    if (allocation_probe::active) ++allocation_probe::count;
    if (void* p = std::malloc(n ? n : 1)) return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept { std::free(p); }
void* operator new[](std::size_t n) { return ::operator new(n); }
void operator delete[](void* p) noexcept { ::operator delete(p); }
void operator delete(void* p, std::size_t) noexcept { ::operator delete(p); }
void operator delete[](void* p, std::size_t) noexcept { ::operator delete(p); }

namespace vox {
struct HybridVoiceTrackerTestAccess {
    static void epoch(HybridVoiceTracker& t,std::uint64_t value) noexcept { t.epoch_ = value; t.exhausted_ = false; }
    static void stability(HybridVoiceTracker& t,std::size_t value,double hz) noexcept { t.stable_ = value; t.previousYinHz_ = hz; }
};
}

namespace {
void require(bool condition, const char* what) { if (!condition) throw std::runtime_error(what); }
struct Hash {
    std::uint64_t value = 1469598103934665603ull;
    template<class T> void add(const T& v) { const auto* p = reinterpret_cast<const unsigned char*>(&v);
        for (std::size_t i = 0; i < sizeof(T); ++i) { value ^= p[i]; value *= 1099511628211ull; } }
    void add(double v) { if (std::isnan(v)) { const std::uint64_t canonical = 0x7ff8000000000000ull; add(canonical); }
        else { std::uint64_t bits; std::memcpy(&bits, &v, sizeof bits); add(bits); } }
};
#define H(field) h.add(a.field)
void hash(Hash& h, const dsp_lab::runtime::RollingYinResult& a) {
    H(ready); H(voiced); H(updated); H(frequencyHz); H(periodSamples); H(confidence); H(rms); H(samplesSeen); H(estimateSample);
}
void hash(Hash& h, const vox::AdaptivePitchEvidence& a) {
    H(available);H(source);H(frequencyHz);H(periodSamples);H(yinConfidence);H(crossingConsistency);H(waveformAgreement);
    H(evidenceSample);H(evidenceAgeSamples);H(waveformRequiredHistorySamples);H(crossingHistorySamples);H(totalRequiredHistorySamples);
    H(crossingObservedSpanSamples);H(supportOldestAgeSamples);H(supportNewestAgeSamples);H(periodMultiple);H(supportingIntervals);
    H(agreeingCandidates);H(integerMultipleAmbiguity);H(lowerFundamentalUnexcluded);
}
void hash(Hash& h, const dsp_lab::runtime::CrossingPeriodCandidate& a) {
    H(periodSamples);H(frequencyHz);H(periodMultiple);H(supportingIntervals);H(crossingSupported);H(crossingConfidence);
    H(requiredComparisonPairs);H(comparedPairs);H(requiredHistorySamples);H(waveformReady);H(normalizedDifference);H(waveformConfidence);
}
void hash(Hash& h, const dsp_lab::runtime::CrossingPeriodResult& a) {
    H(updated);H(crossingDetected);H(samplesSeen);H(crossingEndingSample);H(crossingFraction);H(lastIntervalSamples);
    H(meanIntervalSamples);H(relativeIntervalSpread);H(intervalCount);H(candidateCount);
    for (const auto& c : a.candidates) hash(h, c);
}
std::uint64_t semantic(const vox::AdaptiveVoiceResult& a) {
    Hash h; H(updated);H(samplesSeen); hash(h,a.provisional);hash(h,a.confirmed);hash(h,a.selected);hash(h,a.crossings);
    hash(h,a.fullRange);hash(h,a.fullRangeSelection);H(yinGlobalMinimum);H(yinSelectedLag);H(yinNearMinimumTroughs);
    H(fullRangeRequiredHistorySamples);H(fullRangeWindowSamples);H(stableYinEstimates);H(strongCrossingCandidates);
    H(crossingYinConflict);H(confirmedDespiteCrossingConflict); return h.value;
}
std::uint64_t semantic(const vox::HybridVoiceYinEvent& a) {
    Hash h; hash(h,a.raw);hash(h,a.selected);H(globalMinimum);H(selectedLag);H(nearMinimumTroughs);H(serial);return h.value;
}
#undef H
double sample(std::uint64_t i, double rate, double hz = 220.) {
    constexpr double pi = 3.1415926535897932384626433832795;
    return .2 * std::sin(2. * pi * hz * double(i) / rate);
}
vox::AdaptiveVoiceSettings settings(double rate = 44100.) {
    vox::AdaptiveVoiceSettings s; s.sampleRate = rate; s.preferStableYinOnCrossingConflict = true; return s;
}
vox::HybridVoiceYinRequest request(const vox::HybridVoiceTracker& tracker, std::uint64_t begin, std::size_t count) {
    vox::HybridVoiceYinRequest r; const auto o = tracker.observation();
    r.sourceBegin = begin; r.count = count; r.epoch = o.epoch; r.configIdentity = o.configIdentity; return r;
}
std::uint64_t sameSample() {
    std::uint64_t compared = 0, positive = 0;
    for (double rate : {8000., 44100., 48000., 96000., 192000.}) {
        for (auto selection : {vox::VoiceYinSelection::firstThreshold, vox::VoiceYinSelection::earliestNearGlobalMinimum}) {
            auto s = settings(rate); s.yinSelection = selection;
            vox::AdaptiveVoiceTracker reference; reference.prepare(s);
            vox::HybridVoiceTracker local; local.prepare(s); local.setReplayMode(true);
            vox::VoiceYinStage stage; stage.prepare(s, local.observation().configIdentity);
            for (std::uint64_t i = 0; i < 10000; ++i) {
                auto in = request(local, i, 1);
                double x = i < 9000 ? sample(i, rate, i < 5000 ? 440. : 110.5) : 0.;
                if (i == 705 || i == 767) x = i == 705 ? std::numeric_limits<double>::quiet_NaN() : 17.;
                in.samples[0] = x; vox::HybridVoiceYinResponse out;
                require(stage.process(in,out), "one-sample stage rejected");
                require(local.setReplayDeliveries(&out,1), "one-sample replay setup");
                const auto& actual = local.tick(x); const auto& expected = reference.tick(x);
                if (semantic(actual) != semantic(expected)) {
                    std::cerr << "same_sample_mismatch rate=" << rate << " index=" << i << " selection=" << int(selection)
                              << " accepted=" << local.observation().acceptedResponses << " malformed=" << local.observation().rejectedMalformed
                              << " stable=" << actual.stableYinEstimates << '/' << expected.stableYinEstimates
                              << " clock=" << actual.samplesSeen << '/' << expected.samplesSeen << '\n';
                    throw std::runtime_error("same-sample full semantic mismatch");
                }
                positive += actual.confirmed.available; ++compared;
            }
        }
    }
    require(positive != 0, "same-sample confirmed positive control missing"); return compared;
}
std::uint64_t batchEvents() {
    std::uint64_t compared = 0;
    for (double rate : {8000.,44100.,192000.}) {
        const auto s = settings(rate); vox::HybridVoiceTracker local; local.prepare(s);
        vox::VoiceYinStage single, batched; single.prepare(s); batched.prepare(s);
        for (std::uint64_t begin = 0; begin < 12288; begin += 128) {
            auto in = request(local, begin, 128); std::array<vox::HybridVoiceYinEvent,27> events{}; std::size_t count = 0;
            for (std::size_t i = 0; i < 128; ++i) {
                in.samples[i] = sample(begin+i,rate,440.);
                auto one = request(local, begin+i,1); one.samples[0] = in.samples[i]; vox::HybridVoiceYinResponse out;
                require(single.process(one,out), "single event reference");
                for (std::size_t k = 0; k < out.eventCount; ++k) events[count++] = out.events[k];
            }
            vox::HybridVoiceYinResponse out; require(batched.process(in,out), "batch event stage");
            require(out.eventCount == count, "batch lost estimate events");
            for (std::size_t k = 0; k < count; ++k) { require(semantic(out.events[k]) == semantic(events[k]), "batch changed unique estimate"); ++compared; }
            if (begin == 12032) require(rate != 8000. || count >= 25, "8k capacity positive control");
        }
    }
    return compared;
}
void ageAndFaults() {
    const auto s = settings(); vox::HybridVoiceTracker local; local.prepare(s); local.setReplayMode(true);
    vox::VoiceYinStage stage; stage.prepare(s); vox::HybridVoiceYinResponse last;
    std::uint64_t i = 0;
    for (; i < 4000; ++i) {
        auto in = request(local,i,1); in.samples[0] = sample(i,s.sampleRate); vox::HybridVoiceYinResponse out;
        require(stage.process(in,out), "age setup stage"); require(local.setReplayDeliveries(&out,1), "age setup replay"); local.tick(in.samples[0]);
        if (out.eventCount && local.result().confirmed.available) { last = out; ++i; break; }
    }
    require(local.result().confirmed.available, "age positive control");
    for (std::uint64_t age = 1; age <= 158; ++age, ++i) {
        auto progress = last; progress.sourceBegin = i; progress.sourceEnd = i + 1; progress.eventCount = 0;
        progress.terminalRaw.samplesSeen = progress.sourceEnd - progress.origin; progress.terminalRaw.updated = false;
        require(local.setReplayDeliveries(&progress,1), "age progress setup"); local.tick(sample(i,s.sampleRate));
        require(local.result().confirmed.available == (age <= 157), "157/158 evidence expiry boundary");
    }
    // Fresh epoch rejects an old packet before it can mutate same-index evidence.
    const auto oldEpoch = local.observation().epoch; local.reset(); require(local.observation().epoch > oldEpoch, "reset epoch did not advance");
    require(local.setReplayDeliveries(&last,1), "old epoch setup"); local.tick(0.);
    require(local.observation().rejectedEpoch == 1 && !local.result().confirmed.available, "old epoch accepted");
    require(!local.setReplayDeliveries(&last,5), "replay overflow silently truncated");
    // Fresh actual stage, then hold without new progress:128 is allowed,129 expires.
    local.reset(); vox::VoiceYinStage fresh; fresh.prepare(s);
    for (i = 0; i < 4000; ++i) {
        auto in = request(local,i,1); in.samples[0] = sample(i,s.sampleRate); vox::HybridVoiceYinResponse out;
        require(fresh.process(in,out), "progress setup stage"); local.setReplayDeliveries(&out,1); local.tick(in.samples[0]);
        if (out.eventCount && local.result().confirmed.available) { last = out; ++i; break; }
    }
    for (std::uint64_t age = 1; age <= 129; ++age,++i) {
        local.tick(sample(i,s.sampleRate));
        require(local.result().confirmed.available == (age <= 128), "128/129 progress expiry boundary");
    }
    // Actual processor maps a dropped-input gap and mid-block invalid sample.
    auto gap = request(local,i+256,128); vox::HybridVoiceYinResponse out;
    require(fresh.process(gap,out) && out.origin == gap.sourceBegin && out.terminalRaw.samplesSeen == 128, "source-gap reset missing");
    gap.sourceBegin += 128; gap.samples[37] = std::numeric_limits<double>::infinity();
    require(fresh.process(gap,out) && out.origin == gap.sourceBegin+38 && out.terminalRaw.samplesSeen == 90, "mid-block invalid origin incorrect");
}
void crossingCoverage() {
    for (double hz : {65.,110.5,344.5,440.,880.,1000.}) {
        const auto s = settings(); vox::AdaptiveVoiceTracker reference; reference.prepare(s);
        vox::HybridVoiceTracker local; local.prepare(s); local.setReplayMode(true); std::size_t provisional = 0;
        for (std::uint64_t i = 0; i < 4096; ++i) {
            const double x = sample(i,s.sampleRate,hz); const auto& a = local.tick(x); const auto& b = reference.tick(x);
            Hash ah,bh; hash(ah,a.crossings); hash(bh,b.crossings); require(ah.value == bh.value, "local crossing stream changed");
            require(a.provisional.available == b.provisional.available, "high-F0 local provisional coverage changed");
            provisional += a.provisional.available;
        }
        require(provisional != 0, "crossing coverage positive missing");
    }
}
void malformedAndCadence() {
    const auto s = settings(); vox::HybridVoiceTracker local; local.prepare(s); local.setReplayMode(true);
    vox::VoiceYinStage stage; stage.prepare(s); vox::HybridVoiceYinResponse batch;
    // Build actual full batches, preserving every event. Deliver only this
    // final batch, with a deliberate voiced/unvoiced/voiced selector sequence.
    for (std::uint64_t begin = 0; begin < 1664; begin += 128) {
        auto in = request(local,begin,128);
        for (std::size_t j = 0; j < 128; ++j) in.samples[j] = sample(begin+j,s.sampleRate);
        require(stage.process(in,batch), "cadence source batch");
    }
    require(batch.eventCount >= 3, "three-event cadence positive control");
    auto& bad = batch.events[batch.eventCount-2].selected;
    bad.voiced = false; bad.frequencyHz = bad.periodSamples = bad.confidence = 0.;
    for (std::uint64_t i = 0; i < batch.sourceEnd; ++i) {
        if (i+1 == batch.sourceEnd) local.setReplayDeliveries(&batch,1);
        local.tick(sample(i,s.sampleRate));
    }
    require(local.observation().acceptedResponses == 1 && local.result().stableYinEstimates == 1 && !local.result().confirmed.available,
        "intermediate unvoiced event did not reset stable chain");
    const auto accepted = local.observation().acceptedEvents;
    local.tick(sample(batch.sourceEnd,s.sampleRate));
    require(local.result().stableYinEstimates == 1 && !local.result().fullRange.updated && local.observation().acceptedEvents == accepted,
        "cached updated event replayed");
    // New envelope and evidence clock cannot make a previously consumed serial
    // new. Conversely a new serial cannot restamp past/future support as current.
    auto next = batch; next.eventCount = 1; next.events[0] = batch.events[batch.eventCount-1];
    auto attempt = [&](vox::HybridVoiceYinResponse r, const char* message) {
        const auto before = local.observation(); require(local.setReplayDeliveries(&r,1), "malformed replay setup");
        local.tick(sample(before.sourceSamples,s.sampleRate));
        require(local.observation().acceptedResponses == before.acceptedResponses, message);
    };
    auto stampEnvelope = [&] {
        next.sourceBegin = local.observation().sourceSamples; next.sourceEnd = next.sourceBegin+1;
        next.terminalRaw.samplesSeen = next.sourceEnd-next.origin;
    };
    stampEnvelope();
    next.events[0].raw.samplesSeen = next.events[0].raw.estimateSample = next.sourceEnd-next.origin;
    next.events[0].selected.samplesSeen = next.events[0].selected.estimateSample = next.events[0].raw.estimateSample;
    next.terminalRaw.estimateSample = next.events[0].raw.estimateSample;
    attempt(next,"duplicate serial accepted in advancing source envelope");
    stampEnvelope(); next.events[0].serial = ++next.lastEstimateSerial;
    // Keep the old support, which no longer belongs to this request.
    attempt(next,"past event accepted in new request");
    stampEnvelope(); next.events[0].raw.samplesSeen = next.events[0].raw.estimateSample = next.sourceEnd-next.origin+1;
    next.events[0].selected.samplesSeen = next.events[0].selected.estimateSample = next.events[0].raw.estimateSample;
    next.terminalRaw.estimateSample = next.events[0].raw.estimateSample;
    attempt(next,"future event accepted");
    attempt(batch,"overlapping old response accepted");
    auto future = batch; future.sourceBegin = local.observation().sourceSamples; future.sourceEnd = future.sourceBegin+2;
    attempt(future,"future response accepted");
    require(local.observation().rejectedMalformed >= 3 && local.observation().rejectedOrder && local.observation().rejectedFuture,
        "malformed/order/future negative controls missing");
}
void synchronousOracle() {
    const auto s = settings(); vox::AdaptiveVoiceTracker reference; reference.prepare(s);
    vox::HybridVoiceTracker tracker;
    require(!tracker.setSynchronousOracleForTest(true), "unprepared synchronous oracle accepted");
    tracker.prepare(s); require(tracker.setSynchronousOracleForTest(true), "oracle setup failed");
    for (std::uint64_t i = 0; i < 10000; ++i) {
        if (i == 4333) { tracker.reset(); reference.reset(); }
        const double x = i == 1001 ? std::numeric_limits<double>::quiet_NaN() : sample(i,s.sampleRate,110.5);
        allocation_probe::active = true; const auto& actual = tracker.tick(x); allocation_probe::active = false;
        const auto& expected = reference.tick(x); require(semantic(actual) == semantic(expected), "owned synchronous oracle differs");
        if ((i+1)%37 == 0) {
            allocation_probe::active = true; tracker.flushPendingAnalysis(); allocation_probe::active = false;
        }
    }
    require(tracker.observation().acceptedResponses == 10000-4333, "oracle reset/source progress mismatch");
    require(tracker.observation().submitted == 0 && tracker.observation().replayErrors == 0, "oracle touched transport or failed");
    require(tracker.setSynchronousOracleForTest(false), "oracle disable failed");
}
void terminalAndExhaustionEdges() {
    const auto s = settings(); vox::HybridVoiceTracker local; local.prepare(s); local.setReplayMode(true);
    vox::VoiceYinStage stage; stage.prepare(s); vox::HybridVoiceYinResponse last;
    std::uint64_t cursor = 0;
    for (; cursor < 4000; ++cursor) {
        auto in = request(local,cursor,1); in.samples[0] = sample(cursor,s.sampleRate); vox::HybridVoiceYinResponse out;
        require(stage.process(in,out), "terminal setup stage"); local.setReplayDeliveries(&out,1); local.tick(in.samples[0]);
        if (out.eventCount && local.result().confirmed.available) { last = out; ++cursor; break; }
    }
    require(local.result().confirmed.available, "terminal setup positive control");
    auto progress = [&] {
        auto r = last; r.sourceBegin = local.observation().sourceSamples; r.sourceEnd = r.sourceBegin+1;
        r.eventCount = 0; r.terminalRaw.samplesSeen = r.sourceEnd-r.origin; r.terminalRaw.updated = false; return r;
    };
    auto reject = [&](vox::HybridVoiceYinResponse r,const char* label) {
        const auto before = local.observation(); local.setReplayDeliveries(&r,1); local.tick(sample(before.sourceSamples,s.sampleRate));
        require(local.observation().acceptedResponses == before.acceptedResponses &&
            local.observation().rejectedMalformed == before.rejectedMalformed+1,label);
    };
    auto bad = progress(); bad.terminalRaw.ready = false; reject(bad,"terminal ready contradicted history");
    bad = progress(); bad.terminalRaw.updated = true; reject(bad,"no-event terminal updated accepted");
    bad = progress(); --bad.terminalRaw.estimateSample; reject(bad,"same-serial estimate clock regressed");
    bad = progress(); ++bad.terminalRaw.estimateSample; reject(bad,"same-serial estimate clock advanced");
    bad = progress(); bad.terminalRaw.estimateSample = 0; reject(bad,"ready terminal lacks estimate");
    bad = progress(); ++bad.lastEstimateSerial; reject(bad,"new serial retained old estimate clock");
    bad = progress(); bad.terminalRaw.frequencyHz = std::numeric_limits<double>::quiet_NaN(); reject(bad,"nonfinite terminal estimate accepted");
    const auto before = local.observation(); auto valid = progress(); local.setReplayDeliveries(&valid,1);
    local.tick(sample(before.sourceSamples,s.sampleRate));
    require(local.observation().acceptedResponses == before.acceptedResponses+1,"ordinary skipped progress rejected");
    // Bring the independent producer through the intentionally rejected source
    // samples, then omit a real estimate publication. A later no-event progress
    // reply has a newer serial/clock and must clear, rather than fake, selection.
    while (cursor < local.observation().sourceSamples) {
        auto in = request(local,cursor,1); in.samples[0] = sample(cursor,s.sampleRate); vox::HybridVoiceYinResponse out;
        require(stage.process(in,out),"terminal producer catchup"); ++cursor;
    }
    bool missingProgress = false;
    for (unsigned n = 0; n < 100 && !missingProgress; ++n,++cursor) {
        auto in = request(local,cursor,1); in.samples[0] = sample(cursor,s.sampleRate); vox::HybridVoiceYinResponse out;
        require(stage.process(in,out),"missing estimate source");
        const bool deliver = !out.eventCount && out.lastEstimateSerial > last.lastEstimateSerial;
        const auto count = local.observation().acceptedResponses;
        if (deliver) local.setReplayDeliveries(&out,1);
        local.tick(in.samples[0]);
        if (deliver) {
            require(local.observation().acceptedResponses == count+1 && !local.result().fullRangeSelection.voiced &&
                local.result().stableYinEstimates == 0 && local.observation().eventGaps,
                "legitimate missing-event progress failed to clear selection"); missingProgress = true;
        }
    }
    require(missingProgress,"missing-event progress positive control absent");
    for (auto remaining : {std::uint64_t(0),std::uint64_t(1)}) {
        vox::HybridVoiceTracker exhausted; exhausted.prepare(s);
        vox::HybridVoiceTrackerTestAccess::epoch(exhausted,std::numeric_limits<std::uint64_t>::max()-remaining);
        const auto allocations = allocation_probe::count; allocation_probe::active = true;
        const bool started = exhausted.startWorker(); allocation_probe::active = false;
        require(!started && !exhausted.ready() && exhausted.observation().exhausted && allocation_probe::count == allocations,
            "exhausted epoch started/allocated a worker");
    }
    auto extreme = s; extreme.stableYinEstimates = std::numeric_limits<std::size_t>::max();
    vox::HybridVoiceTracker stable; stable.prepare(extreme); stable.setSynchronousOracleForTest(true);
    bool seeded = false; unsigned publications = 0;
    for (std::uint64_t i = 0; i < 2000 && publications < 2; ++i) {
        const auto& result = stable.tick(sample(i,s.sampleRate));
        if (!result.fullRangeSelection.updated || !result.fullRangeSelection.voiced) continue;
        if (!seeded) { vox::HybridVoiceTrackerTestAccess::stability(stable,std::numeric_limits<std::size_t>::max()-1,result.fullRangeSelection.frequencyHz); seeded = true; }
        else { require(result.stableYinEstimates == std::numeric_limits<std::size_t>::max(),"SIZE_MAX stable counter wrapped"); ++publications; }
    }
    require(publications == 2,"stable saturation positive controls missing");
}
void partialChunks() {
    const auto s = settings(); vox::HybridVoiceTracker source; source.prepare(s); vox::VoiceYinStage whole, partial;
    whole.prepare(s); partial.prepare(s);
    std::uint64_t sourceBegin = 0; std::uint64_t events = 0;
    for (std::uint64_t block = 0; block < 64; ++block) {
        const std::size_t count = block%3 == 0 ? 37 : block%3 == 1 ? 91 : 128;
        auto in = request(source,sourceBegin,count);
        for (std::size_t i = 0; i < count; ++i) in.samples[i] = sample(sourceBegin+i,s.sampleRate);
        vox::HybridVoiceYinResponse actual; require(partial.process(in,actual), "partial stage rejected owned count");
        std::size_t cursor = 0;
        for (std::size_t i = 0; i < count; ++i) {
            auto one = request(source,sourceBegin+i,1); one.samples[0] = in.samples[i]; vox::HybridVoiceYinResponse expected;
            require(whole.process(one,expected), "partial reference process");
            for (std::size_t j = 0; j < expected.eventCount; ++j) {
                require(cursor < actual.eventCount && semantic(actual.events[cursor++]) == semantic(expected.events[j]), "partial chunk changed event"); ++events;
            }
        }
        require(cursor == actual.eventCount && actual.sourceBegin == sourceBegin && actual.sourceEnd == sourceBegin+count &&
            actual.terminalRaw.samplesSeen == sourceBegin+count, "partial chunk padded or changed clock");
        sourceBegin += count;
    }
    require(events != 0, "partial event positive control missing");
}
void actualWorker() {
    auto s = settings(); vox::HybridVoiceTracker tracker; tracker.prepare(s); require(!tracker.ready(), "prepare started worker");
    const int oldRound = std::fegetround(); require(std::fesetround(FE_DOWNWARD) == 0, "downward test unavailable");
    require(tracker.startWorker() && tracker.ready(), "worker did not start"); require(std::fegetround() == FE_DOWNWARD, "start changed caller FP");
    for (std::uint64_t block = 0; block < 100; ++block) {
        for (std::uint64_t j = 0; j < 128; ++j) {
            const auto i = block*128+j; const auto x = sample(i,s.sampleRate);
            allocation_probe::active = true; tracker.tick(x); allocation_probe::active = false;
        }
        // CONTROL-only rendezvous gives jobs time to run; no timed result.
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
        if (block == 50) { allocation_probe::active = true; tracker.reset(); allocation_probe::active = false; }
    }
    const auto o = tracker.observation(); require(o.acceptedEvents != 0, "actual worker no accepted events");
    require(o.observedWorkerJobs != 0 && o.observedWorkerFpFailures == 0, "worker FP scope or complete cumulative observation failed");
    require(allocation_probe::count == 0, "callback tick/reset allocated"); require(std::fegetround() == FE_DOWNWARD, "tick changed caller FP");
    tracker.stopWorker(); require(!tracker.ready(), "stop left ready"); require(std::fegetround() == FE_DOWNWARD, "stop changed caller FP");
    struct PartialObserver {
        std::uint64_t seen = 0; bool malformed = false;
        static void accept(void* context, const vox::HybridVoiceYinResponse& r, std::uint64_t now) noexcept {
            auto& self = *static_cast<PartialObserver*>(context); ++self.seen;
            self.malformed = self.malformed || r.sourceEnd <= r.sourceBegin || r.sourceEnd-r.sourceBegin != 37 || r.sourceEnd > now;
        }
    } partial;
    require(tracker.startWorker(), "partial flush worker restart");
    tracker.setDeliveryObserver(&PartialObserver::accept,&partial);
    for (std::uint64_t block = 0; block < 100; ++block) {
        for (std::uint64_t j = 0; j < 37; ++j) {
            const double x = sample(block*37+j,s.sampleRate);
            allocation_probe::active = true; tracker.tick(x); allocation_probe::active = false;
        }
        allocation_probe::active = true; tracker.flushPendingAnalysis(); allocation_probe::active = false;
        std::this_thread::sleep_for(std::chrono::milliseconds(1)); // CONTROL only.
    }
    const auto p = tracker.observation();
    require(partial.seen && !partial.malformed && p.submitted == 100 && p.acceptedEvents && !p.rejectedMalformed,
        "actual callback-end flush padded/dropped its partial source count");
    require(allocation_probe::count == 0, "callback-end partial flush allocated");
    tracker.stopWorker(); tracker.setDeliveryObserver(nullptr,nullptr);
    (void)std::fesetround(oldRound);
}
} // namespace
int main() {
    try {
        vox::hybrid_voice_detail::Nearest nearest; mpc::ScopedDenormalsOff denormals;
        require(nearest.valid, "test RNE unavailable");
        const auto snapshots = sameSample(); const auto events = batchEvents(); ageAndFaults(); crossingCoverage(); malformedAndCadence(); synchronousOracle(); terminalAndExhaustionEdges(); partialChunks(); actualWorker();
        std::cout << "{\"schema\":\"voxshift-hybrid37-tracker-check-v1\",\"pass\":true,\"exact_same_sample_snapshots\":" << snapshots
                  << ",\"exact_batched_events\":" << events
                  << ",\"exact_owned_oracle_snapshots\":10000,\"partial_chunk_events\":true,\"actual_callback_end_partial_flush\":true"
                  << ",\"terminal_response_invariants\":true,\"epoch_exhaustion_no_start\":true,\"size_max_stability_saturates\":true"
                  << ",\"freshness_boundaries\":true,\"high_f0_crossings\":true,\"epoch_gap_invalid_reset\":true,\"actual_worker_fp\":true,\"callback_new\":0,\"performance_run\":false}\n";
        return 0;
    } catch (const std::exception& e) { std::cerr << "hybrid37: " << e.what() << '\n'; return 1; }
}
