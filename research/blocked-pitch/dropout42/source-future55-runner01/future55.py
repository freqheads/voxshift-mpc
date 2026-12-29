"""Prospective birth-frozen natural04 source predictions; no audio on prepare.

Fit only genuinely future1..16; hold out future17..32. Root must review the
source/metadata plan before one bounded90-second execution. No correction or
quality/default claim. Failed retrospective54 observations remain unchanged.
"""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,json,math,resource,shutil,sys,warnings
import numpy as np
from dsp_lab.audio import read_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent;DROP=HERE.parent;REPO=DROP.parents[2]
OWN=REPO/'evidence/blocked-pitch/dropout42';SOURCE=Path('plugins/VoxShift/src')
CONTROL=DROP/'released-entry53-runner01/released53.py'
CONTROL_SHA='f71e5ac79885107ba028394768881ca0daba2319a737543d55064cb22c8c1672'
PRIOR_PLAN=OWN/'released53-plan01/plan.json'
PRIOR_PLAN_SHA='e59a5a031d2f07a7cc350e9f6210fa4d539e4ab76c68b7e79390ebab4660076e'
PRIOR_RESULT=OWN/'released53-run01/result.json'
PRIOR_RESULT_SHA='97df55af5d29f6dd77cd8afb38589339561d30ef39f035d79c7a4d43d77d579f'
OBSERVER=DROP/'source-future55-observer01/observer55.cpp'
OBSERVER_SHA='64019e05a08a8226db7845746c4553c10dbff9db363a52a869c294230923e0f4'
SOURCE_PLAN=OBSERVER.parent/'source-plan.json'
SOURCE_PLAN_SHA='213fc1fdeb26c8a00812539e9bb2580d596679e40139772adf908e37d29b4b61'
ROLES=(dict(id='SDK-future0-trace0',observe=0,trace=0),dict(id='SDK-future1-trace1',observe=1,trace=1))
FRAMES=(17796,17922,464889)
OBSERVATIONS=tuple((a,h) for a in FRAMES for h in (16,32))
PCM='e8e46c1ec9aad01da05df9aa8f4334e1267dc9e5e9a7f7e71c738a077f6a23f4'
COMMON='da0221b68d342d51773ed08916ee2790cc039728466470be3cc51ea3ec48e63b'
MACROS={'VOXSHIFT_REALTIME_TEST_ACCESS':1,'VOXSHIFT_TEST_APPLIED_PITCH48':1,
    'VOXSHIFT_TEST_CAPTURE_REPRESENTATION50':0,'VOXSHIFT_TEST_SOURCE_CLOCK51':0,
    'VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54':0,'VOXSHIFT_TEST_FRESH_ENTRY52':0,
    'VOXSHIFT_TEST_RELEASED_ENTRY53':0,'VOXSHIFT_OBSERVE_PHYSICAL_PHASE54':0,
    'VOXSHIFT_TEST_PHYSICAL_PHASE54':0,'VOXSHIFT_OBSERVE_SOURCE_PROJECTION54':0}


def need(ok,message):
    if not ok:raise ValueError(message)


def identity(path):
    path=Path(path);return dict(path=str(path.absolute()),sha256=sha256(path),bytes=path.stat().st_size)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def bindings():
    for path,digest in ((CONTROL,CONTROL_SHA),(PRIOR_PLAN,PRIOR_PLAN_SHA),(PRIOR_RESULT,PRIOR_RESULT_SHA),
                        (OBSERVER,OBSERVER_SHA),(SOURCE_PLAN,SOURCE_PLAN_SHA)):
        need(sha256(path)==digest,'Frozen future55 source/result changed: '+str(path))
    control=load(CONTROL,'future55_existing_released53_composition')
    natural,restore,h,thin,bridge,loading,old,prior,columns,permitted,protected,fixtures=control.bindings()
    sealed=json.loads(PRIOR_PLAN.read_text());result=json.loads(PRIOR_RESULT.read_text())
    need(result['status']=='both_full_clips_three_roles_and_compact_observations_complete'
         and result['owned_workspace_removed'],'Completed released53 baseline required')
    fixture=copy.deepcopy(next(f for f in sealed['fixtures'] if f['id']=='splice-04'))
    fixture={k:fixture[k] for k in ('id','original','input','expected_PCM','normalized_controls')}
    actual=next(c for c in result['cases'] if c['id']=='splice-04')['roles']['SDK-oldglobal']
    need(fixture['expected_PCM']==actual['complete_PCM_sha256']==PCM and actual['hashes']['common243']==COMMON
         and fixture['input']['frames']==716160 and len(columns)==243,'Exact natural04 SDK baseline required')
    gen=load(OBSERVER.with_suffix('.py'),'future55_source_only_text_generator')
    source=json.loads(SOURCE_PLAN.read_text())
    need(identity(gen.__file__)==source['generator'] and identity(OBSERVER)==source['observer']
         and gen.source(Path(source['baseline_observer']['path']).read_text())==OBSERVER.read_text(),
         'Observer54 must derive literally from frozen observer51')
    base=Path(source['baseline_observer']['path']).read_text();observed=OBSERVER.read_text()
    need([s for s in base.splitlines() if s.startswith(' X(')]==[s for s in observed.splitlines() if s.startswith(' X(')]
         and len(gen.HEADER)==48 and gen.RECORD_DOUBLES==2224 and gen.ANCHORS==list(FRAMES) and gen.HORIZONS==[16,32],
         'Literal243 fields and fixed2224x6 prospective sidecar required')
    need('const auto& reader=e.selectedReader();' in observed and 'const auto reader=e.selectedReader();' not in observed,
         'Selected reader must be borrowed by const reference')
    need(identity(source['failed_retrospective_result']['path'])==source['failed_retrospective_result'],'Failed retrospective result changed')
    return control,restore,h,bridge,loading,sealed,fixture,columns,gen


def prepare(args):
    control,restore,h,bridge,loading,sealed,fixture,columns,gen=bindings()
    out=args.output.absolute();need(out.is_relative_to(OWN) and not out.exists(),'Fresh future55 plan child required');out.mkdir(parents=True)
    plan=dict(schema='voxshift-source-future55-natural04-plan-v1',status='source_prepared_not_compiled_rendered_or_audio_read',
        recipe=identity(__file__),control=identity(CONTROL),retained_plan=identity(PRIOR_PLAN),retained_result=identity(PRIOR_RESULT),
        observer=identity(OBSERVER),observer_generator=identity(OBSERVER.with_suffix('.py')),observer_source_plan=identity(SOURCE_PLAN),
        tools=toolchain(),compiler=sealed['compiler'],compiler_system_include='/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
        flags=sealed['flags'],macros=MACROS,include=sealed['include'],header_inventory=sealed['header_inventory'],
        shared_header_origin=sealed['shared_header_origin'],project=sealed['projects']['baseline'],fixture=fixture,
        roles=list(ROLES),columns=columns,baseline_complete_PCM_sha256=PCM,baseline_common243_sha256=COMMON,
        anchors=list(FRAMES),observations=[dict(anchor=a,horizon=h,frame=a+h) for a,h in OBSERVATIONS],
        sidecar=dict(record_doubles=2224,records=6,dtype='native_float64',header=gen.HEADER,shifts=gen.SHIFTS,
            samples=32,status_codes=gen.STATUS,layout=['header48','rawfuture[channel2][time32]','frozenprediction[channel2][shift33][time32]']),
        runtime=dict(rate=44100,block=128,arm=0,minimum_render_pitch_hz=110.,model_gain_time_seconds=.00035,
            original_zero_suffix_and_controls=True,no_guidance=True,macro_corrections_disabled=True),
        guards=dict(full_PCM='Both complete outputs equal retained SDK e8e46..., including framing and zero suffix',
            common243='Observed common243 equals retained released53 SDK da0221... unfitted',
            anchor='Actual current birth on each original anchor; available old/new models; zero-shift/zero-future cache bitexact',
            support='Both source raw-support latest indices computed from actual start/period/N and sinc leftSupport31 precede anchor+1; training/holdout entirely AFTER construction support',
            future='All32 predictions frozen before anchor+1 exists; exact frozenprediction and future1..16 raw prefix at+16/+32; latest raw bitexact dry; no live-model refit',
            observer='Literal243 fields; selectedReader const reference; unchanged float32Fma/neon4 reads; no engine mutation'),
        exploration=dict(train_future_offsets=[1,16],holdout_future_offsets=[17,32],gain_bounds=[0.,4.],
            fit='Per-channel per-shift least-squares gain clipped0..4 using ONLY future1..16; no intercept',
            selection='Minimum training squared error; fixed0,-1,+1,...,-16,+16 order resolves exact ties; never use holdout for selection',
            retain='All33 training/heldout scores, unit-gain scores, gain/conditioning, source energies, zero-shift and training-selected row, raw/frozen hashes, validity failures',
            meaning='Causal future source-predictability diagnostic; frozen anchor global seed+captured per-generation Hz and weight; not future actual-engine output or sound acceptance'),
        bounds=dict(outer_seconds=90,explicit_child_seconds=30,serial=True,core_soft_limit=0),
        no_audio_or_dense_trace_retention=True,no_reference_browser_or_device=True,no_quality_CPU_or_production_acceptance=True)
    shutil.copyfile(__file__,out/'future55.used.py');write_json(out/'plan.json',plan);print(json.dumps(identity(out/'plan.json')))


def preflight(path):
    parts=bindings();control,restore,h,bridge,loading,sealed,fixture,columns,gen=parts
    plan=json.loads(Path(path).read_text())
    need(plan['schema']=='voxshift-source-future55-natural04-plan-v1' and plan['recipe']==identity(__file__)
        and plan['tools']==toolchain() and plan['fixture']==fixture and plan['columns']==columns and plan['roles']==list(ROLES)
        and plan['flags']==sealed['flags'] and plan['macros']==MACROS and plan['project']==sealed['projects']['baseline']
        and plan['anchors']==list(FRAMES) and plan['observations']==[dict(anchor=a,horizon=h,frame=a+h) for a,h in OBSERVATIONS]
        and plan['baseline_complete_PCM_sha256']==PCM and plan['baseline_common243_sha256']==COMMON,'Reviewed future55 source/plan changed')
    for key in ('control','retained_plan','retained_result','observer','observer_generator','observer_source_plan','compiler'):
        need(identity(plan[key]['path'])==plan[key],'Bound source changed: '+key)
    need(loading.inventory(Path(plan['include']))==plan['header_inventory'],'Shared header closure changed')
    return plan,parts


def score_record(record,gen,anchor,horizon):
    header={name:float(value) if np.isfinite(value) else None for name,value in zip(gen.HEADER,record[:48])}
    code=int(record[9]) if np.isfinite(record[9]) else -1
    state=dict(header=header,status_name=gen.STATUS.get(code,'unknown'),valid=False,channels=[])
    problems=[]
    if record[8]!=1. or code!=0:problems.append('observer unavailable/status')
    if not np.isfinite(record[:48]).all():problems.append('nonfinite header')
    if not (record[0]==55. and record[1]==1. and record[2]==anchor and record[3]==anchor+horizon and record[4]==horizon
        and record[5]==716160. and record[6]==0. and record[7]==44100. and record[10]==1. and record[11]==32.
        and record[24]==anchor and record[44]==0. and record[45]==1. and record[46]==anchor+1 and record[47]==anchor+32):
        problems.append('fixed birth/frame/role/freeze identity')
    if np.isfinite(record[:48]).all():
        for n,start,period,age,latest in ((18,26,28,30,32),(19,27,29,31,33)):
            end=record[start]+record[period]*(record[n]-1.)/record[n]
            expected_age=math.floor(anchor-end+1.)-31.-1.
            expected_latest=anchor-expected_age+1.
            if not (record[age]==expected_age and record[latest]==expected_latest and expected_latest<anchor+1):
                problems.append('raw construction support overlaps future training/holdout')
    raw=record[48:112].reshape(2,32);prediction=record[112:].reshape(2,33,32)
    bits=lambda a,b:np.asarray(a,dtype='=f8').tobytes()==np.asarray(b,dtype='=f8').tobytes()
    if not np.isfinite(raw[:,:horizon]).all() or not np.isfinite(prediction).all():problems.append('nonfinite observed future/prediction')
    if horizon==16 and not np.isnan(raw[:,16:]).all():problems.append('unobserved future must remain unavailable')
    for channel in range(2):
        if not bits(raw[channel,horizon-1],record[40+channel]) or not bits(record[42+channel],record[40+channel]):problems.append('future latest raw/dry mismatch '+str(channel))
        if not bits(record[36+channel],record[34+channel]):problems.append('zero-offset anchor cache mismatch '+str(channel))
    state['validity_failures']=problems
    if problems:return state
    state['raw_training_f64_sha256']=hashlib.sha256(np.ascontiguousarray(raw[:,:16],dtype='=f8').tobytes()).hexdigest()
    state['frozen_prediction_f64_sha256']=hashlib.sha256(np.ascontiguousarray(prediction,dtype='=f8').tobytes()).hexdigest()
    for channel,name in enumerate(('l','r')):
        x=raw[channel];rows=[]
        for shift,y in zip(gen.SHIFTS,prediction[channel]):
            denominator=float(np.dot(y[:16],y[:16]));numerator=float(np.dot(y[:16],x[:16]))
            row=dict(shift_input_samples=shift,training_prediction_energy=denominator,training_source_cross=numerator)
            if not np.isfinite(denominator) or not np.isfinite(numerator) or denominator<=0.:
                row.update(valid=False,failure='nonfinite_or_zero_training_prediction_energy');rows.append(row);continue
            gain=float(np.clip(numerator/denominator,0.,4.));training=x[:16]-gain*y[:16];unit=x[:16]-y[:16]
            row.update(valid=True,gain=gain,unclipped_gain=numerator/denominator,gain_at_bound=gain==0. or gain==4.,
                train_squared_error=float(np.dot(training,training)),train_rms=rms(training,dtype=np.float64),
                unit_gain_train_rms=rms(unit,dtype=np.float64),holdout_available=horizon==32)
            if horizon==32:
                error=x[16:32]-gain*y[16:32];unit_holdout=x[16:32]-y[16:32]
                row.update(holdout_squared_error=float(np.dot(error,error)),holdout_rms=rms(error,dtype=np.float64),
                    unit_gain_holdout_rms=rms(unit_holdout,dtype=np.float64))
            rows.append(row)
        valid=[row for row in rows if row['valid']];chosen=min(valid,key=lambda row:row['train_squared_error']) if valid else None
        state['channels'].append(dict(channel=name,source_train_energy=float(np.dot(x[:16],x[:16])),
            source_holdout_energy=float(np.dot(x[16:32],x[16:32])) if horizon==32 else None,
            all33=rows,zero_shift=rows[0],selected=chosen,valid_all33=len(valid)==33,selection_uses_holdout=False))
    state['valid']=all(row['valid_all33'] for row in state['channels'])
    return state


def execute(args):
    plan,parts=preflight(args.plan);control,restore,h,bridge,loading,sealed,fixture,columns,gen=parts
    need(sha256(args.plan)==args.reviewed_plan_sha,'Root must review exact future55 plan')
    out=args.output.absolute();need(out.is_relative_to(OWN) and not out.exists(),'Fresh future55 output child required');out.mkdir(parents=True)
    report=dict(schema='voxshift-source-future55-natural04-result-v1',status='started',plan=identity(args.plan),builds=[],captures=[],records=[],
        interpretation_blocked=True,audio_retained=False,dense_trace_retained=False,sidecar_retained=False,timing_scored=False,device_action=False,quality_promotion=False)
    core=resource.getrlimit(resource.RLIMIT_CORE);work=None;trace=None;sidecar=None
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        with audio_workspace() as work:
            report['owned_workspace']=str(work);project=plan['project'];sdk=work/'sdk';include=work/'include'
            shutil.copytree(project['base_sdk'],sdk);shutil.copytree(plan['include'],include)
            need(loading.inventory(sdk/SOURCE)==project['source_inventory'] and all(loading.inventory(sdk/p)==v for p,v in project['support_inventory'].items())
                and loading.inventory(include)==plan['header_inventory'],'Actual source/support/header closure differs')
            probe=work/'future55.cpp';shutil.copyfile(OBSERVER,probe);binaries={}
            for spec in ROLES:
                name=spec['id'];binary=work/name;dep=out/(name+'.d')
                role=bridge.Role(name,sdk,include,plan['shared_header_origin'],tuple(plan['flags']),project['source_inventory'],plan['header_inventory'],project['support_inventory'])
                argv=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*plan['flags'],
                    *['-D'+key+'='+str(value) for key,value in MACROS.items()],'-DVOXSHIFT_OBSERVE_SOURCE_FUTURE55='+str(spec['observe']),
                    '-DVOXSHIFT_DROPOUT42_TRACE='+str(spec['trace']),'-isystem',plan['compiler_system_include'],
                    '-I'+str(sdk/SOURCE),'-I'+str(sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                row=dict(id=name,argv=argv,status='compile_started');report['builds'].append(row);write_json(out/'result.json',report)
                child=run_case(argv,capture_output=True,text=True,timeout=30);row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);child.check_returncode()
                row.update(status='compiled',binary=identity(binary),dependencies=bridge.prove_dependencies(dep,role,extra_sources={probe:sha256(probe)}));binaries[name]=binary
            path=Path(fixture['original']['local_path']);need(sha256(path)==fixture['original']['local_sha256'],'Local original differs')
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always');source=np.ascontiguousarray(read_stereo(path,44100),dtype='<f4')
            expected=fixture['input'];need(len(caught)==1 and len(source)==expected['body_frames'] and restore.pcm_hash(source)==expected['body_decoded_f32_sha256'],'Original decode differs')
            transport=np.pad(source,((0,44100+(-(len(source)+44100))%128),(0,0)));del source
            need(len(transport)==716160 and restore.pcm_hash(transport)==expected['decoded_f32_sha256'],'Full transport differs')
            for spec in ROLES:
                name=spec['id'];tracepath=work/(name+'.f64');sidepath=Path(str(tracepath)+'.future55');metapath=work/(name+'.json')
                argv=[str(binaries[name]),'44100','128',str(tracepath) if spec['trace'] else '-',str(metapath),
                    *[format(float(np.float32(v)),'.9g') for v in fixture['normalized_controls']],'110','.00035','0']
                row=dict(id=name,argv=argv,status='capture_started');report['captures'].append(row);write_json(out/'result.json',report)
                output=render_float32(argv,transport,timeout=30);meta=json.loads(metapath.read_text());digest=restore.pcm_hash(output)
                row.update(metadata=meta,complete_PCM_sha256=digest,output_shape=list(output.shape));shape=output.shape;del output
                need(shape==transport.shape and meta['rate']==44100 and meta['block']==128 and meta['frames']==716160
                    and meta['latency_samples']==0 and meta['timed'] is False and meta['handoff48_arm']==0 and meta['handoff48_compile_enabled']==1
                    and meta['capture_representation50_compile_enabled']==0 and meta['capture_stage50_available']==0 and meta['source_clock51_compile_enabled']==0
                    and meta['source_future55_compile_enabled']==spec['observe'] and meta['source_future55_record_doubles']==2224
                    and meta['source_future55_records']==(6 if spec['observe'] else 0) and meta['trace_enabled'] is bool(spec['trace'])
                    and meta['trace_rows']==(716160 if spec['trace'] else 0) and meta['trace_columns']==columns and meta['trace_column_count']==243
                    and np.asarray(meta['normalized_controls'],dtype='<f4').tobytes()==np.asarray(fixture['normalized_controls'],dtype='<f4').tobytes(),
                    'Actual role/control/schema differs')
                need(meta['fp_environment']['caller_controls_preserved'] and meta['fp_environment']['callback_controls_stable'],'FP lifecycle differs')
                need(digest==PCM,'Observation bridge completePCM differs from retained SDK')
                if spec['trace']:
                    need(tracepath.stat().st_size==716160*243*8 and sidepath.stat().st_size==6*2224*8,'Trace/sidecar dimensions differ')
                    trace=np.memmap(tracepath,dtype='=f8',mode='r',shape=(716160,243));common=h.trace_hash(trace,list(range(243)))
                    row['common243_sha256']=common;need(common==COMMON,'Observed common243 differs from retained SDK')
                    sidecar=np.memmap(sidepath,dtype='=f8',mode='r',shape=(6,2224));row['sidecar_sha256']=sha256(sidepath)
                    index={name:i for i,name in enumerate(columns)};by_anchor={}
                    for (anchor,horizon),record in zip(OBSERVATIONS,sidecar):
                        state=score_record(record,gen,anchor,horizon);report['records'].append(state)
                        current=np.array([trace[anchor,index['h48_read_in_model_l']],trace[anchor,index['h48_read_in_model_r']]],dtype='=f8')
                        anchor_dry=np.array([trace[anchor,index['dry_l']],trace[anchor,index['dry_r']]],dtype='=f8')
                        observation_dry=np.array([trace[anchor+horizon,index['dry_l']],trace[anchor+horizon,index['dry_r']]],dtype='=f8')
                        state['common_anchor_cache_exact']=record[34:36].tobytes()==current.tobytes()
                        state['common_anchor_dry_exact']=record[38:40].tobytes()==anchor_dry.tobytes()
                        state['common_observation_dry_exact']=record[40:42].tobytes()==observation_dry.tobytes()
                        if horizon==16:by_anchor[anchor]=state
                        else:
                            first=by_anchor[anchor]
                            state['future_training_prefix_exact']=bool(state.get('raw_training_f64_sha256')==first.get('raw_training_f64_sha256') and state.get('raw_training_f64_sha256'))
                            state['anchor_frozen_predictions_exact']=bool(state.get('frozen_prediction_f64_sha256')==first.get('frozen_prediction_f64_sha256') and state.get('frozen_prediction_f64_sha256'))
                    write_json(out/'result.json',report)
                    need(all(r['valid'] and r['common_anchor_cache_exact'] and r['common_anchor_dry_exact'] and r['common_observation_dry_exact']
                        and (r['header']['horizon']==16 or r['future_training_prefix_exact'] and r['anchor_frozen_predictions_exact']) for r in report['records']),
                        'Future55 causal-support/freeze/cache/dry/fit guard failed; all scalar failures retained')
                    sidecar._mmap.close();sidecar=None;trace._mmap.close();trace=None;sidepath.unlink();tracepath.unlink()
                else:need(not sidepath.exists() and not tracepath.exists(),'Observation0 must create no trace/sidecar')
                row['status']='capture_and_guards_complete';write_json(out/'result.json',report)
            need(preflight(args.plan)[0]==plan,'Source/plan changed before completion')
            report.update(status='single_natural04_causal_future_observation_and_exploratory_scores_complete',interpretation_blocked=False)
    except BaseException as error:
        report.update(status='failure_retained_interpretation_blocked',error_type=type(error).__name__,error=str(error));raise
    finally:
        if sidecar is not None:sidecar._mmap.close()
        if trace is not None:trace._mmap.close()
        resource.setrlimit(resource.RLIMIT_CORE,core);report['owned_workspace_removed']=work is not None and not work.exists();write_json(out/'result.json',report)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    p=sub.add_parser('prepare');p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('execute');p.add_argument('--plan',type=Path,required=True);p.add_argument('--reviewed-plan-sha',required=True);p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Use-I-B without-O');(prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':main()
