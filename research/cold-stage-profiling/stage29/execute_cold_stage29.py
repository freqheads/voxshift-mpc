"""Stage02 paired-output machinery rebound to current29 and two cold prefixes.

Root execution only. Native is unbound; device launches BOTH fresh partners
through the frozen taskset-c0 command. No profiler/transport implementation.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import io
import json
import shlex
import subprocess
import sys
import tarfile
import time
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace
from build_cold_stage29 import prepared

HERE = Path(__file__).resolve().parent
OWN = Path(__file__).resolve()
CASE_IDS = ('rich-800-p-12', 'rich-110.5-p+12')
ROLES = ('uninstrumented', 'instrumented')


def ident(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value
    spec.loader.exec_module(value)
    return value


def verify_artifacts(value):
    if isinstance(value, dict):
        if 'path' in value and 'sha256' in value:
            if ident(value['path']) != {key: value[key] for key in ('path', 'sha256')}:
                raise ValueError('Frozen artifact changed: ' + value['path'])
        for item in value.values():
            verify_artifacts(item)
    elif isinstance(value, list):
        for item in value:
            verify_artifacts(item)


def cohort_bindings():
    binding, package, headers, manifest_path = prepared()
    build_path = HERE / 'build-cold-stage29.json'
    build = json.loads(build_path.read_text())
    probe_path = HERE / 'probe-build-cold-stage29.json'
    probes = json.loads(probe_path.read_text())
    source_binding = ident(HERE / 'source-binding-cold-stage29.json')
    if (build.get('schema') != 'voxshift-cold-stage29-build-v1' or
            build.get('status') != 'built-no-capture-no-timing' or
            build['dsp_lab'] != package or build['source_binding'] != source_binding or
            build.get('plain_policy') != 'fresh-matched-current-toolchain' or
            build['definitions'] != binding['definitions'] or build['shared_headers'] != headers):
        raise ValueError('Completed fresh matched current29 partner build required')
    if (probes.get('schema') != 'voxshift-cold-stage29-probe-build-v1' or
            probes['dsp_lab'] != package or probes['source_binding'] != source_binding or
            probes.get('fresh_both_roles') is not True or probes['shared_headers'] != headers):
        raise ValueError('Fresh matching plain/stage02 probes required')
    if build['compiler_files'] != probes['compiler_files'] or build['compiler_files'] != binding['compiler_files']:
        raise ValueError('Fresh partners/probes must share the bound compiler files')
    result = {
        'package': package, 'driver': ident(OWN),
        'case_helper': ident(HERE / 'case_cold_stage29.py'),
        'validator': ident(HERE / 'validate_cold_stage29.py'),
        'diagnostic_source_plan': ident(HERE / 'diagnostic-plan-cold-stage29.json'),
        'original20': ident(HERE / 'original20-inputs-controls29.json'),
        'build_receipt': ident(build_path), 'probe_build_receipt': ident(probe_path),
        'preparation_manifest': ident(manifest_path), 'source_binding': source_binding,
        'abi': ident(HERE / 'cold_stage02_abi.hpp'),
        'definitions': ident(HERE / 'composition-current29-cold-stage29.json'),
        'root_device_utilities': ident(HERE / 'root-readonly-device-utilities29.json'),
        'root_taskset_version': ident(HERE / 'root-readonly-taskset-version29.json'),
        'native_exit_runner': ident(HERE / 'run_native_cold_stage29.py'),
        'build_effective_PATH': build['effective_PATH'], 'probe_effective_PATH': probes['effective_PATH'],
        'libraries': {}, 'probes': {}, 'compiled_source_files': {}, 'build_logs': {},
    }
    if build['preparation_manifest'] != result['preparation_manifest'] or probes['preparation_manifest'] != result['preparation_manifest']:
        raise ValueError('Build/probe preparation manifest differs')
    for role in ROLES:
        entry = build['projects'][role]
        if entry.get('returncode') != 0 or entry.get('provenance') != 'fresh-current29-stage29-build':
            raise ValueError('Fresh exit-zero partner required')
        project = Path(entry['path'])
        if entry['source14'] != binding['source_roles'][role] or entry['definitions'] != binding['definitions']:
            raise ValueError('Actual fresh source/definitions differ')
        for name, digest in entry['source14'].items():
            item = ident(project / 'src' / name)
            if item['sha256'] != digest:
                raise ValueError('Compiled source changed')
            result['compiled_source_files'][role + '/' + name] = item
        result['build_logs'][role] = entry['build_log']
        for target in ('native', 'arm64'):
            selected = [(name, digest) for name, digest in entry['binaries'].items()
                        if ('/native/' in '/' + name if target == 'native' else name.endswith('-arm64.so'))]
            if len(selected) != 1:
                raise ValueError('Exact target partner binary required')
            name, digest = selected[0]
            item = ident(project / name)
            if item['sha256'] != digest:
                raise ValueError('Partner binary changed')
            key = role + '-' + target
            result['libraries'][key] = item
            row = probes['builds'][key]
            if row['returncode'] != 0:
                raise ValueError('Probe build failed')
            probe = ident(row['path'])
            if probe['sha256'] != row['sha256']:
                raise ValueError('Probe binary changed')
            expected_name = 'alternative_telemetry_probe.cpp' if role == 'uninstrumented' else 'alternative_telemetry_probe_cold_stage02.cpp'
            if row['source'] != ident(HERE / expected_name):
                raise ValueError('Exact source-bound existing probe required')
            result['probes'][key] = probe
    verify_artifacts(result)
    return result


def argv_for(probe, library, metadata, case, target):
    prefix = ['/usr/bin/taskset', '-c', '0'] if target == 'device' else []
    return prefix + [probe, library, '44100', '128', metadata, str(case['pitch']), str(case['formant']), '1',
                     str(case['drive']), str(case['mode']), str(case['mix']), str(case['bypass']), str(case['link']), str(case['output'])]


def entries_for(bindings, target, cases):
    compiled_target = 'native' if target == 'native' else 'arm64'
    result = []
    for case_id in CASE_IDS:
        case = next(row for row in cases if row['id'] == case_id)
        for role in ROLES:
            key = role + '-' + compiled_target
            probe, library = bindings['probes'][key], bindings['libraries'][key]
            result.append({'id': case_id + '-' + role, 'case_id': case_id, 'role': role,
                           'probe': probe, 'library': library,
                           'argv_template': argv_for(probe['path'], library['path'], 'OWNED_METADATA_JSON', case, target)})
    return result


def native_evidence(path, process_path, bindings, prefix_hashes, device_window):
    summary = ident(path)
    value = json.loads(Path(path).read_text())
    required = {case_id + '-' + role for case_id in CASE_IDS for role in ROLES}
    if (value.get('schema') != 'voxshift-cold-stage29-execution-result-v1' or value.get('target') != 'native' or
            value.get('launch_mode') != 'unbound' or value.get('status') != 'completed_diagnostic_all_partner_identity_pass' or
            value.get('all_partner_identity_pass') is not True or set(value.get('captures', {})) != required or
            value['cohort_bindings'] != bindings or value['input_sha256'] != prefix_hashes or
            set(value.get('identity_commands', {})) != set(CASE_IDS) or set(value.get('identity_reports', {})) != set(CASE_IDS)):
        raise ValueError('Both fresh native per-case partner/gate prerequisites required')
    if (value.get('finalized_after_cleanup') is not True or
            value.get('cleanup') != 'DSP Lab audio_workspace scopes closed; no synthetic output audio retained' or
            not isinstance(value.get('started_unix'), (int, float)) or
            not isinstance(value.get('ended_unix'), (int, float)) or
            not value['ended_unix'] >= value['started_unix']):
        raise ValueError('Native summary must be finalized after successful cleanup')
    process_id = ident(process_path)
    process = json.loads(Path(process_path).read_text())
    expected_argv = [sys.executable, str(HERE / 'execute_cold_stage29.py'), 'run', '--plan', value['plan']['path'],
                     '--quiet-window', value['quiet_window'], '--output', str(Path(summary['path']).parent)]
    if (process.get('schema') != 'voxshift-cold-stage29-native-coordinator-exit-v1' or
            process.get('status') != 'exited' or process.get('returncode') != 0 or
            process.get('argv') != expected_argv or process.get('declared_argv') != expected_argv or
            process.get('runner') != bindings['native_exit_runner'] or process.get('coordinator') != bindings['driver'] or
            process.get('source_manifest') != bindings['preparation_manifest'] or
            process.get('source_binding') != bindings['source_binding'] or process.get('summary') != summary or
            process.get('plan') != value['plan'] or process.get('log') is None or
            not isinstance(process.get('started_unix'), (int, float)) or
            not isinstance(process.get('ended_unix'), (int, float)) or
            not process['ended_unix'] >= process['started_unix']):
        raise ValueError('Actual finalized run_case coordinator argv/exit-zero receipt required')
    if device_window == value['quiet_window']:
        raise ValueError('Device needs a new root window name')
    proof = {'summary': summary, 'process': process_id, 'process_log': process['log'],
             'identity_reports': value['identity_reports'],
             'identity_commands': value['identity_commands'], 'capture_records': {}}
    for case_id in CASE_IDS:
        command_id, gate_id = value['identity_commands'][case_id], value['identity_reports'][case_id]
        verify_artifacts(command_id)
        verify_artifacts(gate_id)
        command, gate = json.loads(Path(command_id['path']).read_text()), json.loads(Path(gate_id['path']).read_text())
        if (command.get('returncode') != 0 or command.get('validator') != bindings['validator'] or
                command.get('gate') != gate_id or gate.get('pass') is not True or gate.get('case_id') != case_id or
                gate.get('target') != 'native' or gate.get('launch_mode') != 'unbound' or
                gate.get('plan') != bindings['diagnostic_source_plan'] or
                gate.get('schema') != 'voxshift-cold-stage29-output-identity-gate-v1'):
            raise ValueError('Native validator exit-zero AND matching JSON pass required')
    for key in sorted(required):
        row = value['captures'][key]
        if row.get('returncode') != 0 or row.get('status') != 'captured':
            raise ValueError('Every fresh native child must exit zero')
        proof['capture_records'][key] = row['record']
    verify_artifacts(proof)
    return proof


def plan(args):
    if args.output.exists():
        raise FileExistsError(args.output)
    if not args.quiet_window:
        raise ValueError('Root must name the target serial window')
    bindings = cohort_bindings()
    prospective = json.loads((HERE / 'diagnostic-plan-cold-stage29.json').read_text())
    helper = load_module(HERE / 'case_cold_stage29.py', 'cold_stage29_source_plan')
    prefix_hashes = {}
    for case_id in CASE_IDS:
        data, case = helper.selected_input(case_id)
        if data.shape != (16384, 2) or not np.isfinite(data).all():
            raise ValueError('Fixed generated prefix differs')
        prefix_hashes[case_id] = hashlib.sha256(data.astype('<f4').tobytes()).hexdigest()
    native_proof = None
    if args.target == 'device':
        if args.native_summary is None or args.native_process is None:
            raise ValueError('Finalized native summary and actual coordinator exit receipt are mandatory')
        native_proof = native_evidence(args.native_summary, args.native_process, bindings, prefix_hashes, args.quiet_window)
    value = {
        'schema': 'voxshift-cold-stage29-execution-plan-v1', 'target': args.target, 'quiet_window': args.quiet_window,
        'cohort_bindings': bindings, 'native_proof': native_proof, 'cases': prospective['cases'],
        'input_sha256': prefix_hashes, 'rate': 44100, 'block': 128, 'callbacks': 128, 'frames': 16384,
        'entries': entries_for(bindings, args.target, prospective['cases']),
        'remote_adapter': prospective['remote_adapter'], 'sdk_snapshot': prospective['sdk_snapshot'],
        'remote_source': prospective['remote_source'], 'host': prospective['device_host'] if args.target == 'device' else None,
        'launch_mode': 'taskset-c0' if args.target == 'device' else 'unbound',
        'taskset': prospective['taskset'], 'plan_invocation': [sys.executable, *sys.argv],
        'diagnostic_only': True, 'production_cpu_admission': False,
        'source_policy': prospective['source_recipe'], 'stage_overlap': prospective['stage_overlap'],
        'policy': 'Each case/plain/instrumented child once. Both output/control/lifecycle gates before stage cost interpretation. New conditional diagnostic; no retries or original-miss replacement.',
    }
    write_json(args.output, value)


def read_plan(path):
    value = json.loads(path.read_text())
    prospective = json.loads((HERE / 'diagnostic-plan-cold-stage29.json').read_text())
    if value.get('schema') != 'voxshift-cold-stage29-execution-plan-v1' or value['cohort_bindings'] != cohort_bindings():
        raise ValueError('Frozen plan/cohort changed')
    verify_artifacts(value)
    if (value['target'] not in ('native', 'device') or (value['rate'], value['block'], value['callbacks'], value['frames']) != (44100, 128, 128, 16384) or
            value['cases'] != prospective['cases'] or value['entries'] != entries_for(value['cohort_bindings'], value['target'], value['cases']) or
            value['taskset'] != prospective['taskset'] or value['remote_adapter'] != prospective['remote_adapter'] or
            value['remote_source'] != prospective['remote_source'] or value['sdk_snapshot'] != prospective['sdk_snapshot'] or
            value['host'] != (prospective['device_host'] if value['target'] == 'device' else None) or
            value['launch_mode'] != ('taskset-c0' if value['target'] == 'device' else 'unbound')):
        raise ValueError('Fixed cases, commands, target or affinity changed')
    if value['target'] == 'device':
        proof = value.get('native_proof')
        if proof is None or proof != native_evidence(proof['summary']['path'], proof['process']['path'], value['cohort_bindings'], value['input_sha256'], value['quiet_window']):
            raise ValueError('Matching both-case native proof changed')
    elif value.get('native_proof') is not None:
        raise ValueError('Unexpected native prerequisite')
    return value


def run(args):
    value = read_plan(args.plan)
    if args.quiet_window != value['quiet_window']:
        raise ValueError('Exact root plan window required')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    report = {
        'schema': 'voxshift-cold-stage29-execution-result-v1', 'status': 'starting', 'target': value['target'],
        'launch_mode': value['launch_mode'], 'quiet_window': args.quiet_window, 'plan': ident(args.plan),
        'cohort_bindings': value['cohort_bindings'], 'input_sha256': value['input_sha256'], 'started_unix': time.time(),
        'captures': {}, 'identity_reports': {}, 'identity_commands': {}, 'identity_outcomes': {}, 'device': {},
        'cleanup': 'pending', 'diagnostic_only': True, 'production_cpu_admission': False,
        'stage_interpretation_performed': False, 'all_partner_identity_pass': False,
        'finalized_after_cleanup': False,
        'run_invocation': [sys.executable, *sys.argv],
    }
    save = lambda: write_json(out / 'summary.json', report)
    save()
    remote, directory, scratch_path = None, None, None
    owned = []

    def remote_text(command):
        code, stdout, stderr = remote.text(command, timeout=60)
        if code:
            raise RuntimeError('Existing SDK remote command failed: ' + stderr)
        return stdout

    try:
        if value['target'] == 'device':
            policy = load_module(Path(value['remote_adapter']['path']), 'cold_stage29_existing_sdk_policy')
            remote = policy.remote_class(Path(value['sdk_snapshot']))(value['host'])
            for name, command in (('architecture', 'uname -m'), ('kernel', 'uname -r'), ('cpu', 'cat /proc/cpuinfo'),
                                  ('load_before', 'cat /proc/loadavg'), ('online_cpus', 'cat /sys/devices/system/cpu/online'),
                                  ('allowed_cpus', "sed -n 's/^Cpus_allowed_list:[[:space:]]*//p' /proc/self/status")):
                report['device'][name] = remote_text(command)
            report['device']['taskset_path'] = remote_text('command -v taskset').strip()
            report['device']['taskset_sha256'] = remote_text('sha256sum /usr/bin/taskset').split()[0]
            version_code, version_stdout, version_stderr = remote.text('/usr/bin/taskset --version', timeout=60)
            report['device']['taskset_version'] = {'returncode': version_code, 'stdout': version_stdout, 'stderr': version_stderr}
            if (report['device']['architecture'].strip() != 'aarch64' or
                    report['device']['taskset_path'] != value['taskset']['path'] or
                    report['device']['taskset_sha256'] != value['taskset']['remote_sha256'] or
                    report['device']['taskset_version'] != value['taskset']['version'] or
                    report['device']['online_cpus'].strip() != value['taskset']['online_cpus'] or
                    report['device']['allowed_cpus'].strip() != value['taskset']['inherited_allowed_cpus']):
                raise ValueError('Bound taskset/CPU0 availability/allowed CPU context changed; no fallback')
            save()
            created = remote_text('mktemp -d /tmp/voxshift-cold-stage29.XXXXXX').strip()
            if not created.startswith('/tmp/voxshift-cold-stage29.') or any(c.isspace() for c in created):
                raise ValueError('Invalid exact owned device directory')
            directory = created
            remote_files = {}
            for entry in value['entries']:
                remote_files['probe-' + entry['role']] = entry['probe']
                remote_files[entry['role'] + '.so'] = entry['library']
            owned = [directory + '/' + name for name in remote_files] + [directory + '/metadata.json']
            payload = io.BytesIO()
            with tarfile.open(fileobj=payload, mode='w') as archive:
                for name, item in remote_files.items():
                    archive.add(item['path'], arcname=name)
            code, _, error = remote.run('tar -xf - -C ' + shlex.quote(directory), stdin=payload.getvalue(), timeout=60)
            if code:
                raise RuntimeError(error)
            remote_text('chmod 755 ' + shlex.join(owned[:-1]))
            observed = {line.split()[-1].rsplit('/', 1)[-1]: line.split()[0]
                        for line in remote_text('sha256sum ' + shlex.join(owned[:-1])).splitlines()}
            if observed != {name: item['sha256'] for name, item in remote_files.items()}:
                raise ValueError('Transferred binary digest changed')
        report['status'] = 'capturing'
        save()
        helper = load_module(HERE / 'case_cold_stage29.py', 'cold_stage29_source_run')
        with audio_workspace() as scratch:
            scratch_path = Path(scratch)
            for case_id in CASE_IDS:
                data, case = helper.selected_input(case_id)
                if hashlib.sha256(data.astype('<f4').tobytes()).hexdigest() != value['input_sha256'][case_id]:
                    raise ValueError('Frozen input/control prefix changed')
                outputs, metadata_files = {}, {}
                for entry in [item for item in value['entries'] if item['case_id'] == case_id]:
                    read_plan(args.plan)
                    metadata = scratch_path / (entry['id'] + '-metadata.json')
                    if remote:
                        if remote_text('sha256sum /usr/bin/taskset').split()[0] != value['taskset']['remote_sha256']:
                            raise ValueError('Taskset changed before child launch')
                        argv = argv_for(directory + '/probe-' + entry['role'], directory + '/' + entry['role'] + '.so',
                                        directory + '/metadata.json', case, 'device')
                        code, raw, stderr = remote.run(shlex.join(argv), stdin=data.astype('<f4').tobytes(), timeout=240)
                        report['captures'][entry['id']] = {'argv': argv, 'returncode': code, 'stderr': stderr,
                                                          'returned_bytes': len(raw), 'returned_sha256': hashlib.sha256(raw).hexdigest()}
                        save()
                        if code:
                            raise RuntimeError('Actual SDK diagnostic child failed: ' + stderr)
                        metadata.write_text(remote_text('cat ' + shlex.quote(directory + '/metadata.json')))
                    else:
                        argv = argv_for(entry['probe']['path'], entry['library']['path'], str(metadata), case, 'native')
                        report['captures'][entry['id']] = {'argv': argv, 'status': 'started'}
                        save()
                        rendered = render_float32(argv, data)
                        raw = rendered.astype('<f4').tobytes()
                    observed = json.loads(metadata.read_text())
                    audio = scratch_path / (entry['id'] + '.f32')
                    audio.write_bytes(raw)
                    retained = out / (entry['id'] + '-capture.json')
                    write_json(retained, {'argv': argv, 'library': entry['library'], 'probe': entry['probe'],
                                          'input_sha256': value['input_sha256'][case_id], 'output_sha256': hashlib.sha256(raw).hexdigest(),
                                          'output_bytes': len(raw), 'metadata': observed, 'diagnostic_only': True, 'production_cpu_admission': False})
                    report['captures'][entry['id']].update(status='captured', returncode=0, record=ident(retained), output_sha256=hashlib.sha256(raw).hexdigest())
                    save()
                    outputs[entry['role']], metadata_files[entry['role']] = audio, metadata
                gate = out / (case_id + '-output-identity.json')
                command = [sys.executable, str(HERE / 'validate_cold_stage29.py'), '--case-id', case_id, '--target', value['target'],
                           '--plain-output', str(outputs['uninstrumented']), '--instrumented-output', str(outputs['instrumented']),
                           '--plain-metadata', str(metadata_files['uninstrumented']), '--instrumented-metadata', str(metadata_files['instrumented']), '--output', str(gate)]
                checked = subprocess.run(command, text=True, capture_output=True, timeout=60)
                command_path = out / (case_id + '-identity-command.json')
                write_json(command_path, {'argv': command, 'returncode': checked.returncode, 'stdout': checked.stdout, 'stderr': checked.stderr,
                                          'validator': value['cohort_bindings']['validator'], 'gate': ident(gate) if gate.is_file() else None})
                report['identity_commands'][case_id] = ident(command_path)
                save()
                if not gate.is_file():
                    raise RuntimeError('Partner gate did not produce retained result')
                gate_result = json.loads(gate.read_text())
                report['identity_reports'][case_id] = ident(gate)
                report['identity_outcomes'][case_id] = {'validator_returncode': checked.returncode,
                                                       'json_gate_pass': gate_result.get('pass') is True,
                                                       'pass': checked.returncode == 0 and gate_result.get('pass') is True}
                save()
            report['all_partner_identity_pass'] = (set(report['identity_outcomes']) == set(CASE_IDS) and
                all(item['pass'] for item in report['identity_outcomes'].values()) and len(report['captures']) == 4 and
                all(item.get('returncode') == 0 and item.get('status') == 'captured' for item in report['captures'].values()))
            report['status'] = 'completed_diagnostic_all_partner_identity_pass' if report['all_partner_identity_pass'] else 'failed_partner_identity_retained'
            save()
        read_plan(args.plan)
    except Exception as error:
        report.update(status='failed_retained', error=repr(error))
        save()
        raise
    finally:
        try:
            if remote and directory:
                code, _, error = remote.text('rm -f ' + shlex.join(owned), timeout=60)
                if code:
                    raise RuntimeError(error)
                code, _, error = remote.text('rmdir ' + shlex.quote(directory), timeout=60)
                if code:
                    raise RuntimeError(error)
                report['cleanup'] = 'Exact owned four binaries/metadata and empty device directory removed; local audio_workspace closed'
            elif scratch_path is not None and scratch_path.exists():
                raise RuntimeError('Owned DSP Lab audio workspace remains')
            else:
                report['cleanup'] = 'DSP Lab audio_workspace scopes closed; no synthetic output audio retained'
        except Exception as error:
            report.update(cleanup='Failed retained: ' + repr(error), status='failed_cleanup_retained')
        finally:
            if remote:
                try:
                    remote.close()
                except Exception as error:
                    report.update(remote_close_error=repr(error), status='failed_cleanup_retained')
            report['ended_unix'] = time.time()
            report['finalized_after_cleanup'] = (report['cleanup'] in (
                'DSP Lab audio_workspace scopes closed; no synthetic output audio retained',
                'Exact owned four binaries/metadata and empty device directory removed; local audio_workspace closed')
                and 'remote_close_error' not in report)
            save()
    print(out / 'summary.json')
    if report['status'] != 'completed_diagnostic_all_partner_identity_pass':
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    item = commands.add_parser('plan')
    item.add_argument('--target', choices=('native', 'device'), required=True)
    item.add_argument('--quiet-window', required=True)
    item.add_argument('--native-summary', type=Path)
    item.add_argument('--native-process', type=Path)
    item.add_argument('--output', type=Path, required=True)
    item.set_defaults(func=plan)
    item = commands.add_parser('run')
    item.add_argument('--plan', type=Path, required=True)
    item.add_argument('--quiet-window', required=True)
    item.add_argument('--output', type=Path, required=True)
    item.set_defaults(func=run)
    args = parser.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
