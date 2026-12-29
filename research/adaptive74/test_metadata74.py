"""Exercise metadata serialization without compiling or running DSP."""
from pathlib import Path
import importlib.util
import json
import sys
import unittest

import numpy as np

SPEC = importlib.util.spec_from_file_location('metadata74_policy',Path(__file__).resolve().with_name('qualify74.py'))
POLICY = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = POLICY
SPEC.loader.exec_module(POLICY)
OBSERVER = POLICY.load(Path(__file__).resolve().with_name('observer74.py'),'metadata74_names')
OLD = ('eligible_winner_publications','unsupported_selected_offset_publications','refused_fit_publications',
       'period_mismatch_publications','supported_fit_publications','reranked_publications')
COLUMNS = ['full_range_updated','yin_selected_lag','selection_period_samples','selection_hz',
           'selection_confidence','original_earliest_eligible_lag']+['harmonic_'+name for name in OLD]


class MetadataSerialization(unittest.TestCase):
    def check_json(self, result):
        encoded = json.dumps(result,allow_nan=False)
        self.assertEqual(json.loads(encoded),result)
        for value in result['checks'].values():
            self.assertIs(type(value),bool)
        self.assertIs(type(result['passed']),bool)

    def test_zero_route_serializes_native_types(self):
        trace = np.zeros((4,len(COLUMNS)),dtype=np.float64)
        meta = dict(extension_initial_reset_zero=True,extension_final_reset_zero=True,
                    diagnostics=dict.fromkeys(OLD,0),extension_diagnostics=dict.fromkeys(OBSERVER.NAMES,0))
        result = POLICY.extension_checks(trace,trace.copy(),COLUMNS,meta,OBSERVER.NAMES)
        self.assertTrue(result['passed'])
        self.check_json(result)

    def test_old_winner_and_added_acceptance_serialize_native_types(self):
        baseline = np.zeros((4,len(COLUMNS)),dtype=np.float64)
        ix = {name:i for i,name in enumerate(COLUMNS)}
        baseline[1:,ix['original_earliest_eligible_lag']] = 100
        baseline[[1,3],ix['full_range_updated']] = 1
        baseline[1:3,ix['yin_selected_lag']] = 400
        baseline[3,ix['yin_selected_lag']] = 100
        baseline[:,ix['selection_period_samples']] = baseline[:,ix['yin_selected_lag']]
        baseline[1:3,ix['selection_hz']] = 110.25
        baseline[3,ix['selection_hz']] = 441.
        baseline[1:,ix['selection_confidence']] = .99
        for name in ('eligible_winner_publications','supported_fit_publications'):
            baseline[1:,ix['harmonic_'+name]] = [1,1,2]
        baseline[1:,ix['harmonic_reranked_publications']] = 1
        candidate = baseline.copy()
        candidate[3,ix['yin_selected_lag']] = 300
        candidate[3,ix['selection_period_samples']] = 300
        candidate[3,ix['selection_hz']] = 147.
        old = dict.fromkeys(OLD,0)
        old.update(eligible_winner_publications=2,supported_fit_publications=2,reranked_publications=1)
        counts = (2,0,1,1,0,0,1,1,0,0,1,0,1)
        meta = dict(extension_initial_reset_zero=True,extension_final_reset_zero=True,diagnostics=old,
                    extension_diagnostics=dict(zip(OBSERVER.NAMES,counts)))
        result = POLICY.extension_checks(candidate,baseline,COLUMNS,meta,OBSERVER.NAMES)
        self.assertTrue(result['passed'])
        self.assertEqual(result['actual_added_publications'],1)
        self.assertEqual(result['original71_winning_publications'],1)
        self.check_json(result)


if __name__ == '__main__':
    unittest.main()
