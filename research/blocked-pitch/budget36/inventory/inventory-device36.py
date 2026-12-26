"""Optional explanatory read-only inventory after worker36; root release required.

Existing SDK VerifiedRemote owns SSH and lifecycle. No uploads, probes, timing
cells, settings changes, cmdlines, project data or audio-thread inference.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import os
import sys
import time

ROOT = Path('/private/tmp/voxshift-budget36')
PLAN = ROOT / 'inventory-plan36.json'
HOST = '192.168.1.20'
COMMAND_HASHES = {'CPU-online-topology': '49a2a37a32a26b80d5e136e13e82de008d088fd74cc10a62501a8d6d2cbc096a', 'CPU-policy-thermal': '4e784b4e4ed274c087671e834567d74cd3f5e1fb64f12abfd27d523f8395aed6', 'inventory-shell-scheduler': '1f5e0b83ce140681e229d2165baba2e3d5ac05300eb4b7f16d03b5f2aaa3345c', 'MPC-service-thread-scheduler': 'c02eb320fd756e3e9e95b259bb4e33b8affe8a93c827e324e1783a13b4ca3ec4'}


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ident(path):
    path = Path(path).absolute()
    require(path.is_file() and not path.is_symlink(), 'Regular bound file required')
    return {'path': str(path), 'sha256': digest(path), 'bytes': path.stat().st_size}


def checked(identity):
    require(ident(identity['path']) == identity, 'Bound input changed: ' + identity['path'])
    return json.loads(Path(identity['path']).read_text())


def save(path, value):
    temporary = Path(str(path) + '.writing')
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n')
    temporary.replace(path)


def preflight():
    plan = json.loads(PLAN.read_text())
    require(plan['schema'] == 'voxshift36-readonly-inventory-plan-v1' and plan['host'] == HOST and
            plan['phase_seconds_including_close'] == 45 and plan['minimum_remaining_before_contact_seconds'] == 60,
            'Exact inventory profile required')
    require([x['id'] for x in plan['commands']] == list(COMMAND_HASHES), 'Exact command allowlist required')
    for row in plan['commands']:
        require(hashlib.sha256(row['script'].encode()).hexdigest() == COMMAND_HASHES[row['id']],
                'Read-only command bytes changed')
    for row in [plan['remote_adapter'], plan['ssh_client'], *plan['sdk_python_files'].values()]:
        require(ident(row['path']) == row, 'Bound SDK/verified client changed')
    require(not os.environ.get('MPC_SSH_BIN'), 'SDK SSH override outside profile')
    return plan


def authorization(path, plan, *, initial=False):
    identity = ident(path)
    grant = checked(identity)
    require(grant.get('schema') == 'voxshift36-readonly-inventory-root-release-v1' and
            grant.get('approved') is True and grant.get('host') == HOST and
            grant.get('scope') == 'after-worker-explanatory-readonly-inventory-only' and
            grant.get('plan_sha256') == digest(PLAN) and grant.get('adapter_sha256') == digest(__file__) and
            grant.get('same_coordinated_owner_window_ACKs_valid') is True and
            grant.get('owned_worker_processes_stopped') is True,
            'Exact root release, worker stop and existing coordinated window required')
    keys = ('created_unix', 'expires_unix', 'owner_window_started_unix', 'owner_window_expires_unix')
    require(all(type(grant.get(k)) in (int, float) and math.isfinite(grant[k]) for k in keys),
            'Finite explicit window required')
    start, end = grant['owner_window_started_unix'], grant['owner_window_expires_unix']
    require(start <= grant['created_unix'] < grant['expires_unix'] <= end <= start + 1500,
            'Only the original maximum25-minute window is permitted')
    worker = checked(grant['worker_summary'])
    require(Path(grant['worker_summary']['path']).absolute() == ROOT / 'worker-device36/summary.json' and
            worker.get('finalized') is True and worker.get('SDK_Remote_closed') is True and
            type(worker.get('ended_unix')) in (int, float) and
            start <= worker['ended_unix'] <= grant['created_unix'], 'Worker phase must have ended and closed first')
    now = time.time()
    require(grant['created_unix'] <= now < grant['expires_unix'], 'Inventory release not live')
    if initial and min(end, grant['expires_unix']) - now < 60:
        raise RuntimeError('DEFER: fewer than60 seconds remain; no device contact')
    return identity, grant


def run(args):
    plan = preflight()
    auth_id, grant = authorization(args.release, plan, initial=True)
    # All execution artifacts are local. There are no remote creates/uploads.
    output = ROOT / 'device36-inventory'
    require(not output.exists(), 'Fresh output only; no overwrite or retry')
    with (ROOT / 'inventory-started36.json').open('x') as claim:
        json.dump({'release': auth_id, 'plan': ident(PLAN), 'claimed_unix': time.time()}, claim, indent=2)
    output.mkdir(exist_ok=False)
    begun = time.monotonic()
    deadline = min(begun + 45, begun + grant['expires_unix'] - time.time())
    report = {'schema': 'voxshift36-readonly-inventory-result-v1', 'status': 'running',
              'release': auth_id, 'plan': ident(PLAN), 'adapter': ident(__file__),
              'started_unix': time.time(), 'commands': [],
              'scope': 'Explanatory postmeasurement snapshot only; no timing/admission, current-run frequency causality or audio-thread identity claim.'}
    record = lambda: save(output / 'summary.json', report)
    remote = None
    failure = None
    record()
    try:
        spec = importlib.util.spec_from_file_location('inventory36_existing_VerifiedRemote', plan['remote_adapter']['path'])
        adapter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(adapter)
        sdk = Path(plan['sdk_root'])
        require(adapter.sdk_python_dependencies(sdk) == {name: row['sha256'] for name, row in plan['sdk_python_files'].items()},
                'Exact SDK import closure required')
        Base = adapter.remote_class(sdk)
        class KeyOnlyRemote(Base):
            def _command(self, script):
                built = super()._command(script)
                return [built[0], '-o', 'PreferredAuthentications=publickey', '-o', 'PasswordAuthentication=no',
                        '-o', 'KbdInteractiveAuthentication=no', *built[1:]]
        # Repeat the full60-second requirement immediately before any SDK contact.
        require(authorization(args.release, plan, initial=True) == (auth_id, grant), 'Root release changed')
        remote = KeyOnlyRemote(HOST, password=None)
        require(ident(remote.ssh) == plan['ssh_client'] and remote.password is None, 'Verified SDK key-only client required')
        built = remote._command('true')  # Builds argv/local SDK socket path only; no execution.
        require('StrictHostKeyChecking=yes' in built and not any(x.startswith('UserKnownHostsFile=') for x in built),
                'Existing known-host verification required')
        for command in plan['commands']:
            require(preflight() == plan and authorization(args.release, plan) == (auth_id, grant), 'Profile/release changed')
            remaining = deadline - time.monotonic() - 5  # Existing SDK close may take five seconds.
            require(remaining > 0, 'Bounded inventory budget exhausted')
            row = {'id': command['id'], 'script_sha256': COMMAND_HASHES[command['id']], 'started_unix': time.time()}
            report['commands'].append(row)
            record()
            try:
                rc, stdout, stderr = remote.run(command['script'], timeout=min(8, remaining))
                target = output / (command['id'] + '.stdout.txt')
                target.write_bytes(stdout)
                row.update(returncode=rc, stdout=ident(target), stderr=stderr, ended_unix=time.time())
                record()
                require(rc == 0, 'Read-only inventory command failed; no retry')
            except BaseException as caught:
                row.update(error_type=type(caught).__name__, error=str(caught), ended_unix=time.time(),
                           SDK_timeout_partial_stdout_unavailable=True)
                raise
        report['status'] = 'completed_readonly_snapshot_no_admission_or_audio_thread_inference'
    except BaseException as caught:
        failure = caught
        report.update(status='INCOMPLETE_readonly_inventory_no_retry', error_type=type(caught).__name__, error=str(caught))
    finally:
        if remote is not None:
            try:
                scratch = remote._tmp
                remote.close()
                report['SDK_Remote_closed'] = True
                report['SDK_local_scratch_removed'] = scratch is None or not Path(scratch).exists()
            except BaseException as caught:
                failure = failure or caught
                report['close_error'] = repr(caught)
        report.update(ended_unix=time.time(), elapsed_monotonic_seconds=time.monotonic() - begun, finalized=True)
        report['within45_seconds_including_close'] = report['elapsed_monotonic_seconds'] <= 45
        report['within_original_owner_window'] = report['ended_unix'] <= grant['owner_window_expires_unix']
        if failure or not report['within45_seconds_including_close'] or not report['within_original_owner_window']:
            report['status'] = 'INCOMPLETE_readonly_inventory_no_retry'
        record()
    if failure:
        raise failure
    require(report['within45_seconds_including_close'] and report['within_original_owner_window'], 'Inventory bound exceeded')
    print(output / 'summary.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', required=True, type=Path)
    run(parser.parse_args())
