// SPDX-License-Identifier: MIT
// Native lifecycle probe of the ACTUAL consumer owner; no copied setup/DSP.
#include "VoxShiftRuntimePolicy.h"
#include <array>
#include <cfenv>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <new>

namespace allocation_probe {
bool enabled=false,failNext=false;
std::uint64_t allocations=0,deletions=0,injectedFailures=0;
void beforeNew(){
    if(!enabled)return;
    ++allocations;
    if(failNext){failNext=false;++injectedFailures;throw std::bad_alloc();}
}
struct Counts{std::uint64_t allocations=0,deletions=0,injected=0;};
void begin(){allocations=deletions=injectedFailures=0;enabled=true;}
Counts end(){enabled=false;failNext=false;return {allocations,deletions,injectedFailures};}
}
void* operator new(std::size_t bytes){allocation_probe::beforeNew();if(void*p=std::malloc(bytes?bytes:1))return p;throw std::bad_alloc();}
void operator delete(void*p)noexcept{if(p&&allocation_probe::enabled)++allocation_probe::deletions;std::free(p);}
void* operator new[](std::size_t bytes){return ::operator new(bytes);}
void operator delete[](void*p)noexcept{::operator delete(p);}
void operator delete(void*p,std::size_t)noexcept{::operator delete(p);}
void operator delete[](void*p,std::size_t)noexcept{::operator delete(p);}
void* operator new(std::size_t bytes,std::align_val_t alignment){
    allocation_probe::beforeNew();void*p=nullptr;
    if(posix_memalign(&p,static_cast<std::size_t>(alignment),bytes?bytes:1)==0)return p;
    throw std::bad_alloc();
}
void* operator new[](std::size_t bytes,std::align_val_t alignment){return ::operator new(bytes,alignment);}
void operator delete(void*p,std::align_val_t)noexcept{::operator delete(p);}
void operator delete[](void*p,std::align_val_t alignment)noexcept{::operator delete(p,alignment);}
void operator delete(void*p,std::size_t,std::align_val_t alignment)noexcept{::operator delete(p,alignment);}
void operator delete[](void*p,std::size_t,std::align_val_t alignment)noexcept{::operator delete(p,alignment);}

using Owner=vox::runtime_policy::FftPitchSetupOwner;
namespace rt=dsp_lab::runtime;
namespace ex=rt::experimental;
static unsigned checks=0,failures=0;
static void check(bool condition,const char*name){++checks;if(!condition){++failures;std::printf("FAIL %s\n",name);}}
static void noHeap(const allocation_probe::Counts&c,const char*name){check(c.allocations==0&&c.deletions==0&&c.injected==0,name);}
static std::uint64_t bits(double value){std::uint64_t result=0;std::memcpy(&result,&value,sizeof result);return result;}
static rt::RollingYinConfig config(double rate,std::size_t window,std::size_t cadence){
    rt::RollingYinConfig c;c.sampleRate=rate;c.windowSamples=window;c.estimateCadence=cadence;
    c.minHz=65.;c.maxHz=1000.;c.threshold=.15;c.silenceRms=1.e-5;return c;
}
struct Snapshot{
    const Owner::Shared* pointer=nullptr;
    std::array<std::uint64_t,16> fields{};
    std::array<std::uint64_t,4097> normalized{};
};
static Snapshot snapshot(const Owner&owner){
    Snapshot view;view.pointer=owner.suspendedFftTracker();const auto&r=owner.result();
    view.fields={{owner.prepared(),owner.ready(),owner.minimumLag(),owner.maximumLag(),owner.requiredHistorySamples(),
        r.ready,r.updated,r.voiced,r.samplesSeen,r.estimateSample,bits(r.frequencyHz),bits(r.periodSamples),bits(r.confidence),bits(r.rms),
        view.pointer?view.pointer->rawObservation().query.sample:0,
        view.pointer?std::uint64_t(view.pointer->rawObservation().status):0}};
    for(std::size_t lag=0;lag<=owner.maximumLag()+1;++lag)view.normalized[lag]=bits(owner.normalizedDifferenceAtLag(lag));
    return view;
}
static bool same(const Snapshot&a,const Snapshot&b){return a.pointer==b.pointer&&a.fields==b.fields&&a.normalized==b.normalized;}
static unsigned feed(Owner&owner,std::size_t frames,bool constant){
    unsigned queries=0;
    for(std::size_t i=0;i<frames;++i){
        const auto phase=i%200;
        const double sample=constant?.25:(phase<100?double(phase)-50.:150.-double(phase))/64.;
        if(owner.push(sample).updated)++queries;
    }
    return queries;
}
static void policy(const Owner&owner,std::size_t window,std::size_t lastLag,std::size_t n,std::size_t cadence,std::uint64_t budget){
    const auto*shared=owner.suspendedFftTracker();check(shared!=nullptr,"prepared owner exposes suspended shared borrow");
    if(!shared)return;
    const auto&o=shared->options();
    check(o.curve.window==window&&o.curve.lastLag==lastLag&&o.curve.fftSize==n&&o.curve.queryCadence==cadence,"actual consumer/shared geometry");
    check(o.curve.literalPairBudget==budget,"actual caller-scaled literal work cap");
    check(o.curve.inputMagnitudeBound==1024.&&o.curve.centering==ex::FftYinCentering::newestSample&&o.curve.pairedMagnitudeRatio==16777216.,"frozen caller bound/centering/ratio policy");
    check(o.curve.pairDecline==ex::FftYinPairDeclineAction::independentTransforms&&o.curve.literalPolicy==ex::FftYinLiteralPolicy::suspiciousLags,"frozen fallback/repair policy");
    check(o.curve.nearZeroAbsolute==1.e-12&&o.curve.nearZeroRelativeEnergy==1.e-12&&o.uncertified==ex::FftYinUncertifiedCurveUse::diagnosticOptIn,"frozen diagnostic guards/trust decision");
}

int main(){
    std::fenv_t environment{};check(std::feholdexcept(&environment)==0,"mask/save standard FP environment");
    check(std::fesetround(FE_TONEAREST)==0,"explicit RNE for owner correctness");
    allocation_probe::Counts initial{},unprepared{},hot44{},reset44{},invalidSetup{},failedNew{},continuation{},setup48{},hot48{},setup96{},hot96{},teardown{},witness{};
    {
        Owner owner;
        allocation_probe::begin();
        owner.reset();const auto empty=owner.push(.25);
        const bool emptyOkay=!owner.prepared()&&!owner.ready()&&owner.minimumLag()==0&&owner.maximumLag()==0&&owner.requiredHistorySamples()==0
            &&owner.suspendedFftTracker()==nullptr&&!empty.ready&&!empty.updated&&empty.samplesSeen==0&&std::isnan(owner.normalizedDifferenceAtLag(0));
        unprepared=allocation_probe::end();check(emptyOkay,"unprepared push/reset/getters remain honest");noHeap(unprepared,"unprepared operations new/delete zero");
        const auto c44=config(44100.,704,29);
        allocation_probe::begin();owner.prepare(c44);initial=allocation_probe::end();
        check(initial.allocations>0&&initial.deletions==0,"initial setup allocation is visible outside hot path");
        check(owner.prepared()&&!owner.ready()&&owner.minimumLag()==45&&owner.maximumLag()==678&&owner.requiredHistorySamples()==1383,"44.1k prepared geometry");
        policy(owner,704,679,2048,29,16384);
        allocation_probe::begin();const auto q44=feed(owner,1412,false);hot44=allocation_probe::end();
        check(q44==2&&owner.ready()&&owner.result().samplesSeen==1412&&owner.result().estimateSample==1412,"44.1k real query clock/readiness");
        check(owner.suspendedFftTracker()->rawObservation().query.computed,"nonconstant FFT query actually computed");
        check(owner.suspendedFftTracker()->rawObservation().query.work.literalPairs<=16384,"actual query respects literal work cap");
        noHeap(hot44,"44.1k pushes including FFT queries new/delete zero");
        const auto beforeInvalid=snapshot(owner);auto unsupported=c44;unsupported.windowSamples=8192;
        bool rejected=false;allocation_probe::begin();try{owner.prepare(unsupported);}catch(const std::invalid_argument&){rejected=true;}
        invalidSetup=allocation_probe::end();check(rejected&&same(beforeInvalid,snapshot(owner)),"unsupported reprepare preserves owner/state/complete curve");
        allocation_probe::begin();const auto qContinue=feed(owner,29,true);continuation=allocation_probe::end();
        check(qContinue==1&&owner.result().estimateSample==1441,"prior history/cadence survives rejected setup");noHeap(continuation,"post-failure continuation new/delete zero");
        const auto beforeFailure=snapshot(owner);bool badAlloc=false;
        allocation_probe::begin();allocation_probe::failNext=true;
        try{owner.prepare(config(48000.,768,32));}catch(const std::bad_alloc&){badAlloc=true;}
        failedNew=allocation_probe::end();
        check(badAlloc&&failedNew.injected==1&&failedNew.allocations==1&&failedNew.deletions==0,"injected first setup-new failure is observed");
        check(same(beforeFailure,snapshot(owner)),"bad_alloc reprepare preserves prior owner/state/complete curve");
        allocation_probe::begin();const auto qAfterNew=feed(owner,29,true);auto postNew=allocation_probe::end();
        check(qAfterNew==1&&owner.result().estimateSample==1470,"query history survives injected new failure");noHeap(postNew,"post-new-failure push new/delete zero");
        const auto*beforeReset=owner.suspendedFftTracker();allocation_probe::begin();owner.reset();reset44=allocation_probe::end();
        check(owner.suspendedFftTracker()==beforeReset&&owner.prepared()&&!owner.ready()&&owner.result().samplesSeen==0&&std::isnan(owner.normalizedDifferenceAtLag(0)),"reset retains prepared allocation but drops all evidence");
        noHeap(reset44,"reset never allocates or deletes");
        allocation_probe::begin();owner.prepare(config(48000.,768,32));setup48=allocation_probe::end();
        check(setup48.allocations>0&&setup48.deletions>0&&owner.requiredHistorySamples()==1507&&owner.minimumLag()==48&&owner.maximumLag()==738,"48k reprepare replaces prepared owner during setup");
        policy(owner,768,739,2048,32,17874);
        allocation_probe::begin();const auto q48=feed(owner,1539,true);owner.reset();hot48=allocation_probe::end();
        check(q48==2&&owner.prepared()&&!owner.ready(),"48k queries/reset supported");noHeap(hot48,"48k push/reset new/delete zero");
        allocation_probe::begin();owner.prepare(config(96000.,1504,64));setup96=allocation_probe::end();
        check(setup96.allocations>0&&setup96.deletions>0&&owner.requiredHistorySamples()==2981&&owner.minimumLag()==96&&owner.maximumLag()==1476,"96k capacity and setup replacement");
        policy(owner,1504,1477,4096,64,35003);
        allocation_probe::begin();const auto q96=feed(owner,3045,true);owner.reset();hot96=allocation_probe::end();
        check(q96==2&&owner.prepared()&&!owner.ready(),"96k queries/reset supported");noHeap(hot96,"96k push/reset new/delete zero");
        allocation_probe::begin();
    }
    teardown=allocation_probe::end();check(teardown.allocations==0&&teardown.deletions==1,"owner destruction frees retained shared allocation outside processing");
    allocation_probe::begin();void*control=::operator new(8);::operator delete(control);witness=allocation_probe::end();
    check(witness.allocations==1&&witness.deletions==1,"allocation/deletion hook positive control");
    check(std::fesetenv(&environment)==0,"restore standard FP environment");
    const auto print=[](const char*name,const allocation_probe::Counts&c){std::printf("\"%s\":{\"new\":%llu,\"delete\":%llu,\"injected\":%llu}",name,(unsigned long long)c.allocations,(unsigned long long)c.deletions,(unsigned long long)c.injected);};
    std::printf("{\"scope\":\"actual-consumer-owner-native-lifecycle-not-CPU-or-sound-admission\",\"checks\":%u,\"failures\":%u,\"phases\":{",checks,failures);
    print("unprepared",unprepared);std::printf(",");print("setup44",initial);std::printf(",");print("hot44",hot44);std::printf(",");print("reset44",reset44);std::printf(",");print("invalidSetup",invalidSetup);std::printf(",");print("failedNew",failedNew);std::printf(",");print("continuation",continuation);std::printf(",");print("setup48",setup48);std::printf(",");print("hot48",hot48);std::printf(",");print("setup96",setup96);std::printf(",");print("hot96",hot96);std::printf(",");print("teardown",teardown);std::printf(",");print("positiveControl",witness);std::printf("}}\n");
    return failures?1:0;
}
