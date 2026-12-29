// VoxShift adaptive analysis policy experiment. SPDX-License-Identifier: MIT
#pragma once
#include "VoxShiftRuntimePolicy.h"
#include <dsp_lab/runtime_period_hints.hpp>
#include <dsp_lab/runtime_pitch.hpp>
#include <algorithm>
#if VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR
#include <array>
#endif
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <stdexcept>

// Consumer-only snapshot experiment. The literal original copy remains default.
#ifndef VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT
#define VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT 0
#endif
#if VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT != 0 && VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT != 1
#error VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT && (VOXSHIFT_RUNTIME_PROFILE != 3 || (VOXSHIFT_RESEARCH_PITCH_BACKEND != 5 && VOXSHIFT_RESEARCH_PITCH_BACKEND != 6))
#error Crossing_result_snapshot_first_trial_requires_current30_profile3_selector5
#endif

// Exact finite VALUE reuse only; flags/errno from skipped libm calls are not
// replayed. Like control-ratio memoization, the caller owns a stable RNE/
// denormal/context policy and must prepare/reset on environment changes.
#ifndef VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO
#define VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO 0
#endif
#if VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO != 0 && VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO != 1
#error Agreement_cents_memo_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO && (VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6)
#error Agreement_cents_memo_first_trial_requires_profile3_blocked6
#endif
#if VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO
#include <array>
#include <tuple>
#include <dsp_lab/runtime_exact_unary_cache.hpp>
#endif

// Consumer policy projection only. The detectors still advance every sample.
// Recompute static aggregate evidence on detector publications or candidate
// expiry; evidence ages and the original public updated predicate stay live.
// Prepare/reset after changing the processing floating-point environment.
#ifndef VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE
#define VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE 0
#endif
#if VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE != 0 && VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE != 1
#error Evidence_aggregate_cache_requires_0_or_1
#endif

// Isolated VoxShift selection-policy hypothesis, disabled by default.
#ifndef VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS
#define VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS 0
#endif
#if VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS != 0 && VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS != 1
#error Yin_harmonic_distinctiveness_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS
#include <dsp_lab/runtime_parabolic_minimum.hpp>
#endif

// Separate default-off extension: never replace an accepted original71 rerank.
#ifndef VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION
#define VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION 0
#endif
#if VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION != 0 && VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION != 1
#error Refined_harmonic_extension_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION && !VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS
#error Refined_harmonic_extension_requires_harmonic_distinctiveness_1
#endif

namespace vox {

enum class VoicePitchSource { none, crossingProvisional, fullRangeYin };
enum class VoiceYinSelection { firstThreshold, earliestNearGlobalMinimum };

// Setup-only VoxShift policy; these scores are not calibrated probabilities.
struct AdaptiveVoiceSettings {
    double sampleRate = 48000.;
    double crossingHysteresis = .001; // Absolute units AFTER caller filtering.
    double maximumWaveformDifference = .025;
    double minimumCrossingConsistency = .75;
    double minimumYinConfidence = .90;
    double stableCents = 35.;
    std::size_t stableYinEstimates = 2;
    VoiceYinSelection yinSelection = VoiceYinSelection::earliestNearGlobalMinimum;
    // Opt-in precedence policy. Crossing disagreement remains diagnostic but
    // does not veto an already stable, high-confidence full-range estimate.
    // Neither branch proves octave certainty or a missing lower fundamental.
    bool preferStableYinOnCrossingConflict = false;
    double yinGlobalMinimumAbsoluteGap = .01; // Absolute CMNDF units, explicit voice policy.
    double yinWindowSeconds = 512. / 48000.;
    // W shorter than a low-note period produces known phase-dependent false
    // early YIN troughs. Keep at least one 65-Hz period rounded UP to a setup
    // quantum for this experiment. Zero restores the W512 baseline window.
    double minimumLowNoteWindowPeriods = 1.;
    std::size_t lowNoteWindowQuantumSamples = 32;
};

struct AdaptivePitchEvidence {
    bool available = false;
    VoicePitchSource source = VoicePitchSource::none;
    double frequencyHz = 0., periodSamples = 0.;
    double yinConfidence = 0., crossingConsistency = 0., waveformAgreement = 0.;
    std::uint64_t evidenceSample = 0, evidenceAgeSamples = 0;
    std::size_t waveformRequiredHistorySamples = 0;
    // Crossing history includes the retained base intervals, the first
    // fractional crossing's earlier bracket, and Schmitt confirmation wait.
    // It is not independently observed multiple-length cycles.
    std::size_t crossingHistorySamples = 0, totalRequiredHistorySamples = 0;
    double crossingObservedSpanSamples = 0.;
    double supportOldestAgeSamples = 0., supportNewestAgeSamples = 0.;
    std::size_t periodMultiple = 0, supportingIntervals = 0, agreeingCandidates = 0;
    bool integerMultipleAmbiguity = false;
    // Neither detector proves absence of a weaker/missing lower fundamental,
    // including when no competing candidate was detected in this observation.
    bool lowerFundamentalUnexcluded = false;
};

struct AdaptiveVoiceResult {
    bool updated = false;
    std::uint64_t samplesSeen = 0;
    AdaptivePitchEvidence provisional{}, confirmed{}, selected{};
    dsp_lab::runtime::CrossingPeriodResult crossings{};
    dsp_lab::runtime::RollingYinResult fullRange{};
    // Original first-threshold estimate above is preserved. This separate
    // result records the declared VoxShift curve selection, with the SAME
    // complete history, estimate clock, RMS and curve. It is not a new tracker.
    dsp_lab::runtime::RollingYinResult fullRangeSelection{};
    double yinGlobalMinimum = std::numeric_limits<double>::quiet_NaN();
    std::size_t yinSelectedLag = 0, yinNearMinimumTroughs = 0;
    std::size_t fullRangeRequiredHistorySamples = 0, fullRangeWindowSamples = 0;
    std::size_t stableYinEstimates = 0, strongCrossingCandidates = 0;
    bool crossingYinConflict = false;
    bool confirmedDespiteCrossingConflict = false;
};

// Analysis only: feed chronological, caller-owned 80-Hz high-pass / 10-kHz
// low-pass mono analysis samples (LP capped to .475*rate). Both mechanisms see
// that SAME filtered stream; no raw-audio verification is implied. Audible
// full-band audio, stereo policy, filters, gain tracking, smoothing, phase and
// capture/model decisions remain with the engine. No F0/event truth is input.
//
// Crossings adapt their waveform comparison length to the observed period.
// Their shortest matching candidate is explicitly PROVISIONAL, even if only
// one in-range multiple matches: an unseen lower fundamental remains possible.
// Confirmation requires two stable full-range YIN estimates. No narrow YIN
// search hides 65-Hz support. Consequently early high-note SUPPORT can precede
// full-range cold readiness; this does not promise <5-ms F0 confirmation.
//
// prepare() alone allocates; tick(), reset() and queries allocate nothing,
// perform no I/O and throw no exceptions. Serialize operations per instance.
// A failed prepare need not preserve prior preparation; prepare outside audio.
class AdaptiveVoiceTracker {
public:
#if VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS
    // Diagnostic publication counts since prepare/reset, never policy input.
    // The getter borrows instance state: serialize with tick/reset and copy
    // before releasing this instance's processing role.
    struct HarmonicDistinctivenessDiagnostics {
        std::uint64_t eligibleWinnerPublications = 0;
        std::uint64_t unsupportedSelectedOffsetPublications = 0;
        std::uint64_t refusedFitPublications = 0;
        std::uint64_t periodMismatchPublications = 0;
        std::uint64_t supportedFitPublications = 0;
        std::uint64_t rerankedPublications = 0;
    };
    const HarmonicDistinctivenessDiagnostics& harmonicDistinctivenessDiagnostics() const noexcept {
        return harmonicDistinctivenessDiagnostics_;
    }
#endif

#if VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION
    // With this extension ON, the old six counters are required same-call
    // route witnesses. Their "never policy input" contract applies to71 alone;
    // do not optionally elide or independently reset them during processing.
    // The new thirteen counters below remain purely observational.
    // Publication/candidate counts since prepare/reset, never policy input.
    // The old six counters keep describing ORIGINAL71 only; final reranks are
    // old.rerankedPublications + extension.acceptedPublications.
    struct RefinedHarmonicExtensionDiagnostics {
        std::uint64_t baseEligibleWinnerPublications = 0;
        std::uint64_t baseAbstainedPublications = 0;
        std::uint64_t baseRerankedPublications = 0;
        std::uint64_t supportedInertPublications = 0;
        std::uint64_t refusedShortFitPublications = 0;
        std::uint64_t shortPeriodMismatchPublications = 0;
        std::uint64_t qualifiedShortFitPublications = 0;
        std::uint64_t eligibleFamilyCandidates = 0;
        std::uint64_t refusedLongFitCandidates = 0;
        std::uint64_t longPeriodMismatchCandidates = 0;
        std::uint64_t qualifiedLongFitCandidates = 0;
        std::uint64_t factorFourRejectedCandidates = 0;
        std::uint64_t acceptedPublications = 0;
    };
    // Borrowed state: serialize with tick/reset and copy inside its processing
    // role. No allocation, I/O, synchronization or lifetime extension occurs.
    const RefinedHarmonicExtensionDiagnostics& refinedHarmonicExtensionDiagnostics() const noexcept {
        return refinedHarmonicExtensionDiagnostics_;
    }
#endif

    void prepare(const AdaptiveVoiceSettings& settings = {}) {
        if (!std::isfinite(settings.sampleRate) || settings.sampleRate < 8000. ||
            settings.sampleRate > 192000. || !std::isfinite(settings.crossingHysteresis) ||
            settings.crossingHysteresis <= 0. ||
            !std::isfinite(settings.maximumWaveformDifference) ||
            settings.maximumWaveformDifference <= 0. || settings.maximumWaveformDifference >= 1. ||
            !std::isfinite(settings.minimumCrossingConsistency) ||
            settings.minimumCrossingConsistency < 0. || settings.minimumCrossingConsistency > 1. ||
            !std::isfinite(settings.minimumYinConfidence) || settings.minimumYinConfidence <= 0. ||
            settings.minimumYinConfidence > 1. || !std::isfinite(settings.stableCents) ||
            settings.stableCents <= 0. || settings.stableYinEstimates < 2 ||
            !std::isfinite(settings.yinGlobalMinimumAbsoluteGap) ||
            settings.yinGlobalMinimumAbsoluteGap < 0. || settings.yinGlobalMinimumAbsoluteGap > .15 ||
            !std::isfinite(settings.yinWindowSeconds) || settings.yinWindowSeconds <= 0. ||
            settings.yinWindowSeconds > .1 || !std::isfinite(settings.minimumLowNoteWindowPeriods) ||
            settings.minimumLowNoteWindowPeriods < 0. || settings.minimumLowNoteWindowPeriods > 4. ||
            settings.lowNoteWindowQuantumSamples < 1 || settings.lowNoteWindowQuantumSamples > 1024 ||
            (settings.yinSelection != VoiceYinSelection::firstThreshold &&
             settings.yinSelection != VoiceYinSelection::earliestNearGlobalMinimum))
            throw std::invalid_argument("Invalid VoxShift adaptive voice analysis settings");
        prepared_ = false;
#if VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO
        resetAgreementCentsMemo();
#endif
        settings_ = settings;
        dsp_lab::runtime::RollingYinConfig y;
        y.sampleRate = settings.sampleRate;
        y.minHz = 65.; y.maxHz = 1000.;
        const double lowNoteFloor = std::ceil(settings.sampleRate / 65. * settings.minimumLowNoteWindowPeriods /
            double(settings.lowNoteWindowQuantumSamples)) * double(settings.lowNoteWindowQuantumSamples);
        y.windowSamples = std::size_t(std::max({2., std::round(settings.sampleRate * settings.yinWindowSeconds), lowNoteFloor}));
        y.estimateCadence = std::size_t(std::max(1., std::round(settings.sampleRate / 1500.)));
        y.threshold = .15; y.silenceRms = 1.e-5;
        fullRange_.prepare(y);
#if VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR
        // Caller-owned fixed scratch is prepared outside processing. The
        // shared operation rejects unchanged when 32 records are insufficient.
        negativeDifferenceRepairScratch_.fill({});
#endif
        window_ = y.windowSamples;
        dsp_lab::runtime::CrossingPeriodConfig c;
        c.sampleRate = settings.sampleRate;
        c.minHz = 65.; c.maxHz = 1000.; c.maxCrossingHz = std::min(4000., settings.sampleRate * .5);
        c.hysteresis = settings.crossingHysteresis;
        c.intervalHistory = 3; c.requiredIntervals = 2;
        c.relativeIntervalTolerance = .10;
        c.periodBoundToleranceSamples = .15; // Explicit fractional-crossing edge tolerance.
        c.maxPeriodMultiple = 8;
        c.comparisonPeriods = 1.;
        c.minComparisonPairs = std::size_t(std::max(2., std::round(settings.sampleRate * 16. / 48000.)));
        c.maxComparisonPairs = std::size_t(std::ceil(settings.sampleRate / 65.));
        crossings_.prepare(c);
        prepared_ = true;
        reset();
    }

    void reset() noexcept {
#if VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO
        resetAgreementCentsMemo();
#endif
#if VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS
        harmonicDistinctivenessDiagnostics_ = {};
#endif
#if VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION
        refinedHarmonicExtensionDiagnostics_ = {};
#endif
        crossings_.reset(); fullRange_.reset();
#if VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR
        negativeDifferenceRepairStatistics_ = {};
#endif
        result_ = {}; previousYinHz_ = 0.; stable_ = 0;
#if VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE
        aggregateValid_ = false;
        aggregateNextExpiryAge_ = std::numeric_limits<std::uint64_t>::max();
#endif
#if VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT
        // A reset always synchronizes the complete crossing snapshot.
        result_.crossings = crossings_.result();
#endif
        crossingEvidenceSample_ = 0;
        result_.fullRangeRequiredHistorySamples = fullRange_.requiredHistorySamples();
        result_.fullRangeWindowSamples = window_;
    }

    const AdaptiveVoiceResult& tick(double filteredMonoAnalysis) noexcept {
        if (!prepared_) return result_;
        // The engine's analysis input is bounded audio. Discard invalid or
        // implausible samples, rather than allowing inconsistent reset clocks.
        if (!std::isfinite(filteredMonoAnalysis) || std::fabs(filteredMonoAnalysis) > 16. ||
            result_.samplesSeen == std::numeric_limits<std::uint64_t>::max()) {
            reset();
            return result_;
        }
        const auto previousSelected = result_.selected;
        ++result_.samplesSeen;
#if VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT
        const auto& crossing = crossings_.push(filteredMonoAnalysis);
        // Pinned CrossingPeriodHints changes other result fields only on an
        // updated evidence event or reset. Keep full synchronization on those
        // events, the first post-reset tick and either clock discontinuity.
        // samplesSeen was incremented above, so subtraction cannot underflow.
        if (crossing.updated || crossing.crossingDetected ||
            result_.crossings.samplesSeen == 0 ||
            crossing.samplesSeen != result_.samplesSeen ||
            result_.crossings.samplesSeen != result_.samplesSeen - 1) {
            result_.crossings = crossing;
        } else {
            result_.crossings.updated = crossing.updated;
            result_.crossings.crossingDetected = crossing.crossingDetected;
            result_.crossings.samplesSeen = crossing.samplesSeen;
        }
#else
        result_.crossings = crossings_.push(filteredMonoAnalysis);
#endif
        result_.fullRange = fullRange_.push(filteredMonoAnalysis);
#if VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR
        // Only the current ordinary estimate's numerical rejection is eligible.
        // Lag zero is finite for valid unvoiced/silent curves. DSP Lab alone
        // validates/rebuilds/commits finite-negative sums, at the SAME clock.
        if (result_.fullRange.updated && !result_.fullRange.voiced &&
            !std::isfinite(fullRange_.normalizedDifferenceAtLag(0))) {
            result_.fullRange = fullRange_.applyNegativeDifferencePolicy(
                dsp_lab::runtime::RollingYinNegativeDifferencePolicy::literalWindowRecompute,
                negativeDifferenceRepairStatistics_, negativeDifferenceRepairScratch_.data(),
                negativeDifferenceRepairScratch_.size(), negativeDifferenceRepairMaxPairEvaluations_);
        }
#endif
        if (result_.fullRange.updated) selectFullCurve();
        result_.fullRangeSelection.samplesSeen = result_.samplesSeen;
        result_.fullRangeSelection.updated = result_.fullRange.updated;
        const auto& c = result_.crossings;
        const auto& y = result_.fullRangeSelection;
        result_.updated = c.updated || y.updated;
        if (c.updated) crossingEvidenceSample_ = c.samplesSeen;
        if (y.updated) {
            if (y.voiced && y.confidence >= settings_.minimumYinConfidence) {
                stable_ = previousYinHz_ > 0. && close(y.frequencyHz, previousYinHz_)
                    ? std::min(stable_ + 1, settings_.stableYinEstimates) : 1;
                previousYinHz_ = y.frequencyHz;
            } else { stable_ = 0; previousYinHz_ = 0.; }
        }
        result_.stableYinEstimates = stable_;
#if VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE
        const auto aggregateCrossingAge = result_.samplesSeen - crossingEvidenceSample_;
        if (!aggregateValid_ || c.updated || y.updated ||
            aggregateCrossingAge >= aggregateNextExpiryAge_) {
            aggregateValid_ = true;
            aggregateNextExpiryAge_ = std::numeric_limits<std::uint64_t>::max();
#endif
        result_.provisional = {};
        result_.strongCrossingCandidates = 0;
        std::size_t agrees = 0;
        for (std::size_t i = 0; i < c.candidateCount; ++i) {
            const auto& candidate = c.candidates[i];
            if (!strong(candidate)) continue;
            // A cached hint is allowed at most one extra candidate period.
            // Expiry and evidence ages remain observable, including in silence.
            const auto age = result_.samplesSeen - crossingEvidenceSample_;
            if (double(age) > candidate.periodSamples) continue;
#if VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE
            // Shared validated candidates have finite positive periods bounded
            // by sampleRate/65 (<3000 here). The first integer age satisfying
            // the literal double(age)>period predicate is floor(period)+1.
            const auto expiry = std::uint64_t(std::floor(candidate.periodSamples)) + 1;
            aggregateNextExpiryAge_ = std::min(aggregateNextExpiryAge_, expiry);
#endif
            ++result_.strongCrossingCandidates;
#if VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO
            if (y.voiced && candidateAgreement(i, candidate.frequencyHz, y.frequencyHz)) ++agrees;
#else
            if (y.voiced && close(candidate.frequencyHz, y.frequencyHz)) ++agrees;
#endif
            if (!result_.provisional.available)
                result_.provisional = crossingView(candidate);
        }
        auto& p = result_.provisional;
        p.agreeingCandidates = agrees;
        p.integerMultipleAmbiguity = result_.strongCrossingCandidates > 1;
        result_.crossingYinConflict = y.voiced && p.available && agrees == 0;
        result_.confirmed = {};
        result_.confirmedDespiteCrossingConflict = false;
        if (y.voiced && y.confidence >= settings_.minimumYinConfidence &&
            stable_ >= settings_.stableYinEstimates &&
            (!result_.crossingYinConflict || settings_.preferStableYinOnCrossingConflict)) {
            auto& f = result_.confirmed;
            f.available = true; f.source = VoicePitchSource::fullRangeYin;
            f.frequencyHz = y.frequencyHz; f.periodSamples = y.periodSamples;
            f.yinConfidence = y.confidence; f.evidenceSample = y.estimateSample;
            f.evidenceAgeSamples = result_.samplesSeen - y.estimateSample;
            f.totalRequiredHistorySamples = fullRange_.requiredHistorySamples();
            f.waveformRequiredHistorySamples = f.totalRequiredHistorySamples;
            f.supportNewestAgeSamples = double(f.evidenceAgeSamples);
            f.supportOldestAgeSamples = double(f.totalRequiredHistorySamples - 1) + f.supportNewestAgeSamples;
            // This confirms the chosen estimator's policy, not universal octave
            // certainty. Preserve the competing crossing alternatives verbatim.
            f.agreeingCandidates = agrees;
            f.integerMultipleAmbiguity = result_.strongCrossingCandidates > 1 ||
                result_.yinNearMinimumTroughs > 1 || result_.crossingYinConflict;
            f.lowerFundamentalUnexcluded = true;
            result_.confirmedDespiteCrossingConflict = result_.crossingYinConflict;
        }
#if VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE
        }
        // Keep the original conversions/addition boundaries, including frames
        // without a new crossing or YIN estimate. No stale ages are published.
        if (result_.provisional.available) {
            auto& p = result_.provisional;
            p.evidenceAgeSamples = result_.samplesSeen - p.evidenceSample;
            p.supportNewestAgeSamples = double(p.evidenceAgeSamples);
            p.supportOldestAgeSamples = double(p.totalRequiredHistorySamples - 1) + p.supportNewestAgeSamples;
        }
        if (result_.confirmed.available) {
            auto& f = result_.confirmed;
            f.evidenceAgeSamples = result_.samplesSeen - f.evidenceSample;
            f.supportNewestAgeSamples = double(f.evidenceAgeSamples);
            f.supportOldestAgeSamples = double(f.totalRequiredHistorySamples - 1) + f.supportNewestAgeSamples;
        }
#endif
        result_.selected = result_.confirmed.available ? result_.confirmed : result_.provisional;
        result_.updated = result_.updated || previousSelected.available != result_.selected.available ||
            previousSelected.source != result_.selected.source ||
            previousSelected.frequencyHz != result_.selected.frequencyHz;
        return result_;
    }

    const AdaptiveVoiceResult& result() const noexcept { return result_; }
#if VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR
    // SUSPENDED query only: serialize against prepare(), reset() and tick().
    // Detached counters; these are not per-callback observations or controls.
    dsp_lab::runtime::RollingYinNegativeDifferenceStatistics negativeDifferenceRepairStatistics() const noexcept {
        return negativeDifferenceRepairStatistics_;
    }
#endif
    bool prepared() const noexcept { return prepared_; }
    // Every full-curve alternative remains queryable, including rejected
    // troughs. Values belong to fullRange.estimateSample, not this tick.
    double normalizedDifferenceAtLag(std::size_t lag) const noexcept {return fullRange_.normalizedDifferenceAtLag(lag);}
    std::size_t minimumYinLag() const noexcept {return fullRange_.minimumLag();}
    std::size_t maximumYinLag() const noexcept {return fullRange_.maximumLag();}

private:
#if VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS
    // Re-rank only already-eligible integer troughs at this publication. The
    // generic fit is shared; this relative-evidence/period policy is VoxShift's.
    void applyHarmonicDistinctiveness(std::size_t first, std::size_t last) noexcept {
        auto& y = result_.fullRangeSelection;
        const auto shortLag = result_.yinSelectedLag;
        if (!y.voiced || shortLag < first || shortLag > last) return;
        auto& diagnostics = harmonicDistinctivenessDiagnostics_;
        ++diagnostics.eligibleWinnerPublications;
        // Qualified69 can select a first-lag offset beyond half a sample.
        // Runtime58 accepts only [-.5,.5]. Count and refuse such actual
        // offsets BEFORE fitting; do not pass unsupported bounds or mistake
        // this explicit abstention for a successful harmonic correction.
        const double selectedOffset = y.periodSamples - double(shortLag);
        if (!std::isfinite(selectedOffset) || selectedOffset < -.5 || selectedOffset > .5) {
            ++diagnostics.unsupportedSelectedOffsetPublications;
            return;
        }
        const auto fit = dsp_lab::runtime::experimental::refineParabolicMinimum3Point(
            fullRange_.normalizedDifferenceAtLag(shortLag - 1),
            fullRange_.normalizedDifferenceAtLag(shortLag),
            fullRange_.normalizedDifferenceAtLag(shortLag + 1), -.5, .5);
        // A refused, negative, zero or nonfinite fit supplies no new evidence.
        if (!fit.refined() || !std::isfinite(fit.value) || !(fit.value > 0.)) {
            ++diagnostics.refusedFitPublications;
            return;
        }
        // The score must describe exactly the already-selected current69
        // period. Physical clipping or different rounding is not fitted away.
        if (double(shortLag) + fit.offset != y.periodSamples) {
            ++diagnostics.periodMismatchPublications;
            return;
        }
        ++diagnostics.supportedFitPublications;
        const double shortPeriod = y.periodSamples;
        double previous = fullRange_.normalizedDifferenceAtLag(shortLag);
        double current = fullRange_.normalizedDifferenceAtLag(shortLag + 1);
        for (std::size_t lag = shortLag + 1; lag <= last; ++lag) {
            const double a = previous, b = current;
            const double c = fullRange_.normalizedDifferenceAtLag(lag + 1);
            previous = b; current = c;
            const bool trough = (lag == first || b <= a) && (lag == last || b < c);
            if (!trough || !std::isfinite(b) || b < 0. ||
                b > result_.yinGlobalMinimum + settings_.yinGlobalMinimumAbsoluteGap ||
                1. - b < settings_.minimumYinConfidence ||
                !(fit.value > 4. * b)) continue;
            const double denominator = a - 2. * b + c;
            const double displacement = denominator > 0.
                ? std::clamp(.5 * (a - c) / denominator, -.5, .5) : 0.;
            const double period = std::clamp(double(lag) + displacement,
                settings_.sampleRate / 1000., settings_.sampleRate / 65.);
            const double multiple = std::round(period / shortPeriod);
            if (multiple < 2. || multiple > 8. ||
                !close(period, shortPeriod * multiple)) continue;
            y.periodSamples = period;
            y.frequencyHz = settings_.sampleRate / y.periodSamples;
            y.confidence = std::clamp(1. - b, 0., 1.);
            result_.yinSelectedLag = lag;
            ++diagnostics.rerankedPublications;
            return; // Earliest qualifying longer candidate; no renewable anchor.
        }
    }
#endif

#if VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION
    // Extend only an original71 SUPPORTED but inert publication. The snapshot
    // is from this same selectFullCurve call, not an old frequency/anchor.
    void applyRefinedHarmonicExtension(std::size_t first, std::size_t last,
            const HarmonicDistinctivenessDiagnostics& before71) noexcept {
        const auto& after71 = harmonicDistinctivenessDiagnostics_;
        if (after71.eligibleWinnerPublications == before71.eligibleWinnerPublications) return;
        auto& diagnostics = refinedHarmonicExtensionDiagnostics_;
        ++diagnostics.baseEligibleWinnerPublications;
        // Original unsupported/refused/period-mismatched fits are NOT revived.
        if (after71.supportedFitPublications != before71.supportedFitPublications + 1) {
            ++diagnostics.baseAbstainedPublications;
            return;
        }
        // Keep every accepted original71 winner, including raw-center evidence
        // whose longer-period quadratic would be negative or otherwise refused.
        if (after71.rerankedPublications != before71.rerankedPublications) {
            ++diagnostics.baseRerankedPublications;
            return;
        }
        ++diagnostics.supportedInertPublications;
        auto& y = result_.fullRangeSelection;
        const auto shortLag = result_.yinSelectedLag;
        if (!y.voiced || shortLag < first || shortLag > last) {
            ++diagnostics.refusedShortFitPublications;
            return;
        }
        const auto shortFit = dsp_lab::runtime::experimental::refineParabolicMinimum3Point(
            fullRange_.normalizedDifferenceAtLag(shortLag - 1),
            fullRange_.normalizedDifferenceAtLag(shortLag),
            fullRange_.normalizedDifferenceAtLag(shortLag + 1), -.5, .5);
        if (!shortFit.refined() || !std::isfinite(shortFit.value) || !(shortFit.value > 0.)) {
            ++diagnostics.refusedShortFitPublications;
            return;
        }
        if (double(shortLag) + shortFit.offset != y.periodSamples) {
            ++diagnostics.shortPeriodMismatchPublications;
            return;
        }
        ++diagnostics.qualifiedShortFitPublications;
        const double shortPeriod = y.periodSamples;
        double previous = fullRange_.normalizedDifferenceAtLag(shortLag);
        double current = fullRange_.normalizedDifferenceAtLag(shortLag + 1);
        for (std::size_t lag = shortLag + 1; lag <= last; ++lag) {
            const double a = previous, b = current;
            const double c = fullRange_.normalizedDifferenceAtLag(lag + 1);
            previous = b; current = c;
            const bool trough = (lag == first || b <= a) && (lag == last || b < c);
            if (!trough || !std::isfinite(b) || b < 0. ||
                b > result_.yinGlobalMinimum + settings_.yinGlobalMinimumAbsoluteGap ||
                1. - b < settings_.minimumYinConfidence) continue;
            // Retain the literal existing candidate period arithmetic and its
            // physical clamp; a differently rounded shared period must refuse.
            const double denominator = a - 2. * b + c;
            const double displacement = denominator > 0.
                ? std::clamp(.5 * (a - c) / denominator, -.5, .5) : 0.;
            const double period = std::clamp(double(lag) + displacement,
                settings_.sampleRate / 1000., settings_.sampleRate / 65.);
            const double multiple = std::round(period / shortPeriod);
            if (multiple < 2. || multiple > 8. ||
                !close(period, shortPeriod * multiple)) continue;
            ++diagnostics.eligibleFamilyCandidates;
            const auto longFit = dsp_lab::runtime::experimental::refineParabolicMinimum3Point(a, b, c, -.5, .5);
            if (!longFit.refined() || !std::isfinite(longFit.value) || !(longFit.value > 0.)) {
                ++diagnostics.refusedLongFitCandidates;
                continue;
            }
            if (double(lag) + longFit.offset != period) {
                ++diagnostics.longPeriodMismatchCandidates;
                continue;
            }
            ++diagnostics.qualifiedLongFitCandidates;
            if (!(shortFit.value > 4. * longFit.value)) {
                ++diagnostics.factorFourRejectedCandidates;
                continue;
            }
            y.periodSamples = period;
            y.frequencyHz = settings_.sampleRate / y.periodSamples;
            y.confidence = std::clamp(1. - b, 0., 1.);
            result_.yinSelectedLag = lag;
            ++diagnostics.acceptedPublications;
            return; // Earliest NEW qualifying family; original71 chose none.
        }
    }
#endif

    void selectFullCurve() noexcept {
        auto& y = result_.fullRangeSelection;
        y = result_.fullRange;
        result_.yinSelectedLag = result_.yinNearMinimumTroughs = 0;
        result_.yinGlobalMinimum = std::numeric_limits<double>::quiet_NaN();
        if (settings_.yinSelection == VoiceYinSelection::firstThreshold) return;
        y.voiced = false; y.frequencyHz = y.periodSamples = y.confidence = 0.;
        if (!y.ready || y.rms <= 1.e-5) return;
        const auto first = fullRange_.minimumLag(), last = fullRange_.maximumLag();
        double minimum = std::numeric_limits<double>::infinity();
        for (std::size_t lag = first; lag <= last; ++lag) {
            const double value = fullRange_.normalizedDifferenceAtLag(lag);
            if (!std::isfinite(value)) return;
            minimum = std::min(minimum, value);
        }
        result_.yinGlobalMinimum = minimum;
        // Keep the original confidence subtraction and its rounding boundary.
        // Every finite selectable value is >= minimum, so none can pass here.
        if (1. - minimum < settings_.minimumYinConfidence) return;
        double previous = fullRange_.normalizedDifferenceAtLag(first - 1);
        double current = fullRange_.normalizedDifferenceAtLag(first);
        for (std::size_t lag = first; lag <= last; ++lag) {
            const double a = previous;
            const double b = current;
            const double c = fullRange_.normalizedDifferenceAtLag(lag + 1);
            // Advance before either continue; all qualifying troughs are counted.
            previous = b;
            current = c;
            // At the lower-frequency endpoint a descending curve may have its
            // refined minimum between last and last+1. The complete +1 support
            // exists; the refined period is still clamped to 65..1000 Hz.
            const bool trough = (lag == first || b <= a) && (lag == last || b < c);
            if (!trough || b > minimum + settings_.yinGlobalMinimumAbsoluteGap ||
                1. - b < settings_.minimumYinConfidence) continue;
            ++result_.yinNearMinimumTroughs;
            if (y.voiced) continue; // Earliest qualifying period wins; count all alternatives.
            const double denominator = a - 2. * b + c;
            // The first integer lag can lie almost one sample above the
            // physical 1000-Hz period. Let its existing three-point fit reach
            // that boundary without changing integer admission or ranking.
            const double minimumDisplacement = lag == first
                ? std::min(-.5, std::max(-1., settings_.sampleRate / 1000. - double(first)))
                : -.5;
            const double displacement = denominator > 0.
                ? std::clamp(.5 * (a - c) / denominator, minimumDisplacement, .5) : 0.;
            y.periodSamples = std::clamp(double(lag) + displacement,
                settings_.sampleRate / 1000., settings_.sampleRate / 65.);
            y.frequencyHz = settings_.sampleRate / y.periodSamples;
            y.confidence = std::clamp(1. - b, 0., 1.);
            y.voiced = true;
            result_.yinSelectedLag = lag;
        }
#if VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION
        const auto before71 = harmonicDistinctivenessDiagnostics_;
#endif
#if VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS
        applyHarmonicDistinctiveness(first, last);
#endif
#if VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION
        applyRefinedHarmonicExtension(first, last, before71);
#endif
    }
    bool close(double a, double b) const noexcept {
        return a > 0. && b > 0. && std::fabs(1200. * std::log2(a / b)) <= settings_.stableCents;
    }
#if VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO
    bool candidateAgreement(std::size_t index, double a, double b) noexcept {
        // Preserve the positive guards and the original rounded ratio. Only
        // the pure cents magnitude is cached; threshold and expiry stay live.
        return a > 0. && b > 0. && agreementCentsMemo_[index].evaluate(a / b,
            [](double argument) noexcept -> double { return std::fabs(1200. * std::log2(argument)); }) <= settings_.stableCents;
    }
    void resetAgreementCentsMemo() noexcept {
        for (auto& memo : agreementCentsMemo_) memo.reset();
    }
    static constexpr std::size_t agreementCentsMemoSlots_ =
        std::tuple_size<decltype(dsp_lab::runtime::CrossingPeriodResult::candidates)>::value;
    std::array<dsp_lab::runtime::ExactUnaryCache<double>, agreementCentsMemoSlots_> agreementCentsMemo_{};
#endif
    bool strong(const dsp_lab::runtime::CrossingPeriodCandidate& c) const noexcept {
        return c.crossingSupported && c.waveformReady &&
            c.crossingConfidence >= settings_.minimumCrossingConsistency &&
            c.normalizedDifference <= settings_.maximumWaveformDifference;
    }
    AdaptivePitchEvidence crossingView(const dsp_lab::runtime::CrossingPeriodCandidate& c) const noexcept {
        AdaptivePitchEvidence p;
        p.available = true; p.source = VoicePitchSource::crossingProvisional;
        p.frequencyHz = c.frequencyHz; p.periodSamples = c.periodSamples;
        p.crossingConsistency = c.crossingConfidence; p.waveformAgreement = c.waveformConfidence;
        p.evidenceSample = crossingEvidenceSample_;
        p.evidenceAgeSamples = result_.samplesSeen - crossingEvidenceSample_;
        p.waveformRequiredHistorySamples = c.requiredHistorySamples;
        const auto& crossings = result_.crossings;
        const double confirmationWait = double(crossingEvidenceSample_ - crossings.crossingEndingSample) +
            1. - crossings.crossingFraction;
        p.crossingObservedSpanSamples = double(c.supportingIntervals) * crossings.meanIntervalSamples;
        p.crossingHistorySamples = std::size_t(std::ceil(p.crossingObservedSpanSamples + confirmationWait)) + 1;
        p.totalRequiredHistorySamples = std::max(p.waveformRequiredHistorySamples, p.crossingHistorySamples);
        p.supportNewestAgeSamples = double(p.evidenceAgeSamples);
        p.supportOldestAgeSamples = double(p.totalRequiredHistorySamples - 1) + p.supportNewestAgeSamples;
        p.periodMultiple = c.periodMultiple; p.supportingIntervals = c.supportingIntervals;
        p.lowerFundamentalUnexcluded = true;
        return p;
    }

    AdaptiveVoiceSettings settings_{};
    dsp_lab::runtime::CrossingPeriodHints crossings_;
#if VOXSHIFT_RUNTIME_PROFILE != 0
    runtime_policy::PitchTracker fullRange_;
#else
    dsp_lab::runtime::RollingYin fullRange_;
#endif
#if VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR
    // Exclusive, nonoverlapping storage for the shared transactional operation.
    // A pair-work bound is not a bound on complete callback execution time.
    static constexpr std::size_t negativeDifferenceRepairMaxPairEvaluations_ = 32768;
    std::array<dsp_lab::runtime::RollingYinLiteralLagRepair, 32> negativeDifferenceRepairScratch_{};
    dsp_lab::runtime::RollingYinNegativeDifferenceStatistics negativeDifferenceRepairStatistics_{};
#endif
#if VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS
    HarmonicDistinctivenessDiagnostics harmonicDistinctivenessDiagnostics_{};
#endif
#if VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION
    RefinedHarmonicExtensionDiagnostics refinedHarmonicExtensionDiagnostics_{};
#endif
    AdaptiveVoiceResult result_{};
    std::size_t window_ = 0, stable_ = 0;
    std::uint64_t crossingEvidenceSample_ = 0;
    double previousYinHz_ = 0.;
    bool prepared_ = false;
#if VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE
    bool aggregateValid_ = false;
    std::uint64_t aggregateNextExpiryAge_ = std::numeric_limits<std::uint64_t>::max();
#endif
};
} // namespace vox
