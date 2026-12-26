"""Compose Host38 from the verified installed package and two qualified binaries.

Preserve every installed non-binary byte, including the actual MPC UI. Reuse
SDK validation/packaging; add no compiler, transport or deployment mechanism.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
import zipfile

from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace

REPO = Path(__file__).resolve().parents[3]
FOLDER = 'FreqHeads - VST - VoxShift'
ARM = ('VST/voxshift-arm32.so', 'VST/voxshift-arm64.so')


def inventory(root):
    return {str(p.relative_to(root)): dict(sha256=sha256(p), bytes=p.stat().st_size)
            for p in sorted(root.rglob('*')) if p.is_file()}


def unpack(archive, destination, expected):
    prefix = FOLDER + '/'
    with zipfile.ZipFile(archive) as source:
        names = [p.filename for p in source.infolist() if not p.is_dir()]
        assert len(names) == len(set(names))
        assert set(names) == {prefix + name for name in expected}
        for name, item in expected.items():
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            data = source.read(prefix + name)
            assert len(data) == item['bytes'] and hashlib.sha256(data).hexdigest() == item['sha256']
            target = destination / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)


def main():
    if sys.flags.optimize:
        raise RuntimeError('Preservation assertions require unoptimized Python')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepared-result', type=Path, required=True)
    parser.add_argument('--rollback-verification', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.absolute()
    out.mkdir(parents=True, exist_ok=False)
    record = dict(schema='voxshift-host38-installed-ui-composition-v1', status='preflight',
                  started_unix=time.time(), driver_sha256=sha256(__file__), device_action=False,
                  strict_validation_passed=False, production_deadline_admission=False,
                  installed_host_capture=False)
    try:
        prepared = json.loads(args.prepared_result.read_text())
        rollback = json.loads(args.rollback_verification.read_text())
        assert prepared['status'] == 'diagnostic_package_prepared_with_unchanged_existing_ui_advisories'
        assert prepared['audio_preservation_cases'] == 17 and prepared['complete_frames_per_role'] == 9881216
        assert prepared['archive_contents_exact'] and rollback['all_remote_local_hashes_sizes_exact'] and rollback['sdk_closed']
        old = Path(rollback['rollback_zip']['path'])
        assert sha256(old) == rollback['rollback_zip']['sha256']
        original_result = Path(prepared['source_build_receipt']['path'])
        assert sha256(original_result) == prepared['source_build_receipt']['sha256']
        raw = json.loads(original_result.read_text())
        project = out / 'project'
        package = project / 'build' / FOLDER
        unpack(old, package, rollback['files'])
        shutil.copyfile(package / 'plugin.json', project / 'plugin.json')
        expected = dict(rollback['files'])
        qualified_folder = original_result.parent / 'profile/build' / FOLDER
        for name in ARM:
            artifact = qualified_folder / name
            assert sha256(artifact) == prepared['package_files_before'][name]['sha256']
            shutil.copyfile(artifact, package / name)
            expected[name] = prepared['package_files_before'][name]
        assert inventory(package) == expected
        assert sorted(name for name in expected if expected[name] != rollback['files'][name]) == sorted(ARM)
        params = original_result.parent / 'profile/build/params.json'
        assert len(json.loads(params.read_text())['params']) == 13
        record.update(prepared_receipt=dict(path=str(args.prepared_result), sha256=sha256(args.prepared_result)),
                      rollback_verification=dict(path=str(args.rollback_verification), sha256=sha256(args.rollback_verification)),
                      rollback_zip_sha256=sha256(old), installed_files=len(expected),
                      only_changed_files=list(ARM), all_installed_nonbinary_bytes_exact=True,
                      files=expected, validations={})
        write_json(out / 'result.json', record)
        with audio_workspace() as control:
            baseline = control / FOLDER
            unpack(old, baseline, rollback['files'])
            for role, folder in (('installed_baseline', baseline), ('diagnostic', package)):
                for strict in (False, True):
                    key = role + ('_strict' if strict else '')
                    argv = [sys.executable, '-B', str(REPO / 'scripts/validate.py'), str(folder), '--params', str(params)]
                    if strict:
                        argv.append('--strict')
                    result = subprocess.run(argv, capture_output=True, text=True, timeout=60)
                    entry = dict(argv=argv, returncode=result.returncode, stdout=result.stdout, stderr=result.stderr,
                                 warnings=[line for line in result.stdout.splitlines() if line.startswith('WARN   ')],
                                 errors=[line for line in result.stdout.splitlines() if line.startswith('ERROR  ')])
                    record['validations'][key] = entry
                    write_json(out / 'result.json', record)
                    assert not entry['errors']
                    assert result.returncode == (1 if strict and entry['warnings'] else 0)
            baseline, candidate = record['validations']['installed_baseline'], record['validations']['diagnostic']
            assert baseline['warnings'] == candidate['warnings']
            assert record['validations']['installed_baseline_strict']['warnings'] == record['validations']['diagnostic_strict']['warnings'] == candidate['warnings']
        argv = [sys.executable, '-B', str(REPO / 'scripts/package.py'), str(project)]
        result = subprocess.run(argv, capture_output=True, text=True, timeout=60)
        record['packaging'] = dict(argv=argv, returncode=result.returncode, stdout=result.stdout, stderr=result.stderr)
        write_json(out / 'result.json', record)
        result.check_returncode()
        assert inventory(package) == expected
        archives = list((project / 'dist').glob('*.zip'))
        assert len(archives) == 1
        with zipfile.ZipFile(archives[0]) as source:
            names = source.namelist()
            assert len(names) == len(set(names))
            assert set(names) == {FOLDER + '/' + name for name in expected} | {'INSTALL.txt'}
            for name, item in expected.items():
                data = source.read(FOLDER + '/' + name)
                assert len(data) == item['bytes'] and hashlib.sha256(data).hexdigest() == item['sha256']
        record.update(status='separate_diagnostic_ready_exact_installed_ui_and_two_qualified_arm_binaries',
                      archive=dict(path=str(archives[0]), sha256=sha256(archives[0]), bytes=archives[0].stat().st_size),
                      unchanged_installed_advisories=candidate['warnings'],
                      strict_validation_passed=not bool(candidate['warnings']),
                      archive_contents_exact=True, audio_preservation_cases=17,
                      complete_frames_per_role=9881216)
    except BaseException as error:
        record.update(status='failure_retained', error=repr(error))
        raise
    finally:
        record['ended_unix'] = time.time()
        write_json(out / 'result.json', record)


if __name__ == '__main__':
    main()
