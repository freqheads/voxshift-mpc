// Source-bound offline lifecycle probes. No SDK/audio engine or device runs.
// SPDX-License-Identifier: MIT
#include <dsp_lab/runtime_profile.hpp>
#include <dsp_lab/runtime_thread_observation.hpp>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstring>
#include <memory>
#include <optional>
#include <thread>
#include <cerrno>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <exception>
#include <new>
#include <stdexcept>
#include <string>
#include <sys/resource.h>
#include <unistd.h>

#define VOXSHIFT_HYBRID_ANALYSIS_WORKER 0
// Parse all standard/shared headers before exposing only this plugin adapter.
// This changes access control for the fixture, never the included method bodies.
#if defined(__clang__)
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wkeyword-macro"
#endif
#define private public
#include "VoxShiftHostProfile.h"
#undef private
#if defined(__clang__)
#pragma clang diagnostic pop
#endif

namespace fixture {
using Profile=voxshift_detail::NativeHostProfile;
#ifndef VOXSHIFT_LIFECYCLE_HAS_TIMEOUT_COUNTER
#define VOXSHIFT_LIFECYCLE_HAS_TIMEOUT_COUNTER 0
#endif
#ifndef VOXSHIFT_LIFECYCLE_EXPECT_TIMEOUT_FAILURES
#define VOXSHIFT_LIFECYCLE_EXPECT_TIMEOUT_FAILURES 0
#endif
constexpr std::size_t storageBytes=sizeof(std::array<Profile::ThreadState,Profile::TidSlots>);
std::atomic<bool> gateEnabled{false},gateAnyAllocation{false},gateEntered{false},gateReleased{false};
std::atomic<bool> throwAfterGate{false};
std::atomic<unsigned> setupAllocationFailures{0},creationAllocationFailures{0};
std::atomic<std::size_t> creationAllocationBytes{0};
thread_local bool serviceThread=false,failNextCallerAllocation=false;
alignas(16) unsigned char signalStack[64*1024];

void beforeAllocation(std::size_t bytes){
    if(failNextCallerAllocation){
        failNextCallerAllocation=false;creationAllocationBytes.store(bytes);
        creationAllocationFailures.fetch_add(1);throw std::bad_alloc();
    }
    if(bytes==storageBytes)serviceThread=true;
    if(!serviceThread||!gateEnabled.load(std::memory_order_acquire)||
       (!gateAnyAllocation.load(std::memory_order_relaxed)&&bytes!=storageBytes))return;
    bool expected=false;
    if(!gateEntered.compare_exchange_strong(expected,true,std::memory_order_acq_rel))return;
    constexpr char marker[]="WORKER_ALLOCATION_GATE\n";(void)::write(2,marker,sizeof(marker)-1);
    while(!gateReleased.load(std::memory_order_acquire))std::this_thread::sleep_for(std::chrono::milliseconds(1));
    if(throwAfterGate.load(std::memory_order_acquire)){
        setupAllocationFailures.fetch_add(1);throw std::bad_alloc();
    }
}
void openGate(bool any=false,bool failAfterRelease=false)noexcept{
    gateReleased.store(false);gateEntered.store(false);gateAnyAllocation.store(any);
    throwAfterGate.store(failAfterRelease);
    gateEnabled.store(true,std::memory_order_release);
}
void releaseGate()noexcept{gateReleased.store(true,std::memory_order_release);gateEnabled.store(false);}
void require(bool condition,const char* message){if(!condition)throw std::runtime_error(message);}
void requireNoTimeout(const Profile::Snapshot& status){
#if VOXSHIFT_LIFECYCLE_HAS_TIMEOUT_COUNTER
    require(status.startTimeouts==0,"Normal lifecycle published a startup timeout");
#else
    (void)status;
#endif
}
std::string timeoutCount(const Profile::Snapshot& status){
#if VOXSHIFT_LIFECYCLE_HAS_TIMEOUT_COUNTER
    return std::to_string(status.startTimeouts);
#else
    (void)status;return "null";
#endif
}
template<class Predicate>void until(Predicate predicate,const char* message){
    const auto limit=std::chrono::steady_clock::now()+std::chrono::seconds(6);
    while(!predicate()){
        if(std::chrono::steady_clock::now()>=limit)throw std::runtime_error(message);
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
}
void terminateChild()noexcept{
    constexpr char marker[]="EXPECTED_UNSUPPORTED_DESTRUCTION_TERMINATE\n";
    (void)::write(2,marker,sizeof(marker)-1);::_exit(86);
}
void fault(int signal,siginfo_t*,void*){
    constexpr char marker[]="UNEXPECTED_CHILD_SIGNAL\n";(void)::write(2,marker,sizeof(marker)-1);
    ::_exit(128+signal);
}
void protectChild(){
    rlimit limit{};require(::setrlimit(RLIMIT_CORE,&limit)==0,"Cannot disable cores");
    rlimit actual{};require(::getrlimit(RLIMIT_CORE,&actual)==0&&actual.rlim_cur==0,"Core limit not zero");
    stack_t alternate{};alternate.ss_sp=signalStack;alternate.ss_size=sizeof(signalStack);
    require(::sigaltstack(&alternate,nullptr)==0,"Cannot set alternate signal stack");
    struct sigaction action{};action.sa_sigaction=&fault;action.sa_flags=SA_SIGINFO|SA_ONSTACK;
    (void)sigemptyset(&action.sa_mask);
    for(int signal:{SIGABRT,SIGBUS,SIGSEGV,SIGALRM})require(::sigaction(signal,&action,nullptr)==0,"Cannot set child signal handler");
    std::set_terminate(&terminateChild);::alarm(12);
}
void serial(){
    Profile profile;
    require(profile.start()&&profile.start(),"Serialized duplicate start failed");
    require(profile.stop()&&profile.stop(),"Serialized duplicate stop failed");
    require(profile.start()&&profile.stop(),"Serialized restart failed");
    const auto status=profile.snapshot();
    requireNoTimeout(status);
    require(!status.active&&!profile.worker_.joinable()&&profile.session_.load()==nullptr,"Serialized cleanup incomplete");
    require(status.sessions==2&&!status.total&&!status.startFailures&&!status.lifecycleCollisions&&!status.reportErrors,"Serialized counters differ");
    std::printf("{\"case\":\"serial\",\"passed\":true,\"sessions\":2,\"callbacks\":0,\"worker_joinable\":false,\"start_timeouts\":%s,\"core_limit\":0,\"sdk_or_audio_engine_called\":false}\n",timeoutCount(status).c_str());
}
void activeScope(bool destroy){
    auto profile=std::make_unique<Profile>();require(profile->start(),"Active-scope setup failed");requireNoTimeout(profile->snapshot());
    if(destroy){
        // This is deliberately unsupported owner destruction with a live borrow.
        // No owner or scope access follows destruction: terminate exits the child.
        auto* scope=new Profile::CallbackScope(*profile,false,1,nullptr,0,[]{return 44100.;},[]{return Profile::Values{};});
        (void)scope;require(profile->state_.load()==Profile::callback,"Scope did not claim callback role");
        constexpr char marker[]="UNSUPPORTED_OWNER_DESTRUCTION_WITH_ACTIVE_SCOPE\n";
        (void)::write(2,marker,sizeof(marker)-1);profile.reset();
        constexpr char unexpected[]="UNEXPECTED_DESTRUCTOR_RETURN\n";
        (void)::write(2,unexpected,sizeof(unexpected)-1);::_exit(88);
    }
    bool stopped=false;
    {
        Profile::CallbackScope scope(*profile,false,1,nullptr,0,[]{return 44100.;},[]{return Profile::Values{};});
        require(profile->state_.load()==Profile::callback,"Scope did not claim callback role");
        stopped=profile->stop();
        require(!stopped&&profile->worker_.joinable()&&profile->session_.load()!=nullptr,"Active-scope stop did not retain live worker/session");
    }
    require(profile->stop(),"Quiescent stop after scope release failed");const auto status=profile->snapshot();
    requireNoTimeout(status);
    require(!status.active&&!profile->worker_.joinable()&&profile->session_.load()==nullptr,"Released-scope cleanup incomplete");
    require(status.total==1&&status.recorded==1&&status.unmeasured==0&&status.lifecycleCollisions==1,"Active-scope counters differ");
    std::printf("{\"case\":\"stop-active-scope\",\"passed\":true,\"stop_while_active\":false,\"stop_after_release\":true,\"callbacks\":1,\"recorded\":1,\"lifecycle_collisions\":1,\"unsupported_overlap\":true,\"start_timeouts\":%s,\"core_limit\":0,\"sdk_or_audio_engine_called\":false}\n",timeoutCount(status).c_str());
}
void stopDuringStart(){
    Profile profile;openGate();bool started=false;std::atomic<bool> returned{false};
    std::thread starter([&]{started=profile.start();returned.store(true,std::memory_order_release);});
    until([]{return gateEntered.load(std::memory_order_acquire);},"Startup gate did not enter");
    require(profile.state_.load()==Profile::lifecycle&&profile.setup_.load()==0&&profile.session_.load()==nullptr,"Unexpected gated startup publication");
    const bool stopped=profile.stop();require(!stopped&&!returned.load(),"Overlapping startup stop was not rejected");
    releaseGate();starter.join();require(started&&returned.load(),"Released startup did not complete");
    require(profile.stop(),"Final quiescent startup cleanup failed");const auto status=profile.snapshot();
    requireNoTimeout(status);
    require(!profile.worker_.joinable()&&!status.active&&status.sessions==1&&status.lifecycleCollisions==1,"Overlapping-start cleanup differs");
    std::printf("{\"case\":\"stop-during-start\",\"passed\":true,\"setup_at_gate\":0,\"session_at_gate\":false,\"overlap_stop\":false,\"start_after_release\":true,\"quiescent_cleanup\":true,\"unsupported_overlapping_controls\":true,\"start_timeouts\":%s,\"core_limit\":0,\"sdk_or_audio_engine_called\":false}\n",timeoutCount(status).c_str());
}
void startDuringStop(){
    Profile profile;require(profile.start(),"Stop-overlap setup failed");openGate(true);
    // The service's next report allocation is the positive synchronization
    // point. No sleep duration is interpreted as a successful join boundary.
    until([]{return gateEntered.load(std::memory_order_acquire);},"Report gate did not enter");
    bool stopped=false;std::atomic<bool> returned{false};
    std::thread stopper([&]{stopped=profile.stop();returned.store(true,std::memory_order_release);});
    until([&]{return profile.state_.load()==Profile::lifecycle&&profile.stop_.load();},"Stop did not claim lifecycle");
    require(!returned.load(),"Gated join returned early");
    const bool started=profile.start();require(!started&&!returned.load(),"Start during gated stop was not rejected");
    releaseGate();stopper.join();const auto status=profile.snapshot();
    requireNoTimeout(status);
    require(stopped&&!profile.worker_.joinable()&&!status.active&&profile.session_.load()==nullptr,"Gated stop did not clean up");
    require(status.lifecycleCollisions==1,"Stop-overlap collision not reported");
    std::printf("{\"case\":\"start-during-stop\",\"passed\":true,\"join_blocked_before_release\":true,\"overlap_start\":false,\"stop_after_release\":true,\"worker_handle_race_absence_proved\":false,\"unsupported_overlapping_controls\":true,\"start_timeouts\":%s,\"core_limit\":0,\"sdk_or_audio_engine_called\":false}\n",timeoutCount(status).c_str());
}
void startupTimeout(){
    Profile profile;openGate();bool started=true;std::atomic<bool> returned{false};
    std::thread starter([&]{started=profile.start();returned.store(true,std::memory_order_release);});
    until([]{return gateEntered.load(std::memory_order_acquire);},"Timeout startup gate did not enter");
    until([&]{return profile.stop_.load(std::memory_order_acquire);},"Readiness timeout did not signal stop");
    require(profile.setup_.load()==0&&profile.session_.load()==nullptr&&!returned.load(),"Timeout did not remain in readiness0/join boundary");
    const auto failuresBefore=profile.snapshot().startFailures;
    releaseGate();starter.join();const auto status=profile.snapshot();
    require(!started&&returned.load()&&!profile.worker_.joinable()&&profile.session_.load()==nullptr&&!status.active,"Released timeout did not cleanly return false");
    constexpr std::uint64_t expected=VOXSHIFT_LIFECYCLE_EXPECT_TIMEOUT_FAILURES;
    require(failuresBefore==expected&&status.startFailures==expected&&status.sessions==1,"Bound timeout failure accounting differs");
#if VOXSHIFT_LIFECYCLE_HAS_TIMEOUT_COUNTER
    require(status.startTimeouts==expected,"Bound timeout event accounting differs");
#endif
    std::printf("{\"case\":\"startup-timeout\",\"passed\":true,\"setup_before_release\":0,\"session_before_release\":false,\"stop_signalled_before_release\":true,\"caller_returned_before_release\":false,\"start_result\":false,\"quiescent_cleanup\":true,\"start_failures\":%llu,\"start_timeouts\":%s,\"sessions_after_release\":1,\"known_timeout_counter_gap\":%s,\"elapsed_time_is_not_performance_evidence\":true,\"core_limit\":0,\"sdk_or_audio_engine_called\":false}\n",
        static_cast<unsigned long long>(status.startFailures),timeoutCount(status).c_str(),expected==0?"true":"false");
}
void timeoutThenSetupException(){
    Profile profile;openGate(false,true);bool started=true;std::atomic<bool> returned{false};
    std::thread starter([&]{started=profile.start();returned.store(true,std::memory_order_release);});
    until([]{return gateEntered.load(std::memory_order_acquire);},"Exception startup gate did not enter");
    until([&]{return profile.stop_.load(std::memory_order_acquire);},"Exception readiness timeout did not signal stop");
    require(profile.setup_.load()==0&&profile.session_.load()==nullptr&&!returned.load(),"Exception timeout boundary changed");
    constexpr std::uint64_t expectedTimeouts=VOXSHIFT_LIFECYCLE_EXPECT_TIMEOUT_FAILURES;
    require(profile.snapshot().startFailures==expectedTimeouts,"Pre-release timeout failure count differs");
    releaseGate();starter.join();const auto status=profile.snapshot();
    require(setupAllocationFailures.load()==1,"Post-timeout allocation exception did not fire exactly once");
    require(!started&&returned.load()&&!profile.worker_.joinable()&&profile.session_.load()==nullptr&&!status.active,
        "Post-timeout exception cleanup incomplete");
    require(profile.setup_.load()==2&&status.sessions==0&&status.startFailures==expectedTimeouts+1,
        "Timeout plus setup exception event accounting differs");
#if VOXSHIFT_LIFECYCLE_HAS_TIMEOUT_COUNTER
    require(status.startTimeouts==expectedTimeouts,"Timeout plus exception timeout count differs");
#endif
    std::printf("{\"case\":\"timeout-then-setup-exception\",\"passed\":true,\"setup_before_release\":0,\"setup_after_release\":2,\"stop_signalled_before_release\":true,\"caller_returned_before_release\":false,\"injected_setup_allocation_failures\":1,\"start_result\":false,\"start_failures\":%llu,\"start_timeouts\":%s,\"sessions\":0,\"quiescent_cleanup\":true,\"failure_counter_semantics\":\"events, not failed attempts\",\"core_limit\":0,\"sdk_or_audio_engine_called\":false}\n",
        static_cast<unsigned long long>(status.startFailures),timeoutCount(status).c_str());
}
void creationAllocationFailure(){
    Profile profile;
    // No potentially allocating caller operation occurs between this arm and
    // start(). The consumed flag proves this one-shot seam was non-vacuous.
    failNextCallerAllocation=true;const bool started=profile.start();
    const bool consumed=!failNextCallerAllocation;failNextCallerAllocation=false;
    const auto failed=profile.snapshot();
    require(consumed&&creationAllocationFailures.load()==1&&creationAllocationBytes.load()>0,
        "Thread-construction caller allocation fault did not fire");
    require(!started&&!profile.worker_.joinable()&&profile.session_.load()==nullptr&&!failed.active,
        "Thread-construction allocation failure leaked a live handle/session");
    require(failed.startFailures==1&&failed.sessions==0,"Thread-construction failure accounting differs");
    requireNoTimeout(failed);
    require(profile.start()&&profile.stop(),"Clean start/stop after construction failure failed");
    const auto recovered=profile.snapshot();requireNoTimeout(recovered);
    require(recovered.startFailures==1&&recovered.sessions==1&&!recovered.active&&!profile.worker_.joinable()&&profile.session_.load()==nullptr,
        "Construction failure was not sticky across clean recovery");
    std::printf("{\"case\":\"creation-allocation-failure\",\"passed\":true,\"injected_caller_allocation_failures\":1,\"injected_allocation_bytes\":%zu,\"start_result\":false,\"sessions_before_recovery\":0,\"start_failures\":1,\"start_timeouts\":%s,\"clean_restart_stop\":true,\"sessions_after_recovery\":1,\"os_thread_creation_resource_failure_tested\":false,\"core_limit\":0,\"sdk_or_audio_engine_called\":false}\n",
        creationAllocationBytes.load(),timeoutCount(recovered).c_str());
}
} // namespace fixture

// Test-only interposition gates worker allocations; it never changes the
// profiler's method bodies, scheduling policy or production allocation path.
void* operator new(std::size_t bytes){fixture::beforeAllocation(bytes);if(auto* p=std::malloc(bytes?bytes:1))return p;throw std::bad_alloc();}
void operator delete(void* pointer)noexcept{std::free(pointer);}
void* operator new[](std::size_t bytes){return ::operator new(bytes);}
void operator delete[](void* pointer)noexcept{::operator delete(pointer);}
void operator delete(void* pointer,std::size_t)noexcept{::operator delete(pointer);}
void operator delete[](void* pointer,std::size_t)noexcept{::operator delete(pointer);}

int main(int argc,char** argv){
    try{
        fixture::protectChild();fixture::require(argc==2,"Expected one case name");
        const std::string name=argv[1];
        if(name=="serial")fixture::serial();
        else if(name=="stop-active-scope")fixture::activeScope(false);
        else if(name=="destroy-active-scope")fixture::activeScope(true);
        else if(name=="stop-during-start")fixture::stopDuringStart();
        else if(name=="start-during-stop")fixture::startDuringStop();
        else if(name=="startup-timeout")fixture::startupTimeout();
        else if(name=="timeout-then-setup-exception")fixture::timeoutThenSetupException();
        else if(name=="creation-allocation-failure")fixture::creationAllocationFailure();
        else throw std::runtime_error("Unknown lifecycle case");
        return 0;
    }catch(const std::exception& error){
        fixture::releaseGate();std::fprintf(stderr,"lifecycle39: %s\n",error.what());return 1;
    }
}
