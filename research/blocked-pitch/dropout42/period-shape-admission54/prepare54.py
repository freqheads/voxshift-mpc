"""Prepare an isolated period-shape admission proposal; never execute DSP."""
from pathlib import Path
import difflib

from dsp_lab.provenance import sha256, toolchain, write_json

REPO=Path(__file__).resolve().parents[4]; HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'natural-chronology50-consumer01/src'
BASE_ENGINE='bcf60804fc809bf2ac9ed65a8f8839f19140815a756b397ae3ef5de2b9e571e7'
BASE_TRACKER='244125e1278c1d916da1e2d544dd45f7021685f03510f5197ef568bb3a747b1d'
SHARED=REPO/'evidence/blocked-pitch/dropout42/natural-chronology50-plan02/freeze/include/dsp_lab/runtime_period_hints.hpp'

SHAPE_TYPE='''// Past-only centered shape statistics; this is not F0 confirmation.
struct PeriodShapeEvidence {
    bool available = false;
    std::uint64_t samplesSeen = 0;
    std::size_t comparisonPairs = 0, requiredHistorySamples = 0;
    double periodSamples = 0., newestRms = 0., delayedRms = 0., correlation = 0.;
};

'''
SHAPE_QUERY='''    // Explicit bounded const query of owned, already-written analysis history.
    // maxPairs is a work budget, never permission to shorten configured support.
    PeriodShapeEvidence periodShapeEvidence(double period, std::size_t maxPairs) const noexcept {
        PeriodShapeEvidence out;
        out.samplesSeen = result_.samplesSeen;
        if (!prepared_ || !config_.verifyWaveform || !std::isfinite(period) ||
            period < minimumPeriod_ || period > maximumPeriod_) return out;
        const double wanted = std::ceil(period * config_.comparisonPeriods);
        const auto pairs = static_cast<std::size_t>(std::clamp(wanted,
            double(config_.minComparisonPairs), double(config_.maxComparisonPairs)));
        const auto lag = static_cast<std::size_t>(std::floor(period));
        const double fraction = period - double(lag);
        const auto required = pairs + lag + (fraction > 0. ? 1 : 0);
        out.periodSamples = period; out.comparisonPairs = pairs; out.requiredHistorySamples = required;
        if (pairs > maxPairs || required > ring_.size() || result_.samplesSeen < required) return out;
        double scale = 0.;
        for (std::size_t j = 0; j < pairs; ++j)
            scale = std::max(scale, std::max(std::fabs(atAge(j)), std::fabs(delayed(j, lag, fraction))));
        if (!(scale > 0.) || !std::isfinite(scale)) return out;
        double meanA = 0., meanB = 0.;
        for (std::size_t j = 0; j < pairs; ++j) {
            meanA += (atAge(j) / scale) / double(pairs);
            meanB += (delayed(j, lag, fraction) / scale) / double(pairs);
        }
        double aa = 0., bb = 0., ab = 0.;
        for (std::size_t j = 0; j < pairs; ++j) {
            const double a = atAge(j) / scale - meanA;
            const double b = delayed(j, lag, fraction) / scale - meanB;
            aa += a * a; bb += b * b; ab += a * b;
        }
        if (!(aa > 0.) || !(bb > 0.) || !std::isfinite(aa + bb + ab)) return out;
        const double denominator = std::sqrt(aa) * std::sqrt(bb);
        if (!(denominator > 0.) || !std::isfinite(denominator)) return out;
        const double correlation = ab / denominator;
        if (!std::isfinite(correlation)) return out;
        out.newestRms = scale * std::sqrt(aa / double(pairs));
        out.delayedRms = scale * std::sqrt(bb / double(pairs));
        out.correlation = std::clamp(correlation, -1., 1.);
        out.available = std::isfinite(out.newestRms) && std::isfinite(out.delayedRms) &&
            std::isfinite(out.correlation);
        return out;
    }

'''
TRACKER_GUARD='''// Default-off VoxShift period-support experiment; no altered YIN confidence.
#ifndef VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54
#define VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54 0
#endif
#if VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54 != 0 && VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54 != 1
#error Period_shape_admission54_requires_0_or_1
#endif
#if VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER
#error Period_shape_admission54_requires_synchronous_runtime3_backend6
#endif
#if !defined(DSP_LAB_PERIOD_SHAPE_QUERY_V1) || DSP_LAB_PERIOD_SHAPE_QUERY_V1 != 1
#error Period_shape_admission54_requires_the_reviewed_DSP_Lab_query_no_local_fallback
#endif
#endif

'''
SHAPE_UPDATE='''#if VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54
        // Only new observed crossings can create/renew this certificate. No
        // old confirmed-frequency anchor or neighboring-candidate chain exists.
        result_.shapePeriod54Queries = 0;
        if (c.updated) {
            result_.shapePeriod54 = {};
            result_.shapePeriod54Statistics = {};
            if (c.crossingDetected && c.samplesSeen == result_.samplesSeen) {
                double best = -1.;
                for (std::size_t i = 0; i < c.candidateCount; ++i) {
                    const auto& candidate = c.candidates[i];
                    if (!candidate.crossingSupported ||
                        candidate.crossingConfidence < settings_.minimumCrossingConsistency ||
                        candidate.frequencyHz < 65. || candidate.frequencyHz > 1000.) continue;
                    ++result_.shapePeriod54Queries;
                    const auto shape = crossings_.periodShapeEvidence(candidate.periodSamples, candidate.requiredComparisonPairs);
                    if (!shape.available || shape.newestRms <= 1.e-5 || shape.delayedRms <= 1.e-5 ||
                        shape.correlation < 1. - settings_.maximumWaveformDifference || shape.correlation <= best) continue;
                    best = shape.correlation;
                    auto evidence = crossingView(candidate);
                    evidence.source = VoicePitchSource::periodShapeSupport54;
                    evidence.yinConfidence = 0.; // Never manufacture a YIN score/F0 confirmation.
                    evidence.waveformAgreement = shape.correlation;
                    evidence.waveformRequiredHistorySamples = shape.requiredHistorySamples;
                    evidence.totalRequiredHistorySamples = std::max(evidence.crossingHistorySamples, shape.requiredHistorySamples);
                    evidence.supportOldestAgeSamples = double(evidence.totalRequiredHistorySamples - 1);
                    evidence.integerMultipleAmbiguity = true; evidence.lowerFundamentalUnexcluded = true;
                    result_.shapePeriod54 = evidence; result_.shapePeriod54Statistics = shape;
                }
                // Preserve full low-note competition. A better below-gate
                // period vetoes the alternative; never hide it by narrowing.
                if (result_.shapePeriod54.available && result_.shapePeriod54.frequencyHz < 110.)
                    result_.shapePeriod54 = {};
            }
        }
        auto& shapePeriod54 = result_.shapePeriod54;
        if (shapePeriod54.available) {
            if (result_.samplesSeen < shapePeriod54.evidenceSample ||
                double(result_.samplesSeen - shapePeriod54.evidenceSample) >= shapePeriod54.periodSamples) {
                shapePeriod54 = {};
            } else {
                shapePeriod54.evidenceAgeSamples = result_.samplesSeen - shapePeriod54.evidenceSample;
                shapePeriod54.supportNewestAgeSamples = double(shapePeriod54.evidenceAgeSamples);
                shapePeriod54.supportOldestAgeSamples = double(shapePeriod54.totalRequiredHistorySamples - 1) +
                    shapePeriod54.supportNewestAgeSamples;
            }
        }
#endif
'''
ENGINE_GUARD='''#if VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || !VOXSHIFT_REALTIME_TEST_ACCESS || !VOXSHIFT_TEST_APPLIED_PITCH48
#error Period_shape_admission54_requires_explicit_test_access_and_natural48_views
#endif
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC || VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS
#error Period_shape_admission54_requires_ordinary_tables_and_reads
#endif
#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 || VOXSHIFT_TEST_SOURCE_CLOCK51 || VOXSHIFT_TEST_FRESH_ENTRY52 || VOXSHIFT_TEST_RELEASED_ENTRY53 || VOXSHIFT_TEST_PHYSICAL_PHASE54
#error Period_shape_admission54_is_an_isolated_policy_not_a_combined_candidate
#endif
#endif

'''

def ident(path): return dict(path=str(path.relative_to(REPO)),sha256=sha256(path),bytes=path.stat().st_size)
def diff(before,after,a,b): return ''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile=a,tofile=b))
def once(text,old,new):
    if text.count(old)!=1: raise ValueError('Unique frozen source site required: '+old[:100])
    return text.replace(old,new,1)

def main():
    if any((HERE/q).exists() for q in ('src','shared-patches','source-plan.json')): raise FileExistsError('Fresh source-only outputs required')
    if sha256(BASE/'LowLatencyVoiceEngine.h')!=BASE_ENGINE or sha256(BASE/'AdaptiveVoiceTracker.h')!=BASE_TRACKER: raise ValueError('Frozen SDK old-global sources required')
    shared=SHARED.read_text()
    new_shared=once(shared,'struct CrossingPeriodCandidate {',SHAPE_TYPE+'struct CrossingPeriodCandidate {')
    new_shared=once(new_shared,'    bool prepared() const noexcept { return prepared_; }\n',SHAPE_QUERY+'    bool prepared() const noexcept { return prepared_; }\n')
    new_shared=once(new_shared,'class CrossingPeriodHints {','#define DSP_LAB_PERIOD_SHAPE_QUERY_V1 1\nclass CrossingPeriodHints {')
    tracker=(BASE/'AdaptiveVoiceTracker.h').read_text(); new_tracker=once(tracker,'namespace vox {\n',TRACKER_GUARD+'namespace vox {\n')
    new_tracker=once(new_tracker,'enum class VoicePitchSource { none, crossingProvisional, fullRangeYin };','enum class VoicePitchSource { none, crossingProvisional, fullRangeYin\n#if VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54\n    , periodShapeSupport54\n#endif\n};')
    new_tracker=once(new_tracker,'    AdaptivePitchEvidence provisional{}, confirmed{}, selected{};\n','    AdaptivePitchEvidence provisional{}, confirmed{}, selected{};\n#if VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54\n    AdaptivePitchEvidence shapePeriod54{};\n    dsp_lab::runtime::PeriodShapeEvidence shapePeriod54Statistics{};\n    std::size_t shapePeriod54Queries = 0;\n#endif\n')
    new_tracker=once(new_tracker,'        result_.selected = result_.confirmed.available ? result_.confirmed : result_.provisional;\n',SHAPE_UPDATE+'        result_.selected = result_.confirmed.available ? result_.confirmed : result_.provisional;\n')
    engine=(BASE/'LowLatencyVoiceEngine.h').read_text(); new_engine=once(engine,'namespace vox {\n',ENGINE_GUARD+'namespace vox {\n')
    old='            const auto& selected=adaptive.confirmed.available?adaptive.confirmed:\n                (settings_.allowProvisionalPitch&&adaptive.provisional.available?adaptive.provisional:unavailable);\n'
    choose='''#if VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54
            const AdaptivePitchEvidence* chosen54 = &unavailable;
            if (adaptive.confirmed.available) chosen54 = &adaptive.confirmed;
            else if (controls.mode == 0 && adaptive.shapePeriod54.available) chosen54 = &adaptive.shapePeriod54;
            else if (settings_.allowProvisionalPitch && adaptive.provisional.available) chosen54 = &adaptive.provisional;
            const auto& selected = *chosen54;
#else
'''+old+'''#endif
'''
    new_engine=once(new_engine,old,choose)
    old='            estimate.ready=adaptive.fullRange.ready;estimate.voiced=selected.available;\n'
    new_engine=once(new_engine,old,'#if VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54\n            estimate.ready=adaptive.fullRange.ready||selected.source==VoicePitchSource::periodShapeSupport54;estimate.voiced=selected.available;\n#else\n'+old+'#endif\n')
    old='            observation_.pitchProvisional=selected.source==VoicePitchSource::crossingProvisional;\n'
    new_engine=once(new_engine,old,'#if VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54\n            observation_.pitchProvisional=selected.source==VoicePitchSource::crossingProvisional||selected.source==VoicePitchSource::periodShapeSupport54;\n#else\n'+old+'#endif\n')
    old='            observation_.pitchWaveformAgreement=adaptive.provisional.waveformAgreement;\n'
    new_engine=once(new_engine,old,old+'#if VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54\n            if(selected.source==VoicePitchSource::periodShapeSupport54){\n                observation_.pitchCrossingConsistency=selected.crossingConsistency;\n                observation_.pitchWaveformAgreement=selected.waveformAgreement;\n            }\n#endif\n')
    old='        renderEligible_=!gated||(renderConfirmed_&&std::isfinite(renderEvidenceHz_)\n            &&renderEvidenceHz_>=settings_.minimumRenderPitchHz&&renderEvidenceHz_<=1000.);\n'
    alternate='''#if VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54
        const bool periodRoute54=settings_.adaptivePitchAnalysis&&controls.mode==0&&external==nullptr&&!analysisOnly&&
            observation_.pitchSource==VoicePitchSource::periodShapeSupport54&&estimate.ready&&estimate.voiced;
        renderEligible_=!gated||((renderConfirmed_||periodRoute54)&&std::isfinite(renderEvidenceHz_)
            &&renderEvidenceHz_>=settings_.minimumRenderPitchHz&&renderEvidenceHz_<=1000.);
#else
'''+old+'#endif\n'
    new_engine=once(new_engine,old,alternate)
    (HERE/'src').mkdir();(HERE/'shared-patches').mkdir()
    for name,original,derived in [('AdaptiveVoiceTracker.h',tracker,new_tracker),('LowLatencyVoiceEngine.h',engine,new_engine)]:
        (HERE/'src'/name).write_text(derived);(HERE/(name+'.patch')).write_text(diff(original,derived,str((BASE/name).relative_to(REPO)),str((HERE/'src'/name).relative_to(REPO))))
    shared_patch=HERE/'shared-patches/runtime_period_hints.hpp.patch'
    shared_patch.write_text(diff(shared,new_shared,'a/src/dsp_lab/include/dsp_lab/runtime_period_hints.hpp','b/src/dsp_lab/include/dsp_lab/runtime_period_hints.hpp'))
    write_json(HERE/'source-plan.json',dict(schema='voxshift-period-shape-admission54-source-v1',status='source_only_component_first_not_compiled_or_run',generator=ident(Path(__file__)),contract=ident(HERE/'CONTRACT.md'),prospective_controls=ident(HERE/'PROSPECTIVE_CONTROLS.json'),baseline_engine=ident(BASE/'LowLatencyVoiceEngine.h'),baseline_tracker=ident(BASE/'AdaptiveVoiceTracker.h'),sources=[ident(HERE/'src'/q) for q in ('AdaptiveVoiceTracker.h','LowLatencyVoiceEngine.h')],shared_baseline=ident(SHARED),shared_patch=ident(shared_patch),isolated_shared_source_component_test_requires_root_review_and_exact_hash=True,maintained_consumer_integration_requires_published_immutable_shared_pin=True,no_plugin_local_shared_fallback=True,macro='VOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54',default=0,tools=toolchain(),policy='Current crossing-supported centered correlation>=1-existing.025, bothRMS>existing1e-5, best current candidate65..1000 with below110 veto, no renewed old anchor, strictoneperiodexpiry, Transpose-only independent period route with legacyF0confirmationfalse',query_budget='At most8 candidates perfreshcrossing; each three passes over existing configured comparison pairs, never shortened for budget; no callback performance claim',not_combined_with=[50,51,52,53,'physical-phase54'],no_lower_YIN_threshold_slow_attack_added_delay_or_output_normalization=True,no_reference_audio_build_device_production_or_Git_action=True))
    print('Prepared source-only proposal',sha256(HERE/'source-plan.json'))

if __name__=='__main__': main()
