"""F500 policy and audio-retention failures; synthetic fixtures, zero hosting."""
import contextlib
import copy
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from scipy.io import wavfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'comparison'))
import formant500 as policy
from candidate_host import PARAMETERS
from dsp_lab.provenance import sha256, toolchain, write_json
from run import reference_controls


def scalar_fixture():
    results, comparators = {}, {}
    for suite, spec in policy.SUITES.items():
        rows = []
        for i in range(spec['inputs']):
            for formant in map(float, policy.study.FORMANTS.split(',')):
                settings = policy.study.controls(formant)
                rows.append({'id': f'user-{i:02}/' + policy.study.case_name(formant),
                             'settings': settings, 'reference_settings': reference_controls(settings),
                             **{view: {metric: 0. for metric in policy.METRICS} for view in policy.VIEWS}})
        baseline = {'rate': 48000, 'block': 128, 'rows': rows, 'calibration': {'candidate_offset_frames': 0}}
        comparators[suite] = {name: copy.deepcopy(baseline) for name in policy.COMPARATORS}
        results[suite] = copy.deepcopy(baseline)
        for row in results[suite]['rows']:
            if int(row['id'][5:7]) < spec['natural']:
                for view in policy.VIEWS:
                    for metric in policy.METRICS:
                        row[view][metric] = {'f100': -1., 'f200': -3., 'f300': -5., 'f400': -7.}[suite]
    return results, comparators


class FourSuitePolicy(unittest.TestCase):
    def test_equal_natural_input_weight_and_all_secondary_evidence(self):
        results, comparators = scalar_fixture()
        report = policy.aggregate(results, comparators)
        self.assertEqual(report['case_count'], 210)
        self.assertEqual(len({r['id'] for r in report['rows']}), 210)
        self.assertEqual(report['natural_input_count'], 22)
        self.assertEqual(report['diagnostic_input_count'], 8)
        self.assertAlmostEqual(report['score_db'], -94 / 22)
        primary = report['aggregate']['shifted']['fixed_delay']['vs_B088']
        self.assertEqual(primary['natural']['case_count'], 132)
        self.assertEqual(primary['synthetic']['case_count'], 48)
        self.assertEqual(primary['by_direction']['negative']['natural']['case_count'], 66)
        self.assertEqual(primary['by_suite']['f400']['natural']['mixed_score_db'], -7.)
        self.assertEqual(report['aggregate']['neutral']['raw']['vs_S003']['natural']['case_count'], 22)
        for suite, summary in results.items():
            for row in summary['rows']:
                if row['settings']['Formant'] == 0 or int(row['id'][5:7]) >= policy.SUITES[suite]['natural']:
                    for view in policy.VIEWS:
                        for metric in policy.METRICS:
                            row[view][metric] = 1000.
        self.assertEqual(policy.aggregate(results, comparators)['score_db'], report['score_db'])

    def test_component_regression_is_preserved_in_negative_mixed_score(self):
        results, comparators = scalar_fixture()
        for summary in results.values():
            for row in summary['rows']:
                row['fixed_delay'][policy.METRICS[0]] = -2.
                row['fixed_delay'][policy.METRICS[1]] = .5
        report = policy.aggregate(results, comparators)
        self.assertEqual(report['score_db'], -.75)
        self.assertEqual(report['dS_db'], .5)
        self.assertEqual(report['aggregate']['shifted']['fixed_delay']['vs_B088']['natural']
                         ['worst_metric_regressions'][policy.METRICS[1]]['regression_count'], 132)

    def test_incomplete_nonfinite_control_and_reference_changes_fail(self):
        for failure in ('partial', 'duplicate', 'nonfinite', 'readback', 'controls', 'reference', 'comparator'):
            with self.subTest(failure=failure):
                results, comparators = scalar_fixture()
                row = results['f400']['rows'][0]
                if failure == 'partial': results['f400']['rows'].pop()
                elif failure == 'duplicate': results['f400']['rows'][-1] = copy.deepcopy(row)
                elif failure == 'nonfinite': row['raw'][policy.METRICS[0]] = float('nan')
                elif failure == 'readback': row['reference_settings'] = {}
                elif failure == 'controls': row['settings']['Drive'] = 1
                elif failure == 'reference': comparators['f400']['S003']['reference_sha256'] = {'changed': 'identity'}
                else: comparators['f400'].pop('S003')
                with self.assertRaises(ValueError): policy.aggregate(results, comparators)

    def test_existing_output_precedes_loader_and_plan_does_not_open_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'keep').write_text('unchanged')
            args = SimpleNamespace(plan=False, output=root)
            with patch.object(policy, 'load_candidate', side_effect=AssertionError('opened loader')):
                with self.assertRaises(FileExistsError): policy.run(args)
            self.assertEqual([p.name for p in root.iterdir()], ['keep'])
            candidate = {'candidate_id': 'unit-model', 'definitions': {}, 'project_dir': str(root), 'exact_anchor': None}
            args = SimpleNamespace(plan=True, output=root / 'absent', manifest=root / 'absent.json',
                                   candidate_id='unit-model', catalog=root / 'absent-catalog.json')
            with patch.object(policy, 'load_catalog', side_effect=AssertionError('opened catalog')), contextlib.redirect_stdout(io.StringIO()):
                plan = policy.run(args, model_loader=lambda *args: (None, {'separate_controls': []}, candidate))
            self.assertEqual(plan['case_count'], 210)
            self.assertEqual(plan['primary_case_count'], 132)
            self.assertEqual(plan['audio_retention']['retained_audio_subset'], [])
            self.assertFalse(args.output.exists())


class AudioRetention(unittest.TestCase):
    def execute(self, root, *, fail_suite=None, late_failure=False):
        results, comparators = scalar_fixture()
        roots = []
        def fake_study(args):
            suite = args.output.name
            args.output.mkdir(parents=True)
            roots.append(args.output)
            (args.output / 'candidate.wav').write_bytes(b'unit audio ' + suite.encode())
            (args.output / 'unexpected-hidden-artifact').write_bytes(b'preserve whole subtree')
            write_json(args.output / 'exact-manifest.json', {'suite': suite, 'settings': 'unit fixture'})
            if suite == fail_suite:
                raise RuntimeError('injected study failure')
            return results[suite]
        readback = {'rows': {suite + '/' + row['id']: {'verified': True}
                             for suite, summary in results.items() for row in summary['rows']}, 'control_replay': None}
        def finalize(*args):
            if late_failure: raise ValueError('injected post-capture source change')
            return {'status': 'unit complete'}
        with patch.object(policy.study, 'run', side_effect=fake_study) as run, \
                patch.object(policy, 'verify_studies', return_value=readback) as verify:
            try:
                returned = policy.capture_development(root, root / 'unit-binary', [], [],
                    {'suites': {s: {'archive': root / 'unit-archive'} for s in policy.SUITES}},
                    comparators, {s: [] for s in policy.SUITES}, finalize=finalize)
                return returned, roots, run.call_count, verify.call_count
            except BaseException as error:
                error.unit_roots = roots
                error.unit_calls = run.call_count
                raise

    def test_success_retains_exact_json_once_and_disposes_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            returned, roots, count, verify_count = self.execute(root)
            self.assertEqual(returned['status'], 'unit complete')
            self.assertEqual((count, verify_count), (4, 1))
            self.assertTrue(all(not p.exists() for p in roots))
            self.assertFalse(list(root.rglob('*.wav')))
            for suite in policy.SUITES:
                self.assertEqual((root / 'studies' / suite / 'exact-manifest.json').read_bytes(),
                                 (json.dumps({'suite': suite, 'settings': 'unit fixture'}, indent=2, allow_nan=False) + '\n').encode())
            retention = policy.study.read_json(root / 'audio-retention.json')
            self.assertFalse(retention['available_for_later_rehash'])
            self.assertEqual(retention['retained_audio_subset'], [])

    def test_early_and_late_failures_move_entire_workspace_before_cleanup(self):
        for failure in ('f200', 'late'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with self.assertRaises((RuntimeError, ValueError)) as caught:
                    self.execute(root, fail_suite='f200' if failure == 'f200' else None, late_failure=failure == 'late')
                count = 2 if failure == 'f200' else 4
                self.assertEqual(caught.exception.unit_calls, count)
                self.assertTrue(all(not p.exists() for p in caught.exception.unit_roots))
                retained = root / 'failed-audio-workspace/studies'
                self.assertEqual(len(list(retained.rglob('candidate.wav'))), count)
                self.assertEqual(len(list(retained.rglob('unexpected-hidden-artifact'))), count)
                self.assertEqual((retained / 'f100/candidate.wav').read_bytes(), b'unit audio f100')
                retention = policy.study.read_json(root / 'audio-retention.json')
                self.assertTrue(retention['available_for_later_rehash'])
                self.assertEqual(retention['status'], 'entire_failure_workspace_retained')


class CaptureReadback(unittest.TestCase):
    def fixture(self, root):
        case = root / 'case'; (case / 'reference').mkdir(parents=True)
        binary = root / 'unit-not-native'; binary.write_bytes(b'unit binary identity')
        source = np.random.default_rng(5).normal(0, .01, (2048, 2)).astype('float32')
        path = root / 'input.wav'; wavfile.write(path, 48000, source)
        wavfile.write(case / 'candidate.wav', 48000, source * .75)
        wavfile.write(case / 'reference/output.wav', 48000, source * .8)
        write_json(case / 'reference/manifest.json', {'readback': 'unit-reference'})
        settings = policy.study.controls(-3)
        manifest = {'settings': settings, 'plugin_sha256': sha256(binary), 'sample_rate': 48000,
                    'block_size': 128, 'frames': len(source), 'program': 0, 'normalization': 'none', 'reported_latency_samples': 0,
                    'host_latency_compensation': False, 'reset': 'fresh instance; controls before mains-on',
                    'dsp_lab': toolchain(), 'input_sha256': sha256(path), 'output_sha256': sha256(case / 'candidate.wav'),
                    'readback': {name: {'units': settings[name], 'normalized': (settings[name] - lo) / (hi - lo)}
                                 for name, lo, hi in PARAMETERS}}
        write_json(case / 'candidate-manifest.json', manifest)
        return case, path, binary, settings

    def test_relocated_fixture_checks_bytes_controls_and_finite_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = root / 'original'; original.mkdir(); self.fixture(original)
            relocated = root / 'different location'; shutil.copytree(original, relocated)
            case, path, binary, settings = relocated / 'case', relocated / 'input.wav', relocated / 'unit-not-native', policy.study.controls(-3)
            with patch.object(policy.study, 'validate_reference', return_value={'readback': 'unit-reference', 'reported_latency_samples': 0}):
                evidence, _, candidate = policy.verify_capture(case, path, settings, binary)
                self.assertTrue(evidence['all_audio_finite'])
                self.assertEqual(candidate.shape, (2048, 2))
                manifest = policy.study.read_json(case / 'candidate-manifest.json')
                manifest['readback']['Formant']['units'] = 0
                write_json(case / 'candidate-manifest.json', manifest)
                with self.assertRaises(ValueError): policy.verify_capture(case, path, settings, binary)
                manifest['readback']['Formant']['units'] = -3
                write_json(case / 'candidate-manifest.json', manifest)
                damaged = np.zeros((2048, 2), dtype='float32'); damaged[0, 0] = np.nan
                wavfile.write(case / 'candidate.wav', 48000, damaged)
                with self.assertRaises(ValueError): policy.verify_capture(case, path, settings, binary)


class CompleteIndependentReadback(unittest.TestCase):
    def make_studies(self, root):
        studies_root = root / 'relocated studies'
        results, comparators = scalar_fixture()
        catalog = {'suites': {}}
        audio = np.random.default_rng(17).normal(0, .01, (2048, 2)).astype('float32')
        reference = audio * .9
        measured = policy.compare(reference, audio, 48000)
        impulse = np.zeros((13000, 2), dtype='float32'); impulse[12003] = .25
        for suite, summary in results.items():
            current = studies_root / suite; current.mkdir(parents=True)
            prior = root / 'prior arrays' / suite; prior.mkdir(parents=True)
            catalog['suites'][suite] = {'summaries': {'S003': {'path': str(prior / 'summary.json')}}}
            summary['calibration'] = {'candidate_offset_frames': 0,
                                     'measured_impulse_peak_delay_samples': {'candidate': 3, 'reference': 3},
                                     'reported_latency_samples': {'candidate': 0, 'reference': 0}}
            write_json(current / 'calibration.json', summary['calibration'])
            for row in summary['rows']:
                row['path'] = row['id']; row['raw'] = copy.deepcopy(measured); row['fixed_delay'] = copy.deepcopy(measured)
                old = prior / row['id']; old.mkdir(parents=True)
                wavfile.write(old / 'candidate.wav', 48000, audio)
            comparators[suite]['S003'] = copy.deepcopy(summary)
            write_json(current / 'summary.json', summary)
        def readback(case, *args):
            data = impulse if case.name == 'calibration' else audio
            ref = impulse if case.name == 'calibration' else reference
            return {'audio_sha256': {'candidate': 'unit-hash'}, 'verified': True,
                    'reported_latency_samples': {'candidate': 0, 'reference': 0}}, ref, data
        return studies_root, results, comparators, catalog, readback

    def test_full_210_case_replay_then_detects_final_case_array_change(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            studies_root, results, comparators, catalog, readback = self.make_studies(root)
            with patch.object(policy, 'verify_capture', side_effect=readback) as capture:
                report = policy.verify_studies(studies_root, results, root / 'unit', catalog, comparators, 'S003')
                self.assertEqual(capture.call_count, 214)
                self.assertEqual(len(report['rows']), 210)
                self.assertTrue(report['control_replay']['all_samples_byte_equal'])
            previous = Path(catalog['suites']['f400']['summaries']['S003']['path']).parent
            path = previous / results['f400']['rows'][-1]['path'] / 'candidate.wav'
            wavfile.write(path, 48000, np.zeros((2048, 2), dtype='float32'))
            with patch.object(policy, 'verify_capture', side_effect=readback) as capture:
                with self.assertRaisesRegex(ValueError, '210-case sample-byte replay'):
                    policy.verify_studies(studies_root, results, root / 'unit', catalog, comparators, 'S003')
                self.assertEqual(capture.call_count, 214)
            failed = policy.study.read_json(studies_root.parent / 'control-replay.json')
            self.assertEqual(failed['cases'], 210)
            self.assertFalse(failed['rows'][-1]['samples_byte_equal'])

    def test_changed_raw_metric_and_cross_suite_calibration_fail(self):
        for kind in ('metric', 'calibration'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                studies_root, results, comparators, catalog, readback = self.make_studies(root)
                if kind == 'metric': results['f400']['rows'][-1]['raw'][policy.METRICS[0]] += .01
                else: results['f400']['calibration']['candidate_offset_frames'] = 1
                write_json(studies_root / 'f400/summary.json', results['f400'])
                with patch.object(policy, 'verify_capture', side_effect=readback):
                    with self.assertRaisesRegex(ValueError, 'Independent'):
                        policy.verify_studies(studies_root, results, root / 'unit', catalog, comparators)


if __name__ == '__main__': unittest.main()
