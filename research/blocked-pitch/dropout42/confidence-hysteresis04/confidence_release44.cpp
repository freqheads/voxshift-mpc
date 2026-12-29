// Source-only prospective tracker diagnostic. No output audio or private media.
// Build only after the coordinator authorizes the frozen plan. Include this
// directory's candidate/src before the unchanged production source directory.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>
#ifndef VOXSHIFT_HYSTERESIS44_CANDIDATE
#define VOXSHIFT_HYSTERESIS44_CANDIDATE 1
#endif
#define VOXSHIFT_REALTIME_TEST_ACCESS 1
#include "LowLatencyVoiceEngine.h"

namespace vox {
struct RealtimeEngineTestAccess {
    using Section = RealtimeEngine::Section;
    static Section section(double rate, double hz, bool hp) { return RealtimeEngine::section(rate,hz,hp); }
};
#if VOXSHIFT_HYSTERESIS44_CANDIDATE
struct AdaptiveVoiceTrackerTestAccess {
    // Isolated predicate controls, never mixed into a real fixture's tracker.
    static unsigned predicateControls() {
        AdaptiveVoiceSettings s; s.sampleRate=44100.; s.preferStableYinOnCrossingConflict=true;
        s.minimumYinReleaseConfidence=.85;
        AdaptiveVoiceTracker t; t.prepare(s);
        auto seed=[&] {
            t.result_={}; auto& r=t.result_; r.samplesSeen=1000;
            r.fullRange.ready=r.fullRange.voiced=true; r.fullRange.rms=.1;
            r.fullRange.samplesSeen=r.fullRange.estimateSample=1000;
            r.fullRange.frequencyHz=220.; r.fullRange.periodSamples=44100./220.; r.fullRange.confidence=.87;
            r.confidenceReleaseSelection=r.fullRange;
            r.confirmed.available=true; t.confidenceContinuationQualified_=true;
        };
        unsigned checks=0;
        auto expect=[&](bool wanted) {
            if(t.confidenceContinuationAllowed()!=wanted) throw std::runtime_error("freshness predicate control failed");
            ++checks;
        };
        seed(); expect(true);
        seed(); t.result_.fullRange.estimateSample-=t.yinEstimateCadence_-1;
        t.result_.confidenceReleaseSelection.estimateSample=t.result_.fullRange.estimateSample; expect(true);
        seed(); t.result_.fullRange.estimateSample-=t.yinEstimateCadence_;
        t.result_.confidenceReleaseSelection.estimateSample=t.result_.fullRange.estimateSample; expect(false);
        seed(); --t.result_.fullRange.samplesSeen; expect(false);
        seed(); --t.result_.confidenceReleaseSelection.samplesSeen; expect(false);
        seed(); --t.result_.confidenceReleaseSelection.estimateSample; expect(false);
        seed(); t.result_.fullRange.estimateSample=1001; t.result_.confidenceReleaseSelection.estimateSample=1001; expect(false);
        seed(); t.result_.fullRange.estimateSample=t.result_.confidenceReleaseSelection.estimateSample=0; expect(false);
        seed(); t.result_.fullRange.voiced=false; expect(false);
        seed(); t.result_.fullRange.rms=0.; expect(false);
        seed(); t.result_.confidenceReleaseSelection.confidence=.849999; expect(false);
        seed(); t.result_.confirmed.available=false; expect(false);
        seed(); t.reset(); expect(false);
        if(t.result_.samplesSeen||t.result_.confirmed.available||t.result_.confidenceReleaseSelection.voiced||
           t.confidenceContinuationQualified_) throw std::runtime_error("reset retained release state");
        ++checks;
        // Optional inheritance follows the final custom entry, not a hardcoded .90.
        s.minimumYinConfidence=.93; s.minimumYinReleaseConfidence.reset(); t.prepare(s);
        if(t.minimumYinReleaseConfidence_!=.93) throw std::runtime_error("unset release inheritance failed");
        ++checks;
        for(double invalid : {0.,-.1,.94,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}) {
            s.minimumYinReleaseConfidence=invalid; bool rejected=false;
            try { t.prepare(s); } catch(const std::invalid_argument&) { rejected=true; }
            if(!rejected) throw std::runtime_error("invalid release accepted");
            ++checks;
        }
        s.minimumYinReleaseConfidence=.85; s.preferStableYinOnCrossingConflict=false;
        bool rejected=false; try { t.prepare(s); } catch(const std::invalid_argument&) { rejected=true; }
        if(!rejected) throw std::runtime_error("relaxed release without precedence accepted");
        return checks+1;
    }
};
#endif
}

namespace {
constexpr double tau=6.283185307179586476925286766559;
void require(bool condition,const char* message) { if(!condition) throw std::runtime_error(message); }
double cents(double a,double b) { return std::abs(1200.*std::log2(a/b)); }
template<class T> bool sameBits(const T& a,const T& b) { return std::memcmp(&a,&b,sizeof(T))==0; }
struct AnalysisFilter {
    vox::RealtimeEngineTestAccess::Section hp,lp;
    explicit AnalysisFilter(double rate):hp(vox::RealtimeEngineTestAccess::section(rate,80.,true)),
        lp(vox::RealtimeEngineTestAccess::section(rate,std::min(10000.,rate*.475),false)) {}
    double tick(float x) { return lp.tick(hp.tick(double(x))); }
};
enum class Kind { clean,burst,coldNoise,silence,note,noteNoise,reset,invalid,noiseOnly };
struct Case { std::string id; Kind kind; double noise=0.; };
struct Summary {
    std::uint64_t confirmed=0,wrong35=0,burstConfirmed=0,burstWrong35=0,rawBandPublications=0;
    std::uint64_t hysteresisFrames=0,belowEntryHysteresisFrames=0,strongReentryHysteresisFrames=0;
    std::uint64_t releaseBand220Publications=0,releaseBandRun=0,maxReleaseBandRun=0;
    std::uint64_t identityViolations=0,clockViolations=0,nonNeighborViolations=0;
    std::uint64_t confirmedOnRawUnvoiced=0,resetChecks=0;
    void print()const {
        std::cout<<"{\"confirmed_frames\":"<<confirmed<<",\"wrong_confirmed_over35c\":"<<wrong35
            <<",\"burst_confirmed_frames\":"<<burstConfirmed<<",\"burst_wrong_over35c\":"<<burstWrong35
            <<",\"burst_raw_confidence085_to_lt090_publications\":"<<rawBandPublications
            <<",\"hysteresis_frames\":"<<hysteresisFrames
            <<",\"below_entry_hysteresis_frames\":"<<belowEntryHysteresisFrames
            <<",\"strong_reentry_hysteresis_frames\":"<<strongReentryHysteresisFrames
            <<",\"burst_release_confidence_band_near220_publications\":"<<releaseBand220Publications
            <<",\"max_consecutive_burst_release_band_publications\":"<<maxReleaseBandRun
            <<",\"current_candidate_identity_violations\":"<<identityViolations
            <<",\"publication_clock_violations\":"<<clockViolations<<",\"non_neighbor_continuation_violations\":"<<nonNeighborViolations
            <<",\"confirmed_on_current_raw_unvoiced\":"<<confirmedOnRawUnvoiced<<",\"reset_empty_state_checks\":"<<resetChecks<<"}";
    }
};
struct PairProof {
    std::uint64_t rawComparisons=0,entryComparisons=0,curveComparisons=0,mismatches=0;
    template<class T> void raw(const T& a,const T& b) { ++rawComparisons; mismatches+=!sameBits(a,b); }
    template<class T> void entry(const T& a,const T& b) { ++entryComparisons; mismatches+=!sameBits(a,b); }
    void yin(const dsp_lab::runtime::RollingYinResult& a,const dsp_lab::runtime::RollingYinResult& b,bool isEntry) {
#define CHECK(field) if(isEntry)entry(a.field,b.field);else raw(a.field,b.field)
        CHECK(ready);CHECK(voiced);CHECK(updated);CHECK(frequencyHz);CHECK(periodSamples);
        CHECK(confidence);CHECK(rms);CHECK(samplesSeen);CHECK(estimateSample);
#undef CHECK
    }
};
void observe(Summary& s,const vox::AdaptiveVoiceResult& r,const vox::AdaptivePitchEvidence& previous,
             double truth,bool burst,std::size_t cadence) {
    s.confirmed+=r.confirmed.available;
    const bool wrong=r.confirmed.available&&truth>0.&&cents(r.confirmed.frequencyHz,truth)>35.;
    s.wrong35+=wrong; s.burstConfirmed+=burst&&r.confirmed.available; s.burstWrong35+=burst&&wrong;
    s.rawBandPublications+=burst&&r.fullRange.updated&&r.fullRange.voiced&&
        r.fullRange.confidence>=.85&&r.fullRange.confidence<.90;
#if VOXSHIFT_HYSTERESIS44_CANDIDATE
    if(r.fullRange.updated) {
        const auto& q=r.confidenceReleaseSelection;
        const bool band=burst&&q.voiced&&q.confidence>=.85&&q.confidence<.90&&cents(q.frequencyHz,220.)<=35.;
        s.releaseBand220Publications+=band;
        s.releaseBandRun=band?s.releaseBandRun+1:0;
        s.maxReleaseBandRun=std::max(s.maxReleaseBandRun,s.releaseBandRun);
    }
    if(r.confirmedByConfidenceHysteresis) {
        ++s.hysteresisFrames;
        const auto& q=r.confidenceReleaseSelection; const auto& f=r.confirmed; const auto& raw=r.fullRange;
        s.belowEntryHysteresisFrames+=q.confidence<.90;
        s.strongReentryHysteresisFrames+=q.confidence>=.90;
        s.identityViolations+=!sameBits(f.frequencyHz,q.frequencyHz)||!sameBits(f.periodSamples,q.periodSamples)||
            !sameBits(f.yinConfidence,q.confidence)||f.evidenceSample!=q.estimateSample;
        s.clockViolations+=raw.samplesSeen!=r.samplesSeen||q.samplesSeen!=r.samplesSeen||
            raw.estimateSample!=q.estimateSample||!raw.estimateSample||raw.estimateSample>r.samplesSeen||
            r.samplesSeen-raw.estimateSample>=cadence||!raw.ready||!raw.voiced||!(raw.rms>1.e-5);
        s.nonNeighborViolations+=r.fullRange.updated&&previous.available&&cents(q.frequencyHz,previous.frequencyHz)>35.;
    }
#else
    (void)previous;(void)cadence;
#endif
    s.confirmedOnRawUnvoiced+=r.confirmed.available&&!r.fullRange.voiced;
}
void run(const Case& c,double rate,double initialPhase) {
    vox::AdaptiveVoiceSettings settings; settings.sampleRate=rate;
    settings.preferStableYinOnCrossingConflict=true;
    settings.yinSelection=vox::VoiceYinSelection::earliestNearGlobalMinimum;
    vox::AdaptiveVoiceTracker baseline,candidate; baseline.prepare(settings);
#if VOXSHIFT_HYSTERESIS44_CANDIDATE
    settings.minimumYinReleaseConfidence=.85;
#endif
    candidate.prepare(settings); AnalysisFilter filter(rate); Summary a,b; PairProof proof;
    std::uint32_t rng=0x12345678U; double phase=initialPhase;
    const auto frames=std::size_t(std::lround(1.2*rate));
    const auto cadence=std::size_t(std::max(1.,std::round(rate/1500.)));
    for(std::size_t n=0;n<frames;++n) {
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
        const auto previousA=baseline.result().confirmed,previousB=candidate.result().confirmed;
        const auto& ra=baseline.tick(analysis);const auto& rb=candidate.tick(analysis);
        proof.yin(ra.fullRange,rb.fullRange,false);proof.yin(ra.fullRangeSelection,rb.fullRangeSelection,true);
        proof.entry(ra.yinGlobalMinimum,rb.yinGlobalMinimum);proof.entry(ra.yinSelectedLag,rb.yinSelectedLag);
        proof.entry(ra.yinNearMinimumTroughs,rb.yinNearMinimumTroughs);
        if(ra.fullRange.updated||rb.fullRange.updated) {
            require(baseline.maximumYinLag()==candidate.maximumYinLag(),"raw lag bounds changed");
            for(std::size_t lag=0;lag<=baseline.maximumYinLag()+1;++lag) {
                ++proof.curveComparisons;
                proof.mismatches+=!sameBits(baseline.normalizedDifferenceAtLag(lag),candidate.normalizedDifferenceAtLag(lag));
            }
        }
        const bool toneActive=c.kind!=Kind::noiseOnly&&!(c.kind==Kind::silence&&t>=.45&&t<.95);
        const double truth=toneActive?hz:0.;
        observe(a,ra,previousA,truth,burst,cadence);observe(b,rb,previousB,truth,burst,cadence);
        if(!std::isfinite(analysis)||std::abs(analysis)>16.) {
            require(!ra.confirmed.available&&!rb.confirmed.available&&ra.samplesSeen==0&&rb.samplesSeen==0,
                "invalid input retained note/epoch");
            ++a.resetChecks;++b.resetChecks;
        }
    }
    require(proof.mismatches==0,"release changed raw curve or entry resolver");
    require(!b.identityViolations&&!b.clockViolations&&!b.nonNeighborViolations,"release current-evidence invariant failed");
    std::cout<<"{\"id\":\""<<c.id<<"\",\"rate\":"<<rate<<",\"phase_cycles\":"<<initialPhase
        <<",\"noise_peak\":"<<c.noise<<",\"frames\":"<<frames<<",\"raw_comparisons\":"<<proof.rawComparisons
        <<",\"entry_comparisons\":"<<proof.entryComparisons<<",\"curve_comparisons\":"<<proof.curveComparisons
        <<",\"mismatches\":"<<proof.mismatches<<",\"default\":";a.print();std::cout<<",\"release85\":";b.print();std::cout<<"}";
}
}
int main() {
    try {
        unsigned predicateChecks=0;
#if VOXSHIFT_HYSTERESIS44_CANDIDATE
        predicateChecks=vox::AdaptiveVoiceTrackerTestAccess::predicateControls();
#endif
        std::vector<Case> cases{{"clean220",Kind::clean}};
        for(double level:{0.,.04,.06,.07,.08,.09,.10,.12,.16})cases.push_back({"burst220-"+std::to_string(level),Kind::burst,level});
        cases.push_back({"cold220-noise010",Kind::coldNoise,.10});cases.push_back({"true-silence-reacquisition",Kind::silence});
        cases.push_back({"true-note330",Kind::note});cases.push_back({"true-note330-in-noise",Kind::noteNoise,.10});
        cases.push_back({"explicit-reset-in-noise",Kind::reset,.10});cases.push_back({"invalid-epoch-reset",Kind::invalid});
        cases.push_back({"pure-noise",Kind::noiseOnly,.16});
        std::cout<<std::setprecision(17)<<"{\"schema\":\"voxshift-confidence-release44-tracker-v1\",\"release85_armed\":"
            <<VOXSHIFT_HYSTERESIS44_CANDIDATE<<",\"predicate_controls\":"<<predicateChecks<<",\"cases\":[";
        unsigned count=0;for(double rate:{44100.,48000.})for(double phase:{0.,.25})for(const auto& c:cases) {
            if(count++)std::cout<<",";run(c,rate,phase);
        }
        std::cout<<"],\"case_count\":"<<count<<",\"audio_rendered\":false,\"device_action\":false}\n";
        return 0;
    } catch(const std::exception& e) { std::cerr<<"release44: "<<e.what()<<"\n";return 2; }
}
