"""Materialize a guarded source-only current-input predictor diagnostic."""
from pathlib import Path
import difflib
from dsp_lab.provenance import sha256,toolchain,write_json

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'source-clock51-consumer01'
ENGINE_SHA='3a44f5c2f31a4b2fb76e678a8e12e7cac196a7532ec00f98e55340edfdac4ae9'
TRACKER_SHA='244125e1278c1d916da1e2d544dd45f7021685f03510f5197ef568bb3a747b1d'
MACRO='VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54'
GUARD='''// SOURCE-ONLY current-input predictor oracle; not a production renderer.
#ifndef VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54
#define VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54 0
#endif
#if VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54 != 0 && VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54 != 1
#error VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54_requires_0_or_1
#endif
#if VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || !VOXSHIFT_REALTIME_TEST_ACCESS || !VOXSHIFT_TEST_APPLIED_PITCH48
#error Current_source_oracle54_requires_explicit_test_access_and_applied48_views
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER
#error Current_source_oracle54_requires_profile3_backend6_nohybrid
#endif
#if !VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 || !VOXSHIFT_TEST_SOURCE_CLOCK51
#error Current_source_oracle54_requires_capture50_and_source51_enabled_baseline
#endif
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC || VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS
#error Current_source_oracle54_requires_ordinary_tables_and_reads
#endif
#if (defined(VOXSHIFT_TEST_PHYSICAL_PHASE54) && VOXSHIFT_TEST_PHYSICAL_PHASE54) || \\
    (defined(VOXSHIFT_TEST_FRESH_ENTRY52) && VOXSHIFT_TEST_FRESH_ENTRY52) || \\
    (defined(VOXSHIFT_TEST_RELEASED_ENTRY53) && VOXSHIFT_TEST_RELEASED_ENTRY53)
#error Current_source_oracle54_is_separate_from_phase54_and_entry52_53
#endif
#endif

'''
ORIGINAL='''            const double inModel=oldSource+(newSource-oldSource)*weight;
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC && VOXSHIFT_RUNTIME_PROFILE != 0
            const double newTarget=newTargets[std::size_t(channel)],oldTarget=oldTargets[std::size_t(channel)];'''
REPLACEMENT='''#if VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54
            // Oracle diagnostic deliberately absorbs every current input component,
            // including unvoiced noise. Actual raw source reads remain observed.
            const double inModel=input[channel];
#else
            const double inModel=oldSource+(newSource-oldSource)*weight;
#endif
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC && VOXSHIFT_RUNTIME_PROFILE != 0
            const double newTarget=newTargets[std::size_t(channel)],oldTarget=oldTargets[std::size_t(channel)];'''


def identity(path):return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def main():
    engine=BASE/'src/LowLatencyVoiceEngine.h';tracker=BASE/'src/AdaptiveVoiceTracker.h'
    assert sha256(engine)==ENGINE_SHA and sha256(tracker)==TRACKER_SHA
    original=engine.read_text();marker='// Read-only test instrumentation is present in both derivative roles.'
    assert original.count(marker)==1 and original.count(ORIGINAL)==1
    candidate=original.replace(marker,GUARD+marker,1).replace(ORIGINAL,REPLACEMENT,1)
    assert candidate.replace(GUARD,'',1).replace(REPLACEMENT,ORIGINAL,1)==original
    target=HERE/'src/LowLatencyVoiceEngine.h';target.write_text(candidate)
    (HERE/'src/AdaptiveVoiceTracker.h').write_bytes(tracker.read_bytes())
    patch=''.join(difflib.unified_diff(original.splitlines(True),candidate.splitlines(True),fromfile='source-clock51/LowLatencyVoiceEngine.h',tofile='source-oracle54/LowLatencyVoiceEngine.h'))
    (HERE/'source-oracle54.patch').write_text(patch)
    record=dict(schema='voxshift-current-source-oracle54-source-v1',status='source_only_not_preprocessed_compiled_rendered_or_audio_read',
        generator=identity(Path(__file__)),tools=toolchain(),baseline_engine=identity(engine),baseline_tracker=identity(tracker),
        engine=identity(target),tracker=identity(HERE/'src/AdaptiveVoiceTracker.h'),patch=identity(HERE/'source-oracle54.patch'),
        contract=identity(HERE/'CONTRACT.md'),macro=MACRO,macro_default=0,baseline='Capture50+Source51 enabled frozen3a44',
        exactly_two_edit_sites=True,only_numeric_change='ordinary inModel binding uses already-sanitized current input[channel] instead of blended source predictor',
        observation='Existing AppliedPitch48Reads::inModel records actual oracle value; old/new source reads, targets, tables and phase clocks are unchanged',
        unchanged=['raw source table reads and buffers','target construction/reads','capture clocks/geometry/acceptance','tracker/gates/controls','existing gain update/clamps','voicing law and output/drive/mix/bypass law'],
        expected_outcomes=['correlation/reference/gain respond to perfect-total-source predictor','innovation loses all current-input components during voicing, including unvoiced noise','with equal zero-reset correlation/reference arithmetic, gain may become exactly1; this is an oracle consequence, not a new gain law'],
        required_future_guards=['macro0 completePCM/common trace exact to frozen51','TRACE0/1 exact eachrole','all table/rawread/capture/tracker/global/gate invariants exact','oracle inModel exactly current input/dry witness','physical stationary110 functional null without fittedgain/phase'],
        not_production=True,no_quality_or_CPU_or_listening_acceptance=True,no_phase54_or_entry52_53_combination=True,
        production_default_or_existing_source_changed=False)
    write_json(HERE/'source-plan.json',record)
    print(identity(HERE/'source-plan.json'))


if __name__=='__main__':main()
