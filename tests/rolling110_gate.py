#!/usr/bin/env python3
"""Validate the 110 Hz routing policy with actual rolling engines and shared tools.

DSP Lab owns compiler transport, byte comparison, temporary files and hashes.
This adapter owns the VoxShift fixture, controls, policy and interpretation.
No recording, network, hardware, install or plugin-host process is used.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

from dsp_lab.cpp import compare_programs, get_include
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--fp-contract', choices=('compiler-default', 'off', 'fast'), default='compiler-default')
    parser.add_argument('--sanitize', action='store_true')
    parser.add_argument('--runtime-profile', choices=('strict', 'paired-session'), default='paired-session')
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    mapping = ROOT/'plugins/VoxShift/scripts/runtime_build.py'
    spec = importlib.util.spec_from_file_location('rolling110_runtime_build', mapping)
    runtime_build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runtime_build)
    request = runtime_build.select(args.runtime_profile, 'rolling', explicit=True)
    package = runtime_build.check_installed(request, ROOT)
    flags = ['-std=c++17', '-O2', '-Wall', '-Wextra', '-pedantic',
             '-DVOXSHIFT_STUDIO_RENDERER=0', '-DVOXSHIFT_GUIDED_STEREO_RENDERER=0',
             '-DVOXSHIFT_REALTIME_TEST_ACCESS=1']
    flags += ['-D'+value for value in runtime_build.definitions(request)]
    if args.fp_contract != 'compiler-default':
        flags += ['-ffp-contract='+args.fp_contract]
    if args.sanitize:
        flags += ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer']
    if platform.system() == 'Darwin':
        sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
        flags += ['-isystem', str(sdk/'usr/include/c++/v1')]
    source = ROOT/'tests/rolling110_gate_probe.cpp'
    headers = ROOT/'plugins/VoxShift/src'
    report = {
        'schema': 'voxshift-rolling110-functional-v2', 'status': 'frozen-before-builds',
        'objective': 'Confirmed estimated-F0 eligibility >=110 Hz; full-band immediate fallback and smooth model release.',
        'dsp_lab': package, 'request': request, 'flags': flags,
        'runner_sha256': sha256(Path(__file__)), 'probe_sha256': sha256(source),
        'reused_allocation_probe_sha256': sha256(ROOT/'tests/realtime_lifecycle_probe.cpp'),
        'headers_sha256': {p.name: sha256(p) for p in sorted(headers.glob('*.h'))},
        'policy': {
            'rates_hz': [44100, 48000], 'threshold_estimated_hz': 110,
            'analysis_search_hz': [65, 1000], 'queued_output_samples': 0,
            'required': ['inclusive estimated threshold; confirmed evidence only',
                         'same-frame cold impulse; exact inactive/full-band dry with Drive0/Gain1',
                         '65/90 Hz broadband and clean109.5 Hz low witnesses build zero models/targets',
                         'preserved Drive/Mix/Output/Bypass; active high-note processing',
                         'stereo/threshold/note/silence transitions and exact final dry endpoint',
                         'actual guided reference/lanes: low/high/coherent/antiphase and mixed-note eligibility',
                         'provisional-evidence release is monotonic, <1% after5ms, exactly dry after25ms',
                         'zero tick/reset C++ allocation/free with positive control',
                         'identical emitted streams grouped as 1 or128 ticks'],
        },
        'limits': ['Actual source engine, not MPC/VST3 wrapper or ARM deadline evidence.',
                   'Tick grouping is not a host callback.',
                   'No guarantee of instantaneous pitch acquisition, physical monitoring delay or listening acceptance.',
                   'A true 110 Hz tone can straddle an estimated 110 Hz boundary; raw eligible-frame counts remain reported.'],
        'retained_oracle_correction': 'Functional002 wrongly required every true source F0<110 to yield an estimate<110. Its original109.5Hz+15kHz fixture remains unchanged and its measured misclassification remains non-required evidence; the literal estimated-F0 policy has not changed. A clean109.5Hz witness is added separately.',
    }
    write_json(out/'summary.json', report)
    try:
        result = compare_programs(
            source, [headers, get_include()], [headers, get_include()],
            compiler=os.environ.get('CXX', 'c++'),
            flags=flags+['-DVOXSHIFT_TEST_BLOCK=1', '-MD', '-MF', str(out/'reference.d')],
            candidate_flags=flags+['-DVOXSHIFT_TEST_BLOCK=128', '-MD', '-MF', str(out/'candidate.d')],
            timeout=240)
        for row in result['variants']:
            diagnostics = [json.loads(line) for line in row['stderr'].splitlines()]
            row['functional'] = diagnostics[-1]
            row['static_cases'] = diagnostics[:-1]
        report['comparison'] = result
        report['passed'] = result['equal'] and all(row['functional']['passed'] for row in result['variants'])
        report['status'] = 'passed' if report['passed'] else 'failed'
    except Exception as error:
        report.update(status='failed', passed=False, error=repr(error))
        if isinstance(error, subprocess.CalledProcessError):
            report['stderr'] = error.stderr.decode(errors='replace') if isinstance(error.stderr, bytes) else error.stderr
        write_json(out/'summary.json', report)
        raise
    report['source_unchanged'] = report['headers_sha256'] == {p.name: sha256(p) for p in sorted(headers.glob('*.h'))}
    write_json(out/'summary.json', report)
    print(json.dumps({'passed': report['passed'], 'summary': str(out/'summary.json')}))
    return 0 if report['passed'] and report['source_unchanged'] else 1


if __name__ == '__main__':
    sys.exit(main())
