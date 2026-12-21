"""Ranking must not let neutral/synthetic gains hide shifted vocal behavior."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'comparison'))
import formant200 as campaign
import formant_study as study


def summary(residual, spectral):
    rows = []
    for probe in campaign.PROBES:
        for formant in map(float, study.FORMANTS.split(',')):
            rows.append({'id':probe+'/'+study.case_name(formant),
                         'settings':study.controls(formant), 'reference_settings':{'fixed':True},
                         'raw':{'residual_rms_dbfs':residual, 'spectral_magnitude_rmse_db':spectral},
                         'fixed_delay':{'residual_rms_dbfs':residual, 'spectral_magnitude_rmse_db':spectral}})
    return {'rate':48000, 'block':128, 'rows':rows}


class Formant200PolicyTests(unittest.TestCase):
    def test_primary_excludes_neutral_and_diagnostics(self):
        original, previous, candidate = summary(-10,10), summary(-20,5), summary(-22,4)
        for row in candidate['rows']:
            if row['settings']['Formant']==0 or row['id'].startswith(('user-04/', 'user-05/')):
                for view in campaign.VIEWS:
                    row[view].update(residual_rms_dbfs=-1000, spectral_magnitude_rmse_db=-1000)
        measured = campaign.aggregate(candidate, original, previous)
        self.assertEqual(measured['score_db'], -1.5)
        shifted = measured['aggregate']['shifted']['fixed_delay']['vs_B088']
        self.assertLess(shifted['class_balanced_mixed_score_db'], -100)
        self.assertEqual(shifted['natural_change_db'],
                         {'residual_rms_dbfs':-2.0, 'spectral_magnitude_rmse_db':-1.0})

    def test_unchanged_anchor_has_zero_primary(self):
        original, previous = summary(-10,10), summary(-20,5)
        self.assertEqual(campaign.aggregate(deepcopy(previous), original, previous)['score_db'], 0)

    def test_partial_nonfinite_or_changed_controls_cannot_rank(self):
        baseline = summary(-20,5)
        partial = deepcopy(baseline);partial['rows'].pop()
        nonfinite = deepcopy(baseline);nonfinite['rows'][0]['raw']['residual_rms_dbfs']=float('nan')
        changed = deepcopy(baseline);changed['rows'][0]['settings']['Drive']=10
        for candidate in (partial,nonfinite,changed):
            with self.subTest(candidate=candidate['rows'][0]['id']):
                with self.assertRaises(ValueError):
                    campaign.aggregate(candidate, baseline, baseline)
