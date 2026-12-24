// Actual RealtimeEngine retune rejection and successful-output adapter.
// DSP Lab owns compilation/source export/byte comparison in the Python test.
#include <LowLatencyVoiceEngine.h>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <memory>
#include <new>
#include <vector>

#if defined(VOXSHIFT_REALTIME_TEST_ACCESS) && VOXSHIFT_REALTIME_TEST_ACCESS
namespace {
bool countAllocations=false;
std::uint64_t allocations=0,deallocations=0;
}
void* operator new(std::size_t size){
    if(countAllocations)++allocations;
    if(auto* value=std::malloc(size?size:1))return value;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size){return ::operator new(size);}
void operator delete(void* value)noexcept{if(value&&countAllocations)++deallocations;std::free(value);}
void operator delete[](void* value)noexcept{::operator delete(value);}
void operator delete(void* value,std::size_t)noexcept{::operator delete(value);}
void operator delete[](void* value,std::size_t)noexcept{::operator delete(value);}
void* operator new(std::size_t size,std::align_val_t alignment){
    if(countAllocations)++allocations;
    void* value=nullptr;
    if(posix_memalign(&value,std::size_t(alignment),size?size:std::size_t(alignment)))throw std::bad_alloc();
    return value;
}
void* operator new[](std::size_t size,std::align_val_t alignment){return ::operator new(size,alignment);}
void operator delete(void* value,std::align_val_t)noexcept{::operator delete(value);}
void operator delete[](void* value,std::align_val_t)noexcept{::operator delete(value);}
void operator delete(void* value,std::size_t,std::align_val_t)noexcept{::operator delete(value);}
void operator delete[](void* value,std::size_t,std::align_val_t)noexcept{::operator delete(value);}

namespace vox {
struct RealtimeEngineTestAccess {
    static bool failure(int channel,int kind){
        auto engine=std::make_unique<RealtimeEngine>();engine->prepare(48000.f);
        Controls controls;controls.pitch=7;controls.formant=-5;
        engine->reset(controls);
        for(int i=0;i<6000;++i){
            const double phase=2.*3.14159265358979323846*220.*i/48000.;
            const float input=float(.15*std::sin(phase)+.07*std::sin(2.*phase)+.03*std::sin(3.*phase));
            float left=0,right=0;engine->tick(input,.7f*input,left,right,controls);
        }
        auto& generation=engine->generations_[std::size_t(engine->current_)];
        if(!generation.valid||generation.channel[std::size_t(channel)].significantCount==0)return false;
        engine->blendPosition_=engine->blendLength_; // Only the current generation is active.
        auto& model=generation.channel[std::size_t(channel)];
        const auto originalSpectrum=model.spectrum;
        if(kind==0)model.spectrum[1]=RealtimeEngine::Complex(std::numeric_limits<double>::quiet_NaN(),0.);
        if(kind==1){
            model.spectrum.fill(RealtimeEngine::Complex{});
            // The inverse starts below the bound, then crosses 64 partway
            // through this channel. A direct writer corrupts its valid prefix.
            model.spectrum[1]=RealtimeEngine::Complex(0.,128.*RealtimeEngine::Size*.5);
        }
        if(kind==2)model.spectrum[0]=RealtimeEngine::Complex(std::numeric_limits<double>::quiet_NaN(),0.);
        std::array<unsigned char,sizeof(generation)> before{};
        std::memcpy(before.data(),&generation,before.size());
        const auto beforeUpdates=engine->observation_.targetTableUpdates;
        const auto beforeFailures=engine->observation_.modelFailures;
        engine->clock_+=RealtimeEngine::RetuneCadence;
        engine->lastRetune_=engine->clock_-RealtimeEngine::RetuneCadence;
        allocations=deallocations=0;countAllocations=true;
        engine->retuneChangedTables(1.,1.);
        countAllocations=false;
        const auto rejectedAllocations=allocations,rejectedDeallocations=deallocations;
        const bool generationUnchanged=std::memcmp(before.data(),&generation,before.size())==0;
        const bool updatesUnchanged=engine->observation_.targetTableUpdates==beforeUpdates;
        const bool failureCounted=engine->observation_.modelFailures==beforeFailures+1;
        // A rejected preparation must not poison the reusable scratch or
        // prevent the next valid request from committing both channels.
        model.spectrum=originalSpectrum;
        engine->clock_+=RealtimeEngine::RetuneCadence;
        allocations=deallocations=0;countAllocations=true;
        engine->retuneChangedTables(1.,1.);
        countAllocations=false;
        const bool recovered=generation.valid&&generation.pitchRatio==1.&&generation.formantRatio==1.
            &&generation.targetSample==engine->clock_
            &&engine->observation_.targetTableUpdates==beforeUpdates+2
            &&engine->observation_.modelFailures==beforeFailures+1;
        const bool allocationFree=!(allocations||deallocations||rejectedAllocations||rejectedDeallocations);
        std::printf("{\"channel\":%d,\"fault\":\"%s\",\"generation_bytes_unchanged\":%s,"
            "\"target_updates_unchanged\":%s,\"failure_counted\":%s,\"recovered\":%s,"
            "\"cpp_allocations\":%llu,\"cpp_deallocations\":%llu}",channel,
            kind==0?"nonfinite-harmonic":kind==1?"late-inverse-bound":"nonfinite-inverse",
            generationUnchanged?"true":"false",updatesUnchanged?"true":"false",
            failureCounted?"true":"false",recovered?"true":"false",
            (unsigned long long)(allocations+rejectedAllocations),
            (unsigned long long)(deallocations+rejectedDeallocations));
        return generationUnchanged&&updatesUnchanged&&failureCounted&&recovered&&allocationFree;
    }
};
}
static int atomic(){
    // Explicit allocation calls prevent optimization from hiding this control.
    allocations=deallocations=0;countAllocations=true;
    void* volatile value=::operator new(32);::operator delete(value);
    countAllocations=false;
    const bool control=allocations==1&&deallocations==1;
    std::printf("{\"schema\":\"voxshift-realtime-retune-probe-v1\",\"allocation_positive_control\":%s,\"cases\":[",control?"true":"false");
    bool passed=control;
    for(int kind=0;kind<3;++kind)for(int channel=0;channel<2;++channel){
        if(kind||channel)std::putchar(',');
        passed=vox::RealtimeEngineTestAccess::failure(channel,kind)&&passed;
    }
    std::printf("]}\n");return passed?0:1;
}
#endif

static int preservation(){
    constexpr int rates[]={8000,44100,48000,96000,192000};
    constexpr int partitions[]={1,37,128,511,37};
    for(int scenario=0;scenario<5;++scenario){
        const int rate=rates[scenario],frames=int(rate*.24),block=partitions[scenario];
        auto engine=std::make_unique<vox::RealtimeEngine>();engine->prepare(float(rate));
        vox::Controls controls;controls.pitch=7;controls.formant=-5;engine->reset(controls);
        std::vector<std::array<float,12>> output(std::size_t(frames),std::array<float,12>{});
        std::vector<std::array<double,16>> observations;
        for(int start=0;start<frames;start+=block)for(int i=start;i<std::min(frames,start+block);++i){
            const int epoch=i/std::max(1,int(rate*.021));
            constexpr float pitch[]={-12,-5,0,7,12},formant[]={12,5,0,-3,-12};
            controls.pitch=pitch[epoch%5];controls.formant=formant[(epoch/2)%5];
            controls.mode=(epoch/3)%3;controls.link=epoch%7==4;
            controls.drive=float(epoch%4)*.2f;controls.mix=epoch%4==2?.35f:1.f;
            controls.gain=epoch%3==1?.5f:1.f;controls.bypass=epoch%9==6;
            if(i==int(rate*.105))engine->reset(controls);
            const double phase=2.*3.14159265358979323846*110.*i/rate;
            float left=i<int(rate*.015)||i>=int(rate*.19)?0.f:float(.12*std::sin(phase)+.06*std::sin(2.*phase)+.025*std::sin(3.*phase));
            float right=.7f*left,outLeft=0,outRight=0;
            if(scenario%2){engine->tick(left,right,left,right,controls);outLeft=left;outRight=right;}
            else engine->tick(left,right,outLeft,outRight,controls);
            const auto s=engine->stems();
            output[std::size_t(i)]={{outLeft,outRight,s.periodicL,s.periodicR,s.innovationL,s.innovationR,s.wetL,s.wetR,s.dryL,s.dryR,s.outputL,s.outputR}};
            if(i%128==0||i+1==frames){
                const auto o=engine->observation();
                observations.push_back({{double(o.samples),double(o.modelUpdates),double(o.modelFailures),double(o.targetTableUpdates),
                    double(o.tableGeneration),o.sourceHz,o.pitchRatio,o.formantRatio,o.sourceTableAgeSamples,o.targetTableAgeSamples,
                    o.controlTableAgeSamples,o.tableBlendWeight,o.modelGainL,o.modelGainR,double(o.modelValid),double(o.latencySamples)}});
            }
        }
        const auto o=engine->observation();
        if(!o.targetTableUpdates||o.modelFailures)return 4;
        if(std::fwrite(output.data(),sizeof(output[0]),output.size(),stdout)!=output.size())return 5;
        if(std::fwrite(observations.data(),sizeof(observations[0]),observations.size(),stdout)!=observations.size())return 6;
    }
    return 0;
}
int main(int argc,char** argv){
    if(argc!=2)return 2;
#if defined(VOXSHIFT_REALTIME_TEST_ACCESS) && VOXSHIFT_REALTIME_TEST_ACCESS
    if(std::strcmp(argv[1],"atomic")==0)return atomic();
#endif
    return std::strcmp(argv[1],"preservation")==0?preservation():3;
}
