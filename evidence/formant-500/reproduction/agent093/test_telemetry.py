"""Observational transform/fixture tests; no plugin loads or native captures."""
import ast
from contextlib import contextmanager
import copy
import importlib.machinery
import importlib.util
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
from types import ModuleType
import unittest
from unittest.mock import patch

import numpy as np
from dsp_lab.provenance import bundle_hashes,sha256,write_json
import native75
import telemetry as gate


class TelemetryTests(unittest.TestCase):
    def test_scoped_counter_checks_preserve_contribution_failure_and_exclude_unused_counters(self):
        base=gate.load_base();audit={name:0 for name in base.NAMES};audit['ticks']=204000
        # Deliberately nonzero unused fields cannot claim safety or create a
        # false dynamic failure; they remain raw in the actual report.
        audit['phase_bad_accepted']=100;audit['read_bad_accepted']=100
        channels=[{name:0 for name in gate.METRICS} for ch in range(2)]
        for row in channels:row['ticks']=204000
        data={'audit085':audit,'channels':channels,
              'actual_grain_value_observations':[{'calls':1,'sum_squares':1},{'calls':1,'sum_squares':1}]}
        result=gate.observation_checks(data,204000,{'Pitch':12,'Formant':-12},48000)
        self.assertTrue(result['exact_observational_checks_pass'])
        self.assertTrue(result['voiced_static_contribution_gate'])
        data['actual_grain_value_observations'][1]['sum_squares']=0
        self.assertFalse(gate.observation_checks(data,204000,{'Pitch':12,'Formant':-12},48000)['voiced_static_contribution_gate'])
        channels[0]['cursor_bad']=1
        self.assertFalse(gate.observation_checks(data,204000,{'Pitch':12,'Formant':-12},48000)['exact_observational_checks_pass'])

    def test_real_event_worker_path_with_own_abi_double_preserves_exact_event_positions_and_reset(self):
        with tempfile.TemporaryDirectory(prefix='f500-event-double-') as temporary:
            root=Path(temporary).resolve();binary=root/'double.txt';binary.write_text('never loaded')
            config=root/'config.json';manifest=root/'manifest.json'
            cfg={'plugin':str(binary),'binary_sha256':sha256(binary),'trace_stride':128,
                 'rate':48000,'block':7,'controls':dict(native75.DEFAULTS),'dirty_reset':True,
                 'events':[{'frame':0,'controls':{'Pitch':0}}, {'frame':3,'controls':{'Pitch':12}},
                           {'frame':7,'controls':{'Pitch':-12}}]}
            write_json(config,cfg)
            values=[0.]*11;calls=[];resets=[]
            state=SimpleNamespace(magic=0x56737450,uniqueID=0x467A6852,numInputs=2,numOutputs=2,numParams=11,initialDelay=2048)
            state.setParameter=lambda effect,index,value:values.__setitem__(index,value)
            state.getParameter=lambda effect,index:values[index]
            effect=SimpleNamespace(contents=state)
            @contextmanager
            def loaded(*args):
                yield effect,lambda op,**kw:resets.append((op,kw)),None,None
            module=ModuleType('event_double');module.loaded=loaded
            module.RANGES=[(-24,12),(-12,12),(-12,12),(0,1),(0,2),(0,100),(0,100),(0,1)]
            def process(effect,source,block):
                calls.append((len(source),block,values[1]));return source.copy()
            module.process=process
            class Loader:
                def create_module(self,spec):return module
                def exec_module(self,module):pass
            original=importlib.util.spec_from_file_location
            def spec(name,path):
                if name=='f500_093_abi':return importlib.machinery.ModuleSpec(name,Loader())
                return original(name,path)
            library=SimpleNamespace(f500_diag_stride=lambda value:None)
            source=np.arange(64,dtype=np.float32).reshape(32,2)/128
            output=io.BytesIO()
            with patch.object(gate.C,'CDLL',return_value=library),patch.object(gate,'query',return_value={'test_double':True}), \
                 patch.object(gate.importlib.util,'spec_from_file_location',side_effect=spec), \
                 patch.object(gate.sys,'stdin',SimpleNamespace(buffer=io.BytesIO(source.astype('<f4').tobytes()))), \
                 patch.object(gate.sys,'stdout',SimpleNamespace(buffer=output)):
                gate.worker(config,manifest)
            self.assertEqual(calls,[(3,7,.5),(4,7,1.),(25,7,0.)]*2)
            self.assertEqual(resets,[(12,{'value':0}),(12,{'value':1})]*2)
            self.assertTrue(np.array_equal(source,np.frombuffer(output.getvalue(),dtype='<f4').reshape(-1,2)))
            result=json.loads(manifest.read_text())
            self.assertTrue(result['dirty_reset']['finite'])
            self.assertEqual(result['events'],cfg['events'])
            self.assertEqual(result['telemetry093'],{'test_double':True})

    def test_every085_named_family_has_fixed_finite_recipe_and_no_duplicate_capture(self):
        cases=gate.diagnostics()
        self.assertEqual(len(cases),49)
        self.assertEqual(len({c['id'] for c in cases}),49)
        self.assertEqual(sum(not c.get('reuse_static',False) for c in cases),47)
        for c in cases:
            self.assertEqual(c['source'].dtype,np.float32)
            self.assertEqual(c['source'].shape[1],2)
            self.assertTrue(np.isfinite(c['source']).all())
            self.assertEqual(set(c['controls']),set(native75.DEFAULTS))
            self.assertTrue(all(0<=e['frame']<len(c['source']) for e in c['events']))
        byid={c['id']:c for c in cases}
        steps=byid['pitch-isolation']['events']
        self.assertEqual([e['frame'] for e in steps],[12000,48000,84000,120000])
        self.assertEqual([e['controls']['Pitch'] for e in steps],[0,12,-12,0])
        for gap in (0,816,2064,4848,12336):
            a=byid[f'history-125-gap{gap}'];b=byid[f'history-500-gap{gap}']
            self.assertTrue(np.array_equal(a['source'][a['suffix_start_frame']:],b['source'][b['suffix_start_frame']:]))
        self.assertEqual(byid['unsupported96-p0-f0']['rate'],96000)

    def test_observational_transform_preserves_actual_dsp_expressions_and_removes_injected_controls(self):
        header=Path('/private/tmp/voxshift-f500-models-v3/T005/src/VoiceEngine.h').read_text()
        transformed=gate.instrument(header)
        self.assertNotIn('Controls c=originalControls',transformed)
        self.assertNotIn('        auditFixture();',transformed)
        self.assertNotIn('if(auMode==1)c.pitch=',transformed)
        # All arithmetic/source-read/phase-state statements survive exactly;
        # observational hooks are added adjacent to their085-declared anchors.
        for line in header.splitlines():
            if line.strip() and line not in ('class Engine {',):
                self.assertIn(line,transformed)
        self.assertIn('arReady[ch]=grainAvailableNow[ch];arBounded[ch]=sourceBounded;',transformed)
        self.assertIn('auditTick(c);auditDiagnosticTick();',transformed)
        self.assertTrue(transformed.startswith('#include <vector>\n'))
        base=gate.load_base()
        self.assertIn('phase_bad_accepted',base.NAMES)
        with self.assertRaises(ValueError):gate.instrument('unrecognized own source')

    def test_shared_energy_reports_correct_line_and_off_line_inputs_without_a_pass_claim(self):
        signal=np.zeros((204000,2),np.float32)
        time=np.arange(96000)/48000
        signal[48000:144000]=(.1*np.sin(2*np.pi*250*time))[:,None]
        on=gate.energy_report(signal,250)
        off=gate.energy_report(signal,233)
        self.assertGreater(on['expected_line_energy'][0],off['expected_line_energy'][0])
        self.assertGreater(off['complementary_energy'][0],on['complementary_energy'][0])
        self.assertNotIn('pass',on)
        self.assertEqual(on['nperseg'],96000)
        self.assertEqual(len(on['raw_band_energy_db']),len(on['raw_band_edges_hz'])-1)

    def test_prepare_instrumentation_keeps_frozen_parent_untouched(self):
        with tempfile.TemporaryDirectory(prefix='f500-telemetry-double-') as temporary:
            root=Path(temporary).resolve();parent=root/'parent';(parent/'src').mkdir(parents=True)
            source=Path('/private/tmp/voxshift-f500-models-v3/T005/src')
            import shutil
            for p in source.iterdir():
                if p.is_file():shutil.copy2(p,parent/'src'/p.name)
            (parent/'plugin.json').write_text('{}')
            before=bundle_hashes(parent/'src')
            build=root/'build.json';write_json(build,{'build_argv':[str(parent)]})
            candidate={'candidate_id':'T005','build_provenance':{'path':str(build),'sha256':sha256(build)},'definitions':['TEST=1']}
            args=SimpleNamespace(output=root/'observer')
            with patch.object(gate.native75,'preflight',return_value=({'candidates':[candidate],'compiler_attestation':{'path':str(build),'sha256':sha256(build)}}, {}, [])):
                plan=gate.prepare(args)
            self.assertEqual(before,bundle_hashes(parent/'src'))
            self.assertEqual(plan['rows'][0]['parent_sources'],before)
            self.assertEqual(len(plan['diagnostics']),49)
            self.assertEqual(plan['diagnostics'][0]['input_frames'],204000)
            self.assertFalse(plan['all_requested_functional_properties_pass'])
            self.assertIn('f500_diag_metric',(args.output/'projects/T005/src/VoxShift.cpp').read_text())

    def test_run_rejects_missing_or_changed_ordinary_output_before_native(self):
        with tempfile.TemporaryDirectory(prefix='f500-telemetry-double-') as temporary:
            root=Path(temporary).resolve();plan=root/'telemetry-plan.json'
            write_json(plan,{'script_sha256':sha256(gate.__file__),'base_reproducer':{'path':str(gate.BASE),'sha256':sha256(gate.BASE)},'frozen_files':[]})
            builds=root/'telemetry-builds.json';write_json(builds,{'plan_sha256':sha256(plan),'rows':[]})
            ordinary=root/'ordinary';ordinary.mkdir();write_json(ordinary/'report.json',{'status':'incomplete'})
            with patch.object(gate,'render_float32') as render,self.assertRaises(ValueError):
                gate.execute(builds,ordinary,root/'output')
            render.assert_not_called();self.assertFalse((root/'output').exists())

if __name__=='__main__':unittest.main()
