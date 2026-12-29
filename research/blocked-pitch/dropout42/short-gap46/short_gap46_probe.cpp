// Source-only state-contract unit. Existing rolling/release suites remain the
// full-engine/default audio contracts; this adds no host or production branch.
#define VOXSHIFT_REALTIME_TEST_ACCESS 1
#include "mpc_plugin.h"
#include "VoxShiftRenderer.h"
#include <cmath>
#include <cstdio>
#include <limits>
#include <memory>
#include <stdexcept>

namespace vox {
struct RealtimeEngineTestAccess {
    static void require(bool ok,const char* text){if(!ok)throw std::runtime_error(text);}
    static RealtimePitchGuidance packet(const RealtimeEngine& e,bool voiced,bool confirmed,double hz=220.){
        RealtimePitchGuidance p;
        p.valid=true;p.sampleIndex=e.clock_;p.resetEpoch=e.resetEpoch_;p.sampleRate=e.rate_;
        p.sourceHz=hz;p.capture.intervalSamples=e.captureIntervalSamples_;p.capture.blendSamples=1;
        p.inputPhase=RealtimeEngine::wrapPhase(e.inputPhase_+hz/e.rate_);
        p.outputPhase=RealtimeEngine::wrapPhase(e.outputPhase_+hz/e.rate_);
        p.estimate.ready=p.estimate.updated=true;p.estimate.voiced=voiced;
        p.estimate.frequencyHz=voiced?hz:0.;p.estimate.confidence=voiced?.99:0.;
        p.observation.voiced=voiced;p.observation.pitchConfirmedAvailable=voiced&&confirmed;
        p.observation.pitchProvisional=voiced&&!confirmed;
        p.observation.pitchSource=!voiced?VoicePitchSource::none:
            (confirmed?VoicePitchSource::fullRangeYin:VoicePitchSource::crossingProvisional);
        return p;
    }
    static void tick(RealtimeEngine& e,bool voiced,bool confirmed,double hz=220.){
        const auto p=packet(e,voiced,confirmed,hz);Controls c;float l=0,r=0;
        e.tick(0.f,0.f,l,r,c,&p);
        require(e.guidanceUsed(),"Unit must use current injected evidence");
        require(std::isfinite(l)&&std::isfinite(r),"Finite state-control output");
    }
    static void arm(RealtimeEngine& e){
        tick(e,true,true);
        require(e.renderEligible_&&e.pitchInitialized_&&e.pitchSmootherReentryArmed_,"Eligible sample arms smoother only");
        require(e.pitchSmootherReentryGapSamples_==0,"Eligible sample resets closed-sample count");
    }
    static unsigned controls(int rate){
        auto e=std::make_unique<RealtimeEngine>();auto s=voxshift_detail::rollingSettings();
        require(s.pitchSmootherReentryMaxGapMs==5.,"Isolated Renderer opts in at5ms");
        e->prepare(float(rate),s);Controls c;e->reset(c);
        const auto limit=std::uint64_t(std::ceil(rate*.005));
        require(e->pitchSmootherReentryMaxGapSamples_==limit,"Prepare quantizes source-clock bound once");
        require(!e->pitchInitialized_&&!e->pitchSmootherReentryArmed_&&e->pitchSmootherReentryGapSamples_==0,
                "Reset cannot arm or retain cold smoother");
        unsigned checks=3;
        // A voiced low estimate can initialize inside the old pitch-update
        // branch, but must be disarmed/cleared again by the still-closed gate.
        tick(*e,true,true,90.);
        require(!e->renderEligible_&&!e->pitchInitialized_&&!e->pitchSmootherReentryArmed_,"Cold low note cannot arm retention");
        ++checks;
        e->reset(c);arm(*e);
        // Exercise the unvoiced AND closed-gate clear sites on the same tick.
        e->cycleValid_=e->canonicalValid_=true;e->voicedWeight_=.75;
        tick(*e,false,false);
        require(e->pitchInitialized_&&e->pitchSmootherReentryArmed_&&e->pitchSmootherReentryGapSamples_==1,
                "Both loss sites preserve only armed short-gap smoother; count once");
        require(!e->cycleValid_&&!e->canonicalValid_&&!e->renderEligible_&&!e->renderConfirmed_,
                "No model/gate/confirmed evidence is retained");
        require(e->voicedWeight_>0.&&e->voicedWeight_<.75,"Original release still runs");
        checks+=3;
        // The gap counter is CLOSED samples. If k samples are closed, the
        // earliest next re-entry is k+1 intervals after the prior eligible
        // sample. Reserve that interval in the retention predicate.
        e->reset(c);arm(*e);
        for(std::uint64_t n=0;n<limit-2;++n){tick(*e,true,false);require(e->pitchInitialized_,"All strictly short gate-only gaps retain initialization");}
        require(e->pitchSmootherReentryGapSamples_==limit-2,"Gate-only losses count each sample");
        require((limit-1)*1000./rate<5.,"Last retained eligible-to-reentry interval is strictly below5ms");
        tick(*e,true,true,330.);
        require(e->pitchInitialized_&&e->pitchSmootherReentryArmed_&&e->pitchSmootherReentryGapSamples_==0,
                "Short-gap eligible return resets only bookkeeping");
        checks+=3;
        e->reset(c);arm(*e);
        for(std::uint64_t n=0;n<limit-1;++n)tick(*e,false,false);
        require(!e->pitchInitialized_&&!e->pitchSmootherReentryArmed_,"Expire before earliest return reaches5ms");
        for(std::uint64_t n=0;n<limit+2;++n)tick(*e,false,false);
        require(e->pitchSmootherReentryGapSamples_==limit&&!e->pitchInitialized_,"Long loss count saturates, initialization remains cleared");
        e->reset(c);require(!e->pitchInitialized_&&!e->pitchSmootherReentryArmed_&&e->pitchSmootherReentryGapSamples_==0,
                           "Explicit reset clears every retained-state clock");
        checks+=3;
        // Default0 must keep the old immediate clear at both sites.
        s.pitchSmootherReentryMaxGapMs=0.;e->prepare(float(rate),s);e->reset(c);
        tick(*e,true,true);require(e->pitchInitialized_,"Ordinary first eligible estimate initializes");
        tick(*e,false,false);require(!e->pitchInitialized_&&!e->cycleValid_&&!e->canonicalValid_,"Default0 unvoiced loss retains literal old clear");
        e->reset(c);tick(*e,true,true);tick(*e,true,false);
        require(!e->pitchInitialized_&&!e->renderEligible_,"Default0 gate-only loss retains literal old clear");
        return checks+3;
    }
    static unsigned invalid(){
        auto e=std::make_unique<RealtimeEngine>();unsigned count=0;
        require(RealtimeSettings{}.pitchSmootherReentryMaxGapMs==0.,"Public setup default remains zero");++count;
        for(double value:{-1.,5.00001,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}){
            auto s=voxshift_detail::rollingSettings();s.pitchSmootherReentryMaxGapMs=value;bool rejected=false;
            try{e->prepare(44100.f,s);}catch(const std::invalid_argument&){rejected=true;}
            require(rejected,"Invalid gap setup rejected");++count;
        }
        for(int policy=0;policy<4;++policy){
            auto s=voxshift_detail::rollingSettings();
            if(policy==0)s.adaptivePitchAnalysis=false;
            if(policy==1)s.initializePitchFromFirstEstimate=false;
            if(policy==2)s.invalidateModelOnUnvoiced=false;
            if(policy==3)s.minimumRenderPitchHz=0.;
            bool rejected=false;try{e->prepare(44100.f,s);}catch(const std::invalid_argument&){rejected=true;}
            require(rejected,"Gap retention requires its explicit adaptive gated initialization policy");++count;
        }
        return count;
    }
};
}

int main(){
    try{
        unsigned checks=vox::RealtimeEngineTestAccess::invalid();
        for(int rate:{8000,44100,48000,96000,192000})checks+=vox::RealtimeEngineTestAccess::controls(rate);
        std::printf("{\"schema\":\"voxshift-short-gap46-state-controls-v1\",\"checks\":%u,\"passed\":true,"
                    "\"scope\":\"Current-guidance-injected state contracts only; guidance overrides sourceHz, so this unit does not prove the natural smoother trajectory or audio quality.\","
                    "\"audio_retained\":false,\"timed\":false,\"device_action\":false}\n",checks);
        return 0;
    }catch(const std::exception& error){std::fprintf(stderr,"short_gap46: %s\n",error.what());return 2;}
}
