// Generated guard metadata adapter by research/adaptive75/observer75.py.
// Generated metadata adapter by research/adaptive74/observer74.py.
// Tracker-only observation. No renderer, audible output, truth input or timer.
#include "VoxShiftRenderer.h"
#include "mpc_plugin.h"
#include <array>
#include <cfenv>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <iterator>
#include <string>
#include <vector>

#ifndef VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS
#define VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS 0
#endif

namespace vox {
struct RealtimeEngineTestAccess {
    using Section71 = RealtimeEngine::Section;
    static Section71 section71(double rate,double hz,bool highpass) {
        return RealtimeEngine::section(rate,hz,highpass);
    }
};
}

namespace {
void require(bool ok,const char* message) {if(!ok)throw std::runtime_error(message);}
using Row = std::vector<double>;
using Names = std::vector<std::string>;
void field(Row& values,Names* names,const char* name,double value) {
    values.push_back(value);if(names)names->push_back(name);
}
void evidence(Row& values,Names* names,const char* prefix,const vox::AdaptivePitchEvidence& p) {
#define E(name,expression) values.push_back(double(expression));if(names)names->push_back(std::string(prefix)+"_"+name);
    E("available",p.available) E("source",int(p.source)) E("hz",p.frequencyHz)
    E("period_samples",p.periodSamples) E("yin_confidence",p.yinConfidence)
    E("crossing_consistency",p.crossingConsistency) E("waveform_agreement",p.waveformAgreement)
    E("evidence_sample",p.evidenceSample) E("evidence_age_samples",p.evidenceAgeSamples)
    E("waveform_required_history_samples",p.waveformRequiredHistorySamples)
    E("crossing_history_samples",p.crossingHistorySamples) E("total_required_history_samples",p.totalRequiredHistorySamples)
    E("crossing_observed_span_samples",p.crossingObservedSpanSamples)
    E("support_oldest_age_samples",p.supportOldestAgeSamples) E("support_newest_age_samples",p.supportNewestAgeSamples)
    E("period_multiple",p.periodMultiple) E("supporting_intervals",p.supportingIntervals)
    E("agreeing_candidates",p.agreeingCandidates) E("integer_multiple_ambiguity",p.integerMultipleAmbiguity)
    E("lower_fundamental_unexcluded",p.lowerFundamentalUnexcluded)
#undef E
}
void yin(Row& values,Names* names,const char* prefix,const dsp_lab::runtime::RollingYinResult& p) {
#define Y(name,expression) values.push_back(double(expression));if(names)names->push_back(std::string(prefix)+"_"+name);
    Y("ready",p.ready) Y("voiced",p.voiced) Y("updated",p.updated) Y("hz",p.frequencyHz)
    Y("period_samples",p.periodSamples) Y("confidence",p.confidence) Y("rms",p.rms)
    Y("samples_seen",p.samplesSeen) Y("estimate_sample",p.estimateSample)
#undef Y
}
std::array<std::uint64_t,6> diagnostic(const vox::AdaptiveVoiceTracker& tracker) {
#if VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS
    const auto& d=tracker.harmonicDistinctivenessDiagnostics();
    return {d.eligibleWinnerPublications,d.unsupportedSelectedOffsetPublications,d.refusedFitPublications,
        d.periodMismatchPublications,d.supportedFitPublications,d.rerankedPublications};
#else
    (void)tracker;return {};
#endif
}
constexpr const char* DiagnosticNames[]={"eligible_winner_publications","unsupported_selected_offset_publications",
    "refused_fit_publications","period_mismatch_publications","supported_fit_publications","reranked_publications"};
void observe(Row& values,Names* names,std::size_t frame,const vox::AdaptiveVoiceResult& r,
    const vox::VoiceAnalysisReferenceObservation& ref,std::array<double,3> filtered,
    std::size_t originalLag,std::size_t originalCount,const std::array<std::uint64_t,6>& counts) {
    values.clear();
#define F(name,expression) field(values,names,name,double(expression));
    F("frame",frame) F("callback",frame/128) F("callback_offset",frame%128)
    F("samples_seen",r.samplesSeen) F("updated",r.updated)
    F("analysis_left",filtered[0]) F("analysis_right",filtered[1]) F("analysis_selected",filtered[2])
    F("reference_source_samples",ref.sourceSamples) F("reference_mid_samples",ref.midSamples)
    F("reference_left_samples",ref.leftSamples) F("reference_right_samples",ref.rightSamples)
    F("reference_invalid_frames",ref.invalidFrames) F("reference_initial_selections",ref.initialSelections)
    F("reference_channel_switches",ref.channelSwitches) F("reference_initial_selection_sample",ref.initialSelectionSample)
    F("reference_last_switch_sample",ref.lastSwitchSample) F("reference_last_switch_dominance_start_sample",ref.lastSwitchDominanceStartSample)
    F("reference_dominance_start_sample",ref.dominanceStartSample) F("reference_pending_switch_samples",ref.pendingSwitchSamples)
    F("reference_left_mean_square",ref.leftMeanSquare) F("reference_right_mean_square",ref.rightMeanSquare)
    F("reference_last_switch_selected_mean_square",ref.lastSwitchSelectedMeanSquare)
    F("reference_last_switch_alternate_mean_square",ref.lastSwitchAlternateMeanSquare)
    F("reference_selected",int(ref.selected)) F("reference_initialized",ref.initialized)
    yin(values,names,"full_range",r.fullRange);yin(values,names,"selection",r.fullRangeSelection);
    F("yin_global_minimum",r.yinGlobalMinimum) F("yin_selected_lag",r.yinSelectedLag)
    F("yin_near_minimum_troughs",r.yinNearMinimumTroughs)
    F("original_earliest_eligible_lag",originalLag) F("original_eligible_troughs",originalCount)
    F("full_range_required_history_samples",r.fullRangeRequiredHistorySamples)
    F("full_range_window_samples",r.fullRangeWindowSamples)
    F("stable_yin_estimates",r.stableYinEstimates) F("strong_crossing_candidates",r.strongCrossingCandidates)
    F("crossing_yin_conflict",r.crossingYinConflict) F("confirmed_despite_crossing_conflict",r.confirmedDespiteCrossingConflict)
    evidence(values,names,"provisional",r.provisional);evidence(values,names,"confirmed",r.confirmed);evidence(values,names,"selected",r.selected);
    const auto& c=r.crossings;
    F("crossings_updated",c.updated) F("crossings_detected",c.crossingDetected)
    F("crossings_samples_seen",c.samplesSeen) F("crossings_ending_sample",c.crossingEndingSample)
    F("crossings_fraction",c.crossingFraction) F("crossings_last_interval_samples",c.lastIntervalSamples)
    F("crossings_mean_interval_samples",c.meanIntervalSamples) F("crossings_relative_interval_spread",c.relativeIntervalSpread)
    F("crossings_interval_count",c.intervalCount) F("crossings_candidate_count",c.candidateCount)
    for(std::size_t index=0;index<c.candidates.size();++index) {
        const auto& p=c.candidates[index];const auto prefix=names?std::string("crossing_candidate_")+std::to_string(index)+"_":std::string{};
#define C(name,expression) values.push_back(double(expression));if(names)names->push_back(prefix+name);
        C("period_samples",p.periodSamples) C("hz",p.frequencyHz) C("period_multiple",p.periodMultiple)
        C("supporting_intervals",p.supportingIntervals) C("crossing_supported",p.crossingSupported)
        C("crossing_confidence",p.crossingConfidence) C("required_comparison_pairs",p.requiredComparisonPairs)
        C("compared_pairs",p.comparedPairs) C("required_history_samples",p.requiredHistorySamples)
        C("waveform_ready",p.waveformReady) C("normalized_difference",p.normalizedDifference) C("waveform_confidence",p.waveformConfidence)
#undef C
    }
    for(std::size_t i=0;i<counts.size();++i){values.push_back(double(counts[i]));if(names)names->push_back(std::string("harmonic_")+DiagnosticNames[i]);}
#undef F
}
void writeCounts(std::ostream& out,const std::array<std::uint64_t,6>& counts) {
    out<<'{';for(std::size_t i=0;i<counts.size();++i){if(i)out<<',';out<<'"'<<DiagnosticNames[i]<<"\":"<<counts[i];}out<<'}';
}
#ifndef VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION
#define VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION 0
#endif
std::array<std::uint64_t,13> extensionDiagnostic(const vox::AdaptiveVoiceTracker& tracker) {
#if VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION
    const auto& d=tracker.refinedHarmonicExtensionDiagnostics();
    return {d.baseEligibleWinnerPublications,d.baseAbstainedPublications,d.baseRerankedPublications,
        d.supportedInertPublications,d.refusedShortFitPublications,d.shortPeriodMismatchPublications,
        d.qualifiedShortFitPublications,d.eligibleFamilyCandidates,d.refusedLongFitCandidates,
        d.longPeriodMismatchCandidates,d.qualifiedLongFitCandidates,d.factorFourRejectedCandidates,
        d.acceptedPublications};
#else
    (void)tracker;return {};
#endif
}
constexpr const char* ExtensionNames[]={"base_eligible_winner_publications","base_abstained_publications","base_reranked_publications","supported_inert_publications","refused_short_fit_publications","short_period_mismatch_publications","qualified_short_fit_publications","eligible_family_candidates","refused_long_fit_candidates","long_period_mismatch_candidates","qualified_long_fit_candidates","factor_four_rejected_candidates","accepted_publications"};
void writeExtensionCounts(std::ostream& out,const std::array<std::uint64_t,13>& counts) {
    out<<'{';for(std::size_t i=0;i<counts.size();++i){if(i)out<<',';out<<'"'<<ExtensionNames[i]<<"\":"<<counts[i];}out<<'}';
}
#ifndef VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
#define VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD 0
#endif
std::array<std::uint64_t,12> guardDiagnostic(const vox::AdaptiveVoiceTracker& tracker) {
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
    const auto& d=tracker.verifiedFamilyGuardDiagnostics();
    return {d.proposedPublications,d.proposed71Publications,d.proposed74Publications,
        d.acceptedPublications,d.vetoedPublications,d.refusedPublications,
        d.refusedFamilyPublications,d.refusedSupportPublications,d.refusedScorerPublications,
        d.refusedReferenceEnergyPublications,d.readRequests,d.successfulReads};
#else
    (void)tracker;return {};
#endif
}
std::array<std::uint64_t,7> guardMultiples(const vox::AdaptiveVoiceTracker& tracker) {
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
    return tracker.verifiedFamilyGuardDiagnostics().periodMultipleProposals;
#else
    (void)tracker;return {};
#endif
}
std::array<double,32> guardReferenceAges(const vox::AdaptiveVoiceTracker& tracker) {
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
    return tracker.verifiedFamilyReferenceAges();
#else
    (void)tracker;return {};
#endif
}
std::size_t guardHistoryCapacity(const vox::AdaptiveVoiceTracker& tracker) {
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
    return tracker.verifiedFamilyHistoryCapacity();
#else
    (void)tracker;return 0;
#endif
}
bool guardObservationReset(const vox::AdaptiveVoiceTracker& tracker) {
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
    const auto& o=tracker.verifiedFamilyGuardObservation();
    return !o.publication&&!o.proposedBy71&&!o.samplesSeen&&!o.estimateSample&&!o.earliestLag&&!o.proposedLag
        &&!o.periodMultiple&&!o.referencePairs&&!o.writtenHistorySamples&&!o.readRequests&&!o.successfulReads
        &&!o.minimumTapAge&&!o.maximumTapAge&&o.earliestPeriodSamples==0.&&o.proposedLongPeriodSamples==0.
        &&o.derivedShortPeriodSamples==0.&&o.firstReferenceAge==0.&&o.lastReferenceAge==0.&&o.maximumReadableAge==0.
        &&o.earliestFrequencyHz==0.&&o.proposedFrequencyHz==0.&&o.earliestConfidence==0.&&o.proposedConfidence==0.
        &&o.disposition==vox::AdaptiveVoiceTracker::VerifiedFamilyGuardDisposition::notProposed
        &&!o.residual.usable()&&std::isnan(o.residual.referenceEnergy)&&std::isnan(o.residual.shortSquaredError)
        &&std::isnan(o.residual.longSquaredError)&&std::isnan(o.residual.normalizedShort)
        &&std::isnan(o.residual.normalizedLong)&&!o.residual.completedPairs&&!o.residual.readCalls;
#else
    (void)tracker;return true;
#endif
}
constexpr const char* GuardNames[]={"proposed_publications","proposed71_publications","proposed74_publications","accepted_publications","vetoed_publications","refused_publications","refused_family_publications","refused_support_publications","refused_scorer_publications","refused_reference_energy_publications","read_requests","successful_reads"};
void writeGuardCounts(std::ostream& out,const std::array<std::uint64_t,12>& counts) {
    out<<'{';for(std::size_t i=0;i<counts.size();++i){if(i)out<<',';out<<'"'<<GuardNames[i]<<'"'<<':'<<counts[i];}out<<'}';
}
template<class T,std::size_t N> void writeGuardArray(std::ostream& out,const std::array<T,N>& values) {
    out<<'[';for(std::size_t i=0;i<N;++i){if(i)out<<',';out<<values[i];}out<<']';
}
void guardNumber(std::ostream& out,const char* name,double value) {
    out<<','<<'"'<<name<<'"'<<':';if(std::isfinite(value))out<<value;else out<<"null";
}
bool writeGuardObservation(std::ostream& out,const vox::AdaptiveVoiceTracker& tracker,std::size_t frame) {
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
    const auto& o=tracker.verifiedFamilyGuardObservation();
    if(o.disposition==vox::AdaptiveVoiceTracker::VerifiedFamilyGuardDisposition::notProposed)return false;
    require(o.publication&&o.samplesSeen==tracker.result().samplesSeen
        &&o.estimateSample==tracker.result().fullRange.estimateSample,"Current guard publication clock mismatch");
    out<<std::setprecision(17)<<"{\"frame\":"<<frame<<",\"samples_seen\":"<<o.samplesSeen
        <<",\"estimate_sample\":"<<o.estimateSample<<",\"disposition\":"<<int(o.disposition)
        <<",\"proposed_by71\":"<<(o.proposedBy71?"true":"false")
        <<",\"earliest_lag\":"<<o.earliestLag<<",\"proposed_lag\":"<<o.proposedLag
        <<",\"period_multiple\":"<<o.periodMultiple<<",\"reference_pairs\":"<<o.referencePairs
        <<",\"written_history_samples\":"<<o.writtenHistorySamples
        <<",\"read_requests\":"<<o.readRequests<<",\"successful_reads\":"<<o.successfulReads
        <<",\"minimum_tap_age\":"<<o.minimumTapAge<<",\"maximum_tap_age\":"<<o.maximumTapAge
        <<",\"residual_status\":"<<int(o.residual.status)
        <<",\"completed_pairs\":"<<o.residual.completedPairs<<",\"residual_read_calls\":"<<o.residual.readCalls;
    guardNumber(out,"earliest_period",o.earliestPeriodSamples);
    guardNumber(out,"proposed_long_period",o.proposedLongPeriodSamples);
    guardNumber(out,"earliest_hz",o.earliestFrequencyHz);
    guardNumber(out,"proposed_hz",o.proposedFrequencyHz);
    guardNumber(out,"earliest_confidence",o.earliestConfidence);
    guardNumber(out,"proposed_confidence",o.proposedConfidence);
    guardNumber(out,"derived_short_period",o.derivedShortPeriodSamples);
    guardNumber(out,"first_reference_age",o.firstReferenceAge);
    guardNumber(out,"last_reference_age",o.lastReferenceAge);
    guardNumber(out,"maximum_readable_age",o.maximumReadableAge);
    guardNumber(out,"reference_energy",o.residual.referenceEnergy);
    guardNumber(out,"short_squared_error",o.residual.shortSquaredError);
    guardNumber(out,"long_squared_error",o.residual.longSquaredError);
    guardNumber(out,"normalized_short",o.residual.normalizedShort);
    guardNumber(out,"normalized_long",o.residual.normalizedLong);
    out<<"}\n";return true;
#else
    (void)out;(void)tracker;(void)frame;return false;
#endif
}
}

int main(int argc,char** argv) {
    try {
        require(argc==6,"RATE BLOCK TRACE_PATH CURVE_PATH GUARD_PATH required");
        const int rate=std::stoi(argv[1]),block=std::stoi(argv[2]);
        require((rate==44100||rate==48000)&&block==128,"Declared rates and128 frames required");
        const std::vector<char> bytes((std::istreambuf_iterator<char>(std::cin)),std::istreambuf_iterator<char>());
        require(!bytes.empty()&&bytes.size()%(2*sizeof(float))==0,"Complete finite stereoFloat32 input required");
        const std::size_t frames=bytes.size()/(2*sizeof(float));require(frames<=128000&&frames%128==0,"Complete fixed128 input bound exceeded");
        std::vector<float> input(frames*2);std::memcpy(input.data(),bytes.data(),bytes.size());
        for(const auto value:input)require(std::isfinite(value)&&std::abs(value)<=8.f,"Input outside actual bounded source domain");
        require(std::fegetround()==FE_TONEAREST,"Actual RNE environment required");
        auto hpL=vox::RealtimeEngineTestAccess::section71(rate,70.,true),hpR=hpL;
        auto lpL=vox::RealtimeEngineTestAccess::section71(rate,std::min(15000.,rate*.475),false),lpR=lpL;
        vox::VoiceAnalysisReference reference;vox::VoiceAnalysisReferenceSettings ref;
        ref.sampleRate=rate;ref.policy=voxshift_detail::rollingSettings().analysisReference;ref.maximumInputMagnitude=64.;
        require(reference.prepare(ref),"Actual analysis reference preparation failed");
        vox::AdaptiveVoiceTracker tracker;vox::AdaptiveVoiceSettings settings;settings.sampleRate=rate;
        settings.preferStableYinOnCrossingConflict=voxshift_detail::rollingSettings().preferStableYinOnCrossingConflict;
        require(settings.preferStableYinOnCrossingConflict,"Declared stable-YIN preference changed");
        require(ref.policy==vox::VoiceAnalysisReferencePolicy::stableEnergyChannel,"Declared stable-energy reference changed");
        tracker.prepare(settings);tracker.reset();
        require(diagnostic(tracker)==std::array<std::uint64_t,6>{},"Prepare/reset diagnostics not zero");
        require(extensionDiagnostic(tracker)==std::array<std::uint64_t,13>{},"Prepare/reset extension diagnostics not zero");
        require(guardDiagnostic(tracker)==std::array<std::uint64_t,12>{}&&guardMultiples(tracker)==std::array<std::uint64_t,7>{}
            &&guardObservationReset(tracker),"Prepare/reset guard diagnostics not zero");
        const auto guardAges=guardReferenceAges(tracker);const auto guardCapacity=guardHistoryCapacity(tracker);
        std::ofstream trace(argv[3],std::ios::binary),curves(argv[4],std::ios::binary),guard(argv[5]);
        require(bool(trace)&&bool(curves)&&bool(guard),"Cannot create owned tracker observations");
        std::uint64_t guardRecords=0;
        Row values;values.reserve(256);Names columns;columns.reserve(256);
        observe(values,&columns,0,tracker.result(),reference.observation(),{},0,0,diagnostic(tracker));
        const auto first=tracker.minimumYinLag(),last=tracker.maximumYinLag();
        std::vector<double> curve(last+2);std::uint64_t publications=0,queries=0;
        std::size_t originalLag=0,originalCount=0;
        for(std::size_t begin=0;begin<frames;begin+=128) {
            {mpc::ScopedDenormalsOff denormals;
                for(std::size_t frame=begin;frame<std::min(begin+128,frames);++frame) {
                    const double left=lpL.tick(hpL.tick(double(input[frame*2])));
                    const double right=lpR.tick(hpR.tick(double(input[frame*2+1])));
                    const double selected=reference.tick(left,right);const auto& r=tracker.tick(selected);
                    if(r.fullRange.updated) {
                        originalLag=originalCount=0;bool finite=true;double minimum=std::numeric_limits<double>::infinity();
                        for(std::size_t lag=0;lag<curve.size();++lag) {
                            curve[lag]=tracker.normalizedDifferenceAtLag(lag);
                            if(lag>=first&&lag<=last){finite&=std::isfinite(curve[lag]);minimum=std::min(minimum,curve[lag]);}
                        }
                        const bool outer=r.fullRange.ready&&!(r.fullRange.rms<=1.e-5)&&finite&&!(1.-minimum<settings.minimumYinConfidence);
                        for(std::size_t lag=first;lag<=last;++lag) {
                            const double a=curve[lag-1],b=curve[lag],c=curve[lag+1];
                            const bool eligible=outer&&(lag==first||b<=a)&&(lag==last||b<c)&&std::isfinite(b)
                                &&!(1.-b<settings.minimumYinConfidence)&&!(b>minimum+settings.yinGlobalMinimumAbsoluteGap);
                            if(eligible){++originalCount;if(!originalLag)originalLag=lag;}
                        }
                        const std::array<std::uint64_t,3> header{frame,r.samplesSeen,r.fullRange.estimateSample};
                        curves.write(reinterpret_cast<const char*>(header.data()),sizeof(header));
                        curves.write(reinterpret_cast<const char*>(curve.data()),std::streamsize(curve.size()*sizeof(double)));
                        ++publications;queries+=curve.size();
                        guardRecords+=writeGuardObservation(guard,tracker,frame)?1:0;
                    }
                    observe(values,nullptr,frame,r,reference.observation(),{left,right,selected},originalLag,originalCount,diagnostic(tracker));
                    require(values.size()==columns.size(),"Fixed tracker field geometry changed");
                    trace.write(reinterpret_cast<const char*>(values.data()),std::streamsize(values.size()*sizeof(double)));
                }
            }
            require(std::fegetround()==FE_TONEAREST,"Callback changed caller rounding mode");
        }
        const auto finalCounts=diagnostic(tracker);const auto extensionCounts=extensionDiagnostic(tracker);
        const auto guardCounts=guardDiagnostic(tracker);const auto guardMultipleCounts=guardMultiples(tracker);tracker.reset();
        const bool guardResetZero=guardDiagnostic(tracker)==std::array<std::uint64_t,12>{}
            &&guardMultiples(tracker)==std::array<std::uint64_t,7>{}&&guardObservationReset(tracker);
        const bool extensionResetZero=extensionDiagnostic(tracker)==std::array<std::uint64_t,13>{};
        const bool resetZero=diagnostic(tracker)==std::array<std::uint64_t,6>{}&&tracker.result().samplesSeen==0
            &&!tracker.result().selected.available&&!tracker.result().confirmed.available;
        trace.close();curves.close();guard.close();require(bool(trace)&&bool(curves)&&bool(guard),"Observation write failed");
        std::cout<<std::setprecision(17)<<"{\"schema\":\"voxshift-adaptive71-tracker-only-v1\",\"rate\":"<<rate
            <<",\"block\":128,\"frames\":"<<frames<<",\"truth_input\":false,\"renderer_called\":false,\"CPU_timing\":false"
            <<",\"selector\":"<<VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS
            <<",\"analysis_band_hz\":[70,"<<std::min(15000.,rate*.475)<<"],\"actual_engine_Section\":true"
            <<",\"stable_energy_reference\":true,\"prefer_stable_YIN_on_crossing_conflict\":true,\"RNE_each_callback\":true"
            <<",\"columns\":[";
        for(std::size_t i=0;i<columns.size();++i){if(i)std::cout<<',';std::cout<<'"'<<columns[i]<<'"';}
        std::cout<<"],\"trace_columns\":"<<columns.size()<<",\"trace_dtype\":\"native_Float64\",\"minimum_lag\":"<<first
            <<",\"maximum_lag\":"<<last<<",\"curve_records\":"<<publications<<",\"complete_curve_queries\":"<<queries
            <<",\"curve_record_uint64_header_fields\":[\"frame\",\"samples_seen\",\"estimate_sample\"]"
            <<",\"diagnostic_initial_reset_zero\":true,\"diagnostic_final_reset_zero\":"<<(resetZero?"true":"false")<<",\"diagnostics\":";
        writeCounts(std::cout,finalCounts);
        std::cout<<",\"extension_schema\":\"voxshift-adaptive74-metadata-v1\",\"extension_selector\":"<<VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION
            <<",\"extension_initial_reset_zero\":true,\"extension_final_reset_zero\":"<<(extensionResetZero?"true":"false")<<",\"extension_diagnostics\":";
        writeExtensionCounts(std::cout,extensionCounts);
        std::cout<<",\"guard_schema\":\"voxshift-adaptive75-metadata-v1\",\"guard_selector\":"<<VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
            <<",\"guard_initial_reset_zero\":true,\"guard_final_reset_zero\":"<<(guardResetZero?"true":"false")
            <<",\"guard_observation_records\":"<<guardRecords<<",\"guard_history_capacity\":"<<guardCapacity
            <<",\"guard_reference_ages\":";writeGuardArray(std::cout,guardAges);
        std::cout<<",\"guard_diagnostics\":";writeGuardCounts(std::cout,guardCounts);
        std::cout<<",\"guard_period_multiple_proposals\":";writeGuardArray(std::cout,guardMultipleCounts);
        std::cout<<",\"guard_dispositions\":[\"notProposed\",\"accepted\",\"vetoedResidual\",\"refusedFamily\",\"refusedSupport\",\"refusedScorer\",\"refusedReferenceEnergy\"]"
            <<",\"guard_residual_statuses\":[\"usable\",\"invalidArguments\",\"readFailure\",\"nonfiniteSample\",\"numericalFailure\",\"zeroReferenceEnergy\"]"
            <<",\"guard_sinc_taps\":16,\"guard_sinc_phases\":256,\"guard_sinc_cutoff\":1.0,\"guard_reference_pair_count\":32"
            <<",\"guard_prior_counters_are_proposal_stage\":true,\"guard_filtered_analysis_only\":true,\"guard_fixed_output_queue_samples\":0}"<<'\n';
        return resetZero&&extensionResetZero&&guardResetZero?0:2;
    }catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 1;}
}
