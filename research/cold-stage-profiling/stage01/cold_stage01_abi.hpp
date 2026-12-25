// Fixture-only cold-stage01 ABI. No clocks, queue, statistics or audio algorithm here.
#pragma once
#include <cstdint>
#include <type_traits>
namespace voxshift_cold_stage01 {
inline constexpr std::uint32_t abiVersion=1,contextCount=6;
inline constexpr const char* stageNames[6]={"entire_tick","analysis_pitch_observation","cache_push","capture_cycle","tune_target","source_prefill"};
struct Stage {std::uint64_t calls=0,wallNs=0,cpuNs=0,wallSamples=0,cpuSamples=0;};
struct Snapshot {
    std::uint32_t version=abiVersion,bytes=sizeof(Snapshot),contexts=contextCount,reserved=0;
    std::uint64_t dropped=0,invalid=0;
    Stage stage[6]{};
};
static_assert(std::is_standard_layout<Snapshot>::value&&std::is_trivially_copyable<Snapshot>::value,"POD ABI required");
using Drain=int(*)(Snapshot*,std::uint32_t);
}
