"""Derive a guard metadata/JSONL adapter without changing the original227fields.

Only one observational write is added after the existing publication's curve
write. Removing that exact statement must recover the complete original tick
and observation loop byte-for-byte. No truth, renderer or timer is introduced.
"""
from pathlib import Path

from dsp_lab.provenance import sha256

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'research/adaptive74/probe74.cpp'
BASE_SHA = '6c0495ca76fbed060fb6ae28d3b74dab949aac0291b669f2a6e8744f09235e97'
NAMES = (
    'proposed_publications', 'proposed71_publications', 'proposed74_publications',
    'accepted_publications', 'vetoed_publications', 'refused_publications',
    'refused_family_publications', 'refused_support_publications',
    'refused_scorer_publications', 'refused_reference_energy_publications',
    'read_requests', 'successful_reads')


def build():
    if sha256(BASE) != BASE_SHA:
        raise ValueError('Frozen tracker74 observer changed')
    source = original = BASE.read_text()
    additions = r'''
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
constexpr const char* GuardNames[]=GUARD_NAMES;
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
'''.replace('GUARD_NAMES', '{' + ','.join('"'+name+'"' for name in NAMES) + '}')
    log_statement = '                        guardRecords+=writeGuardObservation(guard,tracker,frame)?1:0;\n'
    changes = [
        ('}\n}\n\nint main(int argc,char** argv)', '}' + additions + '}\n\nint main(int argc,char** argv)'),
        ('        require(argc==5,"RATE BLOCK TRACE_PATH CURVE_PATH required");',
         '        require(argc==6,"RATE BLOCK TRACE_PATH CURVE_PATH GUARD_PATH required");'),
        ('        std::ofstream trace(argv[3],std::ios::binary),curves(argv[4],std::ios::binary);\n'
         '        require(bool(trace)&&bool(curves),"Cannot create owned tracker observations");',
         '        require(guardDiagnostic(tracker)==std::array<std::uint64_t,12>{}&&guardMultiples(tracker)==std::array<std::uint64_t,7>{}\n'
         '            &&guardObservationReset(tracker),"Prepare/reset guard diagnostics not zero");\n'
         '        const auto guardAges=guardReferenceAges(tracker);const auto guardCapacity=guardHistoryCapacity(tracker);\n'
         '        std::ofstream trace(argv[3],std::ios::binary),curves(argv[4],std::ios::binary),guard(argv[5]);\n'
         '        require(bool(trace)&&bool(curves)&&bool(guard),"Cannot create owned tracker observations");\n'
         '        std::uint64_t guardRecords=0;'),
        ('                        ++publications;queries+=curve.size();\n',
         '                        ++publications;queries+=curve.size();\n'+log_statement),
        ('        const auto finalCounts=diagnostic(tracker);const auto extensionCounts=extensionDiagnostic(tracker);tracker.reset();',
         '        const auto finalCounts=diagnostic(tracker);const auto extensionCounts=extensionDiagnostic(tracker);\n'
         '        const auto guardCounts=guardDiagnostic(tracker);const auto guardMultipleCounts=guardMultiples(tracker);tracker.reset();\n'
         '        const bool guardResetZero=guardDiagnostic(tracker)==std::array<std::uint64_t,12>{}\n'
         '            &&guardMultiples(tracker)==std::array<std::uint64_t,7>{}&&guardObservationReset(tracker);'),
        ('        trace.close();curves.close();require(bool(trace)&&bool(curves),"Observation write failed");',
         '        trace.close();curves.close();guard.close();require(bool(trace)&&bool(curves)&&bool(guard),"Observation write failed");'),
        ('        writeExtensionCounts(std::cout,extensionCounts);std::cout<<"}\\n";return resetZero&&extensionResetZero?0:2;',
         r'''        writeExtensionCounts(std::cout,extensionCounts);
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
        return resetZero&&extensionResetZero&&guardResetZero?0:2;'''),
    ]
    for before, after in changes:
        if source.count(before) != 1:
            raise ValueError('Expected one guard adapter site: '+before)
        source=source.replace(before,after,1)
    anchor='        for(std::size_t begin=0;begin<frames;begin+=128) {'
    stop='        const auto finalCounts=diagnostic(tracker);'
    old_loop=original.split(anchor,1)[1].split(stop,1)[0]
    new_loop=source.split(anchor,1)[1].split(stop,1)[0]
    if new_loop.count(log_statement)!=1 or new_loop.replace(log_statement,'',1)!=old_loop:
        raise ValueError('Original tracker74 processing/227field observation loop changed')
    return '// Generated guard metadata adapter by research/adaptive75/observer75.py.\n'+source


if __name__ == '__main__':
    destination=HERE/'probe75.cpp'
    if destination.exists():
        raise ValueError('Fresh source required; preserve prior observer identity')
    destination.write_text(build())
    print(sha256(destination))
