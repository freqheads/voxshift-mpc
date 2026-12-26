// VoxShift-only event semantics over the existing SDK host. No DSP source edit.
#define main voxshift_existing_sdk_host_main
#include "/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/scripts/host-sim/host_sim.cpp"
#undef main
#include <dsp_lab/benchmark.hpp>
#include <dsp_lab/callback_cadence.hpp>
#include <array>
#include <cfenv>
#include <cstdint>
#include <optional>
#if defined(__linux__)
#include <sched.h>
#endif

namespace {
using Clock=dsp_lab::benchmark::CallbackCadence::Clock;
struct Fp {int rounding;std::uint64_t word;bool available;};
Fp fp(){Fp v{std::fegetround(),0,false};
#if defined(__aarch64__)
    __asm__ __volatile__("mrs %0, fpcr":"=r"(v.word));v.available=true;
#endif
    return v;
}
bool sameFp(Fp a,Fp b){return a.rounding==FE_TONEAREST&&b.rounding==FE_TONEAREST&&a.available==b.available&&a.word==b.word;}
int cpu(){
#if defined(__linux__)
    return sched_getcpu();
#else
    return -1;
#endif
}
long long ns(Clock::duration value){return std::chrono::duration_cast<std::chrono::nanoseconds>(value).count();}
struct Row {double wall,cpu;int cpuBefore,cpuAfter;std::size_t start;long long scheduled,arrival,finish,lateness;bool arrivalMiss,finishMiss,costMiss;};
struct Event {const char* name;std::size_t callback;double wall,cpu,requestedIdle,elapsedIdle;};
struct Controls {const char* where;std::size_t callback;std::array<float,8> normalized;};
void writeFp(FILE* out,const char* name,Fp v){std::fprintf(out,"\"%s\":{\"rounding\":%d,\"round_to_nearest\":%s,\"fpcr_available\":%s,\"fpcr_hex\":\"%016llx\"}",name,v.rounding,v.rounding==FE_TONEAREST?"true":"false",v.available?"true":"false",(unsigned long long)v.word);}
}

int main(int argc,char** argv){
    std::string metadata=argc>4?argv[4]:"";
    Plug plugin;bool loaded=false;
    try{
        if(argc!=13)throw std::invalid_argument("LIB RATE BLOCK META PITCH FORMANT KIND EVENT_CALLBACK END_CALLBACK GAP_SECONDS PACED ELAPSED_IDLES");
        const int rate=std::stoi(argv[2]),block=std::stoi(argv[3]);
        if(rate!=44100||block!=128)throw std::invalid_argument("Fixed44100/128 only");
        const float pitch=std::stof(argv[5]),formant=std::stof(argv[6]);
        const std::string kind=argv[7];const auto eventAt=std::stoull(argv[8]),endAt=std::stoull(argv[9]);
        const double gap=std::stod(argv[10]);const bool paced=std::stoi(argv[11])!=0,elapsed=std::stoi(argv[12])!=0;
        if((kind!="none"&&kind!="transport"&&kind!="idle"&&kind!="suspend")||gap<0||gap>60||(!paced&&elapsed))throw std::invalid_argument("Invalid declared event policy");
        std::vector<float> source;std::array<float,4096> incoming{};
        while(const auto n=std::fread(incoming.data(),sizeof(float),incoming.size(),stdin))source.insert(source.end(),incoming.begin(),incoming.begin()+std::ptrdiff_t(n));
        if(std::ferror(stdin)||source.empty()||source.size()%(2*std::size_t(block)))throw std::invalid_argument("Complete stereo128-frame input required");
        const auto callbacks=source.size()/(2*std::size_t(block));
        if(kind!="none"&&eventAt>=callbacks)throw std::invalid_argument("Event outside callback stream");
        if(kind=="transport"&&(endAt<=eventAt||endAt>=callbacks))throw std::invalid_argument("Transport return outside stream");
        std::vector<float> output(source.size());std::array<std::vector<float>,2> io;
        for(auto& channel:io)channel.resize(block);
        std::vector<Row> rows;rows.reserve(callbacks);std::vector<Event> events;events.reserve(8);
        std::vector<Controls> checkpoints;checkpoints.reserve(8);
        const std::array<float,8> physical{0,pitch,formant,0,0,0,100,0};
        constexpr float lo[]{-24,-12,-12,0,0,0,0,0},hi[]{12,12,12,1,2,100,100,1};
        const auto setupFp=fp();if(setupFp.rounding!=FE_TONEAREST)throw std::runtime_error("Caller must be RNE");
        Report report;report.print=false;plugin.path=argv[1];g.sampleRate=rate;g.blockSize=block;g.playing=true;
        const auto initialize=dsp_lab::benchmark::measure_batch([&]{
            if(!mpcLoad(plugin,report,rate,block))throw std::runtime_error("SDK load failed");loaded=true;
            if(plugin.e->uniqueID!=0x467a6852||plugin.e->numInputs!=2||plugin.e->numOutputs!=2||plugin.e->numParams!=13||plugin.e->numPrograms!=7)throw std::runtime_error("Wrong VoxShift ABI");
            disp(plugin.e,effSetProgram,0,0);
            for(int i=0;i<8;++i)setParam(plugin.e,i,(physical[i]-lo[i])/(hi[i]-lo[i]));
            mpcPrepare(plugin,rate,block);
        },0,1);
        events.push_back({"load_controls_prepare",0,initialize.wallSeconds,initialize.cpuSeconds,0,0});
        const auto preparedFp=fp();if(!sameFp(setupFp,preparedFp))throw std::runtime_error("Prepare changed caller FP");
        if(plugin.e->initialDelay!=0)throw std::runtime_error("Rolling zero queue required");
        const auto controls=[&](const char* where,std::size_t index){
            Controls row{where,index,{}};
            for(int i=0;i<8;++i){row.normalized[i]=getParam(plugin.e,i);const float expected=(physical[i]-lo[i])/(hi[i]-lo[i]);
                if(!std::isfinite(row.normalized[i])||std::fabs(row.normalized[i]-expected)>1.e-6f)throw std::runtime_error("Control readback failed");}
            checkpoints.push_back(row);
        };
        controls("prepared",0);
        const auto period=std::chrono::nanoseconds(static_cast<long long>(std::ceil(1.e9*double(block)/rate)));
        const auto epoch=Clock::now();dsp_lab::benchmark::CallbackCadence cadence(period,epoch);
        const auto idle=[&](std::size_t index){
            const auto start=Clock::now();
            if(elapsed&&gap>0){
                const auto duration=std::chrono::duration_cast<Clock::duration>(std::chrono::duration<double>(gap));
                dsp_lab::benchmark::CallbackCadence idleWait(period,start+duration);(void)idleWait.wait();
            }
            const auto finish=Clock::now();events.push_back({"intentional_no_callback_idle",index,0,0,gap,std::chrono::duration<double>(finish-start).count()});
        };
        for(std::size_t n=0;n<callbacks;++n){
            if(std::chrono::duration<double>(Clock::now()-epoch).count()>115.)throw std::runtime_error("Per-capture self budget exceeded");
            if(kind=="transport"&&(n==eventAt||n==endAt)){
                g.playing=n==endAt;events.push_back({g.playing?"transport_playing_true":"transport_playing_false",n,0,0,0,0});controls("transport_event",n);
            }
            if((kind=="idle"||kind=="suspend")&&n==eventAt){
                controls("before_idle",n);
                if(kind=="suspend"){
                    const auto t=dsp_lab::benchmark::measure_batch([&]{disp(plugin.e,effMainsChanged,0,0);disp(plugin.e,effStopProcess);},0,1);
                    events.push_back({"mains_suspend_stop",n,t.wallSeconds,t.cpuSeconds,0,0});
                }
                idle(n);
                if(kind=="suspend"){
                    const auto t=dsp_lab::benchmark::measure_batch([&]{disp(plugin.e,effMainsChanged,0,1);param0Quirk(plugin);disp(plugin.e,effStartProcess);},0,1);
                    events.push_back({"mains_resume_start",n,t.wallSeconds,t.cpuSeconds,0,0});
                }
                controls("after_idle_or_resume",n);if(!sameFp(preparedFp,fp()))throw std::runtime_error("Lifecycle changed caller FP");
                if(paced)cadence.rebase(Clock::now());
            }
            for(int i=0;i<block;++i)for(int channel=0;channel<2;++channel)io[channel][i]=source[2*(n*block+i)+channel];
            float* pointers[]{io[0].data(),io[1].data()};
            std::optional<dsp_lab::benchmark::CallbackRelease> release;
            if(paced)release=cadence.wait();
            const auto beforeFp=fp();const int beforeCpu=cpu();
            const auto timing=dsp_lab::benchmark::measure_batch([&]{plugin.e->processReplacing(plugin.e,pointers,pointers,block);},0,1);
            const auto finished=Clock::now();const int afterCpu=cpu();const auto afterFp=fp();
            if(!sameFp(beforeFp,afterFp)||!sameFp(preparedFp,afterFp))throw std::runtime_error("Callback changed caller FP");
            rows.push_back({timing.wallSeconds,timing.cpuSeconds,beforeCpu,afterCpu,n*block,
                release?ns(release->scheduled-epoch):0,release?ns(release->actual-epoch):0,release?ns(finished-epoch):0,
                release?ns(release->lateness):0,release?release->actual>=release->deadline:false,
                release?finished>=release->deadline:false,timing.wallSeconds>=double(block)/rate});
            for(int i=0;i<block;++i)for(int channel=0;channel<2;++channel){
                const float value=io[channel][i];if(!std::isfinite(value))throw std::runtime_error("Nonfinite callback output");output[2*(n*block+i)+channel]=value;
            }
            g.samplePos+=block;
        }
        controls("complete",callbacks);const auto completedFp=fp();
        if(plugin.e->initialDelay!=0)throw std::runtime_error("Rolling queue changed during lifecycle");
        mpcClose(plugin);loaded=false;
        FILE* out=std::fopen(metadata.c_str(),"wb");if(!out)throw std::runtime_error("Metadata open failed");
        std::fprintf(out,"{\"schema\":\"voxshift-practical35-native-lifecycle-probe-v1\",\"status\":\"completed\",\"rate\":%d,\"block\":%d,\"frames\":%zu,\"callbacks\":%zu,\"in_place\":true,\"paced\":%s,\"elapsed_idles_enabled\":%s,\"period_nanoseconds_ceil\":%lld,\"exact_cost_deadline_seconds\":%.17g,\"latency_samples\":0,\"kind\":%s,\"event_callback\":%llu,\"end_callback\":%llu,\"requested_idle_seconds\":%.17g,\"transport_sample_position_policy\":\"processed frames only; no inferred MPC host policy\",\"fp_environment\":{",rate,block,source.size()/2,callbacks,paced?"true":"false",elapsed?"true":"false",(long long)period.count(),double(block)/rate,jsonStr(kind).c_str(),eventAt,endAt,gap);
        writeFp(out,"setup",setupFp);std::fprintf(out,",");writeFp(out,"prepared",preparedFp);std::fprintf(out,",");writeFp(out,"complete",completedFp);
        std::fprintf(out,",\"all_callback_caller_FP_preserved\":true,\"scope\":\"Outside-callback control snapshots; SDK denormal scope restored; no internal FPSR claim\"},\"controls\":[");
        for(std::size_t i=0;i<checkpoints.size();++i){const auto& x=checkpoints[i];std::fprintf(out,"%s{\"where\":%s,\"callback\":%zu,\"normalized\":[",i?",":"",jsonStr(x.where).c_str(),x.callback);for(int k=0;k<8;++k)std::fprintf(out,"%s%.9g",k?",":"",double(x.normalized[k]));std::fprintf(out,"]}");}
        std::fprintf(out,"],\"events\":[");for(std::size_t i=0;i<events.size();++i){const auto& x=events[i];std::fprintf(out,"%s{\"name\":%s,\"callback\":%zu,\"wall_seconds\":%.17g,\"cpu_seconds\":%.17g,\"requested_idle_seconds\":%.17g,\"elapsed_idle_seconds\":%.17g}",i?",":"",jsonStr(x.name).c_str(),x.callback,x.wall,x.cpu,x.requestedIdle,x.elapsedIdle);}
        std::fprintf(out,"],\"row_columns\":[\"wall_seconds\",\"process_cpu_seconds\",\"cpu_before\",\"cpu_after\",\"start_frame\",\"scheduled_ns\",\"arrival_ns\",\"finish_ns\",\"arrival_lateness_ns\",\"arrival_deadline_miss\",\"completion_deadline_miss\",\"callback_cost_miss\"],\"rows\":[");
        for(std::size_t i=0;i<rows.size();++i){const auto& x=rows[i];std::fprintf(out,"%s[%.17g,%.17g,%d,%d,%zu,%lld,%lld,%lld,%lld,%d,%d,%d]",i?",":"",x.wall,x.cpu,x.cpuBefore,x.cpuAfter,x.start,x.scheduled,x.arrival,x.finish,x.lateness,x.arrivalMiss,x.finishMiss,x.costMiss);}
        std::fprintf(out,"],\"scope\":\"SDK standalone diagnostic; no hardware xrun, audible, app Stop/Play or physical monitoring claim. Cadence columns are N/A zeros when paced=false. Deadline misses never truncate this diagnostic.\"}\n");
        if(std::fclose(out))throw std::runtime_error("Metadata close failed");
        if(std::fwrite(output.data(),sizeof(float),output.size(),stdout)!=output.size())return 3;
        return 0;
    }catch(const std::exception& error){
        if(loaded)mpcClose(plugin);
        if(!metadata.empty())if(auto* out=std::fopen(metadata.c_str(),"wb")){std::fprintf(out,"{\"status\":\"failed\",\"error\":%s}\n",jsonStr(error.what()).c_str());std::fclose(out);}
        std::fprintf(stderr,"practical35: %s\n",error.what());return 2;
    }
}
