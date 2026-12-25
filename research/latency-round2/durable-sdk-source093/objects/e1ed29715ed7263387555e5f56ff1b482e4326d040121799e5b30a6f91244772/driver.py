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

ROOT = Path('/private/tmp/voxshift-latency-round2')
PIN = '2eee12f04f6883c447615d6c4f16ecaf4d028ac7'
WORKLOAD079 = json.loads((Path(__file__).parent/'workload079-prospective.json').read_text())
CASES = tuple(c['case'] for c in WORKLOAD079['cases'])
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
    return [dict(c) for c in WORKLOAD079['cases']]


def prepare(args):
    package(); output = args.output.resolve(); output.mkdir(parents=True, exist_ok=False)
    spec = json.loads(args.variants.read_text())
    if not isinstance(spec, list) or len(spec) != 4:
        raise ValueError('Declare exactly four explicit rolling source snapshots')
    names = [v.get('id') for v in spec]
    if any(not isinstance(n, str) or not n or n == 'callback-probe' or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in n) for n in names) or len(set(names)) != len(names):
        raise ValueError('Unique lowercase ASCII/digit/dash variant IDs required')
    if any(v.get('kind') != 'rolling' for v in spec):
        raise ValueError('All four source variants must be rolling')
    for name in ('realtime_native.py', 'parameter100_native.py', 'pitch_guard_vocals.py', 'rolling100_arm_functional.py'):
        destination = output/'comparison'/name; destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/'comparison'/name, destination)
    generator_pin_changes=[]
    for copied in (output/'comparison').glob('*.py'):
        import re
        old=copied.read_text()
        new,n=re.subn(r"(?m)^(CURRENT_RUNTIME_PIN|PIN) = '[0-9a-f]{40}'$", lambda m:m.group(1)+" = '"+PIN+"'", old)
        if n:
            copied.write_text(new)
            generator_pin_changes.append(dict(file=str(copied),before=__import__('hashlib').sha256(old.encode()).hexdigest(),after=sha256(copied),replacements=n))
    write_json(output/'generator-pin-changes.json',generator_pin_changes)
    sdk = output/'sdk'; shutil.copytree(ROOT/'framework', sdk/'framework')
    functional = module(output/'comparison/rolling100_arm_functional.py', 'rolling100_cpu075_snapshot_policy')
    for name in (*functional.SDK_PYTHON_FILES, 'exports.map'):
        destination = sdk/'scripts'/name; destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/'scripts'/name, destination)
    shutil.copytree(ROOT/'scripts/host-sim', sdk/'scripts/host-sim')
    # Worker014 only: reviewed temporary SDK snapshot delta, common to every
    # variant.  Installed SDK/package and maintained source remain untouched.
    private_patch = ROOT/'research/rolling-runtime-prototypes/sdk-include-order.patch'
    shutil.copyfile(private_patch, output/'sdk-include-order.patch')
    sdk_before = sha256(sdk/'scripts/build.py')
    patch_argv = ['patch', '-p1', '--input', str(output/'sdk-include-order.patch')]
    checked = subprocess.run([*patch_argv, '--dry-run'], cwd=sdk, capture_output=True, text=True)
    checked.check_returncode()
    applied = subprocess.run(patch_argv, cwd=sdk, capture_output=True, text=True)
    applied.check_returncode()
    write_json(output/'sdk-include-order-provenance.json', {
        'scope': 'Temporary frozen SDK snapshot only; identical for all variants',
        'source': str(private_patch), 'patch_sha256': sha256(private_patch),
        'builder_before_sha256': sdk_before, 'builder_after_sha256': sha256(sdk/'scripts/build.py'),
        'dry_run': {'argv': [*patch_argv, '--dry-run'], 'returncode': checked.returncode,
                    'stdout': checked.stdout, 'stderr': checked.stderr},
        'apply': {'argv': patch_argv, 'returncode': applied.returncode,
                  'stdout': applied.stdout, 'stderr': applied.stderr}})
    shutil.copyfile(ROOT.parent/'voxshift-throughput100/policy-v1.json', output/'campaign-policy-v1.json')
    shutil.copyfile(ROOT.parent/'voxshift-throughput100/cohort-v1.json', output/'campaign-cohort-v1.json')
    shutil.copyfile(ROOT/'VERSION', sdk/'VERSION')
    # Research observer visibility only; no production SDK/library is edited.
    # Wildcards intentionally permit Studio to have no observer and preserve
    # both explicit research contracts. Unmatched exact symbols make LLD
    # reject/retry a different link recipe.
    (sdk/'scripts/exports.map').write_text('{ global: VSTPluginMain; local: *; };\n')
    shutil.copyfile(Path(__file__).parent/'source/probe-root092.cpp', output/'probe.cpp')
    shutil.copyfile(Path(__file__).parent/'source/rolling100_workload079.hpp', output/'rolling100_workload079.hpp')
    shutil.copyfile(Path(__file__).parent/'workload079-prospective.json', output/'workload079-prospective.json')
    shutil.copyfile(args.functional_signal, output/'functional-signal.cpp')
    shutil.copyfile(args.variants, output/'variants-input.json')
    shutil.copyfile(Path(__file__).parent/'comparison-spec.json', output/'comparison-spec.json')
    shutil.copyfile(Path(__file__).parent/'quality_gate_root092.py', output/'quality_gate_root092.py')
    adapter = module(output/'comparison/realtime_native.py', 'rolling100_cpu070_native')
    variants = {}
    for item in spec:
        name = item['id']; source = Path(item['source']).resolve(strict=True)
        shared=output/item['declared_research']['shared_include_layout']
        shutil.copytree(item['declared_research']['shared_include_source'],shared)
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
        export_symbols=['VSTPluginMain'] + (['voxshift_realtime_observer_v2'] if item['kind']=='rolling' else [])
        (project/'exports.map').write_text('{ global: '+'; '.join(export_symbols)+'; local: *; };\n')
        (project/'exports-macos.txt').write_text(''.join('_'+symbol+'\n' for symbol in export_symbols))
        variants[name] = {'kind': item['kind'], 'parent_source': str(source),
            'parent_source_sha256': bundle_hashes(source),
            'settings': settings, 'expected_latency_samples': 2048 if item['kind'] == 'studio' else 0,
            'declared_research': item.get('declared_research', {}),
            'observer_version': 0 if item['kind'] == 'studio' else 2,
            'channel_policy': None if item['kind'] == 'studio' else channel_policy}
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
        'state': 'Fresh plugin process per sample. SDK load/program/control/prepare, warmup one0.7s input cycle rounded upward; no reset between warmup and measurement. Requested48k/128harmonic110 has263warmup and2048measured callbacks; other declared cases retain original driver counts. Whole warmup and measured outputs retained for hashes.',
        'worker079_workloads': WORKLOAD079,
        'worker076_scope': 'Integer1 vs cached0, same frozen073/064geometry; BOTH65/110Hz44100/128242warmup2048timed6AB/BApairs; strict complete cross/own preflight, all preflights before timing.',
        'worker076_admission': {'independent_quality_gate': 'External component evidence only; root must separately qualify each source-bound SDK/core and sound/CPU scope', 'sdk_backend_counters': 'Observer2 does not export backend/certification/precision counters; compile evidence only'},
        'storage': 'All source, planar input/output and callback records preallocated and value-initialized before warmup. Direct callback output writes into preallocated final arrays. No adapter allocation/copy/hash/JSON/IO in clocks. This is not an allocation audit of plugin internals.',
        'timing': 'For each callback existing DSP Lab measure_batch(callback,0,1), steady_clock wall and process CPU clock. Timer/call/fence overhead included with no subtraction. Pointer preparation, events, g.samplePos, CPU lookup outside clocks. Raw callback rows retained; setup/warmup/IO/teardown excluded. Per-block process CPU clock includes surrounding wall-clock calls and may resolve0.',
        'statistics': 'NumPy percentile method=linear p50/p95/p99/max for every raw wall/CPU value. No filtering, trimming, fitted correction, retry, normalization beyond seconds/explicit block or deadline. Deadline=actual block/Fs; report observed wall exceedances and maximum fraction. Descriptive single-study values, no worst-case guarantee.',
        'pairing': 'DSP Lab AB/BA alternating orders, six pairs unless explicit plan declares another positive even count; serial fresh-process runs. Full per-run arrays plus shared paired batch summary. Each timed complete output hash and terminal controls/observer must equal its own untimed preflight; CROSS full output and parsed/serialized observer equality REQUIRED before ANY timing; every timed output/state exact own preflight.',
        'host': 'Unchanged SDK host/loading/lifecycle. SDK prepare advertises max(128,actual block);32/64 are actual smaller variable-size callbacks, not a claim the MPC offers those hardware buffer settings. Studio selects confirmed FixedStudio2048; rolling omits legacy VxLt extension and reports0.',
        'device': 'Only192.168.1.20 via SDK Remote with existing known host key. Temporary synthetic test executables/libraries only, never installation. Generate synthetic input on device. Hash files on device and return scalar JSON/timings only; no audio over network. Inherit priority/affinity/governor unchanged; record core IDs, app/load/CPU metadata. No app/service/project changes.',
        'authorization': 'Separate root-issued unexpired JSON must bind exact plan hash, target, host and quiet window. Preparation/build/plan never starts timing. Shared defaults, main, plugin installs and private recordings remain outside scope.',
        'limits': ['Callback budget observations do not prove hardware monitoring latency, transformed response or quality.',
                   'Standalone SDK host is an actual plugin callback but is not the MPC application/audio-device scheduler.',
                   'No real/private vocal timing is enabled in this device-safe protocol; synthetic AM/note changes are labeled synthetic.',
                   'Process CPU clock may include any plugin-owned background work; wall time includes preemption. Scheduler migration/CPU class recorded without modifying affinity.',
                   'Research exports add suspended observer visibility; all processing arithmetic uses unchanged SDK-O2 release flags.']}
    protocol['parent_worker076_scope'] = protocol.pop('worker076_scope')
    protocol['parent_worker076_admission'] = protocol.pop('worker076_admission')
    protocol['worker079_scope'] = 'NEW61case44100/128workloadfixture/control extension; no historical plan or quality evidence changed'
    protocol['signal'] = WORKLOAD079['fixtures']
    protocol['composition'] = WORKLOAD079['coverage_rationale']
    protocol['controls'] = 'Original10 fixtures preserve literal controls; new static controls and individual native event gestures are declared in worker079_workloads; all13 accepted Float bits and native state bytes retained'
    protocol['state'] = 'Fresh process perrun,242warmup+2048measured callbacks. Ordinary template .7s padded; restart template2.8s padded, so its242warmup is deliberately not a fulltemplate. All warmup/tails/transitions retained; no reset betweenwarmup andmeasurement.'
    protocol['pairing'] += ' Worker079 full identity also includes host_notifications and workload079 metadata; all61 cases required,6pairs. Strict maxwall<128/44100, >=deadline rowsfail;mean2ms/p992.4ms separate goals.'
    if any(v.get('channel_policy') == 'guided' for v in variants.values()):
        protocol['guided_observer'] = ('Explicit observer3 preserves the full aggregate, FFT-free reference and both render-lane snapshots/settings/guidance/capture clocks. No left-only projection substitutes for the composition. Full snapshots remain in every raw run and exact own-preflight comparison.')
    protocol['worker014_campaign_policy'] = {
        'policy_sha256': sha256(output/'campaign-policy-v1.json'),
        'cohort_sha256': sha256(output/'campaign-cohort-v1.json'),
        'scope': 'Unchanged NEW campaign numerical policy/cohort; quality qualification is separate from exact same-variant timed/preflight identity'}
    protocol['worker082_synthetic_transport']=json.loads((output/'comparison-spec.json').read_text())['synthetic_transport']
    protocol['pairing']='All case/variant untimed preflights and actualARM cross-quality scalar/local broad-band gates precede ANYtiming. Complete own full input/output hash, parsedANDserialized observer, controls, state and telemetry exact everytimedrun. PublicA/B cross is bounded, notbitexact.'
    protocol['device']='Only root authorized MPC192.168.1.20 via frozenSDK transport; ONLY generated synthetic float32 probe input/output in driver-owned randomdir may transferMac for frozen unfittedmetrics, insideaudio_workspace then deleted. Source-only expectedinputhash+binary+fixture checks required. No private audio, install/restart/priority/affinity/governor changes.'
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
        'root_revision': '45f15faaa168fc026977cfe53abc034d1105ed61'}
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





def worker076_compile_evidence(report, save, root, dest, name, target, argv):
    import re
    source=root/'projects'/name/'src/VoxShift.cpp'
    declared=next(v['declared_research']for v in json.loads((root/'variants-input.json').read_text())if v['id']==name)
    dep=dest/(name+'.d');paths=shlex.split(dep.read_text().replace('\\\n',' '))[1:]
    headers={str(Path(p).resolve()):sha256(p)for p in paths if Path(p).is_file()and Path(p).suffix in('.h','.hpp','.cpp')}
    all_dependencies={str(Path(p).resolve()):sha256(p) for p in paths if Path(p).is_file()}
    if target=='native':
        metadata=Path('/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/SDKSettings.json')
        all_dependencies[str(metadata)]=sha256(metadata)
    missing_dependencies=[str(p) for p in paths if not Path(p).is_file()]
    if missing_dependencies: raise ValueError('Missing actual compiler dependencies: '+repr(missing_dependencies))
    origins={}
    for path,digest in headers.items():
        p=Path(path)
        if 'dsp_lab'in p.parts:
            expected=root/declared['shared_include_layout']/'dsp_lab'/p.name
            if str(expected)!=path or declared['overlay_sha256'].get(p.name)!=digest:raise ValueError('Wrong materialized shared header: '+path)
            origins[p.name]=dict(path=path,sha256=digest,overlay=True)
        elif p.name in declared['plugin_headers_sha256']:
            if p!=source.parent/p.name or digest!=declared['plugin_headers_sha256'][p.name]:raise ValueError('Wrong plugin header: '+path)
    if name!='studio':
        for header in('runtime_pitch.hpp','runtime_delay.hpp','runtime_resampling.hpp','runtime_fft.hpp'):
            if header not in origins:raise ValueError('Missing required rolling header '+header)
        for header in('runtime_pitch_neumaier.hpp','runtime_resampling_float.hpp','runtime_resampling_coordinates.hpp','runtime_cached_chebyshev_history.hpp','runtime_certified_history.hpp'):
            if header not in origins:raise ValueError('Missing public selected header '+header)
        if headers.get(str(source.parent/'LowLatencyVoiceEngine.h'))!=declared['plugin_header_sha256']:raise ValueError('Public engine bypassed')
        if any('prototype' in p.lower() or '/064/' in p or '/075/' in p or '/077/' in p for p in headers):raise ValueError('Private prototype dependency in public candidate')
    common=[];skip=False
    for arg in argv:
        if skip:skip=False;continue
        if arg in('-o','-MF'):skip=True;continue
        if arg in('-shared','-dynamiclib','-MD')or arg.startswith('-Wl,'):continue
        common.append(arg)
    macro_argv=[*common,'-E','-dM'];p=subprocess.run(macro_argv,capture_output=True,text=True,timeout=240)
    macro_path=dest/(name+'-macros.txt');macro_path.write_text(p.stdout)
    report['commands'].append(dict(kind='macros',target=target,variant=name,argv=macro_argv,returncode=p.returncode,stderr=p.stderr,stdout_path=str(macro_path),stdout_sha256=sha256(macro_path)));save();p.check_returncode()
    definitions=dict(re.findall(r'^#define (DSP_LAB_[A-Z_]+|VOXSHIFT_STUDIO_RENDERER|VOXSHIFT_GUIDED_STEREO_RENDERER|VOXSHIFT_RUNTIME_PROFILE|VOXSHIFT_RESEARCH_[A-Z0-9_]+) (.+)$',p.stdout,re.M))
    for k,v in declared['defines_at_start_of_single_wrapper_tu'].items():
        if definitions.get(k)!=str(v):raise ValueError('Wrong selector '+k)
    allowed_research={'#define VOXSHIFT_RESEARCH_PAIRED_REAL_FFT 1'} if declared.get('paired_real_fft') else set()
    if declared.get('cached_read_session'):allowed_research.add('#define VOXSHIFT_RESEARCH_CACHED_READ_SESSION 1')
    if declared.get('certified_periodic'):allowed_research.add('#define VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC 1')
    for selector, allowed in (('VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC', (0,)), ('VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS', (0,)), ('VOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY', (0,)), ('VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR', (0,)), ('VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS', (0,1)), ('VOXSHIFT_RESEARCH_PAIRED_CACHE_EVALUATION', (0,1)), ('VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION', (0,1,2)), ('VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY', (0,1)), ('VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS', (0,1)), ('VOXSHIFT_RESEARCH_PITCH_BACKEND', (0,1,2)), ('VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE', (0,1)), ('VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE', (0,1)), ('VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE', (0,1)), ('VOXSHIFT_RESEARCH_SKIP_NON_R4_METADATA', (0,1)), ('VOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE', (0,1))):
        selected = declared['defines_at_start_of_single_wrapper_tu'].get(selector)
        if selected not in allowed: raise ValueError('Root096 selector outside prospective build modes: '+selector)
        allowed_research.add('#define '+selector+' '+str(selected))
    if 'VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT' in declared['defines_at_start_of_single_wrapper_tu']:
        if declared['defines_at_start_of_single_wrapper_tu']['VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT']!=0:raise ValueError('092 requires binary product disabled')
        allowed_research.add('#define VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT 0')
    forbidden=[line for line in p.stdout.splitlines() if line.startswith('#define SIGNALSMITH_USE_') or (line.startswith('#define VOXSHIFT_RESEARCH_') and line not in allowed_research) or line.startswith('#define __FAST_MATH__') or (line.startswith('#define DSP_LAB_') and 'PROTOTYPE' in line)]
    if declared['defines_at_start_of_single_wrapper_tu'].get('VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION',0):
        if not {'runtime_cached_power9_history.hpp','runtime_power9_fir.hpp'}.issubset(origins):raise ValueError('Missing actual shared power owner/kernel')
    if declared.get('paired_real_fft') and 'runtime_paired_real_fft.hpp' not in origins:raise ValueError('Missing actual shared paired FFT helper')
    if declared.get('certified_periodic') and 'runtime_certified_periodic.hpp' not in origins:raise ValueError('Missing actual producer-certified periodic owner')
    if forbidden: raise ValueError('Nonportable Signalsmith backend macro: '+repr(forbidden))
    if declared.get('external_include_parent'):
        dependency=Path(declared['external_include_parent'])/'signalsmith-linear/fft.h'
        if headers.get(str(dependency))!='fb55f69ac14cdbac66b9c76053069ff63bc36d18af20d8c028b9acc0aad6516a': raise ValueError('Wrong Signalsmith source/include')
    evidence=dict(actual_dependency_files_sha256=all_dependencies,actual_dependency_scope='All existing files listed by actual -MD receipt, including extensionless system headers and SDKSettings.json; does not claim compiler binary/runtime hermeticity or files not emitted by compiler',dependencies=str(dep),dependencies_sha256=sha256(dep),header_sha256=headers,selected_shared_headers=origins,
      macros=definitions,macro_dump=str(macro_path),macro_dump_sha256=sha256(macro_path),wrapper_sha256=sha256(source),translation_units=[str(source)],
      same_tu_policy='Frozen explicit prefix before actual SDK wrapper and suspended observer2; single VoxShift.cpp TU',
      production_optimization='-O2',fp_policy='Actual SDK production flags/contraction/denormal defaults unchanged',
      backend_observability='Observer2 does not expose backend/certification/precision counters. Source/macro/assembly prove selected compilation only.')
    assembly=dest/(name+'.s');a=[*common,'-S','-o',str(assembly)];p=subprocess.run(a,capture_output=True,text=True,timeout=240)
    report['commands'].append(dict(kind='assembly',target=target,variant=name,argv=a,returncode=p.returncode,stdout=p.stdout,stderr=p.stderr));save();p.check_returncode()
    text=assembly.read_bytes().decode('latin1');files={m.group(1):str(Path(m.group(2))/m.group(3))for m in re.finditer(r'^\s*\.file\s+(\d+)\s+"([^"]+)"\s+"([^"]+)"',text,re.M)}
    ops=('fadd','fsub','fmul','fmla','faddp');counts={};snippets=[]
    def pattern(op,lane):return r'\b'+op+r'(?:\.'+lane+r'\s+[vd][0-9]+|\s+[^\n]*\bv[0-9]+\.'+lane+r')'
    for header,origin in origins.items():
        indexes=[i for i,p in files.items()if p==origin['path']];n={lane:{op:0 for op in ops}for lane in('2d','4s')};current=None;line_number=None
        for line in text.splitlines():
            loc=re.match(r'^\s*\.loc\s+(\d+)\s+(\d+)',line)
            if loc:current,line_number=loc.groups()
            if current in indexes:
                for lane in n:
                    for op in ops:
                        if re.search(pattern(op,lane),line):
                            n[lane][op]+=1
                            if len(snippets)<240:snippets.append('// '+origin['path']+':'+str(line_number)+'\n'+line)
        counts[header]=dict(file_table={i:files[i]for i in indexes},packed_instruction_counts=n)
    if target=='arm64':
        if any(counts['runtime_pitch_neumaier.hpp']['packed_instruction_counts']['2d'][op]==0 for op in('fadd','fsub','fmul')):raise ValueError('Missing public pitch SIMD origin')
        lane='2d' if declared['profile']==3 else '4s'
        if counts['runtime_cached_chebyshev_history.hpp']['packed_instruction_counts'][lane]['fmla']==0:raise ValueError('Missing selected public cache SIMD origin')
    excerpt=dest/(name+'-header-origin.txt');excerpt.write_text('\n'.join(snippets)+'\n')
    evidence['assembly']=dict(path=str(assembly),sha256=sha256(assembly),origin_excerpt=str(excerpt),origin_excerpt_sha256=sha256(excerpt),per_header=counts,
      origin='Actual generated wrapper with actual SDK production flags; compiler action changed only to -S',limit='Instruction/origin proof only, no execution/speed claim; Apple production assembly has no .loc attribution',parsing_encoding='latin1; raw SHA authoritative')
    report.setdefault('compile_evidence',{}).setdefault(target,{})[name]=evidence;save()


def build(args):
    frozen, protocol = verify_freeze(args.freeze)
    root = args.freeze.parent; out = args.output.resolve(); out.mkdir(parents=True, exist_ok=False)
    functional = module(root/'comparison/rolling100_arm_functional.py', 'rolling100_cpu075_build_policy')
    sdk = functional.sdk_module(root)
    os.environ['ZIG_GLOBAL_CACHE_DIR'] = str(out.parent/'zig-cache/global'); os.environ['ZIG_LOCAL_CACHE_DIR'] = str(out.parent/'zig-cache/local')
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
    sdk_run = sdk.run
    def recorded_sdk_run(argv, *positional, **keywords):
        result = sdk_run(argv, *positional, **keywords)
        report.setdefault('sdk_subprocess_attempts', []).append({'argv': list(map(str, argv)), 'returncode': result[0], 'output': result[1]})
        save(); return result
    sdk.run = recorded_sdk_run
    for target in args.targets.split(','):
        if target not in ('native', 'arm64'): raise ValueError('Only native/arm64 supported')
        dest = out/target; dest.mkdir(); libraries = {}
        for name in protocol['variants']:
            namespace = SimpleNamespace(toolchain='zig' if target == 'arm64' else 'gcc', zig=str(args.zig),
                native_toolchain='system', debug=False, define=[], mac_sign='auto', win_sign='auto')
            project = root/'projects'/name
            builder = sdk.Builder(namespace, str(project), json.loads((project/'plugin.json').read_text()))
            if builder.sources != [str(project/'src/VoxShift.cpp')]:
                raise ValueError('Worker076 requires exactly one complete wrapper/observer translation unit')
            sdk.EXPORTS_MAP=str(project/'exports.map')
            builder.version_script_ok=True
            original = builder.compile
            actual_argv = []
            def recorded(label, argv, output, *rest, **kwargs):
                declaration=protocol['variants'][name]['declared_research']
                shared=root/declaration['shared_include_layout']
                installed='-I'+str(get_include())
                argv=list(argv);argv.insert(argv.index(installed),'-I'+str(shared))
                external=declaration.get('external_include_parent')
                if external:
                    if target not in ('native','arm64') or builder.docker is not None: raise ValueError('This plan supports local system/Zig compilers only; no implicit container mount')
                    argv=[*argv,'-I'+external]
                if target=='native' and platform.system()=='Darwin':
                    argv=[*argv,'-Wl,-exported_symbols_list,'+str(project/'exports-macos.txt')]
                argv = [*argv, '-Xclang', '-tune-cpu', '-Xclang', 'cortex-a76', '-MD', '-MF', str(dest/(name+'.d'))]
                actual_argv[:] = argv
                record = {'kind': 'plugin', 'target': target, 'variant': name, 'argv': list(map(str, argv))}
                report['commands'].append(record); save()
                try:
                    result = original(label, argv, output, *rest, **kwargs)
                    record['status'] = 'compiled'
                    return result
                except Exception as error:
                    record.update(status='failed', error=type(error).__name__+': '+str(error))
                    report['status'] = 'failed_plugin_compile'; raise
                finally: save()
            builder.compile = recorded
            library = dest/(name+('.dylib' if target == 'native' and platform.system() == 'Darwin' else '.so'))
            if target == 'native':
                if not builder.build_native(str(library)): raise RuntimeError('No native compiler')
            else:
                builder.build_arm('arm64', str(library))
                if not builder.version_script_ok:
                    report['status'] = 'failed_unexpected_link_recipe_retry'; save()
                    raise RuntimeError('SDK link retry changed recipe; retain failure and prepare a fresh reviewed export map')
            try:
                worker076_compile_evidence(report, save, root, dest, name, target, actual_argv)
            except Exception as error:
                report.update(status='failed_compile_evidence', error=type(error).__name__+': '+str(error)); save(); raise
            libraries[name] = {'path': str(library), 'sha256': sha256(library),
                'file': subprocess.check_output(['file', str(library)], text=True).strip()}
        compiler = sdk.find_system_cxx() if target == 'native' else [*zig, 'c++']
        flags = [v for v in sdk.COMMON_FLAGS if v != '-shared']+['-O2']
        if target == 'arm64': flags += ['-target', sdk.ARM_TARGETS['arm64'][0], '-mcpu='+sdk.ARM_TARGETS['arm64'][1]]
        runner = dest/'callback-probe'
        argv = [*compiler, *flags, '-I'+str(root), '-I'+str(root/'parents'/next(iter(protocol['variants']))/'plugins/VoxShift/src'),
                '-I'+str(get_include()), str(root/'probe.cpp'), '-o', str(runner)]
        if target == 'arm64': argv += ['-ldl', '-pthread']
        argv += ['-MD','-MF',str(dest/'callback-probe.d')]
        result = subprocess.run(argv, capture_output=True, text=True, timeout=240)
        report['commands'].append({'kind': 'probe', 'target': target, 'argv': argv, 'returncode': result.returncode,
                                   'stdout': result.stdout, 'stderr': result.stderr}); save()
        if result.returncode:
            report['status'] = 'failed_probe_compile'; save()
        result.check_returncode()
        runner_dep=dest/'callback-probe.d'
        runner_paths=shlex.split(runner_dep.read_text().replace('\\\n',' '))[1:]
        runner_files={str(Path(path).resolve()):sha256(path) for path in runner_paths}
        if target=='native':
            metadata=Path('/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/SDKSettings.json')
            runner_files[str(metadata)]=sha256(metadata)
        report.setdefault('runner_compile_evidence',{})[target]=dict(dependencies=str(runner_dep),dependencies_sha256=sha256(runner_dep),actual_dependency_files_sha256=runner_files)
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
    for evidence in report.get('runner_compile_evidence',{}).values():
        if sha256(evidence['dependencies'])!=evidence['dependencies_sha256']: raise ValueError('Runner receipt changed')
        for dependency,digest in evidence['actual_dependency_files_sha256'].items():
            if sha256(dependency)!=digest:raise ValueError('Runner dependency changed: '+dependency)
    for target_evidence in report.get('compile_evidence', {}).values():
        for evidence in target_evidence.values():
            for dependency,digest in evidence.get('actual_dependency_files_sha256',{}).items():
                if sha256(dependency) != digest: raise ValueError('Actual compiler dependency changed: '+dependency)
            for key in ('dependencies', 'macro_dump'):
                if sha256(evidence[key]) != evidence[key+'_sha256']:
                    raise ValueError('Compile evidence changed: '+key)
            if 'assembly' in evidence and sha256(evidence['assembly']['path']) != evidence['assembly']['sha256']:
                raise ValueError('Compile assembly evidence changed')
            if 'assembly' in evidence and sha256(evidence['assembly']['origin_excerpt']) != evidence['assembly']['origin_excerpt_sha256']:
                raise ValueError('Compile assembly source-origin excerpt changed')
            if 'unpatched_order_diagnostic' in evidence:
                diagnostic = evidence['unpatched_order_diagnostic']
                if sha256(diagnostic['dependencies']) != diagnostic['dependencies_sha256']:
                    raise ValueError('Include precedence evidence changed')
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



def final_quality_bindings(root):
    raise ValueError('Round2 BUILD-ONLY bundle:022 quality, actual SDK/core source and OWN/CROSS audits must bind before planning/timing')
    spec=json.loads((root/'comparison-spec.json').read_text());required=spec['required_external_quality'];result={}
    for key in('baseline_quality_ready','baseline_implementation','baseline_build','candidate_implementation','candidate_build','candidate_core_ready','candidate_sdk_source','candidate_layout','candidate_quality_build'):
        item=required[key]
        if sha256(item['path'])!=item['sha256']:raise ValueError('Final certified-periodic source/core binding changed: '+key)
        result[key]=item
    build=json.loads(Path(required['candidate_build']['path']).read_text())
    if build['source_manifest']!=required['candidate_implementation']:raise ValueError('Final certified-periodic build/source differs')
    path=Path(required['candidate_quality_ready_path']);ready=json.loads(path.read_text())
    if ready.get('schema')!='worker092-certified-periodic-quality-ready-v1' or ready.get('all_frozen_gates_pass') is not True:raise ValueError('Final092 quality not ready/pass')
    if ready.get('implementation')!=required['candidate_implementation'] or ready.get('build')!=required['candidate_build']:raise ValueError('Final092 quality binds different source/build')
    if ready.get('quality_build')!=required['candidate_quality_build']:raise ValueError('Final092 additive quality build differs')
    quality_build=json.loads(Path(required['candidate_quality_build']['path']).read_text())
    if quality_build['source_manifest']!=required['candidate_implementation']:raise ValueError('Final092 quality build source differs')
    if [(b['name'],b['binary_sha256'],b['argv'])for b in quality_build['builds']]!=[(b['name'],b['binary_sha256'],b['argv'])for b in build['builds']]:raise ValueError('Final092 quality/core binaries differ')
    result['candidate_quality_ready']={'path':str(path),'sha256':sha256(path)}
    path=Path(required['candidate_aggregate_path']);aggregate=json.loads(path.read_text())
    if not all(aggregate.get(k) is True for k in('scalar_pass','spectral_pass','strict_pass')):raise ValueError('Final092 aggregate not pass')
    result['candidate_aggregate']={'path':str(path),'sha256':sha256(path)};reports=[]
    for declaration in required['reports']:
        path=Path(declaration['path']);report=json.loads(path.read_text())
        if report.get('complete') is not True or report.get('pass') is not True:raise ValueError('Final092 report incomplete/failed: '+str(path))
        if 'cases' in declaration and len(report['cases'])!=declaration['cases']:raise ValueError('Final092 case count differs')
        if 'modes' in declaration and len(report['commands'])!=declaration['modes']:raise ValueError('Final092 kernel mode count differs')
        reports.append({'path':str(path),'sha256':sha256(path)})
    result['reports']=reports
    return result

def plan(args):
    built, protocol = verify_build(args.build)
    cases = protocol['cases']
    if args.case_id:
        if len(set(args.case_id)) != len(args.case_id): raise ValueError('Duplicate selected case ID')
        selected = set(args.case_id); cases = [c for c in cases if c['id'] in selected]
        if len(cases) != len(selected): raise ValueError('Unknown/duplicate selected case ID')
    if args.pairs < 2 or args.pairs % 2: raise ValueError('Use a positive even pair count>=2')
    comparison_path = Path(__file__).parent/'comparison-spec.json'
    comparison_spec = json.loads(comparison_path.read_text())
    comparisons = comparison_spec['comparisons']
    for labels in comparisons.values():
        if set(labels) != {'reference','candidate'} or any(n not in protocol['variants'] for n in labels.values()) or labels['reference'] == labels['candidate']: raise ValueError('Invalid explicit comparison')
    value = {'schema': 'voxshift-rolling100-cpu-deadline-plan-v1', 'status': 'ready_awaiting_root_quiet_window',
        'build': str(args.build.resolve()), 'build_sha256': sha256(args.build),
        'cases': cases, 'pairs': args.pairs, 'orders': paired_order(args.pairs),
        'explicit_comparison_spec': {'path': str(comparison_path), 'sha256': sha256(comparison_path)},
        'comparisons': comparisons,
        'protocol': protocol, 'driver_sha256': sha256(__file__), 'timing_executed': False}
    value['final_quality_bindings']=final_quality_bindings(Path(built['freeze']).parent)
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
    binding = value['explicit_comparison_spec']
    comparison_path = Path(built['freeze']).parent/'comparison-spec.json'
    if binding != {'path': str(comparison_path), 'sha256': sha256(comparison_path)}: raise ValueError('Comparison binding differs')
    if value['comparisons'] != json.loads(comparison_path.read_text())['comparisons']: raise ValueError('Comparison plan differs')
    if any(value.get(key) != built[key] for key in ('sdk_python_dependencies', 'sdk_import_preflight_sha256')):
        raise ValueError('Plan SDK Python closure binding differs')
    if value.get('final_quality_bindings')!=final_quality_bindings(Path(built['freeze']).parent):raise ValueError('Final paired quality binding differs')
    declared=json.loads(comparison_path.read_text())
    groups=declared['prospective_case_groups']
    allowed=[[c for c in WORKLOAD079['cases'] if c['id'] in ids]for ids in groups.values()]
    if value['cases'] not in allowed or value['pairs'] != 6:
        raise ValueError('Worker088 requires one exact prospective61/primary/child cohort with sixpairs')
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
        summary[name+'_seconds']['mean'] = float(np.mean(rows[:, index]))
    summary['observed_wall_at_or_above_deadline'] = int(np.count_nonzero(rows[:, 0] >= deadline))
    summary['deadline_pass'] = bool(np.max(rows[:, 0]) < deadline)
    summary['headroom_mean_pass'] = bool(np.mean(rows[:, 0]) <= .002)
    summary['headroom_p99_pass'] = bool(np.percentile(rows[:, 0],99,method='linear') <= .0024)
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
    extra = record.get('workload079')
    if not isinstance(extra, dict) or extra.get('schema') != 'voxshift-throughput100-workload079-v1':
        raise ValueError('Missing versioned full workload/control metadata')
    trace = extra.get('control_trace')
    if not isinstance(trace, list) or len(trace) < 3 or any(len(s.get('all13_accepted_float_bits', [])) != 13 for s in trace):
        raise ValueError('Missing all13 accepted-Float control trace')
    if any(not isinstance(extra.get(k), str) or not extra[k] for k in ('state_before_prepare_hex', 'state_after_process_hex')):
        raise ValueError('Missing complete native state byte readback')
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
    expected_observer_frames = frames
    if case['case'] == 'v079-preset-events':
        last_program_callback = case['warmup'] + (7*case['iterations']//8)
        expected_observer_frames = (case['warmup']+case['iterations']-last_program_callback)*case['block']
        declared = [s['absolute_callback'] for s in extra['control_trace'] if s['kind'] == 1]
        if declared != [case['warmup']+(i*case['iterations']//8) for i in range(8)]:
            raise ValueError('Native preset reset schedule differs')
    for snapshot in snapshots:
        if snapshot['settings'] != variant['settings']:
            raise ValueError('Actual suspended rolling settings differ')
        if snapshot['observation']['samples'] != expected_observer_frames:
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
        'scope': value['protocol']['objective'], 'all_audio_stays_on_execution_machine': False, 'synthetic_only_transport': value['protocol']['worker082_synthetic_transport']}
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
            gate=module(Path(built['freeze']).parent/'quality_gate_root092.py','worker082_frozen_cross_quality')
            gate.verify_sources(Path(built['freeze']).parent/'comparison-spec.json')
            report['metric_calibration']=gate.calibrate(output/'metric-calibration');save()
            preflight_audio={};fixture_receipts={}
            def fetch_payload(path,destination,expected_hash,expected_bytes):
                if remote:
                    if path not in (remote_dir+'/payload-input.f32',remote_dir+'/payload-output.f32'):raise ValueError('Transfer path outside exact generated synthetic allowlist')
                    rc,data,err=remote.run('cat '+shlex.quote(path),timeout=60)
                    if rc:raise RuntimeError(err)
                    destination.write_bytes(data)
                else:shutil.copyfile(path,destination)
                if destination.stat().st_size!=expected_bytes or sha256(destination)!=expected_hash:raise ValueError('Synthetic transfer checksum/size differs')
                return destination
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
                marker = '"observer":'
                start = stdout.index(marker) + len(marker)
                while stdout[start].isspace(): start += 1
                _, stop = json.JSONDecoder().raw_decode(stdout[start:])
                record['observer_serialized'] = stdout[start:start+stop]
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
                if case['id'] not in fixture_receipts or record['files']['input']!=fixture_receipts[case['id']]['files']['input']:raise ValueError('Input differs from source-only expectedinputhash receipt')
                if not timed:
                    audio={}
                    for kind in('input','output'):
                        info=record['files'][kind];audio[kind]=fetch_payload(prefix+'-'+kind+'.f32',Path(scratch)/(tag+'-'+kind+'.f32'),info['sha256'],info['bytes'])
                    preflight_audio[variant]=audio
                write_json(output/(tag+'.json'), record)
                return record
            for case in value['cases']:
                authorize(args.authorization,args.plan,args.target,host)
                prefix=(remote_dir+'/payload') if remote else str(Path(scratch)/'payload')
                first=next(iter(value['protocol']['variants']))
                cmd=[paths['callback-probe'],paths[first],case['case'],str(case['rate']),str(case['block']),str(case['warmup']),str(case['iterations']),'-1',prefix,'0','2']
                if remote:rc,stdout,stderr=remote.text(shlex.join(cmd),timeout=120)
                else:
                    ran=subprocess.run(cmd,capture_output=True,text=True,timeout=120);rc,stdout,stderr=ran.returncode,ran.stdout,ran.stderr
                if rc:raise RuntimeError('Synthetic source-only generation failed: '+stderr)
                fixture=json.loads(stdout)
                if fixture.get('plugin_loaded') is not False or fixture.get('timing_executed') is not False or fixture.get('case')!=case['case']:raise ValueError('Bad source-only fixture receipt')
                fpath=prefix+'-input.f32'
                digest=text('sha256sum '+shlex.quote(fpath)).split()[0] if remote else sha256(fpath)
                size=int(text('wc -c < '+shlex.quote(fpath)).strip()) if remote else Path(fpath).stat().st_size
                if size!=fixture['source_template_frames']*8:raise ValueError('Incomplete source-only synthetic fixture')
                fixture_receipts[case['id']]={'fixture':fixture,'files':{'input':{'sha256':digest,'bytes':size,'layout':'little-endian planarfloat32; all left then all right'}},'runner_sha256':artifacts['runner']['sha256'],'fixture_source_sha256':sha256(Path(built['freeze']).parent/'rolling100_workload079.hpp'),'before_any_candidate_output':True,'argv':cmd}
                write_json(output/(case['id']+'-source-only.json'),fixture_receipts[case['id']])
                report['preflight'][case['id']] = {}
                for variant in value['protocol']['variants']:
                    sample = execute(variant, case, False, case['id']+'-'+variant+'-preflight')
                    if any(row[0] != 0 or row[1] != 0 for row in sample['callbacks']): raise ValueError('Preflight unexpectedly timed')
                    report['preflight'][case['id']][variant] = {k: sample[k] for k in ('files', 'observer', 'observer_serialized', 'audio_parameters_normalized', 'reported_latency_samples', 'peak', 'energy', 'host_notifications', 'workload079')}; save()
                    if variant==next(iter(value['protocol']['variants'])):
                        cross_context=gate.prepare_reference(preflight_audio[variant],case,output/(case['id']+'-cross-context.json'))
                inputs = [s['files']['input'] for s in report['preflight'][case['id']].values()]
                if any(s != inputs[0] for s in inputs): raise ValueError('Compared variants saw different synthetic input')
                for comparison,labels in value['comparisons'].items():
                    a=report['preflight'][case['id']][labels['reference']];b=report['preflight'][case['id']][labels['candidate']]
                    receipt=gate.evaluate(preflight_audio[labels['reference']],preflight_audio[labels['candidate']],case,cross_context,a,b,output/(case['id']+'-'+comparison+'-cross-quality.json'))
                    report.setdefault('cross_preflight',{})[case['id']]=receipt;save()
                    if not receipt['pass']:raise ValueError('Actual execution-machine public cross-quality gate failed beforeANYtiming')
                for audio in preflight_audio.values():
                    for path in audio.values():path.unlink()
                preflight_audio.clear()
            report['all_actual_cross_quality_before_any_timing']=True;save()
            # All case/variant untimed preflights must pass before any timing.
            for case in value['cases']:
                for comparison, labels in value['comparisons'].items():
                    pairs = []; key = case['id']+'-'+comparison
                    for index, order in enumerate(value['orders']):
                        pair = {'order': order, 'callback_summary': {}}
                        for label in order:
                            variant = labels[label]; tag = f'{key}-pair{index}-{label}'
                            sample = execute(variant, case, True, tag)
                            own = {k: sample[k] for k in ('files', 'observer', 'observer_serialized', 'audio_parameters_normalized', 'reported_latency_samples', 'peak', 'energy', 'host_notifications', 'workload079')}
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
