"""Root-authorized local fifth-role plan augmentation; no build/device/release."""
from pathlib import Path
import ast
import copy
import difflib
import json
import os
import subprocess
import sys
import time

from dsp_lab import hosts
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path('/private/tmp/voxshift-budget36')
HISTORY = ROOT / 'pilot-history36/four-role-reviewed'
CONSUMER = ROOT / 'consumer-exact36'
CONTROLLER_SHA = 'df87a05ac1a3346d38a74b85c28449df2a5d5eaa9099e37c0bce6ea42e459221'
ARM_SHA = '74485b61c595414bf49508978e3db13865e10698b7175709b5c4217c4f8e6cd4'


def ident(path):
    path = Path(path)
    assert path.is_file(), str(path)
    return {'path': str(path), 'sha256': sha256(path)}


def check(item):
    assert ident(item['path']) == {k: item[k] for k in ('path', 'sha256')}, item
    if 'bytes' in item:
        assert Path(item['path']).stat().st_size == item['bytes']


def inventory(path):
    return {str(p.relative_to(path)): sha256(p) for p in sorted(path.rglob('*')) if p.is_file()}


def nested(source, name):
    run = next(node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name == 'run')
    return ast.dump(next(node for node in run.body if isinstance(node, ast.FunctionDef) and node.name == name), include_attributes=False)


def main():
    proof_path = ROOT / 'pilot-augmentation36.json'
    assert not proof_path.exists()
    proof = {'schema': 'voxshift36-root-authorized-fifth-role-augmentation-v1',
             'started_unix': time.time(), 'status': 'verifying_local_only',
             'authorization': 'Root explicitly requested adding investigator023 consumer-exact before any device execution or release; original four-role artifacts preserved by root.',
             'scope': 'Local source/artifact/receipt verification and plan/guard/preparation augmentation only. No compilation, probe execution, rendering, timing, network, device or release.'}
    original_plan = json.loads((HISTORY / 'pilot-plan36.json').read_text())
    original_prep = json.loads((HISTORY / 'pilot-prepare36.json').read_text())
    assert json.loads((ROOT / 'pilot-plan36.json').read_text()) == original_plan
    assert json.loads((ROOT / 'pilot-prepare36.json').read_text()) == original_prep
    assert sha256(ROOT / 'prepare-pilot36.py') == original_prep['preparer']['sha256']
    assert sha256(ROOT / 'pilot-probe36-arm64') == original_plan['probe']['sha256']
    assert (ROOT / 'pilot-guard36.sh').read_bytes() == (HISTORY / 'pilot-guard36.sh').read_bytes()
    assert not (ROOT / 'pilot-started36.json').exists() and not (ROOT / 'device36-pilot').exists()
    assert sha256(ROOT / 'device36.py') == CONTROLLER_SHA
    controller = (ROOT / 'device36.py').read_text()
    previous_controller = (HISTORY / 'device36.py').read_text()
    assert all(nested(controller, name) == nested(previous_controller, name) for name in ('text', 'stop', 'capture'))
    assert "expected_cells=len(plan['role_order'])*len(plan['cases'])" in controller
    assert "len(r['cells'])==expected_cells" in controller
    assert controller.index('for item in [plan[') < controller.index('factory=load(')
    for required in ("sys.flags.isolated and not os.environ.get('MPC_SSH_BIN')",
                     "Path(sys.prefix).resolve()==Path(binding['prefix']).resolve()and toolchain()==binding['toolchain']",
                     "sha256(hosts.__file__)==binding['hosts_module']['sha256']",
                     "sha256(remote.ssh)==ssh['sha256']"):
        assert required in controller

    binding_id = original_prep['source_origins']['tools_binding']
    check(binding_id)
    binding = json.loads(Path(binding_id['path']).read_text())
    assert binding['pass'] is True and toolchain() == binding['toolchain'] == original_prep['tools']
    assert Path(sys.prefix).resolve() == Path(binding['prefix']).resolve()
    assert sys.flags.isolated and sys.dont_write_bytecode and not os.environ.get('MPC_SSH_BIN')
    assert sha256(hosts.__file__) == binding['hosts_module']['sha256']
    for item in original_prep['source_origins'].values():
        check(item)
    for item in original_plan['libraries'].values():
        check(item)
    for key in ('fixture_source', 'observation_adapter', 'remote_adapter', 'probe'):
        check(original_plan[key])
    check(original_prep['matched_build'])

    build_path = CONSUMER / 'sdk-build.json'
    build = json.loads(build_path.read_text())
    assert build['status'] == 'built_actual_sdk_native_and_a55_metadata_exact'
    assert build['returncode'] == 0 and build['metadata13_programs7_exact'] is True
    assert build['source_and_shared_unchanged_after_build'] is True and build['compiler_cache_removed'] is True
    assert build['driver_sha256'] == sha256(CONSUMER / 'build_exact36.py')
    assert build['tracker_comparison_sha256'] == sha256(CONSUMER / 'tracker-comparison.json')
    check(build['sdk_builder'])
    assert inventory(CONSUMER / 'src') == build['source14'] and len(build['source14']) == 14
    shared = ROOT / 'dsp-lab/src/dsp_lab/include'
    current_shared = inventory(shared)
    shared_differences = {key: {'built_sha256': build['shared_headers'].get(key),
                               'current_sha256': current_shared.get(key)}
                          for key in sorted(set(current_shared) | set(build['shared_headers']))
                          if current_shared.get(key) != build['shared_headers'].get(key)}
    # Root identified and explicitly authorized preserving the sole first-line
    # qualification-comment change, plus an exact reconstruction of built bytes.
    assert set(shared_differences) == {'dsp_lab/runtime_blocked_yin.hpp'}
    header = shared / 'dsp_lab/runtime_blocked_yin.hpp'
    current_header = header.read_bytes()
    first_line, remainder = current_header.split(b'\n', 1)
    built_first_line = b'// SOURCE-ONLY EXPERIMENT: not compiled or numerically qualified.'
    frozen_header = built_first_line + b'\n' + remainder
    import hashlib
    assert hashlib.sha256(frozen_header).hexdigest() == build['shared_headers']['dsp_lab/runtime_blocked_yin.hpp'] == '9dd6876857ad8b33fe9b471f43ba38837d40486a778da6fff22c62618c1a9700'
    bindings = CONSUMER / 'source-bindings'
    bindings.mkdir(exist_ok=True)
    frozen_path = bindings / 'runtime_blocked_yin.hpp'
    current_path = bindings / 'runtime_blocked_yin-current-comment.hpp'
    for path, data in ((frozen_path, frozen_header), (current_path, current_header)):
        if path.exists():
            assert path.read_bytes() == data
        else:
            path.write_bytes(data)
    source_binding = {'root_authorization': 'Root authorized exact first-line-comment reconstruction and preservation of both snapshots after independently computing built9dd hash.',
                      'built_header': ident(frozen_path), 'current_comment_snapshot': ident(current_path),
                      'mutable_header_at_augmentation': ident(header),
                      'built_first_line': built_first_line.decode(), 'current_first_line': first_line.decode(),
                      'sole_difference': 'First-line source qualification comment; all subsequent bytes exact.',
                      'source_unchanged_since_build_claimed': False,
                      'current_shared_tree_differences_from_build': shared_differences}
    provenance_path = CONSUMER / 'source-provenance.json'
    provenance = json.loads(provenance_path.read_text())
    assert provenance['candidate_source14'] == build['source14']
    baseline_src = Path('/private/tmp/voxshift-blocked34-sdk-successor/projects34/candidate34/src')
    assert inventory(baseline_src) == provenance['source14']
    assert [key for key in provenance['source14'] if provenance['source14'][key] != build['source14'][key]] == ['AdaptiveVoiceTracker.h']
    baseline_params = json.loads((baseline_src.parent / 'build/params.json').read_text())
    params = json.loads((CONSUMER / 'build/params.json').read_text())
    assert params == baseline_params and len(params['params']) == 13 and params['numPrograms'] == 7
    artifacts = {}
    for relative, expected in build['artifacts'].items():
        path = CONSUMER / relative
        assert sha256(path) == expected['sha256'] and path.stat().st_size == expected['bytes']
        artifacts[relative] = ident(path)
    relative = 'build/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so'
    assert artifacts[relative]['sha256'] == ARM_SHA
    elf = Path(artifacts[relative]['path']).read_bytes()[:20]
    assert elf[:6] == b'\x7fELF\x02\x01' and int.from_bytes(elf[18:20], 'little') == 183
    assert any('-mcpu=cortex_a55' in argv for argv in build['actual_commands'])
    for item in build['dependencies'].values():
        check(item)
        assert item['isolated_candidate_header_compiled'] and item['budget36_shared_header_compiled']

    output_path = CONSUMER / 'native-output-comparison.json'
    output = json.loads(output_path.read_text())
    assert output['status'] == 'passed_all17_complete_sdk_output_cases_exact'
    assert len(output['cases']) == 17 and output['owned_probe_workspace_removed'] is True
    for item in output['libraries'].values():
        check(item)
    assert output['libraries']['consumer-exact36'] == artifacts['build/native/voxshift.dylib']
    for case in output['cases']:
        assert len(case['rows']) == 2 and case['owned_case_workspace_removed'] is True
        a, b = case['rows']
        assert b['complete_bytes_exact'] and b['same_controls_and_caller_fp']
        assert a['output_sha256'] == b['output_sha256'] and a['controls'] == b['controls'] and a['fp_environment'] == b['fp_environment']
        assert all(row['finite'] and row['latency_samples'] == 0 for row in case['rows'])
    by_id = {case['case']['id']: case for case in output['cases']}
    assert all(by_id[case['id']]['case'] == case for case in original_plan['cases'])
    tracker = json.loads((CONSUMER / 'tracker-comparison.json').read_text())
    assert tracker['status'] == 'passed_exact_tracker_streams'
    assert tracker['shared_headers_unchanged'] and tracker['frozen_source14_unchanged'] and tracker['candidate_source14_unchanged']

    # Only the fifth exact library entry/role and the guard allowlist change.
    plan = copy.deepcopy(original_plan)
    plan['role_order'].append('consumer-exact')
    plan['libraries']['consumer-exact'] = artifacts[relative]
    old_guard = (ROOT / 'pilot-guard36.sh').read_text()
    old_allowlist = '|'.join('"$directory/' + role + '.so"' for role in original_plan['role_order'])
    new_allowlist = '|'.join('"$directory/' + role + '.so"' for role in plan['role_order'])
    assert old_guard.count(old_allowlist) == 1
    new_guard = old_guard.replace(old_allowlist, new_allowlist)
    (ROOT / 'pilot-guard36.sh').write_text(new_guard)
    (ROOT / 'pilot-guard36.sh').chmod(0o700)
    syntax = subprocess.run(['/bin/sh', '-n', str(ROOT / 'pilot-guard36.sh')], capture_output=True, text=True)
    assert syntax.returncode == 0
    plan['guard'] = ident(ROOT / 'pilot-guard36.sh')
    assert len(plan['role_order']) == 5 and len(plan['cases']) == 4
    assert plan['cases'] == original_plan['cases'] and plan['probe'] == original_plan['probe']
    write_json(ROOT / 'pilot-plan36.json', plan)

    augmentation = {'authorization': proof['authorization'], 'investigator': '070',
                    'original_four_role_plan': ident(HISTORY / 'pilot-plan36.json'),
                    'original_preparation': ident(HISTORY / 'pilot-prepare36.json'),
                    'original_preparer_unchanged': ident(ROOT / 'prepare-pilot36.py'),
                    'parent070_source_proof': ident(ROOT / 'investigators/070.md'),
                    'augmentation_preparer': ident(__file__),
                    'consumer_sdk_build': ident(build_path), 'consumer_native_output_gate': ident(output_path),
                    'consumer_source_provenance': ident(provenance_path),
                    'consumer_tracker_gate': ident(CONSUMER / 'tracker-comparison.json'),
                    'unchanged_probe_not_recompiled': True, 'no_new_cases_or_generated_audio': True,
                    'source14_current_exact': True, 'shared_headers_current_exact': False,
                    'shared_header_comment_binding': source_binding,
                    'SDK_metadata13_programs7_independently_exact': True,
                    'consumer_native17_complete_bytes_exact': True, 'consumer_arm64_device_exactness_not_claimed': True}
    prep = copy.deepcopy(original_prep)
    prep.update(scope='Original local plan/source proof and A55 probe compile retained; root-authorized fifth-role local source/artifact/receipt verification only. No new probe compile/execution, render, timing, network, device or release.',
                status='ready_local_five_roles_root_review_fresh_ACK_and_release_required',
                ready=True, plan=ident(ROOT / 'pilot-plan36.json'), role_order=plan['role_order'],
                libraries=plan['libraries'], cells=20, captures_if_root_released=40,
                guard_derivation='Original exact guard35→36 derivation retained; root-authorized consumer-exact added as sole fifth allowlist entry. PID/starttime/path/cmdline-hash stop mechanism unchanged.',
                guard_syntax={'argv': syntax.args, 'returncode': syntax.returncode, 'stdout': syntax.stdout, 'stderr': syntax.stderr},
                root_authorized_augmentation=augmentation, augmented_unix=time.time())
    assert prep['probe_build'] == original_prep['probe_build'] and prep['generated_synthetic_hashes'] == original_prep['generated_synthetic_hashes']
    assert prep['maximum_root_window_seconds'] == 1500
    write_json(ROOT / 'pilot-prepare36.json', prep)
    proof.update(status='ready_conditional_on_root_review_fresh_ACK_and_separate_release',
                 local_ready=True, augmentation=augmentation,
                 plan=ident(ROOT / 'pilot-plan36.json'), preparation=ident(ROOT / 'pilot-prepare36.json'),
                 guard=ident(ROOT / 'pilot-guard36.sh'), probe=ident(ROOT / 'pilot-probe36-arm64'),
                 controller=ident(ROOT / 'device36.py'), acceptance=ident(ROOT / 'pilot-acceptance36.json'),
                 cells=20, captures=40, maximum_root_window_seconds=1500,
                 controller_delta_from_root_hardened_four_role='Only dynamic expected_cells, descriptive scope and completion label; text/stop/capture ASTs unchanged.',
                 controller_preflight_conditions_resolved=True,
                 guard_delta='Only append exact fifth consumer-exact.so allowlist entry.',
                 guard_syntax=prep['guard_syntax'],
                 probe_source_cases_tools_domain_unchanged=True,
                 current_shared_header_changed_only_by_first_line_comment=True,
                 shared_built_bytes_snapshot_exact=True,
                 device_execution=False, release_created=False, ended_unix=time.time())
    assert sha256(ROOT / 'device36.py') == CONTROLLER_SHA
    write_json(proof_path, proof)
    print(json.dumps({key: proof[key] for key in ('status', 'plan', 'preparation', 'guard', 'probe', 'controller', 'cells', 'captures')}))


if __name__ == '__main__':
    main()
