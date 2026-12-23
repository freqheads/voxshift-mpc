#define VOXSHIFT_REALTIME_TEST_ACCESS 1
#include "LowLatencyVoiceEngine.h"
#include <array>
#include <cstdio>
#include <cstdlib>
#include <memory>
namespace vox {
struct RealtimeEngineTestAccess {
    static auto row(const RealtimeEngine& e, float l, float r) {
        const auto& t=e.adaptivePitchTracker_.result();
        const auto d=e.observation();
        return std::array<double,32>{{l,r,d.sourceHz,d.confidence,
          double(d.pitchSource),double(d.pitchProvisional),double(d.pitchConfirmedAvailable),
          double(t.crossingYinConflict),t.fullRangeSelection.frequencyHz,t.fullRangeSelection.confidence,
          double(t.fullRangeSelection.voiced),double(t.stableYinEstimates),
          t.provisional.frequencyHz,double(t.provisional.available),
          double(t.provisional.integerMultipleAmbiguity),double(t.confirmed.available),
          double(t.fullRangeSelection.estimateSample),double(t.provisional.evidenceSample),
          double(d.voiced),double(d.modelValid),double(d.modelFailures),double(d.filterFailures),
          double(d.futureReadAttempts),double(d.staleReadAttempts),double(d.sourcePhaseFailures),
          double(d.sourcePhaseFallbacks),double(d.analysisReferenceInvalidFrames),
          double(d.latencySamples),double(d.pitchIntegerMultipleAmbiguity),double(d.pitchConfirmedDespiteCrossingConflict),double(d.pitchConflictOverrides),double(t.confirmedDespiteCrossingConflict)}};
    }
};
}
int main(int argc,char** argv) {
    if(argc!=3) return 2;
    auto e=std::make_unique<vox::RealtimeEngine>();
    vox::RealtimeSettings s;
    s.maxCaptureIntervalMs=1.;s.modelGainTimeSeconds=.00035;
    s.minimumPitchWindowPeriods=1.;s.maximumFormantSemitones=24.;
    s.initializePitchFromFirstEstimate=s.invalidateModelOnUnvoiced=true;
    s.adaptivePitchAnalysis=s.allowProvisionalPitch=true;
    s.analysisReference=vox::VoiceAnalysisReferencePolicy::stableEnergyChannel;
    s.envelopeProfile=vox::CycleEnvelopeProfile::r4SignificantLines;
    s.cycleTransformMode=vox::CycleTransformMode::adaptiveSourceOversampled;
    // CONFLICT_SETTING
    e->prepare(48000.f,s);
    vox::Controls c;c.pitch=std::strtof(argv[1],nullptr);c.formant=std::strtof(argv[2],nullptr);
    c.gain=c.mix=1.f;e->reset(c);
    std::array<float,2> x{};
    while(std::fread(x.data(),sizeof(float),2,stdin)==2) {
        float l,r;e->tick(x[0],x[1],l,r,c);
        const auto row=vox::RealtimeEngineTestAccess::row(*e,l,r);
        if(std::fwrite(row.data(),sizeof(double),row.size(),stdout)!=row.size())return 3;
    }
    return 0;
}
