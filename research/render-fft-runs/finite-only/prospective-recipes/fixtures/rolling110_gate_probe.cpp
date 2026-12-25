// Actual rolling engine routing checks. DSP Lab owns compilation and transport.
// Reuse the existing lifecycle harness's C++ allocation interception unchanged.
#define main voxshift_existing_lifecycle_main
#include "realtime_lifecycle_probe.cpp"
#undef main
#include "VoxShiftRenderer.h"
#include "GuidedStereoRealtimeEngine.h"
#include <dsp_lab/benchmark.hpp>
#include <iomanip>
#include <iostream>

#ifndef VOXSHIFT_TEST_RENDER_GATE
#define VOXSHIFT_TEST_RENDER_GATE 1
#endif
#ifndef VOXSHIFT_TEST_BLOCK
#define VOXSHIFT_TEST_BLOCK 128
#endif

namespace {
constexpr double GateTau=6.283185307179586476925286766559;
bool gatePassed=true;
std::uint64_t gateChecks=0,gateFailures=0;
void gateCheck(bool ok,const char* message){
    ++gateChecks;if(!ok){gatePassed=false;if(++gateFailures<=12)std::cerr<<"FAIL: "<<message<<'\n';}
}
struct GateInput{float left,right;};
GateInput gateInput(double hz,std::size_t n,int rate,int stereo=0,bool broadband=false){
    const double phase=GateTau*hz*double(n)/double(rate);
    const double high=broadband?.025*std::sin(GateTau*15000.*double(n)/double(rate)+.43):0.;
    const float left=float(.18*std::sin(phase+.31)+.06*std::sin(3.*phase+.17)+high);
    float right=float(.126*std::sin(phase+.31)+.042*std::sin(3.*phase+.17)+high*.7);
    if(stereo==1)right=-left;
    if(stereo==2)right=0;
    if(stereo==3)return {0,left};
    return {left,right};
}
void gateTick(vox::RealtimeEngine& engine,GateInput input,float& l,float& r,const vox::Controls& c,
              const vox::RealtimePitchGuidance* guidance=nullptr){
    RtScope scope(RtKind::tick);engine.tick(input.left,input.right,l,r,c,guidance);
}
void gateEmit(float value){if(std::fwrite(&value,sizeof value,1,stdout)!=1)std::exit(3);}
}

#if VOXSHIFT_TEST_RENDER_GATE
namespace vox {
struct RealtimeEngineTestAccess {
    static RealtimePitchGuidance evidence(const RealtimeEngine& engine,double hz,bool confirmed){
        RealtimePitchGuidance p;
        p.valid=true;p.sampleIndex=engine.clock_;p.resetEpoch=engine.resetEpoch_;p.sampleRate=engine.rate_;
        p.sourceHz=hz;p.capture.intervalSamples=engine.captureIntervalSamples_;p.capture.blendSamples=1;
        p.inputPhase=RealtimeEngine::wrapPhase(engine.inputPhase_+hz/engine.rate_);
        p.outputPhase=RealtimeEngine::wrapPhase(engine.outputPhase_+2.*hz/engine.rate_);
        p.estimate.updated=p.estimate.ready=p.estimate.voiced=true;
        p.estimate.frequencyHz=hz;p.estimate.confidence=.99;
        p.observation.voiced=true;p.observation.pitchConfirmedAvailable=confirmed;
        p.observation.pitchProvisional=!confirmed;
        p.observation.pitchSource=confirmed?VoicePitchSource::fullRangeYin:VoicePitchSource::crossingProvisional;
        return p;
    }
};
}
namespace {
void gateBoundary(vox::RealtimeEngine& engine){
    vox::Controls c;c.pitch=12;c.formant=-12;
    for(double hz:{65.,109.,std::nextafter(110.,0.),110.,std::nextafter(110.,111.),111.,1000.}){
        for(bool confirmed:{false,true}){
            reset(engine,c);
            const auto packet=vox::RealtimeEngineTestAccess::evidence(engine,hz,confirmed);
            float l=0,r=0;gateTick(engine,{.125f,-.25f},l,r,c,&packet);
            const auto route=engine.renderRoute();
            gateCheck(engine.guidanceUsed(),"boundary fixture uses current external evidence");
            gateCheck(route.eligible==(confirmed&&hz>=110.),"literal inclusive 110 Hz eligibility");
            gateCheck(route.evidenceHz==hz&&route.confirmed==confirmed,"route keeps selected evidence");
            gateCheck(l==.125f&&r==-.25f,"cold evidence does not delay current audio");
        }
    }
}
void gateStatic(vox::RealtimeEngine& engine,int rate,double hz,int stereo,bool broadband=true){
    vox::Controls c;c.pitch=12;c.formant=-12;
    reset(engine,c);
    const auto count=std::size_t(rate*3/5);std::uint64_t eligible=0,active=0,lateEligible=0;
    double error=0.;double minEvidence=1.e30,maxEvidence=0.;bool sourceFullyDry=true;
    for(std::size_t begin=0;begin<count;begin+=VOXSHIFT_TEST_BLOCK){
        for(std::size_t n=begin;n<std::min(count,begin+VOXSHIFT_TEST_BLOCK);++n){
            const auto input=gateInput(hz,n,rate,stereo,broadband&&hz<110.);float l=0,r=0;
            gateTick(engine,input,l,r,c);const auto route=engine.renderRoute();const auto o=engine.observation();
            gateCheck(std::isfinite(l)&&std::isfinite(r),"finite static output");
            gateCheck(engine.latencySamples()==0,"zero queued samples");
            gateCheck(!route.eligible||(route.confirmed&&route.evidenceHz>=110.),"no provisional or low-note eligibility");
            sourceFullyDry=sourceFullyDry&&(l==input.left&&r==input.right);
            if(!route.active)gateCheck(l==input.left&&r==input.right,"inactive route retains full-band current samples");
            if(hz<=90.||(!broadband&&hz<110.))
                gateCheck(l==input.left&&r==input.right,"declared low-note witnesses retain full-band current samples");
            if(stereo==2)gateCheck(r==0.f,"silent right channel remains silent");
            if(stereo==3)gateCheck(l==0.f,"silent left channel remains silent");
            eligible+=route.eligible;active+=route.active;
            if(n>count/2){
                lateEligible+=route.eligible;error+=double(l-input.left)*double(l-input.left)+double(r-input.right)*double(r-input.right);
                if(route.confirmed){minEvidence=std::min(minEvidence,route.evidenceHz);maxEvidence=std::max(maxEvidence,route.evidenceHz);}
            }
            gateCheck(o.modelFailures==0&&o.filterFailures==0&&o.futureReadAttempts==0&&o.staleReadAttempts==0,"ordinary static failures absent");
            gateEmit(l);gateEmit(r);
        }
    }
    const auto o=engine.observation();
    if(hz<=90.||(!broadband&&hz<110.))
        gateCheck(!eligible&&!active&&!o.modelUpdates&&!o.targetTableUpdates,"declared low notes build no cycle or target models");
    if(hz>110.)gateCheck(lateEligible>count/4&&o.modelUpdates>0&&error>1.e-4,"high voice actually receives the effect");
    std::cerr<<"{\"case\":\"static\",\"rate\":"<<rate<<",\"hz\":"<<hz<<",\"stereo\":"<<stereo
        <<",\"broadband\":"<<(broadband&&hz<110.?"true":"false")
        <<",\"source_fully_dry\":"<<(sourceFullyDry?"true":"false")
        <<",\"eligible_frames\":"<<eligible<<",\"model_updates\":"<<o.modelUpdates
        <<",\"late_min_evidence_hz\":"<<minEvidence<<",\"late_max_evidence_hz\":"<<maxEvidence<<"}\n";
}
void gateTransitions(vox::RealtimeEngine& engine,int rate){
    vox::Controls c;c.pitch=-12;c.formant=12;reset(engine,c);
    const std::size_t segment=std::size_t(rate*3/10),total=segment*6;
    std::array<std::uint64_t,6> active{};std::uint64_t updatesAtQuiet=0,retunesAtQuiet=0;
    for(std::size_t n=0;n<total;++n){
        const std::size_t epoch=n/segment,local=n%segment;
        GateInput input{};
        if(epoch==0||epoch==4||epoch==5)input=gateInput(220.,local,rate);
        else if(epoch==1)input=gateInput(82.4,local,rate);
        else if(epoch==2)input=gateInput(local<segment/2?109.:111.,local,rate);
        float l=0,r=0;gateTick(engine,input,l,r,c);auto route=engine.renderRoute();auto o=engine.observation();
        active[epoch]+=route.eligible;
        gateCheck(std::isfinite(l)&&std::isfinite(r),"finite transitions");
        gateCheck(!route.eligible||(route.confirmed&&route.evidenceHz>=110.),"transition evidence respects threshold");
        if((epoch==1||epoch==3)&&local==segment*2/3){updatesAtQuiet=o.modelUpdates;retunesAtQuiet=o.targetTableUpdates;}
        if((epoch==1||epoch==3)&&local>segment*2/3){
            gateCheck(!route.active&&route.wetWeight==0.,"release reaches exact dry endpoint");
            gateCheck(l==input.left&&r==input.right,"low/silent release uses current samples");
            gateCheck(o.modelUpdates==updatesAtQuiet&&o.targetTableUpdates==retunesAtQuiet,"closed route avoids capture and retune");
        }
        gateCheck(!o.modelFailures&&!o.filterFailures&&!o.futureReadAttempts&&!o.staleReadAttempts,"ordinary transition failures absent");
        gateEmit(l);gateEmit(r);
    }
    gateCheck(active[0]&&active[4]&&active[5],"high voice recovers after low notes and silence");
    gateCheck(engine.renderRoute().active,"effect active after recovery");
}
void gateControls(vox::RealtimeEngine& engine,int rate){
    for(int mode=0;mode<3;++mode){
        vox::Controls c;c.pitch=12;c.formant=-12;c.mode=mode;c.drive=.7f;c.mix=.37f;c.gain=.5f;
        auto settings=voxshift_detail::rollingSettings();engine.prepare(float(rate),settings);reset(engine,c);
        auto dry=std::make_unique<vox::RealtimeEngine>();settings.minimumRenderPitchHz=0.;dry->prepare(float(rate),settings);
        auto noShift=c;noShift.pitch=noShift.formant=0;noShift.mode=0;reset(*dry,noShift);
        for(std::size_t n=0;n<std::size_t(rate/5);++n){
            const auto input=gateInput(90.,n,rate);float l=0,r=0,a=0,b=0;
            gateTick(engine,input,l,r,c);gateTick(*dry,input,a,b,noShift);
            gateCheck(l==a&&r==b,"fallback retains Drive/Mix/Output behavior");
        }
        c.bypass=true;reset(engine,c);
        for(int n=0;n<257;++n){const auto input=gateInput(220.,std::size_t(n),rate);float l=0,r=0;gateTick(engine,input,l,r,c);
            gateCheck(l==input.left&&r==input.right,"bypass retains unity current audio");}
    }
    vox::Controls c;c.pitch=12;c.formant=-12;reset(engine,c);
    float l=0,r=0;gateTick(engine,{.25f,-.125f},l,r,c);gateCheck(l==.25f&&r==-.125f,"impulse appears at sample zero");
    for(int n=0;n<511;++n){gateTick(engine,{0,0},l,r,c);gateCheck(l==0&&r==0,"no queued impulse tail");}
    for(double hz:{-1.,1.,64.,1001.,std::numeric_limits<double>::infinity()}){
        auto bad=voxshift_detail::rollingSettings();bad.minimumRenderPitchHz=hz;bool rejected=false;
        try{engine.prepare(float(rate),bad);}catch(const std::invalid_argument&){rejected=true;}
        gateCheck(rejected,"invalid gate setup rejected");
    }
}
void gateSmoothRelease(vox::RealtimeEngine& engine,int rate){
    vox::Controls c;c.pitch=12;c.formant=-12;reset(engine,c);
    const std::size_t warm=std::size_t(rate/5);
    for(std::size_t n=0;n<warm;++n){float l=0,r=0;gateTick(engine,gateInput(220.,n,rate),l,r,c);}
    auto weight=engine.renderRoute().wetWeight;
    gateCheck(weight>.99,"release fixture is fully active first");
    const auto before=engine.observation();
    for(std::size_t n=0;n<std::size_t(rate*3/100);++n){
        const auto input=gateInput(220.,warm+n,rate);
        const auto packet=vox::RealtimeEngineTestAccess::evidence(engine,engine.observation().sourceHz,false);
        float l=0,r=0;gateTick(engine,input,l,r,c,&packet);
        const auto route=engine.renderRoute();
        gateCheck(engine.guidanceUsed()&&!route.eligible,"provisional current-frame guidance closes the route");
        gateCheck(route.wetWeight<=weight,"release envelope is monotonic");
        if(n==0)gateCheck(route.wetWeight>0.&&route.wetWeight<weight,"release does not abruptly discard correction");
        if(n>=std::size_t(rate/200))gateCheck(route.wetWeight<.01,"correction below one percent after five ms");
        if(n>=std::size_t(rate/40))gateCheck(route.wetWeight==0.&&l==input.left&&r==input.right,"release reaches exact current-sample endpoint");
        weight=route.wetWeight;gateEmit(l);gateEmit(r);
    }
    const auto after=engine.observation();
    gateCheck(after.modelUpdates==before.modelUpdates&&after.targetTableUpdates==before.targetTableUpdates,"provisional release never rebuilds tables");
}
void gateGuided(int rate){
    auto engine=std::make_unique<vox::GuidedStereoRealtimeEngine>();
    engine->prepare(float(rate),voxshift_detail::rollingSettings());
    vox::Controls c;c.pitch=12;c.formant=-12;
    for(int fixture=0;fixture<4;++fixture){
        {RtScope scope(RtKind::reset);engine->reset(c);}
        std::array<std::uint64_t,2> lateEligible{};
        const auto count=std::size_t(rate*3/10);
        for(std::size_t n=0;n<count;++n){
            const bool mixed=fixture==3;
            auto input=gateInput(fixture==0||mixed?90.:220.,n,rate,fixture==2?1:0);
            if(mixed)input.right=gateInput(220.,n,rate).right;
            float l=0,r=0;{RtScope scope(RtKind::tick);engine->tick(input.left,input.right,l,r,c);}
            const auto a=engine->lane(0).renderRoute(),b=engine->lane(1).renderRoute();
            gateCheck(std::isfinite(l)&&std::isfinite(r)&&engine->latencySamples()==0,"guided finite zero-queue output");
            gateCheck((!a.eligible||(a.confirmed&&a.evidenceHz>=110.))&&
                (!b.eligible||(b.confirmed&&b.evidenceHz>=110.)),"both guided lanes respect their selected evidence");
            if(!a.active)gateCheck(l==input.left,"guided inactive left is current dry");
            if(!b.active)gateCheck(r==input.right,"guided inactive right is current dry");
            if(fixture==0)gateCheck(l==input.left&&r==input.right,"guided low coherent voice stays dry");
            if(n>=count/2){lateEligible[0]+=a.eligible;lateEligible[1]+=b.eligible;}
            const auto o=engine->observation();
            gateCheck(!o.modelFailures&&!o.filterFailures&&!o.futureReadAttempts&&!o.staleReadAttempts,"guided ordinary failure counters absent");
            gateEmit(l);gateEmit(r);
        }
        if(fixture==0||fixture==3)gateCheck(lateEligible[0]==0,"guided low left remains ineligible after acquisition");
        else gateCheck(lateEligible[0]>count/4,"guided high left becomes eligible");
        if(fixture==0)gateCheck(lateEligible[1]==0&&!engine->observation().modelUpdates,"guided low pair builds no models");
        else gateCheck(lateEligible[1]>count/4,"guided high right becomes eligible");
    }
}
int gateFunctional(){
    auto engine=std::make_unique<vox::RealtimeEngine>();
    for(int rate:{44100,48000}){
        engine->prepare(float(rate),voxshift_detail::rollingSettings());gateBoundary(*engine);
        for(double hz:{65.,90.,109.5,110.,110.5,220.,800.})gateStatic(*engine,rate,hz,0);
        gateStatic(*engine,rate,109.5,0,false);
        for(int stereo:{1,2,3}){gateStatic(*engine,rate,90.,stereo);gateStatic(*engine,rate,220.,stereo);}
        gateTransitions(*engine,rate);gateControls(*engine,rate);gateSmoothRelease(*engine,rate);
        gateGuided(rate);
    }
    const auto alloc=allocation[1]+allocation[2],freed=deallocation[1]+deallocation[2];
    gateCheck(alloc==0&&freed==0,"tick and reset allocate/free nothing");
    {RtScope scope(RtKind::tick);auto* p=::operator new(32);::operator delete(p);}
    gateCheck(allocation[1]+allocation[2]==alloc+1&&deallocation[1]+deallocation[2]==freed+1,"allocation interception positive control");
    std::cerr<<"{\"passed\":"<<(gatePassed?"true":"false")<<",\"checks\":"<<gateChecks
        <<",\"failures\":"<<gateFailures<<",\"processing_allocations\":"<<alloc<<",\"processing_frees\":"<<freed<<"}\n";
    return gatePassed?0:1;
}
}
#endif

int main(int argc,char** argv){
    (void)argc;(void)argv;
#if VOXSHIFT_TEST_RENDER_GATE
    return gateFunctional();
#else
    return 2;
#endif
}
