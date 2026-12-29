"""One controlled capture-representation experiment; no device or listening API.

prepare binds persistent frozen48 inputs and the isolated capture50 derivative.
execute requires root's exact plan hash and an external120-second whole-phase
bound. Generic audio/process/workspace/provenance and spectral metrics are DSP
Lab APIs; existing VoxShift helpers retain source generation and dependency
policy. This composition never imports old environment-dependent preflights.
"""
from pathlib import Path
from importlib import metadata as packages
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import resource
import shutil
import sys

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.signals import time_axis
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent
DROP=HERE.parent
REPO=DROP.parents[2]
OWN=REPO/'evidence/blocked-pitch/dropout42'
PLAN48=OWN/'handoff48-plan03/plan.json'
PLAN48_SHA='3bcf69f3a0bf2ea44ae678963ec59f778543b8785d9d97e43d2285861a925f37'
CAPTURE48=OWN/'handoff48-run01/script-sine-phase0-production-trace1-capture.json'
CAPTURE48_SHA='3647012e3659beb79ceb4f3af0c9c7f954bc893734099cf24c46d36f812f2407'
BASE_ENGINE_SHA='0955f56604c5afb5525164445c98a4d3773c6c900c8225e3f7d903613f197a1f'
BASE_PCM='c4ab65bd017c6e56990cd447b362ce5cf15dbe97f29e8d4f7151861c9c38aff8'
CONSUMER=DROP/'capture50-consumer01'
ENGINE_SHA='fd29e0e2abd4283fe6ced6727bb4b62427ac40b038197d71da45b4bc5f64c81f'
CONTRACT_SHA='3dddcd34f0a2adaa25dd8429314c6044386db1b71a90531c7a20f0df4b92f3bd'
SOURCE_PLAN_SHA='51cbcd5a728109c5708af5de57e20cc907f1b04c3c6998f60418b229a79aa12c'
OBSERVER=DROP/'capture50-observer01/observer50.cpp'
OBSERVER_SHA='6ce62fb2ed67805c51a7000a80885d174e596477fddba7623708e181fd62f4ea'
GENERATOR=OBSERVER.with_suffix('.py')
PIN='3160e600016fb92effabd4c3dd222598dac817c8'
MACRO='VOXSHIFT_TEST_CAPTURE_REPRESENTATION50'
HELPERS={
    'native':(DROP/'parabolic47-native01/native47.py','73427f4527e6b95f21a87543a2bc14e0532804645602c93f71d8d29e6a5f2c81'),
    'loading':(REPO/'research/blocked-pitch/worker41/loading41.py','a9c241b853b591db4a02d3a2f93ad432f93437ed911a79beb6750e3827c6f08c'),
    'bridge':(REPO/'research/blocked-pitch/worker41/heap_bridge41.py','f810338d5f09b8a0b3133e300c33b11f7d645ffbce8ad414ae9aa091acf1fd06'),
    'preserve':(REPO/'research/blocked-pitch/opt40/preserve40.py','ce94b7400727af844529229a38b05a043b4ba8fe8204cc79a79a9a732dd1bcf2'),
    'metrics':(DROP/'handoff48-observer01/metrics48.py','636bb69a9c26c5352cd1db7b121679c47f716625db400a4009fef6b10f11521d'),
}
ROLES=(dict(id='baseline48',project='baseline48',enabled=0,stage_available=0),
       dict(id='capture50-disabled',project='capture50',enabled=0,stage_available=1),
       dict(id='capture50-enabled',project='capture50',enabled=1,stage_available=1))
EVENTS=(('request_on',11025),('script_down',66167),('script_up',132323),('controller_off',220500))
STEADY=(('steady_pre',17640,61740),('steady_middle',79380,123480),('steady_post',149940,194040))
RADIUS=4410
SOURCE=Path('plugins/VoxShift/src')


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    return module


def bindings():
    if sha256(PLAN48)!=PLAN48_SHA or sha256(CAPTURE48)!=CAPTURE48_SHA:
        raise ValueError('Exact successful frozen48 plan/capture required')
    for path,digest in HELPERS.values():
        if sha256(path)!=digest:raise ValueError('Unchanged reusable VoxShift helper required: '+str(path))
    native=load(HELPERS['native'][0],'capture50_existing_native47')
    loading=load(HELPERS['loading'][0],'capture50_existing_binding_helpers')
    bridge=load(HELPERS['bridge'][0],'capture50_existing_dependency_policy')
    prior=json.loads(PLAN48.read_text());sidecar=json.loads(CAPTURE48.read_text())
    need=native.require
    need(sidecar['status']=='capture_complete' and sidecar['pcm_sha256']==BASE_PCM,
         'Retained baseline48 complete PCM must remain qualified')
    columns=sidecar['metadata']['trace_columns']
    need(len(columns)==len(set(columns))==196,'Exact original196 trace columns required')
    fixture=next(c for c in prior['forced_cases'] if c['id']=='script-sine-phase0')
    need(fixture['source_kind']=='finite-harmonic-witness' and fixture['equal_harmonics']==1
         and fixture['phase_cycles']==0. and fixture['arm_number']==3 and fixture['frames']==229320
         and fixture['transport_frames']==229376 and fixture['native_rate']==44100,'Only one original synthetic case allowed')
    base=prior['projects']['seam']
    need(loading.inventory(Path(base['sdk'])/SOURCE)==base['source_inventory']
         and base['source_inventory']['LowLatencyVoiceEngine.h']['sha256']==BASE_ENGINE_SHA
         and {p:loading.inventory(Path(base['sdk'])/p) for p in ('framework','scripts')}==base['support_inventory']
         and loading.inventory(prior['include'])==prior['header_inventory'],'Persistent frozen48 source/support/include closure differs')
    need(sha256(CONSUMER/'src/LowLatencyVoiceEngine.h')==ENGINE_SHA
         and sha256(CONSUMER/'src/AdaptiveVoiceTracker.h')==base['source_inventory']['AdaptiveVoiceTracker.h']['sha256']
         and sha256(CONSUMER/'CONTRACT.md')==CONTRACT_SHA and sha256(CONSUMER/'source-plan.json')==SOURCE_PLAN_SHA
         and sha256(OBSERVER)==OBSERVER_SHA,'Final capture50 consumer/observer sources differ')
    generator=load(GENERATOR,'capture50_readonly_observer_generator')
    need(generator.source(Path(prior['probe']['path']).read_text())==OBSERVER.read_text(),
         'Observer must be exact text derivative of frozen48')
    protected=(columns[:47]+columns[53:58]+['pitch_updates','dry_l','dry_r']+columns[91:103]
               +['h48_gain_coefficient','h48_voicing_coefficient']+columns[141:181])
    need(len(protected)==len(set(protected))==109,'Explicit tracker/global/gate/opportunity protection differs')
    tools=dict(toolchain=toolchain(),python=native.identity(sys.executable),
               versions={name:packages.version(name) for name in ('numpy','scipy')},
               direct_url=json.loads(packages.distribution('freqheads-dsp-lab').read_text('direct_url.json')))
    need(tools['toolchain']['source_commit']==PIN and tools['direct_url']['vcs_info']['commit_id']==PIN
         and tools['direct_url']['vcs_info']['requested_revision']==PIN
         and not tools['direct_url'].get('dir_info',{}).get('editable')
         and tools['versions']==dict(numpy='2.5.5',scipy='1.18.1'),'Use the published recovered3160 analysis interpreter')
    return native,loading,bridge,prior,sidecar,columns,fixture,base,generator,protected,tools


def prepare(args):
    n,b,bridge,old,sidecar,columns,fixture,base,generator,protected,tools=bindings()
    out=args.output.absolute();n.require(out.is_relative_to(OWN) and not out.exists(),'Fresh capture50 evidence child required')
    out.mkdir(parents=True)
    wanted=copy.deepcopy(base['source_inventory'])
    wanted['LowLatencyVoiceEngine.h']={key:n.identity(CONSUMER/'src/LowLatencyVoiceEngine.h')[key] for key in ('sha256','bytes')}
    helpers=[n.identity(path) for path,_ in HELPERS.values()]
    compiler=Path('/usr/bin/clang++')
    n.require(compiler.is_file() and Path('/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1').is_dir(),
              'Declared recovered AppleClang/libc++ routing required')
    plan=dict(schema='voxshift-capture50-single-case-plan-v1',status='source_prepared_not_compiled_or_run',
        recipe=n.identity(__file__),prior_plan=n.identity(PLAN48),prior_capture=n.identity(CAPTURE48),
        baseline_complete_PCM_sha256=BASE_PCM,base_project=base,include=old['include'],header_inventory=old['header_inventory'],
        candidate_source_inventory=wanted,consumer_header=n.identity(CONSUMER/'src/LowLatencyVoiceEngine.h'),
        consumer_contract=n.identity(CONSUMER/'CONTRACT.md'),consumer_source_plan=n.identity(CONSUMER/'source-plan.json'),
        observer=n.identity(OBSERVER),observer_generator=n.identity(GENERATOR),helpers=helpers,
        compiler=n.identity(compiler),compiler_system_include='/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
        recovered_compiler_policy='Original wrapper was lost; use the same system AppleClang and explicit libc++ routing from recovery50. Baseline fullPCM guard must pass; no assumption of unchanged tool path.',
        tools=tools,flags=old['flags'],shared_header_origin=old['base_shared_pin'],roles=list(ROLES),
        fixture=fixture,normalized_controls=sidecar['metadata']['normalized_controls'],common_columns=columns,
        appended_columns=generator.FIELDS,protected_columns=protected,
        permitted_to_change_columns=[c for c in columns if c not in protected],
        protection='Full tracker/raw/effectivepublication, smoothedHz/globalphases/filteredP/F/dry/gates and canonicalcaptureopportunity exact. Capturecommits/model/source/gain may legitimately change with coupled representation.',
        coverage=dict(start_frame=11025,stop_frame=220500,required_one=['render_eligible','render_active','model_valid','voiced_weight','h48_read_tables','h48_separate_reads_available']),
        numerical_safety_zero=['model_failures','filter_failures','future_read_attempts','stale_read_attempts'],
        fixed_events=[dict(id=name,edge_frame=edge,start_frame=edge-RADIUS,stop_frame=edge+RADIUS) for name,edge in EVENTS],
        steady_supports=[dict(id=name,start_frame=start,stop_frame=stop) for name,start,stop in STEADY],
        steady_functional_guard=dict(stem='wet',frequency_hz=110.,relative_magnitude_limit=.001,both_channels=True,
            reference='same-run baseline48 raw complex magnitude on each fixed1s support',
            meaning='Metric-only intended-shift coverage guard; no phase/gain fitting, sonic or release acceptance'),
        retained_rows='All acceptedcaptures within fixed200ms event supports or eachrole/channel firstglobalwetpeak +/-4410context; capture/peak +/-1frames plus exactrequestedges. Full-prefix failedattempts +/-1 also retained. Identical source frames for all roles; selected contexts not earliest-cause proof.',
        actual_attempt_policy='For instrumented disabled/enabled roles retain full-transport attempt/accept/fallback counts and sample lists, plus every failedattempt stage/context row. Original0955 labels this observation unavailable, not zero. No capturecommit/opportunity equivalence is assumed.',
        stage_observation='Postcommit stored source/target extrema (both generations/channels) before interpolation compared with actualcachedmodelreads and gain at sameframe. No extraFFT/reader call. No claim of pretentative oldtable extrema.',
        spectral_policy='Raw55/110/220 complex rectangular projections; finiteevent Gram/leakage retained, no stationary55 inference or additivefamily powers. Threeexisting1s steady supports also retain100msRMS.',
        execution=dict(outer_timeout_seconds=120,child_timeout_seconds=30,core_soft_limit=0,serial=True,
            external_guidance=False,analysis_only=False,phase_flags=False,no_callback_CPU_timing=True),
        no_music_reference_privateaudio_or_key_access=True,no_device_action=True,no_default_or_pin_change=True,
        audio_or_dense_trace_retained=False,quality_promotion=False)
    n.require(len(plan['flags'])==32 and '-DVOXSHIFT_RESEARCH_CERTIFIED_PERIODIC=0' in plan['flags']
              and '-DVOXSHIFT_RESEARCH_SETTLED_GENERATION_READS=0' in plan['flags'],'Explicit original ordinary-table flags required')
    shutil.copyfile(__file__,out/'capture50.used.py');write_json(out/'plan.json',plan)
    print(json.dumps(dict(status=plan['status'],plan=n.identity(out/'plan.json'))))


def preflight(path):
    n,b,bridge,old,sidecar,columns,fixture,base,generator,protected,tools=bindings()
    record=n.identity(path);plan=json.loads(Path(path).read_text())
    n.require(plan['schema']=='voxshift-capture50-single-case-plan-v1' and plan['recipe']==n.identity(__file__)
              and plan['tools']==tools and plan['fixture']==fixture and plan['common_columns']==columns
              and plan['protected_columns']==protected and plan['roles']==list(ROLES)
              and plan['flags']==old['flags'] and plan['base_project']==base
              and plan['appended_columns']==generator.FIELDS,'Exact source-reviewed one-case capture50 plan required')
    for key in ('prior_plan','prior_capture','consumer_header','consumer_contract','consumer_source_plan','observer','observer_generator','compiler'):
        n.require(n.identity(plan[key]['path'])==plan[key],'Bound capture50 source/tool changed: '+key)
    for helper in plan['helpers']:n.require(n.identity(helper['path'])==helper,'Bound existing helper changed')
    return n,b,bridge,record,plan


def trace_hash(data,indices):
    return hashlib.sha256(np.ascontiguousarray(data[:,indices],dtype='=f8').tobytes()).hexdigest()


def finite(value):
    value=float(value);return value if math.isfinite(value) else None


def observations(data,indices,plan,metrics):
    frames=plan['fixture']['frames'];peaks=[];supports=[];attempts={};failed_original=set()
    for role,trace in data.items():
        index=indices[role]
        if not np.any(trace[:,index['h50_stage_available']]==1.):
            attempts[role]=dict(available=False,meaning='Original0955 has no actual-attempt seam; unavailable is not zero')
        else:
            attempted=trace[:,index['h50_stage_attempted']]==1.
            accepted=trace[:,index['h50_stage_accepted']]==1.
            fallback=trace[:,index['h50_stage_legacy_fallback']]==1.
            if np.any(accepted&~attempted):raise ValueError('Accepted stage lacks same-frame attempted marker')
            failed=np.flatnonzero(attempted&~accepted)
            failed_original.update(int(k) for k in failed if k<frames)
            fields=['frame','render_eligible','pitch_voiced','model_valid','canonical_capture_due',
                    'canonical_capture_serial','h48_actual_hz','h48_effective_hz','h48_new_valid',
                    'h48_new_id','h48_new_N','h48_new_period','h48_new_capture_sample',
                    'model_failures','filter_failures']+[n for n in plan['appended_columns'] if n.startswith('h50_stage_')]
            attempts[role]=dict(available=True,scope_frames=len(trace),attempted=int(np.count_nonzero(attempted)),
                accepted=int(np.count_nonzero(accepted)),failed=len(failed),
                legacy_fallback_at_attempt=int(np.count_nonzero(fallback&attempted)),
                used_confirmed_at_attempt=int(np.count_nonzero((trace[:,index['h50_stage_used_confirmed']]==1.)&attempted)),
                canonical_due_at_attempt=int(np.count_nonzero((trace[:,index['canonical_capture_due']]==1.)&attempted)),
                attempt_sample_frames=[int(k) for k in np.flatnonzero(attempted)],
                accepted_sample_frames=[int(k) for k in np.flatnonzero(accepted)],
                failed_rows=[{name:finite(trace[int(k),index[name]]) for name in fields} for k in failed])
        for channel in ('l','r'):
            values=np.abs(trace[:frames,index['wet_'+channel]])
            peak=float(np.max(values));ties=np.flatnonzero(values==peak);frame=int(ties[0])
            start,stop=max(0,frame-RADIUS),min(frames,frame+RADIUS)
            peaks.append(dict(role=role,channel=channel,frame=frame,absolute_peak=peak,exact_tie_count=len(ties)))
            supports.append((start,stop))
    supports += [(e['start_frame'],e['stop_frame']) for e in plan['fixed_events']]
    mask=np.zeros(frames,dtype=bool)
    for start,stop in supports:mask[start:stop]=True
    capture=np.zeros(frames,dtype=bool)
    for role,trace in data.items():
        capture |= trace[:frames,indices[role]['h50_capture_tables_available']]==1.
    centers=np.flatnonzero(mask&capture)
    selected=set(edge for _,edge in EVENTS)
    for center in [*centers,*[p['frame'] for p in peaks],*failed_original]:
        selected.update(k for k in (int(center)-1,int(center),int(center)+1) if 0<=k<frames)
    rows=[]
    for frame in sorted(selected):
        rows.append(dict(frame=frame,in_declared_context=bool(mask[frame]),any_role_accepted_capture=bool(capture[frame]),
            roles={role:{name:finite(trace[frame,index]) for name,index in indices[role].items()}
                   for role,trace in data.items()}))
    phase=55.*time_axis(44100,frames);bases={};events=[];steady=[]
    for role,trace in data.items():
        index=indices[role]
        for stem in ('dry','periodic','innovation','wet','output'):
            audio=np.column_stack((trace[:frames,index[stem+'_l']],trace[:frames,index[stem+'_r']]))
            if not np.isfinite(audio).all():raise ValueError('Nonfinite observed audio stem: '+role+'/'+stem)
            for event in plan['fixed_events']:
                a,z=event['start_frame'],event['stop_frame']
                events.append(dict(role=role,stem=stem,event=event['id'],
                    peak_per_channel=[float(np.max(np.abs(audio[a:z,c]))) for c in (0,1)],
                    rms_per_channel=[metrics.rms(audio[a:z,c],dtype=np.float64) for c in (0,1)],
                    components=metrics._projection(audio,phase,a,z,(1,2,4),'event-'+event['id'],bases)))
            for support in plan['steady_supports']:
                a,z=support['start_frame'],support['stop_frame']
                levels=[dict(start_frame=k,stop_frame=k+4410,
                             rms_per_channel=[metrics.rms(audio[k:k+4410,c],dtype=np.float64) for c in (0,1)])
                        for k in range(a,z,4410)]
                steady.append(dict(role=role,stem=stem,support=support['id'],rms100ms=levels,
                    components=metrics._projection(audio,phase,a,z,(1,2,4),'steady-'+support['id'],bases)))
    return dict(peaks=peaks,actual_attempts=attempts,selected_capture_centers=[int(x) for x in centers],same_frame_rows=rows,
                events=events,steady=steady,bases=bases,
                interpretation='Selected descriptive contexts and fixed raw projections; no temporal/gain/phase fit, earliest-cause or sonic verdict.')


def execute(args):
    n,b,bridge,plan_id,plan=preflight(args.plan)
    n.require(plan_id['sha256']==args.reviewed_plan_sha,'Root must review this exact capture50 plan')
    out=args.output.absolute();n.require(out.is_relative_to(OWN) and not out.exists(),'Fresh capture50 result directory required')
    out.mkdir(parents=True)
    report=dict(schema='voxshift-capture50-single-case-result-v1',status='started',plan=plan_id,builds=[],captures=[],
                interpretation_blocked=True,audio_retained=False,dense_trace_retained=False,device_action=False,timing_scored=False,quality_promotion=False)
    old_core=resource.getrlimit(resource.RLIMIT_CORE);work=None;traces={}
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,old_core[1]))
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(plan['include'],include)
            projects={}
            for name in ('baseline48','capture50'):
                sdk=work/name;shutil.copytree(plan['base_project']['sdk'],sdk)
                if name=='capture50':shutil.copyfile(plan['consumer_header']['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h')
                expected=plan['base_project']['source_inventory'] if name=='baseline48' else plan['candidate_source_inventory']
                n.require(b.inventory(sdk/SOURCE)==expected and {p:b.inventory(sdk/p) for p in ('framework','scripts')}==plan['base_project']['support_inventory'],'Actual isolated source/support differs')
                projects[name]=sdk
            probe=work/'observer50.cpp';shutil.copyfile(plan['observer']['path'],probe)
            binaries={}
            for spec in plan['roles']:
                source_inventory=plan['base_project']['source_inventory'] if spec['project']=='baseline48' else plan['candidate_source_inventory']
                role=bridge.Role(spec['id'],projects[spec['project']],include,plan['shared_header_origin'],tuple(plan['flags']),source_inventory,plan['header_inventory'],plan['base_project']['support_inventory'])
                for traced in (0,1):
                    name=spec['id']+'-trace'+str(traced);binary=work/name;dep=out/(name+'.d')
                    command=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*plan['flags'],
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_TEST_APPLIED_PITCH48=1','-D'+MACRO+'='+str(spec['enabled']),
                        '-DVOXSHIFT_DROPOUT42_TRACE='+str(traced),'-isystem',plan['compiler_system_include'],
                        '-I'+str(role.sdk/SOURCE),'-I'+str(role.sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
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
                    expected_columns=plan['common_columns']+plan['appended_columns']
                    n.require(pcm.shape==transport.shape and meta['rate']==44100 and meta['block']==128 and meta['frames']==len(transport)
                        and meta['latency_samples']==0 and meta['timed'] is False and meta['handoff48_arm']==3 and meta['handoff48_compile_enabled']==1
                        and meta['capture_representation50_compile_enabled']==spec['enabled'] and meta['capture_stage50_available']==spec['stage_available']
                        and meta['trace_columns']==expected_columns and len(expected_columns)==len(set(expected_columns))
                        and np.asarray(meta['normalized_controls'],dtype='<f4').tobytes()==np.asarray(plan['normalized_controls'],dtype='<f4').tobytes(),
                        'Exact capture50 role/controls/transport schema differs')
                    fp=meta['fp_environment'];n.require(fp['caller_controls_preserved'] and fp['callback_controls_stable'],'FP lifecycle contract failed')
                    pair[traced]=digest
                    if not spec['enabled']:n.require(digest==BASE_PCM,'Baseline or disabled capture50 differs from retained48 fullPCM')
                    if traced:
                        n.require(pair[0]==pair[1] and trace_path.stat().st_size==len(transport)*len(expected_columns)*8,'TRACE0/1 PCM or full trace dimensions differ')
                        traces[spec['id']]=np.memmap(trace_path,dtype='=f8',mode='r',shape=(len(transport),len(expected_columns)))
                        metadata_by_role[spec['id']]=meta
                    row['status']='capture_complete';del pcm;write_json(out/'result.json',report)
            index={role:{name:i for i,name in enumerate(meta['trace_columns'])} for role,meta in metadata_by_role.items()}
            base=traces['baseline48'];bi=index['baseline48'];protected=trace_hash(base,[bi[name] for name in plan['protected_columns']]);common=trace_hash(base,list(range(196)))
            report['protected_full_trace_sha256']={};report['common196_full_trace_sha256']={};report['coverage']={}
            for spec in plan['roles']:
                role=spec['id'];trace=traces[role];ix=index[role]
                p=trace_hash(trace,[ix[name] for name in plan['protected_columns']]);c=trace_hash(trace,list(range(196)))
                report['protected_full_trace_sha256'][role]=p;report['common196_full_trace_sha256'][role]=c
                n.require(p==protected,'A protected tracker/global/gate/canonical opportunity field changed')
                if not spec['enabled']:n.require(c==common,'Disabled candidate common196 fields differ from baseline')
                n.require(np.array_equal(trace[:,ix['frame']],np.arange(len(transport))) and np.array_equal(trace[:,ix['observation_samples']],np.arange(1,len(transport)+1)),'Trace source clock differs')
                a,z=plan['coverage']['start_frame'],plan['coverage']['stop_frame']
                cover={name:bool(np.all(trace[a:z,ix[name]]==1.)) for name in plan['coverage']['required_one']}
                safety={name:float(np.max(trace[:,ix[name]])) for name in plan['numerical_safety_zero']}
                report['coverage'][role]=dict(required_one=cover,safety_maxima=safety)
                n.require(all(cover.values()) and all(v==0. for v in safety.values()),'Hidden loss of active transformation or numerical safety')
                n.require(np.all(trace[:,ix['h50_stage_available']]==float(spec['stage_available'])),'Capture stage availability label differs')
            report['exact_and_coverage_guards_passed']=True
            metrics=load(HELPERS['metrics'][0],'capture50_original_fixed_metrics')
            report['observations']=observations(traces,index,plan,metrics)
            reference={(r['support'],c):r['components']['channels'][c]['magnitudes'][1]
                       for r in report['observations']['steady'] if r['role']=='baseline48' and r['stem']=='wet' for c in (0,1)}
            checks=[]
            for row in report['observations']['steady']:
                if row['stem']!='wet':continue
                for channel in (0,1):
                    value=row['components']['channels'][channel]['magnitudes'][1];baseline=reference[(row['support'],channel)]
                    error=abs(value-baseline)/baseline if baseline>0 else None
                    checks.append(dict(role=row['role'],support=row['support'],channel=channel,raw110_magnitude=value,
                                       baseline110_magnitude=baseline,relative_error=error,passed=error is not None and error<=.001))
            report['steady_shift_functional_checks']=checks
            n.require(all(c['passed'] for c in checks),'Physical110 steady magnitude failed predeclared0.1percent functional guard')
            n.require(preflight(args.plan)[3]==plan_id,'Capture50 plan/source changed before success')
            report.update(status='single_controlled_case_guards_and_observations_complete',interpretation_blocked=False)
    except BaseException as error:
        report.update(status='failure_retained_interpretation_blocked',error_type=type(error).__name__,error=str(error));raise
    finally:
        traces.clear();resource.setrlimit(resource.RLIMIT_CORE,old_core)
        report['owned_workspace_removed']=work is not None and not work.exists();write_json(out/'result.json',report)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    p=sub.add_parser('prepare');p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('execute');p.add_argument('--plan',type=Path,required=True);p.add_argument('--reviewed-plan-sha',required=True);p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:raise ValueError('Use -I -B without -O')
    (prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':main()
