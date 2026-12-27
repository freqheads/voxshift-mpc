"""Retain the completed Opt40 screen and retire its unrun native benchmark.

Fixed historical paths only. No host, build, network, device or timing API.
All cleanup follows byte-for-byte archive verification and exact source hashes.
"""
from collections import Counter
import gzip
import hashlib
import io
import json
from pathlib import Path
import shutil
import stat
import tarfile

from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace

REPO = Path(__file__).resolve().parents[3]
ROOT = Path('/private/tmp/voxshift-opt40-device40/prepared01')
CAPTURES = ROOT / 'device36-pilot'
OUT = REPO / 'evidence/blocked-pitch/opt40/device-screen01'
NATIVE = REPO / 'evidence/blocked-pitch/opt40/native-bench01'
NATIVE_INPUTS = Path('/private/tmp/voxshift-opt40-bench/prepared01')
PRESERVATION = REPO / 'evidence/blocked-pitch/opt40/preservation01'
ARCHIVE = OUT / 'screening-payload.tar.gz'
AUDIT = OUT / 'audit01'
ROLES = ['baseline40', 'cache40', 'combined40']


def regular(path):
    assert not path.is_symlink() and stat.S_ISREG(path.stat().st_mode), str(path)


def identity(path):
    regular(path)
    return dict(path=str(path), bytes=path.stat().st_size, sha256=sha256(path))


def main():
    assert not ARCHIVE.exists() and not (OUT / 'retention.json').exists(), 'One historical retention only'
    assert (OUT / 'audit01').is_dir(), 'Independent audit is excluded and must remain untouched'
    plan = json.loads((ROOT / 'pilot-plan36.json').read_text())
    summary = json.loads((CAPTURES / 'summary.json').read_text())
    evaluation = json.loads((OUT / 'screening-evaluation.json').read_text())
    wrapper = json.loads((OUT / 'wrapper-run.json').read_text())
    assert plan['role_order'] == ROLES and len(plan['cases']) == 4
    assert summary['finalized'] and summary['cleanup_passed'] and summary['owned_remote_directory_removed'] and summary['remote_closed']
    assert not summary.get('retained_remote_for_review') and not summary.get('error') and not summary.get('cleanup_error')
    assert wrapper['status'] == 'complete24_screen_within_root_window_descriptive_only' and wrapper['elapsed_seconds'] <= 300
    assert evaluation['status'] == 'complete_screen_descriptive_only' and len(evaluation['captures']) == 24
    assert evaluation['own_and_cross_role_complete_output_controls_FP_exact'] and not any(evaluation['role_callback_gate'].values())
    matrix, counts = [], Counter()
    for case in plan['cases']:
        common = None
        for role in ROLES:
            for mode in ['own-oracle', 'paced']:
                tag = case['id'] + '-' + role + '-' + mode
                entry = json.loads((CAPTURES / (tag + '.json')).read_text())
                metadata = CAPTURES / (tag + '.metadata.json')
                meta = json.loads(metadata.read_text())
                assert entry['status'] == 'completed' and entry['returncode'] == 0 and entry['metadata.json']['sha256'] == sha256(metadata)
                assert meta['callbacks'] == len(meta['rows']) == case['frames'] // 128 and all(len(row) == 12 for row in meta['rows'])
                stable = dict(output_sha256=entry['output_sha256'], controls=meta['controls'], fp=meta['fp_environment'])
                if common is None:
                    common = stable
                assert stable == common
                counts[(role, mode)] += len(meta['rows'])
                matrix.append(dict(case=case['id'], role=role, mode=mode, rows=len(meta['rows']),
                                   metadata_member='captures/' + metadata.name, output_sha256=entry['output_sha256']))
    assert len(matrix) == 24 and sum(counts.values()) == 20694
    assert all(counts[(role, mode)] == 3449 for role in ROLES for mode in ['own-oracle', 'paced'])
    assert len(list(CAPTURES.iterdir())) == 97 and all(p.is_file() for p in CAPTURES.iterdir())
    assert sha256(NATIVE / 'plan.json') == '2b2846992e648178de4989d965a8e398f387a9b5e6179bf7faade0fdc2a6e38a'
    assert not (NATIVE / 'result.json').exists() and not (NATIVE / 'raw').exists(), 'Native timing must remain unrun'
    shutil.copyfile(__file__, OUT / 'device40_retain.py')
    prior_manifest = OUT / 'retained-manifest.json'
    shutil.copyfile(prior_manifest, OUT / 'history/retained-manifest-before-device-retention.json')
    members = {}
    for path in sorted(OUT.rglob('*')):
        if path.is_file() and not path.is_relative_to(AUDIT) and path != prior_manifest:
            members['evidence/' + str(path.relative_to(OUT))] = path
    for path in sorted(CAPTURES.iterdir()):
        members['captures/' + path.name] = path
    for name in ['pilot-plan36.json', 'pilot-prepare36.json', 'pilot-acceptance36.json', 'pilot-started36.json',
                 'tools40-binding.json', 'guard.sh', 'controller40-root-readiness.py']:
        members['controller-state/' + name] = ROOT / name
    originals = {name: identity(path) for name, path in members.items()}
    assert all(Path(name).suffix not in ['.so', '.dylib', '.npy', '.wav', '.aif', '.aiff', '.flac'] for name in members)
    with ARCHIVE.open('xb') as raw:
        with gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode='w', format=tarfile.PAX_FORMAT) as archive:
                for name in sorted(members):
                    path = members[name]
                    data = path.read_bytes()
                    assert hashlib.sha256(data).hexdigest() == originals[name]['sha256']
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    info.mode = 0o644
                    info.uid = info.gid = info.mtime = 0
                    archive.addfile(info, io.BytesIO(data))
    verified = {}
    with audio_workspace() as verification:
        with tarfile.open(ARCHIVE, 'r:gz') as archive:
            entries = archive.getmembers()
            assert len(entries) == len(members) and {e.name for e in entries} == set(members)
            for entry in entries:
                assert entry.isfile() and not Path(entry.name).is_absolute() and '..' not in Path(entry.name).parts
                data = archive.extractfile(entry).read()
                expected = originals[entry.name]
                assert len(data) == expected['bytes'] and hashlib.sha256(data).hexdigest() == expected['sha256']
                target = verification / entry.name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                assert sha256(target) == expected['sha256']
                verified[entry.name] = dict(bytes=len(data), sha256=expected['sha256'])
        for row in matrix:
            meta = json.loads((verification / row['metadata_member']).read_text())
            assert len(meta['rows']) == row['rows']
    assert not verification.exists()
    retention = dict(schema='voxshift-opt40-device-screen-retention-v1', status='lossless_archive_fully_verified_before_cleanup',
        archive=dict(path=ARCHIVE.name, sha256=sha256(ARCHIVE), bytes=ARCHIVE.stat().st_size, members=len(members)),
        original_member_files=originals, verified_members=verified, captures=matrix,
        raw_callback_rows=20694, paced_callback_rows=10347, captures_retained=24,
        all_cold_quiet_reentry_and_CPUs_preserved=True, no_clock_fitting_or_filtering=True,
        archive_contains_source_and_scalars_only=True, verification_workspace_removed=True,
        excluded_independent_audit=str(AUDIT), active_ARM_artifacts='arm-active-artifacts.json')
    write_json(OUT / 'retention.json', retention)
    # The exact requested native artifact/input list is verified before unlink.
    native_plan = json.loads((NATIVE / 'plan.json').read_text())
    native_removals = []
    assert {p.name for p in NATIVE_INPUTS.iterdir()} == {Path(c['input']['path']).name for c in native_plan['cases']}
    for case in native_plan['cases']:
        path = Path(case['input']['path'])
        assert path.parent == NATIVE_INPUTS and identity(path) == case['input']
        native_removals.append(identity(path))
    archived = json.loads((PRESERVATION / 'compaction.json').read_text())['archive']
    assert sha256(PRESERVATION / archived['path']) == archived['sha256']
    for name in ['cache01', 'combined01']:
        source = Path('/private/tmp/voxshift-opt40-harness') / name / 'result.json'
        durable = PRESERVATION / 'runs' / name / 'result.json'
        assert sha256(source) == sha256(durable)
        receipt = json.loads(durable.read_text())
        assert receipt['status'] == 'all17_and_all20_full_consumer_outputs_controls_fp_exact'
        for artifact in receipt['retained_artifacts'].values():
            path = Path(artifact['path'])
            assert path.parent == source.parent / 'native-libraries' and identity(path) == artifact
            native_removals.append(identity(path))
    assert len(native_removals) == 12
    for name in ['cache01', 'combined01']:
        folder = Path('/private/tmp/voxshift-opt40-harness') / name / 'native-libraries'
        assert {str(p) for p in folder.iterdir()} == {v['path'] for v in native_removals if Path(v['path']).parent == folder}
    write_json(NATIVE / 'retirement-plan.json', dict(schema='voxshift-opt40-native-retirement-plan-v1',
        status='authorized_exact_paths_verified_before_removal', exact_files=native_removals,
        reason='Root explicitly retired the unrun native pacing study and its eight disposable harness artifacts.'))
    for item in native_removals:
        path = Path(item['path'])
        assert identity(path) == item
        path.unlink()
    NATIVE_INPUTS.rmdir()
    for name in ['cache01', 'combined01']:
        folder = Path('/private/tmp/voxshift-opt40-harness') / name / 'native-libraries'
        assert not any(folder.iterdir())
        folder.rmdir()
    retirement = dict(schema='voxshift-opt40-native-benchmark-retirement-v1', status='retired_unrun_no_START_no_captures',
        reason='Root explicitly retired this prepared study after completion of the separate standalone ARM screen.',
        frozen_plan=identity(NATIVE / 'plan.json'), frozen_recipe=identity(NATIVE / 'used-bench40.py'),
        prepared_capture_count=48, actual_captures=0, actual_CPU_timing_results=0, START_occurred=False,
        retired_native_result_absent=not (NATIVE / 'result.json').exists(),
        qualified_source_and_full_preservation_receipts_preserved=True,
        preservation_archive=dict(path=str(PRESERVATION / archived['path']), sha256=archived['sha256']),
        exact_removed_files=native_removals, removed_bytes=sum(v['bytes'] for v in native_removals),
        every_removed_path_absent=all(not Path(v['path']).exists() for v in native_removals),
        environments_Git_original_failures_and_rollback_untouched=True)
    write_json(NATIVE / 'retirement.json', retirement)
    write_json(OUT / 'native-benchmark-retirement.json', retirement)
    # Delete only archived, verified duplicates. The audit is never a candidate.
    keep = {'README.md', 'screening-evaluation.json', 'screening-summary.json', 'wrapper-run.json', 'release01.json',
            'root-preflight01.json', 'final-preflight.json', 'arm-active-artifacts.json'}
    planned = {name: item for name, item in originals.items() if name.startswith('captures/') or
               (name.startswith('evidence/') and str(members[name].relative_to(OUT)) not in keep and
                not members[name].is_relative_to(OUT / 'coordination'))}
    write_json(OUT / 'cleanup-plan.json', dict(schema='voxshift-opt40-device-duplicate-cleanup-plan-v1',
        status='archive_verified_before_exact_duplicate_removal', exact_files=planned,
        excluded_audit=str(AUDIT), active_ARM_artifacts='arm-active-artifacts.json'))
    removed = []
    for name, path in members.items():
        if name.startswith('captures/') or (name.startswith('evidence/') and
                str(path.relative_to(OUT)) not in keep and not path.is_relative_to(OUT / 'coordination')):
            assert not path.is_relative_to(AUDIT) and identity(path) == originals[name]
            removed.append(dict(**originals[name], archive_member=name))
            path.unlink()
    CAPTURES.rmdir()
    for folder in sorted([p for p in OUT.rglob('*') if p.is_dir() and not p.is_relative_to(AUDIT)],
                         key=lambda p: len(p.parts), reverse=True):
        if not any(folder.iterdir()):
            folder.rmdir()
    active = json.loads((OUT / 'arm-active-artifacts.json').read_text())['artifacts']
    assert len(active) == 4 and all(identity(Path(item['path'])) == item for item in active.values())
    cleanup = dict(schema='voxshift-opt40-device-screen-cleanup-v1', status='verified_duplicate_cleanup_complete',
        exact_removed_duplicate_files=removed, removed_duplicate_bytes=sum(v['bytes'] for v in removed),
        every_removed_path_absent=all(not Path(v['path']).exists() for v in removed),
        completed_capture_directory_removed=not CAPTURES.exists(),
        retained_active_ARM_artifacts=active, active_ARM_artifact_count=4,
        retained_small_controller_state='Original small plan/preparation/acceptance/binding, derived policy/guard and single-use marker remain beside active ARM binaries; the completed run is not rerunnable.',
        independent_audit_untouched=True, verification_workspace_removed=True,
        no_device_network_build_or_timing_action=True)
    write_json(OUT / 'cleanup.json', cleanup)
    print(json.dumps(dict(archive=str(ARCHIVE), archive_bytes=ARCHIVE.stat().st_size,
        archived_members=len(members), all24_captures_and20694_rows_verified=True,
        native_files_removed=len(native_removals), native_removed_bytes=retirement['removed_bytes'],
        duplicate_files_removed=len(removed), active_ARM_artifacts=4, audit_untouched=True)))


if __name__ == '__main__':
    main()
