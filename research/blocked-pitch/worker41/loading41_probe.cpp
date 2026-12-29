// Loading-only native SDK correctness prototype. No timing or stack-size claim.
// Existing frozen SDK host owns ABI semantics; DSP Lab owns worker/lifecycle.
#define main voxshift_loading41_existing_host_main
#include "../../../scripts/host-sim/host_sim.cpp"
#undef main
#include <dsp_lab/rt_bounded_worker.hpp>
#include <dsp_lab/runtime_thread_observation.hpp>
#include <array>
#include <cfenv>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <limits>
#include <locale>
#include <memory>
#include <stdexcept>
#include <thread>
#include <type_traits>
#include <vector>
#include <sys/resource.h>

namespace loading41 {
constexpr double rate=44100.;
constexpr std::size_t frames=128,blocks=128;
using Audio=std::array<std::array<float,frames>,2>;
using Parameters=std::array<float,13>;
struct Fp { int rounding=-1;std::uint64_t control=0;bool valid=false; };
Fp fp()noexcept{
    Fp r;r.rounding=std::fegetround();
#if defined(__aarch64__)
    __asm__ __volatile__("mrs %0, fpcr":"=r"(r.control));r.valid=true;
#elif defined(__SSE__)
    std::uint32_t value;__asm__ __volatile__("stmxcsr %0":"=m"(value));
    r.control=value&~std::uint64_t(63);r.valid=true;
#endif
    return r;
}
bool same(Fp a,Fp b)noexcept{return a.valid&&b.valid&&a.rounding==FE_TONEAREST&&b.rounding==a.rounding&&a.control==b.control;}
void write_fp(std::ostream& out,Fp value){
    out<<"{\"rounding\":"<<value.rounding<<",\"control\":"<<value.control<<",\"valid\":"<<(value.valid?"true":"false")<<'}';
}
void require(bool ok,const char* text){if(!ok)throw std::runtime_error(text);}
void stage(std::size_t ordinal,const char* phase){
    std::fprintf(stderr,"LOADING41 ordinal=%zu phase=%s\n",ordinal,phase);std::fflush(stderr);
}
struct Capture { std::vector<float> pcm;Parameters accepted{}; };
struct Row { std::size_t ordinal=0,pass=0;bool survivor=false,pcm_exact=false,parameters_exact=false;Parameters accepted{}; };
struct Owner {
    std::unique_ptr<Plug> plugin=std::make_unique<Plug>();
    Report report{};std::size_t ordinal=0;bool unsafe_close=false;
    Owner(){report.print=false;}
    void open(const std::string& library,std::size_t number){
        ordinal=number;plugin->path=library;stage(ordinal,"factory_begin");
        require(mpcLoad(*plugin,report,rate,int(frames)),"SDK load failed");
        stage(ordinal,"factory_end");auto* e=plugin->e;
        require(e&&e->uniqueID==0x467a6852&&e->numInputs==2&&e->numOutputs==2&&e->numParams==13&&e->numPrograms==7,
                "VoxShift ABI differs");
        require(e->processReplacing!=nullptr,"No SDK processReplacing");
        disp(e,effSetProgram,0,0);
        const std::array<float,8> physical{0.f,number%2?12.f:-12.f,number%2?-12.f:12.f,0.f,0.f,float(number*7),100.f,0.f};
        constexpr float low[]{-24,-12,-12,0,0,0,0,0},high[]{12,12,12,1,2,100,100,1};
        for(std::size_t i=0;i<physical.size();++i)setParam(e,int(i),(physical[i]-low[i])/(high[i]-low[i]));
        stage(ordinal,"prepare_begin");mpcPrepare(*plugin,rate,int(frames));stage(ordinal,"prepare_end");
        require(e->initialDelay==0,"Rolling zero queue required");
    }
    void reset(){
        stage(ordinal,"reset_begin");disp(plugin->e,effMainsChanged,0,0);disp(plugin->e,effMainsChanged,0,1);
        stage(ordinal,"reset_end");
    }
    void reprepare(){stage(ordinal,"reprepare_begin");mpcReprepare(*plugin,int(frames));stage(ordinal,"reprepare_end");}
    bool close()noexcept{
        if(unsafe_close)return false;
        try{
            if(plugin->e){stage(ordinal,"close_begin");mpcClose(*plugin);stage(ordinal,"close_end");}
            else if(plugin->lib.handle)closeLibrary(plugin->lib);
            return !plugin->e&&!plugin->lib.handle;
        }catch(...){unsafe_close=true;return false;}
    }
};
struct State {
    std::string library,error;std::size_t count=0,cycles=0;bool alias=false;
    std::vector<std::unique_ptr<Owner>> owners;
    std::vector<std::array<Capture,4>> oracle;
    std::vector<Row> rows;
    std::size_t oracle_closed=0,live_closed=0,compared_frames=0;
    bool all_closed=true,unresolved=false,success=false;
    Fp before{},after{};
    dsp_lab::profile::ThreadObservation thread_begin{},thread_end{};
    bool close_all()noexcept{
        bool ok=true;for(auto& owner:owners)if(owner&&!owner->close())ok=false;
        all_closed=ok;unresolved=!ok;
        if(ok)owners.clear();
        return ok;
    }
    void host_reset(){
        g.sampleRate=rate;g.blockSize=int(frames);g.samplePos=0;g.playing=true;g.verbose=false;g.tempo=120;
        g.uid=0;g.effect=nullptr;g.initialDelay.store(0);g.time={};
        g.midiOutEvents=g.midiOutCalls=g.automateCalls=g.updateDisplayCalls=0;
        g.ioChangedCalls.store(0);g.getTimeCalls=g.unknownCalls=0;g.unknownOpcodes.clear();
    }
    static Audio input(std::size_t ordinal,std::size_t block){
        Audio a{};constexpr double pi=3.141592653589793238462643383279502884;
        for(std::size_t i=0;i<frames;++i){
            const auto n=block*frames+i;double x=0.;
            if(n>=256&&n<blocks*frames-256){
                const double t=double(n)/rate;
                for(unsigned h=1;h<=8;++h)x+=std::sin(2.*pi*220.*double(h)*t+.07*double(h))/double(h);
                const double fade=std::min({1.,double(n-256)/220.,double(blocks*frames-256-n)/220.});
                x*=.07*(1.+.025*double(ordinal))*fade;
            }
            a[0][i]=float(x);a[1][i]=float(.7*x);
        }return a;
    }
    void process(std::size_t ordinal,std::size_t block,Capture& out){
        auto& owner=*owners[ordinal];require(owner.plugin->e&&!owner.unsafe_close,"Closed instance process attempted");
        Audio in=input(owner.ordinal,block),audio;
        for(auto& c:audio)c.fill(std::numeric_limits<float>::quiet_NaN());
        float* inputs[]{in[0].data(),in[1].data()};float* outputs[]{audio[0].data(),audio[1].data()};
        if(alias){outputs[0]=inputs[0];outputs[1]=inputs[1];}
        g.samplePos=double(block*frames);
        owner.plugin->e->processReplacing(owner.plugin->e,inputs,outputs,int(frames));
        if(alias)audio=in;
        require(owner.plugin->e->initialDelay==0,"SDK latency changed");
        for(std::size_t i=0;i<frames;++i)for(std::size_t c=0;c<2;++c){
            require(std::isfinite(audio[c][i]),"Nonfinite or unwritten output");
            out.pcm.push_back(audio[c][i]);
        }
        for(std::size_t i=0;i<13;++i){out.accepted[i]=getParam(owner.plugin->e,int(i));require(std::isfinite(out.accepted[i]),"Nonfinite readback");}
    }
    void prepare_pass(std::size_t index,std::size_t pass){
        if(pass==1)owners[index]->reset();else if(pass>=2)owners[index]->reprepare();
    }
    Capture capture_one(std::size_t index){
        Capture c;c.pcm.reserve(blocks*frames*2);
        for(std::size_t b=0;b<blocks;++b)process(index,b,c);return c;
    }
    void compare(std::size_t ordinal,std::size_t pass,bool survivor,const Capture& c){
        const auto& expected=oracle[ordinal][pass];
        Row row;row.ordinal=ordinal;row.pass=pass;row.survivor=survivor;row.accepted=c.accepted;
        row.pcm_exact=c.pcm.size()==expected.pcm.size()&&std::memcmp(c.pcm.data(),expected.pcm.data(),c.pcm.size()*sizeof(float))==0;
        row.parameters_exact=std::memcmp(c.accepted.data(),expected.accepted.data(),sizeof(Parameters))==0;
        rows.push_back(row);compared_frames+=c.pcm.size()/2;
        require(row.pcm_exact&&row.parameters_exact,"Multi-instance oracle mismatch");
    }
    void run(){
        require(count==1||count==2||count==4||count==8,"Instance count not frozen");
        require(cycles==1||cycles==2,"Reprepare cycles not frozen");
        owners.reserve(count);oracle.resize(count);rows.reserve(count*(cycles+3));
        host_reset();
        // Sole worker completes and closes each reference before any live cohort.
        for(std::size_t ordinal=0;ordinal<count;++ordinal){
            owners.push_back(std::make_unique<Owner>());owners[0]->open(library,ordinal);
            for(std::size_t pass=0;pass<cycles+2;++pass){prepare_pass(0,pass);oracle[ordinal][pass]=capture_one(0);}
            require(owners[0]->close(),"Oracle close failed");owners.clear();++oracle_closed;
        }
        host_reset();
        for(std::size_t ordinal=0;ordinal<count;++ordinal){
            owners.push_back(std::make_unique<Owner>());owners.back()->open(library,ordinal);
        }
        for(std::size_t pass=0;pass<cycles+2;++pass){
            std::vector<Capture> captures(count);
            for(std::size_t ordinal=0;ordinal<count;++ordinal){prepare_pass(ordinal,pass);captures[ordinal].pcm.reserve(blocks*frames*2);}
            // One common host clock, serial SDK calls; no simultaneous g access.
            for(std::size_t block=0;block<blocks;++block)
                for(std::size_t ordinal=0;ordinal<count;++ordinal)process(ordinal,block,captures[ordinal]);
            for(std::size_t ordinal=0;ordinal<count;++ordinal)compare(ordinal,pass,false,captures[ordinal]);
        }
        if(count>1){
            const auto removed=count/2-1;
            require(owners[removed]->close(),"Non-last instance close failed");++live_closed;
            for(std::size_t ordinal=0;ordinal<count;++ordinal)if(ordinal!=removed){
                owners[ordinal]->reset();auto c=capture_one(ordinal);compare(ordinal,1,true,c);
            }
        }
        for(auto& owner:owners)if(owner->plugin->e){require(owner->close(),"Final instance close failed");++live_closed;}
        require(close_all(),"SDK ownership unresolved");success=true;
    }
};
struct Request { unsigned command=0; };
struct Response { unsigned status=1;bool sdk_closed=false,ownership_unresolved=false; };
struct Processor {
    std::unique_ptr<State> state;
    bool operator()(const Request&,Response& response)noexcept{
        response={};state->thread_begin=dsp_lab::profile::observe_current_thread();
        const int inherited=std::fegetround();
        try{
            require(state->thread_begin.thread_id_valid,"Cannot observe SDK owner TID");
            require(std::fesetround(FE_TONEAREST)==0,"Cannot select worker RNE");state->before=fp();
            state->run();state->after=fp();require(same(state->before,state->after),"SDK changed worker FP controls");
            response.status=0;
        }catch(const std::exception& e){state->error=e.what();state->success=false;state->close_all();}
        catch(...){state->error="Unknown SDK exception";state->success=false;state->close_all();}
        response.sdk_closed=state->all_closed&&state->owners.empty();response.ownership_unresolved=state->unresolved;
        if(inherited!=-1)(void)std::fesetround(inherited);
        state->thread_end=dsp_lab::profile::observe_current_thread();
        if(!state->thread_end.thread_id_valid||state->thread_end.thread_id!=state->thread_begin.thread_id){
            response.status=1;state->success=false;state->error="SDK owner TID changed or unavailable";
        }
        return true;
    }
};
using Worker=dsp_lab::rt::BoundedWorker<Request,Response,Processor,1,1>;
static_assert(std::is_trivially_copyable_v<Request>&&std::is_trivially_copyable_v<Response>);
}

int main(int argc,char** argv){
    using namespace loading41;
    std::string library,output;std::size_t count=0,cycles=0;bool alias=false;
    try{
        const auto caller_before=fp();require(caller_before.valid&&caller_before.rounding==FE_TONEAREST,"Caller RNE observation required");
        require(argc==11,"Expected --library LIB --output JSON --instances N --reprepare-cycles N --in-place 0|1");
        for(int i=1;i<argc;i+=2){const std::string key=argv[i];const std::string value=argv[i+1];
            if(key=="--library")library=value;else if(key=="--output")output=value;
            else if(key=="--instances")count=std::stoul(value);else if(key=="--reprepare-cycles")cycles=std::stoul(value);
            else if(key=="--in-place"){require(value=="0"||value=="1","Invalid alias flag");alias=value=="1";}
            else throw std::invalid_argument("Unknown option");}
        require(!library.empty()&&!output.empty(),"Library/output required");
        struct rlimit core{};require(getrlimit(RLIMIT_CORE,&core)==0,"Core-limit query failed");core.rlim_cur=0;
        require(setrlimit(RLIMIT_CORE,&core)==0,"Cannot disable child cores");
        auto state=std::make_unique<State>();auto* result=state.get();state->library=library;state->count=count;state->cycles=cycles;state->alias=alias;
        auto worker=std::make_unique<Worker>(Processor{std::move(state)},std::chrono::microseconds{100});
        require(worker->start(),"Worker start failed");
        require(worker->trySubmit(Request{})==Worker::SubmitResult::accepted,"Run submission failed");
        Response response{};const auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(90);
        while(worker->tryReceive(response)==Worker::ReceiveResult::empty){
            if(std::chrono::steady_clock::now()>=deadline){std::fprintf(stderr,"LOADING41 ownership unresolved: watchdog\n");std::fflush(stderr);std::_Exit(3);}
            std::this_thread::sleep_for(std::chrono::microseconds{100});
        }
        worker->stop();const auto stats=worker->statistics();
        const bool transport=stats.submitted==1&&stats.received==1&&stats.processed==1&&stats.published==1&&
            !stats.inputFull&&!stats.stoppedSubmissions&&!stats.outputFullDrops&&!stats.processorErrors;
        const auto caller_after=fp();
        const bool pass=!response.status&&response.sdk_closed&&!response.ownership_unresolved&&result->success&&transport&&same(caller_before,caller_after);
        std::ofstream out(output);out.imbue(std::locale::classic());out<<std::setprecision(std::numeric_limits<float>::max_digits10);
        require(bool(out),"Cannot write report");
        out<<"{\"schema\":\"voxshift-worker41-loading-only-v1\",\"status\":"<<jsonStr(pass?"complete_exact_loading_oracle":"failed")
           <<",\"functional_only\":true,\"timing_scored\":false,\"stack_size\":null,\"rate\":44100,\"block\":128,\"blocks_per_pass\":128"
           <<",\"instances\":"<<count<<",\"reprepare_cycles\":"<<cycles<<",\"in_place\":"<<(alias?"true":"false")
           <<",\"oracle_instances_closed\":"<<result->oracle_closed<<",\"live_instances_closed\":"<<result->live_closed
           <<",\"compared_frames\":"<<result->compared_frames<<",\"SDK_closed\":"<<(response.sdk_closed?"true":"false")
           <<",\"ownership_unresolved\":"<<(response.ownership_unresolved?"true":"false")<<",\"error\":"<<jsonStr(result->error)
           <<",\"abi_allocation_containment_tested\":false,\"caller_fp_before\":";
        write_fp(out,caller_before);out<<",\"caller_fp_after\":";write_fp(out,caller_after);
        out<<",\"worker_fp_before\":";write_fp(out,result->before);out<<",\"worker_fp_after\":";write_fp(out,result->after);
        out<<",\"thread_begin\":";
        dsp_lab::profile::write_thread_observation_json(out,result->thread_begin);out<<",\"thread_end\":";
        dsp_lab::profile::write_thread_observation_json(out,result->thread_end);
        out<<",\"worker_counters\":{\"submitted\":"<<stats.submitted<<",\"received\":"<<stats.received<<",\"processed\":"<<stats.processed
           <<",\"published\":"<<stats.published<<",\"input_full\":"<<stats.inputFull<<",\"stopped_submissions\":"<<stats.stoppedSubmissions
           <<",\"output_full_drops\":"<<stats.outputFullDrops<<",\"processor_errors\":"<<stats.processorErrors<<",\"empty_receives\":"<<stats.emptyReceives<<"},\"rows\":[";
        for(std::size_t i=0;i<result->rows.size();++i){const auto& row=result->rows[i];if(i)out<<',';
            out<<"{\"ordinal\":"<<row.ordinal<<",\"pass\":"<<row.pass<<",\"survivor\":"<<(row.survivor?"true":"false")
               <<",\"pcm_exact\":"<<(row.pcm_exact?"true":"false")<<",\"parameters_exact\":"<<(row.parameters_exact?"true":"false")<<",\"accepted\":[";
            for(std::size_t p=0;p<13;++p){if(p)out<<',';out<<row.accepted[p];}out<<"]}";}
        out<<"]}\n";out.close();require(bool(out),"Report write failed");
        if(response.ownership_unresolved)std::_Exit(2);
        return pass?0:2;
    }catch(const std::exception& e){std::fprintf(stderr,"LOADING41 controller failure: %s\n",e.what());return 2;}
}
