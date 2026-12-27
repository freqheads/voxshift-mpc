// Source-only AArch64 ABI probe. No device execution or production modification.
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
#include <cstddef>
#define VOXSHIFT_HYBRID_ANALYSIS_WORKER 0
// Standard headers are already parsed. Expose only the frozen adapter's
// access labels so its actual layout can be recorded without code changes.
#define private public
#include "VoxShiftHostProfile.h"
#undef private
using Profile=voxshift_detail::NativeHostProfile;
extern "C" const unsigned long host38_abi_sizes[] = {
    sizeof(dsp_lab::profile::LinuxThreadSchedule),
    alignof(dsp_lab::profile::LinuxThreadSchedule),
    sizeof(Profile::ThreadState),
    sizeof(std::array<Profile::ThreadState,Profile::TidSlots>),
    sizeof(Profile::Session),
    sizeof(Profile::Session::Config),
    sizeof(Profile::Session::Statistics),
    Profile::Session::queueBytes(),
    offsetof(Profile,recorded_),
    offsetof(Profile,dropped_),
    offsetof(Profile,invalid_),
    offsetof(Profile,reportErrors_),
    offsetof(Profile,cpuClockFailures_),
    offsetof(Profile,wallClockFailures_)
};
extern "C" void host38_service_abi_probe(Profile* p) {p->service();}
