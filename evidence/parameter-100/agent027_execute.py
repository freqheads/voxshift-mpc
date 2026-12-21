#!/usr/bin/env python3
"""Approved once-only paired gain-law captures through the immutable agent024 audit."""
import argparse
import copy
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2]
E=ROOT/'evidence/parameter-100'
SELF=Path(__file__).resolve()
PRIVATE=Path('/private/tmp/voxshift-p100-models/agent027-private-attempt002')
PINS={'agent024_execute.py':'b5be8b4f668b2802afb19ea6a50a517ddd4ea457cc393336d16ff00a1e065527',
      'agent021-prospective-plan.json':'21540a94287776e310c4b197165136c6cf7e3872c120fdb8c484809ab41210f8',
      'agent022-prospective-plan.json':'b9210250e415c1c1038f0e611a584ca2cf4c925ccd9799d1d3a0a1d2de8e623f'}
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
for name,want in PINS.items():
    if digest(E/name)!=want:raise ValueError('Frozen dependency differs: '+name)
spec=importlib.util.spec_from_file_location('agent027_existing_024',E/'agent024_execute.py')
capture=importlib.util.module_from_spec(spec);spec.loader.exec_module(capture)
audit=capture.audit
np,write_json=capture.np,capture.write_json
VARIANTS={'energy':'agent021-prospective-plan.json','uncompensated':'agent022-prospective-plan.json'}

def verify(plan,*,runtime=False):
    # Existing audit verifies all runtime, build, framework and source records.
    capture._verify(plan,runtime=runtime)
    for key in ('approved_prospective_plan','root_authorization','source_verification','geometry','protection_inventory'):
        audit.checked(plan[key])
    approved=json.loads(audit.checked(plan['approved_prospective_plan']).read_text())
    if plan['cases']!=approved['cases'] or len(plan['cases'])!=9 or plan['accepted_estimate_hz']!=[60,1100]:
        raise ValueError('Approved nine-case contract differs')
    for key in ('query_build','exportoff_build'):
        if plan[key]!=approved[key]:raise ValueError('Approved build record differs')
        build=json.loads(audit.checked(plan[key]).read_text())
        provenance=json.loads(audit.checked(build['model_provenance']).read_text())
        for item in [provenance['generator'],provenance['template'],*provenance['derivation_inputs']]:audit.checked(item)
    layout=json.loads(audit.checked(plan['abi']['layout']).read_text())
    capture.validate_layout(layout)
    for item in layout['source_records']+[layout['observation_header'],layout['probe_binary']]:audit.checked(item)
    protected=json.loads(audit.checked(plan['protection_inventory']).read_text())
    if len(protected['files'])!=260:raise ValueError('Protected inventory count differs')
    for item in protected['files']:audit.checked(item)
audit.verify_sources=verify

def invariants(c,row,frames):
    result=capture.invariants(c,row,frames)
    for ch,values in enumerate(result['per_channel']):
        values['fixed_gain_bound']=(.5-1e-7<=c['minimumPulseGain'][ch]<=c['maximumPulseGain'][ch]<=2+1e-7)
        if ACTIVE_VARIANT=='uncompensated':
            values['fixed_gain_bound']=c['minimumPulseGain'][ch]==c['maximumPulseGain'][ch]==1
    return result
audit.invariant_checks=invariants

def levels(audio):
    x=audio.astype(float)
    return {'frames':len(x),'peak_per_channel':np.max(np.abs(x),axis=0).tolist(),
        'rms_per_channel':[float(audit.rms(x[:,ch])) for ch in range(2)],
        'dc_per_channel':np.mean(x,axis=0).tolist(),
        'at_or_above_unit_samples':np.sum(np.abs(x)>=1,axis=0).astype(int).tolist()}

def describe(audio,source,row,policy):
    result=capture.describe(audio,source,row,policy)
    for name,(a,b) in {'body_raw':(14048,110048),'steady_raw':(38048,98048)}.items():
        result[name]={'window_frames':[a,b],**levels(audio[a:b])}
    if row['expected_P']==row['expected_F']==1:
        delta=audio[2048:].astype(float)-source[:-2048].astype(float)
        result['neutral_full_overlap_D2048_residual']={'maximum_absolute':float(np.max(np.abs(delta))),
            'rms':float(audit.rms(delta)),'frames':len(delta),'gain_delay_polarity_fit':False}
    return result
audit.describe=describe

def planpath(variant):return PRIVATE/('agent027-'+variant+'-resolved-execution-plan-private.json')
def bind(variant,source_sha,plan_sha):
    global ACTIVE_VARIANT
    ACTIVE_VARIANT=variant
    path=planpath(variant)
    if digest(SELF)!=source_sha or digest(path)!=plan_sha:raise ValueError('External driver/plan pin differs')
    audit.PLAN,audit.PLAN_SHA,audit.__file__=path,plan_sha,str(SELF)
    plan=audit.load_plan()
    if plan['execution_driver']!=audit.record(SELF):raise ValueError('Driver binding differs')
    audit.AUTHORIZATION=Path(audit.checked(plan['root_authorization'])).read_text()
    return plan

def prepare(source_sha):
    if digest(SELF)!=source_sha or PRIVATE.exists():raise ValueError('Driver pin differs or once-only plan directory exists')
    PRIVATE.mkdir()
    receipt=[]
    original_plan=json.loads((capture.BASE/'agent024-resolved-execution-plan-private.json').read_text())
    for variant,name in VARIANTS.items():
        approved=json.loads((E/name).read_text())
        parent=json.loads(audit.checked(approved['public_fixture_and_analysis_parent']).read_text())
        plan=copy.deepcopy(parent)
        plan.update(schema='voxshift-agent027-resolved-approved-gain-nine-pair-execution-v1',status='resolved_before_any_native_load',
            variant=variant,cases=approved['cases'],proposed_run_directory=approved['proposed_run_directory'],
            query_build=approved['query_build'],exportoff_build=approved['exportoff_build'],
            approved_prospective_plan=audit.record(E/name),root_authorization=audit.record(E/'agent027-root-authorization.txt'),
            source_verification=approved['source_verification'],geometry=approved['geometry'],
            protection_inventory=original_plan['protection_inventory'],execution_driver=audit.record(SELF),accepted_estimate_hz=[60,1100],
            initial_smoke_indices=list(range(9)),planned_input_count=3,planned_query_outputs=9,planned_exportoff_outputs=9,
            planned_audio_bytes_upper=approved['planned_audio_bytes_upper_including_three_inputs']+1048576,
            execution_order=approved['execution_order'],processing=approved['processing'],
            required_engineering_checks=approved['required_engineering_checks'],limits=approved['limits'],
            analysis_additions={'body_raw_window_frames':[14048,110048],'steady_raw_window_frames':[38048,98048],
                'neutral_full_overlap_D2048_residual':'unfitted audio[D:]-source[:-D]; descriptive, no undeclared pass threshold'})
        names=['OBSH65','OBSH250','OBSH1000']
        plan['inputs']={k:parent['inputs'][k] for k in names}
        plan['policy']['profiles']={k:parent['policy']['profiles'][k] for k in names}
        plan['abi']['layout']=approved['abi']
        plan['binaries']={k:json.loads(audit.checked(plan[k+'_build']).read_text())['binary'] for k in ('query','exportoff')}
        plan['source_records']=approved['source_records']+[audit.record(E/n) for n in PINS]+[audit.record(SELF)]
        verify(plan,runtime=True);audit.guard(plan,plan['planned_audio_bytes_upper'])
        write_json(planpath(variant),plan)
        receipt.append({'variant':variant,'plan':audit.record(planpath(variant)),'run':plan['proposed_run_directory']})
    print(json.dumps({'status':'prepared_no_host_loads','driver':audit.record(SELF),
        'root_message':audit.record(E/'agent027-root-authorization.txt'),'plans':receipt,
        'runtime_guard_records_verified':3478,'protected_original_records_verified':260}),flush=True)

def control_checks(result,row):
    checks=[]
    for output in result['outputs']:
        manifest=json.loads(audit.checked(output['manifest']).read_text())
        valid=(manifest['settings']==row['controls'] and
            (manifest['sample_rate'],manifest['block_size'],manifest['frames'],manifest['program'])==(48000,128,156000,0)
            and manifest['reported_latency_samples']==2048 and manifest['normalization']=='none'
            and manifest['host_latency_compensation'] is False and manifest.get('requested_state_available') is True)
        for name,lower,upper in audit.candidate_host.PARAMETERS:
            target=(row['controls'][name]-lower)/(upper-lower)
            snapshot=next(s for s in manifest['ui_snapshot'] if s['name']==name)
            valid=valid and abs(manifest['readback'][name]['normalized']-target)<=1e-6 and abs(snapshot['normalized']-target)<=1e-6
        checks.append({'kind':output['kind'],'complete_control_and_lifecycle_readbacks_pass':bool(valid)})
    return checks

def execute(variant,source_sha,plan_sha):
    plan=bind(variant,source_sha,plan_sha);verify(plan,runtime=True)
    run=Path(plan['proposed_run_directory']);audit.initialize(plan)
    completed=[];failure=None;postfailure=None
    try:
        for i,row in enumerate(plan['cases']):
            bind(variant,source_sha,plan_sha)
            audit.pair(plan,i)
            path=run/f'{i:03d}-{row["id"]}'/'pair-result.json'
            result=json.loads(path.read_text());errors=capture.failures(result)
            controls=control_checks(result,row)
            errors+=['manifest.'+x['kind'] for x in controls if not x['complete_control_and_lifecycle_readbacks_pass']]
            write_json(run/f'{i:03d}-engineering-check.json',{'index':i,'failures':errors,'controls':controls})
            completed.append(i)
            if errors:raise RuntimeError('First engineering failure: '+','.join(errors))
    except BaseException:failure=traceback.format_exc()
    finally:
        try:bind(variant,source_sha,plan_sha);verify(plan,runtime=True);storage=audit.guard(plan)
        except BaseException:postfailure=traceback.format_exc();storage=None
        finish={'status':'complete' if failure is None and postfailure is None else 'stopped_first_engineering_failure',
            'variant':variant,'completed_indices':completed,'unrun_indices':[i for i in range(9) if i not in completed],
            'failure':failure,'post_guard_failure':postfailure,'runtime_records_verified_after':3478 if postfailure is None else 0,
            'protected_original_records_verified_after':260 if postfailure is None else 0,
            'driver_sha256':source_sha,'execution_plan_sha256':plan_sha,'retry_count':0,'storage_after':storage}
        write_json(run/'agent027-execution-finished.json',finish)
        print(json.dumps(finish),flush=True)
    if failure or postfailure:raise SystemExit(2)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-source-sha',required=True)
    parser.add_argument('--variant',choices=tuple(VARIANTS))
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--prepare',action='store_true');group.add_argument('--execute-plan-sha')
    args=parser.parse_args()
    if args.prepare:prepare(args.expected_source_sha)
    elif args.variant:execute(args.variant,args.expected_source_sha,args.execute_plan_sha)
    else:parser.error('Execution requires --variant')
if __name__=='__main__':main()
