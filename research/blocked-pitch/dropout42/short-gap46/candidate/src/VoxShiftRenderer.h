// VoxShift build-time renderer selection. SPDX-License-Identifier: MIT
#pragma once
#include "VoxShiftRuntimePolicy.h"

// Studio remains the default until the rolling production gates pass.
// Explicit rolling builds use the same controls and saved-state schema.
#ifndef VOXSHIFT_STUDIO_RENDERER
#define VOXSHIFT_STUDIO_RENDERER 1
#endif
#ifndef VOXSHIFT_GUIDED_STEREO_RENDERER
#define VOXSHIFT_GUIDED_STEREO_RENDERER 0
#endif
#if VOXSHIFT_STUDIO_RENDERER != 0 && VOXSHIFT_STUDIO_RENDERER != 1
#error "VOXSHIFT_STUDIO_RENDERER must be 0 or 1"
#endif
#if VOXSHIFT_GUIDED_STEREO_RENDERER != 0 && VOXSHIFT_GUIDED_STEREO_RENDERER != 1
#error "VOXSHIFT_GUIDED_STEREO_RENDERER must be 0 or 1"
#endif
#if VOXSHIFT_STUDIO_RENDERER && VOXSHIFT_GUIDED_STEREO_RENDERER
#error "Guided stereo requires VOXSHIFT_STUDIO_RENDERER=0"
#endif
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER && (VOXSHIFT_STUDIO_RENDERER || VOXSHIFT_GUIDED_STEREO_RENDERER)
#error "Hybrid analysis requires the common rolling renderer"
#endif
#if defined(VOXSHIFT_RESEARCH_PITCH_BACKEND) && VOXSHIFT_RESEARCH_PITCH_BACKEND == 3
#if VOXSHIFT_STUDIO_RENDERER || VOXSHIFT_GUIDED_STEREO_RENDERER
#error "Experimental FFT pitch backend requires the common rolling renderer"
#endif
#if !defined(VOXSHIFT_RUNTIME_PROFILE) || VOXSHIFT_RUNTIME_PROFILE != 3
#error "Experimental FFT pitch backend requires runtime profile3"
#endif
#endif
// TWOSUM29_RENDERER_BEGIN common_entry_guard
// Reject an opt-in that the Studio include branch would otherwise skip.
#if defined(VOXSHIFT_RESEARCH_PITCH_BACKEND) && VOXSHIFT_RESEARCH_PITCH_BACKEND == 4
#if VOXSHIFT_STUDIO_RENDERER || VOXSHIFT_GUIDED_STEREO_RENDERER
#error Candidate_runtime_profile_requires_common_tracker_rolling_renderer
#endif
#endif
// TWOSUM29_RENDERER_END common_entry_guard
#if defined(VOXSHIFT_RESEARCH_PITCH_BACKEND) && (VOXSHIFT_RESEARCH_PITCH_BACKEND == 5 || VOXSHIFT_RESEARCH_PITCH_BACKEND == 6)
#if VOXSHIFT_STUDIO_RENDERER || VOXSHIFT_GUIDED_STEREO_RENDERER
#error Candidate_runtime_profile_requires_common_tracker_rolling_renderer
#endif
#endif
#if !VOXSHIFT_STUDIO_RENDERER && defined(VOXSHIFT_EXPERIMENTAL_FORMANT) && VOXSHIFT_EXPERIMENTAL_FORMANT != 0
#error "Studio formant research models require VOXSHIFT_STUDIO_RENDERER=1"
#endif

#if VOXSHIFT_STUDIO_RENDERER
#include "VoiceEngine.h"
namespace voxshift_detail {
using SelectedEngine = vox::Engine;
inline constexpr const char* rendererName = "studio";
inline constexpr int initialLatencySamples = vox::N;
inline constexpr int declaredTailSamples = vox::N;
inline void prepareSelectedEngine(SelectedEngine& engine, float sampleRate) {
    engine.prepare(sampleRate);
}
}
#else
#if VOXSHIFT_GUIDED_STEREO_RENDERER
#include "GuidedStereoRealtimeEngine.h"
#else
#include "LowLatencyVoiceEngine.h"
#endif
namespace voxshift_detail {
#if VOXSHIFT_GUIDED_STEREO_RENDERER
using SelectedEngine = vox::GuidedStereoRealtimeEngine;
inline constexpr const char* rendererName = "rolling-independent";
#else
// One phase-safe analysis reference tracks a stereo recording of the same
// voice. Both audible channels retain their own waveform models and output.
using SelectedEngine = vox::RealtimeEngine;
inline constexpr const char* rendererName = "rolling";
#endif
inline constexpr int initialLatencySamples = 0;
inline constexpr int declaredTailSamples = 0; // SDK convention: unknown, not no tail.

// Setup-only policy, shared by the two plugin formats. These values are the
// measured natural-envelope profile. Common rolling uses one tracker;
// optional independent rolling composes the guided stereo lanes with it.
// This adds no parameter/state/quality menu.
inline vox::RealtimeSettings rollingSettings() noexcept {
    vox::RealtimeSettings settings;
    settings.maxCaptureIntervalMs = 1.;
    settings.modelGainTimeSeconds = .00035;
    settings.minimumPitchWindowPeriods = 1.;
    settings.maximumFormantSemitones = 24.;
    settings.initializePitchFromFirstEstimate = true;
    settings.invalidateModelOnUnvoiced = true;
    settings.pitchSmootherReentryMaxGapMs = 5.; // Isolated short-gap smoother-only candidate.
    settings.adaptivePitchAnalysis = true;
    settings.allowProvisionalPitch = true;
    settings.analysisReference = vox::VoiceAnalysisReferencePolicy::stableEnergyChannel;
    settings.stabilizeTargetPhase = false;
    settings.scaleSourcePhaseResiduals = false;
    settings.envelopeProfile = vox::CycleEnvelopeProfile::sourceLineNaturalCubic;
    settings.cycleTransformMode = vox::CycleTransformMode::adaptiveSourceOversampled;
    settings.preferStableYinOnCrossingConflict = true;
    // Analysis keeps 65..1000 Hz support. Rendering below this threshold, or
    // before confirmation, releases to current-sample full-band audio.
    settings.minimumRenderPitchHz = 110.;
    return settings;
}
inline void prepareSelectedEngine(SelectedEngine& engine, float sampleRate) {
    engine.prepare(sampleRate, rollingSettings());
}
}
#endif
