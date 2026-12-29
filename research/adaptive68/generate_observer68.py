"""Mechanically extend the unchanged VoxShift observer56 with a const sidecar.

This is a consumer observation policy, not another capture/transport harness.
It preserves observer56's PCM loop and169 fields and adds no production hook.
No compiler, audio read, renderer, timing or device operation runs on import.
"""
from pathlib import Path
import json
from dsp_lab.provenance import sha256, write_json

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'research/blocked-pitch/dropout42/production-released-entry56-vocals/observer56.cpp'
BASE_SHA='903aa53bee9d8886965a07d02b0902cc3983685eea2e467a058d21b75bfab61a'
OUT=Path(__file__).with_name('observer68.cpp')

FRIEND=r'''
    static const AdaptiveVoiceTracker& tracker68(const RealtimeEngine& e) noexcept {return e.adaptivePitchTracker_;}
    static double carrier68(const RealtimeEngine& e) noexcept {return e.hz_;}
    static std::uint64_t clock68(const RealtimeEngine& e) noexcept {return e.clock_;}
    static std::uint64_t epoch68(const RealtimeEngine& e) noexcept {return e.resetEpoch_;}
'''

SIDECAR=r'''
// Diagnostic-only complete curve/trough records. Never feeds the engine.
#if VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE != 0
#error Adaptive68_baseline_requires_explicit_cache0
#endif
#if VOXSHIFT_REENTRY56_TRACE
class Trough68 {
    struct Previous {
        bool available=false,voiced=false,confirmed=false;
        std::uint64_t frame=0,estimate=0,stable=0;
        double selectionHz=0,confirmedHz=0,postCarrierHz=0;
    } previous_;
    bool haveEpoch_=false,haveConfirmed_=false,haveAnalysisClock_=false;
    bool pendingEpochChange_=false,pendingClockDiscontinuity_=false;
    std::uint64_t epoch_=0,confirmedFrame_=0,confirmedEvidence_=0,confirmedSamplesSeen_=0;
    std::uint64_t previousSamplesSeen_=0,previousEstimateSample_=0;
    std::uint64_t clockDiscontinuities_=0,pendingClockDiscontinuities_=0;
    double confirmedHz_=0.;
    std::ofstream out_;
    std::vector<double> curve_;
    std::size_t first_=0,last_=0;
    vox::AdaptiveVoiceSettings declaredPolicy_;
    std::uint64_t records_=0,troughs_=0,eligible_=0,queries_=0,nonfinite_=0;
    static void number(std::ostream& out,double value){
        if(!std::isfinite(value))out<<"null";
        else if(value==0.)out<<(std::signbit(value)?"-0.0":"0.0");
        else out<<value;
    }
    static void boolean(std::ostream& out,bool value){out<<(value?"true":"false");}
    void previous(){
        out_<<"\"previous_publication\":";
        if(!previous_.available){out_<<"null";return;}
        out_<<"{\"frame\":"<<previous_.frame<<",\"estimate_sample\":"<<previous_.estimate
            <<",\"selection_hz\":";number(out_,previous_.selectionHz);
        out_<<",\"selection_voiced\":";boolean(out_,previous_.voiced);
        out_<<",\"stable_estimates\":"<<previous_.stable<<",\"confirmed_available\":";boolean(out_,previous_.confirmed);
        out_<<",\"confirmed_hz\":";number(out_,previous_.confirmedHz);
        out_<<",\"post_source_hz\":";number(out_,previous_.postCarrierHz);out_<<'}';
    }
public:
    Trough68(const std::string& path,const vox::RealtimeEngine& engine,double rate,const vox::RealtimeSettings& settings)
        :out_(path),first_(vox::RealtimeEngineTestAccess::tracker68(engine).minimumYinLag()),
         last_(vox::RealtimeEngineTestAccess::tracker68(engine).maximumYinLag()){
        require(bool(out_),"Cannot open trough68 sidecar");out_.imbue(std::locale::classic());out_<<std::setprecision(17);
        require(first_>0&&last_>=first_&&last_<4096,"Unexpected bounded tracker lag geometry");
        curve_.resize(last_+2);declaredPolicy_.sampleRate=rate;
        declaredPolicy_.preferStableYinOnCrossingConflict=settings.preferStableYinOnCrossingConflict;
        // Canonical RealtimeEngine::prepare constructs AdaptiveVoiceSettings
        // defaults, then sets precisely sampleRate/preferStableYin... above.
        // These source-bound policy values are declared, not private getters.
    }
    void publication(const vox::RealtimeEngine& engine,std::size_t frame,double preCarrierHz){
        const auto local=engine.lastLocalPitchEvidence();
        const auto epoch=vox::RealtimeEngineTestAccess::epoch68(engine);
        const bool epochChanged=haveEpoch_&&epoch!=epoch_;
        if(!haveEpoch_||epochChanged){previous_={};haveConfirmed_=false;epoch_=epoch;haveEpoch_=true;}
        pendingEpochChange_=pendingEpochChange_||epochChanged;
        // Observe clocks on EVERY tick so a reset followed by cold history
        // cannot disappear between two distant publication records. A fixed
        // estimate stamp between publications is ordinary, not discontinuity.
        const bool clockDiscontinuity=haveAnalysisClock_&&(
            local.samplesSeen<=previousSamplesSeen_||local.fullRange.estimateSample<previousEstimateSample_
            ||(local.fullRange.updated&&local.fullRange.estimateSample<=previousEstimateSample_));
        if(clockDiscontinuity){
            previous_={};haveConfirmed_=false;pendingClockDiscontinuity_=true;
            ++clockDiscontinuities_;++pendingClockDiscontinuities_;
        }
        previousSamplesSeen_=local.samplesSeen;previousEstimateSample_=local.fullRange.estimateSample;haveAnalysisClock_=true;
        if(!local.fullRange.updated)return; // No additional records for reset ticks.
        const auto& tracker=vox::RealtimeEngineTestAccess::tracker68(engine);
        require(tracker.minimumYinLag()==first_&&tracker.maximumYinLag()==last_,"Trough68 lag geometry changed; no truncation");
        require(!haveConfirmed_||local.samplesSeen>=confirmedSamplesSeen_,"Trough68 diagnostic age would underflow");
        std::size_t badAll=0,badSearch=0;
        double minimum=std::numeric_limits<double>::infinity();
        for(std::size_t lag=0;lag<curve_.size();++lag){
            curve_[lag]=tracker.normalizedDifferenceAtLag(lag);
            if(!std::isfinite(curve_[lag])){++badAll;if(lag>=first_&&lag<=last_)++badSearch;}
            else if(lag>=first_&&lag<=last_)minimum=std::min(minimum,curve_[lag]);
        }
        const bool finite=badSearch==0;
        const bool readyRms=local.fullRangeSelection.ready&&!(local.fullRangeSelection.rms<=1.e-5);
        const bool globalConfidence=finite&&!(1.-minimum<declaredPolicy_.minimumYinConfidence);
        const bool outer=readyRms&&finite&&globalConfidence;
        std::size_t count=0,admitted=0,firstAdmitted=0;
        out_<<"{\"schema\":\"voxshift-adaptive68-trough-publication-v1\",\"frame\":"<<frame
            <<",\"engine_clock_after_tick\":"<<vox::RealtimeEngineTestAccess::clock68(engine)
            <<",\"engine_reset_epoch\":"<<epoch<<",\"epoch_changed_since_last_publication\":";boolean(out_,pendingEpochChange_);
        out_<<",\"analysis_clock_discontinuity_since_previous_publication\":";boolean(out_,pendingClockDiscontinuity_);
        out_<<",\"analysis_clock_discontinuities_since_previous_publication\":"<<pendingClockDiscontinuities_
            <<",\"analysis_clock_discontinuities_total\":"<<clockDiscontinuities_;
        out_<<",\"pre_tick_source_hz\":";number(out_,preCarrierHz);
        out_<<",\"post_tick_source_hz\":";number(out_,vox::RealtimeEngineTestAccess::carrier68(engine));
        const auto observation=engine.observation();
        out_<<",\"analysis_reference_channel\":"<<int(observation.analysisReferenceChannel)
            <<",\"analysis_reference_switches\":"<<observation.analysisReferenceSwitches<<',';
        previous();out_<<",\"last_confirmed_publication\":";
        if(!haveConfirmed_)out_<<"null";
        else{out_<<"{\"frame\":"<<confirmedFrame_<<",\"evidence_sample\":"<<confirmedEvidence_
                 <<",\"source_age_samples\":"<<local.samplesSeen-confirmedSamplesSeen_<<",\"hz\":";
             number(out_,confirmedHz_);out_<<'}';}
        out_<<",\"raw\":{\"samples_seen\":"<<local.fullRange.samplesSeen
            <<",\"estimate_sample\":"<<local.fullRange.estimateSample<<",\"ready\":";boolean(out_,local.fullRange.ready);
        out_<<",\"voiced\":";boolean(out_,local.fullRange.voiced);
        out_<<",\"hz\":";number(out_,local.fullRange.frequencyHz);
        out_<<",\"period_samples\":";number(out_,local.fullRange.periodSamples);
        out_<<",\"confidence\":";number(out_,local.fullRange.confidence);
        out_<<",\"rms\":";number(out_,local.fullRange.rms);out_<<'}';
        out_<<",\"selection\":{\"hz\":";number(out_,local.fullRangeSelection.frequencyHz);
        out_<<",\"period_samples\":";number(out_,local.fullRangeSelection.periodSamples);
        out_<<",\"confidence\":";number(out_,local.fullRangeSelection.confidence);
        out_<<",\"voiced\":";boolean(out_,local.fullRangeSelection.voiced);
        out_<<",\"integer_global_minimum\":";number(out_,local.yinGlobalMinimum);
        out_<<",\"selected_integer_lag\":"<<local.yinSelectedLag<<",\"near_minimum_troughs\":"<<local.yinNearMinimumTroughs
            <<",\"stable_estimates\":"<<local.stableYinEstimates<<",\"confirmed_available\":";boolean(out_,local.confirmed.available);
        out_<<",\"confirmed_hz\":";number(out_,local.confirmed.frequencyHz);
        out_<<",\"selected_available\":";boolean(out_,local.selected.available);
        out_<<",\"selected_hz\":";number(out_,local.selected.frequencyHz);out_<<'}';
        out_<<",\"policy\":{\"source\":\"source-bound AdaptiveVoiceSettings defaults plus canonical rate/conflict preference\",\"integer_confidence_minimum\":";
        number(out_,declaredPolicy_.minimumYinConfidence);out_<<",\"near_global_absolute_gap\":";
        number(out_,declaredPolicy_.yinGlobalMinimumAbsoluteGap);out_<<",\"stable_cents\":";
        number(out_,declaredPolicy_.stableCents);out_<<",\"stable_estimates\":"<<declaredPolicy_.stableYinEstimates
            <<",\"prefer_stable_yin_on_crossing_conflict\":";boolean(out_,declaredPolicy_.preferStableYinOnCrossingConflict);
        out_<<",\"silence_rms\":0.00001,\"new_refined_score_computed\":false}"
            <<",\"minimum_lag\":"<<first_<<",\"maximum_lag\":"<<last_
            <<",\"curve_first_lag\":0,\"curve_last_lag\":"<<last_+1<<",\"curve\":[";
        for(std::size_t lag=0;lag<curve_.size();++lag){if(lag)out_<<',';number(out_,curve_[lag]);}
        out_<<"],\"nonfinite_curve_values\":"<<badAll<<",\"nonfinite_search_values\":"<<badSearch
            <<",\"curve_complete\":true,\"outer_gates\":{\"ready_and_literal_rms_pass\":";boolean(out_,readyRms);
        out_<<",\"search_curve_finite\":";boolean(out_,finite);
        out_<<",\"global_integer_confidence_pass\":";boolean(out_,globalConfidence);
        out_<<",\"all_pass\":";boolean(out_,outer);
        out_<<"},\"observed_search_minimum\":";number(out_,finite?minimum:std::numeric_limits<double>::quiet_NaN());
        out_<<",\"troughs\":[";
        for(std::size_t lag=first_;lag<=last_;++lag){
            const double a=curve_[lag-1],b=curve_[lag],c=curve_[lag+1];
            const bool left=lag==first_||b<=a,right=lag==last_||b<c;
            if(!(left&&right))continue;
            const bool confidence=std::isfinite(b)&&!(1.-b<declaredPolicy_.minimumYinConfidence);
            const bool gap=finite&&!(b>minimum+declaredPolicy_.yinGlobalMinimumAbsoluteGap);
            const bool eligible=outer&&confidence&&gap;
            if(count++)out_<<',';
            if(eligible){++admitted;if(!firstAdmitted)firstAdmitted=lag;}
            out_<<"{\"lag\":"<<lag<<",\"a\":";number(out_,a);out_<<",\"b\":";number(out_,b);out_<<",\"c\":";number(out_,c);
            out_<<",\"integer_confidence\":";number(out_,std::isfinite(b)?1.-b:std::numeric_limits<double>::quiet_NaN());
            out_<<",\"raw_global_gap\":";number(out_,finite?b-minimum:std::numeric_limits<double>::quiet_NaN());
            out_<<",\"left_boundary_or_nonincreasing\":";boolean(out_,left);
            out_<<",\"right_boundary_or_strict_increasing\":";boolean(out_,right);
            out_<<",\"integer_confidence_pass\":";boolean(out_,confidence);
            out_<<",\"near_global_gap_pass\":";boolean(out_,gap);
            out_<<",\"original_outer_pass\":";boolean(out_,outer);
            out_<<",\"original_eligible\":";boolean(out_,eligible);
            out_<<",\"actual_selected\":";boolean(out_,local.yinSelectedLag==lag);out_<<'}';
        }
        out_<<"],\"trough_count\":"<<count<<",\"eligible_trough_count\":"<<admitted
            <<",\"first_eligible_lag\":"<<firstAdmitted<<",\"selected_lag_reconstruction_matches\":";
        boolean(out_,firstAdmitted==local.yinSelectedLag);out_<<",\"eligible_count_reconstruction_matches\":";
        boolean(out_,admitted==local.yinNearMinimumTroughs);out_<<"}\n";
        require(bool(out_),"Trough68 sidecar write failed");
        ++records_;troughs_+=count;eligible_+=admitted;queries_+=curve_.size();nonfinite_+=badAll;
        pendingEpochChange_=pendingClockDiscontinuity_=false;pendingClockDiscontinuities_=0;
        previous_={true,local.fullRangeSelection.voiced,local.confirmed.available,std::uint64_t(frame),
            local.fullRange.estimateSample,std::uint64_t(local.stableYinEstimates),local.fullRangeSelection.frequencyHz,
            local.confirmed.frequencyHz,vox::RealtimeEngineTestAccess::carrier68(engine)};
        if(local.confirmed.available){haveConfirmed_=true;confirmedFrame_=frame;confirmedEvidence_=local.confirmed.evidenceSample;
            confirmedSamplesSeen_=local.samplesSeen;confirmedHz_=local.confirmed.frequencyHz;}
    }
    void close(){out_.close();require(bool(out_),"Trough68 sidecar close failed");}
    void metadata(std::ostream& out)const{
        out<<"{\"enabled\":true,\"schema\":\"voxshift-adaptive68-trough-publication-v1\",\"suffix\":\".trough68.jsonl\",\"publication_records\":"
           <<records_<<",\"all_trough_records\":"<<troughs_<<",\"eligible_trough_records\":"<<eligible_
           <<",\"normalized_curve_queries\":"<<queries_<<",\"nonfinite_curve_values\":"<<nonfinite_
           <<",\"analysis_clock_discontinuities\":"<<clockDiscontinuities_
           <<",\"pending_analysis_clock_discontinuities\":"<<pendingClockDiscontinuities_
           <<",\"minimum_lag\":"<<first_<<",\"maximum_lag\":"<<last_<<",\"publication_only\":true,\"curve_complete\":true,\"truth_input\":false}";
    }
};
#endif
'''


def replace_once(source,old,new):
    if source.count(old)!=1:raise ValueError('Expected one exact observer56 insertion: '+repr(old[:75]))
    return source.replace(old,new,1)


def build():
    if sha256(BASE)!=BASE_SHA:raise ValueError('Immutable observer56 changed')
    source=BASE.read_text()
    source=replace_once(source,'struct RealtimeEngineTestAccess {','struct RealtimeEngineTestAccess {'+FRIEND)
    source=replace_once(source,'#endif\n}\n\nint main(int argc,char** argv){','#endif\n'+SIDECAR+'}\n\nint main(int argc,char** argv){')
    source=replace_once(source,'        const auto preloopFp=fp();','''#if VOXSHIFT_REENTRY56_TRACE
        Trough68 trough68(tracePath+".trough68.jsonl",*engine,double(rate),settings);
#endif
        const auto preloopFp=fp();''')
    source=replace_once(source,'                const auto before=vox::RealtimeEngineTestAccess::before(*engine);','''                const auto before=vox::RealtimeEngineTestAccess::before(*engine);
                const auto preCarrier68=vox::RealtimeEngineTestAccess::carrier68(*engine);''')
    needle='                require(vox::RealtimeEngineTestAccess::currentTables(tables,*engine,frame,tableRecords,tableBytes),"Cannot write owned current table bytes");'
    source=replace_once(source,needle,needle+'\n                trough68.publication(*engine,frame,preCarrier68);')
    source=replace_once(source,'        const auto postloopFp=fp();','''#if VOXSHIFT_REENTRY56_TRACE
        trough68.close();
#endif
        const auto postloopFp=fp();''')
    needle='        meta<<"],\\"table_records\\":"<<tableRecords'
    replacement='''        meta<<"],\\"trough68\\":";
#if VOXSHIFT_REENTRY56_TRACE
        trough68.metadata(meta);
#else
        meta<<"{\\"enabled\\":false,\\"publication_records\\":0,\\"truth_input\\":false}";
#endif
        meta<<",\\"table_records\\":"<<tableRecords'''
    source=replace_once(source,needle,replacement)
    return '// Generated by research/adaptive68/generate_observer68.py from immutable observer56.\n'+source


def main():
    source=build()
    if OUT.exists():raise ValueError('Observer68 already exists; preserve/review before regeneration')
    OUT.write_text(source)
    schema=dict(schema='voxshift-adaptive68-sidecar-contract-v1',base_observer=dict(path=str(BASE),sha256=BASE_SHA),
        observer=dict(path=str(OUT),sha256=sha256(OUT)),generator=dict(path=str(Path(__file__).resolve()),sha256=sha256(__file__)),
        format='JSONL; one complete object after each actual local.fullRange.updated tick, TRACE1 only',
        record_schema='voxshift-adaptive68-trough-publication-v1',suffix='.trough68.jsonl',
        metadata='meta.trough68; enabled/publication_records/all_trough_records/eligible_trough_records/normalized_curve_queries/nonfinite_curve_values/analysis_clock_discontinuities/pending_analysis_clock_discontinuities/minimum_lag/maximum_lag',
        top_level_fields=['frame','engine_clock_after_tick','engine_reset_epoch','epoch_changed_since_last_publication',
            'analysis_clock_discontinuity_since_previous_publication','analysis_clock_discontinuities_since_previous_publication','analysis_clock_discontinuities_total',
            'pre_tick_source_hz','post_tick_source_hz','analysis_reference_channel','analysis_reference_switches',
            'previous_publication','last_confirmed_publication','raw','selection','policy','minimum_lag','maximum_lag',
            'curve_first_lag','curve_last_lag','curve','nonfinite_curve_values','nonfinite_search_values','curve_complete',
            'outer_gates','observed_search_minimum','troughs','trough_count','eligible_trough_count','first_eligible_lag',
            'selected_lag_reconstruction_matches','eligible_count_reconstruction_matches'],
        trough_fields=['lag','a','b','c','integer_confidence','raw_global_gap','left_boundary_or_nonincreasing',
            'right_boundary_or_strict_increasing','integer_confidence_pass','near_global_gap_pass','original_outer_pass','original_eligible','actual_selected'],
        raw_fields=['samples_seen','estimate_sample','ready','voiced','hz','period_samples','confidence','rms'],
        selection_fields=['hz','period_samples','confidence','voiced','integer_global_minimum','selected_integer_lag',
            'near_minimum_troughs','stable_estimates','confirmed_available','confirmed_hz','selected_available','selected_hz'],
        curve_rule='curve[lag] is exact current normalizedDifferenceAtLag(lag), covering0..maximum_lag+1 inclusive. Nonfinite values are null with counts; finite zero sign is retained.',
        trough_rule='Every lag in inclusive min/max with (lag==min||b<=a)&&(lag==max||b<c), without truncation. Original ready/RMS, full-search finite and global-confidence gates remain separate from per-trough integer-confidence/absolute-gap gates.',
        temporal_rule='Previous/last-confirmed diagnostic histories clear immediately on engine epoch change or nonmonotonic tracker samplesSeen/estimateSample. Clocks are inspected every tick; discontinuities latch until the next actual YIN publication with flags/counters, never extra records. Fixed estimate stamps between publications are normal. An explicit pre-subtraction guard prevents unsigned age underflow. No history is fed to the engine. pre_tick_source_hz is the actual carrier before this tick.',
        numeric_policy='No new refined score or pitch decision; predicates use source-bound canonical AdaptiveVoiceSettings defaults and existing getters. No truth input or production source change.',
        original_trace_columns=169,original_protocol='13argv RATE BLOCK TRACE_PATH META_PATH N0..N7; stdin/stdout stereoFloat32;44100/128; original Drive0/P-12/F-3/Mix100 control profile',
        preparation_phase_performed_compilation=False,preparation_phase_performed_render=False)
    write_json(OUT.with_name('sidecar-schema.json'),schema)
    print(json.dumps(dict(observer_sha256=sha256(OUT),schema_sha256=sha256(OUT.with_name('sidecar-schema.json')))))


if __name__=='__main__':main()
