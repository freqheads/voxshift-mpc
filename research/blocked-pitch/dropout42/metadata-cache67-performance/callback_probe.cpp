// VoxShift-specific 44.1-kHz/128-frame performance workload. No plugin/device ABI.
// Shared DSP Lab owns clocks, measured totals and absolute callback pacing.
#include "VoxShiftRenderer.h"
#include DSP_LAB_BENCHMARK_HEADER
#include DSP_LAB_PROFILE_HEADER
#include DSP_LAB_CADENCE_HEADER
#include <array>
#include <cfenv>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <string>
#include <vector>

namespace {
constexpr unsigned rate=44100,block=128,callbacks=256;
constexpr unsigned frames=callbacks*block;
using Cadence=dsp_lab::benchmark::CallbackCadence;
using ProfileClock=dsp_lab::profile::ThreadClock;
struct Row {
    dsp_lab::profile::Span cost{};
    std::int64_t releaseLatenessNs=0,finishLatenessNs=0;
};
void need(bool value,const char* message){if(!value)throw std::runtime_error(message);}
template<class T> void write(const char* name,const std::vector<T>& values){
    FILE* file=std::fopen(name,"wb");need(file,"Cannot open result artifact");
    const auto count=std::fwrite(values.data(),sizeof(T),values.size(),file);
    const auto closed=std::fclose(file);
    need(count==values.size()&&closed==0,"Cannot finish result artifact");
}
std::vector<std::array<double,2>> input(const char* name){
    std::ifstream file(name,std::ios::binary|std::ios::ate);need(bool(file),"Cannot open fixed input");
    const auto bytes=file.tellg();
    need(bytes==std::streamoff(2*frames*sizeof(std::array<double,2>)),"Expected fixed65536-frame input");
    std::vector<std::array<double,2>> result(2*frames);file.seekg(0);
    file.read(reinterpret_cast<char*>(result.data()),bytes);need(bool(file),"Cannot read complete input");
    for(const auto& sample:result)for(double value:sample)need(std::isfinite(value)&&std::abs(value)<=1.,"Invalid fixed input");
    return result;
}
}

int main(int argc,char** argv){
    try{
        need(argc==7,"context input warm_callbacks timed output required");
        const std::string context=argv[1];
        const unsigned warm=unsigned(std::stoul(argv[3]));
        const bool timed=std::string(argv[4])=="1";
        need((context=="tracker"||context=="engine")&&(warm==0||warm==callbacks),"Fixed context/warmup required");
        need(std::string(argv[4])=="0"||timed,"Timed must be0or1");
        const auto roundingBefore=std::fegetround();
        need(roundingBefore==FE_TONEAREST,"RNE caller environment required");
        const auto source=input(argv[2]);
        std::unique_ptr<vox::AdaptiveVoiceTracker> tracker;
        std::unique_ptr<vox::RealtimeEngine> engine;
        if(context=="tracker"){
            tracker=std::make_unique<vox::AdaptiveVoiceTracker>();
            vox::AdaptiveVoiceSettings settings;settings.sampleRate=rate;
            settings.preferStableYinOnCrossingConflict=true;tracker->prepare(settings);
        }else{
            engine=std::make_unique<vox::RealtimeEngine>();
            engine->prepare(float(rate),voxshift_detail::rollingSettings(),2);
        }
        vox::Controls controls;controls.pitch=-12;controls.formant=-3;
        controls.drive=0;controls.mix=1;controls.gain=1;controls.mode=0;controls.link=false;controls.bypass=false;
        std::vector<std::array<double,4>> trackerOutput(context=="tracker"?frames:0);
        std::vector<std::array<float,2>> engineOutput(context=="engine"?frames:0);
        std::vector<Row> rows(callbacks);
        const auto process=[&](unsigned sourceOffset,unsigned outputOffset,bool retain){
            for(unsigned j=0;j<block;++j){
                const auto& x=source[sourceOffset+j];
                if(tracker){
                    const auto& a=tracker->tick(x[0]);
                    if(retain){
                        const unsigned flags=(a.updated?1u:0u)|(a.selected.available?2u:0u)|
                            (a.confirmed.available?4u:0u)|(a.provisional.available?8u:0u)|
                            (a.fullRange.ready?16u:0u)|(a.fullRange.voiced?32u:0u)|
                            (a.crossingYinConflict?64u:0u)|(a.confirmedDespiteCrossingConflict?128u:0u);
                        trackerOutput[outputOffset+j]={a.selected.frequencyHz,a.confirmed.frequencyHz,
                            a.provisional.frequencyHz,double(flags)};
                    }
                }else{
                    float left=0,right=0;engine->tick(float(x[0]),float(x[1]),left,right,controls);
                    if(retain)engineOutput[outputOffset+j]={left,right};
                }
            }
        };
        for(unsigned n=0;n<warm;++n)process(n*block,0,false);
        const auto modelUpdatesBefore=engine?engine->observation().modelUpdates:0;
        dsp_lab::benchmark::BatchTiming total{};
        if(timed){
            const auto period=std::chrono::duration_cast<Cadence::Duration>(std::chrono::duration<double>(double(block)/rate));
            Cadence cadence(period,Cadence::Clock::now());
            total=dsp_lab::benchmark::measure_batch([&]{
                for(unsigned n=0;n<callbacks;++n){
                    const auto release=cadence.wait();
                    const auto start=ProfileClock::processNow();
                    process((warm+n)*block,n*block,true);
                    const auto stop=ProfileClock::processNow();
                    const auto finished=Cadence::Clock::now();
                    rows[n].cost=dsp_lab::profile::between(start,stop);
                    rows[n].releaseLatenessNs=std::chrono::duration_cast<std::chrono::nanoseconds>(release.lateness).count();
                    rows[n].finishLatenessNs=std::chrono::duration_cast<std::chrono::nanoseconds>(finished-release.deadline).count();
                }
            },0,1);
        }else for(unsigned n=0;n<callbacks;++n)process((warm+n)*block,n*block,true);
        const auto roundingAfter=std::fegetround();
        need(roundingAfter==FE_TONEAREST,"RNE caller environment changed");
        std::uint64_t selectedSamples=0,confirmedSamples=0,wetDifferentSamples=0;
        if(tracker){
            for(const auto& sample:trackerOutput){
                for(double value:sample)need(std::isfinite(value),"Nonfinite tracker output");
                selectedSamples+=(unsigned(sample[3])&2u)!=0;
                confirmedSamples+=(unsigned(sample[3])&4u)!=0;
            }
            write(argv[5],trackerOutput);
        }else{
            for(unsigned i=0;i<frames;++i)for(unsigned channel=0;channel<2;++channel){
                need(std::isfinite(engineOutput[i][channel]),"Nonfinite engine output");
                wetDifferentSamples+=engineOutput[i][channel]!=float(source[warm*block+i][channel]);
            }
            write(argv[5],engineOutput);
        }
        std::ofstream out(argv[6]);need(bool(out),"Cannot open metadata");out<<std::setprecision(17);
        out<<"{\"schema\":\"voxshift-evidence-cache67-callback-probe-v1\",\"context\":\""<<context
           <<"\",\"sample_rate\":"<<rate<<",\"block\":"<<block<<",\"callbacks\":"<<callbacks
           <<",\"warmup_callbacks\":"<<warm<<",\"timed\":"<<(timed?"true":"false")
           <<",\"cache_enabled\":"<<VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE
           <<",\"clock\":\""<<dsp_lab::benchmark::process_cpu_clock_name()
           <<"\",\"per_callback_clock\":\"DSP Lab ThreadClock::processNow / CLOCK_MONOTONIC + processCPU\""
           <<",\"cadence_clock\":\"DSP Lab CallbackCadence::Clock\",\"round_to_nearest_before_after\":true"
           <<",\"fp_policy\":{\"scope\":\"OS process-startup FP environment; RNE checked, denormal modes neither enforced nor observed; no production-FP claim\",\"rounding_before\":"
           <<roundingBefore<<",\"rounding_after\":"<<roundingAfter<<'}'
           <<",\"nonvacuity\":{\"selected_measured_samples\":"<<selectedSamples
           <<",\"confirmed_measured_samples\":"<<confirmedSamples
           <<",\"wet_vs_raw_different_channel_samples\":"<<wetDifferentSamples<<'}'
           <<",\"wall_seconds\":"<<total.wallSeconds<<",\"cpu_seconds\":"<<total.cpuSeconds
           <<",\"iterations\":"<<callbacks<<",\"warmup_iterations\":"<<warm<<",\"rows\":[";
        for(unsigned n=0;n<callbacks;++n){
            if(n)out<<',';const auto& row=rows[n];
            out<<'['<<row.cost.wall<<','<<row.cost.cpu<<','<<(row.cost.wallValid?1:0)<<','
               <<(row.cost.cpuValid?1:0)<<','<<row.releaseLatenessNs<<','<<row.finishLatenessNs<<']';
        }
        out<<"],\"engine_safety\":";
        if(engine){const auto o=engine->observation();
            out<<"{\"model_failures\":"<<o.modelFailures<<",\"filter_failures\":"<<o.filterFailures
               <<",\"future_reads\":"<<o.futureReadAttempts<<",\"stale_reads\":"<<o.staleReadAttempts
               <<",\"samples\":"<<o.samples<<",\"model_updates\":"<<o.modelUpdates
               <<",\"measured_model_updates\":"<<o.modelUpdates-modelUpdatesBefore<<'}';
        }else out<<"null";
        out<<"}\n";out.close();need(bool(out),"Cannot finish metadata");
        return 0;
    }catch(const std::exception& error){std::fprintf(stderr,"cache67-callback-probe: %s\n",error.what());return 2;}
}
