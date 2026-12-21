"""Finalist-only metadata/source equivalence and baseline failure tests; no native."""
import ast
import copy
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from dsp_lab.provenance import sha256,write_json
import engineering as gate
import engineering_support as support


def definitions(source):
    tree=ast.parse(source)
    return {node.name:ast.dump(node,include_attributes=False) for node in tree.body
            if isinstance(node,(ast.FunctionDef,ast.ClassDef))}


class EngineeringTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='f500-engineering-double-')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        abi=json.loads(gate.REPORTS['abi'].read_text())
        self.comparators={name:{'binary':abi['source_identity'][name]['binary'],
            'binary_sha256':abi['source_identity'][name]['binary_sha256'],
            'build_provenance':abi['source_identity'][name]['build_provenance'],
            'source_sha256':{p:h for p,h in abi['source_identity'][name]['identities'].items() if p.endswith(('.cpp','.h','plugin.json'))}}
            for name in ('original','B088')}

    def test_metadata_transform_preserves_native_recipes_and_criteria(self):
        excluded={'abi':{'run'},'rates':{'main'},'neutral':{'Runner','main'}}
        for family in ('abi','rates','neutral'):
            original=gate.SCRIPTS[family].read_text(); changed=gate.derived(family,original)
            before,after=definitions(original),definitions(changed)
            for name in before:
                if name not in excluded[family]:
                    with self.subTest(family=family,function=name): self.assertEqual(before[name],after[name])
            compile(changed,str(gate.SCRIPTS[family]),'exec')
            # Acceptance constants, fixture tables and every literal remain;
            # only explicitly matched roster/baseline/report statements change.
            for constant in ('TRANSPARENT_ATOL = 1e-6', 'EXPECTED_DRY_DELAY = 2417'):
                if constant in original:self.assertIn(constant,changed)
        with self.assertRaises(ValueError):gate.derived('abi','changed source without anchors')

    def test_real_historical_public_evidence_binding_preserves_failures_and_incomplete_reset(self):
        value=gate.bind_baselines(self.comparators)
        self.assertEqual(value['new_comparator_captures'],0)
        self.assertFalse(value['all_historical_baselines_complete'])
        self.assertFalse(value['families']['reset']['processors']['original']['complete'])
        path=self.root/'bindings.json';write_json(path,value)
        env={'VOXSHIFT_F500_BASELINE_BINDINGS':str(path),
             'VOXSHIFT_F500_BASELINE_BINDINGS_SHA256':sha256(path)}
        with patch.dict(os.environ,env):
            plugins=support.historical_abi_plugins()
            self.assertFalse(plugins['original']['checks']['strict_invalid_controls'])
            self.assertFalse(plugins['B088']['checks']['strict_malformed_state'])
            self.assertTrue(plugins['original']['reused_exact_historical_evidence'])
            self.assertEqual(support.historical_calibration()['measured_peak_delay_samples'],[2419,2419])
        bad=copy.deepcopy(self.comparators);bad['B088']['binary_sha256']='0'*64
        with self.assertRaises(ValueError):gate.bind_baselines(bad)
        bad_reports={**gate.REPORTS,'neutral':self.root/'missing.json'}
        with self.assertRaises(FileNotFoundError):gate.bind_baselines(self.comparators,bad_reports)

    def test_disposed_neutral_waveform_is_missing_data_not_invented_dsp_residual(self):
        source=np.zeros((16,2),np.float32)
        digest=__import__('hashlib').sha256(source.astype('<f4').tobytes()).hexdigest()
        report={'provenance':{'input_float32_sha256':{'fixture':digest}},
                'rows':[{'id':'capture/known-source-B088/fixture/neutral/128/0',
                         'input_sha256':digest,'output_sha256':digest}]}
        runner=SimpleNamespace(signals={'fixture':source})
        with patch.object(support,'baseline',return_value=report):
            equal=support.historical_preservation(runner,'fixture','neutral',source)
            self.assertTrue(equal['comparison_available']);self.assertEqual(equal['max_abs_error'],0)
            changed=source.copy();changed[0,0]=.5
            unequal=support.historical_preservation(runner,'fixture','neutral',changed)
            self.assertFalse(unequal['comparison_available']);self.assertIsNone(unequal['max_abs_error'])
            self.assertEqual(unequal['failure'],'missing_historical_audio_for_unequal_output_bound')
            runner.signals['fixture']=changed
            with self.assertRaises(ValueError):support.historical_preservation(runner,'fixture','neutral',changed)

    def test_run_family_uses_shared_process_runner_and_never_retries(self):
        marker=self.root/'marker.json'
        command=[sys.executable,'-c',"from pathlib import Path; Path(r'"+str(marker)+"').write_text('finalist-double-only')"]
        dependency=self.root/'dependency';dependency.write_text('frozen')
        bindings=self.root/'bindings.json';bindings.write_text('{}')
        plan={'commands':{'rates':{'command':command,'output':str(self.root/'results')}},
              'tracked_files':[gate.record(dependency)],'baselines':gate.record(bindings)}
        path=self.root/'plan.json';write_json(path,plan)
        state=gate.run_family(path,'rates')
        self.assertEqual(state['returncode'],0);self.assertEqual(state['baseline_renders'],0)
        self.assertEqual(marker.read_text(),'finalist-double-only')
        self.assertFalse(state['all_requested_functional_properties_pass'])
        with self.assertRaises(FileExistsError):gate.run_family(path,'rates')
        dependency.write_text('changed')
        with self.assertRaises(ValueError):gate.run_family(path,'rates')

    def test_prepare_writes_only_selected_finalist_rosters_and_frozen_source_proof(self):
        binary=self.root/'selected.txt';binary.write_text('host double; never loaded')
        build=self.root/'build.json';write_json(build,{'build_argv':[str(self.root)]})
        archive=self.root/'source.tar';archive.write_text('not a real archive; test only')
        c={'candidate_id':'T005','binary':str(binary),'binary_sha256':sha256(binary),
           'source_sha256':{},'build_provenance':gate.record(build),'source_archive':gate.record(archive)}
        seal=self.root/'seal.json';seal.write_text('{}')
        sealed={'candidates':[c],'comparators':self.comparators,'compiler_attestation':gate.record(build)}
        args=SimpleNamespace(seal=seal,seal_sha=sha256(seal),runtime_record=self.root/'runtime.json',output=self.root/'prepared')
        with patch.object(gate.native75,'preflight',return_value=(sealed,{},[])):
            plan=gate.prepare(args)
        self.assertEqual(set(plan['commands']),set(gate.SCRIPTS))
        for family,item in plan['commands'].items():
            self.assertEqual(item['baseline_renders'],0)
            if family=='neutral':
                self.assertIn('T005='+str(binary),item['command'])
                self.assertNotIn('original='+self.comparators['original']['binary'],item['command'])
            else:
                data=json.loads((args.output/(family+'-manifest.json')).read_text())
                roster=data.get('processors',data.get('binaries',data.get('targets',data.get('candidates'))))
                self.assertEqual(len(roster),1)
        for row in plan['tracked_files']:support.checked(row)
        for family in ('abi','rates','neutral'):
            derived=Path(plan['source_proof'][family]['derived']['path'])
            self.assertTrue(derived.is_file())
            self.assertTrue(derived.with_name('engineering_support.py').is_file())

if __name__=='__main__':unittest.main()
