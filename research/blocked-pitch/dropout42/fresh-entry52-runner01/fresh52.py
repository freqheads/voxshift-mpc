"""Three-role source-only-prepared fresh-entry52 natural ablation.

Root reviews plan before execute. Existing full04/06 input/control/zero-tail
identities stay fixed; no50/51 feature is enabled. DSP Lab owns I/O, subprocess
transport, scratch and provenance. Compact existing-field observations replace
recalculation of the previous giant all-event chronology.
"""
from pathlib import Path
import argparse
import copy
import importlib.util
import json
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
NATURAL_PLAN=OWN/'natural-chronology50-plan02/plan.json'
NATURAL_PLAN_SHA='cf92c3558fe4faa0d95aeb695ee0d6d758b250d9b3be8a3dd5b3a9972519d1c6'
PRIOR_PLAN=OWN/'natural51-plan05/plan.json'
PRIOR_PLAN_SHA='1955cd157c8e811fcb6867e8dbea752df4ebfb60b81f3fe5e6de7433c2b458a3'
PRIOR_RESULT=OWN/'natural51-run01/result.json'
PRIOR_RESULT_SHA='3020a6fb8cb29c71ffed2402ad9757fc07c450a0a24e6689b195ffa062cea939'
THIN=DROP/'natural51-runner01/natural51.py'
THIN_SHA='d07b8054d9da45fe7d9b594af5ae860ad658c9bc0a0ae611b36d293000d773cf'
CONSUMER=DROP/'fresh-entry52-consumer01'
CONSUMER_PLAN_SHA='1f144235234d1d638e5649ee860aa1a33686ac7dc24c1247dcee58d159094863'
ENGINE_SHA='1f6069815b780ac114f05f356be3f7f2d7bf8857bca436e4fb06268ed5f4e2c9'
TRACKER_SHA='244125e1278c1d916da1e2d544dd45f7021685f03510f5197ef568bb3a747b1d'
OBSERVER=CONSUMER/'observer/observer52.cpp'
OBSERVER_SHA='07c58d6120bd14ec1060bb4509bca95f861ce242557773769153367d13971547'
BRIDGE=REPO/'research/blocked-pitch/worker41/heap_bridge41.py'
BRIDGE_SHA='f810338d5f09b8a0b3133e300c33b11f7d645ffbce8ad414ae9aa091acf1fd06'
LOADING=REPO/'research/blocked-pitch/worker41/loading41.py'
LOADING_SHA='a9c241b853b591db4a02d3a2f93ad432f93437ed911a79beb6750e3827c6f08c'
SOURCE=Path('plugins/VoxShift/src')
ROLES=(dict(id='SDK-oldglobal',project='baseline',enabled=0),
       dict(id='fresh52-disabled',project='fresh52',enabled=0),
       dict(id='fresh52-enabled',project='fresh52',enabled=1))
BASE,OFF,ON=(r['id'] for r in ROLES)
BOUNDARY_OFFSETS=(-1,0,1,16,32,64,128)
ZERO_FIELDS=('h48_view_status','h48_view_requested','h48_view_synthetic','h48_view_target_hz','h48_view_target_period',
             'h48_view_confidence','h48_view_has_publication','h48_view_last_publication')


def need(ok,message):
    if not ok:raise ValueError(message)


def identity(path):
    path=Path(path);return dict(path=str(path.absolute()),sha256=sha256(path),bytes=path.stat().st_size)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def bindings():
    for path,digest in ((NATURAL,NATURAL_SHA),(NATURAL_PLAN,NATURAL_PLAN_SHA),(PRIOR_PLAN,PRIOR_PLAN_SHA),(PRIOR_RESULT,PRIOR_RESULT_SHA),
        (THIN,THIN_SHA),(CONSUMER/'source-plan.json',CONSUMER_PLAN_SHA),(CONSUMER/'src/LowLatencyVoiceEngine.h',ENGINE_SHA),
        (CONSUMER/'src/AdaptiveVoiceTracker.h',TRACKER_SHA),(OBSERVER,OBSERVER_SHA),(BRIDGE,BRIDGE_SHA),(LOADING,LOADING_SHA)):
        need(sha256(path)==digest,'Frozen fresh52 binding changed: '+str(path))
    natural=load(NATURAL,'fresh52_existing_natural50_composition');oldplan,restore,h=natural.preflight(NATURAL_PLAN)
    thin=load(THIN,'fresh52_existing_compact_field_helpers')
    bridge=load(BRIDGE,'fresh52_existing_dependency_proof');loading=load(LOADING,'fresh52_existing_inventory_helpers')
    old=json.loads(PRIOR_RESULT.read_text());prior=json.loads(PRIOR_PLAN.read_text())
    need(old['status']=='both_full_clips_five_roles_and_compact_observations_complete' and old['owned_workspace_removed'],
         'Completed exact SDK baseline observation required')
    columns=prior['common_columns']+prior['appended_columns'];need(len(columns)==len(set(columns))==243,'Existing243 schema required')
    permitted=['h48_previous_index','target_table_age_samples','source_support_oldest_age_samples']
    permitted += [c for c in columns if c.startswith('h48_old_')]
    permitted += ['h48_read_'+generation+'_'+kind+'_'+channel for generation in ('old',) for kind in ('source','target') for channel in ('l','r')]
    permitted += ['h48_read_'+kind+'_model_'+channel for kind in ('in','out') for channel in ('l','r')]
    permitted += ['h48_'+kind+'_'+channel for kind in ('correlation','reference') for channel in ('l','r')]
    permitted += [kind+'_'+channel for kind in ('model_gain','periodic','innovation','wet','output') for channel in ('l','r')]
    permitted += [c for c in columns if c.startswith('h50_old_') or c.startswith('h51_old_') and '_mean_square_' in c]
    need(len(permitted)==len(set(permitted)) and all(c in columns for c in permitted),'Explicit previous/read/gain field budget required')
    protected=[c for c in columns if c not in permitted]
    publication_projection=[name for name in thin.PUBLICATION_FIELDS if name not in permitted]
    fixtures=copy.deepcopy(oldplan['fixtures'])
    cached={c['id']:c['roles'][BASE] for c in old['cases']}
    for fixture in fixtures:
        q=cached[fixture['id']]['chronology'];entries=[e['frame'] for e in q['model_entries']]
        frames=set(f+offset for f in entries for offset in BOUNDARY_OFFSETS)
        for event in q['model_entries']:
            for channel in ('l','r'):
                at=event['channels'][channel]['final_postentry_peak_frame'];frames.update((at-1,at,at+1))
        for level in q['raw_stem_levels']:
            if level['partition']=='body':
                at=level['first_peak_frame'];frames.update((at-1,at,at+1))
        cached_publication=copy.deepcopy(q['publication_to_first_entry'])
        pubpositions=[cached_publication['fields'].index(name) for name in publication_projection]
        cached_publication['rows']=[[row[0],[row[1][pos] for pos in pubpositions]] for row in cached_publication['rows']]
        cached_publication['fields']=publication_projection
        fixture.update(baseline_first97=cached[fixture['id']]['hashes']['first97'],
            baseline_common196=cached[fixture['id']]['hashes']['common196'],
            fixed_model_entry_frames=entries,fixed_context_frames=sorted(f for f in frames if 0<=f<fixture['input']['frames']),
            cached_baseline_publication=cached_publication,cached_baseline_exposure_masks=q['exposure_masks'],
            cached_baseline_source_active_context=q['existing_source_active_context'])
    return natural,restore,h,thin,bridge,loading,oldplan,prior,columns,permitted,protected,fixtures


def prepare(args):
    natural,restore,h,thin,bridge,loading,oldplan,prior,columns,permitted,protected,fixtures=bindings()
    out=args.output.absolute();need(out.is_relative_to(OWN) and not out.exists(),'Fresh fresh52 plan child required');out.mkdir(parents=True)
    base=oldplan['projects']['natural197'];candidate=copy.deepcopy(base['source_inventory'])
    candidate['LowLatencyVoiceEngine.h']={k:identity(CONSUMER/'src/LowLatencyVoiceEngine.h')[k] for k in ('sha256','bytes')}
    projects=dict(baseline=dict(base_sdk=base['sdk'],source_inventory=base['source_inventory'],support_inventory=base['support_inventory'],header=None),
        fresh52=dict(base_sdk=base['sdk'],source_inventory=candidate,support_inventory=base['support_inventory'],header=identity(CONSUMER/'src/LowLatencyVoiceEngine.h')))
    fixed=[NATURAL,NATURAL_PLAN,PRIOR_PLAN,PRIOR_RESULT,THIN,BRIDGE,LOADING,CONSUMER/'source-plan.json',CONSUMER/'CONTRACT.md',
        CONSUMER/'src/LowLatencyVoiceEngine.h',CONSUMER/'src/AdaptiveVoiceTracker.h',OBSERVER]
    plan=dict(schema='voxshift-fresh52-three-role-plan-v1',status='source_prepared_not_compiled_or_run',recipe=identity(__file__),
        sources=[identity(p) for p in fixed],tools=toolchain(),compiler=oldplan['compiler'],flags=oldplan['flags'],
        include=oldplan['include'],header_inventory=oldplan['header_inventory'],shared_header_origin=prior['shared_header_origin'],
        projects=projects,roles=list(ROLES),fixtures=fixtures,columns=columns,permitted_columns=permitted,protected_columns=protected,
        context_fields=list(thin.CONTEXT_FIELDS),natural_zero_fields=list(ZERO_FIELDS),
        publication_projection_fields=[name for name in thin.PUBLICATION_FIELDS if name not in permitted],
        runtime=dict(rate=44100,block=128,arm=0,capture50=0,source51=0,no_external_guidance=True,analysis_only=False,
            fixture_policy='Existing full local04/06+same44100framezero suffix/framing; original accepted Drive0 controls'),
        guards=dict(baseline='ActualSDK completePCM and sealednatural50 first97 +natural51SDK common196',
            disabled='Baseline fullPCM/common243exact, TRACE0/1exact',
            enabled='All declared protected fields exact: tracker/global/gate/current/capture/newgeometry/newarrays/newrawreads; onlyprevious-selection/read/support-age/correlation/gain/dependent audio allowed',
            all_roles='wholetrace guidanceoff/naturalpublication exact; model/render/voiced coverage exact; model/filter/future/stale safety0; identical modelentry and acceptednewcapture frames',
            enabled_entry='Every nonempty original modelentry captures on thatframe and aliasesprevious=current; old/new actual source+target reads exact atentry'),
        observations=dict(no_full_chronology_recalculation=True,cached_baseline_publications_reused_only_when_protected_projection_exact=True,
            fixed_entry_context='Every oldSDKentry offsets-1/0/1/16/32/64/128, oldentry postpeaks±1 and wholebody rawstem peaks±1, sameframesallroles',
            first128='Every originalentry first128frames rawperiodic/innovation/wet/output/dry peaks/RMS and gainrange; descriptive notartifactthreshold',
            rawlevels='Full body, samezero suffix and transport rawstem peaks/RMS; ownfullprefix peak±1context',
            accepted_capture='Existing current-birth/table-observer mask exact; actualattempt seam unavailable in allSDK-onlyheaders, not zero'),
        bounds=dict(outer_seconds=180,explicit_child_seconds=30,serial=True,core_soft_limit=0),
        no_audio_or_dense_trace_retained=True,no_preview_or_reference_host=True,no_device_action=True,
        no_CPU_or_listening_or_quality_acceptance=True)
    need(all(c in protected for c in ('model_valid','render_active','voiced_weight','pitch_voiced','h48_new_id','h48_new_capture_sample',
        'h48_read_new_source_l','h48_read_new_source_r','h48_read_new_target_l','h48_read_new_target_r')),'Current/gate/newrawreads must be protected')
    shutil.copyfile(__file__,out/'fresh52.used.py');write_json(out/'plan.json',plan)
    print(json.dumps(dict(status=plan['status'],protected=len(protected),permitted=len(permitted),plan=identity(out/'plan.json'))))


def preflight(path):
    parts=bindings();natural,restore,h,thin,bridge,loading,oldplan,prior,columns,permitted,protected,fixtures=parts
    plan=json.loads(Path(path).read_text())
    need(plan['schema']=='voxshift-fresh52-three-role-plan-v1' and plan['recipe']==identity(__file__) and plan['tools']==toolchain()
        and plan['roles']==list(ROLES) and plan['flags']==oldplan['flags'] and plan['fixtures']==fixtures
        and plan['columns']==columns and plan['permitted_columns']==permitted and plan['protected_columns']==protected
        and plan['context_fields']==list(thin.CONTEXT_FIELDS) and plan['natural_zero_fields']==list(ZERO_FIELDS)
        and plan['publication_projection_fields']==[name for name in thin.PUBLICATION_FIELDS if name not in permitted],'Reviewed fresh52 plan/source policy changed')
    for item in [plan['compiler'],*plan['sources']]:need(identity(item['path'])==item,'Bound source changed')
    need(loading.inventory(Path(plan['include']))==plan['header_inventory'],'Shared include closure changed')
    return plan,parts


def exact_hash(data,index,names,h):return h.trace_hash(data,[index[name] for name in names])


def edges(mask):return np.flatnonzero(mask&~np.r_[False,mask[:-1]])


def compact(trace,index,fixture,thin,finite):
    c=lambda name:trace[:,index[name]];frames=len(trace);body=fixture['input']['body_frames']
    summaries=[];levels=[];ownpeaks=set()
    for frame in fixture['fixed_model_entry_frames']:
        stop=min(frames,frame+128);channels={}
        for channel in ('l','r'):
            stems={}
            for stem in ('dry','periodic','innovation','wet','output'):
                v=c(stem+'_'+channel)[frame:stop];peak=frame+int(np.argmax(np.abs(v)))
                stems[stem]=dict(peak=float(np.max(np.abs(v))),first_peak_frame=peak,rms=rms(v,dtype=np.float64))
            gain=c('model_gain_'+channel)[frame:stop]
            channels[channel]=dict(raw_stems=stems,gain_minimum=float(np.min(gain)),gain_maximum=float(np.max(gain)))
        summaries.append(dict(frame=frame,stop_frame=stop,channels=channels))
    for partition,a,z in (('body',0,body),('zero_suffix',body,frames),('whole_transport',0,frames)):
        for stem in ('dry','periodic','innovation','wet','output'):
            for channel in ('l','r'):
                v=c(stem+'_'+channel)[a:z];peak=a+int(np.argmax(np.abs(v)))
                levels.append(dict(partition=partition,stem=stem,channel=channel,peak=float(np.max(np.abs(v))),first_peak_frame=peak,rms=rms(v,dtype=np.float64)))
                if partition=='whole_transport':ownpeaks.update(f for f in (peak-1,peak,peak+1) if 0<=f<frames)
    coverage={}
    for partition,a,z in (('body',0,body),('zero_suffix',body,frames)):
        eligible=c('render_eligible')[a:z]==1.;model=c('model_valid')[a:z]==1.
        coverage[partition]=dict(eligible_frames=int(np.count_nonzero(eligible)),eligible_without_model=int(np.count_nonzero(eligible&~model)),
            model_valid_frames=int(np.count_nonzero(model)),render_active_frames=int(np.count_nonzero(c('render_active')[a:z]==1.)),full_voiced_weight_frames=int(np.count_nonzero(c('voiced_weight')[a:z]==1.)))
    return dict(entry_first128=summaries,raw_stem_levels=levels,coverage=coverage,
        fixed_context=dict(fields=list(thin.CONTEXT_FIELDS),rows=thin.selected_rows(trace,index,fixture['fixed_context_frames'],thin.CONTEXT_FIELDS,finite)),
        own_peak_context=dict(fields=list(thin.CONTEXT_FIELDS),rows=thin.selected_rows(trace,index,sorted(ownpeaks),thin.CONTEXT_FIELDS,finite)))


def execute(args):
    plan,parts=preflight(args.plan);natural,restore,h,thin,bridge,loading,oldplan,prior,columns,permitted,protected,fixtures=parts
    need(sha256(args.plan)==args.reviewed_plan_sha,'Root must review exact fresh52 plan')
    out=args.output.absolute();need(out.is_relative_to(OWN) and not out.exists(),'Fresh fresh52 result child required');out.mkdir(parents=True)
    report=dict(schema='voxshift-fresh52-three-role-result-v1',status='started',plan=identity(args.plan),builds=[],cases=[],
        audio_retained=False,dense_trace_retained=False,device_action=False,timing_scored=False,quality_promotion=False,interpretation_blocked=True)
    core=resource.getrlimit(resource.RLIMIT_CORE);work=None;maps={}
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(plan['include'],include);projects={}
            for name,project in plan['projects'].items():
                sdk=work/name;shutil.copytree(project['base_sdk'],sdk)
                if project['header']:shutil.copyfile(project['header']['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h')
                need(loading.inventory(sdk/SOURCE)==project['source_inventory'] and all(loading.inventory(sdk/p)==v for p,v in project['support_inventory'].items()),'Actual isolated source/support differs')
                projects[name]=sdk
            probe=work/'observer52.cpp';shutil.copyfile(OBSERVER,probe);binaries={}
            for spec in ROLES:
                project=plan['projects'][spec['project']]
                role=bridge.Role(spec['id'],projects[spec['project']],include,plan['shared_header_origin'],tuple(plan['flags']),project['source_inventory'],plan['header_inventory'],project['support_inventory'])
                for traced in (0,1):
                    name=spec['id']+'-trace'+str(traced);binary=work/name;dep=out/(name+'.d')
                    argv=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*plan['flags'],
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_TEST_APPLIED_PITCH48=1',
                        '-DVOXSHIFT_TEST_CAPTURE_REPRESENTATION50=0','-DVOXSHIFT_TEST_SOURCE_CLOCK51=0',
                        '-DVOXSHIFT_TEST_FRESH_ENTRY52='+str(spec['enabled']),'-DVOXSHIFT_DROPOUT42_TRACE='+str(traced),
                        '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
                        '-I'+str(role.sdk/SOURCE),'-I'+str(role.sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row=dict(id=name,argv=argv,status='compile_started');report['builds'].append(row);write_json(out/'result.json',report)
                    child=run_case(argv,capture_output=True,text=True,timeout=30);row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);child.check_returncode()
                    row.update(status='compiled',executable=identity(binary),dependencies=bridge.prove_dependencies(dep,role,extra_sources={probe:sha256(probe)}));binaries[(spec['id'],traced)]=binary
            for fixture in fixtures:
                with audio_workspace() as casework:
                    report['active_case_workspace']=str(casework);case=dict(id=fixture['id'],status='started',captures=[],roles={});report['cases'].append(case)
                    path=Path(fixture['original']['local_path']);expected=fixture['input']
                    need(sha256(path)==fixture['original']['local_sha256'],'Local original audio changed')
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter('always');source=np.ascontiguousarray(read_stereo(path,44100),dtype='<f4')
                    need(len(caught)==1 and len(source)==expected['body_frames'] and restore.pcm_hash(source)==expected['body_decoded_f32_sha256'],'Original decode differs')
                    transport=np.pad(source,((0,44100+(-(len(source)+44100))%128),(0,0)))
                    need(len(transport)==expected['frames'] and restore.pcm_hash(transport)==expected['decoded_f32_sha256'],'Full input/zero suffix differs')
                    hashes={};digests={}
                    for spec in ROLES:
                        role=spec['id'];pair={};tracepath=casework/(role+'.f64')
                        for traced in (0,1):
                            metapath=casework/(role+'-'+str(traced)+'.json')
                            argv=[str(binaries[(role,traced)]),'44100','128',str(tracepath) if traced else '-',str(metapath),
                                *[format(float(np.float32(v)),'.9g') for v in fixture['normalized_controls']],'110','.00035','0']
                            row=dict(role=role,trace=bool(traced),status='capture_started');case['captures'].append(row);write_json(out/'result.json',report)
                            output=render_float32(argv,transport,timeout=30);m=json.loads(metapath.read_text());digest=restore.pcm_hash(output);pair[traced]=digest
                            row.update(metadata=m,complete_PCM_sha256=digest)
                            need(output.shape==transport.shape and m['rate']==44100 and m['block']==128 and m['frames']==len(transport)
                                and m['latency_samples']==0 and m['timed'] is False and m['handoff48_arm']==0 and m['handoff48_compile_enabled']==1
                                and m['capture_representation50_compile_enabled']==0 and m['capture_stage50_available']==0 and m['source_clock51_compile_enabled']==0
                                and m['fresh_entry52_compile_enabled']==spec['enabled'] and m['natural51_readonly'] is True and m['synthetic_guidance_allowed'] is False
                                and m['trace_enabled'] is bool(traced) and m['trace_rows']==(len(transport) if traced else 0)
                                and m['trace_columns']==columns and m['trace_column_count']==243
                                and np.asarray(m['normalized_controls'],dtype='<f4').tobytes()==np.asarray(fixture['normalized_controls'],dtype='<f4').tobytes(),
                                'Fresh52 exact role/control/transport metadata differs')
                            need(m['fp_environment']['caller_controls_preserved'] and m['fp_environment']['callback_controls_stable'],'FP lifecycle differs')
                            if role in (BASE,OFF):need(digest==fixture['expected_PCM'],'SDK or fresh52 macro0 differs from actualSDK fullPCM')
                            if traced:
                                need(pair[0]==pair[1] and tracepath.stat().st_size==len(transport)*243*8,'TRACE pair/dimensions differ')
                                maps[role]=np.memmap(tracepath,dtype='=f8',mode='r',shape=(len(transport),243))
                            row['status']='capture_complete';del output
                        digests[role]=pair[1];trace=maps[role];index={name:i for i,name in enumerate(columns)};c=lambda name:trace[:,index[name]]
                        zeros={name:bool(np.all(c(name)==0.)) for name in ZERO_FIELDS}
                        natural_bits={name:bool(np.array_equal(c('h48_effective_'+name).view('u8'),c('h48_arbitrated_'+name).view('u8'))) for name in ('updated','sample','samples_seen','hz','period','confidence','ready','voiced')}
                        natural_flags={name:bool(np.array_equal(c('h48_effective_'+name),c('h48_natural_'+name))) for name in ('confirmed','provisional')}
                        need(all(zeros.values()) and all(natural_bits.values()) and all(natural_flags.values()),'Wholetrace natural publication semantics differ')
                        need(np.all(c('h50_stage_available')==0.) and np.all(c('h51_clock_available')==0.)
                            and np.isnan(c('h51_new_source_phase')).all() and np.isnan(c('h51_old_source_phase')).all(),'Unavailable50/51 observer fields differ')
                        birth=(c('h48_new_valid')==1.)&(c('h48_new_capture_sample')==c('frame'))
                        entries=[int(f) for f in edges(c('model_valid')==1.)]
                        safety={name:float(np.max(c(name))) for name in ('model_failures','filter_failures','future_read_attempts','stale_read_attempts')}
                        summary=compact(trace,index,fixture,thin,natural.finite)
                        hashes[role]=dict(common243=h.trace_hash(trace,list(range(243))),first97=h.trace_hash(trace,list(range(97))),common196=h.trace_hash(trace,list(range(196))),
                            protected=exact_hash(trace,index,protected,h),publication_projection=exact_hash(trace,index,plan['publication_projection_fields'],h),
                            accepted_capture_mask=h.trace_hash(np.asarray(birth,dtype=np.float64).reshape(-1,1),[0]))
                        state=dict(status='guarding',complete_PCM_sha256=digests[role],hashes=hashes[role],wholetrace_guidance_zero=zeros,
                            natural_estimate_bits=natural_bits,natural_flags=natural_flags,numerical_safety=safety,accepted_captures=int(np.count_nonzero(birth)),
                            actual_attempts=dict(available=False,meaning='Existing SDK-only observer has no tentative-attempt seam; unavailable is not zero'),
                            model_entry_frames=entries,observations=summary)
                        case['roles'][role]=state
                        need(all(v==0. for v in safety.values()),'Fresh52 numerical safety failure')
                        need(np.array_equal(birth,c('h50_capture_tables_available')==1.) and entries==fixture['fixed_model_entry_frames'],'Accepted table/modelentry clocks differ')
                        if role==BASE:
                            need(hashes[role]['first97']==fixture['baseline_first97'] and hashes[role]['common196']==fixture['baseline_common196'],'SDK trace differs from sealed baseline')
                        elif role==OFF:need(hashes[role]['common243']==hashes[BASE]['common243'],'Fresh52 macro0 common243 differs from baseline')
                        else:
                            need(hashes[role]['protected']==hashes[BASE]['protected'] and hashes[role]['accepted_capture_mask']==hashes[BASE]['accepted_capture_mask'],'Fresh52 protected or capture fields differ')
                            need(len(entries)>0 and all(birth[f] for f in entries),'Entry alias coverage is empty or lacks sameframe capture')
                            alias=all(c('h48_previous_index')[f]==c('h48_current_index')[f] for f in entries)
                            reads=all(c('h48_read_new_'+kind+'_'+channel)[f]==c('h48_read_old_'+kind+'_'+channel)[f] for f in entries for kind in ('source','target') for channel in ('l','r'))
                            state['enabled_entry_alias']=dict(entries=len(entries),all_previous_current_equal=alias,all_old_new_raw_reads_equal=reads)
                            need(alias and reads,'Fresh52 entry failed to use newly accepted generation on both read sides')
                        state['status']='guards_and_compact_observations_complete'
                        del c,trace;mapping=maps.pop(role);mapping._mmap.close();del mapping;tracepath.unlink();need(not tracepath.exists(),'Completed role trace remains')
                        write_json(out/'result.json',report)
                    need(len({v['hashes']['publication_projection'] for v in case['roles'].values()})==1,'Publication projection changed')
                    case['cached_baseline_publications']=fixture['cached_baseline_publication'];case['cached_baseline_publication_reuse']='Only declared protected publicationfields reused, fullprojection exact allroles; admission/modelentryframes exact; existing saved baseline rows reused, not resynthesized'
                    case['status']='three_roles_complete_exact_guards_and_compact_observations'
                case['owned_case_workspace_removed']=not casework.exists();need(case['owned_case_workspace_removed'],'Clip scratch remains')
                report.pop('active_case_workspace',None);write_json(out/'result.json',report)
            need(preflight(args.plan)[0]==plan,'Fresh52 source/plan changed before completion')
            report.update(status='both_full_clips_three_roles_and_compact_observations_complete',interpretation_blocked=False)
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
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Use-I-B without-O')
    (prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':main()
