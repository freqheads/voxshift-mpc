// Actual RealtimeEngine lifecycle adapter. Shared DSP Lab owns byte transport.
// CLI: scenario rate partition inPlace metadataPath [inputPath or -].
// Tick/reset C++ allocation counters exclude setup/reprepare and observer IO.
#include <LowLatencyVoiceEngine.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <memory>
#include <new>
#include <string>
#include <vector>

#ifndef VOXSHIFT_LIFECYCLE_FORCE_ALLOCATION
#define VOXSHIFT_LIFECYCLE_FORCE_ALLOCATION 0
#endif

namespace {
enum class RtKind{none,tick,reset};
RtKind rtKind=RtKind::none;
std::array<std::uint64_t,3> allocation{},deallocation{};
volatile void* allocationSink=nullptr;
struct RtScope{explicit RtScope(RtKind kind){rtKind=kind;}~RtScope(){rtKind=RtKind::none;}};
void forcedAllocation(){
#if VOXSHIFT_LIFECYCLE_FORCE_ALLOCATION
    allocationSink=::operator new(32);::operator delete(const_cast<void*>(allocationSink));allocationSink=nullptr;
#endif
}
}
void* operator new(std::size_t bytes){if(rtKind!=RtKind::none)++allocation[std::size_t(rtKind)];if(auto p=std::malloc(bytes?bytes:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t bytes){return ::operator new(bytes);}
void operator delete(void* pointer)noexcept{if(pointer&&rtKind!=RtKind::none)++deallocation[std::size_t(rtKind)];std::free(pointer);}
void operator delete[](void* pointer)noexcept{::operator delete(pointer);}
void operator delete(void* pointer,std::size_t)noexcept{::operator delete(pointer);}
void operator delete[](void* pointer,std::size_t)noexcept{::operator delete(pointer);}
void* operator new(std::size_t bytes,std::align_val_t alignment){
    if(rtKind!=RtKind::none)++allocation[std::size_t(rtKind)];void* result=nullptr;
    if(posix_memalign(&result,std::size_t(alignment),bytes?bytes:std::size_t(alignment)))throw std::bad_alloc();return result;
}
void* operator new[](std::size_t bytes,std::align_val_t alignment){return ::operator new(bytes,alignment);}
void operator delete(void* pointer,std::align_val_t)noexcept{::operator delete(pointer);}
void operator delete[](void* pointer,std::align_val_t)noexcept{::operator delete(pointer);}
void operator delete(void* pointer,std::size_t,std::align_val_t)noexcept{::operator delete(pointer);}
void operator delete[](void* pointer,std::size_t,std::align_val_t)noexcept{::operator delete(pointer);}

using Row=std::array<double,28>;
static Row observation(std::size_t frame,const vox::RealtimeObservation& d){
    return {{double(frame),double(d.samples),double(d.pitchUpdates),double(d.modelUpdates),
        double(d.modelFailures),double(d.templateUpdates),double(d.futureReadAttempts),
        double(d.staleReadAttempts),double(d.filterFailures),d.sourceHz,d.confidence,d.pitchRatio,
        d.formantRatio,double(d.tableGeneration),double(d.targetTableUpdates),double(d.pitchReady),
        double(d.voiced),double(d.modelValid),double(d.templateValid),d.sourceTableAgeSamples,
        d.targetTableAgeSamples,d.controlTableAgeSamples,d.sourceSupportOldestAgeSamples,
        d.sourceSupportNewestAgeSamples,d.tableBlendWeight,d.templateAgeSamples,d.modelGainL,d.modelGainR}};
}
static bool changed(const Row& a,const Row& b){
    for(int k:{2,3,4,5,6,7,8,13,14,15,16,17,18})if(a[k]!=b[k])return true;return false;
}
static vox::Controls controls(const std::string& scenario,std::size_t frame,int rate){
    vox::Controls c;
    if(scenario=="neutral"||scenario=="nonfinite-neutral")return c;
    c.pitch=7;c.formant=-5;c.drive=.2f;c.mix=.8f;c.gain=.9f;
    if(scenario=="dry"){c.pitch=12;c.formant=-12;c.drive=.7f;c.mix=0;c.gain=1;}
    if(scenario=="bypass"){c.pitch=12;c.formant=-12;c.drive=.7f;c.mix=1;c.gain=.6f;c.bypass=true;}
    if(scenario=="secondary"||scenario=="secondary-lifecycle"){
        c.pitch=-9;c.formant=4;c.drive=.1f;c.mix=1;c.gain=.75f;c.mode=2;
    }
    if(scenario=="automation"){
        const int epoch=int(frame/std::size_t(std::max(1,int(rate*.031))));
        constexpr float pitch[5]={-12,-5,0,7,12},formant[5]={12,5,0,-3,-12};
        c.pitch=pitch[epoch%5];c.formant=formant[(epoch/2)%5];c.mode=(epoch/3)%3;
        c.drive=float(epoch%4)*.2f;c.mix=epoch%4==2?.35f:1.f;c.gain=epoch%3==1?.5f:1.f;
        c.link=epoch%7==4;c.bypass=epoch%9==6;
    }
    return c;
}
static void reset(vox::RealtimeEngine& engine,const vox::Controls& c){RtScope rt(RtKind::reset);forcedAllocation();engine.reset(c);}
static void reprepare(vox::RealtimeEngine& engine,int rate,const vox::Controls& c){
    engine.prepare(rate==44100?48000.f:44100.f);engine.prepare(float(rate));reset(engine,c);
}
template<class T>static bool save(const std::string& path,const std::vector<T>& values){
    auto* file=std::fopen(path.c_str(),"wb");if(!file)return false;
    const auto count=std::fwrite(values.data(),sizeof(T),values.size(),file);return std::fclose(file)==0&&count==values.size();
}

int main(int argc,char** argv){
    if(argc!=6&&argc!=7)return 2;
    const std::string scenario=argv[1],metadataPath=argv[5];
    const int rate=std::atoi(argv[2]),block=std::atoi(argv[3]);const bool inplace=std::atoi(argv[4])!=0;
    if(rate<8000||rate>192000||block<1)return 3;
    auto* inputFile=argc==7&&std::strcmp(argv[6],"-")?std::fopen(argv[6],"rb"):stdin;if(!inputFile)return 4;
    std::vector<float> input;std::array<float,4096> buffer{};
    while(auto count=std::fread(buffer.data(),sizeof(float),buffer.size(),inputFile))input.insert(input.end(),buffer.begin(),buffer.begin()+count);
    if(inputFile!=stdin)std::fclose(inputFile);if(input.empty()||input.size()%2)return 5;
    const auto frames=input.size()/2;
    std::vector<float> output(input.size()),secondary(input.size());
    std::vector<Row> trace,secondaryTrace;trace.reserve(frames/4+4);secondaryTrace.reserve(frames/4+4);
    auto engine=std::make_unique<vox::RealtimeEngine>();engine->prepare(float(rate));reset(*engine,controls(scenario,0,rate));
    const bool interleaved=scenario=="interleaved";
    std::unique_ptr<vox::RealtimeEngine> other;
    if(interleaved){other=std::make_unique<vox::RealtimeEngine>();other->prepare(float(rate));reset(*other,controls("secondary",0,rate));}
    Row previous{},previousSecondary{};std::uint64_t nonfiniteOutput=0,nonfiniteObservation=0;
    std::uint64_t maximumFuture=0,maximumStale=0,maximumFilterFailure=0,maximumModelFailure=0;
    const auto collect=[&](std::size_t frame,const vox::RealtimeEngine& instance,std::vector<Row>& rows,Row& prior){
        const auto d=instance.observation();const auto row=observation(frame,d);
        for(double v:row)if(!std::isfinite(v))++nonfiniteObservation;
        maximumFuture=std::max(maximumFuture,d.futureReadAttempts);maximumStale=std::max(maximumStale,d.staleReadAttempts);
        maximumFilterFailure=std::max(maximumFilterFailure,d.filterFailures);maximumModelFailure=std::max(maximumModelFailure,d.modelFailures);
        if(frame==0||frame+1==frames||frame%128==0||changed(row,prior)){rows.push_back(row);prior=row;}
    };
    for(std::size_t start=0;start<frames;start+=std::size_t(block))for(std::size_t i=start;i<std::min(frames,start+std::size_t(block));++i){
        const auto c=controls(scenario,i,rate);
        if(i==frames/2&&scenario=="reset")reset(*engine,c);
        if(i==frames/2&&scenario=="reprepare")reprepare(*engine,rate,c);
        if(scenario=="secondary-lifecycle"){
            if(i==frames/2)reset(*engine,c);if(i==3*frames/4)reprepare(*engine,rate,c);
        }
        float left=input[2*i],right=input[2*i+1];
        if(scenario=="nonfinite"||scenario=="nonfinite-neutral"){
            if(i==13)left=std::numeric_limits<float>::quiet_NaN();if(i==17)right=std::numeric_limits<float>::infinity();
            if(i==21)left=-std::numeric_limits<float>::infinity();if(i==25)right=1.e20f;if(i==29)left=-1.e20f;
        }
        {
            RtScope rt(RtKind::tick);if(i==0)forcedAllocation();
            if(inplace){engine->tick(left,right,input[2*i],input[2*i+1],c);output[2*i]=input[2*i];output[2*i+1]=input[2*i+1];}
            else engine->tick(left,right,output[2*i],output[2*i+1],c);
        }
        if(interleaved){
            const auto secondaryControls=controls("secondary",i,rate);
            if(i==frames/2)reset(*other,secondaryControls);if(i==3*frames/4)reprepare(*other,rate,secondaryControls);
            {RtScope rt(RtKind::tick);other->tick(-.25f*right,.5f*left,secondary[2*i],secondary[2*i+1],secondaryControls);}
            collect(i,*other,secondaryTrace,previousSecondary);
            if(!std::isfinite(secondary[2*i])||!std::isfinite(secondary[2*i+1]))++nonfiniteOutput;
        }
        collect(i,*engine,trace,previous);
        if(!std::isfinite(output[2*i])||!std::isfinite(output[2*i+1]))++nonfiniteOutput;
    }
    if(!save(metadataPath+".trace.f64",trace))return 6;
    if(interleaved&&(!save(metadataPath+".secondary.f32",secondary)||!save(metadataPath+".secondary.trace.f64",secondaryTrace)))return 7;
    auto* file=std::fopen(metadataPath.c_str(),"w");if(!file)return 8;
    std::fprintf(file,"{\"schema\":\"voxshift-realtime-lifecycle-probe-v1\",\"frames\":%zu,\"rate\":%d,\"partition\":%d,\"in_place\":%s,"
        "\"latency_samples\":%d,\"latency_ms\":%.17g,\"tick_cpp_allocations\":%llu,\"tick_cpp_deallocations\":%llu,\"reset_cpp_allocations\":%llu,\"reset_cpp_deallocations\":%llu,"
        "\"nonfinite_output_frames\":%llu,\"nonfinite_observation_values\":%llu,\"maximum_future_read_attempts\":%llu,\"maximum_stale_read_attempts\":%llu,\"maximum_filter_failures\":%llu,\"maximum_model_failures\":%llu,\"forced_allocation_control\":%s}\n",
        frames,rate,block,inplace?"true":"false",engine->latencySamples(),engine->latencySamples()*1000./rate,
        (unsigned long long)allocation[1],(unsigned long long)deallocation[1],(unsigned long long)allocation[2],(unsigned long long)deallocation[2],
        (unsigned long long)nonfiniteOutput,(unsigned long long)nonfiniteObservation,(unsigned long long)maximumFuture,
        (unsigned long long)maximumStale,(unsigned long long)maximumFilterFailure,(unsigned long long)maximumModelFailure,
        VOXSHIFT_LIFECYCLE_FORCE_ALLOCATION?"true":"false");std::fclose(file);
    if(allocation[1]||allocation[2]||deallocation[1]||deallocation[2])return 23;
    return std::fwrite(output.data(),sizeof(float),output.size(),stdout)==output.size()?0:9;
}
