"""F400 declared-source identity, state policy, and independent coordinate bounds."""
from pathlib import Path
import json
import math
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'comparison'))
import formant400_models as models
from dsp_lab.provenance import bundle_hashes,sha256


class Formant400ModelTests(unittest.TestCase):
    def test_grid_is_unique_controls_are_exact_and_production_is_preserved(self):
        rows=models.grid()
        self.assertEqual([r['agent_number'] for r in rows],list(range(5,85)))
        self.assertEqual(len({(r['clock_mode'],r['analysis_hop_decimated'],r['period_tau_ms'],r['voiced_hold_ms']) for r in rows}),80)
        self.assertTrue(all(r['analysis_hop_decimated']!=256 and r['exact_anchor'] is None for r in rows))
        before=sha256(ROOT/'plugins/VoxShift/src/VoiceEngine.h')
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'new';manifest=models.generate(out)
            controls={r['candidate_id']:r for r in manifest['separate_controls']}
            self.assertEqual(bundle_hashes(Path(controls['P001-control']['project_dir'])/'src'),bundle_hashes(models.SOURCE/'src'))
            b=json.loads((ROOT/'evidence/formant-100/finalists-frozen.json').read_text())
            expected={Path(p).name:h for r in b['candidates'] if r['candidate_id']=='B088' for p,h in r['source_sha256'].items()}
            self.assertEqual(bundle_hashes(Path(controls['B088-control']['project_dir'])/'src'),expected)
            digests=[]
            for row in manifest['candidates']:
                project=Path(row['project_dir']);p=json.loads((project/'model-provenance.json').read_text())
                self.assertEqual(p['declaration'],row)
                self.assertEqual(p['source_sha256'],{'src/'+k:v for k,v in bundle_hashes(project/'src').items()})
                digests.append(sha256(project/'src/VoiceEngine.h'))
            self.assertEqual(len(set(digests)),80)
            with self.assertRaises(FileExistsError):models.generate(out)
        self.assertEqual(sha256(ROOT/'plugins/VoxShift/src/VoiceEngine.h'),before)

    def test_source_excursion_bound_covers_period_ramps_and_window_edges(self):
        maximum=48000/65
        for ratio in (.5,.63,.79,1.,1.26,1.59,2.):
            bound=abs(ratio-1)*(1+1/ratio)*maximum+models.ADVANCE
            self.assertLess(bound+3,2048)
            self.assertLess(2048+bound+3,16384)
            for period in (46.,96.,192.,500.,maximum):
                for edge in (-1.,-.5,0.,.5,1.):
                    distance=edge*period/ratio
                    for ramp in (0.,.1,.5,1.):
                        q=ratio*distance+(ratio-1)*period+models.ADVANCE*ramp
                        self.assertLessEqual(abs(q-distance),bound+1e-9)

    def test_persistent_fractional_clock_has_no_gap_reseed_or_future_crossings(self):
        # Independent phase recurrence across changing periods and a long gap.
        phase=.37;emitted=[];last_period=192.
        for clock in range(20000):
            voiced=clock<4000 or clock>=17000
            period=192.+20*math.sin(clock/999) if voiced else last_period
            if voiced:last_period=period
            phase+=1/period
            if phase>=1:
                phase-=1
                at=clock-phase*period
                self.assertLessEqual(at,clock+1e-9)
                self.assertGreater(at,clock-1-1e-9)
                if voiced:emitted.append(at)
            self.assertGreaterEqual(phase,0)
            self.assertLess(phase,1)
        self.assertTrue(all(not 4000<=x<17000 for x in emitted))
        self.assertTrue(any(x>=17000 for x in emitted))

    def test_bad_parameters_and_changed_parent_are_rejected(self):
        row=models.grid()[0]
        with self.assertRaises(ValueError):models.patch_model('unknown',row)
        bad={**row,'analysis_hop_decimated':256}
        with self.assertRaises(ValueError):models.patch_model('unknown',bad)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'src').mkdir();(root/'src/VoiceEngine.h').write_text('wrong')
            with self.assertRaises(ValueError):models.generate(root/'new',root)
