"""Thin controlled source-clock study; execute only after root plan review.

Reuses the frozen prediction60 synthetic input/metric adapter and maintained
DSP Lab Float transport, build process bounds, provenance and workspaces.
"""
from pathlib import Path
import argparse, copy, hashlib, importlib.util, json, resource, shutil
import signal, sys, time
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[3]
OWN=ROOT/'evidence/blocked-pitch/dropout42';SOURCE=Path('plugins/VoxShift/src')
ANCESTRY=OWN/'prediction60-completion-plan06/plan.json'
PREVIOUS=OWN/'prediction60-completion-run02/result.json'
ARCHIVE=ANCESTRY.parent/'experiment60.used.py'
SOURCE_PLAN=HERE/'source-plan.json'
SOURCE_PLAN_SHA='a8b91bd459071130ad07ed8d4bcaeb3454bf515f134938ab5c9fb696740d5b57'
ROLES=[dict(id='literal2cd',selector=0,candidate=False),dict(id='newOFF0',selector=0,candidate=True),dict(id='newON1',selector=1,candidate=True)]
WIDTHS=(441,882,2205);CONTINUITY_WIDTHS=(441,2205)
DEPENDENT=['model_gain_l','model_gain_r']+[stem+'_'+ch for stem in ('periodic','innovation','wet','output')for ch in ('l','r')]
DEPENDENT += ['h56_'+name+'_'+ch for name in ('correlation','reference','read_new_source','read_old_source','read_in_model')for ch in ('l','r')]
TARGET_READS=['h56_read_'+which+'_target_'+ch for which in ('new','old')for ch in ('l','r')]+['h56_read_out_model_'+ch for ch in ('l','r')]


def need(ok,message):
    if not ok:raise ValueError(message)


def ident(path):
    path=Path(path).resolve();return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def adapters():
    adapter=load(ARCHIVE,'clock63_frozen_prediction60_helpers')
    # The frozen file lives in evidence; bind its unchanged helper resource
    # constants to their original research locations before loading modules.
    adapter.DROP=ROOT/'research/blocked-pitch/dropout42'
    adapter.FULL=adapter.DROP/'production-released-entry56-vocals'
    adapter.TRANSIENT=adapter.DROP/'transient57';adapter.OLD=adapter.DROP/'target-power58'
    return adapter,adapter.modules()


def digest(values):return hashlib.sha256(np.ascontiguousarray(values).tobytes()).hexdigest()


def prepare(args):
    need(sha256(SOURCE_PLAN)==SOURCE_PLAN_SHA,'Reviewed source-clock source plan required')
    s=json.loads(SOURCE_PLAN.read_text());base=json.loads(ANCESTRY.read_text());old=json.loads(PREVIOUS.read_text())
    need(sha256(ANCESTRY)==s['controlled_fixtures']['plan']['sha256'] and sha256(PREVIOUS)==s['controlled_fixtures']['result']['sha256'],'Frozen fixture ancestry required')
    need(toolchain()==base['tools'],'Pinned tools316 required')
    a,m=adapters();need(m['inv'].inventory(Path(base['source_snapshot']))==base['baseline_inventory']
        and m['inv'].inventory(Path(base['include']))==base['header_inventory'],'Frozen current source/runtime closure changed')
    for item in (s['candidate'],s['observer'],s['observer_generator'],s['contract'],s['prospective_plan'],s['clock_columns']):need(ident(item['path'])==item,'Reviewed source/observer changed')
    out=args.output.resolve();need(out.is_relative_to(OWN)and not out.exists(),'Fresh owned controlled plan required');out.mkdir()
    freeze=out/'freeze';freeze.mkdir();shutil.copytree(base['source_snapshot'],freeze/'source');shutil.copytree(base['include'],freeze/'include')
    shutil.copyfile(s['candidate']['path'],freeze/'LowLatencyVoiceEngine.h');shutil.copyfile(s['observer']['path'],freeze/'observer63.cpp')
    candidate_inventory=copy.deepcopy(base['baseline_inventory']);candidate_inventory['LowLatencyVoiceEngine.h']={k:s['candidate'][k]for k in ('sha256','bytes')}
    references={row['id']:dict(capture=next(c for c in row['captures']if c['role']=='literal2cd'),state=row['roles']['literal2cd'],input=row['input'])for row in old['synthetic']}
    for fixture in base['synthetic']:
        _,transport=a.synthetic_input(fixture);need(digest(transport)==references[fixture['id']]['input']['sha256'],'Original synthetic input bytes changed');del transport
    need(len(DEPENDENT)==20 and len(set(DEPENDENT))==20 and tuple(m['levels'].LEVEL_WINDOWS)==CONTINUITY_WIDTHS,'Explicit dependency/supported-width schema required')
    smoke=a.smoke_checks(base['columns'],m);write_json(out/'metric-schema-smoke.json',smoke)
    bindings=[Path(__file__),SOURCE_PLAN,ANCESTRY,PREVIOUS,ARCHIVE,HERE/'src/LowLatencyVoiceEngine.h',HERE/'observer63.py',HERE/'observer63.cpp',HERE/'clock-columns.json',HERE/'CONTRACT.md',HERE/'PROSPECTIVE_PLAN.md']
    bindings += [Path(x['path'])for x in base['sources'] if Path(x['path']).name not in ('experiment60.py','LowLatencyVoiceEngine.h','source-plan.json','CONTRACT.md','observer60.py','observer60.cpp')]
    p=dict(schema='voxshift-current-source-clock-controlled-plan-v1',status='prepared_no_compile_host_or_audio_file_read',recipe=ident(__file__),
        inputs=[ident(path)for path in dict.fromkeys(bindings)],tools=toolchain(),source_plan=ident(SOURCE_PLAN),
        source_snapshot=str(freeze/'source'),baseline_inventory=base['baseline_inventory'],candidate=ident(freeze/'LowLatencyVoiceEngine.h'),candidate_inventory=candidate_inventory,
        include=str(freeze/'include'),header_inventory=base['header_inventory'],runtime_source_commit=base['runtime_source_commit'],flags=base['flags'],
        compiler=base['compiler'],compiler_system_include=base['compiler_system_include'],base_sdk=base['base_sdk'],support_inventory=base['support_inventory'],
        probe=ident(freeze/'observer63.cpp'),columns=base['columns'],clock_columns=json.loads((HERE/'clock-columns.json').read_text())['columns'],
        roles=ROLES,TRACE=[0,1],FP=base['FP'],fixtures=base['synthetic'],references=references,controls=base['fixtures'][0]['normalized_controls'],
        protected_columns=[name for name in base['columns']if name not in DEPENDENT],dependent_columns=DEPENDENT,target_read_columns=TARGET_READS,
        identity_changes={'1':.5,'2':.5},builds=6,primary_captures=12,identity_captures=3,total_captures=15,
        bounds=dict(outer_seconds=180,compile_seconds=30,render_seconds=30,serial=True),metric_schema_smoke=ident(out/'metric-schema-smoke.json'),
        recurrence='Direct pre/post captured-Hz addition/wrap; surviving valid slots once, newborn seed exact post-global input phase, alias and zero-tail release observed. No elapsed-time product.',
        required_nonempty_paths=['surviving_valid_slot','newborn_seed','newborn_next_tick','aliased_valid_current_previous','suppressed_reads_valid_slot'],
        unexercised_paths='Retunes, rejected captures and midstream reset counts retained; zero count is unqualified, never invented as passing.',
        no_private_audio=True,no_listening_key=True,no_device=True,no_CPU_claim=True,no_default_or_quality_promotion=True,
        cleanup='DSP Lab-owned complete source/build/runtime/PCM/trace/sidecar/table scratch removed after detached scalar extraction, including failures; no listening exports')
    shutil.copyfile(__file__,out/'controlled63.used.py');write_json(out/'plan.json',p);print(json.dumps(ident(out/'plan.json')))


def build_role(p,role,work,out,m,remaining,report,save):
    sdk=work/role['id'];shutil.copytree(p['base_sdk'],sdk);shutil.rmtree(sdk/SOURCE);shutil.copytree(p['source_snapshot'],sdk/SOURCE)
    if role['candidate']:shutil.copyfile(p['candidate']['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h')
    inventory=p['candidate_inventory']if role['candidate']else p['baseline_inventory']
    need(m['inv'].inventory(sdk/SOURCE)==inventory and all(m['inv'].inventory(sdk/k)==v for k,v in p['support_inventory'].items()),'Actual source/support differs')
    binding=m['dependencies'].Role(role['id'],sdk,work/'include',p['runtime_source_commit'],tuple(p['flags']),inventory,p['header_inventory'],p['support_inventory']);binaries={}
    for traced in p['TRACE']:
        binary=work/(role['id']+'-'+str(traced));dep=out/(binary.name+'.d');probe=work/'observer63.cpp'
        argv=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*p['flags'],
            '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_REENTRY56_TRACE='+str(traced),'-DVOXSHIFT_TEST_GENERATION_SOURCE_CLOCK='+str(role['selector']),
            '-isystem',p['compiler_system_include'],'-I'+str(sdk/SOURCE),'-I'+str(sdk/'framework'),'-I'+str(work/'include'),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
        row=dict(id=binary.name,argv=argv);report['builds'].append(row);save();child=run_case(argv,timeout=remaining(30),capture_output=True,text=True)
        row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);save();child.check_returncode()
        row.update(binary_sha256=sha256(binary),dependencies=m['dependencies'].prove_dependencies(dep,binding,extra_sources={probe:sha256(probe)}));save();binaries[traced]=binary
    return binaries


def capture(p,binary,role,controls,transport,traced,path,remaining):
    meta=Path(str(path)+'.json');argv=[str(binary),'44100','128',str(path)if traced else '-',str(meta),*[format(float(np.float32(x)),'.9g')for x in controls]]
    output=render_float32(argv,transport,timeout=remaining(30));metadata=json.loads(meta.read_text())
    valid=bool(output.shape==transport.shape and np.isfinite(output).all() and metadata['rate']==44100 and metadata['block']==128 and metadata['frames']==len(transport)
        and metadata['latency_samples']==0 and metadata['timed']is False and metadata['trace_enabled']is bool(traced)and metadata['trace_rows']==(len(transport)if traced else 0)
        and metadata['trace_columns']==p['columns']and metadata['trace_column_count']==169 and metadata['generation_source_clock_enabled']==role['selector']
        and metadata['source_clock_sidecar_columns']==31 and metadata['analysis_band_hz']==[70,15000]and metadata['minimum_render_pitch_hz']==110
        and metadata['model_gain_seconds']==.00035 and metadata['synthetic_guidance']is False and metadata['fp_environment']['caller_controls_preserved']and metadata['fp_environment']['callback_controls_stable']
        and np.asarray(metadata['normalized_controls'],dtype='<f4').tobytes()==np.asarray(controls,dtype='<f4').tobytes())
    row=dict(role=role['id'],selector=role['selector'],trace=bool(traced),argv=argv,metadata=metadata,PCM_sha256=digest(output),valid=valid,
        TRACE0_clean=bool(traced or not any(Path(str(path)+suffix).exists()for suffix in ('','.tables56','.transient57','.source-clock63'))))
    return output,row


def clock_summary(p,role,path,trace,index):
    frames=len(trace);need(path.stat().st_size==frames*31*8,'Complete31-field clock sidecar required');rows=np.memmap(path,dtype='=f8',mode='r',shape=(frames,31));ci={name:at for at,name in enumerate(p['clock_columns'])}
    try:
        col=lambda name:np.asarray(rows[:,ci[name]])
        phase_names=[part+'_slot'+str(slot)+'_phase'for part in ('pre','post')for slot in range(2)]
        general=[i for i,name in enumerate(p['clock_columns'])if name not in phase_names]
        schema=bool(np.isfinite(rows[:,general]).all()and np.array_equal(col('frame'),np.arange(frames))and np.all(col('phase_available')==role['selector'])and np.all(col('selector')==role['selector'])
            and np.array_equal(col('pre_clock'),np.arange(frames))and np.array_equal(col('post_clock'),np.arange(1,frames+1))
            and np.array_equal(col('post_global_input_phase').view(np.uint64),np.asarray(trace[:,index['input_phase']]).view(np.uint64)))
        consecutive=bool(np.array_equal(np.asarray(rows[1:,3:17]).view(np.uint64),np.asarray(rows[:-1,17:31]).view(np.uint64)))
        schema=schema and consecutive
        counts={name:0 for name in p['required_nonempty_paths']};errors=[];maximum_error=0.;phase_delta_count=0
        if role['selector']:
            schema=schema and all(np.all(np.isfinite(col(name))&(col(name)>=0.)&(col(name)<1.))for name in phase_names)
            for slot in range(2):
                pre=lambda key:col(f'pre_slot{slot}_'+key);post=lambda key:col(f'post_slot{slot}_'+key)
                survives=(pre('valid')==1.)&(post('valid')==1.)&(pre('id')==post('id'))
                born=(post('valid')==1.)&((pre('valid')==0.)|(pre('id')!=post('id')))
                expected=pre('phase')+pre('source_hz')/44100.;expected=expected-np.floor(expected)
                bad=survives&(expected.view(np.uint64)!=post('phase').view(np.uint64));errors += [dict(slot=slot,kind='surviving_increment',frame=int(f))for f in np.flatnonzero(bad)[:16]]
                if np.any(survives):maximum_error=max(maximum_error,float(np.max(np.abs(expected[survives]-post('phase')[survives]))))
                badseed=born&(post('phase').view(np.uint64)!=col('post_global_input_phase').view(np.uint64));errors += [dict(slot=slot,kind='newborn_seed',frame=int(f))for f in np.flatnonzero(badseed)[:16]]
                newborn_next=np.r_[False,born[:-1]]&survives
                alias=survives&(col('pre_current_index')==slot)&(col('pre_previous_index')==slot)
                quiet=survives&(trace[:,index['h56_read_tables']]==0.)
                for name,mask in [('surviving_valid_slot',survives),('newborn_seed',born),('newborn_next_tick',newborn_next),('aliased_valid_current_previous',alias),('suppressed_reads_valid_slot',quiet)]:counts[name]+=int(np.count_nonzero(mask))
                phase_delta_count+=int(np.count_nonzero((post('valid')==1.)&(post('phase')!=col('post_global_input_phase'))))
            initial_zero=all(col('pre_slot'+str(slot)+'_phase')[0]==0. for slot in range(2))
        else:
            schema=schema and all(np.isnan(col(name)).all()for name in phase_names);initial_zero=None
        return dict(sidecar_sha256=sha256(path),rows=frames,columns=31,schema_pass=bool(schema),consecutive_pre_post_snapshots_exact=consecutive,errors=errors,maximum_increment_absolute_error=maximum_error,
            path_counts=counts,initial_reset_phases_zero=initial_zero,observed_phase_differs_global_samples=phase_delta_count,
            recurrence_passed=bool(schema and not errors and (initial_zero is not False)),
            unexercised=dict(midstream_reset=0,rejected_capture=0,control_retune=0),no_elapsed_time_reconstruction=True)
    finally:rows._mmap.close()


def summarize(p,role,path,source,fixture,a,m):
    frames=fixture['input']['frames'];need(path.stat().st_size==frames*169*8,'Complete169 trace required');trace=np.memmap(path,dtype='=f8',mode='r',shape=(frames,169));index={name:at for at,name in enumerate(p['columns'])}
    try:
        observations,_,_,_=m['summary'].summarize(trace,index,fixture);h=m['hasher'].trace_hash;tables=m['executor'].table_summary(Path(str(path)+'.tables56'))
        return dict(all169_sha256=sha256(path),protected_sha256=h(trace,[index[name]for name in p['protected_columns']]),target_reads_sha256=h(trace,[index[name]for name in TARGET_READS]),
            source_reads_sha256=h(trace,[index['h56_read_in_model_l'],index['h56_read_in_model_r']]),tables=tables,
            safety={name:float(np.max(trace[:,index[name]]))for name in ('model_failures','filter_failures','future_read_attempts','stale_read_attempts')},
            readonly_stems_exact=bool(np.all(trace[:,index['h56_reader_success']]==1.)and np.all(trace[:,index['h56_reread_stems_exact']]==1.)),
            entry_frames=observations['entry_frames'],birth_count=observations['birth_count'],raw_levels=observations['raw_levels'],
            clocks=clock_summary(p,role,Path(str(path)+'.source-clock63'),trace,index),
            continuity={str(width):m['old'].metric_summary(m['levels'].level_windows(source,trace[:len(source)],index,width))for width in CONTINUITY_WIDTHS},
            cross_energy={str(width):a.cross_rows(source,trace,index,0,len(source),width)for width in WIDTHS})
    finally:trace._mmap.close()


def execute(args):
    p=json.loads(args.plan.read_text());need(sha256(args.plan)==args.reviewed_plan_sha and p['recipe']==ident(__file__),'Exact root-reviewed controlled plan required')
    need(p['roles']==ROLES and p['total_captures']==15 and p['builds']==6,'Exact fixed15/6 cohort required')
    for item in p['inputs']+[p['candidate'],p['probe'],p['compiler'],p['metric_schema_smoke']]:need(ident(item['path'])==item,'Frozen source/metric input changed')
    need(toolchain()==p['tools'],'Bound tools changed');a,m=adapters();need(m['inv'].inventory(Path(p['source_snapshot']))==p['baseline_inventory']and m['inv'].inventory(Path(p['include']))==p['header_inventory'],'Frozen source/runtime changed')
    out=args.output.resolve();need(out.is_relative_to(OWN)and not out.exists(),'Fresh owned result required');out.mkdir()
    report=dict(schema='voxshift-source-clock63-controlled-result-v1',status='started',plan=ident(args.plan),builds=[],cases=[],identity=[],checks=[],failures=[],audio_retained=False,device_action=False,CPU_timing_scored=False)
    save=lambda:write_json(out/'result.json',report)
    def check(ok,label,**context):
        row=dict(label=label,passed=bool(ok),**context);report['checks'].append(row)
        if not ok:report['failures'].append(row)
    started=time.monotonic();deadline=started+180;work=None;old_alarm=signal.getsignal(signal.SIGALRM);core=resource.getrlimit(resource.RLIMIT_CORE)
    def expire(signum,frame):raise TimeoutError('Fixed180second controlled source-clock window expired; retain incomplete suffix')
    def remaining(limit):
        left=deadline-time.monotonic()-2.;need(left>0,'Controlled window exhausted');return min(float(limit),left)
    signal.signal(signal.SIGALRM,expire);signal.alarm(180);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        with audio_workspace()as work:
            report['owned_workspace']=str(work);shutil.copytree(p['include'],work/'include');shutil.copyfile(p['probe']['path'],work/'observer63.cpp')
            binaries={role['id']:build_role(p,role,work,out,m,remaining,report,save)for role in p['roles']}
            for recipe in p['fixtures']:
                case=dict(id=recipe['id'],captures=[],roles={});report['cases'].append(case);save()
                with audio_workspace()as scratch:
                    case['owned_workspace']=str(scratch);source,transport=a.synthetic_input(recipe);need(digest(transport)==p['references'][recipe['id']]['input']['sha256'],'Frozen synthetic bytes differ')
                    fixture=dict(id=recipe['id'],input=dict(frames=len(transport),body_frames=len(source)),fixed_context_frames=[])
                    for role in p['roles']:
                        path=scratch/(role['id']+'.f64');pair=[]
                        for traced in p['TRACE']:
                            output,c=capture(p,binaries[role['id']][traced],role,p['controls'],transport,traced,path,remaining);case['captures'].append(c);pair.append(c['PCM_sha256']);del output;save()
                            check(c['valid']and c['TRACE0_clean'],'actual Float/metadata/TRACE policy',case=case['id'],role=role['id'],trace=bool(traced));save();need(c['valid']and c['TRACE0_clean'],'Completed capture contract failed; observation retained')
                        state=summarize(p,role,path,source,fixture,a,m);state['PCM_sha256']=pair[0];case['roles'][role['id']]=state
                        check(pair[0]==pair[1],'TRACE0/1 complete PCM exact',case=case['id'],role=role['id'])
                        check(not any(state['safety'].values())and state['readonly_stems_exact']and state['clocks']['recurrence_passed'],'safety/read/direct-clock witnesses',case=case['id'],role=role['id'])
                        if role['id']=='literal2cd':
                            ref=p['references'][case['id']];check(state['PCM_sha256']==ref['capture']['complete_PCM_sha256']and state['all169_sha256']==ref['state']['all169_hash'],'retained current baseline PCM/169 exact',case=case['id'])
                            actual_meta=next(c['metadata']for c in case['captures']if c['role']==role['id']and c['trace'])
                            prior_meta=ref['capture']['metadata']
                            actual_common={key:value for key,value in actual_meta.items()if key not in ('generation_source_clock_enabled','source_clock_sidecar_columns')}
                            prior_common={key:value for key,value in prior_meta.items()if key not in ('prediction_selector','prediction_sidecar_columns')}
                            check(actual_common==prior_common,'retained baseline TRACE1 complete common metadata exact',case=case['id'])
                        else:
                            base=case['roles']['literal2cd']
                            for key in ('protected_sha256','target_reads_sha256','tables','entry_frames','birth_count'):check(state[key]==base[key],'protected current source invariant: '+key,case=case['id'],role=role['id'])
                            for c in (c for c in case['captures']if c['role']==role['id']):
                                base_meta=next(q['metadata']for q in case['captures']if q['role']=='literal2cd'and q['trace']==c['trace']);check(all(c['metadata'][key]==base_meta[key]for key in ('normalized_controls','plain_controls','engine_controls')),'actual control mapping exact',case=case['id'],role=role['id'],trace=c['trace'])
                                actual_common={key:value for key,value in c['metadata'].items()if key not in ('generation_source_clock_enabled','source_clock_sidecar_columns')}
                                base_common={key:value for key,value in base_meta.items()if key not in ('generation_source_clock_enabled','source_clock_sidecar_columns')}
                                check(actual_common==base_common,'same-trace complete common metadata exact',case=case['id'],role=role['id'],trace=c['trace'])
                            if not role['selector']:check(state['all169_sha256']==base['all169_sha256']and state['PCM_sha256']==base['PCM_sha256'],'new defaultOFF complete PCM/169 exact',case=case['id'])
                            else:
                                check(all(state['clocks']['path_counts'][key]>0 for key in p['required_nonempty_paths']),'required newborn/alias/release lifecycle coverage',case=case['id'])
                                check(state['clocks']['observed_phase_differs_global_samples']>0 and state['source_reads_sha256']!=base['source_reads_sha256'],'nonvacuous source clock/read intervention',case=case['id'])
                        save()
                    del source,transport
                case['owned_workspace_removed']=not scratch.exists();save()
            source,transport=a.synthetic_input(p['fixtures'][0]);controls=list(p['controls'])
            for at,value in p['identity_changes'].items():controls[int(at)]=value
            with audio_workspace()as scratch:
                report['identity_workspace']=str(scratch)
                for role in p['roles']:
                    output,c=capture(p,binaries[role['id']][0],role,controls,transport,0,scratch/(role['id']+'.f64'),remaining);report['identity'].append(c);save()
                    expected=np.ascontiguousarray(transport.astype(np.float64)*c['metadata']['engine_controls']['gain'],dtype='<f4')
                    check(c['valid']and c['TRACE0_clean']and output.tobytes()==expected.tobytes(),'identity complete dry/Output Float contract',role=role['id']);del output;save()
                check(len({c['PCM_sha256']for c in report['identity']})==1,'identity PCM equal across roles')
            count=sum(len(c['captures'])for c in report['cases'])+len(report['identity']);need(count==15 and len(report['builds'])==6,'Fixed cohort incomplete')
            for item in p['inputs']:need(ident(item['path'])==item,'Bound source changed during run')
            report.update(status='controlled_source_clock_complete_all_outcomes_retained',captures_completed=count,passed=not report['failures'],quality_or_CPU_qualified=False)
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',passed=False,error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        report['elapsed_seconds']=time.monotonic()-started;report['owned_workspace_removed']=work is not None and not work.exists()
        report['all_case_workspaces_removed']=all(not Path(c['owned_workspace']).exists()for c in report['cases']if'owned_workspace'in c)
        if'identity_workspace'in report:report['identity_workspace_removed']=not Path(report['identity_workspace']).exists()
        save()


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B');(prepare if args.phase=='prepare'else execute)(args)


if __name__=='__main__':main()
