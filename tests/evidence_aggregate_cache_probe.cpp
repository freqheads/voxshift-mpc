// Reuse the complete field/curve serializer and chronological agreement cases.
// Add explicit aggregate-expiry boundary controls; no struct-padding comparison.
// SPDX-License-Identifier: MIT
#define main agreement_memo_probe_main
#include "agreement_cents_memo_probe.cpp"
#undef main

namespace {
std::uint64_t aggregateEligibleFrames=0,aggregateExpiryFrames=0;
void aggregateBoundaries(bool preferStable) {
    Tracker tracker;vox::AdaptiveVoiceSettings settings;settings.sampleRate=44100.;
    settings.preferStableYinOnCrossingConflict=preferStable;tracker.prepare(settings);
    // Deliberately injected policy-boundary seam, not acquired F0 evidence.
    // No subsequent crossing or YIN publication occurs during these 102 ticks.
    auto& c=const_cast<dsp_lab::runtime::CrossingPeriodResult&>(tracker.crossings_.result());
    c.samplesSeen=100;c.crossingEndingSample=100;c.crossingFraction=.25;
    c.meanIntervalSamples=50.25;c.intervalCount=2;c.candidateCount=2;
    for(unsigned slot=0;slot<2;++slot){
        auto& p=c.candidates[slot];p.periodSamples=50.25*(slot+1);
        p.frequencyHz=44100./p.periodSamples;p.periodMultiple=slot+1;p.supportingIntervals=2;
        p.crossingSupported=true;p.crossingConfidence=1.;p.waveformReady=true;
        p.normalizedDifference=0.;p.waveformConfidence=1.;
        p.requiredHistorySamples=std::size_t(2.*std::ceil(p.periodSamples))+1;
    }
    tracker.result_.samplesSeen=100;tracker.crossingEvidenceSample_=100;
    auto& y=tracker.result_.fullRangeSelection;y.ready=y.voiced=true;
    y.frequencyHz=220.;y.periodSamples=44100./220.;y.confidence=1.;y.estimateSample=90;
    tracker.stable_=settings.stableYinEstimates;tracker.previousYinHz_=220.;
    for(std::uint64_t age=1;age<=102;++age){
#if VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE
        const bool wasValid=tracker.aggregateValid_;
        const auto previousExpiry=tracker.aggregateNextExpiryAge_;
#endif
        const auto& result=tracker.tick(0.);
        require(!result.crossings.updated&&!result.fullRange.updated,"Injected seam unexpectedly published detector evidence");
        const std::size_t active=age<=50?2:age<=100?1:0;
        require(result.strongCrossingCandidates==active,"Literal candidate expiry boundary changed");
        require(result.provisional.available==(active>0),"Provisional expiry boundary changed");
        require(result.confirmed.available==(preferStable||active==0),"Conflict/confirmation boundary changed");
        if(result.provisional.available)require(result.provisional.evidenceAgeSamples==age,"Provisional age is stale");
        if(result.confirmed.available)require(result.confirmed.evidenceAgeSamples==age+10,"Confirmed age is stale");
#if VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE
        if(wasValid&&age<previousExpiry)++aggregateEligibleFrames;
        if(wasValid&&age>=previousExpiry)++aggregateExpiryFrames;
#endif
        frame(tracker,preferStable?0x6701u:0x6702u,age,0.);
    }
    tracker.reset();
#if VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE
    require(!tracker.aggregateValid_&&tracker.aggregateNextExpiryAge_==std::numeric_limits<std::uint64_t>::max(),
        "Aggregate cache did not reset");
#endif
    frame(tracker,preferStable?0x6701u:0x6702u,103,0.);
}
}
int main(int argc,char** argv){
    const int inherited=agreement_memo_probe_main(argc,argv);if(inherited)return inherited;
    try{
        const bool fz=argc>1&&std::strcmp(argv[1],"fz1")==0;Environment environment(fz);
        aggregateBoundaries(true);aggregateBoundaries(false);
#if VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE
        require(aggregateEligibleFrames>0&&aggregateExpiryFrames==4,"Aggregate cache boundary controls were vacuous");
#else
        require(aggregateEligibleFrames==0&&aggregateExpiryFrames==0,"Literal path reports aggregate cache work");
#endif
        std::fprintf(stderr,"{\"schema\":\"voxshift-evidence-aggregate-cache-boundaries-v1\",\"passed\":true,\"injected_boundary_cases\":2,\"injected_frames\":206,\"cache_eligible_frames\":%llu,\"cache_expiry_frames\":%llu,\"timing_claim\":false}\n",
            static_cast<unsigned long long>(aggregateEligibleFrames),static_cast<unsigned long long>(aggregateExpiryFrames));
        return std::fflush(stdout)==0?0:2;
    }catch(const std::exception& error){std::fprintf(stderr,"aggregate cache: %s\n",error.what());return 1;}
}
