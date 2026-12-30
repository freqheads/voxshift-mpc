// VoxShift rolling sound and analysis policy. SPDX-License-Identifier: MIT
#pragma once
#include "LowLatencyVoiceEngine.h"

namespace voxshift_detail {
inline vox::RealtimeSettings rollingSettings() noexcept {
    vox::RealtimeSettings settings;
    settings.maxCaptureIntervalMs = 1.;
    settings.modelGainTimeSeconds = .00035;
    settings.minimumPitchWindowPeriods = 1.;
    settings.maximumFormantSemitones = 24.;
    settings.initializePitchFromFirstEstimate = true;
    settings.invalidateModelOnUnvoiced = true;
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
}
