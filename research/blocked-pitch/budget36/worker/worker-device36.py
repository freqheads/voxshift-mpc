"""Frozen VoxShift36 worker-component profile over existing SDK VerifiedRemote.

Source preparation is not device authority. Root reviews this file and the plan,
then supplies a fresh release after the pilot has finalized and cleaned up. No
pilot timing value gates this independent component comparison. No audio, DSP
render, plugin library, installation, app restart or retry is performed here.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import io
import json
import math
import os
import shlex
import sys
import tarfile
import time

ROOT = Path('/private/tmp/voxshift-budget36')
PLAN = ROOT / 'worker-device-plan36.json'
HOST = '192.168.1.20'
PHASE_SECONDS = 180
CLEANUP_RESERVE_SECONDS = 35
SEQUENCE = [['--sync', '6'], ['--async', '6'], ['--async', '6'],
            ['--sync', '6'], ['--sync', '6'], ['--async', '6']]
ARTIFACTS = ('stdout.jsonl', 'stderr.log', 'process.pid', 'cancel')
REMOTE_FILES = ('worker36', 'guard.sh', *ARTIFACTS)


class Deferred(RuntimeError):
    """The original owner window cannot contain the entire bounded phase."""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def ident(path):
    path = Path(path).absolute()
    require(path.is_file() and not path.is_symlink(), 'Regular nonsymlink file required: ' + str(path))
    return {'path': str(path), 'sha256': digest(path), 'bytes': path.stat().st_size}


def matches(identity):
    return isinstance(identity, dict) and ident(identity['path']) == identity


def read_bound(identity):
    require(matches(identity), 'Bound file changed: ' + str(identity.get('path')))
    return json.loads(Path(identity['path']).read_text())


def write_json(path, value):
    temporary = Path(str(path) + '.writing')
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n')
    temporary.replace(path)


def preflight():
    plan = json.loads(PLAN.read_text())
    require(plan['schema'] == 'voxshift36-worker-device-plan-v1' and
            plan['host'] == HOST and plan['sequence'] == SEQUENCE and
            plan['phase_seconds_including_cleanup'] == PHASE_SECONDS and
            plan['owner_window_max_seconds'] == 1500 and
            plan['upload_names'] == ['worker36', 'guard.sh'], 'Frozen worker plan changed')
    for item in [plan['binary'], plan['source'], plan['build_receipt'], plan['guard'],
                 plan['remote_adapter'], plan['ssh_client'], *plan['sdk_python_files'].values(),
                 *plan['current_header_bindings']]:
        require(matches(item), 'Declared input changed: ' + str(item.get('path')))
    build = read_bound(plan['build_receipt'])
    require(build['source_sha256'] == plan['source']['sha256'] and
            build['arm_sha256'] == plan['binary']['sha256'] and
            build['native_exit'] == build['check_exit'] == build['arm_exit'] == 0,
            'Successful period-fixed source/build/check receipt required')
    check = json.loads(build['check_stdout'])
    require(check.get('schema') == 'voxshift-worker36-check-v1' and check.get('pass') is True,
            'Recorded native semantic check required')
    elf = Path(plan['binary']['path']).read_bytes()[:20]
    require(elf[:6] == b'\x7fELF\x02\x01' and int.from_bytes(elf[18:20], 'little') == 183,
            'Little-endian AArch64 ELF required')
    require(not os.environ.get('MPC_SSH_BIN'), 'SDK SSH override is outside this profile')
    return plan


def release(path, plan, *, initial=False):
    identity = ident(path)
    grant = read_bound(identity)
    require(grant.get('schema') == 'voxshift36-worker-root-release-v1' and
            grant.get('approved') is True and grant.get('host') == HOST and
            grant.get('scope') == 'after-pilot-independent-worker-component-check-plus-frozen-six' and
            grant.get('plan_sha256') == digest(PLAN) and
            grant.get('adapter_sha256') == digest(__file__) and
            grant.get('binary_sha256') == plan['binary']['sha256'] and
            grant.get('guard_sha256') == plan['guard']['sha256'] and
            grant.get('owners_fresh_ACK_complete') is True and
            grant.get('cleanup_after_expiry_authorized') is True and
            grant.get('accepts_buffered_rows_on_hard_failure') is True,
            'Exact root release, fresh device coordination and failure limitations required')
    keys = ('created_unix', 'expires_unix', 'owner_window_started_unix', 'owner_window_expires_unix')
    require(all(type(grant.get(k)) in (int, float) and math.isfinite(grant[k]) for k in keys),
            'Explicit finite owner window required')
    start, end = grant['owner_window_started_unix'], grant['owner_window_expires_unix']
    require(start <= grant['created_unix'] < grant['expires_unix'] <= end <= start + 1500,
            'Worker must remain inside the same maximum 25-minute owner window')
    pilot = read_bound(grant['pilot_summary'])
    require(Path(grant['pilot_summary']['path']).absolute() == ROOT / 'device36-pilot/summary.json' and
            pilot.get('finalized') is True and pilot.get('cleanup_passed') is True and
            type(pilot.get('ended_unix')) in (int, float) and
            start <= pilot['ended_unix'] <= grant['created_unix'],
            'Pilot must have ended with cleanup before worker phase; no timing-pass condition')
    now = time.time()
    require(grant['created_unix'] <= now < grant['expires_unix'], 'Root release is not currently live')
    if initial and min(end, grant['expires_unix']) - now < PHASE_SECONDS:
        raise Deferred('DEFER: fewer than 180 seconds remain in the original owner window; no device contact')
    return identity, grant


def load_module(path):
    spec = importlib.util.spec_from_file_location('worker36_existing_remote_profile', path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def validate_jsonl(raw, arguments):
    # Retention happens before validation. No callback is filtered or discarded.
    text = raw.decode('utf-8', 'strict')
    lines = text.splitlines()
    require(lines and all(lines), 'Nonempty complete JSONL lines required')
    values = [json.loads(line, parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x))) for line in lines]
    if arguments == ['--check']:
        require(len(values) == 1 and values[0].get('schema') == 'voxshift-worker36-check-v1' and
                values[0].get('pass') is True, 'Actual ARM correctness check failed')
        return {'records': 1, 'check': values[0]}
    mode = arguments[0].removeprefix('--')
    count = math.ceil(6 * 44100 / 128)
    require(len(values) == count + 2 and values[0].get('type') == 'metadata' and
            values[-1].get('type') == 'summary', 'Every callback plus metadata/summary required')
    meta, summary = values[0], values[-1]
    require(meta.get('schema') == 'voxshift-worker36-analysis-component-v1' and
            meta.get('mode') == mode and meta.get('rate') == 44100 and meta.get('frames') == 128 and
            meta.get('period_ns') == 2902495 and
            meta.get('input_capacity') == 2 and meta.get('output_capacity') == 4 and
            meta.get('worker_idle_poll_us') == 100 and summary.get('callbacks') == count,
            'Frozen component cadence/capacity contract changed')
    callbacks = values[1:-1]
    require(all(row.get('type') == 'callback' and row.get('index') == i and
                row.get('source_end') == (i + 1) * 128 for i, row in enumerate(callbacks)),
            'Callback sequence missing/reordered; no startup rows may be removed')
    # Misses, drops, stale/coverage/age values remain observations, never retry gates.
    return {'records': len(values), 'callback_rows': count, 'metadata': meta, 'summary': summary}


def run(args):
    plan = preflight()
    auth_identity, grant = release(args.release, plan, initial=True)
    out = ROOT / 'worker-device36'
    require(not out.exists(), 'Fresh worker output required; no overwrite or retry')
    claim = ROOT / 'worker-device-started36.json'
    with claim.open('x') as stream:
        json.dump({'release': auth_identity, 'plan': ident(PLAN), 'claimed_unix': time.time()}, stream, indent=2)
    out.mkdir(exist_ok=False)
    begun = time.monotonic()
    deadline = min(begun + PHASE_SECONDS, begun + grant['owner_window_expires_unix'] - time.time())
    report = {'schema': 'voxshift36-worker-device-result-v1', 'status': 'running',
              'release': auth_identity, 'plan': ident(PLAN), 'adapter': ident(__file__),
              'started_unix': time.time(), 'runs': [], 'remote_operations': [],
              'pilot_timing_pass_required': False, 'all_six_runs_complete': False,
              'scope': 'Standalone analysis component only; no DSP/audio renderer, plugin, complete callback, xrun, audio latency or CPU admission claim.',
              'buffered_row_limit': 'Worker emits rows after normal completion. Hard kill can leave zero/partial JSONL; all available bytes retained; no retry.'}
    save = lambda: write_json(out / 'summary.json', report)
    remote = directory = active = None
    failure = cleanup_error = None
    process_stop_verified = True
    current_run_evidence = None

    def remaining(maximum, *, cleanup=False):
        limit = deadline - time.monotonic() - 5  # SDK close has a five-second timeout.
        if not cleanup:
            limit -= CLEANUP_RESERVE_SECONDS
            require(release(args.release, plan) == (auth_identity, grant), 'Root release changed')
        require(limit > 0, 'Bounded worker phase budget exhausted')
        return min(maximum, limit)

    def command(script, *, stdin=None, maximum=10, optional=False, cleanup=False, raw_path=None):
        entry = {'script': script, 'started_unix': time.time()}
        report['remote_operations'].append(entry)
        save()
        try:
            rc, stdout, stderr = remote.run(script, stdin=stdin, timeout=remaining(maximum, cleanup=cleanup))
            # SDK run returns bytes; no separate SSH/subprocess path is used.
            if raw_path is not None:
                raw_path.write_bytes(stdout)
                entry['retained_stdout'] = ident(raw_path)
            else:
                entry['stdout'] = stdout.decode('utf-8', 'replace') if len(stdout) <= 4096 else {
                    'bytes': len(stdout), 'sha256': hashlib.sha256(stdout).hexdigest()}
            entry.update(returncode=rc, stderr=stderr)
            if not optional:
                require(rc == 0, 'Existing SDK remote command failed: ' + script)
            return rc, stdout, stderr
        except BaseException as caught:
            entry.update(error_type=type(caught).__name__, error=str(caught),
                         partial_stdout_unavailable_from_SDK_timeout=True)
            raise
        finally:
            entry['ended_unix'] = time.time()
            save()

    def stop_owned():
        nonlocal process_stop_verified
        if active is not None:
            process_stop_verified = False
            rc, stdout, stderr = command(shlex.join(['/bin/sh', directory + '/guard.sh', 'stop', directory, active]),
                                         maximum=8, cleanup=True, optional=True)
            require(rc == 0, 'Exact-owned process stop not verified: ' + repr((rc, stdout, stderr)))
            process_stop_verified = stdout.strip() != b'cancelled_before_published_pid'
            # A timed-out SSH shell may not have reached PID publication yet.
            # Keep its cancellation sentinel and directory if that race cannot
            # be closed; deleting cancel could permit a delayed launch.
            return {'returncode': rc, 'stdout': stdout.decode('utf-8', 'replace'),
                    'stderr': stderr, 'published_process_identity_verified_or_gone': process_stop_verified}
        return {'not_launched': True}

    def one(index, arguments):
        nonlocal active, process_stop_verified, current_run_evidence
        require(preflight() == plan, 'Local bound inputs changed between runs')
        remaining(1)
        tag = '00-arm-check' if index == 0 else f'{index:02d}-' + arguments[0].removeprefix('--') + '-6'
        argv = [directory + '/worker36', *arguments]
        wrapper = ['/bin/sh', directory + '/guard.sh', 'launch', directory, *argv]
        active = hashlib.sha256(b'\0'.join(x.encode() for x in wrapper) + b'\0').hexdigest()
        process_stop_verified = False
        row = {'tag': tag, 'arguments': arguments, 'argv': argv, 'wrapper': wrapper,
               'expected_wrapper_cmdline_sha256': active, 'status': 'running', 'started_unix': time.time()}
        current_run_evidence = {'tag': tag, 'retention_complete': False,
                                'stop_or_retention_failed': False,
                                'required_remote_paths': [directory + '/' + name for name in ('stdout.jsonl', 'stderr.log', 'process.pid')],
                                'retained_remote_paths': [],
                                'pending_remote_paths': [directory + '/' + name for name in ('stdout.jsonl', 'stderr.log', 'process.pid')]}
        row['evidence_retention'] = current_run_evidence
        report['current_run_evidence'] = current_run_evidence
        report['runs'].append(row)
        save()
        error = None
        raw_file = out / (tag + '.jsonl')
        try:
            rc, unused, unused_err = command('exec ' + shlex.join(wrapper), maximum=35, optional=True)
            row['returncode'] = rc
            require(rc == 0, 'Worker check/run hard failure; frozen sequence aborts without retry')
        except BaseException as caught:
            error = caught
            row.update(error_type=type(caught).__name__, error=str(caught))
        finally:
            try:
                row['process_stop'] = stop_owned()
                require(process_stop_verified, 'Stable exact-owned stop required before spool retention')
                for name in ('stdout.jsonl', 'stderr.log', 'process.pid'):
                    target = raw_file if name == 'stdout.jsonl' else out / (tag + '.' + name)
                    rc, raw, unused = command('cat ' + shlex.quote(directory + '/' + name),
                                             maximum=10, optional=True, cleanup=True, raw_path=target)
                    row[name] = {'returncode': rc, 'file': ident(target)}
                    require(rc == 0, 'Remote evidence spool not fully retrieved: ' + directory + '/' + name)
                    current_run_evidence['retained_remote_paths'].append(directory + '/' + name)
                    current_run_evidence['pending_remote_paths'].remove(directory + '/' + name)
                current_run_evidence['retention_complete'] = not current_run_evidence['pending_remote_paths']
                # Always stop first. Delete only exact-owned per-run artifacts.
                require(process_stop_verified and current_run_evidence['retention_complete'] and
                        not current_run_evidence['stop_or_retention_failed'],
                        'Stable stop and complete evidence retention must precede artifact cleanup')
                command('rm -f ' + shlex.join([directory + '/' + name for name in ARTIFACTS]), cleanup=True)
                active = None
            except BaseException as caught:
                error = error or caught
                row['cleanup_or_retention_error'] = repr(caught)
                current_run_evidence['stop_or_retention_failed'] = True
                current_run_evidence['retention_complete'] = False
                report['pending_remote_evidence_paths'] = list(current_run_evidence['pending_remote_paths'])
                report['preserved_remote_paths'] = [directory + '/' + name for name in REMOTE_FILES]
                report['retained_remote_directory_requires_root_review'] = directory
            row.update(status='failed_incomplete_retained' if error else 'transport_completed', ended_unix=time.time())
            save()
        if error is not None:
            raise error
        try:
            row['observation'] = validate_jsonl(raw_file.read_bytes(), arguments)
            row['status'] = 'completed_observation'
        except BaseException as caught:
            row.update(status='failed_jsonl_contract_retained', error_type=type(caught).__name__, error=str(caught))
            raise
        finally:
            save()

    save()
    try:
        adapter = load_module(plan['remote_adapter']['path'])
        sdk = Path(plan['sdk_root'])
        require(adapter.sdk_python_dependencies(sdk) == {
            name: item['sha256'] for name, item in plan['sdk_python_files'].items()}, 'SDK import closure changed')
        Base = adapter.remote_class(sdk)
        class KeyOnlyRemote(Base):
            # Same existing target-specific hardening as practical35; SDK owns transport.
            def _command(self, script):
                built = super()._command(script)
                return [built[0], '-o', 'PreferredAuthentications=publickey',
                        '-o', 'PasswordAuthentication=no', '-o', 'KbdInteractiveAuthentication=no', *built[1:]]
        remote = KeyOnlyRemote(HOST, password=None)
        require(remote.password is None and ident(remote.ssh) == plan['ssh_client'], 'Bound SDK SSH client required')
        ssh_argv = remote._command('true')
        require('StrictHostKeyChecking=yes' in ssh_argv and
                not any(x.startswith('UserKnownHostsFile=') for x in ssh_argv),
                'Existing known-host verification required')
        require(command('uname -m')[1].strip() == b'aarch64', 'Actual ARM64 target required')
        command('set -eu; for name in awk readlink sha256sum tar chmod rm rmdir sleep mktemp kill cat; do command -v "$name" >/dev/null || exit 127; done; test -r /proc/self/stat')
        made = command('mktemp -d /tmp/voxshift-worker36.XXXXXX')[1].decode('ascii').strip()
        suffix = made.removeprefix('/tmp/voxshift-worker36.')
        require(made.startswith('/tmp/voxshift-worker36.') and len(suffix) == 6 and suffix.isascii() and suffix.isalnum(),
                'Exact-owned mktemp directory required')
        directory = made
        require(command('cd ' + shlex.quote(directory) + ' && pwd -P')[1].decode().strip() == directory,
                'Exact physical owned path required')
        report['owned_remote_directory'] = directory
        report['owned_remote_paths'] = [directory + '/' + name for name in REMOTE_FILES]
        uploads = {'worker36': plan['binary'], 'guard.sh': plan['guard']}
        report['uploads'] = uploads
        payload = io.BytesIO()
        with tarfile.open(fileobj=payload, mode='w') as archive:
            for name, item in uploads.items():
                require(matches(item), 'Upload file changed')
                archive.add(item['path'], arcname=name, recursive=False)
        command('tar -xf - -C ' + shlex.quote(directory), stdin=payload.getvalue(), maximum=15)
        command('chmod 700 ' + shlex.join([directory + '/' + name for name in uploads]))
        def verify_uploads():
            stdout = command('sha256sum ' + shlex.join([directory + '/' + name for name in uploads]))[1]
            got = {line.split()[-1].rsplit('/', 1)[-1]: line.split()[0] for line in stdout.decode('ascii').splitlines()}
            require(got == {name: item['sha256'] for name, item in uploads.items()}, 'Uploaded bytes differ')
            return got
        report['upload_hashes_before'] = verify_uploads()
        one(0, ['--check'])  # Actual ARM correctness FIRST, never a local/native substitute.
        for index, arguments in enumerate(SEQUENCE, 1):
            one(index, arguments)
        report['upload_hashes_after'] = verify_uploads()
        report.update(status='completed_independent_component_observations_no_plugin_admission', all_six_runs_complete=True)
    except BaseException as caught:
        failure = caught
        report.update(status='INCOMPLETE_hard_failure_retained_no_retry', error_type=type(caught).__name__, error=str(caught))
    finally:
        if remote is not None:
            try:
                report['final_process_stop'] = stop_owned()
                if directory is not None:
                    require(process_stop_verified, 'Refuse cleanup before exact-owned stop')
                    # A later successful stop never repairs failed spool retrieval.
                    # Keep cancel and the owned directory until root retains/reviews
                    # every pending stdout/stderr/PID spool; no destructive retry.
                    require(current_run_evidence is None or (
                        current_run_evidence['retention_complete'] and
                        not current_run_evidence['stop_or_retention_failed']),
                        'Refuse cleanup of unretained remote evidence: ' +
                        repr(current_run_evidence['pending_remote_paths'] if current_run_evidence else []))
                    command('rm -f ' + shlex.join([directory + '/' + name for name in REMOTE_FILES]), cleanup=True)
                    command('rmdir ' + shlex.quote(directory), cleanup=True)
                    report['owned_remote_directory_removed'] = True
            except BaseException as caught:
                cleanup_error = caught
                report.update(cleanup_error=repr(caught), retained_remote_directory_requires_root_review=directory)
                if directory is not None:
                    report['preserved_remote_paths'] = [directory + '/' + name for name in REMOTE_FILES]
                    report['pending_remote_evidence_paths'] = list(
                        current_run_evidence['pending_remote_paths']) if current_run_evidence else []
            # Stop was attempted above before closing the SDK control connection.
            try:
                scratch = remote._tmp
                remote.close()
                report['SDK_Remote_closed'] = True
                report['SDK_local_scratch_removed'] = scratch is None or not Path(scratch).exists()
            except BaseException as caught:
                cleanup_error = cleanup_error or caught
                report['SDK_close_error'] = repr(caught)
        report.update(ended_unix=time.time(), elapsed_monotonic_seconds=time.monotonic() - begun,
                      cleanup_passed=cleanup_error is None, finalized=True)
        report['whole_phase_within_180_seconds'] = report['elapsed_monotonic_seconds'] <= PHASE_SECONDS
        report['within_original_owner_window'] = report['ended_unix'] <= grant['owner_window_expires_unix']
        if cleanup_error is not None or not report['whole_phase_within_180_seconds'] or not report['within_original_owner_window']:
            report.update(status='INCOMPLETE_cleanup_or_phase_bound_failure_retained', all_six_runs_complete=False)
        save()
    if failure is not None:
        raise failure
    if cleanup_error is not None:
        raise cleanup_error
    require(report['whole_phase_within_180_seconds'] and report['within_original_owner_window'],
            'Worker phase exceeded its 180-second/original owner-window bound')
    print(out / 'summary.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preflight', action='store_true', help='Local source/hash validation only; no SDK import or network')
    parser.add_argument('--release', type=Path)
    parsed = parser.parse_args()
    if parsed.preflight:
        require(parsed.release is None, 'Preflight does not accept a release or execute the phase')
        preflight()
        print(json.dumps({'local_preflight_pass': True, 'device_contacted': False, 'performance_run': False}))
    else:
        require(parsed.release is not None, 'Root release required')
        try:
            run(parsed)
        except Deferred as caught:
            print(json.dumps({'status': 'DEFER', 'reason': str(caught), 'device_contacted': False}))
            sys.exit(3)
