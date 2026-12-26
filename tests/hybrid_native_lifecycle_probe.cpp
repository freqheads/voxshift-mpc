// Opt-in native adapter lifecycle checks. No device access or CPU timing.
// SPDX-License-Identifier: MIT
#ifndef VOXSHIFT_STUDIO_RENDERER
#define VOXSHIFT_STUDIO_RENDERER 0
#endif
#ifndef VOXSHIFT_GUIDED_STEREO_RENDERER
#define VOXSHIFT_GUIDED_STEREO_RENDERER 0
#endif
#ifndef VOXSHIFT_RUNTIME_PROFILE
#define VOXSHIFT_RUNTIME_PROFILE 3
#endif
#ifndef VOXSHIFT_RESEARCH_PITCH_BACKEND
#define VOXSHIFT_RESEARCH_PITCH_BACKEND 6
#endif
#ifndef VOXSHIFT_RESEARCH_PAIRED_REAL_FFT
#define VOXSHIFT_RESEARCH_PAIRED_REAL_FFT 1
#endif
#ifndef VOXSHIFT_RESEARCH_CACHED_READ_SESSION
#define VOXSHIFT_RESEARCH_CACHED_READ_SESSION 1
#endif
#ifndef VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP
#define VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP 1
#endif
#ifndef VOXSHIFT_HYBRID_ANALYSIS_WORKER
#define VOXSHIFT_HYBRID_ANALYSIS_WORKER 1
#endif
#if !VOXSHIFT_HYBRID_ANALYSIS_WORKER
#error This_probe_requires_hybrid_analysis
#endif
#include "mpc_plugin.h"
#include <array>
#include <cfenv>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <new>
#include <stdexcept>

namespace lifecycle_allocations {
thread_local bool watch=false;
thread_local std::size_t made=0,freed=0;
}
#if defined(__GNUC__) || defined(__clang__)
#define HYBRID_LIFECYCLE_NOINLINE __attribute__((noinline))
#else
#define HYBRID_LIFECYCLE_NOINLINE
#endif
HYBRID_LIFECYCLE_NOINLINE void* operator new(std::size_t size){
    if(lifecycle_allocations::watch)++lifecycle_allocations::made;
    if(auto* result=std::malloc(size?size:1))return result;
    throw std::bad_alloc();
}
HYBRID_LIFECYCLE_NOINLINE void operator delete(void* pointer)noexcept{
    if(pointer&&lifecycle_allocations::watch)++lifecycle_allocations::freed;
    std::free(pointer);
}
HYBRID_LIFECYCLE_NOINLINE void* operator new[](std::size_t size){return ::operator new(size);}
HYBRID_LIFECYCLE_NOINLINE void operator delete[](void* pointer)noexcept{::operator delete(pointer);}
HYBRID_LIFECYCLE_NOINLINE void operator delete(void* pointer,std::size_t)noexcept{::operator delete(pointer);}
HYBRID_LIFECYCLE_NOINLINE void operator delete[](void* pointer,std::size_t)noexcept{::operator delete(pointer);}
HYBRID_LIFECYCLE_NOINLINE void* operator new(std::size_t size,std::align_val_t alignment){
    if(lifecycle_allocations::watch)++lifecycle_allocations::made;
    void* result=nullptr;
    if(posix_memalign(&result,std::size_t(alignment),size?size:1)==0)return result;
    throw std::bad_alloc();
}
HYBRID_LIFECYCLE_NOINLINE void operator delete(void* pointer,std::align_val_t)noexcept{::operator delete(pointer);}
HYBRID_LIFECYCLE_NOINLINE void* operator new[](std::size_t size,std::align_val_t alignment){return ::operator new(size,alignment);}
HYBRID_LIFECYCLE_NOINLINE void operator delete[](void* pointer,std::align_val_t)noexcept{::operator delete(pointer);}
HYBRID_LIFECYCLE_NOINLINE void operator delete(void* pointer,std::size_t,std::align_val_t)noexcept{::operator delete(pointer);}
HYBRID_LIFECYCLE_NOINLINE void operator delete[](void* pointer,std::size_t,std::align_val_t)noexcept{::operator delete(pointer);}

#undef MPC_PLUGIN_ENTRY
#define MPC_PLUGIN_ENTRY(PluginClass)
#include "../plugins/VoxShift/src/VoxShift.cpp"

namespace {
using Status=VoxShift::PitchAnalysisLifecycleStatus;
void require(bool condition,const char* message){if(!condition)throw std::runtime_error(message);}
std::uint64_t fpControl()noexcept{
#if defined(__aarch64__)
    std::uint64_t value;__asm__ __volatile__("mrs %0, fpcr":"=r"(value));return value;
#elif defined(__arm__)
    std::uint32_t value;__asm__ __volatile__("vmrs %0, fpscr":"=r"(value));
    return value&~std::uint32_t(0xf800009f); // Condition/exception/QC status is not control state.
#elif defined(__SSE__) || defined(__x86_64__)
    std::uint32_t value;__asm__ __volatile__("stmxcsr %0":"=m"(value));return value&~std::uint32_t(0x3f);
#else
    return 0;
#endif
}
VstIntPtr host(AEffect*,VstInt32 opcode,VstInt32,VstIntPtr,void*,float){return opcode==audioMasterVersion?2400:0;}
struct Effect {
    AEffect* effect=mpc::detail::createEffect(new VoxShift(),host);
    ~Effect(){if(effect)effect->dispatcher(effect,effClose,0,0,nullptr,0);}
    VoxShift& plugin(){return *static_cast<VoxShift*>(effect->object);}
    VstIntPtr dispatch(VstInt32 opcode,VstInt32 index=0,VstIntPtr value=0,void* pointer=nullptr,float option=0){
        return effect->dispatcher(effect,opcode,index,value,pointer,option);
    }
    VstIntPtr query(int selector){return dispatch(effVendorSpecific,VoxShift::pitchAnalysisWorkerMagic,selector);}
    void suspend(){dispatch(effMainsChanged);require(!plugin().pitchAnalysisWorkerReady(),"suspend left hybrid ready");}
    void resume(){dispatch(effMainsChanged,0,1);require(plugin().pitchAnalysisWorkerReady(),"resume failed");}
};
struct Audio {
    std::array<float,128> left{},right{},expectedLeft{},expectedRight{};
    float* pointers[2]{left.data(),right.data()};
    void refill(){
        for(std::size_t i=0;i<left.size();++i){
            left[i]=float(.17*std::sin(double(i)*.071));right[i]=float(.11*std::cos(double(i)*.133));
        }
        left[5]=std::numeric_limits<float>::quiet_NaN();right[9]=std::numeric_limits<float>::infinity();
        left[12]=9.f;right[13]=-9.f;
        for(std::size_t i=0;i<left.size();++i){
            expectedLeft[i]=std::isfinite(left[i])?std::clamp(left[i],-8.f,8.f):0.f;
            expectedRight[i]=std::isfinite(right[i])?std::clamp(right[i],-8.f,8.f):0.f;
        }
    }
    void tone(){refill();left[5]=0;right[9]=0;left[12]=0;right[13]=0;}
    void callback(Effect& instance,int frames=128){
        const int callerRounding=std::fegetround();const auto callerControl=fpControl();
        require(callerRounding!=-1,"caller rounding observation unavailable");
        lifecycle_allocations::made=lifecycle_allocations::freed=0;
        lifecycle_allocations::watch=true;
        instance.effect->processReplacing(instance.effect,pointers,pointers,frames);
        lifecycle_allocations::watch=false;
        require(std::fegetround()==callerRounding&&fpControl()==callerControl,"complete callback changed caller FP control");
        require(lifecycle_allocations::made==0&&lifecycle_allocations::freed==0,"complete callback allocated/deallocated");
        for(int i=0;i<frames;++i)require(std::isfinite(left[std::size_t(i)])&&std::isfinite(right[std::size_t(i)]),"nonfinite output");
    }
    void expectDry(int frames=128)const{
        require(std::memcmp(left.data(),expectedLeft.data(),std::size_t(frames)*sizeof(float))==0&&
                std::memcmp(right.data(),expectedRight.data(),std::size_t(frames)*sizeof(float))==0,"failure output was not exact sanitized current dry");
    }
};
void checkSchema(Effect& instance){
    constexpr std::array<const char*,13> ids{"output","pitch","formant","link","mode","drive","mix","bypass",
        "meter_left","meter_right","preset","clip_left","clip_right"};
    constexpr std::array<const char*,7> programs{"Neutral","Deep House","High Double","Dark Formant","Hard Tune","Robot C5","Linked Tape"};
    require(instance.effect->uniqueID==MPC_FOURCC('F','z','h','R'),"native identity changed");
    require(instance.effect->numParams==13&&instance.effect->numPrograms==7,"native counts changed");
    for(std::size_t i=0;i<ids.size();++i)require(instance.plugin().param(int(i)).id==ids[i],"native ID/order changed");
    for(std::size_t i=0;i<programs.size();++i)require(instance.plugin().programName(int(i))==std::string(programs[i]),"program order changed");
}
}

int main(){
    try{
        const int originalRounding=std::fegetround();const auto originalControl=fpControl();
        require(originalRounding==FE_TONEAREST&&std::fesetround(FE_DOWNWARD)==0,"RNE setup or FP observation positive control unavailable");
        require(std::fegetround()==FE_DOWNWARD&&std::fegetround()!=originalRounding,"FP observation positive control failed");
        require(std::fesetround(originalRounding)==0&&fpControl()==originalControl,"FP positive control restore failed");
        // Make the C++ allocation hook prove its own positive control.
        lifecycle_allocations::watch=true;
        void*(*volatile allocate)(std::size_t)=&::operator new;
        auto* positive=allocate(32);::operator delete(positive);
        lifecycle_allocations::watch=false;
        require(lifecycle_allocations::made==1&&lifecycle_allocations::freed==1,"allocation-hook positive control failed");

        Effect instance;require(instance.effect,"factory failed");checkSchema(instance);
        Audio audio;audio.refill();
        require(instance.effect->processReplacing==&VoxShift::nativeProcessReplacing,"outer native callback trampoline missing");
        require(instance.query(0)==1&&instance.query(1)==0,"research diagnostics missing or initially ready");
        require(instance.query(3)==0&&instance.plugin().pitchAnalysisLifecycleViolationCount()==0,"fresh violation counter was nonzero");
        // No prepare/resume: never enter the SDK's allocating lazy preparation.
        audio.callback(instance);audio.expectDry();
        require(instance.plugin().pitchAnalysisLifecycleStatus()==Status::missingResume,"missing resume was not explicit");
        require(instance.query(3)==1,"missing-resume callback did not increment violation counter");
        instance.dispatch(effOpen);instance.dispatch(effOpen);
        require(instance.query(1)==0,"duplicate open started analysis");
        instance.dispatch(effSetSampleRate,0,0,nullptr,44100.f);
        instance.dispatch(effSetBlockSize,0,128);
        instance.resume();
        require(instance.query(1)==1&&instance.query(2)==int(Status::ready),"ready diagnostics disagree");
        audio.tone();audio.callback(instance);
        require(instance.plugin().pitchAnalysisWorkerReady(),"startup callback lost worker readiness");
        require(instance.query(3)==1,"successful start/callback erased or added a violation");

        // Program and edited state recall reset on the callback; neither joins.
        instance.dispatch(effSetProgram,0,6);
        instance.effect->setParameter(instance.effect,1,.875f);
        require(instance.effect->getParameter(instance.effect,1)==.875f&&instance.effect->getParameter(instance.effect,2)==.875f,
            "linked native accepted Float changed");
        const auto saved=instance.plugin().internalSaveState();
        require(instance.dispatch(effSetChunk,0,VstIntPtr(saved.size()),const_cast<uint8_t*>(saved.data()))==1,"state restore failed");
        audio.tone();audio.callback(instance);
        require(instance.plugin().pitchAnalysisWorkerReady()&&instance.plugin().currentProgram()==6,"deferred state reset stopped worker or lost program");
        require(instance.plugin().getNormalised(1)==.875f&&instance.plugin().getNormalised(2)==.875f,"edited linked state changed");
        instance.plugin().reset(); // Equal cleared telemetry for exact state bytes.
        instance.suspend();
        const auto stoppedState=instance.plugin().internalSaveState();
        instance.resume();
        require(instance.plugin().internalSaveState()==stoppedState,"worker lifecycle altered saved state");
        instance.resume(); // Repeated mains-on must not create another live worker.
        audio.tone();audio.callback(instance);

        // Running native rate/block setters are rejected before plain SDK fields.
        const auto originalRate=instance.plugin().sampleRate();
        instance.dispatch(effSetSampleRate,0,0,nullptr,48000.f);
        require(instance.plugin().sampleRate()==originalRate&&instance.plugin().pitchAnalysisLifecycleStatus()==Status::configurationChanged,
            "active rate setter mutated SDK state or hid failure");
        audio.refill();audio.callback(instance);audio.expectDry();
        instance.suspend();instance.dispatch(effSetSampleRate,0,0,nullptr,48000.f);instance.dispatch(effSetBlockSize,0,64);instance.resume();
        audio.tone();audio.callback(instance,64);
        const auto originalBlock=instance.plugin().maxBlockSize();
        instance.dispatch(effSetBlockSize,0,128);
        require(instance.plugin().maxBlockSize()==originalBlock&&instance.plugin().pitchAnalysisLifecycleStatus()==Status::configurationChanged,
            "active block setter mutated SDK state or hid failure");
        instance.suspend();instance.dispatch(effSetSampleRate,0,0,nullptr,44100.f);instance.dispatch(effSetBlockSize,0,128);instance.resume();

        // Emulate a host bypassing the adapter and invalidating same-config SDK
        // preparation. The outer role still prevents allocating lazy prepare.
        instance.plugin().internalSetBlockSize(128);
        audio.refill();audio.callback(instance);audio.expectDry();
        require(instance.plugin().pitchAnalysisLifecycleStatus()==Status::prepareInsideCallback,"lazy callback prepare was not rejected");
        instance.suspend();instance.resume();
        const auto beforeStopCollision=instance.query(3);
        require(instance.plugin().beginPitchAnalysisCallback(44100.,128),"callback role positive control failed");
        require(!instance.plugin().stopPitchAnalysisWorker()&&instance.plugin().pitchAnalysisLifecycleStatus()==Status::callbackActive,
            "active callback admitted stop/join");
        require(instance.query(3)==beforeStopCollision+1,"stop collision did not increment violation counter");
        instance.plugin().endPitchAnalysisCallback();instance.suspend();
        require(instance.plugin().pitchAnalysisLifecycleStatus()==Status::suspended&&instance.query(3)==beforeStopCollision+1,
            "successful stop erased the prior collision");
        instance.resume();
        require(instance.query(3)==beforeStopCollision+1,"successful restart erased the prior collision");
        require(instance.plugin().beginPitchAnalysisCallback(44100.,128),"callback role reentry setup failed");
        audio.refill();audio.callback(instance);audio.expectDry();
        require(instance.plugin().pitchAnalysisLifecycleStatus()==Status::concurrentCallback,"reentrant callback was not rejected");
        instance.plugin().endPitchAnalysisCallback();instance.suspend();instance.resume();
        // Mismatch is rejected before SDK lazy prepare or engine sample use.
        instance.plugin().internalSetSampleRate(48000.);
        audio.refill();audio.callback(instance);audio.expectDry();
        require(instance.plugin().pitchAnalysisLifecycleStatus()==Status::configurationChanged,"source-rate mismatch was not explicit");
        instance.suspend();instance.dispatch(effSetSampleRate,0,0,nullptr,44100.f);instance.dispatch(effSetBlockSize,0,128);instance.resume();
        audio.tone();audio.callback(instance);
        instance.suspend();audio.refill();audio.callback(instance);audio.expectDry();
        require(instance.plugin().pitchAnalysisLifecycleStatus()==Status::missingResume,"callback after suspension was not explicit");
        const auto finalViolations=instance.query(3);
        require(finalViolations>0&&finalViolations==VstIntPtr(instance.plugin().pitchAnalysisLifecycleViolationCount()),
            "native diagnostic disagreed with actual lifetime counter");
        instance.suspend(); // Idempotent teardown, followed by destructor close.
        require(instance.query(3)==finalViolations,"final teardown erased violation evidence");
        std::printf("{\"passed\":true,\"actual_native_factory_dispatcher_and_outer_callback\":true,\"native_13_ids_7_programs\":true,\"deferred_state_reset_keeps_worker\":true,\"complete_callback_caller_FP_control_preserved\":true,\"FP_rounding_positive_control\":true,\"complete_callback_cpp_allocations\":0,\"unsupported_lifecycle_observed\":true,\"lifetime_violation_publications\":%llu,\"collision_retained_across_stop_start\":true,\"timing_claim\":false}\n",static_cast<unsigned long long>(finalViolations));
        return 0;
    }catch(const std::exception& error){
        lifecycle_allocations::watch=false;
        std::fprintf(stderr,"hybrid native lifecycle: %s\n",error.what());return 1;
    }
}
