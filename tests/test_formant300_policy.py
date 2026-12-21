"""F300 accounting and failure policy; no plugin hosting or private F300 inputs."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'comparison'))
import formant300 as policy
from run import reference_controls


class Formant300PolicyTests(unittest.TestCase):
    def fixture(self):
        results={};comparators={}
        for suite,spec in policy.SUITES.items():
            rows=[]
            for i in range(spec['inputs']):
                for f in map(float,policy.study.FORMANTS.split(',')):
                    settings=policy.study.controls(f)
                    rows.append({'id':f'user-{i:02}/'+policy.study.case_name(f),
                        'settings':settings,'reference_settings':reference_controls(settings),
                        **{v:{m:0. for m in policy.METRICS} for v in policy.VIEWS}})
            baseline={'rate':48000,'block':128,'rows':rows}
            comparators[suite]={label:copy.deepcopy(baseline) for label in ('original','B088')}
            results[suite]=copy.deepcopy(baseline)
            for row in results[suite]['rows']:
                if int(row['id'][5:7])<spec['natural']:
                    for view in policy.VIEWS:
                        for m in policy.METRICS:
                            row[view][m]=-1 if suite=='f100' else -3
        return results,comparators

    def test_primary_weights_ten_inputs_and_keeps_secondary_groups(self):
        results,comparators=self.fixture()
        report=policy.aggregate(results,comparators)
        self.assertEqual(report['case_count'],98)
        self.assertEqual(len({r['id'] for r in report['rows']}),98)
        self.assertAlmostEqual(report['score_db'],-2.2)
        shifted=report['aggregate']['shifted']['fixed_delay']['vs_B088']
        self.assertEqual(shifted['natural']['case_count'],60)
        self.assertEqual(shifted['synthetic']['case_count'],24)
        self.assertEqual(shifted['by_suite']['f100']['natural']['mixed_score_db'],-1)
        self.assertEqual(shifted['by_suite']['f200']['natural']['mixed_score_db'],-3)
        self.assertEqual(report['aggregate']['neutral']['raw']['vs_original']['natural']['case_count'],10)

    def test_comparator_replay_requires_all_196_identities(self):
        rows=[{'comparator':label,'suite':suite,
               'id':f'user-{i:02}/'+policy.study.case_name(float(formant)),
               'samples_byte_equal':True}
              for label in ('original','B088') for suite,spec in policy.SUITES.items()
              for i in range(spec['inputs']) for formant in policy.study.FORMANTS.split(',')]
        check={'cases':196,'all_samples_byte_equal':True,'rows':rows}
        policy.validate_comparator_check(check)
        check['rows'][-1]=check['rows'][0]
        with self.assertRaises(ValueError):policy.validate_comparator_check(check)
        check['rows']=rows[:-1]
        with self.assertRaises(ValueError):policy.validate_comparator_check(check)

    def test_partial_nonfinite_and_wrong_readback_cannot_rank(self):
        for failure in ('partial','nonfinite','readback'):
            with self.subTest(failure=failure):
                results,comparators=self.fixture()
                if failure=='partial': results['f200']['rows'].pop()
                elif failure=='nonfinite': results['f100']['rows'][0]['raw'][policy.METRICS[0]]=float('nan')
                else: results['f100']['rows'][0]['reference_settings']={}
                with self.assertRaises(ValueError):policy.aggregate(results,comparators)


if __name__=='__main__':unittest.main()
