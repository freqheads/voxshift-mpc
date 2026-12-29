// Mono adapter setup/failure-containment check. No worker or audio callback.
#include "mpc_plugin.h"
#undef MPC_PLUGIN_ENTRY
#define MPC_PLUGIN_ENTRY(PluginClass)
#include "VoxShift.cpp"
#include <array>
#include <cmath>
#include <iostream>
#include <limits>
#include <memory>
#include <stdexcept>

int main() {
    auto plugin=std::make_unique<VoxShift>();
    if(plugin->processingChannels()!=2||plugin->info().numInputs!=2||plugin->info().numOutputs!=2
        ||plugin->numParams()!=14||plugin->numPrograms()!=7)
        throw std::runtime_error("Native layout or control contract changed");
    constexpr const char* ids[]{"output","pitch","formant","link","mode","drive","mix","bypass",
        "meter_left","meter_right","preset","clip_left","clip_right","live"};
    for(unsigned i=0;i<14;++i)if(plugin->param(int(i)).id!=ids[i])
        throw std::runtime_error("Stable parameter ID/order changed");
    plugin->prepareForChannels(44100.,128,1);
    if(plugin->processingChannels()!=1)throw std::runtime_error("Mono setup was not retained");
    for(unsigned invalid:{0u,3u}){
        bool rejected=false;
        try{plugin->prepareForChannels(44100.,128,invalid);}
        catch(const std::invalid_argument&){rejected=true;}
        if(!rejected||plugin->processingChannels()!=1)throw std::runtime_error("Invalid layout changed setup");
    }
    std::array<float,5> left{{.25f,-.5f,9.f,-9.f,std::numeric_limits<float>::quiet_NaN()}},
        right{{.9f,.8f,.7f,.6f,.5f}},outLeft{},outRight{};
    const float* inputs[]{left.data(),right.data()};float* outputs[]{outLeft.data(),outRight.data()};
    mpc::ProcessContext context;context.inputs=inputs;context.outputs=outputs;
    context.numInputs=2;context.numOutputs=2;context.numFrames=int(left.size());
    plugin->renderUnavailablePitchAnalysis(context);
    const std::array<float,5> expected{{.25f,-.5f,8.f,-8.f,0.f}};
    if(outLeft!=expected||outRight!=expected)throw std::runtime_error("Mono fallback used the unused right pointer");
    context.outputs=nullptr;plugin->renderUnavailablePitchAnalysis(context);
    plugin->prepare(48000.,256);
    if(plugin->processingChannels()!=1)throw std::runtime_error("SDK reprepare discarded mono setup");
    if(plugin->pitchAnalysisWorkerReady())throw std::runtime_error("Probe unexpectedly started a worker");
    std::cout<<"{\"passed\":true,\"native_channels\":[2,2],\"parameters\":14,\"programs\":7,"
        "\"configured_processing_channels\":1,\"invalid_layout_rejections\":2,"
        "\"unused_right_ignored\":true,\"fallback_sanitized\":true,\"null_outputs_safe\":true,"
        "\"SDK_reprepare_retains_mono\":true,\"worker_started\":false,\"audio_callbacks\":0}\n";
}
