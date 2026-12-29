"""Add only extension metadata to the immutable tracker71 observer.

The generated program retains all 227 field expressions and the complete tick
loop literally. It copies thirteen extension counters before reset and exposes
the extension selector, without adding a processing-time observer or policy.
"""
from pathlib import Path

from dsp_lab.provenance import sha256

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'research/adaptive71/probe71.cpp'
BASE_SHA = 'b9cb75d90d2a56ca46003ac2599403c5457e9a97e81e88955b02f194c81f545a'
NAMES = (
    'base_eligible_winner_publications', 'base_abstained_publications',
    'base_reranked_publications', 'supported_inert_publications',
    'refused_short_fit_publications', 'short_period_mismatch_publications',
    'qualified_short_fit_publications', 'eligible_family_candidates',
    'refused_long_fit_candidates', 'long_period_mismatch_candidates',
    'qualified_long_fit_candidates', 'factor_four_rejected_candidates',
    'accepted_publications')


def build():
    """Return deterministic C++ source; refuse changed derivation anchors."""
    if sha256(BASE) != BASE_SHA:
        raise ValueError('Frozen tracker71 observer changed')
    source = original = BASE.read_text()
    additions = '''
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
constexpr const char* ExtensionNames[]={NAMES};
void writeExtensionCounts(std::ostream& out,const std::array<std::uint64_t,13>& counts) {
    out<<'{';for(std::size_t i=0;i<counts.size();++i){if(i)out<<',';out<<'"'<<ExtensionNames[i]<<"\\\":"<<counts[i];}out<<'}';
}
'''.replace('{NAMES}', '{' + ','.join('"'+name+'"' for name in NAMES) + '}')
    changes = [
        ('}\n}\n\nint main(int argc,char** argv)', '}' + additions + '}\n\nint main(int argc,char** argv)'),
        ('        require(diagnostic(tracker)==std::array<std::uint64_t,6>{},"Prepare/reset diagnostics not zero");',
         '        require(diagnostic(tracker)==std::array<std::uint64_t,6>{},"Prepare/reset diagnostics not zero");\n'
         '        require(extensionDiagnostic(tracker)==std::array<std::uint64_t,13>{},"Prepare/reset extension diagnostics not zero");'),
        ('        const auto finalCounts=diagnostic(tracker);tracker.reset();',
         '        const auto finalCounts=diagnostic(tracker);const auto extensionCounts=extensionDiagnostic(tracker);tracker.reset();\n'
         '        const bool extensionResetZero=extensionDiagnostic(tracker)==std::array<std::uint64_t,13>{};'),
        ('        writeCounts(std::cout,finalCounts);std::cout<<"}\\n";return resetZero?0:2;',
         '        writeCounts(std::cout,finalCounts);\n'
         '        std::cout<<",\\"extension_schema\\":\\"voxshift-adaptive74-metadata-v1\\",\\"extension_selector\\":"<<VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION\n'
         '            <<",\\"extension_initial_reset_zero\\":true,\\"extension_final_reset_zero\\":"<<(extensionResetZero?"true":"false")<<",\\"extension_diagnostics\\":";\n'
         '        writeExtensionCounts(std::cout,extensionCounts);std::cout<<"}\\n";return resetZero&&extensionResetZero?0:2;'),
    ]
    for before, after in changes:
        if source.count(before) != 1:
            raise ValueError('Expected one metadata adapter site: ' + before)
        source = source.replace(before, after, 1)
    # Protect every statement of the processing loop, not only field names.
    anchor = '        for(std::size_t begin=0;begin<frames;begin+=128) {'
    stop = '        const auto finalCounts=diagnostic(tracker);'
    if original.split(anchor, 1)[1].split(stop, 1)[0] != source.split(anchor, 1)[1].split(stop, 1)[0]:
        raise ValueError('Tracker71 tick/observation loop changed')
    return '// Generated metadata adapter by research/adaptive74/observer74.py.\n' + source


if __name__ == '__main__':
    destination = HERE / 'probe74.cpp'
    if destination.exists():
        raise ValueError('Fresh source required; preserve previous observer identity')
    destination.write_text(build())
    print(sha256(destination))
