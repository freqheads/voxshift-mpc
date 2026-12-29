"""Source-bound native vocal diagnostic; preparation never loads a plugin.

The two user-provided originals stay at their verified native 48 kHz. 44.1 kHz
is the separate hardware target, not a rate substitution for these files.
DSP Lab owns WAV decoding, float32 process transport, workspaces and provenance;
the existing VoxShift vocal adapter supplies unfitted signal witnesses.
Build/run need separate root releases. No device/network/CPU claim or audio
retention exists. Dense traces include stems and therefore remain disposable.
"""
from pathlib import Path
import argparse
import collections
import gzip
import importlib.util
import json
import math
import resource
import shlex
import shutil
import subprocess
import sys
import time

import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import toolchain, write_json
from dsp_lab.workspace import audio_workspace


REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OWN = REPO / 'evidence/blocked-pitch/dropout42'
PROBE = HERE / 'diagnostic42_probe.cpp'
ARM_PLAN = REPO / 'evidence/blocked-pitch/worker41/loading-arm02/plan.json'
INSTALL = REPO / 'evidence/blocked-pitch/worker41/loading-install01/result.json'
READBACK = INSTALL.with_name('readback.json')
COMMON = HERE.parent / 'worker41/loading41.py'
TOOLS_ENV = Path('/private/tmp/voxshift-worker41-loading-tools-env')
CANDIDATE_ENV = Path('/private/tmp/voxshift-worker41-heap-git-env')
ARTIFACTS = Path('/private/tmp/voxshift-dropout42-diagnostic-active01')
PIN = '58b0d3df78611089b80d910fad3a3295360c69d2'
TOOLS_PIN = 'a78841f89c93baeea496ae19b5ce8a5354c995ee'
BASE = 'b27b59324434160e18bab48422ba5090aed27d95'
RATE, BLOCK = 48000, 128
FRAMES = 192000
INPUT_PITCH = Path('/private/tmp/voxshift-dropout42-input-pitch01/window-rows.jsonl.gz')
INPUT_PITCH_SHA256 = 'df319a6f770ad341c45177adbe51c3f0db72dbb700f3443c49966d721f485e83'
INPUT_PITCH_SCHEMA = 'voxshift-dropout42-private-input-pitch-window-v1'
TRACE_MACRO = 'VOXSHIFT_DROPOUT42_TRACE'
SOURCE_RELATIVE = Path('plugins/VoxShift/src')
SCOPE = 'offline-native-deephouse-vocal-diagnostic-only'
RELEASE_SCHEMA = 'voxshift-dropout42-root-release-v1'


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# Existing Worker41 wrappers already use ArtifactSnapshot for these read-only
# binding operations. Importing this source does not invoke any recipe phase.
common = load(COMMON, 'voxshift_dropout42_loading_bindings')
require, identity, inventory, read_bound = common.require, common.identity, common.inventory, common.read_bound


def output(path):
    path = Path(path).resolve()
    require(path.is_relative_to(OWN) and path != OWN and not path.exists(), 'Fresh Dropout42 evidence child required')
    path.mkdir(parents=True)
    return path


def decoded_hash(audio):
    import hashlib
    return hashlib.sha256(np.ascontiguousarray(audio, dtype='<f4').tobytes()).hexdigest()


def tools():
    require(sys.platform == 'darwin' and sys.flags.isolated and sys.dont_write_bytecode and
            not sys.flags.optimize, 'Use native isolated -I -B tools without -O')
    require(Path(sys.prefix).resolve() == TOOLS_ENV.resolve(strict=True), 'Use the separately verified analysis tools environment')
    package = toolchain()
    require(package['source_commit'] == TOOLS_PIN and not package.get('editable_install'), 'Exact a788 analysis tools required')
    return dict(python=str(Path(sys.executable).absolute()), package=package,
                numpy=np.__version__, helper=identity(COMMON))


def shared(candidate_python, role):
    require(Path(candidate_python).absolute() == CANDIDATE_ENV / 'bin/python', 'Explicit verified candidate interpreter required')
    command = [str(candidate_python), '-I', '-B', '-c',
        'import json;from dsp_lab.cpp import get_include;from dsp_lab.provenance import toolchain;'
        'print(json.dumps(dict(toolchain=toolchain(),include=str(get_include().resolve()))))']
    query = subprocess.run(command, capture_output=True, text=True, check=True, timeout=30)
    value = json.loads(query.stdout)
    require(value['toolchain']['source_commit'] == PIN and not value['toolchain'].get('editable_install'),
            'Published noneditable58b0 candidate required')
    include = Path(value['include']).resolve(strict=True)
    require(include.is_relative_to(CANDIDATE_ENV.resolve()) and inventory(include) == role['header_inventory'],
            'Complete candidate header inventory differs from installed role')
    return dict(query_argv=command, identity=value, headers=role['header_inventory'])


def modes():
    base = dict(Output=-3., Pitch=-12., Formant=-3., Link=0., Mode=0., Drive=15., Mix=55., Bypass=0.)
    return [dict(id='deep-house', controls=base),
            dict(id='wet100', controls={**base, 'Mix': 100.}),
            dict(id='own-bypass', controls={**base, 'Bypass': 1.})]


def variants(am):
    values = [dict(id='installed110', minimum_render_pitch_hz=110., model_gain_seconds=.00035),
              dict(id='confirmed65', minimum_render_pitch_hz=65., model_gain_seconds=.00035)]
    if am:
        values.append(dict(id='gain2ms', minimum_render_pitch_hz=110., model_gain_seconds=.002))
    return values


def input_pitch_binding(path):
    if path is None:
        return None
    require(Path(path).absolute() == INPUT_PITCH, 'Only the exact private input-pitch record is authorized')
    row = identity(path)
    require(row['sha256'] == INPUT_PITCH_SHA256, 'Private input-pitch record changed')
    return dict(record=row, row_schema=INPUT_PITCH_SCHEMA, rows=1572, rows_per_source_channel=393,
        native_rate=RATE, native_frames=FRAMES, window_frames=3840, hop_frames=480, center_offset_frames=1920,
        high_confidence_class='high_confidence_active_periodicity', ground_truth=False,
        reference_scope='Raw full-band offline stationary-window classifier; not runtime filtered rolling tracking',
        comparison_policy='Exact native center, no offset/interpolation; effective-valid online fields only; per channel',
        support_policy='Exact half-open full support includes future relative to center; overlapping windows are correlated',
        stationarity_policy='No within-window stationarity flag; adjacent change markers counted separately, absence does not prove stationarity',
        near_octave_absolute_cents_inclusive=[1050., 1350.], private_rows_retained_in_evidence=False)


def prepare(args):
    environment = tools()
    arm_id, arm = read_bound(ARM_PLAN)
    install_id, installed = read_bound(INSTALL)
    readback_id, verified = read_bound(READBACK)
    baseline_id, baseline = read_bound(args.sdk_baseline_record)
    observer_id, observer = read_bound(args.sdk_observer_record)
    role = arm['role']
    require(arm['source_checkpoint'] == BASE and role['shared_pin'] == PIN and len(role['flags']) == 32 and
            role['source_inventory']['LowLatencyVoiceEngine.h']['sha256'] ==
            '46bc0ba5c7a9d46fdaaf63d6046179c9fbfaea471509806a8efbfe1f44b2546f', 'Installed source/32-flag role differs')
    require(installed['all535_readback_verified'] is True and installed['all_SDK_sessions_closed'] is True and
            verified['all535_files_sha256_and_sizes_equal'] is True and len(verified['payload']) == 535,
            'Complete installed payload readback required')
    require(baseline['schema'] == 'voxshift-deephouse42-native-baseline-v1' and
            baseline['status'] == 'actual_native_sdk_baseline_built_no_audio_yet' and
            baseline['source_checkpoint'] == BASE and baseline['shared_pin'] == PIN and
            baseline['rate'] in (44100, RATE) and baseline['block'] == BLOCK,
            'Actual native SDK library baseline receipt required')
    require(observer['schema'] == 'voxshift-deephouse42-observer-rate-extension-v1' and
            observer['status'] == 'new_rate_observer_compiled_bound_not_audio_qualified' and
            observer['baseline_sdk_receipt_sha256'] == baseline_id['sha256'] and
            observer['compile']['binary_sha256'] == observer['probe']['sha256'],
            'Separately bound native48k-capable SDK observer required')
    require(baseline['installed_package_sha256'] == installed['package_sha256'] and
            all(baseline['role'][key] == role[key] for key in
                ('source_inventory', 'header_inventory', 'support_inventory', 'flags', 'shared_pin')),
            'Actual SDK baseline does not match the installed source/payload policy')
    sdk_artifacts = dict(library=baseline['artifacts']['library'], probe=observer['probe'])
    for artifact in sdk_artifacts.values():
        require(identity(artifact['path']) == artifact, 'Actual SDK baseline artifact differs')
    require(baseline['build']['library_sha256'] == baseline['artifacts']['library']['sha256'] and
            observer['compile']['returncode'] == 0, 'Baseline/observer build-artifact mismatch')
    selected = shared(args.candidate_python, role)
    pitch_reference = input_pitch_binding(args.input_pitch_record)
    source = Path(args.source).resolve(strict=True)
    framework = Path(args.sdk_source).resolve(strict=True) / 'framework'
    require(inventory(source) == role['source_inventory'] and inventory(framework) == role['support_inventory']['framework'],
            'Exact source16/frozen SDK framework differs')
    clips = []
    for number in (0, 1):
        path = REPO / f'measurements/vocal-inputs/vocal-{number}.wav'
        original = identity(path)
        expected = baseline['vocal_identities'][path.name]
        require({key: original[key] for key in ('sha256', 'bytes')} == expected, 'Authorized vocal original changed')
        audio = read_float32_stereo(path, sample_rate=RATE)
        require(audio.shape == (FRAMES, 2) and FRAMES % BLOCK == 0,
                'Exact192000 native48k stereo frames without framing padding required')
        clips.append(dict(id=f'vocal-{number}', original=original, original_rate=RATE,
            original_shape=list(audio.shape), original_dtype=str(audio.dtype), decoded_f32_sha256=decoded_hash(audio),
            transport_frames=FRAMES, framing_zero_padding=0, resampled=False))
        del audio
    adapters = [COMMON, REPO / 'comparison/pitch_guard_vocals.py', REPO / 'comparison/realtime_vocals.py']
    out = output(args.output)
    freeze = out / 'freeze/sdk'
    shutil.copytree(source, freeze / SOURCE_RELATIVE)
    shutil.copytree(framework, freeze / 'framework')
    frozen_probe = freeze / 'research/blocked-pitch/dropout42' / PROBE.name
    frozen_probe.parent.mkdir(parents=True)
    shutil.copyfile(PROBE, frozen_probe)
    shutil.copyfile(__file__, out / Path(__file__).name)
    plan = dict(schema='voxshift-dropout42-plan-v1', status='frozen_before_any_build_or_vocal_render',
        recipe=identity(__file__), probe=identity(PROBE), frozen_probe=identity(frozen_probe),
        freeze=str(freeze), source_inventory=role['source_inventory'], framework_inventory=role['support_inventory']['framework'],
        tools=environment, candidate=selected, flags=role['flags'], compiler=identity(args.compiler),
        arm_plan=arm_id, install_record=install_id, readback_record=readback_id, baseline_record=baseline_id,
        observer_record=observer_id, sdk_artifacts=sdk_artifacts,
        adapters=[identity(path) for path in adapters], clips=clips, input_pitch_reference=pitch_reference,
        sample_rate=RATE, block=BLOCK, separate_hardware_target_rate=44100,
        modes=modes(), variants=variants(args.include_gain2ms),
        transport=dict(original_rate=True, resample=False, normalize=False, crop=False, channel_mix=False,
            prefill_frames=0, drain_frames=0, padding='forbidden; exact192000 native frames'),
        equality=dict(trace0_trace1='complete PCM float32 bits', installed_engine_sdk='complete PCM float32 bits',
            delay_offset=0, gain_fitting=False, polarity_fitting=False, interpretation_blocked_on_mismatch=True),
        trace_retention='Full F64 trace includes stems: scratch ONLY; retain digest/schema/scalar summaries, never dense rows',
        limits=['No F0 ground truth or CPU/underrun/causality claim',
            'Confirmed65 and gain2ms are local diagnostic interventions, not installed policies',
            'Original48k vocal observations do not establish44.1k hardware callback behavior'],
        artifact_directory=str(ARTIFACTS), root_release_schema=RELEASE_SCHEMA, root_release_scope=SCOPE,
        audio_retained=False, device_action=False, timing_scored=False)
    require(inventory(freeze / SOURCE_RELATIVE) == role['source_inventory'] and
            inventory(freeze / 'framework') == role['support_inventory']['framework'], 'Source export differs')
    write_json(out / 'plan.json', plan)
    print(json.dumps(dict(status=plan['status'], plan=identity(out / 'plan.json'))))


def preflight(path):
    plan_id, plan = read_bound(path)
    require(plan['schema'] == 'voxshift-dropout42-plan-v1' and plan['sample_rate'] == RATE and plan['block'] == BLOCK and
            plan['modes'] == modes() and plan['variants'] in (variants(False), variants(True)), 'Exact diagnostic plan required')
    require(len(plan['clips']) == 2 and {clip['id'] for clip in plan['clips']} == {'vocal-0', 'vocal-1'} and
            all(clip['original_shape'] == [FRAMES, 2] and clip['original_rate'] == RATE and
                clip['transport_frames'] == FRAMES and clip['framing_zero_padding'] == 0 and clip['resampled'] is False
                for clip in plan['clips']), 'Exact native frames/no-padding contract changed')
    reference = plan['input_pitch_reference']
    require(input_pitch_binding(reference['record']['path'] if reference else None) == reference,
            'Optional private input-pitch binding changed')
    require(tools() == plan['tools'] and identity(__file__) == plan['recipe'] and identity(PROBE) == plan['probe'], 'Recipe/tool/source changed')
    for key in ('frozen_probe', 'compiler', 'arm_plan', 'install_record', 'readback_record', 'baseline_record', 'observer_record'):
        require(identity(plan[key]['path']) == plan[key], 'Bound input changed: ' + key)
    for row in [*plan['adapters'], *plan['sdk_artifacts'].values(), *[clip['original'] for clip in plan['clips']]]:
        require(identity(row['path']) == row, 'Bound adapter/library/recording changed')
    require(inventory(Path(plan['freeze']) / SOURCE_RELATIVE) == plan['source_inventory'] and
            inventory(Path(plan['freeze']) / 'framework') == plan['framework_inventory'] and
            inventory(plan['candidate']['identity']['include']) == plan['candidate']['headers'], 'Frozen source/header tree changed')
    return plan_id, plan


def release(path, phase, plan_id, plan, build_id=None):
    grant_id, grant = read_bound(path)
    require(grant.get('schema') == RELEASE_SCHEMA and grant.get('approved') is True and grant.get('phase') == phase and
            grant.get('scope') == SCOPE and grant.get('plan_sha256') == plan_id['sha256'] and
            grant.get('recipe_sha256') == plan['recipe']['sha256'] and grant.get('probe_sha256') == plan['probe']['sha256'],
            'Exact separate root diagnostic phase release required')
    if build_id:
        require(grant.get('build_result_sha256') == build_id['sha256'], 'Run grant omitted actual build identity')
    for key in ('created_unix', 'expires_unix'):
        require(type(grant.get(key)) in (int, float) and math.isfinite(grant[key]), 'Finite root window required')
    require(grant['created_unix'] <= time.time() < grant['expires_unix'] <= grant['created_unix'] + 1800,
            'Root phase grant expired or exceeds30min')
    return grant_id, grant


def remaining(grant, cap=120):
    seconds = grant['expires_unix'] - time.time() - 5.
    require(seconds >= 1., 'Root window exhausted; no next child')
    return min(float(cap), seconds)


def prove_dependencies(path, plan):
    freeze, include = Path(plan['freeze']), Path(plan['candidate']['identity']['include'])
    result = dict(source={}, framework={}, shared={})
    for token in shlex.split(Path(path).read_text().replace('\\\n', ' ').partition(':')[2]):
        item = Path(token).resolve(strict=True)
        if item == Path(plan['frozen_probe']['path']):
            continue
        matched = False
        for name, root, expected in [('source', freeze / SOURCE_RELATIVE, plan['source_inventory']),
                                     ('framework', freeze / 'framework', plan['framework_inventory']),
                                     ('shared', include, plan['candidate']['headers'])]:
            if item.is_relative_to(root):
                relative = str(item.relative_to(root)); row = identity(item)
                require(relative in expected and {key: row[key] for key in ('sha256', 'bytes')} == expected[relative],
                        'Actual dependency differs from explicit role')
                result[name][relative] = row; matched = True; break
        if not matched and ('dsp_lab' in item.parts or item.name.startswith('mpc_') or item.is_relative_to(REPO)):
            raise ValueError('Dependency escaped frozen source/shared/SDK closure: ' + str(item))
    require('LowLatencyVoiceEngine.h' in result['source'] and 'mpc_plugin.h' in result['framework'] and result['shared'],
            'Actual direct engine/SDK mapping/shared dependency proof missing')
    return result


def build(args):
    plan_id, plan = preflight(args.plan); auth_id, grant = release(args.release, 'build', plan_id, plan)
    require(not ARTIFACTS.exists(), 'Fresh owned diagnostic binary directory required')
    out = output(args.output)
    record = dict(schema='voxshift-dropout42-build-v1', status='started', plan=plan_id, root_release=auth_id,
                  builds=[], target_loaded=False, device_action=False)
    owned = False
    try:
        with audio_workspace() as scratch:
            binaries = []
            for traced in (0, 1):
                target = scratch / f'diagnostic42-trace{traced}'; dep = out / f'trace{traced}.d'
                command = [plan['compiler']['path'], '-std=c++17', '-O2', '-fno-fast-math', '-pthread',
                    *plan['flags'], f'-D{TRACE_MACRO}={traced}', '-I' + str(Path(plan['freeze']) / SOURCE_RELATIVE),
                    '-I' + str(Path(plan['freeze']) / 'framework'), '-I' + plan['candidate']['identity']['include'],
                    '-MD', '-MF', str(dep), plan['frozen_probe']['path'], '-o', str(target)]
                row = dict(trace=bool(traced), argv=command); record['builds'].append(row); write_json(out / 'result.json', record)
                require(preflight(args.plan) == (plan_id, plan) and
                        release(args.release, 'build', plan_id, plan) == (auth_id, grant), 'Build inputs/release changed')
                result = subprocess.run(command, capture_output=True, text=True, timeout=remaining(grant))
                row.update(returncode=result.returncode, stdout=result.stdout, stderr=result.stderr); result.check_returncode()
                row['dependencies'] = prove_dependencies(dep, plan); binaries.append(target)
            ARTIFACTS.mkdir(); owned = True
            for row, source in zip(record['builds'], binaries):
                target = ARTIFACTS / source.name; shutil.copy2(source, target); row['executable'] = identity(target)
            record['status'] = 'two_direct_engine_probes_built_not_run'
        record['owned_build_workspace_removed'] = not scratch.exists()
    except BaseException as error:
        record.update(status='failure_retained', error=repr(error))
        if owned:
            for path in ARTIFACTS.iterdir():
                if path.is_file(): path.unlink()
            ARTIFACTS.rmdir()
        raise
    finally:
        write_json(out / 'result.json', record)


def validate_engine(meta, traced, variant, normalized, frames):
    require(meta['schema'] == 'voxshift-dropout42-engine-trace-v1' and meta['rate'] == RATE and
            meta['block'] == BLOCK and meta['frames'] == frames and meta['callbacks'] == frames // BLOCK and
            meta['latency_samples'] == 0 and meta['timed'] is False and meta['trace_enabled'] is bool(traced),
            'Actual direct-engine metadata/configuration differs')
    require(meta['trace_dtype'] == 'native_float64' and meta['trace_byte_order'] == 'native' and
            meta['trace_rows'] == (frames if traced else 0) and
            len(meta['trace_columns']) == meta['trace_column_count'] > 0,
            'Dynamic detached trace contract differs')
    require(np.asarray(meta['normalized_controls'], dtype='<f4').tobytes() ==
            np.asarray(normalized, dtype='<f4').tobytes(), 'Engine did not receive actual accepted SDK normalized controls')
    require(len(meta['plain_controls']) == 8 and all(math.isfinite(value) for value in meta['plain_controls']) and
            meta['settings_overrides'] == dict(minimum_render_pitch_hz=variant['minimum_render_pitch_hz'],
                model_gain_time_seconds=variant['model_gain_seconds']) and
            meta['default_installed_settings'] is (variant['id'] == 'installed110'), 'Engine mapping/setup metadata differs')
    fp = meta['fp_environment']
    require(fp['caller_controls_preserved'] is True and fp['callback_controls_stable'] is True and
            fp['setup'] == fp['preloop'] == fp['postloop'] and
            all(fp[name]['available'] is True and fp[name]['rounding'] == 0 for name in
                ('setup', 'preloop', 'inside_callback', 'postloop')), 'Native FP scope invalid')


def distribution(values):
    values = np.asarray(values, dtype=np.float64)
    require(values.ndim == 1 and np.isfinite(values).all(), 'Finite scalar aggregate values required')
    result = dict(count=len(values))
    if len(values):
        result.update(minimum=float(values.min()), maximum=float(values.max()),
            percentiles={str(p): float(np.percentile(values, p)) for p in (5, 50, 95, 99)})
    return result


def state_runs(mask):
    mask = np.asarray(mask, dtype=bool)
    require(mask.ndim == 1 and len(mask) > 0, 'Nonempty state support required')
    boundaries = np.r_[0, np.flatnonzero(mask[1:] != mask[:-1]) + 1, len(mask)]
    lengths = np.diff(boundaries)
    states = mask[boundaries[:-1]]
    return lengths[states], lengths[~states]


def state_events(mask):
    mask = np.asarray(mask, dtype=bool)
    active, inactive = state_runs(mask)
    return dict(active_frames=int(mask.sum()), inactive_frames=int((~mask).sum()),
        initial_active=bool(mask[0]), final_active=bool(mask[-1]),
        inactive_to_active=int(np.count_nonzero(~mask[:-1] & mask[1:])),
        active_to_inactive=int(np.count_nonzero(mask[:-1] & ~mask[1:])),
        active_run_frames=distribution(active), inactive_run_frames=distribution(inactive),
        active_run_milliseconds=distribution(active * (1000. / RATE)),
        inactive_run_milliseconds=distribution(inactive * (1000. / RATE)),
        clip_edge_runs_may_be_censored=True)


def trace_events(data, index):
    events = {}
    for name in ('render_eligible', 'model_valid', 'render_confirmed'):
        values = data[:, index[name]]
        require(np.isin(values, (0., 1.)).all(), 'Boolean trace state differs: ' + name)
        events[name] = state_events(values == 1.)
    weight = data[:, index['voiced_weight']]
    require(np.isfinite(weight).all(), 'Voiced-weight trace must be finite')
    events['voiced_weight_exact_zero'] = state_events(weight == 0.)
    events['voiced_weight_positive_to_exact_zero'] = int(np.count_nonzero((weight[:-1] > 0.) & (weight[1:] == 0.)))
    counters = ('observation_samples', 'canonical_capture_serial', 'table_generation', 'model_updates',
        'model_failures', 'pitch_updates', 'target_table_updates', 'voiced_samples', 'unmodelled_samples',
        'filter_failures', 'future_read_attempts', 'stale_read_attempts', 'capture_schedule_attempts',
        'capture_schedule_commits', 'capture_schedule_failures', 'capture_schedule_missed_busy')
    events['counter_reset_markers'] = {}
    for name in counters:
        values = data[:, index[name]]
        require(np.isfinite(values).all(), 'Counter trace must be finite: ' + name)
        events['counter_reset_markers'][name] = dict(decreases=int(np.count_nonzero(values[1:] < values[:-1])),
            positive_to_zero=int(np.count_nonzero((values[:-1] > 0.) & (values[1:] == 0.))))
    events['counter_reset_interpretation'] = 'Decreases/positive-to-zero are reset markers, not proof of a reset cause'
    return events


def input_pitch_summary(data, index, binding, source_id):
    if binding is None:
        return dict(enabled=False)
    require(input_pitch_binding(binding['record']['path']) == binding, 'Private reference changed before join')
    with gzip.open(binding['record']['path'], 'rt') as stream:
        references = [json.loads(line) for line in stream]
    require(len(references) == binding['rows'], 'Private reference row count differs')
    groups = collections.defaultdict(list)
    for row in references:
        require(row['schema'] == INPUT_PITCH_SCHEMA and row['source_id'] in ('vocal-0', 'vocal-1') and
                type(row['channel']) is int and row['channel'] in (0, 1), 'Private reference schema/source/channel differs')
        i = row['window_index']; first, last, center = row['start_frame'], row['stop_frame'], row['center_frame']
        require(type(i) is int and 0 <= i < 393 and first == i * 480 and last == first + 3840 and
                center == first + 1920 and 0 <= first < center < last <= FRAMES and
                row['classification'] in ('high_confidence_active_periodicity', 'inconclusive'),
                'Private reference native-clock support/class differs')
        groups[(row['source_id'], row['channel'])].append(row)
    require(len(groups) == 4 and all(sorted(row['window_index'] for row in rows) == list(range(393))
            for rows in groups.values()), 'Private reference has missing/duplicate windows')
    fields = dict(source_hz=('pitch_ready', 'pitch_voiced'), selected_hz=('selected_available',),
        full_range_hz=('full_range_ready', 'full_range_voiced'), selection_hz=('full_range_ready', 'selection_voiced'))
    flags = ('confirmed_available', 'provisional_available', 'render_eligible', 'render_confirmed', 'render_active', 'model_valid')
    result = dict(enabled=True, reference=binding, channels={}, ground_truth=False,
        clock='Native center frame, zero offset; support[start,stop) includes future relative to center',
        dependence='80ms windows at10ms hop overlap8x; per-window aggregates are correlated repeated observations',
        validity='Only high-confidence active reference labels joined; inconclusive windows never bridged',
        stationarity='No within-window stationarity assessment; counted adjacent change markers do not establish stationarity',
        channel_policy='Both reference channels reported separately; common runtime tracker is not two independent trackers',
        near_octave_marker='Inclusive1050..1350 absolute cents; diagnostic disagreement marker, not a true-F0 verdict')
    for channel in (0, 1):
        counts = collections.Counter()
        comparisons = {name: dict(cents=[], support_valid_fraction=[], support_cents_median=[],
            support_cents_minimum=[], support_cents_maximum=[], unavailable_center=0, support_no_valid=0,
            support_near_octave_valid_fraction=[], support_fully_valid_windows=0,
            near_octave_center=0, within100_center=0) for name in fields}
        supports = {name: dict(fraction=[], longest_active_run_frames=[], transitions=[]) for name in (*flags, 'voiced_weight_exact_zero')}
        matched_fraction = []; previous_valid = False
        for row in sorted(groups[(source_id, channel)], key=lambda value: value['window_index']):
            counts['all_reference_windows'] += 1; counts[row['classification']] += 1
            for marker in ('adjacent_large_jump', 'adjacent_near_octave_jump', 'adjacent_selected110_crossing'):
                counts[marker] += int(row[marker])
            counts['adjacency_unassessed'] += int(row['adjacent_selected_cents'] is None)
            if row['classification'] != 'high_confidence_active_periodicity':
                previous_valid = False
                continue
            hz = row['frequency_hz']
            require(row['yin_voiced'] is True and row['active_input'] is True and
                    type(hz) in (int, float) and math.isfinite(hz) and 65. <= hz <= 1000. and
                    math.isfinite(row['confidence']) and row['confidence'] >= .90, 'Reference valid label contradicts policy')
            counts['valid_without_adjacent_valid_predecessor'] += int(not previous_valid)
            previous_valid = True
            first, last, center = row['start_frame'], row['stop_frame'], row['center_frame']
            reference_channel = data[first:last, index['analysis_reference_channel']]
            require(np.isin(reference_channel, (0., 1., 2.)).all(), 'Analysis reference channel enum differs')
            chosen = int(data[center, index['analysis_reference_channel']])
            counts['center_analysis_channel_' + ('matched' if chosen == channel + 1 else 'none' if chosen == 0 else 'other')] += 1
            matched_fraction.append(float(np.mean(reference_channel == channel + 1)))
            for name, validity_flags in fields.items():
                values = data[first:last, index[name]]
                valid = np.isfinite(values) & (values > 0.)
                for flag in validity_flags:
                    valid &= data[first:last, index[flag]] == 1.
                item = comparisons[name]; item['support_valid_fraction'].append(float(valid.mean()))
                item['support_fully_valid_windows'] += int(valid.all())
                if valid.any():
                    cents = 1200. * np.log2(values[valid] / hz)
                    item['support_near_octave_valid_fraction'].append(float(np.mean((np.abs(cents) >= 1050.) & (np.abs(cents) <= 1350.))))
                    for label, value in (('median', np.median(cents)), ('minimum', cents.min()), ('maximum', cents.max())):
                        item['support_cents_' + label].append(float(value))
                else:
                    item['support_no_valid'] += 1
                if valid[center - first]:
                    cents = 1200. * math.log2(float(values[center - first]) / hz)
                    item['cents'].append(cents)
                    item['near_octave_center'] += int(1050. <= abs(cents) <= 1350.)
                    item['within100_center'] += int(abs(cents) <= 100.)
                else:
                    item['unavailable_center'] += 1
            for name, item in supports.items():
                mask = data[first:last, index['voiced_weight']] == 0. if name == 'voiced_weight_exact_zero' else data[first:last, index[name]] == 1.
                counts['center_' + name + '_active'] += int(mask[center - first])
                counts['center_' + name + '_inactive'] += int(not mask[center - first])
                runs, _ = state_runs(mask)
                item['fraction'].append(float(mask.mean()))
                item['longest_active_run_frames'].append(int(runs.max()) if len(runs) else 0)
                item['transitions'].append(int(np.count_nonzero(mask[1:] != mask[:-1])))
        for item in comparisons.values():
            cents = item.pop('cents')
            item['center_signed_cents'] = distribution(cents)
            item['center_absolute_cents'] = distribution(np.abs(cents))
            for name in ('support_valid_fraction', 'support_cents_median', 'support_cents_minimum', 'support_cents_maximum',
                         'support_near_octave_valid_fraction'):
                item[name] = distribution(item[name])
        result['channels'][str(channel)] = dict(reference_counts=dict(counts), frequency_comparisons=comparisons,
            support_states={name: {key: distribution(values) for key, values in item.items()} for name, item in supports.items()},
            support_analysis_channel_matched_fraction=distribution(matched_fraction),
            support_run_lengths_are_window_fragments_with_censored_edges=True)
    require(input_pitch_binding(binding['record']['path']) == binding, 'Private reference changed during join')
    return result


def trace_summary(path, meta, dropout_windows, pitch_reference, source_id):
    columns = meta['trace_columns']; rows, count = meta['trace_rows'], meta['trace_column_count']
    require(isinstance(columns, list) and len(columns) == count and count > 0 and
            Path(path).stat().st_size == rows * count * 8, 'Detached trace dimensions differ')
    data = np.memmap(path, dtype='=f8', mode='r', shape=(rows, count))
    try:
        require(rows == FRAMES and len(set(columns)) == count, 'Exact native trace frame/schema contract differs')
        index = {name: i for i, name in enumerate(columns)}
        require(np.array_equal(data[:, index['frame']], np.arange(FRAMES)) and
                np.array_equal(data[:, index['observation_samples']], np.arange(1, FRAMES + 1)),
                'Trace source clock/reset differs; exact center join blocked')
        summaries = {}
        for column_index, name in enumerate(columns):
            values = data[:, column_index]; finite = values[np.isfinite(values)]
            summaries[name] = dict(finite_count=len(finite), nonfinite_count=len(values) - len(finite),
                minimum=float(finite.min()) if len(finite) else None, maximum=float(finite.max()) if len(finite) else None,
                zero_count=int(np.count_nonzero(values == 0)), changes=int(np.count_nonzero(values[1:] != values[:-1])))
        windows = collections.defaultdict(lambda: dict(minimum=[], maximum=[]))
        width = round(RATE * .010)
        for window in dropout_windows:
            first, last = int(window) * width, min((int(window) + 1) * width, rows)
            if last <= first: continue
            for column_index, name in enumerate(columns):
                if any(word in name.lower() for word in ('f0', '_hz', 'conf', 'eligib', 'active', 'voiced', 'gain', 'valid', 'modelled')):
                    values = data[first:last, column_index]; finite = values[np.isfinite(values)]
                    if len(finite):
                        windows[name]['minimum'].append(float(finite.min()))
                        windows[name]['maximum'].append(float(finite.max()))
        return dict(identity_before_cleanup=identity(path), rows=rows, columns=columns,
                    source_clock_exact=True, scalar_columns=summaries,
                    dropout_witness_aggregates=dict(window_count=len(dropout_windows),
                        columns={name: {key: distribution(values) for key, values in item.items()}
                            for name, item in windows.items()}, individual_frame_indices_retained=False),
                    full_trace_events=trace_events(data, index),
                    input_pitch_comparison=input_pitch_summary(data, index, pitch_reference, source_id),
                    dense_trace_retained=False)
    finally:
        del data


def run(args):
    plan_id, plan = preflight(args.plan); build_id, built = read_bound(args.build_result)
    require(built['schema'] == 'voxshift-dropout42-build-v1' and built['plan'] == plan_id and
            built['status'] == 'two_direct_engine_probes_built_not_run', 'Exact reviewed two-probe build required')
    auth_id, grant = release(args.release, 'run', plan_id, plan, build_id)
    binaries = {int(row['trace']): row['executable'] for row in built['builds']}
    require(set(binaries) == {0, 1} and all(identity(row['path']) == row for row in binaries.values()), 'Probe artifacts differ')
    helper = load(REPO / 'comparison/pitch_guard_vocals.py', 'voxshift_dropout42_vocal_witness')
    out = output(args.output)
    record = dict(schema='voxshift-dropout42-run-v1', status='started', plan=plan_id, root_release=auth_id,
        probe_build=build_id, cases=[], audio_retained=False, dense_trace_retained=False, timing_scored=False,
        device_action=False, F0_ground_truth=False, CPU_or_hardware_causality=False)
    old_core = resource.getrlimit(resource.RLIMIT_CORE); scratch = None
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, old_core[1]))
        for clip in plan['clips']:
            source = read_float32_stereo(clip['original']['path'], sample_rate=RATE)
            require(list(source.shape) == clip['original_shape'] and decoded_hash(source) == clip['decoded_f32_sha256'], 'Decoded original changed')
            require(source.shape == (FRAMES, 2) and clip['framing_zero_padding'] == 0,
                    'Exact native192000 frames required; framing padding forbidden')
            transport = source
            for mode in plan['modes']:
                require(preflight(args.plan) == (plan_id, plan) and
                        release(args.release, 'run', plan_id, plan, build_id) == (auth_id, grant), 'Run inputs/release changed')
                row = dict(clip=clip['id'], mode=mode['id'], status='started', variants=[]); record['cases'].append(row)
                write_json(out / 'result.json', record)
                with audio_workspace() as scratch:
                    c = mode['controls']; sdk_meta_path = scratch / 'sdk.json'; artifacts = plan['sdk_artifacts']
                    command = [artifacts['probe']['path'], artifacts['library']['path'], str(RATE), str(BLOCK), str(sdk_meta_path),
                        str(c['Pitch']), str(c['Formant']), '0', str(c['Drive']), str(c['Mode']), str(c['Mix']),
                        str(c['Bypass']), str(c['Link']), str(c['Output'])]
                    sdk = render_float32(command, transport, timeout=remaining(grant))
                    sdk_meta = json.loads(sdk_meta_path.read_text())
                    require(sdk.shape == transport.shape and sdk_meta['rate'] == RATE and sdk_meta['block'] == BLOCK and
                            sdk_meta['frames'] == len(transport) and sdk_meta['latency_samples'] == 0 and sdk_meta['timed'] is False,
                            'Actual SDK baseline transport differs')
                    require(sdk_meta['fp_environment']['all_observed_round_to_nearest'] is True and
                            sdk_meta['fp_environment']['observed_caller_fpcr_preserved'] is True,
                            'Actual SDK baseline FP metadata invalid')
                    normalized = sdk_meta['normalized_controls']
                    require(len(normalized) == 8 and all(math.isfinite(value) and 0. <= value <= 1. for value in normalized),
                            'Actual SDK normalized8 readback missing')
                    sdk_audio_summary = helper.audio_summary(transport, sdk, RATE, latency_samples=0)
                    sdk_audio_summary['dropout_10ms_window_count'] = len(sdk_audio_summary.pop('dropout_10ms_windows'))
                    row.update(sdk_metadata={key: value for key, value in sdk_meta.items()
                            if key not in ('callbacks', 'cpu_boundaries')},
                        unscored_sdk_callback_rows_omitted=len(sdk_meta.get('callbacks', [])),
                        sdk_output_sha256=decoded_hash(sdk), input_transport_sha256=decoded_hash(transport),
                        sdk_audio_summary=sdk_audio_summary)
                    controls = [format(float(np.float32(value)), '.9g') for value in normalized]
                    installed_matches = False
                    for variant in plan['variants']:
                        require(release(args.release, 'run', plan_id, plan, build_id) == (auth_id, grant), 'Run release changed')
                        captures, metadata = {}, {}
                        trace = scratch / (variant['id'] + '.f64')
                        for traced in (0, 1):
                            meta_path = scratch / (variant['id'] + f'-trace{traced}.json')
                            argv = [binaries[traced]['path'], str(RATE), str(BLOCK), str(trace) if traced else '-', str(meta_path),
                                *controls, str(variant['minimum_render_pitch_hz']), str(variant['model_gain_seconds'])]
                            captures[traced] = render_float32(argv, transport, timeout=remaining(grant))
                            metadata[traced] = json.loads(meta_path.read_text())
                            require(captures[traced].shape == transport.shape and np.isfinite(captures[traced]).all(), 'Engine transport invalid')
                            validate_engine(metadata[traced], traced, variant, normalized, len(transport))
                        require(metadata[0]['trace_columns'] == metadata[1]['trace_columns'], 'TRACE build schemas differ')
                        observed = dict(variant=variant, metadata=metadata,
                            trace_pcm_exact=captures[0].tobytes() == captures[1].tobytes(),
                            sdk_pcm_exact=captures[0].tobytes() == sdk.tobytes(),
                            output_sha256=decoded_hash(captures[1]), interpretation_blocked=True)
                        row['variants'].append(observed)
                        require(observed['trace_pcm_exact'], 'TRACE0/TRACE1 changed complete PCM; interpretation blocked')
                        if variant['id'] == 'installed110':
                            installed_matches = observed['sdk_pcm_exact']
                            require(installed_matches, 'Direct engine differs from actual SDK; interpretation blocked')
                        require(installed_matches, 'Installed-policy SDK equality must precede interventions')
                        witnesses = helper.audio_summary(transport, captures[1], RATE, latency_samples=0)
                        dropout_windows = witnesses.pop('dropout_10ms_windows')
                        witnesses['dropout_10ms_window_count'] = len(dropout_windows)
                        observed.update(interpretation_blocked=False, audio_summary=witnesses,
                            trace=trace_summary(trace, metadata[1], dropout_windows,
                                plan['input_pitch_reference'], clip['id']))
                        del captures, metadata
                        trace.unlink()
                row.update(status='native_diagnostic_complete', owned_case_workspace_removed=not scratch.exists())
                write_json(out / 'result.json', record)
            del source, transport, sdk
        require(len(record['cases']) == 6 and preflight(args.plan) == (plan_id, plan), 'Original six clip/mode cases incomplete')
        record['status'] = 'six_native_vocal_diagnostics_complete'
    except BaseException as error:
        record.update(status='failure_retained_interpretation_blocked', error=repr(error))
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE, old_core)
        if record['cases'] and record['cases'][-1]['status'] == 'started':
            record['cases'][-1]['owned_case_workspace_removed'] = scratch is None or not scratch.exists()
        for value in binaries.values():
            path = Path(value['path'])
            try:
                if path.is_relative_to(ARTIFACTS) and path.exists() and identity(path) == value: path.unlink()
            except Exception as error:
                record.setdefault('probe_cleanup_errors', []).append(repr(error))
        try:
            if ARTIFACTS.exists() and not any(ARTIFACTS.iterdir()): ARTIFACTS.rmdir()
        except Exception as error:
            record.setdefault('probe_cleanup_errors', []).append(repr(error))
        record.update(owned_diagnostic_binaries_removed=all(not Path(value['path']).exists() for value in binaries.values()),
                      root_owned_SDK_baseline_artifacts_deleted=False)
        write_json(out / 'result.json', record)


def main():
    parser = argparse.ArgumentParser(description=__doc__); sub = parser.add_subparsers(dest='phase', required=True)
    first = sub.add_parser('prepare')
    for name in ('output', 'sdk-baseline-record', 'sdk-observer-record', 'source', 'sdk-source', 'compiler', 'candidate-python'):
        first.add_argument('--' + name, type=Path, required=True)
    first.add_argument('--input-pitch-record', type=Path)
    first.add_argument('--include-gain2ms', action='store_true'); first.set_defaults(action=prepare)
    for phase, action in (('build', build), ('run', run)):
        command = sub.add_parser(phase)
        for name in ('plan', 'release', 'output'): command.add_argument('--' + name, type=Path, required=True)
        if phase == 'run': command.add_argument('--build-result', type=Path, required=True)
        command.set_defaults(action=action)
    args = parser.parse_args(); args.action(args)


if __name__ == '__main__':
    main()
