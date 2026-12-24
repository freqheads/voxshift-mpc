"""Opt-in detached source-C1 residual-phase contracts; no engine/audio/timing.

Use the immutable rolling100 DSP Lab environment and a fresh --output path.
Only this policy's focused synthetic complex-coefficient probe is compiled.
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
HEADER = HEADERS / 'CycleResidualPhasePolicy.h'
PROBE = ROOT / 'tests/cycle_residual_phase_policy_probe.cpp'
PIN = 'efad9cf9ab572b5a75f5a61f5e653a7e1c720c61'
OPTIONS = None


class CycleResidualPhaseContracts(unittest.TestCase):
    def test_detached_source_residual_contracts(self):
        if OPTIONS is None:
            self.skipTest('Opt-in: supply --output NEW_DIRECTORY')
        package = toolchain()
        self.assertFalse(package.get('editable_install'), package)
        self.assertEqual(package.get('source_commit'), PIN)
        output = OPTIONS.output.resolve()
        output.mkdir(parents=True, exist_ok=False)
        include = get_include()
        sources = [HEADER, HEADERS / 'CyclePhasePolicy.h', HEADERS / 'LowLatencyVoiceEngine.h',
                   PROBE, Path(__file__)]
        hashes = {str(path): sha256(path) for path in sources}
        compiler = os.environ.get('CXX', 'c++')
        flags = ['-std=c++17', '-O2', '-Wall', '-Wextra', '-pedantic',
                 '-fvisibility=hidden', '-fvisibility-inlines-hidden',
                 '-ffunction-sections', '-fdata-sections']
        if platform.system() == 'Darwin':
            sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
            flags += ['-isystem', str(sdk / 'usr/include/c++/v1')]
        report = {
            'schema': 'voxshift-cycle-residual-phase-policy-v1', 'status': 'running',
            'objective': 'Qualify bounded incremental source-C1 residual transport in a detached target-origin policy, with explicit interval scale and seed/recovery semantics.',
            'scope': 'Synthetic complex coefficients and analytic phase integrals only. No engine integration, audio/full renders, private vocals, CPU timing, network, installation, commit, native wrapper, hardware, listening or audible continuity claim.',
            'dsp_lab': package, 'source_sha256': hashes,
            'compiler_version': subprocess.check_output([compiler, '--version'], text=True),
            'policy': {
                'beta_cycles': 'arg(original source C1)/tau + sourceOffset',
                'delta_kappa_cycles': '(intervalMeanS-1)*qualified signed source deltaBeta',
                'target_offset_cycles': 'wrap(sourceOffset + unwrapped logical kappa)',
                'S': {'transpose': 'manual P', 'absoluteQuantize': 0, 'robot': 0},
                'interval_mean': 'Explicit caller input; a time mean approximates the integral unless S or beta-dot is constant. Captures cannot recover within-interval correlation.',
                'source_offset': 'Finite canonical [0,1); target/audible-blend C1 is forbidden by contract.',
                'clock': 'Strictly monotonic uint64 sample clock; explicit maximumGapSamples; rollover requires recovery.',
                'unwrap': 'Caller warrants true residual increments including error within declared bound<.5; observed bound is inclusive and cannot detect hidden turns.',
                'source_qualification': 'Reuse existing per-channel C1/peak reliability, pairwise phase coherence and channel agreement; no raw stereo sum.',
                'reset': 'No anchor, logical kappa exactly0; seed returns sourceOffset exactly.',
                'failure': 'Unqualified, kappa unchanged, temporal anchor invalidated; later advance cannot bridge failure.',
                'recovery': 'Explicit source reseed and keep/reset logical kappa; no missing-interval correction or continuity implied.',
                'target_origin_only': 'Caller separately owns phase velocity, slew/blend, phase-preserving target transform and uncapped-clock preconditions.',
                'numeric_gate': 'Independent closed-form/manual and analytic vibrato/absolute-clock complex phase error<2e-12; exact P1 offset equality.',
                'allocation_gate': 'Zero C++ new/delete including aligned hooks during1024 seed/advance/failure/reseed/reset cycles; positive controls. C allocator/library internals not instrumented.',
            }, 'builds': [], 'runs': [],
        }
        destination = output / 'summary.json'
        write_json(destination, report)
        try:
            self.assertNotIn('#include "LowLatencyVoiceEngine.h"', HEADER.read_text())
            self.assertNotIn('#include "LowLatencyVoiceEngine.h"', PROBE.read_text())
            for arithmetic, extra_flags in [('default', []), ('contract-off', ['-ffp-contract=off'])]:
                with self.subTest(arithmetic=arithmetic):
                    binary = output / ('cycle-residual-phase-policy-' + arithmetic)
                    command = [compiler, *flags, *extra_flags, '-I' + str(HEADERS), '-I' + str(include),
                               str(PROBE), '-o', str(binary)]
                    built = subprocess.run(command, capture_output=True, text=True, timeout=60)
                    report['builds'].append({'arithmetic': arithmetic, 'command': command,
                        'returncode': built.returncode, 'stdout': built.stdout, 'stderr': built.stderr,
                        'binary_sha256': sha256(binary) if binary.is_file() else None})
                    write_json(destination, report)
                    self.assertEqual(built.returncode, 0, built.stderr)
                    ran = subprocess.run([str(binary)], capture_output=True, text=True, timeout=15)
                    result = json.loads(ran.stdout)
                    report['runs'].append({'arithmetic': arithmetic, 'returncode': ran.returncode,
                                           'stderr': ran.stderr, 'result': result})
                    write_json(destination, report)
                    self.assertEqual(ran.returncode, 0, result)
                    for name, value in result.items():
                        if isinstance(value, bool):
                            self.assertTrue(value, name)
                    self.assertEqual(result['cpp_allocations'], 0)
                    self.assertEqual(result['cpp_deallocations'], 0)
                    self.assertEqual(result['manual_observations'], 24)
                    self.assertEqual(result['vibrato_observations'], 600)
                    self.assertEqual(result['absolute_observations'], 200)
            self.assertEqual(len(report['runs']), 2)
            report['status'] = 'passed'
        finally:
            report['sources_unchanged'] = hashes == {str(path): sha256(path) for path in sources}
            if not report['sources_unchanged']:
                report['status'] = 'failed'
            write_json(destination, report)
        self.assertTrue(report['sources_unchanged'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    OPTIONS, remaining = parser.parse_known_args()
    unittest.main(argv=[__file__, *remaining])
