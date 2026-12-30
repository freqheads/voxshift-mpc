"""Publication accounting checks; no DSP, compilation or replay."""
from pathlib import Path
import importlib.util
import json
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('summary76_checked',HERE/'summarize76.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class Publication(unittest.TestCase):
    def test_marginals_produce_bounds_not_invented_intersections(self):
        result=m.intersection_bounds({'veto_x':3,'accept_x':10,'x_pair_count_rms_would_keep':11},'x')
        self.assertEqual(result['alternative_keeps_among_actual_vetoes_lower'],1)
        self.assertEqual(result['alternative_keeps_among_actual_vetoes_upper'],3)
        self.assertNotEqual(result['alternative_keeps_among_actual_vetoes_lower'],result['alternative_keeps_among_actual_vetoes_upper'])

    def test_exact_noisy48k_phase37_bound(self):
        result=m.intersection_bounds({'veto_x':6,'accept_x':844,'x_pair_count_rms_would_keep':850},'x')
        self.assertEqual(result['alternative_keeps_among_actual_vetoes_lower'],6)
        self.assertEqual(result['alternative_keeps_among_actual_vetoes_upper'],6)

    def test_public_scalar_scope_and_counterexamples(self):
        text=(m.OWN/'summary.json').read_text();summary=json.loads(text)
        self.assertNotIn('original32_age_contributions',text)
        self.assertEqual(len(summary['cases']),62)
        self.assertEqual(len(summary['prospective77_counterexamples']),6)
        self.assertTrue(all(len(row['witnesses'])<=8 for row in summary['cases']))
        self.assertFalse(summary['production_acceptance']);self.assertFalse(summary['tracker_changed'])
        json.dumps(summary,allow_nan=False)

    def test_fixed78_counterexample_survives_both_predicates(self):
        summary=json.loads((m.OWN/'summary.json').read_text())
        self.assertEqual(len(summary['posthoc78']['known_wrong_rescues']),2)
        for row in summary['posthoc78']['known_wrong_rescues']:
            self.assertEqual(row['frame'],28962)
            q=row['youngest8']
            self.assertGreater(q['reference_energy'],8.e-10)
            self.assertGreater(q['normalized_short'],1.e-6)
            self.assertGreater(q['normalized_short'],4*q['normalized_long'])
            self.assertEqual(row['nested63']['hypothetical_keep_pair_count_rms'],1.)
        self.assertFalse(summary['posthoc78']['independent_holdout'])


if __name__=='__main__':unittest.main()
