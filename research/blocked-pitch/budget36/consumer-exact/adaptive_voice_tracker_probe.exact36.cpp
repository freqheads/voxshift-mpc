// Synthetic streaming analysis contracts; no engine/audio/device rendering.
#include "AdaptiveVoiceTracker.h"
#include <dsp_lab/runtime_filters.hpp>
#include <cstdlib>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <new>
#include <string>
#include <vector>
#include <cstdio>
#include <cfenv>

namespace {
constexpr double tau = 6.283185307179586476925286766559;
bool countAllocations = false;
std::size_t allocations = 0, deallocations = 0;
using Tracker = vox::AdaptiveVoiceTracker;
using Result = vox::AdaptiveVoiceResult;
struct Hash {
    unsigned char bytes[2048]{};
    std::size_t used = 0;
    template<class T> void add(const T& x) {
        if (used + sizeof(T) > sizeof(bytes)) std::abort();
        std::memcpy(bytes + used, &x, sizeof(T)); used += sizeof(T);
    }
};

#define H(field) h.add(a.field)
void hash(Hash& h, const vox::AdaptivePitchEvidence& a) {
    H(available);H(source);H(frequencyHz);H(periodSamples);H(yinConfidence);H(crossingConsistency);H(waveformAgreement);
    H(evidenceSample);H(evidenceAgeSamples);H(waveformRequiredHistorySamples);H(crossingHistorySamples);H(totalRequiredHistorySamples);
    H(crossingObservedSpanSamples);H(supportOldestAgeSamples);H(supportNewestAgeSamples);H(periodMultiple);H(supportingIntervals);
    H(agreeingCandidates);H(integerMultipleAmbiguity);H(lowerFundamentalUnexcluded);
}
void hash(Hash& h, const dsp_lab::runtime::RollingYinResult& a) {
    H(ready);H(voiced);H(updated);H(frequencyHz);H(periodSamples);H(confidence);H(rms);H(samplesSeen);H(estimateSample);
}
void hash(Hash& h, const dsp_lab::runtime::CrossingPeriodCandidate& a) {
    H(periodSamples);H(frequencyHz);H(periodMultiple);H(supportingIntervals);H(crossingSupported);H(crossingConfidence);
    H(requiredComparisonPairs);H(comparedPairs);H(requiredHistorySamples);H(waveformReady);H(normalizedDifference);H(waveformConfidence);
}
void hash(Hash& h, const dsp_lab::runtime::CrossingPeriodResult& a) {
    H(updated);H(crossingDetected);H(samplesSeen);H(crossingEndingSample);H(crossingFraction);H(lastIntervalSamples);
    H(meanIntervalSamples);H(relativeIntervalSpread);H(intervalCount);H(candidateCount);
    for (const auto& c : a.candidates) hash(h, c);
}
void emitResult(const vox::AdaptiveVoiceResult& a) {
    Hash h; H(updated);H(samplesSeen); hash(h,a.provisional);hash(h,a.confirmed);hash(h,a.selected);
    hash(h,a.crossings);hash(h,a.fullRange);hash(h,a.fullRangeSelection);
    H(yinGlobalMinimum);H(yinSelectedLag);H(yinNearMinimumTroughs);H(fullRangeRequiredHistorySamples);
    H(fullRangeWindowSamples);H(stableYinEstimates);H(strongCrossingCandidates);H(crossingYinConflict);H(confirmedDespiteCrossingConflict);
    if (std::fwrite(h.bytes, 1, h.used, stdout) != h.used) std::abort();
}
#undef H


// Explicit caller-owned analysis chain, matching current engine design.
struct Section {
    double b0=1,b1=0,b2=0,a1=0,a2=0,z1=0,z2=0;
    void prepare(double rate,double hz,bool hp) {
        const double omega=tau*hz/rate,c=std::cos(omega),alpha=std::sin(omega)/std::sqrt(2.),r=1./(1.+alpha);
        if(hp){b0=(1.+c)*.5*r;b1=-(1.+c)*r;b2=b0;}
        else{b0=(1.-c)*.5*r;b1=(1.-c)*r;b2=b0;}
        a1=-2.*c*r;a2=(1.-alpha)*r;z1=z2=0.;
    }
    double tick(double x) {return dsp_lab::runtime::biquadTransposed(x,b0,b1,b2,a1,a2,z1,z2,1.e-28);}
};
struct AnalysisFilter {
    Section hp,lp;
    explicit AnalysisFilter(double rate) { hp.prepare(rate,80.,true);lp.prepare(rate,std::min(10000.,rate*.475),false); }
    double tick(double x) {return lp.tick(hp.tick(x));}
};

double cents(double a,double b) {return 1200.*std::log2(a/b);}
void hashValue(std::uint64_t& h,std::uint64_t value) {h^=value;h*=1099511628211ULL;}
void hashDouble(std::uint64_t& h,double value) {std::uint64_t bits=0;std::memcpy(&bits,&value,sizeof bits);hashValue(h,bits);}
void hashEvidence(std::uint64_t& h,const vox::AdaptivePitchEvidence& p) {
    hashValue(h,p.available);hashValue(h,std::uint64_t(p.source));hashDouble(h,p.frequencyHz);
    hashDouble(h,p.yinConfidence);hashDouble(h,p.crossingConsistency);hashDouble(h,p.waveformAgreement);
    hashValue(h,p.evidenceSample);hashValue(h,p.evidenceAgeSamples);hashValue(h,p.totalRequiredHistorySamples);
    hashValue(h,p.waveformRequiredHistorySamples);hashValue(h,p.crossingHistorySamples);
    hashDouble(h,p.supportOldestAgeSamples);hashDouble(h,p.supportNewestAgeSamples);
}

struct Snapshot {
    std::size_t sample=0;double hz=0,error=0;bool confirmed=false,ambiguous=false,lowerUnexcluded=false;
    double yinConfidence=0.,crossingConsistency=0.,waveformAgreement=0.;
};
struct Summary {
    std::string name;
    double rate=48000.,truth=0.;
    std::size_t firstProvisional=0,firstCorrectProvisional=0,firstConfirmed=0,firstCorrectConfirmed=0;
    std::size_t provisionalSamples=0,confirmedSamples=0,wrongSelected=0,wrongConfirmed=0;
    std::size_t ambiguousSamples=0,conflictSamples=0,maxCrossingHistory=0,maxWaveformHistory=0;
    std::size_t firstProvisionalHistory=0,firstProvisionalWaveform=0;
    std::size_t firstCorrectAfterChange=0,firstConfirmedAfterChange=0,selectedDuringSilence=0,confirmedDuringSilence=0;
    std::size_t fullRangeWindow=0,fullRangeRequired=0;
    std::size_t confirmedAmbiguousSamples=0,rawWrongSamples=0,selectedYinWrongSamples=0;
    std::size_t savedWrongProvisional=0,savedWrongConfirmed=0;
    double lastSelectedHz=0,lastConfirmedHz=0,lastError=0,lastMinimum=std::numeric_limits<double>::quiet_NaN();
    std::vector<Snapshot> earlyWrong;
    std::uint64_t hash=1469598103934665603ULL;
    bool supportHonest=true,sourceHonest=true;
    void add(const Result& r,std::size_t n,double target) {
        emitResult(r);
        if (std::isfinite(r.yinGlobalMinimum)) lastMinimum=r.yinGlobalMinimum;
        hashValue(hash,r.samplesSeen);hashEvidence(hash,r.provisional);hashEvidence(hash,r.confirmed);
        hashEvidence(hash,r.selected);hashValue(hash,r.crossingYinConflict);
        hashValue(hash,r.strongCrossingCandidates);hashDouble(hash,r.fullRange.frequencyHz);
        const auto& p=r.provisional; const auto& f=r.confirmed;
        fullRangeWindow=r.fullRangeWindowSamples;fullRangeRequired=r.fullRangeRequiredHistorySamples;
        if(target>0.) {
            rawWrongSamples+=r.fullRange.voiced&&std::fabs(cents(r.fullRange.frequencyHz,target))>20.;
            selectedYinWrongSamples+=r.fullRangeSelection.voiced&&std::fabs(cents(r.fullRangeSelection.frequencyHz,target))>20.;
        }
        if(p.available) {
            ++provisionalSamples;
            if(!firstProvisional) {firstProvisional=n;firstProvisionalHistory=p.totalRequiredHistorySamples;firstProvisionalWaveform=p.waveformRequiredHistorySamples;}
            if(target>0. && std::fabs(cents(p.frequencyHz,target))<=20. && !firstCorrectProvisional)firstCorrectProvisional=n;
            maxCrossingHistory=std::max(maxCrossingHistory,p.crossingHistorySamples);
            maxWaveformHistory=std::max(maxWaveformHistory,p.waveformRequiredHistorySamples);
            supportHonest &= p.totalRequiredHistorySamples<=p.evidenceSample &&
                p.waveformRequiredHistorySamples<=p.totalRequiredHistorySamples &&
                p.crossingHistorySamples<=p.totalRequiredHistorySamples &&
                p.supportOldestAgeSamples<double(r.samplesSeen) &&
                p.evidenceSample+p.evidenceAgeSamples==r.samplesSeen;
            sourceHonest &= p.lowerFundamentalUnexcluded && p.yinConfidence==0. &&
                p.source==vox::VoicePitchSource::crossingProvisional;
        }
        if(f.available) {
            ++confirmedSamples;if(!firstConfirmed)firstConfirmed=n;
            if(target>0. && std::fabs(cents(f.frequencyHz,target))<=20. && !firstCorrectConfirmed)firstCorrectConfirmed=n;
            if(target>0. && std::fabs(cents(f.frequencyHz,target))>20.)++wrongConfirmed;
            lastConfirmedHz=f.frequencyHz;
            confirmedAmbiguousSamples+=f.integerMultipleAmbiguity;
            sourceHonest &= f.source==vox::VoicePitchSource::fullRangeYin && r.stableYinEstimates>=2 &&
                r.fullRange.ready && f.yinConfidence>=.9 && !r.crossingYinConflict;
            supportHonest &= f.totalRequiredHistorySamples<=f.evidenceSample &&
                f.supportOldestAgeSamples<double(r.samplesSeen);
        }
        ambiguousSamples+=p.integerMultipleAmbiguity;conflictSamples+=r.crossingYinConflict;
        if(r.selected.available) {
            lastSelectedHz=r.selected.frequencyHz;
            lastError=target>0.?cents(lastSelectedHz,target):0.;
            if(target>0. && std::fabs(lastError)>20.) {
                ++wrongSelected;
                const auto& evidence=r.selected;
                auto& saved=f.available?savedWrongConfirmed:savedWrongProvisional;
                if(r.updated && saved<12) {
                    ++saved;earlyWrong.push_back({n,lastSelectedHz,lastError,f.available,
                        evidence.integerMultipleAmbiguity,evidence.lowerFundamentalUnexcluded,
                        evidence.yinConfidence,evidence.crossingConsistency,evidence.waveformAgreement});
                }
            }
        }
    }
    void print() const {
        std::cout<<"{\"name\":\""<<name<<"\",\"sample_rate\":"<<rate<<",\"truth_hz\":"<<truth
          <<",\"first_provisional_sample\":"<<firstProvisional<<",\"first_correct_provisional_sample\":"<<firstCorrectProvisional
          <<",\"first_confirmed_sample\":"<<firstConfirmed<<",\"first_correct_confirmed_sample\":"<<firstCorrectConfirmed
          <<",\"provisional_samples\":"<<provisionalSamples<<",\"confirmed_samples\":"<<confirmedSamples
          <<",\"wrong_selected_samples\":"<<wrongSelected<<",\"wrong_confirmed_samples\":"<<wrongConfirmed
          <<",\"ambiguous_samples\":"<<ambiguousSamples<<",\"conflict_samples\":"<<conflictSamples
          <<",\"first_provisional_total_history\":"<<firstProvisionalHistory
          <<",\"first_provisional_waveform_history\":"<<firstProvisionalWaveform
          <<",\"full_range_window\":"<<fullRangeWindow<<",\"full_range_required_history\":"<<fullRangeRequired
          <<",\"raw_yin_wrong_samples\":"<<rawWrongSamples<<",\"selected_yin_wrong_samples\":"<<selectedYinWrongSamples
          <<",\"confirmed_ambiguous_samples\":"<<confirmedAmbiguousSamples
          <<",\"first_correct_after_change_sample\":"<<firstCorrectAfterChange
          <<",\"first_confirmed_after_change_sample\":"<<firstConfirmedAfterChange
          <<",\"selected_during_silence_samples\":"<<selectedDuringSilence
          <<",\"confirmed_during_silence_samples\":"<<confirmedDuringSilence
          <<",\"maximum_crossing_history\":"<<maxCrossingHistory<<",\"maximum_waveform_history\":"<<maxWaveformHistory
          <<",\"last_selected_hz\":"<<lastSelectedHz<<",\"last_confirmed_hz\":"<<lastConfirmedHz
          <<",\"last_selected_error_cents\":"<<lastError<<",\"stream_hash\":\""<<hash<<"\",\"early_wrong\":[";
        for(std::size_t i=0;i<earlyWrong.size();++i) {const auto& e=earlyWrong[i];if(i)std::cout<<",";
            std::cout<<"{\"sample\":"<<e.sample<<",\"hz\":"<<e.hz<<",\"error_cents\":"<<e.error
              <<",\"confirmed\":"<<(e.confirmed?"true":"false")
              <<",\"integer_multiple_ambiguity\":"<<(e.ambiguous?"true":"false")
              <<",\"lower_fundamental_unexcluded\":"<<(e.lowerUnexcluded?"true":"false")
              <<",\"yin_confidence\":"<<e.yinConfidence<<",\"crossing_consistency\":"<<e.crossingConsistency
              <<",\"waveform_agreement\":"<<e.waveformAgreement<<"}";}
        std::cout<<"]}";
    }
};

enum class Kind {sine,harmonic,missing,weakFundamental,noise,dc,am,transition,reacquisition,mixed};
struct Fixture {std::string name;Kind kind;double rate=48000.,hz=220.,amplitude=.2,dc=0.,phase=.17;};
Summary run(const Fixture& fixture,std::size_t block=37,double confidence=.9,vox::VoiceYinSelection selection=vox::VoiceYinSelection::earliestNearGlobalMinimum) {
    Tracker tracker;vox::AdaptiveVoiceSettings settings;settings.sampleRate=fixture.rate;settings.minimumYinConfidence=confidence;settings.yinSelection=selection;tracker.prepare(settings);
    AnalysisFilter filter(fixture.rate);
    Summary s;s.name=fixture.name;s.rate=fixture.rate;s.truth=fixture.hz;
    const std::size_t length=std::size_t(std::lround(fixture.rate*.12));
    double phase=fixture.phase;
    std::uint32_t rng=0x12345678U;
    for(std::size_t begin=0;begin<length;begin+=block)for(std::size_t n=begin;n<std::min(begin+block,length);++n) {
        const double t=double(n)/fixture.rate;
        double target=fixture.hz,level=fixture.amplitude;
        if(fixture.kind==Kind::transition && t>=.06)target=800.;
        if(fixture.kind==Kind::reacquisition) {
            if(t>=.04 && t<.07)level=0.;
            if(t>=.07)target=660.;
        }
        const double angle=tau*phase;
        double x=std::sin(angle);
        switch(fixture.kind) {
        case Kind::harmonic:x=.6*std::sin(angle)+.9*std::sin(2.*angle+.2)+.5*std::sin(3.*angle+.4);break;
        case Kind::missing:x=.8*std::sin(2.*angle)+.7*std::sin(3.*angle+.3);break;
        case Kind::weakFundamental:x=.015*std::sin(angle)+std::sin(4.*angle+.4);break;
        case Kind::mixed:rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;x=.8*std::sin(angle)+.2*(double(rng)/2147483648.-1.);break;
        case Kind::noise:rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;x=double(rng)/2147483648.-1.;target=0.;break;
        case Kind::dc:x=0.;target=0.;break;
        case Kind::am:level*=.55+.45*std::sin(tau*23.*t+.3);break;
        default:break;
        }
        phase+=target>0.?target/fixture.rate:fixture.hz/fixture.rate;
        if(phase>=1.)phase-=std::floor(phase);
        x=level*x+fixture.dc;
        const auto& r=tracker.tick(filter.tick(x));
        if (r.fullRange.updated || n==0) {
            for (std::size_t lag=0;lag<=tracker.maximumYinLag()+2;++lag) {
                const double value=tracker.normalizedDifferenceAtLag(lag);
                if(std::fwrite(&value,sizeof value,1,stdout)!=1)std::abort();
            }
        }

        s.add(r,n+1,level==0.?0.:target);
        if(level==0.) {s.selectedDuringSilence+=r.selected.available;s.confirmedDuringSilence+=r.confirmed.available;}
        const bool changed=(fixture.kind==Kind::transition && t>=.06) || (fixture.kind==Kind::reacquisition && t>=.07);
        if(changed && r.selected.available && std::fabs(cents(r.selected.frequencyHz,target))<=20. && !s.firstCorrectAfterChange)
            s.firstCorrectAfterChange=n+1;
        if(changed && r.confirmed.available && std::fabs(cents(r.confirmed.frequencyHz,target))<=20. && !s.firstConfirmedAfterChange)
            s.firstConfirmedAfterChange=n+1;
    }
    return s;
}
}

void* operator new(std::size_t n) {if(countAllocations)++allocations;if(void* p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete(void* p)noexcept {if(countAllocations&&p)++deallocations;std::free(p);}
void operator delete[](void* p)noexcept {::operator delete(p);}
void operator delete(void* p,std::size_t)noexcept {::operator delete(p);}
void operator delete[](void* p,std::size_t)noexcept {::operator delete(p);}


int main() {
    std::fenv_t saved;
    if (std::feholdexcept(&saved)!=0 || std::fesetround(FE_TONEAREST)!=0) return 2;
#if defined(__aarch64__)
    std::uint64_t original=0;
    __asm__ volatile("mrs %0,fpcr":"=r"(original));
    constexpr unsigned modes=2;
#else
    constexpr unsigned modes=1;
#endif
    unsigned cases=0, boundaries=0;
    for(unsigned fz=0;fz<modes;++fz) {
#if defined(__aarch64__)
        const auto active=(original&~((std::uint64_t(3)<<22)|(std::uint64_t(1)<<24)))|(std::uint64_t(fz)<<24);
        __asm__ volatile("msr fpcr,%0\n\tisb"::"r"(active):"memory");
#endif
        for(double rate:{8000.,44100.,48000.,96000.,192000.}) {
            for(const Fixture& fixture:std::vector<Fixture>{
                {"noise",Kind::noise,rate},
                {"quiet",Kind::sine,rate,220.,1.e-6},
                {"zero",Kind::dc,rate,220.,0.},
                {"transition",Kind::transition,rate,110.},
                {"reacquisition",Kind::reacquisition,rate,220.},
                {"harmonic",Kind::harmonic,rate,110.},
                {"endpoint-low",Kind::sine,rate,65.},
                {"endpoint-high",Kind::sine,rate,1000.}}) {
                run(fixture); ++cases;
            }
            Fixture mixed{"near-confidence-boundary",Kind::mixed,rate,220.};
            const auto base=run(mixed); ++cases;
            const double confidence=1.-base.lastMinimum;
            if(!(confidence>0.&&confidence<1.)) return 3;
            for(double value:{std::nextafter(confidence,0.),confidence,std::nextafter(confidence,1.)}) {
                run(mixed,37,value); ++cases; ++boundaries;
            }
            run(mixed,128,.9,vox::VoiceYinSelection::firstThreshold); ++cases;
            Tracker tracker; vox::AdaptiveVoiceSettings settings; settings.sampleRate=rate;tracker.prepare(settings);
            for(std::size_t n=0;n<settings.sampleRate*.04;++n) emitResult(tracker.tick(.2*std::sin(tau*220.*double(n)/rate)));
            tracker.reset(); emitResult(tracker.result());
            for(double invalid:{std::numeric_limits<double>::quiet_NaN(),17.,std::numeric_limits<double>::infinity()}) {
                emitResult(tracker.tick(.1)); emitResult(tracker.tick(invalid));
                for(std::size_t lag=0;lag<=tracker.maximumYinLag()+2;++lag) {
                    const double value=tracker.normalizedDifferenceAtLag(lag);
                    if(std::fwrite(&value,sizeof value,1,stdout)!=1)std::abort();
                }
            }
        }
#if defined(__aarch64__)
        std::uint64_t after=0;__asm__ volatile("mrs %0,fpcr":"=r"(after));
        if(after!=active) return 4;
#endif
    }
#if defined(__aarch64__)
    __asm__ volatile("msr fpcr,%0\n\tisb"::"r"(original):"memory");
#endif
    if(std::fesetenv(&saved)!=0) return 5;
    std::fprintf(stderr,"{\"schema\":\"consumer-exact36-tracker-probe-v1\",\"cases\":%u,\"confidence_boundary_cases\":%u,\"fz_modes\":%u,\"rates\":[8000,44100,48000,96000,192000],\"result\":\"every_named_field_serialized_every_tick\",\"curve\":\"all_query_lags_0_through_maxplus2_on_each_publication_and_reset\",\"cpu_timing\":false}\n",cases,boundaries,modes);
    return std::ferror(stdout)?6:0;
}
