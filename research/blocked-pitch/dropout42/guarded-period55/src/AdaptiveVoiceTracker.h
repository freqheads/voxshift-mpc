// VoxShift adaptive analysis policy experiment. SPDX-License-Identifier: MIT
#pragma once
#include "VoxShiftRuntimePolicy.h"
#include <dsp_lab/runtime_period_hints.hpp>
#include <dsp_lab/runtime_pitch.hpp>
#include <dsp_lab/runtime_parabolic_minimum.hpp>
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

// Default-off guarded full-range-YIN/crossing period-support experiment; legacy confirmation unchanged.
#ifndef VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55
#define VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55 0
#endif
#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55 != 0 && VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55 != 1
#error Guarded_period_admission55_requires_0_or_1
#endif
#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER
#error Guarded_period_admission55_requires_synchronous_runtime3_backend6
#endif
#if !defined(DSP_LAB_PERIOD_SHAPE_QUERY_V1) || DSP_LAB_PERIOD_SHAPE_QUERY_V1 != 1
#error Guarded_period_admission55_requires_the_reviewed_DSP_Lab_query_no_local_fallback
#endif
#endif

namespace vox {

enum class VoicePitchSource { none, crossingProvisional, fullRangeYin
#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55
    , guardedPeriodSupport55
#endif
};
enum class VoiceYinSelection { firstThreshold, earliestNearGlobalMinimum, earliestNearRefinedGlobalMinimum };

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
#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55
    AdaptivePitchEvidence guardedPeriod55{};
    dsp_lab::runtime::PeriodShapeEvidence guardedPeriod55Statistics{};
    std::size_t guardedPeriod55Queries = 0;
    std::uint64_t guardedPeriod55YinEvidenceSample = 0, guardedPeriod55CrossingEvidenceSample = 0;
    double guardedPeriod55CrossingPeriodSamples = 0.;
#endif
    dsp_lab::runtime::CrossingPeriodResult crossings{};
    dsp_lab::runtime::RollingYinResult fullRange{};
    // Original first-threshold estimate above is preserved. This separate
    // result records the declared VoxShift curve selection, with the SAME
    // complete history, estimate clock, RMS and curve. It is not a new tracker.
    dsp_lab::runtime::RollingYinResult fullRangeSelection{};
    double yinGlobalMinimum = std::numeric_limits<double>::quiet_NaN();
    // Eligible ranking minimum for the explicit refined policy; raw fallbacks count.
    double yinRefinedGlobalMinimum = std::numeric_limits<double>::quiet_NaN();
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
#if defined(VOXSHIFT_REALTIME_TEST_ACCESS) && VOXSHIFT_REALTIME_TEST_ACCESS
    friend struct AdaptiveVoiceTrackerTestAccess;
#endif
public:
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
             settings.yinSelection != VoiceYinSelection::earliestNearGlobalMinimum &&
             settings.yinSelection != VoiceYinSelection::earliestNearRefinedGlobalMinimum))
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
#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55
        guardedPeriod55YinCadence_ = y.estimateCadence;
        guardedPeriod55MaxPairs_ = std::size_t(std::ceil(settings.sampleRate / 65.));
#endif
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
        crossings_.reset(); fullRange_.reset();
#if VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR
        negativeDifferenceRepairStatistics_ = {};
#endif
        result_ = {}; previousYinHz_ = 0.; stable_ = 0;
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
#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55
        result_.guardedPeriod55Queries = 0;
        const bool freshYin55 = result_.fullRange.updated && y.updated &&
            result_.fullRange.estimateSample == result_.samplesSeen &&
            y.estimateSample == result_.samplesSeen;
        const bool freshCrossing55 = c.updated && c.crossingDetected && c.samplesSeen == result_.samplesSeen;
        const auto clear55 = [this]() noexcept {
            result_.guardedPeriod55 = {};
            result_.guardedPeriod55Statistics = {};
            result_.guardedPeriod55YinEvidenceSample = result_.guardedPeriod55CrossingEvidenceSample = 0;
            result_.guardedPeriod55CrossingPeriodSamples = 0.;
        };
        const bool corroborated55 = guardedYin55Ready();
        if (!corroborated55) clear55();
        else if (c.updated || freshYin55) {
            clear55();
            // A new query is triggered only by an actual fresh observation.
            // Full-range selected YIN chooses the period; shape never ranks F0.
            if (freshCrossing55 || freshYin55) {
                for (std::size_t i = 0; i < c.candidateCount; ++i) {
                    const auto& candidate = c.candidates[i];
                    if (!candidate.crossingSupported ||
                        candidate.crossingConfidence < settings_.minimumCrossingConsistency ||
                        candidate.frequencyHz < 65. || candidate.frequencyHz > 1000. ||
                        crossingEvidenceSample_ > result_.samplesSeen ||
                        double(result_.samplesSeen - crossingEvidenceSample_) >= candidate.periodSamples ||
                        !close(candidate.frequencyHz, y.frequencyHz)) continue;
                    // Integer multiples1..8 are more than35c apart: at most one
                    // can agree. Query once at the actual selected YIN period.
                    ++result_.guardedPeriod55Queries;
                    const auto shape = crossings_.periodShapeEvidence(y.periodSamples, guardedPeriod55MaxPairs_);
                    if (shape.available && shape.newestRms > 1.e-5 && shape.delayedRms > 1.e-5 &&
                        shape.correlation >= 1. - settings_.maximumWaveformDifference) {
                        auto evidence = crossingView(candidate);
                        evidence.source = VoicePitchSource::guardedPeriodSupport55;
                        evidence.frequencyHz = y.frequencyHz; evidence.periodSamples = y.periodSamples;
                        evidence.yinConfidence = 0.; // Separate period route; legacy confirmation unchanged.
                        evidence.waveformAgreement = shape.correlation;
                        evidence.evidenceSample = result_.samplesSeen; evidence.evidenceAgeSamples = 0;
                        evidence.waveformRequiredHistorySamples = shape.requiredHistorySamples;
                        const auto crossingAge = std::size_t(result_.samplesSeen - crossingEvidenceSample_);
                        const auto yinAge = std::size_t(result_.samplesSeen - y.estimateSample);
                        evidence.totalRequiredHistorySamples = std::max({shape.requiredHistorySamples,
                            evidence.crossingHistorySamples + crossingAge, fullRange_.requiredHistorySamples() + yinAge});
                        evidence.supportNewestAgeSamples = 0.;
                        evidence.supportOldestAgeSamples = double(evidence.totalRequiredHistorySamples - 1);
                        evidence.integerMultipleAmbiguity = true; evidence.lowerFundamentalUnexcluded = true;
                        result_.guardedPeriod55 = evidence; result_.guardedPeriod55Statistics = shape;
                        result_.guardedPeriod55YinEvidenceSample = y.estimateSample;
                        result_.guardedPeriod55CrossingEvidenceSample = crossingEvidenceSample_;
                        result_.guardedPeriod55CrossingPeriodSamples = candidate.periodSamples;
                    }
                    break;
                }
            }
        }
        auto& supported55 = result_.guardedPeriod55;
        if (supported55.available) {
            if (result_.samplesSeen < supported55.evidenceSample ||
                result_.samplesSeen < result_.guardedPeriod55YinEvidenceSample ||
                result_.samplesSeen < result_.guardedPeriod55CrossingEvidenceSample ||
                double(result_.samplesSeen - supported55.evidenceSample) >= supported55.periodSamples ||
                result_.samplesSeen - result_.guardedPeriod55YinEvidenceSample >= guardedPeriod55YinCadence_ ||
                double(result_.samplesSeen - result_.guardedPeriod55CrossingEvidenceSample) >= result_.guardedPeriod55CrossingPeriodSamples) clear55();
            else {
                supported55.evidenceAgeSamples = result_.samplesSeen - supported55.evidenceSample;
                supported55.supportNewestAgeSamples = double(supported55.evidenceAgeSamples);
                supported55.supportOldestAgeSamples = double(supported55.totalRequiredHistorySamples - 1) + supported55.supportNewestAgeSamples;
            }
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
    // Consumer-only ranking policy. Generic fitting stays in DSP Lab; the
    // returned offset never replaces the existing selected-period arithmetic.
    double refinedTroughRankingScore(std::size_t lag, double a, double b, double c) const noexcept {
        // Finite-negative backend drift retains its old raw-score semantics.
        // The generic helper deliberately declares a negative center invalid.
        if (b < 0.) return b;
        const auto fit = dsp_lab::runtime::experimental::refineParabolicMinimum3Point(
            a, b, c, -.5, .5);
        if (!fit.refined()) return b;
        const double period = double(lag) + fit.offset;
        // A score for an out-of-range period would not describe the period
        // actually returned by the old final clamp. Exact comparison, no epsilon.
        if (std::clamp(period, settings_.sampleRate / 1000., settings_.sampleRate / 65.) != period) return b;
        return fit.value;
    }
    // The getter is used immediately and never retained. It permits finite
    // policy-unit curves without altering the tracker/backend or its clocks.
    template<class CurveAtLag>
    void selectRefinedFullCurve(std::size_t first, std::size_t last, CurveAtLag&& curveAtLag) noexcept {
        auto& y = result_.fullRangeSelection;
        double minimum = std::numeric_limits<double>::infinity();
        double previous = curveAtLag(first - 1);
        double current = curveAtLag(first);
        for (std::size_t lag = first; lag <= last; ++lag) {
            const double a = previous;
            const double b = current;
            const double c = curveAtLag(lag + 1);
            previous = b;
            current = c;
            const bool trough = (lag == first || b <= a) && (lag == last || b < c);
            if (!trough || 1. - b < settings_.minimumYinConfidence) continue;
            minimum = std::min(minimum, refinedTroughRankingScore(lag, a, b, c));
        }
        if (!std::isfinite(minimum)) return;
        result_.yinRefinedGlobalMinimum = minimum;
        previous = curveAtLag(first - 1);
        current = curveAtLag(first);
        for (std::size_t lag = first; lag <= last; ++lag) {
            const double a = previous;
            const double b = current;
            const double c = curveAtLag(lag + 1);
            previous = b;
            current = c;
            const bool trough = (lag == first || b <= a) && (lag == last || b < c);
            if (!trough || 1. - b < settings_.minimumYinConfidence) continue;
            const double score = refinedTroughRankingScore(lag, a, b, c);
            if (score > minimum + settings_.yinGlobalMinimumAbsoluteGap) continue;
            ++result_.yinNearMinimumTroughs;
            if (y.voiced) continue; // Earliest qualifying period wins; count all alternatives.
            const double denominator = a - 2. * b + c;
            const double displacement = denominator > 0.
                ? std::clamp(.5 * (a - c) / denominator, -.5, .5) : 0.;
            y.periodSamples = std::clamp(double(lag) + displacement,
                settings_.sampleRate / 1000., settings_.sampleRate / 65.);
            y.frequencyHz = settings_.sampleRate / y.periodSamples;
            y.confidence = std::clamp(1. - b, 0., 1.);
            y.voiced = true;
            result_.yinSelectedLag = lag;
        }
    }
    void selectFullCurve() noexcept {
        auto& y = result_.fullRangeSelection;
        y = result_.fullRange;
        result_.yinSelectedLag = result_.yinNearMinimumTroughs = 0;
        result_.yinGlobalMinimum = std::numeric_limits<double>::quiet_NaN();
        result_.yinRefinedGlobalMinimum = std::numeric_limits<double>::quiet_NaN();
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
        if (settings_.yinSelection == VoiceYinSelection::earliestNearRefinedGlobalMinimum) {
            selectRefinedFullCurve(first, last, [this](std::size_t lag) noexcept {
                return fullRange_.normalizedDifferenceAtLag(lag);
            });
            return;
        }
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
            const double displacement = denominator > 0.
                ? std::clamp(.5 * (a - c) / denominator, -.5, .5) : 0.;
            y.periodSamples = std::clamp(double(lag) + displacement,
                settings_.sampleRate / 1000., settings_.sampleRate / 65.);
            y.frequencyHz = settings_.sampleRate / y.periodSamples;
            y.confidence = std::clamp(1. - b, 0., 1.);
            y.voiced = true;
            result_.yinSelectedLag = lag;
        }
    }
#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55
    // Full-range history and ordinary confidence are prerequisites. Cached
    // publications retain their exact source identity for less than one cadence.
    bool guardedYin55Ready() const noexcept {
        const auto& raw = result_.fullRange;
        const auto& selected = result_.fullRangeSelection;
        if (!raw.ready || !raw.voiced || !selected.ready || !selected.voiced ||
            !(raw.rms > 1.e-5) || !(selected.rms > 1.e-5) ||
            !(raw.confidence >= settings_.minimumYinConfidence) ||
            !(selected.confidence >= settings_.minimumYinConfidence) ||
            raw.samplesSeen != result_.samplesSeen || selected.samplesSeen != result_.samplesSeen ||
            !raw.estimateSample || raw.estimateSample != selected.estimateSample ||
            raw.estimateSample > result_.samplesSeen ||
            result_.samplesSeen - raw.estimateSample >= guardedPeriod55YinCadence_ ||
            raw.estimateSample < fullRange_.requiredHistorySamples() ||
            !std::isfinite(result_.yinGlobalMinimum) || result_.yinGlobalMinimum < 0. ||
            !(1. - result_.yinGlobalMinimum >= settings_.minimumYinConfidence) ||
            !std::isfinite(raw.frequencyHz) || !std::isfinite(selected.frequencyHz) ||
            raw.frequencyHz < 65. || raw.frequencyHz > 1000. ||
            selected.frequencyHz < 110. || selected.frequencyHz > 1000. ||
            !close(raw.frequencyHz, selected.frequencyHz)) return false;
        const auto lag = result_.yinSelectedLag;
        if (lag < fullRange_.minimumLag() || lag > fullRange_.maximumLag()) return false;
        const double center = fullRange_.normalizedDifferenceAtLag(lag);
        return std::isfinite(center) && center >= 0. &&
            center <= result_.yinGlobalMinimum + settings_.yinGlobalMinimumAbsoluteGap &&
            1. - center >= settings_.minimumYinConfidence;
    }
#endif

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
#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55
    std::size_t guardedPeriod55YinCadence_ = 1, guardedPeriod55MaxPairs_ = 1;
#endif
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
    AdaptiveVoiceResult result_{};
    std::size_t window_ = 0, stable_ = 0;
    std::uint64_t crossingEvidenceSample_ = 0;
    double previousYinHz_ = 0.;
    bool prepared_ = false;
};
} // namespace vox
