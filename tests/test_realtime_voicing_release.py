"""Opt-in sample-tick regression for model invalidation's audible release.

Run with the immutable DSP Lab environment and a fresh --output directory.
Synthetic audio only; no CPU, listening, native-wrapper or latency acceptance.
The old-behavior control restores only immediate table invalidation and must
fail the independent retained-table audio oracle under both FP settings.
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
ENGINE = ROOT / 'plugins/VoxShift/src'
PROBE = ROOT / 'tests/realtime_voicing_release_probe.cpp'
OPTIONS = None
PIN = 'e6f2cd33f65ef3605825783325dd7b4bb6aed670'


class VoicingRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if OPTIONS is None:
            raise unittest.SkipTest('Opt-in: supply --output NEW_DIRECTORY')
        cls.package = toolchain()
        if cls.package.get('editable_install') or cls.package.get('source_commit') != PIN:
            raise AssertionError('Use the immutable pinned e6 DSP Lab environment')
        cls.output = OPTIONS.output.resolve()
        cls.output.mkdir(parents=True, exist_ok=False)
        cls.sources = {str(p): sha256(p) for p in [Path(__file__), PROBE, *sorted(ENGINE.glob('*.h'))]}
        cls.report = {'schema': 'voxshift-voicing-release-report-v1', 'status': 'running',
            'dsp_lab': cls.package, 'source_sha256': cls.sources, 'builds': [], 'runs': [],
            'scope': 'Actual scalar sample-tick engine; synthetic harmonic audio; C++ new/delete hooks plus positive control exclude C allocator/library internals. No CPU timing, listening, hardware, native-wrapper or latency acceptance.',
            'policy': {'release': 'Independent frozen-table oracle for every sample of 12 ms loss on continuous nonzero shifted input; unchanged 1 ms exponential envelope at 8/44.1/48/96/192 kHz.',
                'injection': 'Test-only friend replaces analyzer state before processing; production has no fault branch. Actual engine tick receives an updated unvoiced estimate.',
                'reacquisition': 'Natural silence followed by a new 330 Hz note, immediate fresh capture off crossing, exact first-estimate pitch, and reset clearing.',
                'positive_control': 'Restore removed immediate generation.valid=false operation; its actual audio must fail retained-table oracle.',
                'arithmetic': ['compiler-default', 'fp-contract=off']}}
        cls.compiler = os.environ.get('CXX', 'c++')
        cls.flags = ['-std=c++17', '-O2', '-fvisibility=hidden', '-fvisibility-inlines-hidden', '-ffunction-sections', '-fdata-sections', '-DVOXSHIFT_REALTIME_TEST_ACCESS=1']
        if platform.system() == 'Darwin':
            sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
            cls.flags += ['-isystem', str(sdk / 'usr/include/c++/v1')]
        cls.report['compiler_version'] = subprocess.check_output([cls.compiler, '--version'], text=True)
        cls.include = get_include()
        old = cls.output / 'old-behavior'
        old.mkdir()
        source = (ENGINE / 'LowLatencyVoiceEngine.h').read_bytes()
        anchor = b'                cycleValid_=pitchInitialized_=false;\n'
        if source.count(anchor) != 1:
            raise AssertionError('Expected exactly one unvoiced eligibility invalidation')
        control = source.replace(anchor, anchor + b'                for(auto& generation:generations_)generation.valid=false;\n')
        (old / 'LowLatencyVoiceEngine.h').write_bytes(control)
        cls.old = old
        cls.report['old_behavior_header_sha256'] = sha256(old / 'LowLatencyVoiceEngine.h')
        cls.save()

    @classmethod
    def save(cls):
        write_json(cls.output / 'summary.json', cls.report)

    @classmethod
    def tearDownClass(cls):
        unchanged = cls.sources == {p: sha256(p) for p in cls.sources}
        cls.report['sources_unchanged'] = unchanged
        cls.report['status'] = 'passed' if getattr(cls, 'passed', False) and unchanged else 'failed'
        cls.save()
        if not unchanged:
            raise AssertionError('Source changed during focused release cohort')

    def test_audio_release_and_old_behavior_positive_control(self):
        for arithmetic, flags in [('default', []), ('contract-off', ['-ffp-contract=off'])]:
            observed = {}
            for variant, includes in [('current', [ENGINE, self.include]), ('old-behavior', [self.old, ENGINE, self.include])]:
                binary = self.output / (variant + '-' + arithmetic)
                command = [self.compiler, *self.flags, *flags, *['-I' + str(p) for p in includes], str(PROBE), '-o', str(binary)]
                build = subprocess.run(command, capture_output=True, text=True, timeout=120)
                self.report['builds'].append({'variant': variant, 'arithmetic': arithmetic, 'command': command,
                    'returncode': build.returncode, 'stdout': build.stdout, 'stderr': build.stderr,
                    'binary_sha256': sha256(binary) if binary.is_file() else None})
                self.save()
                self.assertEqual(build.returncode, 0, build.stderr)
                run = subprocess.run([str(binary)], capture_output=True, text=True, timeout=120)
                record = {'variant': variant, 'arithmetic': arithmetic, 'returncode': run.returncode,
                    'stderr': run.stderr, 'result': json.loads(run.stdout)}
                observed[variant] = record
                self.report['runs'].append(record)
                self.save()
            current, old = observed['current'], observed['old-behavior']
            self.assertEqual(current['returncode'], 0, current)
            self.assertTrue(current['result']['allocation_positive_control'])
            for case in current['result']['release']:
                self.assertTrue(case['passed'], case)
                self.assertEqual(case['cpp_allocations'], 0)
                self.assertEqual(case['cpp_deallocations'], 0)
            self.assertTrue(current['result']['natural_silence_new_note']['passed'])
            self.assertNotEqual(old['returncode'], 0, old)
            for case in old['result']['release']:
                self.assertTrue(case['warmed_shifted'], case)
                self.assertFalse(case['passed'], case)
                self.assertGreater(case['max_audio_oracle_error'], 1.e-4, case)
                self.assertGreater(case['max_periodic_oracle_error'], 1.e-4, case)
                self.assertTrue(case['elapsed_release_envelope'], case)
        type(self).passed = True


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    OPTIONS, remaining = parser.parse_known_args()
    unittest.main(argv=[__file__, *remaining])
