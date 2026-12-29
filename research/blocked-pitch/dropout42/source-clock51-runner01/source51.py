"""One source-clock51 controlled diagnostic, composed from unchanged capture50.

prepare performs source/provenance binding only. Root must review the final plan
and externally bound execute to120 seconds. No MPC, natural media, reference
host, production edits, timing assessment or quality promotion is supported.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import importlib.util
import json
import resource
import shutil
import sys

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent
DROP=HERE.parent
REPO=DROP.parents[2]
OWN=REPO/'evidence/blocked-pitch/dropout42'
HELPER=DROP/'capture50-runner01/capture50.py'
HELPER_SHA='aa59b2fa8712fe454cd96ae91f5025516f0f041f50874ef7e8dcab7e1d8d2f08'
PLAN50=OWN/'capture50-plan02/plan.json'
PLAN50_SHA='852993cf7121ae7c825222d76d6cde86b692c60b5fa5ce78db70392e16ef3581'
RESULT50=OWN/'capture50-run01/result.json'
RESULT50_SHA='257bfbd99de32dd5a872fe239c229b9f1f69adafcc5787d8f40a6b663ae894a8'
BASE_PCM='505afc50091e6e682ba7ec6a2e915260271730bc63ad88718a8e87ddbb119c32'
CONSUMER=DROP/'source-clock51-consumer01'
ENGINE_SHA='3a44f5c2f31a4b2fb76e678a8e12e7cac196a7532ec00f98e55340edfdac4ae9'
TRACKER_SHA='244125e1278c1d916da1e2d544dd45f7021685f03510f5197ef568bb3a747b1d'
CONTRACT_SHA='57719cef33fd9e928a1433efdc680059334a904c7dc5dd0436169edd7f4ab5de'
SOURCE_PLAN_SHA='888ccf5f21d79db57712bacbcf64fd0827840f45223ecea112c545f6ccbb65bd'
OBSERVER=DROP/'source-clock51-observer01/observer51.cpp'
OBSERVER_SHA='576a1daa92cc7b0e86e60acd62966ec5c60bbdb9af0c70ef0c2498a86295a093'
GENERATOR=OBSERVER.with_suffix('.py')
GENERATOR_SHA='5f76d32091a330439a9a4dba20f803e416d171ec59b8634925911c638365ce20'
MACRO='VOXSHIFT_TEST_SOURCE_CLOCK51'
SOURCE=Path('plugins/VoxShift/src')
ROLES=(dict(id='capture50-on',project='capture50',enabled=0),
       dict(id='source51-disabled',project='source51',enabled=0),
       dict(id='source51-enabled',project='source51',enabled=1))
CHANGED=['h48_read_'+generation+'_source_'+channel
         for generation in ('new','old') for channel in ('l','r')]
CHANGED+=['h48_read_in_model_'+c for c in ('l','r')]
CHANGED+=['h48_'+kind+'_'+c for kind in ('correlation','reference') for c in ('l','r')]
CHANGED+=[kind+'_'+c for kind in ('model_gain','periodic','innovation','wet','output') for c in ('l','r')]


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    return module


def bindings():
    if sha256(HELPER)!=HELPER_SHA:raise ValueError('Unchanged capture50 composition required')
    cap=load(HELPER,'source51_existing_capture50_composition')
    n,b,bridge,old,sidecar,columns196,fixture,base,gen50,protected50,tools=cap.bindings()
    n.require(sha256(PLAN50)==PLAN50_SHA and sha256(RESULT50)==RESULT50_SHA,
              'Exact completed capture50 plan/result required')
    prior=json.loads(PLAN50.read_text());columns=columns196+gen50.FIELDS
    n.require(len(columns)==len(set(columns))==232 and len(CHANGED)==len(set(CHANGED))==20
              and all(c in columns for c in CHANGED),'Exact common232 and permitted20 required')
    protected=[c for c in columns if c not in CHANGED]
    n.require(len(protected)==212,'Exactly212 common fields must remain protected')
    for path,digest in ((CONSUMER/'src/LowLatencyVoiceEngine.h',ENGINE_SHA),
            (CONSUMER/'src/AdaptiveVoiceTracker.h',TRACKER_SHA),(CONSUMER/'CONTRACT.md',CONTRACT_SHA),
            (CONSUMER/'source-plan.json',SOURCE_PLAN_SHA),(OBSERVER,OBSERVER_SHA),(GENERATOR,GENERATOR_SHA)):
        n.require(sha256(path)==digest,'Bound source51 source changed: '+str(path))
    generator=load(GENERATOR,'source51_readonly_observer_generator')
    n.require(generator.source(cap.OBSERVER.read_text())==OBSERVER.read_text(),
              'Observer51 must derive exactly from frozen observer50')
    baseline=copy.deepcopy(base['source_inventory']);candidate=copy.deepcopy(baseline)
    baseline['LowLatencyVoiceEngine.h']={k:n.identity(cap.CONSUMER/'src/LowLatencyVoiceEngine.h')[k] for k in ('sha256','bytes')}
    candidate['LowLatencyVoiceEngine.h']={k:n.identity(CONSUMER/'src/LowLatencyVoiceEngine.h')[k] for k in ('sha256','bytes')}
    n.require(candidate['AdaptiveVoiceTracker.h']['sha256']==TRACKER_SHA,'Tracker must remain the frozen baseline tracker')
    return cap,n,b,bridge,prior,columns,protected,generator,baseline,candidate,tools


def prepare(args):
    cap,n,b,bridge,prior,columns,protected,generator,baseline,candidate,tools=bindings()
    out=args.output.absolute();n.require(out.is_relative_to(OWN) and not out.exists(),'Fresh source51 evidence child required')
    out.mkdir(parents=True)
    plan=copy.deepcopy(prior)
    plan.update(schema='voxshift-source-clock51-single-case-plan-v1',status='source_prepared_not_compiled_or_run',
        recipe=n.identity(__file__),capture50_helper=n.identity(HELPER),prior50_plan=n.identity(PLAN50),
        prior50_result=n.identity(RESULT50),baseline_complete_PCM_sha256=BASE_PCM,
        baseline_source_inventory=baseline,candidate_source_inventory=candidate,
        baseline50_header=n.identity(cap.CONSUMER/'src/LowLatencyVoiceEngine.h'),
        consumer_header=n.identity(CONSUMER/'src/LowLatencyVoiceEngine.h'),
        consumer_tracker=n.identity(CONSUMER/'src/AdaptiveVoiceTracker.h'),
        consumer_contract=n.identity(CONSUMER/'CONTRACT.md'),consumer_source_plan=n.identity(CONSUMER/'source-plan.json'),
        observer=n.identity(OBSERVER),observer_generator=n.identity(GENERATOR),roles=list(ROLES),
        common_columns=columns,appended_columns=generator.FIELDS,protected_columns=protected,
        permitted_to_change_columns=CHANGED,exact_energy_columns=generator.ENERGY_FIELDS,tools=tools,
        protection='All212 common fields other than declared source reads, correlation/reference, gain and dependent audio are exact. Target reads, globals, tracker/gates, capture geometry, actual attempt observations and all extrema remain protected. Eight appended table mean-squares are separately exact across all roles.',
        source_phase_policy=dict(available_when_enabled_only=True,raw_units='cycles before unchanged offset',
            all_accepted_births='new valid AND new capture sample equals source frame must exactly equal stageaccepted AND capturetablesavailable; enabled new source phase equals global input_phase at every such frame',
            valid_generation_range='finite 0<=phase<1 for each current/previous valid generation over full transport',
            recurrence='Phase recurrence remains source-reviewed; this pilot does not assert a fitted or tolerant recurrence oracle.'),
        stage_observation='Existing accepted-table min/max scans also accumulate double value*value and divide by actual N for both generations/source+target/L+R. No second scan, table reader, FFT or DSP state write. First232 field expressions retained literally.',
        actual_attempt_policy='All roles instrumented: retain full transport attempt/accept/fallback counts and sample lists, plus every failedattempt context. All stage fields and geometry must be exact.',
        steady_functional_guard=dict(stem='wet',frequency_hz=110.,relative_magnitude_limit=.001,both_channels=True,
            reference='same-run capture50-on raw complex magnitude on each unchanged fixed1s support',
            meaning='Metric-only intended-shift guard, no phase/gain fitting, sonic or release acceptance'))
    n.require(len(plan['common_columns']+plan['appended_columns'])==243,'Exact243-column schema required')
    shutil.copyfile(__file__,out/'source51.used.py');write_json(out/'plan.json',plan)
    print(json.dumps(dict(status=plan['status'],plan=n.identity(out/'plan.json'))))


def preflight(path):
    cap,n,b,bridge,prior,columns,protected,generator,baseline,candidate,tools=bindings()
    record=n.identity(path);plan=json.loads(Path(path).read_text())
    n.require(plan['schema']=='voxshift-source-clock51-single-case-plan-v1' and plan['recipe']==n.identity(__file__)
        and plan['tools']==tools and plan['fixture']==prior['fixture'] and plan['common_columns']==columns
        and plan['protected_columns']==protected and plan['permitted_to_change_columns']==CHANGED
        and plan['exact_energy_columns']==generator.ENERGY_FIELDS and plan['roles']==list(ROLES)
        and plan['flags']==prior['flags'] and plan['base_project']==prior['base_project']
        and plan['baseline_source_inventory']==baseline and plan['candidate_source_inventory']==candidate
        and plan['appended_columns']==generator.FIELDS and plan['normalized_controls']==prior['normalized_controls'],
        'Exact source-reviewed source51 one-case plan required')
    for key in ('capture50_helper','prior50_plan','prior50_result','baseline50_header','consumer_header','consumer_tracker',
            'consumer_contract','consumer_source_plan','observer','observer_generator','compiler','prior_plan','prior_capture'):
        n.require(n.identity(plan[key]['path'])==plan[key],'Bound source51 source/tool changed: '+key)
    for helper in plan['helpers']:n.require(n.identity(helper['path'])==helper,'Bound existing helper changed')
    return cap,n,b,bridge,record,plan


def execute(args):
    cap,n,b,bridge,plan_id,plan=preflight(args.plan)
    n.require(plan_id['sha256']==args.reviewed_plan_sha,'Root must review this exact source51 plan')
    out=args.output.absolute();n.require(out.is_relative_to(OWN) and not out.exists(),'Fresh source51 result child required')
    out.mkdir(parents=True)
    report=dict(schema='voxshift-source-clock51-single-case-result-v1',status='started',plan=plan_id,builds=[],captures=[],
        interpretation_blocked=True,audio_retained=False,dense_trace_retained=False,device_action=False,timing_scored=False,quality_promotion=False)
    old_core=resource.getrlimit(resource.RLIMIT_CORE);work=None;traces={}
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,old_core[1]))
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(plan['include'],include)
            projects={}
            for name,key in (('capture50','baseline50_header'),('source51','consumer_header')):
                sdk=work/name;shutil.copytree(plan['base_project']['sdk'],sdk)
                shutil.copyfile(plan[key]['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h')
                expected=plan['baseline_source_inventory' if name=='capture50' else 'candidate_source_inventory']
                n.require(b.inventory(sdk/SOURCE)==expected and {p:b.inventory(sdk/p) for p in ('framework','scripts')}==plan['base_project']['support_inventory'],
                          'Actual isolated source/support differs')
                projects[name]=sdk
            probe=work/'observer51.cpp';shutil.copyfile(plan['observer']['path'],probe);binaries={}
            for spec in plan['roles']:
                inv=plan['baseline_source_inventory' if spec['project']=='capture50' else 'candidate_source_inventory']
                role=bridge.Role(spec['id'],projects[spec['project']],include,plan['shared_header_origin'],tuple(plan['flags']),inv,
                    plan['header_inventory'],plan['base_project']['support_inventory'])
                for traced in (0,1):
                    name=spec['id']+'-trace'+str(traced);binary=work/name;dep=out/(name+'.d')
                    command=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*plan['flags'],
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_TEST_APPLIED_PITCH48=1',
                        '-DVOXSHIFT_TEST_CAPTURE_REPRESENTATION50=1','-D'+MACRO+'='+str(spec['enabled']),
                        '-DVOXSHIFT_DROPOUT42_TRACE='+str(traced),'-isystem',plan['compiler_system_include'],
                        '-I'+str(role.sdk/SOURCE),'-I'+str(role.sdk/'framework'),'-I'+str(include),
                        '-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row=dict(id=name,command=command,status='compile_started');report['builds'].append(row);write_json(out/'result.json',report)
                    child=run_case(command,capture_output=True,text=True,timeout=30)
                    row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);child.check_returncode()
                    row.update(status='compiled',executable=n.identity(binary),dependencies=bridge.prove_dependencies(dep,role,extra_sources={probe:sha256(probe)}))
                    binaries[(spec['id'],traced)]=binary
            source=n.source_audio(plan['fixture'],None);transport=np.pad(source,((0,plan['fixture']['padding_frames']),(0,0)))
            report['input_complete_f32_sha256']=hashlib.sha256(transport.astype('<f4').tobytes()).hexdigest()
            metadata_by_role={}
            for spec in plan['roles']:
                pair={}
                for traced in (0,1):
                    name=spec['id']+'-trace'+str(traced);meta_path=work/(name+'.json');trace_path=work/(name+'.f64')
                    command=[str(binaries[(spec['id'],traced)]),'44100','128',str(trace_path) if traced else '-',str(meta_path),
                        *[format(float(np.float32(v)),'.9g') for v in plan['normalized_controls']],'110','.00035','3']
                    row=dict(id=name,command=command,status='capture_started');report['captures'].append(row);write_json(out/'result.json',report)
                    pcm=render_float32(command,transport,timeout=30);meta=json.loads(meta_path.read_text())
                    digest=hashlib.sha256(np.ascontiguousarray(pcm,dtype='<f4').tobytes()).hexdigest();row.update(metadata=meta,complete_PCM_sha256=digest)
                    expected=plan['common_columns']+plan['appended_columns']
                    n.require(pcm.shape==transport.shape and meta['rate']==44100 and meta['block']==128 and meta['frames']==len(transport)
                        and meta['latency_samples']==0 and meta['timed'] is False and meta['handoff48_arm']==3 and meta['handoff48_compile_enabled']==1
                        and meta['capture_representation50_compile_enabled']==1 and meta['capture_stage50_available']==1
                        and meta['source_clock51_compile_enabled']==spec['enabled'] and meta['trace_columns']==expected
                        and len(expected)==len(set(expected))==243
                        and np.asarray(meta['normalized_controls'],dtype='<f4').tobytes()==np.asarray(plan['normalized_controls'],dtype='<f4').tobytes(),
                        'Exact source51 role/controls/transport schema differs')
                    fp=meta['fp_environment'];n.require(fp['caller_controls_preserved'] and fp['callback_controls_stable'],'FP lifecycle contract failed')
                    pair[traced]=digest
                    if not spec['enabled']:n.require(digest==BASE_PCM,'Capture50-on or source51-disabled differs from retained capture50-enabled fullPCM')
                    if traced:
                        n.require(pair[0]==pair[1] and trace_path.stat().st_size==len(transport)*len(expected)*8,'TRACE0/1 PCM or trace dimensions differ')
                        traces[spec['id']]=np.memmap(trace_path,dtype='=f8',mode='r',shape=(len(transport),len(expected)))
                        metadata_by_role[spec['id']]=meta
                    row['status']='capture_complete';del pcm;write_json(out/'result.json',report)
            indices={r:{name:i for i,name in enumerate(meta['trace_columns'])} for r,meta in metadata_by_role.items()}
            base=traces['capture50-on'];bi=indices['capture50-on']
            expected_protected=cap.trace_hash(base,[bi[c] for c in plan['protected_columns']])
            expected_common=cap.trace_hash(base,list(range(232)))
            expected_energy=cap.trace_hash(base,[bi[c] for c in plan['exact_energy_columns']])
            report.update(protected_full_trace_sha256={},common232_full_trace_sha256={},table_energy_full_trace_sha256={},coverage={},source_phase_checks={})
            for spec in plan['roles']:
                role=spec['id'];trace=traces[role];ix=indices[role]
                p=cap.trace_hash(trace,[ix[c] for c in plan['protected_columns']]);c=cap.trace_hash(trace,list(range(232)))
                energy=cap.trace_hash(trace,[ix[c] for c in plan['exact_energy_columns']])
                report['protected_full_trace_sha256'][role]=p;report['common232_full_trace_sha256'][role]=c
                report['table_energy_full_trace_sha256'][role]=energy
                n.require(p==expected_protected and energy==expected_energy,'A protected common field or accepted-table mean-square changed')
                if not spec['enabled']:n.require(c==expected_common,'Disabled source51 common232 differs from capture50-on')
                n.require(np.array_equal(trace[:,ix['frame']],np.arange(len(transport)))
                    and np.array_equal(trace[:,ix['observation_samples']],np.arange(1,len(transport)+1)),'Trace source clock differs')
                a,z=plan['coverage']['start_frame'],plan['coverage']['stop_frame']
                cover={name:bool(np.all(trace[a:z,ix[name]]==1.)) for name in plan['coverage']['required_one']}
                safety={name:float(np.max(trace[:,ix[name]])) for name in plan['numerical_safety_zero']}
                report['coverage'][role]=dict(required_one=cover,safety_maxima=safety)
                n.require(all(cover.values()) and all(v==0. for v in safety.values()),'Hidden loss of active transformation or numerical safety')
                n.require(np.all(trace[:,ix['h50_stage_available']]==1.) and np.all(trace[:,ix['h51_clock_available']]==float(spec['enabled'])),
                          'Stage/clock availability label differs')
                births=(trace[:,ix['h48_new_valid']]==1.)&(trace[:,ix['h48_new_capture_sample']]==trace[:,ix['frame']])
                accepted=trace[:,ix['h50_stage_accepted']]==1.;tables=trace[:,ix['h50_capture_tables_available']]==1.
                n.require(np.any(births) and np.array_equal(births,accepted) and np.array_equal(births,tables),
                          'Every accepted capture must agree with generation birth and table-observation mask')
                check=dict(accepted_birth_count=int(np.count_nonzero(births)),birth_stage_and_tables_exact=True,enabled=bool(spec['enabled']))
                if spec['enabled']:
                    anchor=np.array_equal(trace[births,ix['h51_new_source_phase']],trace[births,ix['input_phase']])
                    check['all_accepted_birth_anchors_exact']=bool(anchor);n.require(anchor,'Source phase differs from global input_phase at an accepted capture birth')
                    check['valid_generation_phase_ranges']={}
                    for generation in ('new','old'):
                        valid=trace[:,ix['h48_'+generation+'_valid']]==1.;phase=trace[valid,ix['h51_'+generation+'_source_phase']]
                        okay=bool(np.isfinite(phase).all() and np.all(phase>=0.) and np.all(phase<1.))
                        check['valid_generation_phase_ranges'][generation]=dict(valid_frames=len(phase),minimum=float(np.min(phase)) if len(phase) else None,
                            maximum=float(np.max(phase)) if len(phase) else None,passed=okay)
                        n.require(okay,'Valid generation has nonfinite or out-of-range raw source phase')
                else:
                    n.require(all(np.isnan(trace[:,ix[name]]).all() for name in generator_clock_fields(plan)),
                              'Disabled raw source phases must be unavailable NaNs')
                    check['disabled_phases_unavailable']=True
                report['source_phase_checks'][role]=check
            report['exact_coverage_energy_and_birth_guards_passed']=True
            metrics=cap.load(cap.HELPERS['metrics'][0],'source51_original_fixed_metrics')
            observation_plan=copy.deepcopy(plan)
            observation_plan['appended_columns']=plan['common_columns'][196:]+plan['appended_columns']
            report['observations']=cap.observations(traces,indices,observation_plan,metrics)
            reference={(r['support'],c):r['components']['channels'][c]['magnitudes'][1]
                for r in report['observations']['steady'] if r['role']=='capture50-on' and r['stem']=='wet' for c in (0,1)}
            checks=[]
            for row in report['observations']['steady']:
                if row['stem']!='wet':continue
                for channel in (0,1):
                    value=row['components']['channels'][channel]['magnitudes'][1];baseline=reference[(row['support'],channel)]
                    error=abs(value-baseline)/baseline if baseline>0 else None
                    checks.append(dict(role=row['role'],support=row['support'],channel=channel,raw110_magnitude=value,
                        baseline110_magnitude=baseline,relative_error=error,passed=error is not None and error<=.001))
            report['steady_shift_functional_checks']=checks
            n.require(all(c['passed'] for c in checks),'Physical110 steady magnitude failed predeclared0.1percent guard')
            n.require(preflight(args.plan)[4]==plan_id,'Source51 plan/source changed before success')
            report.update(status='single_controlled_case_guards_and_observations_complete',interpretation_blocked=False)
    except BaseException as error:
        report.update(status='failure_retained_interpretation_blocked',error_type=type(error).__name__,error=str(error));raise
    finally:
        traces.clear();resource.setrlimit(resource.RLIMIT_CORE,old_core)
        report['owned_workspace_removed']=work is not None and not work.exists();write_json(out/'result.json',report)


def generator_clock_fields(plan):
    return [name for name in plan['appended_columns'] if name in ('h51_new_source_phase','h51_old_source_phase')]


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    p=sub.add_parser('prepare');p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('execute');p.add_argument('--plan',type=Path,required=True);p.add_argument('--reviewed-plan-sha',required=True);p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:raise ValueError('Use -I -B without -O')
    (prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':main()
