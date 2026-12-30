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

// Separately versioned raw-analysis guard; the original policies propose only.
#ifndef VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
#define VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD 0
#endif
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD != 0 && VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD != 1
#error Verified_family_guard_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD && (!VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS || !VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION)
#error Verified_family_guard_requires_harmonic_distinctiveness_1_and_refined_extension_1
#endif
// Prospective bounded follow-up. An original75 accepted proposal is unchanged.
#ifndef VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK
#define VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK 0
#endif
#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK != 0 && VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK != 1
#error Nested_family_recheck_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK && !VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
#error Nested_family_recheck_requires_verified_family_guard_1
#endif
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
#include <array>
#include <dsp_lab/runtime_delay.hpp>
#include <dsp_lab/runtime_resampling.hpp>
#include <dsp_lab/runtime_period_residual.hpp>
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

#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
    enum class VerifiedFamilyGuardDisposition {
        notProposed, accepted, vetoedResidual, refusedFamily,
        refusedSupport, refusedScorer, refusedReferenceEnergy
    };
    // All counters below are observational and never guard inputs. Original71
    // six/extension74 thirteen counters describe PROPOSALS under guard75;
    // their old unguarded final-acceptance interpretation must not be reused.
    struct VerifiedFamilyGuardDiagnostics {
        std::uint64_t proposedPublications = 0;
        std::uint64_t proposed71Publications = 0;
        std::uint64_t proposed74Publications = 0;
        std::uint64_t acceptedPublications = 0;
        std::uint64_t vetoedPublications = 0;
        std::uint64_t refusedPublications = 0;
        std::uint64_t refusedFamilyPublications = 0;
        std::uint64_t refusedSupportPublications = 0;
        std::uint64_t refusedScorerPublications = 0;
        std::uint64_t refusedReferenceEnergyPublications = 0;
        std::uint64_t readRequests = 0;
        std::uint64_t successfulReads = 0;
        std::array<std::uint64_t, 7> periodMultipleProposals{}; // Indices0..6 mean m2..8.
    };
    // Last full-range publication, not this nonpublication tick. Ages1..N refer
    // to filtered-analysis history after writing current input: age1=current.
    struct VerifiedFamilyGuardObservation {
        bool publication = false;
        bool proposedBy71 = false;
        std::uint64_t samplesSeen = 0, estimateSample = 0;
        std::size_t earliestLag = 0, proposedLag = 0, periodMultiple = 0;
        std::size_t referencePairs = 0, writtenHistorySamples = 0;
        std::size_t readRequests = 0, successfulReads = 0;
        std::size_t minimumTapAge = 0, maximumTapAge = 0;
        double earliestPeriodSamples = 0., proposedLongPeriodSamples = 0.;
        double earliestFrequencyHz = 0., proposedFrequencyHz = 0.;
        double earliestConfidence = 0., proposedConfidence = 0.;
        double derivedShortPeriodSamples = 0.;
        double firstReferenceAge = 0., lastReferenceAge = 0., maximumReadableAge = 0.;
        VerifiedFamilyGuardDisposition disposition = VerifiedFamilyGuardDisposition::notProposed;
        dsp_lab::runtime::experimental::PeriodResidualComparison residual{};
    };
    // Borrowed instance state: serialize with prepare/reset/tick and copy while
    // owning the processing role. These queries allocate and synchronize nothing.
    const VerifiedFamilyGuardDiagnostics& verifiedFamilyGuardDiagnostics() const noexcept {
        return verifiedFamilyGuardDiagnostics_;
    }
    const VerifiedFamilyGuardObservation& verifiedFamilyGuardObservation() const noexcept {
        return verifiedFamilyGuardObservation_;
    }
    // Prepared geometry only, not an additional readiness/availability gate.
    // Reset retains the age grid/capacity while clearing all written samples.
    std::size_t verifiedFamilyHistoryCapacity() const noexcept {
        return verifiedFamilyHistory_.capacity();
    }
    const std::array<double, 32>& verifiedFamilyReferenceAges() const noexcept {
        return verifiedFamilyReferenceAges_;
    }
#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK
    struct NestedFamilyRecheckObservation {
        bool attempted = false, rescued = false;
        std::uint64_t samplesSeen = 0;
        std::size_t readRequests = 0, successfulReads = 0;
        dsp_lab::runtime::experimental::PeriodResidualComparison residual{};
    };
    struct NestedFamilyRecheckDiagnostics {
        std::uint64_t attempts = 0, rescued = 0, retainedVeto = 0, refused = 0;
        std::uint64_t readRequests = 0, successfulReads = 0;
    };
    const NestedFamilyRecheckObservation& nestedFamilyRecheckObservation() const noexcept {
        return nestedFamilyRecheckObservation_;
    }
    const NestedFamilyRecheckDiagnostics& nestedFamilyRecheckDiagnostics() const noexcept {
        return nestedFamilyRecheckDiagnostics_;
    }
    const std::array<double, 63>& nestedFamilyReferenceAges() const noexcept {
        return nestedFamilyReferenceAges_;
    }
#endif
    static constexpr double verifiedFamilyMinimumReferenceEnergy() noexcept { return 32. * 1.e-10; }
    static constexpr double verifiedFamilyMinimumNormalizedShort() noexcept { return 1.e-6; }
    static constexpr double verifiedFamilyScoreFactor() noexcept { return 4.; }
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
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
        const auto required = fullRange_.requiredHistorySamples();
        if (required > std::numeric_limits<std::size_t>::max() - 2)
            throw std::length_error("Verified family history capacity overflow");
        // These endpoint checks precede subtraction/multiplication and require
        //32 DISTINCT integer ages. No repeated samples stand in for support.
        constexpr auto firstAge = VerifiedFamilyReader::leftSupport + 1;
        if (y.windowSamples <= VerifiedFamilyReader::rightSupport + 1 ||
            y.windowSamples - VerifiedFamilyReader::rightSupport - 1 < firstAge ||
            y.windowSamples - VerifiedFamilyReader::rightSupport - 1 - firstAge < verifiedFamilyPairCount_ - 1)
            throw std::invalid_argument("Verified family guard requires32 distinct supported ages");
        const auto lastAge = y.windowSamples - VerifiedFamilyReader::rightSupport - 1;
        const auto span = lastAge - firstAge;
        if (span > std::numeric_limits<std::size_t>::max() / (verifiedFamilyPairCount_ - 1))
            throw std::length_error("Verified family age grid overflow");
        for (std::size_t i = 0; i < verifiedFamilyPairCount_; ++i)
            verifiedFamilyReferenceAges_[i] = double(firstAge + i * span / (verifiedFamilyPairCount_ - 1));
#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK
        // Keep all32 original ages and add one integer midpoint per interval.
        // Prepare, never the callback, checks all63 references are distinct.
        for (std::size_t i = 0; i < verifiedFamilyPairCount_; ++i) {
            nestedFamilyReferenceAges_[2 * i] = verifiedFamilyReferenceAges_[i];
            if (i + 1 == verifiedFamilyPairCount_) continue;
            const double midpoint = std::floor((verifiedFamilyReferenceAges_[i] +
                verifiedFamilyReferenceAges_[i + 1]) * .5);
            if (!(midpoint > verifiedFamilyReferenceAges_[i] &&
                  midpoint < verifiedFamilyReferenceAges_[i + 1]))
                throw std::invalid_argument("Nested family recheck requires63 distinct supported ages");
            nestedFamilyReferenceAges_[2 * i + 1] = midpoint;
        }
#endif
        verifiedFamilyHistory_.prepare(required + 2);
        if (!verifiedFamilyReader_.prepareHeapStaged(1., dsp_lab::runtime::SincPhaseInterpolation::linear))
            throw std::runtime_error("Verified family sinc preparation failed");
#endif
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
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
        verifiedFamilyHistory_.reset();
        verifiedFamilyGuardDiagnostics_ = {};
        verifiedFamilyGuardObservation_ = {};
#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK
        nestedFamilyRecheckDiagnostics_ = {};
        nestedFamilyRecheckObservation_ = {};
#endif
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
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
        // Store exactly the same accepted filtered input before either detector
        // advances. DelayLine age1 is this input, not the preceding sample.
        verifiedFamilyHistory_.write(filteredMonoAnalysis);
#endif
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

#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
    void applyVerifiedFamilyGuard(const dsp_lab::runtime::RollingYinResult& earliest,
            std::size_t earliestLag, std::size_t proposed71Lag) noexcept {
        auto& observation = verifiedFamilyGuardObservation_;
        auto& y = result_.fullRangeSelection;
        observation.earliestLag = earliestLag;
        observation.proposedLag = result_.yinSelectedLag;
        observation.earliestPeriodSamples = earliest.periodSamples;
        observation.proposedLongPeriodSamples = y.periodSamples;
        observation.earliestFrequencyHz = earliest.frequencyHz;
        observation.proposedFrequencyHz = y.frequencyHz;
        observation.earliestConfidence = earliest.confidence;
        observation.proposedConfidence = y.confidence;
        if (result_.yinSelectedLag == earliestLag) return;
        auto& diagnostics = verifiedFamilyGuardDiagnostics_;
        ++diagnostics.proposedPublications;
        observation.proposedBy71 = proposed71Lag != earliestLag;
        if (observation.proposedBy71) ++diagnostics.proposed71Publications;
        else ++diagnostics.proposed74Publications;
        const auto restoreEarliest = [&]() noexcept {
            y = earliest;
            result_.yinSelectedLag = earliestLag;
        };
        const auto refuse = [&](VerifiedFamilyGuardDisposition disposition,
                std::uint64_t& reasonCount) noexcept {
            observation.disposition = disposition;
            ++diagnostics.refusedPublications;
            ++reasonCount;
            restoreEarliest();
        };
        if (!earliest.voiced || !y.voiced || !std::isfinite(earliest.periodSamples) ||
            !(earliest.periodSamples > 0.) || !std::isfinite(y.periodSamples) ||
            !(y.periodSamples > earliest.periodSamples)) {
            refuse(VerifiedFamilyGuardDisposition::refusedFamily, diagnostics.refusedFamilyPublications);
            return;
        }
        const double multiple = std::round(y.periodSamples / earliest.periodSamples);
        if (!std::isfinite(multiple) || multiple < 2. || multiple > 8.) {
            refuse(VerifiedFamilyGuardDisposition::refusedFamily, diagnostics.refusedFamilyPublications);
            return;
        }
        observation.periodMultiple = std::size_t(multiple);
        ++diagnostics.periodMultipleProposals[observation.periodMultiple - 2];
        observation.derivedShortPeriodSamples = y.periodSamples / multiple;
        observation.referencePairs = verifiedFamilyPairCount_;
        observation.firstReferenceAge = verifiedFamilyReferenceAges_.front();
        observation.lastReferenceAge = verifiedFamilyReferenceAges_.back();
        const auto maximumStoredAge = verifiedFamilyHistory_.capacity() - 2;
        observation.writtenHistorySamples = result_.samplesSeen >= maximumStoredAge
            ? maximumStoredAge : std::size_t(result_.samplesSeen);
        if (observation.writtenHistorySamples <= VerifiedFamilyReader::rightSupport) {
            refuse(VerifiedFamilyGuardDisposition::refusedSupport, diagnostics.refusedSupportPublications);
            return;
        }
        observation.maximumReadableAge = double(observation.writtenHistorySamples - VerifiedFamilyReader::rightSupport);
        // Conservative endpoint preflight: no padded/reset-unwritten samples,
        // reader clamps, age rounding or extra readiness period are permitted.
        if (observation.lastReferenceAge + y.periodSamples > observation.maximumReadableAge) {
            refuse(VerifiedFamilyGuardDisposition::refusedSupport, diagnostics.refusedSupportPublications);
            return;
        }
        const auto read = [&](double age, double& output) noexcept -> bool {
            ++observation.readRequests;
            ++diagnostics.readRequests;
            if (!std::isfinite(age)) return false;
            const double base = std::floor(age);
            if (base < double(VerifiedFamilyReader::leftSupport + 1) ||
                base + double(VerifiedFamilyReader::rightSupport) > double(observation.writtenHistorySamples))
                return false;
            if (!verifiedFamilyReader_.readHistory(verifiedFamilyHistory_, verifiedFamilyHistory_.capacity(), age, output))
                return false;
            const auto youngest = std::size_t(base) - VerifiedFamilyReader::leftSupport;
            const auto oldest = std::size_t(base) + VerifiedFamilyReader::rightSupport;
            if (!observation.successfulReads) observation.minimumTapAge = youngest;
            else observation.minimumTapAge = std::min(observation.minimumTapAge, youngest);
            observation.maximumTapAge = std::max(observation.maximumTapAge, oldest);
            ++observation.successfulReads;
            ++diagnostics.successfulReads;
            return true;
        };
        observation.residual = dsp_lab::runtime::experimental::comparePeriodResiduals<verifiedFamilyPairCount_>(
            read, verifiedFamilyReferenceAges_.data(), verifiedFamilyPairCount_,
            observation.derivedShortPeriodSamples, y.periodSamples, observation.maximumReadableAge);
        const auto& score = observation.residual;
        if (!score.usable() || !std::isfinite(score.referenceEnergy) ||
            !std::isfinite(score.normalizedShort) || !std::isfinite(score.normalizedLong)) {
            refuse(VerifiedFamilyGuardDisposition::refusedScorer, diagnostics.refusedScorerPublications);
            return;
        }
        // Same existing1e-5 analysis silence floor, measured on these32 common
        // reference samples. This is not a fitted gain or calibrated probability.
        if (!(score.referenceEnergy > verifiedFamilyMinimumReferenceEnergy())) {
            refuse(VerifiedFamilyGuardDisposition::refusedReferenceEnergy, diagnostics.refusedReferenceEnergyPublications);
            return;
        }
        // Fixed prospective VoxShift policy.1e-6 is an engineering evidence
        // floor, NOT a mathematical interpolation/period-error certificate.
        if (!(score.normalizedShort > verifiedFamilyMinimumNormalizedShort() &&
            score.normalizedShort > verifiedFamilyScoreFactor() * score.normalizedLong)) {
#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK
            auto& extra = nestedFamilyRecheckObservation_;
            auto& extraCounts = nestedFamilyRecheckDiagnostics_;
            extra.attempted = true;
            extra.samplesSeen = result_.samplesSeen;
            ++extraCounts.attempts;
            // Separate counters preserve original32-score/read observations.
            // No padded history or independently extended readiness is allowed.
            const auto readExtra = [&](double age, double& output) noexcept -> bool {
                ++extra.readRequests;
                ++extraCounts.readRequests;
                if (!std::isfinite(age)) return false;
                const double base = std::floor(age);
                if (base < double(VerifiedFamilyReader::leftSupport + 1) ||
                    base + double(VerifiedFamilyReader::rightSupport) > double(observation.writtenHistorySamples))
                    return false;
                if (!verifiedFamilyReader_.readHistory(verifiedFamilyHistory_,
                        verifiedFamilyHistory_.capacity(), age, output)) return false;
                ++extra.successfulReads;
                ++extraCounts.successfulReads;
                return true;
            };
            extra.residual = dsp_lab::runtime::experimental::comparePeriodResiduals<63>(
                readExtra, nestedFamilyReferenceAges_.data(), nestedFamilyReferenceAges_.size(),
                observation.derivedShortPeriodSamples, y.periodSamples, observation.maximumReadableAge);
            const auto& dense = extra.residual;
            if (!dense.usable()) ++extraCounts.refused;
            // Same1e-5 RMS floor, scaled by the actual reference-pair count.
            // The1e-6 score floor and factor4 are unchanged prospective policy.
            if (dense.usable() && dense.referenceEnergy > 63. * 1.e-10 &&
                dense.normalizedShort > verifiedFamilyMinimumNormalizedShort() &&
                dense.normalizedShort > verifiedFamilyScoreFactor() * dense.normalizedLong) {
                extra.rescued = true;
                ++extraCounts.rescued;
                observation.disposition = VerifiedFamilyGuardDisposition::accepted;
                ++diagnostics.acceptedPublications;
                return;
            }
            ++extraCounts.retainedVeto;
#endif
            observation.disposition = VerifiedFamilyGuardDisposition::vetoedResidual;
            ++diagnostics.vetoedPublications;
            restoreEarliest();
            return;
        }
        observation.disposition = VerifiedFamilyGuardDisposition::accepted;
        ++diagnostics.acceptedPublications;
    }
#endif

    void selectFullCurve() noexcept {
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
        verifiedFamilyGuardObservation_ = {};
#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK
        nestedFamilyRecheckObservation_ = {};
#endif
        verifiedFamilyGuardObservation_.publication = true;
        verifiedFamilyGuardObservation_.samplesSeen = result_.samplesSeen;
        verifiedFamilyGuardObservation_.estimateSample = result_.fullRange.estimateSample;
#endif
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
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
        const auto earliest75 = y;
        const auto earliest75Lag = result_.yinSelectedLag;
#endif
#if VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION
        const auto before71 = harmonicDistinctivenessDiagnostics_;
#endif
#if VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS
        applyHarmonicDistinctiveness(first, last);
#endif
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
        const auto proposed71Lag = result_.yinSelectedLag;
#endif
#if VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION
        applyRefinedHarmonicExtension(first, last, before71);
#endif
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
        applyVerifiedFamilyGuard(earliest75, earliest75Lag, proposed71Lag);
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
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
    static constexpr std::size_t verifiedFamilyPairCount_ = 32;
    using VerifiedFamilyReader = dsp_lab::runtime::WindowedSincReader<double, 16, 256>;
    dsp_lab::runtime::DelayLine<double> verifiedFamilyHistory_{0.};
    VerifiedFamilyReader verifiedFamilyReader_;
    std::array<double, verifiedFamilyPairCount_> verifiedFamilyReferenceAges_{};
    VerifiedFamilyGuardDiagnostics verifiedFamilyGuardDiagnostics_{};
    VerifiedFamilyGuardObservation verifiedFamilyGuardObservation_{};
#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK
    std::array<double, 63> nestedFamilyReferenceAges_{};
    NestedFamilyRecheckObservation nestedFamilyRecheckObservation_{};
    NestedFamilyRecheckDiagnostics nestedFamilyRecheckDiagnostics_{};
#endif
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
