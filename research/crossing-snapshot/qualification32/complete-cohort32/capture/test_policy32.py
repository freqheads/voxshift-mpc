"""Tiny offline policy/source-preservation tests. Prepared, NOT RUN by the author.

Only this consumer policy module and standard library are imported by these
tests. They never create an ArtifactSnapshot, import DSP Lab, run a recipe,
load a plugin, read audio, compile, render or access a device.
"""
from pathlib import Path
import ast
import copy
import importlib.util
import json
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('snapshot32_offline_policy',HERE/'snapshot32_policy.py')
policy=importlib.util.module_from_spec(spec);spec.loader.exec_module(policy)


class Policy32(unittest.TestCase):
    def test_pending_tooling_cannot_be_ready(self):
        value=json.loads((HERE/'capture-tools31.json').read_text())
        value['status']='pending_publication'
        with self.assertRaisesRegex(ValueError,'Final immutable published'):
            policy.require_tools_config(value)
        value['status']='published_bound'
        value['package']['source_commit']=None
        with self.assertRaises(ValueError):policy.require_tools_config(value)

    def test_incremental_reference_is_backend5_and_quality_is_COMMON5(self):
        selected=json.loads((HERE/'composition32-candidate.json').read_text())
        full={k:v for k,v in selected.items() if k!=policy.SNAPSHOT_FLAG}
        old={'projects':{'candidate':{'definitions':full},'quality_reference':{'definitions':policy.COMMON5}}}
        new={'candidate32':{'definitions':selected}}
        policy.role_definitions(old,new)
        broken=copy.deepcopy(old);broken['projects']['candidate']['definitions']['VOXSHIFT_RESEARCH_PITCH_BACKEND']=4
        with self.assertRaises(ValueError):policy.role_definitions(broken,new)
        broken=copy.deepcopy(old);broken['projects']['quality_reference']['definitions']=full
        with self.assertRaises(ValueError):policy.role_definitions(broken,new)
        broken=copy.deepcopy(new);broken['candidate32']['definitions'][policy.SNAPSHOT_FLAG]=0
        with self.assertRaises(ValueError):policy.role_definitions(old,broken)

    def test_full_original_timing_plan_contract(self):
        value={'rate':44100,'block':128,'warmup':242,'iterations':2048,'deadline_seconds':128/44100,
               'candidate_composition':'full','build_kind':'current14-runtime30-full27-to-full28-only-snapshot',
               'candidate_backend':policy.backend_contract(),
               'orders':[['reference','candidate'],['candidate','reference']]*3,
               'cases':[{'id':str(i)} for i in range(20)]}
        policy.plan_contract(value)
        for key,bad in [('rate',48000),('block',256),('warmup',0),('iterations',1024),('deadline_seconds',.003)]:
            with self.subTest(field=key):
                changed=copy.deepcopy(value);changed[key]=bad
                with self.assertRaises(ValueError):policy.plan_contract(changed)
        changed=copy.deepcopy(value);changed['orders']=changed['orders'][:2]
        with self.assertRaises(ValueError):policy.plan_contract(changed)
        changed=copy.deepcopy(value);changed['candidate_backend']['reference_replay']=0
        with self.assertRaises(ValueError):policy.plan_contract(changed)

    def test_actual_consumer_headers_cannot_use_the_other_role(self):
        names=('AdaptiveVoiceTracker.h','LowLatencyVoiceEngine.h','VoxShiftRuntimePolicy.h','VoxShiftRenderer.h')
        expected={name:'a'*64 for name in names}
        root=Path('/fixture/candidate32/src')
        actual={str(root/name):expected[name] for name in names}
        policy.consumer_dependency_contract(actual,root,expected,names)
        wrong=dict(actual);wrong['/fixture/baseline30/src/AdaptiveVoiceTracker.h']=wrong.pop(str(root/names[0]))
        with self.assertRaisesRegex(ValueError,'origin/hash'):policy.consumer_dependency_contract(wrong,root,expected,names)
        wrong=dict(actual);wrong[str(root/names[0])]='b'*64
        with self.assertRaisesRegex(ValueError,'origin/hash'):policy.consumer_dependency_contract(wrong,root,expected,names)
        wrong=dict(actual);wrong.pop(str(root/names[0]))
        with self.assertRaisesRegex(ValueError,'missing'):policy.consumer_dependency_contract(wrong,root,expected,names)

    def test_replaced_valid_plan_cannot_change_retained_launch_authority(self):
        value={'target_identity':'device','role_origins':{'reference':'actual30','candidate':'actual32'},
               'libraries':{'reference':'target30','candidate':'target32'}}
        identity={'path':'/fixture/plan32.json','sha256':'a'*64}
        expected={'expected_identity':identity,'expected_target':'device',
                  'expected_origins':value['role_origins'],'expected_libraries':value['libraries']}
        policy.plan_origin_contract(value,identity,**expected)
        native=dict(value,target_identity='native')
        with self.assertRaises(ValueError):policy.plan_origin_contract(native,dict(identity,sha256='b'*64),**expected)
        with self.assertRaises(ValueError):policy.plan_origin_contract(native,identity,**expected)
        with self.assertRaises(ValueError):policy.plan_origin_contract(dict(value,role_origins={}),identity,**expected)
        with self.assertRaises(ValueError):policy.plan_origin_contract(dict(value,libraries={}),identity,**expected)
        tree=ast.parse((HERE/'compare_snapshot32.py').read_text())
        run=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='run')
        execute=next(n for n in ast.walk(run) if isinstance(n,ast.FunctionDef) and n.name=='execute')
        calls=[n for n in ast.walk(execute) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='read_plan']
        self.assertEqual(len(calls),1)
        self.assertEqual({k.arg for k in calls[0].keywords},{'expected_identity','expected_target','expected_origins','expected_libraries'})

    def test_historical_DLL_digest_is_checked_against_its_origin_record(self):
        suffix='build/native/voxshift.dylib';project={'binaries':{suffix:'a'*64}}
        policy.library_origin_contract(project,suffix,{'sha256':'a'*64})
        with self.assertRaisesRegex(ValueError,'originating build'):
            policy.library_origin_contract(project,suffix,{'sha256':'b'*64})

    def test_new_witness_width_flag_real_activity_and_RT_gates(self):
        value={'schema':'voxshift32-actual-engine-witness-v1','passed':True,
               'selector':5,'requested':5,'compiled':2,'storage':1,'update':1,'startup':1,
               'maximum_pending':7,'replay_requested':1,'replay_compiled':1,
               'snapshot_flag':1,'expected_snapshot_flag':1,'rate':44100,'frames':11025,
               'floats_per_frame':10,'output_and_eight_stems_bytes':441000,'latency_samples':0,
               'finite_output':True,'adaptive_active':True,'adaptive_samples':11025,
               'crossing_samples':11025,'yin_samples':11025,'yin_estimate_sample':100,
               'pitch_updates':1,'model_updates':1,'target_updates':1,
               'tick_allocations':0,'tick_frees':0,'reset_allocations':0,'reset_frees':0,
               'model_failures':0,'filter_failures':0,'future_reads':0,'stale_reads':0,
               'RealtimeEngine_size':3012384,'RealtimeEngine_align':8,
               'model_gain_l':1.,'model_gain_r':1.,'forced_allocation_control':False}
        policy.check_engine(value,1,'native')
        for key,bad in [('floats_per_frame',2),('output_and_eight_stems_bytes',88200),
                        ('snapshot_flag',0),('adaptive_active',False),('tick_allocations',1),
                        ('reset_frees',1),('future_reads',1),('latency_samples',2048)]:
            with self.subTest(field=key):
                changed=dict(value);changed[key]=bad
                with self.assertRaises(ValueError):policy.check_engine(changed,1,'native')

    def test_numeric_input_callback_and_percentile_functions_are_unchanged(self):
        original=Path('/private/tmp/voxshift-interleave30-qualification')
        pairs=[('compare_interleave30.py','compare_snapshot32.py',
                ('source','cases','timing_case_order','observe_pitch','pitch_check','describe')),
               ('admit_interleave30.py','admit_snapshot32.py',('callbacks','probe_child'))]
        for before,after,names in pairs:
            left=ast.parse((original/before).read_text());right=ast.parse((HERE/after).read_text())
            old={n.name:ast.dump(n,include_attributes=False) for n in left.body if isinstance(n,ast.FunctionDef)}
            new={n.name:ast.dump(n,include_attributes=False) for n in right.body if isinstance(n,ast.FunctionDef)}
            for name in names:
                with self.subTest(function=name):self.assertEqual(old[name],new[name])


if __name__=='__main__':unittest.main()
