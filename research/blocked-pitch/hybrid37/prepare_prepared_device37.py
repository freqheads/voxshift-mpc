"""Offline preparation for the synchronous prepared-input A55 diagnostic.

Uses the actual isolated practical35 tools domain. No SSH, device inspection,
release, installation, restart, render or timing is performed here.
"""
from pathlib import Path
import copy
import importlib.util
import json
import os
import shlex
import subprocess
import sys
import time

from dsp_lab import hosts
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
ROOT = Path('/private/tmp/voxshift-hybrid37/prepared-device37')
OLD = Path('/private/tmp/voxshift-budget36')
CANDIDATE = Path('/private/tmp/voxshift-hybrid37/prepared-consumer01')
REFERENCE = Path('/private/tmp/voxshift-hybrid37/prepared-reference01')
ROLES = ['reference37', 'prepared37']
CASE_IDS = ['primary-continuous20', 'primary-silence60',
            'secondary-continuous20', 'secondary-silence60']
SUPPLEMENTARY_CASE_ID = 'supplementary-65-continuous20'


def ident(path):
    path = Path(path)
    assert path.is_file(), str(path)
    return {'path': str(path), 'sha256': sha256(path)}


def checked(item):
    assert ident(item['path']) == {key: item[key] for key in ('path', 'sha256')}, item
    if 'bytes' in item:
        assert Path(item['path']).stat().st_size == item['bytes'], item
    return item


def prepare():
    ROOT.mkdir(parents=True, exist_ok=False)
    record = {'schema': 'voxshift-prepared37-offline-device-preparation-v1',
              'status': 'preparing_local_only', 'ready': False,
              'started_unix': time.time(), 'device_action': False,
              'release_created': False, 'root_release_required': True,
              'scope': 'New two-role SDK diagnostic preparation: original four cases plus prospective65Hzsupplement; no historical readiness/selection is inherited.'}
    prior_local_failure = ROOT.with_name('prepared-device37-local-failed01')
    if prior_local_failure.exists():
        failure = json.loads((prior_local_failure / 'pilot-prepare36.json').read_text())
        assert failure['status'] == 'failed_offline_preparation_retained' and failure['device_action'] is False
        record['retained_local_setup_failure'] = {
            'record': ident(prior_local_failure / 'pilot-prepare36.json'),
            'source': ident(prior_local_failure / 'prepare-source.py'),
            'reason': 'Extra local SDK identity check used scripts instead of sdk/scripts; original SDK dependency helper had passed.',
            'probe_builds_or_executions': 0, 'device_actions': 0, 'measured_capture_retried': False}
    output = ROOT / 'pilot-prepare36.json'  # Filename required by unchanged controller.
    write_json(output, record)
    cache = None
    try:
        old_prep_path, old_plan_path = OLD / 'pilot-prepare36.json', OLD / 'pilot-plan36.json'
        old_prep, old_plan = json.loads(old_prep_path.read_text()), json.loads(old_plan_path.read_text())
        checked(old_prep['plan'])
        assert old_prep['plan'] == ident(old_plan_path)
        for item in old_prep['source_origins'].values():
            checked(item)
        binding_id = old_prep['source_origins']['tools_binding']
        binding = json.loads(Path(binding_id['path']).read_text())
        assert binding['pass'] is True and sys.flags.isolated and sys.dont_write_bytecode
        assert not os.environ.get('MPC_SSH_BIN')
        assert toolchain() == binding['toolchain'] == old_prep['tools']
        assert toolchain()['source_commit'] == '7d065ec6b8f28619195fbdfe679d56204a999109'
        assert Path(sys.prefix).resolve() == Path(binding['prefix']).resolve()
        assert Path(sys.executable).resolve() == Path(binding['interpreter']['path']).resolve()
        assert sha256(sys.executable) == binding['interpreter']['sha256']
        for key in ('interpreter', 'direct_url_file', 'hosts_module', 'cadence_header', 'benchmark_header'):
            checked(binding[key])
        assert sha256(hosts.__file__) == binding['hosts_module']['sha256']
        assert str(get_include()) == old_prep['include_dir']
        assert json.loads(Path(binding['direct_url_file']['path']).read_text()) == binding['direct_url']

        controller = HERE.parent / 'budget36/pilot/device36.py'
        assert controller.is_file()
        spec = importlib.util.spec_from_file_location('prepared37_original_controller_offline', controller)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)  # Defines run; does not invoke it.
        original_plan = json.loads(Path(old_prep['source_origins']['plan35']['path']).read_text())
        frozen_inputs = [ident(old_prep_path), ident(old_plan_path), ident(controller),
                         ident(__file__), ident(HERE / 'prepared_device37.py')]
        frozen_inputs += list(old_prep['source_origins'].values())
        for item in original_plan['source_and_tool_files']:
            checked(item)
            frozen_inputs.append(item)
        for key in ('header', 'hosts_module', 'validation', 'transport_validation',
                    'installed_runtime_binding', 'installed_direct_url'):
            checked(original_plan['shared'][key])
            frozen_inputs.append(original_plan['shared'][key])
        for key in ('fixture_source', 'observation_adapter', 'remote_adapter'):
            checked(old_plan[key])
            frozen_inputs.append(old_plan[key])
        remote_adapter = module.load(Path(old_plan['remote_adapter']['path']), 'prepared37_remote_source_only')
        sdk_python = remote_adapter.sdk_python_dependencies(Path(old_plan['sdk']))
        assert sdk_python == old_prep['sdk_python_files']
        for name, digest in sdk_python.items():
            path = Path(old_plan['sdk']) / 'sdk/scripts' / name
            assert sha256(path) == digest
            frozen_inputs.append(ident(path))

        cases = copy.deepcopy(old_plan['cases'])
        assert [case['id'] for case in cases] == CASE_IDS
        assert cases == [case for case in original_plan['cases'] if case['id'] in CASE_IDS]
        assert sum(case['frames'] // 128 for case in cases) == 57886
        factory = module.load(Path(old_plan['fixture_source']['path']), 'prepared37_original_four_fixtures')
        declarations = [{key: value for key, value in case.items() if key not in
                         ('generated_input_sha256', 'actual_processed_seconds')} for case in original_plan['cases']]
        assert factory.declarations() == declarations
        supplementary = copy.deepcopy(cases[0])
        supplementary.update(id=SUPPLEMENTARY_CASE_ID, hz=65.)
        del supplementary['generated_input_sha256']
        cases.append(supplementary)
        generated = []
        for case in cases:
            with audio_workspace():
                audio = factory.source(case)
                assert len(audio) == case['frames']
                digest = factory.digest(audio)
                if case['id'] == SUPPLEMENTARY_CASE_ID:
                    case['generated_input_sha256'] = digest
                else:
                    assert digest == case['generated_input_sha256']
                generated.append({'case': case['id'], 'frames': len(audio), 'sha256': factory.digest(audio)})
                del audio

        candidate_record = CANDIDATE / 'result.json'
        candidate = json.loads(candidate_record.read_text())
        assert candidate['status'] == 'all17_complete_sdk_outputs_exact_native_and_a55_built'
        assert candidate['tools']['source_commit'] == '8ab2dd68f2c4a01ec5f209355d6c2ea31759b7ec'
        assert candidate['build_returncode'] == 0 and candidate['parameters13_programs7_exact'] is True
        assert len(candidate['captures']) == 17 and all(
            len(case['captures']) == 2 and case['captures'][1]['role'] == 'prepared' and
            case['captures'][1]['complete_pcm_bytes_exact'] is True and
            case['captures'][1]['controls_and_fp_exact'] is True for case in candidate['captures'])
        assert candidate['fixture_plan_sha256'] == old_prep['source_origins']['plan35']['sha256']
        assert candidate['fixture_source_sha256'] == old_plan['fixture_source']['sha256']
        assert candidate['definitions'].get('VOXSHIFT_HYBRID_ANALYSIS_WORKER', 0) == 0
        checked(candidate['arm64'])
        checked(candidate['shared_development_header'])
        candidate_driver = HERE / 'history/prepared-consumer01.py'
        assert sha256(candidate_driver) == candidate['driver_sha256']
        frozen_inputs += [ident(candidate_record), ident(candidate_driver),
                          candidate['shared_development_header'], ident(CANDIDATE / 'build.log')]
        for name, digest in candidate['source'].items():
            path = CANDIDATE / 'src' / name
            assert sha256(path) == digest
            frozen_inputs.append(ident(path))
        for target, item in candidate['dependency_proof'].items():
            path = CANDIDATE / 'dependencies' / (target + '.d')
            assert sha256(path) == item['sha256'] and item['explicit_development_header'] is True
            frozen_inputs.append(ident(path))
        pinned_include = Path('/private/tmp/voxshift-hybrid37/pinned-env/lib/python3.13/site-packages/dsp_lab/include')
        shared_headers = {path.name: sha256(path) for path in sorted((pinned_include / 'dsp_lab').glob('*.hpp'))}
        assert len(shared_headers) == 63
        actual_shared_closures = {}
        for target in candidate['dependency_proof']:
            dependency_text = (CANDIDATE / 'dependencies' / (target + '.d')).read_text()
            # These specific Unix dependency records have no escaped whitespace.
            # Reject an ambiguous new format; this is not a general Make parser.
            assert '\\ ' not in dependency_text
            paths = dependency_text.replace('\\\n', ' ').partition(':')[2].split()
            actual = [Path(path) for path in paths if '/dsp_lab/' in path]
            assert actual and len(set(actual)) == len(actual)
            declared_override = Path(candidate['shared_development_header']['path'])
            assert actual.count(declared_override) == 1
            for path in actual:
                if path == declared_override:
                    checked(candidate['shared_development_header'])
                else:
                    assert path.parent == pinned_include / 'dsp_lab', path
                    assert sha256(path) == shared_headers[path.name], path
            assert {path.name for path in actual} <= set(shared_headers)
            actual_shared_closures[target] = [ident(path) for path in actual]
        frozen_inputs += [ident(pinned_include / 'dsp_lab' / name) for name in shared_headers]
        reference_record = REFERENCE / 'result.json'
        reference = json.loads(reference_record.read_text())
        assert reference['status'] == 'all17_complete_sdk_outputs_exact_native_and_a55_built'
        assert reference['build_returncode'] == 0 and reference['parameters13_programs7_exact'] is True
        assert len(reference['captures']) == 17 and all(
            len(case['captures']) == 2 and case['captures'][1]['complete_pcm_bytes_exact'] is True and
            case['captures'][1]['controls_and_fp_exact'] is True for case in reference['captures'])
        assert reference['tools'] == candidate['tools'] and reference['definitions'] == candidate['definitions']
        assert reference['flags'] == candidate['flags'] and reference['shared_development_header'] == candidate['shared_development_header']
        assert reference['definitions'].get('VOXSHIFT_HYBRID_ANALYSIS_WORKER', 0) == 0
        assert set(reference['source']) == set(candidate['source'])
        for name, digest in reference['source'].items():
            path = REFERENCE / 'src' / name
            assert sha256(path) == digest
            frozen_inputs.append(ident(path))
            if name == 'AdaptiveVoiceTracker.h':
                text = path.read_text()
                assert text.count('fullRange_.prepare(y);') == 1
                assert text.replace('fullRange_.prepare(y);', 'fullRange_.prepareWithPreparedInputs(y);') == (CANDIDATE / 'src' / name).read_text()
            elif name != 'HybridVoiceTracker.h':
                assert digest == candidate['source'][name], name
        assert sha256(HERE / 'prepared_consumer37.py') == reference['driver_sha256']
        frozen_inputs += [ident(reference_record), ident(HERE / 'prepared_consumer37.py'), ident(REFERENCE / 'build.log')]
        for target, item in reference['dependency_proof'].items():
            path = REFERENCE / 'dependencies' / (target + '.d')
            assert sha256(path) == item['sha256'] and item['explicit_development_header'] is True
            frozen_inputs.append(ident(path))
            text = path.read_text()
            assert '\\ ' not in text
            actual = [Path(token) for token in text.replace('\\\n', ' ').partition(':')[2].split() if '/dsp_lab/' in token]
            assert [ident(path) for path in actual] == actual_shared_closures[target]
            assert 'HybridVoiceTracker.h' not in text
            assert 'HybridVoiceTracker.h' not in (CANDIDATE / 'dependencies' / (target + '.d')).read_text()
        actual_arm_commands = {}
        for role, project in [('reference37', REFERENCE), ('prepared37', CANDIDATE)]:
            lines = [line.split('$ ', 1)[1] for line in (project / 'build.log').read_text().splitlines()
                     if '$ ' in line and '-target aarch64-linux-gnu.2.31' in line]
            assert len(lines) == 1
            command_tokens = shlex.split(lines[0])
            assert '-mcpu=cortex_a55' in command_tokens and '-I' + str(pinned_include) in command_tokens
            assert not any(old_prep['include_dir'] in token for token in command_tokens)
            actual_arm_commands[role] = command_tokens
        assert [token.replace(str(REFERENCE), '<project>') for token in actual_arm_commands['reference37']] == [
            token.replace(str(CANDIDATE), '<project>') for token in actual_arm_commands['prepared37']]
        checked(reference['arm64'])
        libraries = {'reference37': copy.deepcopy(reference['arm64']), 'prepared37': copy.deepcopy(candidate['arm64'])}

        original_guard = HERE.parent / 'budget36/pilot/pilot-guard36.sh'
        assert sha256(original_guard) == old_plan['guard']['sha256']
        checked(old_plan['guard'])
        old_allowlist = '|'.join('"$directory/' + role + '.so"' for role in old_plan['role_order'])
        new_allowlist = '|'.join('"$directory/' + role + '.so"' for role in ROLES)
        text = original_guard.read_text()
        assert text.count(old_allowlist) == 1
        guard = HERE / 'prepared-device-guard37.sh'
        assert guard.read_text() == text.replace(old_allowlist, new_allowlist)
        syntax = subprocess.run(['/bin/sh', '-n', str(guard)], capture_output=True, text=True)
        assert syntax.returncode == 0, syntax.stderr
        frozen_inputs += [ident(original_guard), ident(guard), ident(old_plan['guard']['path'])]

        recipe = copy.deepcopy(old_prep['probe_build']['argv'])
        assert recipe == old_prep['probe_build']['actual_completed_process_args']
        assert recipe[recipe.index('-I' + str(get_include()))] == '-I' + old_prep['include_dir']
        assert '-mcpu=cortex_a55' in recipe
        assert recipe[-3] == old_prep['source_origins']['probe_source']['path']
        checked(old_prep['source_origins']['probe_source'])
        binary, depfile = ROOT / 'probe37-arm64', ROOT / 'probe37-arm64.d'
        command = list(recipe)
        command[command.index('-MF') + 1] = str(depfile)
        command[command.index('-o') + 1] = str(binary)
        expected_changes = sorted([command.index('-MF') + 1, command.index('-o') + 1])
        assert [i for i, (old, new) in enumerate(zip(recipe, command)) if old != new] == expected_changes
        compiler_inspection = [command[0], '-I', '-B', '-c',
            'import json,pathlib,ziglang; p=pathlib.Path(ziglang.__file__); print(json.dumps({"module":str(p),"binary":str(p.parent/"zig")}))']
        inspection = subprocess.run(compiler_inspection, capture_output=True, text=True, timeout=15)
        assert inspection.returncode == 0, inspection.stderr
        compiler_paths = json.loads(inspection.stdout)
        compiler_ids = [ident(command[0]), ident(compiler_paths['module']), ident(compiler_paths['binary'])]
        frozen_inputs += compiler_ids
        with audio_workspace() as cache:
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
                       ZIG_LOCAL_CACHE_DIR=str(cache / 'local'), ZIG_GLOBAL_CACHE_DIR=str(cache / 'global'))
            built = subprocess.run(command, cwd=cache, env=env, capture_output=True, text=True, timeout=180)
        build = {'schema': 'voxshift-prepared37-rebuilt-original-probe-v1',
                 'original_preparation': ident(old_prep_path), 'original_argv': recipe,
                 'actual_argv': command, 'actual_completed_process_args': list(built.args),
                 'only_argv_changes': ['-MF dependency output', '-o binary output'],
                 'returncode': built.returncode, 'stdout': built.stdout, 'stderr': built.stderr,
                 'compiler_inspection_argv': compiler_inspection, 'compiler_identities': compiler_ids,
                 'source': old_prep['source_origins']['probe_source'], 'tools': toolchain(),
                 'temporary_compiler_cache_removed': not cache.exists(),
                 'original_probe_exists': Path(old_plan['probe']['path']).is_file(),
                 'original_probe_expected_sha256': old_plan['probe']['sha256']}
        write_json(ROOT / 'probe37-build.json', build)
        assert built.returncode == 0 and build['temporary_compiler_cache_removed'], built.stderr
        elf = binary.read_bytes()[:20]
        assert elf[:6] == b'\x7fELF\x02\x01' and int.from_bytes(elf[18:20], 'little') == 183
        build.update(binary=ident(binary), depfile=ident(depfile), little_endian_AArch64_ELF=True,
                     reproduces_original_probe_hash=sha256(binary) == old_plan['probe']['sha256'])
        write_json(ROOT / 'probe37-build.json', build)

        plan = {key: copy.deepcopy(old_plan[key]) for key in
                ('fixture_source', 'observation_adapter', 'remote_adapter', 'sdk')}
        plan.update(guard=ident(guard), probe=ident(binary), libraries=libraries, role_order=ROLES, cases=cases)
        write_json(ROOT / 'pilot-plan36.json', plan)
        budget = 128 / 44100
        acceptance = {'schema': 'voxshift-prepared37-predeclared-diagnostic-acceptance-v1',
            'plan': ident(ROOT / 'pilot-plan36.json'), 'rate': 44100, 'block': 128,
            'exact_budget_seconds': budget, 'maximum_callback_fraction': .8,
            'maximum_callback_seconds': .8 * budget, 'wall_cost_misses_required': 0,
            'all_requested_cases_required': True, 'all_own_output_control_FP_pairs_required': True,
            'all_cross_role_complete_output_hashes_required': True, 'cross_role_controls_and_FP_required': True,
            'startup_excluded': False, 'fit': 'none', 'role_order': ROLES,
            'cases': [case['id'] for case in cases], 'original_case_ids': CASE_IDS,
            'supplementary_case_ids': [SUPPLEMENTARY_CASE_ID],
            'original_paced_callbacks_per_role': 57886, 'supplementary_paced_callbacks_per_role': 6891,
            'paced_callbacks_per_role': 64777, 'cells': 10, 'captures': 20,
            'performance_scoring_order': 'Validate all original own pairs and all cross-role complete-output/control/FP gates before evaluating any performance eligibility.',
            'callback_gate': 'Zero misses and maximum at most80percentof128/44100, with all startup/silence/reentry callbacks retained.',
            'scope': 'Finite original four-case plus prospective65Hzsupplement standalone SDK diagnostic only; not complete workload, actual-app/xrun, listening, physical-delay or default qualification.',
            'cpu_placement': 'Record all endpoint CPU IDs; unequal placement prevents causal speedup attribution. No affinity/priority/governor change.'}
        write_json(ROOT / 'pilot-acceptance36.json', acceptance)
        for item in [*frozen_inputs, *libraries.values()]:
            checked(item)
        frozen_inputs = list({item['path']: {k: item[k] for k in ('path', 'sha256')}
                              for item in frozen_inputs}.values())
        record.update(status='ready_offline_root_review_fresh_ACKs_and_release_required', ready=True,
            source_origins={key: copy.deepcopy(old_prep['source_origins'][key])
                            for key in ('tools_binding', 'source_policy35')},
            inherited_transport_preparation=ident(old_prep_path), tools=toolchain(),
            sdk_python_files=sdk_python, generated_synthetic_hashes=generated,
            role_order=ROLES, libraries=libraries, plan=ident(ROOT / 'pilot-plan36.json'),
            acceptance=ident(ROOT / 'pilot-acceptance36.json'), probe_build=ident(ROOT / 'probe37-build.json'),
            controller=ident(controller), controller_ROOT_override=str(ROOT), wrapper=ident(HERE / 'prepared_device37.py'),
            guard=ident(guard), guard_derivation='Exact retained guard bytes except five-role library allowlist replaced by reference37.so|prepared37.so; practical36 directory prefix and PID/starttime/path/cancellation/cleanup behavior unchanged.',
            guard_syntax={'argv': syntax.args, 'returncode': syntax.returncode, 'stdout': syntax.stdout, 'stderr': syntax.stderr},
            candidate_complete_consumer_witness=ident(candidate_record), candidate_compiled_tools=candidate['tools'],
            matched_reference_complete_consumer_witness=ident(reference_record), actual_arm64_compiler_commands=actual_arm_commands,
            matched_effective_source='Fourteen files match except the one explicit AdaptiveVoiceTracker prepare call. HybridVoiceTracker.h may differ only because neither actual target dependency closure includes it; macro0 throughout.',
            candidate_shared_headers=shared_headers, candidate_shared_include=str(pinned_include),
            candidate_actual_dependency_shared_closures=actual_shared_closures,
            frozen_inputs=frozen_inputs, cells=10, captures_if_root_released=20,
            original_case_ids=CASE_IDS, supplementary_case_ids=[SUPPLEMENTARY_CASE_ID],
            original_paced_callbacks_per_role=57886, supplementary_paced_callbacks_per_role=6891,
            paced_callbacks_per_role=64777, maximum_root_window_seconds=900,
            expected_paced_seconds=sum(case['actual_processed_seconds'] for case in cases) * len(ROLES),
            expected_total_seconds='Prospective estimate <600 including unpaced passes/transfers; hard root grant <=900, no extension or retry implied.',
            probe_executed=False, scope='Current derived offline preparation, not a copy of old readiness/pass/count claims. All four original cold cases plus prospective65Hzsupplement and exact full-output cross-role gate required.',
            limitation='Original probe buffers metadata until normal completion. Root must accept possible unavailable buffered rows on hard failure; standalone SDK observations are not installed-app underruns or complete-workload qualification.')
    except BaseException as error:
        record.update(status='failed_offline_preparation_retained', ready=False, error=repr(error))
        raise
    finally:
        record.update(ended_unix=time.time(), temporary_compiler_cache_removed=cache is None or not cache.exists())
        write_json(output, record)
    print(json.dumps({'ready': record['ready'], 'preparation': ident(output), 'plan': record['plan'],
                      'probe_build': record['probe_build'], 'device_action': False}))


if __name__ == '__main__':
    prepare()
