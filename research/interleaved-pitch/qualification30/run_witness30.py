"""Root-reviewed native/ARM actual-member and complete witness-stream checks.

Reuse DSP Lab run_case and the existing verified SDK remote adapter. Run only
the four bound production/off selector4/5 witnesses; no callback timing,
installation/restart, external audio, or new host/transport mechanism.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import io
import json
import shlex
import sys
import tarfile
import time

import numpy as np
from dsp_lab.provenance import write_json
from dsp_lab.workspace import run_case
from interleave30_policy import (
    OUT, STUDY, READY, ready, bound, ident, match, check_engine, arm_authorization,
)


OWN = Path(__file__).resolve()
CONTRACTIONS = ('production', 'off')
SELECTORS = ((4, 'timing_reference'), (5, 'candidate'))
LAYOUT_KEYS = ('actual_member_tracker_size', 'actual_member_tracker_align',
               'RealtimeEngine_size', 'RealtimeEngine_align')


def witness_builds(package):
    """Validate the existing source-bound build receipts without compiling."""
    expected = {role + '-' + target for _, role in SELECTORS for target in ('native', 'arm64')}
    builds = {}
    for contraction in CONTRACTIONS:
        path = OUT / ('witness-build30-' + contraction + '.json')
        value = json.loads(path.read_text())
        if (value.get('schema') != 'voxshift-interleave30-probe-witness-build-v1'
                or value.get('status') != 'built-not-executed'
                or value.get('kind') != 'witness'
                or value.get('contraction') != contraction
                or value.get('dsp_lab') != package
                or value.get('source_binding') != ident(OUT / 'source-binding30.json')
                or value.get('sdk_build') != ident(OUT / 'build30.json')
                or value.get('source') != ident(OUT / 'fixtures/engine30.cpp')
                or set(value.get('builds', {})) != expected):
            raise ValueError('Matching fresh source-bound ' + contraction + ' witness build required')
        for row in value['builds'].values():
            if row.get('returncode') != 0:
                raise ValueError('An actual witness compilation failed')
            match(row['binary'])
        builds[contraction] = {'receipt': ident(path), 'value': value}
    return builds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', choices=('native', 'device'), required=True)
    parser.add_argument('--root-authorization', type=Path)
    args = parser.parse_args()
    if args.target == 'device' and args.root_authorization is None:
        parser.error('--root-authorization is required for device witnesses')
    if args.target == 'native' and args.root_authorization is not None:
        parser.error('--root-authorization is device-only')

    execution = ready()
    binding, package = bound()
    execution_identity = ident(READY)
    source_identity = ident(OUT / 'source-binding30.json')
    authorization = None
    if args.target == 'device':
        authorization = ident(args.root_authorization)
        arm_authorization(authorization)
    builds = witness_builds(package)
    output = OUT / ('native-witness30.json' if args.target == 'native' else 'arm-witness30.json')
    if output.exists():
        raise FileExistsError(output)
    report = {
        'schema': 'voxshift-interleave30-actual-member-witness-v1',
        'study': STUDY, 'target': args.target, 'status': 'running', 'passed': False,
        'dsp_lab': package, 'source_binding': source_identity,
        'execution_binding': execution_identity, 'runner': ident(OWN),
        'sdk_build': ident(OUT / 'build30.json'),
        'builds': {key: value['receipt'] for key, value in builds.items()},
        'witness_source': ident(OUT / 'fixtures/engine30.cpp'),
        'authorization': authorization, 'coordinator_argv': list(sys.argv),
        'started_unix': time.time(), 'runs': {}, 'comparisons': {},
        'cleanup': 'pending', 'cleanup_passed': False, 'finalized_after_cleanup': False,
        'scope': 'Actual selected member/backend/replay/layout/finite model and zero C++ tick/reset allocation '
                 'plus complete production/off witness-stream equality only. No dynamic per-lag SIMD '
                 'execution counter, callback/throughput result, installed-app, listening or default admission.',
    }
    write_json(output, report)
    remote = None
    directory = None
    owned = []
    failure = None
    native_scope_error = False

    def unchanged():
        if ready() != execution or ident(READY) != execution_identity:
            raise ValueError('Execution binding changed during witness stage')
        current_binding, current_package = bound()
        if current_binding != binding or current_package != package or ident(OUT / 'source-binding30.json') != source_identity:
            raise ValueError('Source/package binding changed during witness stage')
        for build in builds.values():
            match(build['receipt'])

    def text(command):
        rc, stdout, stderr = remote.text(command, timeout=60)
        if rc:
            raise RuntimeError('Existing verified SDK operation failed: ' + stderr)
        return stdout

    try:
        if args.target == 'device':
            unchanged()
            adapter = execution['remote_adapter']
            match(adapter)
            spec = importlib.util.spec_from_file_location('voxshift30_existing_verified_sdk', adapter['path'])
            policy = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(policy)
            # The verified adapter expects the frozen parent containing sdk/.
            transport_root = Path(execution['transport_sdk_snapshot'])
            remote = policy.remote_class(transport_root)('192.168.1.20')
            report['remote_adapter'] = adapter
            report['transport_sdk_snapshot'] = str(transport_root)
            report['architecture'] = text('uname -m').strip()
            if report['architecture'] != 'aarch64':
                raise ValueError('Actual MPC ARM64 required')
            created = text('mktemp -d /tmp/voxshift-interleave30-witness.XXXXXX').strip()
            if not created.startswith('/tmp/voxshift-interleave30-witness.') or any(c.isspace() for c in created):
                raise ValueError('Bad exact-owned remote directory')
            directory = created
            owned = [directory + '/' + contraction + '-selector' + str(selector)
                     for contraction in CONTRACTIONS for selector, _ in SELECTORS]
            # Register every exact owned binary before even a partial upload.
            payload = io.BytesIO()
            expected_hashes = {}
            with tarfile.open(fileobj=payload, mode='w') as archive:
                for contraction in CONTRACTIONS:
                    for selector, role in SELECTORS:
                        row = builds[contraction]['value']['builds'][role + '-arm64']['binary']
                        match(row)
                        name = contraction + '-selector' + str(selector)
                        archive.add(row['path'], arcname=name)
                        expected_hashes[name] = row['sha256']
            rc, _, stderr = remote.run('tar -xf - -C ' + shlex.quote(directory),
                                       stdin=payload.getvalue(), timeout=60)
            if rc:
                raise RuntimeError('Existing SDK witness upload failed: ' + stderr)
            text('chmod 755 ' + shlex.join(owned))
            actual = {line.split()[-1].rsplit('/', 1)[-1]: line.split()[0]
                      for line in text('sha256sum ' + shlex.join(owned)).splitlines()}
            if actual != expected_hashes:
                raise ValueError('Transferred ARM witness binary hashes differ')
            report['transferred_binary_hashes'] = actual
            write_json(output, report)

        for contraction in CONTRACTIONS:
            streams = {}
            try:
                for selector, role in SELECTORS:
                    unchanged()
                    run_key = contraction + '-' + str(selector)
                    build_key = role + ('-native' if args.target == 'native' else '-arm64')
                    binary = builds[contraction]['value']['builds'][build_key]['binary']
                    match(binary)
                    if args.target == 'native':
                        argv = [binary['path']]
                        try:
                            result = run_case(argv, capture_output=True, timeout=240)
                        except BaseException as error:
                            native_scope_error = True
                            report['runs'][run_key] = {'argv': argv, 'returncode': None,
                                                       'process_exception': repr(error), 'binary': binary}
                            write_json(output, report)
                            raise
                        actual_argv = list(result.args)
                        rc, raw, stderr_bytes = result.returncode, result.stdout, result.stderr
                        if not isinstance(raw, bytes) or not isinstance(stderr_bytes, bytes):
                            raise ValueError('Native witness must return raw bytes from run_case')
                        stderr = stderr_bytes.decode('utf-8', errors='replace')
                        entry = {'argv': argv, 'actual_argv': actual_argv, 'returncode': rc,
                                 'stderr': stderr, 'stderr_sha256': hashlib.sha256(stderr_bytes).hexdigest(),
                                 'transport': 'dsp_lab.workspace.run_case'}
                    else:
                        argv = [directory + '/' + contraction + '-selector' + str(selector)]
                        command = shlex.join(argv)
                        rc, raw, stderr = remote.run(command, stdin=b'', timeout=240)
                        entry = {'argv': argv, 'remote_command': command, 'returncode': rc,
                                 'stderr': stderr, 'transport': 'existing verified SDK Remote.run'}
                    entry.update(binary=binary, build_key=build_key,
                                 output_bytes=len(raw), output_sha256=hashlib.sha256(raw).hexdigest(),
                                 output_scope='Internally generated rich220 stereo float32 witness; '
                                              'retained in memory only through the same-contraction pair check')
                    report['runs'][run_key] = entry
                    write_json(output, report)
                    if rc != 0:
                        raise ValueError('Actual witness process failed: ' + contraction + '/' + str(selector))
                    if args.target == 'native' and actual_argv != argv:
                        raise ValueError('Actual native witness argv differs')
                    entry['functional'] = json.loads(stderr.splitlines()[-1])
                    check_engine(entry['functional'], selector, args.target)
                    if len(raw) != 11025 * 2 * 4:
                        raise ValueError('Complete 11025-frame stereo float32 witness stream required')
                    audio = np.frombuffer(raw, dtype='<f4').reshape(11025, 2)
                    if not np.isfinite(audio).all():
                        raise ValueError('Witness output is not completely finite')
                    streams[selector] = (raw, audio)
                    entry['finite_shape'] = [11025, 2]
                    write_json(output, report)
                a = report['runs'][contraction + '-4']['functional']
                c = report['runs'][contraction + '-5']['functional']
                layout = {key: {'reference4': a[key], 'candidate5': c[key], 'exact': a[key] == c[key]}
                          for key in LAYOUT_KEYS}
                arrays_equal = bool(np.array_equal(streams[4][1], streams[5][1]))
                bytes_equal = streams[4][0] == streams[5][0]
                layout_exact = all(row['exact'] for row in layout.values())
                comparison = {'array_equal': arrays_equal, 'full_output_bytes_exact': bytes_equal,
                              'finite_stereo_shape': True, 'layout_exact': layout_exact, 'layout': layout,
                              'passed': arrays_equal and bytes_equal and layout_exact}
                report['comparisons'][contraction] = comparison
                write_json(output, report)
                if not comparison['passed']:
                    raise ValueError('Actual selector4/5 complete witness stream or layout differs: ' + contraction)
            finally:
                streams.clear()
                raw = audio = None
        if (set(report['runs']) != {mode + '-' + str(selector) for mode in CONTRACTIONS for selector, _ in SELECTORS}
                or len(report['comparisons']) != 2):
            raise ValueError('All four production/off selector4/5 witnesses are required')
        unchanged()
    except BaseException as error:
        failure = error
        report.update(status='failed_retained', error=repr(error))
    finally:
        cleanup_errors = []
        if remote is not None:
            try:
                if directory is not None:
                    rc, _, stderr = remote.text('rm -f ' + shlex.join(owned), timeout=60)
                    if rc:
                        raise RuntimeError(stderr)
                    rc, _, stderr = remote.text('rmdir ' + shlex.quote(directory), timeout=60)
                    if rc:
                        raise RuntimeError(stderr)
                report['cleanup'] = ('Exact owned witness binaries and empty directory removed'
                                     if directory is not None else 'No accepted remote workspace; existing Remote closed')
            except BaseException as error:
                cleanup_errors.append('Exact-owned cleanup failed: ' + repr(error))
            try:
                remote.close()
            except BaseException as error:
                cleanup_errors.append('Remote close failed: ' + repr(error))
        else:
            report['cleanup'] = ('DSP Lab run_case audio_workspace scopes closed; no generated audio retained'
                                 if args.target == 'native' and not native_scope_error
                                 else 'No remote workspace created' if args.target == 'device'
                                 else 'run_case raised; successful native workspace cleanup not claimed')
        if cleanup_errors:
            report['cleanup'] = '; '.join(cleanup_errors)
            report['cleanup_errors'] = cleanup_errors
            if failure is None:
                failure = RuntimeError(report['cleanup'])
        report['ended_unix'] = time.time()
        report['cleanup_passed'] = not cleanup_errors and not native_scope_error
        report['finalized_after_cleanup'] = True
        report['passed'] = failure is None
        report['status'] = ('passed_actual_source_bound_member_witness'
                            if failure is None else 'failed_retained')
        if failure is not None:
            report['error'] = repr(failure)
        write_json(output, report)
    if failure is not None:
        raise failure
    print(output)


if __name__ == '__main__':
    main()
