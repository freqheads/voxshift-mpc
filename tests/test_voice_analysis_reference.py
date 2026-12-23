"""Opt-in synthetic analysis-reference contracts; no engine/audio/timing.

Run with --output NEW_DIRECTORY using an installed, immutable DSP Lab package.
Only this small header probe is compiled. No audio files or host are used.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import unittest

from dsp_lab.cpp import get_include
from dsp_lab.provenance import toolchain

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / 'plugins/VoxShift/src/VoiceAnalysisReference.h'
PROBE = ROOT / 'tests/voice_analysis_reference_probe.cpp'
OPTIONS = None


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class VoiceAnalysisReferenceContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if OPTIONS is None:
            raise unittest.SkipTest('Opt-in header check: run with --output NEW_DIRECTORY')
        cls.output = OPTIONS.output.resolve()
        cls.output.mkdir(parents=True, exist_ok=False)
        include = get_include()
        package = toolchain()
        if package.get('editable_install') or len(package.get('source_commit', '')) != 40:
            raise AssertionError('Use an immutable installed DSP Lab environment')
        shared = include / 'dsp_lab/runtime_smoothing.hpp'
        compiler = os.environ.get('CXX', 'c++')
        flags = ['-std=c++17', '-O2', '-Wall', '-Wextra', '-pedantic']
        if platform.system() == 'Darwin':
            sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
            flags += ['-isystem', str(sdk / 'usr/include/c++/v1')]
        cls.report = {
            'schema': 'voxshift-voice-analysis-reference-v1',
            'scope': 'Detached synthetic header contracts only; no complete engine, vocals, waveform files, CPU timing, host, install, hardware or listening claim.',
            'objective': 'Keep exact legacy mid separately selectable; demonstrate bounded persistent raw-channel analysis selection without antiphase summing cancellation.',
            'default': 'legacyMid: exact .5*(left+right) on finite sanitized [-8,8] double inputs',
            'stable_policy': {'sample_rate_hz': 48000, 'energy_tau_seconds': .010,
                'switch_energy_advantage_db_strict': 6., 'consecutive_hold_seconds': .010,
                'silence_rms_strict': 1e-5, 'initial_tie_channel': 'left',
                'filter_placement': 'Before caller-owned existing80HzHP/10kHzLP',
                'gain_normalization_fitting_crossfade': 'None', 'sample_clock': '1-based since reset; one tick per chronological source frame'},
            'limits': ['Initial choice may depend on waveform phase.',
                'Hard channel switches can disturb downstream analysis filters/tracking.',
                'Residual smoothed energies can finish a pending switch after raw silence starts.',
                'Raw DC/off-band energy can select a channel unsuitable for pitch analysis.',
                'Different stereo F0s still yield one reference; no independent/polyphonic tracking.',
                'Uncancelled reference alone proves no F0/model acquisition or audio transformation.'],
            'python': sys.executable, 'dsp_lab': package, 'include': str(include),
            'compiler_version': subprocess.check_output([compiler, '--version'], text=True),
            'source_sha256': {str(p): sha256(p) for p in [HEADER, PROBE, Path(__file__), shared]},
            'runs': {}, 'python_tests': [], 'status': 'running'}
        cls.results = {}
        cls.save()
        for contraction in ['off', 'fast']:
            binary = cls.output / ('voice-analysis-reference-' + contraction)
            command = [compiler, *flags, '-ffp-contract=' + contraction,
                '-I' + str(include), '-I' + str(HEADER.parent), str(PROBE), '-o', str(binary)]
            built = subprocess.run(command, capture_output=True, text=True, timeout=60)
            entry = {'build': {'command': command, 'returncode': built.returncode,
                'stdout': built.stdout, 'stderr': built.stderr}}
            cls.report['runs'][contraction] = entry
            cls.save()
            if built.returncode:
                raise RuntimeError(built.stderr)
            entry['build']['binary_sha256'] = sha256(binary)
            result = subprocess.run([str(binary)], capture_output=True, text=True, timeout=30)
            entry['run'] = {'returncode': result.returncode, 'stderr': result.stderr,
                'result': json.loads(result.stdout)}
            cls.results[contraction] = entry['run']
            cls.save()
        cls.report['compiled_contract_status'] = 'passed' if all(r['returncode'] == 0 for r in cls.results.values()) else 'failed'
        cls.save()

    @classmethod
    def save(cls):
        (cls.output / 'summary.json').write_text(json.dumps(cls.report, indent=2) + '\n')

    @classmethod
    def tearDownClass(cls):
        cls.report['sources_unchanged'] = all(sha256(Path(p)) == digest
            for p, digest in cls.report['source_sha256'].items())
        passed = (cls.report['compiled_contract_status'] == 'passed'
            and cls.report['sources_unchanged'] and len(cls.report['python_tests']) == 2
            and all(t['passed'] for t in cls.report['python_tests']))
        cls.report['status'] = 'passed' if passed else 'failed'
        cls.save()

    def setUp(self):
        result = self._outcome.result
        self.previous_failures = len(result.failures) + len(result.errors)

    def tearDown(self):
        result = self._outcome.result
        self.report['python_tests'].append({'name': self._testMethodName,
            'passed': self.previous_failures == len(result.failures) + len(result.errors)})
        self.save()

    def test_compiled_reference_contracts(self):
        for contraction, run in self.results.items():
            with self.subTest(contraction=contraction):
                self.assertEqual(run['returncode'], 0, run)
                for name, passed in run['result']['contracts'].items():
                    self.assertTrue(passed, name)

    def test_helper_has_no_engine_or_audio_dependency(self):
        self.assertNotIn('LowLatencyVoiceEngine.h', HEADER.read_text())
        self.assertNotIn('LowLatencyVoiceEngine.h', PROBE.read_text())
        for run in self.results.values():
            self.assertEqual(run['result']['observations']['latency_samples'], 0)
            self.assertLessEqual(run['result']['observations']['object_bytes'], 256)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    OPTIONS, remaining = parser.parse_known_args()
    unittest.main(argv=[__file__, *remaining])
