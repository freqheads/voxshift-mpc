// Optional VoxShift analysis-worker composition. SPDX-License-Identifier: MIT
#pragma once
#include "AdaptiveVoiceTracker.h"
#include "mpc_plugin.h"
#include <dsp_lab/runtime_blocked_yin.hpp>
#include <dsp_lab/rt_bounded_worker.hpp>
#include <array>
#include <cfenv>
#include <chrono>
#include <memory>
#include <utility>

namespace vox {

// Source positions are zero-based begins/exclusive ends. Backend clocks and
// evidenceSample are one-based counts since their explicitly recorded origin.
// This is detector evidence only: no audible samples or carrier phases return.
struct HybridVoiceYinEvent {
    dsp_lab::runtime::RollingYinResult raw{}, selected{};
    double globalMinimum = std::numeric_limits<double>::quiet_NaN();
    std::size_t selectedLag = 0, nearMinimumTroughs = 0;
    std::uint64_t serial = 0;
};
struct HybridVoiceYinRequest {
    static constexpr std::size_t capacity = 128;
    std::array<double, capacity> samples{};
    std::uint64_t sourceBegin = 0, epoch = 0, configIdentity = 0;
    std::size_t count = 0;
};
struct HybridVoiceYinResponse {
    // ceil(128/5)+1: the minimum supported rate is8kHz, cadence round(rate/1500)
    // is at least5. At44.1kHz cadence29 gives at most5 estimates per request.
    static constexpr std::size_t eventCapacity = 27;
    std::array<HybridVoiceYinEvent, eventCapacity> events{};
    dsp_lab::runtime::RollingYinResult terminalRaw{};
    std::uint64_t sourceBegin = 0, sourceEnd = 0, origin = 0;
    std::uint64_t epoch = 0, configIdentity = 0, discontinuitySerial = 0;
    std::uint64_t lastEstimateSerial = 0;
    std::size_t eventCount = 0, requiredHistorySamples = 0, windowSamples = 0;
    std::size_t minimumLag = 0, maximumLag = 0;
    std::uint64_t cumulativeJobs = 0, cumulativeFpFailures = 0;
};

namespace hybrid_voice_detail {
inline dsp_lab::runtime::RollingYinConfig configuration(const AdaptiveVoiceSettings& s) {
    if (!std::isfinite(s.sampleRate) || s.sampleRate < 8000. || s.sampleRate > 192000. ||
        !std::isfinite(s.crossingHysteresis) || s.crossingHysteresis <= 0. ||
        !std::isfinite(s.maximumWaveformDifference) || s.maximumWaveformDifference <= 0. || s.maximumWaveformDifference >= 1. ||
        !std::isfinite(s.minimumCrossingConsistency) || s.minimumCrossingConsistency < 0. || s.minimumCrossingConsistency > 1. ||
        !std::isfinite(s.minimumYinConfidence) || s.minimumYinConfidence <= 0. || s.minimumYinConfidence > 1. ||
        !std::isfinite(s.stableCents) || s.stableCents <= 0. || s.stableYinEstimates < 2 ||
        !std::isfinite(s.yinGlobalMinimumAbsoluteGap) || s.yinGlobalMinimumAbsoluteGap < 0. || s.yinGlobalMinimumAbsoluteGap > .15 ||
        !std::isfinite(s.yinWindowSeconds) || s.yinWindowSeconds <= 0. || s.yinWindowSeconds > .1 ||
        !std::isfinite(s.minimumLowNoteWindowPeriods) || s.minimumLowNoteWindowPeriods < 0. || s.minimumLowNoteWindowPeriods > 4. ||
        s.lowNoteWindowQuantumSamples < 1 || s.lowNoteWindowQuantumSamples > 1024 ||
        (s.yinSelection != VoiceYinSelection::firstThreshold && s.yinSelection != VoiceYinSelection::earliestNearGlobalMinimum))
        throw std::invalid_argument("Invalid hybrid voice settings");
    dsp_lab::runtime::RollingYinConfig c;
    c.sampleRate = s.sampleRate; c.minHz = 65.; c.maxHz = 1000.;
    const double floor = std::ceil(s.sampleRate / 65. * s.minimumLowNoteWindowPeriods /
        double(s.lowNoteWindowQuantumSamples)) * double(s.lowNoteWindowQuantumSamples);
    c.windowSamples = std::size_t(std::max({2., std::round(s.sampleRate * s.yinWindowSeconds), floor}));
    c.estimateCadence = std::size_t(std::max(1., std::round(s.sampleRate / 1500.)));
    c.threshold = .15; c.silenceRms = 1.e-5;
    if (c.windowSamples < 8 || c.windowSamples % 8 ||
        1 + HybridVoiceYinRequest::capacity / c.estimateCadence > HybridVoiceYinResponse::eventCapacity)
        throw std::invalid_argument("Hybrid voice configuration exceeds fixed blocked bounds");
    return c;
}
inline bool validSample(double x) noexcept { return std::isfinite(x) && std::fabs(x) <= 16.; }
inline std::uint64_t fpControl() noexcept {
#if defined(__aarch64__)
    std::uint64_t v; __asm__ __volatile__("mrs %0, fpcr" : "=r"(v)); return v;
#elif defined(__arm__)
    std::uint32_t v; __asm__ __volatile__("vmrs %0, fpscr" : "=r"(v)); return v;
#elif defined(__SSE__) || defined(__x86_64__)
    std::uint32_t v; __asm__ __volatile__("stmxcsr %0" : "=m"(v)); return v & ~std::uint32_t(0x3f);
#else
    return 0;
#endif
}
struct Nearest {
    int saved = std::fegetround();
    bool valid = saved != -1 && std::fesetround(FE_TONEAREST) == 0;
    ~Nearest() { if (saved != -1) (void)std::fesetround(saved); }
};
} // namespace hybrid_voice_detail

// Specific worker-owned YIN stage. Public for deterministic component/oracle
// checks. prepare allocates; process/reset do not allocate, wait or touch a
// callback-owned object. Caller owns its FP scope when using the stage directly.
class VoiceYinStage {
public:
    void prepare(const AdaptiveVoiceSettings& settings, std::uint64_t configIdentity = 1) {
        config_ = hybrid_voice_detail::configuration(settings); settings_ = settings;
        tracker_.prepare(config_); configIdentity_ = configIdentity;
        initialized_ = false; origin_ = epoch_ = expected_ = serial_ = eventSerial_ = 0;
    }
    bool process(const HybridVoiceYinRequest& in, HybridVoiceYinResponse& out) noexcept {
        if (!tracker_.prepared() || in.configIdentity != configIdentity_ || !in.count ||
            in.count > in.capacity || in.sourceBegin > std::numeric_limits<std::uint64_t>::max() - in.count) return false;
        out = {};
        if (!initialized_ || in.epoch != epoch_ || in.sourceBegin != expected_) {
            tracker_.reset(); origin_ = in.sourceBegin;
            if (serial_ == std::numeric_limits<std::uint64_t>::max()) return false;
            ++serial_;
            if (!initialized_ || in.epoch != epoch_) eventSerial_ = 0;
        }
        for (std::size_t i = 0; i < in.count; ++i) {
            const double sample = in.samples[i];
            if (!hybrid_voice_detail::validSample(sample)) {
                tracker_.reset(); origin_ = in.sourceBegin + i + 1; out.eventCount = 0;
                if (serial_ == std::numeric_limits<std::uint64_t>::max()) return false;
                ++serial_; continue;
            }
            const auto y = tracker_.push(sample);
            if (!y.updated) continue;
            if (out.eventCount == out.eventCapacity || eventSerial_ == std::numeric_limits<std::uint64_t>::max()) return false;
            auto& event = out.events[out.eventCount++]; event.raw = y; event.serial = ++eventSerial_;
            select(event);
        }
        initialized_ = true; epoch_ = in.epoch; expected_ = in.sourceBegin + in.count;
        out.sourceBegin = in.sourceBegin; out.sourceEnd = expected_; out.origin = origin_;
        out.epoch = epoch_; out.configIdentity = configIdentity_; out.discontinuitySerial = serial_;
        out.lastEstimateSerial = eventSerial_; out.terminalRaw = tracker_.result();
        out.requiredHistorySamples = tracker_.requiredHistorySamples(); out.windowSamples = config_.windowSamples;
        out.minimumLag = tracker_.minimumLag(); out.maximumLag = tracker_.maximumLag();
        return true;
    }
private:
    void select(HybridVoiceYinEvent& event) const noexcept {
        auto& y = event.selected; y = event.raw;
        if (settings_.yinSelection == VoiceYinSelection::firstThreshold) return;
        y.voiced = false; y.frequencyHz = y.periodSamples = y.confidence = 0.;
        if (!y.ready || y.rms <= 1.e-5) return;
        const auto first = tracker_.minimumLag(), last = tracker_.maximumLag();
        double minimum = std::numeric_limits<double>::infinity();
        for (std::size_t lag = first; lag <= last; ++lag) {
            const double value = tracker_.normalizedDifferenceAtLag(lag);
            if (!std::isfinite(value)) return;
            minimum = std::min(minimum, value);
        }
        event.globalMinimum = minimum;
        if (1. - minimum < settings_.minimumYinConfidence) return;
        double previous = tracker_.normalizedDifferenceAtLag(first - 1);
        double current = tracker_.normalizedDifferenceAtLag(first);
        for (std::size_t lag = first; lag <= last; ++lag) {
            const double a = previous, b = current, c = tracker_.normalizedDifferenceAtLag(lag + 1);
            previous = b; current = c;
            const bool trough = (lag == first || b <= a) && (lag == last || b < c);
            if (!trough || b > minimum + settings_.yinGlobalMinimumAbsoluteGap ||
                1. - b < settings_.minimumYinConfidence) continue;
            ++event.nearMinimumTroughs;
            if (y.voiced) continue;
            const double denominator = a - 2. * b + c;
            const double displacement = denominator > 0. ? std::clamp(.5 * (a - c) / denominator, -.5, .5) : 0.;
            y.periodSamples = std::clamp(double(lag) + displacement, settings_.sampleRate / 1000., settings_.sampleRate / 65.);
            y.frequencyHz = settings_.sampleRate / y.periodSamples;
            y.confidence = std::clamp(1. - b, 0., 1.); y.voiced = true; event.selectedLag = lag;
        }
    }
    AdaptiveVoiceSettings settings_{};
    dsp_lab::runtime::RollingYinConfig config_{};
    dsp_lab::runtime::experimental::BlockedRollingYin8 tracker_;
    std::uint64_t configIdentity_ = 0, origin_ = 0, epoch_ = 0, expected_ = 0, serial_ = 0, eventSerial_ = 0;
    bool initialized_ = false;
};

struct HybridVoiceTrackerObservation {
    std::uint64_t epoch = 0, configIdentity = 0, sourceSamples = 0, localOrigin = 0;
    std::uint64_t workerSourceEnd = 0, workerOrigin = 0, workerProgressAgeSamples = 0;
    std::uint64_t yinEvidenceAgeSamples = 0, maximumYinEvidenceAgeSamples = 0;
    std::uint64_t acceptedResponses = 0, acceptedEvents = 0, rejectedEpoch = 0;
    std::uint64_t rejectedFuture = 0, rejectedOrder = 0, rejectedMalformed = 0, rejectedStale = 0;
    std::uint64_t inputDrops = 0, stoppedSubmissions = 0, progressExpiries = 0, evidenceExpiries = 0;
    std::uint64_t eventGaps = 0, sourceGaps = 0, discontinuities = 0, invalidSamples = 0, replayErrors = 0;
    std::uint64_t observedWorkerJobs = 0, observedWorkerFpFailures = 0;
    std::size_t submitted = 0, processed = 0, published = 0, outputDrops = 0, processorErrors = 0;
    std::uint64_t maximumProgressLagSamples = 0, maximumConfirmedAgeSamples = 0;
    bool prepared = false, workerReady = false, exhausted = false, yinUsable = false;
};

class HybridVoiceTracker {
#if defined(VOXSHIFT_HYBRID_TEST_ACCESS) && VOXSHIFT_HYBRID_TEST_ACCESS
    friend struct HybridVoiceTrackerTestAccess;
#endif
    struct Processor {
        VoiceYinStage stage;
        std::uint64_t jobs = 0, fpFailures = 0;
        Processor(const AdaptiveVoiceSettings& settings, std::uint64_t config) {
            hybrid_voice_detail::Nearest nearest; mpc::ScopedDenormalsOff denormals;
            if (!nearest.valid) throw std::runtime_error("Cannot establish hybrid worker RNE");
            stage.prepare(settings, config);
        }
        bool operator()(const HybridVoiceYinRequest& in, HybridVoiceYinResponse& out) noexcept {
            const int oldRound = std::fegetround(); const auto oldControl = hybrid_voice_detail::fpControl();
            bool good = false, nearestInside = false;
            {
                hybrid_voice_detail::Nearest nearest; mpc::ScopedDenormalsOff denormals;
                nearestInside = nearest.valid && std::fegetround() == FE_TONEAREST;
                if (nearestInside) good = stage.process(in, out);
            }
            ++jobs;
            if (!nearestInside || oldRound != std::fegetround() || oldControl != hybrid_voice_detail::fpControl()) ++fpFailures;
            if (good) { out.cumulativeJobs = jobs; out.cumulativeFpFailures = fpFailures; }
            return good;
        }
    };
    using Worker = dsp_lab::rt::BoundedWorker<HybridVoiceYinRequest, HybridVoiceYinResponse, Processor, 2, 4>;
public:
    static constexpr std::size_t maximumDeliveriesPerSample = 4;
    // No thread lifecycle here. If called with a live old worker, its immutable
    // old configuration remains owned until suspended start/stop; ready is false.
    void prepare(const AdaptiveVoiceSettings& settings = {}) {
        const auto config = hybrid_voice_detail::configuration(settings);
        if (configIdentity_ == std::numeric_limits<std::uint64_t>::max()) throw std::overflow_error("Hybrid configuration identity exhausted");
        dsp_lab::runtime::CrossingPeriodConfig c;
        c.sampleRate = settings.sampleRate; c.minHz = 65.; c.maxHz = 1000.;
        c.maxCrossingHz = std::min(4000., settings.sampleRate * .5); c.hysteresis = settings.crossingHysteresis;
        c.intervalHistory = 3; c.requiredIntervals = 2; c.relativeIntervalTolerance = .10;
        c.periodBoundToleranceSamples = .15; c.maxPeriodMultiple = 8; c.comparisonPeriods = 1.;
        c.minComparisonPairs = std::size_t(std::max(2., std::round(settings.sampleRate * 16. / 48000.)));
        c.maxComparisonPairs = std::size_t(std::ceil(settings.sampleRate / 65.));
        crossings_.prepare(c); settings_ = settings; config_ = config; ++configIdentity_;
        // Fixed128 host frames. Preserve the157-sample44.1kHz policy by adding
        // the actual sample-rate-derived estimate cadence to that progress cap.
        maxProgressLag_ = 128; maxConfirmedAge_ = 128 + config_.estimateCadence;
#if defined(VOXSHIFT_HYBRID_TEST_ACCESS) && VOXSHIFT_HYBRID_TEST_ACCESS
        // A test oracle belongs to its prepared immutable configuration. A
        // later prepare requires explicit suspended oracle setup again.
        synchronousOracle_ = false;
#endif
        prepared_ = true; reset();
    }
    // Callback-safe logical reset: fixed storage/local state and a new epoch;
    // never touches worker history, lifecycle, transport cursors or ownership.
    void reset() noexcept {
        if (epoch_ == std::numeric_limits<std::uint64_t>::max()) exhausted_ = true;
        else ++epoch_;
        sourceNow_ = localOrigin_ = 0; request_ = {}; observation_ = {};
        clearLocal();
#if defined(VOXSHIFT_HYBRID_TEST_ACCESS) && VOXSHIFT_HYBRID_TEST_ACCESS
        replayDeliveries_ = nullptr; replayCount_ = 0;
#endif
    }
    // CONTROL/SUSPENDED ONLY: both callback roles must be quiescent. prepare
    // may have happened lazily, but starting/replacing the thread never does.
    bool startWorker() {
        if (!prepared_ || exhausted_) return false;
        stopWorker();
        if (exhausted_) return false;
        reset();
        if (exhausted_) return false;
        auto next = std::make_unique<Worker>(Processor(settings_, configIdentity_));
        if (!next->start()) return false;
        worker_ = std::move(next); workerConfig_ = configIdentity_; started_ = true;
        return true;
    }
    void stopWorker() {
        started_ = false;
        if (worker_) worker_->stop();
        reset();
    }
    // Actual outer callback end, including a callback containing reset(). A
    // partial request owns exactly count chronological samples and preserves
    // its real sourceBegin; there is no padding, clock advance or audio queue.
    // Full128 requests are still submitted at their original sample boundary.
    // One submission attempt only. Drops remain explicit and cause a source
    // gap on the next accepted worker request. Replay/oracle never submit.
    void flushPendingAnalysis() noexcept {
        if (!request_.count) return;
        bool bypass = false;
#if defined(VOXSHIFT_HYBRID_TEST_ACCESS) && VOXSHIFT_HYBRID_TEST_ACCESS
        bypass = replayMode_ || synchronousOracle_;
#endif
        if (!bypass && ready()) {
            const auto outcome = worker_->trySubmit(request_);
            if (outcome == Worker::SubmitResult::inputFull) ++observation_.inputDrops;
            else if (outcome == Worker::SubmitResult::stopped) ++observation_.stoppedSubmissions;
        }
        request_.count = 0;
    }
    bool ready() const noexcept { return prepared_ && !exhausted_ && started_ && workerConfig_ == configIdentity_; }
    bool prepared() const noexcept { return prepared_; }
    const AdaptiveVoiceResult& result() const noexcept { return result_; }
    HybridVoiceTrackerObservation observation() const noexcept {
        auto o = observation_; o.epoch = epoch_; o.configIdentity = configIdentity_; o.sourceSamples = sourceNow_; o.localOrigin = localOrigin_;
        o.maximumProgressLagSamples = maxProgressLag_; o.maximumConfirmedAgeSamples = maxConfirmedAge_;
        o.workerSourceEnd = workerEnd_; o.workerOrigin = workerOrigin_;
        o.workerProgressAgeSamples = haveResponse_ && sourceNow_ >= workerEnd_ ? sourceNow_ - workerEnd_ : 0;
        o.prepared = prepared_; o.workerReady = ready(); o.exhausted = exhausted_; o.yinUsable = yinUsable_;
        if (worker_) { const auto s = worker_->statistics(); o.submitted = s.submitted; o.processed = s.processed;
            o.published = s.published; o.outputDrops = s.outputFullDrops; o.processorErrors = s.processorErrors; }
        return o;
    }
#if defined(VOXSHIFT_HYBRID_TEST_ACCESS) && VOXSHIFT_HYBRID_TEST_ACCESS
    using DeliveryObserver = void(*)(void*, const HybridVoiceYinResponse&, std::uint64_t) noexcept;
    // Suspended test setup. Observer must itself be bounded/noexcept; it sees
    // accepted owned payloads only, at the actual post-push source coordinate.
    void setDeliveryObserver(DeliveryObserver fn, void* context) noexcept { observer_ = fn; observerContext_ = context; }
    void setReplayMode(bool enabled) noexcept { replayMode_ = enabled; replayDeliveries_ = nullptr; replayCount_ = 0; }
    // SUSPENDED test setup only, may allocate/throw. A private prepared stage
    // provides same-source-sample evidence to isolate resolver/engine behavior
    // before introducing delivery delay. It is never a performance mode.
    bool setSynchronousOracleForTest(bool enabled) {
        if (!enabled) { synchronousOracle_ = false; return true; }
        if (!prepared_ || exhausted_) return false;
        auto next = std::make_unique<VoiceYinStage>();
        next->prepare(settings_, configIdentity_);
        oracleStage_ = std::move(next); synchronousOracle_ = true;
        return true;
    }
    bool setReplayDeliveries(const HybridVoiceYinResponse* deliveries, std::size_t count) noexcept {
        if (!replayMode_ || count > maximumDeliveriesPerSample || (count && !deliveries)) { ++observation_.replayErrors; return false; }
        replayDeliveries_ = deliveries; replayCount_ = count; return true;
    }
#endif
    const AdaptiveVoiceResult& tick(double sample) noexcept {
        if (!prepared_ || exhausted_) return result_;
        if (sourceNow_ == std::numeric_limits<std::uint64_t>::max()) { exhausted_ = true; clearLocal(); return result_; }
        ++sourceNow_;
        const auto previousSelected = result_.selected;
        result_.fullRange.updated = result_.fullRangeSelection.updated = false;
        if (!request_.count) { request_.sourceBegin = sourceNow_ - 1; request_.epoch = epoch_; request_.configIdentity = configIdentity_; }
        request_.samples[request_.count++] = sample;
        const bool valid = hybrid_voice_detail::validSample(sample);
        if (!valid) { ++observation_.invalidSamples; localOrigin_ = sourceNow_; clearLocal(); }
        else {
            ++result_.samplesSeen;
#if VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT
            const auto& crossing = crossings_.push(sample);
            if (crossing.updated || crossing.crossingDetected || result_.crossings.samplesSeen == 0 ||
                crossing.samplesSeen != result_.samplesSeen || result_.crossings.samplesSeen != result_.samplesSeen - 1) {
                result_.crossings = crossing;
            } else {
                result_.crossings.updated = crossing.updated; result_.crossings.crossingDetected = crossing.crossingDetected;
                result_.crossings.samplesSeen = crossing.samplesSeen;
            }
#else
            result_.crossings = crossings_.push(sample);
#endif
            if (result_.crossings.updated) crossingEvidenceSample_ = result_.crossings.samplesSeen;
        }
        bool replay = false;
#if defined(VOXSHIFT_HYBRID_TEST_ACCESS) && VOXSHIFT_HYBRID_TEST_ACCESS
        replay = replayMode_ || synchronousOracle_;
        if (synchronousOracle_) {
            HybridVoiceYinRequest current; current.count = 1; current.samples[0] = sample;
            current.sourceBegin = sourceNow_ - 1; current.epoch = epoch_; current.configIdentity = configIdentity_;
            HybridVoiceYinResponse response;
            if (oracleStage_->process(current, response)) accept(response);
            else ++observation_.replayErrors;
            replayDeliveries_ = nullptr; replayCount_ = 0;
        } else if (replay) {
            for (std::size_t i = 0; i < replayCount_; ++i) accept(replayDeliveries_[i]);
            replayDeliveries_ = nullptr; replayCount_ = 0;
        }
#endif
        if (!replay && ready()) {
            HybridVoiceYinResponse response;
            for (std::size_t i = 0; i < maximumDeliveriesPerSample; ++i) {
                if (worker_->tryReceive(response) == Worker::ReceiveResult::empty) break;
                accept(response);
            }
        }
        updateFreshness();
        if (valid) compose(previousSelected);
        if (request_.count == request_.capacity) flushPendingAnalysis();
        return result_;
    }
private:
    void clearStability() noexcept { stable_ = 0; previousYinHz_ = 0.; }
    void clearLocal() noexcept {
        crossings_.reset(); result_ = {}; clearStability(); crossingEvidenceSample_ = 0;
        result_.fullRangeWindowSamples = config_.windowSamples;
        result_.fullRangeRequiredHistorySamples = config_.windowSamples + std::size_t(std::floor(config_.sampleRate / 65.)) + 1;
        haveResponse_ = yinUsable_ = false; workerEnd_ = workerOrigin_ = workerDiscontinuity_ = lastEventSerial_ = 0;
        absoluteEvidence_ = 0;
    }
    bool close(double a, double b) const noexcept { return a > 0. && b > 0. && std::fabs(1200. * std::log2(a / b)) <= settings_.stableCents; }
    static bool validEstimate(const dsp_lab::runtime::RollingYinResult& y) noexcept {
        return std::isfinite(y.rms) && y.rms >= 0. && std::isfinite(y.frequencyHz) &&
            std::isfinite(y.periodSamples) && std::isfinite(y.confidence) &&
            (y.voiced ? (y.frequencyHz >= 65. && y.frequencyHz <= 1000. && y.periodSamples > 0. &&
                y.confidence >= 0. && y.confidence <= 1.) :
                (y.frequencyHz == 0. && y.periodSamples == 0. && y.confidence == 0.));
    }
    bool accept(const HybridVoiceYinResponse& r) noexcept {
        if (r.epoch != epoch_ || r.configIdentity != configIdentity_) { ++observation_.rejectedEpoch; return false; }
        if (r.sourceEnd > sourceNow_) { ++observation_.rejectedFuture; return false; }
        if (haveResponse_ && (r.sourceEnd <= workerEnd_ || r.sourceBegin < workerEnd_)) { ++observation_.rejectedOrder; return false; }
        const auto first = std::size_t(std::ceil(settings_.sampleRate / 1000.));
        const auto last = std::size_t(std::floor(settings_.sampleRate / 65.));
        const bool sameContinuity = haveResponse_ && r.origin == workerOrigin_ && r.discontinuitySerial == workerDiscontinuity_;
        bool malformed = r.sourceEnd <= r.sourceBegin || r.sourceEnd - r.sourceBegin > 128 || r.origin > r.sourceEnd || r.origin < localOrigin_ ||
            r.eventCount > r.eventCapacity || r.windowSamples != config_.windowSamples || r.requiredHistorySamples != result_.fullRangeRequiredHistorySamples ||
            r.minimumLag != first || r.maximumLag != last || r.terminalRaw.samplesSeen != r.sourceEnd - r.origin ||
            r.terminalRaw.estimateSample > r.terminalRaw.samplesSeen || !validEstimate(r.terminalRaw) || !r.discontinuitySerial ||
            r.terminalRaw.ready != (r.terminalRaw.samplesSeen >= r.requiredHistorySamples) ||
            (r.terminalRaw.ready ? r.terminalRaw.estimateSample < r.requiredHistorySamples : r.terminalRaw.estimateSample != 0) ||
            r.terminalRaw.updated != (r.terminalRaw.estimateSample != 0 && r.terminalRaw.estimateSample == r.terminalRaw.samplesSeen) ||
            (!r.eventCount && r.terminalRaw.updated) ||
            (sameContinuity && r.lastEstimateSerial < lastEventSerial_) ||
            (sameContinuity && r.lastEstimateSerial == lastEventSerial_ &&
                r.terminalRaw.estimateSample != result_.fullRange.estimateSample) ||
            (sameContinuity && r.lastEstimateSerial > lastEventSerial_ &&
                r.terminalRaw.estimateSample <= result_.fullRange.estimateSample) ||
            (haveResponse_ && (r.origin < workerOrigin_ || r.discontinuitySerial < workerDiscontinuity_ ||
                (r.origin != workerOrigin_ && r.discontinuitySerial == workerDiscontinuity_)));
        std::uint64_t previousSerial = 0, previousClock = 0;
        for (std::size_t i = 0; !malformed && i < r.eventCount; ++i) {
            const auto& e = r.events[i];
            malformed = !e.serial || (i && (e.serial <= previousSerial || e.raw.estimateSample <= previousClock)) ||
                !e.raw.updated || !e.selected.updated || !e.raw.ready || !e.selected.ready || !e.raw.estimateSample ||
                e.raw.samplesSeen != e.raw.estimateSample || e.raw.estimateSample > r.terminalRaw.samplesSeen ||
                e.selected.samplesSeen != e.raw.samplesSeen || e.selected.estimateSample != e.raw.estimateSample ||
                e.raw.estimateSample < r.requiredHistorySamples || !validEstimate(e.raw) || !validEstimate(e.selected) ||
                r.origin + e.raw.estimateSample <= r.sourceBegin ||
                (sameContinuity && (e.serial <= lastEventSerial_ || r.origin + e.raw.estimateSample <= absoluteEvidence_)) ||
                (e.selectedLag && (e.selectedLag < first || e.selectedLag > last));
            previousSerial = e.serial; previousClock = e.raw.estimateSample;
        }
        if (r.eventCount && (r.events[r.eventCount - 1].serial != r.lastEstimateSerial ||
            r.events[r.eventCount - 1].raw.estimateSample != r.terminalRaw.estimateSample)) malformed = true;
        if (malformed) { ++observation_.rejectedMalformed; return false; }
        if (sourceNow_ - r.sourceEnd > maxProgressLag_) { ++observation_.rejectedStale; return false; }
        const bool discontinuity = !haveResponse_ || r.origin != workerOrigin_ || r.discontinuitySerial != workerDiscontinuity_;
        if (discontinuity) {
            clearStability(); lastEventSerial_ = 0; absoluteEvidence_ = 0;
            result_.fullRangeSelection = {}; result_.yinGlobalMinimum = std::numeric_limits<double>::quiet_NaN();
            result_.yinSelectedLag = result_.yinNearMinimumTroughs = 0; ++observation_.discontinuities;
        }
        if (haveResponse_ && r.sourceBegin > workerEnd_) { clearStability(); ++observation_.sourceGaps; }
        for (std::size_t i = 0; i < r.eventCount; ++i) {
            const auto& e = r.events[i];
            if (lastEventSerial_ && e.serial != lastEventSerial_ + 1) { clearStability(); ++observation_.eventGaps; }
            lastEventSerial_ = e.serial;
            const auto evidence = r.origin + e.raw.estimateSample;
            if (sourceNow_ - evidence > maxConfirmedAge_) clearStability();
            else if (e.selected.voiced && e.selected.confidence >= settings_.minimumYinConfidence) {
                stable_ = previousYinHz_ > 0. && close(e.selected.frequencyHz, previousYinHz_)
                    ? (stable_ < settings_.stableYinEstimates ? stable_ + 1 : settings_.stableYinEstimates) : 1;
                previousYinHz_ = e.selected.frequencyHz;
            } else clearStability();
            result_.fullRangeSelection = e.selected; result_.yinGlobalMinimum = e.globalMinimum;
            result_.yinSelectedLag = e.selectedLag; result_.yinNearMinimumTroughs = e.nearMinimumTroughs;
            absoluteEvidence_ = evidence; ++observation_.acceptedEvents;
        }
        if (!r.eventCount && r.lastEstimateSerial != lastEventSerial_) {
            clearStability(); absoluteEvidence_ = 0; result_.fullRangeSelection = {};
            result_.yinGlobalMinimum = std::numeric_limits<double>::quiet_NaN(); result_.yinSelectedLag = result_.yinNearMinimumTroughs = 0;
            lastEventSerial_ = r.lastEstimateSerial; ++observation_.eventGaps;
        }
        result_.fullRange = r.terminalRaw;
        result_.fullRange.updated = r.eventCount != 0;
        result_.fullRangeSelection.samplesSeen = r.terminalRaw.samplesSeen;
        result_.fullRangeSelection.updated = r.eventCount != 0;
        workerEnd_ = r.sourceEnd; workerOrigin_ = r.origin; workerDiscontinuity_ = r.discontinuitySerial;
        haveResponse_ = true; ++observation_.acceptedResponses;
        observation_.observedWorkerJobs = std::max(observation_.observedWorkerJobs, r.cumulativeJobs);
        observation_.observedWorkerFpFailures = std::max(observation_.observedWorkerFpFailures, r.cumulativeFpFailures);
#if defined(VOXSHIFT_HYBRID_TEST_ACCESS) && VOXSHIFT_HYBRID_TEST_ACCESS
        if (observer_) observer_(observerContext_, r, sourceNow_);
#endif
        return true;
    }
    void updateFreshness() noexcept {
        const bool progress = haveResponse_ && sourceNow_ >= workerEnd_ && sourceNow_ - workerEnd_ <= maxProgressLag_;
        const bool evidence = absoluteEvidence_ && sourceNow_ >= absoluteEvidence_ && sourceNow_ - absoluteEvidence_ <= maxConfirmedAge_;
        yinUsable_ = progress && evidence;
        if (haveResponse_ && !progress) ++observation_.progressExpiries;
        if (absoluteEvidence_) {
            observation_.yinEvidenceAgeSamples = sourceNow_ - absoluteEvidence_;
            observation_.maximumYinEvidenceAgeSamples = std::max(observation_.maximumYinEvidenceAgeSamples, observation_.yinEvidenceAgeSamples);
            if (!evidence) ++observation_.evidenceExpiries;
        }
        if (!yinUsable_) clearStability();
    }
    bool strong(const dsp_lab::runtime::CrossingPeriodCandidate& c) const noexcept {
        return c.crossingSupported && c.waveformReady && c.crossingConfidence >= settings_.minimumCrossingConsistency &&
            c.normalizedDifference <= settings_.maximumWaveformDifference;
    }
    AdaptivePitchEvidence crossingView(const dsp_lab::runtime::CrossingPeriodCandidate& c) const noexcept {
        AdaptivePitchEvidence p; p.available = true; p.source = VoicePitchSource::crossingProvisional;
        p.frequencyHz = c.frequencyHz; p.periodSamples = c.periodSamples; p.crossingConsistency = c.crossingConfidence;
        p.waveformAgreement = c.waveformConfidence; p.evidenceSample = crossingEvidenceSample_;
        p.evidenceAgeSamples = result_.samplesSeen - crossingEvidenceSample_; p.waveformRequiredHistorySamples = c.requiredHistorySamples;
        const auto& crossings = result_.crossings;
        const double wait = double(crossingEvidenceSample_ - crossings.crossingEndingSample) + 1. - crossings.crossingFraction;
        p.crossingObservedSpanSamples = double(c.supportingIntervals) * crossings.meanIntervalSamples;
        p.crossingHistorySamples = std::size_t(std::ceil(p.crossingObservedSpanSamples + wait)) + 1;
        p.totalRequiredHistorySamples = std::max(p.waveformRequiredHistorySamples, p.crossingHistorySamples);
        p.supportNewestAgeSamples = double(p.evidenceAgeSamples);
        p.supportOldestAgeSamples = double(p.totalRequiredHistorySamples - 1) + p.supportNewestAgeSamples;
        p.periodMultiple = c.periodMultiple; p.supportingIntervals = c.supportingIntervals; p.lowerFundamentalUnexcluded = true;
        return p;
    }
    void compose(const AdaptivePitchEvidence& previousSelected) noexcept {
        const auto& c = result_.crossings; const auto& y = result_.fullRangeSelection;
        result_.updated = c.updated || result_.fullRange.updated; result_.stableYinEstimates = stable_;
        result_.provisional = {}; result_.strongCrossingCandidates = 0; std::size_t agrees = 0;
        for (std::size_t i = 0; i < c.candidateCount; ++i) {
            const auto& candidate = c.candidates[i]; if (!strong(candidate)) continue;
            if (double(result_.samplesSeen - crossingEvidenceSample_) > candidate.periodSamples) continue;
            ++result_.strongCrossingCandidates;
            if (yinUsable_ && y.voiced && close(candidate.frequencyHz, y.frequencyHz)) ++agrees;
            if (!result_.provisional.available) result_.provisional = crossingView(candidate);
        }
        auto& p = result_.provisional; p.agreeingCandidates = agrees; p.integerMultipleAmbiguity = result_.strongCrossingCandidates > 1;
        result_.crossingYinConflict = yinUsable_ && y.voiced && p.available && agrees == 0;
        result_.confirmed = {}; result_.confirmedDespiteCrossingConflict = false;
        if (yinUsable_ && y.voiced && y.confidence >= settings_.minimumYinConfidence && stable_ >= settings_.stableYinEstimates &&
            (!result_.crossingYinConflict || settings_.preferStableYinOnCrossingConflict)) {
            auto& f = result_.confirmed; f.available = true; f.source = VoicePitchSource::fullRangeYin;
            f.frequencyHz = y.frequencyHz; f.periodSamples = y.periodSamples; f.yinConfidence = y.confidence;
            f.evidenceSample = absoluteEvidence_ - localOrigin_; f.evidenceAgeSamples = sourceNow_ - absoluteEvidence_;
            f.totalRequiredHistorySamples = result_.fullRangeRequiredHistorySamples; f.waveformRequiredHistorySamples = f.totalRequiredHistorySamples;
            f.supportNewestAgeSamples = double(f.evidenceAgeSamples);
            f.supportOldestAgeSamples = double(f.totalRequiredHistorySamples - 1) + f.supportNewestAgeSamples;
            f.agreeingCandidates = agrees; f.integerMultipleAmbiguity = result_.strongCrossingCandidates > 1 ||
                result_.yinNearMinimumTroughs > 1 || result_.crossingYinConflict;
            f.lowerFundamentalUnexcluded = true; result_.confirmedDespiteCrossingConflict = result_.crossingYinConflict;
        }
        result_.selected = result_.confirmed.available ? result_.confirmed : result_.provisional;
        result_.updated = result_.updated || previousSelected.available != result_.selected.available ||
            previousSelected.source != result_.selected.source || previousSelected.frequencyHz != result_.selected.frequencyHz;
    }
    AdaptiveVoiceSettings settings_{};
    dsp_lab::runtime::RollingYinConfig config_{};
    dsp_lab::runtime::CrossingPeriodHints crossings_;
    AdaptiveVoiceResult result_{};
    HybridVoiceTrackerObservation observation_{};
    HybridVoiceYinRequest request_{};
    std::unique_ptr<Worker> worker_;
    std::uint64_t epoch_ = 0, configIdentity_ = 0, workerConfig_ = 0;
    std::uint64_t sourceNow_ = 0, localOrigin_ = 0, crossingEvidenceSample_ = 0;
    std::uint64_t workerEnd_ = 0, workerOrigin_ = 0, workerDiscontinuity_ = 0, absoluteEvidence_ = 0, lastEventSerial_ = 0;
    std::uint64_t maxProgressLag_ = 128, maxConfirmedAge_ = 157;
    std::size_t stable_ = 0; double previousYinHz_ = 0.;
    bool prepared_ = false, started_ = false, exhausted_ = false, haveResponse_ = false, yinUsable_ = false;
#if defined(VOXSHIFT_HYBRID_TEST_ACCESS) && VOXSHIFT_HYBRID_TEST_ACCESS
    DeliveryObserver observer_ = nullptr; void* observerContext_ = nullptr;
    const HybridVoiceYinResponse* replayDeliveries_ = nullptr; std::size_t replayCount_ = 0; bool replayMode_ = false;
    std::unique_ptr<VoiceYinStage> oracleStage_;
    bool synchronousOracle_ = false;
#endif
};
} // namespace vox
