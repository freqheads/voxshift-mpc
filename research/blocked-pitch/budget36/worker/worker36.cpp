// Standalone ANALYSIS COMPONENT experiment; no production/audio renderer integration.
// SPDX-License-Identifier: MIT
#include "AdaptiveVoiceTracker.h"
#include "mpc_plugin.h"
#include <dsp_lab/rt_bounded_worker.hpp>
#include <dsp_lab/benchmark.hpp>
#include <dsp_lab/callback_cadence.hpp>
#include <array>
#include <cfenv>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <new>
#include <stdexcept>
#include <thread>
#include <type_traits>
#include <vector>

namespace allocation_probe {
thread_local bool observe = false;
thread_local std::uint64_t news = 0, deletes = 0;
inline void made() noexcept { if (observe) ++news; }
inline void freed(void* p) noexcept { if (observe && p) ++deletes; }
}
#if defined(__GNUC__) || defined(__clang__)
#define W36_NOINLINE __attribute__((noinline))
#else
#define W36_NOINLINE
#endif
W36_NOINLINE void* operator new(std::size_t n) {
    allocation_probe::made();
    if (auto* p = std::malloc(n ? n : 1)) return p;
    throw std::bad_alloc();
}
W36_NOINLINE void operator delete(void* p) noexcept { allocation_probe::freed(p); std::free(p); }
W36_NOINLINE void* operator new[](std::size_t n) { return ::operator new(n); }
W36_NOINLINE void operator delete[](void* p) noexcept { ::operator delete(p); }
W36_NOINLINE void operator delete(void* p, std::size_t) noexcept { ::operator delete(p); }
W36_NOINLINE void operator delete[](void* p, std::size_t) noexcept { ::operator delete(p); }
W36_NOINLINE void* operator new(std::size_t n, std::align_val_t a) {
    allocation_probe::made(); void* p = nullptr;
    if (posix_memalign(&p, static_cast<std::size_t>(a), n ? n : 1) == 0) return p;
    throw std::bad_alloc();
}
W36_NOINLINE void operator delete(void* p, std::align_val_t) noexcept { ::operator delete(p); }
W36_NOINLINE void* operator new[](std::size_t n, std::align_val_t a) { return ::operator new(n, a); }
W36_NOINLINE void operator delete[](void* p, std::align_val_t a) noexcept { ::operator delete(p, a); }
W36_NOINLINE void operator delete(void* p, std::size_t, std::align_val_t a) noexcept { ::operator delete(p, a); }
W36_NOINLINE void operator delete[](void* p, std::size_t, std::align_val_t a) noexcept { ::operator delete(p, a); }

namespace w36 {
using Clock = std::chrono::steady_clock;
constexpr std::size_t block = 128, inputCapacity = 2, outputCapacity = 4;
constexpr double rate = 44100.;
constexpr std::uint64_t maxProgressLag = 128, yinCadence = 29;
constexpr std::uint64_t maxConfirmedAge = maxProgressLag + yinCadence;
constexpr double pi = 3.1415926535897932384626433832795;

struct Request {
    std::array<double, block> filteredMono{};
    std::uint64_t sourceBegin = 0, epoch = 0;
};
enum Discontinuity : std::uint32_t { initial = 1, epochChange = 2, sourceGap = 4, internalReset = 8 };
struct Response {
    vox::AdaptiveVoiceResult analysis{};
    std::uint64_t sourceEnd = 0, origin = 0, epoch = 0, discontinuitySerial = 0;
    std::uint32_t discontinuity = 0;
    bool nearestInsideJob = false, callerFpRestored = false;
    double jobWallNs = 0., cumulativeJobWallNs = 0., maximumJobWallNs = 0.;
    std::uint64_t cumulativeJobs = 0;
    std::uint64_t jobNews = 0, jobDeletes = 0;
};
static_assert(std::is_trivially_copyable_v<Request>);
static_assert(std::is_trivially_copyable_v<vox::AdaptiveVoiceResult>);
static_assert(std::is_trivially_copyable_v<Response>);

std::uint64_t fpControl() noexcept {
#if defined(__aarch64__)
    std::uint64_t v; __asm__ __volatile__("mrs %0, fpcr" : "=r"(v)); return v;
#elif defined(__arm__)
    std::uint32_t v; __asm__ __volatile__("vmrs %0, fpscr" : "=r"(v)); return v;
#elif defined(__SSE__) || defined(__x86_64__)
    std::uint32_t v; __asm__ __volatile__("stmxcsr %0" : "=m"(v));
    return v & ~std::uint32_t(0x3f); // Exception-status flags are not control state.
#else
    return 0;
#endif
}
struct NearestScope {
    const int saved = std::fegetround();
    const bool valid = saved != -1 && std::fesetround(FE_TONEAREST) == 0;
    ~NearestScope() { if (saved != -1) (void)std::fesetround(saved); }
};
vox::AdaptiveVoiceSettings settings() {
    vox::AdaptiveVoiceSettings s;
    s.sampleRate = rate;
    s.preferStableYinOnCrossingConflict = true; // renderer rollingSettings().
    return s;
}

class Processor {
public:
    // The tracker is nonmovable. This private unique owner is moved into the
    // value-owned Processor. Its pointer never escapes, and is never shared.
    Processor() : tracker_(std::make_unique<vox::AdaptiveVoiceTracker>()) {
        NearestScope nearest; mpc::ScopedDenormalsOff sdkDenormals;
        if (!nearest.valid) throw std::runtime_error("RNE unavailable");
        tracker_->prepare(settings());
    }
    Processor(Processor&&) noexcept = default;
    Processor& operator=(Processor&&) noexcept = default;
    Processor(const Processor&) = delete;
    bool operator()(const Request& request, Response& response) noexcept {
        if (request.sourceBegin > std::numeric_limits<std::uint64_t>::max() - block) return false;
        const auto started = Clock::now();
        const int callerRound = std::fegetround();
        const auto callerControl = fpControl();
        const auto oldNews = allocation_probe::news, oldDeletes = allocation_probe::deletes;
        const bool oldObserve = allocation_probe::observe;
        allocation_probe::observe = true;
        response = {};
        {
            NearestScope nearest;
            mpc::ScopedDenormalsOff sdkDenormals; // Required in WORKER JOB, not caller setup.
            if (!nearest.valid) { allocation_probe::observe = oldObserve; return false; }
            response.nearestInsideJob = std::fegetround() == FE_TONEAREST;
            std::uint32_t reason = 0;
            if (!initialized_) reason |= initial;
            else {
                if (request.epoch != epoch_) reason |= epochChange;
                if (request.sourceBegin != expectedBegin_) reason |= sourceGap;
            }
            if (reason) {
                tracker_->reset(); origin_ = request.sourceBegin; ++serial_;
            }
            for (std::size_t i = 0; i < block; ++i) {
                const auto before = tracker_->result().samplesSeen;
                const auto& result = tracker_->tick(request.filteredMono[i]);
                if (before == std::numeric_limits<std::uint64_t>::max() || result.samplesSeen != before + 1) {
                    // Invalid sample is discarded by actual tracker reset.
                    // Local sample zero now maps to the NEXT source sample.
                    origin_ = request.sourceBegin + i + 1;
                    reason |= internalReset; ++serial_;
                }
            }
            epoch_ = request.epoch; expectedBegin_ = request.sourceBegin + block; initialized_ = true;
            response.analysis = tracker_->result();
            response.sourceEnd = expectedBegin_; response.origin = origin_; response.epoch = epoch_;
            response.discontinuity = reason; response.discontinuitySerial = serial_;
        }
        response.callerFpRestored = callerRound == std::fegetround() && callerControl == fpControl();
        response.jobNews = allocation_probe::news - oldNews;
        response.jobDeletes = allocation_probe::deletes - oldDeletes;
        allocation_probe::observe = oldObserve;
        response.jobWallNs = std::chrono::duration<double, std::nano>(Clock::now() - started).count();
        cumulativeWall_ += response.jobWallNs; maximumWall_ = std::max(maximumWall_, response.jobWallNs);
        response.cumulativeJobWallNs = cumulativeWall_; response.maximumJobWallNs = maximumWall_;
        response.cumulativeJobs = ++jobs_;
        return true;
    }
private:
    std::unique_ptr<vox::AdaptiveVoiceTracker> tracker_;
    bool initialized_ = false;
    std::uint64_t origin_ = 0, epoch_ = 0, expectedBegin_ = 0, serial_ = 0, jobs_ = 0;
    double cumulativeWall_ = 0., maximumWall_ = 0.;
};
using Worker = dsp_lab::rt::BoundedWorker<Request, Response, Processor, inputCapacity, outputCapacity>;

struct View {
    vox::AdaptiveVoiceResult analysis{}; // Detached, callback-aged view of immutable snapshot.
    bool packetAvailable = false, progressExpired = false, confirmedExpired = false, crossingExpired = false;
    std::uint64_t sourceNow = 0, sourceEnd = 0, origin = 0, progressLag = 0;
};
struct ConsumerCounters {
    std::uint64_t accepted = 0, wrongEpoch = 0, future = 0, outOfOrder = 0;
    std::uint64_t malformed = 0, stalePacket = 0, progressExpiredCallbacks = 0;
    std::uint64_t confirmedExpiredCallbacks = 0, crossingExpiredCallbacks = 0, discontinuities = 0;
};
class Consumer {
public:
    // Every logical reset/restart requires a strictly increasing epoch.
    // Reusing source positions cannot erase ordering for the same incarnation.
    bool reset(std::uint64_t epoch) noexcept {
        if (epochInitialized_ && epoch <= epoch_) return false;
        epoch_ = epoch; have_ = false; previousAvailable_ = false;
        previousSource_ = vox::VoicePitchSource::none; previousEvidence_ = previousOrigin_ = 0;
        epochInitialized_ = true; return true;
    }
    bool accept(const Response& r, std::uint64_t now) noexcept {
        if (!epochInitialized_ || r.epoch != epoch_) { ++counts.wrongEpoch; return false; }
        if (r.sourceEnd > now) { ++counts.future; return false; }
        if (have_ && r.sourceEnd <= held_.sourceEnd) { ++counts.outOfOrder; return false; }
        const auto& a = r.analysis;
        if ((have_ && (r.origin < held_.origin || r.discontinuitySerial < held_.discontinuitySerial ||
                      (r.origin != held_.origin && r.discontinuitySerial == held_.discontinuitySerial))) ||
            r.origin > r.sourceEnd || r.sourceEnd < block ||
            a.samplesSeen != r.sourceEnd - r.origin ||
            a.crossings.samplesSeen != a.samplesSeen || a.fullRange.samplesSeen != a.samplesSeen ||
            a.fullRangeSelection.samplesSeen != a.samplesSeen ||
            a.crossings.crossingEndingSample > a.samplesSeen ||
            a.fullRange.estimateSample > a.samplesSeen || a.fullRangeSelection.estimateSample > a.samplesSeen ||
            !validEvidence(a.provisional, a.samplesSeen) || !validEvidence(a.confirmed, a.samplesSeen) ||
            !validEvidence(a.selected, a.samplesSeen)) { ++counts.malformed; return false; }
        if (now - r.sourceEnd > maxProgressLag) { ++counts.stalePacket; return false; }
        if (!have_ || r.origin != held_.origin || r.discontinuitySerial != held_.discontinuitySerial)
            ++counts.discontinuities;
        held_ = r; have_ = true; ++counts.accepted; return true;
    }
    View view(std::uint64_t now) noexcept {
        View v; v.sourceNow = now;
        if (have_ && held_.sourceEnd <= now) {
            v.sourceEnd = held_.sourceEnd; v.origin = held_.origin; v.progressLag = now - held_.sourceEnd;
            if (v.progressLag <= maxProgressLag) {
                v.packetAvailable = true; v.analysis = held_.analysis;
                const auto localNow = now - held_.origin;
                age(v.analysis.provisional, localNow);
                age(v.analysis.confirmed, localNow);
                v.confirmedExpired = v.analysis.confirmed.available &&
                    v.analysis.confirmed.evidenceAgeSamples > maxConfirmedAge;
                v.crossingExpired = v.analysis.provisional.available &&
                    double(v.analysis.provisional.evidenceAgeSamples) > v.analysis.provisional.periodSamples;
                if (v.confirmedExpired) { v.analysis.confirmed = {}; ++counts.confirmedExpiredCallbacks; }
                if (v.crossingExpired) { v.analysis.provisional = {}; ++counts.crossingExpiredCallbacks; }
                if (localNow - v.analysis.fullRange.estimateSample > maxConfirmedAge) v.analysis.fullRange.voiced = false;
                if (localNow - v.analysis.fullRangeSelection.estimateSample > maxConfirmedAge) v.analysis.fullRangeSelection.voiced = false;
                v.analysis.selected = v.analysis.confirmed.available ? v.analysis.confirmed : v.analysis.provisional;
            } else { v.progressExpired = true; ++counts.progressExpiredCallbacks; }
        }
        auto& a = v.analysis;
        a.updated = previousAvailable_ != a.selected.available || previousSource_ != a.selected.source ||
            previousEvidence_ != a.selected.evidenceSample || previousOrigin_ != v.origin;
        previousAvailable_ = a.selected.available; previousSource_ = a.selected.source;
        previousEvidence_ = a.selected.evidenceSample; previousOrigin_ = v.origin;
        return v;
    }
    ConsumerCounters counts{};
private:
    static bool validEvidence(const vox::AdaptivePitchEvidence& e, std::uint64_t seen) noexcept {
        return !e.available || (e.evidenceSample <= seen && std::isfinite(e.frequencyHz) &&
            std::isfinite(e.periodSamples) && e.frequencyHz > 0. && e.periodSamples > 0.);
    }
    static void age(vox::AdaptivePitchEvidence& e, std::uint64_t localNow) noexcept {
        if (!e.available) return;
        e.evidenceAgeSamples = localNow - e.evidenceSample;
        e.supportNewestAgeSamples = double(e.evidenceAgeSamples);
        e.supportOldestAgeSamples = double(e.totalRequiredHistorySamples ? e.totalRequiredHistorySamples - 1 : 0) + e.supportNewestAgeSamples;
    }
    Response held_{};
    bool have_ = false, previousAvailable_ = false, epochInitialized_ = false;
    std::uint64_t epoch_ = 0, previousEvidence_ = 0, previousOrigin_ = 0;
    vox::VoicePitchSource previousSource_ = vox::VoicePitchSource::none;
};

// Semantic hash covers every field, never struct padding. Used only by --check.
struct Hash {
    std::uint64_t value = 1469598103934665603ull;
    template<class T> void add(const T& x) {
        const auto* p = reinterpret_cast<const unsigned char*>(&x);
        for (std::size_t i = 0; i < sizeof(T); ++i) { value ^= p[i]; value *= 1099511628211ull; }
    }
};
#define H(field) h.add(a.field)
void hash(Hash& h, const vox::AdaptivePitchEvidence& a) {
    H(available);H(source);H(frequencyHz);H(periodSamples);H(yinConfidence);H(crossingConsistency);H(waveformAgreement);
    H(evidenceSample);H(evidenceAgeSamples);H(waveformRequiredHistorySamples);H(crossingHistorySamples);H(totalRequiredHistorySamples);
    H(crossingObservedSpanSamples);H(supportOldestAgeSamples);H(supportNewestAgeSamples);H(periodMultiple);H(supportingIntervals);
    H(agreeingCandidates);H(integerMultipleAmbiguity);H(lowerFundamentalUnexcluded);
}
void hash(Hash& h, const dsp_lab::runtime::RollingYinResult& a) {
    H(ready);H(voiced);H(updated);H(frequencyHz);H(periodSamples);H(confidence);H(rms);H(samplesSeen);H(estimateSample);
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
std::uint64_t semanticHash(const vox::AdaptiveVoiceResult& a) {
    Hash h; H(updated);H(samplesSeen); hash(h,a.provisional);hash(h,a.confirmed);hash(h,a.selected);
    hash(h,a.crossings);hash(h,a.fullRange);hash(h,a.fullRangeSelection);
    H(yinGlobalMinimum);H(yinSelectedLag);H(yinNearMinimumTroughs);H(fullRangeRequiredHistorySamples);
    H(fullRangeWindowSamples);H(stableYinEstimates);H(strongCrossingCandidates);H(crossingYinConflict);H(confirmedDespiteCrossingConflict);
    return h.value;
}
#undef H

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}
std::vector<Request> stream(std::size_t callbacks, std::uint64_t epoch = 1) {
    std::vector<Request> requests(callbacks);
    for (std::size_t b = 0; b < callbacks; ++b) {
        auto& r = requests[b]; r.sourceBegin = b * block; r.epoch = epoch;
        const double hz = b < callbacks / 3 ? 220. : 110.5;
        for (std::size_t i = 0; i < block; ++i)
            r.filteredMono[i] = b < 2 * callbacks / 3 ? .2 * std::sin(2. * pi * hz * double(r.sourceBegin + i) / rate) : 0.;
    }
    return requests;
}
// CONTROL-THREAD ONLY correctness rendezvous. Never called by benchmark callback.
Response controlExchange(Worker& worker, const Request& request) {
    require(worker.trySubmit(request) == Worker::SubmitResult::accepted, "control submit failed");
    Response r; const auto limit = Clock::now() + std::chrono::seconds(10);
    while (worker.tryReceive(r) == Worker::ReceiveResult::empty) {
        require(Clock::now() < limit, "control wait watchdog");
        std::this_thread::sleep_for(std::chrono::microseconds(100));
    }
    return r;
}

int check() {
    allocation_probe::observe = true;
    void* (*volatile allocate)(std::size_t) = &::operator new;
    auto* positive = allocate(32); ::operator delete(positive);
    allocation_probe::observe = false;
    require(allocation_probe::news == 1 && allocation_probe::deletes == 1, "allocation hook positive control");
    allocation_probe::news = allocation_probe::deletes = 0;
    Processor sync; Worker worker(Processor{}); Consumer consumer; consumer.reset(1);
    const auto requests = stream(360);
    const int originalRound = std::fegetround();
    require(std::fesetround(FE_DOWNWARD) == 0, "rounding positive control unavailable");
    require(worker.start(), "worker start");
    Response voiced{}, provisional{}, last{}; std::uint64_t exact = 0, voicedSnapshots = 0, provisionalSnapshots = 0;
    for (const auto& request : requests) {
        Response expected;
        require(sync(request, expected), "sync analysis failed");
        const auto actual = controlExchange(worker, request);
        require(actual.nearestInsideJob && actual.callerFpRestored, "worker FP scope/restore failed");
        require(actual.jobNews == 0 && actual.jobDeletes == 0 && expected.jobNews == 0 && expected.jobDeletes == 0,
            "actual tracker late C++ allocation/deallocation");
        require(expected.callerFpRestored && std::fegetround() == FE_DOWNWARD, "caller rounding not restored");
        require(semanticHash(expected.analysis) == semanticHash(actual.analysis), "actual worker differs from sync semantic snapshot");
        require(actual.sourceEnd == expected.sourceEnd && actual.origin == expected.origin && actual.epoch == expected.epoch,
            "worker source stamps differ");
        ++exact;
        allocation_probe::observe = true;
        const bool accepted = consumer.accept(actual, actual.sourceEnd);
        const auto view = consumer.view(actual.sourceEnd);
        allocation_probe::observe = false;
        require(accepted, "on-time actual snapshot rejected");
        require(semanticHash(view.analysis) != 0, "consume result");
        if (actual.analysis.confirmed.available) { voiced = actual; ++voicedSnapshots; }
        if (actual.analysis.provisional.available) { provisional = actual; ++provisionalSnapshots; }
        last = actual;
    }
    require(voicedSnapshots != 0, "actual tracker voiced positive control missing");
    Consumer age; age.reset(voiced.epoch); require(age.accept(voiced, voiced.sourceEnd), "age positive setup");
    const auto immediate = age.view(voiced.sourceEnd);
    require(immediate.analysis.confirmed.available, "actual confirmed evidence positive control");
    const auto advanced = age.view(voiced.sourceEnd + 128);
    if (advanced.analysis.confirmed.available)
        require(advanced.analysis.confirmed.evidenceAgeSamples == immediate.analysis.confirmed.evidenceAgeSamples + 128, "age not rebased");
    require(!age.view(voiced.sourceEnd + 256).analysis.selected.available, "starvation retained voiced evidence");
    Consumer stale; stale.reset(voiced.epoch);
    require(!stale.accept(voiced, voiced.sourceEnd + 256) && stale.counts.stalePacket == 1, "stale packet accepted");
    Consumer reject; reject.reset(voiced.epoch);
    auto bad = voiced; ++bad.epoch; require(!reject.accept(bad, bad.sourceEnd), "wrong epoch accepted");
    require(!reject.accept(voiced, voiced.sourceEnd - 1), "future source accepted");
    bad = voiced; ++bad.origin; require(!reject.accept(bad, bad.sourceEnd), "malformed origin accepted");
    require(reject.accept(voiced, voiced.sourceEnd), "valid packet positive control");
    require(!reject.accept(voiced, voiced.sourceEnd), "duplicate/out-of-order accepted");
    reject.reset(voiced.epoch + 1);
    auto newTimeline = voiced; ++newTimeline.epoch;
    require(reject.accept(newTimeline, newTimeline.sourceEnd), "new epoch positive control");
    // Same numerical evidenceSample on both timelines: epoch must reject before
    // it can replace evidence, even if an old response arrives after reset.
    const auto newView = reject.view(newTimeline.sourceEnd);
    require(!reject.accept(voiced, voiced.sourceEnd), "epoch reset retained old packet");
    const auto afterOld = reject.view(newTimeline.sourceEnd);
    require(afterOld.analysis.selected.evidenceSample == newView.analysis.selected.evidenceSample &&
        afterOld.analysis.selected.frequencyHz == newView.analysis.selected.frequencyHz && reject.counts.wrongEpoch == 2,
        "old epoch mutated same-index new evidence");
    require(!reject.reset(newTimeline.epoch) && !reject.reset(voiced.epoch), "reused/older epoch reset accepted");
    require(!reject.accept(newTimeline, newTimeline.sourceEnd), "same-epoch reset erased packet ordering");
    // Positive expiry tests reuse real tracker-produced evidence, but manipulate
    // publication progress only to isolate evidence expiry from packet-lag expiry.
    auto oldYin = voiced;
    const auto oldEvidence = oldYin.analysis.confirmed.evidenceSample;
    const auto delta = maxConfirmedAge + 1;
    oldYin.sourceEnd += delta; oldYin.analysis.samplesSeen += delta;
    oldYin.analysis.crossings.samplesSeen += delta; oldYin.analysis.fullRange.samplesSeen += delta;
    oldYin.analysis.fullRangeSelection.samplesSeen += delta;
    Consumer expiry; expiry.reset(oldYin.epoch); require(expiry.accept(oldYin, oldYin.sourceEnd), "expiry fixture rejected");
    const auto expired = expiry.view(oldYin.sourceEnd);
    require(oldEvidence != 0 && expired.confirmedExpired && !expired.analysis.confirmed.available, "confirmed YIN expiry failed");
    if (provisionalSnapshots) {
        auto cross = provisional;
        const auto advance = std::uint64_t(std::ceil(cross.analysis.provisional.periodSamples)) + 1;
        cross.sourceEnd += advance; cross.analysis.samplesSeen += advance; cross.analysis.crossings.samplesSeen += advance;
        cross.analysis.fullRange.samplesSeen += advance; cross.analysis.fullRangeSelection.samplesSeen += advance;
        Consumer c; c.reset(cross.epoch); require(c.accept(cross, cross.sourceEnd), "cross fixture rejected");
        require(c.view(cross.sourceEnd).crossingExpired, "crossing period expiry failed");
    } else throw std::runtime_error("actual provisional expiry positive control missing");
    Request gap = requests.back(); gap.sourceBegin += 3 * block;
    const auto g = controlExchange(worker, gap);
    Response resetExpected; require(sync(gap, resetExpected) && semanticHash(g.analysis) == semanticHash(resetExpected.analysis), "gap sync equality");
    require((g.discontinuity & sourceGap) && g.origin == gap.sourceBegin && g.analysis.samplesSeen == block, "source-gap tracker reset missing");
    Request epoch = gap; epoch.sourceBegin += block; ++epoch.epoch;
    const auto e = controlExchange(worker, epoch);
    require(sync(epoch, resetExpected) && semanticHash(e.analysis) == semanticHash(resetExpected.analysis), "epoch sync equality");
    require((e.discontinuity & epochChange) && e.origin == epoch.sourceBegin && e.analysis.samplesSeen == block, "epoch tracker reset missing");
    Request invalid = epoch; invalid.sourceBegin += block; invalid.filteredMono[37] = std::numeric_limits<double>::quiet_NaN();
    const auto n = controlExchange(worker, invalid);
    require(sync(invalid, resetExpected) && semanticHash(n.analysis) == semanticHash(resetExpected.analysis), "internal reset sync equality");
    require((n.discontinuity & internalReset) && n.origin == invalid.sourceBegin + 38 && n.analysis.samplesSeen == 90,
        "internal tracker reset not mapped to source origin");
    // Deterministic restart with an OLD response intentionally still queued.
    Request pending = invalid; pending.sourceBegin += block; pending.filteredMono[37] = 0.;
    require(worker.trySubmit(pending) == Worker::SubmitResult::accepted, "pending restart submit");
    const auto pendingLimit = Clock::now() + std::chrono::seconds(10);
    while (worker.statistics().processed != worker.statistics().submitted) {
        require(Clock::now() < pendingLimit, "pending restart control watchdog");
        std::this_thread::sleep_for(std::chrono::microseconds(100));
    }
    worker.stop();
    Consumer restarted; require(restarted.reset(pending.epoch + 1), "restart new incarnation");
    require(worker.start(), "suspended worker restart");
    Response oldQueued;
    require(worker.tryReceive(oldQueued) == Worker::ReceiveResult::received, "old queued response fixture missing");
    require(!restarted.accept(oldQueued, oldQueued.sourceEnd) && restarted.counts.wrongEpoch == 1,
        "old response after real worker restart accepted");
    Request newStart = requests.front(); newStart.epoch = pending.epoch + 1;
    const auto fresh = controlExchange(worker, newStart);
    require((fresh.discontinuity & epochChange) && fresh.origin == 0 && restarted.accept(fresh, block),
        "fresh restarted timeline not accepted");
    worker.stop(); require(worker.discardPending(), "suspended discard");
    require(std::fesetround(originalRound) == 0, "restore test caller rounding");
    // Callback allocation negative control includes accepted submit/receive and
    // drain/view paths, on this thread only; worker allocations are not hidden.
    Worker allocationWorker(Processor{}); require(allocationWorker.start(), "allocation worker start");
    Consumer ac; ac.reset(1); const auto ar = controlExchange(allocationWorker, requests.front());
    allocation_probe::observe = true;
    (void)ac.accept(ar, ar.sourceEnd); (void)ac.view(ar.sourceEnd);
    (void)allocationWorker.trySubmit(requests[1]);
    Response empty; (void)allocationWorker.tryReceive(empty);
    allocation_probe::observe = false;
    allocationWorker.stop();
    require(allocation_probe::news == 0 && allocation_probe::deletes == 0, "callback allocation/deallocation observed");
    std::cout << "{\"schema\":\"voxshift-worker36-check-v1\",\"pass\":true,\"exact_actual_worker_snapshots\":" << exact
        << ",\"voiced_positive_snapshots\":" << voicedSnapshots
        << ",\"gap_epoch_internal_reset\":true,\"epoch_future_order_malformed_stale_starvation\":true"
        << ",\"confirmed_yin_and_crossing_expiry\":true,\"worker_rne_and_fp_restore\":true"
        << ",\"restart_retained_old_response_rejected\":true,\"reused_epoch_reset_rejected\":true"
        << ",\"callback_new\":" << allocation_probe::news << ",\"callback_delete\":" << allocation_probe::deletes
        << ",\"scope\":\"correctness only; control waits are not callback operations; no audio/deadline claim\"}\n";
    return 0;
}

struct Row {
    double wallNs = 0., processCpuNs = 0., releaseLateNs = 0., completionLateNs = 0.;
    double jobNs = 0., cumulativeJobNs = 0.;
    std::uint64_t index = 0, sourceEnd = 0, packetSourceEnd = 0, progressLag = 0, evidenceAge = 0, cumulativeJobs = 0;
    std::uint64_t newCount = 0, deleteCount = 0;
    std::uint64_t receivedJobNews = 0, receivedJobDeletes = 0;
    bool receivedJobNearest = false, receivedJobFpRestored = false;
    bool packet = false, selected = false, confirmed = false, provisional = false, progressExpired = false;
    int submit = 0;
    std::size_t received = 0;
};

int bench(bool asynchronous, double seconds) {
    require(std::isfinite(seconds) && seconds > 0. && seconds <= 600., "seconds must be in (0,600]");
    const auto callbacks = std::size_t(std::ceil(seconds * rate / double(block)));
    const auto requests = stream(callbacks);
    std::vector<Row> rows(callbacks); // All storage/input preparation precedes cadence.
    Processor sync; Worker worker(Processor{}); Consumer consumer; consumer.reset(1);
    using Cadence = dsp_lab::benchmark::CallbackCadence;
    const auto period = std::chrono::nanoseconds(static_cast<long long>(std::ceil(1.e9 * double(block) / rate)));
    const auto processBegin = dsp_lab::benchmark::process_cpu_seconds();
    if (asynchronous) require(worker.start(), "worker start failed");
    Cadence cadence(period, Clock::now()); // No warmup/discarded startup callbacks.
    Response latest{}; std::uint64_t callbacksVoiced = 0, callbacksConfirmed = 0, callbacksWithPacket = 0;
    std::uint64_t callbackNews = 0, callbackDeletes = 0, observedJobNews = 0, observedJobDeletes = 0, observedFpFailures = 0;
    double latestCumulativeNs = 0., maxJobNs = 0.; std::uint64_t latestJobs = 0;
    for (std::size_t i = 0; i < callbacks; ++i) {
        const auto release = cadence.wait(); // CONTROL scheduler, outside measured callback.
        auto& row = rows[i]; const auto& request = requests[i];
        row.index = i; row.sourceEnd = request.sourceBegin + block;
        row.releaseLateNs = std::chrono::duration<double, std::nano>(release.lateness).count();
        View view;
        const auto oldNews = allocation_probe::news, oldDeletes = allocation_probe::deletes;
        const auto timing = dsp_lab::benchmark::measure_batch([&] {
            allocation_probe::observe = true;
            if (asynchronous) {
                Response r;
                // Exactly outputCapacity attempts at most; no unbounded drain.
                for (std::size_t k = 0; k < outputCapacity; ++k) {
                    if (worker.tryReceive(r) == Worker::ReceiveResult::empty) break;
                    ++row.received; latest = r;
                    (void)consumer.accept(r, row.sourceEnd);
                }
                const auto submitted = worker.trySubmit(request);
                row.submit = submitted == Worker::SubmitResult::accepted ? 0 :
                    (submitted == Worker::SubmitResult::inputFull ? 1 : 2);
            } else {
                const bool good = sync(request, latest);
                row.submit = good ? 0 : 3;
                if (good) { row.received = 1; (void)consumer.accept(latest, row.sourceEnd); }
            }
            view = consumer.view(row.sourceEnd);
            allocation_probe::observe = false;
        }, 0, 1);
        row.wallNs = timing.wallSeconds * 1.e9;
        row.processCpuNs = timing.cpuSeconds * 1.e9; // WHOLE PROCESS, can include worker.
        row.completionLateNs = std::chrono::duration<double, std::nano>(Clock::now() - release.deadline).count();
        row.packet = view.packetAvailable; row.selected = view.analysis.selected.available;
        row.confirmed = view.analysis.confirmed.available; row.provisional = view.analysis.provisional.available;
        row.packetSourceEnd = view.sourceEnd; row.progressLag = view.progressLag;
        row.evidenceAge = view.analysis.selected.evidenceAgeSamples; row.progressExpired = view.progressExpired;
        row.newCount = allocation_probe::news - oldNews; row.deleteCount = allocation_probe::deletes - oldDeletes;
        callbackNews += row.newCount; callbackDeletes += row.deleteCount;
        if (row.received) {
            row.jobNs = latest.jobWallNs; row.cumulativeJobNs = latest.cumulativeJobWallNs; row.cumulativeJobs = latest.cumulativeJobs;
            row.receivedJobNews = latest.jobNews; row.receivedJobDeletes = latest.jobDeletes;
            row.receivedJobNearest = latest.nearestInsideJob; row.receivedJobFpRestored = latest.callerFpRestored;
            observedJobNews += latest.jobNews; observedJobDeletes += latest.jobDeletes;
            observedFpFailures += !latest.nearestInsideJob || !latest.callerFpRestored;
            latestCumulativeNs = latest.cumulativeJobWallNs; latestJobs = latest.cumulativeJobs;
            maxJobNs = latest.maximumJobWallNs;
        }
        callbacksVoiced += row.selected; callbacksConfirmed += row.confirmed; callbacksWithPacket += row.packet;
    }
    // Suspended final drain: not callback work or additional source data. It
    // retains final worker cost/statistics; all waiting is explicitly outside
    // callback rows. Watchdog does not establish real-time completion.
    std::uint64_t controlDrainResponses = 0;
    bool controlDrainCompleted = true;
    if (asynchronous) {
        const auto limit = Clock::now() + std::chrono::seconds(10);
        while (worker.statistics().processed < worker.statistics().submitted) {
            Response r;
            while (worker.tryReceive(r) == Worker::ReceiveResult::received) {
                ++controlDrainResponses; latest = r;
                latestCumulativeNs = r.cumulativeJobWallNs; latestJobs = r.cumulativeJobs; maxJobNs = r.maximumJobWallNs;
            }
            if (Clock::now() >= limit) { controlDrainCompleted = false; break; }
            std::this_thread::sleep_for(std::chrono::microseconds(100));
        }
        worker.stop();
        Response r;
        while (worker.tryReceive(r) == Worker::ReceiveResult::received) {
            ++controlDrainResponses; latest = r;
            latestCumulativeNs = r.cumulativeJobWallNs; latestJobs = r.cumulativeJobs; maxJobNs = r.maximumJobWallNs;
        }
    }
    const auto totalProcessCpu = dsp_lab::benchmark::process_cpu_seconds() - processBegin;
    const auto stats = worker.statistics(); const auto c = consumer.counts;
    std::cout << std::setprecision(17);
    std::cout << "{\"type\":\"metadata\",\"schema\":\"voxshift-worker36-analysis-component-v1\",\"mode\":\""
        << (asynchronous ? "async" : "sync") << "\",\"rate\":44100,\"frames\":128,\"period_ns\":" << period.count()
        << ",\"exact_cost_budget_ns\":" << 1.e9 * block / rate
        << ",\"max_source_progress_lag\":128,\"max_confirmed_evidence_age\":157,\"crossing_expiry\":\"one candidate period from evidence\""
        << ",\"input_capacity\":2,\"output_capacity\":4,\"worker_idle_poll_us\":100,\"cpu_clock\":\""
        << dsp_lab::benchmark::process_cpu_clock_name() << "\",\"cpu_scope\":\"whole process, not callback thread or worker thread; row intervals can include worker overlap\""
        << ",\"input\":\"precomputed already-filtered-domain mono 0.2 sine220Hz, sine110.5Hz, exact zero in thirds; no private audio\""
        << ",\"scope\":\"analysis component only; no synthesis, complete-plugin callback, audio latency or deadline acceptance claim; all startup callbacks retained\"}\n";
    for (const auto& r : rows) {
        std::cout << "{\"type\":\"callback\",\"index\":" << r.index << ",\"source_end\":" << r.sourceEnd
            << ",\"wall_ns\":" << r.wallNs << ",\"process_cpu_interval_ns\":" << r.processCpuNs
            << ",\"release_late_ns\":" << r.releaseLateNs << ",\"completion_minus_deadline_ns\":" << r.completionLateNs
            << ",\"submit_status\":" << r.submit << ",\"received\":" << r.received << ",\"packet_available\":" << r.packet
            << ",\"packet_source_end\":" << r.packetSourceEnd << ",\"source_progress_lag\":" << r.progressLag
            << ",\"selected\":" << r.selected << ",\"confirmed\":" << r.confirmed << ",\"provisional\":" << r.provisional
            << ",\"selected_evidence_age\":" << r.evidenceAge << ",\"progress_expired\":" << r.progressExpired
            << ",\"received_job_wall_ns\":" << r.jobNs << ",\"received_cumulative_job_wall_ns\":" << r.cumulativeJobNs
            << ",\"received_cumulative_jobs\":" << r.cumulativeJobs << ",\"callback_new\":" << r.newCount
            << ",\"received_job_new\":" << r.receivedJobNews << ",\"received_job_delete\":" << r.receivedJobDeletes
            << ",\"received_job_rne\":" << r.receivedJobNearest << ",\"received_job_fp_restored\":" << r.receivedJobFpRestored
            << ",\"callback_delete\":" << r.deleteCount << "}\n";
    }
    std::cout << "{\"type\":\"summary\",\"callbacks\":" << callbacks << ",\"packet_coverage_callbacks\":" << callbacksWithPacket
        << ",\"selected_coverage_callbacks\":" << callbacksVoiced << ",\"confirmed_coverage_callbacks\":" << callbacksConfirmed
        << ",\"process_cpu_seconds_including_worker_start_stop_and_control_drain\":" << totalProcessCpu
        << ",\"worker_processed\":" << stats.processed << ",\"worker_submitted\":" << stats.submitted
        << ",\"input_full_drops\":" << stats.inputFull << ",\"stopped_submissions\":" << stats.stoppedSubmissions
        << ",\"output_full_drops\":" << stats.outputFullDrops << ",\"processor_errors\":" << stats.processorErrors
        << ",\"accepted_packets\":" << c.accepted << ",\"rejected_wrong_epoch\":" << c.wrongEpoch
        << ",\"rejected_future\":" << c.future << ",\"rejected_order\":" << c.outOfOrder
        << ",\"rejected_malformed\":" << c.malformed << ",\"rejected_stale\":" << c.stalePacket
        << ",\"progress_expired_callbacks\":" << c.progressExpiredCallbacks
        << ",\"confirmed_expired_callbacks\":" << c.confirmedExpiredCallbacks << ",\"crossing_expired_callbacks\":" << c.crossingExpiredCallbacks
        << ",\"discontinuities_seen\":" << c.discontinuities << ",\"observed_cumulative_worker_jobs\":" << latestJobs
        << ",\"observed_cumulative_worker_wall_ns\":" << latestCumulativeNs << ",\"observed_maximum_worker_job_wall_ns\":" << maxJobNs
        << ",\"worker_job_cost_complete\":" << (!asynchronous || latestJobs == stats.processed)
        << ",\"control_drain_completed\":" << controlDrainCompleted << ",\"control_drain_responses\":" << controlDrainResponses
        << ",\"observed_received_job_new\":" << observedJobNews << ",\"observed_received_job_delete\":" << observedJobDeletes
        << ",\"observed_received_job_fp_failures\":" << observedFpFailures
        << ",\"callback_new\":" << callbackNews << ",\"callback_delete\":" << callbackDeletes << "}\n";
    return callbackNews || callbackDeletes || observedJobNews || observedJobDeletes || observedFpFailures ||
        !controlDrainCompleted || stats.processorErrors ? 2 : 0;
}
} // namespace w36
int main(int argc, char** argv) {
    try {
        if (argc == 2 && std::strcmp(argv[1], "--check") == 0) return w36::check();
        if (argc == 3 && (std::strcmp(argv[1], "--sync") == 0 || std::strcmp(argv[1], "--async") == 0)) {
            char* end = nullptr; const double seconds = std::strtod(argv[2], &end);
            if (!end || *end) throw std::runtime_error("invalid seconds");
            return w36::bench(std::strcmp(argv[1], "--async") == 0, seconds);
        }
        std::cerr << "usage: worker36 --check | --sync SECONDS | --async SECONDS\n"; return 2;
    } catch (const std::exception& e) { std::cerr << "worker36: " << e.what() << '\n'; return 1; }
}
