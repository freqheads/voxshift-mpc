"""Run consumer build guards and established Studio preservation checks."""
from pathlib import Path
import json
import os
import sys
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import run_case

ROOT = Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')
OUT = Path('/private/tmp/voxshift-blocked34-delivery/local-checks')
CXX = '/private/tmp/dsp-lab-magnitude25-tools/c++'
PIN = 'f3918c06f135b2a4a621f492a584627b6115c55f'


def state():
    files = [*sorted((ROOT / 'plugins/VoxShift/src').iterdir()),
             ROOT / 'tests/test_fft_pitch_backend.py',
             ROOT / 'tests/test_blocked_pitch_backend.py',
             ROOT / 'tests/runtime_reuse.py', ROOT / 'tests/runtime_reuse_probe.cpp',
             ROOT / 'requirements-build.txt', ROOT / 'requirements-dsp-lab.txt']
    return {'consumer': {str(p): sha256(p) for p in files if p.is_file()},
            'package': toolchain(),
            'headers60': {p.name: sha256(p) for p in (get_include() / 'dsp_lab').glob('*.hpp')},
            'compiler_wrapper_sha256': sha256(CXX)}


def main():
    OUT.mkdir(exist_ok=False)
    before = state()
    assert before['package']['source_commit'] == PIN and len(before['headers60']) == 60
    report = {'schema': 'voxshift-blocked34-local-consumer-checks-v1',
              'status': 'running', 'driver_sha256': sha256(__file__),
              'before': before, 'steps': [],
              'scope': 'Compile guards and established ordinary Studio preservation; no device, CPU timing, installation or default promotion.'}
    path = OUT / 'receipt.json'
    write_json(path, report)
    commands = [
        ('pitch-compile-guards', [sys.executable, '-B', '-m', 'unittest', 'discover',
                                 '-s', str(ROOT / 'tests'), '-p', 'test_*pitch_backend.py', '-v']),
        ('studio-preservation-production', [sys.executable, '-B', str(ROOT / 'tests/runtime_reuse.py'),
                                           '--compiler', CXX, '--output', str(OUT / 'studio-production.json')]),
        ('studio-preservation-off', [sys.executable, '-B', str(ROOT / 'tests/runtime_reuse.py'),
                                    '--compiler', CXX, '--fp-contract', 'off',
                                    '--output', str(OUT / 'studio-off.json')]),
    ]
    try:
        for label, command in commands:
            row = {'stage': label, 'argv': command, 'actual_exit': None,
                   'actual_args': None, 'workspace_closed': False}
            report['steps'].append(row)
            write_json(path, report)
            log = OUT / (label + '.log')
            with log.open('w') as stream:
                result = run_case(command, stdout=stream, stderr=stream, timeout=600,
                                  env=dict(os.environ, CXX=CXX, PYTHONDONTWRITEBYTECODE='1'))
            row.update(actual_args=list(result.args), actual_exit=result.returncode,
                       workspace_closed=True, log_sha256=sha256(log))
            write_json(path, report)
            result.check_returncode()
            assert state() == before
        report['after'] = state()
        report['status'] = 'passed_declared_local_checks'
    except BaseException as error:
        report.update(status='failed_retained', error=repr(error))
        raise
    finally:
        write_json(path, report)
    print(json.dumps({'status': report['status'], 'receipt': str(path), 'sha256': sha256(path)}))


if __name__ == '__main__':
    main()
