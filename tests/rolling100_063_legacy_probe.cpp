#include "LowLatencyVoiceEngine.h"
#include <array>
#include <cstdio>
#include <limits>
#include <vector>

// Pre-materialized source and controls isolate engine preservation from
// contraction across a generated fixture expression and engine call.
struct Frame{float left,right;vox::Controls controls;};
static std::vector<Frame> fixture(int rate){
    const int count=rate/5;
    std::vector<Frame> frames(std::size_t(count),Frame{});
    for(int n=0;n<count;++n){
        const double t=double(n)/rate;
        const double a=2.*3.14159265358979323846*220.*t;
        auto& f=frames[std::size_t(n)];
        f.left=float(.18*std::sin(a+.31)+.06*std::sin(3.*a+.17));
        f.right=float(.12*std::sin(a+.71)+.035*std::sin(2.*a+.29));
        if(n>=count/3&&n<count/2)f.right=-f.left;
        if(n>=count*4/5)f.left=f.right=0;
        if(n==27)f.left=std::numeric_limits<float>::quiet_NaN();
        if(n==91)f.right=std::numeric_limits<float>::infinity();
        auto& c=f.controls;
        c.pitch=n<count/4?7.f:n<count/2?-5.f:12.f;
        c.formant=n<count/3?3.f:-4.f;c.link=n>=count/2;
        c.drive=n<count/2?.15f:.55f;c.mix=n<count/2?.8f:.4f;
        c.gain=n<count/2?.65f:1.2f;c.bypass=n>=count*7/8;
        c.mode=n<count/3?0:n<count*2/3?1:2;
    }
    return frames;
}
template<class T>static bool save(const T& row){return std::fwrite(row.data(),sizeof(row[0]),row.size(),stdout)==row.size();}
int main(){
    for(int rate:{8000,44100,48000,96000,192000}){
        const auto input=fixture(rate);
        for(int profile=0;profile<7;++profile){
            vox::RealtimeSettings settings;
            if(profile){
                settings.maxCaptureIntervalMs=5.;settings.minimumPitchWindowPeriods=1.;
                settings.initializePitchFromFirstEstimate=true;settings.invalidateModelOnUnvoiced=true;
                settings.maximumFormantSemitones=24.;
                settings.stabilizeTargetPhase=profile==2;
                if(profile==2)settings.envelopeProfile=vox::CycleEnvelopeProfile::vocal180Hz2F0;
            }
            if(profile>=3){settings.adaptivePitchAnalysis=true;settings.allowProvisionalPitch=profile!=4;
                settings.analysisReference=vox::VoiceAnalysisReferencePolicy::stableEnergyChannel;settings.stabilizeTargetPhase=profile==5;}
            if(profile==6)settings.preferStableYinOnCrossingConflict=true;
            vox::RealtimeEngine engine;engine.prepare(float(rate),settings);engine.reset(input[0].controls);
            for(std::size_t n=0;n<input.size();++n){
                if(n==input.size()*3/4)engine.reset(input[n].controls);
                float l,r;engine.tick(input[n].left,input[n].right,l,r,input[n].controls);
                const auto s=engine.stems();const auto d=engine.observation();
                const std::array<float,10> audio{{s.periodicL,s.periodicR,s.innovationL,s.innovationR,
                    s.wetL,s.wetR,s.dryL,s.dryR,l,r}};
                const std::vector<double> observation{double(d.samples),double(d.modelUpdates),double(d.modelFailures),
                    double(d.pitchUpdates),double(d.voicedSamples),double(d.unmodelledSamples),double(d.templateUpdates),
                    double(d.futureReadAttempts),double(d.staleReadAttempts),double(d.filterFailures),d.sourceHz,d.confidence,
                    d.pitchRatio,d.formantRatio,d.templateAgeSamples,d.maximumTemplateAgeSamples,d.coefficientAgeSamples,
                    d.analysisWindowEvidenceAgeSamples,d.sourceSupportOldestAgeSamples,d.sourceSupportNewestAgeSamples,
                    double(d.tableGeneration),double(d.targetTableUpdates),d.sourceTableAgeSamples,d.targetTableAgeSamples,
                    d.controlTableAgeSamples,d.tableBlendWeight,double(d.pitchReady),double(d.voiced),double(d.modelValid),
                    double(d.templateValid),double(d.pitchWindow),double(d.targetPhaseAlignments),double(d.targetPhaseUnqualified),
                    double(d.pitchSource),double(d.pitchEvidenceAgeSamples),d.pitchEvidenceOldestAgeSamples,d.pitchEvidenceNewestAgeSamples,
                    d.pitchYinConfidence,d.pitchCrossingConsistency,d.pitchWaveformAgreement,double(d.pitchProvisional),
                    double(d.pitchIntegerMultipleAmbiguity),double(d.pitchLowerFundamentalUnexcluded),double(d.pitchProvisionalAvailable),
                    double(d.pitchConfirmedAvailable),double(d.pitchCrossingYinConflict),double(d.analysisReferenceChannel),
                    double(d.analysisReferenceSwitches),double(d.analysisReferenceInvalidFrames)};
                if(!save(audio)||!save(observation))return 3;
            }
        }
    }
    return 0;
}
