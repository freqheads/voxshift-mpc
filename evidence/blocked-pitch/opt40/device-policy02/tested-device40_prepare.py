"""Offline Opt40 ARM screening preparation; no network or device entrypoint."""
from pathlib import Path
import contextlib
import importlib.util
import json
import os
import resource
import shutil
import subprocess
import sys
import time

from dsp_lab import hosts
from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
ROOT = Path('/private/tmp/voxshift-opt40-device40/prepared01')
OUT = REPO / 'evidence/blocked-pitch/opt40/device-screen01'
SDK = Path('/private/tmp/voxshift-latency2/root/sdk-build014/freeze')
ZIG = Path('/private/tmp/voxshift-interleave30-published-env/bin/python')
ZIG_PACKAGE = ZIG.parent.parent / 'lib/python3.13/site-packages/ziglang'
OBJDUMP = Path('/Library/Developer/CommandLineTools/usr/bin/llvm-objdump')
PIN = '3ef60db5648d3bdf6fcd728e77b0e7751f8469e3'
ROLES = ['baseline40', 'cache40', 'combined40']
CONTROLLER = HERE.parent / 'budget36/pilot/device36.py'
REMOTE = REPO / 'comparison/rolling100_arm_functional.py'
OBSERVER = HERE.parent / 'practical35/device/device35.py'
SOURCE_POLICY = OBSERVER.with_name('source-policy35.json')
ORIGINAL_GUARD = HERE.parent / 'hybrid37/prepared-device-guard37.sh'
GUARD = HERE / 'device40_guard.sh'
NATIVE_PLAN = REPO / 'evidence/blocked-pitch/opt40/native-bench01/plan.json'


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ident(path):
    path = Path(path).resolve(strict=True)
    return dict(path=str(path), sha256=sha256(path))


def require(value, message):
    if not value:
        raise ValueError(message)


def main():
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
            'Use the bound published interpreter with -I -B and no optimization')
    require(not os.environ.get('MPC_SSH_BIN') and toolchain()['source_commit'] == PIN,
            'Published3ef tools, no SSH override')
    require(not ROOT.exists() and not OUT.exists(), 'Fresh owned preparation required')
    ROOT.mkdir(parents=True)
    OUT.mkdir(parents=True)
    record = dict(schema='voxshift-opt40-offline-device-preparation-v1', ready=False,
                  status='preparing_local_only', started_unix=time.time(), device_action=False,
                  network_action=False, root_release_required=True, libraries={})
    old_env = dict(os.environ)
    core_limit = resource.getrlimit(resource.RLIMIT_CORE)
    resource.setrlimit(resource.RLIMIT_CORE, (0, core_limit[1]))
    workspace = None
    try:
        bench = load(HERE / 'bench40.py', 'device40_frozen_native_recipe')
        preserve = load(HERE / 'preserve40.py', 'device40_existing_preservation_helpers')
        require(sha256(NATIVE_PLAN) == '2b2846992e648178de4989d965a8e398f387a9b5e6179bf7faade0fdc2a6e38a' and
                sha256(HERE / 'bench40.py') == '58805025b8542f749de4bd1d44b66422e0eee72896a337a9ffde0841b1a09bca',
                'Native timing recipe/plan must remain frozen')
        native = json.loads(NATIVE_PLAN.read_text())
        receipts = {name: bench.receipt('/private/tmp/voxshift-opt40-harness/' + name + '01/result.json')
                    for name in ['cache', 'combined']}
        cache, combined = receipts['cache'], receipts['combined']
        require(cache['source_snapshot'] == combined['source_snapshot'] and
                cache['role_definitions'] == combined['role_definitions'], 'Consumer source/flags differ')
        source = Path('/private/tmp/voxshift-opt40-harness/cache01/source')
        require(preserve.inventory(source) == cache['source_snapshot'], 'Qualified16 source files changed')
        for name in ['framework', 'scripts']:
            actual = preserve.inventory(REPO / name)
            expected = cache['sdk_snapshot'][name]
            require(all(actual.get(relative) == item for relative, item in expected.items()),
                    'Qualified SDK receiver files changed')
            extras = set(actual) - set(expected)
            require(all('__pycache__' in Path(relative).parts and relative.endswith('.pyc') for relative in extras),
                    'Unexpected SDK source outside qualified file list')
        adapter = load(REMOTE, 'device40_sdk_identity_helpers_only')
        policy = json.loads(SOURCE_POLICY.read_text())
        sdk_python = adapter.sdk_python_dependencies(SDK)
        require(sdk_python == policy['sdk_python_files'] and ident(REMOTE) == policy['remote_adapter'] and
                ident(policy['ssh_client']['path']) == policy['ssh_client'], 'Original verified SDK/SSH source changed')
        includes = {role: Path(combined['shared_include_sources']['candidate'] if role == 'combined40'
                               else cache['shared_include_sources']['baseline']) for role in ROLES}
        inventories = {role: preserve.inventory(path) for role, path in includes.items()}
        require(all(len(value) == 64 for value in inventories.values()), 'Exactly64 shared include files required')
        require(inventories['baseline40'] == inventories['cache40'] == cache['shared_header_inventories']['baseline'] and
                inventories['combined40'] == combined['shared_header_inventories']['candidate'], 'Qualified shared headers changed')
        expected_guard = ORIGINAL_GUARD.read_text().replace(
            '"$directory/reference37.so"|"$directory/prepared37.so"',
            '|'.join('"$directory/' + role + '.so"' for role in ROLES))
        expected_guard = expected_guard.replace('umask 077\n', 'umask 077\nulimit -c 0\n')
        require(GUARD.read_text() == expected_guard, 'Guard may change only exact role allowlist and corelimit0')
        syntax = run_case(['/bin/sh', '-n', str(GUARD)], capture_output=True, text=True, timeout=15)
        syntax.check_returncode()
        shutil.copytree(source, OUT / 'source')
        for name, value in receipts.items():
            shutil.copyfile('/private/tmp/voxshift-opt40-harness/' + name + '01/result.json',
                            OUT / ('native-qualification-' + name + '.json'))
        for path in [Path(__file__), HERE / 'device40.py', GUARD, CONTROLLER, OBSERVER, REMOTE,
                     ORIGINAL_GUARD, SOURCE_POLICY, bench.PROBE, bench.FIXTURE, bench.HOST]:
            shutil.copyfile(path, OUT / path.name)
        inputs = [Path(__file__), HERE / 'device40.py', GUARD, CONTROLLER, OBSERVER, REMOTE, SOURCE_POLICY,
                  bench.PROBE, bench.HOST, bench.FIXTURE, HERE / 'bench40.py', NATIVE_PLAN, ZIG, OBJDUMP,
                  ZIG_PACKAGE / '__init__.py', ZIG_PACKAGE / '__main__.py', ZIG_PACKAGE / 'zig',
                  HERE / 'preserve40.py', REPO / 'plugins/VoxShift/plugin.json', REPO / 'VERSION',
                  *[OUT / 'source' / name for name in cache['source_snapshot']],
                  *[REPO / directory / name for directory, files in cache['sdk_snapshot'].items() for name in files],
                  *[get_include() / name for name in inventories['baseline40']],
                  includes['combined40'] / preserve.MIRROR,
                  *[SDK / 'sdk/scripts' / name for name in sdk_python]]
        frozen_before = [ident(path) for path in inputs]
        record.update(tools=toolchain(), source_base=cache['source_base'], source_snapshot=cache['source_snapshot'],
                      native_plan=ident(NATIVE_PLAN), native_recipe=ident(HERE / 'bench40.py'),
                      shared_header_inventories=inventories,
                      shared_include_sources={role: str(path) for role, path in includes.items()},
                      sdk_receiver=cache['sdk_snapshot'],
                      role_definitions={role: cache['role_definitions']['baseline' if role == 'baseline40' else 'candidate']
                                        for role in ROLES}, builds={}, origins_before_build=frozen_before,
                      native_qualification_receipts={
                          name: ident(OUT / ('native-qualification-' + name + '.json')) for name in receipts})
        write_json(OUT / 'preparation.json', record)
        with audio_workspace() as workspace:
            os.environ.update(ZIG_LOCAL_CACHE_DIR=str(workspace / 'zig-local'),
                              ZIG_GLOBAL_CACHE_DIR=str(workspace / 'zig-global'), PIP_NO_INDEX='1',
                              PYTHONDONTWRITEBYTECODE='1')
            sdk = workspace / 'sdk'
            for name in ['framework', 'scripts']:
                for relative in cache['sdk_snapshot'][name]:
                    target = sdk / name / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(REPO / name / relative, target)
                require(preserve.inventory(sdk / name) == cache['sdk_snapshot'][name],
                        'Isolated SDK must contain exactly the qualified source files')
            shutil.copyfile(REPO / 'VERSION', sdk / 'VERSION')
            for role in ROLES:
                include = workspace / ('include-' + role)
                shutil.copytree(includes[role], include)
                require(preserve.inventory(include) == inventories[role], 'Shared snapshot copy differs')
                project = workspace / role
                shutil.copytree(source, project / 'src')
                shutil.copyfile(REPO / 'plugins/VoxShift/plugin.json', project / 'plugin.json')
                dep = OUT / (role + '-arm64.d')
                arguments = [str(project), '--target', 'arm64', '--toolchain', 'zig', '--native-toolchain', 'system',
                             '--zig', str(ZIG), '--no-presets', '--no-ui', '--no-validate', '--verbose']
                flags = record['role_definitions'][role] + ['-I' + str(include), '-isystem', str(get_include())]
                build = dict(arguments=arguments, extra_flags=flags)
                record['builds'][role] = build
                write_json(OUT / 'preparation.json', record)
                log = OUT / (role + '-build.log')
                with log.open('w') as stream, contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
                    build['returncode'] = run_mpc_build(sdk, arguments, extra_flags=flags,
                                                       target_flags={'arm64': ['-MD', '-MF', str(dep)]})
                require(build['returncode'] == 0, 'Actual ARM SDK build failed: ' + role)
                build['dependency_proof'] = preserve.dependencies(dep, include, inventories[role])
                built = list((project / 'build').rglob('*-arm64.so'))
                require(len(built) == 1, 'Exactly one ARM library required')
                binary = ROOT / (role + '.so')
                shutil.copyfile(built[0], binary)
                record['libraries'][role] = ident(binary)
                parameters = json.loads((project / 'build/params.json').read_text())
                require(parameters == json.loads(Path('/private/tmp/voxshift-opt40-harness/cache01/baseline-params.json').read_text()),
                        'ARM build metadata differs from qualified13 parameters/7 programs')
                build['metadata13_programs7_exact'] = True
                inspected = run_case([str(OBJDUMP), '-p', str(binary)], capture_output=True, text=True, timeout=15)
                inspected.check_returncode()
                (OUT / (role + '-elf.txt')).write_text(inspected.stdout)
                require('elf64-littleaarch64' in inspected.stdout, 'AArch64 ELF required')
                build['elf_inspection'] = ident(OUT / (role + '-elf.txt'))
                build['NEEDED'] = [line.split()[-1] for line in inspected.stdout.splitlines() if line.strip().startswith('NEEDED')]
                write_json(OUT / 'preparation.json', record)
            probe, dep = ROOT / 'probe', OUT / 'probe-arm64.d'
            command = [str(ZIG), '-B', '-m', 'ziglang', 'c++', '-target', 'aarch64-linux-gnu.2.31',
                       '-mcpu=cortex_a55', '-std=c++17', '-O2', '-I' + str(get_include()), '-MD', '-MF', str(dep),
                       str(bench.PROBE), '-o', str(probe)]
            built = run_case(command, capture_output=True, text=True, timeout=180)
            record['probe_build'] = dict(argv=command, actual_args=list(built.args), returncode=built.returncode,
                                         stdout=built.stdout, stderr=built.stderr, source=ident(bench.PROBE))
            write_json(OUT / 'preparation.json', record)
            built.check_returncode()
            text = dep.read_text().replace('\\ ', ' ')
            require(str(bench.PROBE) in text and str(bench.HOST) in text and
                    str(get_include() / 'dsp_lab/benchmark.hpp') in text and
                    str(get_include() / 'dsp_lab/callback_cadence.hpp') in text,
                    'Actual original probe/receiver/shared benchmark dependency proof required')
            elf = probe.read_bytes()[:20]
            require(elf[:6] == b'\x7fELF\x02\x01' and int.from_bytes(elf[18:20], 'little') == 183,
                    'Little-endian AArch64 ELF executable required')
            inspected = run_case([str(OBJDUMP), '-p', str(probe)], capture_output=True, text=True, timeout=15)
            inspected.check_returncode()
            (OUT / 'probe-elf.txt').write_text(inspected.stdout)
            record['probe_build'].update(binary=ident(probe), dependency=ident(dep),
                elf_inspection=ident(OUT / 'probe-elf.txt'),
                NEEDED=[line.split()[-1] for line in inspected.stdout.splitlines() if line.strip().startswith('NEEDED')])
        binding = dict(schema='voxshift-opt40-device-tools-binding-v1', pass_=True,
                       toolchain=toolchain(), prefix=sys.prefix, interpreter=ident(sys.executable),
                       hosts_module=ident(hosts.__file__))
        binding['pass'] = binding.pop('pass_')
        write_json(ROOT / 'tools40-binding.json', binding)
        fixture = load(bench.FIXTURE, 'device40_original_source_only')
        cases = bench.cases()
        for case, original in zip(cases, native['cases']):
            audio = fixture.source(case)
            require(fixture.digest(audio) == original['generated_input_sha256'], 'Frozen native synthetic input bytes changed')
            case.update(generated_input_sha256=fixture.digest(audio), actual_processed_seconds=case['frames'] / 44100)
            del audio
        shutil.copyfile(GUARD, ROOT / 'guard.sh')
        plan = dict(fixture_source=ident(bench.FIXTURE), observation_adapter=ident(OBSERVER), remote_adapter=ident(REMOTE),
                    sdk=str(SDK), guard=ident(ROOT / 'guard.sh'), probe=ident(ROOT / 'probe'),
                    libraries=record['libraries'], role_order=ROLES, cases=cases)
        write_json(ROOT / 'pilot-plan36.json', plan)
        acceptance = dict(schema='voxshift-opt40-device-screen-acceptance-v1', plan=ident(ROOT / 'pilot-plan36.json'),
            rate=44100, block=128, exact_budget_seconds=128 / 44100, maximum_callback_fraction=.8,
            maximum_callback_seconds=.8 * 128 / 44100, wall_cost_misses_required=0,
            startup_excluded=False, fit='none', cells=12, captures=24, paced_callbacks=10347,
            descriptive_only=True, paired_speedup_claim=False, root_window_seconds=300,
            all_own_and_cross_role_output_controls_FP_exact_required=True,
            no_app_install_restart_or_transport=True, affinity_priority_governor_changed=False,
            scope='Synthetic synchronous standalone ARM SDK screening only; one paced observation per role/case and unequal placement cannot establish causal speedup or installed-app acceptance.')
        write_json(ROOT / 'pilot-acceptance36.json', acceptance)
        require([ident(path) for path in inputs] == frozen_before, 'An origin changed during the local build')
        require(preserve.inventory(source) == cache['source_snapshot'] and
                all(preserve.inventory(includes[role]) == inventories[role] for role in ROLES),
                'Qualified consumer/shared origins changed during builds')
        record.update(status='ready_offline_root_release_required_no_device_execution', ready=True,
            controller=ident(CONTROLLER), controller_ROOT_override=str(ROOT), wrapper=ident(HERE / 'device40.py'),
            guard=ident(GUARD), plan=ident(ROOT / 'pilot-plan36.json'), acceptance=ident(ROOT / 'pilot-acceptance36.json'),
            source_origins=dict(tools_binding=ident(ROOT / 'tools40-binding.json'), source_policy35=ident(SOURCE_POLICY)),
            sdk_python_files=sdk_python, frozen_inputs=frozen_before,
            all_build_origins_unchanged=True,
            prospective_cells=12, prospective_captures=24, prospective_paced_callbacks=10347,
            maximum_root_window_seconds=300, probe_executed=False,
            guard_derivation='Prepared37 guard unchanged except three exact library filenames and ulimit -c 0',
            timing_scope=acceptance['scope'])
        write_json(ROOT / 'pilot-prepare36.json', record)
        for name in ['pilot-plan36.json', 'pilot-acceptance36.json', 'pilot-prepare36.json', 'tools40-binding.json']:
            shutil.copyfile(ROOT / name, OUT / name)
        require(sha256(NATIVE_PLAN) == record['native_plan']['sha256'], 'Native frozen plan changed')
    except BaseException as error:
        record.update(status='offline_preparation_failure_retained', error=repr(error))
        raise
    finally:
        os.environ.clear()
        os.environ.update(old_env)
        resource.setrlimit(resource.RLIMIT_CORE, core_limit)
        record.update(ended_unix=time.time(), owned_build_workspace_removed=workspace is not None and not workspace.exists(),
                      device_action=False, network_action=False)
        write_json(OUT / 'preparation.json', record)
        if record.get('ready'):
            write_json(ROOT / 'pilot-prepare36.json', record)
            shutil.copyfile(ROOT / 'pilot-prepare36.json', OUT / 'pilot-prepare36.json')
    print(json.dumps(dict(ready=record['ready'], preparation=str(OUT / 'preparation.json'),
                          cells=12, captures=24, network_action=False, probe_executed=False)))


if __name__ == '__main__':
    main()
