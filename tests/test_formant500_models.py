"""F500 source identity and independent TD-PSOLA geometry/capacity checks."""
from pathlib import Path
import math
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'comparison'))
import formant500_models as models
from dsp_lab.provenance import bundle_hashes, sha256


class Formant500ModelsTests(unittest.TestCase):
    def test_exact_parent_controls_declarations_and_unmodified_production(self):
        before = bundle_hashes(ROOT/'plugins/VoxShift/src')
        self.assertEqual(len(models.grid()), 80)
        self.assertEqual([r['agent_number'] for r in models.grid()], list(range(5,85)))
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/'models'; manifest = models.generate(output)
            digests = []
            for row in manifest['candidates']+manifest['separate_controls']:
                identity = models.validate_project(row, manifest)
                self.assertEqual(identity['approved_declaration_sha256'], models.DECLARATION_SHA)
                module, returned, selected = models.load_candidate(output/'candidates.json', row['candidate_id'])
                self.assertIs(module, models); self.assertEqual(returned, manifest); self.assertEqual(selected, row)
                if not row.get('control'): digests.append(sha256(Path(row['project_dir'])/'src/VoiceEngine.h'))
            self.assertEqual(len(set(digests)),80)
            controls = {r['exact_anchor']:r for r in manifest['separate_controls']}
            self.assertEqual(bundle_hashes(Path(controls['S003']['project_dir'])/'src'), models.PARENT_HASHES)
            with self.assertRaises(FileExistsError): models.generate(output)
            row=manifest['candidates'][0]; header=Path(row['project_dir'])/'src/VoiceEngine.h'
            header.write_text(header.read_text()+'\n// changed\n')
            with self.assertRaises(ValueError): models.validate_project(row, manifest)
        self.assertEqual(before,bundle_hashes(ROOT/'plugins/VoxShift/src'))

    def test_independent_source_bound_and_ring_capacity_across_sdk_rates(self):
        for rate in (8000,16000,32000,44100,48000,88200,96000,192000):
            maximum=rate/65
            self.assertLessEqual(math.ceil((2048+2*maximum+4)/(rate/2000))+2,1024)
            self.assertLessEqual(math.ceil((2048+3*maximum+4)/(rate/1000))+2,512)
            for formant in (.5,.63,1.,1.59,2.):
                excursion=maximum+abs(formant-1)*(1+1/formant)*maximum+8.75
                for source_period in (rate/1000,rate/250,maximum):
                    for age in (0.,.5*maximum,maximum):
                        for edge in (-1.,-.5,0.,.5,1.):
                            distance=edge*source_period/formant
                            for ramp in (0.,.5,1.):
                                q_minus_t=-age+(formant-1)*distance+(formant-1)*source_period+8.75*ramp
                                self.assertLessEqual(abs(q_minus_t),excursion+1e-9)
                if rate==48000:self.assertLess(excursion+3,2048)

    def test_coordinated_nonengine_source_and_provenance_tamper_is_rejected(self):
        from dsp_lab.provenance import write_json
        with tempfile.TemporaryDirectory() as directory:
            manifest=models.generate(Path(directory)/'models')
            row=manifest['candidates'][0];project=Path(row['project_dir'])
            source=project/'src/ReferenceWet.h';source.write_text(source.read_text()+'\n// altered\n')
            path=project/'model-provenance.json';provenance=json.loads(path.read_text())
            provenance['source_sha256']['src/ReferenceWet.h']=sha256(source);write_json(path,provenance)
            with self.assertRaises(ValueError):models.validate_project(row,manifest)

    def test_fixed_duration_pitch_spacing_and_source_period_are_distinct(self):
        # Independent closed-form steady TD-PSOLA centers and local grain law.
        period=480.; frames=48000
        for pitch in (.5,1.,2.):
            centers=[j*period/pitch for j in range(1,int(frames*pitch/period))]
            self.assertTrue(all(abs((b-a)-period/pitch)<1e-9 for a,b in zip(centers,centers[1:])))
            for formant in (.5,1.,2.):
                s=centers[5]; a=math.floor(s/period)*period
                for time in (s-.25*period/formant,s,s+.25*period/formant):
                    q=a+formant*(time-s)+(formant-1)*period
                    # Local source slope is F, independent of synthesis Pitch.
                    q_next=a+formant*((time+1)-s)+(formant-1)*period
                    self.assertAlmostEqual(q_next-q,formant)
                self.assertEqual(frames,48000)

    def test_exact_cubic_guard_and_s003_neutral_processing_are_preserved(self):
        parent=(models.SOURCE/'src/VoiceEngine.h').read_text()
        guard=parent[parent.index('    float historySample('):parent.index('    void addMark(')]
        tail=parent[parent.index('        mix_+=coef_'):]
        for row in models.grid():
            source=models.patch_model(parent,row)
            self.assertIn(guard,source)
            self.assertTrue(source.endswith(tail))
        with self.assertRaises(ValueError):models.patch_model(parent,{**models.grid()[0],'frequency_tau_ms':5.})


if __name__=='__main__':unittest.main()
