// Proposed regression for the actual rolling engine; synthetic fixtures only.
// Existing friend access arranges release boundaries; production adds no hook.
#include <LowLatencyVoiceEngine.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>
#include <stdexcept>
#include <string>

namespace {
constexpr double tau56=6.283185307179586476925286766559;
void need56(bool ok,const char* message){if(!ok)throw std::runtime_error(message);}
bool bits56(float a,float b){return std::memcmp(&a,&b,sizeof(a))==0;}
float tone56(std::size_t n,double rate,double hz){
    const double p=tau56*hz*double(n)/rate;
    return float(.12*std::sin(p)+.04*std::sin(2.*p)+.02*std::sin(3.*p));
}
}

namespace vox {
struct RealtimeEngineTestAccess {
    static RealtimeSettings settings(bool legacy=false){
        RealtimeSettings s;
        s.maxCaptureIntervalMs=1.;s.modelGainTimeSeconds=.00035;s.minimumPitchWindowPeriods=1.;
        s.cycleTransformMode=CycleTransformMode::adaptiveSourceOversampled;
        s.envelopeProfile=CycleEnvelopeProfile::r4SignificantLines;
        s.initializePitchFromFirstEstimate=true;
        s.invalidateModelOnUnvoiced=!legacy;s.adaptivePitchAnalysis=!legacy;
        s.preferStableYinOnCrossingConflict=true;
        s.minimumRenderPitchHz=legacy?0.:110.;
        return s;
    }
    static bool safe(const RealtimeEngine& e){const auto o=e.observation();return !o.modelFailures&&!o.filterFailures&&!o.futureReadAttempts&&!o.staleReadAttempts;}
    static std::FILE* open(const std::string& path){auto f=std::fopen(path.c_str(),"wb");need56(f,"Unable to open owned regression output");return f;}
    static void tick(RealtimeEngine& e,float x,const Controls& c,std::FILE* file,bool& rawExact){
        const float right=.7f*x;float output[2]{};e.tick(x,right,output[0],output[1],c);
        need56(std::isfinite(output[0])&&std::isfinite(output[1]),"Nonfinite output");
        if(file)need56(std::fwrite(output,sizeof(float),2,file)==2,"Owned regression write failed");
        rawExact=rawExact&&bits56(output[0],x)&&bits56(output[1],right);
    }
    static void warm(RealtimeEngine& e,int rate,const Controls& c){
        bool raw=true;for(std::size_t n=0;n<std::size_t(std::lround(.09*rate));++n)tick(e,tone56(n,rate,220.),c,nullptr,raw);
        need56(e.generations_[std::size_t(e.current_)].valid&&e.cycleValid_&&e.pitchVoiced_&&e.voicedWeight_>.99&&safe(e),"Actual engine did not acquire fixture");
    }
    static void models(const RealtimeEngine& e,const std::string& path){
        auto file=open(path);const auto& g=e.generations_[std::size_t(e.current_)];
        for(const auto& channel:g.channel){
            need56(std::fwrite(channel.source.data(),sizeof(*channel.source.data()),std::size_t(g.tableSize),file)==std::size_t(g.tableSize),"Source-table write failed");
            need56(std::fwrite(channel.target.data(),sizeof(*channel.target.data()),std::size_t(g.tableSize),file)==std::size_t(g.tableSize),"Target-table write failed");
        }
        need56(std::fclose(file)==0,"Model output close failed");
    }
    static bool boundary(const std::string& directory,int rate,const char* label,double residualWeight,bool initialCycleValid=false){
        auto e=std::make_unique<RealtimeEngine>();e->prepare(float(rate),settings());
        Controls controls;controls.pitch=-12.;controls.formant=-3.;e->reset(controls);warm(*e,rate,controls);
        const int retained=e->current_;const auto oldId=e->generations_[std::size_t(retained)].id;
        const auto beforeModels=e->observation_.modelUpdates,beforeTemplates=e->observation_.templateUpdates;
        // Only this controlled boundary is injected, after real samples and
        // captures have populated the engine. This is not a pitch-tracker test.
        e->cycleValid_=initialCycleValid;e->pitchInitialized_=false;e->voicedWeight_=residualWeight;
        const auto clock=e->clock_;const bool captured=e->captureCycle(2.,1.);
        const bool valid=captured&&e->cycleValid_&&e->generations_[std::size_t(e->current_)].valid&&
            e->generations_[std::size_t(e->current_)].id==oldId+1&&e->clock_==clock&&
            e->observation_.modelUpdates==beforeModels+2&&e->observation_.templateUpdates==beforeTemplates+1&&
            e->voicedWeight_==residualWeight&&e->blendPosition_==0&&e->blendLength_>=1&&safe(*e);
        const bool self=e->previous_==e->current_;
        const bool retainedPrevious=e->previous_==retained&&e->generations_[std::size_t(e->previous_)].id==oldId;
        double maximumFreshError=0.,maximumOldDifference=0.;
        const double weight=e->blendWeight();
        for(int ch=0;ch<2;++ch)for(unsigned i=0;i<128;++i){
            const double phase=double(i)/128.;
            const double fresh=e->tableSample(e->generations_[std::size_t(e->current_)],ch,phase,true);
            const double old=e->tableSample(e->generations_[std::size_t(e->previous_)],ch,phase,true);
            const double actual=old+(fresh-old)*weight;
            maximumFreshError=std::max(maximumFreshError,std::abs(actual-fresh));
            maximumOldDifference=std::max(maximumOldDifference,std::abs(old-fresh));
        }
        const bool full=!initialCycleValid&&residualWeight==0.;
        const bool pass=valid&&(full?(self&&maximumFreshError==0.):(!self&&retainedPrevious&&maximumOldDifference>1.e-5));
        models(*e,directory+"/"+label+"-"+std::to_string(rate)+".model");
        std::printf("{\"id\":\"%s\",\"rate\":%d,\"kind\":\"injected_actual_capture_boundary\",\"passed\":%s,\"captured_and_safe\":%s,\"initial_cycle_valid\":%s,\"residual_weight\":%.17g,\"previous_is_fresh\":%s,\"previous_is_retained\":%s,\"first_blend_weight\":%.17g,\"max_fresh_target_error\":%.17g,\"max_old_new_target_difference\":%.17g}",
            label,rate,pass?"true":"false",valid?"true":"false",initialCycleValid?"true":"false",residualWeight,self?"true":"false",retainedPrevious?"true":"false",weight,maximumFreshError,maximumOldDifference);
        return pass;
    }
    static bool stream(const std::string& directory,int rate,const char* label,unsigned route,bool legacy=false){
        auto e=std::make_unique<RealtimeEngine>();e->prepare(float(rate),settings(legacy));
        Controls controls;controls.pitch=route==1?0.:-12.;controls.formant=route==1?0.:-3.;
        if(route==2)controls.mix=0.;if(route==3)controls.bypass=true;e->reset(controls);
        const auto first=std::size_t(std::lround(.09*rate)),gap=std::size_t(std::lround(.1*rate)),last=std::size_t(std::lround(.09*rate));
        auto file=open(directory+"/"+label+"-"+std::to_string(rate)+".f32");bool raw=true;
        for(std::size_t n=0;n<first;++n)tick(*e,tone56(n,rate,220.),controls,file,raw);
        const auto retainedId=e->generations_[std::size_t(e->current_)].id;
        need56(retainedId>0&&safe(*e),"Stream fixture failed initial capture");
        for(std::size_t n=0;n<gap;++n)tick(*e,0.f,controls,file,raw);
        const bool released=!e->cycleValid_&&e->voicedWeight_==0.&&e->generations_[std::size_t(e->current_)].valid;
        bool reentered=false,self=false;double reentryWeight=-1.;
        for(std::size_t n=0;n<last;++n){
            tick(*e,tone56(n,rate,330.),controls,file,raw);
            if(!reentered&&e->cycleValid_&&e->generations_[std::size_t(e->current_)].id>retainedId){
                reentered=true;self=e->previous_==e->current_;reentryWeight=e->voicedWeight_;
            }
        }
        need56(std::fclose(file)==0,"Stream output close failed");
        const bool routeOkay=route==0||raw;
        const bool pass=safe(*e)&&e->latencySamples()==0&&routeOkay&&reentered&&(legacy||released&&self);
        std::printf("{\"id\":\"%s\",\"rate\":%d,\"kind\":\"actual_tick_silence_reacquisition\",\"passed\":%s,\"frames\":%zu,\"initial_generation\":%llu,\"fully_released_before_new_voice\":%s,\"reentered\":%s,\"first_reentry_self_paired\":%s,\"first_reentry_weight\":%.17g,\"raw_route_exact\":%s,\"finite_safe\":%s,\"latency_samples\":%d,\"legacy_settings\":%s}",
            label,rate,pass?"true":"false",first+gap+last,(unsigned long long)retainedId,released?"true":"false",reentered?"true":"false",self?"true":"false",reentryWeight,raw?"true":"false",safe(*e)?"true":"false",e->latencySamples(),legacy?"true":"false");
        return pass;
    }
    static bool partialTick(const std::string& directory,int rate,const char* label,double residualWeight){
        auto e=std::make_unique<RealtimeEngine>();e->prepare(float(rate),settings());Controls controls;controls.pitch=-12.;controls.formant=-3.;e->reset(controls);warm(*e,rate,controls);
        const int retained=e->current_;const auto retainedId=e->generations_[std::size_t(retained)].id;
        // Arrange a brief loss/recovery boundary while the previous audible
        // model still contributes. No estimator result or input is falsified.
        e->cycleValid_=false;e->voicedWeight_=residualWeight;
        auto file=open(directory+"/"+label+"-"+std::to_string(rate)+".f32");bool raw=true;
        tick(*e,tone56(std::size_t(std::lround(.09*rate)),rate,220.),controls,file,raw);
        const bool retainedAtFirst=e->previous_==retained&&e->current_!=retained&&e->generations_[std::size_t(e->previous_)].id==retainedId;
        for(unsigned n=1;n<32;++n)tick(*e,tone56(std::size_t(std::lround(.09*rate))+n,rate,220.),controls,file,raw);
        need56(std::fclose(file)==0,"Partial output close failed");const bool pass=retainedAtFirst&&safe(*e);
        std::printf("{\"id\":\"%s\",\"rate\":%d,\"kind\":\"injected_boundary_actual_tick\",\"passed\":%s,\"residual_weight\":%.17g,\"retained_previous_on_first_tick\":%s,\"frames\":32,\"finite_safe\":%s}",
            label,rate,pass?"true":"false",residualWeight,retainedAtFirst?"true":"false",safe(*e)?"true":"false");return pass;
    }
};
}

int main(int argc,char** argv){
    try{
        need56(argc==2,"Usage: reentry56_probe OWNED_OUTPUT_DIRECTORY");bool passed=true;unsigned count=0;
        std::printf("{\"schema\":\"voxshift-reentry56-actual-engine-regression-v1\",\"cases\":[");
        for(int rate:{44100,48000}){
            auto separator=[&]{if(count++)std::putchar(',');};
            separator();passed=vox::RealtimeEngineTestAccess::boundary(argv[1],rate,"full-boundary",0.)&&passed;
            separator();passed=vox::RealtimeEngineTestAccess::boundary(argv[1],rate,"partial-boundary",.5)&&passed;
            separator();passed=vox::RealtimeEngineTestAccess::boundary(argv[1],rate,"tiny-partial-boundary",1.e-12)&&passed;
            separator();passed=vox::RealtimeEngineTestAccess::boundary(argv[1],rate,"valid-cycle-zero-weight",0.,true)&&passed;
            separator();passed=vox::RealtimeEngineTestAccess::boundary(argv[1],rate,"valid-cycle-full-weight",1.,true)&&passed;
            separator();passed=vox::RealtimeEngineTestAccess::partialTick(argv[1],rate,"partial-tick",.5)&&passed;
            separator();passed=vox::RealtimeEngineTestAccess::partialTick(argv[1],rate,"tiny-partial-tick",1.e-12)&&passed;
            separator();passed=vox::RealtimeEngineTestAccess::stream(argv[1],rate,"shifted-reentry",0)&&passed;
            separator();passed=vox::RealtimeEngineTestAccess::stream(argv[1],rate,"neutral-reentry",1)&&passed;
            separator();passed=vox::RealtimeEngineTestAccess::stream(argv[1],rate,"mix0-reentry",2)&&passed;
            separator();passed=vox::RealtimeEngineTestAccess::stream(argv[1],rate,"bypass-reentry",3)&&passed;
            separator();passed=vox::RealtimeEngineTestAccess::stream(argv[1],rate,"legacy-path",0,true)&&passed;
        }
        std::printf("],\"case_count\":%u,\"passed\":%s,\"reported_delay_unchanged\":true,\"CPU_or_listening_acceptance\":false}\n",count,passed?"true":"false");
        return passed?0:1;
    }catch(const std::exception& e){std::fprintf(stderr,"reentry56 regression: %s\n",e.what());return 2;}
}
