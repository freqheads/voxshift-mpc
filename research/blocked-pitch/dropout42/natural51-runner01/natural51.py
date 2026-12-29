"""Source-prepared five-role natural51 pilot, using existing full clips04/06.

Only execute reads the already-local private inputs. DSP Lab owns audio I/O,
process transport, workspaces and provenance. This adapter owns exact source,
controls, semantic guards and compact stage observations. Root must review the
plan and externally bound execute to240seconds; every child has30seconds.
"""
from pathlib import Path
from collections import Counter
import argparse
import copy
import importlib.util
import json
import math
import resource
import shutil
import sys
import warnings

import numpy as np
from dsp_lab.audio import read_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent
DROP=HERE.parent
REPO=DROP.parents[2]
OWN=REPO/'evidence/blocked-pitch/dropout42'
NATURAL=DROP/'natural-chronology50-observer01/natural50.py'
NATURAL_SHA='2709fae77edad984e0be32573d69ae870da806177bebb18ba827eb188171e09a'
PLAN50=OWN/'natural-chronology50-plan02/plan.json'
PLAN50_SHA='cf92c3558fe4faa0d95aeb695ee0d6d758b250d9b3be8a3dd5b3a9972519d1c6'
RESULT50=OWN/'natural50-run01/result.json'
RESULT50_SHA='612bfcf024896880f3c4d0c96fd135c457ff925cd8509479cae4345c8dfe7596'
CONTROL=DROP/'source-clock51-runner01/source51.py'
CONTROL_SHA='bea06befd29365c529b53fd3d157cfa0b24cfc186223a87f528a4dbb617d684c'
BRIDGE=DROP/'natural51-consumer-bridge01'
BRIDGE_PLAN_SHA='0b10bc7d0f91bb916c3fe624732c9bc7064b12f263c1175071de7da9fd677aea'
CAPTURE_HEADER_SHA='e8383e2c123576b61097c71fef67c21cf05a69146ff430e1c9883f7db103cefb'
SOURCE_HEADER_SHA='a0b02b9f5add375c800edf160ec98288c8d66c69a679ac3ee284933efb4060fb'
TRACKER_SHA='244125e1278c1d916da1e2d544dd45f7021685f03510f5197ef568bb3a747b1d'
OBSERVER=BRIDGE/'observer/natural51.cpp'
OBSERVER_SHA='0086f1e60fcb612338c1ec18d1f1eea912ae234c35a400c1ea2170649a7c1e34'
SOURCE=Path('plugins/VoxShift/src')
IDS=('splice-04','splice-06')
ROLES=(dict(id='SDK-oldglobal',project='baseline',capture=0,source=0,stage=0),
       dict(id='capture50-disabled-oldglobal',project='capture50',capture=0,source=0,stage=1),
       dict(id='capture50-on-oldglobal',project='capture50',capture=1,source=0,stage=1),
       dict(id='source51-disabled-oldglobal',project='source51',capture=1,source=0,stage=1),
       dict(id='source51-on-oldglobal',project='source51',capture=1,source=1,stage=1))
BASE,OFF50,ON50,OFF51,ON51=(s['id'] for s in ROLES)
CONTEXT_FIELDS=(
    'frame','source_hz','pitch_voiced','render_evidence_hz','render_confirmed','render_eligible','render_active','model_valid','voiced_weight',
    'dry_l','dry_r','periodic_l','periodic_r','innovation_l','innovation_r','wet_l','wet_r','output_l','output_r',
    'model_gain_l','model_gain_r','h48_correlation_l','h48_correlation_r','h48_reference_l','h48_reference_r',
    'h48_read_in_model_l','h48_read_in_model_r','h48_read_out_model_l','h48_read_out_model_r',
    'h48_read_new_source_l','h48_read_new_source_r','h48_read_old_source_l','h48_read_old_source_r',
    'h48_read_new_target_l','h48_read_new_target_r','h48_read_old_target_l','h48_read_old_target_r',
    'input_phase','output_phase','h51_new_source_phase','h51_old_source_phase','table_blend_weight',
    'h48_new_id','h48_old_id','h48_new_N','h48_old_N','h48_new_period','h48_old_period',
    'h48_new_source_hz','h48_old_source_hz','h48_new_capture_sample','h48_old_capture_sample',
    'h50_stage_available','h50_stage_attempted','h50_stage_accepted','h50_stage_qualified_effective','h50_stage_used_confirmed',
    'h50_stage_legacy_fallback','h50_stage_basis_hz','h50_stage_period','h50_stage_selected_N',
    'h50_capture_tables_available',
    *('h51_'+g+'_'+kind+'_mean_square_'+c for g in ('new','old') for kind in ('source','target') for c in ('l','r')))
PUBLICATION_FIELDS=(
    'frame','observation_samples','source_hz','pitch_ready','pitch_voiced','pitch_source','pitch_provisional',
    'full_range_hz','full_range_confidence','full_range_ready','full_range_voiced','full_range_updated','full_range_rms','full_range_estimate_sample',
    'selection_hz','selection_confidence','selection_voiced','selection_updated','stable_yin_estimates',
    'confirmed_available','confirmed_hz','provisional_available','provisional_hz','selected_available','selected_hz',
    'render_evidence_hz','render_confirmed','render_eligible','render_active','model_valid','voiced_weight',
    'h48_natural_confirmed','h48_natural_provisional',
    *('h48_effective_'+name for name in ('hz','period','confidence','ready','voiced','updated','sample','samples_seen')),
    'yin_integer_global_minimum','yin_refined_global_minimum','yin_selected_integer_lag','yin_near_minimum_troughs',
    'model_gain_l','model_gain_r','h48_correlation_l','h48_correlation_r','h48_reference_l','h48_reference_r')


def need(ok,message):
    if not ok:raise ValueError(message)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    return module


def identity(path):
    path=Path(path);return dict(path=str(path.absolute()),sha256=sha256(path),bytes=path.stat().st_size)


def bindings():
    for path,digest in ((NATURAL,NATURAL_SHA),(PLAN50,PLAN50_SHA),(RESULT50,RESULT50_SHA),(CONTROL,CONTROL_SHA),
        (BRIDGE/'source-plan02.json',BRIDGE_PLAN_SHA),(OBSERVER,OBSERVER_SHA),
        (BRIDGE/'capture50/src/LowLatencyVoiceEngine.h',CAPTURE_HEADER_SHA),
        (BRIDGE/'source51/src/LowLatencyVoiceEngine.h',SOURCE_HEADER_SHA)):
        need(sha256(path)==digest,'Frozen natural51 binding changed: '+str(path))
    natural=load(NATURAL,'natural51_existing_natural50_composition')
    prior,restore,h=natural.preflight(PLAN50)
    control=load(CONTROL,'natural51_existing_controlled51_composition')
    cap,n,b,bridge,controlprior,columns,protected,observergen,baseinv,newinv,tools=control.bindings()
    old=json.loads(RESULT50.read_text());bridgeplan=json.loads((BRIDGE/'source-plan02.json').read_text())
    need(old['status']=='both_full_clips_exact_and_entry_chronology_complete' and old['owned_workspace_removed'],
         'Completed original natural50 evidence required')
    need(prior['flags']==controlprior['flags'] and prior['tools']==toolchain() and len(columns)==232,
         'Same production flags/tools and original232 schema required')
    for role in ('capture50','source51'):
        need(sha256(BRIDGE/role/'src/AdaptiveVoiceTracker.h')==TRACKER_SHA,'Exact frozen tracker required')
    expected={c['id']:dict(complete_PCM=c['captures'][0]['complete_PCM_sha256'],first97=c['original97_full_trace_sha256']) for c in old['cases']}
    fixtures=copy.deepcopy(prior['fixtures'])
    for fixture in fixtures:
        oldcase=next(c for c in old['cases'] if c['id']==fixture['id'])
        need(expected[fixture['id']]['complete_PCM']==fixture['expected_PCM'],'Original actualSDK bridge disagrees')
        contexts=set()
        entries=[]
        for event in oldcase['chronology']['events']:
            if 'model_entry' not in event['kinds']:continue
            frame=event['frame'];peaks={c:event['channels'][c]['final_postentry_peak_frame'] for c in ('l','r')}
            entries.append(dict(frame=frame,partition=event['partition'],context=event['context'],postentry_peak_frames=peaks))
            contexts.update(frame+offset for offset in natural.OFFSETS)
            for peak in peaks.values():contexts.update((peak-1,peak,peak+1))
        fixture['retained_natural50']=expected[fixture['id']]
        fixture['fixed_baseline_model_entries']=entries
        fixture['fixed_context_frames']=sorted(f for f in contexts if 0<=f<fixture['input']['frames'])
    return natural,restore,h,control,cap,n,b,bridge,prior,columns,protected,observergen,tools,fixtures,bridgeplan


def prepare(args):
    natural,restore,h,control,cap,n,b,bridge,prior,columns,protected,observergen,tools,fixtures,bridgeplan=bindings()
    out=args.output.absolute();need(out.is_relative_to(OWN) and not out.exists(),'Fresh natural51 evidence child required');out.mkdir(parents=True)
    projects={};base=prior['projects']['natural197']
    for role,header in (('baseline',None),('capture50',BRIDGE/'capture50/src/LowLatencyVoiceEngine.h'),('source51',BRIDGE/'source51/src/LowLatencyVoiceEngine.h')):
        inv=copy.deepcopy(base['source_inventory'])
        if header:inv['LowLatencyVoiceEngine.h']={k:identity(header)[k] for k in ('sha256','bytes')}
        projects[role]=dict(base_sdk=base['sdk'],source_inventory=inv,header=identity(header) if header else None,
                            support_inventory=base['support_inventory'])
    files=[NATURAL,PLAN50,RESULT50,CONTROL,BRIDGE/'source-plan02.json',BRIDGE/'CONTRACT02.md',
        BRIDGE/'capture50/src/LowLatencyVoiceEngine.h',BRIDGE/'source51/src/LowLatencyVoiceEngine.h',
        BRIDGE/'capture50/src/AdaptiveVoiceTracker.h',BRIDGE/'source51/src/AdaptiveVoiceTracker.h',OBSERVER]
    plan=dict(schema='voxshift-natural51-five-role-plan-v1',status='source_prepared_not_compiled_or_run',
        recipe=identity(__file__),sources=[identity(p) for p in files],tools=tools,compiler=prior['compiler'],flags=prior['flags'],
        include=prior['include'],header_inventory=prior['header_inventory'],shared_header_origin=controlprior_pin(control),
        projects=projects,roles=list(ROLES),fixtures=fixtures,common_columns=columns,appended_columns=observergen.FIELDS,
        protected51_columns=protected,protected50_columns=cap.bindings()[9],energy_columns=observergen.ENERGY_FIELDS,
        context_fields=list(CONTEXT_FIELDS),publication_fields=list(PUBLICATION_FIELDS),
        coverage50_columns=['model_valid','render_active','voiced_weight','pitch_voiced'],
        natural_policy=dict(sample_rate=44100,block=128,arm=0,hard_request_off=True,synthetic_off=True,whole_clips=True,
            whole_trace_zero_fields=['h48_view_status','h48_view_requested','h48_view_synthetic','h48_view_target_hz','h48_view_target_period','h48_view_confidence','h48_view_has_publication','h48_view_last_publication'],
            natural_effective_flags_exact=True,arbitrated_effective_estimates_bit_exact=True,
            unavailable_observation='Observer243 has no separate firstSynthetic or changedSynthetic fields; lastSyntheticPublicationSample initializes0, not-1.',
            zero_tail_frames=44100,framing='Existing exact input identities; no resampling, crop, gain normalization or new media',
            controls='Exact accepted original Drive0 DeepHouse controls; no n50_output_gain/new observer fields'),
        exact_bridges=dict(SDK='actual retained completePCM plus original natural50 first97 trace',
            disabled50='SDK completePCM and common196+all8energy exact',
            on50='SDK109 tracker/global/gate fields plus model_valid/render_active/voiced_weight/pitch_voiced coverage exact',
            disabled51='capture50-on completePCM plus common232 and8energy exact',
            on51='capture50-on212 fields and8energy exact; nonempty accepted birth coverage, all birth anchors and finite valid phases'),
        chronology_policy=dict(helper=identity(NATURAL),semantics='Existing natural50 chronology,243 index-compatible',
            compact_before_write=True,retain_all_model_entry_summaries=True,all_technical_event_kind_counts=True,
            baseline_contexts='All original natural50 modelentry offsets -1/0/1/16/32/64/128 plus bothchannels own postentry peak +/-1, frozen in plan; same frames for everyrole',
            publication_rows='Every actual full_range_updated row from reset through eachrole firstmodelentry, plus reset/predecessor/entry, detector/gate/calibration fields only',
            raw_levels='Whole body and same full zero suffix: dry/periodic/innovation/wet/output peaks, firstmaxframe and rawRMS. Eachrole own fullprefix peak +/-1 context retained. No RMS-alone artifact verdict or fitted metric.',
            no_full243_sparse_dump=True,no_new_nonfinite_scan_or_curve_observer=True),
        bounds=dict(outer_seconds=240,explicit_child_seconds=30,serial=True,core_soft_limit=0),
        cleanup_policy='DSP Lab outer workspace for binaries/copies; one nested perclip workspace, nonreference traces removed after compact summaries/guards; at most two full traces retained simultaneously; exact owned cleanup on success/failure.',
        no_audio_or_dense_trace_retained=True,no_preview_modification=True,no_reference_host=True,no_device_action=True,
        no_CPU_or_listening_or_quality_acceptance=True)
    need(len(columns+observergen.FIELDS)==243 and len(plan['protected51_columns'])==212 and len(plan['protected50_columns'])==109,
         'Explicit243/212/109 schema required')
    need(all(name in columns+observergen.FIELDS for name in CONTEXT_FIELDS+PUBLICATION_FIELDS),'Compact field does not exist in observer')
    shutil.copyfile(__file__,out/'natural51.used.py');write_json(out/'plan.json',plan)
    print(json.dumps(dict(status=plan['status'],plan=identity(out/'plan.json'))))


def controlprior_pin(control):
    return json.loads(control.PLAN50.read_text())['shared_header_origin']


def preflight(path):
    parts=bindings();natural,restore,h,control,cap,n,b,bridge,prior,columns,protected,observergen,tools,fixtures,bridgeplan=parts
    plan=json.loads(Path(path).read_text())
    need(plan['schema']=='voxshift-natural51-five-role-plan-v1' and plan['recipe']==identity(__file__) and plan['tools']==tools
        and plan['roles']==list(ROLES) and plan['fixtures']==fixtures and plan['flags']==prior['flags']
        and plan['common_columns']==columns and plan['appended_columns']==observergen.FIELDS
        and plan['protected51_columns']==protected and plan['protected50_columns']==cap.bindings()[9]
        and plan['energy_columns']==observergen.ENERGY_FIELDS and plan['context_fields']==list(CONTEXT_FIELDS)
        and plan['publication_fields']==list(PUBLICATION_FIELDS)
        and plan['coverage50_columns']==['model_valid','render_active','voiced_weight','pitch_voiced'],'Exact reviewed natural51 source/role/input policy required')
    for item in [plan['compiler'],*plan['sources']]:need(identity(item['path'])==item,'Bound source changed')
    need(b.inventory(Path(plan['include']))==plan['header_inventory'],'Frozen include closure changed')
    return plan,parts


def column_hash(data,index,names,cap):
    return cap.trace_hash(data,[index[name] for name in names])


def phase_guard(trace,index,spec):
    c=lambda name:trace[:,index[name]]
    need(np.all(c('h51_clock_available')==float(spec['source'])),'Source-clock availability differs')
    if not spec['source']:
        need(np.isnan(c('h51_new_source_phase')).all() and np.isnan(c('h51_old_source_phase')).all(),'Disabled sourcephase must remain unavailable')
        return dict(enabled=False,unavailable_phases=True)
    births=(c('h48_new_valid')==1.)&(c('h48_new_capture_sample')==c('frame'))
    need(np.any(births),'Source-enabled phase anchor coverage is empty')
    need(np.array_equal(births,c('h50_stage_accepted')==1.) and np.array_equal(births,c('h50_capture_tables_available')==1.),'Accepted birth/stage/table masks differ')
    anchor=np.array_equal(c('h51_new_source_phase')[births],c('input_phase')[births]);need(anchor,'Accepted source-phase birth anchor differs')
    ranges={}
    for generation in ('new','old'):
        valid=c('h48_'+generation+'_valid')==1.;phase=c('h51_'+generation+'_source_phase')[valid]
        okay=bool(np.isfinite(phase).all() and np.all(phase>=0.) and np.all(phase<1.));need(okay,'Valid sourcephase outside finite[0,1)')
        ranges[generation]=dict(valid_frames=len(phase),minimum=float(np.min(phase)) if len(phase) else None,maximum=float(np.max(phase)) if len(phase) else None,passed=okay)
    return dict(enabled=True,accepted_birth_count=int(np.count_nonzero(births)),all_birth_anchors_exact=True,valid_generation_ranges=ranges,
        recurrence='Source-reviewed only; no fitted or tolerant recurrence oracle')


def selected_rows(trace,index,frames,fields,finite):
    return [[int(frame),[finite(trace[frame,index[name]]) for name in fields]] for frame in frames]


def compact_chronology(trace,index,fixture,natural,cap):
    q=natural.chronology(trace,index,fixture)
    # Discard the helper's full243 sparse dictionaries before any report write.
    del q['sparse_rows']
    events=q.pop('events');q['technical_event_kind_counts']=dict(Counter(k for event in events for k in event['kinds']))
    q['model_entries']=[event for event in events if 'model_entry' in event['kinds']]
    first=q['model_entries'][0]['frame'] if q['model_entries'] else None
    stop=first if first is not None else len(trace)-1
    publications=set(int(f) for f in np.flatnonzero(trace[:stop+1,index['full_range_updated']]==1.))
    publications.update((0,stop));publications.update((first-1,) if first is not None and first>0 else ())
    q['publication_to_first_entry']=dict(stop_frame=stop,first_model_entry=first,row_count=len(publications),
        fields=list(PUBLICATION_FIELDS),rows=selected_rows(trace,index,sorted(publications),PUBLICATION_FIELDS,cap.finite))
    q['fixed_baseline_entry_context']=dict(fields=list(CONTEXT_FIELDS),
        rows=selected_rows(trace,index,fixture['fixed_context_frames'],CONTEXT_FIELDS,cap.finite))
    levels=[];ownpeaks=set();body=fixture['input']['body_frames']
    for partition,a,z in (('body',0,body),('zero_suffix',body,len(trace)),('whole_transport',0,len(trace))):
        for stem in ('dry','periodic','innovation','wet','output'):
            for channel in ('l','r'):
                values=trace[a:z,index[stem+'_'+channel]];absolute=np.abs(values);at=a+int(np.argmax(absolute))
                levels.append(dict(partition=partition,stem=stem,channel=channel,peak=float(np.max(absolute)),first_peak_frame=at,rms=rms(values,dtype=np.float64)))
                if partition=='whole_transport':ownpeaks.update(f for f in (at-1,at,at+1) if 0<=f<len(trace))
    q['raw_stem_levels']=levels
    q['own_whole_transport_peak_context']=dict(fields=list(CONTEXT_FIELDS),rows=selected_rows(trace,index,sorted(ownpeaks),CONTEXT_FIELDS,cap.finite))
    energy={}
    for name in ('h51_'+g+'_'+kind+'_mean_square_'+c for g in ('new','old') for kind in ('source','target') for c in ('l','r')):
        values=trace[:,index[name]]
        generation=name.split('_')[1]
        available=(trace[:,index['h50_capture_tables_available']]==1.)&(trace[:,index['h48_'+generation+'_valid']]==1.)
        energy[name]=dict(available_rows=int(np.count_nonzero(available)),minimum=float(np.min(values[available])) if np.any(available) else None,
                         maximum=float(np.max(values[available])) if np.any(available) else None)
    q['accepted_table_mean_square_ranges']=energy
    return q


def execute(args):
    plan,parts=preflight(args.plan);natural,restore,h,control,cap,n,b,bridge,prior,columns,protected,observergen,tools,fixtures,bridgeplan=parts
    need(sha256(args.plan)==args.reviewed_plan_sha,'Root must review exact natural51 plan')
    out=args.output.absolute();need(out.is_relative_to(OWN) and not out.exists(),'Fresh natural51 result child required');out.mkdir(parents=True)
    report=dict(schema='voxshift-natural51-five-role-result-v1',status='started',plan=identity(args.plan),builds=[],cases=[],
        audio_retained=False,dense_trace_retained=False,device_action=False,timing_scored=False,quality_promotion=False,interpretation_blocked=True)
    core=resource.getrlimit(resource.RLIMIT_CORE);work=None;maps={}
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(plan['include'],include);projects={}
            for name,project in plan['projects'].items():
                sdk=work/name;shutil.copytree(project['base_sdk'],sdk)
                if project['header']:shutil.copyfile(project['header']['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h')
                need(b.inventory(sdk/SOURCE)==project['source_inventory'] and all(b.inventory(sdk/p)==v for p,v in project['support_inventory'].items()),'Actual isolated source/support closure differs')
                projects[name]=sdk
            probe=work/'natural51.cpp';shutil.copyfile(OBSERVER,probe);binaries={}
            for spec in ROLES:
                project=plan['projects'][spec['project']]
                role=bridge.Role(spec['id'],projects[spec['project']],include,plan['shared_header_origin'],tuple(plan['flags']),
                    project['source_inventory'],plan['header_inventory'],project['support_inventory'])
                for traced in (0,1):
                    name=spec['id']+'-trace'+str(traced);binary=work/name;dep=out/(name+'.d')
                    argv=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*plan['flags'],
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_TEST_APPLIED_PITCH48=1',
                        '-DVOXSHIFT_TEST_CAPTURE_REPRESENTATION50='+str(spec['capture']),'-DVOXSHIFT_TEST_SOURCE_CLOCK51='+str(spec['source']),
                        '-DVOXSHIFT_DROPOUT42_TRACE='+str(traced),'-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
                        '-I'+str(role.sdk/SOURCE),'-I'+str(role.sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    build=dict(id=name,argv=argv,status='compile_started');report['builds'].append(build);write_json(out/'result.json',report)
                    child=run_case(argv,capture_output=True,text=True,timeout=30)
                    build.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);child.check_returncode()
                    build.update(status='compiled',executable=identity(binary),dependencies=bridge.prove_dependencies(dep,role,extra_sources={probe:sha256(probe)}));binaries[(spec['id'],traced)]=binary
            for fixture in fixtures:
                with audio_workspace() as casework:
                    report['active_case_workspace']=str(casework);case=dict(id=fixture['id'],status='started',captures=[],roles={});report['cases'].append(case)
                    path=Path(fixture['original']['local_path']);expected=fixture['input']
                    need(sha256(path)==fixture['original']['local_sha256'],'Local original audio changed')
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter('always');source=np.ascontiguousarray(read_stereo(path,44100),dtype='<f4')
                    need(len(caught)==1 and len(source)==expected['body_frames'] and restore.pcm_hash(source)==expected['body_decoded_f32_sha256'],'Decoded original differs')
                    transport=np.pad(source,((0,44100+(-(len(source)+44100))%128),(0,0)))
                    need(len(transport)==expected['frames'] and restore.pcm_hash(transport)==expected['decoded_f32_sha256'],'Full existing input/suffix differs')
                    digests={};hashes={};index=None;tracepaths={}
                    for spec in ROLES:
                        pair={};role=spec['id'];tracepath=casework/(role+'.f64');tracepaths[role]=tracepath
                        for traced in (0,1):
                            meta=casework/(role+'-'+str(traced)+'.json')
                            argv=[str(binaries[(role,traced)]),'44100','128',str(tracepath) if traced else '-',str(meta),
                                *[format(float(np.float32(v)),'.9g') for v in fixture['normalized_controls']],'110','.00035','0']
                            capture=dict(role=role,trace=bool(traced),status='capture_started');case['captures'].append(capture);write_json(out/'result.json',report)
                            output=render_float32(argv,transport,timeout=30);m=json.loads(meta.read_text());digest=restore.pcm_hash(output);pair[traced]=digest
                            expectedcols=plan['common_columns']+plan['appended_columns']
                            need(output.shape==transport.shape and m['rate']==44100 and m['block']==128 and m['frames']==len(transport)
                                and m['latency_samples']==0 and m['timed'] is False and m['handoff48_arm']==0 and m['handoff48_compile_enabled']==1
                                and m['capture_representation50_compile_enabled']==spec['capture'] and m['capture_stage50_available']==spec['stage']
                                and m['source_clock51_compile_enabled']==spec['source'] and m['natural51_readonly'] is True and m['synthetic_guidance_allowed'] is False
                                and m['trace_enabled'] is bool(traced) and m['trace_column_count']==243
                                and m['trace_rows']==(len(transport) if traced else 0)
                                and m['trace_columns']==expectedcols and len(expectedcols)==len(set(expectedcols))==243
                                and np.asarray(m['normalized_controls'],dtype='<f4').tobytes()==np.asarray(fixture['normalized_controls'],dtype='<f4').tobytes(),
                                'Exact natural51 role/controls/transport schema differs')
                            fp=m['fp_environment'];need(fp['caller_controls_preserved'] and fp['callback_controls_stable'],'FP lifecycle failed')
                            if role in (BASE,OFF50):need(digest==fixture['expected_PCM'],'SDK or disabled50 completePCM differs from actualSDK')
                            if role==OFF51:need(digest==digests[ON50],'Disabled51 completePCM differs from capture50-on')
                            capture.update(status='capture_complete',complete_PCM_sha256=digest,metadata=m)
                            if traced:
                                need(pair[0]==pair[1] and tracepath.stat().st_size==len(transport)*243*8,'TRACE pair/dimensions differ')
                                maps[role]=np.memmap(tracepath,dtype='=f8',mode='r',shape=(len(transport),243));index={name:i for i,name in enumerate(expectedcols)}
                            del output
                        digests[role]=pair[1];trace=maps[role];ix=index;c=lambda name:trace[:,ix[name]]
                        zero_fields=plan['natural_policy']['whole_trace_zero_fields']
                        zero_checks={name:bool(np.all(c(name)==0.)) for name in zero_fields}
                        case['roles'][role]=dict(status='natural_guidance_guarding',whole_trace_natural_zero_checks=zero_checks)
                        need(all(zero_checks.values()),'Natural status/request/synthetic/target/publication fields must remain off/zero over whole transport')
                        effective_checks={}
                        for name in ('updated','sample','samples_seen','hz','period','confidence','ready','voiced'):
                            effective_checks[name]=bool(np.array_equal(c('h48_effective_'+name).view('u8'),c('h48_arbitrated_'+name).view('u8')))
                        flag_checks={name:bool(np.array_equal(c('h48_effective_'+name),c('h48_natural_'+name))) for name in ('confirmed','provisional')}
                        case['roles'][role].update(natural_effective_estimate_bit_checks=effective_checks,natural_effective_flag_checks=flag_checks)
                        need(all(effective_checks.values()) and all(flag_checks.values()),'Natural effective publication semantics changed')
                        hashes[role]=dict(first97=cap.trace_hash(trace,list(range(97))),common196=cap.trace_hash(trace,list(range(196))),
                            common232=cap.trace_hash(trace,list(range(232))),protected50=column_hash(trace,ix,plan['protected50_columns'],cap),
                            protected51=column_hash(trace,ix,plan['protected51_columns'],cap),energy=column_hash(trace,ix,plan['energy_columns'],cap),
                            transformation_coverage=column_hash(trace,ix,plan['coverage50_columns'],cap))
                        coverage_exposures={}
                        for partition,start,stop in (('body',0,fixture['input']['body_frames']),('zero_suffix',fixture['input']['body_frames'],len(trace))):
                            eligible=c('render_eligible')[start:stop]==1.;model=c('model_valid')[start:stop]==1.;published=c('pitch_voiced')[start:stop]==1.
                            coverage_exposures[partition]=dict(frames=stop-start,eligible_frames=int(np.count_nonzero(eligible)),
                                eligible_without_model_frames=int(np.count_nonzero(eligible&~model)),
                                eligible_without_model_cached_voiced_frames=int(np.count_nonzero(eligible&published&~model)),
                                eligible_cached_unvoiced_frames=int(np.count_nonzero(eligible&~published)),
                                model_valid_frames=int(np.count_nonzero(model)),render_active_frames=int(np.count_nonzero(c('render_active')[start:stop]==1.)),
                                full_voiced_weight_frames=int(np.count_nonzero(c('voiced_weight')[start:stop]==1.)))
                        case['roles'][role].update(status='guarding',complete_PCM_sha256=digests[role],hashes=hashes[role])
                        case['roles'][role]['transformation_coverage_exposures']=coverage_exposures
                        if role==BASE:need(hashes[role]['first97']==fixture['retained_natural50']['first97'],'SDK first97 differs from sealed natural50')
                        elif role==OFF50:
                            need(hashes[role]['common196']==hashes[BASE]['common196'] and hashes[role]['energy']==hashes[BASE]['energy'],'Disabled50 common196/energy differs from SDK')
                        elif role==ON50:
                            need(hashes[role]['protected50']==hashes[BASE]['protected50'],'Capture50 changed109 tracker/global/gate fields')
                            need(hashes[role]['transformation_coverage']==hashes[BASE]['transformation_coverage'],'Capture50 changed original model/render/voiced coverage')
                        elif role==OFF51:
                            need(hashes[role]['common232']==hashes[ON50]['common232'] and hashes[role]['energy']==hashes[ON50]['energy'],'Disabled51 common232/energy differs from50-on')
                        elif role==ON51:
                            need(hashes[role]['protected51']==hashes[ON50]['protected51'] and hashes[role]['energy']==hashes[ON50]['energy'],'Source51 changed212 protected or8energy fields')
                        safety={name:float(np.max(c(name))) for name in ('model_failures','filter_failures','future_read_attempts','stale_read_attempts')}
                        case['roles'][role]['numerical_safety_maxima']=safety
                        need(all(v==0. for v in safety.values()),'Natural pilot numerical safety failure')
                        need(np.all(c('h50_stage_available')==float(spec['stage'])),'Capture-stage availability differs')
                        attempt=(c('h50_stage_attempted')==1.);accepted=(c('h50_stage_accepted')==1.)
                        roledata=dict(complete_PCM_sha256=digests[role],hashes=hashes[role],numerical_safety_maxima=safety,
                            transformation_coverage_exposures=coverage_exposures,
                            whole_trace_natural_zero_checks=zero_checks,natural_effective_estimate_bit_checks=effective_checks,natural_effective_flag_checks=flag_checks,
                            source_phase=phase_guard(trace,ix,spec),actual_capture_attempts=dict(available=bool(spec['stage']),
                                attempted=int(np.count_nonzero(attempt)) if spec['stage'] else None,accepted=int(np.count_nonzero(accepted)) if spec['stage'] else None,
                                failed=int(np.count_nonzero(attempt&~accepted)) if spec['stage'] else None,
                                failed_context_fields=list(CONTEXT_FIELDS),
                                failed_context_rows=selected_rows(trace,ix,sorted({at for f in np.flatnonzero(attempt&~accepted) for at in (int(f)-1,int(f),int(f)+1) if 0<=at<len(trace)}),CONTEXT_FIELDS,cap.finite) if spec['stage'] else [],
                                legacy_fallback=int(np.count_nonzero(attempt&(c('h50_stage_legacy_fallback')==1.))) if spec['stage'] else None),
                            chronology=compact_chronology(trace,ix,fixture,natural,cap))
                        case['roles'][role]=roledata
                        # Exact guards compare complete-trace hashes. No trace is needed
                        # after its compact chronology, so keep no cross-role audio map.
                        del c,trace;mapping=maps.pop(role);mapping._mmap.close();del mapping;tracepath.unlink()
                        need(not tracepath.exists(),'Completed role trace remains')
                        write_json(out/'result.json',report)
                    case['status']='five_roles_complete_exact_bridges_and_compact_observations'
                case['owned_case_workspace_removed']=not casework.exists();need(case['owned_case_workspace_removed'],'Case workspace remains')
                report.pop('active_case_workspace',None);write_json(out/'result.json',report)
            need(preflight(args.plan)[0]==plan,'Frozen natural51 source/plan changed during execution')
            report.update(status='both_full_clips_five_roles_and_compact_observations_complete',interpretation_blocked=False)
    except BaseException as error:
        report.update(status='failure_retained_interpretation_blocked',error_type=type(error).__name__,error=str(error));raise
    finally:
        for mapping in maps.values():mapping._mmap.close()
        maps.clear();resource.setrlimit(resource.RLIMIT_CORE,core)
        report['owned_workspace_removed']=work is not None and not work.exists();write_json(out/'result.json',report)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    p=sub.add_parser('prepare');p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('execute');p.add_argument('--plan',type=Path,required=True);p.add_argument('--reviewed-plan-sha',required=True);p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Use -I -B without-O')
    (prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':main()
