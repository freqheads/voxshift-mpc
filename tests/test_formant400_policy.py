"""F400 endpoint and strict failures using synthetic scalar-only complete matrices."""
import copy
import contextlib
import io
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'comparison'))
import formant400 as policy
from run import reference_controls


class Formant400PolicyTests(unittest.TestCase):
    def fixture(self):
        results, comparators = {}, {}
        for suite, spec in policy.SUITES.items():
            rows = []
            for i in range(spec['inputs']):
                for formant in map(float, policy.study.FORMANTS.split(',')):
                    settings = policy.study.controls(formant)
                    rows.append({'id': f'user-{i:02}/' + policy.study.case_name(formant),
                                 'settings': settings, 'reference_settings': reference_controls(settings),
                                 **{view: {metric: 0. for metric in policy.METRICS} for view in policy.VIEWS}})
            baseline = {'rate': 48000, 'block': 128, 'rows': rows}
            comparators[suite] = {name: copy.deepcopy(baseline) for name in policy.COMPARATORS}
            results[suite] = copy.deepcopy(baseline)
            for row in results[suite]['rows']:
                if int(row['id'][5:7]) < spec['natural']:
                    for view in policy.VIEWS:
                        for metric in policy.METRICS:
                            row[view][metric] = {'f100': -1., 'f200': -3., 'f300': -5.}[suite]
        return results, comparators

    def test_weights_96_natural_shifts_and_retains_secondary_evidence(self):
        results, comparators = self.fixture()
        report = policy.aggregate(results, comparators)
        self.assertEqual(report['case_count'], 154)
        self.assertEqual(len({r['id'] for r in report['rows']}), 154)
        self.assertAlmostEqual(report['score_db'], -3.25)
        shifted = report['aggregate']['shifted']['fixed_delay']['vs_B088']
        self.assertEqual(shifted['natural']['case_count'], 96)
        self.assertEqual(shifted['synthetic']['case_count'], 36)
        self.assertEqual(shifted['by_suite']['f300']['natural']['mixed_score_db'], -5.)
        self.assertEqual(shifted['by_direction']['negative']['natural']['case_count'], 48)
        self.assertEqual(report['aggregate']['neutral']['raw']['vs_P001']['natural']['case_count'], 16)
        for suite, summary in results.items():
            for row in summary['rows']:
                if row['settings']['Formant'] == 0 or int(row['id'][5:7]) >= policy.SUITES[suite]['natural']:
                    for view in policy.VIEWS:
                        for metric in policy.METRICS:
                            row[view][metric] = 1000.
        changed = policy.aggregate(results, comparators)
        self.assertEqual(changed['score_db'], report['score_db'])
        self.assertGreater(changed['aggregate']['neutral']['raw']['vs_B088']['natural']['dR_db'], 0)

    def test_partial_nonfinite_readback_and_formant_id_cannot_rank(self):
        for failure in ('partial', 'duplicate', 'nonfinite', 'readback', 'settings', 'id'):
            with self.subTest(failure=failure):
                results, comparators = self.fixture()
                row = results['f300']['rows'][0]
                if failure == 'partial':
                    results['f300']['rows'].pop()
                elif failure == 'duplicate':
                    results['f300']['rows'][-1] = copy.deepcopy(row)
                elif failure == 'nonfinite':
                    row['raw'][policy.METRICS[0]] = float('nan')
                elif failure == 'readback':
                    row['reference_settings'] = {}
                elif failure == 'settings':
                    row['settings']['Drive'] = 1
                else:
                    row['settings']['Formant'] = 3
                    row['reference_settings'] = reference_controls(row['settings'])
                with self.assertRaises(ValueError):
                    policy.aggregate(results, comparators)

    def test_missing_comparators_wrong_orientation_and_reference_fail(self):
        for failure in ('missing', 'orientation', 'suite', 'reference'):
            with self.subTest(failure=failure):
                results, comparators = self.fixture()
                if failure == 'missing':
                    comparators['f100'].pop('P001')
                elif failure == 'orientation':
                    comparators = {name: {suite: comparators[suite][name] for suite in policy.SUITES}
                                   for name in policy.COMPARATORS}
                elif failure == 'suite':
                    results.pop('f300')
                else:
                    comparators['f200']['original']['reference_sha256'] = {'changed': 'identity'}
                with self.assertRaises(ValueError):
                    policy.aggregate(results, comparators)

    def test_component_regressions_are_not_hidden_by_mixed_mean(self):
        results, comparators = self.fixture()
        for suite, summary in results.items():
            for row in summary['rows']:
                if int(row['id'][5:7]) < policy.SUITES[suite]['natural'] and row['settings']['Formant'] != 0:
                    row['fixed_delay'][policy.METRICS[0]] = -2.
                    row['fixed_delay'][policy.METRICS[1]] = .5
        report = policy.aggregate(results, comparators)
        self.assertEqual(report['score_db'], -.75)
        self.assertEqual(report['dS_db'], .5)
        group = report['aggregate']['shifted']['fixed_delay']['vs_B088']['natural']
        self.assertEqual(group['worst_metric_regressions'][policy.METRICS[1]]['regression_count'], 96)

    def test_existing_output_is_preserved_before_manifest_access(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            marker = root / 'keep.txt'
            marker.write_text('unchanged')
            args = SimpleNamespace(plan=False, output=root, manifest=root / 'absent.json')
            with self.assertRaises(FileExistsError):
                policy.run(args)
            self.assertEqual(marker.read_text(), 'unchanged')
            self.assertEqual([p.name for p in root.iterdir()], ['keep.txt'])

    def test_exact_manifest_and_controls_are_required_and_plan_does_not_host(self):
        import formant400_models as models
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = models.generate(root / 'models')
            path = root / 'models/candidates.json'
            for identifier in ('R005', 'B088-control', 'P001-control', 'P001-availability-control'):
                self.assertEqual(policy.load_candidate(path, identifier)[2]['candidate_id'], identifier)
            args = SimpleNamespace(manifest=path, candidate_id='R005', catalog=root / 'absent-catalog.json',
                                   plan=True, output=root / 'must-not-exist')
            with patch.object(policy, 'load_catalog', side_effect=AssertionError('plan opened catalog')), contextlib.redirect_stdout(io.StringIO()):
                report = policy.run(args)
            self.assertEqual(report['primary_case_count'], 96)
            self.assertFalse(args.output.exists())
            for failure in ('candidate', 'control'):
                changed = copy.deepcopy(manifest)
                if failure == 'candidate':
                    changed['candidates'][0]['analysis_hop_decimated'] = 256
                else:
                    changed['separate_controls'][0]['exact_anchor'] = 'P001'
                path.write_text(json.dumps(changed))
                with self.assertRaises(ValueError):
                    policy.load_candidate(path, 'R005')


if __name__ == '__main__':
    unittest.main()
