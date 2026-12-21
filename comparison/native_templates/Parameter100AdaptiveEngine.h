// Original VoxShift research DSP. SPDX-License-Identifier: MIT
// C007: neighbor-finalized local-support TD-PSOLA; compile-only opt-in research.
#pragma once
#include "LegacyEngine.h"
#include <cstring>
#include <limits>

#ifndef P100_OBSERVER_EXPORT
#define P100_OBSERVER_EXPORT 1
#endif

namespace vox {
// Private observation ABI v2; original v1 prefix is preserved. Query
// only while processing is suspended; there is deliberately no audio lock.
struct P100Observation {
    std::uint32_t version=2, bytes=sizeof(P100Observation);
    std::uint64_t samples=0, sourceTicks=0, counterOverflowResets=0;
    std::uint64_t analysisCrossings[2]{}, synthesisCrossings[2]{}, seeds[2]{};
    std::uint64_t grainContributions[2]{}, qualifiedSamples[2]{}, fallbackSamples[2]{};
    std::uint64_t acquisitionSamples[2]{}, unvoicedSamples[2]{}, unsupportedSamples[2]{};
    std::uint64_t lowWeightSamples[2]{}, divisionGuards[2]{}, staleReads[2]{};
    std::uint64_t futureReads[2]{}, negativePrehistoryReads[2]{}, capacityFailures[2]{};
    std::uint64_t anchorAgeFailures[2]{}, invalidRateSamples=0, generationMismatches[2]{};
    std::uint64_t sourceTimeDiscontinuities=0;
    std::uint32_t activeGrains[2]{}, maximumGrains[2]{}, historySamples=32768;
    std::int64_t inputClock=0, sourceClock=0, minimumRead=0, maximumRead=0;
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
};

class Engine {
    static constexpr int History=32768, GrainCapacity=1024, EpochCapacity=512;
    static constexpr double MinimumHz=65., MaximumHz=1000.;
    // Integer+fraction timestamps retain local precision after long uptimes.
    struct Stamp { std::int64_t whole=0; double fraction=0; };
    struct Epoch { Stamp at{}; double period=0; std::uint64_t generation=0; };
    // S is provisional at birth. It becomes immutable only when the next
    // same-generation accepted grain provides the right-neighbor distance.
    struct Grain { Stamp center{},anchor{}; double period=0,P=1,F=1,S=1;
        std::uint64_t generation=0; bool finalized=false; };
    struct ClockState {
        std::array<Epoch,EpochCapacity> epochs{};
        std::array<Grain,GrainCapacity> grains{};
        int epochHead=0,epochCount=0,grainHead=0,grainCount=0;
        double analysisPhase=0,synthesisPhase=0;
        std::uint64_t generation=0;
        bool active=false;
    };
    LegacyEngine legacy_;
    std::array<Tracker,2> trackers_{};
    std::array<ClockState,2> clocks_{};
    std::array<std::array<float,History>,2> history_{},fallbackHistory_{};
    std::array<std::array<std::uint64_t,History>,2> generations_{};
    std::array<float,2> grainMix_{},dcX_{},dcY_{};
    std::int64_t clock_=0,previousSourceClock_=-1;
    double sr_=48000,S_=2*48000./65.+1,anchorAgeBound_=48000./65.+1;
    int delay_=4096;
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
        while(s.grainCount){
            const int oldest=(s.grainHead+GrainCapacity-s.grainCount)%GrainCapacity;
            const auto& grain=s.grains[oldest];
            // Pending support may still grow up to S_; never prune using its
            // provisional birth value. No needed grain is evicted.
            if(distance(t,grain.center)<(grain.finalized?grain.S:S_))break;
            --s.grainCount;
        }
    }
    void addGrain(int ch,Stamp center,double P,double F){
        auto& s=clocks_[ch];
        const Epoch* anchor=nullptr;
        for(int j=0;j<s.epochCount;++j){
            const auto& e=s.epochs[(s.epochHead+EpochCapacity-1-j)%EpochCapacity];
            if(e.generation==s.generation&&difference(center,e.at)>=-1.e-10){anchor=&e;break;}
        }
        if(!anchor)return; // Startup is declared fallback until an epoch exists.
        const double age=difference(center,anchor->at);
        observation_.latestAnchorAge[ch]=age;
        observation_.maximumAnchorAge=std::max(observation_.maximumAnchorAge,age);
        if(age< -1.e-9||age>anchorAgeBound_){++observation_.anchorAgeFailures[ch];return;}
        if(s.grainCount==GrainCapacity){++observation_.capacityFailures[ch];return;}
        double support=std::max(anchor->period/F,anchor->period/P);
        Grain* previous=nullptr;double gap=0;
        if(s.grainCount){
            auto& candidate=s.grains[(s.grainHead+GrainCapacity-1)%GrainCapacity];
            if(candidate.generation==s.generation){
                previous=&candidate;gap=difference(center,previous->center);
                observation_.maximumSynthesisGap[ch]=std::max(observation_.maximumSynthesisGap[ch],gap);
                support=std::max(support,gap);
            }
        }
        if(!std::isfinite(support)||support<=0||support>S_||
           (previous&&(!std::isfinite(gap)||gap<=0||gap>S_))){
            ++observation_.supportBoundFailures[ch];return;
        }
        if(previous){
            const double finalizedSupport=std::max(previous->S,gap);
            const double lead=-finalizedSupport-distance(clock_-delay_,previous->center);
            observation_.minimumFinalizationLead[ch]=std::min(observation_.minimumFinalizationLead[ch],lead);
            // All support-affecting information must precede the first
            // potentially nonzero output. A late update remains unqualified.
            if(lead< -1.e-9){++observation_.lateFinalizations[ch];return;}
            previous->S=finalizedSupport;previous->finalized=true;
            ++observation_.finalizedGrains[ch];
            observation_.minimumFinalSupport[ch]=std::min(observation_.minimumFinalSupport[ch],finalizedSupport);
            observation_.maximumFinalSupport[ch]=std::max(observation_.maximumFinalSupport[ch],finalizedSupport);
        }
        s.grains[s.grainHead]={center,anchor->at,anchor->period,P,F,support,s.generation,false};
        s.grainHead=(s.grainHead+1)%GrainCapacity;++s.grainCount;
        observation_.maximumGrains[ch]=std::max(observation_.maximumGrains[ch],static_cast<std::uint32_t>(s.grainCount));
    }
    void advanceClocks(int ch,bool active,double P,double F){
        auto& s=clocks_[ch];
        const double hz=std::max(MinimumHz,std::min(MaximumHz,static_cast<double>(trackers_[ch].hz)));
        observation_.latestAnalysisHz[ch]=hz;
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
        // For this declared domain each increment is <= .25 (8 kHz, 2 kHz).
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
            if(std::fabs(u)>=(grain.finalized?grain.S:S_))continue;
            if(grain.generation!=generation){++observation_.generationMismatches[ch];continue;}
            if(!grain.finalized){++observation_.pendingGrainVisits[ch];continue;}
            const double w=.5*(1+std::cos(static_cast<double>(pi)*u/grain.S));
            float value=0;
            if(!interpolate(ch,grain,u,value)){invalid=true;continue;}
            W+=w;sum+=w*value;++observation_.grainContributions[ch];
            observation_.maximumKernelAbsOffset=std::max(observation_.maximumKernelAbsOffset,std::fabs(u));
        }
        observation_.maximumWeight[ch]=std::max(observation_.maximumWeight[ch],W);
        if(W<=1.e-12){++observation_.divisionGuards[ch];return false;}
        // Requiring the proved full-train floor also excludes acquisition and
        // gap-edge partial trains; fallback is not credited as grain coverage.
        if(invalid||W<1-1.e-5){++observation_.lowWeightSamples[ch];return false;}
        observation_.minimumQualifiedWeight[ch]=std::min(observation_.minimumQualifiedWeight[ch],W);
        out=static_cast<float>(sum/W);return true;
    }
public:
    int latency()const{return delay_;}
    P100Observation observation()const{
        auto result=observation_;result.inputClock=clock_;result.sourceClock=clock_-delay_;
        for(int ch=0;ch<2;++ch){
            const auto& state=clocks_[ch];result.activeGrains[ch]=static_cast<std::uint32_t>(state.grainCount);
            for(int j=0;j<state.grainCount;++j){
                const auto& grain=state.grains[(state.grainHead+GrainCapacity-state.grainCount+j)%GrainCapacity];
                if(!grain.finalized)++result.pendingGrains[ch];
            }
        }
        return result;
    }
    void prepare(float sr){
        validRate_=std::isfinite(sr)&&sr>=8000&&sr<=192000;
        sr_=validRate_?sr:48000.;
        // The next center arrives within G=2*sr/65+1 samples. Each support
        // is at most G. D>=2G+1+4 finalizes every possible left edge before
        // use, including discrete scheduling and four stencil guard samples.
        delay_=std::max(N,static_cast<int>(std::ceil(4096*sr_/48000.)));
        S_=2*sr_/MinimumHz+1;anchorAgeBound_=sr_/MinimumHz+1;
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
        grainMix_.fill(0);dcX_.fill(0);dcY_.fill(0);clock_=0;previousSourceClock_=-delay_-1;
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
        const double P=std::pow(2.,static_cast<double>(pitch_)/12.),F=std::pow(2.,static_cast<double>(formant_)/12.);
        observation_.latestP=P;observation_.latestF=F;
        // Link, Quantize, Robot and ratios outside [.5,2] remain original STFT.
        const bool supported=validRate_&&c.mode==0&&!c.link&&P>=.5-1.e-8&&P<=2+1.e-8&&F>=.5-1.e-8&&F<=2+1.e-8;
        if(!validRate_)++observation_.invalidRateSamples;
        for(int ch=0;ch<2;++ch){
            history_[ch][static_cast<std::size_t>(clock_)%History]=input[ch];
            trackers_[ch].push(input[ch]);prune(ch,t);
            const bool active=supported&&trackers_[ch].voiced;
            advanceClocks(ch,active,P,F);
            generations_[ch][static_cast<std::size_t>(clock_)%History]=active?clocks_[ch].generation:0;
            if(!supported)++observation_.unsupportedSamples[ch];
            else if(!trackers_[ch].voiced)++observation_.unvoicedSamples[ch];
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
            const bool qualified=generation&&grainSample(ch,t,generation,grain);
            if(qualified)++observation_.qualifiedSamples[ch];
            else{++observation_.fallbackSamples[ch];if(generation)++observation_.acquisitionSamples[ch];}
            // During any unqualified interval no stale grains are used. A
            // supported path fades in; loss uses the aligned fallback at once.
            if(!qualified)grainMix_[ch]=0;else grainMix_[ch]+=coef_*(1-grainMix_[ch]);
            float wet=fallbackWet+(grain-fallbackWet)*grainMix_[ch];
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
