"""Derive one default-off VoxShift policy experiment from sealed tracker75.

This is a source transformation, not a tracker execution. Shared history,
interpolation and residual scoring remain DSP Lab's implementations.
"""
from pathlib import Path
import difflib
import hashlib
import json

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'adaptive75/src/AdaptiveVoiceTracker.h'
BASE_SHA = '2fb66da4530803f934f04818c0205e550b138514c2a22449159a62a08b2f2122'
MACRO = 'VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK'


def build():
    data = BASE.read_bytes()
    if hashlib.sha256(data).hexdigest() != BASE_SHA:
        raise ValueError('The sealed tracker75 source changed')
    text = data.decode()

    def insert(anchor, replacement):
        nonlocal text
        if text.count(anchor) != 1:
            raise ValueError('Source77 anchor is not unique: ' + anchor[:80])
        text = text.replace(anchor, replacement)

    insert('#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD\n#include <array>', '''// Prospective bounded follow-up. An original75 accepted proposal is unchanged.
#ifndef VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK
#define VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK 0
#endif
#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK != 0 && VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK != 1
#error Nested_family_recheck_requires_0_or_1
#endif
#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK && !VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
#error Nested_family_recheck_requires_verified_family_guard_1
#endif
#if VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD
#include <array>''')
    insert('    static constexpr double verifiedFamilyMinimumReferenceEnergy()', '''#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK
    struct NestedFamilyRecheckObservation {
        bool attempted = false, rescued = false;
        std::uint64_t samplesSeen = 0;
        std::size_t readRequests = 0, successfulReads = 0;
        dsp_lab::runtime::experimental::PeriodResidualComparison residual{};
    };
    struct NestedFamilyRecheckDiagnostics {
        std::uint64_t attempts = 0, rescued = 0, retainedVeto = 0, refused = 0;
        std::uint64_t readRequests = 0, successfulReads = 0;
    };
    const NestedFamilyRecheckObservation& nestedFamilyRecheckObservation() const noexcept {
        return nestedFamilyRecheckObservation_;
    }
    const NestedFamilyRecheckDiagnostics& nestedFamilyRecheckDiagnostics() const noexcept {
        return nestedFamilyRecheckDiagnostics_;
    }
    const std::array<double, 63>& nestedFamilyReferenceAges() const noexcept {
        return nestedFamilyReferenceAges_;
    }
#endif
    static constexpr double verifiedFamilyMinimumReferenceEnergy()''')
    insert('        verifiedFamilyHistory_.prepare(required + 2);', '''#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK
        // Keep all32 original ages and add one integer midpoint per interval.
        // Prepare, never the callback, checks all63 references are distinct.
        for (std::size_t i = 0; i < verifiedFamilyPairCount_; ++i) {
            nestedFamilyReferenceAges_[2 * i] = verifiedFamilyReferenceAges_[i];
            if (i + 1 == verifiedFamilyPairCount_) continue;
            const double midpoint = std::floor((verifiedFamilyReferenceAges_[i] +
                verifiedFamilyReferenceAges_[i + 1]) * .5);
            if (!(midpoint > verifiedFamilyReferenceAges_[i] &&
                  midpoint < verifiedFamilyReferenceAges_[i + 1]))
                throw std::invalid_argument("Nested family recheck requires63 distinct supported ages");
            nestedFamilyReferenceAges_[2 * i + 1] = midpoint;
        }
#endif
        verifiedFamilyHistory_.prepare(required + 2);''')
    insert('        verifiedFamilyGuardDiagnostics_ = {};\n        verifiedFamilyGuardObservation_ = {};', '''        verifiedFamilyGuardDiagnostics_ = {};
        verifiedFamilyGuardObservation_ = {};
#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK
        nestedFamilyRecheckDiagnostics_ = {};
        nestedFamilyRecheckObservation_ = {};
#endif''')
    insert('        verifiedFamilyGuardObservation_ = {};\n        verifiedFamilyGuardObservation_.publication = true;', '''        verifiedFamilyGuardObservation_ = {};
#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK
        nestedFamilyRecheckObservation_ = {};
#endif
        verifiedFamilyGuardObservation_.publication = true;''')
    insert('            observation.disposition = VerifiedFamilyGuardDisposition::vetoedResidual;', '''#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK
            auto& extra = nestedFamilyRecheckObservation_;
            auto& extraCounts = nestedFamilyRecheckDiagnostics_;
            extra.attempted = true;
            extra.samplesSeen = result_.samplesSeen;
            ++extraCounts.attempts;
            // Separate counters preserve original32-score/read observations.
            // No padded history or independently extended readiness is allowed.
            const auto readExtra = [&](double age, double& output) noexcept -> bool {
                ++extra.readRequests;
                ++extraCounts.readRequests;
                if (!std::isfinite(age)) return false;
                const double base = std::floor(age);
                if (base < double(VerifiedFamilyReader::leftSupport + 1) ||
                    base + double(VerifiedFamilyReader::rightSupport) > double(observation.writtenHistorySamples))
                    return false;
                if (!verifiedFamilyReader_.readHistory(verifiedFamilyHistory_,
                        verifiedFamilyHistory_.capacity(), age, output)) return false;
                ++extra.successfulReads;
                ++extraCounts.successfulReads;
                return true;
            };
            extra.residual = dsp_lab::runtime::experimental::comparePeriodResiduals<63>(
                readExtra, nestedFamilyReferenceAges_.data(), nestedFamilyReferenceAges_.size(),
                observation.derivedShortPeriodSamples, y.periodSamples, observation.maximumReadableAge);
            const auto& dense = extra.residual;
            if (!dense.usable()) ++extraCounts.refused;
            // Same1e-5 RMS floor, scaled by the actual reference-pair count.
            // The1e-6 score floor and factor4 are unchanged prospective policy.
            if (dense.usable() && dense.referenceEnergy > 63. * 1.e-10 &&
                dense.normalizedShort > verifiedFamilyMinimumNormalizedShort() &&
                dense.normalizedShort > verifiedFamilyScoreFactor() * dense.normalizedLong) {
                extra.rescued = true;
                ++extraCounts.rescued;
                observation.disposition = VerifiedFamilyGuardDisposition::accepted;
                ++diagnostics.acceptedPublications;
                return;
            }
            ++extraCounts.retainedVeto;
#endif
            observation.disposition = VerifiedFamilyGuardDisposition::vetoedResidual;''')
    insert('    VerifiedFamilyGuardObservation verifiedFamilyGuardObservation_{};', '''    VerifiedFamilyGuardObservation verifiedFamilyGuardObservation_{};
#if VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK
    std::array<double, 63> nestedFamilyReferenceAges_{};
    NestedFamilyRecheckObservation nestedFamilyRecheckObservation_{};
    NestedFamilyRecheckDiagnostics nestedFamilyRecheckDiagnostics_{};
#endif''')
    return text


def main():
    source = build()
    path = HERE / 'src/AdaptiveVoiceTracker.h'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source)
    patch = ''.join(difflib.unified_diff(BASE.read_text().splitlines(True),
        source.splitlines(True), fromfile='adaptive75/AdaptiveVoiceTracker.h',
        tofile='adaptive77/AdaptiveVoiceTracker.h'))
    (HERE / 'AdaptiveVoiceTracker.h.patch').write_text(patch)
    def identity(item):
        return {'path': str(item.relative_to(HERE.parents[1])),
                'sha256': hashlib.sha256(item.read_bytes()).hexdigest(),
                'bytes': item.stat().st_size}
    files = [BASE, path, HERE/'AdaptiveVoiceTracker.h.patch', Path(__file__),
             HERE/'HYPOTHESIS.md', HERE/'API.md', HERE/'README.md', HERE/'test_source77.py']
    plan = {'schema': 'voxshift-nested-recheck77-source-plan-v1',
            'status': 'prepared_before_diagnostic76_results_no_compile_or_capture',
            'starting_main': '55e87d255ae596bdcca1b895d6b78eeca5916b8e',
            'files': [identity(item) for item in files],
            'selector': MACRO, 'default': 0, 'declared_rates_hz': [44100, 48000],
            'original_reference_pairs': 32, 'extra_reference_pairs': 63,
            'maximum_extra_reads_per_proposal': 189,
            'maximum_extra_sinc_tap_accumulations_per_proposal': 3024,
            'additional_output_queue_samples': 0,
            'additional_readiness_samples': 0,
            'production_edited': False, 'CPU_measured': False,
            'tracker_qualified': False, 'sound_qualified': False,
            'shared_mechanisms': 'Exact75 explicit header composition; no new kernel or pin'}
    (HERE/'source-plan.json').write_text(json.dumps(plan, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'base_sha256': BASE_SHA,
        'candidate_sha256': hashlib.sha256(source.encode()).hexdigest(),
        'patch_sha256': hashlib.sha256(patch.encode()).hexdigest()}))


if __name__ == '__main__':
    main()
