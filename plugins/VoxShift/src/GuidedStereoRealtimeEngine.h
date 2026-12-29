// Optional current-sample common-guidance composition. SPDX-License-Identifier: MIT
#pragma once
#include "LowLatencyVoiceEngine.h"
#include <array>

namespace vox {
// Plugin-specific stereo composition. Three complete engines are retained:
// one FFT-free analysis reference and two mono-duplicated rendering lanes.
// prepare/reset/settings must remain synchronized. No audio is queued here.
// A mono layout uses common_ as its sole renderer. All owners still prepare/
// reset together so their monotonic guidance epochs remain synchronized.
class GuidedStereoRealtimeEngine {
    RealtimeEngine common_;
    std::array<RealtimeEngine,2> lanes_;
    unsigned processingChannels_=2;
public:
    void prepare(float rate,const RealtimeSettings& settings={},unsigned channels=2) {
        if(channels!=1&&channels!=2)throw std::invalid_argument("VoxShift requires one or two processing channels");
        common_.prepare(rate,settings,channels);processingChannels_=channels;
        for(auto& lane:lanes_)lane.prepare(rate,settings);
    }
    void reset(const Controls& controls={})noexcept {
        common_.reset(controls);for(auto& lane:lanes_)lane.reset(controls);
    }
    void tick(float left,float right,float& outLeft,float& outRight,const Controls& controls)noexcept {
        if(processingChannels_==1){common_.tick(left,right,outLeft,outRight,controls);return;}
        common_.analyze(left,right,controls);const auto guidance=common_.pitchGuidance();float ignored=0;
        lanes_[0].tick(left,left,outLeft,ignored,controls,&guidance);
        lanes_[1].tick(right,right,outRight,ignored,controls,&guidance);
    }
    int latencySamples()const noexcept{return 0;}
    unsigned processingChannels()const noexcept{return processingChannels_;}
    RealtimeSettings settings()const noexcept{return common_.settings();}
    const RealtimeEngine& lane(std::size_t channel)const noexcept{return lanes_[channel];}
    const RealtimeEngine& common()const noexcept{return common_;}
    RealtimeStems stems()const noexcept{
        if(processingChannels_==1)return common_.stems();
        const auto a=lanes_[0].stems(),b=lanes_[1].stems();
        return {a.periodicL,b.periodicL,a.innovationL,b.innovationL,a.wetL,b.wetL,
                a.dryL,b.dryL,a.outputL,b.outputL};
    }
    // Compatibility scalars are a conservative projection, not a substitute
    // for common()/lane(): event counters sum all three engines, samples is
    // the maximum frame clock, uncertainty/failures are never left-only.
    // Carrier/source selection fields use the reference; per-channel values
    // use the actual audible channel (each lane renders duplicated mono).
    RealtimeObservation observation()const noexcept{
        if(processingChannels_==1)return common_.observation();
        const auto c=common_.observation(),a=lanes_[0].observation(),b=lanes_[1].observation();
        auto result=c;
#define VOX_GUIDED_SUM(name) result.name=c.name+a.name+b.name
        VOX_GUIDED_SUM(modelUpdates);VOX_GUIDED_SUM(modelFailures);VOX_GUIDED_SUM(pitchUpdates);
        VOX_GUIDED_SUM(voicedSamples);VOX_GUIDED_SUM(unmodelledSamples);VOX_GUIDED_SUM(templateUpdates);
        VOX_GUIDED_SUM(futureReadAttempts);VOX_GUIDED_SUM(staleReadAttempts);VOX_GUIDED_SUM(filterFailures);
        VOX_GUIDED_SUM(tableGeneration);VOX_GUIDED_SUM(targetTableUpdates);
        VOX_GUIDED_SUM(targetPhaseAlignments);VOX_GUIDED_SUM(targetPhaseUnqualified);
        VOX_GUIDED_SUM(sourcePhaseSeeds);VOX_GUIDED_SUM(sourcePhaseAdvances);VOX_GUIDED_SUM(sourcePhaseReseeds);
        VOX_GUIDED_SUM(sourcePhaseFailures);VOX_GUIDED_SUM(sourcePhaseFallbacks);VOX_GUIDED_SUM(sourcePhaseTargetFailures);
        VOX_GUIDED_SUM(sourcePhaseGapFailures);VOX_GUIDED_SUM(sourcePhaseIncrementFailures);VOX_GUIDED_SUM(sourcePhaseClockFailures);
        VOX_GUIDED_SUM(sourcePhaseMissingFundamental);VOX_GUIDED_SUM(sourcePhaseIncoherent);
        VOX_GUIDED_SUM(sourcePhaseUnvoicedBreaks);VOX_GUIDED_SUM(sourcePhaseCappedSamples);
        VOX_GUIDED_SUM(pitchConflictOverrides);VOX_GUIDED_SUM(analysisReferenceSwitches);VOX_GUIDED_SUM(analysisReferenceInvalidFrames);
#undef VOX_GUIDED_SUM
#define VOX_GUIDED_MAX(name) result.name=std::max({c.name,a.name,b.name})
        VOX_GUIDED_MAX(samples);VOX_GUIDED_MAX(templateAgeSamples);VOX_GUIDED_MAX(maximumTemplateAgeSamples);
        VOX_GUIDED_MAX(coefficientAgeSamples);VOX_GUIDED_MAX(analysisWindowEvidenceAgeSamples);
        VOX_GUIDED_MAX(sourceTableAgeSamples);VOX_GUIDED_MAX(targetTableAgeSamples);VOX_GUIDED_MAX(controlTableAgeSamples);
        VOX_GUIDED_MAX(sourceSupportOldestAgeSamples);VOX_GUIDED_MAX(sourceSupportNewestAgeSamples);
        VOX_GUIDED_MAX(pitchEvidenceAgeSamples);VOX_GUIDED_MAX(pitchEvidenceOldestAgeSamples);VOX_GUIDED_MAX(pitchEvidenceNewestAgeSamples);
        VOX_GUIDED_MAX(sourcePhaseCaptureSample);VOX_GUIDED_MAX(sourcePhaseIntervalSamples);
        VOX_GUIDED_MAX(modelOrder);VOX_GUIDED_MAX(modelWindow);VOX_GUIDED_MAX(pitchWindow);VOX_GUIDED_MAX(phaseTableSize);
#undef VOX_GUIDED_MAX
        result.confidence=std::min(a.confidence,b.confidence);
        result.tableBlendWeight=std::min(a.tableBlendWeight,b.tableBlendWeight);
        result.periodicExcitationL=a.periodicExcitationL;result.periodicExcitationR=b.periodicExcitationL;
        result.innovationExcitationL=a.innovationExcitationL;result.innovationExcitationR=b.innovationExcitationL;
        result.analysisModelErrorL=a.analysisModelErrorL;result.analysisModelErrorR=b.analysisModelErrorL;
        result.modelGainL=a.modelGainL;result.modelGainR=b.modelGainL;
        result.sourcePhaseC1.coefficient={a.sourcePhaseC1.coefficient[0],b.sourcePhaseC1.coefficient[0]};
        result.sourcePhaseC1.peakMagnitude={a.sourcePhaseC1.peakMagnitude[0],b.sourcePhaseC1.peakMagnitude[0]};
#define VOX_GUIDED_ALL(name) result.name=a.name&&b.name
        VOX_GUIDED_ALL(pitchReady);VOX_GUIDED_ALL(voiced);VOX_GUIDED_ALL(modelValid);VOX_GUIDED_ALL(templateValid);
        VOX_GUIDED_ALL(sourcePhaseQualified);VOX_GUIDED_ALL(sourcePhaseTargetQualified);VOX_GUIDED_ALL(sourcePhaseClockUncapped);
        VOX_GUIDED_ALL(pitchConfirmedAvailable);
#undef VOX_GUIDED_ALL
#define VOX_GUIDED_ANY(name) result.name=c.name||a.name||b.name
        VOX_GUIDED_ANY(sourcePhaseEnabled);VOX_GUIDED_ANY(sourcePhaseRecoveryRequired);
        VOX_GUIDED_ANY(pitchProvisional);VOX_GUIDED_ANY(pitchIntegerMultipleAmbiguity);VOX_GUIDED_ANY(pitchLowerFundamentalUnexcluded);
        VOX_GUIDED_ANY(pitchProvisionalAvailable);VOX_GUIDED_ANY(pitchCrossingYinConflict);VOX_GUIDED_ANY(pitchConfirmedDespiteCrossingConflict);
#undef VOX_GUIDED_ANY
        return result;
    }
};
}
