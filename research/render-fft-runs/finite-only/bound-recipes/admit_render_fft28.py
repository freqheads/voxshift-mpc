"""VoxShift study28 execution/readiness and callback admission policy.

Prepared source only. Existing DSP Lab run_case owns process/scratch execution.
A successful summary never substitutes for an exit-zero bound process receipt.
"""
from pathlib import Path
import argparse,json,math,os,shlex,subprocess,sys,time
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import run_case
from study28_policy import PIN,OUT,STUDY,bound,ident

RATE,BLOCK,WARMUP,ITERATIONS,PAIRS=44100,128,242,2048,6
FRAMES=(WARMUP+ITERATIONS)*BLOCK
DEADLINE=BLOCK/RATE
READY=OUT/'execution-binding28.json'

def frozen_recipes():
    return {str(p.relative_to(OUT)):sha256(p) for p in sorted(OUT.iterdir()) if p.is_file() and (p.suffix=='.py' or p.name in ('source-binding28.json','render-fft-trial-policy28.json','composition-definitions28-full.json','telemetry-probe-source28.json','original20-inputs-controls28.json'))}

def readiness(args):
    binding,package=bound()
    published=json.loads((OUT/'published-binding28.json').read_text())
    if published.get('post_binding_files')!={name:sha256(OUT/name) for name in published['post_binding_files']}:raise ValueError('Final published pin binding required')
    from alternative_quality28 import source_binding
    if source_binding()!=binding['quality_source_bindings']:raise ValueError('Original25 named quality source/policy hashes changed')
    if READY.exists():raise FileExistsError(READY)
    value={'schema':'voxshift-render-fft28-execution-binding-v1','study':STUDY,'shared_pin':PIN,'package':package,'prepared_manifest':ident(OUT/'preparation-manifest28.json'),'recipes':frozen_recipes(),'ready_for_future_builds':True,'built_or_measured':False,'limits':'Root final immutable pin + current source/recipe/installed-header binding only; no candidate/result admission.'}
    write_json(READY,value);print(READY)

def ready():
    _,package=bound();value=json.loads(READY.read_text())
    published=json.loads((OUT/'published-binding28.json').read_text())
    if published.get('post_binding_files')!={name:sha256(OUT/name) for name in published['post_binding_files']}:raise ValueError('Published recipe/policy binding drifted')
    if value.get('schema')!='voxshift-render-fft28-execution-binding-v1' or value.get('study')!=STUDY or value.get('shared_pin')!=PIN or value.get('package')!=package or value.get('recipes')!=frozen_recipes() or value.get('prepared_manifest')!=ident(OUT/'preparation-manifest28.json'):
        raise ValueError('Root final execution binding changed or missing')
    return value

def stage(args):
    ready();stage_name=args.stage
    if stage_name in ('native-preflights','device'):functional_admission()
    if stage_name=='device':
        native=json.loads((OUT/'native-admission28.json').read_text())
        if native.get('study')!=STUDY or native.get('target')!='native' or native.get('full60_quality_pitch_bridge_gate_pass') is not True or native.get('complete_ARM_callback_gate_pass') is not False or native.get('source_process')!=ident(OUT/'process-native-preflights28.json'):
            raise ValueError('Root-reviewed matching native-only full60 admission required before device stage')
    receipt=OUT/('process-'+stage_name+'28.json');log=OUT/('process-'+stage_name+'28.log')
    if receipt.exists() or log.exists():raise FileExistsError('Fresh stage receipt/log required; no overwrite/retry')
    scripts={'build':'build_render_fft28.py','functional':'source_functional28.py','probe-build':'build_telemetry_probe28.py'}
    if stage_name in scripts:
        command=[sys.executable,str(OUT/scripts[stage_name])]
        artifact={'build':OUT/'build28-full.json','functional':OUT/'source-functional28-full.json','probe-build':OUT/'probe-build28.json'}[stage_name]
    elif stage_name=='guard-tests':
        binding,_=bound();root=Path(binding['maintained_candidate_source']).parents[2]
        command=[sys.executable,str(root/'tests/test_render_fft_policies.py'),'-v'];artifact=None
    else:
        if not args.plan or not args.output or not args.quiet_window:raise ValueError('Plan, fresh output and root-owned serial quiet-window name required')
        target='native' if stage_name=='native-preflights' else 'device'
        command=[sys.executable,str(OUT/'compare_render_fft28.py'),'run','--plan',str(args.plan.resolve(strict=True)),'--target',target,'--quiet-window',args.quiet_window,'--output',str(args.output.resolve())]
        if stage_name=='native-preflights':command+=['--preflights-only']
        artifact=args.output.resolve()/'summary.json'
        if args.output.exists():raise FileExistsError(args.output)
    environment=dict(os.environ)
    if stage_name=='guard-tests':
        sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
        environment['CXXFLAGS']=shlex.join(['-isystem',str(sdk/'usr/include/c++/v1')])
    value={'environment_policy':{key:environment.get(key) for key in ('CXX','CXXFLAGS')},'schema':'voxshift-render-fft28-process-exit-v1','study':STUDY,'stage':stage_name,'execution_binding':ident(READY),'argv':command,'started_unix':time.time(),'returncode':None,'artifact':None,'evidence_files':{},'log':None}
    write_json(receipt,value)
    try:
        with log.open('w') as stream:
            result=run_case(command,stdout=stream,stderr=stream,env=environment)
        value['returncode']=result.returncode
    except BaseException as error:
        value['error']=repr(error);raise
    finally:
        value['ended_unix']=time.time()
        if log.is_file():value['log']=ident(log)
        if artifact and artifact.is_file():
            value['artifact']=ident(artifact)
            if stage_name in ('native-preflights','device'):
                value['evidence_files']={str(p.relative_to(artifact.parent)):sha256(p) for p in sorted(artifact.parent.rglob('*.json')) if p.is_file()}
        write_json(receipt,value)
    print(receipt)
    if value['returncode']!=0:raise SystemExit(value['returncode'] if value['returncode']>0 else 1)

def process(stage_name):
    path=OUT/('process-'+stage_name+'28.json');row=json.loads(path.read_text())
    if row.get('schema')!='voxshift-render-fft28-process-exit-v1' or row.get('study')!=STUDY or row.get('stage')!=stage_name or row.get('returncode')!=0 or row.get('execution_binding')!=ident(READY):
        raise ValueError('Bound actual exit-zero process required: '+stage_name)
    if not isinstance(row.get('started_unix'),(int,float)) or not isinstance(row.get('ended_unix'),(int,float)) or row['ended_unix']<row['started_unix']:
        raise ValueError('Process lifetime missing')
    if row.get('log')!=ident(OUT/('process-'+stage_name+'28.log')):raise ValueError('Bound process log changed')
    if row.get('artifact') and row['artifact']!=ident(row['artifact']['path']):raise ValueError('Bound process artifact changed')
    return row

def functional_admission():
    binding,package=bound()
    build=process('build');functional=process('functional');probe=process('probe-build');guards=process('guard-tests')
    if build['argv']!=[sys.executable,str(OUT/'build_render_fft28.py')] or functional['argv']!=[sys.executable,str(OUT/'source_functional28.py')] or probe['argv']!=[sys.executable,str(OUT/'build_telemetry_probe28.py')]:
        raise ValueError('Exact build/functional/probe command changed')
    guard_log=Path(guards['log']['path']).read_text()
    if 'skipped=' in guard_log or 'OK' not in guard_log or 'Ran 4 tests' not in guard_log:raise ValueError('All four actual compiler guard/isolation/usage tests must run without skip')
    build_data=json.loads(Path(build['artifact']['path']).read_text())
    if build_data.get('status')!='built-no-timing' or build_data.get('study')!=STUDY or build_data['dsp_lab']!=package or build_data['source_binding']!=ident(OUT/'source-binding28.json'):raise ValueError('Completed matched build required')
    for label,item in build_data['projects'].items():
        if item.get('returncode')!=0 or item['source_headers']!=binding['source_files'][label]:raise ValueError('Actual build role failed or source map changed')
        for relative,digest in item['binaries'].items():
            if sha256(Path(item['path'])/relative)!=digest:raise ValueError('Built binary changed')
    f=json.loads(Path(functional['artifact']['path']).read_text())
    if f.get('passed') is not True or f.get('study')!=STUDY or f.get('dsp_lab')!=package or f.get('build_receipt')!=build['artifact']:raise ValueError('Matching full routing and actual usage/fallback/allocation witness required')
    if set(f['comparison'])!={'rolling110_gate_probe.cpp','render_fft_policy_probe.cpp'}:raise ValueError('Both functional fixtures required')
    for result in f['comparison'].values():
        if len(result['variants'])!=2 or not all(row['functional']['passed'] for row in result['variants']):raise ValueError('Actual fixture variant failed')
    p=json.loads(Path(probe['artifact']['path']).read_text())
    if p['dsp_lab']!=package or p['source_sha256']!=sha256(OUT/'alternative_telemetry_probe.cpp'):raise ValueError('Matching telemetry source required')
    for target in ('native','arm64'):
        row=p['builds'][target]
        if row['returncode']!=0 or row['sha256']!=sha256(row['path']):raise ValueError('Actual target probe failed or changed')
    return build_data

def callbacks(record,case,timed,target,own):
    import numpy as np
    if any(record.get(key)!=value for key,value in {'rate':RATE,'block':BLOCK,'frames':FRAMES,'latency_samples':0,'timed':timed}.items()):raise ValueError('Raw callback contract differs')
    rows=np.asarray(record['callbacks'],dtype=float)
    if rows.shape!=(WARMUP+ITERATIONS,4) or not np.isfinite(rows).all():raise ValueError('Every full four-column cold/warmup/measured callback row is required')
    if np.any(rows[:,:2]<0) or (timed and np.any(rows[:,0]<=0)) or (not timed and np.any(rows[:,:2]!=0)):raise ValueError('Raw clock columns invalid')
    if target=='device' and timed and np.any(rows[:,2:]<0):raise ValueError('Actual ARM CPU endpoint observations required')
    fp=record.get('fp_environment',{})
    if not fp.get('all_observed_round_to_nearest') or not fp.get('observed_caller_fpcr_preserved'):raise ValueError('Observed FP contract failed')
    physical=np.asarray([case[k] for k in ('output','pitch','formant','link','mode','drive','mix','bypass')],dtype=np.float32)
    expected=(physical-np.asarray([-24,-12,-12,0,0,0,0,0],dtype=np.float32))/np.asarray([36,24,24,1,2,100,100,1],dtype=np.float32)
    if not np.allclose(record['normalized_controls'],expected,rtol=0,atol=1.e-7):raise ValueError('Original normalized controls differ')
    for key in ('normalized_controls','rate','block','frames','latency_samples','clock','fp_environment'):
        if own[key]!=record[key]:raise ValueError('Raw record OWN metadata differs')
    if not isinstance(own.get('output_sha256'),str) or len(own['output_sha256'])!=64:raise ValueError('Full output digest missing')
    return rows

def result_admission(args):
    import numpy as np
    ready();functional_admission()
    stage_name='native-preflights' if args.target=='native' else 'device';proc=process(stage_name)
    path=Path(proc['artifact']['path']);folder=path.parent;report=json.loads(path.read_text())
    if proc['evidence_files']!={str(p.relative_to(folder)):sha256(p) for p in sorted(folder.rglob('*.json')) if p.is_file()}:raise ValueError('Bound raw JSON evidence set changed')
    plan_path=Path(report['plan']['path']);plan=json.loads(plan_path.read_text())
    from compare_render_fft28 import read_plan
    read_plan(plan_path)
    if report['plan']!=ident(plan_path) or plan.get('target_identity')!=args.target or plan.get('study')!=STUDY or report.get('target')!=args.target:raise ValueError('Separate target/study plan mismatch')
    expected_argv=[sys.executable,str(OUT/'compare_render_fft28.py'),'run','--plan',str(plan_path),'--target',args.target,'--quiet-window',report['quiet_window'],'--output',str(folder)]
    if args.target=='native':expected_argv+=['--preflights-only']
    if proc['argv']!=expected_argv:raise ValueError('Actual command does not match the full declared target stage')
    if report.get('candidate_render_plan')!=plan['candidate_render_plan']:raise ValueError('Result render-plan identity changed')
    cases=plan['cases'];ids=[case['id'] for case in cases]
    if len(ids)!=20 or len(set(ids))!=20 or report.get('preflight_case_order')!=ids or set(report['preflights'])!=set(ids):raise ValueError('All original20 preflights required')
    expected_inputs=json.loads((OUT/'original20-inputs-controls28.json').read_text())['cases']
    if cases!=expected_inputs:raise ValueError('Original20 input/control metadata differs')
    if not report.get('all_declared_preflights_completed') or not report.get('all_untimed_output_pitch_gates_pass'):raise ValueError('All60/pitch gate incomplete')
    if len(report.get('observer_calibration',[]))!=4 or not all(v['passed'] for v in report['observer_calibration']):raise ValueError('Independent observer calibration failed')
    pitches=[]
    for case in cases:
        cid=case['id'];variants=report['preflights'][cid]
        if set(variants)!={'reference','pin17-reference','candidate'}:raise ValueError('All three original preflight labels required')
        for label,item in variants.items():
            raw=json.loads((folder/(cid+'-'+label+'-preflight.json')).read_text())
            if raw['own']!=item['own']:raise ValueError('Summary/raw preflight OWN differs')
            callbacks(raw['metadata'],case,False,args.target,raw['own'])
            if item['unfitted_output_pitch']!=raw['metadata'].get('unfitted_output_pitch'):raise ValueError('Raw independent pitch observation differs')
            if item['unfitted_output_pitch'] is not None:pitches.append(item['unfitted_output_pitch'])
    if len(pitches)!=12 or not all(p['passed'] and p['cents_limit']==25. and len(p['channels'])==2 and all(c['passed'] and c['error_cents'] is not None and math.isfinite(c['error_cents']) and abs(c['error_cents'])<=25. for c in p['channels']) for p in pitches):raise ValueError('Twelve independent stereo output-pitch gates required')
    quality=report['numerical_quality']
    binding,_=bound()
    if quality.get('named_function_sources')!=binding['quality_source_bindings']:raise ValueError('Quality functions/policy differ from frozen25')
    if quality!=json.loads((folder/'numerical-quality/summary.json').read_text()) or not quality['pass'] or quality['actual_cases']!=20 or not quality['calibration_pass'] or not quality['numeric_spectral_pass'] or not quality['pin17_pin28_exact_pass'] or set(quality['cases'])!=set(ids) or set(quality['pin17_bridge'])!=set(ids):raise ValueError('Full unchanged quality/calibration/original17 bridge cohort required')
    for cid in ids:
        q=quality['cases'][cid]
        if ident(q['path'])!={k:q[k] for k in ('path','sha256')}:raise ValueError('Quality evidence changed')
        row=json.loads(Path(q['path']).read_text())
        if not q['pass'] or not row['pass'] or not row['numeric']['pass'] or not row['spectral']['pass']:raise ValueError('Scalar/local/band/quietHF/harmonic gate failed')
        bridge=quality['pin17_bridge'][cid]
        if not bridge['pass'] or not bridge['full_output_bytes_exact'] or not bridge['accepted_controls_exact']:raise ValueError('Original17 exact bridge failed')
    cleanup=report.get('temporary_cleanup','')
    if cleanup not in ('DSP Lab audio_workspace scopes closed; no generated audio retained','Exact owned binaries/metadata and empty remote directory removed'):raise ValueError('Actual cleanup did not complete')
    timing_pass=False
    if args.target=='native':
        if report.get('status')!='completed_native_preflights_only_no_timing_no_cpu_admission' or not report.get('preflights_only') or report.get('timing_started') or report.get('pairs') or report.get('comparisons') or report.get('recorded_timing_case_starts') or report.get('cpu_admission') or not report.get('no_timing_or_cpu_admission') or report.get('all_declared_cases_timed'):raise ValueError('Native preflights must retain explicit no-timing/no-CPU status')
    else:
        if report.get('status')!='completed_descriptive_callback_comparison' or report.get('preflights_only') or not report.get('timing_started') or not report.get('all_declared_cases_timed') or report.get('prospective_early_stop') or set(report['comparisons'])!=set(ids) or set(report['pairs'])!=set(ids) or report.get('recorded_timing_case_starts')!=plan['timing_case_order']:raise ValueError('Incomplete/stopped device cohort cannot receive timing or CPU admission')
        if report['device'].get('architecture','').strip()!='aarch64':raise ValueError('Actual ARM device evidence required')
        for case in cases:
            cid=case['id'];collected={label:[] for label in ('reference','candidate')}
            for index,order in enumerate(plan['orders']):
                for label in order:
                    raw=json.loads((folder/f'{cid}-pair{index}-{label}.json').read_text())
                    if raw['own']!=report['preflights'][cid][label]['own']:raise ValueError('Timed OWN full-output/control/FP identity failed')
                    collected[label].append(callbacks(raw['metadata'],case,True,args.target,raw['own']))
            if len(plan['orders'])!=PAIRS or plan['orders']!=[['reference','candidate'],['candidate','reference']]*3:raise ValueError('Six frozen alternating pairs required')
            actual={}
            for label,data in collected.items():
                if len(data)!=6:raise ValueError('Incomplete six-pair case')
                cohorts={'all_callbacks_including_cold':np.concatenate(data),'warmup':np.concatenate([r[:WARMUP] for r in data]),'measured':np.concatenate([r[WARMUP:] for r in data])}
                actual[label]={cohort:{clock:{'mean':float(arr[:,j].mean()),'p99':float(np.percentile(arr[:,j],99,method='linear')),'max':float(arr[:,j].max()),'misses_ge_deadline':int(np.count_nonzero(arr[:,j]>=DEADLINE))} for j,clock in enumerate(('wall','cpu'))} for cohort,arr in cohorts.items()}
            if actual!=report['comparisons'][cid]['cohorts']:raise ValueError('Raw cold/warmup/measured callback summaries differ')
            for cohort in ('all_callbacks_including_cold','warmup','measured'):
                a,b=(actual[label][cohort]['wall'] for label in ('reference','candidate'))
                if not (b['misses_ge_deadline']==0 and b['max']<DEADLINE and b['mean']<=.002 and b['p99']<=.0024 and b['misses_ge_deadline']<=a['misses_ge_deadline'] and b['p99']<=a['p99'] and b['max']<=a['max']):raise ValueError('Unchanged absolute/comparative callback gate failed')
        if not report.get('absolute_headroom_pass') or not report.get('comparative_no_increase_observed'):raise ValueError('Final complete callback gates failed')
        timing_pass=True
    output=args.output.resolve()
    if output.exists():raise FileExistsError(output)
    value={'schema':'voxshift-render-fft28-admission-v1','study':STUDY,'target':args.target,'source_process':ident(OUT/('process-'+stage_name+'28.json')),'summary':ident(path),'full60_quality_pitch_bridge_gate_pass':True,'complete_ARM_callback_gate_pass':timing_pass,'CPU_admission_for_declared_synthetic_standalone_callback_cohort_only':timing_pass,'production_or_listening_or_physical_delay_admission':False,'limits':'No installed MPC app scheduler, automation, state, natural54, listening, physical monitoring delay or production/default promotion claim.'}
    write_json(output,value);print(output)

def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    s=sub.add_parser('readiness');s.set_defaults(func=readiness)
    s=sub.add_parser('stage');s.add_argument('--stage',choices=('build','functional','probe-build','guard-tests','native-preflights','device'),required=True);s.add_argument('--plan',type=Path);s.add_argument('--output',type=Path);s.add_argument('--quiet-window');s.set_defaults(func=stage)
    s=sub.add_parser('admit');s.add_argument('--target',choices=('native','device'),required=True);s.add_argument('--output',type=Path,required=True);s.set_defaults(func=result_admission)
    args=parser.parse_args();args.func(args)
if __name__=='__main__':main()
