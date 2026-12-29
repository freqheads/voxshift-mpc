// SOURCE-ONLY tracker component proposal. Root review is required before execution.
// The unchanged old68 fixture source supplies its enums, actual filter and old helpers.
#define main preserved_old68_entry54
#define VOXSHIFT_HYSTERESIS44_CANDIDATE 0
#include "fixture/confidence_release44.cpp"
#undef main
#define vox vox_original54
#include "original/AdaptiveVoiceTracker.h"
#undef vox
#include <fstream>

#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55
namespace vox {
struct AdaptiveVoiceTrackerTestAccess {
    static dsp_lab::runtime::PeriodShapeEvidence shape(const AdaptiveVoiceTracker& t,double p,std::size_t b) {
        return t.crossings_.periodShapeEvidence(p,b);
    }
};
}
#endif

namespace {
constexpr std::array<double,5> partialHz54{{80.,220.,240.,330.,440.}};
template<class A,class B> void evidence54(PairProof& p,const A& a,const B& b) {
#define C(f) p.entry(a.f,b.f)
    C(available);p.entry(static_cast<unsigned>(a.source),static_cast<unsigned>(b.source));C(frequencyHz);C(periodSamples);C(yinConfidence);C(crossingConsistency);C(waveformAgreement);
    C(evidenceSample);C(evidenceAgeSamples);C(waveformRequiredHistorySamples);C(crossingHistorySamples);C(totalRequiredHistorySamples);
    C(crossingObservedSpanSamples);C(supportOldestAgeSamples);C(supportNewestAgeSamples);C(periodMultiple);C(supportingIntervals);C(agreeingCandidates);
    C(integerMultipleAmbiguity);C(lowerFundamentalUnexcluded);
#undef C
}
template<class A,class B> void crossing54(PairProof& p,const A& a,const B& b) {
#define C(f) p.entry(a.f,b.f)
    C(updated);C(crossingDetected);C(samplesSeen);C(crossingEndingSample);C(crossingFraction);C(lastIntervalSamples);
    C(meanIntervalSamples);C(relativeIntervalSpread);C(intervalCount);C(candidateCount);
    for(std::size_t i=0;i<a.candidates.size();++i){const auto& x=a.candidates[i];const auto& y=b.candidates[i];
#define D(f) p.entry(x.f,y.f)
        D(periodSamples);D(frequencyHz);D(periodMultiple);D(supportingIntervals);D(crossingSupported);D(crossingConfidence);
        D(requiredComparisonPairs);D(comparedPairs);D(requiredHistorySamples);D(waveformReady);D(normalizedDifference);D(waveformConfidence);
#undef D
    }
#undef C
}
template<class A,class B> void legacy54(PairProof& p,const A& a,const B& b) {
    p.yin(a.fullRange,b.fullRange,false);p.yin(a.fullRangeSelection,b.fullRangeSelection,true);
    evidence54(p,a.provisional,b.provisional);evidence54(p,a.confirmed,b.confirmed);evidence54(p,a.selected,b.selected);crossing54(p,a.crossings,b.crossings);
#define C(f) p.entry(a.f,b.f)
    C(updated);C(samplesSeen);C(yinGlobalMinimum);C(yinRefinedGlobalMinimum);C(yinSelectedLag);C(yinNearMinimumTroughs);
    C(fullRangeRequiredHistorySamples);C(fullRangeWindowSamples);C(stableYinEstimates);C(strongCrossingCandidates);C(crossingYinConflict);C(confirmedDespiteCrossingConflict);
#undef C
}
struct Component54 {
    vox_original54::AdaptiveVoiceTracker baseline;
    vox::AdaptiveVoiceTracker candidate;
    AnalysisFilter filter;
    PairProof proof;
    std::vector<std::array<std::uint64_t,5>> partialPrefix{{}};
    std::vector<std::uint64_t> nonzeroPrefix{0};
    std::uint64_t frames=0,shapeFrames=0,routeFrames=0,routeCorrect=0,routeWrong35=0,routePhysicalInvalid=0,routeLongerPhysical=0;
    std::uint64_t routeCurrentSilent=0,routeRawSupportSilent=0,routeNoiseOnly=0,routeNoiseContaminated=0,observedQueries=0,queryMaxPairs=0;
    std::uint64_t freshCrossings=0,crossingsWithoutShape=0,queryUnavailable=0,queryRmsRejected=0,queryCorrelationRejected=0,queryPassing=0;
    std::array<std::uint64_t,9> queryHistogram{};
    std::int64_t firstShape=-1,firstUseful=-1,firstConfirmed=-1,firstConfirmedCorrect=-1;
    std::vector<std::array<double,8>> firstNewRouteWitnesses;
    std::uint64_t previousEvidence=0;double previousPeriod=0.;bool previousShape=false;
    std::size_t epochStart=0;double rate;
    std::ofstream raw,analysis;
    Component54(double sampleRate,const std::string& prefix):filter(sampleRate),rate(sampleRate),
        raw(prefix+"-input.f32",std::ios::binary),analysis(prefix+"-analysis.f64",std::ios::binary) {
        require(bool(raw)&&bool(analysis),"Unable to open owned input/analysis provenance files");
        vox_original54::AdaptiveVoiceSettings original;original.sampleRate=rate;original.preferStableYinOnCrossingConflict=true;
        original.yinSelection=vox_original54::VoiceYinSelection::earliestNearGlobalMinimum;baseline.prepare(original);
        vox::AdaptiveVoiceSettings current;current.sampleRate=rate;current.preferStableYinOnCrossingConflict=true;
        current.yinSelection=vox::VoiceYinSelection::earliestNearGlobalMinimum;candidate.prepare(current);
    }
    void tick(std::size_t n,float input,double filtered,double truth,const std::array<bool,5>& active,bool noiseOnly,bool contaminated) {
        raw.write(reinterpret_cast<const char*>(&input),sizeof(input));analysis.write(reinterpret_cast<const char*>(&filtered),sizeof(filtered));
        auto prefix=partialPrefix.back();for(std::size_t i=0;i<prefix.size();++i)prefix[i]+=active[i];partialPrefix.push_back(prefix);
        nonzeroPrefix.push_back(nonzeroPrefix.back()+(input!=0.f));
        const auto& a=baseline.tick(filtered);const auto& b=candidate.tick(filtered);legacy54(proof,a,b);
        if(a.fullRange.updated||b.fullRange.updated)for(std::size_t lag=0;lag<=baseline.maximumYinLag()+1;++lag){
            ++proof.curveComparisons;proof.mismatches+=!sameBits(baseline.normalizedDifferenceAtLag(lag),candidate.normalizedDifferenceAtLag(lag));}
        require(proof.mismatches==0,"Shape query changed legacy raw/curve/selection/confirmation state");++frames;
        if(!a.samplesSeen){epochStart=n+1;previousShape=false;}
        if(a.confirmed.available){if(firstConfirmed<0)firstConfirmed=n;if(truth>0.&&cents(a.confirmed.frequencyHz,truth)<=35.&&firstConfirmedCorrect<0)firstConfirmedCorrect=n;}
#if VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55
        const auto& s=b.guardedPeriod55;
        require(b.guardedPeriod55Queries<=1,"Guarded query work exceeded one candidate bound");queryHistogram[b.guardedPeriod55Queries]++;
        if(b.crossings.updated&&b.crossings.crossingDetected){++freshCrossings;crossingsWithoutShape+=!s.available;}
        if(b.guardedPeriod55Queries){
            const auto q=vox::AdaptiveVoiceTrackerTestAccess::shape(candidate,b.fullRangeSelection.periodSamples,std::size_t(std::ceil(rate/65.)));
            queryMaxPairs=std::max<std::uint64_t>(queryMaxPairs,q.comparisonPairs);
            if(!q.available)++queryUnavailable;else if(q.newestRms<=1.e-5||q.delayedRms<=1.e-5)++queryRmsRejected;
            else if(q.correlation<.975)++queryCorrelationRejected;else ++queryPassing;
        }
        observedQueries+=b.guardedPeriod55Queries;
        if(s.available){
            ++shapeFrames;if(firstShape<0)firstShape=n;
            require(s.source==vox::VoicePitchSource::guardedPeriodSupport55&&s.yinConfidence==0.&&s.integerMultipleAmbiguity&&s.lowerFundamentalUnexcluded,"Guarded support manufactured F0 certainty");
            require(s.frequencyHz==b.fullRangeSelection.frequencyHz&&s.periodSamples==b.fullRangeSelection.periodSamples,"Shape chose F0 instead of selected full-range YIN");
            require(b.fullRange.voiced&&b.fullRangeSelection.voiced&&b.fullRange.confidence>=.90&&b.fullRangeSelection.confidence>=.90&&
                b.fullRange.samplesSeen==b.samplesSeen&&b.fullRangeSelection.samplesSeen==b.samplesSeen&&
                b.fullRange.estimateSample==b.fullRangeSelection.estimateSample&&b.fullRangeSelection.estimateSample==b.guardedPeriod55YinEvidenceSample&&
                b.samplesSeen>=b.guardedPeriod55YinEvidenceSample&&b.samplesSeen-b.guardedPeriod55YinEvidenceSample<std::size_t(std::max(1.,std::round(rate/1500.)))&&
                b.fullRange.estimateSample>=b.fullRangeRequiredHistorySamples,"Guarded YIN history/identity/freshness failed");
            require(b.samplesSeen>=s.evidenceSample&&s.evidenceAgeSamples==b.samplesSeen-s.evidenceSample&&double(s.evidenceAgeSamples)<s.periodSamples&&
                b.samplesSeen>=b.guardedPeriod55CrossingEvidenceSample&&double(b.samplesSeen-b.guardedPeriod55CrossingEvidenceSample)<b.guardedPeriod55CrossingPeriodSamples,"Guarded strict expiry violated");
            require(s.frequencyHz>=110.&&s.frequencyHz<=1000.,"Guarded route bypassed global below-gate competition");
            require(s.evidenceSample!=b.samplesSeen||((b.crossings.updated&&b.crossings.crossingDetected)||(b.fullRange.updated&&b.fullRange.estimateSample==b.samplesSeen)),"Guarded route renewed without fresh observation");
            const bool newlyRouted=!b.confirmed.available;
            if(newlyRouted){
                ++routeFrames;const bool correct=truth>0.&&cents(s.frequencyHz,truth)<=35.;routeCorrect+=correct;routeWrong35+=truth>0.&&!correct;
                if(correct&&firstUseful<0)firstUseful=n;
                const auto oldest=std::size_t(std::ceil(s.supportOldestAgeSamples));const auto begin=std::max(epochStart,n>oldest?n-oldest:std::size_t(0));
                bool physical=true,hasPartial=false;for(std::size_t i=0;i<active.size();++i)if(partialPrefix[n+1][i]!=partialPrefix[begin][i]){
                    hasPartial=true;const double k=std::round(partialHz54[i]/s.frequencyHz);
                    physical=physical&&k>=1.&&std::abs(1200.*std::log2(partialHz54[i]/(k*s.frequencyHz)))<=35.;}
                const bool rawSilent=nonzeroPrefix[n+1]==nonzeroPrefix[begin];
                routePhysicalInvalid+=hasPartial&&!physical;routeLongerPhysical+=hasPartial&&physical&&!correct;
                routeCurrentSilent+=!(truth>0.);routeRawSupportSilent+=rawSilent;routeNoiseOnly+=noiseOnly;routeNoiseContaminated+=contaminated;
                if(firstNewRouteWitnesses.size()<8)firstNewRouteWitnesses.push_back({double(n),s.frequencyHz,double(s.evidenceAgeSamples),s.periodSamples,double(s.totalRequiredHistorySamples),double(correct),double(hasPartial&&physical),double(rawSilent)});
            }
        }
        previousShape=s.available;previousEvidence=s.evidenceSample;previousPeriod=s.periodSamples;
#else
        (void)noiseOnly;(void)contaminated;
#endif
    }
    void print(const std::string& id,double phase,double noise) {
        raw.close();analysis.close();require(bool(raw)&&bool(analysis),"Provenance write failed");
        std::cout<<"{\"id\":\""<<id<<"\",\"rate\":"<<rate<<",\"phase_cycles\":"<<phase<<",\"noise_peak\":"<<noise
            <<",\"frames\":"<<frames<<",\"legacy_raw_comparisons\":"<<proof.rawComparisons<<",\"legacy_entry_comparisons\":"<<proof.entryComparisons
            <<",\"legacy_curve_comparisons\":"<<proof.curveComparisons<<",\"legacy_mismatches\":"<<proof.mismatches
            <<",\"shape_frames\":"<<shapeFrames<<",\"hypothetical_transpose_route_frames_without_legacy_confirmation\":"<<routeFrames
            <<",\"route_correct_observable_F0_over35c_gate\":"<<routeCorrect<<",\"route_wrong_observable_F0_over35c\":"<<routeWrong35
            <<",\"route_invalid_known_component_period\":"<<routePhysicalInvalid<<",\"route_valid_longer_component_period_wrong_F0\":"<<routeLongerPhysical
            <<",\"route_current_source_unpitched_or_silent\":"<<routeCurrentSilent<<",\"route_complete_raw_support_silent\":"<<routeRawSupportSilent
            <<",\"route_noise_only\":"<<routeNoiseOnly<<",\"route_noise_contaminated\":"<<routeNoiseContaminated
            <<",\"first_shape_frame\":"<<firstShape<<",\"first_correct_shape_without_legacy_frame\":"<<firstUseful
            <<",\"first_legacy_confirmed_frame\":"<<firstConfirmed<<",\"first_correct_legacy_confirmed_frame\":"<<firstConfirmedCorrect
            <<",\"fresh_crossings\":"<<freshCrossings<<",\"fresh_crossings_without_shape\":"<<crossingsWithoutShape<<",\"queries\":"<<observedQueries
            <<",\"query_max_pairs\":"<<queryMaxPairs<<",\"query_unavailable\":"<<queryUnavailable<<",\"query_RMS_rejected\":"<<queryRmsRejected
            <<",\"query_correlation_rejected\":"<<queryCorrelationRejected<<",\"query_passing\":"<<queryPassing<<",\"query_count_histogram\":[";
        for(std::size_t i=0;i<queryHistogram.size();++i){if(i)std::cout<<",";std::cout<<queryHistogram[i];}
        std::cout<<"],\"first_eight_new_route_witnesses\":[";for(std::size_t i=0;i<firstNewRouteWitnesses.size();++i){if(i)std::cout<<",";std::cout<<"[";
            for(std::size_t j=0;j<8;++j){if(j)std::cout<<",";std::cout<<firstNewRouteWitnesses[i][j];}std::cout<<"]";}
        std::cout<<"]}";
    }
};

void runOld54(const Case& c,double rate,double initialPhase,const std::string& prefix) {
    Component54 e(rate,prefix);auto& baseline=e.baseline;auto& candidate=e.candidate;auto& filter=e.filter;Summary a,b;
    std::uint32_t rng=0x12345678U;double phase=initialPhase;const auto frames=std::size_t(std::lround(1.2*rate));
    for(std::size_t n=0;n<frames;++n){
        const double t=double(n)/rate; const bool burst=t>=.45&&t<.75;
        const bool changed=(c.kind==Kind::note||c.kind==Kind::noteNoise)&&t>=.60;
        const double hz=changed?330.:220.; double tone=.2*std::sin(tau*phase);
        if(c.kind==Kind::noiseOnly||(c.kind==Kind::silence&&t>=.45&&t<.95))tone=0.;
        rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;
        const double noise=double(rng)/2147483648.-1.;
        double envelope=0.;
        if(burst)envelope=.5-.5*std::cos(.5*tau*std::clamp(std::min((t-.45)/.01,(.75-t)/.01),0.,1.));
        if(c.kind==Kind::coldNoise||c.kind==Kind::noiseOnly)envelope=1.;
        const float input=float(tone+c.noise*envelope*noise); double analysis=filter.tick(input);
        phase+=hz/rate;phase-=std::floor(phase);
        if(c.kind==Kind::reset&&n==std::size_t(std::lround(.60*rate))) {
            baseline.reset();candidate.reset();
            require(!baseline.result().selected.available&&!candidate.result().selected.available&&
                baseline.result().samplesSeen==0&&candidate.result().samplesSeen==0,"explicit reset retained note/clock");
#if VOXSHIFT_HYSTERESIS44_CANDIDATE
            require(!candidate.result().confirmedByConfidenceHysteresis&&!candidate.result().confidenceReleaseSelection.voiced,
                "explicit reset retained confidence release");
#endif
            ++a.resetChecks;++b.resetChecks;
        }
        if(c.kind==Kind::invalid&&n==std::size_t(std::lround(.60*rate)))analysis=std::numeric_limits<double>::quiet_NaN();
        if(c.kind==Kind::invalid&&n==std::size_t(std::lround(.80*rate)))analysis=17.;
        if(c.kind==Kind::reset&&n==std::size_t(std::lround(.60*rate))){e.epochStart=n;e.previousShape=false;}
        const bool toneActive=c.kind!=Kind::noiseOnly&&!(c.kind==Kind::silence&&t>=.45&&t<.95);
        std::array<bool,5> active{};active[changed?3:1]=toneActive;
        e.tick(n,input,analysis,toneActive?hz:0.,active,c.kind==Kind::noiseOnly,c.noise>0.&&envelope>0.);
    }
    e.print(c.id,initialPhase,c.noise);
}
void runNew54(const std::string& id,double phase,const std::string& path,const std::string& prefix) {
    Component54 e(44100.,prefix);std::ifstream in(path,std::ios::binary);require(bool(in),"Missing frozen new-control Float32 input");
    std::vector<float> values(8820);in.read(reinterpret_cast<char*>(values.data()),std::streamsize(values.size()*sizeof(float)));
    require(in.gcount()==std::streamsize(values.size()*sizeof(float))&&in.peek()==std::char_traits<char>::eof(),"New-control frame count differs");
    for(std::size_t n=0;n<values.size();++n){std::array<bool,5> active{};double truth=0.;
        if(n>=882&&n<6174){
            if(id=="weak220-strong440"){active[1]=active[4]=true;truth=220.;}
            else if(id=="weak80-strong240-below-gate"){active[0]=active[2]=true;truth=80.;}
            else {active[4]=true;truth=440.;}
        }
        const float input=values[n];const double analysis=e.filter.tick(input);e.tick(n,input,analysis,truth,active,false,false);
    }
    e.print(id,phase,0.);
}
}
int main(int argc,char** argv) {
    try {
        require(argc==3,"Usage: tracker54 NEW_INPUT_DIRECTORY OWNED_OUTPUT_PREFIX");
        std::vector<Case> cases{{"clean220",Kind::clean}};
        for(double level:{0.,.04,.06,.07,.08,.09,.10,.12,.16})cases.push_back({"burst220-"+std::to_string(level),Kind::burst,level});
        cases.push_back({"cold220-noise010",Kind::coldNoise,.10});cases.push_back({"true-silence-reacquisition",Kind::silence});
        cases.push_back({"true-note330",Kind::note});cases.push_back({"true-note330-in-noise",Kind::noteNoise,.10});
        cases.push_back({"explicit-reset-in-noise",Kind::reset,.10});cases.push_back({"invalid-epoch-reset",Kind::invalid});
        cases.push_back({"pure-noise",Kind::noiseOnly,.16});
        std::cout<<std::setprecision(17)<<"{\"schema\":\"voxshift-guarded55-tracker-component-v1\",\"enabled\":"<<VOXSHIFT_TEST_GUARDED_PERIOD_ADMISSION55<<",\"cases\":[";
        unsigned count=0;for(double rate:{44100.,48000.})for(double phase:{0.,.25})for(const auto& c:cases){if(count)std::cout<<",";runOld54(c,rate,phase,std::string(argv[2])+"-"+std::to_string(count));++count;}
        for(unsigned p=0;p<2;++p)for(const std::string id:{"ramped440-shape","weak220-strong440","absent220-only440","weak80-strong240-below-gate"}){
            if(count)std::cout<<",";runNew54(id,p?.25:0.,std::string(argv[1])+"/"+id+"-phase"+std::to_string(p)+".f32",std::string(argv[2])+"-"+std::to_string(count));++count;}
        std::cout<<"],\"case_count\":"<<count<<",\"engine_samples\":0,\"output_audio_rendered\":false,\"device_action\":false,\"CPU_timing_scored\":false}\n";return 0;
    }catch(const std::exception& error){std::cerr<<"guarded55 tracker component: "<<error.what()<<"\n";return 2;}
}
