"""Remove three superseded Host38 preparation roots after complete retention.

The workspace's actual installed-UI candidate, rollback and every measurement
tree remain untouched. This fixed recipe verifies old archive coverage, adds
unique missing text, retains every deleted identity and removes no shared root.
"""
import gzip
import io
import json
from pathlib import Path
import shutil
import tarfile

from dsp_lab.provenance import ArtifactSnapshot, sha256, write_json
from dsp_lab.workspace import audio_workspace


REPO = Path(__file__).resolve().parents[3]
TEMP = Path('/private/tmp/voxshift-host38')
ROOTS = tuple(TEMP / name for name in ('consumer38', 'consumer38-tools01', 'package38-finalization01'))
PREP = REPO / 'evidence/blocked-pitch/host38/preparation01'
OUT = PREP / 'completed-scratch-closeout'
FINAL_UI = REPO / 'evidence/blocked-pitch/host38/installed-ui-preparation02'
TEXT = {'.json', '.jsonl', '.py', '.h', '.hpp', '.cpp', '.d', '.xml', '.log', '.txt', '.md', '.sh', '.svg', '.patch'}
EXPECTED_CANDIDATE = '13294cab9f3fac7fdf1d0392492bf45b2b1a5362b0e16178e4bf9a39adb3cf15'


def main():
    if OUT.exists():
        raise RuntimeError('Completed closeout must not be overwritten')
    for root in ROOTS:
        assert root.resolve(strict=True) == root and not (root / '.git').exists()
        assert all(not p.is_symlink() for p in root.rglob('*'))
    package_proof = json.loads((FINAL_UI / 'composition.json').read_text())
    rollback_proof = json.loads((FINAL_UI / 'rollback-verification.json').read_text())
    candidate = Path(package_proof['archive']['path'])
    rollback = Path(rollback_proof['rollback_zip']['path'])
    workspace_measurements = (REPO / 'measurements').resolve(strict=True)
    assert candidate.resolve(strict=True).is_relative_to(workspace_measurements)
    assert rollback.resolve(strict=True).is_relative_to(workspace_measurements)
    candidate_sha, rollback_sha = sha256(candidate), sha256(rollback)
    assert candidate_sha == package_proof['archive']['sha256'] == EXPECTED_CANDIDATE
    assert rollback_sha == rollback_proof['rollback_zip']['sha256'] and rollback_sha.startswith('906b1372')
    assert len(package_proof['files']) == 535
    old = json.loads((PREP / 'retention.json').read_text())
    old_archive = REPO / old['archive']['path']
    assert sha256(old_archive) == old['archive']['sha256']
    old_members = {}
    with audio_workspace() as work:
        with tarfile.open(old_archive, 'r:gz') as bundle:
            stored = bundle.getmembers()
            assert [m.name for m in stored] == [e['member'] for e in old['members']]
            for member, identity in zip(stored, old['members']):
                assert member.isfile() and member.size == identity['bytes']
                target = work / member.name
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.extractfile(member) as stream, target.open('xb') as out:
                    shutil.copyfileobj(stream, out)
                assert sha256(target) == identity['sha256']
                old_members.setdefault(identity['sha256'], identity['member'])

    originals = sorted(p for root in ROOTS for p in root.rglob('*') if p.is_file())
    identities = {p: {'bytes': p.stat().st_size, 'sha256': sha256(p)} for p in originals}
    old_final = json.loads((ROOTS[2] / 'result.json').read_text())
    build = json.loads((ROOTS[1] / 'result.json').read_text())
    old_package = Path(old_final['archive']['path'])
    assert identities[old_package]['sha256'] == old_final['archive']['sha256']
    build_package = ROOTS[1] / 'profile/build/FreqHeads - VST - VoxShift'
    source_skin = ROOTS[1] / 'profile/skins'
    package_skin = build_package / 'Plugin Skins'
    missing = {}
    coverage = []
    for source in originals:
        identity = identities[source]
        row = {'path': str(source), **identity}
        if source.suffix.lower() in TEXT:
            if identity['sha256'] in old_members:
                row.update(retention='existing_preparation_archive_exact_bytes', member=old_members[identity['sha256']])
            else:
                member = 'supplemental/' + source.relative_to(TEMP).as_posix()
                existing = missing.setdefault(identity['sha256'], (source, member))
                row.update(retention='supplemental_text_archive_exact_bytes', member=existing[1])
        elif source.suffix.lower() == '.png':
            prefix = source_skin if source.is_relative_to(source_skin) else package_skin
            assert source.is_relative_to(prefix)
            relative = source.relative_to(prefix)
            expected = old_final['package_files_before']['Plugin Skins/' + relative.as_posix()]
            canonical = REPO / 'plugins/VoxShift/skins' / relative
            assert identity['sha256'] == expected['sha256']
            assert canonical.is_file() and sha256(canonical) == identity['sha256']
            row.update(retention='duplicate_generated_image_preserved_in_canonical_working_skin', preserved_copy=str(canonical))
        elif source.suffix.lower() in ('.so', '.dylib', '.zip'):
            if source.suffix == '.zip':
                assert source == old_package
                expected = old_final['archive']['sha256']
            elif source.suffix == '.dylib':
                role = 'profile' if source.is_relative_to(ROOTS[1] / 'profile') else 'disabled'
                expected = build['builds'][role]['native_sha256']
            else:
                expected = old_final['package_files_before'][source.relative_to(build_package).as_posix()]['sha256']
                assert package_proof['files'][source.relative_to(build_package).as_posix()]['sha256'] == expected
            assert identity['sha256'] == expected
            row.update(retention='superseded_binary_identity_retained_no_binary_copy', expected_historical_sha256=expected)
        else:
            raise RuntimeError('Unclassified file; preserve and review before cleanup: ' + str(source))
        coverage.append(row)
    additions = sorted(missing.values(), key=lambda pair: pair[1])
    additions.append((Path(__file__).resolve(), 'recipe/closeout_preparation38.py'))
    additions.sort(key=lambda pair: pair[1])
    OUT.mkdir(parents=True)
    archive = OUT / 'supplemental-text.tar.gz'
    entries = []
    with ArtifactSnapshot() as snapshot:
        for source, member in additions:
            identity = snapshot.identity(source)
            entries.append({'member': member, 'source': str(source), 'sha256': identity['sha256'], 'bytes': source.stat().st_size})
        with archive.open('xb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as bundle:
                for (source, member), identity in zip(additions, entries):
                    data = source.read_bytes()
                    assert snapshot.sha256(source) == identity['sha256']
                    info = tarfile.TarInfo(member)
                    info.size = len(data)
                    info.mode = 0o644
                    info.mtime = 0
                    bundle.addfile(info, io.BytesIO(data))
    archive_sha = sha256(archive)
    with audio_workspace() as work:
        with tarfile.open(archive, 'r:gz') as bundle:
            stored = bundle.getmembers()
            assert [m.name for m in stored] == [e['member'] for e in entries]
            for member, identity in zip(stored, entries):
                target = work / member.name
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.extractfile(member) as stream, target.open('xb') as out:
                    shutil.copyfileobj(stream, out)
                assert member.isfile() and member.size == identity['bytes'] and sha256(target) == identity['sha256']
    assert sha256(archive) == archive_sha
    manifest = {
        'schema': 'voxshift-host38-completed-preparation-scratch-closeout-v1',
        'status': 'all_unique_source_text_scalar_coverage_verified_before_cleanup',
        'existing_preparation_archive': old['archive'], 'existing_archive_all_members_reverified': len(old['members']),
        'supplemental_archive': {'path': str(archive.relative_to(REPO)), 'sha256': archive_sha, 'bytes': archive.stat().st_size},
        'supplemental_members': entries, 'unique_additional_text_files': len(missing),
        'all_text_files_have_exact_existing_or_supplemental_archive_member': True,
        'per_file_coverage': coverage,
        'superseded_retention': 'Earlier preparation01 active-path/old package retention records remain unchanged as historical facts. These three completed tmp roots are now superseded by durable source/scalar evidence and the separate workspace candidate with 535 files and rollback. No active trial needs these temporary binaries or duplicate exports.',
        'old_617_zip': old_final['archive'], 'old_binary_archive_created': False,
        'protected_actual_candidate': {'path': str(candidate), 'sha256': candidate_sha},
        'protected_rollback': {'path': str(rollback), 'sha256': rollback_sha},
        'protected_workspace_tree': str(workspace_measurements), 'recipe_sha256': sha256(__file__),
        'scope': 'Cleanup only; no build, benchmark, device action, deployment, restart or new acceptance claim.'
    }
    write_json(OUT / 'retention.json', manifest)
    current = sorted(p for root in ROOTS for p in root.rglob('*') if p.is_file())
    assert current == originals
    for source in originals:
        assert not source.is_symlink() and sha256(source) == identities[source]['sha256']
    cleanup = {'schema': 'voxshift-host38-completed-preparation-exact-cleanup-v1', 'status': 'in_progress',
               'exact_roots': [str(root) for root in ROOTS], 'removed_files': coverage,
               'removed_file_count': len(coverage), 'removed_bytes': sum(row['bytes'] for row in coverage),
               'removed_directories': [],
               'preserved': 'ENTIRE workspace measurements roots, actual candidate with 535 files and rollback, active git-consumer-env, shared Git/source/API worktrees, SDK34 references, every unrelated tmp parent/sibling and all durable evidence.'}
    write_json(OUT / 'cleanup.json', cleanup)
    for source in originals:
        source.unlink()
    directories = sorted((p for root in ROOTS for p in root.rglob('*') if p.is_dir()), key=lambda p: len(p.parts), reverse=True)
    for directory in directories + list(ROOTS):
        directory.rmdir()
        cleanup['removed_directories'].append(str(directory))
    assert all(not root.exists() for root in ROOTS)
    assert sha256(candidate) == candidate_sha and sha256(rollback) == rollback_sha
    assert (TEMP / 'git-consumer-env/bin/python').exists()
    assert Path('/private/tmp/voxshift-blocked34-sdk-successor/projects34/candidate34/build/native/voxshift.dylib').exists()
    cleanup.update(status='completed', exact_roots_absent=True,
                   candidate_sha256_unchanged=candidate_sha, rollback_sha256_unchanged=rollback_sha)
    write_json(OUT / 'cleanup.json', cleanup)
    manifest['status'] = 'verified_retention_and_exact_completed_scratch_cleanup'
    write_json(OUT / 'retention.json', manifest)
    (OUT / 'README.md').write_text(
        '# Superseded Host38 preparation scratch closeout\n\n'
        'Every original preparation archive member was decompressed and '
        'hash/size verified again. Every source/text/scalar file in the three '
        'completed tmp roots is mapped to exact bytes in that archive or the '
        'verified supplemental text archive. Missing unique generated skin '
        'JSON is retained here; duplicate PNGs remain in the unchanged '
        'canonical working skin. Superseded binaries and the old ZIP with 617 files are '
        'represented by their verified historical identities, without copying '
        'the binaries.\n\n'
        'The earlier preparation01 active-retention descriptions are '
        'historical and unchanged; this receipt supersedes their active '
        'status. Only consumer38, consumer38-tools01 and '
        'package38-finalization01 under /private/tmp/voxshift-host38 were '
        'removed. retention.json maps all byte identities; cleanup.json gives '
        'every deleted path/hash.\n\n'
        'The entire workspace measurements tree, actual candidate with 535 files '
        'and rollback, active environment, shared source/Git/API worktrees '
        'and SDK34 references remain untouched. The actual candidate and '
        'rollback ZIP hashes were checked unchanged after cleanup. No build, '
        'benchmark, device operation or acceptance change occurred.\n')
    print(json.dumps({'retained': str(OUT), 'existing_members_verified': len(old['members']),
                      'unique_additional_texts': len(missing), 'supplemental_members': len(entries),
                      'supplemental_archive_sha256': archive_sha,
                      'removed_files': len(coverage), 'removed_bytes': cleanup['removed_bytes'],
                      'candidate_sha256_unchanged': candidate_sha, 'rollback_sha256_unchanged': rollback_sha}))


if __name__ == '__main__':
    main()
