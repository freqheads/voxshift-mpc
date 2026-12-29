"""Clean current70/15 full04/06 entry56 qualification; prepare reads no audio.

Root reviews the frozen plan before execution. Tools316 and actual runtime58
remain distinct. No new production instrumentation, provider/kernel fallback,
reference host, device action, listening key or CPU/default claim.
"""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,json,shutil,sys,warnings
import numpy as np
from dsp_lab.audio import read_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent;DROP=HERE.parent;ROOT=DROP.parents[2]
OWN=ROOT/'evidence/blocked-pitch/dropout42';LIVE=ROOT/'plugins/VoxShift/src';SOURCE=Path('plugins/VoxShift/src')
CONSUMER=DROP/'production-released-entry56';PROBE=HERE/'observer56.cpp';GENERATOR=HERE/'observer56.py';COLUMNS=HERE/'columns.json'
ORIGINAL_OBSERVER=DROP/'natural51-consumer-bridge01/observer/natural51.cpp'
FIXTURES=OWN/'released53-plan01/plan.json';FIXTURES_SHA='e59a5a031d2f07a7cc350e9f6210fa4d539e4ab76c68b7e79390ebab4660076e'
HISTORICAL=OWN/'released53-run01/result.json';HISTORICAL_SHA='97df55af5d29f6dd77cd8afb38589339561d30ef39f035d79c7a4d43d77d579f'
RUNTIME_PLAN=OWN/'handoff48-plan03/plan.json';RUNTIME_PLAN_SHA='3bcf69f3a0bf2ea44ae678963ec59f778543b8785d9d97e43d2285861a925f37'
FLAGS_PLAN=OWN/'natural-phase55-plan04/plan.json'
LOADING=ROOT/'research/blocked-pitch/worker41/loading41.py'
BRIDGE=ROOT/'research/blocked-pitch/worker41/heap_bridge41.py'
HASHER=DROP/'handoff48-observer01/handoff48.py'
TOOLS='3160e600016fb92effabd4c3dd222598dac817c8';RUNTIME='58b0d3df78611089b80d910fad3a3295360c69d2'
BASE_SHA='ac695370085c10a9fbe198e8167992d04551e21467b29bb351375c23d795ebfa'
FIX_SHA='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'
ROLES=('baseline','fixed')
CONTEXT=['frame','source_hz','model_valid','voiced_weight',*[k+'_'+ch for k in ('dry','periodic','innovation','wet','output','model_gain') for ch in ('l','r')]]


def need(ok,message):
    if not ok:raise ValueError(message)


def identity(path):
    path=Path(path).resolve();return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m


def bindings():
    for path,digest in ((FIXTURES,FIXTURES_SHA),(HISTORICAL,HISTORICAL_SHA),(RUNTIME_PLAN,RUNTIME_PLAN_SHA)):
        need(sha256(path)==digest,'Frozen56 source recipe changed: '+str(path))
    need(toolchain()['source_commit']==TOOLS and not toolchain().get('editable_install'),'Immutable tools316 required')
    need(sha256(LIVE/'LowLatencyVoiceEngine.h')==BASE_SHA and sha256(CONSUMER/'baseline/LowLatencyVoiceEngine.h')==BASE_SHA
         and sha256(CONSUMER/'src/LowLatencyVoiceEngine.h')==FIX_SHA,'Reviewed current70/15 baseline and two-site candidate required')
    producer=json.loads((CONSUMER/'source-plan.json').read_text())
    need(producer['live_baseline']['sha256']==BASE_SHA and producer['candidate']['sha256']==FIX_SHA and producer['edited_sites']==2,'Minimal source56 producer differs')
    runtime=json.loads(RUNTIME_PLAN.read_text());old=json.loads(FIXTURES.read_text());history=json.loads(HISTORICAL.read_text());flagplan=json.loads(FLAGS_PLAN.read_text())
    inventory=load(LOADING,'clean56_existing_inventory');hasher=load(HASHER,'clean56_existing_trace_hash')
    need(runtime['base_shared_pin']==RUNTIME and len(runtime['header_inventory'])==65
         and inventory.inventory(Path(runtime['include']))==runtime['header_inventory'],'Exact actual58 runtime65-header closure required')
    need(not any('harmonic_phase_alignment' in x for x in runtime['header_inventory']),'No54/55 experimental shared solver may enter clean56')
    flags=flagplan['flags'];need('-DVOXSHIFT_RESEARCH_HEAP_STAGED_SETUP=1' in flags and '-DVOXSHIFT_RESEARCH_PITCH_BACKEND=6' in flags
        and '-DVOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1' in flags,'Actual blocked/heap composition required')
    need(not any(any(x in f for x in ('VOXSHIFT_TEST_','VOXSHIFT_OBSERVE_','APPLIED_PITCH','CAPTURE_REPRESENTATION','SOURCE_CLOCK','PHYSICAL_PHASE','INTEGRATED_PHASE')) for f in flags),'No research source intervention flags allowed')
    generator=load(GENERATOR,'clean56_readonly_probe_generator');text,columns=generator.build(ORIGINAL_OBSERVER.read_text())
    need(text==PROBE.read_text() and json.loads(COLUMNS.read_text())['columns']==columns and len(columns)==169,'Frozen clean169-field probe required')
    need(not any(x in (LIVE/'LowLatencyVoiceEngine.h').read_text() for x in ('appliedPitch48','sourcePhase51','birth54')),'Clean live source only')
    need('yinRefinedGlobalMinimum' not in (LIVE/'AdaptiveVoiceTracker.h').read_text(),'Current clean tracker must explicitly lack historical refined telemetry')
    permitted={k+'_'+ch for k in ('model_gain','periodic','innovation','wet','output') for ch in ('l','r')}
    permitted|={'target_table_age_samples','source_support_oldest_age_samples','h56_previous_index','h56_pre_previous_index'}
    permitted|={'h56_'+k+'_'+ch for k in ('correlation','reference') for ch in ('l','r')}
    permitted|={k for k in columns if k.startswith('h56_old_')}
    permitted|={'h56_read_'+k+'_'+ch for k in ('old_source','old_target','in_model','out_model') for ch in ('l','r')}
    need(permitted.issubset(columns),'Exact permitted field budget required')
    protected=[k for k in columns if k not in permitted]
    cases={c['id']:c for c in history['cases']};fixtures=[]
    for f in old['fixtures']:
        need(f['id'] in ('splice-04','splice-06'),'Only original full04/06 declared')
        fixture={k:copy.deepcopy(f[k]) for k in ('id','original','input','normalized_controls','fixed_context_frames')}
        meta=next(c['metadata'] for c in cases[f['id']]['captures'] if c['role']=='SDK-oldglobal' and c['trace'] is False)
        fixture['accepted_physical_controls']=meta['engine_controls'];fixture['accepted_plain_controls']=meta['plain_controls'];fixtures.append(fixture)
    return inventory,hasher,runtime,old,flags,columns,protected,sorted(permitted),fixtures


def prepare(args):
    inv,h,runtime,old,flags,columns,protected,permitted,fixtures=bindings()
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned clean56 plan root required');out.mkdir()
    freeze=out/'freeze';freeze.mkdir();source=freeze/'src';shutil.copytree(LIVE,source)
    runtime_include=freeze/'include';shutil.copytree(runtime['include'],runtime_include)
    need(inv.inventory(source)==inv.inventory(LIVE) and inv.inventory(runtime_include)==runtime['header_inventory'],'Own source/runtime snapshots differ')
    baseline_inventory=inv.inventory(source);fixed_inventory=copy.deepcopy(baseline_inventory)
    fixed_inventory['LowLatencyVoiceEngine.h']={k:identity(CONSUMER/'src/LowLatencyVoiceEngine.h')[k] for k in ('sha256','bytes')}
    inputs=[Path(__file__),GENERATOR,PROBE,COLUMNS,ORIGINAL_OBSERVER,FIXTURES,HISTORICAL,RUNTIME_PLAN,FLAGS_PLAN,LOADING,BRIDGE,HASHER,
        CONSUMER/'source-plan.json',CONSUMER/'released-entry.patch',CONSUMER/'baseline/LowLatencyVoiceEngine.h',CONSUMER/'src/LowLatencyVoiceEngine.h']
    plan=dict(schema='voxshift-clean-entry56-full-vocals-plan-v1',status='source_prepared_not_compiled_rendered_or_audio_read',recipe=identity(__file__),
        sources=[identity(p) for p in inputs],tools=toolchain(),runtime_source_commit=RUNTIME,runtime_origin=identity(RUNTIME_PLAN),
        include=str(runtime_include),header_inventory=runtime['header_inventory'],compiler=old['compiler'],
        compiler_system_include='/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',flags=flags,
        source_snapshot=str(source),baseline_inventory=baseline_inventory,fixed_inventory=fixed_inventory,
        candidate=identity(CONSUMER/'src/LowLatencyVoiceEngine.h'),base_sdk=old['projects']['baseline']['base_sdk'],
        support_inventory=old['projects']['baseline']['support_inventory'],roles=list(ROLES),fixtures=fixtures,
        columns=columns,protected_columns=protected,permitted_columns=permitted,context_fields=CONTEXT,
        telemetry=dict(yin_refined_global_minimum_available=False,unavailable_value='quietNaN',
            reason='Clean current AdaptiveVoiceResult has no refined-global-minimum member; historical column retained with explicit unavailability, no numerical substitute'),
        runtime=dict(rate=44100,block=128,analysis_band_hz=[70,15000],minimum_pitch_window_periods=1,minimum_render_pitch_hz=110,
            gain_time_seconds=.00035,actual_rolling_settings=True,arithmetic='production_default_no_fast_math',no_external_guidance=True),
        comparison=dict(TRACE0_TRACE1_full_PCM_exact=True,baseline_fixed_all_protected_fields_exact=True,accepted_birth_mask_exact=True,
            current_table_dump='At every accepted birth literal header4uint64 then currentLsource,target,currentRsource,target, actualN float32 samples each; whole native-byte hash/size exact',
            actual_read_witness='Const ordinary selectedReader re-read at actual used blendPosition/length; exact Float periodic/innovation reconstruction proves this witness matches actual used sample for these nonidentity controls',
            full_release='At every accepted birth !preCycleValid && preVoicedWeight==0 =>fixedprevious=current. Any strictly positive weight, without tolerance, and every valid-cycle birth keep preCurrent and baselineprevious.',
            precondition_proof='In this no-external-guidance tick, any pre-capture invalidation implies unvoiced/ineligible and cannot produce an accepted birth; voicedWeight changes only after capture. Thus pre-tick cycle/weight equal accepted capture-entry predicate state.'),
        observations=dict(all_accepted_births=True,all_current_model_entries_first128=True,original_fixed_frames_retained=True,
            full_body_suffix_transport_levels=True,all_role_union_peak_and_entry_context=True,no_phase_gain_delay_polarity_fit=True),
        bounds=dict(outer_seconds=360,compile_seconds=30,render_seconds=60,serial=True,core_soft_limit=0),
        no_audio_or_dense_trace_retention=True,no_provider_or_experimental_kernel_substitution=True,
        no_reference_browser_device_or_CPU_claim=True,no_listening_or_production_acceptance=True)
    shutil.copyfile(__file__,out/'vocals56.used.py');write_json(out/'plan.json',plan);print(json.dumps(identity(out/'plan.json')))


def preflight(path):
    parts=bindings();inv,h,runtime,old,flags,columns,protected,permitted,fixtures=parts;p=json.loads(path.read_text())
    need(p['schema']=='voxshift-clean-entry56-full-vocals-plan-v1' and p['recipe']==identity(__file__) and p['tools']==toolchain()
        and p['roles']==list(ROLES) and p['flags']==flags and p['columns']==columns and p['protected_columns']==protected
        and p['permitted_columns']==permitted and p['fixtures']==fixtures and p['runtime_source_commit']==RUNTIME,'Exact reviewed clean56 plan required')
    for item in [p['compiler'],*p['sources']]:need(identity(item['path'])==item,'Bound clean56 source changed: '+item['path'])
    need(inv.inventory(Path(p['source_snapshot']))==p['baseline_inventory'] and inv.inventory(Path(p['include']))==p['header_inventory'],
        'Own clean source/actual58 runtime closure changed')
    return p,parts


def summarize(trace,index,fixture):
    c=lambda name:trace[:,index[name]]
    birth=(c('h56_new_valid')==1.)&(c('h56_new_capture_sample')==c('frame'))
    entries=np.flatnonzero((c('model_valid')==1.)&~np.r_[False,c('model_valid')[:-1]==1.])
    full=birth&(c('h56_pre_cycle_valid')==0.)&(c('h56_pre_voiced_weight')==0.)
    partial=birth&(c('h56_pre_cycle_valid')==0.)&(c('h56_pre_voiced_weight')>0.)
    fields=['frame','h56_pre_cycle_valid','h56_pre_voiced_weight','h56_pre_current_index','h56_pre_current_valid',
        'h56_pre_current_id','h56_current_index','h56_previous_index','h56_new_id','h56_new_N','h56_new_capture_sample']
    ledger=[dict(zip(fields,[float(trace[f,index[k]]) for k in fields])) for f in np.flatnonzero(birth)]
    windows=[]
    for at in entries:
        stop=min(len(trace),int(at)+128);row=dict(frame=int(at),stop=stop,channels={})
        for ch in ('l','r'):
            row['channels'][ch]={}
            for stem in ('dry','periodic','innovation','wet','output'):
                x=c(stem+'_'+ch)[at:stop];row['channels'][ch][stem]=dict(peak=float(np.max(np.abs(x))),rms=rms(x,dtype=np.float64))
            row['channels'][ch]['gain_min']=float(np.min(c('model_gain_'+ch)[at:stop]));row['channels'][ch]['gain_max']=float(np.max(c('model_gain_'+ch)[at:stop]))
        windows.append(row)
    levels=[]
    for label,a,z in [('body',0,fixture['input']['body_frames']),('suffix',fixture['input']['body_frames'],len(trace)),('transport',0,len(trace))]:
        for stem in ('dry','periodic','innovation','wet','output'):
            for ch in ('l','r'):
                x=c(stem+'_'+ch)[a:z];f=int(np.argmax(np.abs(x)));levels.append(dict(partition=label,stem=stem,channel=ch,peak=float(np.max(np.abs(x))),peak_frame=a+f,rms=rms(x,dtype=np.float64)))
    context=set(fixture['fixed_context_frames'])
    for at in entries:context.update(int(at)+d for d in (-1,0,1,16,32,64,128) if 0<=int(at)+d<len(trace))
    for level in levels:context.update(f for f in (level['peak_frame']-1,level['peak_frame'],level['peak_frame']+1) if 0<=f<len(trace))
    positive=c('h56_pre_voiced_weight')[partial]
    return dict(birth_count=int(np.count_nonzero(birth)),entry_frames=[int(f) for f in entries],birth_fields=fields,birth_ledger=ledger,
        full_release_birth_frames=[int(f) for f in np.flatnonzero(full)],partial_release_birth_frames=[int(f) for f in np.flatnonzero(partial)],
        minimum_positive_entry_weight=float(np.min(positive)) if len(positive) else None,
        positive_entry_weights_le1e_9=int(np.count_nonzero(positive<=1.e-9)),entry128=windows,raw_levels=levels,context_frames=sorted(context)),birth,full,partial


def execute(args):
    import resource
    p,parts=preflight(args.plan);inv,h,runtime,old,flags,columns,protected,permitted,fixtures=parts
    need(sha256(args.plan)==args.reviewed_plan_sha,'Root must review exact clean56 plan')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned clean56 result required');out.mkdir()
    report=dict(schema='voxshift-clean-entry56-full-vocals-result-v1',status='started',plan=identity(args.plan),builds=[],cases=[],
        interpretation_blocked=True,audio_retained=False,dense_trace_retained=False,table_bytes_retained=False,device_action=False,CPU_timing_scored=False)
    core=resource.getrlimit(resource.RLIMIT_CORE);work=None;mapping=None
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(p['include'],include);bridge=load(BRIDGE,'clean56_dependencies');projects={};binaries={}
            need(inv.inventory(include)==p['header_inventory'],'Actual copied runtime58 differs')
            probe=work/'observer56.cpp';shutil.copyfile(PROBE,probe)
            need(sha256(probe)==sha256(PROBE),'Owned probe source copy differs')
            for role in ROLES:
                sdk=work/role;shutil.copytree(p['base_sdk'],sdk);shutil.rmtree(sdk/SOURCE);shutil.copytree(p['source_snapshot'],sdk/SOURCE)
                if role=='fixed':shutil.copyfile(p['candidate']['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h')
                expected=p['fixed_inventory' if role=='fixed' else 'baseline_inventory']
                need(inv.inventory(sdk/SOURCE)==expected and all(inv.inventory(sdk/k)==v for k,v in p['support_inventory'].items()),'Actual clean source/support closure differs')
                projects[role]=sdk;binding=bridge.Role(role,sdk,include,RUNTIME,tuple(flags),expected,p['header_inventory'],p['support_inventory'])
                for traced in (0,1):
                    name=role+'-'+str(traced);binary=work/name;dep=out/(name+'.d')
                    argv=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*flags,'-DVOXSHIFT_REALTIME_TEST_ACCESS=1',
                        '-DVOXSHIFT_REENTRY56_TRACE='+str(traced),'-isystem',p['compiler_system_include'],'-I'+str(sdk/SOURCE),'-I'+str(sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row=dict(id=name,argv=argv);report['builds'].append(row);write_json(out/'result.json',report)
                    child=run_case(argv,capture_output=True,text=True,timeout=30);row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);write_json(out/'result.json',report);child.check_returncode()
                    row.update(binary_sha256=sha256(binary),dependencies=bridge.prove_dependencies(dep,binding,extra_sources={probe:sha256(probe)}));binaries[name]=binary
            for fixture in fixtures:
                case=dict(id=fixture['id'],captures=[],roles={});report['cases'].append(case)
                with audio_workspace() as scratch:
                    case['owned_workspace']=str(scratch);original=Path(fixture['original']['local_path']);need(sha256(original)==fixture['original']['local_sha256'],'Local original changed')
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter('always');source=np.ascontiguousarray(read_stereo(original,44100),dtype='<f4')
                    expected=fixture['input'];need(len(caught)==1 and len(source)==expected['body_frames'],'Original decode shape/warning differs')
                    need(hashlib.sha256(source.tobytes()).hexdigest()==expected['body_decoded_f32_sha256'],'Original full body bytes differ')
                    transport=np.pad(source,((0,44100+(-(len(source)+44100))%128),(0,0)));del source
                    need(len(transport)==expected['frames'] and hashlib.sha256(np.ascontiguousarray(transport,dtype='<f4').tobytes()).hexdigest()==expected['decoded_f32_sha256'],'Original tail/framing bytes differ')
                    index={name:i for i,name in enumerate(columns)}
                    for role in ROLES:
                        pair=[];tracepath=scratch/(role+'.f64');tablepath=Path(str(tracepath)+'.tables56')
                        for traced in (0,1):
                            meta=scratch/(role+'-'+str(traced)+'.json');argv=[str(binaries[role+'-'+str(traced)]),'44100','128',str(tracepath) if traced else '-',str(meta),*[format(float(np.float32(v)),'.9g') for v in fixture['normalized_controls']]]
                            output=render_float32(argv,transport,timeout=60);m=json.loads(meta.read_text());digest=hashlib.sha256(np.ascontiguousarray(output,dtype='<f4').tobytes()).hexdigest();pair.append(digest)
                            capture=dict(role=role,trace=bool(traced),argv=argv,complete_PCM_sha256=digest,metadata=m);case['captures'].append(capture);write_json(out/'result.json',report)
                            need(output.shape==transport.shape and m['rate']==44100 and m['block']==128 and m['frames']==len(transport)
                                and m['latency_samples']==0 and m['timed'] is False and m['trace_enabled'] is bool(traced)
                                and m['trace_rows']==(len(transport) if traced else 0) and m['trace_column_count']==169 and m['trace_columns']==columns
                                and m['synthetic_guidance'] is False and m['production_header_instrumented'] is False
                                and m['refined_global_minimum_available'] is False
                                and m['engine_controls']==fixture['accepted_physical_controls'] and m['plain_controls']==fixture['accepted_plain_controls']
                                and np.asarray(m['normalized_controls'],dtype='<f4').tobytes()==np.asarray(fixture['normalized_controls'],dtype='<f4').tobytes()
                                and m['fp_environment']['caller_controls_preserved'] and m['fp_environment']['callback_controls_stable'],'Actual role/physical controls/FP/transport differs')
                            del output
                            if not traced:need(not tracepath.exists() and not tablepath.exists() and m['table_records']==0 and m['table_bytes']==0,'TRACE0 emitted observed data')
                        need(pair[0]==pair[1] and tracepath.stat().st_size==len(transport)*169*8,'Complete TRACE PCM bridge/dimensions failed')
                        mapping=np.memmap(tracepath,dtype='=f8',mode='r',shape=(len(transport),169));c=lambda name:mapping[:,index[name]]
                        observations,birth,full,partial=summarize(mapping,index,fixture)
                        safety={k:float(np.max(c(k))) for k in ('model_failures','filter_failures','future_read_attempts','stale_read_attempts')}
                        state=dict(complete_PCM_sha256=pair[0],protected_hash=h.trace_hash(mapping,[index[k] for k in protected]),
                            accepted_birth_mask=h.trace_hash(birth.astype(np.float64).reshape(-1,1),[0]),observations=observations,safety=safety,
                            model_table_bytes=dict(sha256=sha256(tablepath),bytes=tablepath.stat().st_size,records=m['table_records']),
                            readonly_reader_success=bool(np.all(c('h56_reader_success')==1.)),readonly_read_matches_actual_Float_stems=bool(np.all(c('h56_reread_stems_exact')==1.)))
                        state['refined_global_minimum_explicitly_unavailable']=bool(np.isnan(c('yin_refined_global_minimum')).all())
                        candidate_previous=np.where(full,c('h56_current_index'),c('h56_pre_current_index'))
                        state['birth_previous_rule_exact']=bool(np.array_equal(c('h56_previous_index')[birth],(candidate_previous if role=='fixed' else c('h56_pre_current_index'))[birth]))
                        state['all_positive_entry_previous_retained']=bool(np.array_equal(c('h56_previous_index')[partial],c('h56_pre_current_index')[partial]))
                        case['roles'][role]=state;write_json(out/'result.json',report)
                        need(all(v==0. for v in safety.values()) and state['readonly_reader_success'] and state['readonly_read_matches_actual_Float_stems']
                            and state['refined_global_minimum_explicitly_unavailable'],'Safety/ordinary read or explicit telemetry availability witness failed')
                        need(np.array_equal(c('frame'),np.arange(len(mapping))) and np.array_equal(c('h56_clock'),np.arange(1,len(mapping)+1)),'Actual source clock differs')
                        need(m['table_records']==int(np.count_nonzero(birth)) and m['table_bytes']==tablepath.stat().st_size
                            and tablepath.stat().st_size==int(np.count_nonzero(birth))*32+int(np.sum(c('h56_new_N')[birth]))*16,'Literal current-table dump coverage/size differs')
                        need(state['birth_previous_rule_exact'] and state['all_positive_entry_previous_retained'],'Exact zero/nonzero previous choice failed')
                        if role=='fixed':
                            baseline=case['roles']['baseline'];need(state['protected_hash']==baseline['protected_hash'] and state['accepted_birth_mask']==baseline['accepted_birth_mask'],
                                'Tracker/global/current/capture/model/voicing preservation failed')
                            need(state['model_table_bytes']==baseline['model_table_bytes'],'Current model source/target bytes changed')
                            need(observations['entry_frames']==baseline['observations']['entry_frames'],'Actual current entry clocks changed')
                        cache=scratch/(role+'.context.f64');np.ascontiguousarray(mapping[:,[index[k] for k in CONTEXT]],dtype='=f8').tofile(cache)
                        mapping._mmap.close();mapping=None;tracepath.unlink();tablepath.unlink();write_json(out/'result.json',report)
                    union=set()
                    for state in case['roles'].values():union.update(state['observations']['context_frames'])
                    frames=sorted(union);case['identical_context_frames']=frames;case['identical_context_fields']=CONTEXT
                    for role,state in case['roles'].items():
                        cache=scratch/(role+'.context.f64');mapping=np.memmap(cache,dtype='=f8',mode='r',shape=(len(transport),len(CONTEXT)))
                        state['identical_context_rows']=[[float(v) if np.isfinite(v) else None for v in row] for row in mapping[frames]]
                        mapping._mmap.close();mapping=None;cache.unlink()
                case['owned_workspace_removed']=not scratch.exists();write_json(out/'result.json',report)
            need(preflight(args.plan)[0]==p,'Frozen clean56 source/runtime/plan changed')
            report.update(status='full_current70_15_vocals_exact_invariants_and_raw_signals_complete',interpretation_blocked=False)
    except BaseException as error:
        report.update(status='failure_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        if mapping is not None:mapping._mmap.close()
        resource.setrlimit(resource.RLIMIT_CORE,core);report['owned_workspace_removed']=work is not None and not work.exists();write_json(out/'result.json',report)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B');(prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':main()
