"""Retain the completed, stopped snapshot32 study without repeating any capture.

This is a named historical retention recipe. It reads synthetic scalar/metadata
records only, preserves all twelve timed children exactly and independently
recomputes their statistics. It does not read audio or invoke hosts/devices.
Private vocal evidence and cross-chat authorization text are not exported.
"""
from pathlib import Path
import json
import re
import shutil

import numpy as np
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
Q = Path('/private/tmp/voxshift-snapshot32-qualification')
SDK = Path('/private/tmp/voxshift-snapshot32-sdk-preparation')
VST = Path('/private/tmp/voxshift-snapshot32-vst3-qualification')
AUDIT = Path('/private/tmp/voxshift-snapshot32-native-audit')
OUT = ROOT / 'evidence/crossing-snapshot/qualification32/complete-cohort32'
RECIPES = ROOT / 'research/crossing-snapshot/qualification32/complete-cohort32'
CHAT_ID = re.compile(r'\b01a[0-9a-f]{5}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b')
PRIVATE_KEYS = {'authorization', 'authorization_basis', 'root_authorization',
                'coordination', 'actor', 'approved'}
DENSE_SPECTRAL_KEYS = {'complete_windows', 'reference_band_db', 'active_band',
    'candidate_band_db', 'raw_band_delta_db', 'inactive_ceiling_db',
    'inactive_margin_db', 'active_window', 'scored_active_cells',
    'scored_inactive_cells'}


def compact_spectral(value):
    """Keep this study's settings, scalar/worst-cell/harmonic gates, not grids."""
    return {key + '_omitted_count' if key in DENSE_SPECTRAL_KEYS else key:
            len(child) if key in DENSE_SPECTRAL_KEYS else child
            for key, child in value.items()}


def compact_jumps(records):
    result = []
    for record in records:
        compact = {}
        for key, value in record.items():
            if isinstance(value, list):
                compact[key + '_count'] = len(value)
                compact[key + '_worst'] = max(value, key=lambda x: x['change_fs'], default=None)
            else:
                compact[key] = value
        result.append(compact)
    return result


def main():
    OUT.mkdir(parents=True, exist_ok=False)
    RECIPES.mkdir(parents=True, exist_ok=False)
    index = []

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
            return [public_json(child, removed, f'{location}[{i}]')
                    for i, child in enumerate(value)]
        if isinstance(value, str) and CHAT_ID.search(value):
            removed.append(location + ' (chat identifier)')
            return CHAT_ID.sub('[cross-chat identifier omitted]', value)
        return value

    def retain(source, destination, value=None, transformation=None):
        source, destination = Path(source), Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        original = source.read_bytes()
        removed = []
        if value is None and source.suffix == '.json':
            clean = public_json(json.loads(original), removed)
            if removed:
                value = clean
        elif value is not None:
            value = public_json(value, removed)
        if value is None:
            assert not CHAT_ID.search(original.decode('utf-8'))
            shutil.copy2(source, destination)
            assert sha256(source) == sha256(destination)
            policy = 'exact bytes'
        else:
            write_json(destination, value)
            policy = transformation or 'authorization/coordination fields omitted'
        assert not CHAT_ID.search(destination.read_text())
        entry = {'original_path': str(source), 'original_sha256': sha256(source),
                 'original_bytes': len(original),
                 'retained_path': str(destination.relative_to(ROOT)),
                 'exported_sha256': sha256(destination),
                 'exported_bytes': destination.stat().st_size, 'retention': policy}
        if removed:
            entry['omitted_authorization_or_coordination_fields'] = removed
        index.append(entry)

    # Capture/admission recipes and their source/build/FP bindings. The local
    # continuation is operational chat context, not scientific evidence.
    for source in sorted(Q.iterdir()):
        if not source.is_file() or source.name == 'ROOT-CONTINUATION32.md':
            continue
        if source.suffix in ('.py', '.diff'):
            retain(source, RECIPES / 'capture' / source.name)
        elif source.suffix in ('.json', '.log'):
            retain(source, OUT / 'bindings-and-processes' / source.name)
    for source in sorted(SDK.iterdir()):
        if not source.is_file():
            continue
        if source.suffix in ('.py', '.patch'):
            retain(source, RECIPES / 'sdk' / source.name)
        elif source.suffix in ('.json', '.log'):
            retain(source, OUT / 'sdk' / source.name)
    retain(SDK / 'fixtures/engine32.cpp', RECIPES / 'sdk/fixtures/engine32.cpp')
    retain(AUDIT / 'audit_native32.py', RECIPES / 'native-audit/audit_native32.py')
    for name in ('audit.json', 'receipt.json'):
        retain(AUDIT / name, OUT / 'native-audit' / name)
    audit = json.loads((AUDIT / 'audit.json').read_text())
    assert audit['passed'] and audit['check_count'] == 1391 and not audit['failures']

    for target, folder in [('native', Q / 'native-quality32'),
                           ('device', Q / 'device-quality-timing32')]:
        report = json.loads((folder / 'summary.json').read_text())
        assert report['cleanup_passed'] and report['finalized_after_cleanup']
        assert report['all_untimed_output_pitch_gates_pass']
        assert report['all20_baseline30_candidate32_full_stream_bridges_pass']
        assert report['numerical_quality']['pass']
        assert report['preflight_counts'] == {
            'primary_quality_roles': 60, 'additional_baseline30': 20,
            'total': 80, 'independent_stereo_pitch_checks': 12}
        assert report['cpu_admission'] is False
        assert report['all_declared_cases_timed'] is False
        retain(folder / 'summary.json', OUT / target / 'summary.json')

        preflights = []
        sources = sorted(folder.glob('*-preflight.json'))
        assert len(sources) == 80
        for source in sources:
            value = json.loads(source.read_text())
            callbacks = np.asarray(value['metadata'].pop('callbacks'), dtype=float)
            assert callbacks.shape == (2290, 4) and np.isfinite(callbacks).all()
            assert not callbacks[:, :2].any()
            boundaries = np.asarray(value['metadata'].pop('cpu_boundaries'), dtype=int)
            assert boundaries.shape == (2290, 2)
            assert np.array_equal(boundaries, callbacks[:, 2:])
            assert value['child_process']['returncode'] == 0
            preflights.append({'original_path': str(source),
                'original_sha256': sha256(source), 'record_without_untimed_rows': value,
                'callback_rows': 2290, 'all_callback_clocks_zero': True,
                'all_callback_columns_finite': True,
                'cpu_boundaries_equal_callback_endpoint_columns': True,
                'untimed_endpoint_values': np.unique(boundaries, axis=0).tolist()})
        # A single compact derivative retains each child's own original hash.
        retain(folder / 'summary.json', OUT / target / 'untimed-child-metadata.json',
               value={'schema': 'voxshift-snapshot32-untimed-retention-v1',
                      'children': preflights},
               transformation='160 untimed arrays across both targets omitted; child hashes retained')
        for source in sorted(folder.glob('*-baseline30-candidate32-bridge.json')):
            retain(source, OUT / target / 'baseline30-bridges' / source.name)

        quality = folder / 'numerical-quality'
        for source in sorted(quality.glob('*.json')):
            if source.name.endswith('-reference-context.json'):
                value = json.loads(source.read_text())
                numeric = value.pop('numeric')
                value['numeric_support_count'] = len(numeric)
                value['numeric_baseline_dropout_cells'] = sum(
                    sum(row['baseline_dropout']) for row in numeric)
                value['spectral'] = compact_spectral(value['spectral'])
                retain(source, OUT / target / 'quality' / source.name,
                       value=value, transformation='Dense synthetic reference supports/grids omitted; policy, counts and harmonics retained')
                continue
            if not source.name.endswith('-quality.json'):
                retain(source, OUT / target / 'quality' / source.name)
                continue
            value = json.loads(source.read_text())
            assert value['pass'] and value['numeric']['pass'] and value['spectral']['pass']
            numeric = dict(value['numeric'])
            local = dict(numeric['local10ms'])
            local['support_count'] = len(local.pop('supports'))
            numeric['local10ms'] = local
            numeric['raw_jumps'] = compact_jumps(numeric['raw_jumps'])
            spectral = {k: value['spectral'][k] for k in (
                'channels', 'worst_active_cells', 'worst_inactive_cells', 'harmonics',
                'broadband_pass', 'designated_grid_harmonic_pass', 'failures', 'pass')}
            compact = {'original_path': str(source), 'original_sha256': sha256(source),
                'schema': value['schema'], 'case': value['case'],
                'reference_context': value['reference_context'],
                'numeric': numeric, 'spectral': spectral,
                'exact_complete_output': value['exact_complete_output'],
                'pass': value['pass'], 'limits': value['limits']}
            retain(source, OUT / target / 'quality' / source.name, value=compact,
                   transformation='Dense local supports and spectral grids omitted; scalar/whole/worst-cell/harmonic gates retained')
        for source in sorted((quality / 'spectral-calibration').glob('*.json')):
            value = json.loads(source.read_text())
            for control in value['controls']:
                control['context'] = compact_spectral(control['context'])
                control['report'] = compact_spectral(control['report'])
            retain(source, OUT / target / 'quality/spectral-calibration' / source.name,
                   value=value, transformation='Dense calibration grids omitted; original hash, expected/observed outcomes, settings, worst cells and harmonics retained')

        timing_files = sorted(folder.glob('*-pair*-*.json'))
        if target == 'native':
            assert not timing_files and not report['comparisons'] and not report['timing_started']
            continue
        assert len(timing_files) == 12
        assert list(report['comparisons']) == ['rich-220-p-12']
        assert report['status'] == 'stopped_by_prospective_case_gate'
        assert report['absolute_headroom_pass'] is False
        case = 'rich-220-p-12'
        streams = {'reference': [], 'candidate': []}
        misses = []
        for pair in range(6):
            for role in streams:
                source = folder / f'{case}-pair{pair}-{role}.json'
                value = json.loads(source.read_text())
                assert value['child_process']['returncode'] == 0
                assert value['own'] == report['preflights'][case][role]['own']
                rows = np.asarray(value['metadata']['callbacks'], dtype=float)
                assert rows.shape == (2290, 4) and np.isfinite(rows).all()
                streams[role].append(rows)
                retain(source, OUT / target / 'raw-timing' / source.name)
                assert index[-1]['retention'] == 'exact bytes'
                for callback in np.flatnonzero(rows[:, 0] >= 128 / 44100):
                    misses.append({'role': role, 'pair': pair,
                        'callback': int(callback), 'start_frame': int(callback * 128),
                        'wall_seconds': float(rows[callback, 0]),
                        'cpu_seconds': float(rows[callback, 1]),
                        'observed_endpoint_before': int(rows[callback, 2]),
                        'observed_endpoint_after': int(rows[callback, 3])})
        recomputed = {}
        for role, blocks in streams.items():
            recomputed[role] = {}
            cohorts = {'all_callbacks_including_cold': np.concatenate(blocks),
                       'warmup': np.concatenate([x[:242] for x in blocks]),
                       'measured': np.concatenate([x[242:] for x in blocks])}
            for cohort, rows in cohorts.items():
                recomputed[role][cohort] = {}
                for col, clock in enumerate(('wall', 'cpu')):
                    values = rows[:, col]
                    actual = {'mean': float(values.mean()),
                        'p99': float(np.percentile(values, 99, method='linear')),
                        'max': float(values.max()),
                        'misses_ge_deadline': int(np.count_nonzero(values >= 128 / 44100))}
                    assert actual == report['comparisons'][case]['cohorts'][role][cohort][clock]
                    recomputed[role][cohort][clock] = actual
        assert recomputed['reference']['all_callbacks_including_cold']['wall']['misses_ge_deadline'] == 5
        assert recomputed['candidate']['all_callbacks_including_cold']['wall']['misses_ge_deadline'] == 2
        write_json(OUT / target / 'raw-timing-recomputed.json', {
            'schema': 'voxshift-snapshot32-timing-retention-verification-v1',
            'case': case, 'rate': 44100, 'block': 128,
            'deadline_seconds': 128 / 44100, 'pairs': 6,
            'callback_rows_per_child': 2290, 'warmup_callbacks_per_child': 242,
            'untimed_remaining_cases': report['timing_case_order'][1:],
            'statistics_exactly_match_original_summary': True,
            'cohorts': recomputed, 'wall_deadline_misses': misses,
            'cpu_admission': False, 'retry': False,
            'limits': 'Only the first declared case timed. Warm statistics do not waive cold misses. Endpoint observations do not prove their cause.'})

    # Local format methods/build/FP/dependency/license/cleanup evidence. No
    # native library, bundle, generated audio or compiler archive is copied.
    for source in sorted(VST.iterdir()):
        if not source.is_file():
            continue
        if source.suffix in ('.py', '.diff'):
            retain(source, RECIPES / 'format' / source.name)
        elif source.suffix in ('.json', '.log'):
            retain(source, OUT / 'compatibility/rolling-vst3' / source.name)
    for folder in ('records', 'host', 'logs'):
        for source in sorted((VST / folder).iterdir()):
            if source.is_file() and source.suffix in ('.json', '.log', '.d'):
                if source.name == 'vst-dependency-query.log':
                    retain(source, OUT / 'compatibility/rolling-vst3' / folder / (source.name + '.json'),
                           value={'original_sha256': sha256(source),
                                  'original_bytes': source.stat().st_size,
                                  'retained_dependency_evidence': '../records/dependency-closure.json'},
                           transformation='Redundant expanded dependency log omitted; exact hash and compiled dependency closure retained')
                    continue
                retain(source, OUT / 'compatibility/rolling-vst3' / folder / source.name)

    assert len(list((OUT / 'device/raw-timing').glob('*.json'))) == 12
    format_receipt = json.loads((VST / 'receipt.json').read_text())
    assert format_receipt['actual_host']['methods'] == 6
    write_json(OUT / 'completed-study-summary.json', {
        'schema': 'voxshift-snapshot32-completed-public-summary-v1',
        'candidate': 'runtime30/backend5 crossing snapshot0 to snapshot1',
        'rate': 44100, 'block': 128, 'deadline_seconds': 128 / 44100,
        'untimed_signal_records': {'native': 80, 'device': 80},
        'declared_cases_per_target': 20,
        'untimed_output_pitch_quality_bridges_passed': True,
        'native_metadata_audit_checks': audit['check_count'],
        'native_metadata_audit_failures': audit['failures'],
        'native_maximum_absolute_recorded_pitch_error_cents': audit['maximum_absolute_recorded_pitch_error_cents'],
        'pitch_limit_cents': audit['pitch_limit_cents'],
        'timed_device_cases': 1, 'untimed_remaining_cases': 19,
        'timed_device_pairs': 6, 'exact_raw_timed_children': 12,
        'baseline30_cold_inclusive_misses': 5,
        'candidate32_cold_inclusive_misses': 2,
        'cpu_admission': False, 'prospective_stop_retained': True,
        'format_status': format_receipt['status'],
        'format_compiled_adapter': format_receipt['compiled_adapter'],
        'format_actual_host': format_receipt['actual_host'],
        'new_capture_or_test_executed_by_retention': False,
        'limits': 'Static synthetic source-preservation/format evidence only. No natural32, listening, unvoiced Formant, dynamic transformed-response, installed-host scheduler, physical latency or production/default admission.'})
    (OUT / 'README.md').write_text(
        '# Completed snapshot32 study\n\n'
        'The candidate preserved the declared synthetic output and passed the local '
        'format checks, but **failed CPU admission**. The prospective stop ended '
        'timing after the first case; **19 cases remain untimed**. No retry or '
        'default promotion is represented here.\n\n'
        '- [Public scalar overview](completed-study-summary.json).\n'
        '- [Device result](device/summary.json): six alternating pairs for 220 Hz, '
        'Pitch −12 / Formant +12, 44.1 kHz / 128 frames. Candidate32 had two '
        'cold-inclusive deadline misses (maximum 4.178827 ms); baseline30 had '
        'five (maximum 4.331665 ms). The deadline is 2.902494331 ms.\n'
        '- [Independent statistics](device/raw-timing-recomputed.json), '
        '[all twelve exact raw timed records](device/raw-timing), and '
        '[native untimed result](native/summary.json). Warm statistics do not '
        'waive the cold misses.\n'
        '- [Native metadata audit](native-audit/audit.json): 1,391 checks, '
        'zero failures. Both targets completed 80 untimed signal records and '
        '20 historical/source bridges.\n'
        '- [Local VST3/native format receipt](compatibility/rolling-vst3/receipt.json): '
        '200 compiled adapter cohorts and six actual exported-host methods; '
        'separate from device CPU admission.\n'
        '- [Retention index](retention-index.json): original/exported hashes, '
        'compaction and explicit authorization/coordination omissions. Dense '
        'untimed rows, support/event lists and spectral grids are represented '
        'by their original hashes and concise scalar/count/worst-cell results.\n\n'
        'No audio, binaries, environments, compiler archives, private vocal '
        'provenance or cross-chat identifiers were exported. Source recipes '
        'are retained under the matching research directory. Root owns '
        'scratch cleanup after reviewing active bindings. This record makes '
        'no natural32, listening, unvoiced Formant, dynamic response, installed '
        'MPC scheduler or physical-latency acceptance claim.\n')
    generated = []
    for relative in ('device/raw-timing-recomputed.json',
                     'completed-study-summary.json', 'README.md'):
        path = OUT / relative
        generated.append({'retained_path': str(path.relative_to(ROOT)),
                          'sha256': sha256(path), 'bytes': path.stat().st_size})
    total_bytes = sum(p.stat().st_size for tree in (OUT, RECIPES)
                      for p in tree.rglob('*') if p.is_file())
    write_json(OUT / 'retention-index.json', {
        'schema': 'voxshift-snapshot32-completed-study-retention-v1',
        'files': index, 'retained_source_entries': len(index),
        'generated_evidence': generated,
        'file_count_before_index': sum(1 for tree in (OUT, RECIPES)
                                       for p in tree.rglob('*') if p.is_file()),
        'exported_bytes_before_index': total_bytes,
        'raw_timing_children_retained_exactly': 12,
        'raw_timing_statistics_recomputed_exactly': True,
        'untimed_child_records_compacted': 160,
        'private_audio_or_private_vocal_provenance_copied': False,
        'cross_chat_identifiers_exported': False,
        'dense_untimed_and_quality_windows': 'Omitted with original hashes; root owns scratch cleanup after reviewing active bindings.',
        'excluded': ['ROOT-CONTINUATION32.md operational context',
                     'audio, arrays, binaries, environments, compiler archives',
                     'private natural-vocal material and provenance'],
        'scope': 'Evidence retention only. CPU failed/stopped; no admission, retry, tests, captures, install, default change or merge.'})
    print(json.dumps({'retained_source_entries': len(index),
                      'files_including_index': sum(1 for tree in (OUT, RECIPES)
                                                   for p in tree.rglob('*') if p.is_file()),
                      'bytes_including_index': total_bytes + (OUT / 'retention-index.json').stat().st_size,
                      'output': str(OUT)}))


if __name__ == '__main__':
    main()
