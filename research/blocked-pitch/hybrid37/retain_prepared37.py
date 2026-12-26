"""Close the completed five-case Prepared37 run without new audio/device work.

This fixed historical recipe retains every raw scalar timing row and exact
capture record. DSP Lab supplies provenance, atomic JSON and owned verification
scratch. It is not an archive/cleanup framework and accepts no arbitrary roots.
"""
from collections import Counter
import gzip
import io
import json
from pathlib import Path
import shutil
import tarfile

from dsp_lab.provenance import ArtifactSnapshot, sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace


REPO = Path(__file__).resolve().parents[3]
TEMP = Path('/private/tmp/voxshift-hybrid37')
CAPTURE = TEMP / 'prepared-device37'
ANALYSIS = TEMP / 'prepared-row-analysis03'
OUT = REPO / 'evidence/blocked-pitch/hybrid37/prepared-device37'
AUDIT = REPO / 'measurements/blocked-pitch/hybrid37/prepared37-private-audit'
PRIVATE = ('root-release37.json', 'pilot-started36.json', 'device-window-END37.json')
CASES = ('primary-continuous20', 'primary-silence60',
         'secondary-continuous20', 'secondary-silence60',
         'supplementary-65-continuous20')
ROLES = ('reference37', 'prepared37')


def main():
    assert CAPTURE.resolve(strict=True) == CAPTURE
    assert ANALYSIS.resolve(strict=True) == ANALYSIS
    assert not OUT.exists(), 'Retained Prepared37 evidence must not be overwritten'
    assert not AUDIT.exists(), 'Private audit must not be overwritten'
    captures = CAPTURE / 'device36-pilot'
    source_files = sorted(p for root in (CAPTURE, ANALYSIS)
                          for p in root.rglob('*') if p.is_file())
    assert all(not p.is_symlink() for p in source_files)
    assert all(not p.is_symlink() for root in (CAPTURE, ANALYSIS)
               for p in root.rglob('*'))
    originals = {p: {'bytes': p.stat().st_size, 'sha256': sha256(p)} for p in source_files}
    plan = json.loads((CAPTURE / 'pilot-plan36.json').read_text())
    verdict = json.loads((CAPTURE / 'prepared-diagnostic37.json').read_text())
    assert tuple(case['id'] for case in plan['cases']) == CASES
    assert tuple(plan['role_order']) == ROLES
    assert verdict['captures_validated'] == 20 and verdict['own_pairs_validated'] == 10
    assert verdict['all_cross_role_signal_gates_passed_before_performance_scoring'] is True
    assert verdict['finite_diagnostic_gate_passed'] is False
    assert verdict['full_workload_qualified'] is False
    assert verdict['roles']['reference37']['wall_cost_misses'] == 218
    assert verdict['roles']['prepared37']['wall_cost_misses'] == 530
    summary = json.loads((captures / 'summary.json').read_text())
    assert summary['cleanup_passed'] is True and summary['finalized'] is True
    assert summary['owned_remote_directory_removed'] is True and summary['remote_closed'] is True
    assert not summary.get('retained_remote_for_review')
    assert not summary.get('error') and not summary.get('cleanup_error')

    # Verify the exact historical matrix and retain every own/paced row, not
    # just missed callbacks or CPU-conditioned groups.
    matrix = []
    counts = Counter()
    row_columns = None
    for case in plan['cases']:
        for role in ROLES:
            for mode in ('own-oracle', 'paced'):
                tag = case['id'] + '-' + role + '-' + mode
                metadata = captures / (tag + '.metadata.json')
                entry = captures / (tag + '.json')
                value = json.loads(metadata.read_text())
                control = json.loads(entry.read_text())
                assert control['status'] == 'completed' and control['returncode'] == 0
                assert control['metadata.json']['sha256'] == originals[metadata]['sha256']
                assert value['rate'] == 44100 and value['block'] == 128
                assert value['frames'] == case['frames']
                assert value['callbacks'] == len(value['rows']) == case['frames'] // 128
                assert all(len(row) == 12 for row in value['rows'])
                if row_columns is None:
                    row_columns = value['row_columns']
                assert value['row_columns'] == row_columns
                counts[(role, mode)] += len(value['rows'])
                matrix.append({'case': case['id'], 'role': role, 'mode': mode,
                               'rows': len(value['rows']),
                               'member': 'prepared-device37/device36-pilot/' + metadata.name,
                               'sha256': originals[metadata]['sha256']})
    assert all(counts[(role, mode)] == 64777 for role in ROLES
               for mode in ('own-oracle', 'paced'))
    assert len(list(captures.glob('*.metadata.json'))) == 20

    OUT.mkdir(parents=True)
    AUDIT.mkdir(parents=True)
    audit_entries = []
    for name in PRIVATE:
        source = CAPTURE / name
        target = AUDIT / name
        shutil.copyfile(source, target)
        assert sha256(target) == originals[source]['sha256']
        audit_entries.append({'name': name, **originals[source]})
    write_json(AUDIT / 'retention.json', {
        'schema': 'voxshift-prepared37-private-audit-retention-v1',
        'scope': 'Private cross-chat release and START/END records; ignored, not public evidence.',
        'entries': audit_entries,
    })

    # Only the release itself contains private owner-ACK records. All capture
    # files contain scalar synthetic metadata, no audio or private resources.
    members = [(p, p.relative_to(TEMP).as_posix()) for p in source_files
               if not (p.parent == CAPTURE and p.name in PRIVATE)
               and p.name != 'probe37-arm64']
    recipe_paths = {
        'fixture-source.py': Path(plan['fixture_source']['path']),
        'observation-adapter.py': Path(plan['observation_adapter']['path']),
        'remote-adapter.py': Path(plan['remote_adapter']['path']),
        'probe-source.cpp': Path(json.loads((CAPTURE / 'probe37-build.json').read_text())['source']['path']),
        'prepare_prepared_device37.py': REPO / 'research/blocked-pitch/hybrid37/prepare_prepared_device37.py',
        'prepared_device37.py': REPO / 'research/blocked-pitch/hybrid37/prepared_device37.py',
        'prepared-device-guard37.sh': REPO / 'research/blocked-pitch/hybrid37/prepared-device-guard37.sh',
        'analyze_prepared_device37.py': REPO / 'research/blocked-pitch/hybrid37/analyze_prepared_device37.py',
        'retain_prepared37.py': Path(__file__).resolve(),
    }
    members += [(p, 'recipes/' + name) for name, p in recipe_paths.items()]
    members.sort(key=lambda pair: pair[1])
    entries = []
    archive = OUT / 'scalar-records.tar.gz'
    with ArtifactSnapshot() as snapshot:
        for source, member in members:
            assert source.is_file() and not source.is_symlink()
            identity = snapshot.identity(source)
            entries.append({'member': member, 'source': str(source),
                            'bytes': source.stat().st_size, 'sha256': identity['sha256']})
        # Zero gzip/tar timestamps make this exact fixed-input recipe repeatable.
        with archive.open('xb') as raw:
            with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as compressed:
                with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as bundle:
                    for (source, member), entry in zip(members, entries):
                        data = source.read_bytes()
                        assert snapshot.sha256(source) == entry['sha256']
                        header = tarfile.TarInfo(member)
                        header.size = len(data)
                        header.mode = 0o644
                        header.mtime = 0
                        bundle.addfile(header, io.BytesIO(data))
    archive_sha = sha256(archive)
    verified = []
    with audio_workspace() as work:
        with tarfile.open(archive, mode='r:gz') as bundle:
            items = bundle.getmembers()
            assert len(items) == len(entries)
            assert [m.name for m in items] == [e['member'] for e in entries]
            for member, entry in zip(items, entries):
                assert member.isfile() and member.size == entry['bytes']
                target = work / member.name
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.extractfile(member) as source, target.open('xb') as out:
                    shutil.copyfileobj(source, out)
                assert sha256(target) == entry['sha256']
                verified.append(member.name)
        # The same scalar row totals must be visible after actual decompression.
        archived_counts = Counter()
        for cell in matrix:
            value = json.loads((work / cell['member']).read_text())
            assert value['row_columns'] == row_columns and len(value['rows']) == cell['rows']
            archived_counts[(cell['role'], cell['mode'])] += len(value['rows'])
        assert archived_counts == counts
    assert sha256(archive) == archive_sha

    for source, target in (
        (ANALYSIS / 'REPORT.md', OUT / 'REPORT.md'),
        (ANALYSIS / 'concise-summary.json', OUT / 'concise-summary.json'),
        (CAPTURE / 'prepared-diagnostic37.json', OUT / 'prepared-diagnostic37.json'),
        (CAPTURE / 'pilot-plan36.json', OUT / 'pilot-plan36.json'),
        (CAPTURE / 'pilot-acceptance36.json', OUT / 'pilot-acceptance36.json'),
        (CAPTURE / 'probe37-build.json', OUT / 'probe37-build.json'),
    ):
        shutil.copyfile(source, target)
        assert sha256(target) == originals[source]['sha256']
    (OUT / 'README.md').write_text(
        '# Prepared37 retained device diagnostic\n\n'
        'Both roles fail the unchanged callback gate. All twenty full-output, '
        'control and FP capture checks passed before performance scoring. '
        'This finite synthetic SDK run does not establish installed-host, '
        'listening, physical-delay or production admission.\n\n'
        '| Paced role | Cold-inclusive callbacks | Wall-cost misses | Maximum wall cost |\n'
        '| --- | ---: | ---: | ---: |\n'
        '| reference37 | 64,777 | 218 | 6.420928 ms |\n'
        '| prepared37 | 64,777 | 530 | 6.239799 ms |\n\n'
        'The 44.1 kHz / 128-frame period is 2.902494331 ms; the unchanged '
        'maximum-with-headroom gate is 2.321995465 ms. No startup, silence, '
        'CPU or migration group is removed from admission. Endpoint placement '
        'is unequal and does not establish a causal speedup.\n\n'
        '`scalar-records.tar.gz` retains all 20 exact metadata files: five '
        'cases, two roles and paced/own-oracle modes, totaling 259,108 raw '
        'scalar rows. Every member was decompressed and matched to its '
        'original SHA-256 and byte count before source cleanup. The archive '
        'also keeps exact capture records, historical analysis, plan, '
        'acceptance, compiler/dependency receipts and source recipes. '
        'No audio or probe binary is included.\n\n'
        'Archive SHA-256: `' + archive_sha + '`.\n\n'
        '`retention.json` maps every original source path to its archive member '
        'and hash; the immutable JSON retains historical absolute paths. '
        '`REPORT.md` and `concise-summary.json` are exact copies of the '
        'historical offline analysis. References there to untouched temporary '
        'rows describe the analysis time: their complete contents now survive '
        'in the verified archive, and the duplicate completed roots have been '
        'removed as listed in `cleanup.json`. The exact observer, fixture '
        'and analysis source snapshots are under `recipes/` in the archive.\n\n'
        'Private cross-chat release/START/END records remain only under '
        'ignored `measurements/blocked-pitch/hybrid37/prepared37-private-audit`; '
        'their contents are excluded from public evidence. Shared worktrees, '
        'consumer builds, environments, private/user audio and retained '
        'release/rollback packages were not touched.\n')
    manifest = {
        'schema': 'voxshift-prepared37-lossless-scalar-retention-v1',
        'status': 'archive_verified_before_source_cleanup',
        'archive': {'path': str(archive.relative_to(REPO)), 'sha256': archive_sha,
                    'bytes': archive.stat().st_size},
        'members': entries, 'member_count': len(entries), 'matrix': matrix,
        'row_columns': row_columns, 'raw_metadata_files': 20,
        'rows_per_role_per_mode': 64777, 'raw_rows_total': 259108,
        'five_cases_all_both_roles_both_modes_preserved': True,
        'verified_by': 'Every member decompressed in DSP Lab audio_workspace and matched exact original SHA256/size; all20 row counts/column schemas rechecked.',
        'failed_gate_retained': True, 'finite_diagnostic_gate_passed': False,
        'scope': 'Scalar synthetic metadata and exact historical recipes only; no audio, binaries, private ACK content or installed-app qualification.',
        'historical_active_marker': 'The completed controller summary retains its last capture tag in active; finalized/remote_closed/owned_remote_directory_removed and cleanup_passed establish completion. The stale annotation is preserved byte for byte, not treated as a live process.',
        'private_audit': 'Private release/START/END retained separately under ignored measurements; contents excluded from this archive.',
        'disposable_probe_binary': {'path': str(CAPTURE / 'probe37-arm64'),
                                    **originals[CAPTURE / 'probe37-arm64']},
        'retention_tools': toolchain(),
        'retention_recipe_sha256': sha256(__file__),
        'shared_helpers': ['dsp_lab.provenance.ArtifactSnapshot', 'sha256', 'write_json',
                           'dsp_lab.workspace.audio_workspace'],
    }
    write_json(OUT / 'retention.json', manifest)

    # Exact completed roots only; root owns all shared worktrees/consumer builds.
    # Stop on an unexpected file or any changed source rather than widening scope.
    current = sorted(p for root in (CAPTURE, ANALYSIS) for p in root.rglob('*') if p.is_file())
    assert current == source_files
    for source in source_files:
        assert not source.is_symlink() and sha256(source) == originals[source]['sha256']
    cleanup = {'schema': 'voxshift-prepared37-exact-owned-cleanup-v1',
               'status': 'in_progress', 'verified_archive_sha256': archive_sha,
               'removed_files': [], 'removed_directories': [], 'removed_bytes': 0,
               'untouched': 'All other roots, source/Git stores, shared worktrees, consumer builds, environments, private audio and retained releases/rollback packages.'}
    try:
        for source in source_files:
            source.unlink()
            cleanup['removed_files'].append(str(source))
            cleanup['removed_bytes'] += originals[source]['bytes']
        directories = sorted((p for root in (CAPTURE, ANALYSIS)
                              for p in root.rglob('*') if p.is_dir()),
                             key=lambda p: len(p.parts), reverse=True)
        for directory in directories + [CAPTURE, ANALYSIS]:
            directory.rmdir()
            cleanup['removed_directories'].append(str(directory))
        cleanup['status'] = 'completed'
        cleanup['removed_file_count'] = len(cleanup['removed_files'])
        cleanup['exact_roots_absent'] = not CAPTURE.exists() and not ANALYSIS.exists()
        assert cleanup['exact_roots_absent']
    finally:
        write_json(OUT / 'cleanup.json', cleanup)
    manifest['status'] = 'archive_verified_and_exact_owned_sources_cleaned'
    write_json(OUT / 'retention.json', manifest)
    print(json.dumps({'retained': str(OUT), 'archive_sha256': archive_sha,
                      'archive_bytes': archive.stat().st_size,
                      'members_verified': len(verified), 'raw_rows': 259108,
                      'removed_files': cleanup['removed_file_count'],
                      'removed_bytes': cleanup['removed_bytes'],
                      'exact_roots_absent': cleanup['exact_roots_absent']}))


if __name__ == '__main__':
    main()
