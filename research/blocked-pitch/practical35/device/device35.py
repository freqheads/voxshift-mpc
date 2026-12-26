"""Source-prepared practical35 ARM adapter; root release required before any I/O.

The SDK VerifiedRemote owns SSH commands/control sockets. DSP Lab owns validated
binary float32 transport, synthetic signals, provenance and local workspaces.
This adapter owns the frozen VoxShift cells, ARM-own output oracle, lifecycle
assertions and exact-owned remote process/file policy. No acvs/audio-device API.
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

import numpy as np
from dsp_lab import hosts
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

HERE = Path(__file__).resolve().parent
NATIVE = Path('/private/tmp/voxshift-practical35-recovery')
NATIVE_PLAN = NATIVE / 'plan35-f391.json'
PLAN_SHA = '2774419e6d742e56418194e867e606ce331130da6eca67d9a51c1d03ac4981e1'
RUNTIME_PIN = 'f3918c06f135b2a4a621f492a584627b6115c55f'
TOOLS_PIN = '7d065ec6b8f28619195fbdfe679d56204a999109'
HEADER_SHA = 'eab4c6fcc70a246f9e73f98b6db35140cdaaa9bcdf92ba2d2250ceff8b5526cb'
HOSTS_SHA = '0aefca4aa115aa2d622566c780513bf60fdf2bbbd270a09e11295691f32302aa'
REMOTE_ADAPTER = Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/comparison/rolling100_arm_functional.py')
SDK = Path('/private/tmp/voxshift-latency2/root/sdk-build014/freeze')
HOST = '192.168.1.20'
RATE, BLOCK = 44100, 128
ROW_COLUMNS = ['wall_seconds', 'process_cpu_seconds', 'cpu_before', 'cpu_after',
               'start_frame', 'scheduled_ns', 'arrival_ns', 'finish_ns',
               'arrival_lateness_ns', 'arrival_deadline_miss',
               'completion_deadline_miss', 'callback_cost_miss']
FILES = ('probe', 'reference.so', 'candidate.so', 'process_guard35.sh',
         'metadata.json', 'process.pid', 'stderr.log', 'cancel')
SOURCE_FILES = ('device35.py', 'process_guard35.sh', 'README.md', 'source-policy35.json')


def require(value, message):
    if not value:
        raise ValueError(message)


def ident(path):
    path = Path(path).resolve(strict=True)
    require(path.is_file() and not path.is_symlink(), 'Regular bound file required')
    return {'path': str(path), 'sha256': sha256(path)}


def checked(identity):
    require(matches(identity), 'Bound file missing or changed: ' + str(identity.get('path') if isinstance(identity, dict) else identity))
    return json.loads(Path(identity['path']).read_text())


def matches(identity, path=None):
    if not isinstance(identity, dict) or not {'path', 'sha256'} <= set(identity) <= {'path', 'sha256', 'bytes'}:
        return False
    source = Path(identity['path']).resolve(strict=True)
    return (path is None or source == Path(path).resolve(strict=True)) and sha256(source) == identity['sha256'] and (
        'bytes' not in identity or source.stat().st_size == identity['bytes'])


def same_identity(first, second):
    return matches(first) and matches(second) and first['sha256'] == second['sha256'] and (
        Path(first['path']).resolve() == Path(second['path']).resolve())


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def freeze_identity():
    path = HERE / 'source-freeze35.json'
    value = json.loads(path.read_text())
    require(set(value['files']) == set(SOURCE_FILES), 'Complete adapter source freeze required')
    for name, digest in value['files'].items():
        require(sha256(HERE / name) == digest, 'Adapter source freeze changed')
    return ident(path)


def inputs(args):
    policy = json.loads((HERE / 'source-policy35.json').read_text())
    require(sha256(NATIVE_PLAN) == PLAN_SHA, 'Frozen f391 native plan changed')
    plan = json.loads(NATIVE_PLAN.read_text())
    require(plan['toolchain']['source_commit'] == RUNTIME_PIN, 'Compiled runtime origin differs')
    for row in plan['source_and_tool_files']:
        require(ident(row['path']) == row, 'Frozen native source/tool changed')
    require(plan['shared']['header']['sha256'] == HEADER_SHA and
            plan['shared']['hosts_module']['sha256'] == HOSTS_SHA, 'Shared native source origins differ')
    for key in ('header', 'hosts_module', 'validation', 'transport_validation',
                'installed_runtime_binding', 'installed_direct_url'):
        require(ident(plan['shared'][key]['path']) == plan['shared'][key], 'Native shared binding changed')
    native = module(NATIVE / 'practical35.py', 'practical35_frozen_fixture_only')
    # Deliberately do not call native.verify_plan(): it requires the old f391
    # interpreter. The new published tool package is a separate provenance domain.
    require(native.current_libraries() == plan['libraries'], 'Qualified SDK32/34 libraries changed')
    declared = [{k: v for k, v in row.items() if k not in ('generated_input_sha256', 'actual_processed_seconds')}
                for row in plan['cases']]
    require(native.declarations() == declared and len(declared) == 15, 'Frozen fifteen cells changed')
    tools_id = {'path': str(Path(args.tools_binding).resolve(strict=True)), 'sha256': args.tools_binding_sha}
    require(same_identity(tools_id, policy['shared_tools']['actual_install_verification']), 'Tools receipt differs from frozen source policy')
    tools = checked(tools_id)
    require(tools.get('schema') == 'voxshift-practical35-published-tools-verification-v1' and
            tools.get('pass') is True and tools.get('package') == 'freqheads-dsp-lab' and
            tools.get('version') == '1.2.0.dev32' and tools.get('toolchain') == toolchain() and
            tools['toolchain'].get('source_commit') == TOOLS_PIN and
            tools.get('editable_or_local_source_fallback') is False and sys.flags.isolated,
            'Actual isolated published practical35 tools required')
    require(Path(sys.prefix).resolve() == Path(tools['prefix']).resolve() and
            Path(sys.executable).resolve() == Path(tools['interpreter']['path']).resolve() and
            sha256(sys.executable) == tools['interpreter']['sha256'], 'Wrong tools interpreter')
    require(matches(tools['direct_url_file']) and
            json.loads(Path(tools['direct_url_file']['path']).read_text()) == tools['direct_url'] and
            tools['direct_url']['vcs_info']['commit_id'] == TOOLS_PIN, 'Actual tools Git origin differs')
    require(matches(tools['hosts_module'], hosts.__file__) and tools['hosts_module']['sha256'] == HOSTS_SHA and
            matches(tools['cadence_header'], get_include() / 'dsp_lab/callback_cadence.hpp') and
            tools['cadence_header']['sha256'] == HEADER_SHA, 'Installed shared helper bytes differ')
    require(tools.get('all15_synthetic_hashes_exact') is True and
            tools['original_header_comparison'].get('all_exact') is True and
            len(tools['synthetic_hashes']) == 15 and
            {row['case']: row['sha256'] for row in tools['synthetic_hashes']} ==
            {case['id']: case['generated_input_sha256'] for case in plan['cases']} and
            all(row['matches_declared'] is True for row in tools['synthetic_hashes']),
            'Published-tool fixture verification differs')
    native_id = ident(args.native_acceptance)
    acceptance = checked(native_id)
    require(acceptance.get('pass') is True and same_identity(acceptance.get('bindings', {}).get('plan'), ident(NATIVE_PLAN)) and
            acceptance.get('counts', {}).get('role_cases') == 30 and
            acceptance.get('counts', {}).get('captures') == 60, 'Completed accepted native60 audit required')
    build_id = ident(args.build)
    require(same_identity(build_id, policy['arm_build']), 'ARM build differs from frozen source policy')
    build = checked(build_id)
    actual = build.get('actual_args', build.get('actual_completed_process_args'))
    require(build.get('pass') is True and build.get('returncode') == 0 and build.get('argv') == actual and
            same_identity(build.get('source'), ident(NATIVE / 'lifecycle35_probe.cpp')) and
            same_identity(build.get('native_plan'), ident(NATIVE_PLAN)) and same_identity(build.get('tools_binding'), tools_id),
            'Actual source-matched ARM build receipt required')
    require(matches(build['binary']), 'ARM probe changed')
    require(matches(build['depfile']) and build.get('all_declared_inputs_unchanged_after_build') is True and
            build.get('libraries_unchanged_after_build') is True, 'ARM physical build inputs must remain bound')
    elf = Path(build['binary']['path']).read_bytes()[:20]
    require(elf[:6] == b'\x7fELF\x02\x01' and int.from_bytes(elf[18:20], 'little') == 183,
            'Little-endian AArch64 ELF probe required')
    return plan, native, tools_id, native_id, build_id, build


def authorization(args, bindings, *, fresh):
    identity = ident(args.root_release)
    value = checked(identity)
    require(value.get('schema') == 'voxshift-practical35-root-device-release-v1' and
            value.get('approved') is True and value.get('scope') == 'device35-30cells-own-arm-oracles-and-paced-only' and
            value.get('host') == HOST and value.get('bindings') == bindings,
            'Exact root release and fresh coordinated window required')
    require(value.get('accepts_frozen_probe_no_partial_rows_on_hard_failure') is True and
            value.get('oracle_label') == 'unpaced output-oracle runs WITH recorded operation clocks',
            'Frozen probe limitations must remain explicit')
    start, end = value.get('created_unix'), value.get('expires_unix')
    require(all(isinstance(x, (int, float)) and math.isfinite(x) for x in (start, end)) and start < end,
            'Finite explicit device window required')
    require(value.get('fresh_coordination_complete') is True and value.get('cleanup_after_expiry_authorized') is True,
            'Root owns coordination and bounded cleanup authority')
    if fresh:
        require(start <= time.time() < end, 'Root device release is not currently valid')
    return identity, value


def observation(meta, case, paced):
    require(meta.get('status') == 'completed' and meta.get('rate') == RATE and meta.get('block') == BLOCK and
            meta.get('frames') == case['frames'] and meta.get('callbacks') == case['frames'] // BLOCK and
            meta.get('in_place') is True and meta.get('latency_samples') == 0 and
            meta.get('paced') is paced and meta.get('elapsed_idles_enabled') is paced and
            meta.get('kind') == case['kind'] and meta.get('event_callback') == case['event_callback'] and
            meta.get('end_callback') == case['end_callback'] and
            meta.get('requested_idle_seconds') == case['nominal_elapsed_idle_seconds'] and
            meta.get('period_nanoseconds_ceil') == 2902495 and
            meta.get('exact_cost_deadline_seconds') == BLOCK / RATE and meta.get('row_columns') == ROW_COLUMNS,
            'Full frozen lifecycle observation contract failed')
    rows = np.asarray(meta['rows'], dtype=np.float64)
    require(rows.shape == (case['frames'] // BLOCK, 12) and np.isfinite(rows).all() and
            np.all(rows[:, 0] > 0) and np.all(rows[:, 1] >= 0) and
            np.all(rows[:, 2:4] >= 0) and np.all(rows[:, 2:] == np.floor(rows[:, 2:])) and
            np.array_equal(rows[:, 4], np.arange(len(rows)) * BLOCK) and
            np.array_equal(rows[:, 11], rows[:, 0] >= BLOCK / RATE), 'Complete finite ARM row stream required')
    if paced:
        require(np.all(rows[:, 6] >= rows[:, 5]) and np.all(rows[:, 7] >= rows[:, 6]) and
                np.array_equal(rows[:, 8], rows[:, 6] - rows[:, 5]) and
                np.array_equal(rows[:, 9], rows[:, 6] >= rows[:, 5] + 2902495) and
                np.array_equal(rows[:, 10], rows[:, 7] >= rows[:, 5] + 2902495), 'Cadence miss types differ')
        expected_rebases = {case['event_callback']} if case['kind'] in ('idle', 'suspend') else set()
        require(all(int(rows[i, 5] - rows[i-1, 5]) == 2902495 for i in range(1, len(rows))
                    if i not in expected_rebases), 'Absolute cadence dropped/rebased an undeclared release')
    else:
        require(not np.any(rows[:, 5:11]), 'Oracle cadence columns must be N/A zeros')
    fp = meta['fp_environment']
    snapshots = [fp[k] for k in ('setup', 'prepared', 'complete')]
    require(fp.get('all_callback_caller_FP_preserved') is True and
            all(x['round_to_nearest'] is True and x['fpcr_available'] is True for x in snapshots) and
            len({(x['rounding'], x['fpcr_hex']) for x in snapshots}) == 1, 'ARM caller FP contract failed')
    lo, hi = np.array([-24,-12,-12,0,0,0,0,0]), np.array([12,12,12,1,2,100,100,1])
    physical = np.array([case['controls'][k] for k in ('Output','Pitch','Formant','Link','Mode','Drive','Mix','Bypass')])
    expected = (physical - lo) / (hi - lo)
    require(meta['controls'] and all(len(x['normalized']) == 8 and
            np.allclose(x['normalized'], expected, rtol=0, atol=1.e-6) for x in meta['controls']), 'Controls changed')
    names = [x['name'] for x in meta['events']]
    expected_names = ['load_controls_prepare'] + {'none': [], 'transport': ['transport_playing_false', 'transport_playing_true'],
        'idle': ['intentional_no_callback_idle'], 'suspend': ['mains_suspend_stop','intentional_no_callback_idle','mains_resume_start']}[case['kind']]
    require(names == expected_names, 'Declared lifecycle events differ')
    for event in meta['events']:
        if event['name'] == 'intentional_no_callback_idle':
            require(event['requested_idle_seconds'] == case['nominal_elapsed_idle_seconds'] and
                    (event['elapsed_idle_seconds'] >= event['requested_idle_seconds'] if paced else True),
                    'Requested elapsed no-callback pause was not observed')
    return {'callback_rows': len(rows), 'operation_cost': {
        'mean_seconds': float(rows[:, 0].mean()), 'p99_seconds': float(np.percentile(rows[:, 0], 99, method='linear')),
        'maximum_seconds': float(rows[:, 0].max()), 'misses_ge_exact_budget': int(np.count_nonzero(rows[:, 11]))},
        'cadence': {'applicable': paced, 'arrival_deadline_misses': int(np.count_nonzero(rows[:, 9])) if paced else None,
                    'completion_deadline_misses': int(np.count_nonzero(rows[:, 10])) if paced else None,
                    'maximum_arrival_lateness_ns': int(rows[:, 8].max()) if paced else None}}


def run(args):
    require(not os.environ.get('MPC_SSH_BIN'), 'SDK SSH override is outside this declared adapter')
    plan, native, tools_id, native_id, build_id, build = inputs(args)
    bindings = {'source_freeze': freeze_identity(), 'native_plan': ident(NATIVE_PLAN), 'tools_binding': tools_id,
                'native_acceptance': native_id, 'arm_build': build_id}
    auth_id, auth = authorization(args, bindings, fresh=True)
    out = Path(args.output).resolve()
    require(not out.exists(), 'Fresh output required; no overwrite or retry')
    require(not (HERE / 'execution-started35.json').exists(), 'First device invocation already claimed')
    out.mkdir(parents=True, exist_ok=False)
    # Target-specific single-use claim: an interrupted/partial claim still
    # prevents retry. Shared write_json intentionally supports replacement.
    with (HERE / 'execution-started35.json').open('x') as claim:
        json.dump({'authorization': auth_id, 'bindings': bindings, 'claimed_unix': time.time()}, claim, indent=2)
    report = {'schema': 'voxshift-practical35-device-result-v1', 'status': 'running', 'bindings': bindings,
              'authorization': auth_id, 'started_unix': time.time(), 'cells': [], 'remote_operations': [],
              'all_requested_cells_completed': False, 'CPU_admission': False, 'audio_retained': False,
              'partial_rows_available_on_hard_failure': False, 'cleanup_passed': False,
              'scope': 'Synthetic standalone SDK elapsed lifecycle diagnostic; no audible/xrun/acvs/project/physical-delay claim.'}
    save = lambda: write_json(out / 'summary.json', report)
    remote = directory = active_wrapper_hash = None
    cleanup_error = failure = None
    remote_local_tmp = None
    local_workspaces = []
    study_end = min(time.monotonic() + 900, time.monotonic() + auth['expires_unix'] - time.time())

    def check_live():
        require(authorization(args, bindings, fresh=True) == (auth_id, auth), 'Root authority changed')
        require(time.monotonic() < study_end - 30, 'Whole-study budget reserves thirty seconds for cleanup')

    def text(command, *, optional=False):
        remaining = study_end - time.monotonic() - 5.  # SDK close owns up to five seconds.
        require(remaining > 0, 'No bounded scalar/cleanup command budget remains')
        rc, stdout, stderr = remote.text(command, timeout=min(10., remaining))
        # Raw row JSON has its own exact retained file. Do not embed repeated
        # multi-megabyte copies in the changing coordinator summary.
        observed = {'stdout': stdout} if len(stdout) <= 4096 else {
            'stdout_bytes_utf8': len(stdout.encode()), 'stdout_sha256_utf8': hashlib.sha256(stdout.encode()).hexdigest(),
            'stdout_retention': 'Complete scalar/row content is retained in the per-capture metadata file.'}
        report['remote_operations'].append({'command': command, 'returncode': rc, **observed, 'stderr': stderr})
        save()
        if not optional:
            require(rc == 0, 'Existing SDK scalar/control operation failed')
        return rc, stdout, stderr

    def stop_owned():
        if directory and active_wrapper_hash:
            command = shlex.join(['/bin/sh', directory+'/process_guard35.sh', 'stop', directory, active_wrapper_hash])
            rc, stdout, stderr = text(command, optional=True)
            require(rc == 0, 'Exact PID/starttime/path cleanup failed: ' + stderr)
            return stdout.strip()
        return 'no_capture_launched'

    def one(case, role, paced, data):
        nonlocal active_wrapper_hash
        check_live()
        tag = case['id']+'-'+role+('-paced' if paced else '-arm-own-oracle')
        argv = [directory+'/probe', directory+'/'+role+'.so', str(RATE), str(BLOCK), directory+'/metadata.json',
                str(case['pitch']), str(case['formant']), case['kind'], str(case['event_callback']),
                str(case['end_callback']), str(case['nominal_elapsed_idle_seconds']), str(int(paced)), str(int(paced))]
        wrapper = ['/bin/sh', directory+'/process_guard35.sh', 'launch', directory, *argv]
        active_wrapper_hash = hashlib.sha256(b'\0'.join(x.encode() for x in wrapper)+b'\0').hexdigest()
        command = 'exec '+shlex.join(wrapper)
        ssh_argv = remote._command('sh -c '+shlex.quote(command))
        timeout = min(125., study_end - time.monotonic() - 30.)
        require(timeout > 0, 'No capture budget remains')
        child = {'argv': argv, 'wrapper_argv': wrapper, 'sdk_ssh_argv': ssh_argv, 'timeout_seconds': timeout,
                 'started_unix': time.time(), 'returncode': None, 'transport': 'VerifiedRemote._command + dsp_lab.hosts.render_float32'}
        row = {'case': case['id'], 'role': role, 'paced': paced, 'elapsed_idles': paced,
               'purpose': 'paced elapsed diagnostic' if paced else 'unpaced output-oracle runs WITH recorded operation clocks',
               'child': child, 'metadata': None, 'status': 'running', 'partial_row_limit': 'Frozen probe writes rows only after normal completion.'}
        report['active_capture'] = {'tag': tag, 'record': str(out/(tag+'.json'))}
        save()
        write_json(out/(tag+'.json'), row)
        result = meta = None
        error = None
        try:
            result = hosts.render_float32(ssh_argv, data, timeout=timeout)
            child.update(returncode=0, exit_evidence='Successful bound render_float32 subprocess.run(check=True) API return; no CompletedProcess returned.')
        except BaseException as caught:
            error = caught
            child.update(error_type=type(caught).__name__, error=str(caught))
            if hasattr(caught, 'returncode'):
                child['returncode'] = caught.returncode
            if hasattr(caught, 'cmd'):
                child['actual_exception_command'] = caught.cmd
            partial = getattr(caught, 'output', None)
            if isinstance(partial, bytes):
                child['partial_stdout'] = {'bytes': len(partial), 'sha256': hashlib.sha256(partial).hexdigest(), 'retained_audio': False}
        finally:
            child['ended_unix'] = time.time()
            try:
                row['process_cleanup'] = stop_owned()
                for name in ('metadata.json', 'stderr.log', 'process.pid'):
                    rc, content, unused = text('cat '+shlex.quote(directory+'/'+name), optional=True)
                    if rc == 0:
                        destination = out/(tag+('.metadata.json' if name == 'metadata.json' else '.'+name.replace('.', '-')+'.txt'))
                        destination.write_text(content)
                        row[name] = ident(destination)
                        if name == 'metadata.json':
                            meta = json.loads(content)
                text('rm -f '+shlex.join([directory+'/'+name for name in ('metadata.json','process.pid','stderr.log','cancel')]))
                active_wrapper_hash = None
            except BaseException as caught:
                row['cleanup_or_metadata_error'] = repr(caught)
                error = error or caught
            row['status'] = 'failed_incomplete' if error else 'transport_completed_pending_gates'
            write_json(out/(tag+'.json'), row)
        if error:
            raise error
        try:
            require(meta is not None, 'No completed metadata was returned')
            row['metrics'] = observation(meta, case, paced)
            row['output'] = {'sha256': native.digest(result), 'frames': len(result), 'channels': 2}
            row['status'] = 'completed_observation'
        except BaseException as caught:
            row.update(status='failed_observation_gate_INCOMPLETE', error_type=type(caught).__name__, error=str(caught))
            raise
        finally:
            write_json(out/(tag+'.json'), row)
        return result, meta, row, ident(out/(tag+'.json'))

    save()
    try:
        adapter = module(REMOTE_ADAPTER, 'practical35_existing_VerifiedRemote')
        policy = json.loads((HERE/'source-policy35.json').read_text())
        require(ident(REMOTE_ADAPTER) == policy['remote_adapter'] and
                adapter.sdk_python_dependencies(SDK) == policy['sdk_python_files'], 'Bound SDK transport changed')
        Base = adapter.remote_class(SDK)
        class KeyOnlyRemote(Base):
            def _command(self, command):
                built = super()._command(command)
                return [built[0], '-o', 'PreferredAuthentications=publickey', '-o', 'PasswordAuthentication=no',
                        '-o', 'KbdInteractiveAuthentication=no', *built[1:]]
        remote = KeyOnlyRemote(HOST, password=None)
        require(remote.password is None and matches(policy['ssh_client'], remote.ssh), 'Bound SDK client with SSH key authentication only')
        check_live()
        require(text('uname -m')[1].strip() == 'aarch64', 'Actual AArch64 execution required')
        # Capability check only; never opens an audio device or inspects a project.
        text('set -eu; for name in awk readlink sha256sum tar chmod rm rmdir sleep mktemp kill; do command -v "$name" >/dev/null || exit 127; done; test -r /proc/self/stat')
        created = text('mktemp -d /tmp/voxshift-practical35.XXXXXX')[1].strip()
        suffix = created.removeprefix('/tmp/voxshift-practical35.')
        require(created.startswith('/tmp/voxshift-practical35.') and len(suffix) >= 6 and suffix.isascii() and suffix.isalnum(), 'Invalid owned directory')
        directory = created
        require(text('cd '+shlex.quote(directory)+' && pwd -P')[1].strip() == directory,
                'Owned temporary directory must have the exact physical path used by process checks')
        report['remote_directory'] = directory
        report['owned_remote_paths'] = [directory+'/'+name for name in FILES]
        save()
        transferred = {'probe': build['binary'], **{role+'.so': plan['libraries'][role]['artifacts']['arm64'] for role in ('reference','candidate')},
                       'process_guard35.sh': ident(HERE/'process_guard35.sh')}
        payload = io.BytesIO()
        with tarfile.open(fileobj=payload, mode='w') as archive:
            for name, identity in transferred.items():
                require(matches(identity), 'Upload input changed')
                archive.add(identity['path'], arcname=name, recursive=False)
        check_live()
        rc, unused, stderr = remote.run('tar -xf - -C '+shlex.quote(directory), stdin=payload.getvalue(),
                                       timeout=min(20., study_end-time.monotonic()-30.))
        report['remote_operations'].append({'command': 'tar -xf - -C '+shlex.quote(directory), 'returncode': rc,
            'stderr': stderr, 'payload_sha256': hashlib.sha256(payload.getvalue()).hexdigest()})
        require(rc == 0, 'Exact-owned upload failed')
        text('chmod 700 '+shlex.join([directory+'/'+name for name in transferred]))
        def verify_remote_hashes():
            actual = {line.split()[-1].rsplit('/',1)[-1]: line.split()[0]
                      for line in text('sha256sum '+shlex.join([directory+'/'+name for name in transferred]))[1].splitlines()}
            require(actual == {name: identity['sha256'] for name, identity in transferred.items()}, 'Transferred exact hash mismatch')
            return actual
        report['transferred_hashes_before'] = verify_remote_hashes()
        for case in plan['cases']:
            with audio_workspace() as scratch:
                local_workspaces.append(scratch)
                data = native.source(case)
                require(native.digest(data) == case['generated_input_sha256'], 'Frozen synthetic input changed')
                for role in ('reference', 'candidate'):
                    require(inputs(args)[0] == plan, 'Bound local inputs changed between cells')
                    oracle, own_meta, own_row, own_id = one(case, role, False, data)
                    timed, timed_meta, timed_row, timed_id = one(case, role, True, data)
                    exact_output = oracle.astype('<f4').tobytes() == timed.astype('<f4').tobytes()
                    exact_controls = own_meta['controls'] == timed_meta['controls']
                    exact_fp = own_meta['fp_environment'] == timed_meta['fp_environment']
                    cell = {'case': case['id'], 'role': role, 'arm_own_oracle': own_id, 'paced_observation': timed_id,
                            'complete_output_bytes_exact': exact_output, 'controls_exact': exact_controls,
                            'caller_FP_exact': exact_fp, 'metrics': timed_row['metrics'],
                            'compared_before_audio_workspace_close': True, 'audio_retained': False}
                    report['cells'].append(cell)
                    save()
                    require(exact_output and exact_controls and exact_fp, 'ARM timed OWN full output/control/FP mismatch')
                    del oracle, own_meta, own_row, timed, timed_meta, timed_row
                del data
            report['last_local_workspace_removed'] = not scratch.exists()
            require(report['last_local_workspace_removed'], 'Owned local workspace remains')
        report['transferred_hashes_after'] = verify_remote_hashes()
        require(len(report['cells']) == 30, 'Every declared role/case is required')
        report.update(status='completed_descriptive_practical35_all30_cells_no_app_admission', all_requested_cells_completed=True)
    except BaseException as caught:
        failure = caught
        report.update(status='INCOMPLETE_hard_failure_retained_no_retry', error_type=type(caught).__name__, error=str(caught))
    finally:
        if remote:
            try:
                if directory:
                    report['final_process_cleanup'] = stop_owned()
                    text('rm -f '+shlex.join([directory+'/'+name for name in FILES]))
                    text('rmdir '+shlex.quote(directory))
                    report['exact_owned_remote_directory_removed'] = True
                else:
                    report['exact_owned_remote_directory_removed'] = None
            except BaseException as caught:
                cleanup_error = caught
                report['remote_cleanup_error'] = repr(caught)
                report['retained_remote_directory_requires_root_review'] = directory
            remote_local_tmp = remote._tmp
            try:
                remote.close()
                report['SDK_Remote_closed'] = True
                report['SDK_local_scratch_removed'] = remote_local_tmp is None or not Path(remote_local_tmp).exists()
                require(report['SDK_local_scratch_removed'], 'SDK SSH scratch remains')
            except BaseException as caught:
                cleanup_error = cleanup_error or caught
                report['SDK_close_error'] = repr(caught)
        report['cleanup_passed'] = cleanup_error is None
        report['local_workspaces'] = [{'path': str(path), 'removed': not path.exists()} for path in local_workspaces]
        report['all_local_workspaces_removed'] = all(row['removed'] for row in report['local_workspaces'])
        if not report['all_local_workspaces_removed']:
            cleanup_error = cleanup_error or RuntimeError('An owned local workspace remains')
            report['cleanup_passed'] = False
        report['finalized_after_cleanup'] = True
        report['ended_unix'] = time.time()
        if cleanup_error:
            report.update(status='INCOMPLETE_cleanup_failure_retained', all_requested_cells_completed=False)
        save()
    if failure:
        raise failure
    if cleanup_error:
        raise cleanup_error
    print(out/'summary.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tools-binding', required=True)
    parser.add_argument('--tools-binding-sha', required=True)
    parser.add_argument('--native-acceptance', required=True)
    parser.add_argument('--build', default=str(HERE/'arm-build35.json'))
    parser.add_argument('--root-release', required=True)
    parser.add_argument('--output', required=True)
    run(parser.parse_args())
