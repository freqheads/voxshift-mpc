"""VoxShift interleave30 source/artifact roles and unchanged admission policy.

This is a consumer policy adapter to the retained29/25 recipes and DSP Lab.
The original minimal freeze is immutable; this stage has its own source freeze.
"""
from pathlib import Path
import json
import math
import sys
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain

OUT = Path(__file__).resolve().parent
PIN = '8a2b8359943843c3a99485769f4d340724faedc1'
STUDY = 'current14_full27_selector4_to5_deferred8_startup1'
MANIFEST = OUT / 'execution-manifest30.json'
READY = OUT / 'execution-binding30.json'


def ident(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def match(row):
    if ident(row['path']) != {key: row[key] for key in ('path', 'sha256')}:
        raise ValueError('Bound30 source/artifact changed: ' + row['path'])


def source_map(path):
    return {p.name: sha256(p) for p in sorted(Path(path).iterdir()) if p.is_file()}


def bound():
    b = json.loads((OUT / 'source-binding30.json').read_text())
    m = json.loads(MANIFEST.read_text())
    package = toolchain()
    if package != b['dsp_lab'] or package.get('source_commit') != PIN or package.get('editable_install'):
        raise ValueError('Fresh noneditable immutable published30 interpreter required')
    if m['preparation_manifest'] != ident(OUT / 'preparation-manifest30.json') or m['source_binding'] != ident(OUT / 'source-binding30.json'):
        raise ValueError('Original immutable minimal preparation changed')
    for name, digest in json.loads((OUT / 'preparation-manifest30.json').read_text())['files'].items():
        if sha256(OUT / name) != digest:
            raise ValueError('Frozen minimal source changed: ' + name)
    for name, digest in m['files'].items():
        if sha256(OUT / name) != digest:
            raise ValueError('Frozen execution source changed: ' + name)
    if get_include().resolve() != Path(b['installed_include']).resolve() or source_map(get_include() / 'dsp_lab') != b['shared_headers'] or len(b['shared_headers']) != 59:
        raise ValueError('Actual installed59-header closure changed')
    for role, root in b['source_roots'].items():
        if source_map(root) != b['source_files'][role] or len(b['source_files'][role]) != 14:
            raise ValueError('Frozen source14 changed: ' + role)
    for name, target in b['sdk_source_links'].items():
        if (OUT / name).resolve(strict=True) != Path(target).resolve(strict=True):
            raise ValueError('Frozen SDK source link changed: ' + name)
    for row in (*b['external_source_files'].values(), *b['compiler_files'].values(), *m['external_sources'].values()):
        match(row)
    if source_map(Path(m['previous29_include']) / 'dsp_lab') != m['previous29_shared_headers']:
        raise ValueError('Retained published29 reference header closure changed')
    for row in m['build_receipts'].values():
        match(row)
    for path, digest in m['compiled_dependencies']['files'].items():
        if sha256(Path(path)) != digest:
            raise ValueError('Actual compiled dependency changed: ' + path)
    for row in m['compiled_dependencies']['depfiles'].values():
        match(row)
    full4 = b['definitions']['timing_reference']
    if len(full4) != 27 or full4['VOXSHIFT_RESEARCH_PITCH_BACKEND'] != 4 or full4['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP'] != 1 or b['definitions']['candidate'] != dict(full4, VOXSHIFT_RESEARCH_PITCH_BACKEND=5):
        raise ValueError('Current full27 may differ only by selector4-to5')
    return b, package


def build_artifacts():
    b, package = bound()
    manifest = json.loads(MANIFEST.read_text())
    build = json.loads((OUT / 'build30.json').read_text())
    if build.get('schema') != 'voxshift-interleave30-sdk-build-v1' or build.get('status') != 'built-standard-sdk-no-audio-no-timing' or build['dsp_lab'] != package or build['source_binding'] != ident(OUT / 'source-binding30.json') or build['preparation_manifest'] != ident(OUT / 'preparation-manifest30.json') or set(build['projects']) != {'quality_reference', 'timing_reference', 'candidate'}:
        raise ValueError('Finalized matching three-role SDK build required')
    for role, row in build['projects'].items():
        source = b['roles'][role]['source']
        if row['returncode'] != 0 or row['source14'] != b['source_files'][source] or source_map(Path(row['path']) / 'src') != row['source14'] or row['definitions'] != b['definitions'][role] or len(row['binaries']) != 2:
            raise ValueError('Built source14/definitions/exit differs: ' + role)
        match(row['build_log'])
        for path, digest in row['binaries'].items():
            if sha256(Path(row['path']) / path) != digest:
                raise ValueError('Actual built SDK library changed')
    for key, expected in (('probe-production', ('probe', 'production', {'probe-native', 'probe-arm64'})), ('witness-production', ('witness', 'production', {'timing_reference-native', 'timing_reference-arm64', 'candidate-native', 'candidate-arm64'})), ('witness-off', ('witness', 'off', {'timing_reference-native', 'timing_reference-arm64', 'candidate-native', 'candidate-arm64'}))):
        data = json.loads(Path(manifest['build_receipts'][key]['path']).read_text())
        kind, contraction, names = expected
        if data.get('schema') != 'voxshift-interleave30-probe-witness-build-v1' or data.get('status') != 'built-not-executed' or (data['kind'], data['contraction']) != (kind, contraction) or data['dsp_lab'] != package or data['source_binding'] != ident(OUT / 'source-binding30.json') or data['sdk_build'] != ident(OUT / 'build30.json') or set(data['builds']) != names:
            raise ValueError('Finalized matching probe/witness builds required')
        match(data['source'])
        for row in data['builds'].values():
            if row['returncode'] != 0:
                raise ValueError('Actual probe/witness compile exit failed')
            match(row['binary'])
    for key, row in manifest['build_process_observations'].items():
        match(row)
        observed = json.loads(Path(row['path']).read_text())
        if observed.get('schema') != 'voxshift-interleave30-root-tool-exit-observation-v1' or observed.get('actual_external_tool_exit_zero') is not True or observed['tool'] != 'exec_command' or observed['tool_result']['exit_code'] != 0 or observed['source_manifest'] != ident(OUT / 'preparation-manifest30.json') or observed['artifact'] != manifest['build_receipts'][key]:
            raise ValueError('Truthful finalized root build tool-exit observation required')
        match(observed['script']); match(observed['tool_output_transcription'])
    return build


def ready():
    b, package = bound()
    row = json.loads(READY.read_text())
    if row.get('schema') != 'voxshift-interleave30-execution-binding-v1' or row.get('study') != STUDY or row.get('execution_manifest') != ident(MANIFEST) or row.get('preparation_manifest') != ident(OUT / 'preparation-manifest30.json') or row.get('source_binding') != ident(OUT / 'source-binding30.json') or row.get('dsp_lab') != package:
        raise ValueError('Reviewed exact-source30 execution binding required')
    manifest = json.loads(MANIFEST.read_text())
    if row['build_receipts'] != manifest['build_receipts'] or row['build_process_observations'] != manifest['build_process_observations'] or row['remote_adapter'] != manifest['external_sources']['remote_adapter'] or row['transport_sdk_snapshot'] != str(Path(b['sdk_snapshot']).parent):
        raise ValueError('Bound execution role/build/transport identity changed')
    return row


def process(stage):
    ready()
    path = OUT / ('process-' + stage + '30.json')
    row = json.loads(path.read_text())
    if row.get('schema') != 'voxshift-interleave30-process-exit-v1' or row.get('study') != STUDY or row.get('stage') != stage or row.get('returncode') != 0 or row.get('execution_binding') != ident(READY) or row.get('finalized_after_run_case_cleanup') is not True:
        raise ValueError('Finalized actual run_case exit-zero required: ' + stage)
    if not isinstance(row.get('started_unix'), (int, float)) or not isinstance(row.get('ended_unix'), (int, float)) or row['ended_unix'] < row['started_unix'] or row.get('actual_completed_process_args') != row.get('argv'):
        raise ValueError('Actual parent process argv/lifetime missing: ' + stage)
    match(row['log']); match(row['artifact'])
    return row


def check_engine(value, selector, target):
    expected = (selector, selector, 2, 1, 1, 1, 7, int(selector == 5), int(selector == 5))
    actual = tuple(value.get(k) for k in ('selector', 'requested', 'compiled', 'storage', 'update', 'startup', 'maximum_pending', 'replay_requested', 'replay_compiled'))
    if target not in ('native', 'device') or value.get('schema') != 'voxshift30-actual-engine-witness-v1' or value.get('passed') is not True or actual != expected:
        raise ValueError('Actual selected tracker/replay traits differ')
    if value['rate'] != 44100 or value['frames'] != 11025 or value['latency_samples'] != 0 or value['finite_output'] is not True or any(value[k] <= 0 for k in ('pitch_updates', 'model_updates', 'target_updates')):
        raise ValueError('Actual processed engine witness failed')
    if any(value[k] != 0 for k in ('tick_allocations', 'tick_frees', 'reset_allocations', 'reset_frees', 'model_failures', 'filter_failures', 'future_reads', 'stale_reads')):
        raise ValueError('Actual processing/reset/allocation/model witness failed')
    if not all(math.isfinite(value[k]) for k in ('model_gain_l', 'model_gain_r')) or value.get('forced_allocation_control'):
        raise ValueError('Actual model gain or positive allocation control invalid')


def witness_receipt(target, authorization=None):
    name = 'native-witness' if target == 'native' else 'arm-witness'
    path = OUT / (name + '30.json')
    row = json.loads(path.read_text())
    parent = process(name)
    binding, package = bound()
    expected_argv = [sys.executable, str(OUT / 'run_witness30.py'), '--target', target]
    if authorization is not None:
        expected_argv += ['--root-authorization', authorization['path']]
    if row.get('schema') != 'voxshift-interleave30-actual-member-witness-v1' or row.get('status') != 'passed_actual_source_bound_member_witness' or row.get('passed') is not True or row.get('target') != target or row.get('execution_binding') != ident(READY) or parent['artifact'] != ident(path) or parent['argv'] != expected_argv or row.get('authorization') != authorization or row.get('cleanup_passed') is not True or row.get('finalized_after_cleanup') is not True or row.get('dsp_lab') != package or row.get('source_binding') != ident(OUT / 'source-binding30.json') or row.get('sdk_build') != ident(OUT / 'build30.json') or row.get('witness_source') != ident(OUT / 'fixtures/engine30.cpp') or row.get('runner') != ident(OUT / 'run_witness30.py'):
        raise ValueError('Completed actual source-bound member witness required')
    if target == 'device' and row.get('architecture') != 'aarch64':
        raise ValueError('Actual ARM member witness required')
    if set(row['runs']) != {c + '-' + str(s) for c in ('production', 'off') for s in (4, 5)} or set(row['comparisons']) != {'production', 'off'}:
        raise ValueError('Complete production/off four-process member cohort required')
    for key, run in row['runs'].items():
        if run['returncode'] != 0 or run['output_bytes'] != 11025 * 2 * 4:
            raise ValueError('Actual complete witness child exit-zero required')
        check_engine(run['functional'], int(key.rsplit('-', 1)[1]), target)
        contraction, selector = key.rsplit('-', 1)
        build_path = OUT / ('witness-build30-' + contraction + '.json')
        build = json.loads(build_path.read_text())
        build_key = ('timing_reference' if selector == '4' else 'candidate') + ('-native' if target == 'native' else '-arm64')
        if row['builds'][contraction] != ident(build_path) or run['binary'] != build['builds'][build_key]['binary'] or run.get('build_key') != build_key:
            raise ValueError('Actual member process target/build role differs')
        if target == 'native' and (run.get('argv') != [run['binary']['path']] or run.get('actual_argv') != run['argv']):
            raise ValueError('Actual native witness CompletedProcess argv differs')
    for comparison in row['comparisons'].values():
        if not all(comparison.get(k) is True for k in ('array_equal', 'full_output_bytes_exact', 'finite_stereo_shape', 'layout_exact', 'passed')):
            raise ValueError('Actual complete witness streams/layout differ')
    return ident(path)


def arm_authorization(identity):
    match(identity)
    auth = json.loads(Path(identity['path']).read_text())
    if auth.get('schema') != 'voxshift-interleave30-root-arm-research-execution-v1' or auth.get('approved') is not True or auth.get('execution_binding') != ident(READY) or auth.get('source_manifest') != ident(MANIFEST):
        raise ValueError('Separate exact root ARM authorization required')
    match(auth['native_admission'])
    admission = json.loads(Path(auth['native_admission']['path']).read_text())
    parent = process('native-preflights')
    if admission.get('schema') != 'voxshift-interleave30-admission-v1' or admission.get('study') != STUDY or admission.get('target') != 'native' or admission.get('full80_quality_pitch_bridge_gate_pass') is not True or admission.get('complete_ARM_callback_gate_pass') is not False or admission.get('source_process') != ident(OUT / 'process-native-preflights30.json') or admission.get('summary') != parent['artifact']:
        raise ValueError('Finalized fresh native80 admission required before ARM')
    match(admission['summary']); witness_receipt('native')
    folder = Path(admission['summary']['path']).parent
    if parent['evidence_files'] != {str(p.relative_to(folder)): sha256(p) for p in sorted(folder.rglob('*.json')) if p.is_file()}:
        raise ValueError('Finalized native raw evidence set changed before ARM authorization')
    return auth


def arm_witness_receipt(authorization):
    arm_authorization(authorization)
    return witness_receipt('device', authorization)


def functional_receipt():
    parent = process('functional')
    path = OUT / 'source-functional30.json'
    row = json.loads(path.read_text())
    names = {c + '-' + b for c in ('production', 'off') for b in ('previous29-to-current4', 'current4-to-candidate5')}
    if parent['artifact'] != ident(path) or parent['argv'] != [sys.executable, str(OUT / 'source_functional30.py')] or row.get('schema') != 'voxshift-interleave30-routing-functional-v1' or row.get('study') != STUDY or row.get('status') != 'passed_complete_production_off_stream_bridges' or row.get('passed') is not True or row.get('execution_binding') != ident(READY) or row.get('sdk_build') != ident(OUT / 'build30.json') or set(row['comparisons']) != names:
        raise ValueError('Actual complete old29/current4/current5 source stream bridges required')
    for item in row['comparisons'].values():
        if item.get('passed') is not True or item.get('all_compile_and_run_exits_zero') is not True or item.get('helper_workspace_closed') is not True or item['comparison'].get('equal') is not True or len(item['comparison']['variants']) != 2:
            raise ValueError('Exact complete routing comparison failed')
        if not all(v['functional'].get('passed') is True and v.get('actual_compile_exit_zero_via_check_true') is True and v.get('actual_run_exit_zero_via_check_true') is True for v in item['comparison']['variants']):
            raise ValueError('Every actual routing child exit/assertion must pass')
    return ident(path)
