"""ARM setup-frame diagnostics from ARM02's immutable actual compile recipes.

No library build, target execution, packaging or device action is performed.
All arithmetic flags are preserved; only paths and diagnostic outputs change.
"""
from pathlib import Path
import gzip
import importlib.util
import json
import os
import resource
import shutil
import subprocess
import sys

from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[3]
PREVIOUS = ROOT/'evidence/blocked-pitch/worker41/loading-arm02'
OUTPUT = ROOT/'evidence/blocked-pitch/worker41/loading-arm-stack03'
PLAN_HASH = '2552aa4bc55d228c9d2ea711164e7e3af30be9688ad2a41cf4625e59aad98932'
BRIDGE_HASH = 'f810338d5f09b8a0b3133e300c33b11f7d645ffbce8ad414ae9aa091acf1fd06'


def require(value, reason):
    if not value:
        raise ValueError(reason)


def rows(body):
    result = []
    for line in body.splitlines():
        fields = line.rsplit('\t', 2)
        if len(fields) == 3:
            try:
                result.append(dict(symbol=fields[0], bytes=int(fields[1]), kind=fields[2]))
            except ValueError:
                pass
    return result


def main():
    require(sys.flags.isolated and sys.dont_write_bytecode, 'Use isolated -I -B Python')
    resource.setrlimit(resource.RLIMIT_CORE, (0, resource.getrlimit(resource.RLIMIT_CORE)[1]))
    OUTPUT.mkdir(exist_ok=False)
    result = dict(status='preflight', scope='Individual static frames only; no whole call-stack/runtime bound',
                  targets={}, production_library_rebuilt=False, target_execution=False, device_action=False)
    workspace = None
    try:
        require(sha256(PREVIOUS/'plan.json') == PLAN_HASH, 'Original build plan changed')
        original = json.loads((PREVIOUS/'plan.json').read_text())
        built = json.loads((PREVIOUS/'build-completion.json').read_text())
        source_result = json.loads((PREVIOUS/'result.json').read_text())
        require(built['production_build_returncode'] == 0 and built['plan_sha256'] == PLAN_HASH, 'Bound ARM02 build required')
        for artifact in built['artifacts'].values():
            require(sha256(artifact['path']) == artifact['sha256'], 'Retained production library changed')
        helper = ROOT/'research/blocked-pitch/worker41/heap_bridge41.py'
        require(sha256(helper) == BRIDGE_HASH, 'Frozen bridge changed')
        spec = importlib.util.spec_from_file_location('worker41_arm_diagnostic_bridge', helper)
        bridge = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = bridge
        spec.loader.exec_module(bridge)
        preserve = bridge.historical()
        for name, expected in original['historical_fixture_identities'].items():
            require(sha256(ROOT/name) == expected['sha256'], 'Historical fixture changed: '+name)
        require(preserve.inventory(ROOT/'plugins/VoxShift/src') == original['role']['source_inventory'], 'Live reviewed source changed')
        candidate = Path(original['installed_candidate']['identity']['include'])
        require(preserve.inventory(candidate) == original['installed_candidate']['header_inventory'], 'Published candidate headers changed')
        with audio_workspace() as workspace:
            env = dict(os.environ, ZIG_GLOBAL_CACHE_DIR=str(workspace/'zig-global'),
                       ZIG_LOCAL_CACHE_DIR=str(workspace/'zig-local'), PYTHONDONTWRITEBYTECODE='1', PIP_NO_INDEX='1')
            preserve.BASE = original['source_checkpoint']
            sdk = preserve.export_source(workspace, False)
            shutil.copyfile(ROOT/'plugins/VoxShift/src'/bridge.TARGET, sdk/'plugins/VoxShift/src'/bridge.TARGET)
            include = workspace/'include-published58'
            shutil.copytree(candidate, include)
            role = bridge.bind_role('heap1', sdk, include, shared_pin=original['role']['shared_pin'],
                candidate_pin=original['role']['shared_pin'], candidate_headers=original['installed_candidate']['header_inventory'])
            project = workspace/'project-heap1'
            shutil.copytree(sdk/'plugins/VoxShift/src', project/'src')
            old_workspace = str(Path(original['role']['sdk']).parent)
            commands, capability = {}, {}
            tiny = workspace/'capability.cpp'
            tiny.write_text('int stack_capability(int x){volatile int a[16]{};a[x&15]=x;return a[x&15];}\n')
            for target, target_id in original['target_identities'].items():
                directory = workspace/target
                directory.mkdir()
                previous = source_result['builds'][target]['actual_compile_argv']
                remapped = [token.replace(old_workspace, str(workspace)) for token in previous]
                derived, removed = [], []
                index = 0
                while index < len(remapped):
                    token = remapped[index]
                    if token in ('-o', '-MF', '-MT', '-MQ'):
                        removed.extend(remapped[index:index+2]); index += 2; continue
                    if token in ('-shared', '-dynamiclib', '-MD', '-MMD') or token.startswith('-Wl,'):
                        removed.append(token); index += 1; continue
                    derived.append(token); index += 1
                explicit_su = directory/'plugin.su'
                derived += ['-S', '-fstack-usage', '-Xclang', '-stack-usage-file', '-Xclang', str(explicit_su),
                    '-Wframe-larger-than=131072', '-MD', '-MF', str(OUTPUT/(target+'.d')),
                    '-o', str(directory/'plugin.s')]
                commands[target] = dict(original_argv=previous, original_workspace=old_workspace,
                    replacement_workspace=str(workspace), derived_argv=derived,
                    removed_link_output_dependency_tokens=removed)
                common = [original['tools']['lexical_zig_python']['path'], '-B', '-m', 'ziglang', 'c++',
                    '-target', target_id['triple'], '-mcpu='+target_id['cpu'], '-std=c++17', '-O2', '-fstack-usage', '-S', str(tiny)]
                capability[target] = dict(
                    original_output_policy=common+['-o', str(directory/'capability-original.s')],
                    explicit_stack_output=common+['-Xclang', '-stack-usage-file', '-Xclang', str(directory/'capability-explicit.su'),
                        '-o', str(directory/'capability-explicit.s')])
            plan = dict(schema='voxshift-loading-arm-stack-v1', source_build_plan_sha256=PLAN_HASH,
                source_build_completion_sha256=sha256(PREVIOUS/'build-completion.json'),
                original_diagnostic_failure_retained=str(PREVIOUS/'result.json'),
                bridge_sha256=BRIDGE_HASH, role=bridge.role_record(role), recipe_sha256=sha256(__file__),
                capability_source_sha256=sha256(tiny), capability_argv=capability, commands=commands,
                warning_threshold_bytes=131072, flags_changed='Only link/output/dependency options and explicit diagnostic-output options',
                arithmetic_flags_changed=False, production_libraries=built['artifacts'], runtime_stack_bound=False)
            plan['diagnostic_output_policy'] = 'Require exact one compiler stack-usage report; retain assembly if Zig emits it. -S does not guarantee Zig copies assembly out of its frontend.'
            write_json(OUTPUT/'plan.json', plan)
            shutil.copyfile(__file__, OUTPUT/Path(__file__).name)
            result['plan_sha256'] = sha256(OUTPUT/'plan.json')
            write_json(OUTPUT/'result.json', result)
            for target in commands:
                target_result = dict(capabilities={})
                result['targets'][target] = target_result
                for name, command in capability[target].items():
                    before = {str(p): sha256(p) for p in workspace.rglob('*.su')}
                    ran = subprocess.run(command, cwd=workspace/target, env=env, capture_output=True, text=True, timeout=120)
                    reports = {str(p.relative_to(workspace)): p.read_text() for p in workspace.rglob('*.su')
                               if before.get(str(p)) != sha256(p)}
                    target_result['capabilities'][name] = dict(argv=command, returncode=ran.returncode,
                        stdout=ran.stdout, stderr=ran.stderr, reports=reports)
                    write_json(OUTPUT/'result.json', result)
                chosen = target_result['capabilities']['explicit_stack_output']
                require(chosen['returncode'] == 0 and chosen['reports'], 'Explicit stack output capability unsupported')
                before_outputs = {str(p): sha256(p) for pattern in ('*.s', '*.su') for p in workspace.rglob(pattern)}
                ran = subprocess.run(commands[target]['derived_argv'], cwd=workspace/target, env=env,
                                     capture_output=True, text=True, timeout=240)
                target_result.update(returncode=ran.returncode, stdout=ran.stdout, stderr=ran.stderr)
                emitted = [p for pattern in ('*.s', '*.su') for p in workspace.rglob(pattern)
                           if before_outputs.get(str(p)) != sha256(p)]
                target_result['actual_emitted_outputs'] = {str(p.relative_to(workspace)): dict(sha256=sha256(p),bytes=p.stat().st_size) for p in emitted}
                for number, path in enumerate(emitted):
                    if path.suffix == '.su':
                        shutil.copyfile(path, OUTPUT/(target+'-emitted-'+str(number)+'.su'))
                    else:
                        with path.open('rb') as src, gzip.open(OUTPUT/(target+'-emitted-'+str(number)+'.s.gz'), 'wb') as dst:
                            shutil.copyfileobj(src, dst)
                write_json(OUTPUT/'result.json', result)
                ran.check_returncode()
                assemblies = [p for p in emitted if p.suffix == '.s']
                stack_reports = [p for p in emitted if p.suffix == '.su']
                require(len(assemblies) <= 1 and len(stack_reports) == 1, 'Expected one actual stack report and at most one assembly')
                assembly, su = (assemblies[0] if assemblies else None), stack_reports[0]
                if assembly:
                    with assembly.open('rb') as src, gzip.open(OUTPUT/(target+'.s.gz'), 'wb') as dst:
                        shutil.copyfileobj(src, dst)
                shutil.copyfile(su, OUTPUT/(target+'.su'))
                frames = sorted(rows(su.read_text()), key=lambda row: row['bytes'], reverse=True)
                require(frames, 'No parsed static-frame rows')
                proof = bridge.prove_dependencies(OUTPUT/(target+'.d'), role, project_source=project/'src')
                target_result.update(status='individual_frames_recorded', dependency_proof=proof,
                    assembly_sha256=(sha256(assembly) if assembly else None), assembly_materialized=assembly is not None,
                    stack_report_sha256=sha256(su), largest_individual_frames=frames[:30],
                    prepare_frames=[row for row in frames if 'prepare' in row['symbol']],
                    frame_count=len(frames), all_frames_static=all(row['kind']=='static' for row in frames))
                write_json(OUTPUT/'result.json', result)
            require(sha256(OUTPUT/'plan.json') == result['plan_sha256'], 'Frozen diagnostic plan changed')
            for artifact in built['artifacts'].values():
                require(sha256(artifact['path']) == artifact['sha256'], 'Production artifact changed during diagnostics')
            result['status'] = 'both_ARM_individual_static_frame_reports_retained'
    except BaseException as error:
        result.update(status='failure_retained', error=repr(error))
        raise
    finally:
        result['owned_workspace_removed'] = workspace is not None and not workspace.exists()
        write_json(OUTPUT/'result.json', result)
    print(json.dumps(dict(status=result['status'], plan_sha256=result['plan_sha256'], workspace_removed=result['owned_workspace_removed'])))


if __name__ == '__main__':
    main()
