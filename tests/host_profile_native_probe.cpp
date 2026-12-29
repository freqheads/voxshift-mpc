// Actual AEffect callback preservation/lifecycle witness; no device or timing gate.
// SPDX-License-Identifier: MIT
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
#include <string>

namespace allocations {
thread_local bool watch=false,controlThread=false;
thread_local unsigned made=0,freed=0;
std::atomic<std::size_t> failWorkerBytes{0};
std::atomic<unsigned> workerFailures{0};
bool failWorkerAllocation(std::size_t bytes)noexcept{
    if(!controlThread&&bytes&&bytes==failWorkerBytes.load(std::memory_order_relaxed)){
        workerFailures.fetch_add(1,std::memory_order_relaxed);return true;
    }
    return false;
}
}
#if defined(__GNUC__) || defined(__clang__)
#define HOST_TEST_NOINLINE __attribute__((noinline))
#else
#define HOST_TEST_NOINLINE
#endif
HOST_TEST_NOINLINE void* operator new(std::size_t n){if(allocations::watch)++allocations::made;if(allocations::failWorkerAllocation(n))throw std::bad_alloc();if(auto* p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
HOST_TEST_NOINLINE void operator delete(void* p)noexcept{if(p&&allocations::watch)++allocations::freed;std::free(p);}
HOST_TEST_NOINLINE void* operator new[](std::size_t n){return ::operator new(n);}
HOST_TEST_NOINLINE void operator delete[](void* p)noexcept{::operator delete(p);}
HOST_TEST_NOINLINE void operator delete(void* p,std::size_t)noexcept{::operator delete(p);}
HOST_TEST_NOINLINE void operator delete[](void* p,std::size_t)noexcept{::operator delete(p);}
HOST_TEST_NOINLINE void* operator new(std::size_t n,std::align_val_t alignment){
    if(allocations::watch)++allocations::made;if(allocations::failWorkerAllocation(n))throw std::bad_alloc();void* p=nullptr;
    if(!posix_memalign(&p,std::size_t(alignment),n?n:1))return p;throw std::bad_alloc();
}
HOST_TEST_NOINLINE void operator delete(void* p,std::align_val_t)noexcept{::operator delete(p);}
HOST_TEST_NOINLINE void* operator new[](std::size_t n,std::align_val_t a){return ::operator new(n,a);}
HOST_TEST_NOINLINE void operator delete[](void* p,std::align_val_t)noexcept{::operator delete(p);}
HOST_TEST_NOINLINE void operator delete(void* p,std::size_t,std::align_val_t)noexcept{::operator delete(p);}
HOST_TEST_NOINLINE void operator delete[](void* p,std::size_t,std::align_val_t)noexcept{::operator delete(p);}

#undef MPC_PLUGIN_ENTRY
#define MPC_PLUGIN_ENTRY(PluginClass)
#include "../plugins/VoxShift/src/VoxShift.cpp"

namespace {
void require(bool value,const char* message){if(!value)throw std::runtime_error(message);}
std::uint64_t fpControl()noexcept{
#if defined(__aarch64__)
    std::uint64_t value;__asm__ __volatile__("mrs %0, fpcr":"=r"(value));return value;
#elif defined(__arm__)
    std::uint32_t value;__asm__ __volatile__("vmrs %0, fpscr":"=r"(value));return value&~std::uint32_t(0xf800009f);
#elif defined(__SSE__) || defined(__x86_64__)
    std::uint32_t value;__asm__ __volatile__("stmxcsr %0":"=m"(value));return value&~std::uint32_t(0x3f);
#else
    return 0;
#endif
}
VstIntPtr host(AEffect*,VstInt32 opcode,VstInt32,VstIntPtr,void*,float){return opcode==audioMasterVersion?2400:0;}
unsigned legacyCalls=0;
void legacy(AEffect*,float** inputs,float** outputs,VstInt32 frames){
    ++legacyCalls;for(int i=0;i<frames;++i)for(unsigned channel=0;channel<2;++channel)outputs[channel][i]+=.25f*inputs[channel][i];
}
struct Effect {
    AEffect* value=nullptr;
    explicit Effect(bool legacyMode){
        auto* plugin=new VoxShift;
        if(legacyMode){
            value=mpc::detail::createEffect(static_cast<mpc::Plugin*>(plugin),host);value->dispatcher=&VoxShift::nativeDispatcher;
            value->process=&legacy;
#if VOXSHIFT_HOST_PROFILE
            plugin->attachHostProfileEntries(value);
#endif
        }else value=mpc::detail::createEffect(plugin,host);
        require(value&&value->numParams==14&&value->numPrograms==7,"Native14/7 contract changed");
        require(value->uniqueID==MPC_FOURCC('F','z','h','R'),"Native identity changed");
        constexpr std::array<const char*,13> ids{"output","pitch","formant","link","mode","drive","mix","bypass",
            "meter_left","meter_right","preset","clip_left","clip_right"};
        constexpr std::array<const char*,7> programs{"Neutral","Deep House","High Double","Dark Formant","Hard Tune","Robot C5","Linked Tape"};
        for(std::size_t i=0;i<ids.size();++i)require(plugin->param(int(i)).id==ids[i],"Native ID/order changed");
        // Live is appended; the thirteen released controls/telemetry above
        // retain their exact indices. Legacy callback ABI selection is separate.
        const auto& live=plugin->param(13);
        require(live.id=="live"&&live.name=="Live"&&live.kind==mpc::Param::Kind::Bool&&
            live.def==0.f&&!live.automatable,"Appended native Live schema changed");
        require(plugin->getNormalised(13)==0.f&&value->getParameter(value,13)==0.f,
            "Appended native Live must default off");
        require(value->dispatcher(value,effCanBeAutomated,13,0,nullptr,0.f)==0,
            "Appended native Live must remain non-automatable");
        for(std::size_t i=0;i<programs.size();++i)require(std::string(plugin->programName(int(i)))==programs[i],"Native program order changed");
        if(!legacyMode)require(value->process==nullptr,"Profiler invented a legacy ABI capability");
    }
    ~Effect(){if(value)value->dispatcher(value,effClose,0,0,nullptr,0);}
    VoxShift& plugin(){return *static_cast<VoxShift*>(value->object);}
    void dispatch(VstInt32 opcode,VstIntPtr value=0,float option=0){this->value->dispatcher(this->value,opcode,0,value,nullptr,option);}
};
}
int main(int argc,char** argv){
    try{
        const bool legacyMode=argc>1&&std::string(argv[1])=="legacy";
        const bool measuredLazy=argc>1&&std::string(argv[1])=="lazy";
        const bool failedReport=argc>2&&std::string(argv[2])=="report-failure";
        const bool failedStart=argc>2&&std::string(argv[2])=="start-failure";
        const bool failedAllocation=argc>2&&std::string(argv[2])=="allocation-failure";
        allocations::controlThread=true;
        require(std::fegetround()==FE_TONEAREST,"RNE input required");
        allocations::watch=true;void*(*volatile make)(std::size_t)=&::operator new;auto* p=make(16);::operator delete(p);allocations::watch=false;
        require(allocations::made==1&&allocations::freed==1,"Allocation hook positive control failed");
        Effect effect(legacyMode);std::array<float,511> l{},r{},outL{},outR{};float* in[]{l.data(),r.data()};float* out[]{outL.data(),outR.data()};
#if VOXSHIFT_HOST_PROFILE
        if(failedAllocation){
            // Target only the new worker-owned scheduling array. Main/audio
            // allocations stay untouched; assert below that this fault fired.
            struct ScheduleStorage {
                dsp_lab::profile::LinuxThreadSchedule first{},last{};
                std::uint64_t queries=0,failures=0,initialCallbacks=0;
            };
            allocations::failWorkerBytes.store(sizeof(std::array<ScheduleStorage,16>),std::memory_order_relaxed);
        }
#endif
        std::uint64_t source=0,callbacks=0;
        auto callback=[&](int frames,bool guarded){
            for(int i=0;i<frames;++i,++source){const double phase=double(source)*.031;
                l[std::size_t(i)]=source%2048<128?0.f:float(.12*std::sin(phase)+.03*std::sin(3*phase));
                r[std::size_t(i)]=.7f*l[std::size_t(i)];outL[std::size_t(i)]=outR[std::size_t(i)]=0.f;
                if(!legacyMode&&source==1003)l[std::size_t(i)]=std::numeric_limits<float>::quiet_NaN();
            }
            const auto round=std::fegetround();const auto fp=fpControl();allocations::made=allocations::freed=0;
            allocations::watch=guarded;
            auto delegate=legacyMode?effect.value->process:effect.value->processReplacing;
            require(delegate!=nullptr,"Expected entry disappeared");delegate(effect.value,in,out,frames);
            allocations::watch=false;
            require(std::fegetround()==round&&fpControl()==fp,"Profiler changed caller FP control");
            require(!guarded||(allocations::made==0&&allocations::freed==0),"Prepared complete callback allocated/deallocated");
            for(int i=0;i<frames;++i){require(std::isfinite(outL[std::size_t(i)])&&std::isfinite(outR[std::size_t(i)]),"Nonfinite output");
                const std::array<float,2> sample{outL[std::size_t(i)],outR[std::size_t(i)]};
                require(std::fwrite(sample.data(),sizeof(float),2,stdout)==2,"Output write failed");}
            ++callbacks;
        };
        if(measuredLazy){effect.dispatch(effOpen);effect.dispatch(effOpen);callback(128,false);}
        else{callback(128,false);effect.dispatch(effOpen);effect.dispatch(effOpen);}
        effect.dispatch(effSetSampleRate,0,44100.f);effect.dispatch(effSetBlockSize,511);effect.dispatch(effMainsChanged,1);
        for(int program=0;program<7;++program){
            effect.dispatch(effSetProgram,program);
            require(effect.plugin().getNormalised(13)==0.f,"Sound preset changed appended Live default");
            effect.value->setParameter(effect.value,3,1.f);effect.value->setParameter(effect.value,2,.625f);
            require(effect.plugin().getNormalised(1)==.625f&&effect.plugin().getNormalised(2)==.625f,"Read-only settings observation changed Link");
            effect.value->setParameter(effect.value,3,0.f);
            for(int block=0;block<24;++block)callback(std::array<int,4>{1,37,128,511}[std::size_t(block)%4],true);
            const auto state=effect.plugin().internalSaveState();
            require(effect.plugin().internalLoadState(state.data(),state.size()),"Edited native state restore failed");
            require(effect.plugin().getNormalised(13)==0.f,"Native state restore changed appended Live default");callback(128,true);
        }
        effect.dispatch(effMainsChanged);callback(128,true); // Shutdown gap is counted, audio still follows its original delegate.
        effect.dispatch(effMainsChanged,1);callback(128,true);effect.dispatch(effMainsChanged);
#if VOXSHIFT_HOST_PROFILE
        const auto result=effect.plugin().hostProfileStatus();
        require(result.startTimeouts==0,"Unexpected readiness timeout in normal/fault-preservation probe");
        require(result.total==callbacks&&result.total==result.recorded+result.unmeasured+result.dropped+result.invalid,"Lifetime callback accounting did not reconcile");
        require((legacyMode?result.legacy:result.replacing)==callbacks&&(!legacyMode?result.legacy:result.replacing)==0,"Original callback entry counters differ");
        require(result.unmeasured==((failedStart||failedAllocation)?callbacks:measuredLazy?1:2),"Startup/shutdown unmeasured callbacks were hidden");
        require(result.startFailures>0||!failedStart,"Invalid configuration did not report failure");
        const auto workerAllocationFailures=allocations::workerFailures.load(std::memory_order_relaxed);
        if(failedAllocation){
            require(workerAllocationFailures>0,"Worker scheduling-storage allocation fault did not fire");
            require(result.startFailures==workerAllocationFailures,"Worker allocation failure was not reported as a clean start failure");
            require(result.sessions==0&&result.recorded==0&&result.dropped==0&&result.invalid==0&&result.reportErrors==0,
                "Failed worker storage allocation published a session or report");
        }
        allocations::failWorkerBytes.store(0,std::memory_order_relaxed);
        require(result.reportErrors>0||!failedReport,"Unavailable output storage did not report failure");
        require(!result.active,"Service stayed active after suspended teardown");
        std::fprintf(stderr,"{\"passed\":true,\"profile_enabled\":true,\"callbacks\":%llu,\"recorded\":%llu,\"unmeasured\":%llu,\"dropped\":%llu,\"invalid\":%llu,\"report_errors\":%llu,\"start_failures\":%llu,\"sessions\":%llu,\"worker_storage_allocation_failures\":%u,\"legacy_mode\":%s,\"cpp_callback_allocations\":0,\"allocation_guard_scope\":\"after explicit local prepare; lazy prepare retained but not allocation gated\",\"caller_FP_preserved\":true,\"timing_claim\":false}\n",
            (unsigned long long)result.total,(unsigned long long)result.recorded,(unsigned long long)result.unmeasured,(unsigned long long)result.dropped,(unsigned long long)result.invalid,
            (unsigned long long)result.reportErrors,(unsigned long long)result.startFailures,(unsigned long long)result.sessions,workerAllocationFailures,legacyMode?"true":"false");
#else
        (void)failedReport;(void)failedStart;(void)failedAllocation;
        std::fprintf(stderr,"{\"passed\":true,\"profile_enabled\":false,\"callbacks\":%llu,\"legacy_mode\":%s,\"cpp_callback_allocations\":0,\"allocation_guard_scope\":\"after explicit local prepare; lazy prepare retained but not allocation gated\",\"caller_FP_preserved\":true,\"timing_claim\":false}\n",(unsigned long long)callbacks,legacyMode?"true":"false");
#endif
        require(!legacyMode||legacyCalls==callbacks,"Legacy delegate was replaced or called twice");return 0;
    }catch(const std::exception& error){allocations::watch=false;std::fprintf(stderr,"host profile native: %s\n",error.what());return 1;}
}
