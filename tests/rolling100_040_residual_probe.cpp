// Actual engine opt-in phase integration. Synthetic input; no host/private audio.
#define VOXSHIFT_REALTIME_TEST_ACCESS 1
#include "LowLatencyVoiceEngine.h"
#include <cstdlib>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <new>
#include <limits>
#include <string>
#include <vector>

namespace {
bool watch=false;std::size_t allocs=0,deallocs=0;
constexpr double tau=vox::CyclePhasePolicy::tau;
using C=std::complex<double>;
double phaseDistance(C a,C b){return std::abs(std::arg(a*std::conj(b)))/tau;}
C unit(C x){return std::abs(x)>0.?x/std::abs(x):C{};}
}
void* operator new(std::size_t n){if(watch)++allocs;if(void* p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void* p)noexcept{if(watch&&p)++deallocs;std::free(p);}
void operator delete[](void* p)noexcept{::operator delete(p);}
void* operator new(std::size_t n,std::align_val_t a){if(watch)++allocs;void* p=nullptr;if(posix_memalign(&p,std::size_t(a),n?n:std::size_t(a)))throw std::bad_alloc();return p;}
void* operator new[](std::size_t n,std::align_val_t a){return ::operator new(n,a);}
void operator delete(void* p,std::align_val_t)noexcept{if(watch&&p)++deallocs;std::free(p);}
void operator delete[](void* p,std::align_val_t a)noexcept{::operator delete(p,a);}

namespace vox {
struct RealtimeEngineTestAccess {
    static void tracker(RealtimeEngine& e,double hz){e.hz_=hz;e.pitchCoefficient_=0.;}
    static C audible(RealtimeEngine& e,bool target){
        const auto& a=e.generations_[std::size_t(e.previous_)];const auto& b=e.generations_[std::size_t(e.current_)];
        CyclePhasePolicy::StereoC1 out{};
        if(!CyclePhasePolicy::audible({target?a.targetC1:a.sourceC1,target?a.targetPhaseOffset:a.phaseOffset,a.valid},
            {target?b.targetC1:b.sourceC1,target?b.targetPhaseOffset:b.phaseOffset,b.valid},e.observation_.tableBlendWeight,out))return {};
        return out.coefficient[0]*std::polar(1.,tau*(target?e.outputPhase_:e.inputPhase_));
    }
    static bool p1Origins(RealtimeEngine& e){
        for(const auto& g:e.generations_)if(g.valid&&g.targetPhaseOffset!=g.phaseOffset)return false;
        return e.sourcePhase_.logicalKappaCycles()==0.;
    }
    static bool originalC1(RealtimeEngine& e){
        const auto& g=e.generations_[std::size_t(e.current_)];
        for(std::size_t c=0;c<2;++c)if(g.sourceC1.coefficient[c]!=g.channel[c].spectrum[1])return false;
        return true;
    }
    static double kappa(RealtimeEngine& e){return e.sourcePhase_.logicalKappaCycles();}
    static bool qualified(RealtimeEngine& e){return e.sourcePhase_.hasAnchor();}
    static bool capture(RealtimeEngine& e,std::uint64_t clock,double leftPhase,double rightPhase,double S=2.,int harmonic=1,double inputPhase=0.){
        // Controlled capture fault fixture: fill REAL chronological raw support,
        // then call the unchanged production capture/target/blend integration.
        e.clock_=clock;e.hz_=187.5;e.inputPhase_=std::remainder(double(clock)/256.+inputPhase,1.);
        for(auto& c:e.channels_)c.raw.reset();
        for(std::size_t age=e.historyCapacity_;age>0;--age){
            const double n=double(clock)-double(age)+1.;
            e.channels_[0].raw.write(.2*std::sin(tau*(harmonic*n/256.+leftPhase)));
            e.channels_[1].raw.write(.2*std::sin(tau*(harmonic*n/256.+rightPhase)));
        }
        e.sourcePhaseScaleSamples_=240;e.sourcePhaseScaleSum_=S*240.;
        return e.captureCycle(S>0.?S:1.,1.2);
    }
};
}
namespace {
using A=vox::RealtimeEngineTestAccess;
struct Run {
    C finalTarget{},finalSource{},anchorTarget{},anchorTruth{};
    double maxStep=0,maxBoundaryStep=0,maxVibratoPhaseError=0,maxMeanError=0,maxKappa=0;
    double maxP1SourcePhaseError=0.,observedTargetHz=0.;
    std::uint64_t advances=0,seeds=0,reseeds=0,failures=0,capped=0,frames=0,allocations=0,deallocations=0;
    std::uint64_t hash=1469598103934665603ULL;
    bool p1Exact=true,original=true,finite=true,history=true,qualified=false;
};
Run run(double P,int mode,int motion,bool residual=true,bool antiphase=false,double rate=48000.,bool dynamic=false,std::size_t block=1){
    vox::RealtimeSettings s;s.stabilizeTargetPhase=true;s.scaleSourcePhaseResiduals=residual;
    s.maxCaptureIntervalMs=5.;s.minimumPitchWindowPeriods=1.;s.invalidateModelOnUnvoiced=true;
    if(antiphase)s.analysisReference=vox::VoiceAnalysisReferencePolicy::stableEnergyChannel;
    vox::RealtimeEngine e;e.prepare(float(rate),s);
    vox::Controls c;c.pitch=float(12.*std::log2(P));c.formant=5.;c.mix=1;c.gain=1;c.mode=mode;
    Run r;r.frames=std::uint64_t(rate*.40);std::uint64_t lastCapture=0;double sum=0.;std::uint64_t count=0;
    double theta=.17,lastOutput=0.,phaseSum=0.;std::uint64_t phaseCount=0;C lastTarget{};
    bool haveOutput=false,haveAnchor=false;
    const auto ab=allocs,db=deallocs;watch=true;e.reset(c);
    for(std::uint64_t begin=0;begin<r.frames;begin+=block)for(std::uint64_t n=begin;n<std::min<std::uint64_t>(r.frames,begin+block);++n){
        const double t=double(n)/rate;
        const bool event=t>=.18&&t<.181;
        const double actual=motion==1&&event?250.:200.;
        const double tracker=motion==2&&event?(mode?201.:250.):200.;
        const double v=motion>=3?200.*t+(4./(tau*5.))*(1.-std::cos(tau*5.*t))+.17:theta;
        const double sourcePhase=motion>=3?v:theta;
        const double trackerHz=motion>=3?200.+4.*std::sin(tau*5.*(t-.027)):tracker;
        if(motion!=4)A::tracker(e,trackerHz);
        if(dynamic)c.pitch=((n/7)%2)?12.f:-12.f;
        const float x=float(.2*std::sin(tau*sourcePhase));float l,rr;
        e.tick(x,antiphase?-x:x,l,rr,c);
        theta+=actual/rate;
        const auto o=e.observation();sum+=mode?0.:o.pitchRatio;++count;
        for(double value:{double(l),double(rr),o.sourcePhaseLogicalKappaCycles,o.sourcePhaseDeltaBetaCycles}){
            std::uint64_t bits;std::memcpy(&bits,&value,8);r.hash^=bits;r.hash*=1099511628211ULL;
        }
        if(o.sourcePhaseCaptureSample!=lastCapture&&o.sourcePhaseQualified){
            if(o.sourcePhaseAdvances>0&&count==o.sourcePhaseIntervalSamples)
                r.maxMeanError=std::max(r.maxMeanError,std::abs(sum/double(count)-o.sourcePhaseIntervalMeanScale));
            sum=0.;count=0;lastCapture=o.sourcePhaseCaptureSample;
        }
        if(o.modelValid&&residual){
            r.original&=A::originalC1(e);
            if(P==1.&&mode==0&&!dynamic)r.p1Exact&=A::p1Origins(e);
        }
        if(t>.10){
            const auto target=A::audible(e,true);
            if(std::abs(target)>1.e-8&&std::abs(lastTarget)>1.e-8){phaseSum+=std::arg(target*std::conj(lastTarget))/tau;++phaseCount;}
            lastTarget=target;
            if(P==1.&&mode==0&&!dynamic&&residual&&std::abs(target)>1.e-8)
                r.maxP1SourcePhaseError=std::max(r.maxP1SourcePhaseError,phaseDistance(target,A::audible(e,false)));
            if(o.sourcePhaseQualified&&std::abs(target)>1.e-8){
                if(!haveAnchor){r.anchorTarget=unit(target);r.anchorTruth=std::polar(1.,tau*P*sourcePhase);haveAnchor=true;}
                if(motion>=3){const C expected=r.anchorTarget*std::polar(1.,tau*P*sourcePhase)*std::conj(r.anchorTruth);
                    r.maxVibratoPhaseError=std::max(r.maxVibratoPhaseError,phaseDistance(target,expected));}
            }
            if(haveOutput){const double step=std::abs(double(l)-lastOutput);r.maxStep=std::max(r.maxStep,step);
                if(o.sourceTableAgeSamples<2.)r.maxBoundaryStep=std::max(r.maxBoundaryStep,step);}
            lastOutput=l;haveOutput=true;
        }
        r.maxKappa=std::max(r.maxKappa,std::abs(o.sourcePhaseLogicalKappaCycles));
        r.finite&=std::isfinite(l)&&std::isfinite(rr)&&std::isfinite(o.sourcePhaseLogicalKappaCycles);
        r.history&=o.futureReadAttempts==0&&o.staleReadAttempts==0&&o.filterFailures==0;
        r.finalTarget=A::audible(e,true);r.finalSource=A::audible(e,false);
        r.advances=o.sourcePhaseAdvances;r.seeds=o.sourcePhaseSeeds;r.reseeds=o.sourcePhaseReseeds;
        r.failures=o.sourcePhaseFailures;r.capped=o.sourcePhaseCappedSamples;r.qualified=o.sourcePhaseQualified;
    }
    r.observedTargetHz=phaseCount?phaseSum*rate/double(phaseCount):0.;
    e.reset(c);watch=false;r.allocations=allocs-ab;r.deallocations=deallocs-db;return r;
}
void printRun(const char* name,const Run& r,bool comma=true){
    std::cout<<(comma?",":"")<<"{\"name\":\""<<name<<"\",\"frames\":"<<r.frames
      <<",\"advances\":"<<r.advances<<",\"seeds\":"<<r.seeds<<",\"reseeds\":"<<r.reseeds<<",\"failures\":"<<r.failures
      <<",\"max_output_step\":"<<r.maxStep<<",\"max_capture_step\":"<<r.maxBoundaryStep<<",\"max_vibrato_phase_error_cycles\":"<<r.maxVibratoPhaseError
      <<",\"max_P1_source_model_phase_error\":"<<r.maxP1SourcePhaseError<<",\"observed_target_hz\":"<<r.observedTargetHz
      <<",\"output_step_gate\":"<<(r.maxStep<.06?"true":"false")<<",\"vibrato_phase_gate\":"<<(r.maxVibratoPhaseError<.012?"true":"false")
      <<",\"max_interval_mean_error\":"<<r.maxMeanError<<",\"max_abs_kappa\":"<<r.maxKappa<<",\"p1_exact\":"<<(r.p1Exact?"true":"false")
      <<",\"original_source_c1\":"<<(r.original?"true":"false")<<",\"finite\":"<<(r.finite?"true":"false")
      <<",\"safe_history\":"<<(r.history?"true":"false")<<",\"cpp_allocations\":"<<r.allocations<<",\"cpp_deallocations\":"<<r.deallocations<<"}";
}
}
int main(){
    std::cout<<std::setprecision(17)<<"{\"cases\":[";
    bool success=true,functional=true;double trackerError=0.,sourceError=0.,absoluteError=0.,lockedWitness=0.;bool first=true;
    for(double P:{.5,1.,2.}){
        const auto base=run(P,0,0);const auto source=run(P,0,1);const auto tracker=run(P,0,2);const auto vibrato=run(P,0,3);
        const double te=phaseDistance(tracker.finalTarget,base.finalTarget);
        const double se=phaseDistance(source.finalTarget,base.finalTarget*std::polar(1.,tau*P*.05));
        trackerError=std::max(trackerError,te);sourceError=std::max(sourceError,se);
        success&=te<2.e-8&&se<2.e-8;functional&=te<2.e-8&&se<2.e-8&&std::abs(base.observedTargetHz-P*200.)<2.e-8;
        const std::string prefix="manual-"+std::to_string(P);
        for(const auto& pair:std::vector<std::pair<std::string,Run>>{{prefix+"-constant",base},{prefix+"-true-excursion",source},{prefix+"-tracker-excursion",tracker},{prefix+"-vibrato",vibrato}}){
            printRun(pair.first.c_str(),pair.second,!first);first=false;const auto& r=pair.second;
            functional&=r.finite&&r.history&&r.p1Exact&&r.original&&r.allocations==0&&r.deallocations==0&&r.advances>10&&r.failures==0&&r.maxMeanError==0.&&r.maxP1SourcePhaseError<2e-12;
            success&=r.finite&&r.history&&r.p1Exact&&r.original&&r.allocations==0&&r.deallocations==0&&r.advances>10&&r.failures==0&&r.maxStep<.06&&r.maxMeanError==0.&&r.maxVibratoPhaseError<.012;
        }
    }
    for(double P:{1.,2.}){
        const auto r=run(P,0,4);const std::string name="real-tracker-vibrato-"+std::to_string(P);printRun(name.c_str(),r);
        functional&=r.finite&&r.history&&r.original&&r.p1Exact&&r.failures==0&&r.advances>10&&r.allocations==0&&r.deallocations==0&&r.maxP1SourcePhaseError<2e-12;
        success&=r.maxVibratoPhaseError<.012&&r.maxStep<.06;
    }
    const auto lockedBase=run(2.,0,0,false),lockedTracker=run(2.,0,2,false);
    lockedWitness=phaseDistance(lockedTracker.finalTarget,lockedBase.finalTarget);success&=lockedWitness>.08;functional&=lockedWitness>.08;
    for(int mode:{1,2}){
        const auto base=run(1.,mode,0),source=run(1.,mode,1),tracker=run(1.,mode,2);
        const double err=std::max(phaseDistance(source.finalTarget,base.finalTarget),phaseDistance(tracker.finalTarget,base.finalTarget));
        absoluteError=std::max(absoluteError,err);success&=err<2.e-8;functional&=err<2.e-8;
        printRun(mode==1?"quantize-true-excursion":"robot-true-excursion",source);
        printRun(mode==1?"quantize-tracker-excursion":"robot-tracker-excursion",tracker);
        functional&=source.failures==0&&tracker.failures==0&&source.allocations==0&&tracker.allocations==0;
        success&=source.failures==0&&tracker.failures==0&&source.allocations==0&&tracker.allocations==0&&source.maxStep<.06&&tracker.maxStep<.06;
    }
    const auto dynamic=run(1.,0,0,true,false,48000.,true);printRun("rapid-P-constant-beta",dynamic);
    functional&=dynamic.maxKappa<2.e-10&&dynamic.maxMeanError==0.&&dynamic.finite;
    success&=dynamic.maxKappa<2.e-10&&dynamic.maxMeanError==0.&&dynamic.finite&&dynamic.maxStep<.06;
    const auto anti=run(2.,0,1,true,true);printRun("antiphase-source-excursion",anti);
    success&=anti.advances>10&&anti.failures==0&&anti.history;
    functional&=anti.advances>10&&anti.failures==0&&anti.history;
    std::cout<<"],\"phase_witness\":{\"tracker_excursion_max_final_error_cycles\":"<<trackerError
      <<",\"true_excursion_max_final_error_cycles\":"<<sourceError<<",\"absolute_modes_max_error_cycles\":"<<absoluteError
      <<",\"legacy_lock_tracker_error_cycles\":"<<lockedWitness<<"},\"contracts\":{";
    bool contractsFirst=true;
    auto check=[&](const char* name,bool v){std::cout<<(contractsFirst?"":",")<<"\""<<name<<"\":"<<(v?"true":"false");contractsFirst=false;success&=v;functional&=v;};
    vox::RealtimeSettings s;s.stabilizeTargetPhase=true;s.scaleSourcePhaseResiduals=true;
    vox::RealtimeEngine e;e.prepare(48000.f,s);
    check("capture_seed",A::capture(e,4096,.1,.1)&&e.observation().sourcePhaseSeeds==1);
    check("capture_advance",A::capture(e,4336,.11,.11)&&e.observation().sourcePhaseAdvances==1);
    const double prior=A::kappa(e);
    check("gap_rejected",A::capture(e,6000,.12,.12)&&!e.observation().sourcePhaseQualified&&e.observation().sourcePhaseGapFailures==1&&A::kappa(e)==prior);
    check("gap_explicit_keep_kappa_reseed",A::capture(e,6240,.13,.13)&&e.observation().sourcePhaseQualified&&e.observation().sourcePhaseReseeds==1&&A::kappa(e)==prior);
    check("incoherent_rejected",A::capture(e,6480,.23,.03)&&!e.observation().sourcePhaseQualified&&e.observation().sourcePhaseIncoherent==1);
    check("incoherent_reseed",A::capture(e,6720,.24,.04)&&e.observation().sourcePhaseQualified&&e.observation().sourcePhaseReseeds==2);
    check("missing_C1_explicit",A::capture(e,6960,.1,.1,2.,2)&&!e.observation().sourcePhaseQualified&&e.observation().sourcePhaseMissingFundamental>0);
    check("missing_C1_reseed",A::capture(e,7200,.25,.05)&&e.observation().sourcePhaseQualified&&e.observation().sourcePhaseReseeds==3);
    check("nonmonotonic_clock_rejected",A::capture(e,7199,.25,.05)&&!e.observation().sourcePhaseQualified&&e.observation().sourcePhaseClockFailures==1);
    A::capture(e,7440,.25,.05);
    check("phase_increment_rejected",A::capture(e,7680,.60,.40)&&!e.observation().sourcePhaseQualified&&e.observation().sourcePhaseIncrementFailures==1);
    A::capture(e,7920,.60,.40);
    const auto initial=e.observation();const double initialKappa=A::kappa(e);double phase=.60;
    bool wraps=true;for(int i=1;i<=400;++i){phase+=.03125;A::capture(e,7920+240*i,phase,phase-.20);wraps&=e.observation().sourcePhaseQualified;}
    check("repeated_wrap_logical_history",wraps&&std::abs(A::kappa(e)-initialKappa-12.5)<2.e-12&&e.observation().sourcePhaseAdvances==initial.sourcePhaseAdvances+400);
    e.reset();check("reset_clears_history",A::kappa(e)==0.&&!A::qualified(e)&&e.observation().sourcePhaseSeeds==0);
    // Qualifying only the target flag cannot activate the new integration.
    s.stabilizeTargetPhase=false;e.prepare(48000.f,s);A::capture(e,4096,.1,.1);A::capture(e,4336,.2,.2);
    check("flag_requires_target_stabilization",!e.observation().sourcePhaseEnabled&&e.observation().sourcePhaseSeeds==0&&A::kappa(e)==0.);
    bool partitionEqual=true;for(std::size_t block:{37,128,511}){
        const auto other=run(1.,0,0,true,false,48000.,true,block);partitionEqual&=other.hash==dynamic.hash;
    }
    check("callback_partitions_exact",partitionEqual);
    s.stabilizeTargetPhase=true;s.maxCaptureIntervalMs=5.;s.minimumPitchWindowPeriods=1.;s.invalidateModelOnUnvoiced=true;
    e.prepare(8000.f,s);vox::Controls cap;cap.pitch=36;cap.formant=5;e.reset(cap);
    for(int n=0;n<2400;++n){A::tracker(e,475.);const float x=float(.2*std::sin(tau*475.*n/8000.));float l,r;e.tick(x,x,l,r,cap);}
    check("capped_output_clock_never_qualified",e.observation().sourcePhaseCappedSamples>0&&e.observation().sourcePhaseFallbacks>0&&!e.observation().sourcePhaseQualified&&e.observation().sourcePhaseSeeds==0);
    e.prepare(48000.f,s);vox::Controls revoice;revoice.pitch=12;revoice.formant=5;e.reset(revoice);
    const auto breakAlloc=allocs,breakDealloc=deallocs;watch=true;
    for(int n=0;n<16800;++n){A::tracker(e,200.);const bool voiced=n<6000||n>=10800;const float x=voiced?float(.2*std::sin(tau*200.*n/48000.)):0.f;float l,r;e.tick(x,x,l,r,revoice);}
    watch=false;
    check("unvoiced_reacquisition_explicit_reseed",e.observation().sourcePhaseUnvoicedBreaks>0&&e.observation().sourcePhaseReseeds>0&&e.observation().sourcePhaseQualified);
    check("revoice_tick_no_allocations",allocs==breakAlloc&&deallocs==breakDealloc);
    bool bypass=true;
    for(int rate:{8000,44100,48000,96000,192000})for(bool residual:{false,true}){
        s.scaleSourcePhaseResiduals=residual;e.prepare(float(rate),s);vox::Controls c;c.pitch=7;c.formant=-5;c.drive=1;c.gain=4;c.mix=1;c.bypass=true;c.mode=2;e.reset(c);
        const float tiny=std::numeric_limits<float>::denorm_min();
        for(float x:{.25f,tiny,1.e-20f,0.f}){float l,r;e.tick(x,-x,l,r,c);bypass&=l==x&&r==-x;}
    }
    check("036_exact_settled_bypass_preserved",bypass);
    // Allocation hook positive controls, including aligned new/delete.
    const auto ab=allocs,db=deallocs;watch=true;void* p=::operator new(16);::operator delete(p);
    p=::operator new(64,std::align_val_t(64));::operator delete(p,std::align_val_t(64));watch=false;
    check("allocation_hook_positive_control",allocs-ab==2&&deallocs-db==2);
    std::cout<<"},\"functional_passed\":"<<(functional?"true":"false")<<",\"passed\":"<<(success?"true":"false")<<"}\n";return success?0:1;
}
