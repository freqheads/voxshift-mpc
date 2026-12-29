"""Source-only exact-release entry ablation; preserve the failed52 cohort."""
from pathlib import Path
import difflib

from dsp_lab.provenance import sha256, toolchain, write_json


REPO = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
STUDY = REPO / 'research/blocked-pitch/dropout42'
BASE = STUDY / 'natural-chronology50-consumer01/src/LowLatencyVoiceEngine.h'
BASE_SHA = 'bcf60804fc809bf2ac9ed65a8f8839f19140815a756b397ae3ef5de2b9e571e7'
TRACKER = STUDY / 'natural-chronology50-consumer01/src/AdaptiveVoiceTracker.h'
TRACKER_SHA = '244125e1278c1d916da1e2d544dd45f7021685f03510f5197ef568bb3a747b1d'
FRESH52 = STUDY / 'fresh-entry52-consumer01/src/LowLatencyVoiceEngine.h'
FRESH52_SHA = '1f6069815b780ac114f05f356be3f7f2d7bf8857bca436e4fb06268ed5f4e2c9'
FAILED52 = REPO / 'evidence/blocked-pitch/dropout42/fresh52-run01/result.json'
FAILED52_SHA = '79f5433ca0116ebcc10e55ef2a0486ea1f52c68c4e088f8b0274ca2b8170d2ee'
OBSERVER = STUDY / 'natural51-consumer-bridge01/observer/natural51.cpp'
OBSERVER_SHA = '0086f1e60fcb612338c1ec18d1f1eea912ae234c35a400c1ea2170649a7c1e34'
GUARD = '''// SOURCE-ONLY released-entry53 ablation; no production default change.
#ifndef VOXSHIFT_TEST_RELEASED_ENTRY53
#define VOXSHIFT_TEST_RELEASED_ENTRY53 0
#endif
#if VOXSHIFT_TEST_RELEASED_ENTRY53 != 0 && VOXSHIFT_TEST_RELEASED_ENTRY53 != 1
#error VOXSHIFT_TEST_RELEASED_ENTRY53_requires_0_or_1
#endif
#if VOXSHIFT_TEST_RELEASED_ENTRY53
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || !VOXSHIFT_REALTIME_TEST_ACCESS || !VOXSHIFT_TEST_APPLIED_PITCH48
#error Released_entry53_requires_explicit_realtime_test_access_and_applied48_views
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER
#error Released_entry53_requires_profile3_backend6_without_hybrid_worker
#endif
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC || VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS
#error Released_entry53_requires_ordinary_periodic_tables_and_ordinary_generation_reads
#endif
#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 || VOXSHIFT_TEST_SOURCE_CLOCK51 || VOXSHIFT_TEST_FRESH_ENTRY52
#error Released_entry53_must_not_be_combined_with_capture50_or_source51_or_fresh52
#endif
#endif

'''
CAPTURE = '    bool captureCycle(double P,double F)noexcept{\n'
LOCAL = '''#if VOXSHIFT_TEST_RELEASED_ENTRY53
        const bool releasedEntry53=!cycleValid_&&voicedWeight_==0.;
#endif
'''
COMMIT = '        previous_=current_;current_=next;blendPosition_=0;\n'
CHOICE = '''#if VOXSHIFT_TEST_RELEASED_ENTRY53
        previous_=releasedEntry53?next:current_;current_=next;blendPosition_=0;
#else
        previous_=current_;current_=next;blendPosition_=0;
#endif
'''
META = '            <<",\\"natural51_readonly\\":true,\\"synthetic_guidance_allowed\\":false"\n'
META53 = META + '            <<",\\"released_entry53_compile_enabled\\":"<<VOXSHIFT_TEST_RELEASED_ENTRY53\n'


def identity(path):
    return dict(path=str(path.relative_to(REPO)), sha256=sha256(path), bytes=path.stat().st_size)


def patch(original, derivative, source, target, output):
    output.write_text(''.join(difflib.unified_diff(
        original.splitlines(keepends=True), derivative.splitlines(keepends=True),
        fromfile=str(source.relative_to(REPO)), tofile=str(target.relative_to(REPO)))))


def main():
    if any((HERE / name).exists() for name in ('src', 'observer', 'source-plan.json')):
        raise FileExistsError('Fresh53 outputs required; preserve previous studies')
    for path, digest in ((BASE, BASE_SHA), (TRACKER, TRACKER_SHA), (OBSERVER, OBSERVER_SHA),
                         (FRESH52, FRESH52_SHA), (FAILED52, FAILED52_SHA)):
        if sha256(path) != digest:
            raise ValueError('Frozen source/result identity changed: ' + str(path))
    original = BASE.read_text()
    for marker in ('namespace vox {\n', CAPTURE, COMMIT):
        if original.count(marker) != 1:
            raise ValueError('Unique frozen engine edit sites required')
    derived = original.replace('namespace vox {\n', GUARD + 'namespace vox {\n', 1)
    derived = derived.replace(CAPTURE, CAPTURE + LOCAL, 1).replace(COMMIT, CHOICE, 1)
    if derived.replace(GUARD, '', 1).replace(CAPTURE + LOCAL, CAPTURE, 1).replace(CHOICE, COMMIT, 1) != original:
        raise ValueError('Only three declared engine edit sites permitted')
    # Compare against52 mechanically without editing it: feature identity and
    # its additional noncombination guard aside, only the predicate may differ.
    as52 = derived.replace(' || VOXSHIFT_TEST_FRESH_ENTRY52\n', '\n', 1)
    as52 = as52.replace('or_source51_or_fresh52', 'or_source51')
    as52 = as52.replace('VOXSHIFT_TEST_RELEASED_ENTRY53', 'VOXSHIFT_TEST_FRESH_ENTRY52')
    as52 = as52.replace('Released_entry53', 'Fresh_entry52').replace('released-entry53', 'fresh-entry52')
    as52 = as52.replace('releasedEntry53', 'freshEntry52')
    as52 = as52.replace('const bool freshEntry52=!cycleValid_&&voicedWeight_==0.;', 'const bool freshEntry52=!cycleValid_;')
    if as52 != FRESH52.read_text():
        raise ValueError('Unexpected change from52 beyond policy predicate/identity/guard')
    observer_original = OBSERVER.read_text()
    if observer_original.count(META) != 1:
        raise ValueError('Unique natural metadata site required')
    observer_derived = observer_original.replace(META, META53, 1)
    columns = lambda text: [line for line in text.splitlines() if line.startswith(' X("')]
    if len(columns(observer_derived)) != 243 or columns(observer_derived) != columns(observer_original):
        raise ValueError('All243 observer field expressions/order must stay literal')
    src = HERE / 'src'; src.mkdir()
    engine = src / 'LowLatencyVoiceEngine.h'; engine.write_text(derived)
    tracker = src / 'AdaptiveVoiceTracker.h'; tracker.write_bytes(TRACKER.read_bytes())
    observer_dir = HERE / 'observer'; observer_dir.mkdir()
    observer = observer_dir / 'observer53.cpp'; observer.write_text(observer_derived)
    engine_patch = HERE / 'released-entry53.patch'
    observer_patch = HERE / 'observer53-metadata.patch'
    patch(original, derived, BASE, engine, engine_patch)
    patch(observer_original, observer_derived, OBSERVER, observer, observer_patch)
    plan = HERE / 'source-plan.json'
    write_json(plan, dict(
        schema='voxshift-released-entry53-source-v1', status='source_only_not_preprocessed_compiled_rendered_or_executed',
        generator=identity(Path(__file__)), contract=identity(HERE / 'CONTRACT.md'), tools=toolchain(),
        baseline_engine=identity(BASE), baseline_tracker=identity(TRACKER),
        engine=identity(engine), tracker=identity(tracker), patch=identity(engine_patch),
        preserved_fresh52_source=identity(FRESH52), preserved_failed52_result=identity(FAILED52),
        compared_to52='Only predicate, feature identity and explicit52 noncombination guard differ',
        macro='VOXSHIFT_TEST_RELEASED_ENTRY53', macro_default=0,
        enabled_requirements=dict(runtime_profile=3, pitch_backend=6, realtime_test_access=1,
                                  applied_pitch48_views=1, hybrid=0, certified_periodic=0,
                                  settled_generation_reads=0, capture50=0, source51=0, fresh_entry52=0),
        local_predicate='const bool releasedEntry53=!cycleValid_&&voicedWeight_==0.; at capture entry before mutation and current-tick voicing smoothing',
        new_tunable_threshold=False, uses_existing_exact_full_release_endpoint=True,
        successful_commit='previous_=releasedEntry53?next:current_; current_=next; blendPosition_=0;',
        partially_audible_entries_keep_baseline_previous=True, persistent_new_state=False,
        observer=dict(source=identity(OBSERVER), derivative=identity(observer), patch=identity(observer_patch),
                      added_metadata_only='released_entry53_compile_enabled', columns=243,
                      all_field_expressions_and_order_exact=True, hard_request_false=True,
                      inert_target_hz=0, runtime_arm=0, explicit_macro53_each_role=True),
        future_roles=dict(baseline=dict(engine='natural50', released_entry53=0),
                          disabled=dict(engine='released-entry53', released_entry53=0),
                          enabled=dict(engine='released-entry53', released_entry53=1)),
        failed52_cases_remain_required=[dict(clip='splice-04', entry=464889), dict(clip='splice-06', entry=838119)],
        long_gap_examples_remain_required=[17796, 68575, 274533],
        semantic_new_policy_not_cohort_exclusion=True,
        macro0_trace_and_pcm_and_role_trace_guards_required=True,
        attack_gain_gate_confirmation_clocks_arrays_unchanged=True,
        no_quality_cpu_latency_or_production_promotion=True,
        audio_read_render_compile_device_action=False, production_default_or_preview_changed=False))
    print(str(plan.relative_to(REPO)), sha256(plan))
    print(str(engine.relative_to(REPO)), sha256(engine))
    print(str(observer.relative_to(REPO)), sha256(observer))


if __name__ == '__main__':
    main()
