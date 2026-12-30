// Current native Live engine routing; no licensed plugin, timing or device claim.
// The Studio-only build also compiles against the frozen pre-switch wrapper.
#include "mpc_plugin.h"
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <new>
#include <pthread.h>
#include <stdexcept>
#include <string>
#include <vector>

#ifndef VOXSHIFT_SWITCH_STUDIO_ONLY
#define VOXSHIFT_SWITCH_STUDIO_ONLY 0
#endif
namespace allocation_watch {
thread_local bool active=false;
thread_local std::size_t made=0,freed=0;
}
#if defined(__GNUC__) || defined(__clang__)
#define SWITCH_NOINLINE __attribute__((noinline))
#else
#define SWITCH_NOINLINE
#endif
SWITCH_NOINLINE void* operator new(std::size_t size){
    if(allocation_watch::active)++allocation_watch::made;
    if(auto* p=std::malloc(size?size:1))return p;
    throw std::bad_alloc();
}
SWITCH_NOINLINE void operator delete(void* p)noexcept{
    if(p&&allocation_watch::active)++allocation_watch::freed;std::free(p);
}
SWITCH_NOINLINE void* operator new[](std::size_t n){return ::operator new(n);}
SWITCH_NOINLINE void operator delete[](void* p)noexcept{::operator delete(p);}
SWITCH_NOINLINE void operator delete(void* p,std::size_t)noexcept{::operator delete(p);}
SWITCH_NOINLINE void operator delete[](void* p,std::size_t)noexcept{::operator delete(p);}
SWITCH_NOINLINE void* operator new(std::size_t size,std::align_val_t alignment){
    if(allocation_watch::active)++allocation_watch::made;void* p=nullptr;
    if(!posix_memalign(&p,std::size_t(alignment),size?size:1))return p;
    throw std::bad_alloc();
}
SWITCH_NOINLINE void operator delete(void* p,std::align_val_t)noexcept{::operator delete(p);}
SWITCH_NOINLINE void* operator new[](std::size_t n,std::align_val_t a){return ::operator new(n,a);}
SWITCH_NOINLINE void operator delete[](void* p,std::align_val_t)noexcept{::operator delete(p);}
SWITCH_NOINLINE void operator delete(void* p,std::size_t,std::align_val_t)noexcept{::operator delete(p);}
SWITCH_NOINLINE void operator delete[](void* p,std::size_t,std::align_val_t)noexcept{::operator delete(p);}

#undef MPC_PLUGIN_ENTRY
#define MPC_PLUGIN_ENTRY(PluginClass)
#include "VoxShift.cpp"
#if !VOXSHIFT_SWITCH_STUDIO_ONLY
#include "LowLatencyVoiceEngine.h"
#endif

namespace {
constexpr unsigned Frames=8192, Capacity=511;
constexpr double Tau=6.283185307179586476925286766559;
struct Case { const char* name;std::array<float,8> controls; };
constexpr Case Cases[]{
    {"neutral",{0,0,0,0,0,0,100,0}},
    {"pitch_down",{0,-12,0,0,0,0,100,0}},
    {"pitch_up",{0,12,0,0,0,0,100,0}},
    {"formant_down",{0,0,-12,0,0,0,100,0}},
    {"formant_up",{0,0,12,0,0,0,100,0}},
    {"combined_extremes",{0,-12,12,0,0,0,100,0}},
    {"quantize",{0,7,-3,0,1,0,100,0}},
    {"robot",{0,7,-3,0,2,0,100,0}},
    {"dry_shifted",{0,12,-12,0,0,23,0,0}},
    {"bypass_shifted",{0,-12,12,0,2,53,100,1}},
    {"linked",{0,12,12,1,0,0,100,0}},
    {"deep_house_controls",{-3,-12,-3,0,0,15,55,0}}
};
void need(bool ok,const char* message){if(!ok)throw std::runtime_error(message);}
bool exact(float left,float right){return std::memcmp(&left,&right,sizeof(float))==0;}
VstIntPtr host(AEffect*,VstInt32 opcode,VstInt32,VstIntPtr,void*,float){return opcode==audioMasterVersion?2400:0;}
struct Instance {
    AEffect* effect=nullptr;
    Instance(){effect=mpc::detail::createEffect(new VoxShift,host);need(effect,"Native creation failed");}
    ~Instance(){if(effect)effect->dispatcher(effect,effClose,0,0,nullptr,0.f);}
    VoxShift& plugin(){return *static_cast<VoxShift*>(effect->object);}
    VstIntPtr query(int op){return effect->dispatcher(effect,effVendorSpecific,VoxShift::latencyPolicyMagic,op,nullptr,0.f);}
};
void apply(VoxShift& plugin,const Case& item,bool live){
    plugin.setProgram(0);plugin.set(3,0.f);
    for(int index:{0,1,2,4,5,6,7})plugin.set(index,item.controls[std::size_t(index)]);
    plugin.set(3,item.controls[3]);plugin.set(13,live?1.f:0.f);
}
vox::Controls accepted(VoxShift& plugin){
    vox::Controls c;c.gain=std::pow(10.f,plugin.get(0)/20);
    c.pitch=plugin.get(1);c.formant=plugin.getBool(3)?plugin.linkedEngineOffset():plugin.get(2);
    c.link=plugin.getBool(3);c.mode=plugin.getInt(4);c.drive=plugin.get(5)*0.01f;
    c.mix=plugin.get(6)*0.01f;c.bypass=plugin.getBool(7);return c;
}
void prepare(Instance& instance,int rate,unsigned channels){
    instance.plugin().prepareForChannels(rate,Capacity,channels);
    need(instance.plugin().processingChannels()==channels,"Configured layout changed");
}
float sample(unsigned frame,int rate,unsigned channel){
    if(frame==0)return channel?-.125f:.25f;
    if(frame<256||frame>=6144)return 0.f;
    const double phase=Tau*220.*double(frame)/rate+(channel?.23:0.);
    return float((channel?.09:.14)*std::sin(phase)+.022*std::sin(3.*phase));
}
void process(VoxShift& plugin,int rate,unsigned frames,const float* const* in,float* const* out,unsigned channels){
    mpc::ProcessContext context;context.inputs=in;context.outputs=out;
    context.numInputs=2;context.numOutputs=2;context.numFrames=int(frames);context.sampleRate=rate;
    mpc::ScopedDenormalsOff denormals;
    allocation_watch::active=true;plugin.process(context);allocation_watch::active=false;
    need(plugin.processingChannels()==channels,"Processing changed layout");
}
unsigned staticCase(int rate,unsigned channels,const Case& item,bool live,bool outputBytes){
    auto instance=std::make_unique<Instance>();apply(instance->plugin(),item,live);prepare(*instance,rate,channels);
    const auto c=accepted(instance->plugin());
    auto studio=std::make_unique<vox::Engine>();studio->prepare(float(rate),channels);studio->reset(c);
#if !VOXSHIFT_SWITCH_STUDIO_ONLY
    auto rolling=std::make_unique<vox::RealtimeEngine>();
    rolling->prepare(float(rate),voxshift_detail::rollingSettings(),channels);rolling->reset(c);
    need(instance->query(0)==2,"Runtime switch requires VxLt API2");
#endif
    std::array<std::array<float,Capacity>,2> in{},out{},alias{};
    std::vector<float> bytes;if(outputBytes)bytes.reserve(Frames*2);
    unsigned blocks=0;bool nonzero=false;
    allocation_watch::made=allocation_watch::freed=0;
    for(unsigned frame=0;frame<Frames;){
        const unsigned count=std::min(Frames-frame,std::array<unsigned,4>{1,37,128,511}[blocks%4]);
        for(unsigned channel=0;channel<2;++channel)for(unsigned n=0;n<count;++n)
            in[channel][n]=sample(frame+n,rate,channel);
        const float* inputs[]{in[0].data(),in[1].data()};float* outputs[]{out[0].data(),out[1].data()};
        process(instance->plugin(),rate,count,inputs,outputs,channels);
        {
            mpc::ScopedDenormalsOff denormals;
            for(unsigned n=0;n<count;++n){
                float expectedL=0,expectedR=0;
#if !VOXSHIFT_SWITCH_STUDIO_ONLY
                if(live)rolling->tick(in[0][n],in[1][n],expectedL,expectedR,c);
                else
#endif
                    studio->tick(in[0][n],in[1][n],expectedL,expectedR,c);
                need(exact(out[0][n],expectedL)&&exact(out[1][n],expectedR),"Selected engine output differs from its independent core oracle");
                need(std::isfinite(out[0][n])&&std::isfinite(out[1][n]),"Nonfinite static output");
                nonzero=nonzero||out[0][n]!=0.f||out[1][n]!=0.f;
                if(channels==1)need(exact(out[0][n],out[1][n]),"Mono output was not mirrored");
                if(outputBytes){bytes.push_back(out[0][n]);bytes.push_back(out[1][n]);}
            }
        }
        need(instance->plugin().appliedLatencySamples()==(live?0:2048),"Applied latency does not match engine");
#if !VOXSHIFT_SWITCH_STUDIO_ONLY
        need(instance->query(5)==(live?1:0),"Active engine slot does not match selected DSP");
#endif
        frame+=count;++blocks;
    }
    need(nonzero,"Static case unexpectedly silent");
    need(allocation_watch::made==0&&allocation_watch::freed==0,"Prepared callback allocated/deallocated");
    if(outputBytes)need(std::fwrite(bytes.data(),sizeof(float),bytes.size(),stdout)==bytes.size(),"Studio stream write failed");
    return blocks;
}

#if !VOXSHIFT_SWITCH_STUDIO_ONLY
void put32(std::vector<std::uint8_t>& bytes,std::uint32_t value){for(int i=0;i<4;++i)bytes.push_back(std::uint8_t(value>>(8*i)));}
void putFloat(std::vector<std::uint8_t>& bytes,float value){std::uint32_t bits;std::memcpy(&bits,&value,4);put32(bytes,bits);}
std::vector<std::uint8_t> legacyState(VoxShift& plugin){
    std::vector<std::uint8_t> bytes{'M','P','C','P'};put32(bytes,2);put32(bytes,13);
    for(int p=0;p<13;++p){const auto& id=plugin.param(p).id;bytes.push_back(std::uint8_t(id.size()));
        bytes.insert(bytes.end(),id.begin(),id.end());putFloat(bytes,plugin.get(p));putFloat(bytes,plugin.getNormalised(p));}
    put32(bytes,0);return bytes;
}
void switching(int rate,unsigned channels){
    auto instance=std::make_unique<Instance>();const Case& item=Cases[2];apply(instance->plugin(),item,false);prepare(*instance,rate,channels);
    auto studio=std::make_unique<vox::Engine>();studio->prepare(float(rate),channels);
    auto rolling=std::make_unique<vox::RealtimeEngine>();rolling->prepare(float(rate),voxshift_detail::rollingSettings(),channels);
    const auto c=accepted(instance->plugin());studio->reset(c);rolling->reset(c);
    std::array<std::array<float,128>,2> in{},out{},expected{};
    bool previous=false;allocation_watch::made=allocation_watch::freed=0;
    for(unsigned block=0;block<64;++block){
        const bool live=(block>=7&&block<21)||(block>=27&&block<43)||block>=49;
        instance->plugin().set(13,live?1.f:0.f);
        if(live!=previous){mpc::ScopedDenormalsOff denormals;if(live)rolling->reset(c);else studio->reset(c);}
        for(unsigned ch=0;ch<2;++ch)for(unsigned n=0;n<128;++n)in[ch][n]=sample((block*128+n)%Frames,rate,ch);
        const float* input[]{in[0].data(),in[1].data()};float* output[]{out[0].data(),out[1].data()};
        process(instance->plugin(),rate,128,input,output,channels);
        {mpc::ScopedDenormalsOff denormals;for(unsigned n=0;n<128;++n){
            float l,r;if(live)rolling->tick(in[0][n],in[1][n],l,r,c);else studio->tick(in[0][n],in[1][n],l,r,c);
            need(exact(l,out[0][n])&&exact(r,out[1][n]),"Live handoff did not reset/tick only the incoming engine");}}
        need(instance->query(5)==(live?1:0)&&instance->plugin().appliedLatencySamples()==(live?0:2048),"Block switch metadata disagrees with output route");
        previous=live;
    }
    need(allocation_watch::made==0&&allocation_watch::freed==0,"Active engine switch allocated/deallocated in callback");
    for(bool live:{false,true}){
        instance->plugin().set(13,live?1.f:0.f);const auto state=instance->plugin().internalSaveState();
        auto restored=std::make_unique<Instance>();prepare(*restored,rate,channels);
        need(restored->plugin().internalLoadState(state.data(),state.size()),"Current Live state rejected");restored->plugin().reset();
        need(restored->plugin().getBool(13)==live&&restored->plugin().appliedLatencySamples()==(live?0:2048),"Current Live state lost engine choice");
        for(int program=0;program<7;++program){restored->plugin().setProgram(program);need(restored->plugin().getBool(13)==live,"Sound preset reset Live engine choice");}
    }
    instance->plugin().set(13,1.f);const auto legacy=legacyState(instance->plugin());
    need(instance->plugin().internalLoadState(legacy.data(),legacy.size()),"Legacy13-param state rejected");instance->plugin().reset();
    need(!instance->plugin().getBool(13)&&instance->plugin().appliedLatencySamples()==2048,"Legacy state did not select fixed Studio");
    for(unsigned layout:{2u,1u,2u}){prepare(*instance,rate,layout);need(instance->plugin().processingChannels()==layout,"Layout reprepare lost requested lane count");}
}
void inPlaceCase(unsigned channels){
    constexpr int rate=44100;
    auto separate=std::make_unique<Instance>(),alias=std::make_unique<Instance>();
    apply(separate->plugin(),Cases[5],true);apply(alias->plugin(),Cases[5],true);
    prepare(*separate,rate,channels);prepare(*alias,rate,channels);
    std::array<std::array<float,128>,2> in{},out{},inPlace{};
    allocation_watch::made=allocation_watch::freed=0;
    for(unsigned block=0;block<96;++block){
        const bool live=block<48||block>=72;
        separate->plugin().set(13,live?1.f:0.f);alias->plugin().set(13,live?1.f:0.f);
        for(unsigned ch=0;ch<2;++ch)for(unsigned n=0;n<128;++n)
            in[ch][n]=inPlace[ch][n]=sample((block*128+n)%Frames,rate,ch);
        const float* inputs[]{in[0].data(),in[1].data()};float* outputs[]{out[0].data(),out[1].data()};
        const float* aliasInputs[]{inPlace[0].data(),inPlace[1].data()};float* aliasOutputs[]{inPlace[0].data(),inPlace[1].data()};
        process(separate->plugin(),rate,128,inputs,outputs,channels);
        process(alias->plugin(),rate,128,aliasInputs,aliasOutputs,channels);
        for(unsigned ch=0;ch<2;++ch)for(unsigned n=0;n<128;++n)
            need(exact(out[ch][n],inPlace[ch][n]),"In-place processing differs through live engine handoffs");
    }
    need(allocation_watch::made==0&&allocation_watch::freed==0,"In-place engine handoff allocated in callback");
}
struct SmallStackResult {bool passed=false;char error[256]{};};
void* smallStackNative(void* opaque)noexcept{
    auto& result=*static_cast<SmallStackResult*>(opaque);
    try{
        allocation_watch::active=true;void*(*volatile make)(std::size_t)=&::operator new;
        void* p=make(17);::operator delete(p);allocation_watch::active=false;
        need(allocation_watch::made==1&&allocation_watch::freed==1,"Small-stack allocation hook positive control failed");
        Instance instance;apply(instance.plugin(),Cases[5],true);
        auto* effect=instance.effect;
        effect->dispatcher(effect,effSetSampleRate,0,0,nullptr,44100.f);
        effect->dispatcher(effect,effSetBlockSize,0,128,nullptr,0.f);
        effect->dispatcher(effect,effOpen,0,0,nullptr,0.f);
        effect->dispatcher(effect,effMainsChanged,0,1,nullptr,0.f);
        effect->dispatcher(effect,effStartProcess,0,0,nullptr,0.f);
        std::array<std::array<float,128>,2> in{},out{};
        float* inputs[]{in[0].data(),in[1].data()};float* outputs[]{out[0].data(),out[1].data()};
        allocation_watch::made=allocation_watch::freed=0;
        bool voicedInput=false,nonzeroOutput=false;
        for(unsigned block=0;block<96;++block){
            const bool live=block<48||block>=72;instance.plugin().set(13,live?1.f:0.f);
            for(unsigned ch=0;ch<2;++ch)for(unsigned n=0;n<128;++n){
                in[ch][n]=sample((block*128+n)%Frames,44100,ch);voicedInput=voicedInput||in[ch][n]!=0.f;
            }
            allocation_watch::active=true;effect->processReplacing(effect,inputs,outputs,128);allocation_watch::active=false;
            need(instance.query(5)==(live?1:0)&&instance.plugin().appliedLatencySamples()==(live?0:2048),"Small-stack callback selected wrong engine");
            for(unsigned ch=0;ch<2;++ch)for(unsigned n=0;n<128;++n){
                need(std::isfinite(out[ch][n]),"Small-stack callback returned nonfinite output");
                nonzeroOutput=nonzeroOutput||out[ch][n]!=0.f;
            }
        }
        need(voicedInput&&nonzeroOutput,"Small-stack probe did not exercise audible input/output");
        need(allocation_watch::made==0&&allocation_watch::freed==0,"Small-stack actual callback allocated/deallocated");
        effect->dispatcher(effect,effStopProcess,0,0,nullptr,0.f);
        effect->dispatcher(effect,effMainsChanged,0,0,nullptr,0.f);
        result.passed=true;
    }catch(const std::exception& error){allocation_watch::active=false;std::snprintf(result.error,sizeof(result.error),"%s",error.what());}
    catch(...){allocation_watch::active=false;std::snprintf(result.error,sizeof(result.error),"Unknown small-stack exception");}
    return nullptr;
}
void smallStackCase(){
    pthread_attr_t attributes;need(pthread_attr_init(&attributes)==0,"Cannot initialize pthread attributes");
    const int selected=pthread_attr_setstacksize(&attributes,256u*1024u);
    if(selected){pthread_attr_destroy(&attributes);throw std::runtime_error("Cannot select256KiB test stack");}
    SmallStackResult result;pthread_t thread;
    const int created=pthread_create(&thread,&attributes,&smallStackNative,&result);
    pthread_attr_destroy(&attributes);need(created==0,"Cannot create small-stack test thread");
    need(pthread_join(thread,nullptr)==0,"Cannot join small-stack test thread");
    need(result.passed,result.error[0]?result.error:"Small-stack test did not finish");
}
#endif
}
int main(int argc,char** argv){
    try{
        allocation_watch::active=true;void*(*volatile make)(std::size_t)=&::operator new;void* p=make(17);::operator delete(p);allocation_watch::active=false;
        need(allocation_watch::made==1&&allocation_watch::freed==1,"Allocation hook positive control failed");
#if !VOXSHIFT_SWITCH_STUDIO_ONLY
        if(argc==2&&std::string(argv[1])=="--in-place"){
            inPlaceCase(1);inPlaceCase(2);
            std::printf("{\"schema\":\"voxshift-live-engine-in-place-v1\",\"cases\":2,\"blocks_per_case\":96,\"frames_per_case\":12288,\"channels\":[1,2],\"rate\":44100,\"in_place_exact_through_live_switches\":true,\"no_callback_cpp_allocation\":true,\"passed\":true}\n");return 0;
        }
        if(argc==2&&std::string(argv[1])=="--extra-contracts"){
            inPlaceCase(1);inPlaceCase(2);smallStackCase();
            std::printf("{\"schema\":\"voxshift-live-engine-extra-contracts-v1\",\"cases\":3,\"in_place_cases\":2,\"in_place_blocks_per_case\":96,\"small_stack_bytes\":262144,\"small_stack_actual_SDK_callbacks\":96,\"small_stack_load_prepare_process_close\":true,\"in_place_exact_through_live_switches\":true,\"no_callback_cpp_allocation\":true,\"hardware\":false,\"CPU_timing\":false,\"passed\":true}\n");return 0;
        }
#endif
        need(argc==1,"Unknown probe mode");
        unsigned cases=0,blocks=0;
        for(int rate:{44100,48000})for(unsigned channels:{1u,2u})for(const auto& item:Cases){
            blocks+=staticCase(rate,channels,item,false,bool(VOXSHIFT_SWITCH_STUDIO_ONLY));++cases;
#if !VOXSHIFT_SWITCH_STUDIO_ONLY
            blocks+=staticCase(rate,channels,item,true,false);++cases;
#endif
        }
#if !VOXSHIFT_SWITCH_STUDIO_ONLY
        for(int rate:{44100,48000})for(unsigned channels:{1u,2u})switching(rate,channels);
        std::printf("{\"schema\":\"voxshift-live-engine-switch-v1\",\"cases\":%u,\"blocks\":%u,\"sample_frames_per_case\":%u,\"studio_oracle_exact\":true,\"rolling_oracle_exact\":true,\"active_switch_reset_oracle_exact\":true,\"no_callback_cpp_allocation\":true,\"current_and_legacy_state\":true,\"presets_preserve_live\":true,\"zero_queue_all_live_states\":true,\"hardware\":false,\"CPU_timing\":false,\"passed\":true}\n",cases,blocks,Frames);
#else
        std::fprintf(stderr,"{\"schema\":\"voxshift-live-off-preservation-v1\",\"cases\":%u,\"blocks\":%u,\"frames_per_case\":%u,\"passed\":true}\n",cases,blocks,Frames);
#endif
        return 0;
    }catch(const std::exception& error){allocation_watch::active=false;std::fprintf(stderr,"Live engine switch probe: %s\n",error.what());return 2;}
}
