"""One natural04 source-prediction observation; prepare reads no audio.

Two otherwise-identical frozen SDK-bcf binaries: observation0/TRACE0 and
observation1/TRACE1. Root reviews the immutable metadata plan before executing
inside DSP Lab's90-second outer process bound. No correction is applied.
"""
from pathlib import Path
import argparse,copy,importlib.util,json,resource,shutil,sys,warnings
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
OBSERVER=DROP/'source-projection54-observer01/observer54.cpp'
OBSERVER_SHA='ee04d0261f450ce613868db0a6a5c1da8d6da2a146e7d80afa6122b8dcafde17'
SOURCE_PLAN=OBSERVER.parent/'source-plan.json'
SOURCE_PLAN_SHA='a84840e4da6976131c1ab6f2980803bc46a324743ff8ee3ad87f870031154884'
ROLES=(dict(id='SDK-observation0-trace0',observe=0,trace=0),dict(id='SDK-observation1-trace1',observe=1,trace=1))
FRAMES=(17796,17922,464889)
PCM='e8e46c1ec9aad01da05df9aa8f4334e1267dc9e5e9a7f7e71c738a077f6a23f4'
COMMON='da0221b68d342d51773ed08916ee2790cc039728466470be3cc51ea3ec48e63b'
MACROS={'VOXSHIFT_REALTIME_TEST_ACCESS':1,'VOXSHIFT_TEST_APPLIED_PITCH48':1,
    'VOXSHIFT_TEST_CAPTURE_REPRESENTATION50':0,'VOXSHIFT_TEST_SOURCE_CLOCK51':0,
    'VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54':0,'VOXSHIFT_TEST_FRESH_ENTRY52':0,
    'VOXSHIFT_TEST_RELEASED_ENTRY53':0,'VOXSHIFT_OBSERVE_PHYSICAL_PHASE54':0,
    'VOXSHIFT_TEST_PHYSICAL_PHASE54':0}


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
        need(sha256(path)==digest,'Frozen projection54 source/result changed: '+str(path))
    control=load(CONTROL,'projection54_existing_released53_composition')
    natural,restore,h,thin,bridge,loading,old,prior,columns,permitted,protected,fixtures=control.bindings()
    sealed=json.loads(PRIOR_PLAN.read_text());result=json.loads(PRIOR_RESULT.read_text())
    need(result['status']=='both_full_clips_three_roles_and_compact_observations_complete'
         and result['owned_workspace_removed'],'Completed released53 baseline required')
    fixture=copy.deepcopy(next(f for f in sealed['fixtures'] if f['id']=='splice-04'))
    fixture={k:fixture[k] for k in ('id','original','input','expected_PCM','normalized_controls')}
    actual=next(c for c in result['cases'] if c['id']=='splice-04')['roles']['SDK-oldglobal']
    need(fixture['expected_PCM']==actual['complete_PCM_sha256']==PCM and actual['hashes']['common243']==COMMON
         and fixture['input']['frames']==716160 and len(columns)==243,'Exact natural04 SDK baseline required')
    gen=load(OBSERVER.with_suffix('.py'),'projection54_source_only_text_generator')
    source=json.loads(SOURCE_PLAN.read_text())
    need(identity(gen.__file__)==source['generator'] and identity(OBSERVER)==source['observer']
         and gen.source(Path(source['baseline_observer']['path']).read_text())==OBSERVER.read_text(),
         'Observer54 must derive literally from frozen observer51')
    base=Path(source['baseline_observer']['path']).read_text();observed=OBSERVER.read_text()
    need([s for s in base.splitlines() if s.startswith(' X(')]==[s for s in observed.splitlines() if s.startswith(' X(')]
         and gen.RECORD_DOUBLES==8736 and gen.FRAMES['natural04_716160_arm0']==list(FRAMES),
         'Literal243 fields and fixed8736x3 sidecar required')
    need('const auto& reader=e.selectedReader();' in observed and 'const auto reader=e.selectedReader();' not in observed,
         'Selected reader must be borrowed by const reference')
    return control,restore,h,bridge,loading,sealed,fixture,columns,gen


def prepare(args):
    control,restore,h,bridge,loading,sealed,fixture,columns,gen=bindings()
    out=args.output.absolute();need(out.is_relative_to(OWN) and not out.exists(),'Fresh projection54 plan child required');out.mkdir(parents=True)
    plan=dict(schema='voxshift-source-projection54-natural04-plan-v1',status='source_prepared_not_compiled_rendered_or_audio_read',
        recipe=identity(__file__),control=identity(CONTROL),retained_plan=identity(PRIOR_PLAN),retained_result=identity(PRIOR_RESULT),
        observer=identity(OBSERVER),observer_generator=identity(OBSERVER.with_suffix('.py')),observer_source_plan=identity(SOURCE_PLAN),
        tools=toolchain(),compiler=sealed['compiler'],compiler_system_include='/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
        flags=sealed['flags'],macros=MACROS,include=sealed['include'],header_inventory=sealed['header_inventory'],
        shared_header_origin=sealed['shared_header_origin'],project=sealed['projects']['baseline'],fixture=fixture,
        roles=list(ROLES),columns=columns,baseline_complete_PCM_sha256=PCM,baseline_common243_sha256=COMMON,
        frames=list(FRAMES),sidecar=dict(record_doubles=8736,records=3,dtype='native_float64',header=gen.HEADER,
            shifts=gen.SHIFTS,samples=128,status_codes=gen.STATUS),
        runtime=dict(rate=44100,block=128,arm=0,minimum_render_pitch_hz=110.,model_gain_time_seconds=.00035,
            original_zero_suffix_and_controls=True,no_guidance=True,macro_corrections_disabled=True),
        guards=dict(full_PCM='Both complete outputs equal retained SDK e8e46..., including framing and zero suffix',
            common243='Observed entire common243 equals retained released53-run01 SDK hash, no fitted comparison',
            sidecar='Exactly8736x3 native doubles; fixedframes ordered; status0, available1, dry/rawlatest and cache/zerooffset bitexact, supportnewestage>16',
            observer='No DSP mutation; literal243 expressions, selectedReader const reference; same existing float32Fma/neon4 method'),
        exploration=dict(train=[0,112],holdout=[112,128],gain_bounds=[0.,4.],fit='Per-channel per-shift least-squares gain clipped0..4; no intercept',
            selection='Minimum training squared error; fixed ordering0,-1,+1,...,-16,+16 resolves exact ties',
            retain='All33 train/holdout scores per frame/channel, gain/denominator/conditioning, unit-gain baseline, zero-shift gain and selected-shift row',
            invalid='Nonfinite/zero-energy training is retained failure; no favorable gain/error replacement',
            meaning='Frozen present-model retrospective extrapolation; historical global carrier unknown; exploratory fit never quality/release acceptance'),
        bounds=dict(outer_seconds=90,explicit_child_seconds=30,serial=True,core_soft_limit=0),
        no_audio_or_dense_trace_retention=True,no_reference_browser_or_device=True,no_quality_CPU_or_production_acceptance=True)
    shutil.copyfile(__file__,out/'projection54.used.py');write_json(out/'plan.json',plan);print(json.dumps(identity(out/'plan.json')))


def preflight(path):
    parts=bindings();control,restore,h,bridge,loading,sealed,fixture,columns,gen=parts
    plan=json.loads(Path(path).read_text())
    need(plan['schema']=='voxshift-source-projection54-natural04-plan-v1' and plan['recipe']==identity(__file__)
         and plan['tools']==toolchain() and plan['fixture']==fixture and plan['columns']==columns and plan['roles']==list(ROLES)
         and plan['flags']==sealed['flags'] and plan['macros']==MACROS and plan['project']==sealed['projects']['baseline']
         and plan['frames']==list(FRAMES) and plan['baseline_complete_PCM_sha256']==PCM and plan['baseline_common243_sha256']==COMMON,
         'Reviewed projection54 source/plan policy changed')
    for key in ('control','retained_plan','retained_result','observer','observer_generator','observer_source_plan','compiler'):
        need(identity(plan[key]['path'])==plan[key],'Bound source changed: '+key)
    need(loading.inventory(Path(plan['include']))==plan['header_inventory'],'Shared header closure changed')
    return plan,parts


def score_record(record,gen):
    """VoxShift's predeclared diagnostic scoring; retain no samples/matrices."""
    header={name:float(value) if np.isfinite(value) else None for name,value in zip(gen.HEADER,record[:32])}
    state=dict(header=header,status_name=gen.STATUS.get(int(record[7]),'unknown'),valid=False,channels=[])
    problems=[]
    if record[6]!=1. or record[7]!=0.:problems.append('observer unavailable/status')
    if not np.isfinite(record).all():problems.append('nonfinite record')
    if not record[22]>16.:problems.append('heldout input overlaps table support')
    raw=record[32:288].reshape(2,128);prediction=record[288:].reshape(2,33,128)
    equal_bits=lambda a,b:np.asarray(a,dtype='=f8').tobytes()==np.asarray(b,dtype='=f8').tobytes()
    for channel in range(2):
        if not equal_bits(raw[channel,-1],record[25+channel]) or not equal_bits(record[27+channel],record[25+channel]):problems.append('raw latest/dry mismatch '+str(channel))
        if not equal_bits(prediction[channel,0,-1],record[23+channel]) or not equal_bits(record[29+channel],record[23+channel]):problems.append('zero-offset/cache mismatch '+str(channel))
    state['validity_failures']=problems
    if problems:return state
    for channel,name in enumerate(('l','r')):
        x=raw[channel];rows=[]
        for shift,y in zip(gen.SHIFTS,prediction[channel]):
            denominator=float(np.dot(y[:112],y[:112]));numerator=float(np.dot(y[:112],x[:112]))
            row=dict(shift_input_samples=shift,training_prediction_energy=denominator,training_source_cross=numerator)
            if not np.isfinite(denominator) or not np.isfinite(numerator) or denominator<=0.:
                row.update(valid=False,failure='nonfinite_or_zero_training_prediction_energy');rows.append(row);continue
            gain=float(np.clip(numerator/denominator,0.,4.));error=x-gain*y;unit=x-y
            row.update(valid=True,gain=gain,unclipped_gain=numerator/denominator,gain_at_bound=gain==0. or gain==4.,
                train_squared_error=float(np.dot(error[:112],error[:112])),holdout_squared_error=float(np.dot(error[112:],error[112:])),
                train_rms=rms(error[:112],dtype=np.float64),holdout_rms=rms(error[112:],dtype=np.float64),
                unit_gain_train_rms=rms(unit[:112],dtype=np.float64),unit_gain_holdout_rms=rms(unit[112:],dtype=np.float64))
            rows.append(row)
        valid=[row for row in rows if row['valid']]
        chosen=min(valid,key=lambda row:row['train_squared_error']) if valid else None
        state['channels'].append(dict(channel=name,source_train_energy=float(np.dot(x[:112],x[:112])),
            source_holdout_energy=float(np.dot(x[112:],x[112:])),all33=rows,zero_shift=rows[0],selected=chosen,
            valid_all33=len(valid)==33,selection_uses_holdout=False))
    state['valid']=all(row['valid_all33'] for row in state['channels'])
    return state


def execute(args):
    plan,parts=preflight(args.plan);control,restore,h,bridge,loading,sealed,fixture,columns,gen=parts
    need(sha256(args.plan)==args.reviewed_plan_sha,'Root must review exact projection54 plan')
    out=args.output.absolute();need(out.is_relative_to(OWN) and not out.exists(),'Fresh projection54 output child required');out.mkdir(parents=True)
    report=dict(schema='voxshift-source-projection54-natural04-result-v1',status='started',plan=identity(args.plan),builds=[],captures=[],records=[],
        interpretation_blocked=True,audio_retained=False,dense_trace_retained=False,sidecar_retained=False,timing_scored=False,device_action=False,quality_promotion=False)
    core=resource.getrlimit(resource.RLIMIT_CORE);work=None;trace=None;sidecar=None
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        with audio_workspace() as work:
            report['owned_workspace']=str(work);project=plan['project'];sdk=work/'sdk';include=work/'include'
            shutil.copytree(project['base_sdk'],sdk);shutil.copytree(plan['include'],include)
            need(loading.inventory(sdk/SOURCE)==project['source_inventory'] and all(loading.inventory(sdk/p)==v for p,v in project['support_inventory'].items())
                 and loading.inventory(include)==plan['header_inventory'],'Actual source/support/header closure differs')
            probe=work/'projection54.cpp';shutil.copyfile(OBSERVER,probe);binaries={}
            for spec in ROLES:
                name=spec['id'];binary=work/name;dep=out/(name+'.d')
                role=bridge.Role(name,sdk,include,plan['shared_header_origin'],tuple(plan['flags']),project['source_inventory'],plan['header_inventory'],project['support_inventory'])
                argv=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*plan['flags'],
                    *['-D'+key+'='+str(value) for key,value in MACROS.items()],'-DVOXSHIFT_OBSERVE_SOURCE_PROJECTION54='+str(spec['observe']),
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
                name=spec['id'];tracepath=work/(name+'.f64');sidepath=Path(str(tracepath)+'.source54');metapath=work/(name+'.json')
                argv=[str(binaries[name]),'44100','128',str(tracepath) if spec['trace'] else '-',str(metapath),
                    *[format(float(np.float32(v)),'.9g') for v in fixture['normalized_controls']],'110','.00035','0']
                row=dict(id=name,argv=argv,status='capture_started');report['captures'].append(row);write_json(out/'result.json',report)
                output=render_float32(argv,transport,timeout=30);meta=json.loads(metapath.read_text());digest=restore.pcm_hash(output)
                row.update(metadata=meta,complete_PCM_sha256=digest);del output
                need(meta['rate']==44100 and meta['block']==128 and meta['frames']==716160 and meta['latency_samples']==0 and meta['timed'] is False
                    and meta['handoff48_arm']==0 and meta['handoff48_compile_enabled']==1 and meta['capture_representation50_compile_enabled']==0
                    and meta['capture_stage50_available']==0 and meta['source_clock51_compile_enabled']==0
                    and meta['source_projection54_compile_enabled']==spec['observe'] and meta['source_projection54_record_doubles']==8736
                    and meta['source_projection54_records']==(3 if spec['observe'] else 0) and meta['trace_enabled'] is bool(spec['trace'])
                    and meta['trace_rows']==(716160 if spec['trace'] else 0) and meta['trace_columns']==columns and meta['trace_column_count']==243
                    and np.asarray(meta['normalized_controls'],dtype='<f4').tobytes()==np.asarray(fixture['normalized_controls'],dtype='<f4').tobytes(),
                    'Actual role/control/schema differs')
                need(meta['fp_environment']['caller_controls_preserved'] and meta['fp_environment']['callback_controls_stable'],'FP lifecycle differs')
                need(digest==PCM,'Observation bridge completePCM differs from retained SDK')
                if spec['trace']:
                    need(tracepath.stat().st_size==716160*243*8 and sidepath.stat().st_size==3*8736*8,'Trace/sidecar exact dimensions differ')
                    trace=np.memmap(tracepath,dtype='=f8',mode='r',shape=(716160,243));common=h.trace_hash(trace,list(range(243)))
                    row['common243_sha256']=common;need(common==COMMON,'Observed common243 differs from retained SDK')
                    sidecar=np.memmap(sidepath,dtype='=f8',mode='r',shape=(3,8736));row['sidecar_sha256']=sha256(sidepath)
                    index={name:i for i,name in enumerate(columns)}
                    for frame,record in zip(FRAMES,sidecar):
                        state=score_record(record,gen);report['records'].append(state)
                        state['fixed_frame_exact']=bool(record[0]==54. and record[1]==1. and record[2]==frame and record[3]==716160.
                            and record[4]==0. and record[5]==44100. and record[31]==0.)
                        current=np.array([trace[frame,index['h48_read_in_model_l']],trace[frame,index['h48_read_in_model_r']]],dtype='=f8')
                        dry=np.array([trace[frame,index['dry_l']],trace[frame,index['dry_r']]],dtype='=f8')
                        state['common_cache_exact']=record[23:25].tobytes()==current.tobytes();state['common_dry_exact']=record[25:27].tobytes()==dry.tobytes()
                    write_json(out/'result.json',report)
                    need(all(r['valid'] and r['fixed_frame_exact'] and r['common_cache_exact'] and r['common_dry_exact'] for r in report['records']),
                        'Source54 fixed-frame/cache/dry/support/fit validity failed; all scalar failures retained')
                    sidecar._mmap.close();sidecar=None;trace._mmap.close();trace=None;sidepath.unlink();tracepath.unlink()
                else:need(not sidepath.exists() and not tracepath.exists(),'Observation0 must create no trace/sidecar')
                row['status']='capture_and_guards_complete';write_json(out/'result.json',report)
            need(preflight(args.plan)[0]==plan,'Source/plan changed before completion')
            report.update(status='single_natural04_observation_and_exploratory_scores_complete',interpretation_blocked=False)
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
