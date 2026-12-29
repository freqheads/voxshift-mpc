// Matched tracker-only selector study. All fixture/filter/Summary helpers below
// come from the exact maintained 26-case probe copied beside this source.
#define main original_adaptive_probe_main_not_run
#include "fixture-reference.cpp"
#undef main
#define VOXSHIFT_REALTIME_TEST_ACCESS 1
#include "LowLatencyVoiceEngine.h"
#include <sstream>
#include <stdexcept>

namespace vox {
struct RealtimeEngineTestAccess {
    using Section=RealtimeEngine::Section;
    static Section makeSection(double rate,double hz,bool hp){return RealtimeEngine::section(rate,hz,hp);}
};
}

namespace {
struct CurrentAnalysisFilter {
    vox::RealtimeEngineTestAccess::Section hp,lp;
    explicit CurrentAnalysisFilter(double rate):
        hp(vox::RealtimeEngineTestAccess::makeSection(rate,80.,true)),
        lp(vox::RealtimeEngineTestAccess::makeSection(rate,std::min(10000.,rate*.475),false)){}
    double tick(double x){return lp.tick(hp.tick(x));}
};
struct DecisionProof {
    std::uint64_t frames=0,availability=0,source=0,frequency=0,period=0,confidence=0,clocks=0;
    std::uint64_t ambiguity=0,lowerUnexcluded=0,agreement=0;
    static bool different(double a,double b){return std::memcmp(&a,&b,sizeof(double))!=0;}
    void add(const vox::AdaptivePitchEvidence& a,const vox::AdaptivePitchEvidence& b){
        ++frames;availability+=a.available!=b.available;source+=a.source!=b.source;
        frequency+=different(a.frequencyHz,b.frequencyHz);period+=different(a.periodSamples,b.periodSamples);
        confidence+=different(a.yinConfidence,b.yinConfidence)||different(a.crossingConsistency,b.crossingConsistency)||different(a.waveformAgreement,b.waveformAgreement);
        clocks+=a.evidenceSample!=b.evidenceSample||a.evidenceAgeSamples!=b.evidenceAgeSamples||
            a.totalRequiredHistorySamples!=b.totalRequiredHistorySamples||a.waveformRequiredHistorySamples!=b.waveformRequiredHistorySamples||
            a.crossingHistorySamples!=b.crossingHistorySamples||different(a.crossingObservedSpanSamples,b.crossingObservedSpanSamples)||
            different(a.supportOldestAgeSamples,b.supportOldestAgeSamples)||different(a.supportNewestAgeSamples,b.supportNewestAgeSamples)||
            a.periodMultiple!=b.periodMultiple||a.supportingIntervals!=b.supportingIntervals;
        ambiguity+=a.integerMultipleAmbiguity!=b.integerMultipleAmbiguity;
        lowerUnexcluded+=a.lowerFundamentalUnexcluded!=b.lowerFundamentalUnexcluded;
        agreement+=a.agreeingCandidates!=b.agreeingCandidates;
    }
    void print()const{
        std::cout<<"{\"frames\":"<<frames<<",\"availability_mismatches\":"<<availability<<",\"source_mismatches\":"<<source
            <<",\"frequency_bit_mismatches\":"<<frequency<<",\"period_bit_mismatches\":"<<period
            <<",\"confidence_bit_mismatches\":"<<confidence<<",\"clock_support_mismatches\":"<<clocks
            <<",\"ambiguity_diagnostic_mismatches\":"<<ambiguity<<",\"lower_unexcluded_diagnostic_mismatches\":"<<lowerUnexcluded
            <<",\"agreement_diagnostic_mismatches\":"<<agreement<<"}";
    }
};
struct RawProof {
    std::uint64_t scalarComparisons=0,curveComparisons=0,mismatches=0;
    std::string firstField;
    std::size_t firstSample=0;
    template<class T> void same(const char* name,const T& a,const T& b,std::size_t sample){
        ++scalarComparisons;
        if(std::memcmp(&a,&b,sizeof(T))){++mismatches;if(firstField.empty()){firstField=name;firstSample=sample;}}
    }
    void yin(const dsp_lab::runtime::RollingYinResult& a,const dsp_lab::runtime::RollingYinResult& b,std::size_t n){
#define MATCH(field) same(#field,a.field,b.field,n)
        MATCH(ready);MATCH(voiced);MATCH(updated);MATCH(frequencyHz);MATCH(periodSamples);
        MATCH(confidence);MATCH(rms);MATCH(samplesSeen);MATCH(estimateSample);
#undef MATCH
    }
};
struct Extra {
    std::uint64_t samples=0,active=0,inconclusiveActive=0,wrongSelected35=0,wrongConfirmed35=0;
    std::uint64_t tailSelected=0,tailConfirmed=0,activeSelected=0,activeConfirmed=0;
    std::uint64_t octaveSelected=0,octaveConfirmed=0;
    void add(const Result& r,double truth,bool tail){
        ++samples;
        if(truth>0.){
            ++active;activeSelected+=r.selected.available;activeConfirmed+=r.confirmed.available;
            inconclusiveActive+=!r.selected.available;
            if(r.selected.available){const double e=std::abs(cents(r.selected.frequencyHz,truth));wrongSelected35+=e>35.;octaveSelected+=e>=1050.&&e<=1350.;}
            if(r.confirmed.available){const double e=std::abs(cents(r.confirmed.frequencyHz,truth));wrongConfirmed35+=e>35.;octaveConfirmed+=e>=1050.&&e<=1350.;}
        }
        if(tail){tailSelected+=r.selected.available;tailConfirmed+=r.confirmed.available;}
    }
    void print()const{
        std::cout<<"{\"samples\":"<<samples<<",\"active_truth_frames\":"<<active
            <<",\"active_selected_available\":"<<activeSelected<<",\"active_confirmed_available\":"<<activeConfirmed
            <<",\"active_selected_inconclusive\":"<<inconclusiveActive
            <<",\"wrong_selected_over35c\":"<<wrongSelected35<<",\"wrong_confirmed_over35c\":"<<wrongConfirmed35
            <<",\"selected_octave_error_frames\":"<<octaveSelected<<",\"confirmed_octave_error_frames\":"<<octaveConfirmed
            <<",\"selected_during_tail\":"<<tailSelected<<",\"confirmed_during_tail\":"<<tailConfirmed<<"}";
    }
};

void matched(const Fixture& fixture,int channel,bool legacy,RawProof& proof){
    vox::AdaptiveVoiceSettings settings;
    settings.sampleRate=fixture.rate;settings.preferStableYinOnCrossingConflict=true;
    settings.minimumLowNoteWindowPeriods=legacy?0.:1.;
    settings.yinSelection=vox::VoiceYinSelection::earliestNearGlobalMinimum;
    Tracker nearGlobal,first;nearGlobal.prepare(settings);
#if VOXSHIFT_PARABOLIC47_CANDIDATE
    settings.yinSelection=vox::VoiceYinSelection::earliestNearRefinedGlobalMinimum;first.prepare(settings);
#else
    settings.yinSelection=vox::VoiceYinSelection::firstThreshold;first.prepare(settings);
#endif
    CurrentAnalysisFilter filter(fixture.rate);
    Summary a,b;a.name=b.name=fixture.name;a.rate=b.rate=fixture.rate;a.truth=b.truth=fixture.hz;
    if(fixture.kind==Kind::noise||fixture.kind==Kind::dc)a.truth=b.truth=0.;
    Extra ea,eb;
    DecisionProof selectedProof,confirmedProof;
    const std::size_t body=std::size_t(std::lround(fixture.rate*.12));
    const std::size_t tail=std::size_t(std::lround(fixture.rate*.04)),length=body+tail;
    double phase=fixture.phase+(channel?.5:0.);
    std::uint32_t rng=0x12345678U;
    std::uint64_t inputHash=1469598103934665603ULL;
    const auto beforeMismatch=proof.mismatches;
    std::size_t previousClock=0;
    for(std::size_t n=0;n<length;++n){
        const double t=double(n)/fixture.rate;
        double target=fixture.hz,level=fixture.amplitude*(channel?.81:1.);
        if(fixture.kind==Kind::transition&&t>=.06)target=800.;
        if(fixture.kind==Kind::reacquisition){if(t>=.04&&t<.07)level=0.;if(t>=.07)target=660.;}
        if(fixture.name=="vibrato-220")target=fixture.hz*std::exp2((35.*std::sin(tau*5.*t))/1200.);
        if(n>=body)level=0.;
        const double angle=tau*phase;
        double x=std::sin(angle);
        switch(fixture.kind){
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
        x=level*x+(n<body?fixture.dc:0.);
        double analysis=filter.tick(x);
        if(fixture.name=="invalid-reset-220"){
            if(n==body/3)analysis=std::numeric_limits<double>::quiet_NaN();
            if(n==2*body/3)analysis=17.;
        }
        hashDouble(inputHash,analysis);
        const auto& ra=nearGlobal.tick(analysis);const auto& rb=first.tick(analysis);
        selectedProof.add(ra.selected,rb.selected);confirmedProof.add(ra.confirmed,rb.confirmed);
        proof.same("samplesSeen",ra.samplesSeen,rb.samplesSeen,n);
        proof.yin(ra.fullRange,rb.fullRange,n);
        proof.same("windowSamples",ra.fullRangeWindowSamples,rb.fullRangeWindowSamples,n);
        proof.same("historySamples",ra.fullRangeRequiredHistorySamples,rb.fullRangeRequiredHistorySamples,n);
        const bool snapshot=n==0||ra.fullRange.updated||rb.fullRange.updated||ra.samplesSeen<=previousClock;
        if(snapshot){
            proof.same("minimumLag",nearGlobal.minimumYinLag(),first.minimumYinLag(),n);
            proof.same("maximumLag",nearGlobal.maximumYinLag(),first.maximumYinLag(),n);
            for(std::size_t lag=0;lag<=nearGlobal.maximumYinLag()+1;++lag){
                const double va=nearGlobal.normalizedDifferenceAtLag(lag),vb=first.normalizedDifferenceAtLag(lag);
                ++proof.curveComparisons;proof.same("normalizedCurve",va,vb,n);
            }
        }
        previousClock=ra.samplesSeen;
        const double truth=level==0.?0.:target;
        a.add(ra,n+1,truth);b.add(rb,n+1,truth);ea.add(ra,truth,n>=body);eb.add(rb,truth,n>=body);
        if(level==0.){a.selectedDuringSilence+=ra.selected.available;a.confirmedDuringSilence+=ra.confirmed.available;b.selectedDuringSilence+=rb.selected.available;b.confirmedDuringSilence+=rb.confirmed.available;}
        const bool changed=(fixture.kind==Kind::transition&&t>=.06)||(fixture.kind==Kind::reacquisition&&t>=.07);
        if(changed&&truth>0.){
            if(ra.selected.available&&std::abs(cents(ra.selected.frequencyHz,truth))<=20.&&!a.firstCorrectAfterChange)a.firstCorrectAfterChange=n+1;
            if(rb.selected.available&&std::abs(cents(rb.selected.frequencyHz,truth))<=20.&&!b.firstCorrectAfterChange)b.firstCorrectAfterChange=n+1;
            if(ra.confirmed.available&&std::abs(cents(ra.confirmed.frequencyHz,truth))<=20.&&!a.firstConfirmedAfterChange)a.firstConfirmedAfterChange=n+1;
            if(rb.confirmed.available&&std::abs(cents(rb.confirmed.frequencyHz,truth))<=20.&&!b.firstConfirmedAfterChange)b.firstConfirmedAfterChange=n+1;
        }
    }
    std::cout<<"{\"id\":\""<<fixture.name<<"\",\"rate\":"<<fixture.rate<<",\"channel\":"<<channel
        <<",\"cohort\":\""<<(legacy?"legacy_short_window_adverse_control":"current_window")
        <<"\",\"body_frames\":"<<body<<",\"tail_frames\":"<<tail<<",\"input_analysis_hash\":\""<<inputHash
        <<"\",\"raw_mismatches\":"<<(proof.mismatches-beforeMismatch)<<",\"near_global\":{";
    std::cout<<"\"original_summary\":";a.print();std::cout<<",\"classification\":";ea.print();
    std::cout<<"},\"first_threshold\":{\"original_summary\":";b.print();std::cout<<",\"classification\":";eb.print();
    std::cout<<"},\"decision_comparison\":{\"selected\":";selectedProof.print();std::cout<<",\"confirmed\":";confirmedProof.print();std::cout<<"}}";
}
}

int original90_selector47_capture(){
    try{
        std::ostringstream captured;auto* previous=std::cout.rdbuf(captured.rdbuf());
        struct RestoreOutput{std::streambuf* buffer;~RestoreOutput(){std::cout.rdbuf(buffer);}} restore{previous};
        std::cout<<std::setprecision(17)<<"{\"schema\":\"voxshift-selector43-matched-synthetic-v1\",\"cases\":[";
        RawProof proof;std::size_t count=0;
        auto emit=[&](const Fixture& f,int channel,bool legacy){if(count++)std::cout<<",";matched(f,channel,legacy,proof);};
        for(double rate:{44100.,48000.})for(int channel:{0,1}){
            for(double hz:{65.,80.,110.,220.,400.,800.,1000.})emit({"sine-"+std::to_string(int(hz)),Kind::sine,rate,hz},channel,false);
            for(const auto& f:std::vector<Fixture>{
                {"harmonic-rich-110",Kind::harmonic,rate,110.},{"missing-H2-H3-110",Kind::missing,rate,110.},
                {"weak-F0-dominant-H4-110",Kind::weakFundamental,rate,110.},{"noise",Kind::noise,rate},
                {"constant-dc",Kind::dc,rate,220.,.2,.3},{"dc-plus-sine",Kind::sine,rate,220.,.2,.3,.62},
                {"amplitude-low",Kind::sine,rate,800.,.003,0.,.81},{"amplitude-below-hysteresis",Kind::sine,rate,800.,.0001,0.,.81},
                {"amplitude-modulated",Kind::am,rate,220.},{"transition-110-to-800",Kind::transition,rate,110.},
                {"reacquisition-220-gap-660",Kind::reacquisition,rate,220.},{"vibrato-220",Kind::sine,rate,220.},
                {"invalid-reset-220",Kind::sine,rate,220.}})emit(f,channel,false);
        }
        for(int channel:{0,1})for(double hz:{65.,1000.})emit({"endpoint-"+std::to_string(int(hz)),Kind::sine,192000.,hz},channel,false);
        for(int channel:{0,1})for(double hz:{65.,110.,220.})emit({"legacy-sine-"+std::to_string(int(hz)),Kind::sine,48000.,hz},channel,true);
        std::cout<<"],\"case_count\":"<<count<<",\"raw_proof\":{\"scalar_comparisons\":"<<proof.scalarComparisons
            <<",\"curve_comparisons\":"<<proof.curveComparisons<<",\"mismatches\":"<<proof.mismatches
            <<",\"first_field\":\""<<proof.firstField<<"\",\"first_sample\":"<<proof.firstSample<<"}}\n";
        std::cout.rdbuf(previous);const auto body=captured.str();std::cout<<body;std::cerr<<body;
        return 0;
    }catch(const std::exception& e){std::cerr<<"selector43 failure: "<<e.what()<<"\n";return 2;}
}
