"""Remove only the completed response34 trace arrays bound by capture metadata."""
from pathlib import Path
import json
import os
import shutil
import stat
import sys
import time

from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[3]
SOURCE = Path('/private/tmp/voxshift-blocked34-response-qualification')
PRODUCTION = SOURCE / 'response-production34'
TRACES = PRODUCTION / 'observations'
OUT = ROOT / 'evidence/blocked-pitch/response34/cleanup'
RETAINED = ROOT / 'evidence/blocked-pitch/response34/production/capture-metadata.json'
SUMMARY_SHA = '391c6e792007efc205e2ed4aa301396a0850e297ecc98e8c7b92cc430a8c2a1c'
PARENT_SHA = '1e66666d898f030017cf5baccd6c2f37f8b1f2df17a8d7220013695c1c075148'


def identity(path):
    path = Path(path)
    return {'path': str(path), 'sha256': sha256(path), 'bytes': path.stat().st_size}


def main():
    if sys.argv[1:] != ['--root-authorized-trace-arrays-only']:
        raise ValueError('Exact authorized cleanup action required')
    OUT.mkdir(parents=True, exist_ok=False)
    plan_path = OUT / 'trace-array-removal-plan.json'
    results_path = OUT / 'trace-array-removal-results.jsonl'
    receipt_path = OUT / 'trace-array-cleanup.json'
    summary_path = PRODUCTION / 'summary.json'
    parent_path = SOURCE / 'root-native-response-process34.json'
    assert sha256(summary_path) == SUMMARY_SHA and sha256(parent_path) == PARENT_SHA
    summary = json.loads(summary_path.read_text())
    parent = json.loads(parent_path.read_text())
    retained = json.loads(RETAINED.read_text())
    assert summary['source_unchanged'] is True and summary['scratch_removed'] is True and summary['audio_retained'] is False
    assert len(summary['cases']) == 90 and len(retained['records']) == 540
    assert [row['stage'] for row in parent['steps']] == ['prepare', 'production']
    assert all(row['returncode'] == 0 and row['argv'] == row['actual_completed_process_args']
               and row['finalized_after_run_case_cleanup'] is True for row in parent['steps'])
    assert TRACES.resolve(strict=True) == TRACES and not TRACES.is_symlink()
    planned = []
    for record in retained['records']:
        metadata_path = Path(record['original_path'])
        assert metadata_path.parent == PRODUCTION / 'captures' and metadata_path.suffix == '.json'
        assert not metadata_path.is_symlink() and sha256(metadata_path) == record['original_sha256']
        metadata = json.loads(metadata_path.read_text())
        assert metadata == record['metadata']
        for suffix, field in (('.observations', 'observations_sha256'),
                              ('.observations.nodes.f64', 'nodes_sha256')):
            path = TRACES / (metadata_path.stem + suffix)
            before = path.lstat()
            assert stat.S_ISREG(before.st_mode) and not path.is_symlink()
            digest = sha256(path)
            assert digest == metadata[field]
            planned.append({'path': str(path), 'sha256': digest, 'bytes': before.st_size,
                            'allocated_blocks_bytes': before.st_blocks * 512,
                            'device': before.st_dev, 'inode': before.st_ino,
                            'mtime_ns': before.st_mtime_ns,
                            'capture_metadata': {'path': str(metadata_path), 'sha256': record['original_sha256']},
                            'capture_hash_field': field})
    assert len(planned) == 1080 and len({row['path'] for row in planned}) == 1080
    assert sum(row['bytes'] for row in planned) == 878138008
    actual = {str(path) for path in TRACES.iterdir()
              if stat.S_ISREG(path.lstat().st_mode) and not path.is_symlink()}
    assert actual == {row['path'] for row in planned}
    free_before = shutil.disk_usage(TRACES).free
    plan = {'schema': 'voxshift-blocked34-fixed-trace-array-removal-plan-v1',
            'toolchain': toolchain(), 'created_unix': time.time(),
            'scope': 'Only1080 completed generated observation/node sample-array payloads. No metadata, curves, source, user audio, environment or qualification34 path is selected.',
            'prerequisites': {'summary': identity(summary_path), 'parent': identity(parent_path),
                              'retained_capture_metadata': identity(RETAINED),
                              'source_unchanged': True, 'audio_scratch_removed': True,
                              'both_parent_stages_zero_exit_and_finalized_cleanup': True},
            'files': planned, 'count': 1080, 'logical_bytes': 878138008,
            'allocated_blocks_bytes': sum(row['allocated_blocks_bytes'] for row in planned),
            'filesystem_free_before': free_before}
    write_json(plan_path, plan)
    report = {'schema': 'voxshift-blocked34-trace-array-cleanup-v1', 'status': 'running',
              'started_unix': time.time(), 'plan': identity(plan_path),
              'deleted_count': 0, 'deleted_logical_bytes': 0,
              'errors': [], 'raw_curve_JSON_and_capture_metadata_preserved': True,
              'reproducible_from_archived_response_recipe': True}
    write_json(receipt_path, report)
    try:
        with results_path.open('x') as stream:
            for row in planned:
                path = Path(row['path'])
                result = {'path': row['path'], 'expected_sha256': row['sha256'], 'bytes': row['bytes']}
                try:
                    before = path.lstat()
                    assert stat.S_ISREG(before.st_mode) and not path.is_symlink()
                    assert (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) == (row['device'], row['inode'], row['bytes'], row['mtime_ns'])
                    assert sha256(path) == row['sha256']
                    path.unlink()
                    assert not path.exists() and not path.is_symlink()
                    result.update(status='deleted_exact_verified_regular_payload', missing_after=True)
                    report['deleted_count'] += 1
                    report['deleted_logical_bytes'] += row['bytes']
                except BaseException as error:
                    result.update(status='not_deleted_error_retained', error_type=type(error).__name__)
                    report['errors'].append({'path': row['path'], 'error_type': type(error).__name__})
                    raise
                finally:
                    stream.write(json.dumps(result, sort_keys=True, allow_nan=False) + '\n')
                    stream.flush()
                    os.fsync(stream.fileno())
    finally:
        missing = sum(not Path(row['path']).exists() and not Path(row['path']).is_symlink() for row in planned)
        report.update(ended_unix=time.time(), missing_planned_paths=missing,
                      remaining_planned_paths=len(planned) - missing,
                      unexpected_remaining_directory_entries=sum(1 for _ in TRACES.iterdir()),
                      filesystem_free_after=shutil.disk_usage(TRACES).free,
                      source_summary_unchanged=sha256(summary_path) == SUMMARY_SHA,
                      parent_receipt_unchanged=sha256(parent_path) == PARENT_SHA,
                      results=identity(results_path) if results_path.exists() else None)
        report['filesystem_free_delta_observed'] = report['filesystem_free_after'] - free_before
        report['status'] = 'completed_exact_trace_array_cleanup' if (report['deleted_count'] == missing == 1080 and not report['errors']) else 'incomplete_retained_cleanup'
        report['physical_space_note'] = 'Deleted logical bytes are verified by exact pre-unlink file sizes. Observed filesystem free delta is recorded separately and may include concurrent filesystem activity or APFS sharing.'
        write_json(receipt_path, report)
    assert report['status'] == 'completed_exact_trace_array_cleanup'
    print(json.dumps({'deleted_payloads': report['deleted_count'],
                      'deleted_logical_bytes': report['deleted_logical_bytes'],
                      'missing_planned_paths': report['missing_planned_paths'],
                      'remaining_planned_paths': report['remaining_planned_paths']}))


if __name__ == '__main__':
    main()
