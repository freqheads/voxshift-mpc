"""Retain the completed first device34 cohort; never capture or admit it.

This named plugin archival recipe reuses the qualification34 public-metadata
and quality compactors, DSP Lab provenance, and an owned staging workspace.
Timed children are copied byte-for-byte. --verify reads retained metadata only.
"""
from pathlib import Path
import argparse
import copy
import importlib.util
import json
import math
import shutil

import numpy as np
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[3]
E = Path('evidence/blocked-pitch/device34')
R = Path('research/blocked-pitch/device34')
SOURCE = Path('/private/tmp/voxshift-blocked34-device-qualification')
CAPTURE = SOURCE / 'device-quality-timing34'
PRECEDENT = ROOT / 'research/blocked-pitch/qualification34/retain_completed34.py'
spec = importlib.util.spec_from_file_location('completed34_retention', PRECEDENT)
legacy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(legacy)
legacy.PRIVATE_KEYS |= {'root_arm_authorization', 'root_device_authorization',
                        'authorization_id', 'device_start_id'}
PROTECTED = [ROOT / 'evidence/blocked-pitch/qualification34/retention-index.json',
             ROOT / 'research/blocked-pitch/qualification34/composition.json']
ALLOWED = {'.json', '.log', '.txt', '.py', '.cpp', '.diff', '.md'}


def identity(path):
    path = Path(path)
    return {'path': str(path), 'sha256': sha256(path), 'bytes': path.stat().st_size}


def compact_summary(value):
    value = copy.deepcopy(value)
    value['baseline32_to34_bridges'] = {
        case: legacy.compact_quality(row)
        for case, row in value['baseline32_to34_bridges'].items()}
    value['retention_transform'] = (
        'Only duplicate embedded numeric supports/spectral grids use the '
        'qualification34 compact_quality transform. All timing summaries, '
        'pairs, gates, preflight identities, pitch records and stop are intact.')
    return value


def scan(paths):
    for path in paths:
        assert path.is_file() and not path.is_symlink() and path.suffix in ALLOWED
        text = path.read_text()
        assert not legacy.CHAT_ID.search(text), str(path)
        assert not any(pattern.search(text) for pattern in legacy.SECRET_PATTERNS), str(path)


def verify_timing(folder, report):
    assert report['status'] == 'stopped_by_prospective_case_gate'
    assert report['cpu_admission'] is False and not report['all_declared_cases_timed']
    assert report['recorded_timing_case_starts'] == ['rich-220-p-12']
    assert report['prospective_early_stop']['completed_pairs'] == 6
    assert len(report['prospective_early_stop']['remaining_cases_not_timed']) == 19
    case = 'rich-220-p-12'
    assert report['pairs'][case]['pair_count'] == 6
    assert len(list(folder.glob('*.json'))) == 12
    streams = {'reference': [], 'candidate': []}
    misses = []
    endpoints = []
    for pair in range(6):
        for role in streams:
            path = folder / f'{case}-pair{pair}-{role}.json'
            value = json.loads(path.read_text())
            assert value['child_process']['returncode'] == 0
            assert value['own'] == report['preflights'][case][role]['own']
            rows = np.asarray(value['metadata']['callbacks'], dtype=float)
            assert rows.shape == (2290, 4) and np.isfinite(rows).all()
            assert np.array_equal(rows[:, 2:], value['metadata']['cpu_boundaries'])
            streams[role].append(rows)
            pairs, counts = np.unique(rows[:, 2:], axis=0, return_counts=True)
            endpoints.append({'pair_index': pair, 'role': role,
                              'cpu_before_after_and_count': [
                                  [int(x[0]), int(x[1]), int(n)] for x, n in zip(pairs, counts)]})
            for callback in np.flatnonzero(rows[:, 0] >= 128 / 44100):
                misses.append({'role': role, 'pair_index': pair,
                    'callback_index_zero_based': int(callback),
                    'start_frame': int(callback * 128),
                    'cohort': 'warmup' if callback < 242 else 'measured',
                    'wall_seconds': float(rows[callback, 0]),
                    'process_cpu_seconds': float(rows[callback, 1]),
                    'observed_cpu_before': int(rows[callback, 2]),
                    'observed_cpu_after': int(rows[callback, 3])})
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
    assert len(misses) == 5 and all(x['role'] == 'candidate' for x in misses)
    assert [x['callback_index_zero_based'] for x in misses] == [11, 12, 13, 14, 15]
    assert all(x['pair_index'] == 5 and x['cohort'] == 'warmup' for x in misses)
    for cohort in ('all_callbacks_including_cold', 'warmup', 'measured'):
        a, b = (recomputed[role][cohort]['wall'] for role in ('reference', 'candidate'))
        gates = {'deadline_count_no_worse': b['misses_ge_deadline'] <= a['misses_ge_deadline'],
                 'p99_no_worse': b['p99'] <= a['p99'], 'maximum_no_worse': b['max'] <= a['max'],
                 'absolute_zero_misses': b['misses_ge_deadline'] == 0,
                 'absolute_max_below_deadline': b['max'] < 128 / 44100,
                 'mean_headroom': b['mean'] <= .002, 'p99_headroom': b['p99'] <= .0024}
        assert gates == report['comparisons'][case]['gates'][cohort]
    return {'schema': 'voxshift-blocked34-stopped-timing-retention-check-v1',
            'case': case, 'rate': 44100, 'block': 128, 'deadline_seconds': 128 / 44100,
            'pairs': 6, 'timed_processes': 12, 'callback_rows': 27480,
            'callback_rows_per_process': 2290, 'warmup_rows_per_process': 242,
            'callback_columns': ['wall_seconds', 'process_cpu_seconds',
                                 'observed_cpu_before', 'observed_cpu_after'],
            'statistics_exactly_match_original_summary': True, 'cohorts': recomputed,
            'wall_deadline_misses': misses, 'observed_cpu_endpoints': endpoints,
            'untimed_remaining_cases': report['prospective_early_stop']['remaining_cases_not_timed'],
            'cpu_admission': False, 'retry': False,
            'limits': 'Whole-callback clocks and outside-callback CPU endpoints do not identify internal operation cost or CPU frequency. Cold misses and relative regressions remain failures.'}


def verify():
    out = ROOT / E
    index = json.loads((out / 'retention-index.json').read_text())
    for row in index['files']:
        assert sha256(ROOT / row['retained_path']) == row['exported_sha256']
    for row in index['generated_files']:
        assert sha256(ROOT / row['path']) == row['sha256']
    for row in index['authored_files']:
        assert sha256(ROOT / row['path']) == row['sha256']
    for row in index['protected_prior_records']:
        assert sha256(row['path']) == row['sha256']
    report = json.loads((out / 'summary.json').read_text())
    assert verify_timing(out / 'raw-timing', report) == json.loads((out / 'raw-timing-recomputed.json').read_text())
    children = json.loads((out / 'untimed-child-metadata.json').read_text())['children']
    assert len(children) == 80 and sum(x['callback_rows'] for x in children) == 183200
    for child in children:
        assert child['callback_row_template'] == [0, 0, -1, -1]
        assert child['cpu_boundary_template'] == [-1, -1]
        assert child['record_without_untimed_rows']['child_process']['returncode'] == 0
    assert report['preflight_counts']['independent_stereo_pitch_checks'] == 12
    assert report['preflight_counts']['total'] == 80
    assert all(report[k] for k in ('all_declared_preflights_completed',
        'all_untimed_output_pitch_gates_pass', 'all20_baseline32_candidate34_numeric_stream_gates_pass'))
    assert report['numerical_quality']['pass']
    scan([p for base in (ROOT / E, ROOT / R) for p in base.rglob('*') if p.is_file()])
    return {'pass': True, 'timed_rows': 27480, 'untimed_rows_lossless_template': 183200,
            'original_gates_and_stopped_status_preserved': True,
            'prior_qualification34_records_unchanged': True,
            'retained_text_privacy_scan_pass': True, 'capture_or_device_or_admission_calls': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        print(json.dumps(verify(), sort_keys=True))
        return
    existing = {str(p.relative_to(ROOT / E)) for p in (ROOT / E).rglob('*') if p.is_file()}
    assert existing <= {'README.md'}, 'Fresh evidence destination required'
    assert not (ROOT / R / 'capture').exists(), 'Fresh archived source destination required'
    protected = [identity(p) for p in PROTECTED]
    report = json.loads((CAPTURE / 'summary.json').read_text())
    process = json.loads((SOURCE / 'process-device34.json').read_text())
    outer = json.loads((SOURCE / 'outer-device-cohort34.json').read_text())
    assert process['returncode'] == outer['returncode'] == 0
    assert process['finalized_after_run_case_cleanup'] and outer['finalized_after_run_case_cleanup']
    assert report['cleanup_passed'] and report['finalized_after_cleanup']
    assert report['all_local_audio_workspaces_removed'] and len(report['case_cleanup']) == 20
    assert all(x['removed'] and not Path(x['workspace']).exists() for x in report['case_cleanup'].values())
    assert all(sha256(CAPTURE / n) == h for n, h in process['evidence_files'].items())
    assert all(sha256(SOURCE / n) == h for n, h in outer['frozen_source_hashes'].items())
    assert not (SOURCE / 'device-admission34.json').exists()
    index, mapping = [], []
    with audio_workspace() as scratch:
        stage = Path(scratch)

        def retain(source, relative, transform=None, exact=False):
            source = Path(source)
            assert source.is_file() and not source.is_symlink() and source.suffix in ALLOWED
            original = source.read_bytes()
            text = original.decode('utf-8')
            removed = []
            if source.suffix == '.json':
                value = json.loads(text)
                if transform:
                    value = transform(value)
                clean = legacy.public_json(value, removed)
                if removed or transform:
                    assert not exact, 'Timed records cannot be filtered or compacted'
                    text = json.dumps(clean, indent=2, allow_nan=False) + '\n'
            assert not legacy.CHAT_ID.search(text)
            target = stage / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(original if exact else text.encode())
            scan([target])
            if exact:
                assert sha256(target) == sha256(source)
            row = {'original_path': str(source), 'original_sha256': sha256(source),
                   'original_bytes': len(original), 'retained_path': str(relative),
                   'exported_sha256': sha256(target), 'exported_bytes': target.stat().st_size,
                   'retention': 'exact bytes' if target.read_bytes() == original else 'derived public metadata',
                   'transform': transform.__name__ if transform else 'public metadata filter only',
                   'omitted_fields': sorted(set(removed))}
            index.append(row)
            mapping.append({'source': str(source), 'destination': str(relative), 'transform': row['transform']})

        retain(CAPTURE / 'summary.json', E / 'summary.json', compact_summary)
        for source in sorted(CAPTURE.glob('*-pair*-*.json')):
            retain(source, E / 'raw-timing' / source.name, exact=True)
        timing = verify_timing(stage / E / 'raw-timing', report)
        write_json(stage / E / 'raw-timing-recomputed.json', timing)
        children = []
        for source in sorted(CAPTURE.glob('*-preflight.json')):
            value = json.loads(source.read_text())
            rows = value['metadata'].pop('callbacks')
            boundaries = value['metadata'].pop('cpu_boundaries')
            assert len(rows) == len(boundaries) == 2290
            assert all(row == [0, 0, -1, -1] for row in rows)
            assert all(pair == [-1, -1] for pair in boundaries)
            assert value['child_process']['returncode'] == 0
            removed = []
            value = legacy.public_json(value, removed)
            assert not removed
            children.append({'original': identity(source), 'record_without_untimed_rows': value,
                             'exported_record_canonical_json_sha256': legacy.array_description(value)['canonical_json_sha256'],
                             'callback_rows': len(rows), 'callback_row_template': [0, 0, -1, -1],
                             'cpu_boundary_template': [-1, -1],
                             'transform': 'Lossless constant-row representation; expand each template callback_rows times.'})
        assert len(children) == 80
        write_json(stage / E / 'untimed-child-metadata.json', {
            'schema': 'voxshift-blocked34-device80-untimed-derived-retention-v1',
            'children': children, 'represented_callback_rows': 183200,
            'originals_unchanged_and_retained_local': True})
        for source in sorted(CAPTURE.glob('*-baseline32-candidate34-bridge.json')):
            retain(source, E / 'incremental-bridges' / source.name, legacy.compact_quality)
        for source in sorted((CAPTURE / 'numerical-quality').rglob('*.json')):
            retain(source, E / 'quality' / source.relative_to(CAPTURE / 'numerical-quality'), legacy.compact_quality)
        names = ['device-plan34.json', 'root-inputs-device34.json', 'source-binding34.json',
                 'source-preparation34.json', 'source-freeze-sha256.txt',
                 'execution-manifest34.json', 'execution-binding34.json',
                 'device-metadata-self-validation34.json', 'completed-device34.json',
                 'process-device34.json', 'process-device34.log']
        names += [f'outer-device-{stage_name}34.{suffix}' for stage_name in
                  ('prepare', 'readiness', 'plan', 'cohort') for suffix in ('json', 'log')]
        for name in names:
            retain(SOURCE / name, E / 'bindings-and-processes' / name)
        for name in ['admit_blocked34.py', 'compare_blocked34.py', 'device34_policy.py',
                     'alternative_quality30.py', 'prepare_device34.py', 'adaptation-device34.diff']:
            retain(SOURCE / name, R / 'capture' / name, exact=True)
        retain(SOURCE / 'README.md', R / 'capture/README-source-checkpoint.md', exact=True)
        plan = json.loads((SOURCE / 'device-plan34.json').read_text())
        retain(plan['probe_source']['path'], R / 'capture/alternative_telemetry_probe.cpp', exact=True)
        retain(plan['probe_recipe']['path'], E / 'bindings-and-processes/probe-build30-production.json')
        retain(ROOT / 'research/blocked-pitch/qualification34/quality-policy/safe-unfitted-arithmetic-policy.json',
               R / 'quality-policy/safe-unfitted-arithmetic-policy.json', exact=True)
        omitted = []
        for name in ['DEVICE-START34.json', 'DEVICE-START34.template.json',
                     'device-authorization34.json', 'device-authorization34.template.json',
                     'execution-started34.json']:
            path = SOURCE / name
            omitted.append({'local_record_kind': name, 'local_sha256': sha256(path),
                            'reason': 'Authority/coordination record content remains local; hash only.'})
        generated = [E / 'raw-timing-recomputed.json', E / 'untimed-child-metadata.json',
                     E / 'publication-scan.json', R / 'publication-map.json']
        write_json(stage / R / 'publication-map.json', {
            'schema': 'voxshift-blocked34-device-publication-map-v1', 'sources': mapping,
            'compaction_implementation': identity(PRECEDENT),
            'excluded': ['audio/private material', 'authorization/START/claim/coordination records',
                         'SDK/framework/shared header bodies', 'binaries/environments/caches']})
        files = [p for p in stage.rglob('*') if p.is_file()]
        scan(files)
        write_json(stage / E / 'publication-scan.json', {
            'schema': 'voxshift-blocked34-device-publication-scan-v1', 'pass': True,
            'cross_chat_identifier_matches': 0, 'known_secret_pattern_matches': 0,
            'audio_binary_environment_shared_header_body_files': 0,
            'coordination_or_authorization_record_contents_exported': False,
            'timed_files_exact': 12, 'timed_rows_exact': 27480,
            'scope': 'Explicit regular UTF-8 text allow-list and shared predecessor secret patterns; no audio opened, capture, compiler, device, Git or admission call.'})
        write_json(stage / E / 'retention-index.json', {
            'schema': 'voxshift-blocked34-stopped-device-retention-index-v1',
            'retention_toolchain': toolchain(), 'publication_recipe': identity(__file__),
            'compaction_implementation': identity(PRECEDENT), 'files': index,
            'generated_files': [identity(stage / p) | {'path': str(p)} for p in generated],
            'authored_files': [identity(ROOT / p) | {'path': str(p)} for p in
                               (E / 'README.md', R / 'README.md', R / 'retain_device34.py')],
            'explicit_local_hash_only_omissions': omitted,
            'protected_prior_records': protected,
            'timed_callback_files_byte_exact': True, 'timed_callback_rows': 27480,
            'untimed_lossless_constant_rows': 183200, 'cpu_admission': False,
            'complete_cohort_admission_invoked': False,
            'originals_modified_or_cleaned': False,
            'scope': 'First actual device80 preflights then six alternating pairs for first declared case; stopped by unchanged prospective gate. Remaining19 cases untimed. Separate from qualification34 and response acceptance.'})
        for row in index:
            assert sha256(row['original_path']) == row['original_sha256']
        assert all(sha256(row['path']) == row['sha256'] for row in protected)
        scan([p for p in stage.rglob('*') if p.is_file()])
        for source in sorted(stage.rglob('*')):
            if source.is_file():
                target = ROOT / source.relative_to(stage)
                assert not target.exists(), 'Publication cannot overwrite maintained files'
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                assert sha256(target) == sha256(source)
    print(json.dumps(verify(), sort_keys=True))


if __name__ == '__main__':
    main()
