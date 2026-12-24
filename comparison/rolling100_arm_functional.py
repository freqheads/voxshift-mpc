"""Freeze and run VoxShift-specific synthetic ARM functionality, never timing.

DSP Lab supplies provenance, package/header discovery, pitch/spectral metrics
and signals. The existing SDK supplies compiler discovery and SSH transport.
This adapter owns the renderer settings, device-generated fixture and gates.
No recording, plugin installation, service change or audio-device I/O occurs.
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess
import sys
import tarfile

import numpy as np

from dsp_lab.cpp import get_include
from dsp_lab.metrics import rms
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[1]
PIN = 'c9708385e89e8054c9dfe0c6010d3214826f5036'
CORE = '39a30e2285d9ccdb1139c0a2e1738f6843b549a0cecd024c3895222e5a91f5a9'
PROBE = ROOT / 'tests/rolling100_arm_functional_probe.cpp'
# SDK-local import closure: build -> signing/presets, remote -> discover.
# Keep this target-specific declaration shared by this adapter's consumers.
SDK_PYTHON_FILES = ('build.py', 'signing.py', 'presets.py', 'mpc_remote.py', 'mpc_discover.py')


def sdk_python_dependencies(root):
    scripts = root.resolve(strict=True) / 'sdk/scripts'
    result = {}
    for filename in SDK_PYTHON_FILES:
        path = scripts / filename
        if not path.is_file() or path.is_symlink() or path.resolve().parent != scripts:
            raise ValueError('Frozen SDK Python dependency missing or outside archive: ' + filename)
        # A previous SDK import must never satisfy a different frozen snapshot.
        cached = sys.modules.get(path.stem)
        if cached is not None and Path(getattr(cached, '__file__', '')).resolve() != path:
            raise ValueError('Cached SDK Python module is outside archive: ' + path.stem)
        result[filename] = sha256(path)
    return result


def package():
    value = toolchain()
    if value.get('source_commit') != PIN or value.get('editable_install'):
        raise ValueError('Use the published noneditable c970 DSP Lab installation')
    return value


def hashes(folder):
    return {str(p.relative_to(folder)): sha256(p) for p in sorted(folder.rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts}


def cases():
    result = []
    for hz in (65, 110, 220):
        for pitch in (-12, 0, 12):
            for formant in (-12, 0, 12):
                result.append({'id': f'grid-{hz}-p{pitch:+d}f{formant:+d}',
                    'rate': 48000, 'source_hz': hz, 'pitch_st': pitch,
                    'formant_st': formant, 'kind': 'shift', 'block': 128,
                    'in_place': False, 'quality': True})
    for kind, pitch, formant in (
            ('neutral', 0, 0), ('bypass', 12, -12), ('dry', -12, 12),
            ('antiphase', 12, 0), ('one-sided', -12, 0), ('reset', 12, -12),
            ('quantize', 0, 0), ('robot', 0, 0), ('linked', 12, 0)):
        result.append({'id': f'functional-{kind}', 'rate': 48000, 'source_hz': 110,
            'pitch_st': pitch, 'formant_st': formant, 'kind': kind, 'block': 37,
            'in_place': True, 'quality': kind in ('quantize', 'robot', 'linked')})
    # Multi-rate mechanism/fault/allocation tests are supplied by the existing
    # frozen063 contract probe. These additional signals test real tracking.
    for rate in (8000, 44100, 96000, 192000):
        result.append({'id': f'rate-{rate}', 'rate': rate, 'source_hz': 220,
            'pitch_st': 12, 'formant_st': -12, 'kind': 'shift', 'block': 511,
            'in_place': True, 'quality': False})
    return result


def prepare(args):
    package()
    if sha256(args.source / 'LowLatencyVoiceEngine.h') != CORE:
        raise ValueError('This prospectively declared064 cohort requires frozen063 core39a')
    profile_policy = json.loads(args.policy.read_text())
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    shutil.copytree(args.source, output / 'source')
    shutil.copytree(ROOT / 'comparison', output / 'comparison',
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.wav'))
    (output / 'sdk/scripts').mkdir(parents=True)
    for name in SDK_PYTHON_FILES:
        shutil.copyfile(ROOT / 'scripts' / name, output / 'sdk/scripts' / name)
    shutil.copyfile(ROOT / 'VERSION', output / 'sdk/VERSION')
    shutil.copyfile(args.policy, output / 'profile-policy.json')
    shutil.copyfile(PROBE, output / 'probe-template.cpp')
    shutil.copyfile(args.contract_probe, output / 'contract.cpp')
    # Import the archived adapter: only its strict source-controlled whitelist
    # serializes setup fields. No JSON value becomes an arbitrary C++ expression.
    sys.path.insert(0, str(output / 'comparison'))
    from realtime_native import prepare_sequence
    statement = prepare_sequence(profile_policy['profile'])
    anchor = 'engine_.prepare(float(sr),realtimeSettings);setLatency(engine_.latencySamples());'
    if statement.count(anchor) != 1:
        raise ValueError('Reviewed native setup generator changed')
    statement = statement.replace(anchor, 'engine.prepare(float(rate),realtimeSettings);')
    template = (output / 'probe-template.cpp').read_text()
    if template.count('// VOXSHIFT_PREPARE') != 1:
        raise ValueError('Probe setup anchor changed')
    (output / 'signal.cpp').write_text(template.replace('// VOXSHIFT_PREPARE', statement))
    policy = {
        'schema': 'voxshift-rolling100-arm-functional-policy-v1',
        'objective': 'Actual ARM standalone engine functionality and independently calibrated static signal behavior; no CPU, host/plugin install, listening or physical latency claim.',
        'profile': profile_policy['profile'], 'cases': cases(),
        'fixture': 'Device generates0.7s chronological stereo float32, silence[0,.1) and[.6,.7),5ms linear body fades, cosine harmonic sum with source envelope .03exp(-f/9000)+three Gaussian peaks800/1600/3200Hz widths180/240/360. Harmonics1..floor(.45*rate/F0), fixed input analytic-RMS gain−18dB. Right=.7left unless explicitly anti-phase/one-sided. This is a NEW fixture; no equality to earlier NumPy fixture bytes is claimed.',
        'signal_rows': ['inputL', 'inputR', 'outputL', 'outputR'],
        'queue_samples': 0,
        'yin': {'fmin': 25., 'fmax': 2200., 'threshold': .15, 'rms_floor': 1e-6, 'channel': 0},
        'quality_window_seconds': [.30, .46],
        'pitch_cents_limit': 25., 'identifiable_formant_semitones_limit': 1.,
        'calibration': 'Raw device source and independently generated ideal target must pass the same broad YIN observer. Ideal harmonic target uses existing VoxShift harmonic/resonances adapters; it selects identifiable formant indices before candidate classification. No expected band enters output YIN.',
        'runtime': 'All finite; zero ordinary model/history/filter counters; actual copied settings; exact zero-delay neutral/Mix0/Bypass; reset replay exact; anti-phase/one-sided invariants; source tracking within25c in[.25,.55). Existing063 frozen contract probe adds80cases acrossfive rates, transactional rejection, generations/alias, exercised C++ allocation hooks.',
        'comparison': 'Mac and ARM outputs retained unfitted. Cross-platform max/RMS differences are descriptive only; no bit identity or tolerance is silently imposed.',
        'device': 'Only192.168.1.20, existing known-host verification required. Existing SDK Remote transports temporary standalone binaries; no source/recorded vocals or plugin libraries transferred. Synthetic inputs generated on device; outputs returned over SSH. No app/service/governor/affinity changes. Use nice19 when available. This is functional execution, not a CPU benchmark.',
        'limits': ['Static synthetic sources cannot qualify real vocals, changing-note tracking, listening or universal<5ms transformed response.',
                   'Standalone header execution is not proof of MPC native-host/plugin ABI or actual pad-to-monitor latency.',
                   'ARM32 is only executed if the existing32-bit loader is available; otherwise its crossbuild remains build-only.',
                   'No normalization, limiter, fitted gain, delay, phase or polarity alignment. All output raw levels and failed/inconclusive cases remain.'],
    }
    include = get_include()
    frozen = {'schema': 'voxshift-rolling100-arm-functional-freeze-v1',
        'status': 'prospective before compilation or signal/contract captures',
        'policy': policy, 'dsp_lab': package(), 'shared_include': str(include),
        'shared_header_sha256': hashes(include),
        'source_sha256': hashes(output / 'source'),
        'comparison_sha256': hashes(output / 'comparison'),
        'sdk_sha256': hashes(output / 'sdk'),
        'sdk_python_dependencies': sdk_python_dependencies(output),
        'files': {name: sha256(output / name) for name in ('profile-policy.json', 'probe-template.cpp', 'signal.cpp', 'contract.cpp')},
        'preparer_sha256': sha256(Path(__file__)),
    }
    write_json(output / 'freeze.json', frozen)
    print(output / 'freeze.json')


def verify(path):
    package()
    frozen = json.loads(path.read_text()); root = path.parent
    for key, directory in (('source_sha256', root / 'source'),
                           ('comparison_sha256', root / 'comparison'),
                           ('sdk_sha256', root / 'sdk'),
                           ('shared_header_sha256', get_include())):
        if frozen[key] != hashes(directory):
            raise ValueError('Frozen dependency changed: ' + key)
    if frozen['files'] != {name: sha256(root / name) for name in frozen['files']}:
        raise ValueError('Frozen probe changed')
    return frozen


def sdk_module(root):
    sdk_python_dependencies(root)
    sys.path.insert(0, str(root / 'sdk/scripts'))
    spec = importlib.util.spec_from_file_location('voxshift_arm064_sdk', root / 'sdk/scripts/build.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    sdk_python_dependencies(root)
    return module


def build(args):
    frozen = verify(args.freeze); source = args.freeze.parent
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=False)
    sdk = sdk_module(source)
    os.environ['ZIG_GLOBAL_CACHE_DIR'] = str(output / 'zig-global')
    os.environ['ZIG_LOCAL_CACHE_DIR'] = str(output / 'zig-local')
    zig = sdk.find_zig(str(args.zig))
    if subprocess.check_output([*zig, 'version'], text=True).strip() != '0.13.0':
        raise ValueError('The reviewed SDK toolchain requires Zig0.13.0')
    common = [x for x in sdk.COMMON_FLAGS if x != '-shared'] + ['-O2']
    include = ['-I' + str(source / 'source'), '-I' + str(get_include())]
    report = {'schema': 'voxshift-rolling100-arm-functional-build-v1',
        'freeze': str(args.freeze.resolve()), 'freeze_sha256': sha256(args.freeze),
        'dsp_lab': package(), 'builds': {}, 'status': 'building',
        'toolchain': {'zig': zig, 'zig_version': '0.13.0'}}
    write_json(output / 'build.json', report)
    for target in ('native', 'arm32', 'arm64'):
        compiler = sdk.find_system_cxx() if target == 'native' else zig + ['c++']
        target_args = []
        if target == 'native' and platform.system() == 'Darwin':
            sdkroot = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
            target_args = ['-isystem', str(sdkroot / 'usr/include/c++/v1')]
        elif target != 'native':
            triple, cpu = sdk.ARM_TARGETS[target][:2]
            target_args = ['-target', triple, '-mcpu=' + cpu]
        for kind in ('signal', 'contract'):
            label = target + '-' + kind
            binary = output / label
            command = [*compiler, *common, *target_args, *include, str(source / (kind + '.cpp')), '-o', str(binary)]
            completed = subprocess.run(command, capture_output=True, text=True, timeout=240)
            row = {'argv': command, 'returncode': completed.returncode,
                   'stdout': completed.stdout, 'stderr': completed.stderr}
            report['builds'][label] = row
            if binary.is_file():
                row.update(binary=str(binary), binary_sha256=sha256(binary), bytes=binary.stat().st_size)
                row['file'] = subprocess.check_output(['file', str(binary)], text=True).strip()
            write_json(output / 'build.json', report)
            if completed.returncode:
                raise RuntimeError('Compile failed: ' + label)
    verify(args.freeze)
    report['status'] = 'built'; write_json(output / 'build.json', report)
    print(output / 'build.json')


def argv_case(case):
    return [str(case[k]) for k in ('rate', 'source_hz', 'pitch_st', 'formant_st', 'kind', 'block')] + [str(int(case['in_place']))]


def read_build(path):
    report = json.loads(path.read_text()); freeze = Path(report['freeze'])
    if sha256(freeze) != report['freeze_sha256']:
        raise ValueError('Freeze changed after build')
    frozen = verify(freeze)
    for row in report['builds'].values():
        if row['returncode'] != 0 or sha256(row['binary']) != row['binary_sha256']:
            raise ValueError('Built binary missing or changed')
    return report, frozen


def analyze(raw, metadata, case, frozen):
    data = np.frombuffer(raw, dtype='<f4').reshape(-1, 4)
    if len(data) != round(.7 * case['rate']) or not np.isfinite(data).all():
        raise ValueError('Invalid synthetic capture')
    value = {'metadata': metadata, 'raw_sha256': __import__('hashlib').sha256(raw).hexdigest(),
        'input_sha256': __import__('hashlib').sha256(data[:, :2].copy().tobytes()).hexdigest(),
        'output_sha256': __import__('hashlib').sha256(data[:, 2:].copy().tobytes()).hexdigest(),
        'input_peak': float(np.max(np.abs(data[:, :2]))),
        'output_peak': float(np.max(np.abs(data[:, 2:]))),
        'input_rms': float(rms(data[:, :2])), 'output_rms': float(rms(data[:, 2:])),
        'late_tail_peak': float(np.max(np.abs(data[round(.68*case['rate']):, 2:]))),
        'runtime_pass': bool(metadata['passed'])}
    if not case['quality']:
        return value
    # Existing plugin-specific harmonic/formant selector and known-source
    # calibration; generic YIN and projection mechanisms remain DSP Lab APIs.
    root = Path(frozen['_root'])
    sys.path.insert(0, str(root / 'comparison'))
    from realtime_validation import harmonic, resonances
    rate = case['rate']; first, last = [round(t*rate) for t in frozen['policy']['quality_window_seconds']]
    expected = case['source_hz'] * 2 ** (case['pitch_st'] / 12)
    if case['kind'] == 'quantize':
        expected = 440. * 2 ** ((round(69. + 12.*np.log2(case['source_hz']/440.)) - 69. + case['pitch_st'])/12.)
    elif case['kind'] == 'robot':
        expected = 440. * 2 ** ((60.-69.+case['pitch_st'])/12.)
    spec = frozen['policy']['yin']
    source = yin_f0(data[:, :2], rate, start_frame=first, stop_frame=last, **spec)
    output = yin_f0(data[:, 2:], rate, start_frame=first, stop_frame=last, **spec)
    t = np.arange(len(data))/rate
    ideal_sine = (.2*np.sin(2*np.pi*expected*t)).astype(np.float32)
    ideal_pitch = yin_f0(ideal_sine, rate, start_frame=first, stop_frame=last, **spec)
    cents = lambda observed, target: float(1200*np.log2(observed/target)) if observed else None
    src_error = cents(source['frequency_hz'], case['source_hz'])
    ideal_error = cents(ideal_pitch['frequency_hz'], expected)
    error = cents(output['frequency_hz'], expected)
    calibrated = source['voiced'] and abs(src_error) <= 25 and ideal_pitch['voiced'] and abs(ideal_error) <= 25
    short = lambda row: {k: row[k] for k in ('voiced', 'reason', 'frequency_hz', 'confidence', 'candidates', 'analysis')}
    value['pitch'] = {'source': short(source), 'ideal': short(ideal_pitch), 'output': short(output),
        'expected_hz': float(expected), 'source_error_cents': src_error,
        'ideal_error_cents': ideal_error, 'output_error_cents': error,
        'calibrated': bool(calibrated), 'gate': bool(output['voiced'] and abs(error) <= 25) if calibrated else None}
    if case['kind'] == 'shift':
        target = np.asarray([800., 1600., 3200.])*2**(case['formant_st']/12)
        ideal, gain = harmonic(expected, case['formant_st'], len(data))
        peaks = resonances(ideal, expected, first, last)
        ideal_errors = [float(12*np.log2(c/f)) for c, f in zip(peaks['centers_hz'], target)]
        indices = [i for i, e in enumerate(ideal_errors) if abs(e) <= 1.]
        qualified = len(ideal_errors) == 3 and len(indices) >= 2
        actual = resonances(data[:, 2:], output['frequency_hz'], first, last)
        errors = [float(12*np.log2(c/f)) for c, f in zip(actual['centers_hz'], target)]
        value['formants'] = {'expected_hz': target.tolist(), 'ideal_centers_hz': peaks['centers_hz'],
            'ideal_errors_st': ideal_errors, 'ideal_analytic_input_gain': gain,
            'identifiable_indices': indices, 'calibrated': bool(qualified),
            'observed_centers_hz': actual['centers_hz'], 'errors_st': errors,
            'gate': bool(len(errors) == 3 and all(abs(errors[i]) <= 1. for i in indices)) if qualified else None}
    return value


def summarize(report):
    rows = report['cases']
    report['runtime_all_pass'] = all(row['result']['runtime_pass'] for row in rows)
    contracts = report.get('contracts', {'native-contract': report['contract']} if 'contract' in report else {})
    report['contracts_all_pass'] = bool(contracts) and all(
        c['returncode'] == 0 and c.get('result', {}).get('passed') is True
        for c in contracts.values())
    for field in ('pitch', 'formants'):
        gates = [row['result'][field]['gate'] for row in rows if field in row['result']]
        report[field + '_counts'] = {'pass': sum(g is True for g in gates),
            'fail': sum(g is False for g in gates), 'inconclusive': sum(g is None for g in gates)}
    report['status'] = 'completed_functional_cohort' if report['runtime_all_pass'] and report['contracts_all_pass'] else 'completed_with_runtime_failures'


def mac(args):
    build, frozen = read_build(args.build); frozen['_root'] = str(Path(build['freeze']).parent)
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=False)
    report = {'schema': 'voxshift-rolling100-arm-functional-native-v1', 'status': 'running',
        'build_sha256': sha256(args.build), 'build': str(args.build.resolve()), 'cases': []}
    contract = subprocess.run([build['builds']['native-contract']['binary']], capture_output=True, timeout=120)
    contract_text = contract.stdout.decode()
    report['contract'] = {'returncode': contract.returncode, 'stdout': contract_text,
                          'stderr': contract.stderr.decode(),
                          'result': json.loads(contract_text) if contract_text.startswith('{') else {}}
    write_json(output / 'summary.json', report)
    for case in frozen['policy']['cases']:
        command = [build['builds']['native-signal']['binary'], *argv_case(case)]
        ran = subprocess.run(command, capture_output=True, timeout=120)
        (output / (case['id'] + '.f32')).write_bytes(ran.stdout)
        row = {'case': case, 'argv': command, 'returncode': ran.returncode, 'stderr': ran.stderr.decode()}
        try:
            row['result'] = analyze(ran.stdout, json.loads(row['stderr']), case, frozen)
        except Exception as error:
            row['result'] = {'runtime_pass': False, 'capture_error': repr(error),
                             'stdout_bytes': len(ran.stdout)}
        report['cases'].append(row); write_json(output / 'summary.json', report)
    summarize(report); write_json(output / 'summary.json', report); print(output / 'summary.json')


def remote_class(root):
    sdk_python_dependencies(root)
    sys.path.insert(0, str(root / 'sdk/scripts'))
    from mpc_remote import Remote
    sdk_python_dependencies(root)
    class VerifiedRemote(Remote):
        # Reuse all SDK SSH transport/lifecycle. This target policy strengthens
        # its developer-mode defaults to require the user's existing host key.
        def _command(self, command):
            original = super()._command(command); result = []; i = 0
            while i < len(original):
                if i+1 < len(original) and original[i] == '-o':
                    if original[i+1].startswith('UserKnownHostsFile='):
                        i += 2; continue
                    if original[i+1] == 'StrictHostKeyChecking=no':
                        result.extend(['-o', 'StrictHostKeyChecking=yes']); i += 2; continue
                result.append(original[i]); i += 1
            return result
    return VerifiedRemote


def device(args):
    if args.host != '192.168.1.20':
        raise ValueError('This user-authorized device cohort targets only192.168.1.20')
    build, frozen = read_build(args.build); root = Path(build['freeze']).parent; frozen['_root'] = str(root)
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=False)
    remote = remote_class(root)(args.host); directory = None
    report = {'schema': 'voxshift-rolling100-arm-functional-device-v1', 'status': 'preparing',
        'build': str(args.build.resolve()), 'build_sha256': sha256(args.build),
        'host': args.host, 'device': {}, 'cases': [], 'no_recording_transfer': True,
        'scope': frozen['policy']['objective'], 'temporary_cleanup': 'pending'}
    save = lambda: write_json(output / 'summary.json', report)
    def text(command, timeout=30):
        rc, stdout, stderr = remote.text(command, timeout=timeout)
        if rc: raise RuntimeError(json.dumps({'command': command, 'returncode': rc, 'stdout': stdout, 'stderr': stderr}))
        return stdout
    save()
    try:
        for name, command in [('architecture', 'uname -m'), ('kernel', 'uname -r'),
                ('os', 'cat /etc/os-release'), ('cpu', 'cat /proc/cpuinfo'), ('load', 'cat /proc/loadavg')]:
            report['device'][name] = text(command); save()
        if report['device']['architecture'].strip() != 'aarch64':
            raise ValueError('Actual device is not ARM64; this frozen execution plan must not silently change')
        directory = text('mktemp -d /tmp/voxshift-rolling100-064.XXXXXX').strip()
        if not directory.startswith('/tmp/voxshift-rolling100-064.') or any(c.isspace() for c in directory):
            raise ValueError('Invalid owned temporary directory')
        report['remote_directory'] = directory
        transfer = {key: Path(build['builds'][key]['binary']) for key in ('arm64-signal', 'arm64-contract')}
        rc, _, _ = remote.text('test -x /lib/ld-linux-armhf.so.3', timeout=15)
        report['arm32_loader_present'] = rc == 0
        if rc == 0:
            transfer['arm32-contract'] = Path(build['builds']['arm32-contract']['binary'])
        payload = io.BytesIO()
        with tarfile.open(fileobj=payload, mode='w') as archive:
            for name, path in transfer.items(): archive.add(path, arcname=name)
        rc, stdout, stderr = remote.run('tar -xf - -C ' + shlex.quote(directory), stdin=payload.getvalue(), timeout=30)
        if rc: raise RuntimeError(stderr)
        text('chmod 755 ' + shlex.join([directory + '/' + name for name in transfer]))
        inventory = text('sha256sum ' + shlex.join([directory + '/' + name for name in transfer]))
        actual = {line.split()[-1].rsplit('/', 1)[-1]: line.split()[0] for line in inventory.splitlines()}
        expected = {name: sha256(path) for name, path in transfer.items()}
        if actual != expected: raise ValueError('Transferred binary digest mismatch')
        report['transferred_binary_sha256'] = actual
        rc, nice, _ = remote.text('command -v nice', timeout=15)
        prefix = [nice.strip(), '-n', '19'] if rc == 0 and nice.strip().startswith('/') and not any(c.isspace() for c in nice.strip()) else []
        report['process_priority_policy'] = 'nice19' if prefix else 'ordinary; nice unavailable'
        report['contracts'] = {}
        for name in ('arm64-contract', 'arm32-contract'):
            if name not in transfer: continue
            command = prefix + [directory + '/' + name]
            rc, stdout, stderr = remote.text(shlex.join(command), timeout=120)
            report['contracts'][name] = {'returncode': rc, 'stdout': stdout, 'stderr': stderr,
                                         'result': json.loads(stdout) if stdout.startswith('{') else {}}
            save()
        for case in frozen['policy']['cases']:
            command = prefix + [directory + '/arm64-signal', *argv_case(case)]
            rc, raw, stderr = remote.run(shlex.join(command), timeout=120)
            (output / (case['id'] + '.f32')).write_bytes(raw)
            row = {'case': case, 'argv': command, 'returncode': rc, 'stderr': stderr}
            try:
                row['result'] = analyze(raw, json.loads(stderr), case, frozen)
            except Exception as error:
                row['result'] = {'runtime_pass': False, 'capture_error': repr(error),
                                 'stdout_bytes': len(raw)}
            report['cases'].append(row); save()
        summarize(report); save()
        # Only the exact current owned binary paths are removed. No unrelated
        # files, app, storage drive or prior experiment directory is touched.
        text('rm -f ' + shlex.join([directory + '/' + name for name in transfer]))
        text('rmdir ' + shlex.quote(directory))
        report['temporary_cleanup'] = 'owned binaries and empty directory removed'; save()
    except Exception as error:
        report.update(status='failed', error=repr(error), temporary_cleanup='owned failure directory preserved')
        save(); raise
    finally:
        remote.close()
    print(output / 'summary.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__); sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('prepare'); p.add_argument('--source', type=Path, required=True); p.add_argument('--policy', type=Path, required=True)
    p.add_argument('--contract-probe', type=Path, required=True); p.add_argument('--output', type=Path, required=True); p.set_defaults(func=prepare)
    p = sub.add_parser('build'); p.add_argument('--freeze', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    p.add_argument('--zig', type=Path, required=True); p.set_defaults(func=build)
    p = sub.add_parser('mac'); p.add_argument('--build', type=Path, required=True); p.add_argument('--output', type=Path, required=True); p.set_defaults(func=mac)
    p = sub.add_parser('device'); p.add_argument('--build', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    p.add_argument('--host', required=True); p.set_defaults(func=device)
    args = parser.parse_args(); args.func(args)


if __name__ == '__main__': main()
