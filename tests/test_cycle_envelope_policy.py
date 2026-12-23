"""Opt-in source-only cycle-envelope design checks; no engine/audio/timing.

Run in the immutable DSP Lab environment with --output NEW_DIRECTORY.
The only compilation is a small isolated header probe. The fixture's envelope
is the existing public 800/1600/3200Hz design, with optional declared period4
carrier ripple. No private vocals, fitting, normalization or engine is used.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import unittest

import numpy as np
from scipy.signal import find_peaks

from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / 'plugins/VoxShift/src/CycleEnvelopePolicy.h'
PROBE = ROOT / 'tests/cycle_envelope_policy_probe.cpp'
PIN = 'e6f2cd33f65ef3605825783325dd7b4bb6aed670'
OPTIONS = None


def centers(magnitudes, f0):
    """The existing fixture's independent prominent-peak/3-log-bin observer."""
    levels = 20 * np.log10(np.maximum(np.asarray(magnitudes, float), 1e-12))
    levels = levels[:int(8000 // f0)]
    peaks, properties = find_peaks(levels, prominence=3.)
    rows = []
    for j, k in enumerate(peaks):
        if k == 0 or k == len(levels) - 1:
            continue
        a, b, c = levels[k - 1:k + 2]
        divisor = a - 2 * b + c
        offset = float(np.clip(.5 * (a - c) / divisor, -.5, .5)) if divisor < 0 else 0.
        rows.append({'frequency_hz': float((k + 1 + offset) * f0),
                     'magnitude_db': float(b), 'prominence_db': float(properties['prominences'][j])})
    return sorted(sorted(rows, key=lambda r: r['prominence_db'], reverse=True)[:3],
                  key=lambda r: r['frequency_hz'])


class CycleEnvelopeSourceDesign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if OPTIONS is None:
            raise unittest.SkipTest('Opt-in source-only C++ probe: run with --output NEW_DIRECTORY')
        package = toolchain()
        if package.get('editable_install') or package.get('source_commit') != PIN:
            raise AssertionError('Use immutable pinned e6 DSP Lab environment')
        cls.destination = OPTIONS.output.resolve()
        cls.destination.mkdir(parents=True, exist_ok=False)
        cls.workspace = audio_workspace()
        cls.scratch = Path(cls.workspace.__enter__())
        cls.sources = {str(p): sha256(p) for p in [HEADER, PROBE, Path(__file__)]}
        cls.report = {
            'schema': 'voxshift-cycle-envelope-source-design-v1', 'status': 'running',
            'objective': 'Separate a bounded smooth vocal envelope from the complex per-harmonic carrier; retain separately selectable exact R4 and demonstrate public synthetic envelope behavior.',
            'scope': 'Source-only header composition. No engine, waveform rendering, vocals, CPU timing, native wrapper, install, hardware or listening evidence.',
            'dsp_lab': package, 'source_sha256': cls.sources,
            'policy': {
                'source_f0_hz': 110., 'sample_rate_hz_for_output_nyquist_only': 48000,
                'maximum_harmonic': 217, 'P_F_ratios': [.5, 1., 2.],
                'full_core_control_contract': {
                    'P_inclusive': [.125, 8.], 'F_inclusive': [.25, 4.],
                    'nominal_UI_P_F_inclusive': [.5, 2.],
                    'automatic_pitch_clamp_st': [-36., 36.],
                    'legacy_effective_formant_clamp_st': [-24., 24.],
                    'source_bins': 'Strictly below 24kHz for each declared source F0; output Nyquist remains caller-owned.',
                    'errors': 'Next representable values outside each exact bound, nonfinite inputs and nonfinite arithmetic fail without changing output/model.',
                },
                'fixture_formants_hz': [800., 1600., 3200.],
                'fixture_gaussian_sigma_hz': [180., 240., 360.],
                'fixture_amplitudes': [1., .7, .5],
                'fixture_base': '.03*exp(-hz/9000)',
                'carrier_phase_radians': '.17*h+.001*h*h',
                'period4_ripple_db_by_h_mod4': [9., -9., -3., 3.],
                'width_profiles': {'vocal180Hz2F0': 'triangular radius=max(180Hz,2*sourceF0)',
                                   'vocal300Hz3F0': 'triangular radius=max(300Hz,3*sourceF0)'},
                'floor_amplitude_relative_to_peak': {'r4': .001, 'vocal': .0001},
                'smoothing_clock': 'Once per accepted cycle; spectral smoothing only, no inter-generation temporal state.',
                'support': 'Available-bin edge-renormalized weights; low endpoint held; high vocal endpoint tapers to floor over one radius; R4 constant endpoints retained.',
                'acceptance': 'Exact R4 scalar/original law; exact vocal P==F complex carrier; no new harmonic/phase; finite bound/error/allocation contracts; remote x10 line produces target x10 only in R4, vs x10^(1/2) and x10^(1/3) for declared widths.',
                'formant_observer': 'Independent top3 >3dB-prominent peaks under8kHz; 3-log-bin interpolation. Nonneutral center errors and raw magnitude behavior are descriptive, with no new sonic-fidelity gate.',
                'fitting_normalization': 'None; raw complex source magnitudes and resulting coefficients retained.',
            }, 'tests': []}
        cls.save()
        include = get_include()
        cls.compiler = os.environ.get('CXX', 'c++')
        flags = ['-std=c++17', '-O2', '-Wall', '-Wextra', '-pedantic']
        if platform.system() == 'Darwin':
            sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
            flags += ['-isystem', str(sdk / 'usr/include/c++/v1')]
        cls.binary = cls.scratch / 'cycle-envelope-policy-probe'
        command = [cls.compiler, *flags, '-I' + str(HEADER.parent), '-I' + str(include), str(PROBE), '-o', str(cls.binary)]
        built = subprocess.run(command, capture_output=True, text=True, timeout=60)
        cls.report['build'] = {'command': command, 'returncode': built.returncode,
            'stdout': built.stdout, 'stderr': built.stderr,
            'compiler_version': subprocess.check_output([cls.compiler, '--version'], text=True),
            'binary_sha256': sha256(cls.binary) if cls.binary.exists() else None,
            'shared_smoothing_sha256': sha256(include / 'dsp_lab/runtime_smoothing.hpp')}
        cls.save()
        built.check_returncode()

    @classmethod
    def save(cls):
        write_json(cls.destination / 'summary.json', cls.report)

    @classmethod
    def tearDownClass(cls):
        cls.report['sources_unchanged'] = cls.sources == {p: sha256(p) for p in cls.sources}
        passed = len(cls.report['tests']) == 4 and all(t['passed'] for t in cls.report['tests'])
        cls.report['status'] = 'passed' if passed and cls.report['sources_unchanged'] else 'failed'
        cls.save()
        cls.workspace.__exit__(None, None, None)

    def setUp(self):
        self.previous_failures = len(self._outcome.result.failures) + len(self._outcome.result.errors)

    def tearDown(self):
        result = self._outcome.result
        self.report['tests'].append({'name': self._testMethodName,
            'passed': self.previous_failures == len(result.failures) + len(result.errors)})
        self.save()

    @classmethod
    def probe(cls, mode):
        result = subprocess.run([str(cls.binary), mode], capture_output=True, text=True, timeout=15)
        document = {'returncode': result.returncode, 'stderr': result.stderr, 'result': json.loads(result.stdout)}
        write_json(cls.destination / (mode + '.json'), document)
        return document

    def test_01_contracts_and_jagged_carrier_separation(self):
        document = self.probe('contracts')
        self.report['contracts'] = document
        self.assertEqual(document['returncode'], 0, document)
        for key, value in document['result'].items():
            if isinstance(value, bool):
                self.assertTrue(value, key)
        ratios = document['result']['remote_line_x10_target_h7_ratios']
        for actual, expected in zip(ratios, [10., math.sqrt(10.), 10 ** (1 / 3)]):
            self.assertAlmostEqual(actual, expected, places=12)

    def test_02_public_three_formant_fixture_and_raw_magnitudes(self):
        document = self.probe('fixtures')
        self.assertEqual(document['returncode'], 0)
        cases = document['result']['cases']
        self.assertEqual(len(cases), 54)
        descriptive = []
        for case in cases:
            actual = np.asarray(case['magnitudes'])
            source = np.asarray(case['source_magnitudes'])
            env = np.asarray(case['envelope_magnitudes'])
            self.assertTrue(np.isfinite(actual).all())
            self.assertTrue((actual >= 0).all())
            self.assertEqual(len(actual), 217)
            if case['profile'] != 'r4SignificantLines':
                self.assertTrue((env >= case['floor'] * (1 - 1e-12)).all())
                if case['P'] == case['F']:
                    supported = np.arange(1, 218) * case['P'] * 110 < 24000
                    np.testing.assert_array_equal(actual[supported], source[supported])
            peaks = centers(actual, 110 * case['P'])
            row = {k: v for k, v in case.items() if not k.endswith('magnitudes')}
            row['centers'] = peaks
            row['analytic_formant_targets_hz'] = [f * case['F'] for f in [800., 1600., 3200.]]
            row['sorted_center_errors_st'] = [12 * math.log2(peak['frequency_hz'] / target)
                for peak, target in zip(peaks, row['analytic_formant_targets_hz'])] if len(peaks) == 3 else None
            row['raw_peak_harmonic_amplitude'] = float(actual.max())
            row['source_peak_harmonic_amplitude'] = float(source.max())
            row['magnitude_ratio_range_nonzero_source'] = [float((actual / source).min()), float((actual / source).max())]
            descriptive.append(row)
        self.report['fixture_centers_and_magnitudes'] = descriptive
        clean_neutral = [c for c in descriptive if not c['jagged'] and c['P'] == 1 and c['F'] == 1]
        self.assertEqual(len(clean_neutral), 3)
        for case in clean_neutral:
            self.assertEqual(len(case['centers']), 3)
            for peak, target in zip(case['centers'], [800, 1600, 3200]):
                self.assertLess(abs(peak['frequency_hz'] - target), 55.)

    def test_03_declared_storage_and_profile_bounds(self):
        self.assertNotIn('#include "LowLatencyVoiceEngine.h"', PROBE.read_text())
        self.assertNotIn('#include "LowLatencyVoiceEngine.h"', HEADER.read_text())
        self.assertLess(self.report['contracts']['result']['object_bytes'], 22000)
        self.assertEqual(len(self.report['policy']['width_profiles']), 2)

    def test_04_full_core_control_endpoints_and_transactional_failures(self):
        document = self.probe('full-controls')
        self.report['full_core_controls'] = document
        self.assertEqual(document['returncode'], 0, document)
        result = document['result']
        for key, value in result.items():
            if isinstance(value, bool):
                self.assertTrue(value, key)
        self.assertEqual(result['F_ratios'], [.25, .5, 1., 2., 4.])
        cases = {case['name']: case for case in result['cases']}
        self.assertEqual(set(cases), {'quantize_min', 'quantize_max', 'robot_min',
                                     'robot_max', 'core_min', 'core_max'})
        self.assertAlmostEqual(cases['quantize_min']['P'], 2 ** (-12.5 / 12), places=14)
        self.assertAlmostEqual(cases['quantize_max']['P'], 2 ** (12.5 / 12), places=14)
        self.assertAlmostEqual(cases['robot_min']['P'], .5 * 440 * 2 ** ((60 - 69) / 12) / 1000, places=14)
        self.assertEqual(cases['robot_max']['P'], 8.)
        self.assertEqual(cases['core_min']['P'], .125)
        self.assertEqual(cases['core_max']['P'], 8.)
        for case in cases.values():
            maximum = case['maximum_source_harmonic']
            self.assertLess(maximum * case['source_hz'], 24000.)
            self.assertGreaterEqual((maximum + 1) * case['source_hz'], 24000.)
        self.assertEqual(result['coefficient_checks'], 15 * sum(c['maximum_source_harmonic'] for c in cases.values()))
        self.assertGreater(result['above_output_nyquist_checks'], 0)
        self.assertEqual(result['largest_source_envelope_query'], max(
            c['maximum_source_harmonic'] * c['P'] / .25 for c in cases.values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    OPTIONS, remaining = parser.parse_known_args()
    unittest.main(argv=[__file__, *remaining])
