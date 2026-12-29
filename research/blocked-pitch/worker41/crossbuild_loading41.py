"""Bounded SDK ARM32/ARM64 loading-fix crossbuild; no device or captures.

Freezes the complete plan before the maintained SDK builder is called. The
unchanged heap_bridge41 role/dependency binders enforce VoxShift's closure.
"""
from pathlib import Path
import argparse
import contextlib
import gzip
import importlib.util
import json
import os
import resource
import shlex
import shutil
import subprocess
import sys
import time

from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PIN = '58b0d3df78611089b80d910fad3a3295360c69d2'
BASE = 'b27b59324434160e18bab48422ba5090aed27d95'
BRIDGE_HASH = 'f810338d5f09b8a0b3133e300c33b11f7d645ffbce8ad414ae9aa091acf1fd06'
PLAN_HASH = '8ce6a2808740543e6b74bab55930caeee6637460d79343bd887f748d4c11dd8f'
PRESERVE_HASH = '24b6f7727b108de94153ab2d555381588cee97e1453f8bff1bfaa70ad9ca736b'
CANDIDATE_PYTHON = Path('/private/tmp/voxshift-worker41-heap-git-env/bin/python')
ZIG_PYTHON = Path('/private/tmp/voxshift-interleave30-published-env/bin/python')
CXX = Path('/private/tmp/dsp-lab-magnitude25-tools/c++')
CXX_HASH = '574f93aa61978c73f9c66819cf2fe47c38c776068091edcc34271a49ae7aed88'
OBJDUMP = Path('/Library/Developer/CommandLineTools/usr/bin/llvm-objdump')
TARGETS = {'arm32': ('arm-linux-gnueabihf.2.31', 'cortex_a17', 1, 40),
           'arm64': ('aarch64-linux-gnu.2.31', 'cortex_a55', 2, 183)}


def require(value, reason):
    if not value:
        raise ValueError(reason)


def load_bridge():
    path = HERE/'heap_bridge41.py'
    require(sha256(path) == BRIDGE_HASH, 'Frozen bridge helper changed')
    spec = importlib.util.spec_from_file_location('worker41_loading_arm_bridge', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def identity(path):
    path = Path(path).absolute()  # Preserve lexical venv interpreter paths.
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size,
                resolved=str(path.resolve(strict=True)))


def stack_rows(text):
    rows = []
    for line in text.splitlines():
        parts = line.rsplit('\t', 2)
        if len(parts) == 3:
            try:
                rows.append(dict(symbol=parts[0], bytes=int(parts[1]), kind=parts[2]))
            except ValueError:
                pass
    return sorted(rows, key=lambda row: row['bytes'], reverse=True)


def diagnostics(target, actual, workspace, output, role, bridge, environment):
    """Separate compile-only frame evidence; never changes production libraries."""
    directory = workspace/('stack-'+target)
    directory.mkdir()
    triple, cpu, _, _ = TARGETS[target]
    tiny = directory/'capability.cpp'
    tiny.write_text('int stack_capability(int x){volatile int a[16]{};a[x&15]=x;return a[x&15];}\n')
    capability = [str(ZIG_PYTHON.absolute()), '-B', '-m', 'ziglang', 'c++', '-target', triple,
                  '-mcpu='+cpu, '-std=c++17', '-O2', '-fstack-usage', '-S', str(tiny), '-o', str(directory/'capability.s')]
    tested = subprocess.run(capability, cwd=directory, env=environment, capture_output=True, text=True, timeout=120)
    result = dict(scope='Separate setup-frame diagnostics, not a whole call-stack or runtime bound',
        capability_argv=capability, capability_source_sha256=sha256(tiny),
        capability_returncode=tested.returncode, capability_stdout=tested.stdout, capability_stderr=tested.stderr)
    if tested.returncode:
        result['status'] = 'stack_usage_flag_not_qualified_no_frame_claim'
        write_json(output/(target+'-stack.json'), result)
        return result
    result['capability_stack_usage'] = {p.name: p.read_text() for p in directory.glob('*.su')}
    require(result['capability_stack_usage'], 'Accepted stack flag emitted no capability record')
    # Preserve all arithmetic/codegen flags. Remove only link/output/depfile
    # options when changing this invocation to assembly-only diagnostics.
    command, removed = [], []
    index = 0
    while index < len(actual):
        token = actual[index]
        if token in ('-o', '-MF', '-MT', '-MQ'):
            removed.extend(actual[index:index+2]);index += 2;continue
        if token in ('-shared', '-dynamiclib', '-MD', '-MMD') or token.startswith('-Wl,'):
            removed.append(token);index += 1;continue
        command.append(token);index += 1
    assembly = directory/(target+'-heap.s')
    command += ['-S', '-fstack-usage', '-Wframe-larger-than=131072', '-o', str(assembly)]
    before = {str(p): sha256(p) for p in workspace.rglob('*.su')}
    result.update(derived_argv=command, removed_link_output_dependency_tokens=removed,
                  warning_threshold_bytes=131072)
    write_json(output/(target+'-stack.json'), result)
    ran = subprocess.run(command, cwd=directory, env=environment, capture_output=True, text=True, timeout=180)
    result.update(returncode=ran.returncode, stdout=ran.stdout, stderr=ran.stderr)
    write_json(output/(target+'-stack.json'), result)
    ran.check_returncode()
    require(assembly.is_file(), 'Assembly diagnostic output missing')
    with assembly.open('rb') as source, gzip.open(output/(target+'-heap.s.gz'), 'wb') as destination:
        shutil.copyfileobj(source, destination)
    retained, rows = [], []
    for number, path in enumerate(sorted(workspace.rglob('*.su'))):
        if before.get(str(path)) == sha256(path):
            continue
        destination = output/(target+'-stack-'+str(number)+'.su')
        shutil.copyfile(path, destination)
        text = path.read_text()
        retained.append(dict(original=str(path), retained=identity(destination)))
        rows.extend(stack_rows(text))
    require(retained and rows, 'Actual plugin compile emitted no new stack-usage record')
    rows.sort(key=lambda row: row['bytes'], reverse=True)
    result.update(status='assembly_and_static_frames_recorded', assembly_sha256=sha256(assembly),
        compressed_assembly=identity(output/(target+'-heap.s.gz')), retained_stack_files=retained,
        largest_individual_frames=rows[:25],
        preparation_frames=[row for row in rows if 'prepare' in row['symbol']],
        all_frames_static=all(row['kind'] == 'static' for row in rows),
        warnings_are_not_whole_callstack_bound=True, target_execution=False)
    write_json(output/(target+'-stack.json'), result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, resource.getrlimit(resource.RLIMIT_CORE)[1]))
    require(not sys.flags.optimize, 'Assertions may not be disabled')
    output, artifacts = args.output.resolve(), args.artifacts.resolve()
    require(output == REPO/'evidence/blocked-pitch/worker41/loading-arm02', 'This recipe owns only loading-arm02')
    require(artifacts == Path('/private/tmp/voxshift-worker41-loading-arm02-artifacts'), 'Unexpected artifact retention prefix')
    output.mkdir(parents=True, exist_ok=False)
    require(not artifacts.exists(), 'Active artifact destination already exists')
    record = dict(schema='voxshift-worker41-loading-arm-build-v1', status='preflight',
        started_unix=time.time(), recipe_sha256=sha256(__file__), builds={}, diagnostics={},
        scope='SDK crossbuild and static-frame evidence only; no hardware execution/install, worker rerun or timing')
    workspace = None
    original_environment, original_directory = dict(os.environ), Path.cwd()
    try:
        require(sha256(HERE/'HEAP_BRIDGE41_PLAN.json') == PLAN_HASH, 'Frozen source plan changed')
        require(sha256(HERE/'preserve_heap41.py') == PRESERVE_HASH, 'Frozen preservation wrapper changed')
        require(sha256(CXX) == CXX_HASH, 'Qualified native compiler wrapper changed')
        bridge = load_bridge()
        plan = json.loads(bridge.PLAN.read_text())
        for path, expected in plan['fixture_identities'].items():
            require(sha256(REPO/path) == expected['sha256'], 'Frozen historical fixture changed: '+path)
        preserve = bridge.historical()
        require(toolchain()['source_commit'] == bridge.FROZEN_PIN, 'Use the frozen a788 tools/NumPy environment')
        require(subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip() == BASE,
                'Source checkpoint changed')
        require(len(plan['qualified_definitions31']) == 31 and plan['candidate_shared_pin'] == PIN, 'Qualified flags/pin changed')
        expected_source = json.loads(json.dumps(plan['frozen_source_inventory']))
        expected_source[bridge.TARGET] = dict(sha256=plan['independent_source_review']['target_after_sha256'],
            bytes=expected_source[bridge.TARGET]['bytes']+bridge._patch_added_bytes())
        require(preserve.inventory(REPO/'plugins/VoxShift/src') == expected_source, 'Reviewed b27+31line source differs')
        fresh = json.loads((REPO/'evidence/blocked-pitch/worker41/setup-stack-publication01/fresh-install.json').read_text())
        require(fresh['status'] == 'fresh_published_git_install_and_installed_consumers_passed' and fresh['pin'] == PIN,
                'Fresh published-pin qualification required')
        query = [str(CANDIDATE_PYTHON.absolute()), '-I', '-B', '-c',
            'import json;from dsp_lab.cpp import get_include;from dsp_lab.provenance import toolchain;'
            'print(json.dumps(dict(toolchain=toolchain(),include=str(get_include()))))']
        installed = subprocess.run(query, capture_output=True, text=True, timeout=30)
        installed.check_returncode()
        candidate = json.loads(installed.stdout)
        require(candidate['toolchain']['source_commit'] == PIN and not candidate['toolchain'].get('editable_install'), 'Candidate package differs')
        candidate_include = Path(candidate['include']).resolve(strict=True)
        candidate_headers = preserve.inventory(candidate_include)
        require(len(candidate_headers) == 64 and {name:value['sha256'] for name,value in candidate_headers.items()} == fresh['header_sha256'],
                'Candidate complete header inventory differs')
        require(preserve.inventory(get_include()) == plan['frozen_header_inventory'], 'Automatic old include changed')
        zig_version = subprocess.run([str(ZIG_PYTHON.absolute()), '-B', '-m', 'ziglang', 'version'], capture_output=True, text=True, timeout=30)
        zig_version.check_returncode()
        require(zig_version.stdout.strip() == '0.13.0', 'Qualified lexical Zig toolchain changed')
        with audio_workspace() as workspace:
            os.environ.update(ZIG_GLOBAL_CACHE_DIR=str(workspace/'zig-global'), ZIG_LOCAL_CACHE_DIR=str(workspace/'zig-local'),
                PIP_NO_INDEX='1', PYTHONDONTWRITEBYTECODE='1', PATH=str(CXX.parent)+os.pathsep+original_environment.get('PATH', ''))
            os.chdir(workspace)
            preserve.BASE = BASE  # Private exporter module instance; no helper file mutation.
            sdk = preserve.export_source(workspace, False)
            require(preserve.inventory(sdk/'plugins/VoxShift/src') == plan['frozen_source_inventory'], 'Original export differs')
            shutil.copyfile(REPO/'plugins/VoxShift/src'/bridge.TARGET, sdk/'plugins/VoxShift/src'/bridge.TARGET)
            selected_include = workspace/'include-published58'
            shutil.copytree(candidate_include, selected_include)
            role = bridge.bind_role('heap1', sdk, selected_include, shared_pin=PIN,
                candidate_pin=PIN, candidate_headers=candidate_headers)
            require(len(role.flags) == 32 and list(role.flags) == [*plan['qualified_definitions31'], bridge.HEAP+'1'], 'Explicit32-definition closure differs')
            project = workspace/'project-heap1'
            shutil.copytree(sdk/'plugins/VoxShift/src', project/'src')
            shutil.copyfile(sdk/'plugins/VoxShift/plugin.json', project/'plugin.json')
            arguments = [str(project), '--target', 'all', '--toolchain', 'zig', '--native-toolchain', 'system',
                '--zig', str(ZIG_PYTHON.absolute()), '--no-presets', '--no-ui', '--no-validate', '--verbose']
            flags = [*role.flags, '-I'+str(selected_include), '-isystem', str(get_include().resolve())]
            depfiles = {target: output/(target+'.d') for target in ['native', *TARGETS]}
            target_flags = {target: ['-MD', '-MF', str(path)] for target,path in depfiles.items()}
            binding = dict(schema='voxshift-worker41-loading-arm-plan-v1', created_unix=time.time(),
                source_checkpoint=BASE, role=bridge.role_record(role), arguments=arguments, extra_flags=flags,
                target_flags=target_flags, target_identities={name:dict(triple=x[0],cpu=x[1],elf_class=x[2],elf_machine=x[3]) for name,x in TARGETS.items()},
                tools=dict(python=identity(sys.executable), python_metadata=toolchain(), compiler=identity(CXX),
                    lexical_zig_python=identity(ZIG_PYTHON), zig_version=zig_version.stdout.strip(), objdump=identity(OBJDUMP)),
                installed_candidate=dict(query_argv=query, identity=candidate, header_inventory=candidate_headers),
                helper_sha256=BRIDGE_HASH, source_plan_sha256=PLAN_HASH, preserve_wrapper_sha256=PRESERVE_HASH,
                preserve_wrapper_role='Contextual bridge coordinator identity only; not imported or called by this recipe',
                historical_fixture_identities=plan['fixture_identities'],
                recipe_sha256=sha256(__file__), patch_sha256=sha256(bridge.PATCH),
                exported_manifest=identity(sdk/'plugins/VoxShift/plugin.json'),
                exported_version=identity(sdk/'VERSION'),
                native_metadata_policy='Actual SDK necessarily builds native host metadata helper; no audio captures/worker',
                diagnostics_policy='Separate capability+assembly-only derived ARM argv with fstack-usage and131072byte warning; no production arithmetic flags changed',
                retained_artifact_directory=str(artifacts), placement_included=False, device_action=False,
                full_worker_rerun=False, timing_scored=False)
            write_json(output/'plan.json', binding)
            record.update(plan_sha256=sha256(output/'plan.json'), plan_frozen_before_compilation=True,
                status='plan_frozen_crossbuild_starting')
            write_json(output/'result.json', record)
            shutil.copyfile(__file__, output/Path(__file__).name)
            shutil.copyfile(HERE/'preserve_heap41.py', output/'contextual-preserve_heap41.py')
            # All source/pin/flags/support checks above precede every C++ compile.
            log_path = output/'sdk-build.log'
            with log_path.open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                code = run_mpc_build(sdk, arguments, extra_flags=flags, target_flags=target_flags)
            record['build_returncode'] = code
            record['build_log_sha256'] = sha256(log_path)
            write_json(output/'result.json', record)
            require(code == 0, 'Actual maintained SDK crossbuild failed')
            commands = [shlex.split(line.strip()[2:]) for line in log_path.read_text().splitlines() if line.strip().startswith('$ ')]
            metadata = json.loads((project/'build/params.json').read_text())
            expected_metadata = json.loads((REPO/'evidence/blocked-pitch/opt40/preservation01/runs/combined01/candidate-params.json').read_text())
            require(metadata == expected_metadata and len(metadata['params']) == 13 and metadata['numPrograms'] == 7, 'Actual SDK13/7 metadata differs')
            write_json(output/'parameters.json', metadata)
            artifacts.mkdir()
            for target, depfile in depfiles.items():
                actual, = [cmd for cmd in commands if str(depfile) in cmd]
                require('-I'+str(selected_include) in actual and '-isystem' in actual and str(get_include().resolve()) in actual,
                    'Automatic installed include demotion missing')
                proof = bridge.prove_dependencies(depfile, role, project_source=project/'src')
                require('VoxShift.cpp' in proof['actual_dependencies']['source'] and 'framework/mpc_plugin.h' in proof['actual_dependencies']['support'],
                    'Actual SDK TU/support proof missing')
                record['builds'][target] = dict(actual_compile_argv=actual, dependency_proof=proof)
                if target == 'native':
                    continue
                triple, cpu, elf_class, machine = TARGETS[target]
                require(actual[actual.index('-target')+1] == triple and '-mcpu='+cpu in actual, 'Actual ARM target differs')
                library, = (project/'build').rglob('*-'+target+'.so')
                header = library.read_bytes()[:64]
                require(header[:4] == b'\x7fELF' and header[4] == elf_class and header[5] == 1 and
                    int.from_bytes(header[16:18], 'little') == 3 and int.from_bytes(header[18:20], 'little') == machine, 'ELF target/type mismatch')
                destination = artifacts/('voxshift-'+target+'.so')
                shutil.copyfile(library, destination)
                require(sha256(destination) == sha256(library), 'Retained library copy differs')
                inspected = subprocess.run([str(OBJDUMP), '-p', str(destination)], capture_output=True, text=True, timeout=30)
                inspected.check_returncode()
                (output/(target+'-elf.txt')).write_text(inspected.stdout)
                record['builds'][target].update(library=identity(destination),
                    ELF_class=elf_class, ELF_machine=machine,
                    NEEDED=[line.split()[-1] for line in inspected.stdout.splitlines() if line.strip().startswith('NEEDED')])
                write_json(output/'result.json', record)
            # Bind and retain both production ARM libraries before separate
            # diagnostics, so an unsupported diagnostic cannot discard a build.
            for target in TARGETS:
                actual = record['builds'][target]['actual_compile_argv']
                record['diagnostics'][target] = diagnostics(target, actual, workspace, output, role, bridge, dict(os.environ))
                write_json(output/'result.json', record)
            require(sha256(output/'plan.json') == record['plan_sha256'], 'Frozen plan was overwritten')
            require(preserve.inventory(REPO/'plugins/VoxShift/src') == expected_source, 'Origin source changed during build')
            require(sha256(bridge.__file__) == BRIDGE_HASH and sha256(bridge.PLAN) == PLAN_HASH and
                sha256(HERE/'preserve_heap41.py') == PRESERVE_HASH, 'Frozen helper/plan mutated')
            for path, expected in plan['fixture_identities'].items():
                require(sha256(REPO/path) == expected['sha256'], 'Frozen historical fixture changed during build: '+path)
            require(preserve.inventory(candidate_include) == candidate_headers and preserve.inventory(role.include) == candidate_headers,
                'Published header source/snapshot changed')
            record.update(status='both_ARM_SDK_builds_bound_and_retained', actual13params_7programs_exact=True,
                runtime_execution=False, active_artifact_retention='Root loading-fix bridge until explicit release')
    except BaseException as error:
        record.update(status='failure_retained', error=repr(error))
        raise
    finally:
        os.chdir(original_directory)
        os.environ.clear();os.environ.update(original_environment)
        record.update(ended_unix=time.time(), owned_workspace_removed=workspace is not None and not workspace.exists(),
            retained_artifact_directory=str(artifacts), device_action=False, environment_mutated=False)
        write_json(output/'result.json', record)
    print(json.dumps(dict(status=record['status'],plan_sha256=record['plan_sha256'],artifacts=str(artifacts),workspace_removed=record['owned_workspace_removed'])))


if __name__ == '__main__':
    main()
