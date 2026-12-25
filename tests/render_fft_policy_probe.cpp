// Source-only two-policy functional witness; root owns compilation/execution.
// Reuse existing plugin lifecycle allocation interception, not another host.
#define main voxshift_finite28_unused_lifecycle_main
#include "realtime_lifecycle_probe.cpp"
#undef main
#include "VoxShiftRenderer.h"
#include <iostream>

namespace {
bool finite28Passed=true;
void finite28Check(bool value,const char* message){
    if(!value){finite28Passed=false;std::cerr<<"FAIL finite-render28: "<<message<<'\n';}
}
// Plugin-owned source recipe matches the existing routing probe's rich220 form.
std::array<float,2> finite28Input(std::size_t sample){
    constexpr double tau=6.283185307179586476925286766559;
    const double phase=tau*220.*double(sample)/44100.;
    return {{float(.18*std::sin(phase+.31)+.06*std::sin(3.*phase+.17)),
             float(.126*std::sin(phase+.31)+.042*std::sin(3.*phase+.17))}};
}
void finite28Emit(float value){if(std::fwrite(&value,sizeof value,1,stdout)!=1)std::exit(3);}
}

int main(){
    auto engine=std::make_unique<vox::RealtimeEngine>();
    auto settings=voxshift_detail::rollingSettings();
    engine->prepare(44100.f,settings);
    vox::Controls c;c.pitch=12;c.formant=-12;
    reset(*engine,c);
    for(std::size_t sample=0;sample<11025;++sample){
        const auto input=finite28Input(sample);float left=0,right=0;
        {RtScope scope(RtKind::tick);engine->tick(input[0],input[1],left,right,c);}
        finite28Check(std::isfinite(left)&&std::isfinite(right),"finite actual-engine output");
        finite28Emit(left);finite28Emit(right);
    }
    const auto observation=engine->observation();
    finite28Check(engine->latencySamples()==0&&observation.modelUpdates>0&&observation.targetTableUpdates>0,
                  "actual adaptive render/capture route executes with zero queue");
#if VOXSHIFT_RESEARCH_FINITE_RENDER_FFT
    const auto enginePlan=engine->suspendedFiniteRenderFftStatistics();
    finite28Check(enginePlan.finiteRuns>0,"actual engine adaptive plan finite path executes");
    finite28Check(enginePlan.rejectedCalls==0,"ordinary engine plan has no rejected calls");
    reset(*engine,c);
    const auto afterReset=engine->suspendedFiniteRenderFftStatistics();
    finite28Check(afterReset.finiteRuns==enginePlan.finiteRuns&&afterReset.fallbackRuns==enginePlan.fallbackRuns&&
                  afterReset.rejectedCalls==enginePlan.rejectedCalls,"engine reset keeps prepared plan and actual counters");
#endif

#if VOXSHIFT_RESEARCH_RENDER_FFT_BANK
    const auto engineBank=engine->suspendedRenderFftBankStatistics();
    std::uint64_t engineBankRuns=0;for(auto count:engineBank.runsBySize)engineBankRuns+=count;
    finite28Check(engineBank.runsBySize.size()==8&&engineBankRuns>0&&engineBank.rejectedCalls==0,"actual engine shared bank runs execute");
    reset(*engine,c);
    const auto bankAfterReset=engine->suspendedRenderFftBankStatistics();
    finite28Check(bankAfterReset.runsBySize==engineBank.runsBySize&&bankAfterReset.rejectedCalls==engineBank.rejectedCalls,
                  "engine reset retains actual bank counters");
#endif

    // Exercise the direct consumer plan separately from its audio-domain witness.
    // This finite value is deliberately far outside the shared finite guard at N64,
    // while the original FFT and common-scale factor remain finite for one coefficient.
    auto policy=std::make_unique<vox::CycleTransformPolicy>();
    auto values=std::make_unique<vox::CycleTransformPolicy::MaxArray>();
    finite28Check(policy->prepare(vox::CycleTransformMode::adaptiveSourceOversampled),"prepare direct plan witness");
    values->fill({});(*values)[63]={std::numeric_limits<double>::max()/4096.,0.};
#if VOXSHIFT_RESEARCH_FINITE_RENDER_FFT
    const auto fallbackBefore=policy->suspendedFiniteRenderFftStatistics();
#endif
#if VOXSHIFT_RESEARCH_RENDER_FFT_BANK
    const auto bankBefore=policy->suspendedRenderFftBankStatistics();
#endif
    bool accepted=false;
    {RtScope scope(RtKind::tick);accepted=policy->forwardCommon(*values,64);}
    finite28Check(accepted,"finite out-of-domain input uses original accepted transform");
    for(std::size_t i=0;i<64;++i)finite28Check(std::isfinite((*values)[i].real())&&std::isfinite((*values)[i].imag()),"direct plan output stays finite");
#if VOXSHIFT_RESEARCH_FINITE_RENDER_FFT
    const auto fallbackPlan=policy->suspendedFiniteRenderFftStatistics();
    finite28Check(fallbackPlan.fallbackRuns==fallbackBefore.fallbackRuns+1&&
                  fallbackPlan.finiteRuns==fallbackBefore.finiteRuns&&fallbackPlan.rejectedCalls==fallbackBefore.rejectedCalls,
                  "actual consumer adaptive plan records shared fallback, not a fabricated observation");
#endif
#if VOXSHIFT_RESEARCH_RENDER_FFT_BANK
    const auto directBank=policy->suspendedRenderFftBankStatistics();
    finite28Check(directBank.runsBySize[0]==bankBefore.runsBySize[0]+1&&directBank.rejectedCalls==bankBefore.rejectedCalls,
                  "directN64 records an actual bank run, not a finite/fallback claim");
    for(std::size_t i=1;i<directBank.runsBySize.size();++i)
        finite28Check(directBank.runsBySize[i]==bankBefore.runsBySize[i],"direct bank witness touches only N64");
#endif
    finite28Check(allocation[1]==0&&deallocation[1]==0&&allocation[2]==0&&deallocation[2]==0,
                  "no C++ allocations/frees during processing or reset");
    std::cerr<<"{\"schema\":\"voxshift-render-fft28-functional-v1\",\"passed\":"<<(finite28Passed?"true":"false")
             <<",\"finite_feature\":"<<(VOXSHIFT_RESEARCH_FINITE_RENDER_FFT?"true":"false")
             <<",\"bank_feature\":"<<(VOXSHIFT_RESEARCH_RENDER_FFT_BANK?"true":"false")
             <<",\"model_updates\":"<<observation.modelUpdates<<",\"target_updates\":"<<observation.targetTableUpdates
             <<",\"tick_allocations\":"<<allocation[1]<<",\"tick_frees\":"<<deallocation[1]
             <<",\"reset_allocations\":"<<allocation[2]<<",\"reset_frees\":"<<deallocation[2];
#if VOXSHIFT_RESEARCH_FINITE_RENDER_FFT
    std::cerr<<",\"engine_adaptive_plan\":{\"finiteRuns\":"<<enginePlan.finiteRuns<<",\"fallbackRuns\":"<<enginePlan.fallbackRuns
             <<",\"rejectedCalls\":"<<enginePlan.rejectedCalls<<"},\"direct_policy_fallback_plan\":{\"finiteRuns\":"<<fallbackPlan.finiteRuns
             <<",\"fallbackRuns\":"<<fallbackPlan.fallbackRuns<<",\"rejectedCalls\":"<<fallbackPlan.rejectedCalls<<'}';
#endif
#if VOXSHIFT_RESEARCH_RENDER_FFT_BANK
    std::cerr<<",\"engine_bank\":{\"runsBySize\":[";
    for(std::size_t i=0;i<engineBank.runsBySize.size();++i)std::cerr<<(i?",":"")<<engineBank.runsBySize[i];
    std::cerr<<"],\"rejectedCalls\":"<<engineBank.rejectedCalls<<"},\"direct_bank\":{\"runsBySize\":[";
    for(std::size_t i=0;i<directBank.runsBySize.size();++i)std::cerr<<(i?",":"")<<directBank.runsBySize[i];
    std::cerr<<"],\"rejectedCalls\":"<<directBank.rejectedCalls<<'}';
#endif
    std::cerr<<"}\n";
    return finite28Passed?0:1;
}
