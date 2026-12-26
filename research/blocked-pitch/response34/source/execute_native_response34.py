"""Run the first explicitly released native response diagnostic with DSP Lab.

Only the frozen VoxShift recipe and its published runtime environment are used.
No callback timings, private recordings, network, or device operations occur.
"""
from pathlib import Path
import json
import os
import sys
import time
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import run_case

ROOT = Path(__file__).resolve().parent
PYTHON = Path('/private/tmp/voxshift-blocked34-successor-env/bin/python')


def identity(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def main():
    expected = {'package': 'freqheads-dsp-lab', 'version': '1.2.0.dev32',
                'source_commit': 'f3918c06f135b2a4a621f492a584627b6115c55f'}
    if sys.argv[1:] != ['--first-reviewed-native-response']:
        raise ValueError('Explicit first native response action required')
    if Path(sys.prefix).resolve() != PYTHON.parent.parent.resolve() or toolchain() != expected:
        raise ValueError('Use immutable published runtime32 successor environment')
    release_path = ROOT / 'root-source-release34.json'
    release = json.loads(release_path.read_text())
    if release.get('approved') is not True:
        raise ValueError('Reviewed source release required')
    for line in (ROOT / 'root-reviewed-source-sha256.txt').read_text().splitlines():
        expected_hash, relative = line.split('  ', 1)
        if sha256(ROOT / relative) != expected_hash:
            raise ValueError('Reviewed response source changed: ' + relative)
    receipt = ROOT / 'root-native-response-process34.json'
    if receipt.exists() or (ROOT / 'freeze34').exists() or (ROOT / 'response-production34').exists():
        raise FileExistsError('No existing attempt may be overwritten or retried')
    build = json.loads((Path('/private/tmp/voxshift-blocked34-sdk-successor') / 'build34.json').read_text())
    commands = [
        ('prepare', [str(PYTHON), '-B', str(ROOT / 'response34.py'), 'prepare',
                     '--source', str(Path(build['candidate34']['path']) / 'src'),
                     '--reference', '/private/tmp/voxshift-rolling100-087/freeze002',
                     '--output', str(ROOT / 'freeze34')], 180),
        ('production', [str(PYTHON), '-B', str(ROOT / 'freeze34/driver.py'), 'run',
                        '--freeze', str(ROOT / 'freeze34/freeze.json'),
                        '--output', str(ROOT / 'response-production34'),
                        '--contraction', 'production'], 1800),
    ]
    report = {'schema': 'voxshift-blocked34-first-native-response-process-v1',
              'status': 'running', 'runtime': toolchain(),
              'driver': identity(__file__), 'authorization': identity(release_path),
              'started_unix': time.time(), 'steps': [],
              'scope': 'Native response diagnostic only; no CPU, hardware or production admission'}
    write_json(receipt, report)
    try:
        for stage, command, budget in commands:
            log = ROOT / ('root-' + stage + '-response34.log')
            row = {'stage': stage, 'argv': command, 'timeout_seconds': budget,
                   'started_unix': time.time(), 'returncode': None,
                   'finalized_after_run_case_cleanup': False}
            report['steps'].append(row)
            write_json(receipt, report)
            print(json.dumps({'stage': stage, 'state': 'starting'}), flush=True)
            try:
                with log.open('x') as stream:
                    result = run_case(command, stdout=stream, stderr=stream, timeout=budget,
                                      env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1'))
                row.update(returncode=result.returncode, actual_completed_process_args=list(result.args),
                           finalized_after_run_case_cleanup=True)
                if result.returncode != 0 or list(result.args) != command:
                    raise RuntimeError('Native response stage failed; retain first failure without retry')
            finally:
                row['ended_unix'] = time.time()
                if log.is_file():
                    row['log'] = identity(log)
                write_json(receipt, report)
        report['status'] = 'completed_native_response_diagnostic_no_production_admission'
    except BaseException as error:
        report.update(status='failed_first_native_response_retained',
                      error_type=type(error).__name__, error=str(error))
        raise
    finally:
        report['ended_unix'] = time.time()
        summary = ROOT / 'response-production34/summary.json'
        if summary.is_file():
            report['summary'] = identity(summary)
        write_json(receipt, report)
    print(json.dumps({'status': report['status'], 'receipt': str(receipt)}), flush=True)


if __name__ == '__main__':
    main()
