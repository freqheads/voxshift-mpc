// Direct VoxShift eligibility contracts; no copied shared fitting/filter code.
#define VOXSHIFT_INNOVATION_TEST_ACCESS 1
#include <InnovationFormantPolicy.h>
#include <cmath>
#include <cstdio>
#include <limits>

#if !VOXSHIFT_INNOVATION_BURG_ANALYSIS || !VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE
#error This focused probe requires the prospectively declared U5 configuration.
#endif
namespace vox {
struct InnovationFormantTestAccess {
    static void seed(InnovationFormantPolicy& e,double raw){
        // Inject known past support to isolate eligibility from filter startup.
        for(std::size_t i=0;i<e.settings_.windowSamples;++i){
            e.raw_.write(raw);e.analysis_.write(std::sin(.17*double(i))+std::sin(.093*double(i)));
        }
        e.historySamples_=e.settings_.windowSamples;e.observation_.samples=e.historySamples_;
    }
    static void attempt(InnovationFormantPolicy& e){e.attemptModel(.5);}
    static void held(InnovationFormantPolicy& e){
        auto& bank=e.banks_[0];bank.valid=true;bank.model.valid=true;bank.model.order=1;bank.model.a[0]=1.;bank.model.a[1]=-.5;
        bank.captureSample=7;bank.generation=13;bank.ratio=.5;bank.lambda=1./3.;e.current_=0;e.previous_=1;e.blending_=false;e.observeModel();
    }
};
}
int main(){
    vox::InnovationFormantSettings settings;settings.windowSamples=512;settings.order=24;settings.hopSamples=64;settings.replaySamples=1024;settings.crossfadeSamples=64;settings.relativeDiagonalLoad=0.;settings.reflectionLimit=.9995;
    settings.minimumAnalysisEnergy=.015625; // Exactly representable (.125)^2.
    bool ok=true;
    for(double raw:{0.,.0625,.125,.25}){
        vox::InnovationFormantPolicy e;e.prepare(48000,settings);vox::InnovationFormantTestAccess::seed(e,raw);vox::InnovationFormantTestAccess::attempt(e);const auto o=e.observation();const bool rejected=raw<.125;
        const bool passed=o.rawWindowEnergy==raw*raw && o.rawQuietModels==std::uint64_t(rejected) && o.burgFits==std::uint64_t(!rejected);
        ok=ok&&passed;std::printf("{\"raw\":%.17g,\"passed\":%s,\"raw_window_energy\":%.17g,\"raw_quiet_models\":%llu,\"burg_fits\":%llu}\n",raw,passed?"true":"false",o.rawWindowEnergy,(unsigned long long)o.rawQuietModels,(unsigned long long)o.burgFits);
    }
    vox::InnovationFormantPolicy held;held.prepare(48000,settings);vox::InnovationFormantTestAccess::seed(held,0.);vox::InnovationFormantTestAccess::held(held);const auto model=held.model();const auto before=held.observation();vox::InnovationFormantTestAccess::attempt(held);const auto after=held.observation();
    const bool hold=after.modelValid&&held.model().a==model.a&&after.generation==before.generation&&after.modelCaptureSample==before.modelCaptureSample&&after.heldRatio==before.heldRatio&&after.rawQuietModels==1&&after.quietModels==1&&after.rejectedModels==1&&after.burgFits==0&&after.analysisEnergy>settings.minimumAnalysisEnergy;
    ok=ok&&hold;std::printf("{\"held_model_preserved_while_filtered_window_active\":%s}\n",hold?"true":"false");
    held.reset();const auto reset=held.observation();const bool clean=reset.rawQuietModels==0&&reset.rawWindowEnergy==0&&reset.burgFits==0&&!reset.modelValid;ok=ok&&clean;std::printf("{\"reset_clears_eligibility_observations\":%s,\"passed\":%s}\n",clean?"true":"false",ok?"true":"false");return ok?0:1;
}
