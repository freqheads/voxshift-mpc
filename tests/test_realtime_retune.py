"""Opt-in compiled transactional retune checks, without sound tuning or timing.

Run with the immutable DSP Lab environment and a fresh report directory::

  python tests/test_realtime_retune.py --output /absolute/new/report -v

The old-header control changes only a friend declaration for test access. The
successful-path check uses DSP Lab's immutable Git export and exact byte gate.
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

from dsp_lab.cpp import compare_git_revision, get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / 'plugins/VoxShift/src'
PROBE = ROOT / 'tests/realtime_retune_probe.cpp'
REFERENCE = '47d966ec72782c5ecdc89e75e3304880c39236c6'
REFERENCE_HEADER = 'ceee89374854d04f647dc7ff917a66e8ea7bb5af41a68557aadcc21a3180233e'
EXPECTED_PIN = 'e6f2cd33f65ef3605825783325dd7b4bb6aed670'
OPTIONS = None


class RealtimeRetune(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if OPTIONS is None:
            raise unittest.SkipTest('Opt-in compiled retune checks: run this file with --output NEW_DIRECTORY')
        package = toolchain()
        if package.get('editable_install') or package.get('source_commit') != EXPECTED_PIN:
            raise AssertionError('Use the immutable pinned e6 DSP Lab environment')
        cls.destination = OPTIONS.output.resolve()
        cls.destination.mkdir(parents=True, exist_ok=False)
        cls.workspace = audio_workspace()
        cls.scratch = Path(cls.workspace.__enter__())
        cls.compiler = os.environ.get('CXX', 'c++')
        cls.flags = ['-std=c++17', '-O2', '-fvisibility=hidden', '-fvisibility-inlines-hidden',
                     '-ffunction-sections', '-fdata-sections']
        if platform.system() == 'Darwin':
            sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
            cls.flags += ['-isystem', str(sdk / 'usr/include/c++/v1')]
        cls.include = get_include()
        cls.sources = {str(path): sha256(path) for path in [PROBE, Path(__file__), *sorted(ENGINE.glob('*.h'))]}
        cls.report = {'schema': 'voxshift-realtime-retune-report-v1', 'status': 'running',
            'objective': 'Rejected target preparation preserves the entire active generation and target update count; a later valid retune recovers. Successful engine output/stems/observations remain exact against R4.',
            'reference_commit': REFERENCE, 'reference_header_sha256': REFERENCE_HEADER,
            'dsp_lab': package, 'source_sha256': cls.sources,
            'compiler_version': subprocess.check_output([cls.compiler, '--version'], text=True),
            'shared_header_sha256': {str(p.relative_to(cls.include)): sha256(p) for p in sorted(cls.include.rglob('*.hpp'))},
            'scope': 'Actual compiled sample-tick engine on this platform; no CPU timing, listening, native-wrapper or hardware qualification. C++ allocation hooks cover explicit new/delete, not C allocator/library internals.',
            'policy': {'fault_channels': [0, 1], 'faults': ['nonfinite-harmonic', 'late-inverse-bound', 'nonfinite-inverse'],
                'failure_rate_hz': 48000, 'warmup_samples': 6000, 'warmup_pitch_st': 7, 'warmup_formant_st': -5,
                'requested_ratios': [1, 1], 'retained_generation': 'All bytes, including both target tables and metadata, sampled after source fault injection and before the request.',
                'preservation_rates_hz': [8000, 44100, 48000, 96000, 192000],
                'preservation_partitions': [1, 37, 128, 511, 37], 'preservation_seconds_per_rate': .24,
                'preservation_fixture': '15ms silence, fixed 110/220/330Hz stereo harmonic input through190ms,50ms tail; right=0.7left; reset at105ms;21ms absolute automation epochs; alternate in-place; no fitted processing.',
                'arithmetic': ['compiler-default', 'fp-contract=off'], 'acceptance': 'exact bytes; zero C++ allocations/deallocations during rejected and recovered retunes'},
            'builds': [], 'atomic': [], 'negative_controls': [], 'preservation': [], 'tests': []}
        cls.save()

    @classmethod
    def save(cls):
        write_json(cls.destination / 'summary.json', cls.report)

    @classmethod
    def tearDownClass(cls):
        cls.report['sources_unchanged'] = cls.sources == {path: sha256(path) for path in cls.sources}
        passed = len(cls.report['tests']) == 3 and all(test['passed'] for test in cls.report['tests'])
        cls.report['status'] = 'passed' if passed and cls.report['sources_unchanged'] else 'failed'
        cls.save()
        cls.workspace.__exit__(None, None, None)
        if not cls.report['sources_unchanged']:
            raise AssertionError('Engine/probe source changed during this cohort')

    def setUp(self):
        self.previous_failures = len(self._outcome.result.failures) + len(self._outcome.result.errors)

    def tearDown(self):
        result = self._outcome.result
        self.report['tests'].append({'name': self._testMethodName,
            'passed': self.previous_failures == len(result.failures) + len(result.errors)})
        self.save()

    @classmethod
    def build_and_run_atomic(cls, name, includes, extra_flags=()):
        binary = cls.scratch / name
        command = [cls.compiler, *cls.flags, *extra_flags, '-DVOXSHIFT_REALTIME_TEST_ACCESS=1',
                   *['-I' + str(path) for path in includes], str(PROBE), '-o', str(binary)]
        built = subprocess.run(command, capture_output=True, text=True, timeout=120)
        build = {'name': name, 'command': command, 'returncode': built.returncode,
                 'stdout': built.stdout, 'stderr': built.stderr,
                 'binary_sha256': sha256(binary) if binary.is_file() else None}
        cls.report['builds'].append(build)
        cls.save()
        built.check_returncode()
        ran = subprocess.run([str(binary), 'atomic'], capture_output=True, text=True, timeout=120)
        return {'name': name, 'returncode': ran.returncode, 'stderr': ran.stderr,
                'result': json.loads(ran.stdout)}

    def test_01_failed_preparation_is_atomic_and_recovers_without_allocations(self):
        for name, flags in [('default', []), ('contract-off', ['-ffp-contract=off'])]:
            with self.subTest(arithmetic=name):
                result = self.build_and_run_atomic('atomic-' + name, [ENGINE, self.include], flags)
                self.report['atomic'].append(result)
                self.save()
                self.assertEqual(result['returncode'], 0)
                self.assertTrue(result['result']['allocation_positive_control'])
                self.assertEqual(len(result['result']['cases']), 6)
                for case in result['result']['cases']:
                    for field in ['generation_bytes_unchanged', 'target_updates_unchanged', 'failure_counted', 'recovered']:
                        self.assertTrue(case[field], (name, case))
                    self.assertEqual(case['cpp_allocations'], 0)
                    self.assertEqual(case['cpp_deallocations'], 0)

    def test_02_original_partial_writer_is_rejected(self):
        original = subprocess.check_output(['git', '-C', str(ROOT), 'show',
            REFERENCE + ':plugins/VoxShift/src/LowLatencyVoiceEngine.h'],
            env=dict(os.environ, GIT_NO_LAZY_FETCH='1'), timeout=30)
        self.assertEqual(hashlib.sha256(original).hexdigest(), REFERENCE_HEADER)
        anchor = b'class RealtimeEngine {\n'
        self.assertEqual(original.count(anchor), 1)
        control = original.replace(anchor, anchor + b'    friend struct RealtimeEngineTestAccess; // test access only\n')
        include = self.scratch / 'original-test-access'
        include.mkdir()
        (include / 'LowLatencyVoiceEngine.h').write_bytes(control)
        result = self.build_and_run_atomic('original-negative-control', [include, ENGINE, self.include])
        result['original_header_sha256'] = hashlib.sha256(original).hexdigest()
        result['test_access_header_sha256'] = hashlib.sha256(control).hexdigest()
        self.report['negative_controls'].append(result)
        self.save()
        self.assertEqual(result['returncode'], 1)
        self.assertTrue(result['result']['allocation_positive_control'])
        self.assertEqual(len(result['result']['cases']), 6)
        # Channel0's late inverse failure and every channel1 failure expose
        # the original mutation. Early channel0 rejection is already safe.
        for case in result['result']['cases']:
            if case['channel'] == 1 or case['fault'] == 'late-inverse-bound':
                self.assertFalse(case['generation_bytes_unchanged'], case)
            if case['channel'] == 1:
                self.assertFalse(case['target_updates_unchanged'], case)

    def test_03_successful_r4_output_stems_and_observations_are_exact(self):
        for name, flags in [('default', []), ('contract-off', ['-ffp-contract=off'])]:
            with self.subTest(arithmetic=name):
                result = compare_git_revision(PROBE, ROOT, REFERENCE,
                    source_paths=['plugins/VoxShift/src'], include_subdirs=['plugins/VoxShift/src'],
                    extra_includes=[self.include], compiler=self.compiler, flags=self.flags + flags,
                    arguments=['preservation'], timeout=120)
                result['arithmetic'] = name
                self.report['preservation'].append(result)
                self.save()
                self.assertEqual(result['reference_sources_sha256']['plugins/VoxShift/src/LowLatencyVoiceEngine.h'], REFERENCE_HEADER)
                self.assertTrue(result['equal'], result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    OPTIONS, remaining = parser.parse_known_args()
    unittest.main(argv=[__file__, *remaining])
