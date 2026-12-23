"""Frozen actual-native vocal signal study for the streaming renderer.

DSP Lab owns decode, process transport, audio scratch, metrics and provenance;
VoxShift's existing candidate_host owns native ABI, controls, meters and reset.
This adapter owns the fixed nine-case control grid and its vocal partition.
It does not build/install a plugin, fit audio, label F0 truth or claim listening.

First run ``prepare --manifest FILE --build FILE --latency-samples 0|64
--output NEW_FREEZE``. Before capture the coordinator must write a JSON flag
with ``ready:true``, matching ``engine_source_sha256`` and ``freeze_sha256``. Then run
``capture --freeze NEW_FREEZE/freeze.json --ready-flag FILE --output NEW_RUN``.
Both destinations must be new. All recordings and optional outputs stay local.
Explicit v2/v3 partitions also bind the ordered cohort; v3 additionally binds
observer2 and the hash of every copied setup field. Preparation never decodes
recordings and a synthetically passing build does not authorize their capture.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import warnings

import numpy as np
from dsp_lab.audio import read_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace

from candidate_host import DEFAULTS, PARAMETERS, control_actions
from pitch_guard_vocals import audio_summary, identity
from realtime_native import (CURRENT_RUNTIME_PIN, NUMERIC_SETTINGS, BOOLEAN_SETTINGS,
                             ENUM_SETTINGS, validate_settings, validate_observer_version)

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / 'tests/fixtures/realtime-natural-policy.json'
ROLLING100_POLICY = ROOT / 'tests/fixtures/rolling100-vocal-policy.json'
ROLLING100_V3_POLICY = ROOT / 'tests/fixtures/rolling100-native-v3-vocal-policy.json'
GRID = [(p, f) for p in (-12, 0, 12) for f in (-12, 0, 12)]
CLIP_IDS = [f'splice-{i:02d}' for i in range(1, 9)] + ['existing-vocal-0', 'existing-vocal-1']
PARTITIONS = {
    'development': CLIP_IDS[:6] + CLIP_IDS[8:],
    'reserved': CLIP_IDS[6:8],
    'all10': CLIP_IDS.copy(),
}
INPUT_CONTRACT = {'full_clip': True, 'native_sample_rate': True, 'channels': 2,
                  'preserve_levels': True, 'resample': False, 'crop': False,
                  'mix_channels': False, 'normalize': False}
FITTING = {'delay': False, 'gain': False, 'polarity': False}
SOURCE_FILES = [Path(__file__).resolve(), ROOT / 'comparison/candidate_host.py',
                ROOT / 'comparison/realtime_native.py', ROOT / 'comparison/pitch_guard_vocals.py']
CONTROL_ORDER = ['Link=0', 'Output', 'Pitch', 'Formant', 'Mode', 'Drive', 'Mix',
                 'Bypass', 'Link=requested', 'read_all']
ADDITIONAL_FAILURE_COUNTERS = ('analysisReferenceInvalidFrames', 'targetPhaseUnqualified',
    'sourcePhaseFailures', 'sourcePhaseFallbacks', 'sourcePhaseTargetFailures',
    'sourcePhaseGapFailures', 'sourcePhaseIncrementFailures', 'sourcePhaseClockFailures',
    'sourcePhaseMissingFundamental', 'sourcePhaseIncoherent', 'sourcePhaseCappedSamples')


def policy_version(policy):
    schema = policy.get('schema')
    versions = {'voxshift-realtime-natural-policy-v' + str(i): i for i in (1, 2, 3)}
    if schema not in versions:
        raise ValueError('Unknown natural policy schema')
    return versions[schema]


def profile_hash(settings):
    """Hash the declared complete setup object; this never reads any audio."""
    return hashlib.sha256(json.dumps(settings, sort_keys=True, separators=(',', ':'),
                                    allow_nan=False).encode()).hexdigest()


def complete_settings(settings):
    result = validate_settings(settings)
    if set(result) != set(NUMERIC_SETTINGS) | set(BOOLEAN_SETTINGS) | set(ENUM_SETTINGS):
        raise ValueError('Require every actual runtime setup field in v3 policy')
    return result


def worker_configuration(library, rate, controls, observer_version=1):
    """Use the existing host's validated coupled-control/read-all protocol."""
    control_actions(controls, CONTROL_ORDER)
    version = validate_observer_version(observer_version)
    result = {'plugin': str(library), 'rate': rate, 'block': 128, 'program': 0,
            'controls': controls, 'control_order': CONTROL_ORDER,
            'latency_policy': 'native', 'telemetry': True, 'realtime_observation': True}
    if version == 2:
        result['realtime_observer_version'] = 2
    return result


def decoded_hash(audio):
    return hashlib.sha256(np.asarray(audio, dtype='<f4').tobytes()).hexdigest()


def policy_cohort(policy):
    """Resolve only a named, original-order partition; v1 always means all ten."""
    version = policy_version(policy)
    if version == 1:
        if 'partition' in policy or 'cohort_ids' in policy:
            raise ValueError('Use the v2 policy for an explicit vocal partition')
        return 'all10', CLIP_IDS.copy()
    partition = policy.get('partition')
    if not isinstance(partition, str) or partition not in PARTITIONS or policy.get('cohort_ids') != PARTITIONS[partition]:
        raise ValueError('Require an exact named vocal partition in acquisition order')
    return partition, PARTITIONS[partition].copy()


def load_policy(path, partition=None):
    """Require the fixed matrix and transport choices before any capture."""
    policy = json.loads(path.read_text())
    host = policy.get('host', {})
    selected_partition, _ = policy_cohort(policy)
    version = policy_version(policy)
    if partition is not None and (version < 2 or
                                  selected_partition != partition):
        raise ValueError('Declared partition must match the explicit v2 policy')
    if (policy.get('pitch_formant_grid_st') != [list(row) for row in GRID] or
            policy.get('common_controls') != DEFAULTS or host.get('block_frames') != 128 or
            host.get('program') != 0 or host.get('preroll_ms') != 100 or
            host.get('zero_tail_ms') != 1000 or host.get('latency_policy') != 'native' or
            host.get('host_compensation') is not False or
            host.get('final_readback_normalized_atol') != 1e-6 or
            policy.get('metrics', {}).get('tail_last20ms_peak_max_after_1s_zero') != 1e-6):
        raise ValueError('Natural policy does not match this adapter')
    if version >= 2 and (
            policy.get('input_contract') != INPUT_CONTRACT or
            policy.get('fitting') != FITTING or
            type(policy.get('expected_output_queue_samples')) is not int or
            policy.get('expected_output_queue_samples') != 0 or
            policy.get('prior_baseline_exposure_ids') != CLIP_IDS or
            policy.get('reservation_scope') != 'prospective_new_candidate_tuning_only' or
            any(host.get(key) is not True for key in
                ('fresh_process_per_case', 'all_eight_controls_explicit', 'serial_only'))):
        raise ValueError('Partition policy changed the frozen input/host/exposure contract')
    if version == 3:
        complete_settings(policy.get('setup_settings'))
        if (type(policy.get('native_observer_version')) is not int or
                policy['native_observer_version'] != 2 or
                policy.get('additional_failure_counters_zero') != list(ADDITIONAL_FAILURE_COUNTERS)):
            raise ValueError('V3 requires explicit observer2 and complete failure-counter policy')
    return policy


def clip_records(manifest, cohort_ids=None):
    """Validate every canonical metadata record before selecting any subset.

    This reads no input paths or audio. A missing or invalid reserved record is
    still an acquisition-manifest error during a development-only preparation.
    """
    records = manifest.get('records', [])
    if [row.get('id') for row in records] != CLIP_IDS:
        raise ValueError('Require all ten canonical clips in acquisition order')
    result = []
    for row in records:
        probe = row.get('local_probe', {})
        if (not row.get('exact_copy_verified') or probe.get('channels') != 2 or
                probe.get('sample_rate') not in (44100, 48000) or
                not probe.get('all_samples_finite') or probe.get('frames', 0) <= 0):
            raise ValueError('Unsupported or unverified canonical clip: ' + row['id'])
        result.append({'id': row['id'], 'source_sha256': row['local_sha256'],
                       'rate': int(probe['sample_rate']), 'source_frames': int(probe['frames']),
                       'channels': 2})
    if cohort_ids is None:
        return result
    if cohort_ids not in PARTITIONS.values():
        raise ValueError('Require an exact named vocal cohort in acquisition order')
    return [row for row in result if row['id'] in cohort_ids]


def control_cases():
    return [{'id': f'p{p:+d}f{f:+d}', 'controls': {**DEFAULTS, 'Pitch': p, 'Formant': f}}
            for p, f in GRID]


def validate_build(build, runtime, latency_samples, observer_version=1, settings=None):
    """Check actual-native binary and build metadata without loading the binary."""
    observer_version = validate_observer_version(observer_version)
    library = Path(build['library']).resolve(strict=True)
    renderer = build.get('renderer', {})
    if (build.get('schema') != 'voxshift-realtime-native-build-v1' or
            renderer.get('dsp_class') != 'vox::RealtimeEngine' or
            renderer.get('initial_latency_samples_at_48k') != latency_samples or
            build.get('dsp_lab', {}).get('source_commit') != runtime.get('source_commit') or
            build.get('dsp_lab', {}).get('editable_install') or
            sha256(library) != build.get('library_sha256')):
        raise ValueError('Require a matching immutable actual-native renderer build')
    engine_hash = build.get('source_sha256', {}).get('LowLatencyVoiceEngine.h', '')
    if len(engine_hash) != 64:
        raise ValueError('Native build omitted the streaming engine source identity')
    if observer_version == 2 and (renderer.get('observer_version') != 2 or
            renderer.get('setup_settings') != complete_settings(settings)):
        raise ValueError('Require an actual native observer2 build with exact declared setup')
    return library, engine_hash


def prepare(args):
    """Write a new immutable-input policy snapshot without any vocal rendering."""
    runtime = identity(expected_pin=CURRENT_RUNTIME_PIN)
    policy_path = args.policy.resolve(strict=True)
    policy = load_policy(policy_path, getattr(args, 'partition', None))
    manifest_path = args.manifest.resolve(strict=True)
    manifest = json.loads(manifest_path.read_text())
    canonical_clips = clip_records(manifest)
    partition, cohort_ids = policy_cohort(policy)
    clips = clip_records(manifest, cohort_ids)
    version = policy_version(policy)
    version2 = version >= 2
    if version2 and args.latency_samples != policy['expected_output_queue_samples']:
        raise ValueError('The partition policy requires zero queued output samples')
    build_path = args.build.resolve(strict=True)
    build = json.loads(build_path.read_text())
    observer_version = 2 if version == 3 else 1
    library, engine_hash = validate_build(build, runtime, args.latency_samples,
        observer_version, policy.get('setup_settings'))
    # Validate the REAL host protocol before freezing, loading or sending audio.
    for p, f in GRID:
        worker_configuration(library, 48000, {**DEFAULTS, 'Pitch': p, 'Formant': f}, observer_version)
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    record = {
        'schema': 'voxshift-realtime-natural-freeze-v' + str(version),
        'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'frozen_before_first_realtime_natural_render',
        'policy_path': str(policy_path), 'policy_sha256': sha256(policy_path), 'policy': policy,
        'manifest_path': str(manifest_path), 'manifest_sha256': sha256(manifest_path),
        'clips': clips, 'build_path': str(build_path), 'build_sha256': sha256(build_path),
        'build': build, 'engine_source_sha256': engine_hash,
        'expected_latency_samples': args.latency_samples, 'dsp_lab': runtime,
        'adapter_sources_sha256': {str(p): sha256(p) for p in SOURCE_FILES},
        'control_order': CONTROL_ORDER,
        'control_cases': control_cases(),
        'no_natural_audio_decoded_or_rendered_by_prepare': True,
    }
    if version2:
        record.update(partition=partition, cohort_ids=cohort_ids, canonical_clips=canonical_clips,
                      expected_clips=len(cohort_ids), expected_cases=len(cohort_ids)*len(GRID))
    if version == 3:
        record.update(native_observer_version=2, setup_settings=policy['setup_settings'],
                      profile_sha256=profile_hash(policy['setup_settings']))
    write_json(folder / 'freeze.json', record)
    print(folder / 'freeze.json', flush=True)


def validate_frozen(freeze):
    """Reject changed tooling/build/acquisition identities before another case."""
    schemas = {'voxshift-realtime-natural-freeze-v' + str(i): i for i in (1, 2, 3)}
    if freeze.get('schema') not in schemas:
        raise ValueError('Unknown natural freeze schema')
    version = schemas[freeze['schema']]
    version2 = version >= 2
    runtime = identity(expected_pin=CURRENT_RUNTIME_PIN)
    if runtime.get('source_commit') != freeze['dsp_lab'].get('source_commit'):
        raise ValueError('Installed shared runtime changed after freeze')
    for key, hash_key in [('policy_path', 'policy_sha256'), ('manifest_path', 'manifest_sha256'),
                          ('build_path', 'build_sha256')]:
        if sha256(freeze[key]) != freeze[hash_key]:
            raise ValueError('Frozen policy/manifest/build changed: ' + key)
    for path, expected in freeze['adapter_sources_sha256'].items():
        if sha256(path) != expected:
            raise ValueError('Capture adapter changed after freeze: ' + path)
    build = freeze['build']
    if sha256(build['library']) != build['library_sha256']:
        raise ValueError('Native library changed after freeze')
    manifest = json.loads(Path(freeze['manifest_path']).read_text())
    canonical_clips = clip_records(manifest)
    if version2:
        policy = load_policy(Path(freeze['policy_path']), freeze.get('partition'))
        partition, cohort_ids = policy_cohort(policy)
        if (policy_version(policy) != version or policy != freeze['policy'] or
                json.loads(Path(freeze['build_path']).read_text()) != build or
                freeze.get('partition') != partition or freeze.get('cohort_ids') != cohort_ids or
                freeze.get('canonical_clips') != canonical_clips or
                freeze.get('expected_clips') != len(cohort_ids) or
                freeze.get('expected_cases') != len(cohort_ids)*len(GRID) or
                freeze.get('control_cases') != control_cases() or
                freeze.get('control_order') != CONTROL_ORDER or
                freeze.get('expected_latency_samples') != 0):
            raise ValueError('Frozen partition/policy/control contract changed')
        _, engine_hash = validate_build(build, runtime, 0, 2 if version == 3 else 1,
                                        policy.get('setup_settings'))
        if engine_hash != freeze['engine_source_sha256']:
            raise ValueError('Frozen build engine identity changed')
        expected_clips = clip_records(manifest, cohort_ids)
        if version == 3 and (freeze.get('native_observer_version') != 2 or
                freeze.get('setup_settings') != policy['setup_settings'] or
                freeze.get('profile_sha256') != profile_hash(policy['setup_settings'])):
            raise ValueError('Frozen observer version or prepared setup identity changed')
    else:
        expected_clips = canonical_clips
    if expected_clips != freeze['clips']:
        raise ValueError('Canonical clip cohort changed after freeze')
    return manifest


def require_ready(path, freeze, freeze_sha256=None):
    """A coordinator signal is an execution gate, not a scientific verdict."""
    ready = json.loads(path.read_text())
    if (ready.get('ready') is not True or ready.get('engine_source_sha256') != freeze['engine_source_sha256'] or
            (freeze_sha256 is not None and ready.get('freeze_sha256') != freeze_sha256)):
        raise ValueError('Hold vocal rendering until matching coordinator ready:true flag')
    if freeze.get('schema') in ('voxshift-realtime-natural-freeze-v2', 'voxshift-realtime-natural-freeze-v3') and (
            freeze_sha256 is None or ready.get('partition') != freeze.get('partition') or
            ready.get('cohort_ids') != freeze.get('cohort_ids')):
        raise ValueError('Coordinator ready flag must match frozen vocal partition and freeze hash')
    if freeze.get('schema') == 'voxshift-realtime-natural-freeze-v3' and (
            type(ready.get('native_observer_version')) is not int or
            ready.get('native_observer_version') != 2 or
            not isinstance(freeze.get('profile_sha256'), str) or len(freeze['profile_sha256']) != 64 or
            ready.get('profile_sha256') != freeze.get('profile_sha256')):
        raise ValueError('Coordinator ready flag must match observer2 and exact prepared profile')
    return ready


def meter_summary(observation):
    """Summarize actual native output-meter callbacks; retain raw traces locally."""
    result = {}
    for index, name in ((8, 'left'), (9, 'right')):
        events = [event for event in observation.get('meter_trace', []) if event.get('parameter') == index]
        values = np.asarray([event['value'] for event in events], dtype=float)
        result[name] = {
            'events': len(events), 'finite_in_unit_range': bool(len(values) and
                np.isfinite(values).all() and np.all((values >= 0.) & (values <= 1.))),
            'nonzero_events': int(np.count_nonzero(values > 0.)),
            'minimum': float(np.min(values)) if len(values) else None,
            'maximum': float(np.max(values)) if len(values) else None,
            'first_frame': int(events[0]['frame']) if events else None,
            'last_frame': int(events[-1]['frame']) if events else None,
        }
    result['final_ui_readback'] = [row for row in observation.get('ui_snapshot', []) if row.get('index') in (8, 9)]
    return result


def host_checks(observed, controls, rate, frames, latency, meters, observer_version=1, settings=None):
    """Keep host semantics separate from the audio's unfitted signal witnesses."""
    observer_version = validate_observer_version(observer_version)
    readback = observed.get('readback', {})
    controls_ok = set(readback) == set(DEFAULTS)
    for name, lower, upper in PARAMETERS:
        value = readback.get(name, {}).get('normalized')
        expected = (controls[name]-lower)/(upper-lower)
        controls_ok = controls_ok and value is not None and np.isfinite(value) and abs(value-expected) <= 1e-6
    payload = observed.get('native_observation', {})
    native = payload.get('observation', {}) if observer_version == 2 else payload
    result = {
        'complete_control_readback': bool(controls_ok),
        'native_rate_block_frames': observed.get('sample_rate') == rate and observed.get('block_size') == 128 and observed.get('frames') == frames,
        'reported_latency': observed.get('reported_latency_samples') == latency,
        'engine_latency': native.get('latencySamples') == latency,
        'engine_sample_count': native.get('samples') == frames,
        'no_host_compensation_or_normalization': observed.get('host_latency_compensation') is False and observed.get('normalization') == 'none',
        'meters_finite_present_both_channels': all(meters[side]['finite_in_unit_range'] and meters[side]['nonzero_events'] > 0 for side in ('left', 'right')),
        'no_native_model_filter_or_history_failures': all(native.get(name) == 0 for name in
            ('modelFailures', 'filterFailures', 'futureReadAttempts', 'staleReadAttempts')),
    }
    if observer_version == 2:
        try:
            copied = complete_settings(payload.get('settings'))
            setup_ok = copied == complete_settings(settings)
        except (ValueError, TypeError):
            setup_ok = False
        result.update(native_observer_version=payload.get('schema') == 'voxshift-realtime-observer-v2',
                      runtime_setup_readback=setup_ok,
                      new_native_failure_counters_zero=all(type(native.get(name)) is int and native[name] == 0
                                                          for name in ADDITIONAL_FAILURE_COUNTERS),
                      native_source_phase_policy_matches=(native.get('sourcePhaseEnabled') is
                          bool(settings and settings.get('stabilizeTargetPhase') and settings.get('scaleSourcePhaseResiduals'))))
    return result


def capture(args):
    """Run only the frozen named cohort serially, retaining every failure flag.

    Each actual candidate_host worker starts a fresh plugin instance, sets all
    eight controls, verifies final readback and renders unnormalized complete
    stereo with100ms silence before and1s after. Dense manifests/audio are local;
    summary.json contains scalar provenance, witnesses and detached diagnostics.
    """
    freeze_path = args.freeze.resolve(strict=True)
    freeze = json.loads(freeze_path.read_text())
    ready_path = args.ready_flag.resolve(strict=True)
    ready = require_ready(ready_path, freeze, sha256(freeze_path))
    manifest = validate_frozen(freeze)
    version = int(freeze['schema'].rsplit('v', 1)[-1])
    version2 = version >= 2
    observer_version = 2 if version == 3 else 1
    # The complete ten-record metadata check is always first. Selection happens
    # before resolving, hashing or decoding any original audio path.
    selected_clips = clip_records(manifest, freeze['cohort_ids'] if version2 else CLIP_IDS)
    selected_ids = [row['id'] for row in selected_clips]
    selected_originals = [row for row in manifest['records'] if row['id'] in selected_ids]
    folder = args.output.resolve();folder.mkdir(parents=True, exist_ok=False)
    observations = folder / 'observations';observations.mkdir()
    report = {'schema': 'voxshift-realtime-natural-report-v' + str(version), 'status': 'running',
              'freeze_path': str(freeze_path), 'freeze_sha256': sha256(freeze_path),
              'policy_sha256': freeze['policy_sha256'], 'manifest_sha256': freeze['manifest_sha256'],
              'build': freeze['build'], 'dsp_lab': identity(expected_pin=CURRENT_RUNTIME_PIN),
              'ready_flag': ready, 'ready_flag_sha256': sha256(ready_path),
              'expected_latency_samples': freeze['expected_latency_samples'],
              'expected_clips': len(freeze['clips']), 'expected_cases': len(freeze['clips'])*len(GRID),
              'retained_audio': bool(args.retain_audio), 'clips': [], 'cases': [],
              'scope': 'Actual native signal/host witnesses; no F0 ground truth, fidelity/listening/hardware or transformed-feature latency verdict.'}
    if version2:
        report.update(partition=freeze['partition'], cohort_ids=freeze['cohort_ids'],
                      expected_clips=len(PARTITIONS[freeze['partition']]),
                      expected_cases=len(PARTITIONS[freeze['partition']])*len(GRID),
                      prior_baseline_exposure_ids=freeze['policy']['prior_baseline_exposure_ids'],
                      reservation_scope=freeze['policy']['reservation_scope'])
    if version == 3:
        report.update(native_observer_version=2, setup_settings=freeze['setup_settings'],
                      profile_sha256=freeze['profile_sha256'])
    write_json(folder / 'summary.json', report)
    try:
        with audio_workspace() as scratch:
            for original, frozen_clip in zip(selected_originals, freeze['clips']):
                validate_frozen(freeze)
                path = Path(original['local_path']).resolve(strict=True)
                if sha256(path) != frozen_clip['source_sha256']:
                    raise ValueError('Canonical local recording changed: ' + original['id'])
                rate = frozen_clip['rate']
                with warnings.catch_warnings(record=True) as caught:
                    source = np.asarray(read_stereo(path, sample_rate=rate), dtype=np.float32)
                if len(source) != frozen_clip['source_frames'] or source.shape[1] != 2:
                    raise ValueError('Decoded frame/channel count changed')
                preroll = np.zeros((round(rate*.1), 2), dtype=np.float32)
                audio = np.concatenate((preroll, source, np.zeros((rate, 2), dtype=np.float32)))
                report['clips'].append({**frozen_clip, 'decoded_float32_sha256': decoded_hash(source),
                    'source_rms': float(rms(source)), 'source_channel_peak': np.max(np.abs(source), axis=0).astype(float).tolist(),
                    'complete_transport_frames': len(audio), 'transport_float32_sha256': decoded_hash(audio),
                    'decode_warnings': [str(w.message) for w in caught]})
                for case in freeze['control_cases']:
                    validate_frozen(freeze)
                    name = original['id'] + '--' + case['id']
                    record = {'id': name, 'clip_id': original['id'], 'rate': rate,
                              'controls': case['controls'], 'status': 'started'}
                    report['cases'].append(record);report['current'] = name
                    write_json(folder / 'summary.json', report)
                    configuration = scratch / (name + '.json')
                    observation_path = observations / (name + '.json')
                    write_json(configuration, worker_configuration(freeze['build']['library'], rate, case['controls'], observer_version))
                    command = [sys.executable, ROOT / 'comparison/candidate_host.py', configuration, observation_path]
                    record['configuration_sha256'] = sha256(configuration)
                    try:
                        output = render_float32(command, audio)
                        observed = json.loads(observation_path.read_text())
                        meters = meter_summary(observed)
                        signal = audio_summary(audio[:-rate], output, rate,
                                               latency_samples=freeze['expected_latency_samples'])
                        checks = host_checks(observed, case['controls'], rate, len(audio),
                                             freeze['expected_latency_samples'], meters,
                                             observer_version, freeze.get('setup_settings'))
                        checks.update(finite=signal['all_finite'], exact_transport_length=signal['frames'] == len(audio),
                            no_flagged_dropouts=not signal['dropout_10ms_windows'],
                            tail_last20ms_peak=signal['tail_last20ms_peak'] <= 1e-6,
                            actual_binary_hash=observed.get('plugin_sha256') == freeze['build']['library_sha256'])
                        record.update(status='rendered', signal=signal, checks=checks, meters=meters,
                            all_signal_host_checks_pass=all(checks.values()),
                            actual_readback=observed['readback'], native_observation=observed.get('native_observation'),
                            observation_file=str(observation_path.relative_to(folder)), observation_sha256=sha256(observation_path))
                        if args.retain_audio:
                            from scipy.io import wavfile
                            wavfile.write(folder / (name + '.wav'), rate, output)
                        structural = ('complete_control_readback', 'native_rate_block_frames',
                                      'reported_latency', 'engine_latency', 'engine_sample_count',
                                      'no_host_compensation_or_normalization', 'actual_binary_hash')
                        if version == 3:
                            structural += ('native_observer_version', 'runtime_setup_readback',
                                           'native_source_phase_policy_matches')
                        if not all(checks[key] for key in structural):
                            record['status'] = 'host_contract_failure'
                            raise ValueError('Actual host/build/readback validation failed: ' + name)
                    except Exception as error:
                        record.update(status='render_or_host_failure', error=repr(error), all_signal_host_checks_pass=False)
                        if observation_path.exists():
                            record.update(observation_file=str(observation_path.relative_to(folder)), observation_sha256=sha256(observation_path))
                        write_json(folder / 'summary.json', report)
                        raise
                    write_json(folder / 'summary.json', report)
                    print(name, record['status'], 'checks=' + str(record['all_signal_host_checks_pass']), flush=True)
                if sha256(path) != frozen_clip['source_sha256']:
                    raise ValueError('Canonical recording changed during its cases')
    except Exception as error:
        report.update(status='capture_aborted', error=repr(error))
        write_json(folder / 'summary.json', report)
        raise
    report.pop('current', None)
    report['all_signal_host_checks_pass'] = all(row['all_signal_host_checks_pass'] for row in report['cases'])
    report['completed_cases'] = len(report['cases'])
    report['status'] = 'complete_signal_checks_pass' if report['all_signal_host_checks_pass'] else 'complete_with_flags'
    report['listening_acceptance'] = 'not assessed'
    write_json(folder / 'summary.json', report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('prepare', help='Freeze policy/build/all10 metadata and declared cohort; no audio render')
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--build', type=Path, required=True)
    p.add_argument('--policy', type=Path, default=POLICY)
    p.add_argument('--partition', choices=PARTITIONS,
                   help='Require this explicit v2/v3 policy partition; never override policy IDs')
    p.add_argument('--latency-samples', type=int, choices=(0, 64), required=True)
    p.add_argument('--output', type=Path, required=True)
    p.set_defaults(run=prepare)
    c = commands.add_parser('capture', help='Run frozen cohort only after matching coordinator ready flag')
    c.add_argument('--freeze', type=Path, required=True)
    c.add_argument('--ready-flag', type=Path, required=True)
    c.add_argument('--output', type=Path, required=True)
    c.add_argument('--retain-audio', action='store_true', help='Keep full private local output WAVs for later audition')
    c.set_defaults(run=capture)
    args = parser.parse_args();args.run(args)


if __name__ == '__main__':
    main()
