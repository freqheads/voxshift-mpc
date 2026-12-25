// Actual type-layout snapshot, not a C++ ABI compatibility assertion.
#include "LowLatencyVoiceEngine.h"
#include <array>
#include <cstdint>
#include <cstdio>
#include <iostream>
#include <type_traits>
#include <utility>
template<class T,class=void>struct HasFinite:std::false_type{};
template<class T,class=void>struct HasBank:std::false_type{};
template<class T>struct HasFinite<T,std::void_t<decltype(std::declval<const T&>().suspendedFiniteRenderFftStatistics())>>:std::true_type{};
template<class T>struct HasBank<T,std::void_t<decltype(std::declval<const T&>().suspendedRenderFftBankStatistics())>>:std::true_type{};
static_assert(!HasFinite<vox::CycleTransformPolicy>::value&&!HasFinite<vox::RealtimeEngine>::value,"off has no finite getter");
static_assert(!HasBank<vox::CycleTransformPolicy>::value&&!HasBank<vox::RealtimeEngine>::value,"off has no bank getter");
#if defined(VOXSHIFT_RESEARCH_FINITE_RENDER_FFT)
static_assert(VOXSHIFT_RESEARCH_FINITE_RENDER_FFT==0,"finite remains off");
#endif
#if defined(VOXSHIFT_RESEARCH_RENDER_FFT_BANK)
static_assert(VOXSHIFT_RESEARCH_RENDER_FFT_BANK==0,"bank remains off");
#endif
int main(){
    const std::array<std::uint64_t,6> values={{sizeof(vox::CycleTransformPolicy),alignof(vox::CycleTransformPolicy),std::is_standard_layout<vox::CycleTransformPolicy>::value,
        sizeof(vox::RealtimeEngine),alignof(vox::RealtimeEngine),std::is_standard_layout<vox::RealtimeEngine>::value}};
    if(std::fwrite(values.data(),sizeof(values[0]),values.size(),stdout)!=values.size())return 3;
    std::cerr<<"{\"schema\":\"voxshift-default28-layout-v1\",\"CycleTransformPolicy\":{\"sizeof\":"<<values[0]<<",\"alignof\":"<<values[1]<<",\"is_standard_layout\":"<<(values[2]?"true":"false")
             <<"},\"RealtimeEngine\":{\"sizeof\":"<<values[3]<<",\"alignof\":"<<values[4]<<",\"is_standard_layout\":"<<(values[5]?"true":"false")<<"},\"new_getters_absent\":true}\n";
}
