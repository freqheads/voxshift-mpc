"""Opt-in adaptive tracker synthetic contracts, without engine/audio rendering."""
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

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / 'plugins/VoxShift/src/AdaptiveVoiceTracker.h'
PROBE = ROOT / 'tests/adaptive_voice_tracker_probe.cpp'
OPTIONS = None


class AdaptiveVoiceTrackerContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if OPTIONS is None:
            raise unittest.SkipTest('Opt-in: run with --output NEW_DIRECTORY using the editable DSP Lab environment')
        cls.output = OPTIONS.output.resolve()
        cls.output.mkdir(parents=True, exist_ok=False)
        # Installed package discovery is mandatory. There is no sibling-header fallback.
        include = Path(subprocess.check_output(
            [sys.executable, '-m', 'dsp_lab', 'cpp', '--include-dir'], text=True).strip())
        shared = [include / 'dsp_lab' / name for name in
                  ['runtime_period_hints.hpp', 'runtime_pitch.hpp', 'runtime_filters.hpp']]
        for path in shared:
            if not path.is_file():
                raise RuntimeError(f'Installed DSP Lab does not contain {path.name}: {include}')
        compiler = os.environ.get('CXX', 'c++')
        common = ['-std=c++17', '-O2', '-Wall', '-Wextra', '-pedantic']
        if platform.system() == 'Darwin':
            sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
            common += ['-isystem', str(sdk / 'usr/include/c++/v1')]
        cls.report = {
            'schema': 'voxshift-adaptive-voice-tracker-v1',
            'objective': 'Observe frequency-dependent past support without hiding low-note fallback or harmonic ambiguity.',
            'scope': 'Synthetic chronological analysis only; no complete engine, private vocals, audio files, CPU timing, installs or hardware.',
            'selection': {'provisional': 'Shortest strong crossing and waveform candidate; lower fundamental explicitly unexcluded.',
                          'confirmed': 'Two stable >=0.90 full-range estimates, <=35 cents apart; earliest trough within absolute0.01 of global CMNDF minimum; strong crossing conflict withholds confirmation. This is policy confirmation, not octave certainty.',
                          'render_selection': 'Use confirmed if available, otherwise explicitly provisional; engine chooses whether provisional trust permits capture.',
                          'filter': 'Caller-owned 80 Hz HP then min(10 kHz,0.475*rate) LP; both mechanisms verify this same filtered stream.',
                          'full_range_hz': [65, 1000], 'window_at_48k': 768,
                          'window_policy': 'max(round(rate*512/48000),ceil((rate/65)/32)*32); baseline W selectable with minimumLowNoteWindowPeriods=0; original first-threshold selection separately selectable.',
                          'cadence_at_48k': 32, 'universal_under_5ms_claim': False},
            'python': sys.executable, 'installed_include_directory': str(include),
            'compiler_version': subprocess.check_output([compiler, '--version'], text=True),
            'source_sha256': {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in [HEADER, PROBE, ROOT / 'tests/adaptive_upper_boundary_checks.h', Path(__file__), *shared]},
            'runs': {},
        }
        cls.results = {}
        for contraction in ['off', 'fast']:
            binary = cls.output / f'adaptive-voice-tracker-{contraction}'
            command = [compiler, *common, '-ffp-contract=' + contraction,
                       '-I' + str(include), '-I' + str(HEADER.parent), str(PROBE), '-o', str(binary)]
            built = subprocess.run(command, capture_output=True, text=True, timeout=60)
            entry = {'build': {'command': command, 'returncode': built.returncode,
                               'stdout': built.stdout, 'stderr': built.stderr}}
            cls.report['runs'][contraction] = entry
            cls.save()
            if built.returncode:
                raise RuntimeError(built.stderr)
            entry['build']['binary_sha256'] = hashlib.sha256(binary.read_bytes()).hexdigest()
            run = subprocess.run([str(binary)], capture_output=True, text=True, timeout=60)
            entry['run'] = {'returncode': run.returncode, 'stderr': run.stderr,
                            'result': json.loads(run.stdout)}
            cls.results[contraction] = entry['run']['result']
            cls.save()

    @classmethod
    def save(cls):
        (cls.output / 'summary.json').write_text(json.dumps(cls.report, indent=2) + '\n')

    def test_compiled_contracts(self):
        for mode, result in self.results.items():
            with self.subTest(mode=mode):
                self.assertEqual(self.report['runs'][mode]['run']['returncode'], 0)
                for name, passed in result['contracts'].items():
                    self.assertTrue(passed, name)

    def test_high_notes_have_earlier_support_without_false_confirmation_claim(self):
        for mode, result in self.results.items():
            cases = {case['name']: case for case in result['cases']}
            with self.subTest(mode=mode):
                high = cases['sine-1000']
                low = cases['sine-65']
                self.assertGreater(high['first_correct_provisional_sample'], 0)
                self.assertGreater(low['first_correct_provisional_sample'], high['first_correct_provisional_sample'])
                self.assertLess(high['first_correct_provisional_sample'], 240)
                self.assertGreater(low['first_correct_provisional_sample'], 2 * 48000 / 65)
                self.assertGreaterEqual(high['first_confirmed_sample'], high['full_range_required_history'] + 32)

    def test_sine_accuracy_and_support_accounting(self):
        for mode, result in self.results.items():
            for case in result['cases']:
                if not (case['name'].startswith('sine-') or case['name'].startswith('rate-')):
                    continue
                with self.subTest(mode=mode, case=case['name']):
                    self.assertGreater(case['first_correct_provisional_sample'], 0)
                    self.assertLess(abs(case['last_selected_error_cents']), 20.)
                    self.assertGreaterEqual(case['first_provisional_total_history'], case['first_provisional_waveform_history'])
                    self.assertLessEqual(case['first_provisional_total_history'], case['first_provisional_sample'])

    def test_upper_boundary_actual_publications_are_accurate(self):
        for mode, result in self.results.items():
            cases = {case['name']: case for case in result['cases']}
            # 48k is the existing integer-period control;44.1/88.2k exercise
            # a physical1000Hz period below the first integer search lag.
            for name in ('sine-1000', 'rate-44100-1000', 'rate-88200-1000'):
                population = cases[name]['upper_boundary_publications']
                with self.subTest(mode=mode, case=name):
                    self.assertGreater(population['eligible_publications'], 0)
                for stream, values in population['streams'].items():
                    with self.subTest(mode=mode, case=name, stream=stream):
                        self.assertGreater(values['valid_publications'], 0)
                        self.assertEqual(values['invalid_available_publications'], 0)
                        self.assertEqual(values['valid_publications'] + values['unavailable_publications']
                                         + values['invalid_available_publications'], population['eligible_publications'])
                        self.assertLess(values['maximum_absolute_error_cents'], 5.)

    def test_ambiguous_and_wrong_early_estimates_are_retained(self):
        for mode, result in self.results.items():
            cases = {case['name']: case for case in result['cases']}
            with self.subTest(mode=mode):
                weak = cases['weak-fundamental-dominant-fourth']
                self.assertGreater(weak['wrong_selected_samples'], 0)
                self.assertTrue(weak['early_wrong'])
                self.assertGreater(weak['wrong_confirmed_samples'], 0)
                self.assertGreater(weak['confirmed_ambiguous_samples'], 0)
                self.assertTrue(any(e['confirmed'] and e['integer_multiple_ambiguity']
                                    for e in weak['early_wrong']))
                self.assertGreater(cases['sine-800']['ambiguous_samples'], 0)
                for name in ['transition-110-to-800', 'reacquisition-220-gap-660']:
                    self.assertGreater(cases[name]['first_correct_after_change_sample'], 0)
                    self.assertGreater(cases[name]['first_confirmed_after_change_sample'], 0)
                    # All errors are counted; a safe abstention need not create one.
                    if cases[name]['wrong_selected_samples']:
                        self.assertTrue(cases[name]['early_wrong'])

    def test_full_range_fallback_when_crossings_are_unavailable(self):
        for mode, result in self.results.items():
            cases = {case['name']: case for case in result['cases']}
            with self.subTest(mode=mode):
                below = cases['amplitude-below-hysteresis']
                self.assertEqual(below['provisional_samples'], 0)
                self.assertGreater(below['confirmed_samples'], 0)
                self.assertLess(abs(below['last_selected_error_cents']), 20.)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    OPTIONS, remaining = parser.parse_known_args()
    unittest.main(argv=[__file__, *remaining])
