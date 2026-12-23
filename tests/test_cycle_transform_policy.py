"""Opt-in detached cycle-size/transform contracts; no engine or audio renders.

Use immutable DSP Lab efad9cf and a fresh --output directory. This compiles only
the isolated header probe under default and contraction-off production-style
flags. It does not establish complete-consumer parity, CPU gains, finite-sinc
response, dynamic alias safety, listening quality or a latency target.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import unittest

from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[1]
HEADERS = ROOT / 'plugins/VoxShift/src'
HEADER = HEADERS / 'CycleTransformPolicy.h'
PROBE = ROOT / 'tests/cycle_transform_policy_probe.cpp'
PIN = 'efad9cf9ab572b5a75f5a61f5e653a7e1c720c61'
OPTIONS = None


class CycleTransformContracts(unittest.TestCase):
    def test_detached_contracts_under_both_arithmetic_settings(self):
        if OPTIONS is None:
            self.skipTest('Opt-in: supply --output NEW_DIRECTORY')
        package = toolchain()
        self.assertFalse(package.get('editable_install'), package)
        self.assertEqual(package.get('source_commit'), PIN)
        output = OPTIONS.output.resolve()
        output.mkdir(parents=True, exist_ok=False)
        include = get_include()
        sources = [HEADER, HEADERS / 'CyclePhasePolicy.h', PROBE, Path(__file__),
                   include / 'dsp_lab/runtime_fft.hpp', include / 'dsp_lab/runtime_prepared_fft.hpp']
        hashes = {str(path): sha256(path) for path in sources}
        compiler = os.environ.get('CXX', 'c++')
        flags = ['-std=c++17', '-O2', '-Wall', '-Wextra', '-pedantic',
                 '-fvisibility=hidden', '-fvisibility-inlines-hidden',
                 '-ffunction-sections', '-fdata-sections']
        if platform.system() == 'Darwin':
            sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
            flags += ['-isystem', str(sdk / 'usr/include/c++/v1')]
        report = {
            'schema': 'voxshift-cycle-transform-policy-v1', 'status': 'running',
            'objective': 'Provide detached per-generation source-band size selection and common2048-scale transforms while preserving the fixed2048 shared-plan arithmetic.',
            'scope': 'Standalone policy and synthetic complex-table contracts only. No engine change/render, private audio, CPU timing, finite-sinc fidelity, complete-consumer parity, dynamic alias qualification, listening, native wrapper, hardware, installation or sub5ms acceptance.',
            'dsp_lab': package, 'source_sha256': hashes,
            'compiler_version': subprocess.check_output([compiler, '--version'], text=True),
            'policy': {
                'sample_rate_hz_inclusive': [8000, 192000], 'captured_source_hz_inclusive': [65, 1000],
                'adaptive_size': 'max(64,nextPow2(ceil(2*Fs/capturedSourceHz))); promote if N*sourceHz<2*Fs; maximum8192',
                'per_generation_size': 'Explicit argument on every call; no mutable most-recent-N state.',
                'forward_scale': '2048/N times the unnormalized complex FFT; all bins including DC.',
                'inverse_scale': 'Copy common coefficients and multiply by N/2048 before shared1/N inverse.',
                'fixed_mode': 'Compose shared Radix2FFT<2048,double> with exact input/output copies; no identity scale arithmetic.',
                'adaptive_mode': 'One PreparedRadix2FFT<8192,double>.prepare(8192) at setup; runtime prefix runs.',
                'errors': 'Invalid mode/rate/F0/size/preparation/null/count fail before caller writes.',
                'sample_values': 'Finite samples/coefficients are caller preconditions; no sanitizer or limiter.',
                'ownership': 'Fixed-capacity member scratch; one instance is serialized and kept off callback stack; input/output may overlap.',
                'amplitude_gate': 'Independent analytic DC/cosine/sine coefficients and common-scale C1/peak across all8 lengths;1e-9 absolute.',
                'high_source_witness_gate': '192kHz/65Hz,N8192,h1200/1476; coefficient/fold-bin error<1e-8. Synthetic phase tables only.',
                'roundtrip_gate': 'Complex pseudorandom,DC,impulse at every length; absolute error<1e-12; suffix/input/overlap checks.',
                'fixed_gate': 'Exact bytes against existing shared fixed plan,20 separate/in-place forward/inverse cases per compiler setting.',
                'allocation_gate': 'Zero C++ new/delete during prepare/size selection and alternating valid/invalid runs; hook positive control. Does not instrument C allocator/library internals.',
            }, 'builds': [], 'runs': [],
        }
        destination = output / 'summary.json'
        write_json(destination, report)
        passed_variants = []

        def assert_boolean_contracts(value, path='result'):
            if isinstance(value, dict):
                for key, child in value.items():
                    assert_boolean_contracts(child, path + '.' + key)
            elif isinstance(value, bool):
                self.assertTrue(value, path)

        try:
            self.assertNotIn('#include "LowLatencyVoiceEngine.h"', HEADER.read_text())
            self.assertNotIn('#include "LowLatencyVoiceEngine.h"', PROBE.read_text())
            for arithmetic, extra_flags in [('default', []), ('contract-off', ['-ffp-contract=off'])]:
                with self.subTest(arithmetic=arithmetic):
                    binary = output / ('cycle-transform-policy-' + arithmetic)
                    command = [compiler, *flags, *extra_flags, '-I' + str(HEADERS), '-I' + str(include),
                               str(PROBE), '-o', str(binary)]
                    built = subprocess.run(command, capture_output=True, text=True, timeout=60)
                    report['builds'].append({'arithmetic': arithmetic, 'command': command,
                        'returncode': built.returncode, 'stdout': built.stdout, 'stderr': built.stderr,
                        'binary_sha256': sha256(binary) if binary.is_file() else None})
                    write_json(destination, report)
                    self.assertEqual(built.returncode, 0, built.stderr)
                    ran = subprocess.run([str(binary)], capture_output=True, text=True, timeout=30)
                    result = json.loads(ran.stdout)
                    report['runs'].append({'arithmetic': arithmetic, 'returncode': ran.returncode,
                                           'stderr': ran.stderr, 'result': result})
                    write_json(destination, report)
                    self.assertEqual(ran.returncode, 0, result)
                    assert_boolean_contracts(result)
                    self.assertEqual(result['fixed_R4_plan']['comparisons'], 20)
                    self.assertEqual(result['roundtrip']['fixtures'], 24)
                    self.assertEqual(result['allocation']['allocations'], 0)
                    self.assertEqual(result['allocation']['deallocations'], 0)
                    passed_variants.append(arithmetic)
            self.assertEqual(passed_variants, ['default', 'contract-off'])
            report['status'] = 'passed'
        finally:
            report['sources_unchanged'] = hashes == {str(path): sha256(path) for path in sources}
            if not report['sources_unchanged']:
                report['status'] = 'failed'
            if report['status'] != 'passed':
                report['status'] = 'failed'
            write_json(destination, report)
        self.assertTrue(report['sources_unchanged'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    OPTIONS, remaining = parser.parse_known_args()
    unittest.main(argv=[__file__, *remaining])
