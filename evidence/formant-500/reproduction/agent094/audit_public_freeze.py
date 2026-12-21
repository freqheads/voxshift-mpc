"""Independent public-only F500 attestation orchestration.

Calls the existing F500/F300 APIs. Extra checks are F500 source-archive,
declared transformation and local functional-package bindings only. No audio
file, fresh private manifest, plugin host or compiler build is opened here.
"""
import sys
sys.dont_write_bytecode = True

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'comparison'))
from dsp_lab.provenance import sha256, write_json
import formant200_validation as common
import formant300_validation as wrapper
import formant500_capture as capture
import formant500_models as models


def record(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def archive_equal(artifact, expected, prefix=''):
    """Check an own-source archive without extracting or following members."""
    archive = common.checked_file(artifact)
    with tarfile.open(archive) as source:
        rows = [m for m in source.getmembers() if m.isfile()]
        names = [m.name for m in rows]
        if len(set(names)) != len(names):
            raise ValueError('Duplicate source archive members: ' + str(archive))
        ordinary = {name: member for name, member in zip(names, rows)
                    if '__pycache__' not in Path(name).parts and not name.endswith('.pyc')}
        adjusted = {(prefix + name): Path(path) for name, path in expected.items()}
        if set(ordinary) != set(adjusted):
            raise ValueError('Archive file inventory differs: ' + str(archive))
        for name, path in adjusted.items():
            if source.extractfile(ordinary[name]).read() != path.read_bytes():
                raise ValueError('Archive member bytes differ: ' + name)
    return {'archive': artifact, 'noncached_files': len(expected),
            'all_file_bytes_equal': True, 'cache_exclusion': '__pycache__ and .pyc only'}


def source_tree(entry):
    if 'project_manifest' in entry:
        project = Path(entry['project_manifest']['path']).parent
    else:
        build = json.loads(common.checked_file(entry['build_provenance']).read_text())
        project = Path(build['build_argv'][0])
    files = {'plugin.json': project / 'plugin.json'}
    files.update({str(p.relative_to(project)): p for p in (project / 'src').rglob('*') if p.is_file()})
    declared = {str(Path(p).resolve()): h for p, h in entry['source_sha256'].items()}
    if 'project_manifest' in entry:
        declared[str(Path(entry['project_manifest']['path']).resolve())] = entry['project_manifest']['sha256']
    actual = {str(p.resolve()): sha256(p) for p in files.values()}
    if declared != actual:
        raise ValueError('Complete comparator/finalist plugin.json+src tree differs')
    return project, files


def functional_check(runtime_path, runtime_sha, seal, seal_sha):
    runtime_path = common.checked_file({'path': str(runtime_path), 'sha256': runtime_sha})
    runtime = json.loads(runtime_path.read_text())
    source = Path(runtime['source_checkout'])
    git = lambda *args: subprocess.check_output(['git', '-C', str(source), *args])
    if (runtime['source_kind'] != 'unpublished_patch' or runtime['source_commit'] is not None
            or runtime['published'] is not False
            or git('rev-parse', 'HEAD').decode().strip() != runtime['base_commit']):
        raise ValueError('Functional unpublished source identity differs')
    patch = common.checked_file(runtime['source_patch'])
    if patch.read_bytes() != git('diff', '--binary', runtime['base_commit'], '--'):
        raise ValueError('Functional frozen patch differs from source')
    paths = sorted(set(git('ls-files', '--cached', '--others', '--exclude-standard', '-z').decode().split('\0')) - {''})
    if {name: sha256(source / name) for name in paths} != runtime['source_files']:
        raise ValueError('Full functional intended source inventory differs')
    source_archive = archive_equal(runtime['source_archive'], {name: source / name for name in paths})
    subprocess.run(['git', '-C', str(source), 'apply', '--reverse', '--check', str(patch)], check=True)
    for group in ('installed_files', 'distribution_metadata_files'):
        for path, digest in runtime[group].items():
            common.checked_file({'path': path, 'sha256': digest})
    installed = Path(runtime['installed_package'])
    actual_installed = {str(p): sha256(p) for p in sorted(installed.rglob('*'))
                        if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}
    if actual_installed != runtime['installed_files']:
        raise ValueError('Full functional installed tree differs')
    package = json.loads(common.checked_file(runtime['package_report']).read_text())
    with zipfile.ZipFile(common.checked_file(runtime['wheel'])) as wheel:
        names = [name for name in wheel.namelist() if name.startswith('dsp_lab/') and not name.endswith('/')]
        if {name[len('dsp_lab/'):] for name in names} != {str(Path(p).relative_to(installed)) for p in actual_installed}:
            raise ValueError('Full installed/wheel member inventory differs')
        for name in names:
            relative = name[len('dsp_lab/'):]
            if wheel.read(name) != (installed / relative).read_bytes():
                raise ValueError('Full installed/wheel member bytes differ')
            if (source / 'src/dsp_lab' / relative).read_bytes() != wheel.read(name):
                raise ValueError('Functional wheel/source runtime member differs')
    common.checked_file(runtime['sdist'])
    for old in package['old_package_inventory']:
        relative = old['path'][len('src/dsp_lab/'):]
        actual_old = Path('/private/tmp/voxshift-formant-env/lib/python3.13/site-packages/dsp_lab') / relative
        if len({old['base_sha256'], sha256(actual_old), sha256(installed / relative), sha256(source / old['path'])}) != 1:
            raise ValueError('Historical functional runtime resource changed')
    # Use the unchanged F300 dependency API in the executing functional Python,
    # then the already-tested plugin-specific native75 public preflight.
    program = '''import sys;sys.dont_write_bytecode=True
import json
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,sys.argv[1]);sys.path.insert(0,sys.argv[2])
import native75
seal,runtime,records=native75.preflight(SimpleNamespace(seal=Path(sys.argv[3]),seal_sha=sys.argv[4],runtime_record=Path(sys.argv[5]),output=Path(sys.argv[6])))
print(json.dumps({'verified_records':len(records),'dependency_count':len(runtime['dependency_files']),'dsp_lab':runtime['dsp_lab'],'private_contents_accessed':False}))
'''
    command = [runtime['python'], '-B', '-c', program, str(ROOT / 'comparison'),
               str(ROOT / 'evidence/formant-500/reproduction/agent093'), str(seal), seal_sha,
               str(runtime_path), '/private/tmp/voxshift-f500-agent094-preflight-no-output']
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    preflight = json.loads(result.stdout)
    return {'runtime_freeze': record(runtime_path), 'source_archive': source_archive,
            'source_files': len(paths), 'installed_runtime_files': len(actual_installed),
            'old_runtime_resources_unchanged': len(package['old_package_inventory']),
            'source_kind': runtime['source_kind'], 'source_commit': None, 'published': False,
            'existing_native75_public_preflight': preflight}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frozen-root', type=Path, required=True)
    parser.add_argument('--expected-sha256', required=True)
    parser.add_argument('--functional-runtime', type=Path, required=True)
    parser.add_argument('--functional-runtime-sha256', required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    if args.report.exists() or args.report.is_symlink():
        raise FileExistsError('Independent report must be new')
    report = {'schema': 'voxshift-f500-agent094-independent-public-freeze-attestation-v1',
              'status': 'incomplete', 'passed': False, 'blockers': [],
              'private_contents_accessed': False, 'fresh_private_paths_resolved': False,
              'new_audio_reads': 0, 'new_captures': 0, 'source_or_environment_mutations': False,
              'created_utc': datetime.now(timezone.utc).isoformat(), 'reproducer': record(__file__)}
    try:
        seal = common.checked_file({'path': str(args.frozen_root), 'sha256': args.expected_sha256})
        frozen = json.loads(seal.read_text())
        report['seal'] = record(seal)
        # The production public-only APIs remain the authority. No private
        # helper is called and the private path stays an uninterpreted string.
        identities = capture.attest(frozen)
        report['existing_f500_f300_public_attestation'] = {'passed': True, 'identity_count': len(identities),
                                                         'identities': identities}
        compiler = json.loads(common.checked_file(frozen['compiler_attestation']).read_text())
        version = subprocess.check_output([compiler['compiler_path'], '--version'], text=True)
        if version != compiler['compiler_version']:
            raise ValueError('Actual compiler frontend version differs')
        report['compiler'] = {'attestation': frozen['compiler_attestation'], 'frontend': record(compiler['compiler_path']),
                              'backend': record(compiler['backend_path']), 'sdk_settings': compiler['sdk_settings'],
                              'exact_command': compiler['compiler_command'], 'version_equal': True}
        archives = []
        entries = [*frozen['comparators'].items(), *frozen['secondary_comparators'].items(),
                   *[(c['candidate_id'], c) for c in frozen['candidates']]]
        for name, entry in entries:
            project, files = source_tree(entry)
            with tarfile.open(entry['source_archive']['path']) as archive:
                names = {m.name for m in archive.getmembers() if m.isfile()}
            prefix = 'project/' if 'project/plugin.json' in names else ''
            archives.append({'name': name, **archive_equal(entry['source_archive'], files, prefix)})
        for field, folder in (('framework_archive', 'framework'), ('sdk_archive', 'scripts')):
            expected = {str(p.relative_to(ROOT)): p for p in (ROOT / folder).rglob('*')
                        if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}
            unique = {e[field]['path']: e[field] for _, e in entries}
            for artifact in unique.values():
                archives.append({'name': folder, **archive_equal(artifact, expected)})
        report['archive_actual_content_checks'] = archives
        development = json.loads((ROOT / 'evidence/formant-500/development-seal.json').read_text())
        manifest_path = common.checked_file(development['manifest'])
        manifest = json.loads(manifest_path.read_text())
        transformations = []
        for entry in frozen['candidates']:
            _, _, model = models.load_candidate(manifest_path, entry['candidate_id'])
            validated = models.validate_project(model, manifest)
            project, files = source_tree(entry)
            expected = {'plugin.json': models.MANIFEST_SHA, **validated['source_sha256']}
            if {name: sha256(path) for name, path in files.items()} != expected:
                raise ValueError('Compiled project differs from exact declared model transformation')
            if entry['definitions'] != [f'{key}={value}' for key, value in sorted(model['definitions'].items())]:
                raise ValueError('Compiled definitions differ from generated model declaration')
            transformations.append({'candidate_id': entry['candidate_id'], 'binary_sha256': entry['binary_sha256'],
                                    'validated_model': validated, 'compiled_project_equals_declared_transform': True})
        report['exact_finalists'] = transformations
        report['selection'] = frozen.get('selection')
        if report['selection'] is None:
            raise ValueError('Final root selection path/hash is absent')
        selection = json.loads(common.checked_file(report['selection']).read_text())
        if (selection['status'] != 'finalists_selected_before_reserved_access'
                or [r['candidate_id'] for r in selection['candidates']] != [r['candidate_id'] for r in frozen['candidates']]):
            raise ValueError('Exact final selection is not bound to frozen candidates')
        bound = {str(Path(r['path']).resolve()): r['sha256'] for r in frozen.get('development_amendments', [])}
        bound.update(identities)
        expected_root_records = [ROOT / 'evidence/formant-500/PROTOCOL.md', manifest_path,
                                 Path(models.__file__), ROOT / 'evidence/formant-500/agent002-proposal.md',
                                 ROOT / 'evidence/formant-500/development-seal.json',
                                 ROOT / 'evidence/formant-500/phase-selection-plan.json']
        for path in expected_root_records:
            if bound.get(str(path.resolve())) != sha256(path):
                raise ValueError('Root protocol/generator/model/development/phase selection record is not sealed: ' + str(path))
        for path in (ROOT / 'evidence/formant-500/reproduction/agent093').glob('*.py'):
            if bound.get(str(path.resolve())) != sha256(path):
                raise ValueError('Functional adapter/test source is not sealed: ' + str(path))
        report['functional_runtime'] = functional_check(args.functional_runtime, args.functional_runtime_sha256,
                                                        seal, args.expected_sha256)
        if bound.get(str(args.functional_runtime.resolve())) != args.functional_runtime_sha256:
            raise ValueError('Separate local functional runtime freeze is not in root seal')
        common.checked_file({'path': str(seal), 'sha256': args.expected_sha256})
        report.update(status='passed_public_only_complete_freeze_attestation', passed=True,
                      limitations=['Functional native75/engineering gates have not been run by this auditor.',
                                   'Inherited absent raw functional data and incomplete/failed baselines remain explicit; no inferred pass.',
                                   'The 196 historical comparator byte checks retain only their original fixture scope.',
                                   'Runtime inventory is executable Python/SDK/compiler identity, not a whole operating-system snapshot.',
                                   'No listening, sonic identity, fresh qualification, release/MPC or promotion claim.'])
    except Exception as error:
        report['status'] = 'blocked_public_freeze_attestation'
        report['blockers'].append({'type': type(error).__name__, 'error': str(error)})
    write_json(args.report, report)
    print(json.dumps({'report': record(args.report), 'status': report['status'], 'passed': report['passed'],
                      'blockers': report['blockers'], 'private_contents_accessed': False}, indent=2))
    if not report['passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
