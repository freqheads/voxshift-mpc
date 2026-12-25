// VoxShift native ABI fixture. The SDK owns loading/lifecycle and DSP Lab clocks.
// Stereo interleaved float32 stdin/stdout; JSON metadata path supplied by caller.
#define main voxshift_existing_native_host_main
#include "/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/scripts/host-sim/host_sim.cpp"
#undef main
#include <dsp_lab/benchmark.hpp>
#include "cold_stage02_abi.hpp"
#include <array>
#include <cfenv>
#include <cstdint>
#if defined(__linux__)
#include <sched.h>
#endif

namespace {
void writeColdStage02(FILE* file,const voxshift_cold_stage02::Snapshot& value){
    std::fprintf(file,"{\"version\":%u,\"bytes\":%u,\"contexts\":%u,\"dropped\":%llu,\"invalid\":%llu,\"stages\":[",value.version,value.bytes,value.contexts,
        static_cast<unsigned long long>(value.dropped),static_cast<unsigned long long>(value.invalid));
    for(unsigned i=0;i<voxshift_cold_stage02::contextCount;++i){const auto& s=value.stage[i];
        std::fprintf(file,"%s[%llu,%llu,%llu,%llu,%llu]",i?",":"",static_cast<unsigned long long>(s.calls),
            static_cast<unsigned long long>(s.wallNs),static_cast<unsigned long long>(s.cpuNs),
            static_cast<unsigned long long>(s.wallSamples),static_cast<unsigned long long>(s.cpuSamples));}
    std::fprintf(file,"],\"owner_allocations\":%llu,\"owner_releases\":%llu,\"owner_allocation_failures\":%llu,\"lifecycle_errors\":%llu,\"owner_live\":%u,\"terminal_read\":%u}",
        static_cast<unsigned long long>(value.ownerAllocations),static_cast<unsigned long long>(value.ownerReleases),
        static_cast<unsigned long long>(value.ownerAllocationFailures),static_cast<unsigned long long>(value.lifecycleErrors),
        value.ownerLive,value.terminalRead);
}
void readColdStage02(voxshift_cold_stage02::Drain drain,voxshift_cold_stage02::Snapshot& value){
    if(drain(&value,sizeof(value))!=1||value.version!=voxshift_cold_stage02::abiVersion||
       value.bytes!=sizeof(value)||value.contexts!=voxshift_cold_stage02::contextCount)
        throw std::runtime_error("Invalid cold-stage02 POD ABI");
}
struct ColdStage02Owner {
    voxshift_cold_stage02::Drain drain;
    bool armed=true;
    explicit ColdStage02Owner(voxshift_cold_stage02::Drain value)noexcept:drain(value){}
    ColdStage02Owner(const ColdStage02Owner&)=delete;
    ColdStage02Owner& operator=(const ColdStage02Owner&)=delete;
    ~ColdStage02Owner()noexcept{if(armed)(void)drain(nullptr,0);}
    int release()noexcept{const int result=drain(nullptr,0);if(result==1)armed=false;return result;}
};
int currentCpu(){
#if defined(__linux__)
    return sched_getcpu();
#else
    return -1;
#endif
}
struct FpSnapshot {
    int rounding=0;
    std::uint64_t fpcr=0;
    bool fpcrAvailable=false;
};
FpSnapshot fpSnapshot()noexcept{
    FpSnapshot result;
    result.rounding=std::fegetround();
#if defined(__aarch64__)
    __asm__ __volatile__("mrs %0, fpcr" : "=r"(result.fpcr));
    result.fpcrAvailable=true;
#endif
    return result;
}
void writeFpSnapshot(FILE* file,const char* name,const FpSnapshot& value,bool comma){
    std::fprintf(file,"%s\"%s\":{\"rounding\":%d,\"round_to_nearest\":%s,\"fpcr_available\":%s,\"fpcr_hex\":\"%016llx\"}",
        comma?",":"",name,value.rounding,value.rounding==FE_TONEAREST?"true":"false",
        value.fpcrAvailable?"true":"false",static_cast<unsigned long long>(value.fpcr));
}
}

int main(int argc,char** argv){
    try{
        if(argc!=14)throw std::invalid_argument("LIB RATE BLOCK METADATA PITCH FORMANT TIMED DRIVE MODE MIX BYPASS LINK OUTPUT required");
        const int rate=std::stoi(argv[2]),block=std::stoi(argv[3]);
        const float pitch=std::stof(argv[5]),formant=std::stof(argv[6]);
        const bool timed=std::stoi(argv[7])!=0;
        if(rate!=44100||block!=128)throw std::invalid_argument("This fixed cohort requires44100/128");
        std::vector<float> source;std::array<float,4096> buffer{};
        while(const auto count=std::fread(buffer.data(),sizeof(float),buffer.size(),stdin))
            source.insert(source.end(),buffer.begin(),buffer.begin()+std::ptrdiff_t(count));
        if(std::ferror(stdin)||source.empty()||source.size()%(2*std::size_t(block)))
            throw std::invalid_argument("Complete128-frame stereo float32 input required");
        const std::size_t frames=source.size()/2,callbacks=frames/std::size_t(block);
        std::vector<float> output(source.size());
        std::array<std::vector<float>,2> inputBlock,outputBlock;
        for(auto& c:inputBlock)c.resize(std::size_t(block));for(auto& c:outputBlock)c.resize(std::size_t(block));
        std::vector<dsp_lab::benchmark::BatchTiming> rows(callbacks);
        std::vector<std::array<int,2>> cpuBoundaries(callbacks,std::array<int,2>{-1,-1});
        std::vector<voxshift_cold_stage02::Snapshot> stageRows(callbacks);
        voxshift_cold_stage02::Snapshot stageInitial{};
        const auto fpSetup=fpSnapshot();
        Report report;report.print=false;Plug plugin;plugin.path=argv[1];
        g.sampleRate=rate;g.blockSize=block;g.playing=true;
        if(!mpcLoad(plugin,report,rate,block))throw std::runtime_error("Native SDK load failed");
        if(plugin.e->numParams!=13||plugin.e->numPrograms!=7||plugin.e->uniqueID!=0x467a6852||
           plugin.e->numInputs!=2||plugin.e->numOutputs!=2)throw std::runtime_error("Native identity changed");
        disp(plugin.e,effSetProgram,0,0);
        const std::array<float,8> physical{std::stof(argv[13]),pitch,formant,std::stof(argv[12]),std::stof(argv[9]),std::stof(argv[8]),std::stof(argv[10]),std::stof(argv[11])};
        constexpr float low[]{-24,-12,-12,0,0,0,0,0},high[]{12,12,12,1,2,100,100,1};
        for(int i=0;i<8;++i){
            const float value=physical[std::size_t(i)];
            if(!std::isfinite(value)||value<low[i]||value>high[i])throw std::invalid_argument("Physical control outside native range");
            setParam(plugin.e,i,(value-low[i])/(high[i]-low[i]));
        }
        mpcPrepare(plugin,rate,block);
        if(plugin.e->initialDelay!=0||disp(plugin.e,effVendorSpecific,0x56784c74,0)!=0)
            throw std::runtime_error("Expected actual zero-queue rolling plugin");
        const auto stageDrain=reinterpret_cast<voxshift_cold_stage02::Drain>(dlsym(plugin.lib.handle,"voxshiftColdStage02Drain"));
        if(!stageDrain)throw std::runtime_error("Missing fixture cold-stage02 export");
        ColdStage02Owner stageOwner(stageDrain);
        readColdStage02(stageDrain,stageInitial);
        const auto fpPreloop=fpSnapshot();
        for(std::size_t n=0;n<callbacks;++n){
            for(int i=0;i<block;++i)for(int c=0;c<2;++c)
                inputBlock[std::size_t(c)][std::size_t(i)]=source[2*(n*std::size_t(block)+std::size_t(i))+std::size_t(c)];
            float* in[]{inputBlock[0].data(),inputBlock[1].data()};
            float* out[]{outputBlock[0].data(),outputBlock[1].data()};
            const auto callback=[&]{plugin.e->processReplacing(plugin.e,in,out,block);};
            if(timed){
                cpuBoundaries[n][0]=currentCpu();
                rows[n]=dsp_lab::benchmark::measure_batch(callback,0,1);
                cpuBoundaries[n][1]=currentCpu();
            }else callback();
            // Timer and CPU endpoint sampling have ENDED before this drain.
            readColdStage02(stageDrain,stageRows[n]);
            for(int i=0;i<block;++i)for(int c=0;c<2;++c)
                output[2*(n*std::size_t(block)+std::size_t(i))+std::size_t(c)]=outputBlock[std::size_t(c)][std::size_t(i)];
            g.samplePos+=block;
        }
        const auto fpPostloop=fpSnapshot();
        std::array<float,8> actual{};for(int i=0;i<8;++i)actual[std::size_t(i)]=getParam(plugin.e,i);
        const int latency=plugin.e->initialDelay;
        const int stageReleaseAck=stageOwner.release();
        if(stageReleaseAck!=1)throw std::runtime_error("cold-stage02 release was not acknowledged");
        voxshift_cold_stage02::Snapshot stageReleased{};
        readColdStage02(stageDrain,stageReleased);
        if(stageReleased.ownerAllocations!=1||stageReleased.ownerReleases!=1||stageReleased.ownerLive!=0||
           stageReleased.ownerAllocationFailures||stageReleased.lifecycleErrors||stageReleased.terminalRead!=1)
            throw std::runtime_error("cold-stage02 terminal lifecycle failed");
        // No processReplacing call or live Session access is legal after release.
        mpcClose(plugin);
        for(float v:output)if(!std::isfinite(v))throw std::runtime_error("Nonfinite native output");
        FILE* metadata=std::fopen(argv[4],"wb");if(!metadata)throw std::runtime_error("Cannot write metadata");
        std::fprintf(metadata,"{\"schema\":\"voxshift-cold-stage02-static-controls-telemetry-v2\",\"rate\":%d,\"block\":%d,\"frames\":%zu,\"latency_samples\":%d,\"timed\":%s,\"clock\":\"%s\",\"normalized_controls\":[",
            rate,block,frames,latency,timed?"true":"false",dsp_lab::benchmark::process_cpu_clock_name());
        for(std::size_t i=0;i<actual.size();++i)std::fprintf(metadata,"%s%.9g",i?",":"",double(actual[i]));
        std::fprintf(metadata,"],\"callbacks\":[");
        for(std::size_t n=0;n<rows.size();++n)std::fprintf(metadata,"%s[%.17g,%.17g,%d,%d]",n?",":"",rows[n].wallSeconds,rows[n].cpuSeconds,cpuBoundaries[n][0],cpuBoundaries[n][1]);
        std::fprintf(metadata,"],\"cpu_boundaries\":[");
        for(std::size_t n=0;n<cpuBoundaries.size();++n)std::fprintf(metadata,"%s[%d,%d]",n?",":"",cpuBoundaries[n][0],cpuBoundaries[n][1]);
        std::fprintf(metadata,"],\"cold_stage02\":{\"diagnostic_only\":true,\"production_cpu_admission\":false,\"stage_columns\":[\"cumulative_calls\",\"cumulative_wall_ns\",\"cumulative_thread_cpu_ns\",\"wall_valid_samples\",\"cpu_valid_samples\"],\"stage_names\":[");
        for(unsigned i=0;i<voxshift_cold_stage02::contextCount;++i)std::fprintf(metadata,"%s\"%s\"",i?",":"",voxshift_cold_stage02::stageNames[i]);
        std::fprintf(metadata,"],\"initial\":");writeColdStage02(metadata,stageInitial);
        std::fprintf(metadata,",\"after_each_callback\":[");
        for(std::size_t n=0;n<stageRows.size();++n){if(n)std::fprintf(metadata,",");writeColdStage02(metadata,stageRows[n]);}
        std::fprintf(metadata,"],\"release_ack\":%d,\"released_before_mpc_close\":true,\"released\":",stageReleaseAck);
        writeColdStage02(metadata,stageReleased);
        std::fprintf(metadata,"},\"fp_environment\":{");
        writeFpSnapshot(metadata,"setup_before_load",fpSetup,false);
        writeFpSnapshot(metadata,"preloop_after_prepare",fpPreloop,true);
        writeFpSnapshot(metadata,"postloop_before_controls_and_close",fpPostloop,true);
        const bool allRne=fpSetup.rounding==FE_TONEAREST&&fpPreloop.rounding==FE_TONEAREST&&fpPostloop.rounding==FE_TONEAREST;
        const bool equalCaller=fpSetup.fpcrAvailable==fpPreloop.fpcrAvailable&&fpPreloop.fpcrAvailable==fpPostloop.fpcrAvailable&&
            fpSetup.fpcr==fpPreloop.fpcr&&fpPreloop.fpcr==fpPostloop.fpcr;
        std::fprintf(metadata,",\"all_observed_round_to_nearest\":%s,\"observed_caller_fpcr_preserved\":%s,\"callback_scope\":\"Outside-callback snapshots only; existing SDK ScopedDenormalsOff ORs FZ bit24 inside internalProcess and restores caller FPCR. Source-bound inference, not an in-callback observation.\"}",
            allRne?"true":"false",equalCaller?"true":"false");
        std::fprintf(metadata,"}\n");if(std::fclose(metadata))throw std::runtime_error("Metadata close failed");
        if(std::fwrite(output.data(),sizeof(float),output.size(),stdout)!=output.size())return 3;
        return 0;
    }catch(const std::exception& error){std::fprintf(stderr,"rolling110_native_probe: %s\n",error.what());return 2;}
}
