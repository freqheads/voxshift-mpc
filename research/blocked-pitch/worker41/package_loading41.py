"""Stage Worker41's two-library loading fix over the protected 535-file rollback.

The SDK packager and DSP Lab workspace are unchanged. This thin consumer recipe
owns only VoxShift's exact rollback/library identities and preservation gates.
No compiler, target runner, device, installer or restart is invoked.
"""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import time
import zipfile

from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace


REPO = Path(__file__).resolve().parents[3]
OWN = REPO/'evidence/blocked-pitch/worker41/loading-package01'
ROLLBACK = REPO/'measurements/blocked-pitch/host38/rollback-preparation01/rollback/FreqHeads - VST - VoxShift 0.2.0.zip'
ROLLBACK_SHA = '906b1372c6c0edc6c568aa572ecbc5eefd7768595a41c50289ba81d0207733ab'
BUILD = REPO/'evidence/blocked-pitch/worker41/loading-arm02'
BUILD_PLAN_SHA = '2552aa4bc55d228c9d2ea711164e7e3af30be9688ad2a41cf4625e59aad98932'
FOLDER = 'FreqHeads - VST - VoxShift'
LIBRARIES = {
    'arm32': ('VST/voxshift-arm32.so', 'eab2db2534611f1ada55c8c6e64428726b35f3dddabd3970f15ef1d2a6ca5dba', 330900, 1, 40),
    'arm64': ('VST/voxshift-arm64.so', '1970873d6022813ed7aa96264b988e34e789c20b33a2b8b4941bc295456db13d', 418624, 2, 183),
}


def require(value, reason):
    if not value:
        raise ValueError(reason)


def digest(data):
    return dict(sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))


def inspect_payload(archive, *, packaged=False):
    """VoxShift archive boundary: fixed folder, no duplicate/unsafe members."""
    payload, extras, names = {}, {}, set()
    with zipfile.ZipFile(archive) as source:
        require(source.testzip() is None, 'Archive CRC failure')
        for item in source.infolist():
            path = PurePosixPath(item.filename)
            require(not path.is_absolute() and '..' not in path.parts and '\\' not in item.filename,
                    'Unsafe archive member')
            require(item.filename not in names, 'Duplicate archive member')
            names.add(item.filename)
            require(not stat.S_ISLNK(item.external_attr >> 16), 'Symlink archive member')
            if item.is_dir():
                continue
            if path.parts[0] == FOLDER:
                require(len(path.parts) > 1, 'Invalid plugin file path')
                payload[str(PurePosixPath(*path.parts[1:]))] = digest(source.read(item))
            else:
                extras[item.filename] = digest(source.read(item))
    require(len(payload) == 535, 'Expected exactly 535 plugin payload files')
    require(set(extras) == ({'INSTALL.txt'} if packaged else set()), 'Unexpected non-payload archive member')
    return payload, extras


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
            'Use isolated, unoptimized Python -I -B')
    output = args.output.resolve()
    require(output == OWN, 'Unexpected output ownership prefix')
    output.mkdir(parents=True, exist_ok=False)
    record = dict(schema='voxshift-worker41-loading-package-v1', status='preflight',
        started_unix=time.time(), recipe_sha256=sha256(__file__), device_action=False,
        install=False, restart=False, compiler_invoked=False, target_execution=False)
    workspace = None
    try:
        require(sha256(ROLLBACK) == ROLLBACK_SHA, 'Protected rollback ZIP changed')
        require(sha256(BUILD/'plan.json') == BUILD_PLAN_SHA, 'Bound ARM build plan changed')
        build = json.loads((BUILD/'result.json').read_text())
        build_plan = json.loads((BUILD/'plan.json').read_text())
        require(build['build_returncode'] == 0 and build['plan_frozen_before_compilation'],
                'Actual SDK ARM build did not pass')
        require(set(build['builds']) == {'native', 'arm32', 'arm64'}, 'Missing target build evidence')
        require(build_plan['role']['shared_pin'] == '58b0d3df78611089b80d910fad3a3295360c69d2' and
                build_plan['role']['flags'][-1] == '-DVOXSHIFT_RESEARCH_HEAP_STAGED_SETUP=1',
                'Unexpected selected loading repair')
        baseline, _ = inspect_payload(ROLLBACK)
        rollback_verification = REPO/'measurements/blocked-pitch/host38/rollback-preparation01/verification.json'
        verification = json.loads(rollback_verification.read_text())
        require(verification['rollback_zip']['sha256'] == ROLLBACK_SHA and
                verification['all_remote_local_hashes_sizes_exact'], 'Rollback export qualification differs')
        with zipfile.ZipFile(ROLLBACK) as source:
            manifest_bytes = source.read(FOLDER+'/plugin.json')
        manifest = json.loads(manifest_bytes)
        require(manifest['uid'] == 'FzhR' and manifest['name'] == 'VoxShift' and
                manifest['manufacturer'] == 'FreqHeads' and manifest['version'] == '0.2.0',
                'Protected plugin identity changed')
        libraries = {}
        for target, (relative, expected_hash, expected_bytes, elf_class, machine) in LIBRARIES.items():
            item = build['builds'][target]
            path = Path(item['library']['path'])
            require(path == Path('/private/tmp/voxshift-worker41-loading-arm02-artifacts')/Path(relative).name,
                    'Unexpected active library path')
            require(sha256(path) == expected_hash == item['library']['sha256'] and
                    path.stat().st_size == expected_bytes == item['library']['bytes'], 'Active ARM library changed')
            require(item['dependency_proof']['all_shared_in_role_snapshot'] and
                    item['dependency_proof']['no_live_root_or_borrowed_mpc_support'], 'ARM dependency closure differs')
            header = path.read_bytes()[:64]
            require(header[:4] == b'\x7fELF' and header[4] == elf_class and header[5] == 1 and
                    int.from_bytes(header[16:18], 'little') == 3 and
                    int.from_bytes(header[18:20], 'little') == machine, 'ARM ELF identity differs')
            libraries[target] = dict(source=str(path), relative=relative, sha256=expected_hash,
                bytes=expected_bytes, ELF_class=elf_class, ELF_machine=machine)
        scripts = {}
        for name in ('package.py', 'signing.py'):
            path = REPO/'scripts'/name
            expected = build_plan['role']['support_inventory']['scripts'][name]
            require(sha256(path) == expected['sha256'] and path.stat().st_size == expected['bytes'],
                    'Supported SDK packaging source changed')
            scripts[name] = dict(source=str(path), **expected)
        metadata = json.loads((BUILD/'parameters.json').read_text())
        expected_metadata = json.loads((REPO/'evidence/blocked-pitch/opt40/preservation01/runs/combined01/candidate-params.json').read_text())
        require(metadata == expected_metadata and len(metadata['params']) == 13 and metadata['numPrograms'] == 7,
                'Actual SDK parameter/program metadata changed')
        with audio_workspace() as workspace:
            project = workspace/'project'
            built = project/'build'/FOLDER
            script_root = workspace/'sdk/scripts'
            command = [str(Path(sys.executable).absolute()), '-I', '-B', str(script_root/'package.py'),
                       str(project), '--out', str(output)]
            planned = dict(schema='voxshift-worker41-loading-package-plan-v1', created_unix=time.time(),
                recipe_sha256=sha256(__file__), tools=dict(python=str(Path(sys.executable).absolute()),
                    python_sha256=sha256(sys.executable), dsp_lab=toolchain()),
                protected_rollback=dict(path=str(ROLLBACK), sha256=ROLLBACK_SHA, bytes=ROLLBACK.stat().st_size,
                    verification=str(rollback_verification), verification_sha256=sha256(rollback_verification)),
                source_payload_manifest=baseline, payload_file_count=535, libraries=libraries,
                supported_sdk_scripts=scripts, package_argv=command, workspace=str(workspace),
                build_plan=dict(path=str(BUILD/'plan.json'), sha256=BUILD_PLAN_SHA),
                build_result=dict(path=str(BUILD/'result.json'), sha256=sha256(BUILD/'result.json'),
                    status=build['status'], diagnostics_error=build.get('error'),
                    SDK_build_returncode=build['build_returncode']),
                build_scope='ARM production builds/dependencies/ELF passed; separate stack diagnostic failed and is not relabeled',
                expected_changed_payload_paths=sorted(item['relative'] for item in libraries.values()),
                expected_unchanged_payload_count=533, expected_archive_files=536,
                generated_non_payload_document='INSTALL.txt added by unchanged SDK package.py',
                preserved_fields=dict(name=manifest['name'], manufacturer=manifest['manufacturer'],
                    uid=manifest['uid'], version=manifest['version'], file32=manifest['file32'], file64=manifest['file64']),
                source_default_pin_changes=False, device_action=False, install=False, restart=False,
                target_execution=False, compiler_invoked=False)
            write_json(output/'plan.json', planned)
            record.update(status='plan_frozen_before_staging', plan_sha256=sha256(output/'plan.json'))
            write_json(output/'result.json', record)
            shutil.copyfile(__file__, output/Path(__file__).name)
            # All packaging inputs and the exact argv above are frozen before
            # extraction, ARM replacement, script copies or package mutation.
            built.mkdir(parents=True)
            with zipfile.ZipFile(ROLLBACK) as source:
                for item in source.infolist():
                    if item.is_dir():
                        continue
                    relative = PurePosixPath(item.filename).relative_to(FOLDER)
                    destination = built.joinpath(*relative.parts)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(source.read(item))
            staged_original = {str(p.relative_to(built)): digest(p.read_bytes()) for p in built.rglob('*') if p.is_file()}
            require(staged_original == baseline, 'Rollback extraction bytes differ')
            for item in libraries.values():
                shutil.copyfile(item['source'], built/item['relative'])
            shutil.copyfile(built/'plugin.json', project/'plugin.json')
            script_root.mkdir(parents=True)
            for name, item in scripts.items():
                shutil.copyfile(item['source'], script_root/name)
                require(sha256(script_root/name) == item['sha256'], 'Copied SDK packaging source changed')
            environment = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PIP_NO_INDEX='1')
            ran = subprocess.run(command, cwd=workspace, env=environment, capture_output=True, text=True, timeout=120)
            (output/'package.stdout.log').write_text(ran.stdout)
            (output/'package.stderr.log').write_text(ran.stderr)
            record.update(package_returncode=ran.returncode)
            write_json(output/'result.json', record)
            ran.check_returncode()
            archive = output/'voxshift-0.2.0-mpc.zip'
            candidate, extras = inspect_payload(archive, packaged=True)
            require(set(candidate) == set(baseline), 'Packaged payload path set changed')
            changed = sorted(name for name in baseline if candidate[name] != baseline[name])
            require(changed == planned['expected_changed_payload_paths'], 'Package changed outside exactly two ARM libraries')
            for item in libraries.values():
                require(candidate[item['relative']] == dict(sha256=item['sha256'], bytes=item['bytes']),
                        'Packaged ARM bytes differ from qualified active artifact')
            require(sum(candidate[name] == baseline[name] for name in baseline) == 533,
                    'Unchanged payload count differs')
            with zipfile.ZipFile(archive) as source:
                require(source.read(FOLDER+'/plugin.json') == manifest_bytes, 'Plugin metadata bytes changed')
            require(sha256(ROLLBACK) == ROLLBACK_SHA, 'Protected rollback mutated during packaging')
            require(sha256(output/'plan.json') == record['plan_sha256'], 'Frozen package plan changed')
            write_json(output/'payload-manifest.json', candidate)
            record.update(status='local_loading_fix_archive_staged_535_payload_only_two_ARM_changed',
                archive=dict(path=str(archive), sha256=sha256(archive), bytes=archive.stat().st_size),
                payload_file_count=535, archive_file_count=536, unchanged_payload_file_count=533,
                changed_payload_paths=changed, added_payload_paths=[], removed_payload_paths=[],
                generated_non_payload_documents=extras, uid_names_presets_UI_metadata_preserved_exact=True,
                protected_rollback_unchanged=True, actual_13_parameters_7_programs_exact=True,
                ARM_target_runtime_or_loading_qualified=False,
                staging_scope='Local package only; root owns loading tests, deployment and restart decisions')
    except BaseException as error:
        record.update(status='failure_retained', error=repr(error))
        raise
    finally:
        record.update(ended_unix=time.time(), owned_workspace_removed=workspace is not None and not workspace.exists())
        write_json(output/'result.json', record)
    print(json.dumps({key: record[key] for key in ('status', 'plan_sha256', 'archive', 'payload_file_count',
                                                  'unchanged_payload_file_count', 'changed_payload_paths', 'owned_workspace_removed')}))


if __name__ == '__main__':
    main()
