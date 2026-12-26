"""Retain Host38 offline preparation, including setup/strict/HEAD failures.

No device operation, benchmark, audio render or qualified-package modification.
Only the separately cleared isolated skin-audit frozen-HEAD duplicate is
removed, after lossless source/text retention and actual decompression checks.
"""
import gzip
import io
import json
from pathlib import Path
import shutil
import tarfile

from dsp_lab.provenance import ArtifactSnapshot, sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace


REPO = Path(__file__).resolve().parents[3]
ROOT = Path('/private/tmp/voxshift-host38')
BUILD = ROOT / 'consumer38-tools01'
SKIN = ROOT / 'skin-audit38'
FROZEN = SKIN / 'frozen-head'
FINAL = ROOT / 'package38-finalization01'
ADVISORY = ROOT / 'package-advisory-review'
OUT = REPO / 'evidence/blocked-pitch/host38/preparation01'
PIN = '3ef60db5648d3bdf6fcd728e77b0e7751f8469e3'
FOLDER = 'FreqHeads - VST - VoxShift'


def main():
    if OUT.exists():
        raise RuntimeError('Preparation retention is immutable; do not overwrite it')
    assert FROZEN.resolve(strict=True) == FROZEN and not (FROZEN / '.git').exists()
    initial = json.loads((ROOT / 'consumer38/result.json').read_text())
    failed_source = json.loads((ROOT / 'consumer38/failure-source.json').read_text())
    build = json.loads((BUILD / 'result.json').read_text())
    final = json.loads((FINAL / 'result.json').read_text())
    skin = json.loads((SKIN / 'summary.json').read_text())
    review = json.loads((ADVISORY / 'validation-review.json').read_text())
    addendum = json.loads((ADVISORY / 'reference-digest-addendum.json').read_text())
    native = json.loads((ROOT / 'native-source-validation.json').read_text())
    fresh = json.loads((ROOT / 'validation/fresh-git-verification.json').read_text())
    assert initial['status'] == 'failure_retained' and not initial['captures']
    assert sha256(ROOT / 'consumer38/failed-build38.py') == failed_source['driver_sha256']
    assert build['status'] == 'failure_retained' and build['package_validation']['returncode'] == 1
    assert all(b['returncode'] == 0 for b in build['builds'].values())
    assert set(build['builds']['profile']['dependencies']) == {'native', 'arm32', 'arm64'}
    assert len(build['captures']) == len(build['declared_cases']) == 17
    assert sum(case['frames'] for case in build['declared_cases']) == 9881216
    for case in build['captures']:
        assert case['input_sha256'] == case['expected_input_sha256']
        assert [capture['role'] for capture in case['captures']] == ['sdk34', 'disabled', 'profile']
        assert len({capture['output_sha256'] for capture in case['captures']}) == 1
        for capture in case['captures']:
            assert capture['status'] == 'render_completed' and capture['metadata_status'] == 'completed'
            assert capture['finite'] is True and capture['fp_environment']['all_callback_caller_FP_preserved'] is True
            if capture['role'] != 'sdk34':
                assert capture['complete_pcm_bytes_exact'] is True and capture['controls_and_fp_exact'] is True
    assert len(review['results']['host38']['errors']) == len(review['results']['ordinary_existing']['errors']) == 0
    assert len(review['results']['host38']['warnings']) == 3
    assert review['results']['host38']['warnings'] == review['results']['ordinary_existing']['warnings']
    assert review['regenerated_head_skin_checker']['errors'] == 0
    assert review['regenerated_head_skin_checker']['warnings_count'] == 7
    assert final['status'] == 'diagnostic_package_prepared_with_unchanged_existing_ui_advisories'
    assert final['strict_validation_passed'] is False and final['installed_host_capture'] is False
    assert final['production_deadline_admission'] is False and final['approved_skin_bytes_exact'] is True
    assert sha256(REPO / 'research/blocked-pitch/host38/build38.py') == build['driver_sha256']
    assert sha256(FINAL / 'used-package38.py') == final['driver_sha256']
    assert skin['candidate_files'] == 613 and skin['regenerated_head_files'] == 531
    assert skin['regenerated_head_exact'] is False and skin['candidate_canonical_ordinary_exact'] is True
    assert build['tools']['source_commit'] == fresh['pin'] == PIN
    assert fresh['passed'] is True and fresh['all_headers_exact'] is True
    package = Path(final['archive']['path'])
    package_sha = sha256(package)
    assert package_sha == final['archive']['sha256'] == '0d12a346f85afaf78f252af6eb416587bb44d0bd4bdecffcc778cdae00de9528'
    assert sha256(ADVISORY / 'validation-review.json') == addendum['frozen_review']['sha256']
    for reference in addendum['changed_receipt_references']:
        assert sha256(reference['path']) == reference['current_sha256']
    mismatch = SKIN / 'regenerated-head-ui-evidence.zip'
    assert sha256(mismatch) == skin['regenerated_evidence_archive']['sha256'] == '97e559fad4c2e4f77fd87a7009215cdbfbc93b7bf7f40617a69457bb821d76d5'

    members = []
    members += [(p, p.relative_to(ROOT).as_posix()) for p in sorted((ROOT / 'consumer38').iterdir()) if p.is_file()]
    build_files = [BUILD / 'result.json', BUILD / 'disabled-build.log', BUILD / 'profile-build.log', BUILD / 'probe-native.d']
    build_files += sorted(p for p in (BUILD / 'dependencies').rglob('*') if p.is_file())
    build_files += sorted(p for p in (BUILD / 'source').iterdir() if p.is_file())
    build_files += sorted(p for p in (BUILD / 'native-profile-reports').iterdir() if p.is_file())
    for role in ('disabled', 'profile'):
        build_files += [BUILD / role / 'plugin.json', BUILD / role / 'build/params.json']
        for name, identity in build['source'].items():
            assert sha256(BUILD / 'source' / name) == identity['sha256']
            assert sha256(BUILD / role / 'src' / name) == identity['sha256']
    build_files += [BUILD / 'profile/build' / FOLDER / name for name in ('plugin.json', 'version.xml')]
    members += [(p, p.relative_to(ROOT).as_posix()) for p in build_files]
    for folder in (FINAL, ADVISORY):
        members += [(p, p.relative_to(ROOT).as_posix()) for p in sorted(folder.iterdir()) if p.is_file()]
    members += [(p, p.relative_to(ROOT).as_posix()) for p in sorted(SKIN.iterdir()) if p.is_file()]
    for relative in ('native-source-validation.json', 'validation/fresh-git-verification.json'):
        members.append((ROOT / relative, relative))
    for name in ('plan.json', 'implementation-amendment.json', 'native-preservation-cases.json', 'build38.py', 'package38.py', 'retain_preparation38.py'):
        p = REPO / 'research/blocked-pitch/host38' / name
        members.append((p, 'recipes/' + name))
    for relative, identity in native['owned_files'].items():
        p = REPO / relative
        assert sha256(p) == identity['sha256']
        members.append((p, 'native-validation-sources/' + relative))
    members.sort(key=lambda pair: pair[1])
    assert len({name for _, name in members}) == len(members)
    assert all(p.is_file() and not p.is_symlink() for p, _ in members)
    assert all(p.suffix not in ('.wav', '.f32', '.f64', '.so', '.dylib') for p, _ in members)
    # Reject actual ACK payloads rather than merely omitting a warning from a report.
    for source, _ in members:
        if source.suffix not in ('.json', '.jsonl'):
            continue
        value = json.loads(source.read_text())
        stack = [value]
        while stack:
            item = stack.pop()
            if isinstance(item, dict):
                assert 'owner_ACK_records' not in item
                stack.extend(item.values())
            elif isinstance(item, list):
                stack.extend(x for x in item if isinstance(x, (dict, list)))

    OUT.mkdir(parents=True)
    archive = OUT / 'preparation-records.tar.gz'
    entries = []
    with ArtifactSnapshot() as snapshot:
        for source, name in members:
            identity = snapshot.identity(source)
            entries.append({'member': name, 'source': str(source), 'sha256': identity['sha256'], 'bytes': source.stat().st_size})
        with archive.open('xb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as bundle:
                for (source, name), entry in zip(members, entries):
                    data = source.read_bytes()
                    assert snapshot.sha256(source) == entry['sha256']
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    info.mode = 0o644
                    info.mtime = 0
                    bundle.addfile(info, io.BytesIO(data))
    archive_sha = sha256(archive)
    with audio_workspace() as work:
        with tarfile.open(archive, 'r:gz') as bundle:
            stored = bundle.getmembers()
            assert [m.name for m in stored] == [e['member'] for e in entries]
            for member, entry in zip(stored, entries):
                assert member.isfile() and member.size == entry['bytes']
                target = work / member.name
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.extractfile(member) as stream, target.open('xb') as out:
                    shutil.copyfileobj(stream, out)
                assert sha256(target) == entry['sha256']
    assert sha256(archive) == archive_sha
    for source in (ROOT / 'consumer38/result.json', BUILD / 'result.json', FINAL / 'result.json',
                   FINAL / 'final-independent-advisory-review.json', FINAL / 'zip-integrity.json',
                   SKIN / 'summary.json', ADVISORY / 'reference-digest-addendum.json',
                   ROOT / 'native-source-validation.json', ROOT / 'validation/fresh-git-verification.json'):
        destination = OUT / source.relative_to(ROOT)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        assert sha256(destination) == sha256(source)
    mismatch_copy = OUT / 'skin-audit38/regenerated-head-ui-evidence.zip'
    shutil.copyfile(mismatch, mismatch_copy)
    assert sha256(mismatch_copy) == sha256(mismatch)
    write_json(OUT / 'summary.json', {
        'schema': 'voxshift-host38-preparation-summary-v1', 'scope': 'Offline preparation only; no device/install/restart or installed-host capture claim.',
        'initial_setup_failure': {'retained': True, 'cause': 'Resolving a virtualenv Python symlink selected the base interpreter; ziglang version command failed before compiler invocation/audio output.'},
        'compilation': {'disabled_native': 'passed', 'profile_native': 'passed', 'profile_arm32': 'passed', 'profile_arm64': 'passed'},
        'native_preservation': {'cases': 17, 'complete_frames_per_role': 9881216, 'roles': ['sdk34', 'disabled', 'profile'], 'complete_pcm_control_fp_exact': True, 'fit': 'none', 'timing_scored': False},
        'strict_package_validation': {'passed': False, 'errors': 0, 'warnings': 3, 'original_failure_unchanged': True},
        'separate_package_decision': {'policy': final['policy'], 'status': final['status'], 'strict_validation_passed': False, 'new_warning_count': 0, 'approved_canonical_and_ordinary_build_skin_bytes_exact': True},
        'frozen_head_regeneration': {'exact': False, 'regenerated_files': 531, 'candidate_files': 613, 'regenerated_errors': 0, 'regenerated_warnings': 7, 'candidate_and_ordinary_build_errors': 0, 'candidate_and_ordinary_build_warnings': 3, 'raw_mismatch_evidence_retained': True, 'no_git_head_sprite_identity_claim': True},
        'historical_ordinary_zip': 'Raw differing TUI evidence is retained; equality to current canonical/ordinary build does not imply equality to every older ZIP.',
        'reference_digest_correction': 'Original frozen advisory review, later annotated skin summary and separate digest addendum all retained unchanged; no old digest is silently rebound to different bytes.',
        'shared_pin': PIN, 'fresh_git_install_verified': True,
        'qualified_package_preserved': final['archive'], 'qualified_package_modified_by_retention': False,
        'native_profile_reports': 'Local Mac preparation-only scalar instrumentation records; CPU support/identity limitations and failures are retained. They are not actual installed-MPC observations or admission evidence.',
        'production_deadline_admission': False, 'installed_host_capture': False,
        'protected_active_paths': [str(BUILD), str(ROOT / 'git-consumer-env'), str(package)],
    })
    write_json(OUT / 'retention.json', {
        'schema': 'voxshift-host38-preparation-lossless-retention-v1',
        'archive': {'path': str(archive.relative_to(REPO)), 'sha256': archive_sha, 'bytes': archive.stat().st_size},
        'members': entries, 'member_count': len(entries),
        'verification': 'Every member actually decompressed in DSP Lab audio_workspace and matched exact source SHA256/byte count before any cleanup.',
        'main_source_snapshot_included': True, 'shared_headers': 'Full manifest and published pin retained in original build/fresh-Git receipts; active installation unchanged.',
        'failures_preserved': ['initial interpreter/ziglang setup failure', 'original strict 0-error/3-warning failure', 'frozen-HEAD 531-vs-613 regeneration inequality and 7-vs-3 warning results'],
        'source_and_consumer_build_trees_retained_active': True, 'qualified_package': final['archive'],
        'no_audio_or_private_ack_payloads': True, 'retention_tools': toolchain(), 'recipe_sha256': sha256(__file__),
    })
    # Both original owners explicitly cleared ONLY this duplicate snapshot.
    # Preserve every sibling receipt/log/recipe/unique mismatch ZIP and all envs.
    duplicate_files = sorted(p for p in FROZEN.rglob('*') if p.is_file())
    assert all(not p.is_symlink() for p in FROZEN.rglob('*'))
    assert all(p.suffix not in ('.wav', '.f32', '.f64') for p in duplicate_files)
    removal = [{'path': str(p), 'bytes': p.stat().st_size, 'sha256': sha256(p)} for p in duplicate_files]
    cleanup = {'schema': 'voxshift-host38-preparation-owned-cleanup-v1', 'status': 'verified_retention_before_cleanup',
               'exact_removed_root': str(FROZEN), 'removed_files': removal,
               'removed_file_count': len(removal), 'removed_bytes': sum(x['bytes'] for x in removal),
               'source_reconstruction': 'Frozen Git HEAD and tracked source hashes, generation recipe/tool versions, complete generated manifest, raw differing JSON/two meter images capsule retained; bulk duplicate regenerated/source assets are disposable.',
               'disposable_env_or_wheel_removed': False, 'reason': 'Both owners report no skin-only environment/wheel; all environments preserved.',
               'preserved': 'All consumer38-tools01 build/source/skin/package trees, qualified ZIP, active git-consumer-env, shared Git trees, historical interpreters, every skin/advisory sibling receipt/log/recipe and unique mismatch ZIP.'}
    write_json(OUT / 'cleanup.json', cleanup)
    shutil.rmtree(FROZEN)
    assert not FROZEN.exists()
    assert BUILD.exists() and (BUILD / 'source').exists() and (ROOT / 'git-consumer-env/bin/python').exists()
    assert sha256(package) == package_sha and sha256(mismatch) == sha256(mismatch_copy)
    cleanup.update(status='completed', exact_duplicate_root_absent=True,
                   qualified_package_sha256_unchanged=package_sha)
    write_json(OUT / 'cleanup.json', cleanup)
    (OUT / 'README.md').write_text(
        '# Host38 offline preparation evidence\n\n'
        'Native, ARM32 and ARM64 diagnostic builds completed. All 17 native '
        'preservation cases match SDK34, profiling-disabled and profiling-enabled '
        'complete output/control/FP results at 44.1 kHz / 128 frames, totaling '
        '9,881,216 frames per role. This is not hardware execution or CPU '
        'admission. The initial interpreter setup failure is retained.\n\n'
        'Original strict package validation remains failed: 0 errors / 3 warnings. '
        'A separate explicit zero-new-warning decision prepared the package '
        'without changing approved canonical/current ordinary-build skin bytes. '
        'Frozen-HEAD regeneration still differs: 531 files versus 613, and '
        '7 warnings versus 3. Its raw mismatch capsule, original independent '
        'review and separate digest-correction addendum are retained. No '
        'Git-HEAD sprite-byte identity is claimed.\n\n'
        'preparation-records.tar.gz losslessly retains raw useful scalar/text '
        'records, all main source files, native validation sources, build '
        'commands/dependencies, recipes and local Mac instrumentation records. '
        'retention.json records every source/member hash and actual '
        'decompression verification. summary.json distinguishes these results '
        'and failures; no device capture, installation, restart, listening, '
        'deadline or production promotion is claimed.\n\n'
        'The qualified package ZIP and consumer38-tools01 build/source trees '
        'plus active git-consumer-env remain unchanged for a separately '
        'authorized trial. cleanup.json lists only the cleared duplicate '
        'skin-audit38/frozen-head snapshot removed after verification. Every '
        'sibling receipt/log/recipe/unique UI ZIP and all environments remain.\n')
    print(json.dumps({'retained': str(OUT), 'archive_sha256': archive_sha,
                      'archive_bytes': archive.stat().st_size, 'members': len(entries),
                      'qualified_package_sha256_unchanged': package_sha,
                      'removed_root': str(FROZEN), 'removed_files': len(removal),
                      'removed_bytes': cleanup['removed_bytes']}))


if __name__ == '__main__':
    main()
