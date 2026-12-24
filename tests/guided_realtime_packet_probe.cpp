#include "GuidedStereoRealtimeEngine.h"
#include <cstdio>
#include <memory>
#include <cmath>
int main(){
    vox::RealtimeSettings s;s.maxCaptureIntervalMs=1;s.modelGainTimeSeconds=.00035;s.minimumPitchWindowPeriods=1;
    s.maximumFormantSemitones=24;s.initializePitchFromFirstEstimate=true;s.invalidateModelOnUnvoiced=true;
    s.adaptivePitchAnalysis=true;s.allowProvisionalPitch=true;s.preferStableYinOnCrossingConflict=true;
    s.analysisReference=vox::VoiceAnalysisReferencePolicy::stableEnergyChannel;
    s.envelopeProfile=vox::CycleEnvelopeProfile::sourceLineNaturalCubic;s.cycleTransformMode=vox::CycleTransformMode::adaptiveSourceOversampled;
    vox::Controls c;c.pitch=c.formant=12;c.link=false;c.mix=1;c.drive=0;c.gain=1;
    bool exact=true,analysisExact=true,skipsTables=true;unsigned long long rejected=0,correctRejection=0;
    auto common=std::make_unique<vox::RealtimeEngine>();auto real=std::make_unique<vox::RealtimeEngine>();
    common->prepare(48000,s);real->prepare(48000,s);common->reset(c);real->reset(c);
    for(int n=0;n<4800;++n){
        const float x=float(.2*std::sin(6.2831853071795864769*800.*n/48000.+.17));float l,r;
        common->analyze(x,-x,c);real->tick(x,-x,l,r,c);const auto a=common->pitchGuidance(),b=real->pitchGuidance();
        analysisExact &= a.sampleIndex==b.sampleIndex&&a.sourceHz==b.sourceHz&&a.inputPhase==b.inputPhase&&a.outputPhase==b.outputPhase&&a.crossing==b.crossing
            &&a.estimate.frequencyHz==b.estimate.frequencyHz&&a.estimate.updated==b.estimate.updated&&a.observation.voiced==b.observation.voiced;
        skipsTables &= common->observation().modelUpdates==0&&common->observation().targetTableUpdates==0&&!common->observation().modelValid;
    }
    for(int kind=0;kind<13;++kind){
        auto baseline=std::make_unique<vox::RealtimeEngine>();auto candidate=std::make_unique<vox::RealtimeEngine>();auto reference=std::make_unique<vox::RealtimeEngine>();
        baseline->prepare(48000,s);candidate->prepare(48000,s);reference->prepare(48000,s);baseline->reset(c);candidate->reset(c);reference->reset(c);
        for(int n=0;n<2400;++n){
            const float x=float(.2*std::sin(6.2831853071795864769*800.*n/48000.+.17));float al,ar,bl,br;
            reference->analyze(x,-x,c);auto g=reference->pitchGuidance();
            if(kind==0)g.valid=false;if(kind==1)++g.sampleIndex;if(kind==2)g.sampleIndex=n?g.sampleIndex-1:~std::uint64_t(0);
            if(kind==3)g.sampleRate=44100;if(kind==4)g.sourceHz=NAN;if(kind==5)g.inputPhase=-.1;if(kind==6)g.outputPhase=1.;
            if(kind==7)--g.resetEpoch;if(kind==8)++g.capture.intervalSamples;
            if(kind==9)g.capture.blendSamples=0;if(kind==10)g.capture.blendSamples=33;
            if(kind==11){g.capture.due=true;g.capture.serial=0;g.observation.voiced=true;}
            if(kind==12){g.capture.due=true;g.capture.serial=1;g.observation.voiced=false;}
            baseline->tick(x,-x,al,ar,c);candidate->tick(x,-x,bl,br,c,&g);exact &= al==bl&&ar==br;
        }
        rejected+=candidate->guidanceRejected();correctRejection+=candidate->guidanceRejected()==2400;
    }
    bool fast=true;unsigned long long first800=0,first1000=0;
    for(double hz:{800.,1000.}){
        auto guided=std::make_unique<vox::GuidedStereoRealtimeEngine>();guided->prepare(48000,s);guided->reset(c);unsigned long long first=0;
        for(int n=0;n<2400;++n){const float x=float(.2*std::sin(6.2831853071795864769*(hz*n/48000.+.17)));float l,r;guided->tick(x,-x,l,r,c);if(!first&&guided->lane(0).observation().modelValid)first=n+1;}
        if(hz==800)first800=first;else first1000=first;
    }
    fast=first800==171&&first1000==138;
    const bool passed=exact&&analysisExact&&skipsTables&&correctRejection==13&&fast;
    std::printf("{\"passed\":%s,\"invalid_packet_output_exact\":%s,\"analysis_carriers_exact\":%s,\"analysis_skips_tables\":%s,\"invalid_cases\":%llu,\"rejected_packets\":%llu,\"first_models\":[%llu,%llu],\"engine_bytes\":%zu,\"guided_bytes\":%zu}\n",passed?"true":"false",exact?"true":"false",analysisExact?"true":"false",skipsTables?"true":"false",correctRejection,rejected,first800,first1000,sizeof(vox::RealtimeEngine),sizeof(vox::GuidedStereoRealtimeEngine));
    return passed?0:1;
}
