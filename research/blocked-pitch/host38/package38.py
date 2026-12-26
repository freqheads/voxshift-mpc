"""Finish Host38 packaging while retaining the failed strict UI-advisory check.

This explicit post-build policy accepts zero SDK errors and no new advisories
relative to the unchanged approved skin. It never labels strict validation a
pass or changes the sound/timing gates. No compilation or device action occurs.
"""
from pathlib import Path
import argparse
import json
import subprocess
import sys
import time
import zipfile

from dsp_lab.provenance import sha256, toolchain, write_json

REPO = Path(__file__).resolve().parents[3]
FOLDER = 'FreqHeads - VST - VoxShift'


def inventory(root):
    return {str(p.relative_to(root)): dict(sha256=sha256(p), bytes=p.stat().st_size)
            for p in sorted(root.rglob('*')) if p.is_file()}


def main():
    if sys.flags.optimize:
        raise RuntimeError('Preservation assertions require unoptimized Python')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--advisory-review', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    build = args.build.resolve(strict=True)
    receipt = build / 'result.json'
    review_copy = output / 'advisory-review.json'
    review_copy.write_bytes(args.advisory_review.read_bytes())
    record = dict(schema='voxshift-host38-explicit-package-finalization-v1',
                  status='preflight', started_unix=time.time(), driver_sha256=sha256(__file__),
                  source_build_receipt=dict(path=str(receipt), sha256=sha256(receipt)),
                  review_receipt=dict(path=str(review_copy), sha256=sha256(review_copy),
                                      copied_from=str(args.advisory_review)),
                  policy='Post-build/pre-capture: zero SDK errors, exact existing UI advisories and every approved skin byte preserved. Original strict failure remains failed; no sound/timing gate changed.',
                  strict_validation_passed=False, device_action=False)
    try:
        raw = json.loads(receipt.read_text())
        review = json.loads(review_copy.read_text())
        assert raw['status'] == 'failure_retained' and raw['package_validation']['returncode'] == 1
        assert review['source_build_result_sha256'] == sha256(receipt)
        assert review['original_failure_retained'] and review['validator_exact_frozen_head_and_build']
        assert review['candidate_matches_original_warning_list'] and review['ordinary_warning_list_exact']
        candidate, ordinary = review['results']['host38'], review['results']['ordinary_existing']
        assert candidate['returncode'] == ordinary['returncode'] == 1
        assert candidate['errors'] == ordinary['errors'] == []
        assert len(candidate['warnings']) == 3 and candidate['warnings'] == ordinary['warnings']
        assert raw['tools'] == toolchain() and raw['tools']['source_commit'] == '3ef60db5648d3bdf6fcd728e77b0e7751f8469e3'
        assert sha256(Path(__file__).with_name('build38.py')) == raw['driver_sha256']
        assert len(raw['captures']) == len(raw['declared_cases']) == 17
        assert sum(c['frames'] for c in raw['declared_cases']) == 9881216
        assert [c['id'] for c in raw['declared_cases']] == [c['case'] for c in raw['captures']]
        for case in raw['captures']:
            assert case['input_sha256'] == case['expected_input_sha256']
            assert [c['role'] for c in case['captures']] == ['sdk34', 'disabled', 'profile']
            assert len({c['output_sha256'] for c in case['captures']}) == 1
            for c in case['captures']:
                assert c['status'] == 'render_completed' and c['metadata_status'] == 'completed' and c['finite']
                assert c['metadata_frames'] == c['frames'] and c['metadata_callbacks'] * 128 == c['frames']
                assert c['latency_samples'] == 0 and c['fp_environment']['all_callback_caller_FP_preserved'] is True
                if c['role'] != 'sdk34':
                    assert c['complete_pcm_bytes_exact'] is True and c['controls_and_fp_exact'] is True
        assert all(value['returncode'] == 0 for value in raw['builds'].values())
        assert raw['builds']['profile']['parameters13_programs7_exact'] is True
        for role in ('disabled', 'profile'):
            assert sha256(build / role / 'build/native/voxshift.dylib') == raw['builds'][role]['native_sha256']
        for name in ('validate.py', 'package.py'):
            assert sha256(REPO / 'scripts' / name) == raw['sdk_source']['scripts/' + name]['sha256']
        skin = REPO / 'plugins/VoxShift/skins'
        project = build / 'profile'
        package = project / 'build' / FOLDER
        ordinary_skin = REPO / 'plugins/VoxShift/build' / FOLDER / 'Plugin Skins'
        assert inventory(package / 'Plugin Skins') == inventory(skin) == inventory(ordinary_skin)
        record.update(approved_skin_bytes_exact=True,
                      skin_identity_scope='All generated skin files byte-identical to canonical source skins and the existing ordinary built package. Generated skins are Git-ignored; no direct Git HEAD sprite-byte claim is inferred.',
                      ordinary_skin_path=str(ordinary_skin),
                      retained_advisories=candidate['warnings'], package_files_before=inventory(package),
                      actual_arm_artifact_hash_scope='First explicit complete artifact inventory after the retained strict-validation failure; no earlier ARM hash timing is inferred')
        write_json(output / 'result.json', record)
        validation = [sys.executable, '-B', str(REPO / 'scripts/validate.py'), str(package),
                      '--params', str(project / 'build/params.json')]
        checked = subprocess.run(validation, capture_output=True, text=True, timeout=120)
        warnings = [line for line in checked.stdout.splitlines() if line.startswith('WARN   ')]
        errors = [line for line in checked.stdout.splitlines() if line.startswith('ERROR  ')]
        record['validation'] = dict(argv=validation, returncode=checked.returncode,
                                    stdout=checked.stdout, stderr=checked.stderr,
                                    errors=errors, warnings=warnings, strict=False)
        write_json(output / 'result.json', record)
        checked.check_returncode()
        assert not errors and warnings == candidate['warnings']
        command = [sys.executable, '-B', str(REPO / 'scripts/package.py'), str(project)]
        made = subprocess.run(command, capture_output=True, text=True, timeout=120)
        record['packaging'] = dict(argv=command, returncode=made.returncode,
                                   stdout=made.stdout, stderr=made.stderr)
        write_json(output / 'result.json', record)
        made.check_returncode()
        assert inventory(package) == record['package_files_before']
        archives = sorted((project / 'dist').glob('*.zip'))
        assert len(archives) == 1
        with zipfile.ZipFile(archives[0]) as archive:
            all_names = archive.namelist()
            assert len(all_names) == len(set(all_names)), 'Duplicate ZIP members'
            assert {name for name in all_names if not name.startswith(FOLDER + '/')} == {'INSTALL.txt'}
            names = {name[len(FOLDER) + 1:]: name for name in archive.namelist() if name.startswith(FOLDER + '/')}
            assert set(names) == set(record['package_files_before'])
            import hashlib
            for name, expected in record['package_files_before'].items():
                data = archive.read(names[name])
                assert len(data) == expected['bytes'] and hashlib.sha256(data).hexdigest() == expected['sha256']
        record.update(status='diagnostic_package_prepared_with_unchanged_existing_ui_advisories',
                      archive=dict(path=str(archives[0]), sha256=sha256(archives[0]), bytes=archives[0].stat().st_size),
                      archive_contents_exact=True, audio_preservation_cases=17,
                      complete_frames_per_role=9881216,
                      production_deadline_admission=False, installed_host_capture=False)
    except BaseException as error:
        record.update(status='failure_retained', error=repr(error))
        raise
    finally:
        record['ended_unix'] = time.time()
        write_json(output / 'result.json', record)


if __name__ == '__main__':
    main()
