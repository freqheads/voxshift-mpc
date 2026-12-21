"""S-family state/read guard and explicit-loader integrity; no private/audio access."""
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'comparison'))
import formant400 as driver
import formant400_models as original
import formant400_adaptive as adapter
import formant400_adaptive_models as models
from dsp_lab.provenance import bundle_hashes,sha256


def reader(source):
    return source[source.index('    float historySample('):source.index('    void addMark(')]


class AdaptiveModels(unittest.TestCase):
    def test_exact_controls_dedup_and_all_individual_read_guards_are_preserved(self):
        self.assertEqual(sha256(original.__file__),models.ORIGINAL_GENERATOR_SHA)
        rows=models.declarations();self.assertEqual(len(rows),30)
        self.assertEqual(len(models.grid()),26);self.assertEqual(len(models.controls()),4)
        self.assertEqual([r['candidate_id'] for r in rows],[f'S{i:03d}' for i in range(30)])
        self.assertEqual({r['parent'] for r in models.controls()},set(models.PARENTS))
        source=(models.SOURCE/'src/VoiceEngine.h').read_text();digests=[]
        for row in rows:
            parent=original.patch_model(source,row['parent_declaration'])
            result=models.patch_model(source,row);digests.append(hashlib.sha256(result.encode()).hexdigest())
            self.assertEqual(reader(result),reader(parent))
            self.assertIn('const bool sourceBounded=excursion+3.f<N&&N+excursion+3.f<History;',result)
            if row['control']:self.assertEqual(result,parent)
            if row['activation']=='zero_extension':
                self.assertNotIn('&&markCount_[ch]>=3&&grainAvailableNow[ch];',result)
                self.assertIn('if(grainMix_[ch]>1.e-7f)wet+=',result)
            else:self.assertIn('if(grainAvailableNow[ch]&&grainMix_[ch]>1.e-7f)wet+=',result)
            if row['initial_phase']=='reset_zero':
                self.assertNotIn('if(!f400Seeded_[ch])',result)
                self.assertIn('f400Phase_.fill(0)',result)
                self.assertIn('f400Seeded_.fill(true)',result)
                marks=result[result.index('    void pitchMarks('):result.index('    bool grainAvailable(')]
                self.assertEqual(marks.count('addMark('),1)
                self.assertIn('f400Phase_[ch]+=1.0/period;',marks)
        self.assertEqual(len(set(digests)),30)

    def test_advance_excursion_bound_covers_17_5_samples_and_neutral_ramp(self):
        maximum=48000/65
        for advance in models.ADVANCES:
            for ratio in (.5,.63,.79,1.,1.26,1.59,2.):
                bound=abs(ratio-1)*(1+1/ratio)*maximum+abs(advance)
                self.assertLess(bound+3,2048);self.assertLess(2048+bound+3,16384)
                for period in (46.,96.,192.,500.,maximum):
                    for edge in (-1.,-.5,0.,.5,1.):
                        distance=edge*period/ratio
                        for ramp in (0.,.1,.5,1.):
                            q=ratio*distance+(ratio-1)*period+advance*ramp
                            self.assertLessEqual(abs(q-distance),bound+1e-9)

    def fake_records(self,root):
        # Synthetic metadata for source-generation/loader tests only; no fake
        # renders, completed studies, or scored experimental evidence is created.
        result={};source=(models.SOURCE/'src/VoiceEngine.h').read_text()
        rgrid={r['candidate_id']:r for r in original.grid()}
        for parent in models.PARENTS:
            src=dict(bundle_hashes(models.SOURCE/'src'))
            src['VoiceEngine.h']=hashlib.sha256(original.patch_model(source,rgrid[parent]).encode()).hexdigest()
            base=root/'retained'/parent
            result[parent]={'summary':{'path':str(base/'summary.json'),'sha256':'unit-fixture'},
                'binary':{'path':str(base/'unit-not-a-native-binary'),'sha256':'unit-fixture'},
                'source_sha256':{str(base/'project/src'/k):v for k,v in src.items()},
                'build_provenance':{'path':str(base/'build.json'),'sha256':'unit-fixture'},
                'definitions':[],'study_summaries':{}}
        return result

    def test_manifest_parent_policy_and_explicit_loader_plan(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);records=self.fake_records(root)
            with patch.object(models,'parent_record',side_effect=lambda name,*a:records[name]):
                manifest=models.generate(root/'sources');path=root/'sources/candidates.json'
                for row in models.declarations():
                    self.assertEqual(models.load_candidate(path,row['candidate_id'])[2]['candidate_id'],row['candidate_id'])
                args=SimpleNamespace(manifest=path,candidate_id='S000',catalog=root/'absent.json',output=root/'must-not-exist',plan=True)
                with patch.object(driver,'load_catalog',side_effect=AssertionError('plan opened catalog')),contextlib.redirect_stdout(io.StringIO()):
                    report=driver.run(args,model_loader=models.load_candidate)
                self.assertEqual(report['case_count'],154);self.assertEqual(report['primary_case_count'],96)
                self.assertFalse(args.output.exists())
                args.candidate_id='S002';args.plan=False
                with self.assertRaises(ValueError):driver.run(args,model_loader=models.load_candidate)
                self.assertFalse(args.output.exists())
                for failure in ('declaration','parent','amendment'):
                    changed=copy.deepcopy(manifest)
                    if failure=='declaration':changed['candidates'][0]['activation']='unchecked'
                    elif failure=='parent':changed['parent_records'].pop('R008')
                    else:changed['amendments']=[]
                    path.write_text(json.dumps(changed))
                    with self.assertRaises(ValueError):models.load_candidate(path,'S000')
                path.write_text(json.dumps(manifest))
                with self.assertRaises(FileExistsError):models.generate(root/'sources')

    def test_existing_output_precedes_loader_access_and_bad_declarations_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'keep.txt').write_text('keep')
            args=SimpleNamespace(output=root,manifest=root/'absent.json',plan=False)
            with patch.object(models,'load_candidate',side_effect=AssertionError('opened model')):
                with self.assertRaises(FileExistsError):adapter.run(args)
            self.assertEqual([p.name for p in root.iterdir()],['keep.txt'])
        wrong={**models.grid()[0],'source_read_advance_samples':9.}
        with self.assertRaises(ValueError):models.patch_model('unused',wrong)


if __name__=='__main__':unittest.main()
