// VoxShift causal cycle-spectrum research composition. SPDX-License-Identifier: MIT
#pragma once
#include "VoxShiftRuntimePolicy.h"
#include "VoiceEngine.h" // Controls only; no legacy Engine is constructed.
#include "CycleEnvelopePolicy.h"
#include "CycleTransformPolicy.h"
#include "CyclePhasePolicy.h"
#include "CycleResidualPhasePolicy.h"
#include "AdaptiveVoiceTracker.h"
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6
#error Hybrid_analysis_requires_profile3_and_blocked_pitch_backend6
#endif
#if VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR
#error Hybrid_analysis_negative_difference_repair_is_not_qualified
#endif
#include "HybridVoiceTracker.h"
#endif
#include "VoiceAnalysisReference.h"
#include <dsp_lab/runtime_pitch.hpp>
#include <dsp_lab/runtime_delay.hpp>
#include <dsp_lab/runtime_fft.hpp>
#include <dsp_lab/runtime_resampling.hpp>
#include <dsp_lab/runtime_filters.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <dsp_lab/runtime_smoothing.hpp>
#include <array>
#include <algorithm>
#include <cmath>
#include <complex>
#include <cstdint>
#include <stdexcept>

// SOURCE-ONLY handoff48 causal intervention; absent from normal builds.
// A confirmed synthetic APPLIED target is not tracker evidence or a gate bypass.
#ifndef VOXSHIFT_TEST_APPLIED_PITCH48
#define VOXSHIFT_TEST_APPLIED_PITCH48 0
#endif
#if VOXSHIFT_TEST_APPLIED_PITCH48 != 0 && VOXSHIFT_TEST_APPLIED_PITCH48 != 1
#error VOXSHIFT_TEST_APPLIED_PITCH48_requires_0_or_1
#endif
#if VOXSHIFT_TEST_APPLIED_PITCH48
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || !VOXSHIFT_REALTIME_TEST_ACCESS
#error Applied_pitch48_requires_explicit_realtime_test_access
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER
#error Applied_pitch48_requires_profile3_backend6_without_hybrid_worker
#endif
#endif

// SOURCE-ONLY capture-representation50 counterfactual, absent by default.
#ifndef VOXSHIFT_TEST_CAPTURE_REPRESENTATION50
#define VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 0
#endif
#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 != 0 && VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 != 1
#error VOXSHIFT_TEST_CAPTURE_REPRESENTATION50_requires_0_or_1
#endif
#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || !VOXSHIFT_REALTIME_TEST_ACCESS
#error Capture_representation50_requires_explicit_realtime_test_access
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER
#error Capture_representation50_requires_profile3_backend6_without_hybrid_worker
#endif
#endif
// SOURCE-ONLY source-clock51 increment to capture-representation50.
#ifndef VOXSHIFT_TEST_SOURCE_CLOCK51
#define VOXSHIFT_TEST_SOURCE_CLOCK51 0
#endif
#if VOXSHIFT_TEST_SOURCE_CLOCK51 != 0 && VOXSHIFT_TEST_SOURCE_CLOCK51 != 1
#error VOXSHIFT_TEST_SOURCE_CLOCK51_requires_0_or_1
#endif
#if VOXSHIFT_TEST_SOURCE_CLOCK51
#if !VOXSHIFT_TEST_CAPTURE_REPRESENTATION50
#error Source_clock51_requires_capture_representation50_1
#endif
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || !VOXSHIFT_REALTIME_TEST_ACCESS
#error Source_clock51_requires_explicit_realtime_test_access
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER
#error Source_clock51_requires_profile3_backend6_without_hybrid_worker
#endif
#endif

// SOURCE-ONLY integrated55: capture50/source51 + released53 + physical54 clocks.
#ifndef VOXSHIFT_TEST_INTEGRATED_PHASE55
#define VOXSHIFT_TEST_INTEGRATED_PHASE55 0
#endif
#ifndef VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
#define VOXSHIFT_OBSERVE_INTEGRATED_PHASE55 0
#endif
#if VOXSHIFT_TEST_INTEGRATED_PHASE55 != 0 && VOXSHIFT_TEST_INTEGRATED_PHASE55 != 1
#error Integrated_phase55_requires_0_or_1
#endif
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55 != 0 && VOXSHIFT_OBSERVE_INTEGRATED_PHASE55 != 1
#error Integrated_phase55_observation_requires_0_or_1
#endif
#if VOXSHIFT_TEST_INTEGRATED_PHASE55 && (!VOXSHIFT_TEST_PHYSICAL_PHASE54 || !VOXSHIFT_OBSERVE_PHYSICAL_PHASE54 || !VOXSHIFT_OBSERVE_INTEGRATED_PHASE55)
#error Integrated_phase55_requires_physical54_clocks_and_observation
#endif
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55 && (!VOXSHIFT_TEST_PHYSICAL_PHASE54 || !VOXSHIFT_OBSERVE_PHYSICAL_PHASE54)
#error Integrated_phase55_observation_requires_physical54_clocks_and_observation
#endif
// SOURCE-ONLY physical-phase54 increment to capture50 + source51.
#ifndef VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
#define VOXSHIFT_OBSERVE_PHYSICAL_PHASE54 0
#endif
#ifndef VOXSHIFT_TEST_PHYSICAL_PHASE54
#define VOXSHIFT_TEST_PHYSICAL_PHASE54 0
#endif
#if (VOXSHIFT_OBSERVE_PHYSICAL_PHASE54 != 0 && VOXSHIFT_OBSERVE_PHYSICAL_PHASE54 != 1) || (VOXSHIFT_TEST_PHYSICAL_PHASE54 != 0 && VOXSHIFT_TEST_PHYSICAL_PHASE54 != 1)
#error Physical_phase54_flags_require_0_or_1
#endif
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54 || VOXSHIFT_TEST_PHYSICAL_PHASE54
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || !VOXSHIFT_REALTIME_TEST_ACCESS || !VOXSHIFT_TEST_APPLIED_PITCH48
#error Physical_phase54_requires_explicit_test_access_and_applied48_views
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER
#error Physical_phase54_requires_profile3_backend6_without_hybrid
#endif
#if !VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 || !VOXSHIFT_TEST_SOURCE_CLOCK51
#error Physical_phase54_requires_capture50_and_source51
#endif
#if VOXSHIFT_TEST_TARGET_CLOCK49 || VOXSHIFT_TEST_FRESH_ENTRY52 || VOXSHIFT_TEST_RELEASED_ENTRY53 || VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54
#error Physical_phase54_is_separate_from_other_clock_entry_and_source_oracles
#endif
#include "PhysicalPhaseBirth55.h"
#endif
#if VOXSHIFT_TEST_PHYSICAL_PHASE54 && !VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
#error Physical_phase54_requires_its_actual_coefficient_observation_cache
#endif

// Read-only test instrumentation is present in both derivative roles. Original
// header0955 has no marker, so its observer reports these fields unavailable.
#if defined(VOXSHIFT_REALTIME_TEST_ACCESS) && VOXSHIFT_REALTIME_TEST_ACCESS
#define VOXSHIFT_CAPTURE_STAGE50_AVAILABLE 1
#else
#define VOXSHIFT_CAPTURE_STAGE50_AVAILABLE 0
#endif

// Setup-only heap scratch is an explicit first-trial research selection.
// The shared API owns staging; zero retains every established prepare call.
#ifndef VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP
#define VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP 0
#endif
#if VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP != 0 && VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP != 1
#error VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP && (VOXSHIFT_RUNTIME_PROFILE != 3 || \
    VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER || \
    !defined(VOXSHIFT_STUDIO_RENDERER) || VOXSHIFT_STUDIO_RENDERER || \
    !defined(VOXSHIFT_GUIDED_STEREO_RENDERER) || VOXSHIFT_GUIDED_STEREO_RENDERER)
#error Heap_staged_setup_first_trial_requires_common_rolling_profile3_backend6_nohybrid
#endif

// Optional exact reuse of bit-identical pure control-ratio calculations.
#ifndef VOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO
#define VOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO 0
#endif
#if VOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO < 0 || VOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO > 2
#error Control_ratio_memo_requires_0_1_or_2
#endif
#if VOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO
#if VOXSHIFT_RUNTIME_PROFILE != 3
#error Control_ratio_memo_requires_profile3
#endif
#if defined(__FAST_MATH__) || (defined(__FINITE_MATH_ONLY__) && __FINITE_MATH_ONLY__)
#error Control_ratio_memo_requires_no_fast_math_or_finite_only
#endif
#include <dsp_lab/runtime_exact_unary_cache.hpp>
#endif

// Optional capture-only elision of outer metadata used exclusively by R4.
// Studio/profile0 and the R4 loop retain their established source path.
#ifndef VOXSHIFT_RESEARCH_SKIP_NON_R4_METADATA
#define VOXSHIFT_RESEARCH_SKIP_NON_R4_METADATA 0
#endif
#if VOXSHIFT_RESEARCH_SKIP_NON_R4_METADATA != 0 && VOXSHIFT_RESEARCH_SKIP_NON_R4_METADATA != 1
#error VOXSHIFT_RESEARCH_SKIP_NON_R4_METADATA_requires_0_or_1
#endif

// Functional scheduling experiment: a nonzero interval already bounds model
// age. Avoid extra early crossing captures between those interval deadlines.
#ifndef VOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY
#define VOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY 0
#endif
#if VOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY != 0 && VOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY != 1
#error VOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY_requires_0_or_1
#endif

#ifndef VOXSHIFT_RESEARCH_CACHED_READ_SESSION
#define VOXSHIFT_RESEARCH_CACHED_READ_SESSION 0
#endif

// Composition-only elision of the caller's duplicate floor/support guard.
// Both cache hits and complete original fallback retain their own checked
// geometry. The source histories and historyCapacity_ share one setup value.
#ifndef VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY
#define VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY 0
#endif
#if VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY != 0 && VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY != 1
#error VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY && (VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_CACHED_READ_SESSION != 1)
#error Cache_owned_geometry_requires_profile3_and_cached_read_session_1
#endif
// Worker068 qualification scope: ordinary cache0 or selected Estrin power2.
// Both expose identical support and retain shared finite/token/frame/epoch checks.
#if VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY && defined(VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION) && VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION != 0 && VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION != 2
#error Cache_owned_geometry_power_cache_combination_requires_separate_qualification
#endif

#ifndef VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS
#define VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS 0
#endif

#ifndef VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT
#define VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT 0
#endif
#if VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT && VOXSHIFT_RUNTIME_PROFILE != 0
#include <dsp_lab/runtime_binary_scale_product.hpp>
#endif

#ifndef VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC
#define VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC 0
#endif
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC && VOXSHIFT_RUNTIME_PROFILE != 0
#include <dsp_lab/runtime_certified_periodic.hpp>
#endif
#if VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS != 0 && VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS != 1
#error VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS && (VOXSHIFT_RUNTIME_PROFILE == 0 || VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC)
#error Settled_generation_reads_require_nonzero_runtime_profile_and_ordinary_periodic_tables
#endif

#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 && (VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC || VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS)
#error Capture_representation50_requires_certified_periodic0_and_settled_generation_reads0
#endif

#if VOXSHIFT_TEST_SOURCE_CLOCK51 && (VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC || VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS)
#error Source_clock51_requires_certified_periodic0_and_settled_generation_reads0
#endif
#if (VOXSHIFT_OBSERVE_PHYSICAL_PHASE54 || VOXSHIFT_TEST_PHYSICAL_PHASE54) && (VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC || VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS)
#error Physical_phase54_requires_ordinary_periodic_storage_and_generation_reads
#endif

namespace vox {
// Setup-only experimental policy. prepare() copies this value; changing the
// caller's value after preparation never changes an audio-thread policy.
struct RealtimeSettings {
    double maxCaptureIntervalMs=0.; // Zero keeps phase-crossing capture only.
    double modelGainTimeSeconds=.00015;
    double minimumPitchWindowPeriods=0.; // Zero preserves R4's fixed window.
    double maximumFormantSemitones=12.; // 24 restores legacy hidden targets.
    CycleEnvelopeProfile envelopeProfile=CycleEnvelopeProfile::r4SignificantLines;
    CycleTransformMode cycleTransformMode=CycleTransformMode::fixed2048;
    bool stabilizeTargetPhase=false;
    // Setup-only source-C1 residual experiment; meaningful only with the
    // target-phase option. False retains its established audible-target lock.
    bool scaleSourcePhaseResiduals=false;
    bool initializePitchFromFirstEstimate=false;
    bool invalidateModelOnUnvoiced=false;
    bool adaptivePitchAnalysis=false;
    bool allowProvisionalPitch=false; // Explicit permission; not octave certainty.
    bool preferStableYinOnCrossingConflict=false; // Keep contrary evidence visible.
    VoiceAnalysisReferencePolicy analysisReference=VoiceAnalysisReferencePolicy::legacyMid;
    // Zero retains the historical research renderer. Positive values gate
    // rendering on confirmed full-range evidence, without narrowing analysis.
    double minimumRenderPitchHz=0.;
};
struct RealtimeRenderRoute {
    double minimumPitchHz=0.,evidenceHz=0.,wetWeight=0.;
    bool confirmed=false,eligible=false,active=false;
};
struct RealtimeStems {
    // Current output time, with no output ring. Wet stems precede Drive, Mix,
    // Output andBypass. Their sum is wet; output is the actual final signal.
    float periodicL=0,periodicR=0,innovationL=0,innovationR=0;
    float wetL=0,wetR=0,dryL=0,dryR=0,outputL=0,outputR=0;
};
struct RealtimeObservation {
    std::uint64_t samples=0,modelUpdates=0,modelFailures=0,pitchUpdates=0;
    std::uint64_t voicedSamples=0,unmodelledSamples=0,templateUpdates=0;
    std::uint64_t futureReadAttempts=0,staleReadAttempts=0,filterFailures=0;
    // LPC fields remain present for the detached development observer. R3 has
    // no LPC model, so order/window/alpha/warp and prediction errors are zero.
    double sourceHz=0,confidence=0,pitchRatio=1,formantRatio=1,warp=0,analysisAlpha=0;
    double templateAgeSamples=0,maximumTemplateAgeSamples=0,coefficientAgeSamples=0;
    double analysisWindowEvidenceAgeSamples=0;
    double periodicExcitationL=0,periodicExcitationR=0,innovationExcitationL=0,innovationExcitationR=0;
    double analysisModelErrorL=0,analysisModelErrorR=0,modelGainL=1,modelGainR=1;
    std::uint64_t tableGeneration=0,targetTableUpdates=0;
    std::uint64_t targetPhaseAlignments=0,targetPhaseUnqualified=0;
    // Detached phase diagnostics; no changes to existing age/pitch evidence.
    // Qualified describes the last accepted capture, not true-F0/unwrap proof.
    CycleResidualPhasePolicy::Status sourcePhaseStatus=CycleResidualPhasePolicy::Status::unseeded;
    CyclePhasePolicy::StereoC1 sourcePhaseC1{}; // ORIGINAL pre-target FFT C1/peaks.
    std::uint64_t sourcePhaseSeeds=0,sourcePhaseAdvances=0,sourcePhaseReseeds=0;
    std::uint64_t sourcePhaseFailures=0,sourcePhaseFallbacks=0,sourcePhaseTargetFailures=0;
    std::uint64_t sourcePhaseGapFailures=0,sourcePhaseIncrementFailures=0,sourcePhaseClockFailures=0;
    std::uint64_t sourcePhaseMissingFundamental=0,sourcePhaseIncoherent=0;
    std::uint64_t sourcePhaseUnvoicedBreaks=0,sourcePhaseCappedSamples=0;
    std::uint64_t sourcePhaseCaptureSample=0,sourcePhaseIntervalSamples=0;
    double sourcePhaseOffset=0,sourcePhaseTargetOffset=0,sourcePhaseLogicalKappaCycles=0;
    double sourcePhaseDeltaBetaCycles=0,sourcePhaseIntervalMeanScale=0,sourcePhaseCoherence=0;
    unsigned sourcePhaseContributingChannels=0;
    bool sourcePhaseEnabled=false,sourcePhaseQualified=false,sourcePhaseRecoveryRequired=false;
    bool sourcePhaseTargetQualified=false,sourcePhaseClockUncapped=true;
    double sourceTableAgeSamples=0,targetTableAgeSamples=0,controlTableAgeSamples=0;
    double sourceSupportOldestAgeSamples=0,sourceSupportNewestAgeSamples=0,tableBlendWeight=1;
    // Pitch-detector evidence has a different history from the audible cycle
    // model. These fields never replace sourceSupport/analysisWindow ages.
    VoicePitchSource pitchSource=VoicePitchSource::none;
    std::uint64_t pitchEvidenceAgeSamples=0;
    double pitchEvidenceOldestAgeSamples=0,pitchEvidenceNewestAgeSamples=0;
    double pitchYinConfidence=0,pitchCrossingConsistency=0,pitchWaveformAgreement=0;
    bool pitchProvisional=false,pitchIntegerMultipleAmbiguity=false,pitchLowerFundamentalUnexcluded=false;
    bool pitchProvisionalAvailable=false,pitchConfirmedAvailable=false,pitchCrossingYinConflict=false;
    bool pitchConfirmedDespiteCrossingConflict=false;
    std::uint64_t pitchConflictOverrides=0; // Selected evidence publications, not samples.
    VoiceAnalysisReferenceChannel analysisReferenceChannel=VoiceAnalysisReferenceChannel::none;
    std::uint64_t analysisReferenceSwitches=0,analysisReferenceInvalidFrames=0;
    bool pitchReady=false,voiced=false,modelValid=false,templateValid=false;
    int latencySamples=0,modelOrder=0,modelWindow=0,pitchWindow=512,phaseTableSize=2048;
};

// Current-source-sample optional guidance, owned by the caller. No audio is
// queued. Valid only for matching 0-based sampleIndex and sampleRate; stale,
// future and mismatched-rate packets are counted and ignored. Common guidance
// is selected until local CONFIRMED evidence establishes a distinct source.
// Matching remains<=2cents.>=100centdisagreement selects local immediately;
// closer disagreement must persist one full-range required-history horizon.
// The latter is unresolved acquisition, never a declaration of equal pitches.
// Local provisional uncertainty never creates asynchronous coherent carriers.
// Canonical FFT-free attempt clock. A due event has complete past sinc support;
// it reserves a transaction opportunity, not a promise that model building succeeds.
struct RealtimeCaptureAttempt {
    std::uint64_t serial=0,intervalSamples=0;
    unsigned blendSamples=1;
    bool due=false;
};
struct RealtimeCaptureScheduleObservation {
    std::uint64_t attempts=0,commits=0,missedBusy=0,failures=0,lastSerial=0,lastCaptureSample=0;
    int blendPosition=0,blendLength=1;
};
struct RealtimePitchGuidance {
    std::uint64_t sampleIndex=0,resetEpoch=0;
    double sampleRate=0,sourceHz=220,inputPhase=0,outputPhase=0;
    dsp_lab::runtime::RollingYinResult estimate{};
    RealtimeObservation observation{};
    RealtimeCaptureAttempt capture{};
    bool valid=false,crossing=false;
};

// R4 is VOICED feasibility, not a qualified Studio replacement. There is no
// audio/output queue. Past-cycle FFTs model waveform material; they
// are not an STFT audio queue. Current innovation is deliberately full-band and
// currently unshifted: unvoiced Formant still needs an independently qualified
// causal policy before this renderer can be promoted. Innovation-only response
// cannot demonstrate successfully transformed low-latency wet audio.
class RealtimeEngine {
#if defined(VOXSHIFT_REALTIME_TEST_ACCESS) && VOXSHIFT_REALTIME_TEST_ACCESS
    // Test-only state access: no fault hook, branch or storage in normal builds.
    friend struct RealtimeEngineTestAccess;
#endif
    static constexpr int Delay=0,Size=2048,MaximumSize=int(CycleTransformPolicy::maximumSize),
        Bins=MaximumSize/2+1,RetuneCadence=64;
    static constexpr int HistoryGuard=34;
    static constexpr double SignificantAmplitude=.001;
#if VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE
    static_assert(SignificantAmplitude == ExtendedCycleEnvelopePolicy::r4FloorRatio,
                  "Natural analysed-source gate must match original envelope significance");
#endif

    using Complex=std::complex<double>;
    using Spectrum=std::array<Complex,Size>;
    using WideSpectrum=CycleTransformPolicy::MaxArray;
#if VOXSHIFT_RUNTIME_PROFILE != 0
    using Sinc=runtime_policy::SincReader;
#else
    using Sinc=dsp_lab::runtime::WindowedSincReader<double,64,1024>;
#endif
    struct Section {
        double b0=1,b1=0,b2=0,a1=0,a2=0,z1=0,z2=0;
        double tick(double x)noexcept{return dsp_lab::runtime::biquadTransposed(x,b0,b1,b2,a1,a2,z1,z2,1.e-28);}
        void reset()noexcept{z1=z2=0;}
    };
#if VOXSHIFT_RUNTIME_PROFILE != 0
    using PeriodicSample=float;
    using HistorySample=float;
#endif
    struct ModelChannel {
#if VOXSHIFT_RUNTIME_PROFILE != 0
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC
        dsp_lab::runtime::CertifiedFloatPeriodicTable<MaximumSize> source,target;
#else
        std::array<PeriodicSample,MaximumSize> source{},target{};
#endif
#else
        std::array<double,MaximumSize> source{},target{};
#endif
        WideSpectrum spectrum{};
        std::array<double,Bins> logMagnitude{};
        std::array<int,Bins> significant{};
        int significantCount=0;
        double magnitudeFloor=0;
        ExtendedCycleEnvelopePolicy envelope;
    };
    struct Generation {
        std::array<ModelChannel,2> channel;
        double start=0,period=0,phaseOffset=0,sourceHz=0,pitchRatio=1,formantRatio=1;
        double targetPhaseOffset=0;
#if VOXSHIFT_TEST_SOURCE_CLOCK51
        // Raw carrier, not a final coordinate: the existing reader adds offset.
        double sourcePhase51=0;
#endif
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
        // Actual target coefficients retain CycleTransformPolicy::commonSize=2048 scale.
        PhysicalPhaseBirth54::Lines targetLines54{};
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
        unsigned targetMaximumSignificant55=0;
        bool birthReleasedEntry55=false,birthPartialRelease55=false;
#endif
#endif
#if VOXSHIFT_TEST_PHYSICAL_PHASE54
        double targetPhase54=0.;
        std::array<double,2> sourcePeak54{};
        unsigned sourceLattice54=0;
        PhysicalPhaseBirth54::Alignment birth54{};
#endif
        CyclePhasePolicy::StereoC1 sourceC1{},targetC1{};
        std::uint64_t captureSample=0,targetSample=0,id=0;
        int maximumHarmonic=0,tableSize=Size;
        bool valid=false;
    };
    struct Channel {
#if VOXSHIFT_RUNTIME_PROFILE != 0
        runtime_policy::History raw;
#else
        dsp_lab::runtime::DelayLine<double> raw{0.};
#endif
        double correlation=0,reference=0,modelGain=1,dcX=0,dcY=0;
    };
    std::array<Channel,2> channels_;
    std::array<Generation,2> generations_;
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
    PhysicalPhaseBirth54::Lines targetLinesScratch54_{};
#endif
    Spectrum scratch_{};
    WideSpectrum wideScratch_{};
#if VOXSHIFT_RESEARCH_PAIRED_REAL_FFT && VOXSHIFT_RUNTIME_PROFILE != 0
    WideSpectrum pairedWideScratch_{};
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 0
    std::array<std::array<PeriodicSample,MaximumSize>,2> targetScratch_{};
#else
    std::array<std::array<double,MaximumSize>,2> targetScratch_{};
#endif
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
    // Construct RealtimeEngine outside processing. One immutable shared factor
    // bank serves both channels/generations, never one bank per model. The caller
    // promises native double RNE and consistent FP policy through processing.
    // Not-ready setup safely leaves both Natural call sites on ordinary prepare.
    NaturalSplineFactors naturalSplineFactors_{NaturalSplineFactors::RoundToNearestLifetime{}};
#endif
    CycleTransformPolicy adaptiveTransform_;
    dsp_lab::runtime::Radix2FFT<Size,double> fft_;
    Sinc reader_;
#if VOXSHIFT_RUNTIME_PROFILE >= 3
    runtime_policy::CachedSource cachedSource_;
#if VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY
    static_assert(Sinc::rightSupport==runtime_policy::CachedSource::leftSupport+1 &&
        Sinc::leftSupport+3==runtime_policy::CachedSource::rightSupport+2,
        "Caller and cache history support guards must be identical");
#endif
    auto selectedReader()const noexcept{
        return reader_.withCoordinatePolicies<
            dsp_lab::runtime::SincGeometryPolicy::exactIntegerWhenAvailable,
            dsp_lab::runtime::SincPeriodicWrapPolicy::skipWrappedNormal>();
    }
    runtime_policy::CachedSource::Histories sourceHistories()const noexcept{return {&channels_[0].raw,&channels_[1].raw};}
    bool cachedOrOriginalSource(double age,std::array<double,2>& output)const noexcept{
        const auto histories=sourceHistories();
        if(cachedSource_.tryRead(histories,age,output))return true;
        // A cache miss adds no failure; stage both complete original double-bank reads.
        std::array<double,2> next{};
        for(std::size_t c=0;c<2;++c)
            if(!selectedReader().readHistory(histories[c]->underlying(),historyCapacity_,age,next[c]))return false;
        output=next;return true;
    }
#if VOXSHIFT_RESEARCH_CACHED_READ_SESSION
    bool cachedOrOriginalSessionSource(const runtime_policy::CachedSource::ReadSession& session,double age,std::array<double,2>& output)const noexcept{
        const auto histories=sourceHistories();
        if(session.tryReadTentative(age,output))return true;
        // A cache miss adds no failure; stage both complete original double-bank reads.
        std::array<double,2> next{};
        for(std::size_t c=0;c<2;++c)
            if(!selectedReader().readHistory(histories[c]->underlying(),historyCapacity_,age,next[c]))return false;
        output=next;return true;
    }
#if VOXSHIFT_RESEARCH_PAIRED_CACHE_EVALUATION
    bool cachedOrOriginalSessionSource(const runtime_policy::CachedSource::PairedEvaluationView& session,double age,std::array<double,2>& output)const noexcept{
        const auto histories=sourceHistories();
        if(session.tryReadTentative(age,output))return true;
        // A cache miss adds no failure; stage both complete original double-bank reads.
        std::array<double,2> next{};
        for(std::size_t c=0;c<2;++c)
            if(!selectedReader().readHistory(histories[c]->underlying(),historyCapacity_,age,next[c]))return false;
        output=next;return true;
    }
#endif
#endif
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 0
    runtime_policy::PitchTracker pitchTracker_;
#else
    dsp_lab::runtime::RollingYin pitchTracker_;
#endif
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
    HybridVoiceTracker adaptivePitchTracker_;
#else
    AdaptiveVoiceTracker adaptivePitchTracker_;
#endif
    VoiceAnalysisReference analysisReference_;
    // Explicit experimental acceptance bounds. Observed nearest-branch motion
    // <=.25 cycles and <=20ms is necessary, never proof of no hidden turn.
    // Caller/model uncertainty must still satisfy a true <half-cycle bound.
    static constexpr double ResidualMaximumGapSeconds=.020,ResidualMaximumIncrementCycles=.25;
    CycleResidualPhasePolicy sourcePhase_{{1,ResidualMaximumIncrementCycles}};
    double sourcePhaseScaleSum_=0.;
    std::uint64_t sourcePhaseScaleSamples_=0;
    bool sourcePhaseCappedInterval_=false;
    Section pitchHighpass_,pitchLowpass_;
    std::array<Section,2> referenceHighpass_,referenceLowpass_;
    RealtimeStems stems_{};
    RealtimeObservation observation_{};
    RealtimeSettings settings_{};
    double rate_=48000,hz_=220,confidence_=0,inputPhase_=0,outputPhase_=0;
#if VOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO
    // Dedicated to the unchanged pure exp2 ratio operations below. Reset on
    // prepare/reset/context changes; stable RNE/FP policy is an opt-in promise.
    // Suppressed libm errno/exception/trap side effects are not reproduced.
    dsp_lab::runtime::ExactUnaryCache<double> pitchRatioMemo_,formantRatioMemo_;
#endif
    double pitch_=0,formant_=0,drive_=0,mix_=1,gain_=1,bypass_=0,voicedWeight_=0;
    double controlCoefficient_=0,pitchCoefficient_=0,voicingCoefficient_=0,gainCoefficient_=0,dcPole_=0;
    std::size_t historyCapacity_=0;
    std::uint64_t clock_=0,lastCapture_=0,lastRetune_=0,nextGeneration_=0;
    std::uint64_t captureIntervalSamples_=0;
    std::uint64_t adaptiveEvidenceSample_=0,lastAdaptivePitchUpdate_=0;
    VoicePitchSource adaptiveEvidenceSource_=VoicePitchSource::none;
    bool adaptiveEvidenceAvailable_=false;
    int pitchWindow_=512,current_=0,previous_=1,blendPosition_=0,blendLength_=1;
    bool pitchVoiced_=false,cycleValid_=false,pitchInitialized_=false;
    double renderEvidenceHz_=0.;
    bool renderConfirmed_=false,renderEligible_=true;
    RealtimePitchGuidance lastGuidance_{};
    std::uint64_t guidanceAccepted_=0,guidanceRejected_=0,guidanceLocalDecisions_=0;
    std::uint64_t guidanceCloseDisagreementSamples_=0;
    bool guidanceUsed_=false;
    std::uint64_t resetEpoch_=0,canonicalLastCapture_=0,canonicalSerial_=0;
    int canonicalBlendPosition_=0,canonicalBlendLength_=1;
    bool canonicalValid_=false;
    RealtimeCaptureScheduleObservation captureSchedule_{};
#if VOXSHIFT_CAPTURE_STAGE50_AVAILABLE
    struct CaptureRepresentation50Observation {
        std::uint64_t sampleIndex=0,attemptSerial=0,beforeGeneration=0,afterGeneration=0,beforeLastCapture=0;
        double smoothedHz=0,effectiveHz=0,basisHz=0,period=0,beforePeriod=0;
        int selectedSize=0,beforeSize=0;
        bool available=true,attempted=false,accepted=false,qualifiedEffective=false;
        bool usedConfirmedEvidence=false,legacyFallback=false,beforeValid=false;
    };
    CaptureRepresentation50Observation captureRepresentation50Observation_{};
    std::uint64_t captureAttemptSerial50_=0;
#endif


#if VOXSHIFT_TEST_APPLIED_PITCH48
    // Controller writes one request BEFORE tick(n); observers read AFTER tick(n).
    // Serialization is the caller's test-only responsibility. No public setter.
    struct AppliedPitch48Request {
        std::uint64_t sampleIndex=0,resetEpoch=0;
        double sampleRate=0,targetHz=0;
        bool enabled=false;
    };
    enum class AppliedPitch48Status : unsigned {
        off=0,applied=1,rejectedSample=2,rejectedEpoch=3,rejectedRate=4,
        rejectedTarget=5,rejectedExternal=6,rejectedAnalysisOnly=7,rejectedPolicy=8
    };
    struct AppliedPitch48View {
        AppliedPitch48Status status=AppliedPitch48Status::off;
        std::uint64_t sampleIndex=0,resetEpoch=0,lastSyntheticPublicationSample=0;
        double sampleRate=0,targetHz=0,periodSamples=0,confidence=0;
        dsp_lab::runtime::RollingYinResult localEstimate{},arbitratedEstimate{},effectiveEstimate{};
        bool requestEnabled=false,synthetic=false,hasSyntheticPublication=false;
        bool naturalConfirmedAvailable=false,naturalProvisional=false;
        bool effectiveConfirmedAvailable=false,effectiveProvisional=false;
    };
    struct AppliedPitch48Reads {
        std::uint64_t sampleIndex=0;
        double weight=0;
        std::array<double,2> newSource{},oldSource{},newTarget{},oldTarget{},inModel{},outModel{};
        bool readTables=false,separateReadsAvailable=false;
    };
    AppliedPitch48Request appliedPitch48Request_{};
    AppliedPitch48View appliedPitch48View_{};
    AppliedPitch48Reads appliedPitch48Reads_{};
#endif

    RealtimeCaptureAttempt canonicalCaptureAttempt(bool crossing)noexcept{
        RealtimeCaptureAttempt result;
        result.intervalSamples=captureIntervalSamples_;
        if(!renderEligible_){
            canonicalValid_=false;result.serial=canonicalSerial_;
            result.blendSamples=unsigned(canonicalBlendLength_);return result;
        }
        // Mirror eligibility and blend cadence only. No raw writes, FFT, model
        // construction, target retune, or render is performed by this clock.
        if(settings_.invalidateModelOnUnvoiced&&!pitchVoiced_)canonicalValid_=false;
        const bool deadline=captureIntervalSamples_&&clock_-canonicalLastCapture_>=captureIntervalSamples_;
        const bool replace=!captureIntervalSamples_||canonicalBlendPosition_>=canonicalBlendLength_;
        const double period=rate_/hz_;
        std::size_t selectedSize=Size;
        const bool transformSupported=settings_.cycleTransformMode!=CycleTransformMode::adaptiveSourceOversampled
            ||CycleTransformPolicy::chooseSize(rate_,std::clamp(hz_,65.,1000.),settings_.cycleTransformMode,selectedSize);
        const bool historySupported=clock_>std::uint64_t(std::ceil(period))+HistoryGuard+Sinc::rightSupport+2;
#if VOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY && VOXSHIFT_RUNTIME_PROFILE != 0
        if(pitchVoiced_&&(!canonicalValid_||((captureIntervalSamples_?deadline:crossing)&&replace))&&transformSupported&&historySupported){
#else
        if(pitchVoiced_&&(!canonicalValid_||((crossing||deadline)&&replace))&&transformSupported&&historySupported){
#endif
            result.due=true;result.serial=++canonicalSerial_;
            canonicalBlendLength_=std::max(1,std::min(32,int(std::floor(period*.25))));
            if(captureIntervalSamples_)canonicalBlendLength_=std::min(canonicalBlendLength_,int(captureIntervalSamples_));
            canonicalBlendPosition_=0;canonicalLastCapture_=clock_;canonicalValid_=true;
        }else result.serial=canonicalSerial_;
        result.blendSamples=unsigned(canonicalBlendLength_);
        if(canonicalValid_&&clock_-canonicalLastCapture_>std::uint64_t(rate_*.1))canonicalValid_=false;
        if(canonicalBlendPosition_<canonicalBlendLength_)++canonicalBlendPosition_;
        return result;
    }

    static double wrapPhase(double x)noexcept{return x-std::floor(x);}
    bool residualPhaseEnabled()const noexcept{return settings_.stabilizeTargetPhase&&settings_.scaleSourcePhaseResiduals;}
    void breakSourcePhaseHistory()noexcept{
        sourcePhase_.requireReseed();
        observation_.sourcePhaseQualified=false;
        observation_.sourcePhaseRecoveryRequired=sourcePhase_.recoveryRequired();
    }
    void applySourceResidualPhase(Generation& generation)noexcept{
        using Policy=CycleResidualPhasePolicy;
        auto& o=observation_;
        o.sourcePhaseC1=generation.sourceC1;o.sourcePhaseOffset=generation.phaseOffset;
        o.sourcePhaseCaptureSample=generation.captureSample;
        o.sourcePhaseIntervalSamples=sourcePhaseScaleSamples_;
        o.sourcePhaseIntervalMeanScale=sourcePhaseScaleSamples_
            ?sourcePhaseScaleSum_/double(sourcePhaseScaleSamples_):0.;
        o.sourcePhaseDeltaBetaCycles=0.;o.sourcePhaseCoherence=0.;o.sourcePhaseContributingChannels=0;
        // Explicit unqualified fallback: hold the LAST logical kappa and use
        // this generation's own source origin. No unknown motion is integrated.
        // It is neither the audible blend origin nor a continuity certificate.
        const double kappa=sourcePhase_.logicalKappaCycles();
        generation.targetPhaseOffset=kappa==0.?generation.phaseOffset:wrapPhase(generation.phaseOffset+wrapPhase(kappa));
        const auto target=CyclePhasePolicy::align(generation.targetC1,generation.targetC1);
        o.sourcePhaseTargetQualified=target.qualified();
        Policy::Result result;
        if(sourcePhaseCappedInterval_){
            breakSourcePhaseHistory();result.status=Policy::Status::reseedRequired;
        }else if(!target.qualified()){
            // Target qualification is independent of ORIGINAL source peaks.
            // Never advance only one half of the phase state on a lost bin.
            breakSourcePhaseHistory();++o.sourcePhaseTargetFailures;
            result.status=target.status==CyclePhasePolicy::Status::missingFundamental?Policy::Status::missingFundamental:
                target.status==CyclePhasePolicy::Status::incoherentChannels?Policy::Status::incoherentChannels:Policy::Status::invalidInput;
        }else{
            const Policy::SourceObservation source{generation.sourceC1,generation.phaseOffset,generation.captureSample};
            if(sourcePhase_.recoveryRequired()){
                result=sourcePhase_.reseed(source,Policy::Recovery::keepLogicalKappa);
                if(result.qualified())++o.sourcePhaseReseeds;
            }else if(!sourcePhase_.hasAnchor()){
                result=sourcePhase_.seed(source);if(result.qualified())++o.sourcePhaseSeeds;
            }else{
                result=sourcePhase_.advance(source,o.sourcePhaseIntervalMeanScale);
                if(result.qualified())++o.sourcePhaseAdvances;
            }
        }
        o.sourcePhaseStatus=result.status;o.sourcePhaseQualified=result.qualified();
        if(result.qualified()){
            generation.targetPhaseOffset=result.targetOffset;
            o.sourcePhaseDeltaBetaCycles=result.deltaBetaCycles;
            o.sourcePhaseCoherence=result.coherence;o.sourcePhaseContributingChannels=result.contributingChannels;
        }else{
            ++o.sourcePhaseFailures;++o.sourcePhaseFallbacks;
            if(result.status==Policy::Status::excessiveGap)++o.sourcePhaseGapFailures;
            if(result.status==Policy::Status::excessivePhaseIncrement)++o.sourcePhaseIncrementFailures;
            if(result.status==Policy::Status::nonMonotonicClock)++o.sourcePhaseClockFailures;
            if(result.status==Policy::Status::missingFundamental)++o.sourcePhaseMissingFundamental;
            if(result.status==Policy::Status::incoherentChannels)++o.sourcePhaseIncoherent;
        }
        o.sourcePhaseRecoveryRequired=sourcePhase_.recoveryRequired();
        o.sourcePhaseLogicalKappaCycles=sourcePhase_.logicalKappaCycles();
        o.sourcePhaseTargetOffset=generation.targetPhaseOffset;
        // This capture is a commit clock even when it explicitly falls back.
        // A later recovery anchor integrates no interval over the lost history.
        sourcePhaseScaleSum_=0.;sourcePhaseScaleSamples_=0;sourcePhaseCappedInterval_=false;
    }
    static double coefficient(double seconds,double rate)noexcept{return 1.-std::exp(-1./(seconds*rate));}
    static Section section(double rate,double hz,bool highpass){
        const double omega=2.*double(pi)*hz/rate,c=std::cos(omega),alpha=std::sin(omega)/std::sqrt(2.),r=1./(1.+alpha);
        Section s;
        if(highpass){s.b0=(1.+c)*.5*r;s.b1=-(1.+c)*r;s.b2=s.b0;}
        else{s.b0=(1.-c)*.5*r;s.b1=(1.-c)*r;s.b2=s.b0;}
        s.a1=-2.*c*r;s.a2=(1.-alpha)*r;return s;
    }
    double stableFilteredAnalysis(double left,double right)noexcept{
        // Selection sees analysis-band energy, so a raw DC/off-band channel
        // cannot win merely by bypassing the pitch filters. Each side retains
        // its own continuous filter state; the selected sample is ALREADY
        // filtered and must not pass through the mono chain a second time.
        const double l=referenceLowpass_[0].tick(referenceHighpass_[0].tick(left));
        const double r=referenceLowpass_[1].tick(referenceHighpass_[1].tick(right));
        const double sample=analysisReference_.tick(l,r);
        const auto reference=analysisReference_.observation();
        observation_.analysisReferenceChannel=reference.selected;
        observation_.analysisReferenceSwitches=reference.channelSwitches;
        observation_.analysisReferenceInvalidFrames=reference.invalidFrames;
        return sample;
    }
#if VOXSHIFT_RUNTIME_PROFILE != 0
    double historySample(int channel,double sourceSample,bool forceLegacy=false)noexcept{
#else
    double historySample(int channel,double sourceSample)noexcept{
#endif
        // All raw histories include the current sample. Shared sinc refuses
        // any tap outside real past support; no DelayLine clamping is credited.
        const double age=double(clock_)-sourceSample+1.,base=std::floor(age);
        if(base<double(Sinc::rightSupport)){++observation_.futureReadAttempts;return 0.;}
        if(base>double(historyCapacity_-Sinc::leftSupport-3)){++observation_.staleReadAttempts;return 0.;}
        double value=0;
#if VOXSHIFT_RUNTIME_PROFILE != 0
#if VOXSHIFT_RUNTIME_PROFILE >= 3
        const bool ok=forceLegacy
            ?selectedReader().readHistory(channels_[std::size_t(channel)].raw.underlying(),historyCapacity_,age,value)
            :selectedReader().readCertifiedFloatHistoryWithPolicy<dsp_lab::runtime::SincMixedPrecision::float32Fma,
                dsp_lab::runtime::SincMixedBackend::neon4>(channels_[std::size_t(channel)].raw,age,value);
#else
        const bool ok=forceLegacy
            ?reader_.readHistory(channels_[std::size_t(channel)].raw.underlying(),historyCapacity_,age,value)
            :reader_.readCertifiedFloatHistoryWithPolicy<dsp_lab::runtime::SincMixedPrecision::float32Fma,
                dsp_lab::runtime::SincMixedBackend::neon4>(channels_[std::size_t(channel)].raw,age,value);
#endif
        if(!ok)
#else
        if(!reader_.readHistory(channels_[std::size_t(channel)].raw,historyCapacity_,age,value))
#endif
            ++observation_.filterFailures;
        return value;
    }
    static double envelopeLog(const ModelChannel& model,double harmonic)noexcept{
        // VoxShift model policy: log-linear through significant source lines;
        // constant continuation at both ends. This is not an input HF cutoff.
        if(model.significantCount<=0)return 0.;
        const auto first=model.significant[0],last=model.significant[std::size_t(model.significantCount-1)];
        if(harmonic<=first)return model.logMagnitude[std::size_t(first)];
        if(harmonic>=last)return model.logMagnitude[std::size_t(last)];
        int low=0,high=model.significantCount-1;
        while(high-low>1){const int middle=(low+high)/2;if(model.significant[std::size_t(middle)]<=harmonic)low=middle;else high=middle;}
        const int a=model.significant[std::size_t(low)],b=model.significant[std::size_t(high)];
        const double fraction=(harmonic-a)/double(b-a);
        return model.logMagnitude[std::size_t(a)]+fraction*(model.logMagnitude[std::size_t(b)]-model.logMagnitude[std::size_t(a)]);
    }
#if VOXSHIFT_RESEARCH_PAIRED_REAL_FFT && VOXSHIFT_RUNTIME_PROFILE != 0
    bool tuneTargetPacked(Generation& generation,double P,double F)noexcept{
        // A generation can already be audible during control retuning. Build
        // and validate both channels before replacing any active table or its
        // metadata. Fixed member scratch keeps rejection allocation-free.
        CyclePhasePolicy::StereoC1 nextC1{};
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
        unsigned nextMaximumSignificant55=0;
#endif
        const int n=generation.tableSize;
        Complex* transformed=nullptr;
        for(int channel=0;channel<2;++channel){
            auto& model=generation.channel[std::size_t(channel)];
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
            targetLinesScratch54_[std::size_t(channel)].fill(Complex{});
#endif
            auto& target=channel==0?wideScratch_:pairedWideScratch_;
            transformed=target.data();
            std::fill_n(target.begin(),n,Complex{});
            transformed[0]=model.spectrum[0];
            for(int h=1;h<=generation.maximumHarmonic;++h){
                // Q=0 below significance and outside the known source range.
                // Physical OUTPUT Nyquist is an independent hard alias bound.
#if VOXSHIFT_TEST_INTEGRATED_PHASE55
                if(h*PhysicalPhaseBirth54::playbackHz(generation.sourceHz,P,rate_)>=rate_*.5)break;
#else
                if(h*P*hz_>=rate_*.5)break;
#endif
#if VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE
                const double magnitude=cycleEnvelopeMeasuredMagnitude(model.spectrum[std::size_t(h)],settings_.envelopeProfile);
#else
                const double magnitude=std::abs(model.spectrum[std::size_t(h)]);
#endif
                if(settings_.envelopeProfile==CycleEnvelopeProfile::r4SignificantLines){
                    if(magnitude<model.magnitudeFloor||!(model.magnitudeFloor>0.))continue;
                }else if(settings_.envelopeProfile==CycleEnvelopeProfile::sourceLineNaturalCubic){
                    if(magnitude<model.magnitudeFloor||!(model.magnitudeFloor>0.))continue;
                }else if(magnitude==0.)continue;
                Complex value;
                if(settings_.envelopeProfile==CycleEnvelopeProfile::r4SignificantLines){
                    const double sourceEnvelope=std::max(std::exp(envelopeLog(model,h)),model.magnitudeFloor);
                    const double targetEnvelope=std::exp(envelopeLog(model,h*P/F));
                    value=(model.spectrum[std::size_t(h)]/sourceEnvelope)*targetEnvelope;
#if VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE
                }else if(settings_.envelopeProfile==CycleEnvelopeProfile::sourceLineNaturalCubic){
                    // This generation's bins are unchanged after envelope analysis.
                    if(!model.envelope.targetCoefficientFromAnalysedSource(
                        model.spectrum[std::size_t(h)],magnitude,h,P,F,value))return false;
#endif
#if VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
                // magnitude belongs to this unchanged original bin above.
                }else if(!model.envelope.targetCoefficientWithOriginalMagnitude(model.spectrum[std::size_t(h)],magnitude,h,P,F,value))return false;
#else
                }else if(!model.envelope.targetCoefficient(model.spectrum[std::size_t(h)],h,P,F,value))return false;
#endif
                if(!std::isfinite(value.real())||!std::isfinite(value.imag()))return false;
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
                if(h<=int(PhysicalPhaseBirth54::maximumHarmonic))
                    targetLinesScratch54_[std::size_t(channel)][std::size_t(h)]=value;
#endif
                if(h==1)nextC1.coefficient[std::size_t(channel)]=value;
#if VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE
                nextC1.peakMagnitude[std::size_t(channel)]=std::max(nextC1.peakMagnitude[std::size_t(channel)],cycleEnvelopeMeasuredMagnitude(value,settings_.envelopeProfile));
#else
                nextC1.peakMagnitude[std::size_t(channel)]=std::max(nextC1.peakMagnitude[std::size_t(channel)],std::abs(value));
#endif
                transformed[std::size_t(h)]=value;transformed[std::size_t(n-h)]=std::conj(value);
            }
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
            // The complete accepted coefficient array is still present here.
            // A full scan is required: the64-bin observation cache is truncated.
            const double floor55=std::fmax(PhysicalPhaseBirth54::minimumMagnitude,
                nextC1.peakMagnitude[std::size_t(channel)]*PhysicalPhaseBirth54::significantSourceFraction);
            for(int h55=1;h55<=generation.maximumHarmonic;++h55)
                if(std::abs(transformed[std::size_t(h55)])>floor55)
                    nextMaximumSignificant55=std::max(nextMaximumSignificant55,unsigned(h55));
#endif
        }
        if(!adaptiveTransform_.inverseRealPair(wideScratch_,pairedWideScratch_,std::size_t(n))){
            if(!adaptiveTransform_.inverseCommon(wideScratch_,std::size_t(n))||
               !adaptiveTransform_.inverseCommon(pairedWideScratch_,std::size_t(n)))return false;
        }
        for(int channel=0;channel<2;++channel){
            transformed=(channel==0?wideScratch_:pairedWideScratch_).data();
            for(int i=0;i<n;++i){
                const double value=transformed[std::size_t(i)].real();
                if(!std::isfinite(value)||std::abs(value)>64.)return false;
#if VOXSHIFT_RUNTIME_PROFILE != 0
                if(!dsp_lab::runtime::narrowFloatNormalOrZero(value,targetScratch_[std::size_t(channel)][std::size_t(i)]))return false;
#else
                targetScratch_[std::size_t(channel)][std::size_t(i)]=value;
#endif
            }
        }
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC && VOXSHIFT_RUNTIME_PROFILE != 0
        // Both original staging/validation loops completed. The bounded commit
        // below cannot fail after this shared capacity precheck, even at epoch
        // exhaustion (which disables only the optimization).
        if(!decltype(ModelChannel::target)::acceptsSize(std::size_t(n)))return false;
        for(auto& model:generation.channel)(void)model.target.beginWrite(std::size_t(n));
        for(int channel=0;channel<2;++channel)
            for(int i=0;i<n;++i)(void)generation.channel[std::size_t(channel)].target.append(targetScratch_[std::size_t(channel)][std::size_t(i)]);
#else
        for(int channel=0;channel<2;++channel)
            for(int i=0;i<n;++i)generation.channel[std::size_t(channel)].target[std::size_t(i)]=targetScratch_[std::size_t(channel)][std::size_t(i)];
#endif
        observation_.targetTableUpdates+=2;
        generation.targetC1=nextC1;
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
        generation.targetLines54=targetLinesScratch54_;
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
        generation.targetMaximumSignificant55=nextMaximumSignificant55;
#endif
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 0
        generation.pitchRatio=P;generation.formantRatio=F;generation.targetSample=clock_;
        return true;
#else
        generation.pitchRatio=P;generation.formantRatio=F;generation.targetSample=clock_;return true;
#endif
    }
#endif
    bool tuneTarget(Generation& generation,double P,double F)noexcept{
#if VOXSHIFT_RESEARCH_PAIRED_REAL_FFT && VOXSHIFT_RUNTIME_PROFILE != 0
        if(settings_.cycleTransformMode==CycleTransformMode::adaptiveSourceOversampled)
            return tuneTargetPacked(generation,P,F);
#endif
        // A generation can already be audible during control retuning. Build
        // and validate both channels before replacing any active table or its
        // metadata. Fixed member scratch keeps rejection allocation-free.
        CyclePhasePolicy::StereoC1 nextC1{};
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
        unsigned nextMaximumSignificant55=0;
#endif
        const int n=generation.tableSize;
        const bool adaptive=settings_.cycleTransformMode==CycleTransformMode::adaptiveSourceOversampled;
        Complex* transformed=adaptive?wideScratch_.data():scratch_.data();
        for(int channel=0;channel<2;++channel){
            auto& model=generation.channel[std::size_t(channel)];
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
            targetLinesScratch54_[std::size_t(channel)].fill(Complex{});
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 0
            if(adaptive)std::fill_n(wideScratch_.begin(),n,Complex{});else scratch_.fill(Complex{});
#else
            if(adaptive)wideScratch_.fill(Complex{});else scratch_.fill(Complex{});
#endif
            transformed[0]=model.spectrum[0];
            for(int h=1;h<=generation.maximumHarmonic;++h){
                // Q=0 below significance and outside the known source range.
                // Physical OUTPUT Nyquist is an independent hard alias bound.
#if VOXSHIFT_TEST_INTEGRATED_PHASE55
                if(h*PhysicalPhaseBirth54::playbackHz(generation.sourceHz,P,rate_)>=rate_*.5)break;
#else
                if(h*P*hz_>=rate_*.5)break;
#endif
#if VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE
                const double magnitude=cycleEnvelopeMeasuredMagnitude(model.spectrum[std::size_t(h)],settings_.envelopeProfile);
#else
                const double magnitude=std::abs(model.spectrum[std::size_t(h)]);
#endif
                if(settings_.envelopeProfile==CycleEnvelopeProfile::r4SignificantLines){
                    if(magnitude<model.magnitudeFloor||!(model.magnitudeFloor>0.))continue;
                }else if(settings_.envelopeProfile==CycleEnvelopeProfile::sourceLineNaturalCubic){
                    if(magnitude<model.magnitudeFloor||!(model.magnitudeFloor>0.))continue;
                }else if(magnitude==0.)continue;
                Complex value;
                if(settings_.envelopeProfile==CycleEnvelopeProfile::r4SignificantLines){
                    const double sourceEnvelope=std::max(std::exp(envelopeLog(model,h)),model.magnitudeFloor);
                    const double targetEnvelope=std::exp(envelopeLog(model,h*P/F));
                    value=(model.spectrum[std::size_t(h)]/sourceEnvelope)*targetEnvelope;
#if VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE
                }else if(settings_.envelopeProfile==CycleEnvelopeProfile::sourceLineNaturalCubic){
                    // This generation's bins are unchanged after envelope analysis.
                    if(!model.envelope.targetCoefficientFromAnalysedSource(
                        model.spectrum[std::size_t(h)],magnitude,h,P,F,value))return false;
#endif
#if VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
                // magnitude belongs to this unchanged original bin above.
                }else if(!model.envelope.targetCoefficientWithOriginalMagnitude(model.spectrum[std::size_t(h)],magnitude,h,P,F,value))return false;
#else
                }else if(!model.envelope.targetCoefficient(model.spectrum[std::size_t(h)],h,P,F,value))return false;
#endif
                if(!std::isfinite(value.real())||!std::isfinite(value.imag()))return false;
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
                if(h<=int(PhysicalPhaseBirth54::maximumHarmonic))
                    targetLinesScratch54_[std::size_t(channel)][std::size_t(h)]=value;
#endif
                if(h==1)nextC1.coefficient[std::size_t(channel)]=value;
#if VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE
                nextC1.peakMagnitude[std::size_t(channel)]=std::max(nextC1.peakMagnitude[std::size_t(channel)],cycleEnvelopeMeasuredMagnitude(value,settings_.envelopeProfile));
#else
                nextC1.peakMagnitude[std::size_t(channel)]=std::max(nextC1.peakMagnitude[std::size_t(channel)],std::abs(value));
#endif
                transformed[std::size_t(h)]=value;transformed[std::size_t(n-h)]=std::conj(value);
            }
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
            // The complete accepted coefficient array is still present here.
            // A full scan is required: the64-bin observation cache is truncated.
            const double floor55=std::fmax(PhysicalPhaseBirth54::minimumMagnitude,
                nextC1.peakMagnitude[std::size_t(channel)]*PhysicalPhaseBirth54::significantSourceFraction);
            for(int h55=1;h55<=generation.maximumHarmonic;++h55)
                if(std::abs(transformed[std::size_t(h55)])>floor55)
                    nextMaximumSignificant55=std::max(nextMaximumSignificant55,unsigned(h55));
#endif
            if(adaptive){
                if(!adaptiveTransform_.inverseCommon(wideScratch_,std::size_t(n)))return false;
            }else fft_.run(scratch_,true);
            for(int i=0;i<n;++i){
                const double value=transformed[std::size_t(i)].real();
                if(!std::isfinite(value)||std::abs(value)>64.)return false;
#if VOXSHIFT_RUNTIME_PROFILE != 0
                if(!dsp_lab::runtime::narrowFloatNormalOrZero(value,targetScratch_[std::size_t(channel)][std::size_t(i)]))return false;
#else
                targetScratch_[std::size_t(channel)][std::size_t(i)]=value;
#endif
            }
        }
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC && VOXSHIFT_RUNTIME_PROFILE != 0
        // Both original staging/validation loops completed. The bounded commit
        // below cannot fail after this shared capacity precheck, even at epoch
        // exhaustion (which disables only the optimization).
        if(!decltype(ModelChannel::target)::acceptsSize(std::size_t(n)))return false;
        for(auto& model:generation.channel)(void)model.target.beginWrite(std::size_t(n));
        for(int channel=0;channel<2;++channel)
            for(int i=0;i<n;++i)(void)generation.channel[std::size_t(channel)].target.append(targetScratch_[std::size_t(channel)][std::size_t(i)]);
#else
        for(int channel=0;channel<2;++channel)
            for(int i=0;i<n;++i)generation.channel[std::size_t(channel)].target[std::size_t(i)]=targetScratch_[std::size_t(channel)][std::size_t(i)];
#endif
        observation_.targetTableUpdates+=2;
        generation.targetC1=nextC1;
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
        generation.targetLines54=targetLinesScratch54_;
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
        generation.targetMaximumSignificant55=nextMaximumSignificant55;
#endif
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 0
        generation.pitchRatio=P;generation.formantRatio=F;generation.targetSample=clock_;
        return true;
#else
        generation.pitchRatio=P;generation.formantRatio=F;generation.targetSample=clock_;return true;
#endif
    }
#if VOXSHIFT_TEST_PHYSICAL_PHASE54
    PhysicalPhaseBirth54::View physicalView54(const Generation& generation)const noexcept{
        return {&generation.targetLines54,generation.targetC1.peakMagnitude,generation.sourceHz,
            generation.targetPhase54+generation.phaseOffset,generation.sourceLattice54,generation.valid
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
            ,generation.targetMaximumSignificant55
#endif
        };
    }
#endif
    bool captureCycle(double P,double F)noexcept{
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
        // EXACT released53 condition. Partial release retains the old crossfade.
        const bool releasedEntry55=!cycleValid_&&voicedWeight_==0.;
        const bool partialRelease55=!cycleValid_&&voicedWeight_>0.;
#endif
#if VOXSHIFT_CAPTURE_STAGE50_AVAILABLE
        const bool captureQualified50=renderConfirmed_&&std::isfinite(renderEvidenceHz_)
            &&renderEvidenceHz_>=65.&&renderEvidenceHz_<=1000.;
        auto& stage50=captureRepresentation50Observation_;
        const auto& before50=generations_[std::size_t(current_)];
        stage50.attempted=true;stage50.attemptSerial=++captureAttemptSerial50_;
        stage50.beforeGeneration=before50.id;stage50.beforeLastCapture=lastCapture_;
        stage50.beforePeriod=before50.period;stage50.beforeSize=before50.tableSize;
        stage50.beforeValid=before50.valid;stage50.smoothedHz=hz_;
        stage50.effectiveHz=renderEvidenceHz_;stage50.qualifiedEffective=captureQualified50;
#endif
#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50
        const double captureHz50=captureQualified50?renderEvidenceHz_:hz_;
        const double period=rate_/captureHz50;
#else
        const double period=rate_/hz_;
#endif
#if VOXSHIFT_CAPTURE_STAGE50_AVAILABLE
        stage50.period=period;
#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50
        stage50.basisHz=captureHz50;stage50.usedConfirmedEvidence=captureQualified50;
        stage50.legacyFallback=!captureQualified50;
#else
        stage50.basisHz=hz_;
#endif
#endif
        std::size_t selectedSize=Size;
#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50
        if(settings_.cycleTransformMode==CycleTransformMode::adaptiveSourceOversampled
            &&!CycleTransformPolicy::chooseSize(rate_,std::clamp(captureHz50,65.,1000.),
                settings_.cycleTransformMode,selectedSize))return false;
#else
        if(settings_.cycleTransformMode==CycleTransformMode::adaptiveSourceOversampled
            &&!CycleTransformPolicy::chooseSize(rate_,std::clamp(hz_,65.,1000.),
                settings_.cycleTransformMode,selectedSize))return false;
#endif
        const int n=int(selectedSize);
#if VOXSHIFT_CAPTURE_STAGE50_AVAILABLE
        stage50.selectedSize=n;
#endif
        // Include ALL sinc support in the valid-written-history requirement.
        if(clock_<=std::uint64_t(std::ceil(period))+HistoryGuard+Sinc::rightSupport+2)return false;
#if VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT && VOXSHIFT_RUNTIME_PROFILE != 0
        // Optional exact normal-domain factor. No N/history/cadence change.
        dsp_lab::runtime::PreparedBinaryScaleProduct<double> sourceProduct;
        const bool sourceProductPrepared=settings_.cycleTransformMode==CycleTransformMode::adaptiveSourceOversampled
            &&sourceProduct.prepare(period,selectedSize);
#endif
#if VOXSHIFT_TEST_PHYSICAL_PHASE54
        // Snapshot the old physical partials BEFORE tentative reuse destroys a slot.
        // blendWeight() is this tick's would-be old render weight, after clocks advanced.
        const auto reference54=PhysicalPhaseBirth54::reference(
            physicalView54(generations_[std::size_t(previous_)]),
            physicalView54(generations_[std::size_t(current_)]),blendWeight(),captureHz50,P,rate_,
#if VOXSHIFT_TEST_INTEGRATED_PHASE55
            voicedWeight_>0.,true);
#else
            cycleValid_&&voicedWeight_>0.);
#endif
#endif
        CyclePhasePolicy::StereoC1 oldAudible{};
        bool haveOldAudible=false;
        if(settings_.stabilizeTargetPhase&&!residualPhaseEnabled()&&cycleValid_){
            const auto& old=generations_[std::size_t(previous_)];
            const auto& now=generations_[std::size_t(current_)];
            // Last audible blend weight, before reusing the inactive storage.
            const double oldWeight=std::min(1.,double(blendPosition_)/blendLength_);
            haveOldAudible=CyclePhasePolicy::audible({old.targetC1,old.targetPhaseOffset,old.valid},
                {now.targetC1,now.targetPhaseOffset,now.valid},oldWeight,oldAudible);
        }
        const int next=generations_[std::size_t(current_)].valid?1-current_:current_;
        auto& generation=generations_[std::size_t(next)];generation.valid=false;
        generation.start=double(clock_)-HistoryGuard-period;generation.period=period;
        generation.phaseOffset=wrapPhase((double(clock_)-generation.start)/period-inputPhase_);
        generation.targetPhaseOffset=generation.phaseOffset;
#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50
        generation.captureSample=clock_;generation.sourceHz=captureHz50;generation.sourceC1={};
        generation.tableSize=n;
        generation.maximumHarmonic=std::min(n/2-1,int(std::floor(rate_*.5/captureHz50)));
        while(generation.maximumHarmonic>0&&generation.maximumHarmonic*captureHz50>=rate_*.5)--generation.maximumHarmonic;
#else
        generation.captureSample=clock_;generation.sourceHz=hz_;generation.sourceC1={};
        generation.tableSize=n;
        generation.maximumHarmonic=std::min(n/2-1,int(std::floor(rate_*.5/hz_)));
        while(generation.maximumHarmonic>0&&generation.maximumHarmonic*hz_>=rate_*.5)--generation.maximumHarmonic;
#endif
#if VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT && VOXSHIFT_RUNTIME_PROFILE != 0
        const auto sourceSampleAt=[&](int index)noexcept{
            double product;
            if(sourceProductPrepared&&sourceProduct.tryProduct(std::size_t(index),product))
                return generation.start+product;
            // Preserve the complete original expression outside the proof.
            return generation.start+period*index/n;
        };
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 0
        // Same coordinates, guards and channel histories. The shared API is
        // transactional per coordinate. Reject the WHOLE prefill on any failure;
        // the original per-channel legacy path below then owns all counters.
        const std::array<const dsp_lab::runtime::CertifiedDelayHistory<float>*,2> histories{
            &channels_[0].raw,&channels_[1].raw};
#if VOXSHIFT_RESEARCH_CACHED_READ_SESSION && VOXSHIFT_RUNTIME_PROFILE >= 3
#if VOXSHIFT_RESEARCH_PAIRED_CACHE_EVALUATION
        // The view borrows this engine's cache and raw owners for this call only.
        // Its outputs still require the final whole-prefill validate() below.
        const auto sourceSession=cachedSource_.beginPairedEvaluationView(histories);
#else
        const auto sourceSession=cachedSource_.beginReadSession(histories);
#endif
        const bool sessionStarted=bool(sourceSession);
#endif
        bool sourcesPrepared=true;
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC
        for(auto& model:generation.channel)
            if(!model.source.beginWrite(std::size_t(n)))return false;
#endif
        for(int i=0;i<n;++i){
#if VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT
            const double sourceSample=sourceSampleAt(i);
#else
            const double sourceSample=generation.start+period*i/n;
#endif
#if VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY
            const double age=double(clock_)-sourceSample+1.;
#else
            const double age=double(clock_)-sourceSample+1.,base=std::floor(age);
#endif
            std::array<double,2> values{};
            if(
#if !VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY
                base<double(Sinc::rightSupport)||base>double(historyCapacity_-Sinc::leftSupport-3)||
#endif
#if VOXSHIFT_RUNTIME_PROFILE >= 3
#if VOXSHIFT_RESEARCH_CACHED_READ_SESSION
                !(sessionStarted?cachedOrOriginalSessionSource(sourceSession,age,values):cachedOrOriginalSource(age,values))){
#else
                !cachedOrOriginalSource(age,values)){
#endif
#else
                !reader_.readCertifiedFloatHistoriesWithPolicy<dsp_lab::runtime::SincMixedPrecision::float32Fma,
                    dsp_lab::runtime::SincMixedBackend::neon4,2>(histories,age,values)){
#endif
                sourcesPrepared=false;break;
            }
            for(int channel=0;channel<2;++channel){
                auto& model=generation.channel[std::size_t(channel)];
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC
                float stored;
                if(!dsp_lab::runtime::narrowFloatNormalOrZero(values[std::size_t(channel)],stored))return false;
                (void)model.source.append(stored);
#else
                if(!dsp_lab::runtime::narrowFloatNormalOrZero(values[std::size_t(channel)],model.source[std::size_t(i)]))return false;
#endif
                model.spectrum[std::size_t(i)]=Complex(values[std::size_t(channel)],0.);
            }
        }
#if VOXSHIFT_RESEARCH_CACHED_READ_SESSION && VOXSHIFT_RUNTIME_PROFILE >= 3
        // EVERY tentative value remains in the private inactive generation.
        // A changed owner/epoch rejects the WHOLE prefill before any FFT/use.
        if(sourcesPrepared&&sessionStarted&&!sourceSession.validate())sourcesPrepared=false;
#endif
#endif
#if VOXSHIFT_RESEARCH_PAIRED_REAL_FFT && VOXSHIFT_RUNTIME_PROFILE != 0
        // Paired prefill is already transactional for BOTH histories. If it
        // failed, keep the entire old per-channel failure/counter route.
        const bool pairTransformed=sourcesPrepared&&
            settings_.cycleTransformMode==CycleTransformMode::adaptiveSourceOversampled&&
            adaptiveTransform_.forwardRealPair(generation.channel[0].spectrum,
                generation.channel[1].spectrum,selectedSize);
#endif
        for(int channel=0;channel<2;++channel){
            auto& model=generation.channel[std::size_t(channel)];
#if VOXSHIFT_RUNTIME_PROFILE != 0
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC
            // Abandon ALL partial paired proof and restart the complete legacy
            // source pass; source generation remains inactive until old gates.
            if(!sourcesPrepared)(void)model.source.beginWrite(std::size_t(n));
#endif
            if(!sourcesPrepared)for(int i=0;i<n;++i){
#if VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT
                const double value=historySample(channel,sourceSampleAt(i),true);
#else
                const double value=historySample(channel,generation.start+period*i/n,true);
#endif
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC
                float stored;
                if(!dsp_lab::runtime::narrowFloatNormalOrZero(value,stored))return false;
                (void)model.source.append(stored);
#else
                if(!dsp_lab::runtime::narrowFloatNormalOrZero(value,model.source[std::size_t(i)]))return false;
#endif
                model.spectrum[std::size_t(i)]=Complex(value,0.);
#else
            for(int i=0;i<n;++i){
                const double value=historySample(channel,generation.start+period*i/n);
                model.source[std::size_t(i)]=value;model.spectrum[std::size_t(i)]=Complex(value,0.);
#endif
            }
            // A complete, uniformly sampled phase cycle, not a Hann/STFT frame.
            // Shared forward is unnormalized; inverse is exactly scaled1/N.
#if VOXSHIFT_RESEARCH_PAIRED_REAL_FFT && VOXSHIFT_RUNTIME_PROFILE != 0
            if(pairTransformed){}else
#endif
            if(settings_.cycleTransformMode==CycleTransformMode::fixed2048){
                // Preserve the established combined fixed FFT boundary and
                // avoid identity scaling in the historical N2048 path.
                for(int i=0;i<Size;++i)scratch_[std::size_t(i)]=model.spectrum[std::size_t(i)];
                fft_.run(scratch_);
                for(int i=0;i<Size;++i)model.spectrum[std::size_t(i)]=scratch_[std::size_t(i)];
            }else if(!adaptiveTransform_.forwardCommon(model.spectrum,selectedSize)){
                ++observation_.modelFailures;
                if(residualPhaseEnabled())breakSourcePhaseHistory();
                return false;
            }
            double peak=0;
#if VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
            // Only the inactive generation is touched. Stage the acceptance
            // result but retain the original failure branch below metadata.
#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50
            bool envelopeAccepted=false;
            if(settings_.envelopeProfile!=CycleEnvelopeProfile::r4SignificantLines){
                envelopeAccepted=model.envelope.prepare(settings_.envelopeProfile)
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
                    &&(settings_.envelopeProfile==CycleEnvelopeProfile::sourceLineNaturalCubic
                        ?model.envelope.analyseWithCompactRneFactors(naturalSplineFactors_,model.spectrum.data(),model.spectrum.size(),
                            generation.maximumHarmonic,captureHz50,peak)
                        :model.envelope.analyse(model.spectrum.data(),model.spectrum.size(),
                            generation.maximumHarmonic,captureHz50,peak));
#else
                    &&model.envelope.analyse(model.spectrum.data(),model.spectrum.size(),
                        generation.maximumHarmonic,captureHz50,peak);
#endif
            }
#else
            bool envelopeAccepted=false;
            if(settings_.envelopeProfile!=CycleEnvelopeProfile::r4SignificantLines){
                envelopeAccepted=model.envelope.prepare(settings_.envelopeProfile)
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
                    &&(settings_.envelopeProfile==CycleEnvelopeProfile::sourceLineNaturalCubic
                        ?model.envelope.analyseWithCompactRneFactors(naturalSplineFactors_,model.spectrum.data(),model.spectrum.size(),
                            generation.maximumHarmonic,hz_,peak)
                        :model.envelope.analyse(model.spectrum.data(),model.spectrum.size(),
                            generation.maximumHarmonic,hz_,peak));
#else
                    &&model.envelope.analyse(model.spectrum.data(),model.spectrum.size(),
                        generation.maximumHarmonic,hz_,peak);
#endif
            }
#endif
            // Rejected analysis has no accepted peak. The original scan still
            // owns partial/NaN/invalid-input floor, C1 and metadata semantics.
            if(!envelopeAccepted){
#endif
            for(int h=1;h<=generation.maximumHarmonic;++h)peak=std::max(peak,std::abs(model.spectrum[std::size_t(h)]));
#if VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
            }
#endif
            if(residualPhaseEnabled()){
                generation.sourceC1.coefficient[std::size_t(channel)]=model.spectrum[1];
                generation.sourceC1.peakMagnitude[std::size_t(channel)]=peak;
            }
#if VOXSHIFT_TEST_PHYSICAL_PHASE54
            generation.sourcePeak54[std::size_t(channel)]=peak;
#endif
            model.magnitudeFloor=peak*SignificantAmplitude;model.significantCount=0;
#if VOXSHIFT_RUNTIME_PROFILE != 0
#else
            model.logMagnitude.fill(0.);
#endif
#if VOXSHIFT_RESEARCH_SKIP_NON_R4_METADATA && VOXSHIFT_RUNTIME_PROFILE != 0
            // Non-R4 target paths consume model.envelope's independent metadata.
            if(settings_.envelopeProfile==CycleEnvelopeProfile::r4SignificantLines){
#endif
            if(peak>1.e-12)for(int h=1;h<=generation.maximumHarmonic;++h){
                const double magnitude=std::abs(model.spectrum[std::size_t(h)]);
                if(magnitude>=model.magnitudeFloor){
                    model.logMagnitude[std::size_t(h)]=std::log(magnitude);
                    model.significant[std::size_t(model.significantCount++)]=h;
                }
            }
#if VOXSHIFT_RESEARCH_SKIP_NON_R4_METADATA && VOXSHIFT_RUNTIME_PROFILE != 0
            }
#endif
#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50
            if(settings_.envelopeProfile!=CycleEnvelopeProfile::r4SignificantLines){
#if VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
                if(!envelopeAccepted){
#else
                if(!model.envelope.prepare(settings_.envelopeProfile)
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
                    ||!(settings_.envelopeProfile==CycleEnvelopeProfile::sourceLineNaturalCubic
                        ?model.envelope.analyseWithCompactRneFactors(naturalSplineFactors_,model.spectrum.data(),model.spectrum.size(),
                            generation.maximumHarmonic,captureHz50)
                        :model.envelope.analyse(model.spectrum.data(),model.spectrum.size(),
                            generation.maximumHarmonic,captureHz50))){
#else
                    ||!model.envelope.analyse(model.spectrum.data(),model.spectrum.size(),
                        generation.maximumHarmonic,captureHz50)){
#endif
#endif
                    ++observation_.modelFailures;
                    if(residualPhaseEnabled())breakSourcePhaseHistory();
                    return false;
                }
            }
        }
#else
            if(settings_.envelopeProfile!=CycleEnvelopeProfile::r4SignificantLines){
#if VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE && VOXSHIFT_RUNTIME_PROFILE != 0
                if(!envelopeAccepted){
#else
                if(!model.envelope.prepare(settings_.envelopeProfile)
#if VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS
                    ||!(settings_.envelopeProfile==CycleEnvelopeProfile::sourceLineNaturalCubic
                        ?model.envelope.analyseWithCompactRneFactors(naturalSplineFactors_,model.spectrum.data(),model.spectrum.size(),
                            generation.maximumHarmonic,hz_)
                        :model.envelope.analyse(model.spectrum.data(),model.spectrum.size(),
                            generation.maximumHarmonic,hz_))){
#else
                    ||!model.envelope.analyse(model.spectrum.data(),model.spectrum.size(),
                        generation.maximumHarmonic,hz_)){
#endif
#endif
                    ++observation_.modelFailures;
                    if(residualPhaseEnabled())breakSourcePhaseHistory();
                    return false;
                }
            }
        }
#endif
        if(!tuneTarget(generation,P,F)){
            ++observation_.modelFailures;
            if(residualPhaseEnabled())breakSourcePhaseHistory();
            return false;
        }
        if(residualPhaseEnabled())applySourceResidualPhase(generation);
        if(settings_.stabilizeTargetPhase&&!residualPhaseEnabled()&&haveOldAudible){
            const auto alignment=CyclePhasePolicy::align(oldAudible,generation.targetC1);
            if(alignment.qualified()){
                generation.targetPhaseOffset=alignment.targetOffset;++observation_.targetPhaseAlignments;
            }else{
                // Explicit experimental fallback; unqualified continuity is
                // counted instead of silently certified.
                ++observation_.targetPhaseUnqualified;
            }
        }
#if VOXSHIFT_TEST_PHYSICAL_PHASE54
        // All original target construction accepted. No clock seed or alignment on failure.
        generation.sourceLattice54=PhysicalPhaseBirth54::sourceLattice(
            {generation.channel[0].spectrum.data(),generation.channel[1].spectrum.data()},
            generation.sourcePeak54,generation.maximumHarmonic);
        generation.targetPhase54=outputPhase_;
        auto candidate54=physicalView54(generation);candidate54.valid=true;
        generation.birth54=PhysicalPhaseBirth54::align(reference54,candidate54);
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
        generation.birthReleasedEntry55=releasedEntry55;
        generation.birthPartialRelease55=partialRelease55;
#endif
        if(generation.birth54.qualified())
            generation.targetPhase54=wrapPhase(generation.targetPhase54+generation.birth54.deltaCoordinate);
#endif
#if VOXSHIFT_TEST_SOURCE_CLOCK51
        // All construction/acceptance work succeeded. This tick's global input
        // carrier has already advanced; a newborn advances next tick only.
        generation.sourcePhase51=inputPhase_;
#endif
        generation.valid=true;generation.id=++nextGeneration_;
#if VOXSHIFT_TEST_INTEGRATED_PHASE55
        previous_=releasedEntry55?next:current_;current_=next;blendPosition_=0;
#else
        previous_=current_;current_=next;blendPosition_=0;
#endif
#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50
        // Capture representation changes; replacement/blend timing does not.
        blendLength_=std::max(1,std::min(32,int(std::floor((rate_/hz_)*.25))));
#else
        blendLength_=std::max(1,std::min(32,int(std::floor(period*.25))));
#endif
        if(captureIntervalSamples_)blendLength_=std::min(blendLength_,int(captureIntervalSamples_));
        lastCapture_=clock_;lastRetune_=clock_;cycleValid_=true;
#if VOXSHIFT_CAPTURE_STAGE50_AVAILABLE
        stage50.accepted=true;stage50.afterGeneration=generation.id;
#endif
        ++observation_.templateUpdates;observation_.modelUpdates+=2;return true;
    }
    double tableSample(const Generation& generation,int channel,double phase,bool target)noexcept{
        if(!generation.valid)return 0.;
        const auto& model=generation.channel[std::size_t(channel)];
        const auto& table=target?model.target:model.source;
        double value=0;
        const double offset=target&&settings_.stabilizeTargetPhase?generation.targetPhaseOffset:generation.phaseOffset;
#if VOXSHIFT_RUNTIME_PROFILE != 0
        const double coordinate=wrapPhase(phase+offset)*generation.tableSize;
#if VOXSHIFT_RUNTIME_PROFILE >= 3
        if(!selectedReader().readPeriodicWithPolicy<dsp_lab::runtime::SincMixedPrecision::float32Fma,
                dsp_lab::runtime::SincMixedBackend::neon4>(table.data(),std::size_t(generation.tableSize),coordinate,value))
#else
        if(!reader_.readPeriodicWithPolicy<dsp_lab::runtime::SincMixedPrecision::float32Fma,
                dsp_lab::runtime::SincMixedBackend::neon4>(table.data(),std::size_t(generation.tableSize),coordinate,value))
#endif
#else
        if(!reader_.readPeriodic(table.data(),std::size_t(generation.tableSize),wrapPhase(phase+offset)*generation.tableSize,value))
#endif
            ++observation_.filterFailures;
        return value;
    }
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC && VOXSHIFT_RUNTIME_PROFILE != 0
    std::array<double,2> stereoTableSample(const Generation& generation,double phase,bool target)noexcept{
        std::array<double,2> values{};
        if(!generation.valid)return values;
        using Table=dsp_lab::runtime::CertifiedFloatPeriodicTable<MaximumSize>;
        const std::array<const Table*,2> tables{
            target?&generation.channel[0].target:&generation.channel[0].source,
            target?&generation.channel[1].target:&generation.channel[1].source};
        const double offset=target&&settings_.stabilizeTargetPhase?generation.targetPhaseOffset:generation.phaseOffset;
        const double coordinate=wrapPhase(phase+offset)*generation.tableSize;
        const bool matchingSize=tables[0]->size()==std::size_t(generation.tableSize)&&
            tables[1]->size()==std::size_t(generation.tableSize);
#if VOXSHIFT_RUNTIME_PROFILE >= 3
        const bool success=matchingSize&&selectedReader().readCertifiedFloatPeriodicsWithPolicy<
#else
        const bool success=matchingSize&&reader_.readCertifiedFloatPeriodicsWithPolicy<
#endif
            dsp_lab::runtime::SincMixedPrecision::float32Fma,
            dsp_lab::runtime::SincMixedBackend::neon4,2>(tables,coordinate,values);
        if(success)return values;
        // Keep exact old independent mixed routing and failure counters.
        return {tableSample(generation,0,phase,target),tableSample(generation,1,phase,target)};
    }
#endif
#if VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS
    // Reuse the earlier057 composition experiment with the current public
    // runtime. Published table storage is private and finite on acceptance.
    // Deliberate corruption of a dormant old payload remains outside this
    // shortcut's contract; its retained fault failures are not called passes.
    bool canReadSettledGeneration(const Generation& current,const Generation& previous,
                                 double weight)const noexcept{
        const auto geometry=[&](const Generation& generation)noexcept{
            if(!generation.valid)return true;
            const double targetOffset=settings_.stabilizeTargetPhase?generation.targetPhaseOffset:generation.phaseOffset;
            return generation.tableSize>0&&generation.tableSize<=MaximumSize
                &&std::isfinite(generation.phaseOffset)&&std::isfinite(generation.targetPhaseOffset)
                &&std::isfinite(inputPhase_+generation.phaseOffset)
                &&std::isfinite(outputPhase_+targetOffset);
        };
        return blendPosition_>=blendLength_&&weight==1.&&current.valid
            &&observation_.filterFailures==0&&std::isfinite(inputPhase_)&&std::isfinite(outputPhase_)
            &&geometry(current)&&geometry(previous);
    }
    std::array<double,2> readGenerationModels(const Generation& current,const Generation& previous,
                                            int channel,double weight)noexcept{
        if(canReadSettledGeneration(current,previous,weight)){
            // Endpoint cancellation/signed zero need not be bit-identical in
            // arbitrary finite domains; qualification uses the frozen gates.
            const auto failuresBefore=observation_.filterFailures;
            const double newSource=tableSample(current,channel,inputPhase_,false);
            if(observation_.filterFailures!=failuresBefore){
                const double oldSource=tableSample(previous,channel,inputPhase_,false);
                const double inModel=oldSource+(newSource-oldSource)*weight;
                const double newTarget=tableSample(current,channel,outputPhase_,true),oldTarget=tableSample(previous,channel,outputPhase_,true);
                return {inModel,oldTarget+(newTarget-oldTarget)*weight};
            }
            const double newTarget=tableSample(current,channel,outputPhase_,true);
            if(observation_.filterFailures!=failuresBefore){
                const double oldSource=tableSample(previous,channel,inputPhase_,false);
                const double oldTarget=tableSample(previous,channel,outputPhase_,true);
                return {oldSource+(newSource-oldSource)*weight,
                        oldTarget+(newTarget-oldTarget)*weight};
            }
            return {newSource,newTarget};
        }
        const double newSource=tableSample(current,channel,inputPhase_,false),oldSource=tableSample(previous,channel,inputPhase_,false);
        const double inModel=oldSource+(newSource-oldSource)*weight;
        const double newTarget=tableSample(current,channel,outputPhase_,true),oldTarget=tableSample(previous,channel,outputPhase_,true);
        return {inModel,oldTarget+(newTarget-oldTarget)*weight};
    }
#endif
    double blendWeight()const noexcept{return std::min(1.,double(blendPosition_+1)/blendLength_);}
    void retuneChangedTables(double P,double F)noexcept{
        if(!cycleValid_||clock_-lastRetune_<RetuneCadence)return;
        auto& current=generations_[std::size_t(current_)];
        if(std::abs(current.pitchRatio-P)<=1.e-10&&std::abs(current.formantRatio-F)<=1.e-10)return;
        if(!tuneTarget(current,P,F))++observation_.modelFailures;
        if(previous_!=current_&&blendPosition_<blendLength_&&generations_[std::size_t(previous_)].valid)
            if(!tuneTarget(generations_[std::size_t(previous_)],P,F))++observation_.modelFailures;
        if(residualPhaseEnabled()){
            const auto target=CyclePhasePolicy::align(current.targetC1,current.targetC1);
            observation_.sourcePhaseTargetQualified=target.qualified();
            if(!target.qualified()){
                ++observation_.sourcePhaseTargetFailures;breakSourcePhaseHistory();
            }
        }
        lastRetune_=clock_;
    }

  public:
    int latencySamples()const noexcept{return Delay;}
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
    // SUSPENDED adapter lifecycle only. prepare/reset never create or join a
    // thread; callers must stop before reprepare and start before processing.
    bool startPitchAnalysisWorker(){return settings_.adaptivePitchAnalysis&&adaptivePitchTracker_.startWorker();}
    void stopPitchAnalysisWorker(){adaptivePitchTracker_.stopWorker();}
    bool pitchAnalysisWorkerReady()const noexcept{return adaptivePitchTracker_.ready();}
    auto pitchAnalysisWorkerObservation()const noexcept{return adaptivePitchTracker_.observation();}
    // One call at the actual outer callback end, including a reset that broke
    // the128-sample packet grid. Transfers only already-observed input samples.
    void endPitchAnalysisBlock()noexcept{adaptivePitchTracker_.flushPendingAnalysis();}
#if defined(VOXSHIFT_HYBRID_TEST_ACCESS) && VOXSHIFT_HYBRID_TEST_ACCESS
    // Test-only deterministic replay observes detached accepted payloads and
    // their actual local adoption clock. It never moves the audible timeline.
    void setPitchAnalysisDeliveryObserver(HybridVoiceTracker::DeliveryObserver observer,void* context)noexcept{
        adaptivePitchTracker_.setDeliveryObserver(observer,context);
    }
    void setPitchAnalysisReplayMode(bool replay)noexcept{adaptivePitchTracker_.setReplayMode(replay);}
    bool setPitchAnalysisSynchronousOracleForTest(bool enabled){
        return adaptivePitchTracker_.setSynchronousOracleForTest(enabled);
    }
    bool setPitchAnalysisReplayDeliveries(const HybridVoiceYinResponse* responses,std::size_t count)noexcept{
        return adaptivePitchTracker_.setReplayDeliveries(responses,count);
    }
#endif
#endif
    void prepare(float sampleRate,const RealtimeSettings& settings={}){
#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50
        if(!settings.adaptivePitchAnalysis||settings.stabilizeTargetPhase||settings.scaleSourcePhaseResiduals)
            throw std::invalid_argument("Capture representation50 requires adaptive analysis and both phase flags false");
#endif
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
        if(adaptivePitchTracker_.ready()||!settings.adaptivePitchAnalysis)
            throw std::invalid_argument("Hybrid analysis requires suspended adaptive preparation");
#endif
        if(!std::isfinite(sampleRate)||!std::isfinite(settings.maxCaptureIntervalMs)
            ||settings.maxCaptureIntervalMs<0.||settings.maxCaptureIntervalMs>5.
            ||!std::isfinite(settings.modelGainTimeSeconds)||settings.modelGainTimeSeconds<=0.
            ||!std::isfinite(settings.minimumPitchWindowPeriods)||settings.minimumPitchWindowPeriods<0.||settings.minimumPitchWindowPeriods>2.
            ||!std::isfinite(settings.maximumFormantSemitones)||settings.maximumFormantSemitones<12.||settings.maximumFormantSemitones>24.
            ||(settings.envelopeProfile!=CycleEnvelopeProfile::r4SignificantLines
                &&settings.envelopeProfile!=CycleEnvelopeProfile::vocal180Hz2F0
                &&settings.envelopeProfile!=CycleEnvelopeProfile::vocal300Hz3F0
                &&settings.envelopeProfile!=CycleEnvelopeProfile::sourceLineNaturalCubic)
            ||(settings.cycleTransformMode!=CycleTransformMode::fixed2048
                &&settings.cycleTransformMode!=CycleTransformMode::adaptiveSourceOversampled)
            ||(settings.analysisReference!=VoiceAnalysisReferencePolicy::legacyMid
                &&settings.analysisReference!=VoiceAnalysisReferencePolicy::stableEnergyChannel)
            ||!std::isfinite(settings.minimumRenderPitchHz)||settings.minimumRenderPitchHz<0.
            ||settings.minimumRenderPitchHz>1000.
            ||(settings.minimumRenderPitchHz>0.&&(!settings.adaptivePitchAnalysis||settings.minimumRenderPitchHz<65.)))
            throw std::invalid_argument("Invalid RealtimeEngine setup settings");
        settings_=settings;
        if(settings_.cycleTransformMode==CycleTransformMode::adaptiveSourceOversampled
            &&!adaptiveTransform_.prepare(settings_.cycleTransformMode))
            throw std::invalid_argument("Invalid RealtimeEngine cycle transform");
        rate_=std::clamp(double(sampleRate),8000.,192000.);
        sourcePhase_=CycleResidualPhasePolicy({std::uint64_t(std::max(1.,std::floor(rate_*ResidualMaximumGapSeconds))),
            ResidualMaximumIncrementCycles});
        // Round down so the configured deadline is never extended by sample
        // quantization, except for the unavoidable one-sample minimum. This
        // bounds model refresh cadence, not transformed-audio response time.
        captureIntervalSamples_=settings_.maxCaptureIntervalMs>0.
            ?std::uint64_t(std::max(1.,std::floor(rate_*settings_.maxCaptureIntervalMs*.001))):0;
        pitchWindow_=std::max(64,int(std::lround(rate_*512./48000.)));
        if(settings_.minimumPitchWindowPeriods>0.)
            pitchWindow_=std::max(pitchWindow_,int(std::ceil(rate_/65.*settings_.minimumPitchWindowPeriods/32.))*32);
        historyCapacity_=std::size_t(std::ceil(2.*rate_/65.))+2*Sinc::rightSupport+32;
#if VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP
#if VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS
        if(!reader_.prepareHeapStaged(1.,dsp_lab::runtime::SincPhaseInterpolation::linear,
                dsp_lab::runtime::SincFloatDeltaPolicy::roundToNearestLifetime))
            throw std::invalid_argument("Cannot prepare heap-staged sinc coefficient differences");
#else
        if(!reader_.prepareHeapStaged(1.,dsp_lab::runtime::SincPhaseInterpolation::linear))
            throw std::invalid_argument("Cannot prepare heap-staged sinc reader");
#endif
#else
#if VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS
        if(!reader_.prepare(1.,dsp_lab::runtime::SincPhaseInterpolation::linear,
                dsp_lab::runtime::SincFloatDeltaPolicy::roundToNearestLifetime))
            throw std::invalid_argument("Cannot prepare sinc coefficient differences");
#else
        reader_.prepare(1.,dsp_lab::runtime::SincPhaseInterpolation::linear);
#endif
#endif
        dsp_lab::runtime::RollingYinConfig config;
        config.sampleRate=rate_;config.minHz=65.;config.maxHz=1000.;config.windowSamples=std::size_t(pitchWindow_);
        config.threshold=.15;config.silenceRms=1.e-5;
        config.estimateCadence=std::size_t(std::max(1,int(std::lround(rate_/1500.))));
        pitchTracker_.prepare(config);
        if(settings_.adaptivePitchAnalysis){
            AdaptiveVoiceSettings adaptive;
            adaptive.sampleRate=rate_;
            // Explicit synchronous-only research opt-in; Hybrid still rejects this enum.
            adaptive.yinSelection=VoiceYinSelection::earliestNearRefinedGlobalMinimum;
            adaptive.preferStableYinOnCrossingConflict=settings_.preferStableYinOnCrossingConflict;
            // The adaptive path retains a complete 65..1000-Hz search and
            // the helper's one-low-note-period window floor. The legacy
            // minimumPitchWindowPeriods setting remains a legacy-only policy.
            adaptivePitchTracker_.prepare(adaptive);
            pitchWindow_=int(adaptivePitchTracker_.result().fullRangeWindowSamples);
        }
        pitchHighpass_=section(rate_,80.,true);pitchLowpass_=section(rate_,std::min(10000.,rate_*.475),false);
        for(std::size_t i=0;i<referenceHighpass_.size();++i){
            referenceHighpass_[i]=section(rate_,80.,true);
            referenceLowpass_[i]=section(rate_,std::min(10000.,rate_*.475),false);
        }
        VoiceAnalysisReferenceSettings reference;
        reference.policy=settings_.analysisReference;reference.sampleRate=rate_;
        // The raw-input clamp is8, but the independently filtered samples can
        // overshoot it. This declared analysis domain neither clips nor scales
        // the current filtered samples or the energy/silence thresholds.
        reference.maximumInputMagnitude=64.;
        if(!analysisReference_.prepare(reference))throw std::invalid_argument("Invalid RealtimeEngine analysis reference");
        controlCoefficient_=coefficient(.00025,rate_);pitchCoefficient_=1.-std::exp(-double(config.estimateCadence)/(.002*rate_));
        voicingCoefficient_=coefficient(.001,rate_);gainCoefficient_=coefficient(settings_.modelGainTimeSeconds,rate_);dcPole_=std::exp(-2.*double(pi)*10./rate_);
#if VOXSHIFT_RUNTIME_PROFILE != 0
        // Raw inputs originate in float, are sanitized and clamped to8 by tick.
        // Bit classification rejects stored subnormals/nonfinite independently
        // of FTZ while allowing both signs of exact zero. Samples stay unchanged.
        for(auto& channel:channels_)if(!channel.raw.prepare(historyCapacity_,8.f))
            throw std::invalid_argument("Cannot prepare certified float history");
#else
        for(auto& channel:channels_)channel.raw.prepare(historyCapacity_);
#endif
#if VOXSHIFT_RUNTIME_PROFILE >= 3
#if VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP
        if(!cachedSource_.prepareHeapStaged(sourceHistories(),8.f,reader_))
            throw std::invalid_argument("Cannot prepare heap-staged cached source basis");
#else
        if(!cachedSource_.prepare(sourceHistories(),8.f,reader_))
            throw std::invalid_argument("Cannot prepare cached source basis");
#endif
#endif
        reset();
    }
    void reset(const Controls& controls=Controls{})noexcept{
#if VOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO
        pitchRatioMemo_.reset();formantRatioMemo_.reset();
#endif
        pitchTracker_.reset();adaptivePitchTracker_.reset();analysisReference_.reset();
        sourcePhase_.reset();sourcePhaseScaleSum_=0.;sourcePhaseScaleSamples_=0;sourcePhaseCappedInterval_=false;
        pitchHighpass_.reset();pitchLowpass_.reset();
        for(auto& filter:referenceHighpass_)filter.reset();
        for(auto& filter:referenceLowpass_)filter.reset();
#if VOXSHIFT_RUNTIME_PROFILE != 0
        std::uint64_t rawResetFailures=0;
#endif
        for(auto& channel:channels_){
#if VOXSHIFT_RUNTIME_PROFILE != 0
            if(!channel.raw.reset())++rawResetFailures;
#else
            channel.raw.reset();
#endif
            channel.correlation=channel.reference=channel.dcX=channel.dcY=0;channel.modelGain=1;
        }
#if VOXSHIFT_RUNTIME_PROFILE >= 3
        (void)cachedSource_.reset(sourceHistories());
#endif
        // Fixed storage; reset does not allocate. No FFT or sinc table rebuild.
#if VOXSHIFT_RUNTIME_PROFILE != 0
        for(auto& generation:generations_){
            generation.valid=false;
#if VOXSHIFT_TEST_PHYSICAL_PHASE54
            generation.targetPhase54=0.;generation.sourceLattice54=0;generation.sourcePeak54.fill(0.);
            generation.birth54={};
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
            generation.targetMaximumSignificant55=0;
            generation.birthReleasedEntry55=generation.birthPartialRelease55=false;
#endif
#endif
#if VOXSHIFT_TEST_SOURCE_CLOCK51
            generation.sourcePhase51=0.;
#endif
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC
            for(auto& model:generation.channel){model.source.reset();model.target.reset();}
#endif
        }
#else
        for(auto& generation:generations_)generation.valid=false;
#endif
        clock_=lastCapture_=lastRetune_=nextGeneration_=0;
        adaptiveEvidenceSample_=lastAdaptivePitchUpdate_=0;
        adaptiveEvidenceSource_=VoicePitchSource::none;adaptiveEvidenceAvailable_=false;
        current_=0;previous_=1;blendPosition_=0;blendLength_=1;
        hz_=220;confidence_=inputPhase_=outputPhase_=0;
        renderEvidenceHz_=0.;renderConfirmed_=false;renderEligible_=settings_.minimumRenderPitchHz==0.;
#if VOXSHIFT_CAPTURE_STAGE50_AVAILABLE
        captureRepresentation50Observation_={};captureAttemptSerial50_=0;
#endif
        pitch_=controls.pitch;formant_=controls.formant+(controls.link?controls.pitch:0.);
        drive_=controls.drive;mix_=controls.mix;gain_=controls.gain;bypass_=controls.bypass?1.:0.;voicedWeight_=0;
        pitchVoiced_=cycleValid_=pitchInitialized_=false;stems_={};observation_={};observation_.pitchWindow=pitchWindow_;
#if VOXSHIFT_RUNTIME_PROFILE != 0
        observation_.filterFailures+=rawResetFailures;
#endif
        observation_.sourcePhaseEnabled=residualPhaseEnabled();
        ++resetEpoch_;canonicalLastCapture_=canonicalSerial_=0;
        canonicalBlendPosition_=0;canonicalBlendLength_=1;canonicalValid_=false;captureSchedule_={};
        lastGuidance_={};guidanceAccepted_=guidanceRejected_=guidanceLocalDecisions_=0;guidanceUsed_=false;guidanceCloseDisagreementSamples_=0;
#if VOXSHIFT_TEST_APPLIED_PITCH48
        appliedPitch48Request_={};appliedPitch48View_={};appliedPitch48Reads_={};
#endif
    }
    RealtimeStems stems()const noexcept{return stems_;}
    RealtimeObservation observation()const noexcept{return observation_;}
    // Detached setup-policy snapshot; query only at a suspended boundary.
    RealtimeSettings settings()const noexcept{return settings_;}
    // Detached source API; query at a suspended boundary, like observation().
    // active includes the short release of an old table correction into dry.
    RealtimeRenderRoute renderRoute()const noexcept{
        return {settings_.minimumRenderPitchHz,renderEvidenceHz_,voicedWeight_,
            renderConfirmed_,renderEligible_,voicedWeight_>0.};
    }
    RealtimePitchGuidance pitchGuidance()const noexcept{return lastGuidance_;}
    AdaptiveVoiceResult lastLocalPitchEvidence()const noexcept{return adaptivePitchTracker_.result();}
#if VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR
    // SUSPENDED query only: serialize against prepare(), reset() and tick().
    // Forward detached counters without callback observation/state growth.
    dsp_lab::runtime::RollingYinNegativeDifferenceStatistics negativeDifferenceRepairStatistics()const noexcept{
        return adaptivePitchTracker_.negativeDifferenceRepairStatistics();
    }
#endif
#if VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS
    // SUSPENDED query only; setup eligibility does not prove another thread's
    // floating-point mode remains round-to-nearest throughout rendering.
    bool preparedFloatDeltasReady()const noexcept{return reader_.preparedFloatDeltasReady();}
#endif
    std::uint64_t guidanceAccepted()const noexcept{return guidanceAccepted_;}
    std::uint64_t guidanceRejected()const noexcept{return guidanceRejected_;}
    std::uint64_t guidanceLocalDecisions()const noexcept{return guidanceLocalDecisions_;}
    bool guidanceUsed()const noexcept{return guidanceUsed_;}
    RealtimeCaptureScheduleObservation captureSchedule()const noexcept{
        auto result=captureSchedule_;result.lastCaptureSample=lastCapture_;
        result.blendPosition=blendPosition_;result.blendLength=blendLength_;return result;
    }
    // Full-state analysis-only prototype: filters, pitch/control/carrier clocks
    // advance, but no raw ring, FFT, target table, gain model or render executes.
    // Unused model storage is intentionally retained and reported.
    void analyze(float left,float right,const Controls& controls)noexcept{
        float a=0,b=0;tick(left,right,a,b,controls,nullptr,true);
    }
    void tick(float left,float right,float& outLeft,float& outRight,const Controls& controls,
              const RealtimePitchGuidance* external=nullptr,bool analysisOnly=false)noexcept{
#if VOXSHIFT_CAPTURE_STAGE50_AVAILABLE
        captureRepresentation50Observation_={};captureRepresentation50Observation_.sampleIndex=clock_;
#endif
        const double input[2]={std::isfinite(left)?std::clamp(double(left),-8.,8.):0.,
                               std::isfinite(right)?std::clamp(double(right),-8.,8.):0.};
        ++observation_.samples;
        dsp_lab::runtime::RollingYinResult estimate;
        if(settings_.adaptivePitchAnalysis){
            const double analysis=settings_.analysisReference==VoiceAnalysisReferencePolicy::legacyMid
                ?pitchLowpass_.tick(pitchHighpass_.tick(.5*(input[0]+input[1])))
                :stableFilteredAnalysis(input[0],input[1]);
            const auto& adaptive=adaptivePitchTracker_.tick(analysis);
            const AdaptivePitchEvidence unavailable{};
            const auto& selected=adaptive.confirmed.available?adaptive.confirmed:
                (settings_.allowProvisionalPitch&&adaptive.provisional.available?adaptive.provisional:unavailable);
            // Apply a new pitch only at its own evidence publication clock.
            // Withheld provisional evidence never becomes voiced eligibility.
            estimate.updated=selected.available!=adaptiveEvidenceAvailable_
                ||selected.source!=adaptiveEvidenceSource_||selected.evidenceSample!=adaptiveEvidenceSample_
                ||(!selected.available&&adaptive.fullRange.updated);
            estimate.ready=adaptive.fullRange.ready;estimate.voiced=selected.available;
            estimate.frequencyHz=selected.frequencyHz;estimate.confidence=selected.yinConfidence;
            adaptiveEvidenceAvailable_=selected.available;adaptiveEvidenceSource_=selected.source;
            adaptiveEvidenceSample_=selected.evidenceSample;
            observation_.pitchSource=selected.source;
            observation_.pitchProvisional=selected.source==VoicePitchSource::crossingProvisional;
            observation_.pitchIntegerMultipleAmbiguity=selected.integerMultipleAmbiguity;
            observation_.pitchLowerFundamentalUnexcluded=selected.lowerFundamentalUnexcluded;
            observation_.pitchEvidenceAgeSamples=selected.evidenceAgeSamples;
            observation_.pitchEvidenceOldestAgeSamples=selected.supportOldestAgeSamples;
            observation_.pitchEvidenceNewestAgeSamples=selected.supportNewestAgeSamples;
            observation_.pitchYinConfidence=adaptive.fullRangeSelection.confidence;
            observation_.pitchCrossingConsistency=adaptive.provisional.crossingConsistency;
            observation_.pitchWaveformAgreement=adaptive.provisional.waveformAgreement;
            observation_.pitchProvisionalAvailable=adaptive.provisional.available;
            observation_.pitchConfirmedAvailable=adaptive.confirmed.available;
            observation_.pitchCrossingYinConflict=adaptive.crossingYinConflict;
            observation_.pitchConfirmedDespiteCrossingConflict=adaptive.confirmedDespiteCrossingConflict;
            if(estimate.updated&&adaptive.confirmedDespiteCrossingConflict)
                ++observation_.pitchConflictOverrides;
        }else{
            if(settings_.analysisReference==VoiceAnalysisReferencePolicy::legacyMid)
                estimate=pitchTracker_.push(pitchLowpass_.tick(pitchHighpass_.tick(.5*(input[0]+input[1]))));
            else estimate=pitchTracker_.push(stableFilteredAnalysis(input[0],input[1]));
            observation_.pitchSource=estimate.voiced?VoicePitchSource::fullRangeYin:VoicePitchSource::none;
            observation_.pitchYinConfidence=estimate.confidence;
            observation_.pitchConfirmedAvailable=estimate.voiced;
            observation_.pitchLowerFundamentalUnexcluded=estimate.voiced;
            if(estimate.voiced){
                observation_.pitchEvidenceAgeSamples=estimate.samplesSeen-estimate.estimateSample;
                observation_.pitchEvidenceNewestAgeSamples=double(observation_.pitchEvidenceAgeSamples);
                observation_.pitchEvidenceOldestAgeSamples=double(pitchTracker_.requiredHistorySamples()-1)
                    +observation_.pitchEvidenceNewestAgeSamples;
            }else{
                observation_.pitchEvidenceAgeSamples=0;
                observation_.pitchEvidenceOldestAgeSamples=observation_.pitchEvidenceNewestAgeSamples=0.;
            }
        }
        // Freeze the LOCAL current-sample evidence before guidance selection;
        // this has no one-frame decision lag and no future source support.
        const auto localEstimate=estimate;
        bool useExternal=false;
        if(external){
            const bool packetValid=external->valid&&external->sampleIndex==clock_&&external->resetEpoch==resetEpoch_
                &&external->capture.intervalSamples==captureIntervalSamples_
                &&external->capture.blendSamples>=1&&external->capture.blendSamples<=32
                &&(!captureIntervalSamples_||external->capture.blendSamples<=captureIntervalSamples_)
                &&(!external->capture.due||(external->capture.serial>0&&external->capture.serial<=clock_+1
                    &&external->observation.voiced))
                &&external->sampleRate==rate_&&std::isfinite(external->sourceHz)
                &&external->sourceHz>=65.&&external->sourceHz<=1000.
                &&std::isfinite(external->inputPhase)&&external->inputPhase>=0.&&external->inputPhase<1.
                &&std::isfinite(external->outputPhase)&&external->outputPhase>=0.&&external->outputPhase<1.;
            if(!packetValid)++guidanceRejected_;
            else{
                const bool localStrong=settings_.adaptivePitchAnalysis
                    ?adaptivePitchTracker_.result().confirmed.available:localEstimate.voiced;
                const double localHz=settings_.adaptivePitchAnalysis
                    ?adaptivePitchTracker_.result().confirmed.frequencyHz:localEstimate.frequencyHz;
                const double commonHz=external->estimate.voiced?external->estimate.frequencyHz:external->sourceHz;
                const double separation=localStrong&&commonHz>0.?
                    std::abs(1200.*std::log2(localHz/commonHz)):0.;
                const bool disagrees=localStrong&&separation>2.;
                if(disagrees){
                    if(guidanceCloseDisagreementSamples_<std::numeric_limits<std::uint64_t>::max())
                        ++guidanceCloseDisagreementSamples_;
                }else guidanceCloseDisagreementSamples_=0;
                const auto horizon=settings_.adaptivePitchAnalysis
                    ?adaptivePitchTracker_.result().fullRangeRequiredHistorySamples:pitchTracker_.requiredHistorySamples();
                const bool differs=disagrees&&(separation>=100.||guidanceCloseDisagreementSamples_>=horizon);
                if(differs)++guidanceLocalDecisions_;
                else{
                    ++guidanceAccepted_;useExternal=true;estimate=external->estimate;
                    // Evidence diagnostics describe the actually selected
                    // common source; lane-local evidence remains queryable in
                    // lastLocalPitchEvidence() and the local tracker itself.
                    const auto& o=external->observation;
                    observation_.pitchSource=o.pitchSource;observation_.pitchProvisional=o.pitchProvisional;
                    observation_.pitchIntegerMultipleAmbiguity=o.pitchIntegerMultipleAmbiguity;
                    observation_.pitchLowerFundamentalUnexcluded=o.pitchLowerFundamentalUnexcluded;
                    observation_.pitchEvidenceAgeSamples=o.pitchEvidenceAgeSamples;
                    observation_.pitchEvidenceOldestAgeSamples=o.pitchEvidenceOldestAgeSamples;
                    observation_.pitchEvidenceNewestAgeSamples=o.pitchEvidenceNewestAgeSamples;
                    observation_.pitchYinConfidence=o.pitchYinConfidence;
                    observation_.pitchCrossingConsistency=o.pitchCrossingConsistency;
                    observation_.pitchWaveformAgreement=o.pitchWaveformAgreement;
                    observation_.pitchProvisionalAvailable=o.pitchProvisionalAvailable;
                    observation_.pitchConfirmedAvailable=o.pitchConfirmedAvailable;
                    observation_.pitchCrossingYinConflict=o.pitchCrossingYinConflict;
                    observation_.pitchConfirmedDespiteCrossingConflict=o.pitchConfirmedDespiteCrossingConflict;
                }
            }
        }
        guidanceUsed_=useExternal;
#if VOXSHIFT_TEST_APPLIED_PITCH48
        // This is AFTER unchanged local analysis/arbitration and BEFORE the
        // existing estimate.updated / 2-ms smoothing path. Never assign hz_.
        // Preserve all natural publication/sample fields, including updated.
        const auto priorSyntheticSample=appliedPitch48View_.lastSyntheticPublicationSample;
        const bool priorSyntheticPublication=appliedPitch48View_.hasSyntheticPublication;
        appliedPitch48View_={};
        auto& applied48=appliedPitch48View_;
        applied48.sampleIndex=clock_;applied48.resetEpoch=resetEpoch_;applied48.sampleRate=rate_;
        applied48.lastSyntheticPublicationSample=priorSyntheticSample;
        applied48.hasSyntheticPublication=priorSyntheticPublication;
        applied48.localEstimate=localEstimate;applied48.arbitratedEstimate=estimate;
        applied48.naturalConfirmedAvailable=observation_.pitchConfirmedAvailable;
        applied48.naturalProvisional=observation_.pitchProvisional;
        bool applied48Confirmed=observation_.pitchConfirmedAvailable;
        bool applied48Provisional=observation_.pitchProvisional;
        const auto& request48=appliedPitch48Request_;
        applied48.requestEnabled=request48.enabled;
        if(request48.enabled){
            if(request48.sampleIndex!=clock_)applied48.status=AppliedPitch48Status::rejectedSample;
            else if(request48.resetEpoch!=resetEpoch_)applied48.status=AppliedPitch48Status::rejectedEpoch;
            else if(request48.sampleRate!=rate_)applied48.status=AppliedPitch48Status::rejectedRate;
            else if(!std::isfinite(request48.targetHz)||(request48.targetHz!=110.&&request48.targetHz!=220.))
                applied48.status=AppliedPitch48Status::rejectedTarget;
            else if(external)applied48.status=AppliedPitch48Status::rejectedExternal;
            else if(analysisOnly)applied48.status=AppliedPitch48Status::rejectedAnalysisOnly;
            else if(!settings_.adaptivePitchAnalysis||settings_.stabilizeTargetPhase||settings_.scaleSourcePhaseResiduals)
                applied48.status=AppliedPitch48Status::rejectedPolicy;
            else{
                applied48.status=AppliedPitch48Status::applied;applied48.synthetic=true;
                applied48.targetHz=request48.targetHz;applied48.periodSamples=rate_/request48.targetHz;
                applied48.confidence=.99;
                estimate.ready=true;estimate.voiced=true;estimate.frequencyHz=request48.targetHz;
                estimate.periodSamples=applied48.periodSamples;estimate.confidence=applied48.confidence;
                applied48Confirmed=true;applied48Provisional=false;
                if(estimate.updated){
                    applied48.lastSyntheticPublicationSample=clock_;applied48.hasSyntheticPublication=true;
                }
            }
        }
        applied48.effectiveEstimate=estimate;
        applied48.effectiveConfirmedAvailable=applied48Confirmed;applied48.effectiveProvisional=applied48Provisional;
        appliedPitch48Reads_={};appliedPitch48Reads_.sampleIndex=clock_;
#endif
        if(estimate.updated){
            ++observation_.pitchUpdates;confidence_=estimate.confidence;pitchVoiced_=estimate.voiced;
            if(residualPhaseEnabled()&&!estimate.voiced){
                if(sourcePhase_.hasAnchor())++observation_.sourcePhaseUnvoicedBreaks;
                breakSourcePhaseHistory();
            }
            if(settings_.invalidateModelOnUnvoiced&&!estimate.voiced){
                // Revoke eligibility for reuse, but keep the audible tables:
                // voicedWeight_ releases their correction over its 1 ms law.
                // The next voiced estimate must initialize pitch and capture
                // a fresh cycle before the model can become eligible again.
                cycleValid_=pitchInitialized_=false;
            }
            if(estimate.voiced&&estimate.frequencyHz>=65.&&estimate.frequencyHz<=1000.){
                if(settings_.initializePitchFromFirstEstimate&&!pitchInitialized_)hz_=estimate.frequencyHz;
                else{
                    const double oldNote=69.+12.*std::log2(hz_/440.),newNote=69.+12.*std::log2(estimate.frequencyHz/440.);
                    // Crossing evidence has a variable publication cadence.
                    // Preserve the 2-ms pitch law in source-sample time rather
                    // than treating every crossing as one fixed YIN cadence.
                    const double pitchCoefficient=settings_.adaptivePitchAnalysis
                        ?1.-std::exp(-double(clock_-lastAdaptivePitchUpdate_)/(.002*rate_)):pitchCoefficient_;
                    hz_=440.*std::exp2((dsp_lab::runtime::smooth(oldNote,newNote,pitchCoefficient)-69.)/12.);
                }
                pitchInitialized_=true;
            }
            if(settings_.adaptivePitchAnalysis)lastAdaptivePitchUpdate_=clock_;
        }
        if(useExternal){hz_=external->sourceHz;pitchVoiced_=external->observation.voiced;}
        const bool gated=settings_.minimumRenderPitchHz>0.;
        renderEvidenceHz_=estimate.frequencyHz;
#if VOXSHIFT_TEST_APPLIED_PITCH48
        renderConfirmed_=estimate.ready&&estimate.voiced&&applied48Confirmed&&!applied48Provisional;
#else
        renderConfirmed_=estimate.ready&&estimate.voiced&&observation_.pitchConfirmedAvailable
            &&!observation_.pitchProvisional;
#endif
        renderEligible_=!gated||(renderConfirmed_&&std::isfinite(renderEvidenceHz_)
            &&renderEvidenceHz_>=settings_.minimumRenderPitchHz&&renderEvidenceHz_<=1000.);
        if(!renderEligible_){
            // Keep the last audible tables for the bounded release, but forbid
            // fresh capture/retune. Re-entry initializes a new carrier/model.
            cycleValid_=pitchInitialized_=canonicalValid_=false;
        }
        pitch_=dsp_lab::runtime::smooth(pitch_,double(controls.pitch),controlCoefficient_);
        formant_=dsp_lab::runtime::smooth(formant_,double(controls.formant+(controls.link?controls.pitch:0.f)),controlCoefficient_);
        drive_=dsp_lab::runtime::smooth(drive_,double(controls.drive),controlCoefficient_);
        mix_=dsp_lab::runtime::smooth(mix_,double(controls.mix),controlCoefficient_);
        gain_=dsp_lab::runtime::smooth(gain_,double(controls.gain),controlCoefficient_);
        bypass_=dsp_lab::runtime::smooth(bypass_,controls.bypass?1.:0.,controlCoefficient_);
        double shift=pitch_;
        if(controls.mode&&pitchVoiced_){const double note=69.+12.*std::log2(hz_/440.);shift+=(controls.mode==1?std::round(note):60.)-note;}
#if VOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO == 1
        // Arguments retain the exact original clamping/division and are formed
        // every sample. Changed input bits always run the original function.
        const double P=pitchRatioMemo_.evaluate(std::clamp(shift,-36.,36.)/12.,
            [](double argument)noexcept{return std::exp2(argument);}),
            F=formantRatioMemo_.evaluate(std::clamp(formant_,-settings_.maximumFormantSemitones,settings_.maximumFormantSemitones)/12.,
            [](double argument)noexcept{return std::exp2(argument);});
#elif VOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO == 2
        // The exact clamped semitone key is formed every sample. On a miss,
        // the pure function performs the original division and exp2 operation.
        const double P=pitchRatioMemo_.evaluate(std::clamp(shift,-36.,36.),
            [](double semitone)noexcept{return std::exp2(semitone/12.);}),
            F=formantRatioMemo_.evaluate(std::clamp(formant_,-settings_.maximumFormantSemitones,settings_.maximumFormantSemitones),
            [](double semitone)noexcept{return std::exp2(semitone/12.);});
#else
        const double P=std::exp2(std::clamp(shift,-36.,36.)/12.),F=std::exp2(std::clamp(formant_,-settings_.maximumFormantSemitones,settings_.maximumFormantSemitones)/12.);
#endif
        const bool identityPitch=std::abs(shift)<1.e-5,identityFormant=std::abs(formant_)<1.e-5;
        if(residualPhaseEnabled()){
            // Phases below advance BEFORE capture at clock n. An interval
            // c0->c1 contains scales from ticks c0+1..c1, including this tick.
            // Absolute Quantize/Robot deliberately transmit ZERO source phase
            // residual. Time-mean S approximates integral(S*d beta); it cannot
            // recover unknown within-interval S/beta-dot correlation.
            sourcePhaseScaleSum_+=controls.mode?0.:P;++sourcePhaseScaleSamples_;
            observation_.sourcePhaseClockUncapped=P*hz_/rate_<=.45;
            if(!observation_.sourcePhaseClockUncapped){
                ++observation_.sourcePhaseCappedSamples;sourcePhaseCappedInterval_=true;
                breakSourcePhaseHistory();
            }
        }
#if VOXSHIFT_RUNTIME_PROFILE != 0
        // No borrow escapes a reader invocation. Refused mutations, including
        // exhausted epoch, retain storage and are counted as filter failures.
        if(!analysisOnly)for(int channel=0;channel<2;++channel)
            if(!channels_[std::size_t(channel)].raw.write(float(input[channel])))++observation_.filterFailures;
#else
        if(!analysisOnly)for(int channel=0;channel<2;++channel)channels_[std::size_t(channel)].raw.write(input[channel]);
#endif
#if VOXSHIFT_RUNTIME_PROFILE >= 3
        if(!analysisOnly)(void)cachedSource_.pushAfterWrite(sourceHistories());
#endif
        inputPhase_+=hz_/rate_;outputPhase_+=std::min(.45,P*hz_/rate_);
        bool crossing=inputPhase_>=1.;inputPhase_=wrapPhase(inputPhase_);outputPhase_=wrapPhase(outputPhase_);
        if(useExternal){inputPhase_=external->inputPhase;outputPhase_=external->outputPhase;crossing=external->crossing;}
#if VOXSHIFT_TEST_SOURCE_CLOCK51
        // Ordinary serialized tick only (external==nullptr, !analysisOnly).
        // Iterate distinct valid storage slots, never two aliased references.
        // Continue through gate release; successful capture below seeds a new
        // generation only after this existing-generation advance has finished.
        for(auto& generation:generations_)if(generation.valid)
            generation.sourcePhase51=wrapPhase(generation.sourcePhase51+generation.sourceHz/rate_);
#endif
#if VOXSHIFT_TEST_PHYSICAL_PHASE54
        for(auto& generation:generations_)if(generation.valid)
            generation.targetPhase54=wrapPhase(generation.targetPhase54+std::min(.45,P*generation.sourceHz/rate_));
#endif
        lastGuidance_.sampleIndex=clock_;lastGuidance_.resetEpoch=resetEpoch_;lastGuidance_.sampleRate=rate_;
        lastGuidance_.capture=canonicalCaptureAttempt(crossing);
        if(useExternal)lastGuidance_.capture=external->capture;
        lastGuidance_.sourceHz=hz_;lastGuidance_.inputPhase=inputPhase_;lastGuidance_.outputPhase=outputPhase_;
        lastGuidance_.estimate=estimate;lastGuidance_.observation=observation_;
        lastGuidance_.observation.voiced=pitchVoiced_;lastGuidance_.crossing=crossing;lastGuidance_.valid=true;
        if(analysisOnly){
            observation_.sourceHz=hz_;observation_.confidence=confidence_;observation_.pitchRatio=P;observation_.formantRatio=F;
            observation_.pitchReady=estimate.ready;observation_.voiced=pitchVoiced_;
            outLeft=outRight=0.;++clock_;return;
        }
        const bool captureDeadline=captureIntervalSamples_&&clock_-lastCapture_>=captureIntervalSamples_;
        const bool canReplace=!captureIntervalSamples_||blendPosition_>=blendLength_;
        if(useExternal){
            // A rejoining lane completes its old audible blend before reusing
            // the inactive generation. It never invents a catch-up event or
            // shifts the canonical clock. At most one interval event is missed
            // with the qualified interval>=blend policy; the next joins both.
            if(renderEligible_&&external->capture.due){
                ++captureSchedule_.attempts;captureSchedule_.lastSerial=external->capture.serial;
                if(blendPosition_<blendLength_)++captureSchedule_.missedBusy;
                else if(captureCycle(P,F))++captureSchedule_.commits;
                else ++captureSchedule_.failures;
            }
#if VOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY && VOXSHIFT_RUNTIME_PROFILE != 0
        }else if(renderEligible_&&pitchVoiced_&&(!cycleValid_||((captureIntervalSamples_?captureDeadline:crossing)&&canReplace)))captureCycle(P,F);
#else
        }else if(renderEligible_&&pitchVoiced_&&(!cycleValid_||((crossing||captureDeadline)&&canReplace)))captureCycle(P,F);
#endif
        if(cycleValid_&&clock_-lastCapture_>std::uint64_t(rate_*.1)){
            cycleValid_=false;if(residualPhaseEnabled())breakSourcePhaseHistory();
        }
        if(renderEligible_)retuneChangedTables(P,F);
        const bool modelled=renderEligible_&&pitchVoiced_&&cycleValid_;
        if(gated)voicedWeight_=dsp_lab::runtime::smooth<double,
            dsp_lab::runtime::SmoothingForm::delta,dsp_lab::runtime::Settle::absoluteTolerance>(
                voicedWeight_,modelled?1.:0.,voicingCoefficient_,1.e-9);
        else voicedWeight_=dsp_lab::runtime::smooth(voicedWeight_,modelled?1.:0.,voicingCoefficient_);
        const bool readTables=!gated||voicedWeight_>0.;
        if(modelled)++observation_.voicedSamples;else ++observation_.unmodelledSamples;
        const auto& current=generations_[std::size_t(current_)];const auto& previous=generations_[std::size_t(previous_)];
        const double weight=blendWeight();
#if VOXSHIFT_TEST_APPLIED_PITCH48
        appliedPitch48Reads_.readTables=readTables;appliedPitch48Reads_.weight=weight;
#endif
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC && VOXSHIFT_RUNTIME_PROFILE != 0
        const auto newSources=readTables?stereoTableSample(current,inputPhase_,false):std::array<double,2>{};
        const auto oldSources=readTables?stereoTableSample(previous,inputPhase_,false):std::array<double,2>{};
        const auto newTargets=readTables?stereoTableSample(current,outputPhase_,true):std::array<double,2>{};
        const auto oldTargets=readTables?stereoTableSample(previous,outputPhase_,true):std::array<double,2>{};
#endif
        for(int channel=0;channel<2;++channel){
            auto& state=channels_[std::size_t(channel)];
#if VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS
            const auto models=readTables?readGenerationModels(current,previous,channel,weight):std::array<double,2>{};
            const double inModel=models[0],outModel=models[1];
#else
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC && VOXSHIFT_RUNTIME_PROFILE != 0
            const double newSource=newSources[std::size_t(channel)],oldSource=oldSources[std::size_t(channel)];
#elif VOXSHIFT_TEST_SOURCE_CLOCK51
            const double newSource=readTables?tableSample(current,channel,current.sourcePhase51,false):0.,
                oldSource=readTables?tableSample(previous,channel,previous.sourcePhase51,false):0.;
#else
            const double newSource=readTables?tableSample(current,channel,inputPhase_,false):0.,
                oldSource=readTables?tableSample(previous,channel,inputPhase_,false):0.;
#endif
            const double inModel=oldSource+(newSource-oldSource)*weight;
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC && VOXSHIFT_RUNTIME_PROFILE != 0
            const double newTarget=newTargets[std::size_t(channel)],oldTarget=oldTargets[std::size_t(channel)];
#elif VOXSHIFT_TEST_PHYSICAL_PHASE54
            const double newTarget=readTables?tableSample(current,channel,current.targetPhase54,true):0.,
                oldTarget=readTables?tableSample(previous,channel,previous.targetPhase54,true):0.;
#else
            const double newTarget=readTables?tableSample(current,channel,outputPhase_,true):0.,
                oldTarget=readTables?tableSample(previous,channel,outputPhase_,true):0.;
#endif
            const double outModel=oldTarget+(newTarget-oldTarget)*weight;
#if VOXSHIFT_TEST_APPLIED_PITCH48
            appliedPitch48Reads_.separateReadsAvailable=true;
            appliedPitch48Reads_.newSource[std::size_t(channel)]=newSource;
            appliedPitch48Reads_.oldSource[std::size_t(channel)]=oldSource;
            appliedPitch48Reads_.newTarget[std::size_t(channel)]=newTarget;
            appliedPitch48Reads_.oldTarget[std::size_t(channel)]=oldTarget;
#endif
#endif
#if VOXSHIFT_TEST_APPLIED_PITCH48
            appliedPitch48Reads_.inModel[std::size_t(channel)]=inModel;
            appliedPitch48Reads_.outModel[std::size_t(channel)]=outModel;
#endif
            // Raw audio/reference, NOT whitened LPC residual. One scalar fast
            // AM estimate multiplies both coherent source and target models.
            state.correlation=dsp_lab::runtime::smooth(state.correlation,input[channel]*inModel,gainCoefficient_);
            state.reference=dsp_lab::runtime::smooth(state.reference,inModel*inModel,gainCoefficient_);
            if(state.reference>1.e-12)state.modelGain=std::clamp(state.correlation/state.reference,0.,4.);
            const double predicted=voicedWeight_*state.modelGain*inModel;
            double periodic=voicedWeight_*state.modelGain*outModel,innovation=input[channel]-predicted;
            if(!std::isfinite(periodic+innovation)||std::abs(periodic+innovation)>64.){
                ++observation_.filterFailures;periodic=0.;innovation=input[channel];
            }
            if(identityPitch&&identityFormant){periodic=0.;innovation=input[channel];}
            // Preserve the R3 transport's Float narrowing, but physically omit
            // all read/write rings. Model/filter/control histories are intact.
            const double periodicOut=float(periodic),innovationOut=float(innovation),dry=float(input[channel]);
            const double wet=periodicOut+innovationOut,driven=dsp_lab::runtime::rationalDrive(wet,drive_,.12,24.,2.);
            const double dc=dsp_lab::runtime::dcBlock(driven,state.dcX,state.dcY,dcPole_),wetDrive=wet+(dc-wet)*drive_;
            const double effect=(dry+(wetDrive-dry)*mix_)*gain_,output=bypass_==1.?dry:effect+(dry-effect)*bypass_;
            if(channel==0){stems_.periodicL=float(periodicOut);stems_.innovationL=float(innovationOut);stems_.wetL=float(wet);stems_.dryL=float(dry);stems_.outputL=float(output);
                observation_.periodicExcitationL=periodic;observation_.innovationExcitationL=innovation;observation_.modelGainL=state.modelGain;}
            else{stems_.periodicR=float(periodicOut);stems_.innovationR=float(innovationOut);stems_.wetR=float(wet);stems_.dryR=float(dry);stems_.outputR=float(output);
                observation_.periodicExcitationR=periodic;observation_.innovationExcitationR=innovation;observation_.modelGainR=state.modelGain;}
        }
        if(blendPosition_<blendLength_)++blendPosition_;
        observation_.sourceHz=hz_;observation_.confidence=confidence_;observation_.pitchRatio=P;observation_.formantRatio=F;
        observation_.pitchReady=estimate.ready;observation_.voiced=pitchVoiced_;
        observation_.templateValid=observation_.modelValid=cycleValid_&&current.valid;
        observation_.templateAgeSamples=cycleValid_?double(clock_)-current.start:0.;
        observation_.maximumTemplateAgeSamples=std::max(observation_.maximumTemplateAgeSamples,observation_.templateAgeSamples);
        observation_.tableGeneration=current.valid?current.id:0;observation_.tableBlendWeight=weight;
        observation_.phaseTableSize=current.valid?current.tableSize:Size;
        if(current.valid){
            const bool blending=previous.valid&&previous_!=current_&&weight<1.;
            const double oldestStart=blending?std::min(current.start,previous.start):current.start;
            const double newestEnd=current.start+current.period*(current.tableSize-1.)/current.tableSize;
            // Integer raw-support ages, rather than only nominal sinc centers.
            // DelayLine ages include the written-current convention's extra1.
            observation_.sourceSupportOldestAgeSamples=std::floor(double(clock_)-oldestStart+1.)+Sinc::rightSupport-1.;
            observation_.sourceSupportNewestAgeSamples=std::floor(double(clock_)-newestEnd+1.)-Sinc::leftSupport-1.;
            observation_.sourceTableAgeSamples=double(clock_-current.captureSample);
            observation_.targetTableAgeSamples=double(clock_-(blending?std::min(current.targetSample,previous.targetSample):current.targetSample));
            observation_.controlTableAgeSamples=observation_.targetTableAgeSamples;
            observation_.coefficientAgeSamples=observation_.targetTableAgeSamples;
            observation_.analysisWindowEvidenceAgeSamples=observation_.sourceSupportOldestAgeSamples;
        }
        outLeft=stems_.outputL;outRight=stems_.outputR;++clock_;
    }
};
}
