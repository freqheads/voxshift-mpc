// VoxShift CPU campaign adapter. SPDX-License-Identifier: MIT
// Reuse the SDK's host/loader/lifecycle rather than maintain another VST host.
// DSP Lab owns the clocks; this file owns VoxShift cases and control policy.
#define main voxshift_existing_sdk_host_main
#include "../scripts/host-sim/host_sim.cpp"
#undef main
#include <dsp_lab/benchmark.hpp>
#include <array>
#include <stdexcept>

struct CpuCase {
    const char* name;
    // Output dB, Pitch st, Formant st, Link, Mode, Drive %, Mix %, Bypass.
    std::array<float,8> values;
};
static const CpuCase cpuCases[] = {
    {"neutral", {0,0,0,0,0,0,100,0}},
    {"pitch", {-3,7,-3,0,0,25,65,0}},
    {"formant-down", {0,0,-12,0,0,0,100,0}},
    {"formant-up", {0,0,12,0,0,0,100,0}},
    {"quantize", {0,0,0,1,1,25,100,0}},
    {"robot", {0,0,0,0,2,25,100,0}},
    {"drive", {0,0,0,0,0,100,100,0}},
    {"dry", {0,7,-3,0,0,25,0,0}},
    {"bypass", {-12,7,-3,0,0,25,100,1}},
};

int main(int argc,char** argv) {
    try {
        if(argc<3)throw std::invalid_argument("usage: cpu20_probe LIB CASE [rate block warmup iterations input dump]");
        const std::string chosen=argv[2];
        const CpuCase* workload=nullptr;
        for(const auto& item:cpuCases)if(chosen==item.name)workload=&item;
        if(!workload)throw std::invalid_argument("Unknown VoxShift CPU case");
        const int rate=argc>3?std::stoi(argv[3]):48000;
        const int block=argc>4?std::stoi(argv[4]):128;
        const int warmup=argc>5?std::stoi(argv[5]):256;
        const int iterations=argc>6?std::stoi(argv[6]):1500;
        const std::string input=argc>7?argv[7]:"pad";
        const std::string dump=argc>8?argv[8]:"";
        if(rate<8000||rate>192000||block<1||block>4096||warmup<0||iterations<1)
            throw std::invalid_argument("Invalid workload dimensions");
        Report report;report.print=false;
        Plug plugin;plugin.path=argv[1];
        g.sampleRate=rate;g.blockSize=block;g.playing=true;
        if(!mpcLoad(plugin,report,rate,block))return 2;
        // The released baseline has eleven parameters; current builds append
        // two read-only clip monitors. The timed eight-control workload stays
        // identical, and frozen historical measurement records are unchanged.
        if((plugin.e->numParams!=11&&plugin.e->numParams!=13)||plugin.e->numInputs!=2||plugin.e->numOutputs!=2||
           plugin.e->uniqueID!=0x467a6852)throw std::runtime_error("Unexpected VoxShift ABI");
        // Preserve this campaign's original fixed-latency workload. New MPC
        // binaries default to adaptive neutral routing; select FixedStudio
        // while suspended, before preparation and outside the measured work.
        constexpr VstInt32 latencyMagic=0x56784c74; // VoxShift 'VxLt', API v1.
        const auto latencyApi=disp(plugin.e,effVendorSpecific,latencyMagic,0);
        if(latencyApi!=0&&latencyApi!=1)throw std::runtime_error("Unsupported latency-policy API");
        const char* latencyPolicy="legacy_as_built";
        if(latencyApi==1){
            if(disp(plugin.e,effVendorSpecific,latencyMagic,2,nullptr,0.0f)!=1||
               disp(plugin.e,effVendorSpecific,latencyMagic,1)!=0)
                throw std::runtime_error("Could not select fixed-latency workload");
            latencyPolicy="fixed";
        }
        disp(plugin.e,effSetProgram,0,0);
        constexpr float low[]={-24,-12,-12,0,0,0,0,0};
        constexpr float high[]={12,12,12,1,2,100,100,1};
        for(int i=0;i<8;++i){
            const float value=(workload->values[i]-low[i])/(high[i]-low[i]);
            setParam(plugin.e,i,value);
            if(std::fabs(getParam(plugin.e,i)-value)>1.e-6f)throw std::runtime_error("Control readback mismatch");
        }
        mpcPrepare(plugin,rate,block);
        if(plugin.e->initialDelay!=2048)throw std::runtime_error("Changed latency");
        std::string error;
        // Whole callbacks, repeated identically by A and B. No I/O or input
        // generation is inside the measured interval. The SDK owns fixtures.
        const int sourceBlocks=std::max(1,rate*2/block);
        auto interleaved=makeInput(input,double(sourceBlocks*block)/rate,rate,120,error);
        if(!error.empty())throw std::runtime_error(error);
        std::array<std::vector<float>,2> planar;
        for(auto& channel:planar)channel.resize(std::size_t(sourceBlocks)*block);
        for(std::size_t i=0;i<planar[0].size();++i){planar[0][i]=interleaved[2*i];planar[1][i]=interleaved[2*i+1];}
        std::array<std::vector<float>,2> output;
        for(auto& channel:output)channel.resize(block);
        float* out[]={output[0].data(),output[1].data()};
        std::vector<float> captured;
        if(!dump.empty())captured.resize(std::size_t(warmup+iterations)*block*2);
        std::size_t cursor=0;
        auto operation=[&]{
            const auto offset=(cursor%std::size_t(sourceBlocks))*block;
            float* in[]={planar[0].data()+offset,planar[1].data()+offset};
            plugin.e->processReplacing(plugin.e,in,out,block);
            if(!dump.empty())for(int i=0;i<block;++i){captured[(cursor*block+i)*2]=out[0][i];captured[(cursor*block+i)*2+1]=out[1][i];}
            ++cursor;g.samplePos+=block;
        };
        double wall=0,cpu=0;
        if(dump.empty()){
            const auto timing=dsp_lab::benchmark::measure_batch(operation,warmup,iterations);
            wall=timing.wallSeconds;cpu=timing.cpuSeconds;
        } else {
            // Functional output export is a separate untimed execution.
            for(int i=0;i<warmup+iterations;++i)operation();
            FILE* file=std::fopen(dump.c_str(),"wb");
            if(!file||std::fwrite(captured.data(),sizeof(float),captured.size(),file)!=captured.size())
                throw std::runtime_error("Output export failed");
            std::fclose(file);
        }
        double energy=0,peak=0;
        for(const auto& channel:output)for(float value:channel){
            if(!std::isfinite(value))throw std::runtime_error("Nonfinite output");
            energy+=double(value)*value;peak=std::max(peak,std::fabs(double(value)));
        }
        const auto notifications=g.automateCalls;
        const int latency=plugin.e->initialDelay;
        std::array<float,8> parameters;
        for(int i=0;i<8;++i)parameters[std::size_t(i)]=getParam(plugin.e,i);
        char policyReadback[32]="null",appliedLatency[32]="null";
        if(latencyApi==1){
            std::snprintf(policyReadback,sizeof(policyReadback),"%ld",long(disp(plugin.e,effVendorSpecific,latencyMagic,1)));
            std::snprintf(appliedLatency,sizeof(appliedLatency),"%ld",long(disp(plugin.e,effVendorSpecific,latencyMagic,3)));
        }
        mpcClose(plugin);
        std::printf("{\"schema\":\"voxshift-cpu20-sample-v1\",\"case\":\"%s\",\"sample_rate\":%d,\"block_size\":%d,\"iterations\":%d,\"warmup_iterations\":%d,\"wall_seconds\":%.17g,\"cpu_seconds\":%.17g,\"clock\":\"%s\",\"latency_samples\":%d,\"latency_policy\":\"%s\",\"last_block_energy\":%.17g,\"last_block_peak\":%.17g,\"host_notifications\":%ld,\"timed\":%s,\"latency_policy_api\":%ld,\"latency_policy_readback\":%s,\"applied_latency_samples\":%s,\"audio_parameters_normalized\":[",
            workload->name,rate,block,iterations,warmup,wall,cpu,
            dsp_lab::benchmark::process_cpu_clock_name(),latency,latencyPolicy,energy,peak,notifications,dump.empty()?"true":"false",
            long(latencyApi),policyReadback,appliedLatency);
        for(std::size_t i=0;i<parameters.size();++i)std::printf("%s%.9g",i?",":"",double(parameters[i]));
        std::printf("]}\n");
        return 0;
    } catch(const std::exception& error) {
        std::fprintf(stderr,"cpu20_probe: %s\n",error.what());return 2;
    }
}
