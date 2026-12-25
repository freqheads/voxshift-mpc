// Fixture-only cold-stage02 POD ABI; explicit owner lifecycle, no clock/queue implementation.
#pragma once
#include <cstdint>
#include <type_traits>
namespace voxshift_cold_stage02 {
inline constexpr std::uint32_t abiVersion=2,contextCount=6;
inline constexpr const char* stageNames[6]={"entire_tick","analysis_pitch_observation","cache_push","capture_cycle","tune_target","source_prefill"};
struct Stage {std::uint64_t calls,wallNs,cpuNs,wallSamples,cpuSamples;};
struct Snapshot {
    std::uint32_t version,bytes,contexts,reserved;
    std::uint64_t dropped,invalid;
    std::uint64_t ownerAllocations,ownerReleases,ownerAllocationFailures,lifecycleErrors;
    std::uint32_t ownerLive,terminalRead;
    Stage stage[6];
};
static_assert(std::is_standard_layout<Snapshot>::value&&std::is_trivial<Snapshot>::value&&
              std::is_trivially_copyable<Snapshot>::value&&std::is_trivially_destructible<Snapshot>::value,"Trivial POD ABI required");
using Drain=int(*)(Snapshot*,std::uint32_t);
}
