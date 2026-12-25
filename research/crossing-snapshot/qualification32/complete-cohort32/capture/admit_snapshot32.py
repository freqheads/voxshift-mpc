"""Source-bound snapshot32 qualification using DSP Lab run_case and29 gates.

Builds are already complete and retain authoritative root tool observations.
Later witness/quality parents retain their actual CompletedProcess args/exit,
final artifact hashes and cleanup-finalized lifetimes; no process is rerun here.
"""
from pathlib import Path
import argparse,json,math,sys,time
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import run_case
from snapshot32_policy import (PIN,OUT,Q30,SDK32,STUDY,MANIFEST,READY,SOURCE,TOOLS,
    operation,bound,ready,role_origins,process,prerequisites,witness_receipt,
    arm_authorization,read_json,digest,ident as bound_ident,file_identity as ident)

RATE,BLOCK,WARMUP,ITERATIONS,PAIRS=44100,128,242,2048,6
FRAMES=(WARMUP+ITERATIONS)*BLOCK
DEADLINE=BLOCK/RATE


def readiness(args):
    if READY.exists():raise FileExistsError(READY)
    with operation(require_ready=False) as ctx:
        from alternative_quality30 import source_binding
        expected=ctx['quality_plan']['frozen_named_quality_source_bindings']
        if source_binding()!=expected:raise ValueError('Unchanged named quality functions/policy required')
        old=ctx['ready30']
        value={'schema':'voxshift-snapshot32-execution-binding-v1','study':STUDY,
            'compiled_runtime':ctx['runtime30'],'capture_tools':ctx['tools']['package'],
            'execution_manifest':bound_ident(ctx,MANIFEST),'source_binding':bound_ident(ctx,SOURCE),
            'sdk_build32':bound_ident(ctx,SDK32/'build32.json'),'role_origins':role_origins(ctx),
            'witness_builds':ctx['manifest']['witness_builds'],
            'remote_adapter':old['remote_adapter'],'transport_sdk_snapshot':old['transport_sdk_snapshot'],
            'quality_source_bindings':expected,'created_unix':time.time(),
            'scope':'Exact source/runtime/tooling/build readiness only; no new witness, output, callback or admission result.'}
    write_json(READY,value);print(READY)


def stage(args):
    name=args.stage
    receipt=OUT/('process-'+name+'32.json');log=OUT/('process-'+name+'32.log')
    if receipt.exists() or log.exists():raise FileExistsError('Fresh stage only; no overwrite/retry')
    with operation() as ctx:
        ready(ctx);runtime=ctx['runtime30'];tools=ctx['tools']['package']
        authorization=bound_ident(ctx,args.root_authorization) if args.root_authorization else None
        if name=='functional':
            if authorization:raise ValueError('Functional lineage verification does not consume device authority')
            command=[sys.executable,str(OUT/'source_functional32.py')];artifact=OUT/'source-functional32.json'
        elif name in ('native-witness','arm-witness'):
            target='native' if name=='native-witness' else 'device'
            command=[sys.executable,str(OUT/'run_witness32.py'),'--target',target]
            artifact=OUT/('native-witness32.json' if target=='native' else 'arm-witness32.json')
            if target=='device':
                if not authorization:raise ValueError('Separate root32 ARM authorization required')
                native=witness_receipt(ctx,'native');arm_authorization(ctx,authorization,native)
                command+=['--root-authorization',authorization['path']]
            elif authorization:raise ValueError('Native witness cannot consume ARM authorization')
        else:
            if not args.plan or not args.output or not args.quiet_window:
                raise ValueError('Target plan/fresh output/root-owned quiet-window name required')
            target='native' if name=='native-preflights' else 'device'
            prerequisites(ctx,target,authorization)
            if target=='native' and authorization:raise ValueError('Native preflights cannot consume ARM authorization')
            if args.output.exists():raise FileExistsError(args.output)
            command=[sys.executable,str(OUT/'compare_snapshot32.py'),'run','--plan',str(args.plan.resolve(strict=True)),
                     '--target',target,'--quiet-window',args.quiet_window,'--output',str(args.output.resolve())]
            if target=='native':command+=['--preflights-only']
            artifact=args.output.resolve()/'summary.json'
        execution=bound_ident(ctx,READY)
    if artifact.exists():raise FileExistsError(artifact)
    row={'schema':'voxshift-snapshot32-process-exit-v1','study':STUDY,'stage':name,
         'compiled_runtime':runtime,'capture_tools':tools,
         'execution_binding':execution,'argv':command,'actual_completed_process_args':None,
         'started_unix':time.time(),'returncode':None,'artifact':None,'evidence_files':{},
         'log':None,'finalized_after_run_case_cleanup':False,
         'provenance':'Actual DSP Lab run_case CompletedProcess after its owned workspace closes; compiled runtime30 and capture tooling are separate identities.'}
    write_json(receipt,row)
    try:
        with log.open('w') as stream:result=run_case(command,stdout=stream,stderr=stream)
        row['returncode']=result.returncode;row['actual_completed_process_args']=list(result.args)
        row['finalized_after_run_case_cleanup']=True
    except BaseException as error:
        row['error']=repr(error);raise
    finally:
        row['ended_unix']=time.time()
        if log.is_file():row['log']=ident(log)
        if artifact.is_file():
            row['artifact']=ident(artifact)
            if name in ('native-preflights','device'):
                row['evidence_files']={str(p.relative_to(artifact.parent)):sha256(p) for p in sorted(artifact.parent.rglob('*.json')) if p.is_file()}
        write_json(receipt,row)
    print(receipt)
    if row['actual_completed_process_args']!=command:raise ValueError('Actual completed parent argv differs')
    if row['returncode']!=0:raise SystemExit(row['returncode'] if row['returncode']>0 else 1)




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


def probe_child(raw,target):
    child=raw.get('child_process',{})
    if raw.get('status')!='passed_child_and_metadata_gates' or child.get('returncode')!=0 or child.get('argv')!=raw.get('argv'):
        raise ValueError('Every actual quality/timing probe child must exit0 and pass JSON gates')
    expected='VerifiedRemote.run' if target=='device' else 'dsp_lab.hosts.render_float32'
    if child.get('transport')!=expected or not isinstance(child.get('started_unix'),(int,float)) or not isinstance(child.get('ended_unix'),(int,float)) or child['ended_unix']<child['started_unix'] or not child.get('exit_evidence'):
        raise ValueError('Probe child exit provenance/lifetime missing')
    if raw['metadata'].get('schema')!='voxshift-software-alternative-static-controls-telemetry-v1':raise ValueError('Original telemetry JSON schema required')


def result_admission(args):
    import numpy as np
    with operation() as ctx:
        stage_name='native-preflights' if args.target=='native' else 'device'
        parent_record=read_json(ctx,OUT/('process-'+stage_name+'32.json'))
        path=Path(parent_record['artifact']['path']);folder=path.parent
        report=read_json(ctx,path)
        plan_path=Path(report['plan']['path']);plan=read_json(ctx,plan_path)
        from compare_snapshot32 import validate_plan
        plan=validate_plan(ctx,plan_path,value=plan)
        proc=process(ctx,stage_name)
        ids=[case['id'] for case in plan['cases']]
        labels=('quality-reference','pin17-reference','candidate','reference')
        preflight_records={(cid,label):read_json(ctx,folder/(cid+'-'+label+'-preflight.json')) for cid in ids for label in labels}
        quality_summary=read_json(ctx,folder/'numerical-quality/summary.json')
        quality_records={cid:read_json(ctx,quality_summary['cases'][cid]['path']) for cid in ids}
        bridge_records={cid:read_json(ctx,folder/(cid+'-baseline30-candidate32-bridge.json')) for cid in ids}
        timed_records={(cid,index,label):read_json(ctx,folder/f'{cid}-pair{index}-{label}.json')
                       for cid in ids for index,order in enumerate(plan['orders']) for label in order} if args.target=='device' else {}
        if proc['evidence_files']!={str(p.relative_to(folder)):digest(ctx,p) for p in sorted(folder.rglob('*.json')) if p.is_file()}:
            raise ValueError('Bound raw JSON evidence membership/digests changed')
        if report['plan']!=bound_ident(ctx,plan_path) or plan.get('target_identity')!=args.target or plan.get('study')!=STUDY or report.get('target')!=args.target:raise ValueError('Separate target/study plan mismatch')
        expected_argv=[sys.executable,str(OUT/'compare_snapshot32.py'),'run','--plan',str(plan_path),'--target',args.target,'--quiet-window',report['quiet_window'],'--output',str(folder)]
        if args.target=='native':expected_argv+=['--preflights-only']
        if proc['argv']!=expected_argv:raise ValueError('Actual command does not match the full declared target stage')
        if report.get('candidate_backend')!=plan['candidate_backend']:raise ValueError('Result render-plan identity changed')
        if report.get('compiled_runtime')!=ctx['runtime30'] or report.get('capture_tools')!=ctx['tools']['package']:
            raise ValueError('Result runtime/tooling provenance domains changed')
        cases=plan['cases'];ids=[case['id'] for case in cases]
        if len(ids)!=20 or len(set(ids))!=20 or report.get('preflight_case_order')!=ids or set(report['preflights'])!=set(ids):raise ValueError('All original20 preflights required')
        expected_inputs=ctx['quality_plan']['inputs']['cases']
        if cases!=expected_inputs:raise ValueError('Original20 input/control metadata differs')
        if not report.get('all_declared_preflights_completed') or not report.get('all_untimed_output_pitch_gates_pass'):raise ValueError('Original60 plus20 baseline30 preflight/pitch gate incomplete')
        if len(report.get('observer_calibration',[]))!=4 or not all(v['passed'] for v in report['observer_calibration']):raise ValueError('Independent observer calibration failed')
        pitches=[]
        for case in cases:
            cid=case['id'];variants=report['preflights'][cid]
            if set(variants)!={'quality-reference','pin17-reference','candidate','reference'}:raise ValueError('Original three quality roles plus baseline30 timing reference required')
            for label,item in variants.items():
                raw=preflight_records[(cid,label)]
                if raw['own']!=item['own']:raise ValueError('Summary/raw preflight OWN differs')
                probe_child(raw,args.target)
                callbacks(raw['metadata'],case,False,args.target,raw['own'])
                if item['unfitted_output_pitch']!=raw['metadata'].get('unfitted_output_pitch'):raise ValueError('Raw independent pitch observation differs')
                if item['unfitted_output_pitch'] is not None:pitches.append(item['unfitted_output_pitch'])
        if len(pitches)!=12 or not all(p['passed'] and p['cents_limit']==25. and len(p['channels'])==2 and all(c['passed'] and c['error_cents'] is not None and math.isfinite(c['error_cents']) and abs(c['error_cents'])<=25. for c in p['channels']) for p in pitches):raise ValueError('Twelve independent stereo output-pitch gates required')
        quality=report['numerical_quality']
        binding,_=bound(ctx)
        if quality.get('named_function_sources')!=ctx['quality_plan']['frozen_named_quality_source_bindings']:raise ValueError('Quality functions/policy differ from frozen25')
        if quality!=quality_summary or not quality['pass'] or quality['actual_cases']!=20 or not quality['calibration_pass'] or not quality['numeric_spectral_pass'] or not quality['pin17_pin30_exact_pass'] or set(quality['cases'])!=set(ids) or set(quality['pin17_bridge'])!=set(ids):raise ValueError('Full unchanged quality/calibration/original17 bridge cohort required')
        for cid in ids:
            q=quality['cases'][cid]
            if bound_ident(ctx,q['path'])!={k:q[k] for k in ('path','sha256')}:raise ValueError('Quality evidence changed')
            row=quality_records[cid]
            if not q['pass'] or not row['pass'] or not row['numeric']['pass'] or not row['spectral']['pass']:raise ValueError('Scalar/local/band/quietHF/harmonic gate failed')
            bridge=quality['pin17_bridge'][cid]
            if not bridge['pass'] or not bridge['full_output_bytes_exact'] or not bridge['accepted_controls_exact']:raise ValueError('Original17 exact bridge failed')
        expected_counts={'primary_quality_roles':60,'additional_baseline30':20,'total':80,'independent_stereo_pitch_checks':12}
        if report.get('preflight_counts')!=expected_counts or sum(len(rows) for rows in report['preflights'].values())!=80:
            raise ValueError('Explicit unchanged60/12 plus additional20 count required')
        if not report.get('all20_baseline30_candidate32_full_stream_bridges_pass') or set(report.get('baseline30_to32_bridges',{}))!=set(ids):
            raise ValueError('All20 complete baseline30/candidate32 SDK bridge receipts required')
        for cid in ids:
            bridge=report['baseline30_to32_bridges'][cid]
            if bridge!=bridge_records[cid]:raise ValueError('Raw complete SDK bridge differs')
            if not all(bridge.get(k) is True for k in ('array_equal','full_output_bytes_exact','accepted_controls_exact','relevant_metadata_exact','compared_before_case_workspace_cleanup','pass')):
                raise ValueError('Actual before-cleanup full SDK array/byte/control/FP comparison required')
            if bridge['reference_own']!=report['preflights'][cid]['reference']['own'] or bridge['candidate_own']!=report['preflights'][cid]['candidate']['own'] or bridge['reference_own']!=bridge['candidate_own']:
                raise ValueError('Current4/candidate32 bridge partner identities differ')
        if set(report.get('case_cleanup',{}))!=set(ids) or not all(row.get('removed') is True for row in report['case_cleanup'].values()) or report.get('all_local_audio_workspaces_removed') is not True or report.get('cleanup_passed') is not True or report.get('finalized_after_cleanup') is not True:
            raise ValueError('All exact case workspaces and final cleanup must complete')
        cleanup=report.get('temporary_cleanup','')
        if cleanup not in ('DSP Lab audio_workspace scopes closed; no generated audio retained','Exact owned binaries/metadata and empty remote directory removed'):raise ValueError('Actual cleanup did not complete')
        if args.target=='device':
            pass  # Exact authorization/witness records were checked by validate_plan in this context.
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
                        raw=timed_records[(cid,index,label)]
                        if raw['own']!=report['preflights'][cid][label]['own']:raise ValueError('Timed OWN full-output/control/FP identity failed')
                        probe_child(raw,args.target)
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
        if output.is_relative_to(folder):raise ValueError('Admission output must be outside the immutable evidence folder')
        value={'schema':'voxshift-snapshot32-admission-v1','study':STUDY,'target':args.target,'source_process':bound_ident(ctx,OUT/('process-'+stage_name+'32.json')),'summary':bound_ident(ctx,path),'compiled_runtime':ctx['runtime30'],'capture_tools':ctx['tools']['package'],'native_member_witness':plan['native_member_witness'],'full80_quality_pitch_bridge_gate_pass':True,'complete_ARM_callback_gate_pass':timing_pass,'CPU_admission_for_declared_synthetic_standalone_callback_cohort_only':timing_pass,'production_or_listening_or_physical_delay_admission':False,'limits':'No installed MPC app scheduler, automation, state, natural54, listening, physical monitoring delay or production/default promotion claim.'}
        write_json(output,value);print(output)



def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('readiness');s.set_defaults(func=readiness)
    s=sub.add_parser('stage');s.add_argument('--stage',choices=('functional','native-witness','arm-witness','native-preflights','device'),required=True);s.add_argument('--plan',type=Path);s.add_argument('--output',type=Path);s.add_argument('--quiet-window');s.add_argument('--root-authorization',type=Path);s.set_defaults(func=stage)
    s=sub.add_parser('admit');s.add_argument('--target',choices=('native','device'),required=True);s.add_argument('--output',type=Path,required=True);s.set_defaults(func=result_admission)
    args=p.parse_args();args.func(args)
if __name__=='__main__':main()
