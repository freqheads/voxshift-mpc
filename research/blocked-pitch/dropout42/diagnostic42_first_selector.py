"""Prospective two-role FIRST-selector development6 diagnostic, source/plan first.

Same native44100 originals, wet100 controls,128callbacks and private reference
as the completed Splice study. The only candidate source change is the declared
one-line consumer firstThreshold assignment. Gate110, gain.00035, W704 and the
32flags are preserved. Reuse unchanged CPP and prior decode/trace mechanisms.
Prepare never compiles/loads/renders. Separate root grants permit build/run.
"""
from pathlib import Path
import argparse
import collections
import gzip
import importlib.util
import json
import math
import resource
import shutil
import sys

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
_spec = importlib.util.spec_from_file_location('voxshift_firstselector_splice_helpers', HERE / 'diagnostic42_splice.py')
splice = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = splice
_spec.loader.exec_module(splice)
old = splice.old
require, identity, read_bound, inventory = old.require, old.identity, old.read_bound, old.inventory
RATE, BLOCK = 44100, 128
OWN = splice.OWN
BASE_PLAN = OWN / 'splice-trace-plan01/plan.json'
BASE_RESULT = OWN / 'splice-trace-native01/result.json'
SDK_RECORD = OWN / 'first-threshold-build01/result.json'
PATCH = HERE / 'first-threshold42.patch'
PATCH_SHA = '016b0a2a0756acb19c2a227ce440f46ef855c7ee7a2272778fffdfc99e13f8bc'
BEFORE = '46bc0ba5c7a9d46fdaaf63d6046179c9fbfaea471509806a8efbfe1f44b2546f'
AFTER = '7ebe931af0900527343e12ff1fd24ed3b631a51f3ead0737341c13e1e7e0b92e'
ARTIFACTS = Path('/private/tmp/voxshift-dropout42-first-selector-trace-active01')
SPLICE_SHA = '29544b69c972cd74e85a6956dba86f18560abdc9e5aca234542c128832253e4e'
SETTINGS = dict(id='installed110', minimum_render_pitch_hz=110., model_gain_seconds=.00035)
ROLE_IDS = ('near-global', 'first-threshold')


def artifact(value):
    return {key: value[key] for key in ('path', 'sha256', 'bytes')}


def check_role(role):
    require(inventory(Path(role['freeze']) / old.SOURCE_RELATIVE) == role['source_inventory'] and
            inventory(Path(role['freeze']) / 'framework') == role['framework_inventory'] and
            inventory(role['candidate']['identity']['include']) == role['candidate']['headers'] and
            identity(role['frozen_probe']['path']) == role['frozen_probe'] and
            role['frozen_probe']['sha256'] == splice.PROBE_SHA and
            identity(role['compiler']['path']) == role['compiler'] and
            identity(role['sdk_library']['path']) == role['sdk_library'], 'Frozen source/dependency/SDK role changed')


def prepare(args):
    base_id, base = splice.preflight(BASE_PLAN)
    result_id, previous = read_bound(BASE_RESULT)
    candidate_id, candidate = read_bound(SDK_RECORD)
    require(previous['status'] == 'six_development44100_diagnostics_complete' and previous['plan'] == base_id and
            identity(HERE / 'diagnostic42_splice.py')['sha256'] == SPLICE_SHA and identity(PATCH)['sha256'] == PATCH_SHA,
            'Completed exact baseline cohort/helper/one-line patch required')
    require(candidate['schema'] == 'voxshift-dropout42-first-threshold-native-sdk-build-v1' and
            candidate['status'] == 'actual_native_first_threshold_consumer_sdk_built_and_bound' and
            candidate['patch_sha256'] == PATCH_SHA and candidate['consumer_before_sha256'] == BEFORE and
            candidate['consumer_after_sha256'] == AFTER and candidate['render_gate_hz'] == 110 and
            candidate['public_tracker_default_changed'] is False and
            candidate['native_metadata_exact_to_qualified_heap_sdk'] is True and
            candidate['build']['returncode'] == 0, 'Exact canonical first-threshold actual SDK receipt required')
    expected = dict(base['source_inventory'])
    expected['LowLatencyVoiceEngine.h'] = dict(sha256=AFTER, bytes=103210)
    require(candidate['role']['source_inventory'] == expected and candidate['source_inventory'] == expected and
            candidate['role']['flags'] == base['flags'] and candidate['role']['header_inventory'] == base['candidate']['headers'] and
            candidate['sdk_support_inventory']['framework'] == base['framework_inventory'],
            'Candidate must differ in exactly the one consumer line; full32flags/headers/SDK unchanged')
    out = old.output(args.output)
    freeze = out / 'freeze/first-threshold-sdk'
    shutil.copytree(Path(base['freeze']), freeze)
    header = freeze / old.SOURCE_RELATIVE / 'LowLatencyVoiceEngine.h'
    require(identity(header)['sha256'] == BEFORE, 'Frozen baseline header changed before patch')
    text = header.read_text()
    needle = '            adaptive.sampleRate=rate_;\n'
    require(text.count(needle) == 1, 'Unique canonical consumer patch context required')
    header.write_text(text.replace(needle, needle + '            adaptive.yinSelection=VoiceYinSelection::firstThreshold;\n', 1))
    require(identity(header)['sha256'] == AFTER, 'One-line frozen patch output differs from actual candidate SDK')
    common = {key: base[key] for key in ('source_inventory', 'framework_inventory', 'candidate', 'flags', 'compiler')}
    baseline = dict(common, id=ROLE_IDS[0], freeze=base['freeze'], frozen_probe=base['frozen_probe'],
        sdk_library=base['sdk_artifacts']['library'])
    first = dict(common, id=ROLE_IDS[1], freeze=str(freeze), source_inventory=expected,
        frozen_probe=identity(freeze / 'research/blocked-pitch/dropout42/diagnostic42_probe.cpp'),
        sdk_library=artifact(candidate['artifact']))
    for role in (baseline, first): check_role(role)
    plan = dict(schema='voxshift-dropout42-first-selector-trace-plan-v1', status='two_role_source_plan_before_build',
        recipe=identity(__file__), probe=identity(HERE / 'diagnostic42_probe.cpp'),
        splice_helper=identity(HERE / 'diagnostic42_splice.py'), old_helper=identity(HERE / 'diagnostic42.py'),
        base_plan=base_id, base_result=result_id, candidate_sdk_record=candidate_id, canonical_patch=identity(PATCH),
        tools=old.tools(), rate=RATE, block=BLOCK, roles=[baseline, first],
        clips=base['clips'], controls=splice.physical(), settings=SETTINGS,
        sdk_observer=base['sdk_artifacts']['probe'], input_pitch_reference=base['input_pitch_reference'],
        transport=base['transport'], excluded_file_ids=['splice-07', 'splice-08'],
        changed_policy='Only adaptive.yinSelection=firstThreshold in consumer prepare; public default unchanged',
        preserved_policy='Gate110; gain.00035; minimum one65Hz period W704 at44100; all other settings/32flags unchanged',
        engine_metadata_label_scope='default_installed_settings in unchanged CPP describes only gate/gain overrides, not the candidate source selector',
        paired_policy=dict(reference_agreement_cents_inclusive=100., octave_disagreement_cents_inclusive=[1050., 1350.],
            raw_confidence_bins=[.85, .90], exact_same_center=True, exact_half_open_support=True,
            analysis_channel_matched_subgroup=True, no_fitting=True, no_inconclusive_gap_bridge=True,
            durations='Per-reference-support joint-mask run fragments only; overlap8x, no invented global duration',
            ground_truth=False, dense_rows_retained=False),
        equality='Each role: complete padded TRACE0=TRACE1 and role-specific actual SDK=direct PCM before interpretation',
        artifact_directory=str(ARTIFACTS), root_release_schema=old.RELEASE_SCHEMA, root_release_scope=old.SCOPE,
        device_action=False, timing_scored=False, audio_retained=False)
    shutil.copyfile(__file__, out / Path(__file__).name)
    shutil.copyfile(PATCH, out / PATCH.name)
    write_json(out / 'plan.json', plan)
    print(json.dumps(dict(status=plan['status'], plan=identity(out / 'plan.json'))))


def preflight(path):
    plan_id, plan = read_bound(path)
    require(plan['schema'] == 'voxshift-dropout42-first-selector-trace-plan-v1' and
            plan['rate'] == RATE and plan['block'] == BLOCK and plan['settings'] == SETTINGS and
            plan['controls'] == splice.physical() and [r['id'] for r in plan['roles']] == list(ROLE_IDS), 'Exact first-selector plan required')
    require(identity(__file__) == plan['recipe'] and old.tools() == plan['tools'], 'Recipe/tools changed')
    for key in ('probe', 'splice_helper', 'old_helper', 'base_plan', 'base_result', 'candidate_sdk_record', 'canonical_patch', 'sdk_observer'):
        require(identity(plan[key]['path']) == plan[key], 'Bound first-selector input changed')
    base_id, base = splice.preflight(plan['base_plan']['path'])
    require(base_id == plan['base_plan'] and base['clips'] == plan['clips'] and base['input_pitch_reference'] == plan['input_pitch_reference'],
            'Same input cohort/reference required; no corpus changes')
    for role in plan['roles']: check_role(role)
    return plan_id, plan


def build(args):
    plan_id, plan = preflight(args.plan)
    release_id, grant = old.release(args.release, 'build', plan_id, plan)
    require(not ARTIFACTS.exists(), 'Fresh owned first-selector trace binary directory required')
    out = old.output(args.output)
    result = dict(schema='voxshift-dropout42-first-selector-trace-build-v1', status='started', plan=plan_id,
        root_release=release_id, builds=[], target_loaded=False, device_action=False)
    copied = []
    try:
        with audio_workspace() as scratch:
            for role in plan['roles']:
                for traced in (0, 1):
                    target = scratch / f"{role['id']}-trace{traced}"; dep = out / (target.name + '.d')
                    argv = [role['compiler']['path'], '-std=c++17', '-O2', '-fno-fast-math', '-pthread',
                        *role['flags'], f'-D{old.TRACE_MACRO}={traced}',
                        '-I' + str(Path(role['freeze']) / old.SOURCE_RELATIVE), '-I' + str(Path(role['freeze']) / 'framework'),
                        '-I' + role['candidate']['identity']['include'], '-MD', '-MF', str(dep), role['frozen_probe']['path'], '-o', str(target)]
                    row = dict(role=role['id'], trace=bool(traced), argv=argv); result['builds'].append(row)
                    require(preflight(args.plan) == (plan_id, plan), 'Build preflight changed')
                    old.release(args.release, 'build', plan_id, plan)
                    completed = run_case(argv, capture_output=True, text=True, timeout=old.remaining(grant))
                    row.update(returncode=completed.returncode, stdout=completed.stdout, stderr=completed.stderr)
                    completed.check_returncode(); row['dependencies'] = old.prove_dependencies(dep, role)
                    ARTIFACTS.mkdir(exist_ok=True); destination = ARTIFACTS / target.name
                    shutil.copy2(target, destination); copied.append(destination); row['executable'] = identity(destination)
        result.update(status='four_unchanged_cpp_probes_built_not_run', owned_build_workspace_removed=not scratch.exists())
    except BaseException as error:
        result.update(status='failure_retained', error_type=type(error).__name__)
        for path in copied:
            if path.exists(): path.unlink()
        if ARTIFACTS.exists() and not any(ARTIFACTS.iterdir()): ARTIFACTS.rmdir()
        raise
    finally: write_json(out / 'result.json', result)


def run(args):
    plan_id, plan = preflight(args.plan); build_id, built = read_bound(args.build_result)
    require(built['schema'] == 'voxshift-dropout42-first-selector-trace-build-v1' and built['plan'] == plan_id and
            built['status'] == 'four_unchanged_cpp_probes_built_not_run', 'Exact reviewed four-probe build required')
    release_id, grant = old.release(args.release, 'run', plan_id, plan, build_id)
    binaries = {(row['role'], int(row['trace'])): row['executable'] for row in built['builds']}
    require(set(binaries) == {(role, traced) for role in ROLE_IDS for traced in (0, 1)} and
            all(identity(value['path']) == value for value in binaries.values()), 'Role probe identity differs')
    out = old.output(args.output)
    result = dict(schema='voxshift-dropout42-first-selector-trace-result-v1', status='started', plan=plan_id, build=build_id,
        root_release=release_id, cases=[], audio_retained=False, dense_rows_retained=False,
        reserved07_08_media_opened=False, device_action=False, timing_scored=False)
    old_core = resource.getrlimit(resource.RLIMIT_CORE)
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, old_core[1])); records = splice.records()
        for clip in plan['clips']:
            require(preflight(args.plan) == (plan_id, plan), 'Run preflight changed')
            source, warnings = splice.decode(records[clip['id']])
            require(old.decoded_hash(source) == clip['decoded_f32_sha256'], 'Decoded original changed')
            transport = np.pad(source, ((0, clip['padding_frames']), (0, 0)))
            case = dict(id=clip['id'], status='started', original_frames=len(source), framing_zero_frames=clip['padding_frames'], roles=[])
            result['cases'].append(case); write_json(out / 'result.json', result)
            for role in plan['roles']:
                old.release(args.release, 'run', plan_id, plan, build_id)
                with audio_workspace() as scratch:
                    c = plan['controls']; sdk_meta_path = scratch / 'sdk.json'
                    sdk_argv = [plan['sdk_observer']['path'], role['sdk_library']['path'], str(RATE), str(BLOCK), str(sdk_meta_path),
                        str(c['Pitch']), str(c['Formant']), '0', str(c['Drive']), str(c['Mode']), str(c['Mix']), str(c['Bypass']), str(c['Link']), str(c['Output'])]
                    sdk = render_float32(sdk_argv, transport, timeout=old.remaining(grant)); sdk_meta = json.loads(sdk_meta_path.read_text())
                    require(sdk.shape == transport.shape and sdk_meta['rate'] == RATE and sdk_meta['block'] == BLOCK and
                            sdk_meta['frames'] == len(transport) and sdk_meta['latency_samples'] == 0 and sdk_meta['timed'] is False and
                            sdk_meta['fp_environment']['all_observed_round_to_nearest'] and sdk_meta['fp_environment']['observed_caller_fpcr_preserved'], 'Role actual SDK contract differs')
                    normalized = sdk_meta['normalized_controls']
                    require(len(normalized) == 8 and all(math.isfinite(v) and 0. <= v <= 1. for v in normalized), 'Actual accepted8 controls required')
                    captures = {}; metadata = {}; trace = scratch / 'trace.f64'
                    accepted = [format(float(np.float32(v)), '.9g') for v in normalized]
                    for traced in (0, 1):
                        meta_path = scratch / f'trace{traced}.json'
                        argv = [binaries[(role['id'], traced)]['path'], str(RATE), str(BLOCK), str(trace) if traced else '-', str(meta_path),
                            *accepted, '110', '.00035']
                        captures[traced] = render_float32(argv, transport, timeout=old.remaining(grant)); metadata[traced] = json.loads(meta_path.read_text())
                        require(captures[traced].shape == transport.shape, 'Complete padded role engine frame count differs')
                        splice.validate_engine(metadata[traced], traced, SETTINGS, normalized, len(transport))
                    observed = dict(role=role['id'], trace_pcm_exact=captures[0].tobytes() == captures[1].tobytes(),
                        sdk_pcm_exact=captures[0].tobytes() == sdk.tobytes(), interpretation_blocked=True)
                    case['roles'].append(observed)
                    require(metadata[0]['trace_columns'] == metadata[1]['trace_columns'] and
                            observed['trace_pcm_exact'] and observed['sdk_pcm_exact'], 'Role actual SDK/TRACE complete PCM differs; interpretation blocked')
                    observed.update(interpretation_blocked=False, output_sha256=old.decoded_hash(captures[1]),
                        sdk_output_sha256=old.decoded_hash(sdk), metadata=metadata[1],
                        original_prefix=splice.audio_scalars(captures[1][:clip['frames']]),
                        framing_suffix=splice.audio_scalars(captures[1][clip['frames']:]) if clip['padding_frames'] else dict(frames=0),
                        trace=splice.aggregate_trace(trace, metadata[1], clip, plan['input_pitch_reference']),
                        exact_paired_comparisons=paired_reference_summary(trace, metadata[1], clip, plan['input_pitch_reference']))
                    del captures, metadata, sdk
                    trace.unlink()
                observed['owned_case_workspace_removed'] = not scratch.exists()
                write_json(out / 'result.json', result)
            case['status'] = 'complete'; write_json(out / 'result.json', result)
            del source, transport
        result['status'] = 'six_same_fixture_two_role_first_selector_diagnostics_complete'
    except BaseException as error:
        result.update(status='failure_retained_interpretation_blocked', error_type=type(error).__name__)
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE, old_core)
        for value in binaries.values():
            path = Path(value['path'])
            if path.is_relative_to(ARTIFACTS) and path.exists() and identity(path) == value: path.unlink()
        if ARTIFACTS.exists() and not any(ARTIFACTS.iterdir()): ARTIFACTS.rmdir()
        result['owned_probe_binaries_removed'] = all(not Path(value['path']).exists() for value in binaries.values())
        result['root_owned_SDK_artifacts_removed'] = False
        write_json(out / 'result.json', result)


# Source fragment only. Caller supplies np/json/gzip/math/collections/Path,
# RATE=44100, old, splice, require, identity. Caller verifies both actual SDK
# bridges and complete TRACE equality before interpreting these aggregates.


def _firstselector_joint_masks(window, trace_index, reference_hz):
    def flag(name):
        values = window[:, trace_index[name]]
        require(np.isin(values, (0., 1.)).all(), 'Paired-summary boolean flag differs: ' + name)
        return values == 1.

    def estimate(name, available):
        values = window[:, trace_index[name]]
        valid = available & np.isfinite(values) & (values > 0.)
        cents = np.full(len(values), np.nan, dtype=np.float64)
        cents[valid] = 1200. * np.log2(values[valid] / reference_hz)
        return valid, valid & (np.abs(cents) <= 100.), valid & (np.abs(cents) >= 1050.) & (np.abs(cents) <= 1350.)

    ready = flag('full_range_ready')
    raw_valid, raw_agreement, raw_octave = estimate('full_range_hz', ready & flag('full_range_voiced'))
    confidence = window[:, trace_index['full_range_confidence']]
    finite_confidence = np.isfinite(confidence)
    confidence90 = raw_valid & finite_confidence & (confidence >= .90)
    masks = dict(raw_effective=raw_valid, raw_within100_reference=raw_agreement, raw_near_octave_reference=raw_octave,
        raw_effective_confidence_nonfinite=raw_valid & ~finite_confidence,
        raw_effective_confidence_below085=raw_valid & finite_confidence & (confidence < .85),
        raw_effective_confidence_085_to_lt090=raw_valid & finite_confidence & (confidence >= .85) & (confidence < .90),
        raw_effective_confidence_at_least090=confidence90,
        raw_within100_reference_confidence_at_least090=raw_agreement & confidence90)
    for label, name, availability in (
            ('selected', 'selected_hz', flag('selected_available')),
            ('selection', 'selection_hz', ready & flag('selection_voiced'))):
        valid, agreement, octave = estimate(name, availability)
        masks[label + '_effective'] = valid
        masks[label + '_within100_reference'] = agreement
        masks[label + '_near_octave_reference'] = octave
        masks['raw_within100_and_' + label + '_near_octave'] = raw_agreement & octave
        masks['raw_within100_confidence90_and_' + label + '_near_octave'] = raw_agreement & confidence90 & octave
        masks['raw_within100_and_' + label + '_unavailable'] = raw_agreement & ~valid
        masks['raw_within100_and_' + label + '_near_octave_and_render_confirmed'] = raw_agreement & octave & flag('render_confirmed')
        masks['raw_within100_and_' + label + '_near_octave_and_render_eligible'] = raw_agreement & octave & flag('render_eligible')
        masks['raw_within100_and_' + label + '_near_octave_and_model_valid'] = raw_agreement & octave & flag('model_valid')
        if label == 'selection':
            selection_confidence = window[:, trace_index['selection_confidence']]
            masks['selection_effective_confidence_below090'] = valid & np.isfinite(selection_confidence) & (selection_confidence < .90)
            masks['selection_effective_confidence_at_least090'] = valid & np.isfinite(selection_confidence) & (selection_confidence >= .90)
    return masks


def _firstselector_group():
    return dict(center_observations=0, center_counts=collections.Counter(),
        support_windows=0, support_windows_without_group_samples=0,
        repeated_support_sample_observations=0, support_counts=collections.Counter(), pairs={})


def _firstselector_accumulate(group, masks, subgroup, center_offset):
    if subgroup[center_offset]:
        group['center_observations'] += 1
        for name, mask in masks.items():
            group['center_counts'][name] += int(mask[center_offset])
    eligible = int(subgroup.sum())
    if not eligible:
        group['support_windows_without_group_samples'] += 1
        return
    group['support_windows'] += 1
    group['repeated_support_sample_observations'] += eligible
    raw_agreement_count = int(np.count_nonzero(masks['raw_within100_reference'] & subgroup))
    for name, mask in masks.items():
        grouped = mask & subgroup
        group['support_counts'][name] += int(grouped.sum())
        if not name.startswith('raw_within100_and_') and not name.startswith('raw_within100_confidence90_and_'):
            continue
        item = group['pairs'].setdefault(name, dict(per_window_frames=[], per_window_fraction_of_group=[],
            per_window_fraction_of_raw_agreement=[], windows_without_raw_agreement=0,
            longest_run_frames=[], all_run_fragment_frames=[]))
        frames = int(grouped.sum())
        runs, _ = old.state_runs(grouped)
        item['per_window_frames'].append(frames)
        item['per_window_fraction_of_group'].append(frames / eligible)
        if raw_agreement_count:
            item['per_window_fraction_of_raw_agreement'].append(frames / raw_agreement_count)
        else:
            item['windows_without_raw_agreement'] += 1
        item['longest_run_frames'].append(int(runs.max()) if len(runs) else 0)
        item['all_run_fragment_frames'].extend(int(length) for length in runs)


def _firstselector_finalize(group, names):
    result = {key: value for key, value in group.items() if key not in ('center_counts', 'support_counts', 'pairs')}
    result['center_counts'] = {name: int(group['center_counts'][name]) for name in names}
    result['repeated_support_mask_counts'] = {name: int(group['support_counts'][name]) for name in names}
    pairs = {}
    for name, item in group['pairs'].items():
        pairs[name] = dict(
            per_window_joint_frames=old.distribution(item['per_window_frames']),
            per_window_joint_fraction_of_group_samples=old.distribution(item['per_window_fraction_of_group']),
            per_window_joint_fraction_of_raw_within100_samples=old.distribution(item['per_window_fraction_of_raw_agreement']),
            windows_without_raw_within100_samples=item['windows_without_raw_agreement'],
            per_window_longest_run_frames=old.distribution(item['longest_run_frames']),
            per_window_longest_run_milliseconds=old.distribution(np.asarray(item['longest_run_frames']) * (1000. / RATE)),
            all_observed_run_fragment_frames=old.distribution(item['all_run_fragment_frames']),
            all_observed_run_fragment_milliseconds=old.distribution(np.asarray(item['all_run_fragment_frames']) * (1000. / RATE)))
    result['paired_support_events'] = pairs
    return result


def paired_reference_summary(trace_path, meta, clip, reference):
    require(RATE == 44100 and meta['rate'] == RATE and meta['trace_enabled'] is True and
            meta['trace_dtype'] == 'native_float64' and meta['trace_byte_order'] == 'native',
            'Native44100 detached traced metadata required for paired join')
    columns = meta['trace_columns']; frames, count = meta['trace_rows'], meta['trace_column_count']
    require(frames == meta['frames'] == clip['transport_frames'] and len(columns) == len(set(columns)) == count and
            Path(trace_path).stat().st_size == frames * count * 8,
            'Paired trace dimensions differ from complete transport')
    groups = splice._splice_reference_groups(reference)
    data = np.memmap(trace_path, dtype='=f8', mode='r', shape=(frames, count))
    try:
        trace_index = {name: i for i, name in enumerate(columns)}
        result = dict(schema='voxshift-development6-paired-reference-aggregates-v1', channels={},
            ground_truth=False, agreement_threshold_absolute_cents=100.,
            near_octave_absolute_cents_inclusive=[1050., 1350.],
            raw_confidence_bins='Effective raw estimates only: below.85, [.85,.90), and>=.90; nonfinite separate',
            effective_raw='full_range_ready and full_range_voiced and finite positive full_range_hz',
            effective_selected='selected_available and finite positive selected_hz',
            effective_selection='full_range_ready and selection_voiced and finite positive selection_hz',
            reference_policy='Only high_confidence_active_periodicity full_window rows; inconclusive/tails never joined',
            clock='Exact native center, zero offset; caller separately proves complete trace frame/observation clock',
            support_policy='Exact half-open native support; static offline reference includes future relative to center',
            overlap='80ms supports at10ms hop overlap8x; repeated sample observations and run fragments are correlated',
            duration_policy='Runs reset at every window edge and subgroup exclusion; no global unique-time or contiguous-duration claim',
            matched_subgroup='At center, analysis_reference_channel equals reference channel+1; in supports match is samplewise',
            no_fitting=True, no_interpolation_or_gap_bridge=True, dense_rows_retained=False)
        for channel in (0, 1):
            counters = collections.Counter()
            summaries = dict(all_reference_channel=_firstselector_group(), analysis_channel_matched=_firstselector_group())
            mask_names = None
            previous_valid = False
            for row in sorted(groups[(clip['id'], channel)], key=lambda value: value['window_index']):
                counters['all_reference_records'] += 1
                if row['kind'] == 'final_tail':
                    counters['inconclusive_final_tail_records'] += 1
                    counters['inconclusive_final_tail_frames'] += row['frames']
                    previous_valid = False
                    continue
                counters['full_reference_windows'] += 1
                counters[row['classification']] += 1
                for marker in ('adjacent_large_jump', 'adjacent_near_octave_jump', 'adjacent_selected110_crossing'):
                    counters[marker] += int(row[marker])
                if row['classification'] != 'high_confidence_active_periodicity':
                    previous_valid = False
                    continue
                hz = row['frequency_hz']
                require(row['yin_voiced'] is True and row['active_input'] is True and
                        type(hz) in (int, float) and math.isfinite(hz) and 65. <= hz <= 1000. and
                        math.isfinite(row['confidence']) and row['confidence'] >= .90,
                        'High-confidence reference label contradicts bound policy')
                counters['valid_without_adjacent_valid_predecessor'] += int(not previous_valid)
                previous_valid = True
                first, stop, center = row['start_frame'], row['stop_frame'], row['center_frame']
                require(0 <= first < center < stop <= clip['frames'], 'Paired reference support escaped original prefix')
                window = data[first:stop]
                masks = _firstselector_joint_masks(window, trace_index, hz)
                mask_names = tuple(masks)
                chosen = window[:, trace_index['analysis_reference_channel']]
                require(np.isin(chosen, (0., 1., 2.)).all(), 'Paired runtime analysis channel enum differs')
                _firstselector_accumulate(summaries['all_reference_channel'], masks,
                    np.ones(stop - first, dtype=bool), center - first)
                _firstselector_accumulate(summaries['analysis_channel_matched'], masks,
                    chosen == channel + 1, center - first)
            require(mask_names is not None, 'Paired source/channel has no valid full reference supports')
            result['channels'][str(channel)] = dict(reference_counts=dict(counters),
                groups={name: _firstselector_finalize(summary, mask_names) for name, summary in summaries.items()})
        require(splice.reference_binding(reference['record']['path']) == reference, 'Private reference changed during paired join')
        return result
    finally:
        del data



def main():
    parser = argparse.ArgumentParser(description=__doc__); sub = parser.add_subparsers(dest='phase', required=True)
    first = sub.add_parser('prepare'); first.add_argument('--output', type=Path, required=True); first.set_defaults(action=prepare)
    for phase, action in (('build', build), ('run', run)):
        command = sub.add_parser(phase)
        for name in ('plan', 'release', 'output'): command.add_argument('--' + name, type=Path, required=True)
        if phase == 'run': command.add_argument('--build-result', type=Path, required=True)
        command.set_defaults(action=action)
    args = parser.parse_args(); args.action(args)


if __name__ == '__main__': main()
