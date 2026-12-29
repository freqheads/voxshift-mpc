"""Source-first controlled renderer diagnosis; prepare never generates audio.

Existing native47 composition, SDK-anchored controls, shared process transport,
workspace and metrics remain authoritative. No private listening inputs/key,
device, generic reader change or exact-carrier secondary intervention.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import importlib.util
import json
import os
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
NATIVE=DROP/'parabolic47-native01/native47.py'
NATIVE_SHA='73427f4527e6b95f21a87543a2bc14e0532804645602c93f71d8d29e6a5f2c81'
NATIVE_PLAN=OWN/'parabolic47-native-plan04/plan.json'
NATIVE_PLAN_SHA='da6989da3d8838d52ae34bcfe52a9d0b0a296abfdbb6590658ffb16e3c1cdd86'
RETAINED=OWN/'parabolic47-native-run01/result.json'
RETAINED_SHA='9a71a56c2123e1b36a501367500fce51af3b535c63f6a1cc2ea57b37ff74da0a'
CONSUMER=DROP/'handoff48-consumer01'
ENGINE_SHA='0955f56604c5afb5525164445c98a4d3773c6c900c8225e3f7d903613f197a1f'
RATE=44100
START=11025
BODY=220500
FRAMES=229320
EDGES=(66167,132323)
MACRO='VOXSHIFT_TEST_APPLIED_PITCH48'
ARMS=(('always220',1),('always110',2),('script',3))
ROLE_SPECS=(('original',0,'original'),('seam-disabled',0,'seam'),('seam-enabled',1,'seam'))
SETTINGS=dict(id='installed110',minimum_render_pitch_hz=110.,model_gain_seconds=.00035)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module


def bindings():
    if sha256(NATIVE)!=NATIVE_SHA or sha256(NATIVE_PLAN)!=NATIVE_PLAN_SHA or sha256(RETAINED)!=RETAINED_SHA:
        raise ValueError('Exact source/native04/completed run01 scalar inputs required')
    n=load(NATIVE,'handoff48_unchanged_native47_composition')
    g,first,bridge=n.helpers()
    plan=json.loads(NATIVE_PLAN.read_text())
    result=json.loads(RETAINED.read_text())
    for helper in plan['helpers']:
        g.old.require(n.identity(helper['path'])==helper,'Frozen native transitive helper changed')
    selected=next(role for role in plan['roles'] if role['id']=='refined-global')
    g.old.require(g.old.inventory(Path(selected['sdk'])/n.SOURCE)==selected['source_inventory'] and
        g.old.inventory(plan['selected_include'])==plan['header_inventory'] and len(plan['flags'])==32,
        'Exact refined47 source16/header65/flags32 closure required')
    g.old.require(sha256(CONSUMER/'src/LowLatencyVoiceEngine.h')==ENGINE_SHA and
        sha256(CONSUMER/'src/AdaptiveVoiceTracker.h')==n.TRACKER_SHA,'Frozen primary-A seam source changed')
    return n,g,bridge,plan,result,selected


def masks():
    return [dict(id=name,start_frame=start,stop_frame=stop,kind=kind) for name,start,stop,kind in (
        ('whole_original',0,FRAMES,'all'),('body',0,BODY,'all'),
        ('natural_warmup',0,START,'descriptive_startup'),('startup',0,17640,'descriptive_startup'),
        ('request_on_event',START-4410,START+4410,'descriptive_event'),
        ('steady_pre',17640,61740,'coherent_steady_1s'),
        ('script_down_event',EDGES[0]-4410,EDGES[0]+4410,'descriptive_event'),
        ('steady_middle',79380,123480,'coherent_steady_1s'),
        ('script_up_event',EDGES[1]-4410,EDGES[1]+4410,'descriptive_event'),
        ('steady_post',149940,194040,'coherent_steady_1s'),
        ('controller_off_release_event',BODY-4410,BODY+4410,'descriptive_controller_off'),
        ('zero_input_after_controller_off',BODY,FRAMES,'descriptive_controller_off_tail'))]


def cases(controls):
    values=[]
    for arm,number in ARMS:
        for family,harmonics in (('sine',1),('H20',20)):
            for phase in (0.,.25):
                values.append(dict(id=arm+'-'+family+'-phase'+('0' if phase==0. else '025'),
                    source_kind='finite-harmonic-witness',source_family=family,native_rate=RATE,
                    fundamental_hz_metrics_only=220.,physical_output_hz_metrics_only=110.,equal_harmonics=harmonics,
                    phase_cycles=phase,body_frames=BODY,tail_frames=FRAMES-BODY,frames=FRAMES,
                    padding_frames=(-FRAMES)%128,transport_frames=FRAMES+(-FRAMES)%128,
                    controls=controls,arm=arm,arm_number=number,request_on_frame=START,
                    script_event_frames=list(EDGES),controller_off_frame=BODY,masks=masks()))
    return values


def prepare(args):
    n,g,bridge,original,retained,selected=bindings()
    old=g.old
    observer=load(HERE/'observer48.py','handoff48_observer_source_only')
    expected=observer.source(Path(original['probes']['direct']['path']).read_text())
    old.require((HERE/'observer48.cpp').read_text()==expected and observer.START==START and
        observer.BODY==BODY and (observer.EDGE1,observer.EDGE2)==EDGES,'Observer derivative/timing differs')
    old.require((HERE/'metrics48.py').is_file(),'Source-only metrics module must be concrete before freezing plan')
    out=old.output(args.output)
    freeze=out/'freeze'
    freeze.mkdir()
    include=freeze/'include'
    shutil.copytree(original['selected_include'],include)
    projects={}
    for name in ('original','seam'):
        sdk=freeze/name
        shutil.copytree(selected['sdk'],sdk)
        if name=='seam':
            shutil.copyfile(CONSUMER/'src/LowLatencyVoiceEngine.h',sdk/n.SOURCE/'LowLatencyVoiceEngine.h')
        inventory=old.inventory(sdk/n.SOURCE)
        wanted=copy.deepcopy(selected['source_inventory'])
        if name=='seam':
            wanted['LowLatencyVoiceEngine.h']={k:n.identity(CONSUMER/'src/LowLatencyVoiceEngine.h')[k] for k in ('sha256','bytes')}
        old.require(inventory==wanted and {part:old.inventory(sdk/part) for part in ('framework','scripts')}==selected['support_inventory'],
            'Controlled source differs beyond exactly the test-only engine header')
        projects[name]=dict(sdk=str(sdk),source_inventory=inventory,support_inventory=selected['support_inventory'])
    probe=freeze/'observer48.cpp'
    shutil.copyfile(HERE/'observer48.cpp',probe)
    metric=freeze/'metrics48.py'
    shutil.copyfile(HERE/'metrics48.py',metric)
    controls=[]
    source_fixtures={case['id']:case for case in original['fixtures']}
    for name in ('steady220','identity-am220'):
        prior=next(case for case in retained['cases'] if case['id']==name)
        role=next(row for row in prior['roles'] if row['role']=='refined-global')
        old.require(prior['status']=='complete' and role['actual_sdk_pcm_exact'] and role['trace_pcm_exact'],
            'Known actual SDK guard control incomplete')
        controls.append(dict(source_fixtures[name],production_actual_SDK_pcm_sha256=role['output_sha256'],
                             accepted_normalized_controls=role['metadata']['normalized_controls']))
    plan=dict(schema='voxshift-handoff48-controlled-source-plan-v1',status='source_only_not_compiled_or_run',
        recipe=n.identity(__file__),native_recipe=n.identity(NATIVE),native_plan=n.identity(NATIVE_PLAN),retained_native=n.identity(RETAINED),
        consumer_plan=n.identity(CONSUMER/'source-plan.json'),consumer_contract=n.identity(CONSUMER/'CONTRACT.md'),
        consumer_header=n.identity(CONSUMER/'src/LowLatencyVoiceEngine.h'),observer_generator=n.identity(HERE/'observer48.py'),
        observer_source=n.identity(HERE/'observer48.cpp'),probe=n.identity(probe),metrics_source=n.identity(HERE/'metrics48.py'),metrics=n.identity(metric),
        tools=old.tools(),bridge=n.identity(bridge.__file__),compiler=original['compiler'],
        projects=projects,include=str(include),header_inventory=original['header_inventory'],base_shared_pin=original['base_shared_pin'],
        flags=original['flags'],role_specs=[dict(id=name,macro=macro,project=project) for name,macro,project in ROLE_SPECS],
        FP_modes=['production','off'],controls=controls,forced_cases=cases(original['controls']),settings=SETTINGS,
        sample_rate=RATE,block=128,native47_original_columns='All unchanged original native47 columns remain; only99 read-only diagnostic columns append.',
        extra_fields=[name for name,_ in observer.FIELDS],
        intervention='PrimaryA only: effective synthetic target before original2ms smoothing. Natural local analysis/publication untouched; no exact-carrierB.',
        controller=dict(natural_warmup_off_frames=START,request_on=START,script_frames=list(EDGES),controller_off=BODY,
            body_frames=BODY,zero_tail_frames=FRAMES-BODY,targets=[220.,110.,220.],confidence=.99,
            semantics='Request acceptance, natural publication, actual smoothed Hz, and per-generation period are separate recorded clocks/states. Request rewritten with actual clock/epoch/rate before every tick.'),
        physical_objective='Known220 input intends physical110 output with DeepHouse-12. A2T110 basis contains H2;55 is an observed potential transient/subharmonic, never declared the physical target.',
        qualification=dict(production='Original direct, new macro0 and new macro1/request-off: TRACE0=TRACE1 and two independent own replays exactly equal retained actualSDK steady220+identity fullPCM hashes.',
            alternate='Same original/macro0/macro1off TRACE/own-replay exact within alternate FP. CrossFP differences retained. No alternate actualSDK comparison claim.',
            forced='Only after all off gates pass. Each forced case TRACE0=TRACE1. All natural local-analysis columns remain bit-identical across the three arms for a fixed wave/phase/FP.',
            interpretation_blocked_on_any_guard_failure=True),
        metric_policy=dict(RMS_frames=4410,coherent_three_frequency_frames=8820,steady_1s_frames=44100,
            basis_hz=[55.,110.,220.],strict_no_fit=True,sourceF0_never_supplied_to_real_tracker=True,
            masks=masks(),residual='Explicit fixed-basis residual; omitted H20 harmonics and other content remain; no power-additivity claim.',
            event_scope='Descriptive nonstationary supports with Gram/leakage, no steady-state or trueF0 inference.',
            AM='Metric-only null and7Hz10percent AM positive control via maintained signal/metric functions; no renderer AM case.',
            AM_fixed_bins_hz=[213,220,227],
            AM_expected_complex=dict(null=[[0.,0.],[0.,-.1],[0.,0.]],
                                     positive=[[.005,0.],[0.,-.1],[-.005,0.]]),
            AM_absolute_complex_error_limit=1.e-7,AM_expected_Float32_projection_rounding_bound=1.4e-8,
            AM_scope='Synthetic metric qualification only. Exact mathematical phase/magnitude expectations before Float32 narrowing; raw measured complex deviations retained, no fitted phase or sonic tolerance.'),
        actual_read_policy='Existing local old/new source/target and mixed in/out values latched by seam; require readTables/separateReadsAvailable/genvalid. No reader call or shared API change.',
        execution=dict(root_exact_review_required=True,coordinator_outer_timeout_seconds=240,explicit_child_timeout_seconds=60,
            core_soft_limit=0,serial=True,no_callback_CPU_timing=True),
        private_listening_audio_or_answer_key_opened=False,natural_audio_or_reference_rows_opened=False,
        audio_or_dense_trace_retained=False,device_action=False,quality_promotion=False)
    shutil.copyfile(__file__,out/'handoff48.used.py')
    write_json(out/'plan.json',plan)
    print(json.dumps(dict(status=plan['status'],plan=n.identity(out/'plan.json'))))


def preflight(path):
    n,g,bridge,original,retained,selected=bindings()
    plan_id,plan=g.old.read_bound(path)
    g.old.require(plan['schema']=='voxshift-handoff48-controlled-source-plan-v1' and n.identity(__file__)==plan['recipe'] and
        plan['forced_cases']==cases(original['controls']) and len(plan['forced_cases'])==12 and plan['tools']==g.old.tools(),
        'Exact controlled48 source plan required')
    for key in ('native_recipe','native_plan','retained_native','consumer_plan','consumer_contract','consumer_header',
                'observer_generator','observer_source','probe','metrics_source','metrics','bridge','compiler'):
        g.old.require(n.identity(plan[key]['path'])==plan[key],'Bound controlled48 source changed: '+key)
    g.old.require(g.old.inventory(plan['include'])==plan['header_inventory'] and plan['flags']==original['flags'],
        'Shared65/production32flag policy changed')
    for project in plan['projects'].values():
        g.old.require(g.old.inventory(Path(project['sdk'])/n.SOURCE)==project['source_inventory'] and
            {part:g.old.inventory(Path(project['sdk'])/part) for part in ('framework','scripts')}==project['support_inventory'],
            'Controlled frozen source/support closure changed')
    return plan_id,plan,n,g,bridge


def trace_hash(data,columns):
    return hashlib.sha256(np.ascontiguousarray(data[:,columns],dtype='=f8').tobytes()).hexdigest()


def event_clocks(data,index,case):
    """Exact observation clocks, without equating acceptance and convergence."""
    frames=np.arange(len(data))
    def field(name):
        return data[:,index['h48_'+name]]
    hz=field('actual_hz')
    changed=np.r_[False,hz[1:]!=hz[:-1]]
    edges=[('request_on',START)]
    if case['arm']=='script':
        edges += [('script_down',EDGES[0]),('script_up',EDGES[1])]
    edges += [('controller_off',BODY)]
    values=[]
    for position,(name,edge) in enumerate(edges):
        stop=edges[position+1][1] if position+1<len(edges) else len(data)
        support=(frames>=edge)&(frames<stop)
        def first(mask):
            found=np.flatnonzero(support&mask)
            return int(found[0]) if len(found) else None
        accepted=first((field('view_status')==1.)&(field('view_synthetic')==1.)) if name!='controller_off' else None
        effective=first((field('effective_hz')==field('view_target_hz'))&(field('view_synthetic')==1.)) if name!='controller_off' else None
        publication=first((field('view_last_publication')==frames)&(field('view_has_publication')==1.)&
            (field('effective_updated')==1.)&(field('view_synthetic')==1.)) if name!='controller_off' else None
        natural=first((field('arbitrated_updated')==1.)&(field('view_requested')==0.)) if name=='controller_off' else None
        carrier=first(changed)
        capture=first((field('new_capture_sample')==frames)&(field('new_valid')==1.))
        table_N=data[:,index['phase_table_size']]
        N_change=first(np.r_[False,table_N[1:]!=table_N[:-1]])
        values.append(dict(id=name,request_edge_frame=edge,search_stop_frame=stop,
            first_accepted_request_frame=accepted,first_synthetic_publication_frame=publication,
            first_effective_target_frame=effective,
            synthetic_publication_delay_frames=publication-edge if publication is not None else None,
            first_natural_publication_after_controller_off=natural,
            first_observed_carrier_change_frame=carrier,
            first_generation_capture_frame=capture,first_observed_N_change_frame=N_change,
            carrier_before_edge_hz=float(hz[edge-1]),carrier_at_edge_hz=float(hz[edge]),
            carrier_at_first_change_hz=float(hz[carrier]) if carrier is not None else None,
            limit='Observed carrier change is not convergence or proof of cause; same-target requests may cause no change.'))
    return values


def execute(args):
    plan_id,plan,n,g,bridge=preflight(args.plan)
    old=g.old
    old.require(plan_id['sha256']==args.reviewed_plan_sha,'Root must review this exact controlled48 plan')
    out=old.output(args.output)
    report=dict(schema='voxshift-handoff48-controlled-result-v1',status='started',plan=plan_id,
        builds=[],off_controls=[],forced_cases=[],audio_retained=False,dense_trace_retained=False,
        device_action=False,timing_scored=False,interpretation_blocked=True)
    previous_core=resource.getrlimit(resource.RLIMIT_CORE)
    work=None
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,previous_core[1]))
        with audio_workspace() as work:
            report['owned_workspace']=str(work)
            include=work/'include'
            shutil.copytree(plan['include'],include)
            projects={}
            for name,project in plan['projects'].items():
                sdk=work/name
                shutil.copytree(project['sdk'],sdk)
                projects[name]=sdk
            probe=work/'observer48.cpp'
            shutil.copyfile(plan['probe']['path'],probe)
            metrics=load(Path(plan['metrics']['path']),'handoff48_reviewed_metrics')
            binaries={}
            for fp in plan['FP_modes']:
                for spec in plan['role_specs']:
                    project=plan['projects'][spec['project']]
                    role=bridge.Role(spec['id'],projects[spec['project']],include,plan['base_shared_pin'],tuple(plan['flags']),
                        project['source_inventory'],plan['header_inventory'],project['support_inventory'])
                    for traced in (0,1):
                        name=fp+'-'+spec['id']+'-trace'+str(traced)
                        binary=work/name
                        dep=out/(name+'.d')
                        argv=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*plan['flags'],
                            *([] if fp=='production' else ['-ffp-contract=off']),'-DVOXSHIFT_REALTIME_TEST_ACCESS=1',
                            '-D'+MACRO+'='+str(spec['macro']),'-D'+old.TRACE_MACRO+'='+str(traced),
                            '-I'+str(role.sdk/n.SOURCE),'-I'+str(role.sdk/'framework'),'-I'+str(include),
                            '-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                        row=dict(id=name,FP=fp,role=spec['id'],trace=bool(traced),argv=argv,status='compile_started')
                        report['builds'].append(row)
                        write_json(out/'result.json',report)
                        child=run_case(argv,capture_output=True,text=True,timeout=60)
                        row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
                        child.check_returncode()
                        row.update(status='compiled',executable=n.identity(binary),
                            dependencies=bridge.prove_dependencies(dep,role,extra_sources={probe:sha256(probe)}))
                        binaries[(fp,spec['id'],traced)]=binary

            def capture(source,fixture,fp,role,arm,traced,label,scratch):
                meta_path=scratch/(label+'.json')
                trace=scratch/(label+'.f64')
                normalized=fixture['accepted_normalized_controls']
                argv=[str(binaries[(fp,role,traced)]),'44100','128',str(trace) if traced else '-',str(meta_path),
                    *[format(float(np.float32(v)),'.9g') for v in normalized],'110','.00035',str(arm)]
                row=dict(label=label,argv=argv,status='capture_started',stderr_inherited_shared_API=True)
                write_json(out/(label+'-capture.json'),row)
                try:
                    pcm=render_float32(argv,source,timeout=60)
                    meta=json.loads(meta_path.read_text())
                    row.update(metadata=meta,pcm_sha256=old.decoded_hash(pcm))
                    g.splice.validate_engine(meta,traced,SETTINGS,normalized,len(source))
                    old.require(len(set(meta['trace_columns']))==meta['trace_column_count'] and
                        (not traced or trace.stat().st_size==len(source)*meta['trace_column_count']*8),
                        'Complete detached controlled trace dimensions differ')
                    old.require(meta['handoff48_arm']==arm and meta['handoff48_compile_enabled']==int(role=='seam-enabled'),
                        'Controller compile/runtime arm metadata differs')
                    old.require(pcm.shape==source.shape,'Complete controlled transport differs')
                    row['status']='capture_complete'
                    return pcm,meta,trace,row
                except BaseException as error:
                    row.update(status='failure_retained',error_type=type(error).__name__,error=str(error))
                    if meta_path.exists() and 'metadata' not in row:
                        row['metadata_text']=meta_path.read_text(errors='replace')[:16384]
                    raise
                finally:
                    write_json(out/(label+'-capture.json'),row)

            # Off controls finish across BOTH FP modes before any forced case.
            control_pcm={}
            for fixture in plan['controls']:
                preflight_id=preflight(args.plan)[0]
                old.require(preflight_id==plan_id,'Reviewed source plan changed before off controls')
                source=n.source_audio(fixture,g)
                transport=np.pad(source,((0,fixture['padding_frames']),(0,0)))
                for fp in plan['FP_modes']:
                    expected=None
                    expected_legacy=None
                    for spec in plan['role_specs']:
                        for replay in (1,2):
                            pair={}
                            with audio_workspace() as scratch:
                                for traced in (0,1):
                                    label=fixture['id']+'-'+fp+'-'+spec['id']+'-replay'+str(replay)+'-trace'+str(traced)
                                    pcm,meta,trace,row=capture(transport,fixture,fp,spec['id'],0,traced,label,scratch)
                                    if expected is None:
                                        expected=row['pcm_sha256']
                                    old.require(row['pcm_sha256']==expected,'Within-FP original/macro0/enabled-off/own-replay PCM differs')
                                    if fp=='production':
                                        old.require(row['pcm_sha256']==fixture['production_actual_SDK_pcm_sha256'],
                                            'Production off control differs from retained actual SDK')
                                    if traced:
                                        count=meta['trace_column_count']
                                        data=np.memmap(trace,dtype='=f8',mode='r',shape=(len(transport),count))
                                        try:
                                            legacy=[i for i,name in enumerate(meta['trace_columns']) if not name.startswith('h48_')]
                                            fingerprint=trace_hash(data,legacy)
                                            if expected_legacy is None:
                                                expected_legacy=fingerprint
                                            old.require(fingerprint==expected_legacy,'Within-FP off control original trace fields differ')
                                            row['legacy_trace_sha256']=fingerprint
                                        finally:
                                            del data
                                    pair[traced]=row['pcm_sha256']
                                    report['off_controls'].append(dict(id=fixture['id'],FP=fp,role=spec['id'],replay=replay,trace=bool(traced),
                                        pcm_sha256=row['pcm_sha256'],legacy_trace_sha256=row.get('legacy_trace_sha256'),
                                        actual_SDK_match_claim=fp=='production'))
                                    del pcm
                                old.require(pair[0]==pair[1],'Off control TRACE0/1 differs')
                            write_json(out/'result.json',report)
                    control_pcm[(fixture['id'],fp)]=expected
                del source,transport
            report['cross_FP_control_hashes']={fixture['id']:dict(production=control_pcm[(fixture['id'],'production')],
                alternate=control_pcm[(fixture['id'],'off')],exact=control_pcm[(fixture['id'],'production')]==control_pcm[(fixture['id'],'off')],
                alternate_SDK_claim=False) for fixture in plan['controls']}
            report['all_off_guards_passed']=True
            report['metric_only_AM_controls']=metrics.metric_controls()
            expected_AM={'constant-envelope-null':plan['metric_policy']['AM_expected_complex']['null'],
                         'known-7Hz-10percent-AM':plan['metric_policy']['AM_expected_complex']['positive']}
            AM_rows=report['metric_only_AM_controls']['controls']
            old.require({row['id'] for row in AM_rows}==set(expected_AM),'Both fixed null/positive metric controls are required')
            for row in AM_rows:
                expected=[complex(*value) for value in expected_AM[row['id']]]
                old.require(len(row['measurement']['channels'])==2,'Both metric-control channels are required')
                row['expected_complex_components']=expected_AM[row['id']]
                errors=[]
                deviations=[]
                for channel in row['measurement']['channels']:
                    old.require(len(channel['components'])==3,'Fixed213/220/227 metric basis differs')
                    difference=[complex(*value)-target for value,target in zip(channel['components'],expected)]
                    deviations.append([[float(value.real),float(value.imag)] for value in difference])
                    errors.append([float(abs(value)) for value in difference])
                row['raw_complex_deviations_per_channel']=deviations
                row['absolute_complex_errors_per_channel']=errors
                row['metric_qualified']=all(value<=plan['metric_policy']['AM_absolute_complex_error_limit'] for values in errors for value in values)
                old.require(row['metric_qualified'],'Synthetic AM/null metric control exceeds predeclared1e-7 absolute complex error')
            report['metric_only_AM_qualification']=dict(passed=True,absolute_complex_limit=1.e-7,
                expected_Float32_projection_rounding_bound=1.4e-8,SDK_transport_tolerance=0.,sonic_acceptance=False)
            write_json(out/'result.json',report)

            natural_hashes={}
            protected_prefixes=('full_range_','selection_','selected_','confirmed_','provisional_','analysis_reference_')
            normalized=plan['controls'][0]['accepted_normalized_controls']
            for case in plan['forced_cases']:
                old.require(preflight(args.plan)[0]==plan_id,'Reviewed source plan changed before controlled case')
                source=n.source_audio(case,g)
                transport=np.pad(source,((0,case['padding_frames']),(0,0)))
                fixture=dict(case,accepted_normalized_controls=normalized)
                for fp in plan['FP_modes']:
                    observed=dict(id=case['id'],FP=fp,status='started',interpretation_blocked=True)
                    report['forced_cases'].append(observed)
                    with audio_workspace() as scratch:
                        pair={}
                        for traced in (0,1):
                            label=case['id']+'-'+fp+'-trace'+str(traced)
                            pcm,meta,trace,row=capture(transport,fixture,fp,'seam-enabled',case['arm_number'],traced,label,scratch)
                            pair[traced]=row['pcm_sha256']
                            if traced:
                                old.require(pair[0]==pair[1],'Forced TRACE0/1 PCM differs')
                                count=meta['trace_column_count']
                                data=np.memmap(trace,dtype='=f8',mode='r',shape=(len(transport),count))
                                prefix=None
                                try:
                                    index={name:i for i,name in enumerate(meta['trace_columns'])}
                                    old.require(np.array_equal(data[:,index['frame']],np.arange(len(transport))) and
                                        np.array_equal(data[:,index['observation_samples']],np.arange(1,len(transport)+1)), 'Controlled source clock differs')
                                    request=(np.arange(len(transport))>=START)&(np.arange(len(transport))<BODY)
                                    old.require(np.array_equal(data[:,index['h48_view_requested']],request.astype(float)), 'Synthetic request mask differs')
                                    old.require(np.isin(data[:,index['h48_view_status']],(0.,1.)).all(),'Valid controller request was rejected')
                                    expected_target=np.full(len(transport),220.)
                                    if case['arm']=='always110':
                                        expected_target[:]=110.
                                    elif case['arm']=='script':
                                        expected_target[EDGES[0]:EDGES[1]]=110.
                                    expected_target[~request]=0.
                                    old.require(np.array_equal(data[:,index['h48_view_target_hz']],expected_target) and
                                        np.array_equal(data[:,index['h48_view_sample']],np.arange(len(transport))) and
                                        np.array_equal(data[:,index['h48_read_sample']],np.arange(len(transport))),
                                        'Requested target or actual view/read source clock differs')
                                    old.require(np.array_equal(data[request,index['h48_effective_hz']],expected_target[request]) and
                                        np.all(data[request,index['h48_effective_ready']]==1.) and
                                        np.all(data[request,index['h48_effective_voiced']]==1.) and
                                        np.all(data[request,index['h48_effective_confirmed']]==1.) and
                                        np.all(data[request,index['h48_effective_provisional']]==0.) and
                                        np.all(data[request,index['render_eligible']]==1.),
                                        'Controlled effective target/validity differs from declared synthetic seam')
                                    for field in ('updated','samples_seen','sample'):
                                        old.require(np.array_equal(data[:,index['h48_effective_'+field]],data[:,index['h48_arbitrated_'+field]]),
                                            'Synthetic target altered natural publication field: '+field)
                                    protected=[i for name,i in index.items() if name.startswith(protected_prefixes) or
                                        name in ('local_updated','stable_yin_estimates','frame','observation_samples')]
                                    fingerprint=trace_hash(data,protected)
                                    key=(case['source_family'],case['phase_cycles'],fp)
                                    if key in natural_hashes:
                                        old.require(natural_hashes[key]==fingerprint,'Real local tracker changed across controlled applied-target arms')
                                    else:
                                        natural_hashes[key]=fingerprint
                                    prefix=data[:case['frames']]
                                    observed.update(status='complete',interpretation_blocked=False,trace_PCM_exact=True,
                                        complete_output_sha256=pair[1],real_local_analysis_sha256=fingerprint,
                                        protected_columns=[meta['trace_columns'][i] for i in protected],
                                        actual_event_clocks=event_clocks(prefix,index,case),
                                        measurements=metrics.summarize_trace(prefix,index,case),
                                        framing_suffix=n.scalar_columns(data[case['frames']:],index) if case['padding_frames'] else dict(frames=0))
                                finally:
                                    if prefix is not None:
                                        del prefix
                                    del data
                            del pcm
                    observed['owned_case_workspace_removed']=not scratch.exists()
                    write_json(out/'result.json',report)
                del source,transport
            old.require(preflight(args.plan)[0]==plan_id,'Reviewed source plan changed before controlled success')
            report.update(status='all_off_guards_and12_primaryA_cases_both_FP_complete',interpretation_blocked=False)
    except BaseException as error:
        report.update(status='failure_retained_interpretation_blocked',error_type=type(error).__name__,error=str(error),interpretation_blocked=True)
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,previous_core)
        report['owned_workspace_removed']=work is not None and not work.exists()
        write_json(out/'result.json',report)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='phase',required=True)
    p=sub.add_parser('prepare')
    p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('execute')
    p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--reviewed-plan-sha',required=True)
    p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise ValueError('Use -I -B tools with assertions enabled')
    (prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':
    main()
