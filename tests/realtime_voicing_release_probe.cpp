// Actual sample-tick release regression. Analyzer loss is injected only through
// the existing compile-time friend; production has no test branch or storage.
#include <LowLatencyVoiceEngine.h>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <new>
#include <utility>

namespace { bool tracking=false; std::uint64_t allocations=0,deallocations=0; }
void* operator new(std::size_t n){if(tracking)++allocations;if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void* p)noexcept{if(p&&tracking)++deallocations;std::free(p);}
void operator delete[](void* p)noexcept{::operator delete(p);}
void operator delete(void* p,std::size_t)noexcept{::operator delete(p);}
void operator delete[](void* p,std::size_t)noexcept{::operator delete(p);}
void* operator new(std::size_t n,std::align_val_t a){if(tracking)++allocations;void* p=nullptr;if(posix_memalign(&p,std::size_t(a),n?n:std::size_t(a)))throw std::bad_alloc();return p;}
void* operator new[](std::size_t n,std::align_val_t a){return ::operator new(n,a);}
void operator delete(void* p,std::align_val_t)noexcept{::operator delete(p);}
void operator delete[](void* p,std::align_val_t)noexcept{::operator delete(p);}
void operator delete(void* p,std::size_t,std::align_val_t)noexcept{::operator delete(p);}
void operator delete[](void* p,std::size_t,std::align_val_t)noexcept{::operator delete(p);}

namespace vox {
struct RealtimeEngineTestAccess {
    static float tone(int i,double rate,double hz=110.){
        const double p=2.*3.14159265358979323846*hz*i/rate;
        return float(.15*std::sin(p)+.07*std::sin(2.*p)+.03*std::sin(3.*p));
    }
    static RealtimeSettings settings(){
        RealtimeSettings s;s.maxCaptureIntervalMs=2.;s.modelGainTimeSeconds=.002;
        s.minimumPitchWindowPeriods=2.;s.stabilizeTargetPhase=true;
        s.envelopeProfile=CycleEnvelopeProfile::vocal180Hz2F0;
        s.initializePitchFromFirstEstimate=s.invalidateModelOnUnvoiced=true;return s;
    }
    static void tick(RealtimeEngine& e,float x,const Controls& c){float l=0,r=0;e.tick(x,.7f*x,l,r,c);}
    static bool safe(const RealtimeEngine& e){const auto o=e.observation();return !o.futureReadAttempts&&!o.staleReadAttempts&&!o.filterFailures&&!o.modelFailures;}
    static double heldSample(RealtimeEngine& e,const RealtimeEngine::Generation& g,int channel,double phase,bool target){
        if(!g.valid)return 0.; // Snapshot validity, independent of live invalidation.
        const auto& m=g.channel[std::size_t(channel)];double value=0;
        const double offset=target&&e.settings_.stabilizeTargetPhase?g.targetPhaseOffset:g.phaseOffset;
        const auto& table=target?m.target:m.source;
        if(!e.reader_.readPeriodic(table.data(),RealtimeEngine::Size,RealtimeEngine::wrapPhase(phase+offset)*RealtimeEngine::Size,value))return NAN;
        return value;
    }
    static bool release(int rate){
        auto e=std::make_unique<RealtimeEngine>();e->prepare(float(rate),settings());
        Controls c;c.pitch=7;c.formant=-5;e->reset(c);int index=0;
        for(;index<int(rate*.12);++index)tick(*e,tone(index,rate),c);
        for(int k=0;k<int(rate*.02)&&std::abs(e->stems().wetL-e->stems().dryL)<.04;++k,++index)tick(*e,tone(index,rate),c);
        const double beforeCorrection=std::abs(e->stems().wetL-e->stems().dryL);
        const bool warmed=e->cycleValid_&&e->pitchVoiced_&&e->voicedWeight_>.99&&beforeCorrection>.01;
        // Replace only analysis state, outside the observed processing scope.
        // A ready all-silent detector with a high silence floor makes the very
        // next real tick report analysis loss while audible input is continuous.
        dsp_lab::runtime::RollingYin loss;dsp_lab::runtime::RollingYinConfig config;
        config.sampleRate=rate;config.minHz=65.;config.maxHz=1000.;config.windowSamples=e->pitchWindow_;
        config.silenceRms=10.;config.estimateCadence=1;loss.prepare(config);
        for(std::size_t i=1;i<loss.requiredHistorySamples();++i)loss.push(0.);
        e->pitchTracker_=std::move(loss);
        const auto held=std::make_unique<decltype(e->generations_)>(e->generations_);
        const int current=e->current_,previous=e->previous_,length=e->blendLength_;
        int position=e->blendPosition_;double inputPhase=e->inputPhase_,outputPhase=e->outputPhase_;
        const double hz=e->hz_,P=std::exp2(7./12.),initialWeight=e->voicedWeight_;
        double weight=initialWeight,correlation[2],reference[2],modelGain[2];
        for(int ch=0;ch<2;++ch){const auto& state=e->channels_[std::size_t(ch)];correlation[ch]=state.correlation;reference[ch]=state.reference;modelGain[ch]=state.modelGain;}
        double audioError=0,periodicError=0,firstCorrection=0,oneMsWeight=0;
        bool invalidated=true,finite=true;const int samples=int(std::ceil(rate*.012)),oneMs=int(std::lround(rate*.001));
        allocations=deallocations=0;tracking=true;
        for(int i=0;i<samples;++i,++index){
            const float x=tone(index,rate);const double input[2]={double(x),double(.7f*x)};
            inputPhase=RealtimeEngine::wrapPhase(inputPhase+hz/rate);outputPhase=RealtimeEngine::wrapPhase(outputPhase+std::min(.45,P*hz/rate));
            const double blend=std::min(1.,double(position+1)/length);
            weight=dsp_lab::runtime::smooth(weight,0.,e->voicingCoefficient_);
            double expectedOutput[2],expectedPeriodic[2];
            for(int ch=0;ch<2;++ch){
                const double a=heldSample(*e,(*held)[std::size_t(current)],ch,inputPhase,false),b=heldSample(*e,(*held)[std::size_t(previous)],ch,inputPhase,false);
                const double source=b+(a-b)*blend;
                const double ta=heldSample(*e,(*held)[std::size_t(current)],ch,outputPhase,true),tb=heldSample(*e,(*held)[std::size_t(previous)],ch,outputPhase,true);
                const double target=tb+(ta-tb)*blend;
                correlation[ch]=dsp_lab::runtime::smooth(correlation[ch],input[ch]*source,e->gainCoefficient_);
                reference[ch]=dsp_lab::runtime::smooth(reference[ch],source*source,e->gainCoefficient_);
                if(reference[ch]>1.e-12)modelGain[ch]=std::clamp(correlation[ch]/reference[ch],0.,4.);
                expectedPeriodic[ch]=weight*modelGain[ch]*target;
                const double innovation=input[ch]-weight*modelGain[ch]*source;
                expectedOutput[ch]=float(expectedPeriodic[ch])+double(float(innovation));
            }
            tick(*e,x,c);const auto o=e->observation();const auto s=e->stems();
            if(i==0)firstCorrection=std::abs(expectedOutput[0]-input[0]);
            if(i+1==oneMs)oneMsWeight=e->voicedWeight_;
            periodicError=std::max(periodicError,std::abs(o.periodicExcitationL-expectedPeriodic[0]));
            periodicError=std::max(periodicError,std::abs(o.periodicExcitationR-expectedPeriodic[1]));
            audioError=std::max(audioError,std::abs(double(s.outputL)-float(expectedOutput[0])));
            audioError=std::max(audioError,std::abs(double(s.outputR)-float(expectedOutput[1])));
            invalidated=invalidated&&!e->cycleValid_&&!e->pitchInitialized_&&!o.modelValid&&e->generations_[std::size_t(current)].valid;
            finite=finite&&std::isfinite(s.outputL)&&std::isfinite(s.outputR);
            if(position<length)++position;
        }
        const bool envelope=std::abs(oneMsWeight/initialWeight-std::exp(-double(oneMs)/(.001*rate)))<1.e-13
            &&std::abs(e->voicedWeight_-weight)<1.e-14&&e->voicedWeight_<1.e-5;
        const bool noalloc=!allocations&&!deallocations;tracking=false;
        const bool passed=warmed&&invalidated&&finite&&safe(*e)&&envelope&&noalloc&&firstCorrection>1.e-4&&periodicError<1.e-12&&audioError<1.e-7;
        std::printf("{\"rate\":%d,\"passed\":%s,\"warmed_shifted\":%s,\"before_loss_correction\":%.17g,\"first_release_correction\":%.17g,\"max_audio_oracle_error\":%.17g,\"max_periodic_oracle_error\":%.17g,\"eligibility_revoked_tables_retained\":%s,\"elapsed_release_envelope\":%s,\"finite_safe_history\":%s,\"cpp_allocations\":%llu,\"cpp_deallocations\":%llu}",rate,passed?"true":"false",warmed?"true":"false",beforeCorrection,firstCorrection,audioError,periodicError,invalidated?"true":"false",envelope?"true":"false",finite&&safe(*e)?"true":"false",(unsigned long long)allocations,(unsigned long long)deallocations);
        return passed;
    }
    static bool natural(){
        auto e=std::make_unique<RealtimeEngine>();e->prepare(48000.f,settings());Controls c;c.pitch=7;c.formant=-5;e->reset(c);
        for(int i=0;i<6000;++i)tick(*e,tone(i,48000.),c);
        const auto oldId=e->generations_[std::size_t(e->current_)].id;
        bool sawLoss=false,eligible=false,retained=false,immediate=false,initialized=false,newNote=false;
        allocations=deallocations=0;tracking=true;
        for(int i=0;i<6000;++i){tick(*e,0,c);if(!e->pitchVoiced_){sawLoss=true;eligible=eligible||e->cycleValid_||e->pitchInitialized_;retained=retained||e->generations_[std::size_t(e->current_)].valid;}}
        const bool silent=std::abs(e->stems().outputL)<1.e-12&&e->voicedWeight_<1.e-10;
        for(int i=0;i<6000;++i){e->inputPhase_=0.;const auto updates=e->observation_.templateUpdates;tick(*e,tone(i,48000.,330.),c);if(e->pitchVoiced_){
            const auto& g=e->generations_[std::size_t(e->current_)];
            immediate=e->observation_.templateUpdates==updates+1&&e->cycleValid_&&g.valid&&g.id>oldId&&g.captureSample+1==e->clock_;
            initialized=e->hz_==e->pitchTracker_.result().frequencyHz&&e->pitchInitialized_;
            newNote=std::abs(e->hz_-330.)<4.&&g.sourceHz==e->hz_&&e->voicedWeight_<.1;break;
        }}
        const bool safeBeforeReset=safe(*e);
        e->reset(c);const bool reset=!e->cycleValid_&&!e->pitchInitialized_&&!e->generations_[0].valid&&!e->generations_[1].valid&&e->voicedWeight_==0.;
        const bool noalloc=!allocations&&!deallocations;tracking=false;
        const bool passed=sawLoss&&!eligible&&retained&&silent&&immediate&&initialized&&newNote&&reset&&noalloc&&safeBeforeReset;
        std::printf("{\"passed\":%s,\"silence_releases\":%s,\"eligibility_revoked\":%s,\"release_tables_retained\":%s,\"new_note_captured_immediately\":%s,\"pitch_initialized_from_new_estimate\":%s,\"new_330hz_note\":%s,\"reset_clears_tables\":%s,\"safe_history_before_reset\":%s,\"cpp_allocations\":%llu,\"cpp_deallocations\":%llu}",passed?"true":"false",sawLoss&&silent?"true":"false",!eligible?"true":"false",retained?"true":"false",immediate?"true":"false",initialized?"true":"false",newNote?"true":"false",reset?"true":"false",safeBeforeReset?"true":"false",(unsigned long long)allocations,(unsigned long long)deallocations);return passed;
    }
};
}
int main(){
    allocations=deallocations=0;tracking=true;void* volatile p=::operator new(32);::operator delete(p);tracking=false;
    const bool control=allocations==1&&deallocations==1;bool passed=control;
    std::printf("{\"schema\":\"voxshift-voicing-release-probe-v1\",\"allocation_positive_control\":%s,\"release\":[",control?"true":"false");
    for(int rate:{8000,44100,48000,96000,192000}){if(rate!=8000)std::putchar(',');passed=vox::RealtimeEngineTestAccess::release(rate)&&passed;}
    std::printf("],\"natural_silence_new_note\":");passed=vox::RealtimeEngineTestAccess::natural()&&passed;std::printf("}\n");return passed?0:1;
}
