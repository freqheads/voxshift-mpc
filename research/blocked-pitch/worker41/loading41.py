"""New, loading-only native SDK regression recipe; never installs a plugin.

``prepare`` freezes a reviewable source/library/SDK plan without compiling or
loading a target. ``build`` and ``run`` each need a separate live root release
bound to that plan and this recipe. Build compiles ONLY loading41_probe.cpp;
the actual heap library must already have passed the independent bridge.

DSP Lab owns provenance, temporary workspaces and child execution. VoxShift
owns the frozen SDK ABI closure, generated fixture/controls and result gates.
This recipe has no device, network, stack-size, allocation-injection, pacing,
CPU-affinity or performance operation. The old Worker41 probe is unchanged.
"""
from pathlib import Path
import argparse
import errno
import json
import math
import resource
import shlex
import shutil
import subprocess
import sys
import time

from dsp_lab.cpp import get_include
from dsp_lab.provenance import ArtifactSnapshot, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case


REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OWN = REPO / 'evidence/blocked-pitch/worker41'
ENVIRONMENT = Path('/private/tmp/voxshift-worker41-heap-git-env')
PIN = '58b0d3df78611089b80d910fad3a3295360c69d2'
BASE = 'b27b59324434160e18bab48422ba5090aed27d95'
PROBE = HERE / 'loading41_probe.cpp'
FROZEN = REPO / 'evidence/blocked-pitch/opt40/preservation01/runs/combined01/plan.json'
INSTALL = OWN / 'setup-stack-publication01/fresh-install.json'
ARTIFACT = Path('/private/tmp/voxshift-worker41-loading-probe-active01')
RELEASE_SCHEMA = 'voxshift-worker41-loading-root-release-v1'
SCOPE = 'offline-native-sdk-loading-only'
RATE, BLOCK, BLOCKS = 44100, 128, 128
CASE_TIMEOUT = 120


def require(value, reason):
    if not value:
        raise ValueError(reason)


def identity(path):
    with ArtifactSnapshot() as snapshot:
        result = snapshot.identity(path)
    result['bytes'] = Path(result['path']).stat().st_size
    return result


def read_bound(path):
    with ArtifactSnapshot() as snapshot:
        result, value = snapshot.identity(path), snapshot.read_json(path)
    result['bytes'] = Path(result['path']).stat().st_size
    return result, value


def inventory(root):
    """Bind membership/content of the declared VoxShift SDK/header closure."""
    root = Path(root).resolve(strict=True)
    result = {}
    with ArtifactSnapshot() as snapshot:
        for path in sorted(root.rglob('*')):
            require(not path.is_symlink(), 'No symlink in the frozen input closure: ' + str(path))
            if path.is_file():
                result[str(path.relative_to(root))] = dict(
                    sha256=snapshot.sha256(path), bytes=path.stat().st_size)
    return result


def output_directory(path):
    path = Path(path).resolve()
    require(path.is_relative_to(OWN) and path != OWN,
            'Use a fresh evidence/blocked-pitch/worker41 child directory')
    require(not path.exists(), 'Fresh output only; do not overwrite or retry a stage')
    path.mkdir(parents=True)
    return path


def installation():
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
            'Use the selected interpreter with -I -B and without -O')
    require(Path(sys.prefix).resolve() == ENVIRONMENT.resolve(strict=True),
            'Run in the separately verified heap Git environment')
    require(sys.platform == 'darwin', 'This first loading-only recipe is native macOS only')
    tools = toolchain()
    require(tools.get('source_commit') == PIN and not tools.get('editable_install'),
            'Exact published noneditable heap setup pin required')
    receipt_id, receipt = read_bound(INSTALL)
    require(receipt['pin'] == PIN and receipt['all64_headers_exact'] and
            receipt['all_packaged_python_sources_exact'], 'Fresh Git installation receipt required')
    include = get_include().resolve(strict=True)
    require(include.is_relative_to(ENVIRONMENT.resolve()), 'Shared include escaped the selected environment')
    headers = inventory(include)
    require(len(headers) == 64 and {name: row['sha256'] for name, row in headers.items()} ==
            receipt['header_sha256'], 'Complete installed 64-header inventory differs')
    module = Path(sys.modules['dsp_lab'].__file__).resolve().parent
    require(module.is_relative_to(ENVIRONMENT.resolve()), 'Python mechanism escaped selected environment')
    mechanisms = {}
    for name in ('cpp.py', 'workspace.py', 'provenance.py'):
        row = identity(module / name)
        require(row['sha256'] == receipt['python_source_sha256'][name], 'Published Python mechanism differs')
        mechanisms[name] = row
    return dict(python=str(Path(sys.executable).absolute()), prefix=str(ENVIRONMENT),
                toolchain=tools, include=str(include), headers=headers,
                mechanisms=mechanisms, installation_receipt=receipt_id)


def cases():
    return [dict(id=f'instances{count}-alias{alias}', instances=count,
                 reprepare_cycles=2, in_place=bool(alias))
            for count in (1, 2, 4, 8) for alias in (0, 1)]


def prepare(args):
    installed = installation()
    frozen_id, frozen = read_bound(FROZEN)
    bridge_id, bridge = read_bound(args.bridge_result)
    build_id, build = read_bound(args.library_build_record)
    library_id = identity(args.library)
    require(bridge['status'] == 'all_original17_and20_two_edges_two_fp_complete_exact' and
            bridge['owned_workspace_removed'] is True and
            bridge['original_quality_policy_pass'] is True and len(bridge['cases']) == 74,
            'Completed independent two-edge/two-FP bridge and cleanup required')
    binding = bridge['binding']
    require(binding['candidate_pin'] == PIN and binding['source_checkpoint'] == BASE and
            binding['setup_selection'] == 'heap-staged', 'Bridge source/pin/setup selection differs')
    retained = bridge['active_component_library']
    require({key: retained[key] for key in ('path', 'sha256', 'bytes')} == library_id and
            Path(library_id['path']).is_relative_to(Path('/private/tmp/voxshift-worker41-loading-active01')),
            'Actual retained bridge heap library identity required')
    selected_builds = [row for row in bridge['builds']
                       if row['role']['name'] == 'heap1' and row['contraction'] == 'default']
    require(len(selected_builds) == 1 and selected_builds[0] == build and
            Path(args.library_build_record).resolve() ==
            (Path(args.bridge_result).resolve().parent / retained['build_record']).resolve(),
            'Retained SDK build record differs from the exact embedded bridge role')
    role = build['role']
    require(build['status'] == 'built_bound_native_library' and build['contraction'] == 'default' and
            build['library_sha256'] == library_id['sha256'] and role['name'] == 'heap1' and
            role['shared_pin'] == PIN and role['source_checkpoint'] == BASE,
            'Actual default-contraction heap1 SDK build receipt required')
    require(role['source_inventory'] == binding['patched_source_inventory'] and
            role['header_inventory'] == installed['headers'] and
            role['support_inventory'] == frozen['sdk_snapshot'] and
            role['flags'] == [*frozen['role_definitions']['candidate'],
                             '-DVOXSHIFT_RESEARCH_HEAP_STAGED_SETUP=1'],
            'Complete compiled source/header/support/definition closure differs')
    require(len(build['metadata']['params']) == 13 and build['metadata']['numPrograms'] == 7,
            'Actual library 13-parameter/7-program metadata differs')
    sdk = Path(args.sdk_source).resolve(strict=True)
    support = {part: inventory(sdk / part) for part in ('framework', 'scripts')}
    require(support == frozen['sdk_snapshot'], 'Supplied SDK support is not the original frozen closure')
    probe_id, recipe_id, compiler_id = identity(PROBE), identity(__file__), identity(args.compiler)
    require(Path(probe_id['path']) == PROBE, 'New loading probe source escaped its declared path')
    out = output_directory(args.output)
    export = out / 'freeze/sdk'
    for part, entries in support.items():
        for relative in entries:
            destination = export / part / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(sdk / part / relative, destination)
    probe_copy = export / 'research/blocked-pitch/worker41/loading41_probe.cpp'
    probe_copy.parent.mkdir(parents=True)
    shutil.copyfile(PROBE, probe_copy)
    shutil.copyfile(__file__, out / 'loading41.py')
    require(identity(probe_copy)['sha256'] == probe_id['sha256'] and
            identity(out / 'loading41.py')['sha256'] == recipe_id['sha256'] and
            {part: inventory(export / part) for part in support} == support,
            'Source-only export changed an input')
    plan = dict(schema='voxshift-worker41-loading-plan-v1',
        status='prepared_source_only_no_compile_or_target_load', recipe=recipe_id, probe=probe_id,
        exported_probe=identity(probe_copy), sdk_export=str(export), sdk_support=support,
        sdk_source=str(sdk), frozen_support_plan=frozen_id, shared_installation=installed,
        library=library_id, library_build_record=build_id, completed_bridge=bridge_id,
        library_source_inventory=role['source_inventory'], library_flags=role['flags'],
        compiler=compiler_id, artifact_directory=str(ARTIFACT), cases=cases(),
        sample_rate=RATE, block=BLOCK, blocks_per_pass=BLOCKS,
        build_flags=['-std=c++17', '-O2', '-fno-fast-math', '-pthread'],
        child_timeout_seconds=CASE_TIMEOUT, build_timeout_seconds=120,
        root_release_schema=RELEASE_SCHEMA, root_release_scope=SCOPE,
        release_required_fields=['approved', 'phase', 'scope', 'plan_sha256', 'recipe_sha256',
            'probe_sha256', 'created_unix', 'expires_unix'],
        run_release_additional_field='build_result_sha256',
        gates=['eight fresh serial child processes; fixed rate/block/fixture',
            'complete per-ordinal oracle PCM bits and all13 final readbacks',
            'initial prepare, repeated explicit reprepare128, close and survivor checks',
            'same-worker exclusive SDK/global-host ownership; explicit shutdown acknowledgement'],
        limitations=['Native functional loading only; no stack-size test or allocation injection',
            'No ABI exception-containment, multi-host/concurrent SDK calls, CPU/deadline or MPC claim',
            'No actual hardware loading, device/project/transport action or listening acceptance',
            'Library remains a shared active dependency; this recipe never deletes it'],
        sdk_rebuild=False, target_loaded=False, device_action=False, timing_scored=False)
    write_json(out / 'plan.json', plan)
    print(json.dumps(dict(status=plan['status'], plan=identity(out / 'plan.json'))))


def preflight(path):
    plan_id, plan = read_bound(path)
    require(plan['schema'] == 'voxshift-worker41-loading-plan-v1' and
            plan['sample_rate'] == RATE and plan['block'] == BLOCK and
            plan['blocks_per_pass'] == BLOCKS and plan['cases'] == cases(), 'Exact reviewed loading plan required')
    require(identity(__file__) == plan['recipe'] and identity(PROBE) == plan['probe'],
            'Recipe or new probe changed after plan preparation')
    require(installation() == plan['shared_installation'], 'Selected published installation changed')
    for key in ('library', 'library_build_record', 'completed_bridge', 'frozen_support_plan', 'exported_probe', 'compiler'):
        require(identity(plan[key]['path']) == plan[key], 'Bound file changed: ' + key)
    export = Path(plan['sdk_export'])
    require({part: inventory(export / part) for part in ('framework', 'scripts')} ==
            plan['sdk_support'], 'Frozen exported SDK support changed')
    require(plan['artifact_directory'] == str(ARTIFACT), 'Owned probe artifact path changed')
    return plan_id, plan


def release(path, phase, plan_id, plan, *, build_id=None):
    grant_id, grant = read_bound(path)
    require(grant.get('schema') == RELEASE_SCHEMA and grant.get('approved') is True and
            grant.get('phase') == phase and grant.get('scope') == SCOPE and
            grant.get('plan_sha256') == plan_id['sha256'] and
            grant.get('recipe_sha256') == plan['recipe']['sha256'] and
            grant.get('probe_sha256') == plan['probe']['sha256'], 'Exact separate root phase release required')
    if phase == 'run':
        require(build_id and grant.get('build_result_sha256') == build_id['sha256'],
                'Run release must bind this actual probe build result')
    for key in ('created_unix', 'expires_unix'):
        require(type(grant.get(key)) in (int, float) and math.isfinite(grant[key]), 'Finite root window required')
    require(grant['created_unix'] <= time.time() < grant['expires_unix'] <= grant['created_unix'] + 1800,
            'Root release is not live or exceeds the 30-minute phase bound')
    return grant_id, grant


def timeout(grant, maximum):
    remaining = grant['expires_unix'] - time.time() - 5.
    require(remaining >= 1., 'Release window exhausted; no next child is launched')
    return min(float(maximum), remaining)


def dependencies(path, plan):
    include, sdk = Path(plan['shared_installation']['include']), Path(plan['sdk_export'])
    probe = Path(plan['exported_probe']['path'])
    actual = dict(shared={}, support={}, probe={})
    for token in shlex.split(Path(path).read_text().replace('\\\n', ' ').partition(':')[2]):
        item = Path(token).resolve(strict=True)
        if item == probe:
            actual['probe'][str(item)] = identity(item)
        elif item.is_relative_to(include):
            relative = str(item.relative_to(include))
            require(relative in plan['shared_installation']['headers'], 'Unexpected selected shared dependency')
            row = identity(item)
            require({k: row[k] for k in ('sha256', 'bytes')} ==
                    plan['shared_installation']['headers'][relative], 'Compiled shared header differs')
            actual['shared'][relative] = row
        elif item.is_relative_to(sdk):
            relative = item.relative_to(sdk)
            part, name = relative.parts[0], str(Path(*relative.parts[1:]))
            require(part in plan['sdk_support'] and name in plan['sdk_support'][part],
                    'Unexpected exported SDK support dependency')
            row = identity(item)
            require({k: row[k] for k in ('sha256', 'bytes')} == plan['sdk_support'][part][name],
                    'Compiled SDK support differs')
            actual['support'][str(relative)] = row
        elif 'dsp_lab' in item.parts or item.name.startswith('mpc_') or item.name == 'host_sim.cpp':
            raise ValueError('Shared/SDK dependency escaped explicit frozen closure: ' + str(item))
    require(actual['probe'] and actual['shared'] and
            {'scripts/host-sim/host_sim.cpp', 'framework/mpc_vst2_abi.h', 'framework/mpc_mpe.h'} <=
            set(actual['support']), 'Missing actual new-probe/shared/SDK helper dependency proof')
    return actual


def build(args):
    plan_id, plan = preflight(args.plan)
    auth_id, grant = release(args.release, 'build', plan_id, plan)
    out = output_directory(args.output)
    require(not ARTIFACT.exists(), 'Fresh owned loading-probe artifact directory required')
    record = dict(schema='voxshift-worker41-loading-build-v1', status='build_started',
                  plan=plan_id, root_release=auth_id, recipe=plan['recipe'], probe=plan['probe'],
                  sdk_rebuilt=False, target_loaded=False, device_action=False, timing_scored=False)
    old_core = resource.getrlimit(resource.RLIMIT_CORE)
    workspace = None
    artifact_owned = False
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, old_core[1]))
        with audio_workspace() as workspace:
            binary, dep = workspace / 'loading41-probe', out / 'probe.d'
            command = [plan['compiler']['path'], *plan['build_flags'],
                '-I' + plan['shared_installation']['include'], '-MD', '-MF', str(dep),
                plan['exported_probe']['path'], '-o', str(binary)]
            record['argv'] = command
            write_json(out / 'result.json', record)
            require(preflight(args.plan) == (plan_id, plan) and
                    release(args.release, 'build', plan_id, plan) == (auth_id, grant), 'Inputs/release changed before compile')
            try:
                result = subprocess.run(command, capture_output=True, text=True, timeout=timeout(grant, 120))
            except subprocess.TimeoutExpired as error:
                record.update(compile_timeout=True,
                    partial_stdout=(error.stdout or b'').decode('utf-8', 'replace') if isinstance(error.stdout, bytes) else error.stdout,
                    partial_stderr=(error.stderr or b'').decode('utf-8', 'replace') if isinstance(error.stderr, bytes) else error.stderr)
                raise
            record.update(returncode=result.returncode, stdout=result.stdout, stderr=result.stderr)
            result.check_returncode()
            record['actual_dependencies'] = dependencies(dep, plan)
            require(preflight(args.plan) == (plan_id, plan), 'Inputs changed during probe build')
            ARTIFACT.mkdir()
            artifact_owned = True
            target = ARTIFACT / 'loading41-probe'
            shutil.copy2(binary, target)
            require(identity(target)['sha256'] == identity(binary)['sha256'], 'Retained probe copy differs')
            record.update(status='loading41_probe_built_not_run', executable=identity(target),
                retained_reason='Active dependency for separately released loading41 run; never the heap library',
                root_must_cleanup_if_run_is_abandoned=True)
    except BaseException as error:
        record.update(status='failure_retained', error=repr(error))
        try:
            if artifact_owned and ARTIFACT.exists():
                target = ARTIFACT / 'loading41-probe'
                if target.is_file():
                    target.unlink()
                if not any(ARTIFACT.iterdir()):
                    ARTIFACT.rmdir()
        except Exception as cleanup_error:
            record['failed_build_cleanup_error'] = repr(cleanup_error)
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE, old_core)
        record['owned_workspace_removed'] = workspace is not None and not workspace.exists()
        write_json(out / 'result.json', record)


def validate(meta, case):
    require(meta['schema'] == 'voxshift-worker41-loading-only-v1' and
            meta['status'] == 'complete_exact_loading_oracle' and
            meta['functional_only'] is True and meta['timing_scored'] is False,
            'Child did not report complete functional-only loading')
    require(meta['rate'] == RATE and meta['block'] == BLOCK and meta['blocks_per_pass'] == BLOCKS and
            meta['stack_size'] is None and meta['abi_allocation_containment_tested'] is False and
            meta['instances'] == case['instances'] and meta['reprepare_cycles'] == case['reprepare_cycles'] and
            type(meta['in_place']) is bool and meta['in_place'] == case['in_place'], 'Child loading configuration differs')
    require(meta['SDK_closed'] is True and meta['ownership_unresolved'] is False,
            'Child SDK ownership/close acknowledgement unresolved')
    require(meta['oracle_instances_closed'] == meta['live_instances_closed'] == case['instances'],
            'Missing oracle/live instance close acknowledgements')
    for prefix in ('caller', 'worker'):
        first, last = meta[prefix + '_fp_before'], meta[prefix + '_fp_after']
        require(first == last and first['valid'] is True and first['rounding'] == 0 and
                type(first['control']) is int and first['control'] >= 0,
                'Native RNE/FP-control lifetime differs: ' + prefix)
    counters = meta['worker_counters']
    for name in ('submitted', 'received', 'processed', 'published'):
        require(type(counters[name]) is int and counters[name] == 1, 'One-job worker accounting differs: ' + name)
    for name in ('input_full', 'stopped_submissions', 'output_full_drops', 'processor_errors'):
        require(type(counters[name]) is int and counters[name] == 0, 'Worker transport failed: ' + name)
    require(type(counters['empty_receives']) is int and counters['empty_receives'] >= 0,
            'Control-thread polling accounting missing')
    begin, end = meta['thread_begin'], meta['thread_end']
    for observation in (begin, end):
        require(observation['thread_id_valid'] is True and observation['thread_id_error'] == 0 and
                type(observation['thread_id']) is int and observation['thread_id'] > 0,
                'Actual worker TID was not observed')
        # The maintained helper deliberately reports CPU-ID unsupported on macOS.
        require(observation['cpu_id_valid'] is False and observation['cpu_id'] is None and
                observation['cpu_id_error'] == errno.ENOTSUP, 'Unexpected native CPU observation semantics')
    require(begin['thread_id'] == end['thread_id'], 'SDK ownership changed worker thread')
    expected = [(ordinal, pass_index, False)
        for pass_index in range(case['reprepare_cycles'] + 2) for ordinal in range(case['instances'])]
    if case['instances'] > 1:
        removed = case['instances'] // 2 - 1
        expected += [(ordinal, 1, True) for ordinal in range(case['instances']) if ordinal != removed]
    require(isinstance(meta['rows'], list) and len(meta['rows']) == len(expected),
            'Missing per-instance/pass/survivor comparison rows')
    for row, (ordinal, pass_index, survivor) in zip(meta['rows'], expected):
        require(row['ordinal'] == ordinal and row['pass'] == pass_index and row['survivor'] is survivor and
                row['pcm_exact'] is True and row['parameters_exact'] is True,
                'Complete per-pass PCM/readback oracle or row identity failed')
        require(isinstance(row['accepted'], list) and len(row['accepted']) == 13 and
                all(type(value) in (int, float) and math.isfinite(value) for value in row['accepted']),
                'Missing/nonfinite complete final13 readbacks')
    require(meta['compared_frames'] == len(expected) * BLOCKS * BLOCK, 'Compared frame accounting differs')
    require(meta['error'] == '', 'Successful child retained an error')
    # This adapter deliberately claims no failure injection or ABI exception gate.
    return dict(schema_status_and_configuration=True, SDK_closed=True,
                ownership_unresolved=False, row_count=len(meta['rows']))


def run(args):
    plan_id, plan = preflight(args.plan)
    build_id, built = read_bound(args.build_result)
    require(built['schema'] == 'voxshift-worker41-loading-build-v1' and
            built['status'] == 'loading41_probe_built_not_run' and built['plan'] == plan_id and
            built['recipe'] == plan['recipe'] and built['probe'] == plan['probe'], 'Exact actual probe build required')
    executable = built['executable']
    require(Path(executable['path']) == ARTIFACT / 'loading41-probe' and
            identity(executable['path']) == executable, 'Owned active probe binary differs')
    auth_id, grant = release(args.release, 'run', plan_id, plan, build_id=build_id)
    out = output_directory(args.output)
    record = dict(schema='voxshift-worker41-loading-run-v1', status='run_started', plan=plan_id,
        actual_probe_build=build_id, root_release=auth_id, cases=[], sdk_rebuilt=False,
        device_action=False, timing_scored=False, allocation_failure_qualified=False,
        ABI_exception_containment_qualified=False, stack_qualified=False)
    old_core = resource.getrlimit(resource.RLIMIT_CORE)
    case_scratch = None
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, old_core[1]))
        for case in plan['cases']:
            case_scratch = None
            require(preflight(args.plan) == (plan_id, plan) and
                    identity(executable['path']) == executable and
                    release(args.release, 'run', plan_id, plan, build_id=build_id) == (auth_id, grant),
                    'Inputs/release changed before next serial child')
            row = dict(case=case, status='child_started', owned_case_workspace_created=False)
            record['cases'].append(row)
            write_json(out / 'result.json', record)
            with audio_workspace() as case_scratch:
                row['owned_case_workspace_created'] = True
                metadata = case_scratch / 'metadata.json'
                command = [executable['path'], '--library', plan['library']['path'], '--output', str(metadata),
                    '--instances', str(case['instances']), '--reprepare-cycles', str(case['reprepare_cycles']),
                    '--in-place', str(int(case['in_place']))]
                row['argv'] = command
                try:
                    result = run_case(command, capture_output=True, text=True, check=False,
                                      timeout=timeout(grant, plan['child_timeout_seconds']))
                except subprocess.TimeoutExpired as error:
                    row.update(status='child_timeout_no_retry',
                        partial_stdout=(error.stdout or b'').decode('utf-8', 'replace') if isinstance(error.stdout, bytes) else error.stdout,
                        partial_stderr=(error.stderr or b'').decode('utf-8', 'replace') if isinstance(error.stderr, bytes) else error.stderr)
                    if metadata.exists():
                        shutil.copyfile(metadata, out / (case['id'] + '-incomplete.json'))
                    raise
                row.update(returncode=result.returncode, stdout=result.stdout, stderr=result.stderr)
                if metadata.exists():
                    retained = out / (case['id'] + '.json')
                    shutil.copyfile(metadata, retained)
                    row['metadata'] = json.loads(retained.read_text())
                    row['metadata_identity_before_cleanup'] = identity(metadata)
                    row['retained_metadata'] = identity(retained)
                require(result.returncode == 0 and 'metadata' in row, 'Loading child failed; no retry')
                row['checks'] = validate(row['metadata'], case)
            row.update(status='complete_exact_loading_oracle', owned_case_workspace_removed=not case_scratch.exists())
            write_json(out / 'result.json', record)
        require(len(record['cases']) == 8 and preflight(args.plan) == (plan_id, plan),
                'Incomplete fixed eight-child grid or changed source')
        record['status'] = 'eight_loading_only_children_complete'
    except BaseException as error:
        record.update(status='failure_retained_no_retry', error=repr(error))
        if record['cases'] and record['cases'][-1]['status'] != 'complete_exact_loading_oracle':
            last = record['cases'][-1]
            last.update(error=repr(error), owned_case_workspace_removed=(
                case_scratch is None or not case_scratch.exists()))
            if last['status'] == 'child_started':
                last['status'] = 'child_failed_no_retry'
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE, old_core)
        # Only this recipe's byte-verified probe is owned here. The qualified
        # heap SDK library is shared with native02 and is never removed.
        target = Path(executable['path'])
        try:
            if not target.exists():
                record['probe_cleanup_action'] = 'already absent; no deletion claimed'
            elif identity(target) == executable:
                target.unlink()
                record['probe_cleanup_action'] = 'deleted exact owned probe'
                if not any(ARTIFACT.iterdir()):
                    ARTIFACT.rmdir()
            else:
                record['probe_cleanup_blocked'] = 'Active path changed; preserve unowned bytes for root review'
            record['owned_probe_removed'] = not target.exists()
        except Exception as cleanup_error:
            record.update(probe_cleanup_error=repr(cleanup_error), owned_probe_removed=False)
        try:
            record['heap_library_preserved'] = identity(plan['library']['path']) == plan['library']
        except Exception as library_error:
            record.update(heap_library_preserved=False, heap_library_final_identity_error=repr(library_error))
        record['all_started_case_workspaces_removed'] = all(
            row.get('owned_case_workspace_removed', False) for row in record['cases'])
        write_json(out / 'result.json', record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='phase', required=True)
    first = sub.add_parser('prepare', help='freeze source/SDK/library identities; no compile or target load')
    for name in ('output', 'library', 'library-build-record', 'bridge-result', 'compiler', 'sdk-source'):
        first.add_argument('--' + name, type=Path, required=True)
    first.set_defaults(action=prepare)
    for phase, action in (('build', build), ('run', run)):
        entry = sub.add_parser(phase, help='requires a separate exact live root release')
        for name in ('plan', 'release', 'output'):
            entry.add_argument('--' + name, type=Path, required=True)
        if phase == 'run':
            entry.add_argument('--build-result', type=Path, required=True)
        entry.set_defaults(action=action)
    args = parser.parse_args()
    args.action(args)


if __name__ == '__main__':
    main()
