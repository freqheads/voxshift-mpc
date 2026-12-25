// VoxShift rolling100 callback timing fixture. SPDX-License-Identifier: MIT
// SDK owns native ABI/loading/lifecycle; DSP Lab owns both clocks and fences.
// Synthetic composition, controls and snapshot format are VoxShift policy.
#define main voxshift_existing_sdk_host_main
#include "sdk/scripts/host-sim/host_sim.cpp"
#undef main
#define main voxshift_existing_arm064_signal_main
#include "functional-signal.cpp"
#undef main
#include <dsp_lab/benchmark.hpp>
#include <cfenv>
#if defined(__linux__)
#include <sched.h>
#endif

namespace {
struct CallbackRow {double wall=0,cpu=0;int cpuBefore=-1,cpuAfter=-1;};
int currentCpu(){
#if defined(__linux__)
    return sched_getcpu();
#else
    return -1;
#endif
}
// Physical values: Output dB, Pitch st, Formant st, Link, Mode, Drive%, Mix%, Bypass.
using Knobs=std::array<float,8>;
Knobs knobs(const std::string& name,std::size_t n,std::size_t measured){
    Knobs v={0,7,-3,0,0,0,100,0};
    if(name=="drive110")v[5]=100;
    if(name=="control-transition"){
        const std::size_t quarter=std::max<std::size_t>(1,measured/4);
        const auto phase=std::min<std::size_t>(3,n/quarter);
        if(phase==0){v[1]=-12;v[2]=12;}
        if(phase==1){v[1]=12;v[2]=-12;v[5]=100;}
        if(phase==2){v[1]=v[2]=0;v[6]=0;}
        if(phase==3){v[1]=v[2]=0;v[7]=1;}
    }
    return v;
}
void applyVoxShiftKnobs(AEffect* e,const Knobs& values){
    constexpr float low[]={-24,-12,-12,0,0,0,0,0};
    constexpr float high[]={12,12,12,1,2,100,100,1};
    for(int i=0;i<8;++i)setParam(e,i,(values[std::size_t(i)]-low[i])/(high[i]-low[i]));
}
void writeFloats(const std::string& path,const std::array<std::vector<float>,2>& data){
    FILE* file=std::fopen(path.c_str(),"wb");
    if(!file)throw std::runtime_error("Cannot create synthetic payload");
    bool okay=true;
    for(const auto& c:data)okay=okay&&std::fwrite(c.data(),sizeof(float),c.size(),file)==c.size();
    if(std::fclose(file)||!okay)throw std::runtime_error("Synthetic payload write failed");
}
}

#include "rolling100_workload079.hpp"

int main(int argc,char** argv){
 try{
    if(std::fegetround()!=FE_TONEAREST)throw std::runtime_error("Worker066 requires FE_TONEAREST before setup");
    // TIMED is explicit; zero never calls a benchmark clock.
    if(argc!=10&&argc!=11)throw std::invalid_argument("usage: PROBE LIB CASE RATE BLOCK WARMUP ITERATIONS TIMED PREFIX EXPECTED_LATENCY [OBSERVER_VERSION]");
    const std::string name=argv[2],prefix=argv[8];
    const int rate=std::stoi(argv[3]),block=std::stoi(argv[4]),warmup=std::stoi(argv[5]),iterations=std::stoi(argv[6]);
    const int timed=std::stoi(argv[7]),expectedLatency=std::stoi(argv[9]);
    const int observerVersion=argc==11?std::stoi(argv[10]):(expectedLatency==0?2:0);
    if((rate!=44100&&rate!=48000&&rate!=96000&&rate!=192000)||
       (block!=32&&block!=64&&block!=128&&block!=512)||warmup<0||iterations<1||iterations>65536||
       (timed!=-1&&timed!=0&&timed!=1)||(expectedLatency!=0&&expectedLatency!=2048)||
       (observerVersion!=0&&observerVersion!=2&&observerVersion!=3)||
       ((expectedLatency==2048)!=(observerVersion==0)))throw std::invalid_argument("Invalid prospective workload");
    const auto added079=voxshift_workload079::declaration(name);
    double hz=added079.hz;
    if(name=="harmonic65")hz=65;
    else if(name=="harmonic110")hz=110;
    else if(name=="harmonic220")hz=220;
    else if(name=="harmonic800")hz=800;
    else if(!added079.added&&name!="silence"&&name!="drive110"&&name!="am110"&&name!="note-transition"&&name!="control-transition"&&name!="independent-stereo")
        throw std::invalid_argument("Unknown VoxShift workload");
    // Reuse the frozen064 plugin fixture. This is synthetic test data only.
    auto source=added079.added?voxshift_workload079::source(name,rate,added079):fixture(rate,hz,"shift");
    if(name=="note-transition"||name=="independent-stereo"){
        const auto other=fixture(rate,220,"shift");
        for(std::size_t i=0;i<source.size();++i){
            if(name=="independent-stereo")source[i][1]=other[i][1];
            else if(i>=source.size()/2)source[i]=other[i];
        }
    }
    if(name=="silence")for(auto& f:source)f={0,0};
    if(name=="am110")for(std::size_t i=0;i<source.size();++i){
        const float a=float(.65+.35*std::sin(Tau*5.*double(i)/rate));
        source[i][0]*=a;source[i][1]*=a;
    }
    const auto sourceBlocks=(source.size()+std::size_t(block)-1)/std::size_t(block);
    std::array<std::vector<float>,2> input,output;
    for(auto& c:input)c.resize(sourceBlocks*std::size_t(block),0);
    for(std::size_t i=0;i<source.size();++i){input[0][i]=source[i][0];input[1][i]=source[i][1];}
    // NEW082 source-only mode runs before plugin loading or output allocation.
    // Its file/hash binds the synthetic template before either candidate output.
    if(timed==-1){writeFloats(prefix+"-input.f32",input);
        std::printf("{\"schema\":\"worker082-synthetic-fixture-only-v1\",\"case\":\"%s\",\"rate\":%d,\"block\":%d,\"source_template_frames\":%zu,\"plugin_loaded\":false,\"timing_executed\":false}\n",name.c_str(),rate,block,input[0].size());return 0;}
    const auto callbacks=std::size_t(warmup)+std::size_t(iterations);
    for(auto& c:output)c.resize(callbacks*std::size_t(block),0);
    std::vector<CallbackRow> rows(std::size_t(iterations),CallbackRow{});
    Report report;report.print=false;Plug plugin;plugin.path=argv[1];
    g.sampleRate=rate;g.blockSize=block;g.playing=true;
    if(!mpcLoad(plugin,report,rate,block))throw std::runtime_error("SDK load failed");
    if(plugin.e->numParams!=13||plugin.e->numInputs!=2||plugin.e->numOutputs!=2||plugin.e->uniqueID!=0x467a6852)
        throw std::runtime_error("Unexpected VoxShift native ABI");
    constexpr VstInt32 latencyMagic=0x56784c74;
    const auto latencyApi=disp(plugin.e,effVendorSpecific,latencyMagic,0);
    if(expectedLatency==2048){
        if(latencyApi!=1||disp(plugin.e,effVendorSpecific,latencyMagic,2,nullptr,0.f)!=1||
           disp(plugin.e,effVendorSpecific,latencyMagic,1)!=0)throw std::runtime_error("Studio must confirm FixedStudio policy");
    }else if(latencyApi!=0)throw std::runtime_error("Rolling build must omit released0/2048 policy extension");
    voxshift_workload079::verifyIdentity(plugin);
    const Knobs initial079=added079.added?added079.initial:knobs(name,0,std::size_t(iterations));
    const auto events079=voxshift_workload079::events(name,std::size_t(iterations));
    std::vector<voxshift_workload079::Snapshot> trace079;trace079.reserve(events079.size()+16);
    disp(plugin.e,effSetProgram,0,0);applyVoxShiftKnobs(plugin.e,initial079);
    const auto stateBefore079=voxshift_workload079::stateHex(plugin.e);
    trace079.push_back(voxshift_workload079::snapshot(plugin.e,0,-2));
    mpcPrepare(plugin,rate,block);
    if(plugin.e->initialDelay!=expectedLatency)throw std::runtime_error("Prepared latency differs");
    trace079.push_back(voxshift_workload079::snapshot(plugin.e,0,-3));
    Knobs last=initial079;std::size_t nextEvent079=0;
    for(std::size_t n=0;n<callbacks;++n){
        const auto selected=added079.added?initial079:knobs(name,n<std::size_t(warmup)?0:n-std::size_t(warmup),std::size_t(iterations));
        if(selected!=last){applyVoxShiftKnobs(plugin.e,selected);last=selected;trace079.push_back(voxshift_workload079::snapshot(plugin.e,n,-4));}
        if(n>=std::size_t(warmup))while(nextEvent079<events079.size()&&events079[nextEvent079].callback==n-std::size_t(warmup))
            trace079.push_back(voxshift_workload079::apply(plugin.e,events079[nextEvent079++],n));
        const auto inOffset=(n%sourceBlocks)*std::size_t(block),outOffset=n*std::size_t(block);
        float* in[]={input[0].data()+inOffset,input[1].data()+inOffset};
        float* out[]={output[0].data()+outOffset,output[1].data()+outOffset};
        // Exactly one actual SDK processReplacing call. Pointer arithmetic,
        // event setters, CPU lookup and output validation are outside clocks.
        auto callback=[&]{plugin.e->processReplacing(plugin.e,in,out,block);};
        if(timed&&n>=std::size_t(warmup)){
            auto& row=rows[n-std::size_t(warmup)];row.cpuBefore=currentCpu();
            const auto value=dsp_lab::benchmark::measure_batch(callback,0,1);
            row.wall=value.wallSeconds;row.cpu=value.cpuSeconds;row.cpuAfter=currentCpu();
        }else callback();
        g.samplePos+=block;
    }
    if(std::fegetround()!=FE_TONEAREST)throw std::runtime_error("Worker066 requires FE_TONEAREST after processing");
    double peak=0,energy=0;
    for(const auto& c:output)for(float v:c){if(!std::isfinite(v))throw std::runtime_error("Nonfinite complete output");peak=std::max(peak,std::fabs(double(v)));energy+=double(v)*v;}
    Knobs actual{};for(int i=0;i<8;++i)actual[std::size_t(i)]=getParam(plugin.e,i);
    if(nextEvent079!=events079.size())throw std::runtime_error("079 scheduled control event was not executed");
    trace079.push_back(voxshift_workload079::snapshot(plugin.e,callbacks,-5));
    const auto stateAfter079=voxshift_workload079::stateHex(plugin.e);
    const auto notifications=g.automateCalls;const int latency=plugin.e->initialDelay;
    disp(plugin.e,effStopProcess);disp(plugin.e,effMainsChanged,0,0);
    std::string observer="null";
#if !defined(_WIN32)
    using Query=std::size_t(*)(AEffect*,char*,std::size_t);
    if(observerVersion){
        const char* symbol=observerVersion==3?"voxshift_realtime_observer_v3":"voxshift_realtime_observer_v2";
        auto query=reinterpret_cast<Query>(dlsym(plugin.lib.handle,symbol));
        if(!query)throw std::runtime_error("Required explicit observer missing");
        const auto count=query(plugin.e,nullptr,0);
        const std::size_t maximum=observerVersion==3?81920:16384;
        if(count<2||count>maximum)throw std::runtime_error("Bad observer size");
        std::vector<char> buffer(count);
        if(query(plugin.e,buffer.data(),count)!=count)throw std::runtime_error("Observer changed");
        observer=buffer.data();
    }
#endif
    mpcClose(plugin);
    // Disk writes and all JSON/checksums occur after processing and teardown.
    writeFloats(prefix+"-input.f32",input);writeFloats(prefix+"-output.f32",output);
    std::printf("{\"schema\":\"voxshift-rolling100-callback-probe-v2\",\"case\":\"%s\",\"rate\":%d,\"block\":%d,\"prepared_max_block\":%d,\"warmup_iterations\":%d,\"iterations\":%d,\"timed\":%s,\"reported_latency_samples\":%d,\"latency_policy_api\":%ld,\"clock\":\"%s\",\"deadline_seconds\":%.17g,\"source_template_frames\":%zu,\"processed_frames\":%zu,\"peak\":%.17g,\"energy\":%.17g,\"host_notifications\":%ld,\"observer_version\":%d,\"observer\":%s,\"audio_parameters_normalized\":[",
      name.c_str(),rate,block,std::max(128,block),warmup,iterations,timed?"true":"false",latency,long(latencyApi),dsp_lab::benchmark::process_cpu_clock_name(),double(block)/rate,input[0].size(),output[0].size(),peak,energy,notifications,observerVersion,observer.c_str());
    for(std::size_t i=0;i<actual.size();++i)std::printf("%s%.9g",i?",":"",double(actual[i]));
    std::printf("],\"callbacks\":[");
    for(std::size_t i=0;i<rows.size();++i){const auto& r=rows[i];std::printf("%s[%.17g,%.17g,%d,%d]",i?",":"",r.wall,r.cpu,r.cpuBefore,r.cpuAfter);}
    std::printf("]");voxshift_workload079::printMetadata(trace079,stateBefore079,stateAfter079);
    std::printf("}\n");return 0;
 }catch(const std::exception& e){std::fprintf(stderr,"rolling100_cpu_deadline_probe: %s\n",e.what());return 2;}
}
