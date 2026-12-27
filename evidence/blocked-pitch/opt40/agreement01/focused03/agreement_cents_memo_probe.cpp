// Complete field/curve value streams; no audio rendering or CPU measurement.
// SPDX-License-Identifier: MIT
#include "VoxShiftRuntimePolicy.h"
#include <dsp_lab/runtime_period_hints.hpp>
#include <dsp_lab/runtime_pitch.hpp>
#include <dsp_lab/runtime_exact_unary_cache.hpp>
#include <algorithm>
#include <array>
#include <cfenv>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <stdexcept>
#include <tuple>
#if defined(__clang__)
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wkeyword-macro"
#endif
#define private public
#include "AdaptiveVoiceTracker.h"
#undef private
#if defined(__clang__)
#pragma clang diagnostic pop
#endif

namespace {
using Tracker=vox::AdaptiveVoiceTracker;
constexpr std::size_t candidateSlots=
    std::tuple_size<decltype(dsp_lab::runtime::CrossingPeriodResult::candidates)>::value;
constexpr double tau=6.283185307179586476925286766559;
std::uint64_t frames=0,candidates=0,confirmed=0,expiries=0,boundaryChecks=0,cacheChecks=0;
std::uint64_t unseededStreamCacheFrames=0;
void require(bool pass,const char* text){if(!pass)throw std::runtime_error(text);}
struct Words {
    std::array<std::uint64_t,2048> data;
    std::size_t used=0;
    template<class T>void add(T value){require(used<data.size(),"Field stream capacity");data[used++]=static_cast<std::uint64_t>(value);}
    void add(double value){std::uint64_t bits;std::memcpy(&bits,&value,sizeof(bits));add(bits);}
    void write(){const std::uint64_t count=used;require(std::fwrite(&count,sizeof(count),1,stdout)==1,"Count write");
        require(std::fwrite(data.data(),sizeof(data[0]),used,stdout)==used,"Fields write");}
};
#define FIELD(name) w.add(a.name)
void emit(Words& w,const dsp_lab::runtime::RollingYinResult& a){
    FIELD(ready);FIELD(voiced);FIELD(updated);FIELD(frequencyHz);FIELD(periodSamples);FIELD(confidence);FIELD(rms);FIELD(samplesSeen);FIELD(estimateSample);
}
void emit(Words& w,const vox::AdaptivePitchEvidence& a){
    FIELD(available);FIELD(source);FIELD(frequencyHz);FIELD(periodSamples);FIELD(yinConfidence);FIELD(crossingConsistency);FIELD(waveformAgreement);
    FIELD(evidenceSample);FIELD(evidenceAgeSamples);FIELD(waveformRequiredHistorySamples);FIELD(crossingHistorySamples);FIELD(totalRequiredHistorySamples);
    FIELD(crossingObservedSpanSamples);FIELD(supportOldestAgeSamples);FIELD(supportNewestAgeSamples);FIELD(periodMultiple);FIELD(supportingIntervals);
    FIELD(agreeingCandidates);FIELD(integerMultipleAmbiguity);FIELD(lowerFundamentalUnexcluded);
}
void emit(Words& w,const dsp_lab::runtime::CrossingPeriodCandidate& a){
    FIELD(periodSamples);FIELD(frequencyHz);FIELD(periodMultiple);FIELD(supportingIntervals);FIELD(crossingSupported);FIELD(crossingConfidence);
    FIELD(requiredComparisonPairs);FIELD(comparedPairs);FIELD(requiredHistorySamples);FIELD(waveformReady);FIELD(normalizedDifference);FIELD(waveformConfidence);
}
void emit(Words& w,const dsp_lab::runtime::CrossingPeriodResult& a){
    FIELD(updated);FIELD(crossingDetected);FIELD(samplesSeen);FIELD(crossingEndingSample);FIELD(crossingFraction);FIELD(lastIntervalSamples);
    FIELD(meanIntervalSamples);FIELD(relativeIntervalSpread);FIELD(intervalCount);FIELD(candidateCount);
    for(const auto& candidate:a.candidates)emit(w,candidate);
}
void emit(Words& w,const vox::AdaptiveVoiceResult& a){
    FIELD(updated);FIELD(samplesSeen);emit(w,a.provisional);emit(w,a.confirmed);emit(w,a.selected);emit(w,a.crossings);
    emit(w,a.fullRange);emit(w,a.fullRangeSelection);FIELD(yinGlobalMinimum);FIELD(yinSelectedLag);FIELD(yinNearMinimumTroughs);
    FIELD(fullRangeRequiredHistorySamples);FIELD(fullRangeWindowSamples);FIELD(stableYinEstimates);FIELD(strongCrossingCandidates);
    FIELD(crossingYinConflict);FIELD(confirmedDespiteCrossingConflict);
}
#undef FIELD
void frame(Tracker& tracker,unsigned scenario,std::uint64_t index,double input){
    Words w;w.add(scenario);w.add(index);w.add(input);emit(w,tracker.result());
    w.add(tracker.minimumYinLag());w.add(tracker.maximumYinLag());
    for(std::size_t lag=0;lag<=tracker.maximumYinLag()+1;++lag)w.add(tracker.normalizedDifferenceAtLag(lag));
    w.write();++frames;
}
bool agreement(Tracker& tracker,std::size_t slot,double a,double b){
#if VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO
    return tracker.candidateAgreement(slot,a,b);
#else
    (void)slot;return tracker.close(a,b);
#endif
}
void cachePresent(Tracker& tracker,bool expected){
#if VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO
    for(const auto& cache:tracker.agreementCentsMemo_)require(cache.hasValue()==expected,"Cache lifecycle state");
    ++cacheChecks;
#else
    (void)tracker;(void)expected;
#endif
}
void seed(Tracker& tracker){
    for(std::size_t slot=0;slot<candidateSlots;++slot)(void)agreement(tracker,slot,221.+double(slot),220.);
    cachePresent(tracker,true);
}
void boundaries(){
    Tracker tracker;vox::AdaptiveVoiceSettings settings;settings.sampleRate=44100.;tracker.prepare(settings);
    bool below=false,above=false;
    for(int sign:{-1,1}){
        const double center=220.*std::exp2(double(sign)*35./1200.);
        for(int distance=-12;distance<=12;++distance){
            double a=center;
            for(int j=0;j<std::abs(distance);++j)a=std::nextafter(a,distance<0?0.:std::numeric_limits<double>::infinity());
            for(unsigned repeat=0;repeat<3;++repeat)for(std::size_t slot=0;slot<candidateSlots;++slot){
                tracker.settings_.stableCents=35.;const bool actual=agreement(tracker,slot,a,220.);
                const bool literal=tracker.close(a,220.);require(actual==literal,"Cents boundary literal mismatch");
                below|=actual;above|=!actual;Words w;w.add(0xB001u);w.add(sign);w.add(distance);w.add(repeat);w.add(slot);w.add(a);w.add(actual);w.write();++boundaryChecks;
            }
        }
    }
    require(below&&above,"Both sides of cents boundary were not exercised");
    for(double a:{0.,-0.,-1.,220.,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()})
        for(double b:{0.,-1.,220.,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()})
            for(std::size_t slot=0;slot<candidateSlots;++slot){const bool actual=agreement(tracker,slot,a,b);require(actual==tracker.close(a,b),"Positive/nonfinite guard mismatch");
                Words w;w.add(0xB002u);w.add(slot);w.add(a);w.add(b);w.add(actual);w.write();++boundaryChecks;}
    // Threshold comparison must remain live even when the unary key repeats.
    const double ratio=221./220.,magnitude=std::fabs(1200.*std::log2(ratio));
    for(double threshold:{std::nextafter(magnitude,0.),magnitude,std::nextafter(magnitude,std::numeric_limits<double>::infinity())}){
        tracker.settings_.stableCents=threshold;
        for(std::size_t slot=0;slot<candidateSlots;++slot){const bool actual=agreement(tracker,slot,221.,220.);require(actual==tracker.close(221.,220.),"Cached threshold comparison");
            Words w;w.add(0xB003u);w.add(slot);w.add(threshold);w.add(actual);w.write();++boundaryChecks;}
    }
    seed(tracker);tracker.reset();cachePresent(tracker,false);
    seed(tracker);tracker.prepare(settings);cachePresent(tracker,false);
    for(double invalid:{17.,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}){
        seed(tracker);tracker.tick(invalid);cachePresent(tracker,false);frame(tracker,0xB004u,0,invalid);
    }
}
void stream(double rate,std::size_t length,unsigned scenario){
    Tracker tracker;vox::AdaptiveVoiceSettings settings;settings.sampleRate=rate;
    settings.preferStableYinOnCrossingConflict=rate!=48000.;tracker.prepare(settings);
    frame(tracker,scenario,std::numeric_limits<std::uint64_t>::max(),0.);
    double phase=.17;std::size_t previousCandidates=0;
    for(std::size_t n=0;n<length;++n){
        double hz=800.,level=.2;
        if(rate==8000.){if(n>=1024&&n<2048)level=0.;if(n>=2048)hz=110.5;}
        else if(rate==44100.){if(n>=4096&&n<8192)level=0.;if(n>=8192&&n<12288)hz=110.5;if(n>=12288)hz=220.;}
        else{hz=n<6144?220.:65.;if(n>=3072&&n<6144)level=0.;}
        const double angle=tau*phase;
        double input=level*(.7*std::sin(angle)+.2*std::sin(2.*angle+.2)+.1*std::sin(3.*angle+.4));
        phase+=hz/rate;if(phase>=1.)phase-=1.;
        if(rate==44100.){
            if(n==13000){tracker.reset();frame(tracker,scenario,0x100000u+n,0.);}
            if(n==13100)input=std::numeric_limits<double>::quiet_NaN();
            if(n==13200)input=std::numeric_limits<double>::infinity();
            if(n==13300)input=17.;
        }
        const auto& result=tracker.tick(input);
#if VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO
        // This tracker is local to stream() and never passed to seed(). A
        // populated entry therefore witnesses the ordinary tick() agreement
        // branch, independently of the private cents-boundary seam above.
        for(const auto& cache:tracker.agreementCentsMemo_)if(cache.hasValue()){
            ++unseededStreamCacheFrames;break;
        }
#endif
        candidates+=result.crossings.candidateCount!=0;confirmed+=result.confirmed.available;
        if(previousCandidates&&result.crossings.candidateCount==0&&level==0.)++expiries;
        previousCandidates=result.crossings.candidateCount;
        frame(tracker,scenario,n,input);
    }
}
std::uint64_t fpControl(){
#if defined(__aarch64__)
    std::uint64_t value;__asm__ volatile("mrs %0, fpcr":"=r"(value));return value;
#else
    return 0;
#endif
}
void setFpControl(std::uint64_t value){
#if defined(__aarch64__)
    __asm__ volatile("msr fpcr, %0"::"r"(value));
#else
    (void)value;
#endif
}
struct Environment {
    const int rounding=std::fegetround();const std::uint64_t control=fpControl();
    explicit Environment(bool fz){require(std::fesetround(FE_TONEAREST)==0,"Cannot set RNE");
        auto next=fpControl();next=fz?next|(1ull<<24):next&~(1ull<<24);setFpControl(next);}
    ~Environment(){setFpControl(control);std::fesetround(rounding);}
};
}
int main(int argc,char** argv){
    try{
        const bool fz=argc>1&&std::strcmp(argv[1],"fz1")==0;Environment environment(fz);const auto control=fpControl();
        static char outputBuffer[65536];require(std::setvbuf(stdout,outputBuffer,_IOFBF,sizeof(outputBuffer))==0,"Output buffering");
        boundaries();stream(8000.,3072,1);stream(44100.,16384,2);stream(48000.,8192,3);
        require(candidates&&confirmed&&expiries,"Missing crossing/confirmation/expiry positive control");
#if VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO
        require(unseededStreamCacheFrames>0,"Chronological stream never populated agreement cache");
#else
        require(unseededStreamCacheFrames==0,"Baseline reported agreement cache use");
#endif
        require(fpControl()==control&&std::fegetround()==FE_TONEAREST,"FP control changed");
        std::fprintf(stderr,"{\"schema\":\"voxshift-agreement-cents-memo-contract-v1\",\"passed\":true,\"frames\":%llu,\"boundary_checks\":%llu,\"cache_lifecycle_checks\":%llu,\"candidate_frames\":%llu,\"confirmed_frames\":%llu,\"expiry_events\":%llu,\"unseeded_stream_cache_frames\":%llu,\"fz\":%s,\"fp_controls_preserved\":true,\"fp_exception_flags_or_errno_replayed\":false,\"timing_claim\":false}\n",
            static_cast<unsigned long long>(frames),static_cast<unsigned long long>(boundaryChecks),static_cast<unsigned long long>(cacheChecks),static_cast<unsigned long long>(candidates),static_cast<unsigned long long>(confirmed),static_cast<unsigned long long>(expiries),static_cast<unsigned long long>(unseededStreamCacheFrames),fz?"true":"false");
        return std::fflush(stdout)==0?0:2;
    }catch(const std::exception& error){std::fprintf(stderr,"agreement cents memo: %s\n",error.what());return 1;}
}
