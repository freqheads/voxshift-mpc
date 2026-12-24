// Actual-engine opt-in setup policy checks; no CPU timing or audio fixtures.
#include <LowLatencyVoiceEngine.h>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <memory>
#include <new>
#include <stdexcept>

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
    static float tone(int i){const double p=2.*3.14159265358979323846*110.*i/48000.;return float(.15*std::sin(p)+.07*std::sin(2.*p)+.03*std::sin(3.*p));}
    static void tick(RealtimeEngine& e,float x,const Controls& c){float l=0,r=0;e.tick(x,.7f*x,l,r,c);}
    static bool invalid(){
        auto e=std::make_unique<RealtimeEngine>();e->prepare(48000.f);
        const auto oldRate=e->rate_,oldGain=e->gainCoefficient_;
        const double bad[]={-1.,5.00001,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()};
        int rejected=0;bool unchanged=true;
        for(double x:bad){RealtimeSettings s;s.maxCaptureIntervalMs=x;try{e->prepare(44100.f,s);}catch(const std::invalid_argument&){++rejected;}unchanged=unchanged&&e->rate_==oldRate&&e->gainCoefficient_==oldGain;}
        const double badGain[]={0.,-1.,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()};
        for(double x:badGain){RealtimeSettings s;s.modelGainTimeSeconds=x;try{e->prepare(44100.f,s);}catch(const std::invalid_argument&){++rejected;}unchanged=unchanged&&e->rate_==oldRate&&e->gainCoefficient_==oldGain;}
        for(float x:{std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()})try{e->prepare(x);}catch(const std::invalid_argument&){++rejected;}
        std::printf("\"invalid_rejected\":%d,\"invalid_preserves_prepared_state\":%s,",rejected,unchanged?"true":"false");
        return rejected==10&&unchanged;
    }
    static bool setup(){
        auto e=std::make_unique<RealtimeEngine>();RealtimeSettings s;s.maxCaptureIntervalMs=5.;s.modelGainTimeSeconds=.002;s.initializePitchFromFirstEstimate=true;s.invalidateModelOnUnvoiced=true;
        e->prepare(44100.f,s);s.maxCaptureIntervalMs=0;s.modelGainTimeSeconds=.1;s.initializePitchFromFirstEstimate=false;s.invalidateModelOnUnvoiced=false;
        const bool frozen=e->captureIntervalSamples_==220&&e->settings_.maxCaptureIntervalMs==5.&&e->settings_.modelGainTimeSeconds==.002&&e->settings_.initializePitchFromFirstEstimate&&e->settings_.invalidateModelOnUnvoiced;
        const bool gain=e->gainCoefficient_==1.-std::exp(-1./(.002*44100.));
        bool quantized=true;for(float rate:{8000.f,44100.f,48000.f,96000.f,192000.f}){s.maxCaptureIntervalMs=5.;e->prepare(rate,s);quantized=quantized&&e->captureIntervalSamples_==std::uint64_t(std::floor(double(rate)*.005));}
        s.maxCaptureIntervalMs=1.e-12;e->prepare(8000.f,s);quantized=quantized&&e->captureIntervalSamples_==1;
        e->prepare(48000.f);const bool defaults=e->captureIntervalSamples_==0&&e->gainCoefficient_==1.-std::exp(-1./(.00015*48000.))&&!e->settings_.initializePitchFromFirstEstimate&&!e->settings_.invalidateModelOnUnvoiced;
        std::printf("\"settings_frozen\":%s,\"gain_coefficient_selected\":%s,\"capture_quantization\":%s,\"defaults\":%s,",frozen?"true":"false",gain?"true":"false",quantized?"true":"false",defaults?"true":"false");return frozen&&gain&&quantized&&defaults;
    }
    static bool firstPitch(){
        auto a=std::make_unique<RealtimeEngine>(),b=std::make_unique<RealtimeEngine>();a->prepare(48000.f);RealtimeSettings s;s.initializePitchFromFirstEstimate=true;b->prepare(48000.f,s);Controls c;c.pitch=7;c.formant=-5;
        bool found=false,exact=false,different=false;double estimate=0,legacy=0,initialized=0;
        allocations=deallocations=0;tracking=true;a->reset(c);b->reset(c);
        for(int i=0;i<3000&&!found;++i){tick(*a,tone(i),c);tick(*b,tone(i),c);if(b->pitchVoiced_){found=true;estimate=b->pitchTracker_.result().frequencyHz;legacy=a->hz_;initialized=b->hz_;exact=initialized==estimate;different=std::abs(legacy-initialized)>1.;}}
        const bool noalloc=allocations==0&&deallocations==0;tracking=false;
        b->reset(c);const bool reset=!b->pitchInitialized_&&b->hz_==220.;
        std::printf("\"first_pitch_estimate_hz\":%.17g,\"first_pitch_default_hz\":%.17g,\"first_pitch_initialized_hz\":%.17g,\"first_pitch_exact\":%s,\"first_pitch_changes\":%s,\"reset_rearms_first_pitch\":%s,\"first_pitch_no_allocations\":%s,",estimate,legacy,initialized,exact?"true":"false",different?"true":"false",reset?"true":"false",noalloc?"true":"false");return found&&exact&&different&&reset&&noalloc;
    }
    static bool capture(){
        auto a=std::make_unique<RealtimeEngine>(),b=std::make_unique<RealtimeEngine>();RealtimeSettings s;s.initializePitchFromFirstEstimate=true;a->prepare(48000.f,s);s.maxCaptureIntervalMs=2.;b->prepare(48000.f,s);Controls c;c.pitch=7;c.formant=-5;a->reset(c);b->reset(c);
        std::uint64_t lastA=0,lastB=0,maxA=0,maxB=0,offCrossing=0;allocations=deallocations=0;tracking=true;
        for(int i=0;i<6500;++i){const auto oldA=a->observation_.templateUpdates,oldB=b->observation_.templateUpdates;const bool crossingB=b->inputPhase_+b->hz_/b->rate_>=1.;tick(*a,tone(i),c);tick(*b,tone(i),c);if(a->observation_.templateUpdates!=oldA){if(lastA)maxA=std::max(maxA,a->lastCapture_-lastA);lastA=a->lastCapture_;}if(b->observation_.templateUpdates!=oldB){if(lastB){maxB=std::max(maxB,b->lastCapture_-lastB);if(!crossingB)++offCrossing;}lastB=b->lastCapture_;}}
        const bool noalloc=allocations==0&&deallocations==0;tracking=false;const bool bounded=maxB>0&&maxB<=96&&maxA>96&&offCrossing>0;
        const bool causal=!b->observation_.futureReadAttempts&&!b->observation_.staleReadAttempts&&!b->observation_.filterFailures;
        std::printf("\"default_max_capture_gap_samples\":%llu,\"configured_max_capture_gap_samples\":%llu,\"off_crossing_captures\":%llu,\"capture_deadline_bounded\":%s,\"capture_causal\":%s,\"capture_no_allocations\":%s,",(unsigned long long)maxA,(unsigned long long)maxB,(unsigned long long)offCrossing,bounded?"true":"false",causal?"true":"false",noalloc?"true":"false");return bounded&&causal&&noalloc;
    }
    static bool reacquisition(){
        auto a=std::make_unique<RealtimeEngine>(),b=std::make_unique<RealtimeEngine>();RealtimeSettings s;s.initializePitchFromFirstEstimate=true;a->prepare(48000.f,s);s.invalidateModelOnUnvoiced=true;b->prepare(48000.f,s);Controls c;c.pitch=7;c.formant=-5;a->reset(c);b->reset(c);
        for(int i=0;i<4000;++i){tick(*a,tone(i),c);tick(*b,tone(i),c);}
        bool unvoiced=false,invalid=false,reacquired=false,immediate=false,defaultWaits=false,firstRearmed=false;allocations=deallocations=0;tracking=true;
        for(int i=0;i<3000&&!unvoiced;++i){a->inputPhase_=b->inputPhase_=0.;tick(*a,0,c);tick(*b,0,c);if(!b->pitchVoiced_){unvoiced=true;invalid=!b->cycleValid_&&b->generations_[std::size_t(b->current_)].valid&&!b->pitchInitialized_;}}
        for(int i=0;i<3000&&!reacquired;++i){a->inputPhase_=b->inputPhase_=0.;const auto countA=a->observation_.templateUpdates,countB=b->observation_.templateUpdates;tick(*a,tone(i),c);tick(*b,tone(i),c);if(b->pitchVoiced_){reacquired=true;immediate=b->observation_.templateUpdates==countB+1&&b->cycleValid_;defaultWaits=a->observation_.templateUpdates==countA;firstRearmed=b->hz_==b->pitchTracker_.result().frequencyHz;}}
        const bool noalloc=allocations==0&&deallocations==0;tracking=false;
        std::printf("\"unvoiced_invalidates_eligibility_retains_release_tables\":%s,\"reacquisition_captures_immediately\":%s,\"default_reacquisition_waits_for_crossing\":%s,\"reacquisition_initializes_pitch\":%s,\"reacquisition_no_allocations\":%s",invalid?"true":"false",immediate?"true":"false",defaultWaits?"true":"false",firstRearmed?"true":"false",noalloc?"true":"false");return unvoiced&&reacquired&&invalid&&immediate&&defaultWaits&&firstRearmed&&noalloc;
    }
};
}
int main(){
    allocations=deallocations=0;tracking=true;void* volatile p=::operator new(32);::operator delete(p);tracking=false;const bool positive=allocations==1&&deallocations==1;
    std::printf("{\"schema\":\"voxshift-realtime-settings-probe-v1\",\"allocation_positive_control\":%s,",positive?"true":"false");
    bool ok=positive;ok=vox::RealtimeEngineTestAccess::invalid()&&ok;ok=vox::RealtimeEngineTestAccess::setup()&&ok;ok=vox::RealtimeEngineTestAccess::firstPitch()&&ok;ok=vox::RealtimeEngineTestAccess::capture()&&ok;ok=vox::RealtimeEngineTestAccess::reacquisition()&&ok;std::puts("}");return ok?0:1;
}
