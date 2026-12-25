// Qualification32 wrapper; exact shared Environment fragment and existing allocation hooks.
#include "VoxShiftRuntimePolicy.h"
#include <dsp_lab/runtime_period_hints.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <stdexcept>
// Same test-only access-control seam pattern as maintained Neumaier fixtures.
#define private public
#include "AdaptiveVoiceTracker.h"
#undef private
#define main snapshot32_unused_lifecycle_main
#include "realtime_lifecycle_probe.cpp"
#undef main
#include <cfenv>
static unsigned failures32 = 0;
static void check(bool ok, const char* name) {
    if (!ok) { ++failures32; std::fprintf(stderr, "FAIL %s\n", name); }
}
struct Environment {
    std::fenv_t saved{};
#if defined(__aarch64__)
    std::uint64_t fpcr = 0, fpsr = 0, nearest = 0;
#elif defined(__SSE__)
    unsigned csr = 0, nearest = 0;
#endif
    Environment() {
#if defined(__aarch64__)
        __asm__ volatile("mrs %0,fpcr" : "=r"(fpcr)); __asm__ volatile("mrs %0,fpsr" : "=r"(fpsr));
#elif defined(__SSE__)
        csr = _mm_getcsr();
#endif
        check(std::feholdexcept(&saved) == 0 && std::fesetround(FE_TONEAREST) == 0, "masked nearest environment");
#if defined(__aarch64__)
        __asm__ volatile("mrs %0,fpcr" : "=r"(nearest));
#elif defined(__SSE__)
        nearest = _mm_getcsr();
#endif
    }
    void select(int fz) {
#if defined(__aarch64__)
        const auto value = (nearest & ~(std::uint64_t(1) << 24)) | (std::uint64_t(fz) << 24);
        __asm__ volatile("msr fpcr,%0\n\tisb" :: "r"(value) : "memory");
        std::uint64_t actual; __asm__ volatile("mrs %0,fpcr" : "=r"(actual)); check(actual == value, "actual ARM FZ scope");
#elif defined(__SSE__)
        const auto value = (nearest & ~((1u << 15) | (1u << 6))) | (unsigned(fz) << 15);
        _mm_setcsr(value); check(_mm_getcsr() == value, "actual SSE FTZ scope, DAZ off");
#else
        (void)fz;
#endif
    }
    ~Environment() {
        (void)std::fesetenv(&saved);
#if defined(__aarch64__)
        __asm__ volatile("msr fpcr,%0\n\tisb" :: "r"(fpcr) : "memory");
        __asm__ volatile("msr fpsr,%0" :: "r"(fpsr) : "memory");
#elif defined(__SSE__)
        _mm_setcsr(csr);
#endif
    }
};
#define main snapshot32_trace_one_rate
#include "crossing_snapshot_trace32.cpp"
#undef main
int main(int argc, char** argv) {
    if (argc != 2 || (argv[1][0] != '0' && argv[1][0] != '1')) return 2;
    std::uint64_t oldFpcr = 0, oldFpsr = 0;
    __asm__ volatile("mrs %0,fpcr" : "=r"(oldFpcr));
    __asm__ volatile("mrs %0,fpsr" : "=r"(oldFpsr));
    int code = 0;
    {
        Environment scope;
        scope.select(argv[1][0]-'0');
        std::uint64_t active = 0; __asm__ volatile("mrs %0,fpcr" : "=r"(active));
        word(active);
        for (const char* rate : {"8000","44100","48000","96000","192000"}) {
            char* args[] = {argv[0], const_cast<char*>(rate)};
            code = snapshot32_trace_one_rate(2, args);
            if (code) break;
        }
    }
    std::uint64_t finalFpcr = 0, finalFpsr = 0;
    __asm__ volatile("mrs %0,fpcr" : "=r"(finalFpcr));
    __asm__ volatile("mrs %0,fpsr" : "=r"(finalFpsr));
    check(finalFpcr == oldFpcr && finalFpsr == oldFpsr, "caller FPCR/FPSR restored");
    const auto beforeAlloc = allocation[1], beforeFree = deallocation[1];
    { RtScope scope(RtKind::tick); allocationSink = ::operator new(32);
      ::operator delete(const_cast<void*>(allocationSink)); allocationSink = nullptr; }
    check(allocation[1] == beforeAlloc+1 && deallocation[1] == beforeFree+1,
          "allocation hooks positive control");
    std::fprintf(stderr, "fz=%c restoration=checked allocation_control=checked failures=%u\n", argv[1][0], failures32);
    return code ? code : failures32 ? 6 : 0;
}
