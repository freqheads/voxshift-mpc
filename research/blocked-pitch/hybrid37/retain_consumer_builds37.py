"""Close three explicitly completed Prepared37/Cursor37 consumer exports.

Run only after root releases the local Mac quiet window. This fixed historical
recipe preserves source/text and scalar results, verifies a lossless archive,
then removes only its three named completed roots. No builds/audio/device work,
shared Git worktree deletion, environment mutation or binary archive.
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
NAMES = ('prepared-consumer01', 'prepared-reference01', 'cursor-consumer01')
ROOTS = tuple(TEMP / name for name in NAMES)
OUT = REPO / 'evidence/blocked-pitch/hybrid37/consumer-build-closeout37'
PINNED = TEMP / 'pinned-env/lib/python3.13/site-packages/dsp_lab/include/dsp_lab'
FIXTURES = Path('/private/tmp/voxshift-practical35-recovery')
TEXT_SUFFIXES = {'.json', '.py', '.h', '.hpp', '.cpp', '.log', '.d', '.patch', '.xml', '.sh'}


def main():
    if OUT.exists():
        raise RuntimeError('Historical closeout must not be overwritten')
    for root in ROOTS:
        assert root.resolve(strict=True) == root and not (root / '.git').exists()
    originals = sorted(p for root in ROOTS for p in root.rglob('*') if p.is_file())
    assert all(not p.is_symlink() for root in ROOTS for p in root.rglob('*'))
    identities = {p: {'bytes': p.stat().st_size, 'sha256': sha256(p)} for p in originals}
    binaries = [p for p in originals if p.suffix in ('.so', '.dylib')]
    assert len(binaries) == 6
    assert all(p.suffix in TEXT_SUFFIXES or p in binaries for p in originals)
    source_members = [(p, p.relative_to(TEMP).as_posix()) for p in originals if p not in binaries]
    results = {root.name: json.loads((root / 'result.json').read_text()) for root in ROOTS}
    historical_cursor_audit = json.loads((ROOTS[2] / 'post-build-audit.json').read_text())
    cursor_common = {}
    for value in historical_cursor_audit['dependencies'].values():
        for path, digest in value['other_shared_headers'].items():
            assert path not in cursor_common or cursor_common[path] == digest
            cursor_common[path] = digest
    drivers = [REPO / 'research/blocked-pitch/hybrid37/prepared_consumer37.py',
               REPO / 'research/blocked-pitch/hybrid37/history/prepared-consumer01.py',
               ROOTS[2] / 'base-prepared-consumer37.py',
               ROOTS[2] / 'executed-cursor-consumer37.py']
    driver_hashes = {p: sha256(p) for p in drivers}
    source_members += [(p, 'recipes/' + str(p.relative_to(REPO)))
                       for p in drivers[:2]]
    source_members.append((Path(__file__).resolve(), 'recipes/retain_consumer_builds37.py'))
    closures = []
    binary_receipts = []
    summaries = []
    shared_paths = set()
    all_case_names = None
    for root in ROOTS:
        result = results[root.name]
        assert result['status'] == 'all17_complete_sdk_outputs_exact_native_and_a55_built'
        assert result['build_returncode'] == 0 and result['parameters13_programs7_exact'] is True
        assert len(result['declared_cases']) == len(result['captures']) == 17
        case_names = [case['case'] for case in result['captures']]
        assert all_case_names is None or case_names == all_case_names
        all_case_names = case_names
        assert sum(case['captures'][0]['frames'] for case in result['captures']) == 9881216
        for case in result['captures']:
            assert len(case['captures']) == 2
            assert case['captures'][1]['complete_pcm_bytes_exact'] is True
            assert case['captures'][1]['controls_and_fp_exact'] is True
            assert case['captures'][0]['output_sha256'] == case['captures'][1]['output_sha256']
        assert any(value == result['driver_sha256'] for value in driver_hashes.values())
        assert sha256(FIXTURES / 'practical35.py') == result['fixture_source_sha256']
        assert sha256(FIXTURES / 'plan35-f391.json') == result['fixture_plan_sha256']
        explicit = Path(result['shared_development_header']['path'])
        assert sha256(explicit) == result['shared_development_header']['sha256']
        source_members.append((explicit, 'shared/' + root.name + '/runtime_blocked_yin.hpp'))
        target_closure = {}
        all_dependencies = ''
        for target in ('native', 'arm64'):
            dependency = root / 'dependencies' / (target + '.d')
            assert sha256(dependency) == result['dependency_proof'][target]['sha256']
            text = dependency.read_text()
            assert str(explicit) in text and str(root / 'src/VoxShift.cpp') in text
            all_dependencies += text
            headers = [p for p in PINNED.glob('*.hpp') if str(p) in text]
            target_closure[target] = []
            for header in sorted(headers):
                digest = sha256(header)
                assert str(header) in cursor_common and digest == cursor_common[str(header)]
                target_closure[target].append({'path': str(header), 'sha256': digest})
                shared_paths.add(header)
        source_checks = []
        for source in sorted((root / 'src').iterdir()):
            if not source.is_file():
                continue
            actual = identities[source]['sha256']
            recorded = result['source'][source.name]
            compiled = str(source) in all_dependencies
            assert not compiled or actual == recorded, 'Compiled source changed after recorded build'
            source_checks.append({'name': source.name, 'recorded_sha256': recorded,
                                  'retained_sha256': actual, 'in_actual_dependency_files': compiled,
                                  'matches_recorded_source': actual == recorded})
        for binary in binaries:
            if not binary.is_relative_to(root):
                continue
            expected = result['arm64'] if binary.suffix == '.so' else next(
                value for value in result['libraries'].values() if Path(value['path']) == binary)
            assert identities[binary]['sha256'] == expected['sha256']
            binary_receipts.append({'path': str(binary), **identities[binary],
                                    'matches_historical_artifact': True, 'binary_archived': False})
        log = (root / 'build.log').read_text()
        commands = [line for line in log.splitlines()
                    if str(root / 'src/VoxShift.cpp') in line and ' -o ' in line]
        assert len(commands) >= 2
        closures.append({'root': root.name, 'source_checks': source_checks,
                         'actual_dependency_shared_headers': target_closure,
                         'shared_header_hash_basis': 'Exact explicit-header build binding; dependency-referenced pinned headers match the retained Cursor post-build audit at those same immutable package paths.',
                         'actual_compiler_command_lines': commands})
        summaries.append({'root': root.name, 'historical_status': result['status'],
                          'case_count': 17, 'complete_frames_per_role': 9881216,
                          'all_complete_pcm_controls_fp_exact': True,
                          'parameter_count': 13, 'program_count': 7,
                          'development_header': result['shared_development_header'],
                          'historical_active_binary_retention': result['active_binary_retention'],
                          'retention_status_now': 'superseded_completed_artifacts_removed_after_verified_source_and_scalar_retention',
                          'scope': 'Mac complete SDK output preservation and native/A55 compilation; not all17 hardware execution or CPU admission.'})
    source_members += [(p, 'shared/pinned-8ab/' + p.name) for p in sorted(shared_paths)]
    source_members += [(FIXTURES / name, 'fixtures/' + name) for name in
                       ('practical35.py', 'plan35-f391.json', 'lifecycle35_probe.cpp')]
    source_members.sort(key=lambda pair: pair[1])
    assert len({member for _, member in source_members}) == len(source_members)
    OUT.mkdir(parents=True)
    archive = OUT / 'source-and-text.tar.gz'
    members = []
    with ArtifactSnapshot() as snapshot:
        for source, member in source_members:
            identity = snapshot.identity(source)
            members.append({'member': member, 'source': str(source),
                            'sha256': identity['sha256'], 'bytes': source.stat().st_size})
        with archive.open('xb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as zipped:
            with tarfile.open(fileobj=zipped, mode='w|', format=tarfile.PAX_FORMAT) as bundle:
                for (source, member), identity in zip(source_members, members):
                    data = source.read_bytes()
                    assert snapshot.sha256(source) == identity['sha256']
                    header = tarfile.TarInfo(member)
                    header.size = len(data)
                    header.mode = 0o644
                    header.mtime = 0
                    bundle.addfile(header, io.BytesIO(data))
    archive_sha = sha256(archive)
    with audio_workspace() as verify:
        with tarfile.open(archive, 'r:gz') as bundle:
            stored = bundle.getmembers()
            assert [m.name for m in stored] == [m['member'] for m in members]
            for member, identity in zip(stored, members):
                assert member.isfile() and member.size == identity['bytes']
                target = verify / member.name
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.extractfile(member) as stream, target.open('xb') as out:
                    shutil.copyfileobj(stream, out)
                assert sha256(target) == identity['sha256']
            for name in NAMES:
                retained = json.loads((verify / name / 'result.json').read_text())
                assert retained == results[name] and len(retained['captures']) == 17
    assert sha256(archive) == archive_sha
    for root in ROOTS:
        for name in ('result.json', 'execution-binding.json', 'plan.json', 'build.log'):
            destination = OUT / root.name / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / name, destination)
            assert sha256(destination) == identities[root / name]['sha256']
    write_json(OUT / 'summary.json', {'schema': 'voxshift-consumer-build-closeout37-summary-v1',
        'runs': summaries, 'all_original_results_unchanged': True,
        'prepared_device_callback_gate': 'FAILED; separate retained five-case device evidence remains unchanged.',
        'cursor_cpu_and_installed_host_qualification': 'Not established by these17-case Mac preservation records.',
        'historical_active_retention_superseded': True,
        'supersession_reason': 'Completed consumer binaries no longer required; Host38 uses the separately retained historical SDK34 reference, not these three roots.',
        'source_and_dependency_checks': closures, 'binary_identities': binary_receipts})
    write_json(OUT / 'retention.json', {'schema': 'voxshift-consumer-build-closeout37-lossless-retention-v1',
        'archive': {'path': str(archive.relative_to(REPO)), 'sha256': archive_sha, 'bytes': archive.stat().st_size},
        'members': members, 'member_count': len(members),
        'verification': 'Every member actually decompressed and matched exact original SHA256/byte count; all three original17-case results reloaded unchanged.',
        'source_snapshots_and_changes_preserved': True, 'binaries_archived': False,
        'binary_identities': binary_receipts, 'retention_tools': toolchain(),
        'recipe_sha256': sha256(__file__),
        'existing_evidence_untouched': 'Old prepared-consumer01 results/active-retention claims and all failed device results are historical immutable records; summary.json supersedes the artifact-retention status only.'})
    current = sorted(p for root in ROOTS for p in root.rglob('*') if p.is_file())
    assert current == originals
    for source in originals:
        assert not source.is_symlink() and sha256(source) == identities[source]['sha256']
    cleanup = {'schema': 'voxshift-consumer-build-closeout37-cleanup-v1', 'status': 'in_progress',
               'verified_archive_sha256': archive_sha, 'removed_files': [], 'removed_directories': [], 'removed_bytes': 0,
               'preserved': 'All shared Prepared/Cursor Git commits/worktrees, environments/toolchains, SDK34 references, Host38 roots, maintained source, private/user media and retained release/rollback packages.'}
    try:
        for source in originals:
            source.unlink()
            cleanup['removed_files'].append(str(source))
            cleanup['removed_bytes'] += identities[source]['bytes']
        directories = sorted((p for root in ROOTS for p in root.rglob('*') if p.is_dir()),
                             key=lambda p: len(p.parts), reverse=True)
        for directory in directories + list(ROOTS):
            directory.rmdir()
            cleanup['removed_directories'].append(str(directory))
        cleanup['exact_roots_absent'] = all(not root.exists() for root in ROOTS)
        assert cleanup['exact_roots_absent']
        cleanup['status'] = 'completed'
        cleanup['removed_file_count'] = len(cleanup['removed_files'])
    finally:
        write_json(OUT / 'cleanup.json', cleanup)
    (OUT / 'README.md').write_text(
        '# Completed Prepared37 and Cursor37 consumer exports\n\n'
        'All three runs preserve all17 complete Mac SDK outputs/control/FP '
        'checks against their frozen reference, with native and A55 builds. '
        'They do not qualify all17 hardware execution, CPU deadlines, listening '
        'or the installed MPC host. Prepared37 device deadline failures remain '
        'in the separate prepared-device37 evidence.\n\n'
        'The lossless source/text archive retains all source exports, exact '
        'scalar results including any historical limitations, actual compiler '
        'command logs, dependencies, package metadata, original/derived drivers, '
        'experimental shared headers and the pinned shared dependency closure. '
        'Every archived member was decompressed and hash/size verified before '
        'the three completed source/build roots were removed. No binaries are '
        'archived; their historical identities are retained.\n\n'
        'Original results and their active-binary-retention strings are '
        'unchanged. summary.json records that retention status as superseded. '
        'retention.json maps exact source/member identities; cleanup.json lists '
        'every removed file and directory. Shared Git worktrees/commits, '
        'environments/toolchains, SDK34 references and Host38 were untouched.\n')
    print(json.dumps({'retained': str(OUT), 'archive_sha256': archive_sha,
                      'archive_bytes': archive.stat().st_size, 'members': len(members),
                      'binary_hashes_retained': len(binary_receipts),
                      'removed_files': len(cleanup['removed_files']),
                      'removed_bytes': cleanup['removed_bytes'],
                      'exact_roots_absent': cleanup['exact_roots_absent']}))


if __name__ == '__main__':
    main()
