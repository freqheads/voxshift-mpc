"""Separate development01..06 native44.1k fixture composition for Dropout42.

The completed48k recipe/plans and the C++ probe remain unchanged. This composes
their frozen source/dependency proof and shared transport with a separately
declared six-source input cohort. Default scope is Deep House wet100 only,
installed110 versus confirmed65; optional2ms gain is a third diagnostic axis.
Prepare freezes source/input policy only; build/run need separate root grants.
No device, network, CPU timing, retained audio or reserved07/08 media access.
"""
from pathlib import Path
import argparse
import collections
import gzip
import json
import math
import resource
import shutil
import sys
import time
import warnings

import numpy as np
from dsp_lab.audio import read_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OWN = REPO / 'evidence/blocked-pitch/dropout42'
# Reuse the unchanged, already qualified plugin adapter without changing its
# constants/globals or invoking its48k prepare/build/run entry points.
import importlib.util
_spec = importlib.util.spec_from_file_location('voxshift_dropout42_previous_helpers', HERE / 'diagnostic42.py')
old = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = old
_spec.loader.exec_module(old)
require, identity, inventory, read_bound = old.require, old.identity, old.inventory, old.read_bound
RATE, BLOCK = 44100, 128
PARENT = OWN / 'trace-plan01/plan.json'
PARENT_RESULT = OWN / 'trace-native01/result.json'
BASELINE = OWN / 'baseline-native01/result.json'
MANIFEST = REPO / 'measurements/pitch-guard-inputs/clip-manifest.json'
PROFILE_PLAN = OWN / 'development6-input-pitch-plan01/plan.json'
PROFILE_RESULT = OWN / 'development6-input-pitch01/result.json'
PRIVATE_REF = Path('/private/tmp/voxshift-dropout42-development6-input-pitch01/window-rows.jsonl.gz')
PRIVATE_SHA = 'a528e6a2a39c9d17eb9d22122e521f6d479be2de44c3ef0819917a30efeb5753'
PRIVATE_SCHEMA = 'voxshift-development6-private-input-pitch-window-v1'
PROBE_SHA = 'ea78b4599a5e48658f4ae35c31f0d4bc21bc082eb6726935ec64190bb9c27110'
PRIOR_RECIPE_SHA = '6a5432ea100e624cc30006b0bad6a65a01d1090204533d96129f33e405058c6b'
ARTIFACTS = Path('/private/tmp/voxshift-dropout42-splice-diagnostic-active01')
IDS = tuple(f'splice-{number:02}' for number in range(1, 7))


def records():
    value = json.loads(MANIFEST.read_text())
    selected = {row['id']: row for row in value['records'] if row['id'] in IDS}
    require(set(selected) == set(IDS), 'Exact development01..06 manifest membership required')
    return selected


def physical():
    return dict(Output=-3., Pitch=-12., Formant=-3., Link=0., Mode=0., Drive=15., Mix=100., Bypass=0.)


def decode(row):
    # The maintained decoder reads the RIFF PCM24 header despite.flac suffix;
    # its integer full-scale conversion is not peak/RMS normalization.
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        audio = read_stereo(Path(row['local_path']), sample_rate=RATE)
    expected = row['local_probe']['frames']
    require(audio.shape == (expected, 2) and np.isfinite(audio).all(), 'Native stereo source decode differs')
    return np.ascontiguousarray(audio, dtype='<f4'), len(caught)


def source_binding(row):
    path = Path(row['local_path']).resolve(strict=True)
    require(path.is_relative_to(MANIFEST.parent) and row['exact_copy_verified'] is True and
            row['copy_complete_before_local_header_or_audio_read'] is True, 'Preverified local development copy required')
    value = identity(path)
    require(value['sha256'] == row['local_sha256'] and value['bytes'] == row['local_size'], 'Development source identity changed')
    header = row['local_probe']
    require((header['sample_rate'], header['channels'], header['bits_per_sample'], header['container']) ==
            (RATE, 2, 24, 'RIFF/WAVE'), 'Expected native44.1k stereo PCM24 RIFF original')
    # Retain generic IDs/hashes only; source filenames remain in the existing
    # private acquisition manifest and are never copied into this study report.
    return dict(id=row['id'], sha256=value['sha256'], bytes=value['bytes'], frames=header['frames'])


def closure(plan):
    require(identity(HERE / 'diagnostic42.py')['sha256'] == PRIOR_RECIPE_SHA and
            identity(HERE / 'diagnostic42_probe.cpp')['sha256'] == PROBE_SHA and
            identity(plan['frozen_probe']['path']) == plan['frozen_probe'], 'Prior helper/probe changed')
    require(inventory(Path(plan['freeze']) / old.SOURCE_RELATIVE) == plan['source_inventory'] and
            inventory(Path(plan['freeze']) / 'framework') == plan['framework_inventory'] and
            inventory(plan['candidate']['identity']['include']) == plan['candidate']['headers'], 'Frozen dependency closure changed')
    require(identity(plan['compiler']['path']) == plan['compiler'], 'Compiler identity changed')


def prepare(args):
    environment = old.tools()
    parent_id, parent = read_bound(PARENT)
    parent_result_id, prior = read_bound(PARENT_RESULT)
    baseline_id, baseline = read_bound(BASELINE)
    profile_id, profile = read_bound(PROFILE_PLAN)
    profile_result_id, profile_result = read_bound(PROFILE_RESULT)
    closure(parent)
    require(prior['status'] == 'six_native_vocal_diagnostics_complete' and prior['plan'] == parent_id and
            baseline['rate'] == RATE and baseline['block'] == BLOCK, 'Qualified48k bridge and actual44100 SDK baseline required')
    require(profile['acquisition_manifest_sha256'] == identity(MANIFEST)['sha256'] and
            set(profile['sources']) == set(IDS) and profile['policy']['rate'] == RATE and
            profile_result['all_windows_and_tails_accounted'] is True and
            profile_result['private_rows']['sha256'] == PRIVATE_SHA, 'Exact completed development6 profile required')
    reference = reference_binding(PRIVATE_REF)
    sdk = baseline['artifacts']
    for value in sdk.values():
        require(identity(value['path']) == value, 'Preserved44100 SDK artifact changed')
    require(baseline['role']['flags'] == parent['flags'] and
            baseline['role']['source_inventory'] == parent['source_inventory'], 'SDK/probe source role differs')
    clips = []
    for source_id, row in sorted(records().items()):
        clip = source_binding(row)
        require(clip['frames'] == profile['sources'][source_id]['frames'] and
                clip['sha256'] == profile['sources'][source_id]['sha256'], 'Profile source binding differs')
        audio, warning_count = decode(row)
        clip.update(decoded_f32_sha256=old.decoded_hash(audio), decode_warning_count=warning_count,
            padding_frames=(-len(audio)) % BLOCK,
            transport_frames=((len(audio) + BLOCK - 1) // BLOCK) * BLOCK)
        clips.append(clip)
        del audio
    plan = dict(schema='voxshift-dropout42-development6-trace-plan-v1', status='source_and_fixture_plan_before_build',
        recipe=identity(__file__), probe=identity(HERE / 'diagnostic42_probe.cpp'), tools=environment,
        prior_helper=identity(HERE / 'diagnostic42.py'), parent_plan=parent_id, prior_result=parent_result_id,
        baseline_record=baseline_id, profile_plan=profile_id, profile_result=profile_result_id,
        manifest=identity(MANIFEST), input_pitch_reference=reference,
        sdk_artifacts=sdk, clips=clips, rate=RATE, block=BLOCK,
        controls=physical(), mode='Deep House controls, wet100 primary only', variants=old.variants(args.include_gain2ms),
        transport=dict(resample=False, crop=False, normalize=False, channel_mix=False, prefill_frames=0,
            drain_frames=0, framing='Append declared0..127 zeros solely to complete128; all original samples preserved; entire padded PCM compared'),
        analysis=dict(original_prefix_only=True, padding_scored_separately=True,
            input_reference='Exact native supports; final_tail inconclusive and never evaluated as full window',
            no_delay_or_gain_fitting=True, dense_rows_private_only=True),
        equality=['Complete TRACE0=TRACE1 bits for each variant', 'Complete44100 SDK=installed110 direct PCM including framing before interpretation'],
        limits=['Representative local development vocals, not the unknown user clip', 'Input-window YIN is not F0 truth',
            'No callback timing, hardware or listening acceptance', 'Confirmed65/optional2ms are diagnostic interventions'],
        excluded_file_ids=['splice-07', 'splice-08'], reserved07_08_media_opened=False,
        artifact_directory=str(ARTIFACTS), root_release_schema=old.RELEASE_SCHEMA, root_release_scope=old.SCOPE,
        audio_retained=False, device_action=False, timing_scored=False)
    for key in ('freeze', 'frozen_probe', 'source_inventory', 'framework_inventory', 'candidate', 'flags', 'compiler'):
        plan[key] = parent[key]
    out = old.output(args.output)
    shutil.copyfile(__file__, out / Path(__file__).name)
    write_json(out / 'plan.json', plan)
    print(json.dumps(dict(status=plan['status'], plan=identity(out / 'plan.json'))))


def preflight(path):
    plan_id, plan = read_bound(path)
    require(plan['schema'] == 'voxshift-dropout42-development6-trace-plan-v1' and plan['rate'] == RATE and
            plan['block'] == BLOCK and plan['controls'] == physical() and
            plan['variants'] in (old.variants(False), old.variants(True)) and
            [clip['id'] for clip in plan['clips']] == list(IDS), 'Exact separate development6 plan required')
    require(identity(__file__) == plan['recipe'] and old.tools() == plan['tools'], 'Recipe/analysis tools changed')
    for key in ('prior_helper', 'parent_plan', 'prior_result', 'baseline_record', 'profile_plan', 'profile_result', 'manifest', 'probe'):
        require(identity(plan[key]['path']) == plan[key], 'Bound development6 dependency changed')
    closure(plan)
    require(reference_binding(PRIVATE_REF) == plan['input_pitch_reference'], 'Private44100 reference changed')
    for value in plan['sdk_artifacts'].values():
        require(identity(value['path']) == value, 'SDK baseline artifact changed')
    current = records()
    for clip in plan['clips']:
        require(source_binding(current[clip['id']]) == {key: clip[key] for key in ('id', 'sha256', 'bytes', 'frames')} and
                clip['padding_frames'] == (-clip['frames']) % BLOCK and
                clip['transport_frames'] == clip['frames'] + clip['padding_frames'], 'Input/framing changed')
    return plan_id, plan


def build(args):
    plan_id, plan = preflight(args.plan)
    release_id, grant = old.release(args.release, 'build', plan_id, plan)
    require(not ARTIFACTS.exists(), 'Fresh owned development6 probe directory required')
    out = old.output(args.output)
    result = dict(schema='voxshift-dropout42-development6-build-v1', status='started', plan=plan_id,
        root_release=release_id, builds=[], target_loaded=False, device_action=False)
    copied = []
    try:
        with audio_workspace() as scratch:
            for traced in (0, 1):
                target = scratch / f'diagnostic42-splice-trace{traced}'
                dep = out / f'trace{traced}.d'
                argv = [plan['compiler']['path'], '-std=c++17', '-O2', '-fno-fast-math', '-pthread',
                    *plan['flags'], f'-D{old.TRACE_MACRO}={traced}',
                    '-I' + str(Path(plan['freeze']) / old.SOURCE_RELATIVE),
                    '-I' + str(Path(plan['freeze']) / 'framework'), '-I' + plan['candidate']['identity']['include'],
                    '-MD', '-MF', str(dep), plan['frozen_probe']['path'], '-o', str(target)]
                row = dict(trace=bool(traced), argv=argv); result['builds'].append(row)
                require(preflight(args.plan) == (plan_id, plan), 'Build preflight changed')
                old.release(args.release, 'build', plan_id, plan)
                completed = run_case(argv, capture_output=True, text=True, timeout=old.remaining(grant))
                row.update(returncode=completed.returncode, stdout=completed.stdout, stderr=completed.stderr)
                completed.check_returncode()
                row['dependencies'] = old.prove_dependencies(dep, plan)
                ARTIFACTS.mkdir(exist_ok=True)
                destination = ARTIFACTS / target.name
                shutil.copy2(target, destination); copied.append(destination)
                row['executable'] = identity(destination)
            result.update(status='two_unchanged_probes_built_not_run')
        result['owned_build_workspace_removed'] = not scratch.exists()
    except BaseException as error:
        result.update(status='failure_retained', error_type=type(error).__name__)
        for path in copied:
            if path.exists(): path.unlink()
        if ARTIFACTS.exists() and not any(ARTIFACTS.iterdir()): ARTIFACTS.rmdir()
        raise
    finally:
        write_json(out / 'result.json', result)


def validate_engine(meta, traced, variant, normalized, frames):
    require(meta['schema'] == 'voxshift-dropout42-engine-trace-v1' and meta['rate'] == RATE and
            meta['block'] == BLOCK and meta['frames'] == frames and meta['callbacks'] == frames // BLOCK and
            meta['latency_samples'] == 0 and meta['timed'] is False and meta['trace_enabled'] is bool(traced), '44100 engine transport differs')
    require(meta['trace_dtype'] == 'native_float64' and meta['trace_byte_order'] == 'native' and
            meta['trace_rows'] == (frames if traced else 0) and
            len(meta['trace_columns']) == meta['trace_column_count'] > 0, 'Trace schema differs')
    require(np.asarray(meta['normalized_controls'], dtype='<f4').tobytes() ==
            np.asarray(normalized, dtype='<f4').tobytes() and
            meta['settings_overrides'] == dict(minimum_render_pitch_hz=variant['minimum_render_pitch_hz'],
                model_gain_time_seconds=variant['model_gain_seconds']) and
            meta['default_installed_settings'] is (variant['id'] == 'installed110'), 'Accepted controls/settings differ')
    fp = meta['fp_environment']
    require(fp['caller_controls_preserved'] and fp['callback_controls_stable'] and
            fp['setup'] == fp['preloop'] == fp['postloop'] and
            all(fp[name]['available'] and fp[name]['rounding'] == 0 for name in
                ('setup', 'preloop', 'inside_callback', 'postloop')), 'Observed RNE/denormal controls differ')


def audio_scalars(audio):
    return dict(frames=len(audio), finite=bool(np.isfinite(audio).all()),
        rms=float(np.sqrt(np.mean(np.asarray(audio, dtype=np.float64) ** 2))),
        peak=float(np.max(np.abs(audio))),
        max_adjacent_step=float(np.max(np.abs(np.diff(np.asarray(audio, dtype=np.float64), axis=0)))) if len(audio) > 1 else 0.)


def run(args):
    plan_id, plan = preflight(args.plan)
    build_id, built = read_bound(args.build_result)
    require(built['schema'] == 'voxshift-dropout42-development6-build-v1' and built['plan'] == plan_id and
            built['status'] == 'two_unchanged_probes_built_not_run', 'Actual reviewed development6 build required')
    release_id, grant = old.release(args.release, 'run', plan_id, plan, build_id)
    binaries = {int(row['trace']): row['executable'] for row in built['builds']}
    require(set(binaries) == {0, 1} and all(identity(row['path']) == row for row in binaries.values()), 'Probe artifacts changed')
    out = old.output(args.output)
    result = dict(schema='voxshift-dropout42-development6-trace-result-v1', status='started',
        plan=plan_id, build=build_id, root_release=release_id, cases=[], audio_retained=False,
        dense_rows_retained=False, reserved07_08_media_opened=False, device_action=False, timing_scored=False)
    old_core = resource.getrlimit(resource.RLIMIT_CORE)
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, old_core[1]))
        selected = records()
        for clip in plan['clips']:
            require(preflight(args.plan) == (plan_id, plan), 'Run preflight changed')
            source, warning_count = decode(selected[clip['id']])
            require(old.decoded_hash(source) == clip['decoded_f32_sha256'], 'Decoded original changed')
            transport = np.pad(source, ((0, clip['padding_frames']), (0, 0)))
            case = dict(id=clip['id'], status='started', original_frames=len(source),
                framing_zero_frames=clip['padding_frames'], decode_warning_count=warning_count, variants=[])
            result['cases'].append(case); write_json(out / 'result.json', result)
            with audio_workspace() as scratch:
                c = plan['controls']; sdk_meta_path = scratch / 'sdk.json'; sdk_artifacts = plan['sdk_artifacts']
                sdk_argv = [sdk_artifacts['probe']['path'], sdk_artifacts['library']['path'], str(RATE), str(BLOCK), str(sdk_meta_path),
                    str(c['Pitch']), str(c['Formant']), '0', str(c['Drive']), str(c['Mode']), str(c['Mix']),
                    str(c['Bypass']), str(c['Link']), str(c['Output'])]
                sdk = render_float32(sdk_argv, transport, timeout=old.remaining(grant))
                sdk_meta = json.loads(sdk_meta_path.read_text())
                require(sdk.shape == transport.shape and sdk_meta['rate'] == RATE and sdk_meta['block'] == BLOCK and
                        sdk_meta['frames'] == len(transport) and sdk_meta['latency_samples'] == 0 and sdk_meta['timed'] is False and
                        sdk_meta['fp_environment']['all_observed_round_to_nearest'] and
                        sdk_meta['fp_environment']['observed_caller_fpcr_preserved'], 'Actual44100 SDK contract differs')
                normalized = sdk_meta['normalized_controls']
                require(len(normalized) == 8 and all(math.isfinite(v) and 0. <= v <= 1. for v in normalized), 'Accepted8 readbacks required')
                case.update(sdk_output_sha256=old.decoded_hash(sdk), input_transport_sha256=old.decoded_hash(transport),
                    sdk_metadata={key: value for key, value in sdk_meta.items() if key not in ('callbacks', 'cpu_boundaries')},
                    sdk_original_prefix=audio_scalars(sdk[:clip['frames']]))
                accepted = [format(float(np.float32(v)), '.9g') for v in normalized]
                sdk_matched = False
                for variant in plan['variants']:
                    old.release(args.release, 'run', plan_id, plan, build_id)
                    captures = {}; metadata = {}; trace = scratch / (variant['id'] + '.f64')
                    for traced in (0, 1):
                        meta_path = scratch / f"{variant['id']}-{traced}.json"
                        argv = [binaries[traced]['path'], str(RATE), str(BLOCK), str(trace) if traced else '-', str(meta_path),
                            *accepted, str(variant['minimum_render_pitch_hz']), str(variant['model_gain_seconds'])]
                        captures[traced] = render_float32(argv, transport, timeout=old.remaining(grant))
                        metadata[traced] = json.loads(meta_path.read_text())
                        require(captures[traced].shape == transport.shape, 'Complete padded engine frame count differs')
                        validate_engine(metadata[traced], traced, variant, normalized, len(transport))
                    require(metadata[0]['trace_columns'] == metadata[1]['trace_columns'], 'Trace build column schemas differ')
                    observed = dict(variant=variant, trace_pcm_exact=captures[0].tobytes() == captures[1].tobytes(),
                        sdk_pcm_exact=captures[0].tobytes() == sdk.tobytes(), interpretation_blocked=True)
                    case['variants'].append(observed)
                    require(observed['trace_pcm_exact'], 'TRACE instrumentation changed complete padded PCM')
                    if variant['id'] == 'installed110':
                        sdk_matched = observed['sdk_pcm_exact']
                        require(sdk_matched, 'Actual44100 SDK and direct engine differ; interpretation blocked')
                    require(sdk_matched, 'Installed-policy exact bridge must precede intervention interpretation')
                    observed.update(interpretation_blocked=False, metadata=metadata[1],
                        output_sha256=old.decoded_hash(captures[1]), original_prefix=audio_scalars(captures[1][:clip['frames']]),
                        framing_suffix=audio_scalars(captures[1][clip['frames']:]) if clip['padding_frames'] else dict(frames=0),
                        trace=aggregate_trace(trace, metadata[1], clip, plan['input_pitch_reference']))
                    del captures, metadata
                    trace.unlink()
            case.update(status='complete', owned_case_workspace_removed=not scratch.exists())
            write_json(out / 'result.json', result)
            del source, transport, sdk
        result['status'] = 'six_development44100_diagnostics_complete'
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


_SPLICE_FRAME_GRID = dict(zip(('splice-01', 'splice-02', 'splice-03', 'splice-04', 'splice-05', 'splice-06'),
                            (793800, 347016, 83713, 672000, 622588, 1282909)))
_SPLICE_REF_SHA256 = 'a528e6a2a39c9d17eb9d22122e521f6d479be2de44c3ef0819917a30efeb5753'


def reference_binding(path):
    require(Path(path).absolute() == Path(PRIVATE_REF).absolute(), 'Exact private development-six reference required')
    record = identity(path)
    require(record['sha256'] == _SPLICE_REF_SHA256 and
            PRIVATE_SCHEMA == 'voxshift-development6-private-input-pitch-window-v1',
            'Private development-six reference hash/schema differs')
    return dict(record=record, row_schema=PRIVATE_SCHEMA, rows=17162, full_window_rows=17152, final_tail_rows=10,
        rate=44100, window_frames=3528, hop_frames=441, center_offset_frames=1764,
        source_frames=_SPLICE_FRAME_GRID, ground_truth=False, private_rows_retained=False,
        reference_scope='Raw full-band offline80ms periodicity; distinct from runtime filtered rolling tracking',
        dependence='80ms windows at10ms hop overlap8x; repeated correlated observations, per channel',
        final_tail_policy='Inconclusive insufficient support, no YIN and no center/support join',
        gap_policy='No interpolation or adjacent-pair bridge across inconclusive windows',
        stationarity='No within-window stationarity flag; change markers counted, absence does not establish stationarity',
        near_octave_absolute_cents_inclusive=[1050., 1350.])


def _splice_state_summary(mask):
    mask = np.asarray(mask, dtype=bool)
    active, inactive = old.state_runs(mask)
    return dict(active_frames=int(mask.sum()), inactive_frames=int((~mask).sum()),
        initial_active=bool(mask[0]), final_active=bool(mask[-1]),
        inactive_to_active=int(np.count_nonzero(~mask[:-1] & mask[1:])),
        active_to_inactive=int(np.count_nonzero(mask[:-1] & ~mask[1:])),
        active_run_frames=old.distribution(active), inactive_run_frames=old.distribution(inactive),
        active_run_milliseconds=old.distribution(active * (1000. / RATE)),
        inactive_run_milliseconds=old.distribution(inactive * (1000. / RATE)),
        clip_edge_runs_may_be_censored=True)


def _splice_events(data, index):
    result = {}
    for name in ('render_eligible', 'render_active', 'model_valid', 'render_confirmed'):
        values = data[:, index[name]]
        require(np.isin(values, (0., 1.)).all(), 'Boolean trace state differs: ' + name)
        result[name] = _splice_state_summary(values == 1.)
    weight = data[:, index['voiced_weight']]
    require(np.isfinite(weight).all(), 'Finite voiced-weight trace required')
    result['voiced_weight_exact_zero'] = _splice_state_summary(weight == 0.)
    result['voiced_weight_positive_to_exact_zero'] = int(np.count_nonzero((weight[:-1] > 0.) & (weight[1:] == 0.)))
    result['counter_reset_markers'] = {}
    for name in ('observation_samples', 'canonical_capture_serial', 'table_generation', 'model_updates',
                 'model_failures', 'pitch_updates', 'target_table_updates', 'voiced_samples', 'unmodelled_samples',
                 'filter_failures', 'future_read_attempts', 'stale_read_attempts', 'capture_schedule_attempts',
                 'capture_schedule_commits', 'capture_schedule_failures', 'capture_schedule_missed_busy'):
        values = data[:, index[name]]
        require(np.isfinite(values).all(), 'Finite trace counter required: ' + name)
        result['counter_reset_markers'][name] = dict(decreases=int(np.count_nonzero(values[1:] < values[:-1])),
            positive_to_zero=int(np.count_nonzero((values[:-1] > 0.) & (values[1:] == 0.))))
    result['reset_interpretation'] = 'Counter decreases/positive-to-zero are markers, not proof of a reset cause'
    return result


def _splice_reference_groups(reference):
    require(reference_binding(reference['record']['path']) == reference, 'Private reference binding changed')
    with gzip.open(reference['record']['path'], 'rt') as stream:
        rows = [json.loads(line) for line in stream]
    require(len(rows) == reference['rows'], 'Private reference total row count differs')
    groups = collections.defaultdict(list)
    kinds = collections.Counter()
    for row in rows:
        source_id, channel = row['source_id'], row['channel']
        require(row['schema'] == PRIVATE_SCHEMA and source_id in _SPLICE_FRAME_GRID and
                type(channel) is int and channel in (0, 1), 'Private reference schema/source/channel differs')
        frames = _SPLICE_FRAME_GRID[source_id]
        full = (frames - 3528) // 441 + 1
        tail = frames - ((full - 1) * 441 + 3528)
        i = row['window_index']
        require(type(i) is int, 'Private reference integer index required')
        if row['kind'] == 'full_window':
            require(0 <= i < full and row['start_frame'] == i * 441 and row['stop_frame'] == i * 441 + 3528 and
                    row['center_frame'] == i * 441 + 1764 and
                    row['classification'] in ('high_confidence_active_periodicity', 'inconclusive'),
                    'Private reference complete native support differs')
        else:
            require(row['kind'] == 'final_tail' and tail > 0 and i == full and
                    row['start_frame'] == frames - tail and row['stop_frame'] == frames and row['frames'] == tail and
                    row['classification'] == 'inconclusive_insufficient_80ms_support' and row['yin_evaluated'] is False,
                    'Private reference final inconclusive fragment differs')
        groups[(source_id, channel)].append(row)
        kinds[row['kind']] += 1
    require(len(groups) == 12 and kinds == dict(full_window=17152, final_tail=10), 'Private reference group/kind count differs')
    for (source_id, _), group in groups.items():
        frames = _SPLICE_FRAME_GRID[source_id]
        full = (frames - 3528) // 441 + 1
        tail = frames - ((full - 1) * 441 + 3528)
        require(sorted(row['window_index'] for row in group) == list(range(full + int(tail > 0))),
                'Private reference missing/duplicate source-channel supports')
    return groups


def _splice_pitch_join(data, index, clip, reference, groups):
    fields = dict(source_hz=('pitch_ready', 'pitch_voiced'), selected_hz=('selected_available',),
        full_range_hz=('full_range_ready', 'full_range_voiced'), selection_hz=('full_range_ready', 'selection_voiced'))
    states = ('confirmed_available', 'provisional_available', 'render_eligible', 'render_active', 'render_confirmed', 'model_valid')
    result = dict(reference=reference, channels={}, ground_truth=False,
        clock='Exact native center frame, zero offset; full half-open support includes future relative to center',
        support_aggregation='Per-window summaries, not independent pooled support samples; overlapping8x',
        channel_policy='Reference channels separate; common runtime tracker may use the other channel; not independent trackers',
        effective_validity={name: list(flags) for name, flags in fields.items()})
    for channel in (0, 1):
        counts = collections.Counter()
        frequency = {name: dict(center_cents=[], support_valid_fraction=[], support_cents_median=[],
            support_cents_minimum=[], support_cents_maximum=[], support_near_octave_valid_fraction=[],
            support_fully_valid_windows=0, support_no_valid_windows=0, unavailable_center=0,
            near_octave_center=0, within100_center=0) for name in fields}
        support = {name: dict(active_fraction=[], longest_active_run_frames=[], transitions=[])
                   for name in (*states, 'voiced_weight_exact_zero')}
        center_states = {name: collections.Counter() for name in support}
        channel_fractions = dict(matched=[], none=[], other=[])
        previous_valid = False
        for row in sorted(groups[(clip['id'], channel)], key=lambda value: value['window_index']):
            counts['all_reference_records'] += 1
            if row['kind'] == 'final_tail':
                counts['final_tail_inconclusive_records'] += 1
                counts['final_tail_inconclusive_frames'] += row['frames']
                previous_valid = False
                continue
            counts['complete_reference_windows'] += 1
            counts[row['classification']] += 1
            for marker in ('adjacent_large_jump', 'adjacent_near_octave_jump', 'adjacent_selected110_crossing'):
                counts[marker] += int(row[marker])
            counts['adjacency_unassessed'] += int(row['adjacent_selected_cents'] is None)
            if row['classification'] != 'high_confidence_active_periodicity':
                previous_valid = False
                continue
            hz = row['frequency_hz']
            require(row['yin_voiced'] is True and row['active_input'] is True and type(hz) in (int, float) and
                    math.isfinite(hz) and 65. <= hz <= 1000. and
                    math.isfinite(row['confidence']) and row['confidence'] >= .90, 'Reference valid label differs')
            counts['valid_without_adjacent_valid_predecessor'] += int(not previous_valid)
            previous_valid = True
            first, last, center = row['start_frame'], row['stop_frame'], row['center_frame']
            require(0 <= first < center < last <= clip['frames'], 'Reference escaped original native prefix')
            chosen = data[first:last, index['analysis_reference_channel']]
            require(np.isin(chosen, (0., 1., 2.)).all(), 'Runtime analysis channel enum differs')
            chosen_center = int(data[center, index['analysis_reference_channel']])
            counts['center_analysis_channel_' + ('matched' if chosen_center == channel + 1 else 'none' if chosen_center == 0 else 'other')] += 1
            channel_fractions['matched'].append(float(np.mean(chosen == channel + 1)))
            channel_fractions['none'].append(float(np.mean(chosen == 0)))
            channel_fractions['other'].append(float(np.mean((chosen != 0) & (chosen != channel + 1))))
            for name, flags in fields.items():
                values = data[first:last, index[name]]
                valid = np.isfinite(values) & (values > 0.)
                for flag in flags:
                    flag_values = data[first:last, index[flag]]
                    require(np.isin(flag_values, (0., 1.)).all(), 'Effective-valid flag differs: ' + flag)
                    valid &= flag_values == 1.
                item = frequency[name]
                item['support_valid_fraction'].append(float(valid.mean()))
                item['support_fully_valid_windows'] += int(valid.all())
                if valid.any():
                    cents = 1200. * np.log2(values[valid] / hz)
                    item['support_near_octave_valid_fraction'].append(float(np.mean((np.abs(cents) >= 1050.) & (np.abs(cents) <= 1350.))))
                    for key, value in (('median', np.median(cents)), ('minimum', cents.min()), ('maximum', cents.max())):
                        item['support_cents_' + key].append(float(value))
                else:
                    item['support_no_valid_windows'] += 1
                if valid[center - first]:
                    cents = 1200. * math.log2(float(values[center - first]) / hz)
                    item['center_cents'].append(cents)
                    item['near_octave_center'] += int(1050. <= abs(cents) <= 1350.)
                    item['within100_center'] += int(abs(cents) <= 100.)
                else:
                    item['unavailable_center'] += 1
            for name, item in support.items():
                if name == 'voiced_weight_exact_zero':
                    values = data[first:last, index['voiced_weight']]
                    require(np.isfinite(values).all(), 'Finite support weight required')
                    mask = values == 0.
                else:
                    values = data[first:last, index[name]]
                    require(np.isin(values, (0., 1.)).all(), 'Boolean support state differs: ' + name)
                    mask = values == 1.
                active, _ = old.state_runs(mask)
                item['active_fraction'].append(float(mask.mean()))
                item['longest_active_run_frames'].append(int(active.max()) if len(active) else 0)
                item['transitions'].append(int(np.count_nonzero(mask[1:] != mask[:-1])))
                center_states[name]['active' if mask[center - first] else 'inactive'] += 1
        for item in frequency.values():
            cents = item.pop('center_cents')
            item['center_signed_cents'] = old.distribution(cents)
            item['center_absolute_cents'] = old.distribution(np.abs(cents))
            for name in ('support_valid_fraction', 'support_cents_median', 'support_cents_minimum',
                         'support_cents_maximum', 'support_near_octave_valid_fraction'):
                item[name] = old.distribution(item[name])
        result['channels'][str(channel)] = dict(reference_counts=dict(counts), frequency_comparisons=frequency,
            center_states={name: dict(values) for name, values in center_states.items()},
            support_states={name: {key: old.distribution(values) for key, values in item.items()} for name, item in support.items()},
            support_analysis_channel_fractions={key: old.distribution(values) for key, values in channel_fractions.items()},
            support_run_lengths_are_window_fragments_with_censored_edges=True)
    return result


def aggregate_trace(trace_path, meta, clip, reference):
    require(RATE == 44100 and BLOCK == 128 and clip['id'] in _SPLICE_FRAME_GRID and
            clip['frames'] == _SPLICE_FRAME_GRID[clip['id']] and
            clip['padding_frames'] == (-clip['frames']) % BLOCK and
            clip['transport_frames'] == clip['frames'] + clip['padding_frames'], 'Native/padded transport contract differs')
    columns = meta['trace_columns']
    frames, count = meta['trace_rows'], meta['trace_column_count']
    require(meta['rate'] == RATE and meta['block'] == BLOCK and meta['trace_enabled'] is True and
            meta['trace_dtype'] == 'native_float64' and meta['trace_byte_order'] == 'native' and
            frames == meta['frames'] == clip['transport_frames'] and
            len(columns) == len(set(columns)) == count and Path(trace_path).stat().st_size == frames * count * 8,
            'Complete detached native trace dimensions differ')
    data = np.memmap(trace_path, dtype='=f8', mode='r', shape=(frames, count))
    try:
        index = {name: i for i, name in enumerate(columns)}
        require(np.array_equal(data[:, index['frame']], np.arange(frames)) and
                np.array_equal(data[:, index['observation_samples']], np.arange(1, frames + 1)),
                'Complete native transport source clock differs; join blocked')
        original = data[:clip['frames']]
        groups = _splice_reference_groups(reference)
        scalars = {}
        for column_index, name in enumerate(columns):
            values = original[:, column_index]
            finite = values[np.isfinite(values)]
            scalars[name] = dict(finite_count=len(finite), nonfinite_count=len(values) - len(finite),
                minimum=float(finite.min()) if len(finite) else None, maximum=float(finite.max()) if len(finite) else None,
                zero_count=int(np.count_nonzero(values == 0)), changes=int(np.count_nonzero(values[1:] != values[:-1])))
        result = dict(identity_before_cleanup=identity(trace_path), rows=frames, columns=columns,
            source_clock_exact=True, original_native_frames=clip['frames'], framing_zero_padding_frames=clip['padding_frames'],
            equality_scope='Caller must verify complete padded TRACE0/TRACE1 and installed SDK PCM before this summary',
            analysis_scope='Original native prefix only; framing zeros excluded from events and reference joins',
            native_prefix_scalar_columns=scalars,
            native_prefix_max_wet_adjacent_step=max(float(np.max(np.abs(np.diff(original[:, index[name]]))))
                for name in ('wet_l', 'wet_r')),
            native_prefix_events=_splice_events(original, index),
            input_pitch_comparison=_splice_pitch_join(original, index, clip, reference, groups),
            dense_trace_retained=False, private_reference_rows_retained=False)
        if clip['padding_frames']:
            result['framing_padding_events'] = _splice_events(data[clip['frames']:], index)
        require(reference_binding(reference['record']['path']) == reference, 'Private reference changed during aggregate join')
        return result
    finally:
        del data



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='phase', required=True)
    first = sub.add_parser('prepare'); first.add_argument('--output', type=Path, required=True)
    first.add_argument('--include-gain2ms', action='store_true'); first.set_defaults(action=prepare)
    for phase, action in (('build', build), ('run', run)):
        command = sub.add_parser(phase)
        for name in ('plan', 'release', 'output'): command.add_argument('--' + name, type=Path, required=True)
        if phase == 'run': command.add_argument('--build-result', type=Path, required=True)
        command.set_defaults(action=action)
    args = parser.parse_args(); args.action(args)


if __name__ == '__main__':
    main()
