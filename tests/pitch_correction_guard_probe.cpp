// Plugin-specific actual-Engine adapter. Hosting/byte transport stays in DSP Lab.
#if defined(VOXSHIFT_GUARD_TEST_CONFIG)
#include <PitchGuardProbeConfig.h>
#endif
#include <VoiceEngine.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <new>
#include <limits>
#include <string>
#include <vector>
#if VOXSHIFT_GUARD_TEST_FORCE_LOCK
#include <mutex>
#endif

#ifndef VOXSHIFT_PITCH_GUARD_PROFILE
#define VOXSHIFT_PITCH_GUARD_PROFILE 0
#endif
#ifndef VOXSHIFT_GUARD_TEST_FORCE_ALLOCATION
#define VOXSHIFT_GUARD_TEST_FORCE_ALLOCATION 0
#endif
#ifndef VOXSHIFT_GUARD_TEST_FORCE_LOCK
#define VOXSHIFT_GUARD_TEST_FORCE_LOCK 0
#endif

static bool processing=false;
static float acceptedGain=1.f;
static volatile std::uint64_t allocations=0,deallocations=0;
static volatile void* allocationSink=nullptr;
void* operator new(std::size_t n){if(processing)++allocations;if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void* p)noexcept{if(processing&&p)++deallocations;std::free(p);}
void operator delete[](void* p)noexcept{::operator delete(p);}
void operator delete(void* p,std::size_t)noexcept{::operator delete(p);}
void operator delete[](void* p,std::size_t)noexcept{::operator delete(p);}
void* operator new(std::size_t n,std::align_val_t alignment){
    if(processing)++allocations;void* p=nullptr;
    if(posix_memalign(&p,std::size_t(alignment),n?n:std::size_t(alignment)))throw std::bad_alloc();return p;
}
void* operator new[](std::size_t n,std::align_val_t a){return ::operator new(n,a);}
void operator delete(void* p,std::align_val_t)noexcept{::operator delete(p);}
void operator delete[](void* p,std::align_val_t)noexcept{::operator delete(p);}
void operator delete(void* p,std::size_t,std::align_val_t)noexcept{::operator delete(p);}
void operator delete[](void* p,std::size_t,std::align_val_t)noexcept{::operator delete(p);}

static void negativeControls(){
#if VOXSHIFT_GUARD_TEST_FORCE_ALLOCATION
    allocationSink=::operator new(32);::operator delete(const_cast<void*>(allocationSink));allocationSink=nullptr;
#endif
#if VOXSHIFT_GUARD_TEST_FORCE_LOCK
    static std::mutex lock;lock.lock();lock.unlock();
#endif
}

static vox::Controls controls(const char* scenario,int frame,int rate){
    vox::Controls c;
    if(std::strstr(scenario,"robot"))c.mode=2;
    else if(std::strstr(scenario,"quant"))c.mode=1;
    if(std::strstr(scenario,"up"))c.pitch=12;
    if(std::strstr(scenario,"down"))c.pitch=-12;
    if(std::strcmp(scenario,"manual")==0){
        const int epoch=frame/std::max(1,int(rate*.173));
        c.pitch=float((epoch%5-2)*3);c.formant=float((epoch%3-1)*4);
        c.link=epoch%4==1;c.drive=float(epoch%3)*.2f;c.mix=epoch%4==2?.35f:1.f;
        c.gain=epoch%3==1?.7f:1.f;c.bypass=epoch%5==3;
    }
    c.gain*=acceptedGain;
    return c;
}

#if VOXSHIFT_PITCH_GUARD_PROFILE > 0
using Row=std::array<double,32>;
static Row row(int frame,const vox::PitchCorrectionDiagnostics& d){
    return {{double(frame),double(d.inputSamples),double(d.analysisSamples),double(d.estimateUpdates),
        double(d.noveltyEvents),double(d.innovationEvents),double(d.acceptedPitches),double(d.frameDecisionSample),
        d.observedHz,d.confidence,d.trustedHz,d.pendingHz,d.noveltyRatio,d.guardWeight,d.appliedHz,
        d.appliedMidi,d.targetMidi,d.appliedWeight,d.targetCorrectionSt,d.appliedCorrectionSt,
        double(d.trackerReady),double(d.trackerVoiced),double(d.trusted),double(d.unstable),double(d.frameTrusted),
        double(d.correctionAvailable),double(d.analysisStride),d.analysisRate,double(d.estimateCadence),
        double(d.windowSamples),d.analysisFilterDelaySamples,double(d.frameLookbackSamples)}};
}
static bool changed(const Row& a,const Row& b){
    for(int k:{3,4,5,6,7,20,21,22,23,24,25})if(a[k]!=b[k])return true;
    return false;
}
#endif

int main(int argc,char** argv){
    // scenario, sampleRate, callbackPartition, inPlace, tracePath, inputPath,
    // optional exact accepted linear gain from the native control readback.
    // Synthetic invocations omit the final argument and retain gain1 exactly.
    if(argc!=7&&argc!=8)return 2;
    const char* scenario=argv[1];
    if(std::strncmp(scenario,"native-",7)==0)scenario+=7;
    if(argc==8){acceptedGain=std::strtof(argv[7],nullptr);if(!std::isfinite(acceptedGain)||acceptedGain<=0)return 3;}
    const int rate=std::atoi(argv[2]),block=std::atoi(argv[3]);
    const bool inplace=std::atoi(argv[4])!=0;
    if(rate<8000||rate>192000||block<1)return 3;
    auto* inputFile=std::strcmp(argv[6],"-")?std::fopen(argv[6],"rb"):stdin;
    if(!inputFile)return 4;
    std::vector<float> input;std::array<float,4096> chunk{};
    while(const auto n=std::fread(chunk.data(),sizeof(float),chunk.size(),inputFile))input.insert(input.end(),chunk.begin(),chunk.begin()+n);
    if(inputFile!=stdin)std::fclose(inputFile);
    if(input.empty()||input.size()%2)return 5;
    const int frames=int(input.size()/2);
    std::vector<float> output(input.size());
#if VOXSHIFT_PITCH_GUARD_PROFILE > 0
    std::vector<Row> trace;trace.reserve(std::size_t(frames));
    Row previous{};
#endif
    vox::Engine dsp;dsp.prepare(float(rate));dsp.reset(controls(scenario,0,rate));
    for(int start=0;start<frames;start+=block)for(int i=start;i<std::min(frames,start+block);++i){
        const auto c=controls(scenario,i,rate);
        if(std::strcmp(scenario,"reset-robot")==0&&i==frames/2){
            processing=true;dsp.reset(c);processing=false;
        }
        if(std::strcmp(scenario,"reprepare-robot")==0&&i==frames/2){
            dsp.prepare(rate==44100?48000.f:44100.f);dsp.prepare(float(rate));dsp.reset(c);
        }
        if(std::strcmp(scenario,"manual")==0&&i==int(rate*.451)){
            processing=true;dsp.reset(c);processing=false;
        }
        float left=input[2*i],right=input[2*i+1];
        if(std::strcmp(scenario,"nonfinite-robot")==0){
            if(i==13)left=std::numeric_limits<float>::quiet_NaN();
            if(i==17)right=std::numeric_limits<float>::infinity();
            if(i==21)left=-std::numeric_limits<float>::infinity();
        }
        processing=true;
        if(i==0)negativeControls();
        if(inplace){dsp.tick(left,right,input[2*i],input[2*i+1],c);output[2*i]=input[2*i];output[2*i+1]=input[2*i+1];}
        else dsp.tick(left,right,output[2*i],output[2*i+1],c);
        if(std::strcmp(scenario,"immediate")==0)dsp.immediateOutput(output[2*i],output[2*i+1]);
        processing=false;
        if(!std::isfinite(output[2*i])||!std::isfinite(output[2*i+1]))return 6;
#if VOXSHIFT_PITCH_GUARD_PROFILE > 0
        const auto current=row(i,dsp.pitchCorrectionDiagnostics());
        for(double value:current)if(!std::isfinite(value))return 7;
        if(i==0||i==frames-1||changed(current,previous)){trace.push_back(current);previous=current;}
#endif
    }
#if VOXSHIFT_PITCH_GUARD_PROFILE > 0
    if(std::strcmp(argv[5],"-")!=0){
        auto* file=std::fopen(argv[5],"wb");if(!file)return 8;
        const auto written=std::fwrite(trace.data(),sizeof(Row),trace.size(),file);std::fclose(file);
        if(written!=trace.size())return 9;
    }
#endif
    const auto finalControls=controls(scenario,frames-1,rate);
    const auto metadata=[&](FILE* file){std::fprintf(file,"{\"profile\":%d,\"frames\":%d,\"rate\":%d,\"latency_samples\":%d,\"neutral_targets\":%d,\"neutral_settled\":%d,\"accepted_gain_override\":%d,\"accepted_linear_gain\":%.9g,\"processing_allocations\":%llu,\"processing_deallocations\":%llu}\n",
        VOXSHIFT_PITCH_GUARD_PROFILE,frames,rate,vox::Engine::latency,
        int(vox::Engine::neutralTransposeTargets(finalControls)),int(dsp.neutralTransposeSettled(finalControls)),
        int(argc==8),double(acceptedGain),
        static_cast<unsigned long long>(allocations),static_cast<unsigned long long>(deallocations));};
    if(std::strcmp(argv[5],"-")!=0){
        const std::string path=std::string(argv[5])+".json";
        auto* file=std::fopen(path.c_str(),"w");if(!file)return 11;metadata(file);std::fclose(file);
    }else metadata(stderr);
    if(allocations||deallocations)return 23;
    if(std::fwrite(output.data(),sizeof(float),output.size(),stdout)!=output.size())return 10;
    return 0;
}
