// Source preparation only. selector47_original90.cpp is a checked derivative
// of selector_comparison43.cpp: candidate dispatch/main rename plus read-only
// post-tick old-formula checks and configured-rate observation; fixtures unchanged.
#ifndef VOXSHIFT_PARABOLIC47_CANDIDATE
#error Explicit_47_program_role_required
#endif
#define VOXSHIFT_REALTIME_TEST_ACCESS 1
namespace {template<class T> void publication47(const T&,const T&);extern double formulaRate47;}
#include "selector47_original90.cpp"
#include <complex>
#include <set>
#if VOXSHIFT_PARABOLIC47_CANDIDATE
#include <dsp_lab/runtime_parabolic_minimum.hpp>
namespace vox {
struct AdaptiveVoiceTrackerTestAccess {
    static double rank(const AdaptiveVoiceTracker& tracker,std::size_t lag,double a,double b,double c) noexcept {
        return tracker.refinedTroughRankingScore(lag,a,b,c);
    }
};
}
#endif

namespace {
void need47(bool condition,const char* message){if(!condition)throw std::runtime_error(message);}
void number47(double value){if(std::isfinite(value))std::cout<<value;else std::cout<<"null";}
struct FormulaProof47 {
    std::uint64_t publications=0,voiced=0,checked=0,noIntegerLag=0,periodBad=0,frequencyBad=0,confidenceBad=0;
    void print()const {std::cout<<"{\"publications\":"<<publications<<",\"voiced_selections\":"<<voiced<<",\"selected_lag_checks\":"<<checked
        <<",\"legacy_first_threshold_no_integer_lag_skipped\":"<<noIntegerLag<<",\"period_bit_mismatches\":"<<periodBad
        <<",\"frequency_bit_mismatches\":"<<frequencyBad<<",\"raw_integer_confidence_bit_mismatches\":"<<confidenceBad<<"}";}
};
FormulaProof47 formulaProof47;
double formulaRate47=0.;
template<class T> void verifyPublication47(const T& tracker) {
    const auto& result=tracker.result();if(!result.fullRange.updated)return;++formulaProof47.publications;
    const auto& y=result.fullRangeSelection;if(!y.voiced)return;++formulaProof47.voiced;
    const auto lag=result.yinSelectedLag;if(!lag){++formulaProof47.noIntegerLag;return;}++formulaProof47.checked;
    const double a=tracker.normalizedDifferenceAtLag(lag-1),b=tracker.normalizedDifferenceAtLag(lag),c=tracker.normalizedDifferenceAtLag(lag+1);
    const double denominator=a-2.*b+c;
    const double displacement=denominator>0.?std::clamp(.5*(a-c)/denominator,-.5,.5):0.;
    const double rate=formulaRate47;
    const double period=std::clamp(double(lag)+displacement,rate/1000.,rate/65.);
    formulaProof47.periodBad+=DecisionProof::different(y.periodSamples,period);
    formulaProof47.frequencyBad+=DecisionProof::different(y.frequencyHz,rate/period);
    formulaProof47.confidenceBad+=DecisionProof::different(y.confidence,std::clamp(1.-b,0.,1.));
    if(formulaProof47.periodBad||formulaProof47.frequencyBad||formulaProof47.confidenceBad)
        throw std::runtime_error("47 selected old-expression bit assertion failed at publication "+std::to_string(result.fullRange.estimateSample));
}
template<class T> void publication47(const T& a,const T& b){verifyPublication47(a);verifyPublication47(b);}

double score47(const Tracker& tracker,std::size_t lag,double a,double b,double c){
#if VOXSHIFT_PARABOLIC47_CANDIDATE
    return vox::AdaptiveVoiceTrackerTestAccess::rank(tracker,lag,a,b,c);
#else
    (void)tracker;(void)lag;(void)a;(void)b;(void)c;
    return std::numeric_limits<double>::quiet_NaN();
#endif
}
void evidence47(const vox::AdaptivePitchEvidence& value){
    std::cout<<"{\"available\":"<<(value.available?"true":"false")<<",\"source\":"<<int(value.source)<<",\"hz\":";
    number47(value.frequencyHz);std::cout<<",\"period_samples\":";number47(value.periodSamples);
    std::cout<<",\"yin_confidence\":";number47(value.yinConfidence);
    std::cout<<",\"evidence_sample\":"<<value.evidenceSample<<",\"evidence_age\":"<<value.evidenceAgeSamples<<"}";
}
struct Harmonic47 {const char* id;double rate,f0;int harmonics;double phase;};
std::complex<double> response47(const vox::RealtimeEngineTestAccess::Section& section,double omega){
    const std::complex<double> z{std::cos(-omega),std::sin(-omega)};
    return (section.b0+section.b1*z+section.b2*z*z)/(1.+section.a1*z+section.a2*z*z);
}
struct Mean47 {std::vector<double> raw,filtered;double inputRms=.1,filteredRms=0.;};
Mean47 stationaryMean47(const Harmonic47& fixture,std::size_t last){
    // Infinite-time mean of a finite, equal-amplitude harmonic series. This
    // is not the finite W-sample rolling difference or a filter-startup model.
    Mean47 out;out.raw.resize(last+2,1.);out.filtered.resize(last+2,1.);
    const CurrentAnalysisFilter filter(fixture.rate);
    const double amplitude=.1*std::sqrt(2./fixture.harmonics),a2=amplitude*amplitude;
    std::vector<double> weights(std::size_t(fixture.harmonics)+1);
    double energy=0.;
    for(int h=1;h<=fixture.harmonics;++h){const double omega=tau*h*fixture.f0/fixture.rate;
        weights[std::size_t(h)]=std::norm(response47(filter.hp,omega)*response47(filter.lp,omega));energy+=.5*a2*weights[std::size_t(h)];}
    out.filteredRms=std::sqrt(energy);double rawSum=0.,filteredSum=0.;
    for(std::size_t lag=1;lag<=last+1;++lag){double d=0.,df=0.;
        for(int h=1;h<=fixture.harmonics;++h){const double term=a2*(1.-std::cos(tau*h*fixture.f0*double(lag)/fixture.rate));d+=term;df+=term*weights[std::size_t(h)];}
        rawSum+=d;filteredSum+=df;out.raw[lag]=rawSum>0.?double(lag)*d/rawSum:1.;out.filtered[lag]=filteredSum>0.?double(lag)*df/filteredSum:1.;}
    return out;
}
void triple47(const Tracker& tracker,double rate,std::size_t lag,double a,double b,double c){
    std::cout<<"{\"a\":";number47(a);std::cout<<",\"b\":";number47(b);std::cout<<",\"c\":";number47(c);
    std::cout<<",\"actual_consumer_rank\":";number47(score47(tracker,lag,a,b,c));
    const double denominator=a-2.*b+c;
    const double displacement=denominator>0.?std::clamp(.5*(a-c)/denominator,-.5,.5):0.;
    const double period=double(lag)+displacement,clamped=std::clamp(period,rate/1000.,rate/65.);
    std::cout<<",\"old_expression_displacement\":";number47(displacement);
    std::cout<<",\"old_expression_period_before_clamp\":";number47(period);
    std::cout<<",\"old_expression_period_after_clamp\":";number47(clamped);
    std::cout<<",\"integer_entry_confidence\":";number47(std::clamp(1.-b,0.,1.));
    std::cout<<",\"literal_integer_confidence_rejects\":"<<((1.-b<.90)?"true":"false")
        <<",\"raw_center_finite\":"<<(std::isfinite(b)?"true":"false")
        <<",\"triple_all_finite\":"<<((std::isfinite(a)&&std::isfinite(b)&&std::isfinite(c))?"true":"false");
#if VOXSHIFT_PARABOLIC47_CANDIDATE
    const auto fit=dsp_lab::runtime::experimental::refineParabolicMinimum3Point(a,b,c,-.5,.5);
    std::cout<<",\"helper_refined\":"<<(fit.refined()?"true":"false")<<",\"helper_usable\":"<<(fit.usable?"true":"false")
        <<",\"helper_status\":"<<int(fit.status)<<",\"helper_value\":";number47(fit.value);
    std::cout<<",\"helper_offset\":";number47(fit.offset);
    const double fittedPeriod=double(lag)+fit.offset;
    const bool endpointChanges=fit.refined()&&std::clamp(fittedPeriod,rate/1000.,rate/65.)!=fittedPeriod;
    std::cout<<",\"helper_period_before_physical_clamp\":";number47(fittedPeriod);
    std::cout<<",\"helper_period_after_physical_clamp\":";number47(std::clamp(fittedPeriod,rate/1000.,rate/65.));
    std::cout<<",\"consumer_rank_fallback_reason\":\""<<(b<0.?"legacy_negative_center":!fit.refined()?"helper_refusal":endpointChanges?"physical_period_clamp":"refined")<<"\"";
#endif
    std::cout<<"}";
}
void snapshot47(const Harmonic47& fixture,double center,const Tracker& oldTracker,const Tracker& candidate,const Mean47& means){
    const auto& a=oldTracker.result();const auto& b=candidate.result();
    const auto first=oldTracker.minimumYinLag(),last=oldTracker.maximumYinLag();
    std::cout<<"{\"requested_center_seconds\":"<<center<<",\"source_samples_seen\":"<<a.samplesSeen
        <<",\"actual_cached_publication_sample\":"<<a.fullRange.estimateSample<<",\"publication_age_samples\":"<<(a.samplesSeen-a.fullRange.estimateSample)
        <<",\"minimum_lag\":"<<first<<",\"maximum_lag\":"<<last<<",\"old_integer_global_diagnostic\":";
    number47(a.yinGlobalMinimum);std::cout<<",\"new_refined_global_diagnostic\":";
#if VOXSHIFT_PARABOLIC47_CANDIDATE
    number47(b.yinRefinedGlobalMinimum);
#else
    std::cout<<"null";
#endif
    std::cout<<",\"old_selected_integer_lag\":"<<a.yinSelectedLag<<",\"candidate_selected_integer_lag\":"<<b.yinSelectedLag
        <<",\"old_full_range_selection_hz\":";number47(a.fullRangeSelection.frequencyHz);
    std::cout<<",\"candidate_full_range_selection_hz\":";number47(b.fullRangeSelection.frequencyHz);
    std::cout<<",\"candidate_full_range_selection_ready\":"<<(b.fullRangeSelection.ready?"true":"false")
        <<",\"candidate_full_range_selection_voiced\":"<<(b.fullRangeSelection.voiced?"true":"false")
        <<",\"candidate_full_range_selection_period\":";number47(b.fullRangeSelection.periodSamples);
    std::cout<<",\"candidate_full_range_selection_confidence\":";number47(b.fullRangeSelection.confidence);
    std::cout<<",\"candidate_near_minimum_trough_count\":"<<b.yinNearMinimumTroughs;
    std::cout<<",\"old_confirmed\":";evidence47(a.confirmed);std::cout<<",\"candidate_confirmed\":";evidence47(b.confirmed);
    std::cout<<",\"old_selected\":";evidence47(a.selected);std::cout<<",\"candidate_selected\":";evidence47(b.selected);
    double integerMin=std::numeric_limits<double>::infinity(),rankMin=integerMin;std::size_t integerLag=0,rankLag=0;
    bool completeFinite=true;
    for(std::size_t lag=first;lag<=last;++lag){const double value=oldTracker.normalizedDifferenceAtLag(lag);
        completeFinite=completeFinite&&std::isfinite(value);if(value<integerMin){integerMin=value;integerLag=lag;}}
    const bool literalOuterReadyRms=a.fullRange.ready&&!(a.fullRange.rms<=1.e-5);
    const bool integerConfidenceRejects=completeFinite&&literalOuterReadyRms&&(1.-integerMin<.90);
    const bool activeRankPath=VOXSHIFT_PARABOLIC47_CANDIDATE&&completeFinite&&literalOuterReadyRms&&!integerConfidenceRejects;
    if(activeRankPath){
        for(std::size_t lag=first;lag<=last;++lag){const double x=oldTracker.normalizedDifferenceAtLag(lag-1),y=oldTracker.normalizedDifferenceAtLag(lag),z=oldTracker.normalizedDifferenceAtLag(lag+1);
            const bool trough=(lag==first||y<=x)&&(lag==last||y<z);
            if(trough&&!(1.-y<.90)){const double rank=score47(candidate,lag,x,y,z);if(rank<rankMin){rankMin=rank;rankLag=lag;}}}
    }else{rankMin=std::numeric_limits<double>::quiet_NaN();rankLag=0;
        if(!completeFinite||!literalOuterReadyRms){integerMin=std::numeric_limits<double>::quiet_NaN();integerLag=0;}}
    std::cout<<",\"outer_scan_all_in_range_values_finite\":"<<(completeFinite?"true":"false")
        <<",\"literal_outer_ready_RMS_guard_passes\":"<<(literalOuterReadyRms?"true":"false");
    std::cout<<",\"outer_integer_confidence_rejects\":"<<(integerConfidenceRejects?"true":"false")
        <<",\"candidate_refined_rank_path_active\":"<<(activeRankPath?"true":"false");
    std::cout<<",\"queried_integer_global_lag\":"<<integerLag<<",\"queried_integer_global_value\":";number47(integerMin);
    std::cout<<",\"queried_eligible_refined_argmin_lag\":"<<rankLag<<",\"queried_eligible_refined_minimum\":";number47(rankMin);
    std::set<std::size_t> lags{first,last,integerLag,rankLag,a.yinSelectedLag,b.yinSelectedLag};
    if(a.fullRange.periodSamples>0.)lags.insert(std::size_t(std::lround(a.fullRange.periodSamples)));
    for(int multiple=1;multiple<=3;++multiple)lags.insert(std::size_t(std::lround(multiple*fixture.rate/fixture.f0)));
    std::cout<<",\"declared_scalar_lag_rows\":[";bool comma=false;
    for(auto lag:lags){if(lag<first||lag>last)continue;if(comma)std::cout<<",";comma=true;
        const double left=oldTracker.normalizedDifferenceAtLag(lag-1),middle=oldTracker.normalizedDifferenceAtLag(lag),right=oldTracker.normalizedDifferenceAtLag(lag+1);
        const bool trough=(lag==first||middle<=left)&&(lag==last||middle<right);
        std::cout<<"{\"lag\":"<<lag<<",\"actual_endpoint_aware_trough\":"<<(trough?"true":"false")<<",\"actual_finite_filtered_CMND\":";
        triple47(candidate,fixture.rate,lag,oldTracker.normalizedDifferenceAtLag(lag-1),oldTracker.normalizedDifferenceAtLag(lag),oldTracker.normalizedDifferenceAtLag(lag+1));
        std::cout<<",\"closed_form_unfiltered_stationary_mean_CMND\":";triple47(candidate,fixture.rate,lag,means.raw[lag-1],means.raw[lag],means.raw[lag+1]);
        std::cout<<",\"closed_form_filtered_stationary_mean_CMND\":";triple47(candidate,fixture.rate,lag,means.filtered[lag-1],means.filtered[lag],means.filtered[lag+1]);std::cout<<"}";}
    std::cout<<"]}";
}
void harmonicWitness47(const Harmonic47& fixture,RawProof& proof){
    vox::AdaptiveVoiceSettings settings;settings.sampleRate=fixture.rate;settings.preferStableYinOnCrossingConflict=true;
    settings.yinSelection=vox::VoiceYinSelection::earliestNearGlobalMinimum;
    Tracker oldTracker,candidate;oldTracker.prepare(settings);
#if VOXSHIFT_PARABOLIC47_CANDIDATE
    settings.yinSelection=vox::VoiceYinSelection::earliestNearRefinedGlobalMinimum;
#else
    settings.yinSelection=vox::VoiceYinSelection::firstThreshold;
#endif
    candidate.prepare(settings);formulaRate47=fixture.rate;CurrentAnalysisFilter filter(fixture.rate);Summary a,b;Extra ea,eb;DecisionProof selected,confirmed;
    a.name=b.name=fixture.id;a.rate=b.rate=fixture.rate;a.truth=b.truth=fixture.f0;
    const auto body=std::size_t(std::lround(fixture.rate*.24)),tail=std::size_t(std::lround(fixture.rate*.04));
    const auto mean=stationaryMean47(fixture,oldTracker.maximumYinLag());
    const double amplitude=.1*std::sqrt(2./fixture.harmonics);double phase=fixture.phase,inputEnergy=0.,filteredEnergy=0.;
    std::uint64_t inputHash=1469598103934665603ULL;std::size_t previousClock=0;const auto oldMismatch=proof.mismatches;
    std::ostringstream diagnostics;auto* previous=std::cout.rdbuf(diagnostics.rdbuf());bool comma=false;
    struct Restore47{std::streambuf* previous;~Restore47(){std::cout.rdbuf(previous);}} restore{previous};
    for(std::size_t n=0;n<body+tail;++n){double input=0.;
        if(n<body)for(int h=1;h<=fixture.harmonics;++h)input+=amplitude*std::sin(tau*h*phase);
        phase+=fixture.f0/fixture.rate;phase-=std::floor(phase);const double analysis=filter.tick(input);
        if(n<body){inputEnergy+=input*input;filteredEnergy+=analysis*analysis;}hashDouble(inputHash,analysis);
        const auto& ra=oldTracker.tick(analysis);const auto& rb=candidate.tick(analysis);publication47(oldTracker,candidate);
        proof.same("samplesSeen",ra.samplesSeen,rb.samplesSeen,n);proof.yin(ra.fullRange,rb.fullRange,n);
        proof.same("windowSamples",ra.fullRangeWindowSamples,rb.fullRangeWindowSamples,n);proof.same("historySamples",ra.fullRangeRequiredHistorySamples,rb.fullRangeRequiredHistorySamples,n);
        if(n==0||ra.fullRange.updated||rb.fullRange.updated||ra.samplesSeen<=previousClock){
            proof.same("minimumLag",oldTracker.minimumYinLag(),candidate.minimumYinLag(),n);proof.same("maximumLag",oldTracker.maximumYinLag(),candidate.maximumYinLag(),n);
            for(std::size_t lag=0;lag<=oldTracker.maximumYinLag()+1;++lag){++proof.curveComparisons;proof.same("normalizedCurve",oldTracker.normalizedDifferenceAtLag(lag),candidate.normalizedDifferenceAtLag(lag),n);}}
        previousClock=ra.samplesSeen;const double truth=n<body?fixture.f0:0.;
        a.add(ra,n+1,truth);b.add(rb,n+1,truth);ea.add(ra,truth,n>=body);eb.add(rb,truth,n>=body);selected.add(ra.selected,rb.selected);confirmed.add(ra.confirmed,rb.confirmed);
        if(n>=body){a.selectedDuringSilence+=ra.selected.available;a.confirmedDuringSilence+=ra.confirmed.available;b.selectedDuringSilence+=rb.selected.available;b.confirmedDuringSilence+=rb.confirmed.available;}
        for(double center:{.12,.18,.22})if(n+1==std::size_t(std::lround(center*fixture.rate))){if(comma)std::cout<<",";comma=true;snapshot47(fixture,center,oldTracker,candidate,mean);}
    }
    std::cout.rdbuf(previous);
    if(proof.mismatches!=oldMismatch)throw std::runtime_error(std::string("Finite witness raw mismatch: ")+fixture.id+" field="+proof.firstField+" sample="+std::to_string(proof.firstSample));
    std::cout<<"{\"id\":\""<<fixture.id<<"\",\"rate\":"<<fixture.rate<<",\"known_source_hz_for_metrics_only\":"<<fixture.f0
        <<",\"equal_harmonics\":"<<fixture.harmonics<<",\"fundamental_phase_cycles\":"<<fixture.phase<<",\"equal_harmonic_amplitude\":"<<amplitude
        <<",\"analytic_unfiltered_stationary_RMS\":0.1,\"analytic_filtered_stationary_RMS\":"<<mean.filteredRms
        <<",\"actual_finite_input_body_RMS\":"<<std::sqrt(inputEnergy/body)<<",\"actual_finite_filtered_body_RMS\":"<<std::sqrt(filteredEnergy/body)
        <<",\"body_frames\":"<<body<<",\"tail_frames\":"<<tail<<",\"input_analysis_hash\":\""<<inputHash<<"\",\"raw_mismatches\":"<<(proof.mismatches-oldMismatch)
        <<",\"near_global\":{\"original_summary\":";a.print();std::cout<<",\"classification\":";ea.print();
    std::cout<<"},\"candidate_policy\":{\"original_summary\":";b.print();std::cout<<",\"classification\":";eb.print();
    std::cout<<"},\"decision_comparison\":{\"selected\":";selected.print();std::cout<<",\"confirmed\":";confirmed.print();
    std::cout<<"},\"steady_snapshots\":["<<diagnostics.str()<<"]}";
}
}
int main(){
    try{
        std::ostringstream old90,old90diagnostics;int status=0;
        {auto* previous=std::cout.rdbuf(old90.rdbuf());auto* errorPrevious=std::cerr.rdbuf(old90diagnostics.rdbuf());
            struct RestoreBoth47{std::streambuf* out;std::streambuf* err;~RestoreBoth47(){std::cout.rdbuf(out);std::cerr.rdbuf(err);}} restore{previous,errorPrevious};
            status=original90_selector47_capture();}
        if(status!=0)throw std::runtime_error(std::string("Original90 study failed; captured stderr:\n")+old90diagnostics.str()+"\npartial scalar stdout:\n"+old90.str());
        std::ostringstream payload;auto* previous=std::cout.rdbuf(payload.rdbuf());
        struct RestoreOutput47{std::streambuf* out;~RestoreOutput47(){std::cout.rdbuf(out);}} restore{previous};
        std::cout<<std::setprecision(17)<<"{\"schema\":\"voxshift-parabolic47-component-v1\",\"candidate_new_enum\":"<<VOXSHIFT_PARABOLIC47_CANDIDATE
            <<",\"original90_legacy_first_threshold_key_is_active_candidate_policy\":true,\"original90\":"<<old90.str()<<",\"original90_formula_proof\":";formulaProof47.print();
        formulaProof47={};std::cout<<",\"finite_harmonic_witnesses\":[";
        RawProof proof;bool comma=false;
        for(const auto& fixture:std::array<Harmonic47,4>{{{"equal20-Fs44100-F0220-phase0",44100.,220.,20,0.},{"equal20-Fs44100-F0220-phase025",44100.,220.,20,.25},{"equal5-Fs22050-F0800-phase0",22050.,800.,5,0.},{"equal5-Fs22050-F0800-phase025",22050.,800.,5,.25}}}){
            if(comma)std::cout<<",";comma=true;harmonicWitness47(fixture,proof);}
        std::cout<<"],\"finite_formula_proof\":";formulaProof47.print();
        std::cout<<",\"finite_raw_proof\":{\"scalar_comparisons\":"<<proof.scalarComparisons<<",\"curve_comparisons\":"<<proof.curveComparisons<<",\"mismatches\":"<<proof.mismatches<<"},\"finite_case_count\":4,\"audio_generated\":false,\"device_action\":false}\n";
        std::cout.rdbuf(previous);const auto result=payload.str();std::cout<<result;std::cerr<<result;return 0;
    }catch(const std::exception& error){std::cerr<<"parabolic47: "<<error.what()<<"\n";return 2;}
}
