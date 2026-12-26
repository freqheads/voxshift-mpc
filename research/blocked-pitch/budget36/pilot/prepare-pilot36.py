"""Local-only preparation of the frozen35/four-role SDK36 pilot; no device I/O."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time

from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path('/private/tmp/voxshift-budget36')
OLD = Path('/private/tmp/voxshift-practical35-device')
NATIVE = Path('/private/tmp/voxshift-practical35-recovery')
BUILD = ROOT / 'build36-zero-final-aligned-final-nominal-final.json'
ROLES = ['baseline34', 'zero-final', 'aligned-final', 'nominal-final']
CASE_IDS = ['primary-continuous20', 'primary-silence60',
            'secondary-continuous20', 'secondary-silence60']
PLAN_KEYS = {'fixture_source', 'observation_adapter', 'remote_adapter', 'sdk',
             'guard', 'probe', 'libraries', 'role_order', 'cases'}


def ident(path):
    path = Path(path)
    assert path.is_file(), str(path)
    return {'path': str(path), 'sha256': sha256(path)}


def checked(item):
    assert ident(item['path']) == {k: item[k] for k in ('path', 'sha256')}, item
    if 'bytes' in item:
        assert Path(item['path']).stat().st_size == item['bytes'], item
    return item


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def main():
    report = {'schema': 'voxshift36-local-pilot-preparation-v1', 'status': 'preparing',
              'started_unix': time.time(), 'scope': 'Local plan/source proof and A55 cross-compile only; no probe execution, device, network, private audio, Git or release.'}
    record = ROOT / 'pilot-prepare36.json'
    log = ROOT / 'pilot-prepare36.log'
    write_json(record, report)
    try:
        # The builder's exact implemented terminal status is checked before any
        # candidate or baseline artifact is hashed.
        build = json.loads(BUILD.read_text())
        assert build['status'] == 'built_two_development_compositions'
        assert set(build['roles']) == set(ROLES[1:])
        assert all(row['returncode'] == 0 and row['metadata13_programs7_exact'] is True
                   for row in build['roles'].values())
        assert 'ended_unix' in build and build['compiler_cache_removed'] is True
        report['matched_build'] = ident(BUILD)
        report['matched_build_status'] = build['status']

        policy_path = OLD / 'source-policy35.json'
        policy = json.loads(policy_path.read_text())
        original_build_path = OLD / 'arm-build35.json'
        original_build = json.loads(original_build_path.read_text())
        assert original_build['pass'] is True and original_build['returncode'] == 0
        assert original_build['argv'] == original_build['actual_completed_process_args']
        plan35_id = checked(policy['native_plan'])
        plan35 = json.loads(Path(plan35_id['path']).read_text())
        assert plan35_id == {k: original_build['native_plan'][k] for k in ('path', 'sha256')}
        assert plan35['rate'] == 44100 and plan35['block'] == 128
        assert plan35['toolchain']['source_commit'] == 'f3918c06f135b2a4a621f492a584627b6115c55f'
        for item in [*plan35['source_and_tool_files'],
                     *(plan35['shared'][key] for key in ('header', 'hosts_module', 'validation',
                         'transport_validation', 'installed_runtime_binding', 'installed_direct_url'))]:
            checked(item)
        checked(policy['native_driver'])
        checked(policy['native_probe'])
        checked(policy['remote_adapter'])
        assert checked(original_build['source'])['sha256'] == policy['native_probe']['sha256']

        tools_id = checked(original_build['tools_binding'])
        tools = json.loads(Path(tools_id['path']).read_text())
        assert tools['pass'] is True and tools['toolchain'] == toolchain()
        assert toolchain() == {'package': 'freqheads-dsp-lab', 'version': '1.2.0.dev32',
                               'source_commit': '7d065ec6b8f28619195fbdfe679d56204a999109'}
        assert Path(sys.prefix).resolve() == Path(tools['prefix']).resolve()
        assert sys.flags.isolated and sys.dont_write_bytecode
        assert str(get_include()) == original_build['include_dir']
        for key in ('interpreter', 'direct_url_file', 'hosts_module', 'cadence_header', 'benchmark_header'):
            checked(tools[key])
        assert tools['direct_url']['vcs_info']['commit_id'] == toolchain()['source_commit']
        assert tools['cadence_header']['sha256'] == plan35['shared']['header']['sha256']
        assert tools['hosts_module']['sha256'] == plan35['shared']['hosts_module']['sha256']

        fixture = load(policy['native_driver']['path'], 'pilot36_original35_fixture')
        stripped = [{k: v for k, v in row.items() if k not in
                     ('generated_input_sha256', 'actual_processed_seconds')} for row in plan35['cases']]
        assert fixture.declarations() == stripped
        cases = [copy.deepcopy(row) for row in plan35['cases'] if row['id'] in CASE_IDS]
        assert [row['id'] for row in cases] == CASE_IDS and len(cases) == 4
        generated = []
        for case in cases:
            with audio_workspace():
                data = fixture.source(case)
                actual = fixture.digest(data)
                assert actual == case['generated_input_sha256']
                generated.append({'case': case['id'], 'frames': case['frames'],
                                  'sha256': actual, 'matches_frozen35': True})
                del data

        remote_adapter = load(policy['remote_adapter']['path'], 'pilot36_original_remote')
        sdk = Path(policy['sdk_snapshot'])
        sdk_python = remote_adapter.sdk_python_dependencies(sdk)
        assert sdk_python == policy['sdk_python_files']
        baseline = copy.deepcopy(plan35['libraries']['candidate']['artifacts']['arm64'])
        checked(plan35['libraries']['candidate']['build'])
        assert plan35['libraries']['candidate']['build']['sha256'] == build['baseline_sdk34_build_sha256']
        assert baseline == {k: original_build['compiled_libraries_unchanged']['candidate']['arm64'][k]
                            for k in ('path', 'sha256')}
        checked(baseline)
        libraries = {'baseline34': baseline}
        relative = 'build/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so'
        for role in ROLES[1:]:
            row = build['roles'][role]
            path = Path(row['project']) / relative
            expected = row['artifacts'][relative]
            item = ident(path)
            assert item['sha256'] == expected['sha256'] and path.stat().st_size == expected['bytes']
            libraries[role] = item

        guard35 = OLD / 'process_guard35.sh'
        freeze35 = json.loads((OLD / 'source-freeze35.json').read_text())
        assert sha256(guard35) == freeze35['files']['process_guard35.sh']
        old_allowlist = '"$directory/reference.so"|"$directory/candidate.so"'
        new_allowlist = '|'.join('"$directory/' + role + '.so"' for role in ROLES)
        original_guard = guard35.read_text()
        assert original_guard.count(old_allowlist) == 1
        guard = original_guard.replace('practical35', 'practical36').replace(old_allowlist, new_allowlist)
        guard_path = ROOT / 'pilot-guard36.sh'
        guard_path.write_text(guard)
        guard_path.chmod(0o700)
        syntax = subprocess.run(['/bin/sh', '-n', str(guard_path)], capture_output=True, text=True)
        assert syntax.returncode == 0, syntax.stderr

        command = list(original_build['argv'])
        binary, depfile = ROOT / 'pilot-probe36-arm64', ROOT / 'pilot-probe36-arm64.d'
        command[command.index('-MF') + 1] = str(depfile)
        command[command.index('-o') + 1] = str(binary)
        replacements = {original_build['argv'].index('-MF') + 1,
                        original_build['argv'].index('-o') + 1}
        assert [i for i, (old, new) in enumerate(zip(original_build['argv'], command)) if old != new] == sorted(replacements)
        assert command[command.index('-mcpu=cortex_a55')] == '-mcpu=cortex_a55'
        inputs = [ident(item['path']) for item in plan35['source_and_tool_files']]
        inputs += [ident(Path(original_build['include_dir']) / 'dsp_lab' / name)
                   for name in ('benchmark.hpp', 'callback_cadence.hpp')]
        started = time.time()
        with audio_workspace() as scratch:
            cache_root = scratch
            env = dict(os.environ)
            env.update({key: str(scratch) for key in ('TMPDIR', 'TMP', 'TEMP', 'TEST_AUDIO_DIR')})
            env.update(ZIG_LOCAL_CACHE_DIR=str(scratch / 'zig-local-cache'),
                       ZIG_GLOBAL_CACHE_DIR=str(scratch / 'zig-global-cache'),
                       PYTHONDONTWRITEBYTECODE='1')
            with log.open('w') as output:
                process = subprocess.run(command, cwd=scratch, env=env, stdout=output,
                                         stderr=subprocess.STDOUT, text=True, timeout=180)
            report['probe_build'] = {'argv': command, 'actual_completed_process_args': list(process.args),
                                     'returncode': process.returncode, 'started_unix': started,
                                     'ended_unix': time.time(), 'original_recipe': ident(original_build_path),
                                     'only_argv_changes': ['-MF depfile output', '-o binary output'],
                                     'cache_workspace': str(scratch), 'cache_environment':
                                     {k: env[k] for k in ('ZIG_LOCAL_CACHE_DIR', 'ZIG_GLOBAL_CACHE_DIR')}}
            assert process.returncode == 0
        report['probe_build']['temporary_cache_workspace_removed'] = not cache_root.exists()
        assert report['probe_build']['temporary_cache_workspace_removed']
        assert inputs == [ident(item['path']) for item in inputs]
        for item in libraries.values():
            checked(item)
        assert ident(BUILD) == report['matched_build']
        elf = binary.read_bytes()[:20]
        assert elf[:6] == b'\x7fELF\x02\x01' and int.from_bytes(elf[18:20], 'little') == 183
        report['probe_build'].update(binary=ident(binary), depfile=ident(depfile), log=ident(log),
                                     all_declared_inputs_unchanged_after_build=True,
                                     libraries_unchanged_after_build=True, little_endian_AArch64_ELF=True)

        plan = {'fixture_source': ident(policy['native_driver']['path']),
                'observation_adapter': ident(OLD / 'device35.py'),
                'remote_adapter': ident(policy['remote_adapter']['path']), 'sdk': str(sdk),
                'guard': ident(guard_path), 'probe': ident(binary), 'libraries': libraries,
                'role_order': ROLES, 'cases': cases}
        assert set(plan) == PLAN_KEYS and len(cases) * len(ROLES) == 16
        assert plan['observation_adapter']['sha256'] == freeze35['files']['device35.py']
        plan_path = ROOT / 'pilot-plan36.json'
        write_json(plan_path, plan)
        report.update(status='ready_local_only_root_review_and_release_required', ready=True,
                      plan=ident(plan_path), preparer=ident(__file__),
                      source_origins={'plan35': plan35_id, 'fixture_source': plan['fixture_source'],
                                      'probe_source': ident(policy['native_probe']['path']),
                                      'observation_adapter': plan['observation_adapter'],
                                      'remote_adapter': plan['remote_adapter'],
                                      'guard35': ident(guard35), 'arm_build35': ident(original_build_path),
                                      'source_policy35': ident(policy_path), 'tools_binding': tools_id},
                      tools=toolchain(), include_dir=str(get_include()), sdk_python_files=sdk_python,
                      generated_synthetic_hashes=generated, role_order=ROLES, libraries=libraries,
                      guard_derivation='Exact guard35 bytes except practical35→practical36 and four-role library allowlist; PID/starttime/path/cmdline hash stop mechanism preserved.',
                      guard_syntax={'argv': syntax.args, 'returncode': syntax.returncode,
                                    'stdout': syntax.stdout, 'stderr': syntax.stderr},
                      cells=16, captures_if_root_released=32, cases_unchanged_from_frozen35=True,
                      probe_source_unchanged=True, probe_executed=False, device_action=False,
                      release_created=False, root_release_required=True, maximum_root_window_seconds=1500,
                      limitation='Frozen original probe buffers metadata until normal completion; partial rows may be unavailable on hard failure. SDK standalone synthetic pilot is not actual-app, xrun, audible, physical-latency, universal-deadline or default admission.')
    except BaseException as error:
        report.update(status='failed_local_preparation_retained', ready=False, error=repr(error))
        raise
    finally:
        report['ended_unix'] = time.time()
        write_json(record, report)
    print(json.dumps({'ready': True, 'plan': report['plan'],
                      'probe': report['probe_build']['binary'], 'cells': 16}))


if __name__ == '__main__':
    main()
