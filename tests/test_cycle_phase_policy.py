"""Opt-in compiled phase-policy contract checks; no engine or audio rendering."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / 'plugins/VoxShift/src/CyclePhasePolicy.h'
PROBE = ROOT / 'tests/cycle_phase_policy_probe.cpp'
OPTIONS = None


class CyclePhaseContracts(unittest.TestCase):
    def test_compiled_coefficient_contracts(self):
        if OPTIONS is None:
            self.skipTest('Opt-in: run with --output NEW_DIRECTORY')
        output = OPTIONS.output.resolve()
        output.mkdir(parents=True, exist_ok=False)
        compiler = os.environ.get('CXX', 'c++')
        flags = ['-std=c++17', '-O2', '-Wall', '-Wextra', '-pedantic']
        if platform.system() == 'Darwin':
            sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
            flags += ['-isystem', str(sdk / 'usr/include/c++/v1')]
        binary = output / 'cycle-phase-policy-probe'
        command = [compiler, *flags, '-I' + str(HEADER.parent), str(PROBE), '-o', str(binary)]
        report = {
            'schema': 'voxshift-cycle-phase-policy-v1',
            'objective': 'Qualify one shared target offset against effective audible stereo C1 while preserving independent source prediction origin.',
            'scope': 'Detached header and complex-coefficient contracts only; no engine integration, audio renders, vocals, CPU timing, hardware, installation or listening acceptance.',
            'policy': {'minimum_magnitude': 1e-12, 'minimum_C1_to_peak': .001,
                       'minimum_coherence': .99, 'maximum_channel_phase_error_degrees': 10.,
                       'missing_C1': 'unqualified; caller fallback required',
                       'phase_continuity_is_quality_pass': False},
            'source_sha256': {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in [HEADER, PROBE, Path(__file__)]},
            'build': {'command': command, 'compiler_version': subprocess.check_output([compiler, '--version'], text=True)},
        }
        built = subprocess.run(command, capture_output=True, text=True, timeout=60)
        report['build'].update(returncode=built.returncode, stdout=built.stdout, stderr=built.stderr)
        report_path = output / 'summary.json'
        report_path.write_text(json.dumps(report, indent=2) + '\n')
        self.assertEqual(built.returncode, 0, built.stderr)
        report['build']['binary_sha256'] = hashlib.sha256(binary.read_bytes()).hexdigest()
        result = subprocess.run([str(binary)], capture_output=True, text=True, timeout=15)
        report['run'] = {'returncode': result.returncode, 'stderr': result.stderr,
                         'result': json.loads(result.stdout)}
        report['status'] = 'passed' if result.returncode == 0 else 'failed'
        report_path.write_text(json.dumps(report, indent=2) + '\n')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for name, value in report['run']['result'].items():
            if isinstance(value, bool):
                self.assertTrue(value, name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    OPTIONS, remaining = parser.parse_known_args()
    unittest.main(argv=[__file__, *remaining])
