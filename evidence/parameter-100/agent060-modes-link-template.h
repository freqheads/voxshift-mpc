// Original VoxShift research DSP. SPDX-License-Identifier: MIT
// C010-r5: independent mode clocks and bounded Link; physical pulse amplitude A=1.
#pragma once
#include "LegacyEngine.h"
#include <cstring>
#include <limits>

#ifndef P100_OBSERVER_EXPORT
#define P100_OBSERVER_EXPORT 1
#endif

namespace vox {
// Private observation ABI v3, preserving the exact v2 prefix. Query
// only while processing is suspended; there is deliberately no audio lock.
struct P100Observation {
    std::uint32_t version=3, bytes=sizeof(P100Observation);
    std::uint64_t samples=0, sourceTicks=0, counterOverflowResets=0;
    std::uint64_t analysisCrossings[2]{}, synthesisCrossings[2]{}, seeds[2]{};
    std::uint64_t grainContributions[2]{}, qualifiedSamples[2]{}, fallbackSamples[2]{};
    std::uint64_t acquisitionSamples[2]{}, unvoicedSamples[2]{}, unsupportedSamples[2]{};
    std::uint64_t lowWeightSamples[2]{}, divisionGuards[2]{}, staleReads[2]{};
    std::uint64_t futureReads[2]{}, negativePrehistoryReads[2]{}, capacityFailures[2]{};
    std::uint64_t anchorAgeFailures[2]{}, invalidRateSamples=0, generationMismatches[2]{};
    std::uint64_t sourceTimeDiscontinuities=0;
    std::uint32_t activeGrains[2]{}, maximumGrains[2]{}, historySamples=32768;
    std::int64_t inputClock=0, sourceClock=0, minimumRead=std::numeric_limits<std::int64_t>::max(), maximumRead=std::numeric_limits<std::int64_t>::min();
    double rate=48000, delay=2048, halfSupport=0, maximumAnchorAge=0;
    double minimumQualifiedWeight[2]{1.e30,1.e30}, maximumWeight[2]{};
    double latestP=1, latestF=1, latestAnalysisHz[2]{}, latestAnchorAge[2]{};
    double maximumKernelAbsOffset=0, maximumReadExcursion=0;
    // Appended v2 fields; halfSupport above is the maximum possible support.
    std::uint64_t finalizedGrains[2]{}, pendingGrainVisits[2]{};
    std::uint64_t lateFinalizations[2]{}, supportBoundFailures[2]{};
    std::uint32_t pendingGrains[2]{};
    double minimumFinalSupport[2]{1.e30,1.e30}, maximumFinalSupport[2]{};
    double maximumSynthesisGap[2]{}, minimumFinalizationLead[2]{1.e30,1.e30};
    // v3: zero Hann support is a valid pulse-train sample, never fallback.
    std::uint64_t pulseZeroSamples[2]{}, safetyZeroSamples[2]{}, readRequests[2]{};
    std::uint64_t expiredGrainsRemoved[2]{}, obsoleteGenerationGrainsRemoved[2]{};
    std::uint64_t unsupportedFrequencySamples[2]{}, missingEpochBirths[2]{};
    double minimumPulseGain[2]{1.e30,1.e30}, maximumPulseGain[2]{};
    double maximumAbsPulseOutput[2]{};
};

class Engine {
    static constexpr int History=32768, GrainCapacity=1024, EpochCapacity=512;
    // Accepted tracker estimates only; true-audio target evidence stays 65..1000 Hz.
    static constexpr double MinimumHz=60., MaximumHz=1100.;
    static constexpr double QuantizeMargin=1.029302236643492;
    static constexpr double RobotHz=261.6255653005986347; // A440 MIDI 60
    static constexpr double MinimumQuantizeP=.5/QuantizeMargin,MaximumQuantizeP=2*QuantizeMargin;
    static constexpr double MinimumRobotP=RobotHz*.5/MaximumHz,MaximumRobotP=RobotHz*2/MinimumHz;
    // Integer+fraction timestamps retain local precision after long uptimes.
    struct Stamp { std::int64_t whole=0; double fraction=0; };
    struct Epoch { Stamp at{}; double period=0; std::uint64_t generation=0; };
    struct Grain { Stamp center{},anchor{}; double period=0,P=1,F=1,S=1,pulseGain=1; std::uint64_t generation=0; };
    struct ClockState {
        std::array<Epoch,EpochCapacity> epochs{};
        std::array<Grain,GrainCapacity> grains{};
        int epochHead=0,epochCount=0,grainHead=0,grainCount=0;
        double analysisPhase=0,synthesisPhase=0;
        double quantInputHz=0,quantTargetHz=0;
        std::uint64_t generation=0;
        bool active=false;
    };
    LegacyEngine legacy_;
    std::array<Tracker,2> trackers_{};
    std::array<ClockState,2> clocks_{};
    std::array<std::array<float,History>,2> history_{},fallbackHistory_{};
    std::array<std::array<std::uint64_t,History>,2> generations_{};
    std::array<float,2> dcX_{},dcY_{};
    std::int64_t clock_=0,previousSourceClock_=-1;
    double sr_=48000,S_=2*48000./60.,anchorAgeBound_=48000./60.+1;
    int delay_=2048;
    float coef_=0.01f,dcCoef_=0.999f,pitch_=0,formant_=0,drive_=0,mix_=1,gain_=1,bypass_=0;
    bool validRate_=true;
    P100Observation observation_{};

    static double distance(std::int64_t t,const Stamp& stamp){
        return static_cast<double>(t-stamp.whole)-stamp.fraction;
    }
    static double difference(const Stamp& a,const Stamp& b){
        return static_cast<double>(a.whole-b.whole)+(a.fraction-b.fraction);
    }
    static Stamp crossing(std::int64_t n,double residual,double increment){
        const double offset=-residual/increment;
        const auto whole=static_cast<std::int64_t>(std::floor(offset));
        return {n+whole,offset-static_cast<double>(whole)};
    }
    static float saturate(float x,float amount){
        const float bias=.12f*amount,v=x*(1+amount*24)+bias;
        const float clipped=(v/(1+std::fabs(v))-bias/(1+bias))/(1+amount*2);
        return x+(clipped-x)*amount;
    }
    void addEpoch(int ch,Stamp at,double period){
        auto& s=clocks_[ch];
        s.epochs[s.epochHead]={at,period,s.generation};
        s.epochHead=(s.epochHead+1)%EpochCapacity;
        s.epochCount=std::min(s.epochCount+1,EpochCapacity);
    }
    void prune(int ch,std::int64_t t){
        auto& s=clocks_[ch];
        // Compact every expired support. Different birth periods can make
        // right edges nonmonotonic. New input generations must not blindly
        // flush older grains still needed by the delayed source clock.
        const int oldest=(s.grainHead+GrainCapacity-s.grainCount)%GrainCapacity;
        int retained=0;
        for(int j=0;j<s.grainCount;++j){
            const auto grain=s.grains[(oldest+j)%GrainCapacity];
            if(distance(t,grain.center)>=grain.S){
                ++observation_.expiredGrainsRemoved[ch];
                if(grain.generation!=s.generation)++observation_.obsoleteGenerationGrainsRemoved[ch];
                continue;
            }
            s.grains[(oldest+retained)%GrainCapacity]=grain;++retained;
        }
        s.grainCount=retained;s.grainHead=(oldest+retained)%GrainCapacity;
    }
    void addGrain(int ch,Stamp center,double P,double F){
        auto& s=clocks_[ch];
        const Epoch* anchor=nullptr;
        for(int j=0;j<s.epochCount;++j){
            const auto& e=s.epochs[(s.epochHead+EpochCapacity-1-j)%EpochCapacity];
            if(e.generation==s.generation&&difference(center,e.at)>=-1.e-10){anchor=&e;break;}
        }
        if(!anchor){++observation_.missingEpochBirths[ch];return;}
        const double age=difference(center,anchor->at);
        observation_.latestAnchorAge[ch]=age;
        observation_.maximumAnchorAge=std::max(observation_.maximumAnchorAge,age);
        if(age< -1.e-9||age>anchorAgeBound_){++observation_.anchorAgeFailures[ch];return;}
        if(s.grainCount==GrainCapacity){++observation_.capacityFailures[ch];return;}
        // T/F is an immutable localized source window, never extended to
        // cover a synthesis gap. A=1 preserves physical per-pulse amplitude;
        // coherent area, overlap peaks and output RMS may vary.
        const double support=anchor->period/F,pulseGain=1.0;
        if(!std::isfinite(support)||support<=0||support>S_+1.e-9||
           !std::isfinite(pulseGain)||pulseGain<=0){
            ++observation_.supportBoundFailures[ch];return;
        }
        s.grains[s.grainHead]={center,anchor->at,anchor->period,P,F,support,pulseGain,s.generation};
        ++observation_.finalizedGrains[ch];
        observation_.minimumFinalSupport[ch]=std::min(observation_.minimumFinalSupport[ch],support);
        observation_.maximumFinalSupport[ch]=std::max(observation_.maximumFinalSupport[ch],support);
        observation_.minimumPulseGain[ch]=std::min(observation_.minimumPulseGain[ch],pulseGain);
        observation_.maximumPulseGain[ch]=std::max(observation_.maximumPulseGain[ch],pulseGain);
        s.grainHead=(s.grainHead+1)%GrainCapacity;++s.grainCount;
        observation_.maximumGrains[ch]=std::max(observation_.maximumGrains[ch],static_cast<std::uint32_t>(s.grainCount));
    }
    double modePitchRatio(int ch,int mode,double hz,double nominalP){
        if(mode==0)return nominalP;
        auto& s=clocks_[ch];
        if(mode==1){
            // Tracker Hz is piecewise constant. Recompute only when its actual
            // value changes, retaining the cache across mode/Link/voicing edges.
            // ClockState{} clears both cache fields on the existing full reset.
            if(s.quantInputHz!=hz){
                const double midi=69.+12.*std::log2(hz/440.);
                s.quantTargetHz=440.*std::pow(2.,(std::round(midi)-69.)/12.);
                s.quantInputHz=hz;
            }
            return nominalP*s.quantTargetHz/hz;
        }
        return nominalP*RobotHz/hz;
    }
    void advanceClocks(int ch,bool active,double P,double F){
        auto& s=clocks_[ch];
        const double hz=static_cast<double>(trackers_[ch].hz);
        observation_.latestAnalysisHz[ch]=std::isfinite(hz)?hz:0;
        if(!active){s.active=false;return;}
        if(!s.active){
            ++s.generation;if(!s.generation)++s.generation;
            s.analysisPhase=s.synthesisPhase=0;s.epochCount=0;s.epochHead=0;
            s.active=true;++observation_.seeds[ch];
            addEpoch(ch,{clock_,0},sr_/hz);addGrain(ch,{clock_,0},P,F);
            return;
        }
        const double increment=hz/sr_,synthesisIncrement=P*increment;
        s.analysisPhase+=increment;s.synthesisPhase+=synthesisIncrement;
        // All three modes: synthesis increment <= .283059 (8 kHz, 2264.465 Hz).
        if(s.analysisPhase>=1){
            s.analysisPhase-=1;++observation_.analysisCrossings[ch];
            addEpoch(ch,crossing(clock_,s.analysisPhase,increment),sr_/hz);
        }
        if(s.synthesisPhase>=1){
            s.synthesisPhase-=1;++observation_.synthesisCrossings[ch];
            addGrain(ch,crossing(clock_,s.synthesisPhase,synthesisIncrement),P,F);
        }
    }
    bool interpolate(int ch,const Grain& grain,double u,float& value){
        const double offset=grain.anchor.fraction+grain.F*u;
        const auto whole=static_cast<std::int64_t>(std::floor(offset));
        const std::int64_t i=grain.anchor.whole+whole;
        const float f=static_cast<float>(offset-static_cast<double>(whole));
        const auto oldest=clock_-History+1;
        ++observation_.readRequests[ch];
        observation_.minimumRead=std::min(observation_.minimumRead,i-1);
        observation_.maximumRead=std::max(observation_.maximumRead,i+2);
        observation_.maximumReadExcursion=std::max(observation_.maximumReadExcursion,
            std::fabs(difference(grain.anchor,grain.center)+(grain.F-1)*u));
        if(i+2>clock_){++observation_.futureReads[ch];return false;}
        if(i-1>=0&&i-1<oldest){++observation_.staleReads[ch];return false;}
        float samples[4]{};
        for(int j=0;j<4;++j){
            const auto at=i-1+j;
            if(at<0){++observation_.negativePrehistoryReads[ch];continue;}
            if(at<oldest){++observation_.staleReads[ch];return false;}
            samples[j]=history_[ch][static_cast<std::size_t>(at)%History];
        }
        const float a=samples[0],b=samples[1],c=samples[2],d=samples[3];
        value=b+.5f*f*(c-a+f*(2*a-5*b+4*c-d+f*(3*(b-c)+d-a)));
        return true;
    }
    bool grainSample(int ch,std::int64_t t,std::uint64_t generation,float& out){
        auto& s=clocks_[ch];
        double sum=0,W=0;bool invalid=false;
        for(int j=0;j<s.grainCount;++j){
            const auto& grain=s.grains[(s.grainHead+GrainCapacity-s.grainCount+j)%GrainCapacity];
            const double u=distance(t,grain.center);
            if(std::fabs(u)>=grain.S)continue;
            if(grain.generation!=generation){++observation_.generationMismatches[ch];continue;}
            const double w=.5*(1+std::cos(static_cast<double>(pi)*u/grain.S));
            float value=0;
            if(!interpolate(ch,grain,u,value)){invalid=true;continue;}
            W+=w;sum+=grain.pulseGain*w*value;++observation_.grainContributions[ch];
            observation_.maximumKernelAbsOffset=std::max(observation_.maximumKernelAbsOffset,std::fabs(u));
        }
        observation_.maximumWeight[ch]=std::max(observation_.maximumWeight[ch],W);
        // A gap between localized grains is the intended pulse family. It
        // remains a qualified zero sample, with no fallback or division by W.
        observation_.minimumQualifiedWeight[ch]=std::min(observation_.minimumQualifiedWeight[ch],W);
        if(invalid){++observation_.safetyZeroSamples[ch];out=0;return false;}
        if(W<=1.e-12)++observation_.pulseZeroSamples[ch];
        out=static_cast<float>(sum);
        observation_.maximumAbsPulseOutput[ch]=std::max(observation_.maximumAbsPulseOutput[ch],std::fabs(sum));
        return true;
    }
public:
    int latency()const{return delay_;}
    P100Observation observation()const{
        auto result=observation_;result.inputClock=clock_;result.sourceClock=clock_-delay_;
        if(!result.readRequests[0]&&!result.readRequests[1])result.minimumRead=result.maximumRead=0;
        for(int ch=0;ch<2;++ch)result.activeGrains[ch]=static_cast<std::uint32_t>(clocks_[ch].grainCount);
        return result;
    }
    void prepare(float sr){
        validRate_=std::isfinite(sr)&&sr>=8000&&sr<=192000;
        sr_=validRate_?sr:48000.;
        delay_=std::max(N,static_cast<int>(std::ceil(2048*sr_/48000.)));
        // Estimate margin 60..1100 Hz: Tmax=sr/60, S<=2*Tmax,
        // |q-t|<=2*Tmax+1. D>=2*Tmax+1+4 over 8..192 kHz;
        // 32768 history covers D+2*Tmax+1+4 plus its inclusive oldest slot.
        // Persistent-generation queue bounds use synthesis Hz<=1100*2*2^(1/24);
        // arbitrarily fast generation toggles retain the original capacity risk.
        S_=2*sr_/MinimumHz;anchorAgeBound_=sr_/MinimumHz+1;
        coef_=1-std::exp(-1/(.01f*static_cast<float>(sr_)));
        dcCoef_=std::exp(-2*pi*10/static_cast<float>(sr_));
        legacy_.prepare(static_cast<float>(sr_));
        for(auto& tracker:trackers_)tracker.prepare(static_cast<float>(sr_));
        reset();
    }
    void reset(const Controls& c=Controls{}){
        auto fallback=c;fallback.drive=0;fallback.mix=1;fallback.gain=1;fallback.bypass=false;
        legacy_.reset(fallback);
        for(auto& tracker:trackers_)tracker.reset();
        for(auto& h:history_)h.fill(0);for(auto& h:fallbackHistory_)h.fill(0);
        for(auto& h:generations_)h.fill(0);for(auto& s:clocks_)s=ClockState{};
        dcX_.fill(0);dcY_.fill(0);clock_=0;previousSourceClock_=-delay_-1;
        pitch_=c.pitch;formant_=c.formant+(c.link?c.pitch:0);
        drive_=c.drive;mix_=c.mix;gain_=c.gain;bypass_=c.bypass?1:0;
        observation_=P100Observation{};observation_.rate=sr_;observation_.delay=delay_;observation_.halfSupport=S_;
    }
    float trackedHz()const{return legacy_.trackedHz();}
    bool voiced()const{return legacy_.voiced();}
    void tick(float left,float right,float& outL,float& outR,const Controls& c){
        // A full reset before signed-counter overflow is the explicit uptime
        // policy. At 192 kHz this is over 1.5 million years after prepare.
        if(clock_>=std::numeric_limits<std::int64_t>::max()-History*4){reset(c);++observation_.counterOverflowResets;}
        left=std::isfinite(left)?bound(left,-8,8):0;right=std::isfinite(right)?bound(right,-8,8):0;
        const float input[2]={left,right};
        const auto t=clock_-delay_;
        if(t!=previousSourceClock_+1)++observation_.sourceTimeDiscontinuities;
        previousSourceClock_=t;++observation_.sourceTicks;++observation_.samples;
        pitch_+=coef_*(c.pitch-pitch_);
        formant_+=coef_*((c.formant+(c.link?pitch_:0))-formant_);
        drive_+=coef_*(c.drive-drive_);mix_+=coef_*(c.mix-mix_);gain_+=coef_*(c.gain-gain_);
        bypass_+=coef_*((c.bypass?1.f:0.f)-bypass_);
        const double nominalP=std::pow(2.,static_cast<double>(pitch_)/12.),F=std::pow(2.,static_cast<double>(formant_)/12.);
        // ABI3 latestP retains the nominal Pitch ratio; each channel's birth P
        // includes its own accepted tracker Hz and selected mode law.
        observation_.latestP=nominalP;observation_.latestF=F;
        const bool modeSupported=c.mode>=0&&c.mode<=2;
        // Link uses the existing smoothed nominal Pitch contribution to F.
        // Combined effective F outside [.5,2] explicitly selects aligned STFT;
        // it is never clamped. Qualified mode/Link changes do not reset clocks.
        const bool supported=validRate_&&modeSupported&&nominalP>=.5&&nominalP<=2&&F>=.5&&F<=2;
        if(!validRate_)++observation_.invalidRateSamples;
        for(int ch=0;ch<2;++ch){
            history_[ch][static_cast<std::size_t>(clock_)%History]=input[ch];
            trackers_[ch].push(input[ch]);prune(ch,t);
            const double hz=static_cast<double>(trackers_[ch].hz);
            const bool frequencySupported=std::isfinite(hz)&&hz>=MinimumHz&&hz<=MaximumHz;
            const double P=frequencySupported&&modeSupported?modePitchRatio(ch,c.mode,hz,nominalP):nominalP;
            const double minimumP=c.mode==1?MinimumQuantizeP:(c.mode==2?MinimumRobotP:.5);
            const double maximumP=c.mode==1?MaximumQuantizeP:(c.mode==2?MaximumRobotP:2.);
            // Only ratio arithmetic gets a roundoff guard; effective F has
            // strict bounds. No nominal [.5,2] clamp is applied to mode P.
            const bool ratioSupported=std::isfinite(P)&&P>=minimumP-1.e-12&&P<=maximumP+1.e-12;
            const bool active=supported&&ratioSupported&&trackers_[ch].voiced&&frequencySupported;
            advanceClocks(ch,active,P,F);
            generations_[ch][static_cast<std::size_t>(clock_)%History]=active?clocks_[ch].generation:0;
            if(!supported||!ratioSupported||(trackers_[ch].voiced&&!frequencySupported))++observation_.unsupportedSamples[ch];
            else if(!trackers_[ch].voiced)++observation_.unvoicedSamples[ch];
            if(trackers_[ch].voiced&&!frequencySupported)++observation_.unsupportedFrequencySamples[ch];
        }
        auto fallback=c;fallback.drive=0;fallback.mix=1;fallback.gain=1;fallback.bypass=false;
        float fallbackL=0,fallbackR=0;legacy_.tick(left,right,fallbackL,fallbackR,fallback);
        const float fallbackNow[2]={fallbackL,fallbackR};float output[2]{};
        for(int ch=0;ch<2;++ch){
            fallbackHistory_[ch][static_cast<std::size_t>(clock_)%History]=fallbackNow[ch];
            const auto fallbackAt=clock_-(delay_-N);
            const float fallbackWet=fallbackAt<0?0:fallbackHistory_[ch][static_cast<std::size_t>(fallbackAt)%History];
            const float dry=t<0?0:history_[ch][static_cast<std::size_t>(t)%History];
            const auto generation=t<0?0:generations_[ch][static_cast<std::size_t>(t)%History];
            float grain=0;
            const bool pulseSelected=generation!=0;
            const bool qualified=pulseSelected&&grainSample(ch,t,generation,grain);
            if(qualified)++observation_.qualifiedSamples[ch];
            if(!pulseSelected)++observation_.fallbackSamples[ch];
            // Missing source epochs/unsupported source intervals use STFT.
            // Window-zero samples stay on the pulse path. An impossible
            // stencil failure is counted and outputs safe zero, never STFT.
            float wet=pulseSelected?grain:fallbackWet;
            const float driven=saturate(wet,drive_);
            const float dc=driven-dcX_[ch]+dcCoef_*dcY_[ch];dcX_[ch]=driven;dcY_[ch]=dc;
            wet+=(dc-wet)*drive_;
            const float effect=(dry+(wet-dry)*mix_)*gain_;
            output[ch]=effect+(dry-effect)*bypass_;
        }
        outL=output[0];outR=output[1];++clock_;
    }
};
}
