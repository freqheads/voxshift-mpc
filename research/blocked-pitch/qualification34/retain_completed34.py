"""Retain the named completed34 records; no host, render, build or device call.

This plugin-specific archival recipe uses DSP Lab provenance and an owned
workspace. It exports only the explicit completed roots below. Original files,
including dense Native80 JSON needed by active work, remain unchanged.
"""
from pathlib import Path
import copy
import collections
import hashlib
import json
import math
import re
import shutil

from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'evidence/blocked-pitch/qualification34'
RECIPES = ROOT / 'research/blocked-pitch/qualification34'
TMP = Path('/private/tmp')
Q = TMP / 'voxshift-blocked34-qualification-retained'
SDK = TMP / 'voxshift-blocked34-sdk-successor'
VST = TMP / 'voxshift-blocked34-vst3-qualification'
NATURAL = TMP / 'voxshift-blocked34-natural-qualification'
PUBLIC_NATURAL = {'public-vocal-preservation-summary34.json',
                  'root-public-review34.json', 'public-vocal-preservation-metrics34.json'}
CHAT_ID = re.compile(r'\b01a[0-9a-f]{5}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b')
PRIVATE_KEYS = {'authorization', 'authorization_basis', 'root_authorization',
                'coordination', 'actor', 'approved', 'user_authorization',
                'user_approval', 'incident_id', 'slice_uuid', 'byPid', 'crashReporterKey',
                'bootSessionUUID', 'anonymousUUID', 'userID', 'coalitionID'}
DENSE_SPECTRAL = {'complete_windows', 'reference_band_db', 'active_band',
                  'candidate_band_db', 'raw_band_delta_db', 'inactive_ceiling_db',
                  'inactive_margin_db', 'active_window', 'scored_active_cells',
                  'scored_inactive_cells'}
ALLOWED = {'.py', '.cpp', '.json', '.log', '.md', '.txt', '.diff', '.patch', '.d'}
SECRET_PATTERNS = [re.compile(pattern) for pattern in (
    r'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----',
    r'\bAKIA[0-9A-Z]{16}\b', r'\bgh[pousr]_[A-Za-z0-9]{30,}\b',
    r'\bgithub_pat_[A-Za-z0-9_]{30,}\b', r'\bxox[baprs]-[A-Za-z0-9-]{20,}\b',
    r'https?://[^/\s:@]+:[^@\s/]+@',
)]


def public_json(value, removed, location='$'):
    if isinstance(value, dict):
        result = {}
        for key, child in value.items():
            if key in PRIVATE_KEYS:
                removed.append(location + '.' + key)
            else:
                result[key] = public_json(child, removed, location + '.' + key)
        return result
    if isinstance(value, list):
        return [public_json(child, removed, location + '[]') for child in value]
    if isinstance(value, str) and CHAT_ID.search(value):
        removed.append(location + ' (cross-chat identifier)')
        return CHAT_ID.sub('[cross-chat identifier omitted]', value)
    return value


def array_description(value):
    count = 0
    finite = True
    def visit(child):
        nonlocal count, finite
        if isinstance(child, list):
            for item in child:
                visit(item)
        elif isinstance(child, dict):
            for item in child.values():
                visit(item)
        else:
            count += 1
            if isinstance(child, float):
                finite &= math.isfinite(child)
    visit(value)
    return {'outer_count': len(value), 'leaf_count': count,
            'all_float_leaves_finite': finite,
            'canonical_json_sha256': hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()}


def compact_spectral(value):
    return {
        (key + '_omitted' if key in DENSE_SPECTRAL else key):
        (array_description(child) if key in DENSE_SPECTRAL else child)
        for key, child in value.items()}


def compact_numeric(value):
    result = copy.deepcopy(value)
    local = result.get('local10ms')
    if local and 'supports' in local:
        supports = local.pop('supports')
        local['supports_omitted'] = array_description(supports)
        worst = []
        for channel in range(2):
            for key in ('max_abs_error_fs', 'residual_rms_fs', 'nrms',
                        'level_delta_db', 'adjacent_residual_rms_fs',
                        'max_adjacent_residual_difference_fs', 'peak_increase_fs',
                        'candidate_peak_fs'):
                choices = [(support, row) for support in supports for row in support['channels']
                           if row['channel'] == channel and isinstance(row.get(key), (int, float))
                           and math.isfinite(row[key])]
                if choices:
                    support, row = max(choices, key=lambda pair: abs(pair[1][key]) if key == 'level_delta_db' else pair[1][key])
                    worst.append({'selected_by': key, 'aggregation': 'maximum_absolute' if key == 'level_delta_db' else 'maximum',
                                  'support': {k: v for k, v in support.items() if k != 'channels'},
                                  'channel_record': row})
        local['recorded_worst_channel_supports'] = worst
    for row in result.get('raw_jumps', []):
        for key in list(row):
            if isinstance(row[key], list):
                values = row.pop(key)
                row[key + '_omitted'] = array_description(values)
                row[key + '_worst'] = max(values, key=lambda item: item['change_fs'], default=None)
    return result


def compact_quality(value):
    value = copy.deepcopy(value)
    if isinstance(value.get('numeric'), dict):
        value['numeric'] = compact_numeric(value['numeric'])
    elif isinstance(value.get('numeric'), list):
        values = value.pop('numeric')
        value['numeric_omitted'] = array_description(values)
        value['baseline_dropout_cell_count'] = sum(sum(row['baseline_dropout']) for row in values)
        value['numeric_context_raw_level_extrema'] = {
            field: {'minimum': min(x for row in values for x in row[field]),
                    'maximum': max(x for row in values for x in row[field])}
            for field in ('input_rms_fs', 'reference_rms_fs')}
    if isinstance(value.get('spectral'), dict):
        value['spectral'] = compact_spectral(value['spectral'])
    if 'whole' in value and 'local10ms' in value:
        value = compact_numeric(value)
    if 'controls' in value and isinstance(value['controls'], list):
        for control in value['controls']:
            for key in ('context', 'report'):
                if isinstance(control.get(key), dict):
                    control[key] = compact_numeric(control[key]) if 'whole' in control[key] else compact_spectral(control[key])
    for control in value.get('numeric_controls', []):
        control['report'] = compact_numeric(control['report'])
    if isinstance(value.get('context'), dict) and 'whole' in value['context']:
        value['context'] = compact_numeric(value['context'])
    return value


def compact_native_summary(value):
    value = copy.deepcopy(value)
    value['baseline32_to34_bridges'] = {
        case: {key: report[key] for key in (
            'schema', 'case', 'array_equal', 'full_output_bytes_exact',
            'accepted_controls_exact', 'relevant_metadata_exact',
            'compared_before_case_workspace_cleanup', 'exactness_is_descriptive', 'pass')}
        | {'complete_original_record': {
               'path': str(Q / 'native-quality34' / (case + '-baseline32-candidate34-bridge.json')),
               'sha256': sha256(Q / 'native-quality34' / (case + '-baseline32-candidate34-bridge.json'))},
           'maintained_compact_record': 'incremental-bridges/' + case + '-baseline32-candidate34-bridge.json'}
        for case, report in value['baseline32_to34_bridges'].items()}
    value['embedded_bridge_compaction'] = 'Duplicate embedded dense bridge reports replaced by original identities/status and links; separate compact bridge files retain full scalar/worst-cell/harmonic metrics and failures.'
    return value


def compact_dependency_log(text):
    lines = text.splitlines()
    counts = collections.Counter(lines)
    return json.dumps({
        'schema': 'voxshift-blocked34-compiler-dependency-list-derived-retention-v1',
        'original_line_count': len(lines), 'unique_line_count': len(counts),
        'exact_line_text_and_multiplicity': [{'line': line, 'occurrences': count} for line, count in counts.items()],
        'retention': 'Repeated dependency listing lines deduplicated; first-occurrence order and multiplicity retained. Original log hash/bytes remain in retention-index. Exact physical dependency path/hash closure remains in records/dependency-closure.json.',
    }, indent=2, allow_nan=False) + '\n'


def metric_aggregates(paths):
    result = {}
    def add(name, unit, mode, row, key):
        record = result.setdefault(name, {'unit': unit, 'aggregation': mode,
            'finite_count': 0, 'null_count': 0, 'missing_count': 0, 'nonfinite_count': 0, 'value': None})
        if key not in row:
            record['missing_count'] += 1
            return
        value = row[key]
        if value is None:
            record['null_count'] += 1
        elif isinstance(value, (int, float)) and math.isfinite(value):
            record['finite_count'] += 1
            value = abs(value) if mode == 'maximum_absolute' else value
            record['value'] = value if record['value'] is None else (min(record['value'], value) if mode == 'minimum_finite' else max(record['value'], value))
        else:
            record['nonfinite_count'] += 1
    exact = 0
    for path in paths:
        value = json.loads(path.read_text())
        assert value['pass'] and value['numeric']['pass'] and value['spectral']['pass']
        exact += int(value['full_output_bytes_exact'])
        for scope in ('whole', 'local10ms'):
            for support in value['numeric'][scope]['supports']:
                for row in support['channels']:
                    for key, unit, mode in (
                        ('max_abs_error_fs', 'FS', 'maximum'), ('residual_rms_fs', 'FS RMS', 'maximum'),
                        ('snr_db', 'dB', 'minimum_finite'), ('level_delta_db', 'dB', 'maximum_absolute'),
                        ('reference_peak_fs', 'FS peak', 'maximum'), ('candidate_peak_fs', 'FS peak', 'maximum'),
                        ('nrms', 'ratio', 'maximum')):
                        add('numeric.' + scope + '.supports[].channels[].' + key, unit, mode, row, key)
        for row in value['spectral']['channels']:
            for key in ('active_rms_delta_db', 'active_p99_absolute_delta_db', 'active_max_absolute_delta_db', 'inactive_max_margin_db'):
                add('spectral.channels[].' + key, 'dB', 'maximum', row, key)
        for row in value['spectral']['worst_active_cells']:
            add('spectral.worst_active_cells[].delta_db', 'dB', 'maximum_absolute', row, 'delta_db')
    assert not any(row['nonfinite_count'] for row in result.values())
    return {'schema': 'voxshift-blocked34-public-synthetic-incremental-recorded-metric-aggregates-v1',
            'case_count': len(paths), 'cross_role_byte_exact_cases_descriptive': exact,
            'all_original_numeric_and_spectral_gates_pass': True,
            'original_thresholds_and_unfitted_raw_levels_unchanged': True,
            'new_audio_metrics_renders_or_fitting_performed': False,
            'metric_aggregates': result,
            'finite_NA_policy': 'Null and missing fields are counted separately; finite minima exclude null. Empty finite sets remain null. No missing SNR is reconstructed.',
            'scope': 'Extrema of existing SDK32-to-SDK34 synthetic20 complete-output bridge metrics, both channels and every recorded support.',
            'limits': ['FS is full-scale sample amplitude. Whole/local levels are raw and unfitted.',
                       'Output preservation does not establish pitch/formant ground truth, listening, CPU, physical delay or production admission.']}


def main():
    if OUT.exists():
        raise FileExistsError('Fresh evidence output required')
    if (RECIPES / 'README.md').exists():
        raise FileExistsError('Fresh recipe publication required')
    assert (RECIPES / 'composition.json').is_file()
    index, omitted, source_map = [], [], []
    original_composition = sha256(RECIPES / 'composition.json')
    with audio_workspace() as scratch:
        stage = Path(scratch)
        def retain(source, relative, transform=None):
            source = Path(source)
            if source.is_symlink() or not source.is_file() or source.suffix not in ALLOWED:
                raise ValueError('Explicit regular text source required')
            if source.is_relative_to(NATURAL) and (source.parent != NATURAL or source.name not in PUBLIC_NATURAL):
                raise ValueError('Private Natural file is outside the public allow-list')
            original = source.read_bytes()
            text = original.decode('utf-8')
            removed = []
            policy = 'exact bytes'
            if source.suffix == '.json':
                value = json.loads(text)
                if transform:
                    value = transform(value)
                    policy = 'derived compaction; original remains local and immutable'
                clean = public_json(value, removed)
                if removed or transform:
                    text = json.dumps(clean, indent=2, allow_nan=False) + '\n'
            elif source.name in {'pre-host-deps34.log', 'vst-dependency-query.log'}:
                text = compact_dependency_log(text)
                policy = 'derived repeated compiler dependency listing; exact line text/multiplicity and complete physical hash closure retained'
            elif CHAT_ID.search(text):
                text = CHAT_ID.sub('[cross-chat identifier omitted]', text)
                removed.append('cross-chat identifiers in text')
            if removed and policy == 'exact bytes':
                policy = 'derived public text; authorization/coordination or diagnostic identifiers omitted'
            if CHAT_ID.search(text) or any(pattern.search(text) for pattern in SECRET_PATTERNS):
                raise ValueError('Public text privacy/secret scan failed: ' + str(source))
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(text)
            digest = sha256(source)
            if policy == 'exact bytes':
                assert sha256(destination) == digest
            row = {'original_path': str(source), 'original_sha256': digest,
                   'original_bytes': len(original), 'retained_path': relative,
                   'exported_sha256': sha256(destination), 'exported_bytes': destination.stat().st_size,
                   'retention': policy}
            if removed:
                row['omitted_fields'] = sorted(set(removed))
            index.append(row)
            source_map.append({'source': str(source), 'destination': relative,
                               'transform': transform.__name__ if transform else ('compact_dependency_log' if source.name in {'pre-host-deps34.log', 'vst-dependency-query.log'} else 'public text filter only')})

        def top(source_root, evidence_prefix, recipe_prefix, exclude=()):
            for source in sorted(Path(source_root).iterdir()):
                if not source.is_file() or source.is_symlink() or source.suffix not in ALLOWED or source.name in exclude:
                    continue
                target = recipe_prefix if source.suffix in {'.py', '.cpp', '.diff', '.patch', '.md'} else evidence_prefix
                retain(source, target + '/' + source.name)

        E = 'evidence/blocked-pitch/qualification34'
        R = 'research/blocked-pitch/qualification34'
        top(TMP / 'voxshift-blocked34-sdk-preparation', E + '/history/sdk-first-attempt', R + '/history/sdk-first-attempt', ('execution-release34.json', 'execution-release34.template.json', 'runtime32-binding.template.json'))
        top(SDK, E + '/sdk', R + '/sdk', ('execution-release34.json', 'execution-release34-before-native.json', 'execution-release34.template.json', 'native-witness-release34.template.json', 'runtime32-binding.template.json', 'RESUME34.md'))
        retain(SDK / 'fixtures/engine34.cpp', R + '/sdk/fixtures/engine34.cpp')
        for folder in ('source-history', 'native-source-history'):
            for source in sorted((SDK / folder).rglob('*')):
                if source.is_file() and not source.is_symlink() and source.suffix in ALLOWED and 'release' not in source.name:
                    target = R if source.suffix in {'.py', '.cpp', '.md'} else E
                    retain(source, target + '/sdk/' + str(source.relative_to(SDK)))
        for folder, prefix in ((SDK / 'native-witness-results34', 'member/native'),
                               (TMP / 'voxshift-blocked34-arm-witness/results34', 'member/arm')):
            for source in sorted(folder.iterdir()):
                if source.is_file() and source.suffix in {'.json', '.log'}:
                    transform = compact_quality if source.suffix == '.json' and ('numeric' in source.name or 'reference-context' in source.name) else None
                    retain(source, E + '/' + prefix + '/' + source.name, transform)
        top(TMP / 'voxshift-blocked34-arm-witness', E + '/member/arm-bindings', R + '/member/arm',
            ('device-authorization34.template.json', 'device-authorization34.json', 'DEVICE-START34.json', 'DEVICE-START34.template.json', 'execution-started34.json'))
        top(TMP / 'voxshift-blocked34-qualification', E + '/history/pre-retained-preparation', R + '/history/pre-retained-preparation')
        top(Q, E + '/bindings-and-processes', R + '/capture')
        top(TMP / 'voxshift-blocked34-dependency-recovery', E + '/history/nonadmitted-dependency-recovery', R + '/history/nonadmitted-dependency-recovery')
        retain(TMP / 'voxshift-blocked34-retained-independent-review.json', E + '/independent-review/retained-source-review.json')
        top(TMP / 'voxshift-blocked34-native-independent-review', E + '/independent-review/native80', R + '/independent-review/native80')
        for name in ('voxshift-blocked34-published-install', 'voxshift-blocked34-successor-install', 'voxshift-blocked34-format-setup'):
            top(TMP / name, E + '/setup/' + name.removeprefix('voxshift-blocked34-'), R + '/setup/' + name.removeprefix('voxshift-blocked34-'))
        delivery = TMP / 'voxshift-blocked34-delivery'
        retain(delivery / 'run_local_checks.py', R + '/local-consumer/run_local_checks.py')
        retain(delivery / 'test_blocked_pitch_backend.py', R + '/local-consumer/test_blocked_pitch_backend.py')
        for source in sorted((delivery / 'local-checks').iterdir()):
            if source.is_file() and source.suffix in {'.json', '.log'}:
                retain(source, E + '/local-consumer/' + source.name)

        native = Q / 'native-quality34'
        summary = json.loads((native / 'summary.json').read_text())
        assert summary['cleanup_passed'] and summary['finalized_after_cleanup'] and summary['preflight_counts']['total'] == 80
        assert not summary['timing_started'] and summary['no_timing_or_cpu_admission']
        retain(native / 'summary.json', E + '/native/summary.json', compact_native_summary)
        children = []
        for source in sorted(native.glob('*-preflight.json')):
            value = json.loads(source.read_text())
            callbacks = value['metadata'].pop('callbacks')
            boundaries = value['metadata'].pop('cpu_boundaries')
            assert len(callbacks) == len(boundaries) == 2290
            assert all(len(row) == 4 and all(math.isfinite(x) for x in row) and row[0] == row[1] == 0 and list(row[2:]) == boundary for row, boundary in zip(callbacks, boundaries))
            assert value['child_process']['returncode'] == 0
            children.append({'original_path': str(source), 'original_sha256': sha256(source),
                             'original_bytes': source.stat().st_size, 'record_without_untimed_rows': value,
                             'callback_rows': len(callbacks), 'all_callback_clocks_zero': True,
                             'callback_endpoint_columns_equal_cpu_boundaries': True,
                             'endpoint_pairs': sorted({tuple(row) for row in boundaries})})
        assert len(children) == 80
        generated = stage / E / 'native/untimed-child-metadata.json'
        write_json(generated, {'schema': 'voxshift-blocked34-native80-untimed-derived-retention-v1',
                              'children': children, 'omitted_untimed_callback_rows': 183200,
                              'originals_unchanged_and_retained_local': True})
        for source in sorted(native.glob('*-baseline32-candidate34-bridge.json')):
            retain(source, E + '/native/incremental-bridges/' + source.name, compact_quality)
        for source in sorted((native / 'numerical-quality').rglob('*.json')):
            transform = compact_quality if source.name.endswith(('-quality.json', '-reference-context.json')) or source.name == 'calibration.json' else None
            retain(source, E + '/native/quality/' + str(source.relative_to(native / 'numerical-quality')), transform)
        bridges = sorted(native.glob('*-baseline32-candidate34-bridge.json'))
        assert len(bridges) == 20
        write_json(stage / E / 'native/recorded-metric-aggregates.json', metric_aggregates(bridges))

        top(VST, E + '/format', R + '/format')
        retain(VST / 'host/summary.json', E + '/format/host/summary.json')
        for source in sorted((VST / 'records').iterdir()):
            if source.is_file() and not source.is_symlink() and source.suffix in {'.json', '.log', '.d'}:
                retain(source, E + '/format/records/' + source.name)
        for folder in ('logs', 'history'):
            for source in sorted((VST / folder).rglob('*')):
                if not source.is_file() or source.is_symlink() or source.suffix not in ALLOWED:
                    continue
                relative = source.relative_to(VST)
                if 'source' in relative.parts or 'snapshot' in relative.parts:
                    continue
                target = R if source.suffix in {'.py', '.cpp', '.md', '.diff', '.patch'} else E
                retain(source, target + '/format/' + str(relative))
        for source in sorted(VST.rglob('*.ips')):
            if source.is_file() and not source.is_symlink():
                omitted.append({'original_path': str(source), 'original_sha256': sha256(source),
                                'original_bytes': source.stat().st_size,
                                'reason': 'Raw machine crash diagnostics kept local; structured failure/stack/process/recovery lineage is retained in format records.'})
        for source in sorted(PUBLIC_NATURAL):
            retain(NATURAL / source, E + '/vocal/' + source)
        retain(TMP / 'voxshift-latency2/root/safe-unfitted-arithmetic-policy.json', R + '/quality-policy/safe-unfitted-arithmetic-policy.json')

        assert sha256(RECIPES / 'composition.json') == original_composition
        write_json(stage / R / 'publication-map.json', {'schema': 'voxshift-blocked34-completed-publication-map-v1',
                    'sources': source_map, 'private_natural_allow_list': sorted(PUBLIC_NATURAL),
                    'excluded_entire_roots': ['current CPU/device qualification', 'response qualification',
                                              'all environments, SDK/framework/header bodies, binaries, objects and caches'],
                    'root_owned_composition_unchanged_sha256': original_composition})
        write_json(stage / E / 'retention-index.json', {'schema': 'voxshift-blocked34-completed-retention-v1',
            'retention_toolchain': toolchain(),
            'publication_recipe': {'path': str(Path(__file__).relative_to(ROOT)), 'sha256': sha256(__file__)},
            'files': index, 'explicit_omissions': omitted,
            'derived_generated_files': [E + '/native/untimed-child-metadata.json', E + '/native/recorded-metric-aggregates.json'],
            'scope': 'Completed SDK/member/native80/independent/local-consumer/format/local-vocal preservation only. CPU/device/response/listening/default acceptance is separate and excluded.',
            'originals_modified_or_cleaned': False, 'timed_callback_records_copied_or_compacted': False,
            'private_audio_or_private_per_case_natural_provenance_copied': False,
            'compaction': 'Derived copies compact untimed zero-clock rows, dense synthetic grids/supports, duplicate embedded bridge reports and repeated compiler dependency listing lines. Every retained input maps original/exported hashes and bytes; untimed children each retain original hashes and counts. Whole metrics, scalar/worst support records, spectral worst cells/harmonics, thresholds/settings, failures and strict17 bridges remain visible. Physical dependency closure is exact; raw timed data is excluded.'})
        files = [path for path in stage.rglob('*') if path.is_file()]
        assert all(path.suffix in ALLOWED for path in files)
        assert all(not CHAT_ID.search(path.read_text()) and not any(pattern.search(path.read_text()) for pattern in SECRET_PATTERNS) for path in files)
        write_json(stage / E / 'publication-scan.json', {'schema': 'voxshift-blocked34-publication-text-scan-v1',
            'pass': True, 'scanned_file_count_before_scan_report': len(files),
            'cross_chat_identifier_matches': 0, 'known_secret_pattern_matches': 0,
            'audio_binary_environment_or_header_body_files': 0,
            'natural_public_allow_list_enforced': True,
            'scope': 'Explicit source/metadata mapping, UTF-8 text decoding, allowed suffixes and known-secret patterns. Root review remains required; no test/capture/build/device run occurred.'})
        for source in sorted(stage.rglob('*')):
            if source.is_file():
                target = ROOT / source.relative_to(stage)
                if target.exists():
                    raise FileExistsError('Publication does not overwrite maintained files: ' + str(target))
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                assert sha256(target) == sha256(source)
    print(json.dumps({'retained_input_files': len(index),
                      'evidence_output': str(OUT), 'recipe_output': str(RECIPES),
                      'originals_unchanged': True, 'capture_build_device_or_git_commands': 0}))


if __name__ == '__main__':
    main()
