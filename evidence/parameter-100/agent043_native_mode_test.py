#!/usr/bin/env python3
"""Actual captured C043 PCM functional checks; this test never hosts/renders.

Only the predeclared first CSTEP steady plateau supplies a complete strict
fundamental at all six controls. The full analysis retains all other plateaus,
including unresolved missing/ambiguous evidence; this test does not waive them.
"""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'comparison'))
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256
from parameter100_features import _pitch_observation
from parameter100_modes import intended_note
from parameter100_pitch_family import measure_pitch_family
from agent043_analyze import REPORT,REPORT_SHA,checked
from agent043_verify_corrected import CANDIDATE,CANDIDATE_SHA


class ActualNativeModes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sha256(REPORT)!=REPORT_SHA or sha256(CANDIDATE)!=CANDIDATE_SHA:
            raise ValueError('Exact verified captured-audio reports required')
        old=json.loads(REPORT.read_text())
        new=json.loads(CANDIDATE.read_text())
        cls.policy=json.loads((ROOT/'evidence/parameter-100/protocol-v2.json').read_text())
        ids={r['native_id']:r for r in old['rows']
             if r['family']=='Mode' and r['profile']=='CSTEP'}
        cls.observed={}
        start0,stop0=cls.policy['analysis']['CSTEP_source_time_plateau_frames'][0]
        for item in new['rows']:
            if item['id'] not in ids:
                continue
            result=json.loads(checked(item['result']).read_text())
            cap=result['capture']
            audio=read_float32_stereo(checked(cap['output']))
            metadata=json.loads(checked(cap['measurement']).read_text())
            fixed=metadata['fixed_neutral_time']['measured_neutral_delay_added_frames']
            start,stop=start0+fixed,stop0+fixed
            # Recompute YIN/periodogram from actual PCM, rather than trusting the
            # previously retained feature or its first minimum.
            pitch=_pitch_observation(audio,start,stop,cls.policy)
            family=measure_pitch_family(audio,48000,pitch_observation=pitch,
                                        start_frame=start,stop_frame=stop)
            cls.observed[(cap['controls']['Mode'],cap['controls']['Pitch'])]=family

    def check_context(self,pitch):
        source=self.policy['profiles']['CSTEP']['midi_A440'][0]
        tolerance=self.policy['proposed_screening_budgets']['stationary_target_pitch_abs_cents']
        for mode in (0,1,2):
            with self.subTest(mode=mode,pitch=pitch):
                family=self.observed[(mode,pitch)]
                self.assertEqual(family['status'],'supported_present_fundamental')
                hz=family['adjudicated_fundamental_hz']
                expected=intended_note(source,mode,pitch)
                error=100*(69+12*math.log2(hz/440)-expected)
                self.assertLessEqual(abs(error),tolerance)

    def test_actual_first_plateau_all_modes_at_pitch_zero(self):
        self.check_context(0)

    def test_actual_first_plateau_all_modes_at_pitch_plus_seven(self):
        self.check_context(7)

    def test_robot_really_uses_one_fixed_note_across_pitch_contexts(self):
        a=self.observed[(2,0)]['adjudicated_fundamental_hz']
        b=self.observed[(2,7)]['adjudicated_fundamental_hz']
        delta=1200*math.log2(b/a)
        tolerance=self.policy['proposed_screening_budgets']['stationary_target_pitch_abs_cents']
        self.assertLessEqual(abs(delta-700),tolerance)


if __name__=='__main__':
    unittest.main(verbosity=2)
