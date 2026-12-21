"""Telemetry lifecycle doubles; real shared WAV/workspace/hash APIs, no native."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from scipy.io import wavfile
from dsp_lab.provenance import bundle_hashes,sha256,write_json
import native75
import telemetry as gate


class TelemetryCaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='f500-telemetry-capture-double-')
        self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name).resolve()
        self.ordinary=self.root/'ordinary';self.ordinary.mkdir()
        self.binary=self.root/'double.txt';self.binary.write_text('never loaded')
        self.project=self.root/'project';(self.project/'src').mkdir(parents=True)
        (self.project/'src/own.cpp').write_text('// Never compiled or loaded.\n')
        self.parent={'candidate_id':'T005','binary':str(self.binary),'binary_sha256':sha256(self.binary)}
        build={'id':'T005','binary':str(self.binary),'binary_sha256':sha256(self.binary),'project':str(self.project),
               'parent':self.parent,'instrumented_sources':bundle_hashes(self.project/'src')}
        self.plan=self.root/'telemetry-plan.json'
        write_json(self.plan,{'script_sha256':sha256(gate.__file__),'base_reproducer':{'path':str(gate.BASE),'sha256':sha256(gate.BASE)},'frozen_files':[]})
        self.builds=self.root/'telemetry-builds.json';write_json(self.builds,{'plan_sha256':sha256(self.plan),'rows':[build]})
        rows=[]
        for f0 in native75.FREQUENCIES:
            source=native75.profile(f0)
            for p in native75.STEPS:
                for f in native75.STEPS:
                    identifier=f'T005-f0{f0}-p{p}-f{f}'
                    directory=self.ordinary/identifier;directory.mkdir()
                    wavfile.write(directory/'output.wav',48000,source)
                    rows.append({'id':identifier,'f0':f0,'pitch':p,'formant':f,'output_sha256':sha256(directory/'output.wav'),
                        'measurements':{'yin':{'frequency_hz':f0*2**(p/12)},'selected_f0_pitch_gate':True,
                            'envelope_shift_gate':True if f0!=500 else None,
                            'envelope':{'confidence_pass':True,'shift_st':f} if f0!=500 else None}})
        write_json(self.ordinary/'checked-artifacts.json',[])
        write_json(self.ordinary/'report.json',{'status':'complete_selected_estimate_audio_properties_only','checked_artifacts_unchanged':True,
            'checked_artifacts_sha256':sha256(self.ordinary/'checked-artifacts.json'),
            'processors':{'T005':{'identity':self.parent,'rows':rows}}})
        self.calls=[]

    def render(self,command,source):
        config=json.loads(Path(command[-2]).read_text());self.calls.append(config)
        write_json(Path(command[-1]),{'plugin_sha256':sha256(self.binary),'telemetry093':{'test_double':True}})
        return source.copy()

    def test_full75_equivalence_then47_diagnostic_capture_path_reuses_two_static_corners(self):
        with patch.object(gate,'render_float32',side_effect=self.render),patch.object(gate,'energy_report',return_value={'lifecycle_double':True}), \
             patch.object(gate,'diagnostic_audio',return_value={'lifecycle_double':True}), \
             patch.object(gate,'observation_checks',return_value={'lifecycle_double':True}),patch.object(gate,'comparisons',return_value={'lifecycle_double':True}):
            report=gate.execute(self.builds,self.ordinary,self.root/'output')
        self.assertEqual(len(self.calls),122)
        self.assertEqual(report['native_capture_attempts'],122)
        self.assertEqual(report['ordinary_recaptures'],0)
        proc=report['processors']['T005']
        self.assertTrue(proc['all75_observational_audio_equal'])
        self.assertEqual(len(proc['static']),75)
        self.assertEqual(len(proc['diagnostics']),49)
        self.assertEqual(sum(not r['new_capture'] for r in proc['diagnostics']),2)
        self.assertFalse(report['all_requested_functional_properties_pass'])
        self.assertEqual(len(list((self.root/'output').glob('T005-*/output.wav'))),122)
        self.assertTrue(report['frozen_artifacts_unchanged'])

    def test_first_observational_mismatch_retains_actual_output_and_aborts_before_diagnostics(self):
        def changed(command,source):
            audio=self.render(command,source);audio[0,0]+=.1;return audio
        with patch.object(gate,'render_float32',side_effect=changed),patch.object(gate,'energy_report',return_value={'lifecycle_double':True}), \
             patch.object(gate,'observation_checks',return_value={'lifecycle_double':True}), \
             self.assertRaises(ValueError):gate.execute(self.builds,self.ordinary,self.root/'failed')
        report=json.loads((self.root/'failed/report.json').read_text())
        self.assertEqual(report['status'],'failed_no_retry')
        self.assertEqual(len(self.calls),1)
        self.assertTrue((self.root/'failed/failed-audio-workspace').is_dir())
        self.assertEqual(len(list((self.root/'failed').glob('T005-*/output.wav'))),1)
        self.assertEqual(report['processors']['T005']['diagnostics'],[])

if __name__=='__main__':unittest.main()
