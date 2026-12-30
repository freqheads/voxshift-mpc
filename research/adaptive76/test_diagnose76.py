"""Authored scalar/schema controls. No compile, tracker, replay or DSP run."""
from pathlib import Path
import importlib.util
import json
import math
import unittest

import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('test76_adapter',HERE/'diagnose76.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class Accounting(unittest.TestCase):
    def test_fixed_subset_and_work_bound(self):
        summary=json.loads((m.ROOT/'evidence/adaptive75/summary.json').read_text())
        public_fixtures=[row for row in summary['cases'] if row['FP']=='production']
        ids=m.fixture_ids(public_fixtures)
        rows=[row for row in summary['cases'] if row['id'] in ids]
        self.assertEqual(len(rows),62);self.assertEqual(sum(row['guard_counts']['proposed_publications'] for row in rows),48488)
        bound=0
        for row in rows:
            window=704 if row['rate']==44100 else 768
            bound+=row['guard_counts']['proposed_publications']*(32+63+len(m.grids(window)['contiguous'])+4*32)*3*16
        self.assertEqual(bound,2158621824)

    def test_nested_grid_same_support_and_old_points(self):
        for window in (704,768):
            grid=m.grids(window)
            self.assertEqual(len(grid['nested63']),63)
            self.assertTrue(set(grid['original32'])<set(grid['nested63']))
            self.assertEqual((min(grid['nested63']),max(grid['nested63'])),(8,window-9))
            self.assertEqual(len(grid['contiguous']),window-16)

    def test_energy_floor_semantics_are_separate(self):
        score=dict(status=0,reference_energy=4.e-9,normalized_short=1.e-4,normalized_long=1.e-5)
        old=m.hypothetical(score,32);larger=m.hypothetical(score,63)
        self.assertTrue(old['hypothetical_keep_pair_count_rms'])
        self.assertTrue(old['hypothetical_keep_literal32_sum'])
        self.assertFalse(larger['hypothetical_keep_pair_count_rms'])
        self.assertTrue(larger['hypothetical_keep_literal32_sum'])
        self.assertEqual(larger['mean_reference_energy'],4.e-9/63)

    def test_strict_residual_boundaries_and_unavailable(self):
        for short,long in ((1.e-6,0.),(4.e-5,1.e-5)):
            value=m.hypothetical(dict(status=0,reference_energy=1.,normalized_short=short,normalized_long=long),32)
            self.assertFalse(value['hypothetical_keep_pair_count_rms'])
        value=m.hypothetical(dict(status=6,reference_energy=None,normalized_short=None,normalized_long=None),32)
        self.assertIsNone(value['mean_reference_energy']);self.assertFalse(value['hypothetical_keep_pair_count_rms'])

    def test_transport_and_output_schema(self):
        self.assertEqual(len(m.QUERY_FIELDS),28);self.assertEqual(len(m.SCORE_FIELDS),22)
        self.assertEqual(m.OUTPUT_COLUMNS,290)
        self.assertEqual(m.pack_queries([]).shape,(0,28))
        record={key:1 for key in m.QUERY_FIELDS}
        record.update(frame=5,residual_status=0,disposition=1,reference_pairs=32,completed_pairs=32,
            residual_read_calls=96,read_requests=96,successful_reads=96,proposed_by71=True)
        packet=m.pack_queries([record]);self.assertEqual(packet.dtype,np.dtype('=f8'))
        self.assertEqual(packet[0,m.QUERY_FIELDS.index('proposed_by71')],1.)
        with self.assertRaises(ValueError):m.pack_queries([record,record])

    def test_truth_labels_do_not_select_a_pitch(self):
        record=dict(earliest_hz=440.,proposed_hz=110.)
        self.assertEqual(m.classify(record,110.),'long_correct_earliest_wrong')
        self.assertEqual(m.classify(record,440.),'earliest_correct_long_wrong')
        self.assertEqual(m.classify(record,0.),'inactive_truth')
        self.assertEqual(m.classify(dict(earliest_hz=220.,proposed_hz=110.),330.),'both_wrong')

    def test_empty_case_is_nonvacuous_only_as_no_proposals(self):
        result=m.summarize([],np.empty((0,m.OUTPUT_COLUMNS)),np.zeros(128),dict(events=[]),m.grids(704)['original32'])
        self.assertEqual(result['proposals'],0);self.assertEqual(result['witnesses'],[])
        self.assertEqual(result['tap_accumulations'],0)

    def test_nonfinite_reporting_preserves_unavailability(self):
        result=m.finite_json(dict(value=float('nan'),nested=[float('inf'),np.float64(1.)]))
        self.assertEqual(result,dict(value=None,nested=[None,1.]))
        json.dumps(result,allow_nan=False)

    def test_cpp_declares_unchanged_boundary_and_offset_only_domain(self):
        source=(HERE/'replay76.cpp').read_text()
        self.assertIn('if(enforcePhysical&&',source)
        self.assertIn('const Reader& reader,Contributions* samples=nullptr,bool enforcePhysical=false)',source)
        self.assertIn('std::min(-.5,std::max(-1.,rate/1000.-double(first)))',source)
        self.assertIn('history.write(row[7]);',source)
        self.assertIn('require(exactEarliest&&exactOriginal,',source)


if __name__=='__main__':unittest.main()
