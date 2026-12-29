"""Prepare the default-off fresh-entry52 source ablation without running DSP."""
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
OBSERVER = STUDY / 'natural51-consumer-bridge01/observer/natural51.cpp'
OBSERVER_SHA = '0086f1e60fcb612338c1ec18d1f1eea912ae234c35a400c1ea2170649a7c1e34'
GUARD = '''// SOURCE-ONLY fresh-entry52 ablation; no production default change.
#ifndef VOXSHIFT_TEST_FRESH_ENTRY52
#define VOXSHIFT_TEST_FRESH_ENTRY52 0
#endif
#if VOXSHIFT_TEST_FRESH_ENTRY52 != 0 && VOXSHIFT_TEST_FRESH_ENTRY52 != 1
#error VOXSHIFT_TEST_FRESH_ENTRY52_requires_0_or_1
#endif
#if VOXSHIFT_TEST_FRESH_ENTRY52
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || !VOXSHIFT_REALTIME_TEST_ACCESS || !VOXSHIFT_TEST_APPLIED_PITCH48
#error Fresh_entry52_requires_explicit_realtime_test_access_and_applied48_views
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER
#error Fresh_entry52_requires_profile3_backend6_without_hybrid_worker
#endif
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC || VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS
#error Fresh_entry52_requires_ordinary_periodic_tables_and_ordinary_generation_reads
#endif
#if VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 || VOXSHIFT_TEST_SOURCE_CLOCK51
#error Fresh_entry52_must_not_be_combined_with_capture50_or_source51
#endif
#endif

'''
CAPTURE = '    bool captureCycle(double P,double F)noexcept{\n'
LOCAL = '''#if VOXSHIFT_TEST_FRESH_ENTRY52
        const bool freshEntry52=!cycleValid_;
#endif
'''
COMMIT = '        previous_=current_;current_=next;blendPosition_=0;\n'
CHOICE = '''#if VOXSHIFT_TEST_FRESH_ENTRY52
        previous_=freshEntry52?next:current_;current_=next;blendPosition_=0;
#else
        previous_=current_;current_=next;blendPosition_=0;
#endif
'''
META = '            <<",\\"natural51_readonly\\":true,\\"synthetic_guidance_allowed\\":false"\n'
META52 = META + '            <<",\\"fresh_entry52_compile_enabled\\":"<<VOXSHIFT_TEST_FRESH_ENTRY52\n'


def identity(path):
    return dict(path=str(path.relative_to(REPO)), sha256=sha256(path), bytes=path.stat().st_size)


def patch(original, derivative, source, target, output):
    output.write_text(''.join(difflib.unified_diff(
        original.splitlines(keepends=True), derivative.splitlines(keepends=True),
        fromfile=str(source.relative_to(REPO)), tofile=str(target.relative_to(REPO)))))


def main():
    if any((HERE / name).exists() for name in ('src', 'observer', 'source-plan.json')):
        raise FileExistsError('Fresh source outputs required; do not overwrite retained ablations')
    for path, digest in ((BASE, BASE_SHA), (TRACKER, TRACKER_SHA), (OBSERVER, OBSERVER_SHA)):
        if sha256(path) != digest:
            raise ValueError('Frozen source identity changed: ' + str(path))
    original = BASE.read_text()
    for marker in ('namespace vox {\n', CAPTURE, COMMIT):
        if original.count(marker) != 1:
            raise ValueError('Unique frozen edit site required: ' + marker)
    derived = original.replace('namespace vox {\n', GUARD + 'namespace vox {\n', 1)
    derived = derived.replace(CAPTURE, CAPTURE + LOCAL, 1).replace(COMMIT, CHOICE, 1)
    # An exact textual reversal proves the only three declared source edits.
    restored = derived.replace(GUARD, '', 1).replace(CAPTURE + LOCAL, CAPTURE, 1).replace(CHOICE, COMMIT, 1)
    if restored != original:
        raise ValueError('Unexpected extra engine modification')
    if derived.count('const bool freshEntry52=!cycleValid_;') != 1 or derived.count('freshEntry52?next:current_') != 1:
        raise ValueError('Exactly one capture-local predicate and commit use required')
    observer_original = OBSERVER.read_text()
    if observer_original.count(META) != 1:
        raise ValueError('Unique existing natural metadata site required')
    observer_derived = observer_original.replace(META, META52, 1)
    if observer_derived.replace(META52, META, 1) != observer_original:
        raise ValueError('Observer metadata must be its only change')
    columns = lambda text: [line for line in text.splitlines() if line.startswith(' X("')]
    if len(columns(observer_derived)) != 243 or columns(observer_derived) != columns(observer_original):
        raise ValueError('All243 observer field names/expressions/order must be unchanged')
    src = HERE / 'src'
    src.mkdir()
    engine = src / 'LowLatencyVoiceEngine.h'
    engine.write_text(derived)
    tracker = src / 'AdaptiveVoiceTracker.h'
    tracker.write_bytes(TRACKER.read_bytes())
    observer_dir = HERE / 'observer'
    observer_dir.mkdir()
    observer = observer_dir / 'observer52.cpp'
    observer.write_text(observer_derived)
    engine_patch = HERE / 'fresh-entry52.patch'
    observer_patch = HERE / 'observer52-metadata.patch'
    patch(original, derived, BASE, engine, engine_patch)
    patch(observer_original, observer_derived, OBSERVER, observer, observer_patch)
    plan = HERE / 'source-plan.json'
    write_json(plan, dict(
        schema='voxshift-fresh-entry52-source-v1',
        status='source_only_not_preprocessed_compiled_rendered_or_executed',
        generator=identity(Path(__file__)), contract=identity(HERE / 'CONTRACT.md'), tools=toolchain(),
        baseline_engine=identity(BASE), baseline_tracker=identity(TRACKER),
        engine=identity(engine), tracker=identity(tracker), patch=identity(engine_patch),
        macro='VOXSHIFT_TEST_FRESH_ENTRY52', macro_default=0,
        enabled_requirements=dict(runtime_profile=3, pitch_backend=6, realtime_test_access=1,
                                  applied_pitch48_views=1, hybrid=0, certified_periodic=0,
                                  settled_generation_reads=0, capture50=0, source51=0),
        exactly_three_engine_edit_sites=True,
        local_predicate='const bool freshEntry52=!cycleValid_; at capture-function entry before mutation',
        successful_commit='previous_=freshEntry52?next:current_; current_=next; blendPosition_=0;',
        persistent_new_state=False, failed_capture_new_effect=False,
        observer=dict(source=identity(OBSERVER), derivative=identity(observer), patch=identity(observer_patch),
                      added_metadata_only='fresh_entry52_compile_enabled', columns=243,
                      all_field_expressions_and_order_exact=True,
                      hard_request_false=True, inert_target_hz=0, runtime_arm=0,
                      compile_flag52_must_be_explicit_in_all_future_roles=True),
        future_roles=dict(baseline=dict(engine='natural50', fresh_entry52=0),
                          disabled=dict(engine='fresh-entry52', fresh_entry52=0),
                          enabled=dict(engine='fresh-entry52', fresh_entry52=1)),
        required_future_bridges=['disabled full PCM and common243 trace exact to baseline',
                                 'baseline original97/full PCM exact to sealed actualSDK/natural50',
                                 'TRACE0/1 PCM exact within each role'],
        other_gain_attack_confirmation_global_capture_array_changes=False,
        capture50_source51_combined=False,
        late_peak_or_acquisition_fix_claim=False, quality_or_cpu_promotion=False,
        audio_read_render_compile_device_action=False, production_default_or_preview_changed=False))
    print(str(plan.relative_to(REPO)), sha256(plan))
    print(str(engine.relative_to(REPO)), sha256(engine))
    print(str(observer.relative_to(REPO)), sha256(observer))


if __name__ == '__main__':
    main()
