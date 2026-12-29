"""Three-role controlled55 adapter over the frozen physical54 fixture/gates.

prepare is source/metadata only. Root reviews its exact plan before execute.
DSP Lab owns workspaces, process transport, rendering and provenance. No audio,
device or timing work occurs during prepare. No natural recordings are used.
"""
from pathlib import Path
import argparse, copy, hashlib, importlib.util, json, resource, shutil, sys
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, write_json
from dsp_lab.signals import time_axis
from dsp_lab.workspace import audio_workspace, run_case

HERE=Path(__file__).resolve().parent; DROP=HERE.parent; REPO=DROP.parents[2]
OWN=REPO/'evidence/blocked-pitch/dropout42'; SOURCE=Path('plugins/VoxShift/src')
PILOT=DROP/'physical54-runner01/pilot54.py'
PILOT_SHA='71f097e483082cd7a7ceba90166626d2f7cd2abf4237aad9440b2cc13fabc65a'
P54=OWN/'physical54-plan01/plan.json'; P54_SHA='661264299afc26ca7d1fd5c32fdfab6f7d1fd9db79485e336d2dcf40b6ded95c'
R54=OWN/'physical54-run01/result.json'
CONSUMER=DROP/'physical-phase55-consumer01'
P55=CONSUMER/'source-plan.json'; P55_SHA='38d242de4287d5e671cb4b33877045e3438c3f0231ac8e82f30daa5165482879'
ROLES=(dict(id='physical54-on',project='physical54',observe55=0,integrated55=0),
       dict(id='integrated55-off',project='physical55',observe55=1,integrated55=0),
       dict(id='integrated55-on',project='physical55',observe55=1,integrated55=1))
BASE,OFF,ON=(x['id'] for x in ROLES)


def need(ok,message):
    if not ok: raise ValueError(message)


def identity(path):
    p=Path(path);return dict(path=str(p.absolute()),sha256=sha256(p),bytes=p.stat().st_size)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m


def bindings():
    for path,digest in ((PILOT,PILOT_SHA),(P54,P54_SHA),(P55,P55_SHA)):
        need(sha256(path)==digest,'Frozen controlled55 binding changed: '+str(path))
    pilot=load(PILOT,'controlled55_frozen_physical54_adapter');parts=pilot.bindings()
    control,cap,n,b,bridge,old,columns,protected,gen,sourceinv,tools,physical,pcm=parts
    d55=json.loads(P55.read_text());plan54=json.loads(P54.read_text());result54=json.loads(R54.read_text())
    need(result54['status']=='one_script_physical_phase_and_unfitted_guards_complete'
        and result54['owned_workspace_removed'],'Completed actual54 pilot required')
    for key in ('engine','tracker','policy','contract','control_plan','witness_source','observer_generator','literal_frozen54_observer_derivative'):
        need(identity(d55[key]['path'])==d55[key],'Source55 identity changed: '+key)
    observer=load(CONSUMER/'observer55.py','controlled55_readonly_observer_extension')
    need(observer.source(pilot.OBSERVER.read_text())==(CONSUMER/'observer55.cpp').read_text(),'Observer55 is not literal280 extension')
    return pilot,parts,d55,plan54,result54,observer


def prepare(args):
    pilot,parts,d55,p54,r54,observer=bindings()
    out=args.output.absolute();need(out.is_relative_to(OWN) and not out.exists(),'Fresh controlled55 plan child required');out.mkdir(parents=True)
    inventory=copy.deepcopy(p54['candidate_source_inventory'])
    inventory['LowLatencyVoiceEngine.h']={k:d55['engine'][k] for k in ('sha256','bytes')}
    inventory.pop('PhysicalPhaseBirth54.h')
    inventory['PhysicalPhaseBirth55.h']={k:d55['policy'][k] for k in ('sha256','bytes')}
    plan=copy.deepcopy(p54)
    plan.update(schema='voxshift-controlled55-three-role-plan-v1',status='source_prepared_not_compiled_or_run',
        recipe=identity(__file__),frozen54_plan=identity(P54),frozen54_result=identity(R54),source55_plan=identity(P55),
        roles=list(ROLES),candidate55_source_inventory=inventory,candidate55_header=d55['engine'],candidate55_policy=d55['policy'],
        observer=identity(CONSUMER/'observer55.cpp'),observer_generator=identity(CONSUMER/'observer55.py'),
        common280_columns=p54['common_columns']+p54['appended_columns'],appended55_columns=observer.FIELDS,
        baseline_complete_PCM_sha256=r54['roles']['physical54']['complete_PCM_sha256'],
        retained_frozen51_steady_guard=dict(relative_limit=.001,source=identity(R54),
            field='steady_checks: role=frozen51, support/channel, baseline110_magnitude',
            purpose='Original direct gate; same-run54 comparison is additional and cannot compound tolerances'),
        original_phase_state_guard=copy.deepcopy(p54['phase_state_guard']),
        preservation=dict(baseline='Actual54-on completePCM exactly equals retained54 result',
            disabled='54-on versus55-off completePCM/common280 exactly equal; TRACE0/1 exact for each role',
            active='Original54 protected231/source/cache/coverage/safety guards; original110 phase/increment/reader/critical-birth and0.1percent steady magnitude thresholds unchanged'),
        no_quality_CPU_default_or_production_acceptance=True,no_private_audio_or_device=True)
    need(len(plan['common280_columns'])==280 and len(observer.FIELDS)==32,'Exact280+32 schema required')
    write_json(out/'plan.json',plan);shutil.copyfile(__file__,out/'control55.used.py')
    print(json.dumps(identity(out/'plan.json')))


def preflight(path):
    pilot,parts,d55,p54,r54,observer=bindings();plan=json.loads(Path(path).read_text())
    need(plan['schema']=='voxshift-controlled55-three-role-plan-v1' and plan['recipe']==identity(__file__)
        and plan['source55_plan']==identity(P55) and plan['frozen54_plan']==identity(P54)
        and plan['frozen54_result']==identity(R54) and plan['roles']==list(ROLES)
        and plan['fixture']==p54['fixture'] and plan['normalized_controls']==p54['normalized_controls']
        and plan['phase_state_guard']==p54['phase_state_guard'] and plan['steady_functional_guard']==p54['steady_functional_guard']
        and plan['protected_columns']==p54['protected_columns'] and plan['appended55_columns']==observer.FIELDS,'Reviewed controlled55 plan changed')
    for key in ('observer','observer_generator','candidate_header','candidate_policy','candidate55_header','candidate55_policy','supplemental_shared_header'):
        need(identity(plan[key]['path'])==plan[key],'Bound controlled55 source changed: '+key)
    return plan,(pilot,parts,d55,p54,r54,observer)


def execute(args):
    plan,allparts=preflight(args.plan);pilot,parts,d55,p54,r54,observer=allparts
    control,cap,n,b,bridge,old,columns,protected,gen,sourceinv,tools,physical,pcm=parts
    need(sha256(args.plan)==args.reviewed_plan_sha,'Root must review exact controlled55 plan')
    out=args.output.absolute();need(out.is_relative_to(OWN) and not out.exists(),'Fresh controlled55 result child required');out.mkdir(parents=True)
    report=dict(schema='voxshift-controlled55-result-v1',status='started',plan=identity(args.plan),builds=[],captures=[],roles={},
        interpretation_blocked=True,timing_scored=False,quality_promotion=False,device_action=False,audio_retained=False,dense_trace_retained=False)
    core=resource.getrlimit(resource.RLIMIT_CORE);work=None;maps={};baseline_trace=None
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(plan['include'],include)
            shutil.copyfile(plan['supplemental_shared_header']['path'],include/'dsp_lab/runtime_harmonic_phase_alignment.hpp')
            need(b.inventory(include)==plan['header_inventory'],'Actual shared header closure differs')
            projects={};inventories={}
            for name in ('physical54','physical55'):
                sdk=work/name;shutil.copytree(plan['base_project']['sdk'],sdk)
                key='candidate' if name=='physical54' else 'candidate55'
                shutil.copyfile(plan[key+'_header']['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h')
                shutil.copyfile(plan[key+'_policy']['path'],sdk/SOURCE/('PhysicalPhaseBirth54.h' if name=='physical54' else 'PhysicalPhaseBirth55.h'))
                inv=plan['candidate_source_inventory' if name=='physical54' else 'candidate55_source_inventory']
                need(b.inventory(sdk/SOURCE)==inv and all(b.inventory(sdk/p)==v for p,v in plan['base_project']['support_inventory'].items()),'Actual isolated source/support differs')
                projects[name]=sdk;inventories[name]=inv
            probe=work/'controlled55.cpp';shutil.copyfile(plan['observer']['path'],probe);binaries={}
            for spec in ROLES:
                role=bridge.Role(spec['id'],projects[spec['project']],include,plan['shared_header_origin'],tuple(plan['flags']),inventories[spec['project']],plan['header_inventory'],plan['base_project']['support_inventory'])
                for traced in (0,1):
                    name=spec['id']+'-trace'+str(traced);binary=work/name;dep=out/(name+'.d')
                    argv=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*plan['flags'],
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_TEST_APPLIED_PITCH48=1','-DVOXSHIFT_TEST_CAPTURE_REPRESENTATION50=1','-DVOXSHIFT_TEST_SOURCE_CLOCK51=1',
                        '-DVOXSHIFT_OBSERVE_PHYSICAL_PHASE54=1','-DVOXSHIFT_TEST_PHYSICAL_PHASE54=1',
                        '-DVOXSHIFT_OBSERVE_INTEGRATED_PHASE55='+str(spec['observe55']),'-DVOXSHIFT_TEST_INTEGRATED_PHASE55='+str(spec['integrated55']),
                        '-DVOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54=0','-DVOXSHIFT_TEST_FRESH_ENTRY52=0','-DVOXSHIFT_TEST_RELEASED_ENTRY53=0','-DVOXSHIFT_DROPOUT42_TRACE='+str(traced),
                        '-isystem',plan['compiler_system_include'],'-I'+str(role.sdk/SOURCE),'-I'+str(role.sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row=dict(id=name,argv=argv,status='compile_started');report['builds'].append(row);write_json(out/'result.json',report)
                    child=run_case(argv,capture_output=True,text=True,timeout=30);row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);child.check_returncode()
                    row.update(status='compiled',binary=identity(binary),dependencies=bridge.prove_dependencies(dep,role,extra_sources={probe:sha256(probe)}));binaries[(spec['id'],traced)]=binary
            source=n.source_audio(plan['fixture'],None);transport=np.pad(source,((0,plan['fixture']['padding_frames']),(0,0)))
            report['input_complete_f32_sha256']=hashlib.sha256(np.ascontiguousarray(transport,dtype='<f4').tobytes()).hexdigest()
            need(report['input_complete_f32_sha256']==r54['input_complete_f32_sha256'],'Original scripted input differs')
            baseline_protected=None;baseline_common=None;baseline_pcm=None;baseline_cache=None;steady=[]
            metrics=cap.load(cap.HELPERS['metrics'][0],'controlled55_existing_fixed_projection')
            phase55=55.*time_axis(44100,plan['fixture']['frames']);bases={}
            expected=plan['common280_columns']+plan['appended55_columns']
            for spec in ROLES:
                name=spec['id'];tracepath=work/(name+'.f64');pair={}
                for traced in (0,1):
                    meta_path=work/(name+'-'+str(traced)+'.json')
                    argv=[str(binaries[(name,traced)]),'44100','128',str(tracepath) if traced else '-',str(meta_path),
                          *[format(float(np.float32(v)),'.9g') for v in plan['normalized_controls']],'110','.00035','3']
                    row=dict(role=name,trace=bool(traced),argv=argv,status='capture_started');report['captures'].append(row);write_json(out/'result.json',report)
                    audio=render_float32(argv,transport,timeout=30);meta=json.loads(meta_path.read_text());pair[traced]=hashlib.sha256(np.ascontiguousarray(audio,dtype='<f4').tobytes()).hexdigest()
                    row.update(metadata=meta,complete_PCM_sha256=pair[traced])
                    need(audio.shape==transport.shape and meta['rate']==44100 and meta['block']==128 and meta['frames']==len(transport)
                         and meta['latency_samples']==0 and meta['timed'] is False and meta['handoff48_arm']==3
                         and meta['handoff48_compile_enabled']==1 and meta['capture_representation50_compile_enabled']==1
                         and meta['source_clock51_compile_enabled']==1 and meta['physical54_clock_enabled']==1 and meta['physical54_observe_enabled']==1
                         and meta['integrated55_compile_enabled']==spec['integrated55'] and meta['integrated55_observe_enabled']==spec['observe55']
                         and meta['trace_enabled'] is bool(traced) and meta['trace_columns']==expected and meta['trace_column_count']==312
                         and meta['trace_rows']==(len(transport) if traced else 0)
                         and np.asarray(meta['normalized_controls'],dtype='<f4').tobytes()==np.asarray(plan['normalized_controls'],dtype='<f4').tobytes(),'Controlled55 role/control/schema differs')
                    need(meta['fp_environment']['caller_controls_preserved'] and meta['fp_environment']['callback_controls_stable'],'FP lifecycle failed')
                    if traced:
                        need(pair[0]==pair[1] and tracepath.stat().st_size==len(transport)*312*8,'TRACE pair/dimensions differ')
                        maps[name]=np.memmap(tracepath,dtype='=f8',mode='r',shape=(len(transport),312))
                    row['status']='capture_complete';del audio
                trace=maps[name];ix={key:i for i,key in enumerate(expected)};c=lambda key:trace[:,ix[key]]
                hashes=dict(common243=cap.trace_hash(trace,list(range(243))),common280=cap.trace_hash(trace,list(range(280))),protected231=cap.trace_hash(trace,[ix[key] for key in protected]))
                cache=cap.trace_hash(trace,[ix[key] for key in plan['cache_exact_columns']])
                coverage={key:bool(np.all(c(key)[11025:220500]==1.)) for key in plan['coverage']['required_one']}
                safety={key:float(np.max(c(key))) for key in plan['numerical_safety_zero']}
                state=dict(status='guarding',hashes=hashes,complete_PCM_sha256=pair[1],cache_hash=cache,coverage=coverage,safety=safety);report['roles'][name]=state
                need(all(coverage.values()) and all(value==0. for value in safety.values()),'Coverage or numerical safety failed')
                need(np.array_equal(c('frame'),np.arange(len(trace))) and np.array_equal(c('observation_samples'),np.arange(1,len(trace)+1)),'Source sample clock differs')
                need(np.all(c('h54_observe_available')==1.) and np.all(c('h54_clock_available')==1.) and np.all(c('h54_common_fft_scale')==2048.),'Physical54 availability/scale differs')
                need(np.all(c('h55_observe_available')==spec['observe55']) and np.all(c('integrated55_compile_enabled')==spec['integrated55']),'Integrated55 role availability differs')
                if name==BASE:
                    need(pair[1]==plan['baseline_complete_PCM_sha256'],'Actual54-on output differs from retained54 pilot')
                    need(hashes['common243']==r54['roles']['physical54']['hashes']['common243'] and hashes['protected231']==r54['roles']['physical54']['hashes']['protected231'] and cache==r54['roles']['physical54']['cache_hash'],'Actual54 common/source/cache bridge differs from retained54 pilot')
                    baseline_protected=hashes['protected231'];baseline_common=hashes['common280'];baseline_pcm=pair[1];baseline_cache=cache
                else:
                    need(hashes['protected231']==baseline_protected,'Original protected231 source/gain/innovation/global/gate guard failed')
                    need(cache==baseline_cache,'Fixed lowtone actual target coefficient cache differs')
                    if name==OFF:need(pair[1]==baseline_pcm and hashes['common280']==baseline_common,'Disabled55 bridge differs from actual54-on')
                accepted=(c('h48_new_valid')==1.)&(c('h48_new_capture_sample')==c('frame'))
                need(np.any(accepted) and np.array_equal(accepted,c('h50_stage_accepted')==1.),'Accepted capture ledger differs')
                phase,_=pilot.phase_metrics(trace,ix,plan,name);state['phase_continuity']=phase
                # The legacy helper's aggregate switch knows only its own ON
                # role name. These three clock-on roles must each pass ALLrows.
                passed=len(phase)==4 and all(row['passed'] for row in phase)
                critical=np.zeros(len(trace),dtype=bool)
                for support in plan['phase_state_guard']['anchors']:critical[support['frame']:support['stop_frame']]=True
                status=c('h54_new_birth_status');critical_births=accepted&critical
                qualified=status[accepted]==0.;delta=c('h54_new_birth_delta_coordinate')[accepted]
                seeded=c('output_phase')[accepted]+np.where(qualified,delta,0.);seeded-=np.floor(seeded)
                need(np.array_equal(c('h54_new_target_carrier')[accepted],seeded),'Target birth carrier differs from causal seed/delta')
                for generation in ('new','old'):
                    valid=c('h48_'+generation+'_valid')==1.;carrier=c('h54_'+generation+'_target_carrier')[valid]
                    need(np.isfinite(carrier).all() and np.all(carrier>=0.) and np.all(carrier<1.),'Valid target carrier outside[0,1)')
                state['birth_status_counts']={str(int(value)):int(np.count_nonzero(status[accepted]==value)) for value in np.unique(status[accepted])}
                state['critical_births']=dict(count=int(np.count_nonzero(critical_births)),qualified=int(np.count_nonzero(status[critical_births]==0.)),unqualified_frames=[int(f) for f in np.flatnonzero(critical_births&(status!=0.))])
                need(np.any(critical_births) and not state['critical_births']['unqualified_frames'] and passed,'Original110 phase/increment/reader/critical-birth guard failed')
                if spec['observe55']:
                    need(np.all(c('h55_new_birth_metadata_available')[accepted]==1.),'Natural-safe birth metadata unavailable')
                    state['integrated55_births']=[dict(frame=int(f),values={key:cap.finite(trace[f,ix[key]]) for key in plan['appended55_columns'] if key.startswith('h55_new_')}) for f in np.flatnonzero(accepted)]
                raw=[]
                for stem in ('dry','periodic','innovation','wet','output'):
                    values=np.column_stack((c(stem+'_l')[:plan['fixture']['frames']],c(stem+'_r')[:plan['fixture']['frames']]))
                    for event in plan['fixed_events']:
                        a,z=event['start_frame'],event['stop_frame']
                        raw.append(dict(stem=stem,event=event['id'],raw_projection=metrics._projection(values,phase55,a,z,(1,2,4),'event-'+event['id'],bases)))
                    if stem=='wet':
                        for support in plan['steady_supports']:
                            a,z=support['start_frame'],support['stop_frame']
                            projection=metrics._projection(values,phase55,a,z,(1,2,4),'steady-'+support['id'],bases)
                            for channel in (0,1):
                                steady.append(dict(role=name,support=support['id'],channel=channel,magnitude=projection['channels'][channel]['magnitudes'][1]))
                state['raw_fixed_event_projections']=raw
                state['raw_levels']={stem:dict(peak=[float(np.max(np.abs(c(stem+'_'+channel)[:plan['fixture']['frames']]))) for channel in ('l','r')],
                    rms=[float(np.sqrt(np.mean(c(stem+'_'+channel)[:plan['fixture']['frames']]**2))) for channel in ('l','r')]) for stem in ('dry','periodic','innovation','wet','output')}
                state['status']='guards_and_observations_complete';del c,trace;mapping=maps.pop(name);mapping._mmap.close();del mapping;tracepath.unlink();write_json(out/'result.json',report)
            reference={(x['support'],x['channel']):x['magnitude'] for x in steady if x['role']==BASE}
            frozen51={(x['support'],x['channel']):x['baseline110_magnitude'] for x in r54['steady_checks'] if x['role']=='frozen51'}
            need(len(frozen51)==6,'Original frozen51 support/channel magnitude references unavailable')
            for x in steady:
                key=(x['support'],x['channel'])
                x['relative_error']=abs(x['magnitude']-reference[key])/reference[key]
                x['retained_frozen51_magnitude']=frozen51[key]
                x['relative_error_vs_retained_frozen51']=abs(x['magnitude']-frozen51[key])/frozen51[key]
                x['passed']=x['relative_error']<=.001 and x['relative_error_vs_retained_frozen51']<=.001
            report['steady_checks']=steady;need(all(x['passed'] for x in steady),'Original0.1percent steady magnitude guard failed')
            need(preflight(args.plan)[0]==plan,'Controlled55 plan/source changed before completion')
            report.update(status='controlled55_original_fixture_and_guards_complete',interpretation_blocked=False)
    except BaseException as error:
        report.update(status='failure_retained_interpretation_blocked',error_type=type(error).__name__,error=str(error));raise
    finally:
        for mapping in maps.values():mapping._mmap.close()
        maps.clear();resource.setrlimit(resource.RLIMIT_CORE,core);report['owned_workspace_removed']=work is not None and not work.exists();write_json(out/'result.json',report)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    p=sub.add_parser('prepare');p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('execute');p.add_argument('--plan',type=Path,required=True);p.add_argument('--reviewed-plan-sha',required=True);p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Use-I-B without-O');(prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':main()
