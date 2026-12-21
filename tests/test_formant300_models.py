"""Clock/read architecture source identity and independent causal-coordinate gates."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'comparison'))
import formant300_models as models
import formant300_affine as affine
import formant300_peak_offset as peak
from dsp_lab.provenance import bundle_hashes,sha256

class ClockModelTests(unittest.TestCase):
    def test_grid_and_separate_incumbent_sources(self):
        rows=models.grid();self.assertEqual([r['agent_number'] for r in rows],list(range(5,85)))
        self.assertEqual(len({(r['alpha'],r['read_phase_delta'],r['epoch'],r['taper']) for r in rows}),80)
        before=sha256(ROOT/'plugins/VoxShift/src/VoiceEngine.h')
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'new';manifest=models.generate(output=out)
            control=Path(manifest['separate_controls'][0]['project_dir'])
            expected=json.loads((ROOT/'evidence/formant-100/finalists-frozen.json').read_text())
            old=next(c for c in expected['candidates'] if c['candidate_id']=='B088')
            self.assertEqual(bundle_hashes(control/'src'),{Path(p).name:h for p,h in old['source_sha256'].items()})
            for row in manifest['candidates']:
                project=Path(row['project_dir']);provenance=json.loads((project/'model-provenance.json').read_text())
                self.assertEqual(provenance['source_sha256'],{'src/'+k:v for k,v in bundle_hashes(project/'src').items()})
            with self.assertRaises(FileExistsError):models.generate(output=out)
        self.assertEqual(sha256(ROOT/'plugins/VoxShift/src/VoiceEngine.h'),before)

    def test_independent_source_excursion_covers_ramps_and_window_edges(self):
        maximum_period=48000/65
        for ratio in (.5,.63,1.,1.26,2.):
            for period in (46.,192.,maximum_period):
                for unit in (-1.,-.5,0.,.5,1.):
                    distance=unit*period/ratio
                    for delta in models.READ_PHASES:
                        for ramp in (0.,.1,1.):
                            q=ratio*distance+delta*ramp*period
                            self.assertLessEqual(abs(q-distance),(abs(ratio-1)/ratio+abs(delta))*maximum_period+1e-9)
                    for advance in peak.ADVANCES:
                        q=ratio*distance+(ratio-1)*period+advance
                        self.assertLessEqual(abs(q-distance),(abs(ratio-1)/ratio+abs(ratio-1))*maximum_period+abs(advance)+1e-9)

    def test_unknown_anchors_and_undeclared_models_fail(self):
        with self.assertRaises(ValueError):models.patch_grain('unknown',0.,0.,'global')
        with self.assertRaises(ValueError):affine.patch_affine('unknown',17.5)
        with self.assertRaises(ValueError):peak.patch('unknown',8.75)
        self.assertEqual(peak.patch('unchanged',0.),'unchanged')
        self.assertEqual(len(affine.grid()),16);self.assertEqual(len(peak.grid()),4)
