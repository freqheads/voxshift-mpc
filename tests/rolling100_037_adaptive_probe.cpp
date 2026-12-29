// Actual RealtimeEngine synthetic integration checks. No host or private audio.
#include "LowLatencyVoiceEngine.h"
#include "adaptive_upper_boundary_checks.h"
#include <cstdlib>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>
#include <new>
#include <string>
#include <vector>

namespace {
constexpr double tau=6.283185307179586476925286766559;
bool countAllocations=false;
std::size_t allocations=0,deallocations=0;
void hash(std::uint64_t& h,double v){std::uint64_t b;std::memcpy(&b,&v,8);h^=b;h*=1099511628211ULL;}
double cents(double a,double b){return 1200.*std::log2(a/b);}
enum class Stereo{mono,antiphase,leftOnly,rightOnly,dcRight,offbandRight,boundedTransient};
struct Fixture{
    std::string name;double rate=48000.,hz=220.,amplitude=.2,seconds=.12;
    Stereo stereo=Stereo::mono;bool adaptive=true,provisional=true,stableReference=false,weakFundamental=false;
};

struct Summary{
    std::string name;double rate=0.,truth=0.;
    std::uint64_t frames=0,firstModel=0,firstCorrectModel=0,firstProvisionalModel=0,firstConfirmedModel=0;
    std::uint64_t modelSamples=0,provisionalSamples=0,confirmedSamples=0,wrongSamples=0,wrongConfirmed=0;
    std::uint64_t ambiguousSamples=0,lowerUnexcluded=0,provisionalAvailable=0,confirmedAvailable=0;
    std::uint64_t supportDistinct=0,pitchSourceNone=0,referenceLeft=0,referenceRight=0;
    double lastHz=0.,lastError=0.,lastConfidence=0.,periodicRms=0.,transformRms=0.;
    double firstPitchOldest=0.,firstPitchNewest=0.,firstSourceOldest=0.,maxPitchAge=0.;
    std::uint64_t futureReads=0,staleReads=0,filterFailures=0,modelFailures=0,referenceInvalid=0;
    std::uint64_t streamHash=1469598103934665603ULL,allocationCalls=0,deallocationCalls=0;
    int pitchWindow=0,latency=-1,finalReferenceChannel=0;bool adaptive=false,finite=true,supportHonest=true,scoreHonest=true;
    UpperBoundaryPublications boundary;
    void print()const{
        std::cout<<"{\"name\":\""<<name<<"\",\"rate\":"<<rate<<",\"declared_source_fundamental_hz\":"<<truth
          <<",\"frames\":"<<frames<<",\"first_model_sample\":"<<firstModel<<",\"first_correct_model_sample\":"<<firstCorrectModel
          <<",\"first_provisional_model_sample\":"<<firstProvisionalModel<<",\"first_confirmed_model_sample\":"<<firstConfirmedModel
          <<",\"model_samples\":"<<modelSamples<<",\"provisional_samples\":"<<provisionalSamples<<",\"confirmed_samples\":"<<confirmedSamples
          <<",\"wrong_selected_samples\":"<<wrongSamples<<",\"wrong_confirmed_samples\":"<<wrongConfirmed
          <<",\"ambiguous_samples\":"<<ambiguousSamples<<",\"lower_fundamental_unexcluded_samples\":"<<lowerUnexcluded
          <<",\"provisional_available_samples\":"<<provisionalAvailable<<",\"confirmed_available_samples\":"<<confirmedAvailable
          <<",\"pitch_and_source_support_distinct_samples\":"<<supportDistinct<<",\"pitch_source_none_samples\":"<<pitchSourceNone
          <<",\"reference_left_samples\":"<<referenceLeft<<",\"reference_right_samples\":"<<referenceRight
          <<",\"last_hz\":"<<lastHz<<",\"last_error_cents\":"<<lastError<<",\"last_confidence\":"<<lastConfidence
          <<",\"periodic_rms_last_half\":"<<periodicRms<<",\"output_minus_input_rms_last_half\":"<<transformRms
          <<",\"first_pitch_oldest_age\":"<<firstPitchOldest<<",\"first_pitch_newest_age\":"<<firstPitchNewest
          <<",\"first_source_oldest_age\":"<<firstSourceOldest<<",\"maximum_pitch_evidence_age\":"<<maxPitchAge
          <<",\"future_reads\":"<<futureReads<<",\"stale_reads\":"<<staleReads<<",\"filter_failures\":"<<filterFailures
          <<",\"model_failures\":"<<modelFailures<<",\"reference_invalid_frames\":"<<referenceInvalid
          <<",\"stream_hash\":\""<<streamHash<<"\",\"allocation_calls\":"<<allocationCalls
          <<",\"deallocation_calls\":"<<deallocationCalls<<",\"pitch_window\":"<<pitchWindow<<",\"latency_samples\":"<<latency
          <<",\"adaptive\":"<<(adaptive?"true":"false")<<",\"final_reference_channel\":"<<finalReferenceChannel
          <<",\"finite\":"<<(finite?"true":"false")<<",\"support_honest\":"<<(supportHonest?"true":"false")
          <<",\"scores_honest\":"<<(scoreHonest?"true":"false")<<",\"upper_boundary_publications\":";
        boundary.print();std::cout<<"}";
    }
};
void input(const Fixture& f,std::size_t n,float& l,float& r){
    const double t=double(n)/f.rate,a=tau*(f.hz*t+.17);
    const double x=f.amplitude*(f.weakFundamental?.015*std::sin(a)+std::sin(4.*a+.4):std::sin(a));
    l=float(x);r=float(x);
    switch(f.stereo){
    case Stereo::mono:break;
    case Stereo::antiphase:r=-l;break;
    case Stereo::leftOnly:r=0;break;
    case Stereo::rightOnly:l=0;break;
    case Stereo::dcRight:r=3.f;break;
    case Stereo::offbandRight:r=float(1.5*std::sin(tau*(23000.*t+.37)));break;
    case Stereo::boundedTransient:l=((n/128)%2)?-8.f:8.f;r=-l;break;
    }
}
Summary run(const Fixture& f,std::size_t block=37){
    Summary s;s.name=f.name;s.rate=f.rate;s.truth=f.hz;s.frames=std::uint64_t(std::llround(f.rate*f.seconds));s.adaptive=f.adaptive;
    vox::RealtimeSettings settings;settings.adaptivePitchAnalysis=f.adaptive;settings.allowProvisionalPitch=f.provisional;
    settings.analysisReference=f.stableReference?vox::VoiceAnalysisReferencePolicy::stableEnergyChannel:vox::VoiceAnalysisReferencePolicy::legacyMid;
    settings.initializePitchFromFirstEstimate=true;settings.invalidateModelOnUnvoiced=true;
    vox::RealtimeEngine engine;engine.prepare(float(f.rate),settings);
    vox::Controls controls;controls.pitch=12.f;controls.formant=0;controls.mix=1;controls.drive=0;controls.gain=1;
    const auto beforeAlloc=allocations,beforeDealloc=deallocations;
    countAllocations=true;engine.reset(controls);
    double sumPeriodic=0.,sumTransform=0.;std::size_t energyFrames=0;
    for(std::size_t begin=0;begin<s.frames;begin+=block)for(std::size_t n=begin;n<std::min<std::size_t>(s.frames,begin+block);++n){
        float l,r,ol,orr;input(f,n,l,r);engine.tick(l,r,ol,orr,controls);
        const auto o=engine.observation();const auto stems=engine.stems();
        if(f.adaptive)s.boundary.add(engine.lastLocalPitchEvidence(),f.hz,std::size_t(std::ceil(f.rate/1000.)));
        hash(s.streamHash,ol);hash(s.streamHash,orr);hash(s.streamHash,o.sourceHz);hash(s.streamHash,double(o.pitchSource));
        hash(s.streamHash,o.pitchEvidenceOldestAgeSamples);hash(s.streamHash,o.sourceSupportOldestAgeSamples);
        s.finite&=std::isfinite(ol)&&std::isfinite(orr)&&std::isfinite(o.sourceHz)&&std::isfinite(o.pitchEvidenceOldestAgeSamples);
        const bool model=o.modelValid&&o.voiced;
        if(model){
            ++s.modelSamples;if(!s.firstModel)s.firstModel=n+1;
            if(std::abs(cents(o.sourceHz,f.hz))<=20.&&!s.firstCorrectModel){
                s.firstCorrectModel=n+1;s.firstPitchOldest=o.pitchEvidenceOldestAgeSamples;s.firstPitchNewest=o.pitchEvidenceNewestAgeSamples;
                s.firstSourceOldest=o.sourceSupportOldestAgeSamples;
            }
            if(o.pitchProvisional&&!s.firstProvisionalModel)s.firstProvisionalModel=n+1;
            if(o.pitchSource==vox::VoicePitchSource::fullRangeYin&&!s.firstConfirmedModel)s.firstConfirmedModel=n+1;
        }
        s.provisionalSamples+=o.pitchProvisional;
        s.confirmedSamples+=o.pitchSource==vox::VoicePitchSource::fullRangeYin;
        s.ambiguousSamples+=o.pitchIntegerMultipleAmbiguity;
        s.lowerUnexcluded+=o.pitchLowerFundamentalUnexcluded;
        s.provisionalAvailable+=o.pitchProvisionalAvailable;s.confirmedAvailable+=o.pitchConfirmedAvailable;
        s.pitchSourceNone+=o.pitchSource==vox::VoicePitchSource::none;
        s.referenceLeft+=o.analysisReferenceChannel==vox::VoiceAnalysisReferenceChannel::left;
        s.referenceRight+=o.analysisReferenceChannel==vox::VoiceAnalysisReferenceChannel::right;
        if(o.voiced&&std::abs(cents(o.sourceHz,f.hz))>20.){
            ++s.wrongSamples;s.wrongConfirmed+=o.pitchSource==vox::VoicePitchSource::fullRangeYin;
        }
        if(f.adaptive&&o.pitchSource!=vox::VoicePitchSource::none){
            s.supportHonest &= o.pitchEvidenceOldestAgeSamples>=o.pitchEvidenceNewestAgeSamples&&o.pitchEvidenceNewestAgeSamples>=0.
                &&o.pitchEvidenceOldestAgeSamples<double(n+1)&&o.pitchEvidenceAgeSamples>=0.;
            s.supportDistinct+=o.sourceSupportOldestAgeSamples!=o.pitchEvidenceOldestAgeSamples;
            // The separate full-range score remains observable before its
            // second stable estimate. It is not the provisional confidence.
            s.scoreHonest &= !o.pitchProvisional||(o.confidence==0.&&o.pitchLowerFundamentalUnexcluded);
            s.scoreHonest &= std::isfinite(o.pitchYinConfidence)&&o.pitchYinConfidence>=0.&&o.pitchYinConfidence<=1.;
            s.scoreHonest &= o.pitchSource!=vox::VoicePitchSource::fullRangeYin||o.pitchLowerFundamentalUnexcluded;
            s.maxPitchAge=std::max(s.maxPitchAge,double(o.pitchEvidenceAgeSamples));
        }
        if(n>=s.frames/2){sumPeriodic+=double(stems.periodicL)*stems.periodicL+double(stems.periodicR)*stems.periodicR;
            sumTransform+=(double(ol)-l)*(double(ol)-l)+(double(orr)-r)*(double(orr)-r);++energyFrames;}
        s.lastHz=o.sourceHz;s.lastError=cents(o.sourceHz,f.hz);s.lastConfidence=o.confidence;
        s.futureReads=o.futureReadAttempts;s.staleReads=o.staleReadAttempts;s.filterFailures=o.filterFailures;s.modelFailures=o.modelFailures;
        s.referenceInvalid=o.analysisReferenceInvalidFrames;s.pitchWindow=o.pitchWindow;s.latency=engine.latencySamples();
        s.finalReferenceChannel=int(o.analysisReferenceChannel);
    }
    countAllocations=false;s.allocationCalls=allocations-beforeAlloc;s.deallocationCalls=deallocations-beforeDealloc;
    s.periodicRms=std::sqrt(sumPeriodic/(2.*energyFrames));s.transformRms=std::sqrt(sumTransform/(2.*energyFrames));return s;
}
bool resetDeterministic(){
    vox::RealtimeSettings settings;settings.adaptivePitchAnalysis=true;settings.allowProvisionalPitch=true;
    settings.analysisReference=vox::VoiceAnalysisReferencePolicy::stableEnergyChannel;
    settings.initializePitchFromFirstEstimate=true;settings.invalidateModelOnUnvoiced=true;
    vox::RealtimeEngine engine;engine.prepare(48000.f,settings);vox::Controls c;c.pitch=7.f;
    std::uint64_t first=1469598103934665603ULL,second=first;countAllocations=true;
    for(int pass=0;pass<2;++pass){engine.reset(c);auto& h=pass?second:first;
        const auto reset=engine.observation();if(reset.samples||reset.modelValid||reset.pitchSource!=vox::VoicePitchSource::none){countAllocations=false;return false;}
        for(int n=0;n<2400;++n){float x=float(.2*std::sin(tau*(800.*n/48000.+.17))),l,r;engine.tick(x,-x,l,r,c);
            hash(h,l);hash(h,r);const auto o=engine.observation();hash(h,o.sourceHz);hash(h,o.pitchEvidenceOldestAgeSamples);}
    }
    countAllocations=false;return first==second;
}
}
void* operator new(std::size_t n){if(countAllocations)++allocations;if(void* p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void* p)noexcept{if(countAllocations&&p)++deallocations;std::free(p);}
void operator delete[](void* p)noexcept{::operator delete(p);}
void operator delete(void* p,std::size_t)noexcept{::operator delete(p);}
void operator delete[](void* p,std::size_t)noexcept{::operator delete(p);}
int main(){
    std::cout<<std::setprecision(15);std::vector<Summary> cases;
    for(double hz:{65.,800.,1000.})for(int mode=0;mode<3;++mode){
        Fixture f;f.hz=hz;f.adaptive=mode!=0;f.provisional=mode==2;
        f.name=(mode==0?"legacy-":mode==1?"confirmed-only-":"provisional-")+std::to_string(int(hz));cases.push_back(run(f));
    }
    for(auto stereo:{Stereo::antiphase,Stereo::leftOnly,Stereo::rightOnly,Stereo::dcRight,Stereo::offbandRight}){
        const std::string base=stereo==Stereo::antiphase?"antiphase":stereo==Stereo::leftOnly?"left-only":stereo==Stereo::rightOnly?"right-only":stereo==Stereo::dcRight?"dominant-dc-right":"dominant-offband-right";
        for(bool stable:{false,true}){Fixture f;f.name=base+(stable?"-stable":"-mid");f.stereo=stereo;f.stableReference=stable;cases.push_back(run(f));}
    }
    {Fixture f;f.name="weak-fundamental-dominant-fourth";f.hz=110.;f.weakFundamental=true;cases.push_back(run(f));}
    {Fixture f;f.name="bounded-eight-transient";f.hz=187.5;f.stereo=Stereo::boundedTransient;f.stableReference=true;cases.push_back(run(f));}
    for(double rate:{8000.,44100.,96000.,192000.}){Fixture f;f.name="rate-"+std::to_string(int(rate))+"-800";f.rate=rate;f.hz=800.;f.seconds=.06;cases.push_back(run(f));}
    for(double rate:{44100.,88200.}) {
        Fixture f;f.name="upper-boundary-"+std::to_string(int(rate))+"-confirmed-only";
        f.rate=rate;f.hz=1000.;f.provisional=false;f.stableReference=true;cases.push_back(run(f,128));
    }
    bool finite=true,history=true,noAllocation=true,scores=true;
    for(const auto& s:cases){finite&=s.finite;history&=s.supportHonest&&!s.futureReads&&!s.staleReads&&!s.filterFailures&&!s.modelFailures&&s.latency==0;
        noAllocation&=!s.allocationCalls&&!s.deallocationCalls;scores&=s.scoreHonest;}
    Fixture callback;callback.name="callback-antiphase";callback.hz=800.;callback.stereo=Stereo::antiphase;callback.stableReference=true;callback.seconds=.06;
    const auto reference=run(callback,1);bool callbackEqual=true;for(auto block:{37,128,511})callbackEqual&=run(callback,block).streamHash==reference.streamHash;
    const bool reset=resetDeterministic();noAllocation&=allocations==0&&deallocations==0;
    bool invalidReference=false;{vox::RealtimeEngine engine;vox::RealtimeSettings settings;
        settings.analysisReference=static_cast<vox::VoiceAnalysisReferencePolicy>(999);
        try{engine.prepare(48000.f,settings);}catch(const std::invalid_argument&){invalidReference=true;}}
    std::cout<<"{\"contracts\":{\"finite\":"<<(finite?"true":"false")<<",\"past_history_and_queue_zero\":"<<(history?"true":"false")
      <<",\"separate_scores\":"<<(scores?"true":"false")<<",\"no_tick_reset_allocation\":"<<(noAllocation?"true":"false")
      <<",\"callback_independent\":"<<(callbackEqual?"true":"false")<<",\"reset_deterministic\":"<<(reset?"true":"false")
      <<",\"invalid_reference_setting_rejected\":"<<(invalidReference?"true":"false")
      <<"},\"allocation_calls\":"<<allocations<<",\"deallocation_calls\":"<<deallocations<<",\"cases\":[";
    for(std::size_t n=0;n<cases.size();++n){if(n)std::cout<<",";cases[n].print();}std::cout<<"]}\n";
    return finite&&history&&scores&&noAllocation&&callbackEqual&&reset&&invalidReference?0:1;
}
