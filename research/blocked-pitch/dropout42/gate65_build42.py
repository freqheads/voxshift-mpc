"""One isolated actual-SDK gate65 build: native, ARM32 and ARM64.

Root-authorized correctness candidate only. No live source/HEAD/helper change,
release archive, install, restart, timing, or production pin/default change.
"""
from pathlib import Path
import argparse
import contextlib
import difflib
import importlib.util
import json
import os
import resource
import shlex
import shutil
import struct
import subprocess
import sys
import time

from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BASE = 'b27b59324434160e18bab48422ba5090aed27d95'
PIN = '58b0d3df78611089b80d910fad3a3295360c69d2'
PATCH = HERE / 'gate65.patch'
BEFORE = 'ac467f921214a0fe57414529b230c9e234fe537c6fb76d382d5b10ee5f56a01b'
QUALIFIED = REPO / 'evidence/blocked-pitch/worker41/loading-bridge-native03/result.json'
ACTIVE = Path('/private/tmp/voxshift-dropout42-gate65-active01')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def require(value, reason):
    if not value:
        raise ValueError(reason)


def binary_identity(path, target):
    data = path.read_bytes()[:64]
    if target == 'native':
        magic, cpu, subtype, kind = struct.unpack_from('<IIII', data)
        require((magic, cpu, kind) == (0xfeedfacf, 0x0100000c, 6), 'Native Mach-O arm64 dylib identity changed')
        parsed = dict(format='Mach-O64', cpu_type=cpu, cpu_subtype=subtype, file_type=kind)
    else:
        require(data[:4] == b'\x7fELF' and data[5] == 1 and data[6] == 1, 'Expected little-endian version1 ELF')
        elf_type, machine = struct.unpack_from('<HH', data, 16)
        expected_class, expected_machine = (1, 40) if target == 'arm32' else (2, 183)
        require(data[4] == expected_class and machine == expected_machine and elf_type == 3,
                'ARM shared-object ELF identity changed')
        flags = struct.unpack_from('<I', data, 36 if target == 'arm32' else 48)[0]
        if target == 'arm32':
            require(flags >> 24 == 5 and flags & 0x400, 'ARM32 EABI5 hard-float contract changed')
        parsed = dict(format='ELF', elf_class=data[4], elf_data=data[5], os_abi=data[7],
                      elf_type=elf_type, machine=machine, flags=flags)
    ran = subprocess.run(['file', '-b', str(path)], capture_output=True, text=True, check=True, timeout=30)
    parsed.update(file_stdout=ran.stdout, file_stderr=ran.stderr)
    return parsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--candidate-python', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--zig-python', type=Path, required=True)
    args = parser.parse_args()
    require(sys.platform == 'darwin' and sys.flags.isolated and sys.dont_write_bytecode
            and not sys.flags.optimize, 'Use native isolated -I -B tools')
    require(not ACTIVE.exists(), 'Qualified-library active root must be fresh')
    bridge = load('dropout42_gate65_bridge', REPO / 'research/blocked-pitch/worker41/heap_bridge41.py')
    preserve = bridge.historical()
    old = json.loads(QUALIFIED.read_text())
    require(old['status'] == 'all_original17_and20_two_edges_two_fp_complete_exact', 'Qualified heap SDK bridge required')
    built = next(b for b in old['builds'] if b['role']['name'] == 'heap1' and b['contraction'] == 'default')
    require(len(built['role']['source_inventory']) == 16 and len(built['role']['flags']) == 32 and
            sum(map(len, built['role']['support_inventory'].values())) == 34 and
            len(built['role']['header_inventory']) == 64, 'Frozen16/34/64/32 closure changed')
    require(toolchain()['source_commit'] == bridge.FROZEN_PIN, 'Use the qualified a788 offline tools snapshot')
    require(subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip() == BASE,
            'Frozen Git checkpoint changed')
    live_heap = REPO / 'plugins/VoxShift/src' / bridge.TARGET
    live_renderer = REPO / 'plugins/VoxShift/src/VoxShiftRenderer.h'
    require(sha256(live_heap) == built['role']['source_inventory'][bridge.TARGET]['sha256'] and
            sha256(live_renderer) == BEFORE, 'Actual current heap/source gate differs from qualified closure')
    statement = ('import json; from dsp_lab.cpp import get_include; from dsp_lab.provenance import toolchain; '
                 'print(json.dumps(dict(toolchain=toolchain(),include=str(get_include().resolve()))))')
    query = subprocess.run([str(args.candidate_python.absolute()), '-I', '-B', '-c', statement],
                           check=True, capture_output=True, text=True, timeout=30)
    candidate = json.loads(query.stdout)
    require(candidate['toolchain']['source_commit'] == PIN and not candidate['toolchain'].get('editable_install'),
            'Exact published58b0d3 candidate installation required')
    installed_candidate = Path(candidate['include']).resolve(strict=True)
    require(preserve.inventory(installed_candidate) == built['role']['header_inventory'], 'Candidate64 headers changed')
    output = args.output.resolve()
    require(output == REPO / 'evidence/blocked-pitch/dropout42/gate65-build01' and not output.exists(),
            'Use exact fresh approved gate65-build01 evidence directory')
    output.mkdir(parents=True)
    report = dict(schema='voxshift-dropout42-gate65-actual-sdk-build-v1', status='preflight',
        started_unix=time.time(), argv=sys.argv, recipe_sha256=sha256(__file__),
        source_checkpoint=BASE, shared_pin=PIN, helper_sha256=sha256(bridge.__file__),
        preserve_helper_sha256=sha256(preserve.__file__), tools=toolchain(), candidate_install=candidate,
        qualified_heap_result_sha256=sha256(QUALIFIED), builds={}, artifacts={},
        timing_scored=False, device_action=False, release_qualified=False,
        scope='Native/ARM32/ARM64 correctness candidate only; literal gate110->65, confirmed-only rendering preserved')
    previous_environment = dict(os.environ)
    previous_core = resource.getrlimit(resource.RLIMIT_CORE)
    resource.setrlimit(resource.RLIMIT_CORE, (0, previous_core[1]))
    workspace = None
    try:
        shutil.copyfile(__file__, output / Path(__file__).name)
        with audio_workspace() as workspace:
            report['owned_workspace'] = str(workspace)
            os.environ.update(PIP_NO_INDEX='1', PYTHONDONTWRITEBYTECODE='1',
                ZIG_GLOBAL_CACHE_DIR=str(workspace / 'zig-global'), ZIG_LOCAL_CACHE_DIR=str(workspace / 'zig-local'),
                PATH=str(args.compiler.absolute().parent) + os.pathsep + previous_environment.get('PATH', ''))
            preserve.BASE = BASE  # Private existing exporter; no historical file/main mutation.
            sdk = preserve.export_source(workspace, False)
            shutil.copyfile(live_heap, sdk / 'plugins/VoxShift/src' / bridge.TARGET)
            include = workspace / 'include58'
            shutil.copytree(installed_candidate, include)
            base = bridge.bind_role('heap1', sdk, include, shared_pin=PIN, candidate_pin=PIN,
                                    candidate_headers=built['role']['header_inventory'])
            require(base.source_inventory == built['role']['source_inventory'] and
                    base.support_inventory == built['role']['support_inventory'] and
                    list(base.flags) == built['role']['flags'], 'Qualified heap baseline binding changed')
            renderer = sdk / 'plugins/VoxShift/src/VoxShiftRenderer.h'
            before = renderer.read_text()
            require(sha256(renderer) == BEFORE and before.count('    settings.minimumRenderPitchHz = 110.;\n') == 1,
                    'Expected exactly one frozen110 literal')
            after = before.replace('    settings.minimumRenderPitchHz = 110.;\n',
                                   '    settings.minimumRenderPitchHz = 65.;\n')
            expected_patch = ''.join(difflib.unified_diff(before.splitlines(keepends=True), after.splitlines(keepends=True),
                fromfile='a/plugins/VoxShift/src/VoxShiftRenderer.h', tofile='b/plugins/VoxShift/src/VoxShiftRenderer.h'))
            require(PATCH.read_text() == expected_patch, 'Prospective one-line reproduction patch changed')
            renderer.write_text(after)
            candidate_source = preserve.inventory(sdk / 'plugins/VoxShift/src')
            expected_source = json.loads(json.dumps(base.source_inventory))
            expected_source['VoxShiftRenderer.h'] = dict(sha256=sha256(renderer), bytes=renderer.stat().st_size)
            require(candidate_source == expected_source and len(candidate_source) == 16,
                    'Gate candidate changes more than the one renderer literal')
            # Explicit new candidate identity; do not relax or mutate bind_role's
            # established heap-only source checks to accommodate a sound change.
            role = bridge.Role('gate65', sdk, include, PIN, base.flags, expected_source,
                               base.header_inventory, base.support_inventory)
            project = workspace / 'project-gate65'
            shutil.copytree(sdk / 'plugins/VoxShift/src', project / 'src')
            shutil.copyfile(sdk / 'plugins/VoxShift/plugin.json', project / 'plugin.json')
            targets = ('native', 'arm32', 'arm64')
            deps = {target: output / (target + '.d') for target in targets}
            installed_tools = get_include().resolve(strict=True)
            flags = [*role.flags, '-I' + str(include), '-isystem', str(installed_tools)]
            arguments = [str(project), '--target', 'all', '--toolchain', 'zig', '--native-toolchain', 'system',
                '--zig', str(args.zig_python.absolute()), '--no-presets', '--no-ui', '--no-validate', '--verbose']
            target_flags = {target: ['-MD', '-MF', str(deps[target])] for target in targets}
            sdk_layout = preserve.load(sdk / 'scripts/build.py', 'gate65_frozen_sdk_layout')
            project_manifest = json.loads((project / 'plugin.json').read_text())
            sdk_output_folder = sdk_layout.output_folder_name(project_manifest)
            report.update(role=bridge.role_record(role), source_inventory=expected_source,
                sdk_support_inventory=base.support_inventory, header_inventory=base.header_inventory,
                sdk_manifest_sha256=sha256(sdk / 'plugins/VoxShift/plugin.json'), sdk_version_sha256=sha256(sdk / 'VERSION'),
                patch=dict(path=str(PATCH), sha256=sha256(PATCH), renderer_before_sha256=BEFORE,
                           renderer_after_sha256=sha256(renderer), before_hz=110, after_hz=65,
                           confirmed_only_preserved=True, zero_gate_not_selected=True),
                build_arguments=arguments, extra_flags=flags, target_flags=target_flags,
                sdk_output_folder=sdk_output_folder,
                compiler=dict(path=str(args.compiler.absolute()), sha256=sha256(args.compiler),
                    version=subprocess.check_output([str(args.compiler.absolute()), '--version'], text=True)),
                zig_python=dict(path=str(args.zig_python.absolute()), sha256=sha256(args.zig_python)),
                status='frozen_before_all_target_build')
            shutil.copyfile(PATCH, output / PATCH.name)
            write_json(output / 'plan.json', report)
            write_json(output / 'result.json', report)
            log_path = output / 'sdk-all-build.log'
            with log_path.open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                code = run_mpc_build(sdk, arguments, extra_flags=flags, target_flags=target_flags)
            report.update(build_returncode=code, sdk_build_log_sha256=sha256(log_path))
            write_json(output / 'result.json', report)
            require(code == 0, 'Actual SDK ALL target build failed')
            metadata = json.loads((project / 'build/params.json').read_text())
            require(metadata == built['metadata'] and len(metadata['params']) == 13 and metadata['numPrograms'] == 7,
                    'Native SDK13/7/UID/control metadata changed')
            write_json(output / 'parameters.json', metadata)
            report['native_metadata_exact_to_qualified_heap_sdk'] = True
            manifest = json.loads((project / 'plugin.json').read_text())
            assembled = project / 'build' / sdk_output_folder
            libraries = dict(native=project / 'build/native/voxshift.dylib',
                arm32=assembled / manifest['file32'], arm64=assembled / manifest['file64'])
            commands = [shlex.split(line.strip()[2:]) for line in log_path.read_text().splitlines()
                        if line.strip().startswith('$ ')]
            for target, library in libraries.items():
                actual = [cmd for cmd in commands if str(deps[target]) in cmd]
                require(len(actual) == 1 and '-I' + str(include) in actual[0] and
                        '-isystem' in actual[0] and str(installed_tools) in actual[0],
                        'Actual target compiler/include argv proof missing')
                report['builds'][target] = dict(library_sha256=sha256(library), library_bytes=library.stat().st_size,
                    actual_compiler_argv=actual[0], dependencies=bridge.prove_dependencies(deps[target], role,
                        project_source=project / 'src'), binary_identity=binary_identity(library, target))
                require('VoxShift.cpp' in report['builds'][target]['dependencies']['actual_dependencies']['source'],
                        'Actual target production translation unit proof missing')
                write_json(output / 'result.json', report)
            require(preserve.inventory(sdk / 'plugins/VoxShift/src') == expected_source and
                    preserve.inventory(include) == base.header_inventory, 'Frozen source/header tree mutated')
            ACTIVE.mkdir(parents=True)
            for target, library in libraries.items():
                destination = ACTIVE / ('voxshift-native.dylib' if target == 'native' else 'voxshift-' + target + '.so')
                shutil.copyfile(library, destination)
                require(sha256(destination) == report['builds'][target]['library_sha256'], 'Retained qualified library changed')
                report['artifacts'][target] = dict(path=str(destination), sha256=sha256(destination),
                    bytes=destination.stat().st_size, reason='Active dependency for subsequent exact SDK gate65 signal/stack/lifecycle tests')
            report['status'] = 'all_three_actual_sdk_gate65_libraries_built_and_bound'
        report['owned_workspace_removed'] = not workspace.exists()
    except BaseException as error:
        report.update(status='failure_retained', error=repr(error))
        raise
    finally:
        report.update(ended_unix=time.time(), owned_workspace_removed=workspace is not None and not workspace.exists(),
            live_heap_source_unchanged=sha256(live_heap) == built['role']['source_inventory'][bridge.TARGET]['sha256'],
            live_renderer_unchanged=sha256(live_renderer) == BEFORE, generated_audio_retained=False,
            no_release_archive_or_install_payload_retained=True)
        if report['status'] != 'all_three_actual_sdk_gate65_libraries_built_and_bound' and ACTIVE.exists():
            for item in ACTIVE.iterdir():
                require(item.is_file() and not item.is_symlink(), 'Unexpected active cleanup entry')
                item.unlink()
            ACTIVE.rmdir()
            report['failed_partial_active_library_copies_removed'] = True
        write_json(output / 'result.json', report)
        os.environ.clear()
        os.environ.update(previous_environment)
        resource.setrlimit(resource.RLIMIT_CORE, previous_core)


if __name__ == '__main__':
    main()
