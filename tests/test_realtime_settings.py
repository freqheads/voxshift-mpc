"""Opt-in compiled setup-setting and exact default-preservation checks.

Run with the immutable DSP Lab environment, a fresh output directory and the
frozen pre-settings R5 header::

  python tests/test_realtime_settings.py --output /absolute/new/report \
      --r5-header /absolute/reference-r5/LowLatencyVoiceEngine.h -v

No listening, hardware acceptance, CPU benchmark, latency or response claim is
made. The deadline test measures model refresh cadence only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import unittest

from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / 'plugins/VoxShift/src'
PROBE = ROOT / 'tests/realtime_settings_probe.cpp'
PRESERVATION = ROOT / 'tests/realtime_retune_probe.cpp'
R4 = '47d966ec72782c5ecdc89e75e3304880c39236c6'
R4_HEADER = 'ceee89374854d04f647dc7ff917a66e8ea7bb5af41a68557aadcc21a3180233e'
R5_HEADER = '2b057a98313b5b3c25b300b5fe42caa75c5b04e9c3997ca8e7298ae88c80081e'
EXPECTED_PIN = 'e6f2cd33f65ef3605825783325dd7b4bb6aed670'
OPTIONS = None


class RealtimeSettings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if OPTIONS is None:
            raise unittest.SkipTest('Opt-in: run with --output NEW_DIRECTORY --r5-header FROZEN_HEADER')
        package = toolchain()
        if package.get('editable_install') or package.get('source_commit') != EXPECTED_PIN:
            raise AssertionError('Use the immutable pinned e6 DSP Lab environment')
        if sha256(OPTIONS.r5_header) != R5_HEADER:
            raise AssertionError('R5 header must match the frozen transactional-retune input')
        cls.output = OPTIONS.output.resolve()
        cls.output.mkdir(parents=True, exist_ok=False)
        cls.compiler = os.environ.get('CXX', 'c++')
        cls.flags = ['-std=c++17', '-O2', '-fvisibility=hidden', '-fvisibility-inlines-hidden',
                     '-ffunction-sections', '-fdata-sections']
        if platform.system() == 'Darwin':
            sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
            cls.flags += ['-isystem', str(sdk / 'usr/include/c++/v1')]
        cls.include = get_include()
        cls.references = {}
        for name, data, expected in [
            ('r4', subprocess.check_output(['git', '-C', str(ROOT), 'show',
                R4 + ':plugins/VoxShift/src/LowLatencyVoiceEngine.h'],
                env=dict(os.environ, GIT_NO_LAZY_FETCH='1'), timeout=30), R4_HEADER),
            ('r5', OPTIONS.r5_header.read_bytes(), R5_HEADER),
        ]:
            if hashlib.sha256(data).hexdigest() != expected:
                raise AssertionError('Unexpected frozen ' + name + ' source')
            directory = cls.output / ('reference-' + name)
            directory.mkdir()
            (directory / 'LowLatencyVoiceEngine.h').write_bytes(data)
            cls.references[name] = directory
        cls.sources = {str(p): sha256(p) for p in [PROBE, Path(__file__), PRESERVATION,
            *sorted(ENGINE.glob('*.h'))]}
        cls.report = {'schema': 'voxshift-realtime-settings-report-v1', 'status': 'running',
            'dsp_lab': package, 'compiler_version': subprocess.check_output([cls.compiler, '--version'], text=True),
            'source_sha256': cls.sources, 'reference_header_sha256': {'r4': R4_HEADER, 'r5': R5_HEADER},
            'scope': 'Compiled scalar engine; synthetic harmonic samples only. No CPU timing, transformed-response or latency claim. C++ new/delete hooks exclude C allocator/library internals.',
            'policy': {'max_capture_interval_ms': '[0,5]; 0 disables deadline; floor(rate*ms/1000), minimum1sample',
                'model_gain_time_seconds': 'finite and positive', 'settings': 'copied by prepare, retained by reset',
                'first_estimate': 'first voiced after reset; rearmed by optional unvoiced invalidation',
                'preservation': 'exact unfitted bytes of stereo output, all stems and selected existing observations at8/44.1/48/96/192kHz; partitions1/37/128/511/37, automation, reset, silence and tails',
                'arithmetic': ['compiler-default', 'fp-contract=off']},
            'builds': [], 'settings': [], 'preservation': [], 'tests': []}
        cls.save()

    @classmethod
    def save(cls):
        write_json(cls.output / 'summary.json', cls.report)

    @classmethod
    def tearDownClass(cls):
        cls.report['sources_unchanged'] = cls.sources == {p: sha256(p) for p in cls.sources}
        cls.report['status'] = 'passed' if len(cls.report['tests']) == 2 and all(
            t['passed'] for t in cls.report['tests']) and cls.report['sources_unchanged'] else 'failed'
        cls.save()
        if not cls.report['sources_unchanged']:
            raise AssertionError('Source changed during the focused cohort')

    def setUp(self):
        self.previous_failures = len(self._outcome.result.failures) + len(self._outcome.result.errors)

    def tearDown(self):
        result = self._outcome.result
        self.report['tests'].append({'name': self._testMethodName,
            'passed': self.previous_failures == len(result.failures) + len(result.errors)})
        self.save()

    @classmethod
    def build(cls, name, source, includes, extra_flags):
        binary = cls.output / name
        command = [cls.compiler, *cls.flags, *extra_flags,
            *['-I' + str(p) for p in includes], str(source), '-o', str(binary)]
        result = subprocess.run(command, capture_output=True, text=True, timeout=120)
        cls.report['builds'].append({'name': name, 'command': command, 'returncode': result.returncode,
            'stdout': result.stdout, 'stderr': result.stderr, 'binary_sha256': sha256(binary) if binary.is_file() else None})
        cls.save()
        result.check_returncode()
        return binary

    def test_01_settings_change_only_opted_in_policies(self):
        for name, flags in [('default', []), ('contract-off', ['-ffp-contract=off'])]:
            with self.subTest(arithmetic=name):
                binary = self.build('settings-' + name, PROBE, [ENGINE, self.include],
                    flags + ['-DVOXSHIFT_REALTIME_TEST_ACCESS=1'])
                run = subprocess.run([str(binary)], capture_output=True, text=True, timeout=120)
                record = {'arithmetic': name, 'returncode': run.returncode,
                    'stderr': run.stderr, 'result': json.loads(run.stdout)}
                self.report['settings'].append(record)
                self.save()
                self.assertEqual(run.returncode, 0, record)
                self.assertEqual(record['result']['invalid_rejected'], 10)
                for field, value in record['result'].items():
                    if isinstance(value, bool):
                        self.assertTrue(value, (name, field))

    def test_02_default_output_stems_and_observations_match_frozen_r4_and_r5(self):
        for arithmetic, flags in [('default', []), ('contract-off', ['-ffp-contract=off'])]:
            with self.subTest(arithmetic=arithmetic):
                payloads = {}
                for name, includes in [('current', [ENGINE, self.include]),
                    *[(name, [directory, ENGINE, self.include]) for name, directory in self.references.items()]]:
                    binary = self.build('preservation-' + name + '-' + arithmetic,
                        PRESERVATION, includes, flags)
                    run = subprocess.run([str(binary), 'preservation'], capture_output=True, timeout=120)
                    self.assertEqual(run.returncode, 0, run.stderr.decode(errors='replace'))
                    payloads[name] = run.stdout
                record = {'arithmetic': arithmetic,
                    'bytes': {name: len(data) for name, data in payloads.items()},
                    'sha256': {name: hashlib.sha256(data).hexdigest() for name, data in payloads.items()},
                    'r4_equal': payloads['current'] == payloads['r4'],
                    'r5_equal': payloads['current'] == payloads['r5']}
                self.report['preservation'].append(record)
                self.save()
                self.assertTrue(record['r4_equal'], record)
                self.assertTrue(record['r5_equal'], record)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--r5-header', type=Path, required=True)
    OPTIONS, remaining = parser.parse_known_args()
    unittest.main(argv=[__file__, *remaining])
