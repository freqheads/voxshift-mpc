"""Prepare frozen VoxShift SDK callback CPU/deadline studies, without install.

DSP Lab supplies timing, paired order, provenance and disposable audio storage.
The SDK supplies build/host/SSH transport. This adapter owns only VoxShift's
snapshot composition, settings, workloads, binding gates and report semantics.
No timed execution is possible without a separately bound root authorization.
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import itertools
import json
import math
import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess
import sys
import tarfile
import time
from types import SimpleNamespace

import numpy as np
from dsp_lab.benchmark import paired_order, summarize_pairs
from dsp_lab.cpp import get_include
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
PIN = '9f0ef1e3e25f8ff4f285fbb8b0792a1737a77644'
CASES = ('harmonic65', 'harmonic110', 'harmonic220', 'harmonic800', 'silence',
         'drive110', 'am110', 'note-transition', 'control-transition', 'independent-stereo')
RATES = (44100, 48000, 96000, 192000)
BLOCKS = (32, 64, 128, 512)
SDK_IMPORT_PROBE = r'''
import importlib.util
import json
from pathlib import Path
import sys
import traceback

root = Path(sys.argv[1]).resolve(strict=True)
names = ('signing', 'presets', 'mpc_remote', 'mpc_discover')
record = {'isolated': bool(sys.flags.isolated), 'sdk_root': str(root / 'sdk'),
          'initial_sdk_modules': [n for n in names if n in sys.modules],
          'blocked_operations': [], 'remote_instances': 0, 'plugin_loads': 0}
def deny_external_operations(event, args):
    if event.startswith('socket.') or event in ('subprocess.Popen', 'os.system', 'os.posix_spawn', 'os.fork'):
        record['blocked_operations'].append(event)
        raise RuntimeError('SDK import preflight forbids network/process operations: ' + event)
sys.addaudithook(deny_external_operations)
try:
    if not record['isolated'] or record['initial_sdk_modules']:
        raise ValueError('Fresh isolated SDK import process required')
    path = root / 'comparison/rolling100_arm_functional.py'
    spec = importlib.util.spec_from_file_location('rolling100_sdk_import_preflight', path)
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    builder = adapter.sdk_module(root)
    remote = adapter.remote_class(root)  # Class declaration only; never instantiate/connect.
    modules = {'build': builder, **{n: sys.modules[n] for n in names}}
    record['modules'] = {}
    for name, value in modules.items():
        origin = Path(value.__file__).resolve(strict=True)
        if origin != root / 'sdk/scripts' / (name + '.py'):
            raise ValueError('SDK module imported outside frozen archive: ' + name)
        record['modules'][name] = {'path': str(origin), 'sha256': adapter.sha256(origin)}
    if remote.__mro__[1] is not modules['mpc_remote'].Remote:
        raise ValueError('VerifiedRemote does not inherit archived SDK Remote')
    record['status'] = 'passed_import_only'
except Exception as error:
    record.update(status='failed_import_only', error=repr(error))
    traceback.print_exc()
print(json.dumps(record, sort_keys=True))
sys.exit(0 if record['status'] == 'passed_import_only' else 1)
'''


def package():
    value = toolchain()
    if value.get('source_commit') != PIN or value.get('editable_install'):
        raise ValueError('Use the immutable published spline-pin interpreter')
    return value


def module(path, name):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec); spec.loader.exec_module(value)
    return value


def sdk_import_preflight(root):
    """Import this snapshot's SDK closure in a fresh interpreter; no SSH/host."""
    root = root.resolve(strict=True)
    argv = [sys.executable, '-I', '-B', '-c', SDK_IMPORT_PROBE, str(root)]
    ran = subprocess.run(argv, cwd=root, capture_output=True, text=True, timeout=60)
    result = {'schema': 'voxshift-rolling100-sdk-import-preflight-v1',
        'argv': argv, 'returncode': ran.returncode, 'stdout': ran.stdout, 'stderr': ran.stderr,
        'status': 'failed_import_only'}
    if ran.stdout.strip():
        result['result'] = json.loads(ran.stdout)
        if ran.returncode == 0 and result['result']['status'] == 'passed_import_only':
            result['status'] = 'passed_import_only'
    return result


def preflight(args):
    frozen, _ = verify_freeze(args.freeze)
    if args.output.exists(): raise FileExistsError(args.output)
    result = sdk_import_preflight(args.freeze.parent)
    result.update(freeze=str(args.freeze.resolve()), freeze_sha256=sha256(args.freeze),
                  driver_sha256=frozen['driver_sha256'])
    write_json(args.output, result)
    if result['status'] != 'passed_import_only':
        raise ValueError('Frozen SDK import preflight failed; original report retained')
    print(args.output)


def workload():
    return [dict(id=f'{rate}-{block}-{case}', rate=rate, block=block, case=case,
                 warmup=math.ceil(.7*rate/block),
                 iterations=max(1024, math.ceil(1.4*rate/block)))
            for rate, block, case in itertools.product(RATES, BLOCKS, CASES)]


def prepare(args):
    package(); output = args.output.resolve(); output.mkdir(parents=True, exist_ok=False)
    spec = json.loads(args.variants.read_text())
    if not isinstance(spec, list) or len(spec) < 2:
        raise ValueError('Declare one Studio and at least one rolling source snapshot')
    names = [v.get('id') for v in spec]
    if any(not isinstance(n, str) or not n or n == 'callback-probe' or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in n) for n in names) or len(set(names)) != len(names):
        raise ValueError('Unique lowercase ASCII/digit/dash variant IDs required')
    if sum(v.get('kind') == 'studio' for v in spec) != 1 or any(v.get('kind') not in ('studio', 'rolling') for v in spec):
        raise ValueError('Exactly one Studio and one or more rolling variants required')
    for name in ('realtime_native.py', 'parameter100_native.py', 'pitch_guard_vocals.py', 'rolling100_arm_functional.py'):
        destination = output/'comparison'/name; destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/'comparison'/name, destination)
    sdk = output/'sdk'; shutil.copytree(ROOT/'framework', sdk/'framework')
    functional = module(output/'comparison/rolling100_arm_functional.py', 'rolling100_cpu075_snapshot_policy')
    for name in (*functional.SDK_PYTHON_FILES, 'exports.map'):
        destination = sdk/'scripts'/name; destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/'scripts'/name, destination)
    shutil.copytree(ROOT/'scripts/host-sim', sdk/'scripts/host-sim')
    shutil.copyfile(ROOT/'VERSION', sdk/'VERSION')
    # Research observer visibility only; no production SDK/library is edited.
    # Wildcards intentionally permit Studio to have no observer and preserve
    # both explicit research contracts. Unmatched exact symbols make LLD
    # reject/retry a different link recipe.
    (sdk/'scripts/exports.map').write_text('{ global: VSTPluginMain; voxshift_realtime_observer_v2*; voxshift_realtime_observer_v3*; local: *; };\n')
    shutil.copyfile(ROOT/'comparison/rolling100_cpu_deadline_probe.cpp', output/'probe.cpp')
    shutil.copyfile(args.functional_signal, output/'functional-signal.cpp')
    shutil.copyfile(args.variants, output/'variants-input.json')
    adapter = module(output/'comparison/realtime_native.py', 'rolling100_cpu070_native')
    variants = {}
    for item in spec:
        name = item['id']; source = Path(item['source']).resolve(strict=True)
        parent = output/'parents'/name/'plugins/VoxShift'
        shutil.copytree(source, parent/'src')
        shutil.copyfile(ROOT/'plugins/VoxShift/plugin.json', parent/'plugin.json')
        project = output/'projects'/name
        if item['kind'] == 'studio':
            if 'channel_policy' in item:
                raise ValueError('Studio does not accept a rolling channel policy')
            shutil.copytree(parent, project); settings = None
        else:
            settings = adapter.load_settings(Path(item['settings']))
            if set(settings) != set(adapter.NUMERIC_SETTINGS) | set(adapter.BOOLEAN_SETTINGS) | set(adapter.ENUM_SETTINGS):
                raise ValueError('CPU comparisons require explicit complete rolling settings')
            adapter.ROOT = parent.parents[1]
            channel_policy = item.get('channel_policy', 'shared')
            if type(channel_policy) is not str or channel_policy not in ('shared', 'guided'):
                raise ValueError('Rolling channel policy must be shared or guided')
            adapter.generate(project, settings=settings,
                observer_version=3 if channel_policy == 'guided' else 2,
                channel_policy=channel_policy)
        variants[name] = {'kind': item['kind'], 'parent_source': str(source),
            'parent_source_sha256': bundle_hashes(source),
            'settings': settings, 'expected_latency_samples': 2048 if item['kind'] == 'studio' else 0}
        if item['kind'] == 'rolling' and channel_policy == 'guided':
            variants[name].update(channel_policy='guided', observer_version=3)
    protocol = {
        'schema': 'voxshift-rolling100-cpu-deadline-protocol-v1',
        'objective': 'Descriptive actual SDK native processReplacing wall/process-CPU cost and callback budget observations; no quality/physical latency/installed MPC audio-host claim.',
        'cases': workload(), 'variants': variants,
        'signal': 'Frozen ARM064 harmonic source fixture:0.7s with silence[0,.1)/[.6,.7),5ms body fades, analytic fixed-18dB RMS scale, source envelope800/1600/3200Hz; padded to whole callbacks and repeated. Sources65/110/220/800Hz. No output normalization or signal fitting.',
        'composition': {'silence': 'Set both complete input channels to0.', 'drive110': 'Ordinary110Hz source; Drive100%.',
            'am110': 'Multiply110Hz source by0.65+0.35sin(2pi5t) before processing.',
            'note-transition': 'Use110Hz fixture first0.35s and220Hz fixture thereafter, including original silence/fades.',
            'independent-stereo': 'Left110Hz; right0.7 times separate220Hz fixture.',
            'control-transition': '110Hz source; measured callback quarters Pitch/Formant(-12,+12),(+12,-12)withDrive100%,neutralMix0,neutralBypass. Warmup uses first state.'},
        'controls': 'Output0dB, Pitch+7st, Formant-3st, Link0, ModeTranspose, Drive0%, Mix100%, Bypass0 except explicitly stated. Controls/readback/event setters outside callback clocks; control smoothing executes inside real callback.',
        'state': 'Fresh plugin process per sample. SDK load/program/control/prepare, warmup one0.7s input cycle rounded upward; no reset between warmup and measurement. At least1024 measured callbacks and1.4s simulated input. Whole warmup and measured outputs retained for hashes.',
        'storage': 'All source, planar input/output and callback records preallocated and value-initialized before warmup. Direct callback output writes into preallocated final arrays. No adapter allocation/copy/hash/JSON/IO in clocks. This is not an allocation audit of plugin internals.',
        'timing': 'For each callback existing DSP Lab measure_batch(callback,0,1), steady_clock wall and process CPU clock. Timer/call/fence overhead included with no subtraction. Pointer preparation, events, g.samplePos, CPU lookup outside clocks. Raw callback rows retained; setup/warmup/IO/teardown excluded. Per-block process CPU clock includes surrounding wall-clock calls and may resolve0.',
        'statistics': 'NumPy percentile method=linear p50/p95/p99/max for every raw wall/CPU value. No filtering, trimming, fitted correction, retry, normalization beyond seconds/explicit block or deadline. Deadline=actual block/Fs; report observed wall exceedances and maximum fraction. Descriptive single-study values, no worst-case guarantee.',
        'pairing': 'DSP Lab AB/BA alternating orders, six pairs unless explicit plan declares another positive even count; serial fresh-process runs. Full per-run arrays plus shared paired batch summary. Each timed complete output hash and terminal controls/observer must equal its own untimed preflight; cross-algorithm output equality is not required or claimed.',
        'host': 'Unchanged SDK host/loading/lifecycle. SDK prepare advertises max(128,actual block);32/64 are actual smaller variable-size callbacks, not a claim the MPC offers those hardware buffer settings. Studio selects confirmed FixedStudio2048; rolling omits legacy VxLt extension and reports0.',
        'device': 'Only192.168.1.20 via SDK Remote with existing known host key. Temporary synthetic test executables/libraries only, never installation. Generate synthetic input on device. Hash files on device and return scalar JSON/timings only; no audio over network. Inherit priority/affinity/governor unchanged; record core IDs, app/load/CPU metadata. No app/service/project changes.',
        'authorization': 'Separate root-issued unexpired JSON must bind exact plan hash, target, host and quiet window. Preparation/build/plan never starts timing. Shared defaults, main, plugin installs and private recordings remain outside scope.',
        'limits': ['Callback budget observations do not prove hardware monitoring latency, transformed response or quality.',
                   'Standalone SDK host is an actual plugin callback but is not the MPC application/audio-device scheduler.',
                   'No real/private vocal timing is enabled in this device-safe protocol; synthetic AM/note changes are labeled synthetic.',
                   'Process CPU clock may include any plugin-owned background work; wall time includes preemption. Scheduler migration/CPU class recorded without modifying affinity.',
                   'Research exports add suspended observer visibility; all processing arithmetic uses unchanged SDK-O2 release flags.']}
    if any(v.get('channel_policy') == 'guided' for v in variants.values()):
        protocol['guided_observer'] = ('Explicit observer3 preserves the full aggregate, FFT-free reference and both render-lane snapshots/settings/guidance/capture clocks. No left-only projection substitutes for the composition. Full snapshots remain in every raw run and exact own-preflight comparison.')
    write_json(output/'protocol.json', protocol)
    shutil.copyfile(__file__, output/'driver.py')
    preflight = sdk_import_preflight(output)
    write_json(output/'sdk-import-preflight.json', preflight)
    if preflight['status'] != 'passed_import_only':
        raise ValueError('Frozen SDK import preflight failed; original report retained')
    files = {str(p.relative_to(output)): sha256(p) for p in sorted(output.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
    frozen = {'schema': 'voxshift-rolling100-cpu-deadline-freeze-v1', 'status': 'prospective_no_timings',
        'dsp_lab': package(), 'shared_headers': bundle_hashes(get_include()), 'files': files,
        'driver_sha256': sha256(__file__), 'driver_archive': 'driver.py',
        'sdk_python_dependencies': functional.sdk_python_dependencies(output),
        'sdk_import_preflight_sha256': sha256(output/'sdk-import-preflight.json'),
        'root_revision': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()}
    write_json(output/'freeze.json', frozen); print(output/'freeze.json')


def verify_freeze(path, *, legacy=False):
    package(); frozen = json.loads(path.read_text()); root = path.parent
    if frozen.get('schema') != 'voxshift-rolling100-cpu-deadline-freeze-v1':
        raise ValueError('Unsupported freeze')
    for name, digest in frozen['files'].items():
        if sha256(root/name) != digest: raise ValueError('Frozen source changed: '+name)
    if bundle_hashes(get_include()) != frozen['shared_headers']:
        raise ValueError('Pinned shared headers changed')
    if not legacy:
        if frozen.get('driver_archive') != 'driver.py' or sha256(root/'driver.py') != frozen['driver_sha256'] or sha256(__file__) != frozen['driver_sha256']:
            raise ValueError('Frozen driver missing or changed')
        functional = module(root/'comparison/rolling100_arm_functional.py', 'rolling100_cpu075_verify_policy')
        if functional.sdk_python_dependencies(root) != frozen.get('sdk_python_dependencies'):
            raise ValueError('Frozen SDK Python dependency declaration changed')
        preflight = root/'sdk-import-preflight.json'
        if sha256(preflight) != frozen.get('sdk_import_preflight_sha256') or json.loads(preflight.read_text())['status'] != 'passed_import_only':
            raise ValueError('Frozen SDK import preflight missing or failed')
    return frozen, json.loads((root/'protocol.json').read_text())


def build(args):
    frozen, protocol = verify_freeze(args.freeze)
    root = args.freeze.parent; out = args.output.resolve(); out.mkdir(parents=True, exist_ok=False)
    functional = module(root/'comparison/rolling100_arm_functional.py', 'rolling100_cpu075_build_policy')
    sdk = functional.sdk_module(root)
    os.environ['ZIG_GLOBAL_CACHE_DIR'] = str(out/'zig-global'); os.environ['ZIG_LOCAL_CACHE_DIR'] = str(out/'zig-local')
    zig = sdk.find_zig(str(args.zig))
    if subprocess.check_output([*zig, 'version'], text=True).strip() != '0.13.0':
        raise ValueError('Use reviewed Zig0.13.0')
    report = {'schema': 'voxshift-rolling100-cpu-deadline-build-v1', 'status': 'building',
        'freeze': str(args.freeze.resolve()), 'freeze_sha256': sha256(args.freeze),
        'dsp_lab': package(), 'targets': {}, 'commands': [], 'timing_executed': False,
        'driver_sha256': frozen['driver_sha256'],
        'sdk_python_dependencies': frozen['sdk_python_dependencies'],
        'sdk_import_preflight_sha256': frozen['sdk_import_preflight_sha256'],
        'toolchains': {'zig_argv': zig, 'zig_version': '0.13.0',
            'native_compiler': subprocess.check_output([sdk.find_system_cxx()[0], '--version'], text=True)}}
    save = lambda: write_json(out/'build.json', report)
    save()
    for target in args.targets.split(','):
        if target not in ('native', 'arm64'): raise ValueError('Only native/arm64 supported')
        dest = out/target; dest.mkdir(); libraries = {}
        for name in protocol['variants']:
            namespace = SimpleNamespace(toolchain='zig' if target == 'arm64' else 'gcc', zig=str(args.zig),
                native_toolchain='system', debug=False, define=[], mac_sign='auto', win_sign='auto')
            project = root/'projects'/name
            builder = sdk.Builder(namespace, str(project), json.loads((project/'plugin.json').read_text()))
            original = builder.compile
            def recorded(label, argv, output, *rest, **kwargs):
                report['commands'].append({'kind': 'plugin', 'target': target, 'variant': name, 'argv': list(map(str, argv))}); save()
                return original(label, argv, output, *rest, **kwargs)
            builder.compile = recorded
            library = dest/(name+('.dylib' if target == 'native' and platform.system() == 'Darwin' else '.so'))
            if target == 'native':
                if not builder.build_native(str(library)): raise RuntimeError('No native compiler')
            else:
                builder.build_arm('arm64', str(library))
                if not builder.version_script_ok:
                    report['status'] = 'failed_unexpected_link_recipe_retry'; save()
                    raise RuntimeError('SDK link retry changed recipe; retain failure and prepare a fresh reviewed export map')
            libraries[name] = {'path': str(library), 'sha256': sha256(library),
                'file': subprocess.check_output(['file', str(library)], text=True).strip()}
        compiler = sdk.find_system_cxx() if target == 'native' else [*zig, 'c++']
        flags = [v for v in sdk.COMMON_FLAGS if v != '-shared']+['-O2']
        if target == 'arm64': flags += ['-target', sdk.ARM_TARGETS['arm64'][0], '-mcpu='+sdk.ARM_TARGETS['arm64'][1]]
        runner = dest/'callback-probe'
        argv = [*compiler, *flags, '-I'+str(root), '-I'+str(root/'parents'/next(iter(protocol['variants']))/'plugins/VoxShift/src'),
                '-I'+str(get_include()), str(root/'probe.cpp'), '-o', str(runner)]
        if target == 'arm64': argv += ['-ldl', '-pthread']
        result = subprocess.run(argv, capture_output=True, text=True, timeout=240)
        report['commands'].append({'kind': 'probe', 'target': target, 'argv': argv, 'returncode': result.returncode,
                                   'stdout': result.stdout, 'stderr': result.stderr}); save()
        if result.returncode:
            report['status'] = 'failed_probe_compile'; save()
        result.check_returncode()
        report['targets'][target] = {'libraries': libraries, 'runner': {'path': str(runner), 'sha256': sha256(runner),
            'file': subprocess.check_output(['file', str(runner)], text=True).strip()}}; save()
    verify_freeze(args.freeze); report['status'] = 'built_no_timings'; save(); print(out/'build.json')


def verify_build(path, *, legacy=False):
    report = json.loads(path.read_text())
    if report.get('status') != 'built_no_timings' or report.get('schema') != 'voxshift-rolling100-cpu-deadline-build-v1':
        raise ValueError('Expected completed callback benchmark build')
    freeze = Path(report['freeze'])
    if sha256(freeze) != report['freeze_sha256']: raise ValueError('Freeze manifest changed')
    frozen, protocol = verify_freeze(freeze, legacy=legacy)
    if not legacy and any(report.get(key) != frozen[key] for key in ('driver_sha256', 'sdk_python_dependencies', 'sdk_import_preflight_sha256')):
        raise ValueError('Build driver/SDK Python closure binding differs')
    for target in report['targets'].values():
        for artifact in [target['runner'], *target['libraries'].values()]:
            if sha256(artifact['path']) != artifact['sha256']: raise ValueError('Built artifact changed')
    if 'compilation_reuse' in report:
        reuse = report['compilation_reuse']
        for name in ('parent_build', 'parent_freeze', 'parent_driver'):
            if sha256(reuse[name]) != reuse[name+'_sha256']:
                raise ValueError('Reused build provenance changed: ' + name)
        old, old_protocol = verify_build(Path(reuse['parent_build']), legacy=True)
        old_frozen, _ = verify_freeze(Path(old['freeze']), legacy=True)
        if protocol != old_protocol or reuse_input_comparison(old_frozen, frozen) != reuse['proof']:
            raise ValueError('Reused compilation/protocol proof differs')
        if reuse['parent_commands'] != old['commands'] or sha256(reuse['parent_driver']) != old_frozen['driver_sha256']:
            raise ValueError('Reused compiler recipe/driver differs')
        parent_hashes = {t: {n: a['sha256'] for n, a in {'runner': v['runner'], **v['libraries']}.items()}
            for t, v in old['targets'].items()}
        current_hashes = {t: {n: a['sha256'] for n, a in {'runner': v['runner'], **v['libraries']}.items()}
            for t, v in report['targets'].items()}
        if parent_hashes != current_hashes:
            raise ValueError('Reused binary identity differs')
    return report, protocol


def reuse_input_comparison(parent, frozen):
    # These are the complete SDK/compiler/project/probe inputs from005. Only
    # the transport import policy, archived driver and its import report differ.
    allowed = {'comparison/rolling100_arm_functional.py', 'driver.py',
               'sdk-import-preflight.json', 'sdk/scripts/mpc_discover.py'}
    old = {n: v for n, v in parent['files'].items() if n not in allowed}
    new = {n: v for n, v in frozen['files'].items() if n not in allowed}
    if old != new or parent['shared_headers'] != frozen['shared_headers'] or parent['dsp_lab'] != frozen['dsp_lab']:
        raise ValueError('Parent compilation/protocol inputs differ; fresh build required')
    return {'identical_input_sha256': old, 'shared_headers': frozen['shared_headers'],
        'permitted_noncompiled_changes': {n: {'parent': parent['files'].get(n), 'fresh': frozen['files'].get(n)}
            for n in sorted(allowed) if parent['files'].get(n) != frozen['files'].get(n)}}


def reuse_build(args):
    frozen, protocol = verify_freeze(args.freeze)
    parent, old_protocol = verify_build(args.parent_build, legacy=True)
    old_freeze = Path(parent['freeze'])
    old_frozen, _ = verify_freeze(old_freeze, legacy=True)
    if sha256(args.parent_driver) != old_frozen['driver_sha256']:
        raise ValueError('Original build driver archive is missing or changed')
    if protocol != old_protocol:
        raise ValueError('Parent workload/settings/timing policy differs; fresh build required')
    proof = reuse_input_comparison(old_frozen, frozen)
    out = args.output.resolve(); out.mkdir(parents=True, exist_ok=False)
    report = {'schema': 'voxshift-rolling100-cpu-deadline-build-v1', 'status': 'built_no_timings',
        'freeze': str(args.freeze.resolve()), 'freeze_sha256': sha256(args.freeze),
        'dsp_lab': package(), 'targets': {}, 'commands': [], 'timing_executed': False,
        'driver_sha256': frozen['driver_sha256'], 'sdk_python_dependencies': frozen['sdk_python_dependencies'],
        'sdk_import_preflight_sha256': frozen['sdk_import_preflight_sha256'],
        'toolchains': parent['toolchains'],
        'compilation_reuse': {'parent_build': str(args.parent_build.resolve()), 'parent_build_sha256': sha256(args.parent_build),
            'parent_freeze': str(old_freeze.resolve()), 'parent_freeze_sha256': sha256(old_freeze),
            'parent_driver': str(args.parent_driver.resolve()), 'parent_driver_sha256': sha256(args.parent_driver),
            'parent_commands': parent['commands'], 'proof': proof,
            'reason': 'Complete compilation/protocol inputs identical; only SDK Python transport/import closure and archived driver/report changed. No compiler or callback executed.'}}
    for target, artifacts in parent['targets'].items():
        dest = out/target; dest.mkdir()
        def copy(artifact):
            path = dest/Path(artifact['path']).name
            shutil.copy2(artifact['path'], path)
            if sha256(path) != artifact['sha256']:
                raise ValueError('Reused binary differs from parent')
            return {**artifact, 'path': str(path), 'parent_path': artifact['path'],
                'file': subprocess.check_output(['file', str(path)], text=True).strip()}
        report['targets'][target] = {'runner': copy(artifacts['runner']),
            'libraries': {n: copy(a) for n, a in artifacts['libraries'].items()}}
    write_json(out/'build.json', report)
    verify_build(out/'build.json'); print(out/'build.json')


def plan(args):
    built, protocol = verify_build(args.build)
    cases = protocol['cases']
    if args.case_id:
        if len(set(args.case_id)) != len(args.case_id): raise ValueError('Duplicate selected case ID')
        selected = set(args.case_id); cases = [c for c in cases if c['id'] in selected]
        if len(cases) != len(selected): raise ValueError('Unknown/duplicate selected case ID')
    if args.pairs < 2 or args.pairs % 2: raise ValueError('Use a positive even pair count>=2')
    baseline = next(n for n, v in protocol['variants'].items() if v['kind'] == 'studio')
    value = {'schema': 'voxshift-rolling100-cpu-deadline-plan-v1', 'status': 'ready_awaiting_root_quiet_window',
        'build': str(args.build.resolve()), 'build_sha256': sha256(args.build),
        'cases': cases, 'pairs': args.pairs, 'orders': paired_order(args.pairs),
        'comparisons': {name: {'reference': baseline, 'candidate': name} for name, variant in protocol['variants'].items() if variant['kind'] == 'rolling'},
        'protocol': protocol, 'driver_sha256': sha256(__file__), 'timing_executed': False}
    value['sdk_import_preflight_sha256'] = built['sdk_import_preflight_sha256']
    value['sdk_python_dependencies'] = built['sdk_python_dependencies']
    if args.output.exists(): raise FileExistsError(args.output)
    write_json(args.output, value); print(args.output)


def read_plan(path):
    value = json.loads(path.read_text())
    if value.get('schema') != 'voxshift-rolling100-cpu-deadline-plan-v1': raise ValueError('Unsupported plan')
    if value['driver_sha256'] != sha256(__file__): raise ValueError('Driver changed after plan')
    if sha256(value['build']) != value['build_sha256']: raise ValueError('Build manifest changed')
    built, protocol = verify_build(Path(value['build']))
    if protocol != value['protocol']: raise ValueError('Protocol changed')
    if any(value.get(key) != built[key] for key in ('sdk_python_dependencies', 'sdk_import_preflight_sha256')):
        raise ValueError('Plan SDK Python closure binding differs')
    return value, built


def authorize(path, plan_path, target, host):
    value = json.loads(path.read_text())
    if (value.get('schema') != 'voxshift-rolling100-cpu-deadline-authorization-v1' or value.get('approved') is not True or
        value.get('plan_sha256') != sha256(plan_path) or value.get('target') != target or value.get('host') != host or
        not isinstance(value.get('quiet_window'), str) or not value['quiet_window'].strip() or
        type(value.get('expires_unix')) not in (int, float) or not math.isfinite(value['expires_unix']) or time.time() >= value['expires_unix']):
        raise ValueError('Root quiet-window authorization is absent, expired or not bound to this plan/target/host')
    return value


def describe(record, case):
    rows = np.asarray(record['callbacks'], dtype=float)
    if rows.shape != (case['iterations'], 4) or not np.isfinite(rows).all() or np.any(rows[:, :2] < 0) or np.any(rows[:, 0] <= 0):
        raise ValueError('Malformed raw per-callback timings')
    deadline = case['block']/case['rate']
    if record['deadline_seconds'] != deadline: raise ValueError('Deadline differs')
    summary = {'deadline_seconds': deadline, 'observed_wall_deadline_exceedances': int(np.count_nonzero(rows[:, 0] > deadline)),
        'maximum_wall_deadline_fraction': float(np.max(rows[:, 0])/deadline),
        'cpu_migrations': int(np.count_nonzero(rows[:, 2] != rows[:, 3])),
        'cpu_ids': sorted(set(int(x) for x in rows[:, 2:].ravel())), 'filtering': 'none'}
    for index, name in enumerate(('wall', 'cpu')):
        quantiles = np.percentile(rows[:, index], [50, 95, 99, 100], method='linear')
        summary[name+'_seconds'] = dict(zip(('p50', 'p95', 'p99', 'max'), map(float, quantiles)))
    return summary


def observer_version(variant):
    """Return the explicit CPU-probe observer contract; old rolling means v2."""
    if variant['kind'] == 'studio':
        if variant.get('channel_policy') or variant.get('observer_version'):
            raise ValueError('Studio cannot declare a rolling observer')
        return 0
    if variant['kind'] != 'rolling':
        raise ValueError('Unknown CPU renderer kind')
    policy = variant.get('channel_policy', 'shared')
    version = variant.get('observer_version', 3 if policy == 'guided' else 2)
    if (policy not in ('shared', 'guided') or type(version) is not int
            or version != (3 if policy == 'guided' else 2)):
        raise ValueError('Rolling channel policy and observer contract disagree')
    return version


def validate_run_observer(record, variant, case, adapter):
    """Validate the full suspended plugin readback, without fitting or projection.

    DSP settings, counters and clocks stay in the raw record. This verifies
    identity and consistency, not acceptable sound, CPU cost or zero failures.
    The frozen native adapter owns the plugin's v2/v3 snapshot schema.
    """
    version = observer_version(variant)
    if (record.get('schema') != 'voxshift-rolling100-callback-probe-v2'
            or type(record.get('observer_version')) is not int
            or record['observer_version'] != version
            or record.get('reported_latency_samples') != variant['expected_latency_samples']):
        raise ValueError('Executed native renderer/observer contract differs')
    value = record.get('observer')
    frames = (case['warmup'] + case['iterations']) * case['block']
    if record.get('processed_frames') != frames:
        raise ValueError('Native processed-frame count differs from workload')
    if version == 0:
        if value is not None:
            raise ValueError('Studio unexpectedly returned a rolling observer')
        return
    adapter.validate_observation(value, observer_version=version)
    snapshots = [value]
    if version == 3:
        nodes = [value['reference'], *value['lanes']]
        snapshots = [value['aggregate'], *[node['snapshot'] for node in nodes]]
        if any(node['guidance']['sampleRate'] != case['rate'] for node in nodes):
            raise ValueError('Guided readback sample rate differs from workload')
    for snapshot in snapshots:
        if snapshot['settings'] != variant['settings']:
            raise ValueError('Actual suspended rolling settings differ')
        if snapshot['observation']['samples'] != frames:
            raise ValueError('Rolling readback frame clock differs from workload')


def run(args):
    value, built = read_plan(args.plan)
    host = args.host if args.target == 'device' else None
    if args.target == 'device' and host != '192.168.1.20': raise ValueError('Only authorized MPC192.168.1.20')
    approval = authorize(args.authorization, args.plan, args.target, host)
    target = 'arm64' if args.target == 'device' else 'native'
    if target not in built['targets']: raise ValueError('Target not built')
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=False)
    report = {'schema': 'voxshift-rolling100-cpu-deadline-result-v1', 'status': 'running',
        'plan': str(args.plan.resolve()), 'plan_sha256': sha256(args.plan), 'authorization': approval,
        'target': args.target, 'host': host, 'device': {}, 'preflight': {}, 'comparisons': {},
        'scope': value['protocol']['objective'], 'all_audio_stays_on_execution_machine': True}
    save = lambda: write_json(output/'summary.json', report)
    artifacts = built['targets'][target]; remote = None; remote_dir = None
    adapter = module(Path(built['freeze']).parent/'comparison/realtime_native.py',
        'rolling100_cpu084_frozen_readback')
    local_paths = {name: v['path'] for name, v in artifacts['libraries'].items()}
    paths = {**local_paths, 'callback-probe': artifacts['runner']['path']}
    save()
    try:
        if args.target == 'device':
            report['sdk_import_preflight'] = sdk_import_preflight(Path(built['freeze']).parent); save()
            if report['sdk_import_preflight']['status'] != 'passed_import_only':
                raise ValueError('Frozen SDK import preflight failed before remote construction')
            # Reuse064's SDK-transport subclass; it strengthens host-key policy.
            functional = module(Path(built['freeze']).parent/'comparison/rolling100_arm_functional.py', 'rolling100_cpu070_ssh_policy')
            remote = functional.remote_class(Path(built['freeze']).parent)(host)
            def text(command):
                rc, stdout, stderr = remote.text(command, timeout=30)
                if rc: raise RuntimeError(json.dumps({'command': command, 'rc': rc, 'stderr': stderr}))
                return stdout
            for name, command in [('architecture', 'uname -m'), ('kernel', 'uname -r'), ('cpu', 'cat /proc/cpuinfo'),
                    ('load_before', 'cat /proc/loadavg'), ('activity_before', 'ps'),
                    ('cpu_policy_before', 'for p in /sys/devices/system/cpu/cpufreq/policy*; do cat "$p/related_cpus" "$p/scaling_governor" "$p/scaling_cur_freq"; done')]:
                report['device'][name] = text(command); save()
            if report['device']['architecture'].strip() != 'aarch64': raise ValueError('Expected actual ARM64 MPC')
            remote_dir = text('mktemp -d /tmp/voxshift-rolling100-070.XXXXXX').strip()
            if not remote_dir.startswith('/tmp/voxshift-rolling100-070.') or any(c.isspace() for c in remote_dir): raise ValueError('Bad owned directory')
            payload = io.BytesIO()
            with tarfile.open(fileobj=payload, mode='w') as archive:
                for name, path in paths.items(): archive.add(path, arcname=name)
            rc, _, stderr = remote.run('tar -xf - -C '+shlex.quote(remote_dir), stdin=payload.getvalue(), timeout=60)
            if rc: raise RuntimeError(stderr)
            text('chmod 755 '+shlex.join([remote_dir+'/'+n for n in paths]))
            transferred = text('sha256sum '+shlex.join([remote_dir+'/'+n for n in paths]))
            if {row.split()[-1].rsplit('/', 1)[-1]: row.split()[0] for row in transferred.splitlines()} != {n: sha256(p) for n, p in paths.items()}:
                raise ValueError('Transferred test binary hash differs')
            paths = {n: remote_dir+'/'+n for n in paths}
            report['device']['transferred_binary_hashes'] = transferred; save()
        else:
            report['device'] = {'platform': platform.platform(), 'machine': platform.machine(),
                'load_before': list(os.getloadavg()), 'cores': os.cpu_count()}; save()
        with audio_workspace() as scratch:
            def execute(variant, case, timed, tag):
                authorize(args.authorization, args.plan, args.target, host)
                expected = {'callback-probe': artifacts['runner']['sha256'], variant: artifacts['libraries'][variant]['sha256']}
                if remote:
                    checked = text('sha256sum '+shlex.join([paths[n] for n in expected]))
                    current = {line.split()[-1].rsplit('/', 1)[-1]: line.split()[0] for line in checked.splitlines()}
                else: current = {name: sha256(paths[name]) for name in expected}
                if current != expected: raise ValueError('Bound test binary changed before execution')
                prefix = (remote_dir+'/payload') if remote else str(Path(scratch)/'payload')
                command = [paths['callback-probe'], paths[variant], case['case'], str(case['rate']), str(case['block']),
                    str(case['warmup']), str(case['iterations']), str(int(timed)), prefix,
                    str(value['protocol']['variants'][variant]['expected_latency_samples']),
                    str(observer_version(value['protocol']['variants'][variant]))]
                if remote:
                    rc, stdout, stderr = remote.text(shlex.join(command), timeout=240)
                else:
                    done = subprocess.run(command, capture_output=True, text=True, timeout=240)
                    rc, stdout, stderr = done.returncode, done.stdout, done.stderr
                raw = {'argv': command, 'returncode': rc, 'stderr': stderr, 'stdout': stdout}
                write_json(output/(tag+'-execution.json'), raw)
                if rc: raise RuntimeError('Callback probe failed; original execution retained: '+tag)
                record = json.loads(stdout)
                if record['timed'] is not timed or record['rate'] != case['rate'] or record['block'] != case['block'] or record['iterations'] != case['iterations'] or record['warmup_iterations'] != case['warmup']:
                    raise ValueError('Executed workload differs')
                validate_run_observer(record, value['protocol']['variants'][variant], case, adapter)
                record['files'] = {}
                for kind, frames in [('input', record['source_template_frames']), ('output', record['processed_frames'])]:
                    path = prefix+'-'+kind+'.f32'
                    if remote:
                        actual = text('sha256sum '+shlex.quote(path)).split()[0]
                        size = int(text('wc -c < '+shlex.quote(path)).strip())
                    else: actual, size = sha256(path), Path(path).stat().st_size
                    if size != frames*2*4: raise ValueError('Incomplete synthetic payload')
                    record['files'][kind] = {'sha256': actual, 'bytes': size, 'layout': 'little-endian planarfloat32; all left then all right'}
                write_json(output/(tag+'.json'), record)
                return record
            for case in value['cases']:
                report['preflight'][case['id']] = {}
                for variant in value['protocol']['variants']:
                    sample = execute(variant, case, False, case['id']+'-'+variant+'-preflight')
                    if any(row[0] != 0 or row[1] != 0 for row in sample['callbacks']): raise ValueError('Preflight unexpectedly timed')
                    report['preflight'][case['id']][variant] = {k: sample[k] for k in ('files', 'observer', 'audio_parameters_normalized', 'reported_latency_samples', 'peak', 'energy')}; save()
                inputs = [s['files']['input'] for s in report['preflight'][case['id']].values()]
                if any(s != inputs[0] for s in inputs): raise ValueError('Compared variants saw different synthetic input')
                for comparison, labels in value['comparisons'].items():
                    pairs = []; key = case['id']+'-'+comparison
                    for index, order in enumerate(value['orders']):
                        pair = {'order': order, 'callback_summary': {}}
                        for label in order:
                            variant = labels[label]; tag = f'{key}-pair{index}-{label}'
                            sample = execute(variant, case, True, tag)
                            own = {k: sample[k] for k in ('files', 'observer', 'audio_parameters_normalized', 'reported_latency_samples', 'peak', 'energy')}
                            if own != report['preflight'][case['id']][variant]: raise ValueError('Timed execution differs from its own unfitted complete preflight output/state')
                            summary = describe(sample, case); pair['callback_summary'][label] = summary
                            pair[label] = {'wall_seconds': sum(r[0] for r in sample['callbacks']),
                                'cpu_seconds': sum(r[1] for r in sample['callbacks']), 'iterations': case['iterations'],
                                'warmup_iterations': case['warmup'], 'raw_record': tag+'.json', 'output_sha256': sample['files']['output']['sha256']}
                        pairs.append(pair); report['comparisons'][key] = summarize_pairs(pairs); save()
        read_plan(args.plan)
        if remote:
            report['device']['load_after'] = text('cat /proc/loadavg')
            report['device']['activity_after'] = text('ps')
            # Exact owned payloads/binaries only. No remote audio is downloaded.
            text('rm -f '+shlex.join([remote_dir+'/'+n for n in paths]+[remote_dir+'/payload-input.f32', remote_dir+'/payload-output.f32']))
            text('rmdir '+shlex.quote(remote_dir)); report['temporary_cleanup'] = 'owned test binaries and synthetic payloads removed'
        else: report['device']['load_after'] = list(os.getloadavg())
        report['status'] = 'completed_descriptive_callback_measurement'; save()
    except Exception as error:
        report.update(status='failed_retained', error=repr(error), remote_failure_directory=remote_dir); save(); raise
    finally:
        if remote: remote.close()
    print(output/'summary.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__); sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('prepare'); p.add_argument('--variants', type=Path, required=True); p.add_argument('--functional-signal', type=Path, required=True); p.add_argument('--output', type=Path, required=True); p.set_defaults(func=prepare)
    p = sub.add_parser('build'); p.add_argument('--freeze', type=Path, required=True); p.add_argument('--output', type=Path, required=True); p.add_argument('--zig', type=Path, required=True); p.add_argument('--targets', default='native,arm64'); p.set_defaults(func=build)
    p = sub.add_parser('reuse-build'); p.add_argument('--freeze', type=Path, required=True); p.add_argument('--parent-build', type=Path, required=True); p.add_argument('--parent-driver', type=Path, required=True); p.add_argument('--output', type=Path, required=True); p.set_defaults(func=reuse_build)
    p = sub.add_parser('preflight'); p.add_argument('--freeze', type=Path, required=True); p.add_argument('--output', type=Path, required=True); p.set_defaults(func=preflight)
    p = sub.add_parser('plan'); p.add_argument('--build', type=Path, required=True); p.add_argument('--output', type=Path, required=True); p.add_argument('--pairs', type=int, default=6); p.add_argument('--case-id', action='append'); p.set_defaults(func=plan)
    p = sub.add_parser('run'); p.add_argument('--plan', type=Path, required=True); p.add_argument('--authorization', type=Path, required=True); p.add_argument('--output', type=Path, required=True); p.add_argument('--target', choices=('native', 'device'), required=True); p.add_argument('--host'); p.set_defaults(func=run)
    args = parser.parse_args(); args.func(args)


if __name__ == '__main__': main()
