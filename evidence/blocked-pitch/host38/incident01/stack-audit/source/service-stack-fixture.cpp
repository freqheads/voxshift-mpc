// Offline load-only fixture. The included frozen service body is unmodified.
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
#include <pthread.h>
#include <sys/resource.h>
#include <unistd.h>
#define VOXSHIFT_HYBRID_ANALYSIS_WORKER 0
// Standard-library headers have already been parsed. Expose only the frozen
// adapter to call its exact service body from a pthread with explicit attrs.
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

namespace {
using Profile=voxshift_detail::NativeHostProfile;
alignas(16) unsigned char alternateSignalStack[64*1024];
struct Context {
    Profile* profile=nullptr;
    std::atomic<std::size_t> observedStack{0};
    std::atomic<int> entryError{0};
};
void fault(int signal,siginfo_t*,void*) {
    if(signal==SIGSEGV){constexpr char text[]="FAULT_SIGSEGV\n";(void)::write(2,text,sizeof(text)-1);}
    else if(signal==SIGBUS){constexpr char text[]="FAULT_SIGBUS\n";(void)::write(2,text,sizeof(text)-1);}
    else {constexpr char text[]="FAULT_SIGABRT\n";(void)::write(2,text,sizeof(text)-1);}
    // Suppress OS core/crash collection: retain only the signal marker and
    // conventional exit status. This is a caught fault, not a clean pass.
    ::_exit(128+signal);
}
__attribute__((noinline)) void* entry(void* pointer) {
    auto& context=*static_cast<Context*>(pointer);
    stack_t signalStack{};signalStack.ss_sp=alternateSignalStack;
    signalStack.ss_size=sizeof(alternateSignalStack);
    if(::sigaltstack(&signalStack,nullptr)!=0){context.entryError.store(errno);return nullptr;}
#if defined(__APPLE__)
    context.observedStack.store(::pthread_get_stacksize_np(::pthread_self()));
#elif defined(__linux__)
    pthread_attr_t attributes;
    if(::pthread_getattr_np(::pthread_self(),&attributes)==0){
        std::size_t bytes=0;void* address=nullptr;
        if(::pthread_attr_getstack(&attributes,&address,&bytes)==0)context.observedStack.store(bytes);
        ::pthread_attr_destroy(&attributes);
    }
#endif
    constexpr char entered[]="SERVICE_ENTRY\n";(void)::write(2,entered,sizeof(entered)-1);
    context.profile->service();
    return nullptr;
}
}

int main(int argc,char** argv) {
    if(argc!=2)return 64;
    const auto requested=std::size_t(std::strtoull(argv[1],nullptr,10));
    rlimit core{};
    if(::setrlimit(RLIMIT_CORE,&core)!=0)return 65;
    rlimit verified{};
    if(::getrlimit(RLIMIT_CORE,&verified)!=0||verified.rlim_cur!=0)return 66;
    struct sigaction action{};action.sa_sigaction=fault;
    (void)sigemptyset(&action.sa_mask);action.sa_flags=SA_SIGINFO|SA_ONSTACK;
    if(::sigaction(SIGSEGV,&action,nullptr)||::sigaction(SIGBUS,&action,nullptr)||::sigaction(SIGABRT,&action,nullptr))return 67;
    pthread_attr_t attributes;
    int error=::pthread_attr_init(&attributes);
    if(error)return 68;
    error=::pthread_attr_setstacksize(&attributes,requested);
    if(error){std::fprintf(stderr,"STACK_ATTRIBUTE_ERROR=%d\n",error);::pthread_attr_destroy(&attributes);return 69;}
    // Main owns the profile on the heap. No audio callback or engine prepare
    // occurs; this fixture mirrors start's setup wait and stop flag only.
    auto profile=std::make_unique<Profile>();
    profile->stop_.store(false);profile->setup_.store(0);
    Context context;context.profile=profile.get();pthread_t worker{};
    error=::pthread_create(&worker,&attributes,entry,&context);
    ::pthread_attr_destroy(&attributes);
    if(error){std::fprintf(stderr,"THREAD_CREATE_ERROR=%d\n",error);return 70;}
    const auto limit=std::chrono::steady_clock::now()+std::chrono::seconds(3);
    while(!profile->setup_.load()&&!context.entryError.load()&&std::chrono::steady_clock::now()<limit)
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
    const auto setup=profile->setup_.load();
    profile->stop_.store(true,std::memory_order_release);
    error=::pthread_join(worker,nullptr);
    const auto snapshot=profile->snapshot();
    std::printf("{\"schema\":\"voxshift-host38-small-stack-load-only-v1\",\"requested_stack_bytes\":%zu,"
        "\"observed_stack_bytes\":%zu,\"setup\":%u,\"entry_error\":%d,\"join_error\":%d,"
        "\"sessions\":%llu,\"start_failures\":%llu,\"report_errors\":%llu,\"callbacks\":%llu,"
        "\"core_dump_limit\":0,\"audio_or_prepare_called\":false,\"service_body_unmodified\":true}\n",
        requested,context.observedStack.load(),setup,context.entryError.load(),error,
        static_cast<unsigned long long>(snapshot.sessions),static_cast<unsigned long long>(snapshot.startFailures),
        static_cast<unsigned long long>(snapshot.reportErrors),static_cast<unsigned long long>(snapshot.total));
    return setup==1&&!context.entryError.load()&&!error&&snapshot.sessions==1&&!snapshot.startFailures
        &&!snapshot.reportErrors&&!snapshot.total?0:71;
}
