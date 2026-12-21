"""Predeclared reserved-data policy tested entirely on synthetic metric rows."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'comparison'))
import formant200_validation as validation
import formant_study as study

LABELS={f'user-{i:02}':'natural' if i<6 else 'synthetic' for i in range(8)}


def summary(residual,spectral):
    rows=[]
    for probe in LABELS:
        for formant in validation.FORMANTS:
            rows.append({'id':probe+'/'+study.case_name(formant),
                'settings':study.controls(formant),'reference_settings':validation.reference_controls(study.controls(formant)),
                'raw':{'residual_rms_dbfs':residual,'spectral_magnitude_rmse_db':spectral},
                'fixed_delay':{'residual_rms_dbfs':residual,'spectral_magnitude_rmse_db':spectral}})
    return {'rate':48000,'block':128,'rows':rows}


class FrozenValidationTests(unittest.TestCase):
    def setUp(self):
        self.comparators={'original':summary(-10,10),'B088':summary(-20,5)}

    def test_both_comparators_and_both_components_required(self):
        result=validation.assess(summary(-21,4),self.comparators,LABELS)
        self.assertTrue(result['engineering_assessment']['meets_criteria'])
        result=validation.assess(summary(-30,5.1),self.comparators,LABELS)
        self.assertFalse(result['engineering_assessment']['meets_criteria'])
        # A strong waveform gain cannot hide a worsening spectral component.
        self.assertLess(result['aggregate']['fixed_delay']['B088']['natural']['shifted']['mixed_mean_db'],0)

    def test_one_shifted_natural_outlier_fails_bound_despite_mean_gain(self):
        candidate=summary(-22,3)
        candidate['rows'][0]['fixed_delay']['residual_rms_dbfs']=-18.9
        result=validation.assess(candidate,self.comparators,LABELS)
        primary=result['aggregate']['fixed_delay']['B088']['natural']['shifted']
        self.assertLess(primary['mixed_mean_db'],0)
        self.assertFalse(result['engineering_assessment']['meets_criteria'])
        self.assertEqual(primary['case_count'],36)
        self.assertAlmostEqual(primary['worst']['residual_rms_dbfs']['change_db'],1.1)

    def test_neutral_and_synthetic_do_not_change_primary_or_eligibility(self):
        candidate=summary(-21,4)
        before=validation.assess(candidate,self.comparators,LABELS)
        for row in candidate['rows']:
            if row['settings']['Formant']==0 or LABELS[row['id'].split('/')[0]]=='synthetic':
                for view in validation.VIEWS:
                    row[view].update(residual_rms_dbfs=100,spectral_magnitude_rmse_db=100)
        after=validation.assess(candidate,self.comparators,LABELS)
        self.assertEqual(before['engineering_assessment'],after['engineering_assessment'])
        self.assertEqual(before['aggregate']['fixed_delay']['B088']['natural']['shifted'],
                         after['aggregate']['fixed_delay']['B088']['natural']['shifted'])

    def test_partial_or_wrong_control_matrix_and_missing_comparator_fail(self):
        candidate=summary(-21,4)
        partial=deepcopy(candidate);partial['rows'].pop()
        wrong=deepcopy(candidate);wrong['rows'][0]['settings']['Pitch']=1
        for bad in (partial,wrong):
            with self.assertRaises(ValueError):
                validation.assess(bad,self.comparators,LABELS)
        with self.assertRaises(ValueError):
            validation.assess(candidate,{'B088':self.comparators['B088']},LABELS)


class ValidationIntegrityTests(unittest.TestCase):
    def test_swapped_formant_id_and_missing_reference_readback_are_rejected(self):
        comparators={'original':summary(-10,10),'B088':summary(-20,5)}
        for damage in ('id','reference'):
            candidate=summary(-21,4)
            if damage=='id':
                candidate['rows'][0]['settings']=study.controls(-6)
                candidate['rows'][0]['reference_settings']=validation.reference_controls(study.controls(-6))
            else:candidate['rows'][0]['reference_settings']={}
            with self.assertRaises(ValueError):
                validation.assess(candidate,comparators,LABELS)

    @staticmethod
    def manifests():
        entries=[{'id':f'private-source-{i}','kind':'dry_vocal' if i<6 else f'synthetic_{i}',
                  'prepared_path':f'/not-real/input-{i}.wav','prepared_sha256':str(i)*64,
                  'prepared_frames':100} for i in range(8)]
        reserved={'inputs':entries,'input_count':8,'sample_rate_hz':48000,'dtype':'float32','channels':2}
        execution={'inputs':[{'path':e['prepared_path'],'sha256':e['prepared_sha256']} for e in entries],
            'probes':[{'id':f'user-{i:02}','prepared_id':e['id'],'class':'natural' if i<6 else 'synthetic'}
                      for i,e in enumerate(entries)]}
        return execution,reserved

    def test_execution_order_class_and_hash_must_match_sealed_inputs(self):
        execution,reserved=self.manifests()
        self.assertEqual(validation.execution_labels(execution,reserved),LABELS)
        for damage in ('order','class','hash','duplicate'):
            bad=deepcopy(execution)
            if damage=='order':bad['inputs'][0],bad['inputs'][1]=bad['inputs'][1],bad['inputs'][0]
            elif damage=='class':bad['probes'][0]['class']='synthetic'
            elif damage=='hash':bad['inputs'][0]['sha256']='f'*64
            else:bad['probes'].append(deepcopy(bad['probes'][0]))
            with self.assertRaises(ValueError):validation.execution_labels(bad,reserved)

    def test_predeclared_tie_prefers_smaller_worst_regression(self):
        comparators={'original':summary(-10,10),'B088':summary(-20,5)}
        base=validation.assess(summary(-21,4),comparators,LABELS)
        a,b=deepcopy(base),deepcopy(base);a['id']='C001';b['id']='C002'
        first=a['aggregate']['fixed_delay']['B088']['natural']['shifted']
        second=b['aggregate']['fixed_delay']['B088']['natural']['shifted']
        second['mixed_mean_db']=first['mixed_mean_db']+5e-10
        first['worst']['residual_rms_dbfs']['change_db']=.8
        second['worst']['residual_rms_dbfs']['change_db']=.2
        order=validation.assessment_order([a,b])
        self.assertEqual(order['eligible_order'],['C002','C001'])
        self.assertFalse(order['research_incumbent_retained'])
        self.assertTrue(validation.assessment_order([])['research_incumbent_retained'])

    def test_failed_run_does_not_write_into_preexisting_output(self):
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);marker=root/'existing.txt';marker.write_text('preserve')
            arguments=['validation','--manifest',str(root/'missing.json'),
                       '--output-root',str(root),'--report',str(root/'report.json')]
            with patch.object(sys,'argv',arguments):
                with self.assertRaises(FileNotFoundError):validation.main()
            self.assertEqual(sorted(p.name for p in root.iterdir()),['existing.txt'])
            self.assertEqual(marker.read_text(),'preserve')
