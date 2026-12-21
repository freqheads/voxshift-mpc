"""F400 own VoxShift VST2 semantics only; shared DSP Lab transport/provenance."""
from __future__ import annotations

import argparse
import base64
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import traceback

import numpy as np
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.signals import normal_noise
from dsp_lab.workspace import run_case

ROOT = Path('/private/tmp/voxshift-formant-400')
sys.path.insert(0, str(ROOT / 'comparison'))
from candidate_host import DEFAULTS, PARAMETERS

SPEC = importlib.util.spec_from_file_location('own_voxshift_concept', ROOT/'mpc-skin/tests/test_concept_ui.py')
OWN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(OWN)

RATE, BLOCK, FRAMES = 48000, 128, 12288
NAMES = list(DEFAULTS) + ['Output Meter L', 'Output Meter R', 'Preset']
UNITS = ['dB', 'st', 'st', '', '', '%', '%', '', '', '', '']
IDS = ['output', 'pitch', 'formant', 'link', 'mode', 'drive', 'mix', 'bypass', 'meter_left', 'meter_right', 'preset']
INVALID = [('nan', float('nan')), ('+inf', float('inf')), ('-inf', -float('inf')), ('minus_one', -1.), ('two', 2.)]
STRUCTURAL = ['empty', 'short_header', 'bad_magic', 'missing_first_id',
              'truncated_first_identifier', 'truncated_first_plain',
              'truncated_first_normalized', 'truncated_after_first_record',
              'truncated_after_second_record', 'truncated_final_record',
              'missing_extra_length', 'truncated_extra_payload',
              'extra_length_exceeds_data', 'unknown_version_99',
              'oversized_parameter_count']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def source():
    return normal_noise(.1, (FRAMES, 2), seed=89).astype('float32')


def scalar(value):
    value = float(value)
    kind = 'finite' if np.isfinite(value) else ('nan' if np.isnan(value) else ('+inf' if value > 0 else '-inf'))
    return {'value': value if np.isfinite(value) else None, 'kind': kind,
            'float32_le_hex': struct.pack('<f', value).hex()}


def reads(effect):
    return [float(effect.contents.getParameter(effect, i)) for i in range(effect.contents.numParams)]


def read_records(effect):
    return [scalar(x) for x in reads(effect)]


def finite_reads(records):
    return all(x['kind'] == 'finite' for x in records)


def audio(values):
    finite = np.isfinite(values)
    where = np.argwhere(~finite)
    return {'frames': len(values), 'sha256': digest(values.astype('<f4').tobytes()),
            'finite': bool(finite.all()), 'nonfinite_samples': int((~finite).sum()),
            'nan_samples': int(np.isnan(values).sum()),
            'positive_inf_samples': int(np.isposinf(values).sum()),
            'negative_inf_samples': int(np.isneginf(values).sum()),
            'nonfinite_by_channel': (~finite).sum(axis=0).tolist(),
            'first_nonfinite_frame_channel': where[0].tolist() if len(where) else None,
            'peak_of_finite_samples': float(np.max(np.abs(values[finite]))) if finite.any() else None}


def text(dispatch, opcode, index):
    buffer = C.create_string_buffer(128)
    dispatch(opcode, index=index, ptr=buffer)
    return buffer.value.decode()


def parse_chunk(data):
    assert data[:4] == b'MPCP'
    version, count = struct.unpack_from('<II', data, 4)
    assert version == 2
    records, pos = [], 12
    for _ in range(count):
        start = pos
        size = data[pos]
        identifier = data[pos+1:pos+1+size].decode()
        plain, norm = pos + 1 + size, pos + 5 + size
        pos = norm + 4
        records.append({'id': identifier, 'start': start, 'plain': plain, 'norm': norm, 'end': pos})
    return records, pos


def v1(data):
    records, end = parse_chunk(data)
    return b'MPCP' + struct.pack('<II', 1, len(records)) + b''.join(
        data[r['start']:r['norm']] for r in records) + data[end:]


def edited(effect, dispatch):
    dispatch(2, value=1)
    effect.contents.setParameter(effect, 1, .67231)
    effect.contents.setParameter(effect, 0, .31234)
    return OWN.chunk(dispatch)


def malformed(data, name):
    records, end = parse_chunk(data)
    cases = {'empty': b'', 'short_header': data[:11],
             'bad_magic': b'BAD!' + data[4:], 'missing_first_id': data[:12],
             'truncated_first_identifier': data[:15],
             'truncated_first_plain': data[:records[0]['plain']+2],
             'truncated_first_normalized': data[:records[0]['norm']+2],
             'truncated_after_first_record': data[:records[0]['end']],
             'truncated_after_second_record': data[:records[1]['end']],
             'truncated_final_record': data[:records[-1]['norm']+2],
             'missing_extra_length': data[:end],
             'truncated_extra_payload': data[:-1],
             'extra_length_exceeds_data': data[:end] + struct.pack('<I', 100) + data[end+4:],
             'unknown_version_99': data[:4] + struct.pack('<I', 99) + data[8:],
             'oversized_parameter_count': data[:8] + struct.pack('<I', len(records)+1) + data[12:]}
    if name.startswith('nan_state_'):
        index = int(name.removeprefix('nan_state_'))
        altered = bytearray(data)
        for key in ('plain', 'norm'):
            struct.pack_into('<f', altered, records[index][key], float('nan'))
        return bytes(altered)
    return cases[name]


def functional(binary):
    result = {}
    fixture = json.loads((ROOT/'tests/fixtures/voxshift-0.1.0-state.json').read_text())
    with OWN.loaded(binary, RATE, BLOCK) as (effect, dispatch, _, __):
        native = effect.contents
        result['abi'] = {key: int(getattr(native, key)) for key in
                         ['magic', 'uniqueID', 'version', 'numInputs', 'numOutputs',
                          'numParams', 'numPrograms', 'flags', 'initialDelay']}
        result['parameters'] = [{'index': i, 'name': text(dispatch, 8, i),
                                'unit': text(dispatch, 6, i), 'display': text(dispatch, 7, i),
                                'automatable': int(dispatch(26, index=i)),
                                'default_readback': scalar(native.getParameter(effect, i))}
                               for i in range(native.numParams)]
        result['finite_controls'] = []
        for i in range(8):
            for requested in [0., .12345, .5, 1.]:
                native.setParameter(effect, i, requested)
                actual = float(native.getParameter(effect, i))
                result['finite_controls'].append({'parameter': i, 'requested': requested,
                                                 'actual': scalar(actual),
                                                 'pass': bool(np.isfinite(actual) and abs(actual-requested) <= 1e-6)})
        result['preset_routes'] = []
        for route in ('parameter10', 'dispatcher2'):
            for index, values in enumerate(OWN.PROGRAMS):
                if route == 'parameter10':
                    native.setParameter(effect, 10, index/6)
                else:
                    dispatch(2, value=index)
                expected = [(x-lo)/(hi-lo) for x, (lo, hi) in zip(values, OWN.RANGES)]
                error = float(np.max(np.abs(np.array(reads(effect)[:8])-expected)))
                program, selector = int(dispatch(3)), float(native.getParameter(effect, 10))
                result['preset_routes'].append({'route': route, 'index': index, 'actual_program': program,
                                                'selector': scalar(selector), 'max_control_error': error,
                                                'pass': program == index and abs(selector-index/6) <= 1e-6 and error <= 1e-6})
        state = edited(effect, dispatch)
        expected = reads(effect)
        dispatch(2, value=5)
        rc = OWN.restore(dispatch, state)
        OWN.process(effect, np.zeros((256, 2), dtype='float32'), BLOCK)
        result['state_roundtrip'] = {'restore_return': int(rc), 'bytes': len(state), 'sha256': digest(state),
                                     'readback_exact': reads(effect) == expected,
                                     'bytes_exact': OWN.chunk(dispatch) == state, 'program': int(dispatch(3))}
        # Pollute DSP, then restore the saved controls; no settling is discarded.
        OWN.process(effect, source(), BLOCK)
        OWN.restore(dispatch, state)
        polluted_restored = OWN.process(effect, source(), BLOCK)
    with OWN.loaded(binary, RATE, BLOCK) as (effect, dispatch, _, __):
        rc = OWN.restore(dispatch, state)
        fresh_restored = OWN.process(effect, source(), BLOCK)
        result['restore_resets_dsp'] = {'outputs_byte_exact': polluted_restored.tobytes() == fresh_restored.tobytes(),
                                      'contaminated_restore': audio(polluted_restored), 'fresh_restore': audio(fresh_restored)}
    with OWN.loaded(binary, RATE, BLOCK) as (effect, dispatch, _, __):
        rc = OWN.restore(dispatch, state)
        OWN.process(effect, np.zeros((256, 2), dtype='float32'), BLOCK)
        result['cross_instance_state'] = {'restore_return': int(rc), 'readback_exact': reads(effect) == expected,
                                         'bytes_exact': OWN.chunk(dispatch) == state, 'program': int(dispatch(3))}
    result['legacy_restore'] = []
    legacy = base64.b64decode(fixture['chunk_base64'])
    for version, data in [('v2_fixture', legacy), ('v1_equivalent', v1(legacy))]:
        with OWN.loaded(binary, RATE, BLOCK) as (effect, dispatch, _, __):
            rc = OWN.restore(dispatch, data)
            out = OWN.process(effect, np.zeros((256, 2), dtype='float32'), BLOCK)
            error = float(np.max(np.abs(np.array(reads(effect)[:8])-fixture['normalized'])))
            result['legacy_restore'].append({'case': version, 'restore_return': int(rc), 'payload_sha256': digest(data),
                                             'max_control_error': error, 'audio': audio(out),
                                             'pass': rc == 1 and error <= 1e-6 and bool(np.isfinite(out).all())})
    a = result['abi']
    result['checks'] = {
        'abi': a['magic'] == 0x56737450 and a['uniqueID'] == 0x467A6852 and
               (a['numInputs'], a['numOutputs'], a['numParams'], a['numPrograms']) == (2, 2, 11, 7) and a['flags'] & 48 == 48,
        'parameter_names_order_units': [(x['name'], x['unit']) for x in result['parameters']] == list(zip(NAMES, UNITS)),
        'automation_flags': [x['automatable'] for x in result['parameters']] == [1]*8+[0]*3,
        'finite_controls': all(x['pass'] for x in result['finite_controls']),
        'preset_routes': all(x['pass'] for x in result['preset_routes']),
        'edited_state_byte_exact': result['state_roundtrip']['restore_return'] == 1 and result['state_roundtrip']['program'] == 1 and
                                   result['state_roundtrip']['readback_exact'] and result['state_roundtrip']['bytes_exact'],
        'cross_instance_state': result['cross_instance_state']['restore_return'] == 1 and result['cross_instance_state']['program'] == 1 and
                                result['cross_instance_state']['readback_exact'] and result['cross_instance_state']['bytes_exact'],
        'restore_resets_dsp': result['restore_resets_dsp']['outputs_byte_exact'] and result['restore_resets_dsp']['fresh_restore']['finite'],
        'legacy_restore': all(x['pass'] for x in result['legacy_restore'])}
    result['pass'] = all(result['checks'].values())
    return result


def invalid_control(binary, index, label):
    value = dict(INVALID)[label]
    with OWN.loaded(binary, RATE, BLOCK) as (effect, dispatch, _, __):
        baseline = OWN.chunk(dispatch)
        effect.contents.setParameter(effect, index, value)
        before = read_records(effect)
        out = OWN.process(effect, source(), BLOCK)
        after = read_records(effect)
        tail = OWN.process(effect, np.zeros((4096, 2), dtype='float32'), BLOCK)
        after_tail = read_records(effect)
        dispatch(2, value=0)
        correction = OWN.process(effect, source(), BLOCK)
        corrected_reads = read_records(effect)
        rc = OWN.restore(dispatch, baseline)
        restored = OWN.process(effect, source(), BLOCK)
        result = {'parameter': index, 'name': NAMES[index], 'input': label, 'requested': scalar(value),
                  'readbacks_before_audio': before, 'readbacks_after_audio': after,
                  'readbacks_after_tail': after_tail, 'audio': audio(out), 'tail': audio(tail),
                  'correction_to_program0': {'audio': audio(correction), 'readbacks': corrected_reads},
                  'explicit_state_recovery': {'restore_return': int(rc), 'audio': audio(restored), 'readbacks': read_records(effect)}}
    expected_clamp = None if label == 'nan' else (0. if value < 0 else 1.)
    result['expected_clamped_readback'] = expected_clamp
    result['clamped_readback_pass'] = expected_clamp is None or (before[index]['kind'] == 'finite' and abs(before[index]['value']-expected_clamp) <= 1e-6)
    result['pass'] = finite_reads(before) and finite_reads(after) and finite_reads(after_tail) and result['audio']['finite'] and result['tail']['finite'] and result['clamped_readback_pass']
    result['failure_signature'] = {'nonfinite_before': [i for i, x in enumerate(before) if x['kind'] != 'finite'],
                                   'nonfinite_after': [i for i, x in enumerate(after) if x['kind'] != 'finite'],
                                   'nonfinite_after_tail': [i for i, x in enumerate(after_tail) if x['kind'] != 'finite'],
                                   'audio_finite': result['audio']['finite'], 'tail_finite': result['tail']['finite'],
                                   'clamped_readback_pass': result['clamped_readback_pass'],
                                   'corrected_audio_finite': result['correction_to_program0']['audio']['finite'],
                                   'state_recovered_audio_finite': result['explicit_state_recovery']['audio']['finite']}
    return result


def state_case(binary, name):
    with OWN.loaded(binary, RATE, BLOCK) as (effect, dispatch, _, __):
        state = edited(effect, dispatch)
        dispatch(2, value=0)
        before = OWN.chunk(dispatch)
        before_reads = read_records(effect)
        if name == 'unknown_id_compatibility':
            identifier = b'future_control'
            payload = b'MPCP' + struct.pack('<II', 2, 1) + bytes([len(identifier)]) + identifier + struct.pack('<ffI', .2, .2, 0)
        else:
            payload = malformed(state, name)
        rc = OWN.restore(dispatch, payload)
        after_reads = read_records(effect)
        after = OWN.chunk(dispatch)
        rendered = OWN.process(effect, source(), BLOCK)
        result = {'case': name, 'payload_bytes': len(payload), 'payload_sha256': digest(payload),
                  'restore_return': int(rc), 'expected_return': 1 if name == 'unknown_id_compatibility' else 0,
                  'state_unchanged_before_audio': before == after,
                  'readbacks_unchanged_before_audio': before_reads == after_reads,
                  'before_readbacks': before_reads, 'after_readbacks': after_reads,
                  'changed_parameter_indices': [i for i, (a, b) in enumerate(zip(before_reads, after_reads)) if a != b],
                  'before_chunk_sha256': digest(before), 'after_chunk_sha256': digest(after),
                  'audio': audio(rendered), 'after_audio_readbacks': read_records(effect)}
    result['pass'] = rc == result['expected_return'] and before == after and before_reads == after_reads and result['audio']['finite']
    result['failure_signature'] = {key: result[key] for key in
                                   ['restore_return', 'state_unchanged_before_audio', 'readbacks_unchanged_before_audio', 'changed_parameter_indices']}
    result['failure_signature']['audio_finite'] = result['audio']['finite']
    return result


def worker(config_path, output):
    config = json.loads(Path(config_path).read_text())
    report = {'case_id': config['case_id'], 'status': 'started', 'binary': config['binary'],
              'expected_binary_sha256': config['binary_sha256'], 'binary_sha256_before': sha256(config['binary'])}
    write_json(output, report)
    try:
        if report['binary_sha256_before'] != config['binary_sha256']:
            raise ValueError('Binary differs before native execution')
        if config['kind'] == 'functional':
            result = functional(config['binary'])
        elif config['kind'] == 'invalid_control':
            result = invalid_control(config['binary'], config['index'], config['input'])
        else:
            result = state_case(config['binary'], config['state_case'])
        report.update(status='completed', result=result, binary_sha256_after=sha256(config['binary']))
        report['identity_pass'] = report['binary_sha256_before'] == report['binary_sha256_after'] == config['binary_sha256']
        write_json(output, report)
        return 0
    except BaseException as error:
        report.update(status='exception', exception_type=type(error).__name__, exception=str(error), traceback=traceback.format_exc())
        write_json(output, report)
        traceback.print_exc()
        return 1


def check_record(record):
    path = Path(record['path']).resolve(strict=True)
    actual = sha256(path)
    if actual != record['sha256']:
        raise ValueError('Frozen artifact changed: ' + str(path))
    return str(path), actual


def entry_identity(name, entry, compiler=None):
    binary = Path(entry['binary']).resolve(strict=True)
    if sha256(binary) != entry['binary_sha256']:
        raise ValueError('Binary identity mismatch: ' + name)
    identities = {str(binary): entry['binary_sha256']}
    record = entry['build_provenance']
    key, value = check_record(record)
    identities[key] = value
    build = json.loads(Path(key).read_text())
    if Path(build['binary']).resolve() != binary or build['binary_sha256'] != entry['binary_sha256']:
        raise ValueError('Source/build/binary linkage mismatch: ' + name)
    project = Path(build.get('source_project', build['build_argv'][0])).resolve(strict=True)
    definitions = entry.get('definitions', build['definitions'])
    if (not isinstance(definitions, list) or not definitions or
            any(not isinstance(item, str) for item in definitions) or
            len(set(definitions)) != len(definitions) or definitions != build['definitions']):
        raise ValueError('Exact declared build definitions required: ' + name)
    f400_layout = 'source_sha256' not in build
    if f400_layout:
        # F400's SDK Builder build record names project/definitions/compiler,
        # while the sealed finalist entry owns the complete source inventory.
        sources = entry['source_sha256']
        actual_sources = {str(project/'plugin.json'): sha256(project/'plugin.json'),
                          **{str(project/'src'/path): value for path, value in bundle_hashes(project/'src').items()}}
        if sources != actual_sources:
            raise ValueError('F400 sealed plugin.json/src inventory is incomplete or changed: ' + name)
        expected_argv = [str(project), '--target', 'native', '--toolchain', 'gcc',
                         '--native-toolchain', 'system',
                         *[item for definition in definitions for item in ('--define', definition)]]
        if build['build_argv'] != expected_argv:
            raise ValueError('F400 declared project/build arguments differ: ' + name)
    else:
        # Historical comparators retain their source maps captured at build.
        sources = build['source_sha256']
    if compiler is not None:
        if build['compiler'] != compiler['compiler_command']:
            raise ValueError('Recorded compiler command differs from sealed attestation: ' + name)
        if f400_layout and any(build[key] != compiler[key] for key in
                               ('compiler_path', 'compiler_sha256', 'compiler_version')):
            raise ValueError('F400 compiler identity differs from sealed attestation: ' + name)
    for path, expected in sources.items():
        candidate = Path(path)
        if not candidate.is_absolute():
            candidate = project / path.removeprefix('project/')
        key, value = check_record({'path': str(candidate), 'sha256': expected})
        identities[key] = value
    manifest = project/'plugin.json'
    identities[str(manifest)] = sha256(manifest)
    if build.get('plugin_manifest_sha256') and identities[str(manifest)] != build['plugin_manifest_sha256']:
        raise ValueError('Plugin source manifest mismatch: ' + name)
    if 'project_manifest' in entry:
        key, value = check_record(entry['project_manifest'])
        if key != str(manifest):
            raise ValueError('Sealed comparator plugin manifest points outside its source project: ' + name)
        identities[key] = value
    for container in (build, entry):
        for artifact in ('source_archive', 'framework_archive', 'sdk_archive'):
            if artifact in container:
                key, value = check_record(container[artifact])
                identities[key] = value
    if entry.get('source_sha256') is not None:
        for path, expected in entry['source_sha256'].items():
            candidate = Path(path)
            if not candidate.is_absolute():
                candidate = project / path.removeprefix('project/')
            key, value = check_record({'path': str(candidate), 'sha256': expected})
            identities[key] = value
    return {'binary': str(binary), 'binary_sha256': entry['binary_sha256'],
            'build_provenance': record, 'definitions': build['definitions'],
            'compiler': build.get('compiler'), 'sdk_revision': build.get('sdk_revision'),
            'source_metadata_layout': 'sealed_F400_complete_inventory' if f400_layout else 'historical_build_source_map',
            'compiler_linkage': 'F400_recorded_path_hash_version_and_command' if f400_layout else 'historical_recorded_command_plus_supplemental_sealed_attestation',
            'identities': identities}


def frozen_metadata(config):
    """Validate only public own-build identity; never open private/vendor paths."""
    identities, compiler = {}, None
    if config.get('candidates'):
        key, value = check_record(config['frozen_seal'])
        identities[key] = value
        frozen = json.loads(Path(key).read_text())
        if config['candidates'] != frozen['candidates'] or config['comparators'] != frozen['comparators']:
            raise ValueError('Functional manifest entries differ from exact frozen seal')
        if config['compiler_attestation'] != frozen['compiler_attestation']:
            raise ValueError('Functional compiler record differs from frozen seal')
        key, value = check_record(config['compiler_attestation'])
        identities[key] = value
        compiler = json.loads(Path(key).read_text())
        for record in [{'path': compiler['compiler_path'], 'sha256': compiler['compiler_sha256']},
                       {'path': compiler['backend_path'], 'sha256': compiler['backend_sha256']},
                       compiler['sdk_settings'], config['metadata_adapter_amendment']]:
            key, value = check_record(record)
            identities[key] = value
    return identities, compiler


def run(manifest_path, output):
    output.mkdir(parents=True, exist_ok=False)
    config = json.loads(manifest_path.read_text())
    entries = dict(config['comparators'])
    if set(entries) != {'original', 'B088'}:
        raise ValueError('Exact original and B088 comparator entries required')
    finalists = config.get('candidates', [])
    if len(finalists) > 3 or len({x['candidate_id'] for x in finalists}) != len(finalists):
        raise ValueError('At most three distinct exact finalists')
    entries.update({x['candidate_id']: x for x in finalists})
    report = {'objective': 'Own VoxShift ABI/state compatibility and strict malformed-state/invalid-control safety',
              'manifest': str(manifest_path), 'manifest_sha256': sha256(manifest_path),
              'scope': 'Actual own native binaries only; synthetic in-memory audio; no private F400 or vendor access, fitting, source edits, installation or publication.',
              'run_kind': 'frozen_finalists' if finalists else 'comparators_only_preflight',
              'dsp_lab': toolchain(), 'runtime': {'python_executable': sys.executable, 'python': sys.version,
                                                'numpy': np.__version__, 'platform': platform.platform(), 'machine': platform.machine()},
              'rate': RATE, 'block': BLOCK, 'stimulus_frames': FRAMES,
              'stimulus_sha256': digest(source().astype('<f4').tobytes()),
              'reset': 'Fresh process and fresh own-plugin instance per invalid-control/state case; existing double-open helper, controls tested while resumed.',
              'plan_sha256': sha256(Path(__file__).with_name('PLAN.md')), 'script_sha256': sha256(__file__),
              'helpers': {str(path): sha256(path) for path in [ROOT/'comparison/candidate_host.py', ROOT/'mpc-skin/tests/test_concept_ui.py', ROOT/'tests/fixtures/voxshift-0.1.0-state.json', ROOT/'framework/mpc_plugin.h', ROOT/'framework/mpc_vst2_abi.h']},
              'source_identity': {}, 'plugins': {}, 'attempt_policy': 'One attempt per case, no retries; all stdout/stderr/status retained.'}
    report['frozen_metadata_identity'], compiler = frozen_metadata(config)
    report['metadata_adapter_fix'] = config.get('metadata_adapter_amendment')
    report['comparator_execution_role'] = 'Declared shared final aggregate comparator reference checks; prior comparator-only preflight retained separately.'
    write_json(output/'report.partial.json', report)
    for name, entry in entries.items():
        report['source_identity'][name] = entry_identity(name, entry, compiler)
    write_json(output/'report.partial.json', report)
    for name, entry in entries.items():
        folder = output/name
        folder.mkdir()
        cases = [{'case_id': 'functional', 'kind': 'functional'}]
        cases += [{'case_id': f'invalid-{label}-{i:02}', 'kind': 'invalid_control', 'index': i, 'input': label}
                  for label, _ in INVALID for i in range(11)]
        cases += [{'case_id': 'state-'+case, 'kind': 'state', 'state_case': case}
                  for case in STRUCTURAL + [f'nan_state_{i}' for i in range(8)] + ['unknown_id_compatibility']]
        plugin = {'binary': entry['binary'], 'binary_sha256': entry['binary_sha256'], 'cases': []}
        report['plugins'][name] = plugin
        for case in cases:
            case.update(binary=entry['binary'], binary_sha256=entry['binary_sha256'])
            config_path, result_path = folder/(case['case_id']+'.config.json'), folder/(case['case_id']+'.json')
            write_json(config_path, case)
            command = [sys.executable, str(Path(__file__).resolve()), '--case-config', str(config_path), '--case-report', str(result_path)]
            item = {'case_id': case['case_id'], 'kind': case['kind'], 'config': str(config_path), 'report': str(result_path), 'command': command}
            try:
                env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
                result = run_case(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, env=env)
                item.update(returncode=result.returncode, stdout=result.stdout.decode(errors='replace'), stderr=result.stderr.decode(errors='replace'))
            except subprocess.TimeoutExpired as error:
                item.update(returncode=None, exception='TimeoutExpired', stdout=(error.stdout or b'').decode(errors='replace'), stderr=(error.stderr or b'').decode(errors='replace'))
            write_json(folder/(case['case_id']+'.process.json'), item)
            if result_path.exists():
                item['case_report'] = json.loads(result_path.read_text())
            item['execution_pass'] = item.get('returncode') == 0 and item.get('case_report', {}).get('status') == 'completed' and item.get('case_report', {}).get('identity_pass') is True
            plugin['cases'].append(item)
            write_json(output/'report.partial.json', report)
        plugin['binary_sha256_after'] = sha256(entry['binary'])
        by_kind = lambda kind: [x for x in plugin['cases'] if x['kind'] == kind]
        good = lambda x: x['execution_pass'] and x['case_report']['result']['pass']
        plugin['checks'] = {'all_cases_executed': all(x['execution_pass'] for x in plugin['cases']),
                            'abi_state_compatibility': all(good(x) for x in by_kind('functional')),
                            'strict_invalid_controls': all(good(x) for x in by_kind('invalid_control')),
                            'strict_malformed_state': all(good(x) for x in by_kind('state') if x['case_id'] != 'state-unknown_id_compatibility'),
                            'unknown_id_compatibility': all(good(x) for x in by_kind('state') if x['case_id'] == 'state-unknown_id_compatibility'),
                            'binary_identity': plugin['binary_sha256_after'] == entry['binary_sha256']}
        print(name, json.dumps(plugin['checks']), flush=True)
    report['comparisons'] = {}
    for finalist in finalists:
        name = finalist['candidate_id']
        report['comparisons'][name] = {}
        rows = {x['case_id']: x for x in report['plugins'][name]['cases']}
        for comparator in ('original', 'B088'):
            old = {x['case_id']: x for x in report['plugins'][comparator]['cases']}
            comparisons = []
            for case_id, row in rows.items():
                if row['kind'] == 'functional':
                    continue
                a = row.get('case_report', {}).get('result', {}).get('failure_signature')
                b = old[case_id].get('case_report', {}).get('result', {}).get('failure_signature')
                comparisons.append({'case_id': case_id, 'same_signature': a is not None and a == b,
                                    'candidate_signature': a, 'comparator_signature': b})
            report['comparisons'][name][comparator] = comparisons
    all_identities = {path: expected for ident in report['source_identity'].values() for path, expected in ident['identities'].items()}
    all_identities.update(report['helpers'])
    all_identities.update(report['frozen_metadata_identity'])
    all_identities[str(manifest_path)] = report['manifest_sha256']
    all_identities[str(Path(__file__).resolve())] = report['script_sha256']
    all_identities[str(Path(__file__).with_name('PLAN.md').resolve())] = report['plan_sha256']
    report['identity_after'] = {path: {'expected': expected, 'actual': sha256(path), 'pass': sha256(path) == expected} for path, expected in all_identities.items()}
    report['gate_result'] = {'all_cases_executed': all(x['checks']['all_cases_executed'] for x in report['plugins'].values()),
                             'abi_state_compatibility': all(x['checks']['abi_state_compatibility'] and x['checks']['unknown_id_compatibility'] for x in report['plugins'].values()),
                             'strict_invalid_controls': all(x['checks']['strict_invalid_controls'] for x in report['plugins'].values()),
                             'strict_malformed_state': all(x['checks']['strict_malformed_state'] for x in report['plugins'].values()),
                             'all_identities_unchanged': all(x['pass'] for x in report['identity_after'].values())}
    report['gate_result']['strict_pass'] = all(report['gate_result'].values())
    report['verdict'] = 'Strict failures remain failures even when inherited from both comparators. No fidelity/listening/hardware/deployment approval follows.'
    write_json(output/'report.json', report)
    lines = ['# F400 ABI/state/invalid-control gate', '', report['run_kind'], '', report['scope'], '', 'Manifest SHA-256: '+report['manifest_sha256'], '', '| Binary | Native/state compatibility | All cases completed | Strict invalid controls | Strict malformed state |', '|---|---|---|---|---|']
    for name, row in report['plugins'].items():
        c = row['checks']
        lines.append(f"| {name} | {c['abi_state_compatibility']} | {c['all_cases_executed']} | {c['strict_invalid_controls']} | {c['strict_malformed_state']} |")
    lines += ['', 'Failures (preserved):', '']
    for name, row in report['plugins'].items():
        for case in row['cases']:
            if not case['execution_pass'] or not case['case_report']['result']['pass']:
                lines.append('- '+name+' / '+case['case_id']+': '+json.dumps(case.get('case_report', {}).get('result', {}).get('failure_signature', {'execution_pass': case['execution_pass']})))
    lines += ['', report['verdict'], '', 'Every case has a config, scalar report and process record; no audio was written.', '', 'Gate: '+json.dumps(report['gate_result'])]
    (output/'report.md').write_text('\n'.join(lines)+'\n')
    print('report', output/'report.json', 'sha256', sha256(output/'report.json'), flush=True)
    if not report['gate_result']['all_cases_executed'] or not report['gate_result']['all_identities_unchanged']:
        return 1
    return 0 if report['gate_result']['strict_pass'] else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--case-config', type=Path)
    parser.add_argument('--case-report', type=Path)
    args = parser.parse_args()
    if args.case_config:
        return worker(args.case_config.resolve(), args.case_report.resolve())
    if not args.manifest or not args.output:
        parser.error('Use --manifest and a fresh --output')
    try:
        return run(args.manifest.resolve(strict=True), args.output.resolve())
    except BaseException as error:
        if args.output.exists():
            write_json(args.output/'failure.json', {'exception_type': type(error).__name__, 'exception': str(error), 'traceback': traceback.format_exc()})
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
