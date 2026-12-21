#!/usr/bin/env python3
"""Explicit F500 runtime-v3 metadata transition; no frozen-source or DSP change.

Reuses actual successful v1 C++ build rows unchanged. New source clones prove
compatibility; new Python plans/commands bind v3. No build/host/audio command.
"""
import sys
sys.dont_write_bytecode=True
import copy
import ctypes
import importlib.util
import json
from pathlib import Path
import shutil
from unittest.mock import patch

import numpy as np
from dsp_lab.provenance import bundle_hashes,sha256,write_json
import dsp_lab.hosts

ROOT=Path('/private/tmp/voxshift-formant-500')
PUBLIC=ROOT/'evidence/formant-500'
SOURCE=PUBLIC/'reproduction/agent093'
OLD=Path('/private/tmp/voxshift-f500-final-functional-v1')
NEW=Path('/private/tmp/voxshift-f500-final-functional-v2')
RUNTIME2=Path('/private/tmp/voxshift-f500-functional-freeze-v2/functional-runtime-freeze.json')
RUNTIME3=Path('/private/tmp/voxshift-f500-functional-freeze-v3/functional-runtime-freeze.json')
HELPERS=PUBLIC/'reproduction/agent094/transitive-helper-freeze-v3.json'
CORE=PUBLIC/'finalists-frozen.json'


def record(path):
    path=Path(path).resolve(strict=True)
    return {'path':str(path),'sha256':sha256(path)}


def checked(value):
    path=Path(value['path']).resolve(strict=True)
    if sha256(path)!=value['sha256']:raise ValueError('Frozen metadata transition artifact differs: '+str(path))
    return path


def add_records(destination,records):
    for item in records:
        path=str(checked(item))
        if path in destination and destination[path]!=item['sha256']:raise ValueError('Conflicting transition records: '+path)
        destination[path]=item['sha256']


def nested_records(value):
    # Called only on the public runtimes/helper report, never the core seal's
    # private/reference fields. The record meanings remain with their owners.
    if isinstance(value,dict):
        if isinstance(value.get('path'),str) and isinstance(value.get('sha256'),str):yield value
        for child in value.values():yield from nested_records(child)
    elif isinstance(value,list):
        for child in value:yield from nested_records(child)


def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def main():
    assert str(Path(sys.executable))=='/private/tmp/dsp-lab-yin-f500-env-v3/bin/python'
    assert sha256(CORE)=='54339b531b7b494d047cbc73a9e2f6808164df26fc2cd4fbe6c60a9a51507dab'
    assert sha256(RUNTIME3)=='b05943ba108fc2235f0756a2838634f3987bcc01d8fee6f607715620a53ad331'
    assert sha256(HELPERS)=='711ca093e0cb49a7a4094898b715ae3e9af5e6c947868f5273ffa7ebfa8b238e'
    assert not (NEW/'observational-execution').exists()
    assert not (NEW/'engineering/engineering-plan-v3-bound.json').exists()
    assert not (PUBLIC/'agent093-ready-commands-v3.json').exists()
    core=json.loads(CORE.read_text());runtime2=json.loads(RUNTIME2.read_text());runtime3=json.loads(RUNTIME3.read_text())
    helpers=json.loads(HELPERS.read_text())
    immutable=json.loads((PUBLIC/'agent093-public-source-freeze.json').read_text())
    for item in immutable['files']:checked(item)
    old_manifest=PUBLIC/'agent093-prepared-artifacts.json';old=json.loads(old_manifest.read_text())
    for item in old['complete_prepared_file_inventory']:checked(item)
    assert runtime2['wheel']==runtime3['wheel']
    assert runtime2['source_commit'] is None and runtime3['source_commit'] is None
    assert runtime2['base_commit']==runtime3['base_commit']
    assert runtime3['functional_policy_sha256']==sha256(SOURCE/'native75.py')
    raw_engineering=NEW/'engineering/engineering-plan.json'
    raw_observer=NEW/'observational/telemetry-plan.json'
    engineering=json.loads(raw_engineering.read_text());observer=json.loads(raw_observer.read_text())
    old_engineering=json.loads((OLD/'engineering/engineering-plan.json').read_text())
    old_observer=json.loads((OLD/'observational/telemetry-plan.json').read_text())
    old_builds_path=OLD/'observational/telemetry-builds.json';old_builds=json.loads(old_builds_path.read_text())
    assert old_builds['plan_sha256']==sha256(OLD/'observational/telemetry-plan.json')
    assert observer['compiler_attestation']==old_observer['compiler_attestation']==core['compiler_attestation']
    assert observer['script_sha256']==old_observer['script_sha256']==sha256(SOURCE/'telemetry.py')
    proofs=[]
    compiler=json.loads(checked(core['compiler_attestation']).read_text())
    for new,prior,candidate in zip(observer['rows'],old_builds['rows'],core['candidates']):
        assert new['id']==prior['id']==candidate['candidate_id']
        assert new['parent']==prior['parent']==candidate
        oldproject=Path(prior['project']);newproject=Path(new['project'])
        parent=Path(json.loads(checked(candidate['build_provenance']).read_text())['build_argv'][0])
        assert bundle_hashes(oldproject/'src')==bundle_hashes(newproject/'src')==prior['instrumented_sources']==new['instrumented_sources']
        assert bundle_hashes(parent/'src')==new['parent_sources']==prior['parent_sources']
        assert sha256(oldproject/'plugin.json')==sha256(newproject/'plugin.json')==sha256(parent/'plugin.json')
        assert new['definitions']==prior['definitions']==candidate['definitions']
        expected=[str(oldproject),'--target','native','--toolchain','gcc','--native-toolchain','system',
                  *[part for definition in candidate['definitions'] for part in ('--define',definition)]]
        assert prior['build_argv']==expected and prior['compiler']==compiler['compiler_command']
        checked({'path':prior['binary'],'sha256':prior['binary_sha256']});checked(prior['build_log'])
        proofs.append({'candidate_id':new['id'],'actual_compiled_project':str(oldproject),
            'new_source_clone_project':str(newproject),'old_build_argv':prior['build_argv'],'compiler':prior['compiler'],
            'macros_exact':True,'sources_and_plugin_manifest_exact':True,
            'reused_original_observational_binary':{'path':prior['binary'],'sha256':prior['binary_sha256']},
            'new_observational_builds':0})
    assert len(proofs)==len(core['candidates'])==3
    for family,item in engineering['commands'].items():
        assert item['command'][0]==sys.executable
        assert str(NEW) in item['output'] and str(OLD) not in item['output']
        assert not Path(item['output']).exists()
        if family in ('neutral','abi','rates'):
            assert engineering['source_proof'][family]['derived']['sha256']==old_engineering['source_proof'][family]['derived']['sha256']
    # Exercise actual new standalone ABI metadata code with all plugin-load/
    # host/process entrypoints blocked. This opens public own-source identities,
    # never a binary through its ABI and never an input/output audio file.
    attempts=[]
    def blocked(*args,**kwargs):
        attempts.append(str(args[0]) if args else 'host');raise AssertionError('No native/host/subprocess operation permitted in metadata test')
    sys.path.insert(0,str(NEW/'engineering/drivers/abi'))
    import subprocess
    with patch.object(ctypes,'CDLL',side_effect=blocked),patch.object(dsp_lab.hosts,'load_plugin',side_effect=blocked), \
         patch.object(dsp_lab.hosts,'render_float32',side_effect=blocked),patch.object(subprocess,'run',side_effect=blocked), \
         patch.object(subprocess,'Popen',side_effect=blocked):
        abi=load_module('f500_v3_prepared_abi_metadata',NEW/'engineering/drivers/abi/audit.py')
        config=json.loads((NEW/'engineering/abi-manifest.json').read_text())
        identities,actual_compiler=abi.frozen_metadata(config)
        assert actual_compiler==compiler
        entry_checks={name:abi.entry_identity(name,entry,actual_compiler)
            for name,entry in [*core['comparators'].items(),*[(c['candidate_id'],c) for c in core['candidates']]]}
    assert not attempts
    union={}
    add_records(union,[record(CORE),record(RUNTIME2),record(RUNTIME3),record(HELPERS),record(old_manifest),
                       record(PUBLIC/'agent093-public-source-freeze.json'),record(Path(__file__)),
                       record(raw_engineering),record(raw_observer),record(old_builds_path),
                       record(OLD/'engineering/engineering-plan.json'),record(OLD/'observational/telemetry-plan.json')])
    for data in (runtime2,runtime3,helpers):add_records(union,list(nested_records(data)))
    add_records(union,immutable['files']);add_records(union,old['complete_prepared_file_inventory'])
    add_records(union,engineering['tracked_files']);add_records(union,observer['frozen_files'])
    for family in ('engineering','observational'):
        add_records(union,[record(p) for p in sorted((NEW/family).rglob('*')) if p.is_file()])
    for value in entry_checks.values():
        add_records(union,[{'path':p,'sha256':h} for p,h in value['identities'].items()])
    add_records(union,[{'path':p,'sha256':h} for p,h in identities.items()])
    git=shutil.which('git')
    if git:add_records(union,[record(git)])
    flat=[{'path':p,'sha256':h} for p,h in sorted(union.items())]
    engineering['tracked_files']=flat
    engineering['metadata_runtime_transition']={'from':record(OLD/'engineering/engineering-plan.json'),
        'raw_new_prepare':record(raw_engineering),'runtime_v2':record(RUNTIME2),'runtime_v3':record(RUNTIME3),
        'code_changes':False,'recipe_or_threshold_changes':False,'additional_transitive_helpers':record(HELPERS)}
    bound_engineering=NEW/'engineering/engineering-plan-v3-bound.json';write_json(bound_engineering,engineering)
    execution=NEW/'observational-execution';execution.mkdir()
    observer['frozen_files']=flat
    observer['metadata_runtime_transition']={'raw_new_prepare':record(raw_observer),
        'original_actual_builds':record(old_builds_path),'runtime_v2':record(RUNTIME2),'runtime_v3':record(RUNTIME3),
        'reused_successful_builds':proofs,'code_changes':False,'additional_transitive_helpers':record(HELPERS)}
    bound_observer=execution/'telemetry-plan.json';write_json(bound_observer,observer)
    builds={'plan_sha256':sha256(bound_observer),'rows':copy.deepcopy(old_builds['rows']),
        'metadata_only_rebinding':{'original_builds':record(old_builds_path),'raw_new_plan':record(raw_observer),
            'actual_build_rows_unchanged':True,'new_builds':0,'source_compatibility_proofs':proofs}}
    bound_builds=execution/'telemetry-builds.json';write_json(bound_builds,builds)
    assert builds['rows']==old_builds['rows']
    ready={'schema':'voxshift-f500-agent093-ready-commands-v3','runtime':record(RUNTIME3),'python':sys.executable,
        'parent_core_seal':record(CORE),'final_execution_seal_required':True,'code_or_threshold_changes':False,
        'ordinary':[sys.executable,'-B',str(SOURCE/'native75.py'),'--seal','ABSOLUTE_FINAL_EXECUTION_SEAL',
            '--seal-sha','EXACT_FINAL_EXECUTION_SEAL_SHA','--runtime-record',str(RUNTIME3),'--output',str(NEW/'ordinary75')],
        'engineering_families':[[sys.executable,'-B',str(SOURCE/'engineering.py'),'run-family','--plan',str(bound_engineering),'--family',family]
            for family in engineering['commands']],
        'telemetry':[sys.executable,'-B',str(SOURCE/'telemetry.py'),'run','--builds',str(bound_builds),
            '--ordinary-root',str(NEW/'ordinary75'),'--output',str(NEW/'telemetry-results')],
        'native_captures_authorized':False,'new_native_builds':0}
    ready_path=PUBLIC/'agent093-ready-commands-v3.json';write_json(ready_path,ready)
    for path in (bound_engineering,bound_observer,bound_builds,ready_path):add_records(union,[record(path)])
    for item in old['complete_prepared_file_inventory']:checked(item)
    for item in immutable['files']:checked(item)
    assert not (NEW/'ordinary75').exists() and not (NEW/'telemetry-results').exists()
    for item in engineering['commands'].values():assert not Path(item['output']).exists()
    flat=[{'path':p,'sha256':h} for p,h in sorted(union.items())]
    flatpath=PUBLIC/'agent093-prepared-v3-flat-records.json';write_json(flatpath,flat)
    report={'schema':'voxshift-f500-agent093-v3-prepared-metadata-binding-v1',
        'status':'metadata_only_v3_transition_passed_no_audio_or_rebuild',
        'parent_core_seal':record(CORE),'preserved_v1_prepared_manifest':record(old_manifest),
        'old_runtime_v2':record(RUNTIME2),'active_runtime_v3':record(RUNTIME3),'helper_closure':record(HELPERS),
        'old_immutable_public_source_freeze':record(PUBLIC/'agent093-public-source-freeze.json'),
        'new_raw_engineering_prepare':record(raw_engineering),'new_bound_engineering_plan':record(bound_engineering),
        'new_raw_observational_prepare':record(raw_observer),'new_bound_observational_plan':record(bound_observer),
        'new_bound_observational_builds':record(bound_builds),'ready_commands':record(ready_path),
        'flat_complete_records':record(flatpath),'flat_record_count':len(flat),
        'observational_reuse_proofs':proofs,'metadata_only_reproducer':record(Path(__file__)),
        'tests':{'source_parent_candidate_clone_binary_macro_compiler_identity_proofs':3,
            'new_engineering_commands_use_v3':6,'actual_abi_public_metadata_entries_checked_without_load':len(entry_checks),
            'abi_frozen_metadata_checked':True,'all_prior093_source_and_v1_prepared_bytes_unchanged':True,
            'all_flat_frozen_records_rehashed':True,'all_old_build_rows_exactly_unchanged':True,
            'all_results_absent':True,'blocked_host_or_subprocess_attempts':attempts,
            'helper_import_smokes':helpers['smoke_reports']},
        'new_observational_builds':0,'plugin_loads':0,'native_audio_captures':0,'reference_loads':0,'private_access':False,
        'all_requested_functional_properties_pass':False,
        'final_seal_requirement':'Final execution seal supplies runtimeV3 override, links unchanged parentcore/v2 facts and both prepared manifests+flat records; verify exact candidate dict equality before any audio.'}
    reportpath=PUBLIC/'agent093-prepared-artifacts-v3.json';write_json(reportpath,report)
    print(json.dumps({'report':record(reportpath),'flat_records':record(flatpath),'flat_record_count':len(flat),
        'engineering_plan':record(bound_engineering),'telemetry_plan':record(bound_observer),'telemetry_builds':record(bound_builds),
        'ready_commands':record(ready_path),'plugin_loads':0,'audio_captures':0,'new_builds':0},indent=2))

if __name__=='__main__':main()
