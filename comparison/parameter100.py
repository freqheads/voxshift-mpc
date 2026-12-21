#!/usr/bin/env python3
"""P100 isolated-control orchestration, using DSP Lab's existing mechanisms.

Full plans/reports contain local input identities and must remain outside Git.
``public_summary`` exports anonymous scalar observations only. No command builds,
installs, tunes or selects a DSP engine. Real capture requires root authorization.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import traceback

import numpy as np
from scipy.io import wavfile

from dsp_lab.archive import validate_capture_archive
from dsp_lab.audio import read_float32_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

from candidate_host import DEFAULTS, PARAMETERS, control_actions
from formant200_validation import checked_file
from formant400_capture import record
import parameter100_features as features
from run import reference_controls

ROOT = Path(__file__).resolve().parents[1]
NATIVE_HOST = ROOT / 'comparison/candidate_host.py'
REFERENCE_HOST = ROOT / 'comparison/run.py'
PIN = '63643e8aa908042e96864ad5cbc1815e4a34211c'
SOURCE_FILES = [Path(__file__), Path(features.__file__), NATIVE_HOST, REFERENCE_HOST]


def read(path):
    return json.loads(Path(path).read_text())


def _key(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def controls(values):
    """Validate all eight physical controls; retain declared discrete integers."""
    if set(values) != set(DEFAULTS):
        raise ValueError('All eight sonic controls must be explicit')
    result = {}
    for name, low, high in PARAMETERS:
        value = float(values[name])
        if not np.isfinite(value) or not low <= value <= high:
            raise ValueError('Invalid physical control: ' + name)
        if name in ('Mode', 'Link', 'Bypass'):
            if value != round(value):
                raise ValueError('Discrete control must be integral: ' + name)
            value = int(value)
        result[name] = value
    return result


def _build_records(build):
    """Check this round's explicit SDK-native build/source linkage."""
    binary, manifest = build['binary'], build['manifest']
    project = Path(build['project'])
    records = [binary, manifest, *build['source_files'], *build['framework_files']]
    declared = {str(Path(r['path']).resolve()) for r in build['source_files']}
    actual = {str(p.resolve()) for p in (project / 'src').rglob('*') if p.is_file()}
    if declared != actual:
        raise ValueError('Complete native source inventory is required')
    commands = build['sdk_builder']['compile_commands']
    if len(commands) != 1 or Path(commands[0]['output']).resolve() != Path(binary['path']).resolve():
        raise ValueError('Native compiler output linkage differs')
    argv = commands[0]['argv']
    cpp = {str(Path(value).resolve()) for value in argv if str(value).endswith(('.cpp', '.cc', '.cxx'))}
    if cpp != {p for p in actual if p.endswith(('.cpp', '.cc', '.cxx'))}:
        raise ValueError('Native compiler source linkage differs')
    records.append({'path': build['sdk_builder']['path'], 'sha256': build['sdk_builder']['sha256']})
    for item in records:
        checked_file(item)
    return records


def make_plan(protocol_path, development_manifest, build_path, runtime_path, reference_path,
              storage_root=None):
    """Create a full LOCAL plan without plugin loading or output directories.

    The development manifest may contain only the already-authorized development
    set. The function never searches or opens a held-out manifest. Per-case keys
    name an explicit profile; the full plan binds its exact input bytes, complete
    controls, static setter order, rate and block.
    """
    policy = read(protocol_path)
    if policy['status'] != 'adopted_before_first_signal_capture':
        raise ValueError('Require the root-adopted prospective protocol')
    if policy['dsp_lab_commit'] != PIN:
        raise ValueError('Unexpected shared-library pin')
    policy = copy.deepcopy(policy)
    development = read(development_manifest)
    selected = policy.get('natural_primary_ids', ['D001', 'D002'])
    by_id = {row['id']: row for row in development['inputs']}
    natural_records = {}
    for name in selected:
        row = by_id[name]
        natural_records[name] = {'path': row['prepared_path'], 'sha256': row['prepared_sha256']}
        policy['profiles'][name] = copy.deepcopy(policy['profiles']['DEV-N01'])
    native, references, tags = {}, {}, []
    for state in policy['cases']:
        names = list(state['profiles'])
        if state['id'] in policy['natural_anchor_case_ids']:
            names += selected
        value = controls(state['controls'])
        control_actions(value, policy['static_setting_order'])
        for name in names:
            key = _key([name, value, policy['sample_rate'], policy['block_size'], policy['program'], policy['static_setting_order']])
            if key not in native:
                native[key] = {'id': f'N{len(native) + 1:04}', 'profile': name, 'controls': value, 'tags': []}
            unity = {**value, 'Output': 0.}
            rkey = _key([name, unity, policy['sample_rate'], policy['block_size'], policy['static_setting_order']])
            if rkey not in references:
                references[rkey] = {'id': f'R{len(references) + 1:04}', 'profile': name, 'controls': unity, 'tags': []}
            tag = {'id': name + '/' + state['id'], 'case_id': state['id'], 'family': state['family'],
                   'profile': name, 'native_id': native[key]['id'], 'reference_id': references[rkey]['id'],
                   'controls': value, 'reference_ranking_weight': 0 if state['family'] == 'Output' else 1,
                   'output_trim_analytic_only': state['family'] == 'Output'}
            tags.append(tag)
            native[key]['tags'].append(tag['id'])
            references[rkey]['tags'].append(tag['id'])
    expected = policy['counts']
    if (len(native) != expected['distinct_native_sonic']
            or len(references) != expected['distinct_reference_sonic']):
        raise ValueError('Canonical matrix counts differ from the adopted protocol')
    needed = sorted({row['profile'] for row in native.values()} | {'IMPULSE', 'ZERO'})
    inputs = {}
    for name in needed:
        body = read_float32_stereo(checked_file(natural_records[name]), policy['sample_rate']) if name in natural_records else None
        audio, preparation = features.fixture(name, policy, body)
        inputs[name] = {'frames': len(audio), 'pcm_sha256': hashlib.sha256(audio.astype('<f4').tobytes()).hexdigest(),
                        'preparation': preparation, 'private_natural': name in natural_records}
    build = read(build_path)
    records = _build_records(build)
    runtime = read(runtime_path)
    if runtime['dsp_lab'] != toolchain() or runtime['python'] != sys.executable:
        raise ValueError('Run planning in the explicitly bound runtime')
    reference_path = Path(reference_path).resolve()
    planned_audio_bytes = sum(value['frames'] * 8 + 128 for value in inputs.values())
    for table in (native.values(), references.values()):
        planned_audio_bytes += sum(inputs[row['profile']]['frames'] * 8 + 128 for row in table)
    planned_audio_bytes += 2 * (4 * inputs['IMPULSE']['frames'] + inputs['ZERO']['frames']) * 8
    if storage_root is not None and not Path(storage_root).is_absolute():
        raise ValueError('Capture storage root must be absolute')
    return {'schema': 'voxshift-p100-local-execution-plan-v1', 'private': True,
            'created_utc': datetime.now(timezone.utc).isoformat(), 'protocol': record(protocol_path),
            'development_manifest': record(development_manifest), 'natural_records': natural_records,
            'policy': policy, 'inputs': inputs, 'tags': tags,
            'native_cases': list(native.values()), 'reference_cases': list(references.values()),
            'build': record(build_path), 'native_binary': build['binary'], 'build_records': records,
            'runtime': record(runtime_path), 'source_records': [record(path) for path in SOURCE_FILES],
            'reference': {'path': str(reference_path), 'bundle_sha256': bundle_hashes(reference_path)},
            'dsp_lab': toolchain(), 'planned_sonic_outputs': len(native) + len(references),
            'capture_storage_root': str(storage_root) if storage_root is not None else None,
            'planned_calibration_silence_outputs': 10,
            'planned_auxiliary_outputs_separate_driver': expected['auxiliary_native'],
            'planned_audio_bytes': planned_audio_bytes,
            'reference_program_policy': 'Fresh backend instance/default program; all seven exposed sonic controls explicit. Native program0 explicit.',
            'failed_stdout_limit': 'All accessible files and CalledProcessError.output are preserved; current shared transport does not expose rejected zero-exit malformed stdout or in-process crash buffers.'}


def preflight(plan_path, plan_sha, output, authorization, mode):
    """Validate exact source/runtime/input identities before creating a run root."""
    output = Path(output)
    if not output.is_absolute() or output.exists() or output.is_symlink():
        raise FileExistsError('Output must be an absolute new directory')
    plan = read(checked_file({'path': str(plan_path), 'sha256': plan_sha}))
    storage = plan.get('capture_storage_root')
    if storage and not output.is_relative_to(Path(storage)):
        raise ValueError('Run output must lie in the declared capture-storage root')
    permission = read(authorization)
    if (permission.get('status') != 'authorized_parameter100_signal_capture'
            or permission.get('plan_sha256') != plan_sha or permission.get('mode') != mode):
        raise ValueError('Exact root plan/mode authorization required')
    for item in [plan['protocol'], plan['development_manifest'], plan['build'], plan['runtime'],
                 *plan['build_records'], *plan['source_records'], *plan['natural_records'].values()]:
        checked_file(item)
    runtime = read(plan['runtime']['path'])
    if runtime['python'] != sys.executable or runtime['dsp_lab'] != toolchain() or toolchain().get('source_commit') != PIN:
        raise ValueError('Bound noneditable published runtime differs')
    for item in runtime['guard_records']:
        checked_file(item)
    if bundle_hashes(plan['reference']['path']) != plan['reference']['bundle_sha256']:
        raise ValueError('Reference bundle changed after planning')
    budget = plan['policy']['retention']
    if plan['planned_audio_bytes'] > budget['persistent_new_budget_gib'] * 2 ** 30:
        raise ValueError('Planned baseline exceeds the task storage budget')
    output.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(output.parent).free < budget['stop_free_space_gib'] * 2 ** 30 + plan['planned_audio_bytes']:
        raise OSError('Insufficient free space for retained baseline and minimum reserve')
    return plan


def _guard(plan, output, expected_extra_bytes=0):
    for item in [plan['native_binary'], *plan['source_records']]:
        checked_file(item)
    if shutil.disk_usage(output).free < plan['policy']['retention']['stop_free_space_gib'] * 2 ** 30 + expected_extra_bytes:
        raise OSError('Minimum free-space reserve reached; no prior files deleted')
    storage = Path(plan.get('capture_storage_root') or output)
    used = sum(path.stat().st_size for path in storage.rglob('*') if path.is_file())
    if used > plan['policy']['retention']['persistent_new_budget_gib'] * 2 ** 30:
        raise OSError('New-run persistent byte budget exceeded')


def _native_runner(config_path, source, manifest_path):
    return render_float32([sys.executable, '-B', NATIVE_HOST, config_path, manifest_path], source)


def _reference_runner(config_path, log_path):
    with Path(log_path).open('w') as stream:
        subprocess.run([sys.executable, '-B', REFERENCE_HOST, '_reference', config_path],
                       stdout=stream, stderr=subprocess.STDOUT, check=True, timeout=60)


def _native_manifest(raw, row, plan, source):
    expected = {'settings': row['controls'], 'plugin_sha256': plan['native_binary']['sha256'],
                'sample_rate': plan['policy']['sample_rate'], 'block_size': plan['policy']['block_size'],
                'frames': len(source), 'program': plan['policy']['program'], 'dsp_lab': plan['dsp_lab'],
                'control_application_order': plan['policy']['static_setting_order']}
    if any(raw.get(key) != value for key, value in expected.items()):
        raise ValueError('Native identity/control/timing manifest mismatch')
    if isinstance(raw.get('program'), bool) or not isinstance(raw.get('program'), int):
        raise ValueError('Native program must be an integer')
    if set(raw['readback']) != set(DEFAULTS):
        raise ValueError('Complete native physical readback required')
    physical = {}
    for name, low, high in PARAMETERS:
        value = raw['readback'][name]
        if isinstance(value.get('normalized'), bool) or isinstance(value.get('units'), bool):
            raise ValueError('Native numeric readback cannot be a boolean')
        normalized, units = float(value['normalized']), float(value['units'])
        if not np.isfinite(normalized) or not np.isfinite(units):
            raise ValueError('Nonfinite native readback')
        if abs(units - (low + normalized * (high - low))) > 1e-4:
            raise ValueError('Native physical/normalized readback disagree')
        physical[name] = units
    if raw.get('status') != 'control_state_unavailable':
        for name, low, high in PARAMETERS:
            if abs(physical[name] - row['controls'][name]) > 1e-4:
                raise ValueError('Native requested physical state differs')
        if (raw.get('reset') != 'fresh instance; controls before mains-on'
                or raw.get('host_latency_compensation') is not False or raw.get('normalization') != 'none'):
            raise ValueError('Native lifecycle policy differs')
        snapshot = raw.get('ui_snapshot', [])
        if len(snapshot) < 8:
            raise ValueError('Complete post-render native control snapshot required')
        for index, (name, low, high) in enumerate(PARAMETERS):
            item = snapshot[index]
            expected = (row['controls'][name] - low) / (high - low)
            if (item.get('index') != index or item.get('name') != name
                    or not np.isfinite(item.get('normalized', float('nan')))
                    or abs(item['normalized'] - expected) > 1e-6):
                raise ValueError('Post-render static control state changed')
    latency = raw.get('reported_latency_samples')
    if isinstance(latency, bool) or not isinstance(latency, int) or latency < 0:
        raise ValueError('Invalid reported native latency')
    return physical


def _capture(processor, row, source, input_path, root, plan, native_runner, reference_runner):
    """One physical attempt. Existing files are never overwritten or retried."""
    _guard(plan, root, source.nbytes * 3 + 65536)
    policy = plan['policy']
    case = root / processor / row['id']
    config_path = root / 'configs' / (processor + '-' + row['id'] + '.json')
    config = {'plugin': plan['native_binary']['path'] if processor == 'native' else plan['reference']['path'],
              'rate': policy['sample_rate'], 'block': policy['block_size'],
              'program': policy['program'], 'control_order': policy['static_setting_order']}
    if processor == 'native':
        case.mkdir()
        config['controls'] = row['controls']
    else:
        config.update(input=str(input_path), output=str(case), native_controls=row['controls'],
                      controls=reference_controls(row['controls']))
    write_json(config_path, config)
    host_manifest = case / ('host-manifest.json' if processor == 'native' else 'manifest.json')
    try:
        if processor == 'native':
            try:
                audio = native_runner(config_path, source, host_manifest)
            except (subprocess.CalledProcessError, ValueError):
                if not host_manifest.is_file() or read(host_manifest).get('status') != 'control_state_unavailable':
                    raise
                audio = None
            raw = read(host_manifest)
            physical = _native_manifest(raw, row, plan, source)
            if raw.get('status') != 'control_state_unavailable':
                if audio.dtype != np.float32 or audio.shape != source.shape or not np.isfinite(audio).all():
                    raise ValueError('Native output shape/finite contract differs')
                wavfile.write(case / 'output.wav', policy['sample_rate'], audio)
        else:
            reference_runner(config_path, root / 'logs' / (row['id'] + '.log'))
            raw = read(host_manifest)
            physical = raw['readback']
            shutil.move(str(host_manifest), str(case / 'host-manifest.json'))
            host_manifest = case / 'host-manifest.json'
        if raw.get('status') == 'control_state_unavailable':
            if raw.get('audio_processed') is not False or not raw.get('unavailable_controls'):
                raise ValueError('Unavailable state lacks complete no-audio evidence')
            if processor == 'reference':
                if (raw.get('settings') != config['controls']
                        or raw.get('plugin_sha256') != plan['reference']['bundle_sha256']
                        or raw.get('sample_rate') != policy['sample_rate']
                        or raw.get('block_size') != policy['block_size']
                        or raw.get('frames') != len(source)
                        or raw.get('dsp_lab') != plan['dsp_lab']
                        or set(raw.get('readback', {})) != set(config['controls'])):
                    raise ValueError('Unavailable reference state identity is incomplete')
                json.dumps(raw, allow_nan=False)
            return {'id': row['id'], 'profile': row['profile'], 'controls': row['controls'],
                    'status': 'control_state_unavailable', 'audio_retained': False,
                    'readback': physical, 'unavailable_controls': raw['unavailable_controls'],
                    'host_manifest': record(host_manifest), 'config': record(config_path)}
        output_path = case / 'output.wav'
        reread = read_float32_stereo(output_path, policy['sample_rate'])
        if reread.shape != source.shape or (processor == 'native' and reread.tobytes() != audio.tobytes()):
            raise ValueError('Independent capture WAV reread mismatch')
        if processor == 'reference':
            validate_capture_archive(host_manifest, input_path, output_path,
                plugin_path=config['plugin'], expected={
                    'sample_rate': policy['sample_rate'], 'block_size': policy['block_size'],
                    'dsp_lab': plan['dsp_lab'], 'reset': 'fresh instance, reset=False',
                    'host_latency_compensation': False, 'normalization': 'none',
                    'settings': config['controls'],
                    'control_application_order': policy['static_setting_order']},
                readback=config['controls'], numeric_atol=.05)
        manifest = {**raw, 'status': 'captured', 'settings': config['controls'], 'readback': physical,
                    'plugin_sha256': bundle_hashes(config['plugin']), 'input_sha256': sha256(input_path),
                    'output_sha256': sha256(output_path), 'frames': len(source), 'host_manifest': record(host_manifest),
                    'control_application_order': policy['static_setting_order']}
        write_json(case / 'manifest.json', manifest)
        expected = {'settings': config['controls'], 'sample_rate': policy['sample_rate'],
                    'block_size': policy['block_size'], 'dsp_lab': plan['dsp_lab'],
                    'host_latency_compensation': False, 'normalization': 'none',
                    'control_application_order': policy['static_setting_order']}
        validate_capture_archive(case / 'manifest.json', input_path, output_path,
                                 plugin_path=config['plugin'], expected=expected,
                                 readback=config['controls'], numeric_atol=1e-4 if processor == 'native' else .05)
        return {'id': row['id'], 'profile': row['profile'], 'controls': row['controls'], 'status': 'captured',
                'output': record(output_path), 'manifest': record(case / 'manifest.json'),
                'host_manifest': record(host_manifest), 'config': record(config_path),
                'reported_latency_samples': manifest['reported_latency_samples'], 'audio_retained': True}
    except BaseException as error:
        case.mkdir(parents=True, exist_ok=True)
        partial = getattr(error, 'output', None)
        if isinstance(partial, bytes) and partial:
            (case / 'accessible-partial-stdout.f32').write_bytes(partial)
        write_json(case / 'failure.json', {'type': type(error).__name__, 'message': str(error),
                   'traceback': traceback.format_exc(), 'retry': False, 'existing_workspace_preserved': True,
                   'raw_stdout_limit': plan['failed_stdout_limit']})
        raise


def _measure_twice(capture, plan, neutral_delay):
    path = checked_file(capture['output'])
    first = read_float32_stereo(path, plan['policy']['sample_rate'])
    measurement = {name: features.measure_audio(first, capture['profile'], plan['policy'], delay)
                   for name, delay in (('raw', 0), ('fixed_neutral_time', neutral_delay))}
    second = read_float32_stereo(path, plan['policy']['sample_rate'])
    recomputed = {name: features.measure_audio(second, capture['profile'], plan['policy'], delay)
                  for name, delay in (('raw', 0), ('fixed_neutral_time', neutral_delay))}
    if measurement != recomputed or first.tobytes() != second.tobytes():
        raise ValueError('Independent second WAV read/features disagree')
    checked_file(capture['output'])
    destination = path.with_name('measurements.json')
    write_json(destination, measurement)
    capture['measurement'] = record(destination)
    capture['independent_second_read_and_feature_recomputation'] = True


def capture_baseline(plan_path, plan_sha, output, authorization, *, native_runner=None, reference_runner=None):
    """Capture the full canonical baseline once, retaining all accessible artifacts.

    Runners are injectable for host-double tests only; reports label injection.
    CLI always uses the existing normal native/reference adapters. No baseline
    audio is disposable. Unavailable physical states are counted, never scored.
    """
    root = Path(output)
    plan = preflight(plan_path, plan_sha, root, authorization, 'baseline')
    injected = native_runner is not None or reference_runner is not None
    native_runner, reference_runner = native_runner or _native_runner, reference_runner or _reference_runner
    root.mkdir()
    for name in ('inputs', 'configs', 'logs', 'native', 'reference'):
        (root / name).mkdir()
    shutil.copy2(plan_path, root / 'plan.json')
    report = {'schema': 'voxshift-p100-baseline-v1', 'private': True, 'status': 'running',
              'plan_sha256': plan_sha, 'execution_backend': 'injected_host_double' if injected else 'normal_licensed_interfaces',
              'planned_sonic_outputs': plan['planned_sonic_outputs'], 'planned_calibration_silence_outputs': 10,
              'auxiliary_outputs_planned_separately': plan['planned_auxiliary_outputs_separate_driver'],
              'auxiliary_outputs_executed_by_this_driver': 0, 'captures': {'native': {}, 'reference': {}},
              'calibrations': {}, 'current_case': None, 'completed_audio_outputs': 0, 'unavailable_states': 0,
              'inputs': {}, 'rows': [], 'sonic_identity_verdict': None}
    write_json(root / 'report.json', report)
    inputs = {}
    try:
        for name, identity in plan['inputs'].items():
            natural = plan['natural_records'].get(name)
            body = read_float32_stereo(checked_file(natural), plan['policy']['sample_rate']) if natural else None
            audio, _ = features.fixture(name, plan['policy'], body)
            if hashlib.sha256(audio.astype('<f4').tobytes()).hexdigest() != identity['pcm_sha256']:
                raise ValueError('Input samples changed after planning')
            path = root / 'inputs' / (name + '.wav')
            wavfile.write(path, plan['policy']['sample_rate'], audio)
            if read_float32_stereo(path, plan['policy']['sample_rate']).tobytes() != audio.tobytes():
                raise ValueError('Independent input WAV reread differs')
            inputs[name] = audio
            report['inputs'][name] = record(path)
        for processor, cases in (('reference', plan['reference_cases']), ('native', plan['native_cases'])):
            report['calibrations'][processor] = {}
            for context in plan['policy']['impulse_contexts']:
                row = {'id': 'CAL-' + context['id'], 'profile': 'IMPULSE', 'controls': controls(context['controls'])}
                report['current_case'] = [processor, row['id']]
                captured = _capture(processor, row, inputs['IMPULSE'], Path(report['inputs']['IMPULSE']['path']),
                                    root, plan, native_runner, reference_runner)
                if captured['status'] != 'captured':
                    raise ValueError('A declared calibration state is unavailable')
                data = read_float32_stereo(captured['output']['path'], plan['policy']['sample_rate'])
                captured['impulse_peak_delay_samples_per_channel'] = [int(np.argmax(np.abs(data[:, ch]))) - 12000 for ch in range(2)]
                captured['peak_per_channel'] = np.max(np.abs(data), axis=0).astype(float).tolist()
                if context['id'] == 'neutral' and min(captured['peak_per_channel']) < 1e-6:
                    raise ValueError('Neutral impulse lacks a measurable peak')
                report['calibrations'][processor][context['id']] = captured
                report['completed_audio_outputs'] += 1
                write_json(root / 'report.json', report)
            neutral_delay = report['calibrations'][processor]['neutral']['impulse_peak_delay_samples_per_channel'][0]
            silence = {'id': 'SILENCE', 'profile': 'ZERO', 'controls': controls(plan['policy']['defaults'])}
            for row in [silence, *cases]:
                report['current_case'] = [processor, row['id']]
                captured = _capture(processor, row, inputs[row['profile']], Path(report['inputs'][row['profile']]['path']),
                                    root, plan, native_runner, reference_runner)
                if captured['status'] == 'captured':
                    _measure_twice(captured, plan, neutral_delay)
                    report['completed_audio_outputs'] += 1
                else:
                    report['unavailable_states'] += 1
                report['captures'][processor][row['id']] = captured
                write_json(root / 'report.json', report)
        for tag in plan['tags']:
            native = report['captures']['native'][tag['native_id']]
            reference = report['captures']['reference'][tag['reference_id']]
            row = copy.deepcopy(tag)
            row['status'] = 'measured' if native['status'] == reference['status'] == 'captured' else 'inconclusive_unavailable_state'
            if row['status'] == 'measured' and not tag['output_trim_analytic_only']:
                a, b = read(reference['measurement']['path']), read(native['measurement']['path'])
                row['feature_comparison'] = {view: features.compare_features(a[view], b[view], plan['policy']) for view in a}
            report['rows'].append(row)
        for item in report['inputs'].values():
            checked_file(item)
        for bank in [*report['captures'].values(), *report['calibrations'].values()]:
            for captured in bank.values():
                for key in ('output', 'manifest', 'host_manifest', 'config', 'measurement'):
                    if key in captured:
                        checked_file(captured[key])
        _guard(plan, root)
        for item in [plan['protocol'], plan['development_manifest'], plan['build'], plan['runtime'],
                     *plan['build_records'], *plan['source_records'], *plan['natural_records'].values(),
                     *read(plan['runtime']['path'])['guard_records']]:
            checked_file(item)
        if bundle_hashes(plan['reference']['path']) != plan['reference']['bundle_sha256']:
            raise ValueError('Reference bundle changed during baseline')
        report.update(status='complete_measured_baseline', current_case=None, successful_retries=0,
                      all_accessible_raw_baseline_audio_retained=True, source_runtime_inputs_unchanged=True)
        write_json(root / 'report.json', report)
        write_json(root / 'artifacts.json', {'files': bundle_hashes(root), 'index_excludes_itself': True})
        return report
    except BaseException as error:
        report.update(status='failed_unrankable_no_retry', error={'type': type(error).__name__,
                      'message': str(error), 'traceback': traceback.format_exc()},
                      failed_stdout_limit=plan['failed_stdout_limit'])
        write_json(root / 'report.json', report)
        write_json(root / 'failure.json', report)
        raise


def candidate_case_ids(plan, families=None):
    """Select predeclared families plus fixed cross-control sentinels.

    Selection uses tags/controls only, never baseline scores. Complete integrated
    evaluation passes ``families=None``. Nonzero Output cases also require their
    own zero-trim counterpart, so the analytic gain check remains possible.
    """
    if families is None:
        return [case['id'] for case in plan['native_cases']]
    families = set(families)
    known = {row['family'] for row in plan['tags']}
    if not families or not families <= known:
        raise ValueError('Unknown or empty candidate family selection')
    sentinels = {'drive-100', 'mix-0', 'mix-100', 'mode-p+0-1', 'mode-p+0-2',
                 'bypass-audible-1', 'output-+12', 'pitch-+12', 'formant-+12', 'link-p+7-1'}
    selected = {tag['native_id'] for tag in plan['tags'] if tag['family'] in families
                or (tag['profile'] == 'H125' and tag['case_id'] in sentinels)}
    selected |= {case['id'] for case in plan['native_cases'] if case['controls'] == controls(plan['policy']['defaults'])}
    by_vector = {_key([case['profile'], case['controls']]): case['id'] for case in plan['native_cases']}
    for case in plan['native_cases']:
        if case['id'] in selected and case['controls']['Output'] != 0:
            selected.add(by_vector[_key([case['profile'], {**case['controls'], 'Output': 0.}])])
    return [case['id'] for case in plan['native_cases'] if case['id'] in selected]


def evaluate_candidate(plan_path, plan_sha, baseline_root, baseline_sha, build_path,
                       build_sha, output, authorization, *, families=None,
                       retain_audio=False, native_runner=None):
    """Evaluate one source-attested native build using verified baseline references.

    This function never recaptures a reference. Successful broad-development raw
    audio is disposable only when explicitly authorized and after a second WAV
    read/feature recomputation plus archive/hash verification. All scalar/config/
    manifest evidence is copied to the persistent result first. Failures preserve
    the owned workspace by an attempted same-filesystem rename and are unrankable.
    No inaccessible stdout or hard-kill buffer is claimed retained.
    """
    root = Path(output)
    plan = preflight(plan_path, plan_sha, root, authorization, 'candidate')
    baseline_root = Path(baseline_root)
    baseline = read(checked_file({'path': str(baseline_root / 'report.json'), 'sha256': baseline_sha}))
    if baseline['status'] != 'complete_measured_baseline' or baseline['plan_sha256'] != plan_sha:
        raise ValueError('Require the exact completed baseline and original plan')
    if native_runner is None and baseline['execution_backend'] != 'normal_licensed_interfaces':
        raise ValueError('A host-double baseline cannot support a real plugin claim')
    build = read(checked_file({'path': str(build_path), 'sha256': build_sha}))
    build_records = _build_records(build)
    selected = candidate_case_ids(plan, families)
    permission = read(authorization)
    if (permission.get('candidate_build_sha256') != build_sha
            or permission.get('baseline_report_sha256') != baseline_sha
            or permission.get('selected_native_ids') != selected
            or permission.get('retain_audio') is not retain_audio):
        raise ValueError('Exact candidate/baseline/case-selection/retention authorization required')
    job_plan = copy.deepcopy(plan)
    job_plan['native_binary'], job_plan['build_records'] = build['binary'], build_records
    root.mkdir()
    (root / 'cases').mkdir()
    report = {'schema': 'voxshift-p100-candidate-evaluation-v1', 'private': True,
              'status': 'running', 'plan_sha256': plan_sha, 'baseline_report_sha256': baseline_sha,
              'build': record(build_path), 'native_binary': build['binary'], 'families': families,
              'selected_native_ids': selected, 'retain_audio': retain_audio,
              'execution_backend': 'injected_host_double' if native_runner else 'normal_native_interface',
              'current_case': None, 'rows': [], 'calibrations': {}, 'completed_audio_outputs': 0,
              'unavailable_states': 0, 'score': None, 'sonic_identity_verdict': None}
    write_json(root / 'report.json', report)
    runner = native_runner or _native_runner
    with audio_workspace() as scratch:
        capture_root = root / 'retained-captures' if retain_audio else scratch
        capture_root.mkdir(exist_ok=True)
        for name in ('native', 'configs', 'logs'):
            (capture_root / name).mkdir()
        try:
            used_inputs = []
            if not retain_audio and capture_root.stat().st_dev != root.stat().st_dev:
                raise ValueError('Disposable failure preservation requires a same-filesystem owned destination')
            for context in plan['policy']['impulse_contexts']:
                row = {'id': 'CAL-' + context['id'], 'profile': 'IMPULSE', 'controls': controls(context['controls'])}
                input_record = baseline['inputs']['IMPULSE']
                source = read_float32_stereo(checked_file(input_record), plan['policy']['sample_rate'])
                used_inputs.append(input_record)
                report['current_case'] = row['id']
                captured = _capture('native', row, source, Path(input_record['path']), capture_root,
                                    job_plan, runner, _reference_runner)
                if captured['status'] != 'captured':
                    raise ValueError('Candidate calibration state is unavailable')
                observations = []
                for _ in range(2):
                    audio = read_float32_stereo(checked_file(captured['output']), plan['policy']['sample_rate'])
                    observations.append({'impulse_peak_delay_samples_per_channel': [int(np.argmax(np.abs(audio[:, ch]))) - 12000 for ch in range(2)],
                                         'peak_per_channel': np.max(np.abs(audio), axis=0).astype(float).tolist()})
                if observations[0] != observations[1]:
                    raise ValueError('Independent calibration observation differs')
                captured.update(observations[0])
                report['calibrations'][context['id']] = captured
                report['completed_audio_outputs'] += 1
            neutral = report['calibrations']['neutral']
            if min(neutral['peak_per_channel']) < 1e-6:
                raise ValueError('Candidate neutral impulse has no measurable peak')
            delay = neutral['impulse_peak_delay_samples_per_channel'][0]
            silence = {'id': 'SILENCE', 'profile': 'ZERO', 'controls': controls(plan['policy']['defaults']), 'tags': []}
            by_id = {case['id']: case for case in plan['native_cases']}
            for row in [silence, *[by_id[name] for name in selected]]:
                report['current_case'] = row['id']
                source_record = baseline['inputs'][row['profile']]
                source = read_float32_stereo(checked_file(source_record), plan['policy']['sample_rate'])
                used_inputs.append(source_record)
                captured = _capture('native', row, source, Path(source_record['path']), capture_root,
                                    job_plan, runner, _reference_runner)
                result = {'id': row['id'], 'profile': row['profile'], 'controls': row['controls'],
                          'status': captured['status'], 'audio_retained': retain_audio and captured['status'] == 'captured',
                          'reference_comparisons': [], 'capture': captured}
                if captured['status'] == 'captured':
                    _measure_twice(captured, job_plan, delay)
                    result['measurements'] = read(captured['measurement']['path'])
                    report['completed_audio_outputs'] += 1
                    if row['id'] != 'SILENCE':
                        aliases = [tag for tag in plan['tags'] if tag['native_id'] == row['id']]
                        for reference_id in sorted({tag['reference_id'] for tag in aliases if not tag['output_trim_analytic_only']}):
                            archive = baseline['captures']['reference'][reference_id]
                            if archive['status'] != 'captured':
                                result['reference_comparisons'].append({'reference_id': reference_id, 'status': 'inconclusive_unavailable_state'})
                                continue
                            source_path = Path(source_record['path'])
                            ref_controls = reference_controls({**row['controls'], 'Output': 0.})
                            validate_capture_archive(checked_file(archive['manifest']), source_path,
                                checked_file(archive['output']), plugin_path=plan['reference']['path'],
                                expected={'settings': ref_controls, 'sample_rate': plan['policy']['sample_rate'],
                                          'block_size': plan['policy']['block_size'], 'dsp_lab': plan['dsp_lab'],
                                          'control_application_order': plan['policy']['static_setting_order'],
                                          'reset': 'fresh instance, reset=False', 'normalization': 'none',
                                          'host_latency_compensation': False}, readback=ref_controls, numeric_atol=.05)
                            original = read(checked_file(archive['measurement']))
                            comparison = {view: features.compare_features(original[view], result['measurements'][view], plan['policy']) for view in original}
                            result['reference_comparisons'].append({'reference_id': reference_id, 'status': 'measured', 'features': comparison})
                else:
                    report['unavailable_states'] += 1
                # Permanent scalars exist before the shared scratch owner can clean.
                captured['persistent_metadata'] = {}
                for key in ('config', 'host_manifest', 'manifest', 'measurement'):
                    if key in captured:
                        destination = root / 'cases' / (row['id'] + '-' + key + '.json')
                        shutil.copy2(checked_file(captured[key]), destination)
                        captured['persistent_metadata'][key] = record(destination)
                write_json(root / 'cases' / (row['id'] + '.json'), result)
                report['rows'].append({'id': row['id'], 'profile': row['profile'], 'status': result['status'],
                                       'result': record(root / 'cases' / (row['id'] + '.json'))})
                write_json(root / 'report.json', report)
            for item in [*build_records, *plan['source_records'], *used_inputs,
                         *read(plan['runtime']['path'])['guard_records']]:
                checked_file(item)
            checked_file({'path': str(baseline_root / 'report.json'), 'sha256': baseline_sha})
            if bundle_hashes(plan['reference']['path']) != plan['reference']['bundle_sha256']:
                raise ValueError('Reference bundle changed during candidate evaluation')
            for captured in report['calibrations'].values():
                for key in ('config', 'host_manifest', 'manifest'):
                    old = Path(captured[key]['path'])
                    destination = root / 'cases' / (captured['id'] + '-' + old.name)
                    shutil.copy2(checked_file(captured[key]), destination)
                    captured[key + '_persistent_copy'] = record(destination)
                captured['audio_retained'] = retain_audio
                checked_file(captured['output'])
            report.update(status='measured_pending_workspace_cleanup', current_case=None, successful_retries=0,
                          all_successful_sonic_outputs_independently_read_and_recomputed=True)
            write_json(root / 'report.json', report)
        except BaseException as error:
            report.update(status='failed_unrankable_no_retry', error={'type': type(error).__name__, 'message': str(error),
                          'traceback': traceback.format_exc()}, failed_stdout_limit=plan['failed_stdout_limit'])
            if not retain_audio:
                try:
                    destination = root / 'failed-audio-workspace'
                    shutil.move(str(scratch), str(destination))
                    report['failed_workspace_preservation'] = {'status': 'moved_owned_workspace', 'path': str(destination)}
                except BaseException as preservation:
                    report['failed_workspace_preservation'] = {'status': 'failed_shared_cleanup_may_remove_remaining_scratch',
                        'error_type': type(preservation).__name__, 'message': str(preservation)}
            write_json(root / 'report.json', report)
            write_json(root / 'failure.json', report)
            raise
    report.update(status='complete_measured_candidate',
                  broad_success_audio_disposed=not retain_audio and not scratch.exists())
    if not retain_audio and not report['broad_success_audio_disposed']:
        raise OSError('Shared development workspace cleanup did not complete')
    write_json(root / 'report.json', report)
    return report


def public_summary(report):
    """Export an explicit anonymous scalar whitelist, never raw input identities."""
    return {'schema': 'voxshift-p100-public-baseline-summary-v1',
            **{key: report[key] for key in ('status', 'execution_backend', 'planned_sonic_outputs',
               'planned_calibration_silence_outputs', 'completed_audio_outputs', 'unavailable_states',
               'auxiliary_outputs_planned_separately', 'auxiliary_outputs_executed_by_this_driver')},
            'rows': [{key: row[key] for key in ('id', 'case_id', 'family', 'profile', 'controls',
                      'reference_ranking_weight', 'output_trim_analytic_only', 'status', 'feature_comparison') if key in row}
                     for row in report['rows']],
            'sonic_identity_verdict': None,
            'scope': 'Signal/reference feature observations; all analyzer ambiguity and unavailable states remain explicit.'}


def public_candidate_summary(report):
    """Export candidate numeric observations without input identities or paths."""
    rows = []
    for reference in report['rows']:
        result = read(checked_file(reference['result']))
        rows.append({key: result[key] for key in ('id', 'profile', 'controls', 'status',
                     'audio_retained', 'measurements', 'reference_comparisons') if key in result})
    return {'schema': 'voxshift-p100-public-candidate-summary-v1',
            **{key: report[key] for key in ('status', 'families', 'execution_backend',
               'completed_audio_outputs', 'unavailable_states', 'retain_audio')},
            'native_binary_sha256': report['native_binary']['sha256'], 'rows': rows,
            'calibrations': {name: {key: value[key] for key in ('reported_latency_samples',
                'impulse_peak_delay_samples_per_channel', 'peak_per_channel', 'audio_retained') if key in value}
                for name, value in report['calibrations'].items()},
            'broad_success_audio_disposed': report.get('broad_success_audio_disposed', False),
            'sonic_identity_verdict': None,
            'scope': 'Anonymous signal/features only. Root applies the prospectively declared family-level interpretation; no sonic-equivalence or complete functional pass is inferred.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    plan = commands.add_parser('plan')
    for name in ('protocol', 'development', 'build', 'runtime', 'reference', 'output'):
        plan.add_argument('--' + name, type=Path, required=True)
    plan.add_argument('--storage-root', type=Path, help='shared root of all new capture jobs for cumulative budget accounting')
    capture = commands.add_parser('baseline')
    for name in ('plan', 'output', 'authorization'):
        capture.add_argument('--' + name, type=Path, required=True)
    capture.add_argument('--plan-sha', required=True)
    candidate = commands.add_parser('candidate')
    for name in ('plan', 'baseline', 'build', 'output', 'authorization'):
        candidate.add_argument('--' + name, type=Path, required=True)
    for name in ('plan-sha', 'baseline-sha', 'build-sha'):
        candidate.add_argument('--' + name, required=True)
    candidate.add_argument('--families', help='comma-separated predeclared families; omitted for full matrix')
    candidate.add_argument('--retain-audio', action='store_true')
    args = parser.parse_args()
    if args.command == 'plan':
        if args.output.exists() or args.output.is_symlink():
            raise FileExistsError('Local plan must be new')
        result = make_plan(args.protocol, args.development, args.build, args.runtime, args.reference, args.storage_root)
        write_json(args.output, result)
        print(json.dumps({'private_local_plan': str(args.output), 'sha256': sha256(args.output),
                          'native_sonic': len(result['native_cases']), 'reference_sonic': len(result['reference_cases']),
                          'planned_audio_bytes': result['planned_audio_bytes'], 'host_loads': 0}))
    elif args.command == 'baseline':
        result = capture_baseline(args.plan, args.plan_sha, args.output, args.authorization)
        print(json.dumps({'status': result['status'], 'completed_audio_outputs': result['completed_audio_outputs'],
                          'unavailable_states': result['unavailable_states']}))
    else:
        result = evaluate_candidate(args.plan, args.plan_sha, args.baseline, args.baseline_sha,
            args.build, args.build_sha, args.output, args.authorization,
            families=args.families.split(',') if args.families else None,
            retain_audio=args.retain_audio)
        print(json.dumps({'status': result['status'], 'completed_audio_outputs': result['completed_audio_outputs'],
                          'unavailable_states': result['unavailable_states'], 'retain_audio': result['retain_audio']}))


if __name__ == '__main__':
    main()
