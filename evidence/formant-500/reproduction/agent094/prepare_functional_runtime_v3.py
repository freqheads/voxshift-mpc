"""Public-only F500 local functional runtime evidence, without installation.

This experiment-specific inventory uses F300's existing dependency discovery
and DSP Lab's hashing. It never loads a plugin or reads a reserved manifest.
"""
import sys
sys.dont_write_bytecode = True

from importlib import metadata
import json
from pathlib import Path
import subprocess
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
ARTIFACTS = Path('/private/tmp/voxshift-f500-functional-freeze-v3')
SOURCE = Path('/private/tmp/dsp-lab-yin-f500')
BASE = 'ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634'
sys.path.insert(0, str(ROOT / 'comparison'))
from dsp_lab.provenance import sha256, toolchain, write_json
from formant300_validation import dependency_paths
from formant200_validation import checked_file


def record(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def main():
    if Path(sys.prefix).resolve() != Path('/private/tmp/dsp-lab-yin-f500-env-v3'):
        raise ValueError('Separate v3 interpreter prefix required')
    report_path = ARTIFACTS / 'functional-runtime-freeze.json'
    archive_path = ARTIFACTS / 'functional-runtime-source.tar.gz'
    patch_path = ARTIFACTS / 'functional-runtime-source.patch'
    if ARTIFACTS.exists() or ARTIFACTS.is_symlink():
        raise FileExistsError('Never replace a runtime freeze attempt')
    git = lambda *args: subprocess.check_output(['git', '-C', str(SOURCE), *args])
    if git('rev-parse', 'HEAD').decode().strip() != BASE:
        raise ValueError('Exact ca4 source base required')
    if git('diff', '--name-only'):
        raise ValueError('Runtime source has unstaged changes')
    paths = sorted(set(git('ls-files', '--cached', '--others', '--exclude-standard', '-z').decode().split('\0')) - {''})
    source_files = {name: sha256(SOURCE / name) for name in paths}
    if not source_files or any(not (SOURCE / name).is_file() for name in paths):
        raise ValueError('Expected complete regular source file inventory')
    ARTIFACTS.mkdir(parents=True, exist_ok=False)
    patch_path.write_bytes(git('diff', '--binary', BASE, '--'))
    subprocess.run(['git', '-C', str(SOURCE), 'apply', '--reverse', '--check', str(patch_path)], check=True)
    with tarfile.open(archive_path, 'x:gz') as archive:
        for name in paths:
            archive.add(SOURCE / name, arcname=name, recursive=False)
    with tarfile.open(archive_path) as archive:
        members = [m for m in archive.getmembers() if m.isfile()]
        if {m.name for m in members} != set(source_files):
            raise ValueError('Source archive file set differs from complete intended source')
        for member in members:
            if archive.extractfile(member).read() != (SOURCE / member.name).read_bytes():
                raise ValueError('Source archive differs from current intended source: ' + member.name)
    package_record = record(ROOT / 'evidence/formant-500/agent090-dsp-lab-package.json')
    package = json.loads(Path(package_record['path']).read_text())
    if (package['base_commit'] != BASE or package['published'] is not False
            or package['new_commit'] is not None
            or package['old_package_module_and_resource_count'] != 38
            or package['all_old_package_bytes_unchanged'] is not True):
        raise ValueError('Exact unpublished local package declaration required')
    checked_file(package['wheel']); checked_file(package['sdist'])
    distribution = metadata.distribution('freqheads-dsp-lab')
    origin = json.loads(distribution.read_text('direct_url.json'))
    if (origin.get('dir_info', {}).get('editable')
            or origin.get('archive_info', {}).get('hashes', {}).get('sha256') != package['wheel']['sha256']):
        raise ValueError('Expected exact noneditable installed wheel')
    installed = (Path(sys.prefix) / 'lib/python3.13/site-packages/dsp_lab').resolve(strict=True)
    installed_files = {str(p): sha256(p) for p in sorted(installed.rglob('*'))
                       if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}
    dist_info = Path(distribution._path)
    metadata_files = {str(p): sha256(p) for p in sorted(dist_info.rglob('*')) if p.is_file()}
    wheel_files = {}
    with zipfile.ZipFile(checked_file(package['wheel'])) as wheel:
        for name in sorted(wheel.namelist()):
            if name.startswith('dsp_lab/') and not name.endswith('/'):
                relative = name[len('dsp_lab/'):]
                path = installed / relative
                if wheel.read(name) != path.read_bytes():
                    raise ValueError('Installed package differs from wheel member: ' + name)
                wheel_files[relative] = sha256(path)
    if set(wheel_files) != {str(Path(p).relative_to(installed)) for p in installed_files}:
        raise ValueError('Installed package inventory differs from wheel')
    for old in package['old_package_inventory']:
        relative = old['path'][len('src/dsp_lab/'):]
        if len({old['base_sha256'], old['new_source_sha256'], old['old_installed_sha256'],
                old['new_installed_sha256'], sha256(SOURCE / old['path']),
                sha256(installed / relative),
                sha256(Path('/private/tmp/voxshift-formant-env/lib/python3.13/site-packages/dsp_lab') / relative)}) != 1:
            raise ValueError('Historical runtime resource changed: ' + relative)
    dependencies = [record(p) for p in dependency_paths()]
    report = {
        'schema': 'voxshift-f500-agent094-local-functional-runtime-freeze-v1',
        'status': 'frozen_public_local_functional_runtime',
        'source_kind': 'unpublished_patch', 'source_commit': None, 'published': False,
        'base_commit': BASE, 'source_checkout': str(SOURCE),
        'source_archive': record(archive_path), 'source_patch': record(patch_path),
        'source_files': source_files,
        'dsp_lab': toolchain(), 'python': str(Path(sys.executable).absolute()),
        'package_report': package_record, 'wheel': package['wheel'], 'sdist': package['sdist'],
        'installed_package': str(installed), 'installed_files': installed_files,
        'distribution_metadata_files': metadata_files, 'pip_direct_url': origin,
        'dependency_files': dependencies, 'dependency_count': len(dependencies),
        'functional_policy_sha256': sha256(ROOT / 'evidence/formant-500/reproduction/agent093/native75.py'),
        'old_runtime_resources_unchanged': 38,
        'wheel_members_equal_installed': True,
        'source_archive_members_equal_source': True,
        'source_patch_reverse_check_against_source_passed': True,
        'functional_dependency_completion': record(OUT / 'functional-dependency-completion-v3.json'),
        'prior_pedalboard_completion': record(OUT / 'functional-dependency-completion.json'),
        'transitive_helper_freeze': record(OUT / 'transitive-helper-freeze-v3.json'),
        'Pillow_package': record('/private/tmp/voxshift-f500-functional-dependency-install-002/after.json'),
        'prefix_validated': str(Path(sys.prefix).resolve()),
        'v2_runtime_preserved': record('/private/tmp/voxshift-f500-functional-freeze-v2/functional-runtime-freeze.json'),
        'source_tests': package['final_source_tests'], 'packaged_tests': package['packaged_tests'],
        'source_tests_reported_passed': 65, 'packaged_tests_reported_passed': 65,
        'source_file_exclusions': 'Git ignored/untracked build products and Git metadata; complete Git tracked plus nonignored untracked source files included',
        'installed_file_exclusions': 'generated __pycache__ and .pyc only',
        'new_capture_count': 0, 'private_contents_accessed': False,
        'scope': 'Local own-native functional experiments only; no publication/pin, reference fidelity, listening, release or MPC claim',
        'reproducer': record(__file__),
    }
    write_json(report_path, report)
    write_json(OUT / 'functional-runtime-binding-v3.json', {
        'status': report['status'], 'runtime_freeze': record(report_path),
        'source_kind': report['source_kind'], 'base_commit': BASE,
        'source_commit': None, 'published': False, 'source_files': len(source_files),
        'installed_files': len(installed_files), 'dependency_count': len(dependencies),
        'private_contents_accessed': False, 'reproducer': record(__file__)})
    print(json.dumps({'runtime_freeze': record(report_path), 'source_files': len(source_files),
                      'installed_files': len(installed_files), 'dependencies': len(dependencies),
                      'private_contents_accessed': False}, indent=2))


if __name__ == '__main__':
    main()
