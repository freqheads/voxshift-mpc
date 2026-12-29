// Synthetic streaming analysis contracts; no engine/audio/device rendering.
#include "AdaptiveVoiceTracker.h"
#include <dsp_lab/runtime_filters.hpp>
#include "adaptive_upper_boundary_checks.h"
#include <cstdlib>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <new>
#include <string>
#include <vector>

namespace {
constexpr double tau = 6.283185307179586476925286766559;
bool countAllocations = false;
std::size_t allocations = 0, deallocations = 0;
using Tracker = vox::AdaptiveVoiceTracker;
using Result = vox::AdaptiveVoiceResult;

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
    double lastSelectedHz=0,lastConfirmedHz=0,lastError=0;
    std::vector<Snapshot> earlyWrong;
    std::uint64_t hash=1469598103934665603ULL;
    bool supportHonest=true,sourceHonest=true;
    UpperBoundaryPublications boundary;
    void add(const Result& r,std::size_t n,double target,std::size_t firstLag) {
        hashValue(hash,r.samplesSeen);hashEvidence(hash,r.provisional);hashEvidence(hash,r.confirmed);
        hashEvidence(hash,r.selected);hashValue(hash,r.crossingYinConflict);
        hashValue(hash,r.strongCrossingCandidates);hashDouble(hash,r.fullRange.frequencyHz);
        const auto& p=r.provisional; const auto& f=r.confirmed;
        fullRangeWindow=r.fullRangeWindowSamples;fullRangeRequired=r.fullRangeRequiredHistorySamples;
        boundary.add(r,target,firstLag);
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
        std::cout<<"],\"upper_boundary_publications\":";boundary.print();std::cout<<"}";
    }
};

enum class Kind {sine,harmonic,missing,weakFundamental,noise,dc,am,transition,reacquisition};
struct Fixture {std::string name;Kind kind;double rate=48000.,hz=220.,amplitude=.2,dc=0.,phase=.17;};
Summary run(const Fixture& fixture,std::size_t block=37) {
    Tracker tracker;vox::AdaptiveVoiceSettings settings;settings.sampleRate=fixture.rate;tracker.prepare(settings);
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
        case Kind::noise:rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;x=double(rng)/2147483648.-1.;target=0.;break;
        case Kind::dc:x=0.;target=0.;break;
        case Kind::am:level*=.55+.45*std::sin(tau*23.*t+.3);break;
        default:break;
        }
        phase+=target>0.?target/fixture.rate:fixture.hz/fixture.rate;
        if(phase>=1.)phase-=std::floor(phase);
        x=level*x+fixture.dc;
        const auto& r=tracker.tick(filter.tick(x));
        s.add(r,n+1,level==0.?0.:target,tracker.minimumYinLag());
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
    std::cout<<std::setprecision(12);
    bool honest=true,amplitude=true,reset=true,callback=true,quiet=true,ambiguity=true;
    std::vector<Summary> reports;
    for(double hz:{65.,80.,110.,220.,400.,800.,1000.})reports.push_back(run({"sine-"+std::to_string(int(hz)),Kind::sine,48000.,hz}));
    for(double rate:{8000.,44100.,96000.,192000.})
        for(double hz:{65.,1000.})reports.push_back(run({"rate-"+std::to_string(int(rate))+"-"+std::to_string(int(hz)),Kind::sine,rate,hz}));
    reports.push_back(run({"harmonic-rich",Kind::harmonic,48000.,110.}));
    reports.push_back(run({"missing-fundamental",Kind::missing,48000.,110.}));
    reports.push_back(run({"weak-fundamental-dominant-fourth",Kind::weakFundamental,48000.,110.}));
    reports.push_back(run({"noise",Kind::noise}));
    reports.push_back(run({"constant-dc",Kind::dc,48000.,220.,.2,.3}));
    reports.push_back(run({"dc-plus-sine",Kind::sine,48000.,220.,.2,.3,.62}));
    reports.push_back(run({"amplitude-low",Kind::sine,48000.,800.,.003,0.,.81}));
    reports.push_back(run({"amplitude-below-hysteresis",Kind::sine,48000.,800.,.0001,0.,.81}));
    reports.push_back(run({"amplitude-modulated",Kind::am,48000.,220.}));
    reports.push_back(run({"transition-110-to-800",Kind::transition,48000.,110.}));
    reports.push_back(run({"reacquisition-220-gap-660",Kind::reacquisition,48000.,220.}));
    // Append to retain every original positional fixture index below.
    reports.push_back(run({"rate-88200-1000",Kind::sine,88200.,1000.}));
    for(const auto& r:reports)honest&=r.supportHonest&&r.sourceHonest;
    amplitude &= reports[22].provisionalSamples==0 && reports[22].confirmedSamples>0; // Below Schmitt, full-range fallback remains.
    quiet &= reports[18].confirmedSamples==0 && reports[19].confirmedSamples==0;
    ambiguity &= reports[5].ambiguousSamples>0; // Sine800 has in-range integer multiples.
    for(const auto& streaming:std::vector<Fixture>{{"callback-missing",Kind::missing,48000.,110.},
            {"callback-crossings",Kind::sine,48000.,800.},{"callback-transition",Kind::transition,48000.,110.}}) {
        const auto one=run(streaming,1);
        for(std::size_t block:{37,128,511})callback&=run(streaming,block).hash==one.hash;
    }
    Tracker tracker,fresh;tracker.prepare();fresh.prepare();
    countAllocations=true;
    for(std::size_t i=0;i<6000;++i)tracker.tick(.2*std::sin(tau*800.*double(i)/48000.));
    tracker.reset();
    reset &= tracker.result().samplesSeen==0 && !tracker.result().selected.available;
    std::uint64_t resetHash=1469598103934665603ULL,freshHash=resetHash;
    for(std::size_t i=0;i<1800;++i) {
        const double x=.2*std::sin(tau*220.*double(i)/48000.);
        hashEvidence(resetHash,tracker.tick(x).selected);hashEvidence(freshHash,fresh.tick(x).selected);
    }
    reset &= resetHash==freshHash;
    tracker.tick(std::numeric_limits<double>::quiet_NaN());
    reset &= tracker.result().samplesSeen==0 && !tracker.result().selected.available;
    tracker.tick(.1);reset &= tracker.result().samplesSeen==1;
    tracker.tick(17.);reset &= tracker.result().samplesSeen==0;
    tracker.reset();
    countAllocations=false;
    vox::AdaptiveVoiceSettings baseline;baseline.minimumLowNoteWindowPeriods=0.;
    baseline.yinSelection=vox::VoiceYinSelection::firstThreshold;
    tracker.prepare(baseline);
    const bool baselineSelectable=tracker.result().fullRangeWindowSamples==512 &&
        tracker.result().fullRangeRequiredHistorySamples==1251;
    bool firstThresholdExact=true;
    AnalysisFilter baselineFilter(48000.);
    for(std::size_t i=0;i<5760;++i) {
        const auto& r=tracker.tick(baselineFilter.tick(.2*std::sin(tau*(1000.*double(i)/48000.+.17))));
        firstThresholdExact &= r.fullRangeSelection.frequencyHz==r.fullRange.frequencyHz
            && r.fullRangeSelection.periodSamples==r.fullRange.periodSamples
            && r.fullRangeSelection.confidence==r.fullRange.confidence
            && r.fullRangeSelection.rms==r.fullRange.rms
            && r.fullRangeSelection.voiced==r.fullRange.voiced
            && r.fullRangeSelection.ready==r.fullRange.ready
            && r.fullRangeSelection.updated==r.fullRange.updated
            && r.fullRangeSelection.samplesSeen==r.fullRange.samplesSeen
            && r.fullRangeSelection.estimateSample==r.fullRange.estimateSample
            && r.yinSelectedLag==0 && r.yinNearMinimumTroughs==0;
    }
    bool invalid=false;
    try {vox::AdaptiveVoiceSettings s;s.sampleRate=0.;tracker.prepare(s);}catch(const std::invalid_argument&){invalid=true;}
    const bool noAllocation=allocations==0&&deallocations==0;
    std::cout<<"{\"contracts\":{\"support_and_source_honest\":"<<(honest?"true":"false")
      <<",\"below_threshold_full_range_fallback\":"<<(amplitude?"true":"false")
      <<",\"noise_and_dc_unconfirmed\":"<<(quiet?"true":"false")
      <<",\"integer_multiple_ambiguity_retained\":"<<(ambiguity?"true":"false")
      <<",\"callback_independent\":"<<(callback?"true":"false")
      <<",\"reset_invalid_input\":"<<(reset?"true":"false")
      <<",\"invalid_settings_rejected\":"<<(invalid?"true":"false")
      <<",\"baseline_window_and_selection_selectable\":"<<(baselineSelectable?"true":"false")
      <<",\"first_threshold_raw_result_exact\":"<<(firstThresholdExact?"true":"false")
      <<",\"no_processing_allocation\":"<<(noAllocation?"true":"false")<<"},\"allocations\":"<<allocations
      <<",\"deallocations\":"<<deallocations<<",\"cases\":[";
    for(std::size_t i=0;i<reports.size();++i){if(i)std::cout<<",";reports[i].print();}
    std::cout<<"]}\n";
    return honest&&amplitude&&quiet&&ambiguity&&callback&&reset&&invalid&&noAllocation&&baselineSelectable&&firstThresholdExact?0:1;
}
