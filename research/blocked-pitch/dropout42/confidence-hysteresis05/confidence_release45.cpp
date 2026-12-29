// Same68 fixed fixture recipes; unchanged04 policy, four tracker arms.
#define main frozen44_main_not_called
#include "confidence_release44.cpp"
#undef main

namespace {
constexpr std::array<const char*,4> armNames05{"global-unset","global-release85","first-unset","first-release85"};
constexpr std::array<const char*,5> stateNames05{"unconfirmed","correct35","wrong35","silent-source","noise-only"};
struct Errors05 {
    std::array<std::uint64_t,7> bins{};
    std::uint64_t invalid=0;
    double maxAbs=0.,maxPositive=0.,minNegative=0.;
    void add(double hz,double truth) {
        if(!(truth>0.))return;
        if(!std::isfinite(hz)||!(hz>0.)){++invalid;return;}
        const double e=1200.*std::log2(hz/truth),a=std::abs(e);
        maxAbs=std::max(maxAbs,a);maxPositive=std::max(maxPositive,e);minNegative=std::min(minNegative,e);
        std::size_t k=a<=35.?0:a<=100.?1:a<=600.?2:a<1050.?3:a<=1350.?(e>=0.?4:5):6;
        ++bins[k];
    }
    void print()const {
        std::cout<<"{\"bins\":[";for(std::size_t i=0;i<bins.size();++i){if(i)std::cout<<",";std::cout<<bins[i];}
        std::cout<<"],\"invalid\":"<<invalid<<",\"max_absolute_cents\":"<<maxAbs
            <<",\"max_positive_cents\":"<<maxPositive<<",\"min_negative_cents\":"<<minNegative<<"}";
    }
};
int state05(const vox::AdaptiveVoiceResult& r,double truth,bool noiseOnly) {
    if(!r.confirmed.available)return 0;
    if(!(truth>0.))return noiseOnly?4:3;
    return std::isfinite(r.confirmed.frequencyHz)&&r.confirmed.frequencyHz>0.&&cents(r.confirmed.frequencyHz,truth)<=35.?1:2;
}
struct Joint05 {
    int a=0,b=0;
    std::array<std::array<std::uint64_t,5>,5> all{},burst{};
    Errors05 addedErrors;
    void add(const vox::AdaptiveVoiceResult& x,const vox::AdaptiveVoiceResult& y,double truth,bool noiseOnly,bool inBurst) {
        const int sx=state05(x,truth,noiseOnly),sy=state05(y,truth,noiseOnly);
        ++all[std::size_t(sx)][std::size_t(sy)];if(inBurst)++burst[std::size_t(sx)][std::size_t(sy)];
        if(!sx&&sy&&truth>0.)addedErrors.add(y.confirmed.frequencyHz,truth);
    }
    void print()const {
        std::cout<<"{\"baseline\":\""<<armNames05[std::size_t(a)]<<"\",\"candidate\":\""<<armNames05[std::size_t(b)]<<"\",\"all_joint_state_frames\":[";
        for(int i=0;i<5;++i){if(i)std::cout<<",";std::cout<<"[";for(int j=0;j<5;++j){if(j)std::cout<<",";std::cout<<all[i][j];}std::cout<<"]";}
        std::cout<<"],\"burst_joint_state_frames\":[";
        for(int i=0;i<5;++i){if(i)std::cout<<",";std::cout<<"[";for(int j=0;j<5;++j){if(j)std::cout<<",";std::cout<<burst[i][j];}std::cout<<"]";}
        std::cout<<"],\"new_confirmation_error_bins\":";addedErrors.print();std::cout<<"}";
    }
};
void runMatrix05(const Case& c,double rate,double initialPhase) {
    vox::AdaptiveVoiceSettings settings;settings.sampleRate=rate;settings.preferStableYinOnCrossingConflict=true;
    std::array<vox::AdaptiveVoiceTracker,4> trackers;
    for(int i=0;i<4;++i){settings.yinSelection=i<2?vox::VoiceYinSelection::earliestNearGlobalMinimum:vox::VoiceYinSelection::firstThreshold;
        if(i%2)settings.minimumYinReleaseConfidence=.85;else settings.minimumYinReleaseConfidence.reset();
        trackers[std::size_t(i)].prepare(settings);}
    AnalysisFilter filter(rate);std::array<Summary,4> counts{};std::array<Errors05,4> errors{},burstErrors{};
    std::array<Joint05,5> joints;const int pairs[5][2]={{0,1},{2,3},{0,2},{0,3},{1,3}};
    for(std::size_t i=0;i<joints.size();++i){joints[i].a=pairs[i][0];joints[i].b=pairs[i][1];}
    PairProof proof;
    std::uint32_t rng=0x12345678U;double phase=initialPhase;
    const auto frames=std::size_t(std::lround(1.2*rate));
    const auto cadence=std::size_t(std::max(1.,std::round(rate/1500.)));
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
        if(c.kind==Kind::reset&&n==std::size_t(std::lround(.60*rate))){
            for(std::size_t i=0;i<trackers.size();++i){trackers[i].reset();const auto& r=trackers[i].result();
                require(!r.selected.available&&!r.confirmedByConfidenceHysteresis&&!r.confidenceReleaseSelection.voiced&&r.samplesSeen==0,"matrix explicit reset retained note/clock");++counts[i].resetChecks;}}
        if(c.kind==Kind::invalid&&n==std::size_t(std::lround(.60*rate)))analysis=std::numeric_limits<double>::quiet_NaN();
        if(c.kind==Kind::invalid&&n==std::size_t(std::lround(.80*rate)))analysis=17.;
        std::array<vox::AdaptivePitchEvidence,4> previous;
        for(std::size_t i=0;i<trackers.size();++i)previous[i]=trackers[i].result().confirmed;
        for(auto& tracker:trackers)(void)tracker.tick(analysis);
        const auto& reference=trackers[0].result();
        for(std::size_t i=1;i<trackers.size();++i)proof.yin(reference.fullRange,trackers[i].result().fullRange,false);
        for(const auto& pair:std::array<std::array<int,2>,2>{{{{0,1}},{{2,3}}}}){
            const auto& a=trackers[std::size_t(pair[0])].result();const auto& b=trackers[std::size_t(pair[1])].result();
            proof.yin(a.fullRangeSelection,b.fullRangeSelection,true);proof.entry(a.yinGlobalMinimum,b.yinGlobalMinimum);
            proof.entry(a.yinSelectedLag,b.yinSelectedLag);proof.entry(a.yinNearMinimumTroughs,b.yinNearMinimumTroughs);}
        if(reference.fullRange.updated){
            for(std::size_t i=1;i<trackers.size();++i){require(trackers[0].maximumYinLag()==trackers[i].maximumYinLag(),"matrix lag bound changed");
                for(std::size_t lag=0;lag<=trackers[0].maximumYinLag()+1;++lag){++proof.curveComparisons;
                    proof.mismatches+=!sameBits(trackers[0].normalizedDifferenceAtLag(lag),trackers[i].normalizedDifferenceAtLag(lag));}}}
        const bool toneActive=c.kind!=Kind::noiseOnly&&!(c.kind==Kind::silence&&t>=.45&&t<.95);
        const double truth=toneActive?hz:0.;
        for(std::size_t i=0;i<trackers.size();++i){const auto& r=trackers[i].result();
            observe(counts[i],r,previous[i],truth,burst,cadence);
            if(r.confirmed.available){errors[i].add(r.confirmed.frequencyHz,truth);if(burst)burstErrors[i].add(r.confirmed.frequencyHz,truth);}
            if(!std::isfinite(analysis)||std::abs(analysis)>16.){require(!r.confirmed.available&&r.samplesSeen==0,"matrix invalid input retained epoch");++counts[i].resetChecks;}}
        for(auto& j:joints)j.add(trackers[std::size_t(j.a)].result(),trackers[std::size_t(j.b)].result(),truth,c.kind==Kind::noiseOnly,burst);
    }
    require(!proof.mismatches,"matrix raw/curve/within-selector entry invariant failed");
    for(const auto& count:counts)require(!count.identityViolations&&!count.clockViolations&&!count.nonNeighborViolations,"matrix current-evidence invariant failed");
    std::cout<<"{\"id\":\""<<c.id<<"\",\"rate\":"<<rate<<",\"phase_cycles\":"<<initialPhase<<",\"noise_peak\":"<<c.noise
        <<",\"frames\":"<<frames<<",\"raw_comparisons\":"<<proof.rawComparisons<<",\"entry_comparisons\":"<<proof.entryComparisons
        <<",\"curve_comparisons\":"<<proof.curveComparisons<<",\"mismatches\":"<<proof.mismatches<<",\"arms\":{";
    for(std::size_t i=0;i<trackers.size();++i){if(i)std::cout<<",";std::cout<<"\""<<armNames05[i]<<"\":{\"legacy04_counts\":";counts[i].print();
        std::cout<<",\"active_confirmed_error_bins\":";errors[i].print();std::cout<<",\"burst_active_confirmed_error_bins\":";burstErrors[i].print();std::cout<<"}";}
    std::cout<<"},\"joint_comparisons\":[";for(std::size_t i=0;i<joints.size();++i){if(i)std::cout<<",";joints[i].print();}std::cout<<"]}";
}
}
int main(){try{
    const auto predicateChecks=vox::AdaptiveVoiceTrackerTestAccess::predicateControls();
        std::vector<Case> cases{{"clean220",Kind::clean}};
        for(double level:{0.,.04,.06,.07,.08,.09,.10,.12,.16})cases.push_back({"burst220-"+std::to_string(level),Kind::burst,level});
        cases.push_back({"cold220-noise010",Kind::coldNoise,.10});cases.push_back({"true-silence-reacquisition",Kind::silence});
        cases.push_back({"true-note330",Kind::note});cases.push_back({"true-note330-in-noise",Kind::noteNoise,.10});
        cases.push_back({"explicit-reset-in-noise",Kind::reset,.10});cases.push_back({"invalid-epoch-reset",Kind::invalid});
        cases.push_back({"pure-noise",Kind::noiseOnly,.16});
    std::cout<<std::setprecision(17)<<"{\"schema\":\"voxshift-confidence45-selector-release-matrix-v1\",\"predicate_controls\":"<<predicateChecks
        <<",\"state_order\":[\"unconfirmed\",\"correct35\",\"wrong35\",\"silent-source\",\"noise-only\"],\"error_bin_order\":[\"abs<=35\",\"35<abs<=100\",\"100<abs<=600\",\"600<abs<1050\",\"1050<=signed<=1350\",\"-1350<=signed<=-1050\",\"abs>1350\"],\"cases\":[";
    unsigned count=0;for(double rate:{44100.,48000.})for(double phase:{0.,.25})for(const auto& c:cases){if(count++)std::cout<<",";runMatrix05(c,rate,phase);}
    std::cout<<"],\"case_count\":"<<count<<",\"audio_rendered\":false,\"device_action\":false}\n";return 0;
}catch(const std::exception& e){std::cerr<<"release45: "<<e.what()<<"\n";return 2;}}
