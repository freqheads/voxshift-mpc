// Bounded public actual-engine integration. No SDK, audio host or CPU timing.
// Fixtures derive from rolling100_040_legacy_probe and the 037 stereo cases.
#include "VoxShiftRenderer.h"
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <limits>
#include <memory>
#include <vector>

#ifndef VOXSHIFT_RUNTIME_PROFILE
#define VOXSHIFT_RUNTIME_PROFILE 0
#endif
#ifndef VOXSHIFT_RESEARCH_PAIRED_REAL_FFT
#define VOXSHIFT_RESEARCH_PAIRED_REAL_FFT 0
#endif
#ifndef VOXSHIFT_RESEARCH_CACHED_READ_SESSION
#define VOXSHIFT_RESEARCH_CACHED_READ_SESSION 0
#endif
#ifndef VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC
#define VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC 0
#endif
#ifndef VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT
#define VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT 0
#endif
#ifndef VOXSHIFT_TEST_BLOCK
#define VOXSHIFT_TEST_BLOCK 128
#endif
static_assert(VOXSHIFT_STUDIO_RENDERER == VOXSHIFT_TEST_EXPECT_STUDIO, "renderer mismatch");
static_assert(VOXSHIFT_GUIDED_STEREO_RENDERER == 0, "common-source cohort only");
static_assert(VOXSHIFT_RUNTIME_PROFILE == VOXSHIFT_TEST_EXPECT_PROFILE, "profile mismatch");
static_assert(VOXSHIFT_RESEARCH_PAIRED_REAL_FFT == VOXSHIFT_TEST_EXPECT_PAIRED, "paired mismatch");
static_assert(VOXSHIFT_RESEARCH_CACHED_READ_SESSION == VOXSHIFT_TEST_EXPECT_SESSION, "session mismatch");
static_assert(VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC == VOXSHIFT_TEST_EXPECT_PERIODIC, "periodic mismatch");
static_assert(VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT == 0, "negative binary policy remains off");
#ifdef __FAST_MATH__
#error "public preservation check requires ordinary floating-point arithmetic"
#endif

namespace {
struct Frame { float left=0, right=0; vox::Controls controls; };
constexpr double tau=6.283185307179586476925286766559;
bool passed=true;
std::uint64_t modelledCases=0, framesProcessed=0;
void check(bool condition) { if (!condition) passed=false; }
template<class T> void emit(const T& value) {
    check(std::isfinite(double(value)));
    if (std::fwrite(&value,sizeof(value),1,stdout)!=1) std::exit(3);
}
std::uint32_t bits(float sample) {
    std::uint32_t value=0;std::memcpy(&value,&sample,sizeof(value));return value;
}
std::vector<Frame> fixture(int rate,int stereo) {
    const int count=rate/5;
    std::vector<Frame> result(std::size_t(count),Frame{});
    for (int n=0;n<count;++n) {
        const double a=tau*220.*double(n)/double(rate);
        auto& f=result[std::size_t(n)];
        f.left=float(.18*std::sin(a+.31)+.06*std::sin(3.*a+.17));
        f.right=float(.126*std::sin(a+.31)+.042*std::sin(3.*a+.17));
        if(stereo==1)f.right=-f.left;
        if(stereo==2)f.right=0;
        if(stereo==3)f.left=0;
        if(stereo==4)f.right=float(.126*std::sin(a+.31+.7)+.042*std::sin(3.*a+.17+2.1));
        if(n>=count*4/5)f.left=f.right=0;
        if(n==27)f.left=std::numeric_limits<float>::quiet_NaN();
        if(n==91)f.right=std::numeric_limits<float>::infinity();
        auto& c=f.controls;
        c.pitch=n<count/4?7.f:n<count/2?-5.f:12.f;
        c.formant=n<count/3?3.f:-4.f;c.link=n>=count/2;
        c.drive=n<count/2?.15f:.55f;c.mix=n<count/2?.8f:.4f;
        c.gain=n<count/2?.65f:1.2f;c.bypass=n>=count*7/8;
        c.mode=n<count/3?0:n<count*2/3?1:2;
    }
    return result;
}
void run(voxshift_detail::SelectedEngine& engine,const std::vector<Frame>& input,
         std::vector<std::uint32_t>& witness,bool replay) {
    engine.reset(input.front().controls);
    std::size_t outputIndex=0;
    const auto save=[&](float sample) {
        emit(sample);
        if(replay)check(outputIndex<witness.size() && witness[outputIndex]==bits(sample));
        else witness.push_back(bits(sample));
        ++outputIndex;
    };
    bool sawModel=false;
    std::size_t epoch=0;
    for(std::size_t begin=0;begin<input.size();begin+=VOXSHIFT_TEST_BLOCK) {
        const auto end=std::min(input.size(),begin+VOXSHIFT_TEST_BLOCK);
        for(std::size_t n=begin;n<end;++n) {
            if(n==input.size()*3/4) { engine.reset(input[n].controls);epoch=n; }
            float left=0,right=0;
            const auto& f=input[n];engine.tick(f.left,f.right,left,right,f.controls);
#if !VOXSHIFT_STUDIO_RENDERER
            const auto o=engine.observation();const auto s=engine.stems();
            check(o.samples==n-epoch+1 && engine.latencySamples()==0 && o.latencySamples==0);
            check(!o.modelFailures && !o.futureReadAttempts && !o.staleReadAttempts && !o.filterFailures);
            check(std::isfinite(o.sourceHz) && std::isfinite(o.confidence));
            sawModel|=o.modelValid;
            for(float value:std::array<float,8>{{s.periodicL,s.periodicR,s.innovationL,s.innovationR,
                                                s.wetL,s.wetR,s.dryL,s.dryR}}) {
                save(value);
            }
#endif
            save(left);save(right);++framesProcessed;
        }
    }
#if !VOXSHIFT_STUDIO_RENDERER
    check(sawModel);modelledCases+=sawModel;
#else
    (void)sawModel;(void)epoch;
#endif
    check(outputIndex==witness.size());
}
}
int main() {
    for(int rate:{44100,48000}) {
        auto engine=std::make_unique<voxshift_detail::SelectedEngine>();
        voxshift_detail::prepareSelectedEngine(*engine,float(rate));
        for(int stereo=0;stereo<5;++stereo) {
            const auto input=fixture(rate,stereo);
            std::vector<std::uint32_t> witness;
            witness.reserve(input.size()*(VOXSHIFT_STUDIO_RENDERER?2:10));
            run(*engine,input,witness,false);run(*engine,input,witness,true);
        }
    }
    std::cerr<<"{\"passed\":"<<(passed?"true":"false")
        <<",\"renderer\":\""<<voxshift_detail::rendererName<<"\",\"profile\":"<<VOXSHIFT_RUNTIME_PROFILE
        <<",\"paired_real_fft\":"<<VOXSHIFT_RESEARCH_PAIRED_REAL_FFT
        <<",\"cached_read_session\":"<<VOXSHIFT_RESEARCH_CACHED_READ_SESSION
        <<",\"certified_periodic\":"<<VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC
        <<",\"binary_source_product\":"<<VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT
        <<",\"block_partition\":"<<VOXSHIFT_TEST_BLOCK
        <<",\"cases\":10,\"reset_passes_per_case\":2,\"modelled_cases\":"<<modelledCases
        <<",\"frames_processed\":"<<framesProcessed<<"}\n";
    return passed?0:1;
}
