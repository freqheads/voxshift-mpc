"""Plugin-specific full58 orchestration over frozen56/57 and DSP Lab APIs.

No work runs on import. Call execute only against a reviewed natural plan and
the matching completed first-stage controls. Broad quality remains unqualified.
"""
from pathlib import Path
import copy,hashlib,importlib.util,json,os,resource,shutil,signal,sys,time,warnings
import numpy as np
from dsp_lab.audio import read_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace,run_case


def table_summary(path):
    """Read the existing literal56 table format; retain hashes and AC coverage."""
    source=hashlib.sha256();target=hashlib.sha256();headers=hashlib.sha256();rows=[]
    with path.open('rb') as stream:
        while raw:=stream.read(32):
            if len(raw)!=32:raise ValueError('Truncated literal56 table header')
            frame,generation,n,slot=np.frombuffer(raw,dtype='=u8');n=int(n);headers.update(raw);source.update(raw);target.update(raw)
            values=[]
            for _ in range(4):
                block=stream.read(4*n)
                if len(block)!=4*n:raise ValueError('Truncated literal56 Float table')
                values.append(block)
            ac=[]
            for ch in (0,1):
                source.update(values[2*ch]);target.update(values[2*ch+1])
                x=np.frombuffer(values[2*ch+1],dtype='=f4').astype(np.float64)
                ac.append(bool(np.any(x!=x[0])))
            rows.append([int(frame),int(generation),n,int(slot),*ac])
    return dict(source_sha256=source.hexdigest(),target_sha256=target.hexdigest(),headers_sha256=headers.hexdigest(),
        target_AC_presence=rows,records=len(rows),bytes=path.stat().st_size,sha256=sha256(path))


def energy_partition(trace,index,start,stop):
    result={}
    for channel in ('l','r'):
        values={name:np.asarray(trace[start:stop,index[name+'_'+channel]]) for name in ('dry','periodic','innovation','wet')}
        values['correction']=values['wet']-values['dry'];parts={}
        for name,x in values.items():
            value=rms(x,dtype=np.float64) if len(x) else 0.
            parts[name]=dict(frames=len(x),rms=float(value),sum_squares=float(value*value*len(x)))
        denominator=parts['innovation']['sum_squares'];parts['periodic_to_innovation_energy_ratio']=parts['periodic']['sum_squares']/denominator if denominator>0 else None
        result[channel]=parts
    return result


def first_engagement(trace,index,entries):
    c=lambda key:trace[:,index[key]]
    first=lambda mask:int(np.flatnonzero(mask)[0]) if np.any(mask) else None
    result={key:first(c(key)==1.) for key in ('render_active','model_valid')};result['positive_voicing']=first(c('voiced_weight')>0.)
    result['entries']=[]
    for entry in entries:
        ends=np.flatnonzero(c('model_valid')[entry:]!=1.);stop=entry+int(ends[0]) if len(ends) else len(trace)
        result['entries'].append(dict(frame=entry,stop=stop,periodic_first_nonzero={ch:(None if (at:=first(c('periodic_'+ch)[entry:stop]!=0.)) is None else entry+at) for ch in ('l','r')}))
    return result


def power_summary(rows,fields,source,body,minimum):
    i={name:at for at,name in enumerate(fields)};get=lambda key:rows[:,i[key]]
    active=[]
    for start in range(0,body-440,441):active.append(any(rms(source[start:start+441,ch],dtype=np.float64)>=10**(-45/20) for ch in (0,1)))
    frame=get('frame').astype(np.int64);body_full=(frame>=0)&(frame<len(active)*441)
    activity=np.zeros(len(rows),dtype=bool);activity[body_full]=np.asarray(active)[frame[body_full]//441]
    es,et=get('source_supported_ac'),get('target_supported_ac')
    denominator=activity&(get('measured')==1.)&np.isfinite(es)&np.isfinite(et)&(es>0.)&(et>0.)
    applied=get('applied_scale');matched=denominator&(get('reason')==3.)&(get('qualified')==1.)&np.isfinite(applied)&(applied>0.)
    changed=matched&(np.abs(applied-1.)>=minimum['material_applied_scale_absolute_delta'])
    counts={name:int(np.count_nonzero(get('reason')==n)) for n,name in enumerate(fields[-10:])}
    d,m=int(np.count_nonzero(denominator)),int(np.count_nonzero(matched));fraction=m/d if d else None
    summarize=lambda x:dict(finite_count=int(np.isfinite(x).sum()),nonfinite_count=int((~np.isfinite(x)).sum()),minimum=float(np.min(x[np.isfinite(x)])) if np.any(np.isfinite(x)) else None,maximum=float(np.max(x[np.isfinite(x)])) if np.any(np.isfinite(x)) else None)
    safe=lambda x:float(x) if np.isfinite(x) else None
    # All requested/applied values, energies and fallback reasons survive as
    # commit scalars; dense audio/table samples do not.
    keep=['frame','slot','generation','source_supported_ac','target_supported_ac','source_full_ac','source_removed_ac','requested_scale','applied_scale','reason','measured','qualified']
    retained=[[safe(v) for v in row] for row in rows[:,[i[k] for k in keep]]]
    return dict(records=len(rows),fields=keep,rows=retained,reason_histogram=counts,
        requested_scale=summarize(get('requested_scale')),applied_scale=summarize(applied),
        active_positive_energy_denominator=d,matched_qualified_active_commits=m,matched_fraction=fraction,materially_changed_scale_commits=int(changed.sum()),
        actual_ON_nonvacuous=bool(d and m>=minimum['matched_qualified_active_commits'] and fraction>=minimum['matched_fraction_of_positive_energy_active_commits'] and changed.sum()>=minimum['materially_changed_scale_commits']))


def execute(adapter,args):
    p=json.loads(args.plan.read_text());need=adapter.need
    need(sha256(args.plan)==args.reviewed_plan_sha and p['recipe']==adapter.identity(adapter.__file__),'Exact reviewed natural58 recipe/plan required')
    need(p['executor']==adapter.identity(__file__),'Exact frozen natural58 executor required')
    for item in p['sources']:need(adapter.identity(item['path'])==item,'Bound natural58 source changed: '+item['path'])
    unit=json.loads(args.accepted_firststage_result.read_text())
    need(adapter.identity(args.accepted_firststage_result)==p['accepted_firststage'],'Exact frozen completed first-stage result required')
    unit_plan_path=Path(unit['plan']['path']);unit_plan=json.loads(unit_plan_path.read_text())
    need(adapter.identity(unit_plan_path)==unit['plan'] and unit_plan['tools']==p['tools']
        and unit_plan['runtime_source_commit']==p['runtime_source_commit'] and unit_plan['header_inventory']==p['header_inventory']
        and all(any(item==p[key] for item in unit_plan['inputs']) for key in ('source_proposal','source_contract')),
        'Accepted unit tools/runtime/source-plan/contract closure differs')
    need(unit['schema']=='voxshift-target-power58-firststage-unit-result-v1' and unit['status']=='firststage_unit_controls_passed_broad_quality_unqualified'
        and unit['all_firststage_gates_passed'] and unit['owned_workspace_removed'] and unit['candidate_source_sha256']==p['candidate']['sha256'],'Completed same-source first-stage controls required')
    need(args.exploratory_broad_unrun and bool(unit['broad_cohorts_unrun']),'Explicit exploratory broad-unrun scope required')
    completion=p.get('completion')
    if completion:
        need(adapter.identity(completion['prior_result']['path'])==completion['prior_result'],'Retained incomplete-run identity changed')
        need(completion['arithmetic']==['off'] and completion['new_capture_count']==11,'Exact missing-off completion scope required')
    out=args.output.resolve();need(out.is_relative_to(adapter.OWN) and not out.exists(),'Fresh owned natural58 result required');out.mkdir()
    full=adapter.load(adapter.FULL/'vocals56.py','natural58_full56_functions')
    transient=adapter.load(adapter.TRANSIENT/'transient57.py','natural58_transient57_functions');summary_runner,_,_=transient.setup()
    levels=adapter.load(adapter.DROP/'confidence_release42.py','natural58_existing_gain_level_windows')
    hasher=adapter.load(full.HASHER,'natural58_existing_trace_hash');bridge=adapter.load(full.BRIDGE,'natural58_existing_dependency_proof');inv=adapter.load(full.LOADING,'natural58_existing_inventory_execute')
    need(inv.inventory(Path(p['source_snapshot']))==p['baseline_inventory'] and inv.inventory(Path(p['include']))==p['header_inventory'],'Frozen baseline/runtime closure changed')
    report=dict(schema='voxshift-target-power58-full-natural-result-v1',status='started_exploratory',plan=adapter.identity(args.plan),firststage=adapter.identity(args.accepted_firststage_result),
        broad_cohorts_unrun=unit['broad_cohorts_unrun'],acceptance_blocked_by_broad_unrun=True,builds=[],cases=[],all_failures=[],exact_invariants=[],coverage=[],quality_cells=[],power_policy=[],cleanup={},
        audio_retained=False,dense_trace_retained=False,table_bytes_retained=False,device_action=False,CPU_timing_scored=False)
    if completion:report['completion']=completion
    policies=[a for a in p['FP'] if not completion or a['id'] in completion['arithmetic']]
    def save():write_json(out/'result.json',report)
    def check(ok,label,**values):
        report['exact_invariants'].append(dict(label=label,passed=bool(ok),**values))
        if not ok:report['all_failures'].append(dict(label=label,**values))
        return bool(ok)
    deadline=time.monotonic()+p['bounds']['outer_seconds'];work=None;core=resource.getrlimit(resource.RLIMIT_CORE);old_alarm=signal.getsignal(signal.SIGALRM)
    def timeout(signum,frame):raise TimeoutError('Natural58 original300-second bound expired; remaining cells incomplete')
    def remaining(limit):
        seconds=deadline-time.monotonic()-2.;need(seconds>0,'Natural58 original window exhausted');return min(float(limit),seconds)
    signal.signal(signal.SIGALRM,timeout);signal.alarm(p['bounds']['outer_seconds']);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    mappings=[]
    try:
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(p['include'],include);probe=work/'observer58.cpp';shutil.copyfile(p['probe']['path'],probe)
            binaries={}
            for arithmetic in policies:
                for role in p['roles']:
                    sdk=work/(arithmetic['id']+'-'+role['id']);shutil.copytree(p['base_sdk'],sdk);shutil.rmtree(sdk/full.SOURCE);shutil.copytree(p['source_snapshot'],sdk/full.SOURCE)
                    if role['candidate']:shutil.copyfile(p['candidate']['path'],sdk/full.SOURCE/'LowLatencyVoiceEngine.h')
                    expected=p['candidate_inventory'] if role['candidate'] else p['baseline_inventory']
                    need(inv.inventory(sdk/full.SOURCE)==expected and all(inv.inventory(sdk/k)==v for k,v in p['support_inventory'].items()),'Actual role source/support differs')
                    binding=bridge.Role(role['id'],sdk,include,p['runtime_source_commit'],tuple(p['flags']),expected,p['header_inventory'],p['support_inventory'])
                    for traced in (0,1):
                        name=arithmetic['id']+'-'+role['id']+'-'+str(traced);binary=work/name;dep=out/(name+'.d')
                        argv=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*p['flags'],*arithmetic['extra_flags'],
                            '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_REENTRY56_TRACE='+str(traced),
                            '-DVOXSHIFT_TARGET_POWER58_OBSERVER_API='+str(role['observer_API']),'-DVOXSHIFT_TARGET_POWER58_EXPLICIT_ON='+str(role['explicit_ON']),
                            '-isystem',p['compiler_system_include'],'-I'+str(sdk/full.SOURCE),'-I'+str(sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                        row=dict(id=name,argv=argv);report['builds'].append(row);save();child=run_case(argv,capture_output=True,text=True,timeout=remaining(30))
                        row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);save();child.check_returncode()
                        row.update(binary_sha256=sha256(binary),dependencies=bridge.prove_dependencies(dep,binding,extra_sources={probe:sha256(probe)}));binaries[(arithmetic['id'],role['id'],traced)]=binary
            prior={case['id']:case['roles']['fixed'] for case in json.loads(adapter.RESULT56.read_text())['cases']}
            for arithmetic in policies:
                for fixture in p['fixtures']:
                    case=dict(id=fixture['id'],arithmetic=arithmetic['id'],captures=[],roles={},quality_cells=[]);report['cases'].append(case);save()
                    with audio_workspace() as scratch:
                        case['owned_workspace']=str(scratch);original=Path(fixture['original']['local_path']);need(sha256(original)==fixture['original']['local_sha256'],'Local original changed')
                        with warnings.catch_warnings(record=True) as caught:
                            warnings.simplefilter('always');source=np.ascontiguousarray(read_stereo(original,44100),dtype='<f4')
                        body=len(source);need(body==fixture['input']['body_frames'] and len(caught)==1 and hashlib.sha256(source.tobytes()).hexdigest()==fixture['input']['body_decoded_f32_sha256'],'Original full source decode changed')
                        transport=np.pad(source,((0,44100+(-(body+44100))%128),(0,0)));need(len(transport)==fixture['input']['frames'] and hashlib.sha256(transport.tobytes()).hexdigest()==fixture['input']['decoded_f32_sha256'],'Original tail/framing changed')
                        traces={};powers={};index={name:i for i,name in enumerate(p['columns'])}
                        for role in p['roles']:
                            name=role['id'];path=scratch/(name+'.f64');pair=[]
                            for traced in (0,1):
                                meta=scratch/(name+'-'+str(traced)+'.json');argv=[str(binaries[(arithmetic['id'],name,traced)]),'44100','128',str(path) if traced else '-',str(meta),*[format(float(np.float32(v)),'.9g') for v in fixture['normalized_controls']]]
                                reused=bool(completion and arithmetic['id']=='off' and fixture['id']==completion['reused_clip'] and name=='clean2cd' and traced==0)
                                if reused:
                                    capture=copy.deepcopy(completion['reused_off_TRACE0_capture']);capture.update(reused_completed_observation=True,prior_result=completion['prior_result'])
                                    metadata=capture['metadata'];digest=capture['complete_PCM_sha256'];valid_output=True
                                else:
                                    output=render_float32(argv,transport,timeout=remaining(60));metadata=json.loads(meta.read_text());digest=hashlib.sha256(np.ascontiguousarray(output,dtype='<f4').tobytes()).hexdigest()
                                    valid_output=output.shape==transport.shape and np.isfinite(output).all();del output
                                    capture=dict(role=name,trace=bool(traced),complete_PCM_sha256=digest,metadata=metadata,argv=argv,reused_completed_observation=False)
                                pair.append(digest);case['captures'].append(capture);save()
                                if arithmetic['id']=='production':expected_engine,expected_plain=fixture['accepted_physical_controls'],fixture['accepted_plain_controls']
                                elif completion:expected_engine,expected_plain=completion['off_engine_controls'],completion['off_plain_controls']
                                else:
                                    if name=='clean2cd' and traced==0:case['literal_policy_mapping']=dict(engine=metadata['engine_controls'],plain=metadata['plain_controls'])
                                    expected_engine,expected_plain=case['literal_policy_mapping']['engine'],case['literal_policy_mapping']['plain']
                                need(valid_output and metadata['rate']==44100 and metadata['block']==128 and metadata['frames']==len(transport)
                                    and metadata['latency_samples']==0 and metadata['timed'] is False and metadata['trace_enabled'] is bool(traced)
                                    and metadata['trace_rows']==(len(transport) if traced else 0) and metadata['trace_columns']==p['columns'] and metadata['trace_column_count']==169
                                    and metadata['synthetic_guidance'] is False and metadata['production_header_instrumented'] is False and metadata['refined_global_minimum_available'] is False
                                    and metadata['analysis_band_hz']==[70,15000] and metadata['minimum_render_pitch_hz']==110 and metadata['model_gain_seconds']==.00035
                                    and metadata['engine_controls']==expected_engine and metadata['plain_controls']==expected_plain
                                    and np.asarray(metadata['normalized_controls'],dtype='<f4').tobytes()==np.asarray(fixture['normalized_controls'],dtype='<f4').tobytes()
                                    and metadata['fp_environment']['caller_controls_preserved'] and metadata['fp_environment']['callback_controls_stable'],'Actual Float controls/transport/FP/schema failed')
                                if not traced:need(not path.exists() and all(not Path(str(path)+suffix).exists() for suffix in ('.tables56','.transient57','.power58')),'TRACE0 emitted observations')
                            check(pair[0]==pair[1],name+' TRACE0/1 complete PCM exact',clip=fixture['id'],arithmetic=arithmetic['id'])
                            need(path.stat().st_size==len(transport)*169*8,'Complete trace size differs');trace=np.memmap(path,dtype='=f8',mode='r',shape=(len(transport),169));mappings.append(trace);traces[name]=trace
                            observations,birth,full_release,partial=summary_runner.summarize(trace,index,fixture)
                            safety={key:float(np.max(trace[:,index[key]])) for key in p['invariants']['safety_counters_zero']}
                            tables=table_summary(Path(str(path)+'.tables56'));power_path=Path(str(path)+'.power58');need(power_path.stat().st_size%(39*8)==0,'Power sidecar row size differs')
                            power=np.fromfile(power_path,dtype='=f8').reshape(-1,39);powers[name]=power
                            masks={key:hasher.trace_hash((trace[:,index[key]]==1.).astype(np.float64).reshape(-1,1),[0]) for key in ('render_active','render_eligible','render_confirmed','model_valid')}
                            masks['positive_voicing']=hasher.trace_hash((trace[:,index['voiced_weight']]>0.).astype(np.float64).reshape(-1,1),[0])
                            state=dict(complete_PCM_sha256=pair[0],protected_hash=hasher.trace_hash(trace,[index[k] for k in json.loads(adapter.PLAN56.read_text())['protected_columns']]),
                                all169_hash=hasher.trace_hash(trace,list(range(169))),ON_protected157_hash=hasher.trace_hash(trace,[index[k] for k in p['invariants']['ON_exact_columns']]),
                                accepted_birth_mask=hasher.trace_hash(birth.astype(np.float64).reshape(-1,1),[0]),observations=observations,safety=safety,
                                model_table_bytes={key:tables[key] for key in ('sha256','bytes','records')},tables=tables,coverage=masks,first_engagement=first_engagement(trace,index,observations['entry_frames']),
                                energies={part:energy_partition(trace,index,a,z) for part,a,z in [('body',0,body),('suffix',body,len(trace)),('transport',0,len(trace))]},levels={},raw_adjacent_steps={})
                            state['readonly_reads_exact']=bool(np.all(trace[:,index['h56_reader_success']]==1.) and np.all(trace[:,index['h56_reread_stems_exact']]==1.))
                            check(np.array_equal(trace[:,index['frame']],np.arange(len(trace))) and np.array_equal(trace[:,index['h56_clock']],np.arange(1,len(trace)+1))
                                and np.isnan(trace[:,index['yin_refined_global_minimum']]).all(),name+' exact source clocks and unavailable telemetry',clip=fixture['id'],arithmetic=arithmetic['id'])
                            for width in adapter.WIDTHS:state['levels'][str(width)]=adapter.metric_summary(levels.level_windows(source,trace[:body],index,width))
                            for stem in ('wet','output'):state['raw_adjacent_steps'][stem]=float(np.max(np.abs(np.diff(trace[:body,[index[stem+'_l'],index[stem+'_r']]],axis=0))))
                            if role['explicit_ON']:state['power_policy']=power_summary(power,p['power_telemetry']['schema'],source,body,adapter.MATCH_MINIMUM)
                            case['roles'][name]=state;check(all(value==0. for value in safety.values()) and state['readonly_reads_exact'],name+' safety/read witness',clip=fixture['id'],arithmetic=arithmetic['id']);save()
                        baseline=case['roles']['clean2cd'];off=case['roles']['candidate58defaultOFF'];on=case['roles']['candidate58explicitON']
                        if arithmetic['id']=='production':
                            for key in p['invariants']['production_clean2cd_matches_completed56_fixed']:check(baseline[key]==prior[fixture['id']][key],'production clean2cd completed56 '+key,clip=fixture['id'])
                        for key in ('complete_PCM_sha256','all169_hash','accepted_birth_mask','model_table_bytes','coverage','first_engagement'):check(off[key]==baseline[key],'OFF exact '+key,clip=fixture['id'],arithmetic=arithmetic['id'])
                        for key in ('ON_protected157_hash','accepted_birth_mask','coverage','first_engagement'):check(on[key]==baseline[key],'ON exact '+key,clip=fixture['id'],arithmetic=arithmetic['id'])
                        check(on['tables']['source_sha256']==baseline['tables']['source_sha256'] and on['tables']['headers_sha256']==baseline['tables']['headers_sha256'],'ON source table/header exact',clip=fixture['id'],arithmetic=arithmetic['id'])
                        check(on['tables']['target_AC_presence']==baseline['tables']['target_AC_presence'],'ON target AC coverage exact',clip=fixture['id'],arithmetic=arithmetic['id'])
                        for width in adapter.WIDTHS:
                            cell=adapter.nonregression(baseline['levels'][str(width)],on['levels'][str(width)]);cell['width_frames']=width;case['quality_cells'].append(cell)
                            for value in cell['cells']:check(value['conclusive'] and value['p99_nonregression'] and value['max_nonregression'],'ON continuity nonregression',clip=fixture['id'],arithmetic=arithmetic['id'],width=width,cell=value)
                        check(on['power_policy']['actual_ON_nonvacuous'],'ON actual matched coverage',clip=fixture['id'],arithmetic=arithmetic['id'],denominator=on['power_policy']['active_positive_energy_denominator'],matched=on['power_policy']['matched_qualified_active_commits'])
                        # Metadata rows must describe identical target commit/source
                        # ledgers. ON reason increments may not hide overwritten events.
                        b=powers['clean2cd'];q=powers['candidate58defaultOFF'];z=powers['candidate58explicitON']
                        check(b.shape==q.shape==z.shape and np.array_equal(b[:,:6],q[:,:6]) and np.array_equal(b[:,:6],z[:,:6]),'Target commit clocks exact',clip=fixture['id'],arithmetic=arithmetic['id'])
                        if b.shape==q.shape==z.shape:
                            check(np.array_equal(b[:,17:29].view(np.uint64),q[:,17:29].view(np.uint64)) and np.array_equal(b[:,17:23].view(np.uint64),z[:,17:23].view(np.uint64)),'OFF all C1 / ON source C1 exact',clip=fixture['id'],arithmetic=arithmetic['id'])
                            expected_c1=b[:,23:29]*z[:,13:14]
                            tolerance=64.*z[:,3:4]*np.finfo(np.float64).eps*np.maximum(np.maximum(np.abs(expected_c1),np.abs(b[:,23:29])),np.finfo(np.float64).tiny)
                            error=np.abs(z[:,23:29]-expected_c1)
                            case['target_C1_scalar_max_absolute_error']=float(np.max(error)) if len(error) else None
                            check(len(error)>0 and np.isfinite(error).all() and np.all(error<=tolerance),'ON target C1/peak follows common applied scalar',clip=fixture['id'],arithmetic=arithmetic['id'])
                        counter_mismatches=[];previous=np.zeros(10)
                        if len(z):
                            frames,starts,counts=np.unique(z[:,0],return_index=True,return_counts=True)
                            for frame,start,count in zip(frames,starts,counts):
                                group=z[start:start+count];current=group[-1,-10:];reasons=np.bincount(group[:,14].astype(np.int64),minlength=10)
                                if not np.all(group[:,-10:]==current) or not np.array_equal(current-previous,reasons):counter_mismatches.append(int(frame))
                                previous=current
                        case['ON_counter_mismatch_frames']=counter_mismatches
                        check(len(z)>0 and int(np.sum(z[-1,-10:]))==len(z) and not counter_mismatches,'Every ON reason increment has observed target commit',clip=fixture['id'],arithmetic=arithmetic['id'])
                        check(np.all(b[:,6:8]==0.) and np.all(q[:,6]==1.) and np.all(q[:,7]==0.) and np.all(z[:,6:8]==1.),'Explicit source API and ON role metadata',clip=fixture['id'],arithmetic=arithmetic['id'])
                        check(len(q)>0 and np.all(q[:,8:12]==0.) and np.all(q[:,12:14]==1.) and np.all(q[:,14:17]==0.) and np.all(q[:,-10:]==0.),'OFF measurement stays disabled',clip=fixture['id'],arithmetic=arithmetic['id'])
                        union=set(adapter.ANCHORS)
                        for state in case['roles'].values():union.update(state['observations']['context_frames'])
                        union=sorted(frame for frame in union if 0<=frame<len(transport));case['identical_context_frames']=union;case['identical_context_fields']=full.CONTEXT
                        for name,trace in traces.items():case['roles'][name]['identical_context_rows']=[[float(v) if np.isfinite(v) else None for v in row] for row in trace[union][:,[index[k] for k in full.CONTEXT]]]
                        for trace in traces.values():trace._mmap.close()
                        mappings.clear()
                        report['coverage'].append(dict(clip=fixture['id'],arithmetic=arithmetic['id'],exact_masks=on['coverage']==baseline['coverage'],exact_first_engagement=on['first_engagement']==baseline['first_engagement']))
                        report['quality_cells'].append(dict(clip=fixture['id'],arithmetic=arithmetic['id'],widths=case['quality_cells']))
                        report['power_policy'].append(dict(clip=fixture['id'],arithmetic=arithmetic['id'],actual_ON_nonvacuous=on['power_policy']['actual_ON_nonvacuous'],counter_ledger_complete=not counter_mismatches,retained_rows_location='cases.roles.candidate58explicitON.power_policy'))
                    case['owned_workspace_removed']=not scratch.exists();case['status']='complete_exploratory_retained_all_named_failures';save()
            expected_builds=6 if completion else 12;expected_cases=2 if completion else 4;expected_captures=12 if completion else 24
            need(len(report['builds'])==expected_builds and len(report['cases'])==expected_cases and sum(len(c['captures']) for c in report['cases'])==expected_captures,'Declared original/completion cohort incomplete')
            if completion:
                new=sum(not capture.get('reused_completed_observation',False) for case in report['cases'] for capture in case['captures'])
                need(new==11,'Only eleven missing off-policy observations may be captured')
                report['cohort_accounting']=dict(prior_production_captures=12,reused_off_TRACE0=1,new_off_captures=new,total_original_observations=24,completed_observation_repeated=False)
            for item in p['sources']:need(adapter.identity(item['path'])==item,'Bound source changed during experiment')
            report.update(status='complete_exploratory_broad_quality_unqualified',named_signal_gates_passed=not report['all_failures'])
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        for trace in mappings:
            try:trace._mmap.close()
            except Exception:pass
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        report['owned_workspace_removed']=work is not None and not work.exists();save()
        for case in report['cases']:
            if 'owned_workspace' in case:case['owned_workspace_removed']=not Path(case['owned_workspace']).exists()
        report['cleanup']=dict(owned_workspace_removed=report['owned_workspace_removed'],all_case_workspaces_removed=all(case.get('owned_workspace_removed',False) for case in report['cases']))
        save()
