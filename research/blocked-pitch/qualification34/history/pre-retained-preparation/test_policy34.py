"""Tiny offline policy/source checks; no DSP Lab/plugin/audio/compiler/device."""
from pathlib import Path
import ast
import copy
import importlib.util
import json
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('blocked34_offline_policy',HERE/'blocked34_policy.py')
policy=importlib.util.module_from_spec(spec);spec.loader.exec_module(policy)


class Policy34(unittest.TestCase):
    def test_pending_actual_witness_binding_is_rejected(self):
        value=json.loads((HERE/'root-inputs34.json').read_text())
        value['status']='pending_completed_native_witnesses'
        with self.assertRaisesRegex(ValueError,'SOURCE ONLY'):policy.require_inputs_config(value)
        value['status']='authorized_completed_native_witnesses_bound';value['native_witness']=None
        with self.assertRaises(ValueError):policy.require_inputs_config(value)

    def test_original_timing_plan_and_actual_tracker_contract(self):
        value={'rate':44100,'block':128,'warmup':242,'iterations':2048,'deadline_seconds':128/44100,
               'candidate_composition':'full','build_kind':'current14-sdk32-snapshot1-selector5-to6-blocked8-runtime30-to32',
               'tracker_contract':policy.tracker_contract(),
               'orders':[['reference','candidate'],['candidate','reference']]*3,
               'cases':[{'id':str(i)} for i in range(20)]}
        policy.plan_contract(value)
        for key,bad in [('rate',48000),('block',256),('warmup',0),('iterations',1024),('deadline_seconds',.003)]:
            with self.subTest(field=key):
                wrong=copy.deepcopy(value);wrong[key]=bad
                with self.assertRaises(ValueError):policy.plan_contract(wrong)
        wrong=copy.deepcopy(value);wrong['orders']=wrong['orders'][:2]
        with self.assertRaises(ValueError):policy.plan_contract(wrong)
        wrong=copy.deepcopy(value);wrong['tracker_contract']['candidate_block_size']=4
        with self.assertRaises(ValueError):policy.plan_contract(wrong)

    def test_initial_plan_identity_and_real_origin_digests_remain_required(self):
        value={'target_identity':'native','role_origins':{'reference':'SDK32','candidate':'SDK34'},
               'libraries':{'reference':'library32','candidate':'library34'}}
        identity={'path':'/fixture/plan34.json','sha256':'a'*64}
        expected={'expected_identity':identity,'expected_target':'native',
                  'expected_origins':value['role_origins'],'expected_libraries':value['libraries']}
        policy.plan_origin_contract(value,identity,**expected)
        for changed in (dict(value,target_identity='device'),dict(value,role_origins={}),dict(value,libraries={})):
            with self.assertRaises(ValueError):policy.plan_origin_contract(changed,identity,**expected)
        with self.assertRaises(ValueError):policy.plan_origin_contract(value,dict(identity,sha256='b'*64),**expected)
        suffix='build/native/voxshift.dylib';project={'binaries':{suffix:'a'*64}}
        policy.library_origin_contract(project,suffix,{'sha256':'a'*64})
        with self.assertRaises(ValueError):policy.library_origin_contract(project,suffix,{'sha256':'b'*64})

    def test_original_case_pitch_callback_and_percentile_bodies_are_unchanged(self):
        original=Path('/private/tmp/voxshift-snapshot32-qualification')
        pairs=[('compare_snapshot32.py','compare_blocked34.py',
                ('source','cases','timing_case_order','observe_pitch','pitch_check','describe')),
               ('admit_snapshot32.py','admit_blocked34.py',('callbacks','probe_child'))]
        for before,after,names in pairs:
            left=ast.parse((original/before).read_text());right=ast.parse((HERE/after).read_text())
            old={n.name:ast.dump(n,include_attributes=False) for n in left.body if isinstance(n,ast.FunctionDef)}
            new={n.name:ast.dump(n,include_attributes=False) for n in right.body if isinstance(n,ast.FunctionDef)}
            for name in names:
                with self.subTest(function=name):self.assertEqual(old[name],new[name])
        self.assertEqual((original/'alternative_quality30.py').read_bytes(),(HERE/'alternative_quality30.py').read_bytes())


if __name__=='__main__':unittest.main()
