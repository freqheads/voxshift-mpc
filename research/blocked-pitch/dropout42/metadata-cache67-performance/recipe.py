"""Prepare one fixed VoxShift cache67 Mac comparison; no device or installer.

The executable phase requires a reviewed plan, builds and checks untimed output
inside a DSP Lab workspace, then waits for an explicit root START receipt.
This study is an exploratory shared-host observation with uncontrolled other
local plugin work, not a quiet comparison or causal speedup/deadline claim.
Only the released phase collects paced timings; temporary artifacts leave
with the shared context. Experiment controls and acceptance stay local here.
"""
from pathlib import Path
import argparse
import hashlib
import json
import platform
import shutil
import sys
import time

import numpy as np
from dsp_lab.benchmark import paired_order, summarize_pairs, validate_sample
from dsp_lab.cpp import get_include
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.signals import stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace, run_case

ROOT=Path(__file__).resolve().parents[4]
OWN=ROOT/'evidence/blocked-pitch/dropout42'
CPP=Path(__file__).with_name('callback_probe.cpp')
SOURCE=ROOT/'plugins/VoxShift/src'
ANCESTOR=OWN/'prediction60-completion-plan06/plan.json'
TOOLS='3160e600016fb92effabd4c3dd222598dac817c8'
RUNTIME='58b0d3df78611089b80d910fad3a3295360c69d2'
TRACKER='6caeaece5e89748e851f4841f8a81d5ae9444ec901de90939d476cc74475be5e'
RATE,BLOCK,CALLBACKS,PAIRS=44100,128,256,3
FRAMES=CALLBACKS*BLOCK
CACHE='-DVOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE='


def need(value,message):
    if not value:raise ValueError(message)


def ident(path):
    path=Path(path).resolve();return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def fixtures():
    t=time_axis(RATE,2*FRAMES)
    stable=tone(t,220.,.15)+tone(t,440.,.05)+tone(t,660.,.025)
    changing=np.zeros(2*FRAMES,np.float64)
    rng=np.random.default_rng(670067)
    noise=rng.normal(0.,.035,len(changing))
    chunk=4096
    for i in range(16):
        a,b=i*chunk,(i+1)*chunk;tt=t[a:b]
        section=i%8
        if section==4:changing[a:b]=noise[a:b]
        elif section==5:pass
        else:
            hz=(220.,330.,110.,440.,0.,0.,165.,220.)[section]
            first=.025 if section==6 else .15
            second=.15 if section==6 else .05
            changing[a:b]=tone(tt,hz,first)+tone(tt,2*hz,second)+tone(tt,3*hz,.025)
    return {name:np.ascontiguousarray(stereo(x,.83*x),dtype='<f8')
            for name,x in [('stable220',stable),('changing-harmonics-noise',changing)]}


def digest(data):
    return hashlib.sha256(memoryview(np.ascontiguousarray(data)).cast('B')).hexdigest()


def cases():
    return [dict(id=context+'-'+state+'-'+signal,context=context,signal=signal,
                 warmup_callbacks=0 if state=='cold'else CALLBACKS,
                 callbacks=CALLBACKS,rate=RATE,block=BLOCK)
            for context in ('tracker','engine')for state in ('cold','warm')
            for signal in ('stable220','changing-harmonics-noise')]


def prepare(args):
    need(toolchain()['source_commit']==TOOLS,'Exact tools316 required')
    need(sha256(SOURCE/'AdaptiveVoiceTracker.h')==TRACKER,'Reviewed cache67 source required')
    old=json.loads(ANCESTOR.read_text());runtime=Path(old['include'])
    need(bundle_hashes(runtime)=={k:v['sha256']for k,v in old['header_inventory'].items()},'Frozen runtime58 changed')
    need(len(old['flags'])==32,'Exact full32 policy required')
    out=args.output.resolve();need(out.is_relative_to(OWN)and not out.exists(),'Fresh owned plan required')
    headers={key:ident(get_include()/'dsp_lab'/name)for key,name in
             [('benchmark','benchmark.hpp'),('profile','runtime_profile.hpp'),('cadence','callback_cadence.hpp')]}
    p=dict(schema='voxshift-cache67-mac-performance-plan-v1',status='prepared_no_build_or_timing',
        experiment_scope='EXPLORATORY_SHARED_HOST',host_context='concurrent_uncontrolled_local_work',
        quiet_obtained=False,causal_performance_attribution=False,
        recipe=ident(__file__),probe=ident(CPP),tools=toolchain(),compiler=old['compiler'],
        system_include=old['compiler_system_include'],source=str(SOURCE),source_hashes=bundle_hashes(SOURCE),
        runtime=dict(pin=RUNTIME,include=str(runtime),hashes=bundle_hashes(runtime)),tools_headers=headers,
        full32_flags=old['flags'],common_flags=['-std=c++17','-O2','-fno-fast-math','-pthread'],
        variants={'reference':CACHE+'0','candidate':CACHE+'1'},cases=cases(),
        inputs={name:dict(shape=list(value.shape),dtype='<f8',sha256=digest(value))for name,value in fixtures().items()},
        pairs=PAIRS,orders=[list(x)for x in paired_order(PAIRS)],captures=48,
        callback_period_seconds=BLOCK/RATE,measured_callbacks_per_capture=CALLBACKS,
        measured_audio_seconds_per_capture=FRAMES/RATE,
        timing_order='case order, pair order, shared paired_order role order; serial, each fixed capture once',
        tracker_scope='Direct bounded caller-owned analysis signal; consume selected/confirmed/provisionalHz and8public flags per sample. No input filtering or audio rendering in this isolated context.',
        engine_scope='Actual stereo RealtimeEngine with canonical rollingSettings and70Hz–15kHz analysis-only filtering, P-12/F-3/Drive0/Mix1/gain1/Transpose, no wrapper/worker/queue.',
        cold_scope='Fresh prepared/reset tracker or engine; no prelude; every callback including first retained. Allocation, input generation and setup outside timed loop.',
        warm_scope='256 chronological unmeasured prelude callbacks, then256measured callbacks; no reset between; entire warmup count reported.',
        clocks='DSP Lab benchmark.hpp total processCPU/wall; ThreadClock::processNow percallback; CallbackCadence absolute releases and same-clock finish checks.',
        statistics='Shared paired totals; all raw callback rows retained. Per-capture wall/CPU maximum and np.quantile(q=.99,method=higher), cost>128/44100 and scheduled-finish misses; firstcallback shown separately; no filtering/fitting.',
        output_oracle='Before START, both binaries run all8cases untimed, must have identical complete measured-output SHA256. Each timed capture must reproduce its cell oracle exactly.',
        nonvacuity='Every tracker cell must have positive measured selected+confirmed sample counts; every engine cell positive measured modelUpdates and wet-vs-raw differences. Counts are collected after the measured loop. Same gates apply untimed and timed.',
        floating_point_scope='OS process-startup environment with FE_TONEAREST checked before/after. Denormal modes not enforced/observed; no production FP-policy claim. Pair metadata must match the bound OS-default/RNE scope exactly.',
        paired_wall_limit='Paced batch wall time includes waiting and is not processing-throughput speedup evidence; prefer processCPU ratios and percallback costs, retaining scheduled misses.',
        root_start=dict(required=['plan_sha256','ready_sha256','correctness_passed:true','local_mac_quiet:false','host_context:concurrent_uncontrolled_local_work','released_by:/root'],
            boundary='No timed capture before exact root release after correctness. Other user-authorized local work is uncontrolled and is not paused; no quiet ACK is implied.'),
        bounds=dict(compile_seconds=120,child_seconds=8,start_wait_seconds=1200,timing_window_seconds=110),
        no_device=True,no_private_audio=True,no_install=True,
        limitations='EXPLORATORY shared-host component/engine observations under uncontrolled other plugin work. Descriptive paired ratios are confounded; no causal speedup, quiet-host, ARM/MPC/full-wrapper/loaded-project qualification, universal deadline or promotion claim.',
        process_context='Attempt read-only /bin/ps PID/process-basename/%CPU/accumulatedCPU snapshots before and after through shared run_case; record unavailability honestly. OS estimates are contextual, not controlled-load measurements. No arguments, priorities, affinities or settings changed.',
        cleanup='One DSP Lab owned workspace stays active during prepared wait and is removed on success/error/timeout; retain code/plans/JSONchecksums/raw timing rows only.')
    out.mkdir();write_json(out/'plan.json',p);print(json.dumps(ident(out/'plan.json')))


def callback_summary(d):
    rows=np.asarray(d['rows'],dtype=np.int64)
    need(rows.shape==(CALLBACKS,6)and bool(np.all(rows[:,2:4]==1)),'Complete valid callback clocks required')
    need(bool(np.all(rows[:,:2]>=0)),'Negative callback duration')
    budget=BLOCK/RATE*1.e9
    return dict(callbacks=CALLBACKS,first_callback=dict(wall_ns=int(rows[0,0]),process_cpu_ns=int(rows[0,1]),
                    release_lateness_ns=int(rows[0,4]),finish_lateness_ns=int(rows[0,5])),
        wall_max_ns=int(rows[:,0].max()),wall_p99_ns=float(np.quantile(rows[:,0],.99,method='higher')),
        process_cpu_max_ns=int(rows[:,1].max()),process_cpu_p99_ns=float(np.quantile(rows[:,1],.99,method='higher')),
        execution_cost_misses=int(np.sum(rows[:,0]>=budget)),process_cpu_cost_misses=int(np.sum(rows[:,1]>=budget)),
        scheduled_finish_misses=int(np.sum(rows[:,5]>=0)),arrival_deadline_misses=int(np.sum(rows[:,4]>=budget)))


def execute(args):
    plan=args.plan.resolve();p=json.loads(plan.read_text());out=args.output.resolve()
    need(sha256(plan)==args.reviewed_plan_sha,'Exact root-reviewed plan required')
    need(ident(__file__)==p['recipe']and ident(CPP)==p['probe']and toolchain()==p['tools'],'Recipe/probe/tools changed')
    need(ident(p['compiler']['path'])==p['compiler'],'Bound compiler changed')
    need(bundle_hashes(Path(p['source']))==p['source_hashes'],'Bound production sources changed')
    need(bundle_hashes(Path(p['runtime']['include']))==p['runtime']['hashes'],'Runtime changed')
    for item in p['tools_headers'].values():need(ident(item['path'])==item,'Tools header changed')
    need(out.is_relative_to(OWN)and not out.exists(),'Fresh owned execution root required')
    out.mkdir();start_file=out/'START.json';work=None
    report=dict(schema='voxshift-cache67-mac-performance-result-v1',status='building',plan=ident(plan),
        experiment_scope=p['experiment_scope'],host_context=p['host_context'],quiet_obtained=False,
        causal_performance_attribution=False,interpretation=p['limitations'],
        build_commands=[],oracles={},captures=[],paired_summaries={},no_device=True,no_private_audio=True)
    save=lambda:write_json(out/'result.json',report)
    save()
    try:
        with audio_workspace()as work:
            report['owned_workspace']=str(work);save()
            src=work/'source';runtime=work/'runtime'
            shutil.copytree(Path(p['source']),src);shutil.copytree(Path(p['runtime']['include']),runtime)
            need(bundle_hashes(src)==p['source_hashes']and bundle_hashes(runtime)==p['runtime']['hashes'],'Frozen copy differs')
            binaries={}
            for role,flag in p['variants'].items():
                binary=work/role
                macros=['-DDSP_LAB_'+name.upper()+'_HEADER="'+item['path']+'"'for name,item in p['tools_headers'].items()]
                argv=[p['compiler']['path'],*p['common_flags'],*p['full32_flags'],flag,*macros,
                      '-isystem',p['system_include'],'-I'+str(src),'-I'+str(runtime),str(CPP),'-o',str(binary)]
                record=dict(role=role,argv=argv);report['build_commands'].append(record);save()
                ran=run_case(argv,capture_output=True,text=True,timeout=p['bounds']['compile_seconds'])
                record.update(returncode=ran.returncode,stdout=ran.stdout,stderr=ran.stderr);save();ran.check_returncode()
                binaries[role]=binary;record['binary']=ident(binary);save()
            data=fixtures();inputs={}
            for name,value in data.items():
                need(digest(value)==p['inputs'][name]['sha256'],'Fixed input changed')
                path=work/(name+'.f64');value.tofile(path);inputs[name]=path
            def capture(case,role,timed,label):
                artifact=work/(label+'.bin');metadata=work/(label+'.json')
                argv=[str(binaries[role]),case['context'],str(inputs[case['signal']]),str(case['warmup_callbacks']),
                      '1'if timed else'0',str(artifact),str(metadata)]
                report['active_capture']=dict(case=case['id'],role=role,timed=timed,label=label,argv=argv);save()
                ran=run_case(argv,capture_output=True,text=True,timeout=p['bounds']['child_seconds'])
                need(ran.returncode==0,'Probe failed: '+ran.stderr)
                d=json.loads(metadata.read_text());need(d['timed']==timed and d['callbacks']==CALLBACKS,'Wrong capture scope')
                d['output_sha256']=sha256(artifact);d['output_bytes']=artifact.stat().st_size
                d.update(case=case['id'],role=role)
                if timed:report['captures'].append(d)
                else:report['oracles'].setdefault(case['id'],{})[role]=d
                save()  # Retain every complete raw result before any acceptance assertion.
                if d['engine_safety']is not None:
                    need(all(d['engine_safety'][key]==0 for key in ('model_failures','filter_failures','future_reads','stale_reads')),'Engine safety failure')
                    need(d['engine_safety']['measured_model_updates']>0 and d['nonvacuity']['wet_vs_raw_different_channel_samples']>0,'Engine workload was inactive or dry')
                else:need(d['nonvacuity']['selected_measured_samples']>0 and d['nonvacuity']['confirmed_measured_samples']>0,'Tracker workload had no accepted evidence')
                need(d['round_to_nearest_before_after']and d['fp_policy']['rounding_before']==d['fp_policy']['rounding_after']==0,'OS-default RNE policy changed')
                artifact.unlink();metadata.unlink();report['active_capture']=None
                return d
            report['status']='untimed_same_binary_output_oracles';save()
            for case in p['cases']:
                rows={role:capture(case,role,False,'oracle-'+case['id']+'-'+role)for role in p['variants']}
                need(rows['reference']['output_sha256']==rows['candidate']['output_sha256'],'Untimed variant output differs')
                need(rows['reference']['fp_policy']==rows['candidate']['fp_policy'],'Untimed pair FP scopes differ')
                save()
            ready=dict(schema='voxshift-cache67-prepared-ready-v1',plan=ident(plan),
                binaries={role:ident(binary)for role,binary in binaries.items()},oracle_cells=8,
                output_equal_all_cells=True,experiment_scope=p['experiment_scope'],host_context=p['host_context'],
                quiet_obtained=False,status='awaiting_explicit_root_shared_host_START_no_timings')
            write_json(out/'ready.json',ready);report['ready']=ident(out/'ready.json');report['status']='awaiting_root_START';save()
            print(json.dumps(dict(status=report['status'],ready=report['ready'],START=str(start_file))),flush=True)
            wait_started=time.monotonic()
            while not start_file.exists():
                need(time.monotonic()-wait_started<p['bounds']['start_wait_seconds'],'Root START wait expired')
                time.sleep(.2)
            release=json.loads(start_file.read_text())
            need(release.get('plan_sha256')==sha256(plan)and release.get('ready_sha256')==sha256(out/'ready.json')
                 and release.get('correctness_passed')is True and release.get('local_mac_quiet')is False
                 and release.get('host_context')=='concurrent_uncontrolled_local_work'
                 and release.get('released_by')=='/root','Invalid root START admission')
            def process_snapshot():
                snapshot=dict(scope=p['process_context'],processes=[],unparsed_rows=0)
                try:
                    ran=run_case(['/bin/ps','-axo','pid=,pcpu=,time=,comm='],capture_output=True,text=True,timeout=5)
                    snapshot.update(returncode=ran.returncode,error=ran.stderr.strip(),available=ran.returncode==0)
                    if ran.returncode==0:
                        for line in ran.stdout.splitlines():
                            fields=line.strip().split(None,3)
                            if len(fields)!=4:snapshot['unparsed_rows']+=1;continue
                            try:snapshot['processes'].append(dict(pid=int(fields[0]),cpu_percent=float(fields[1]),accumulated_cpu_text=fields[2],name=Path(fields[3]).name))
                            except ValueError:snapshot['unparsed_rows']+=1
                except Exception as error:snapshot.update(available=False,error_type=type(error).__name__,error=str(error))
                return snapshot
            report['process_context_before']=process_snapshot();save()
            report['root_START']=ident(start_file);report['status']='timing';save();timing_start=time.monotonic()
            for case in p['cases']:
                pairs=[]
                for pair_index,order in enumerate(p['orders']):
                    pair=dict(order=order,case=case['id'])
                    for role in order:
                        need(time.monotonic()-timing_start+p['bounds']['child_seconds']<p['bounds']['timing_window_seconds'],'Bounded timing window exhausted; remainder incomplete')
                        label=case['id']+'-p'+str(pair_index)+'-'+role
                        d=capture(case,role,True,label)
                        d['pair_index']=pair_index;save()
                        d['output_matches_oracle']=d['output_sha256']==report['oracles'][case['id']][role]['output_sha256']
                        save()
                        need(d['output_sha256']==report['oracles'][case['id']][role]['output_sha256'],'Timed output differs from frozen untimed oracle')
                        need(d['fp_policy']==report['oracles'][case['id']][role]['fp_policy'],'Timed FP scope differs from oracle')
                        d['callback_summary']=callback_summary(d)
                        validate_sample(d);pair[role]=d;save()
                    pairs.append(pair)
                    report['paired_summaries'][case['id']]=summarize_pairs(pairs);save()
            need(len(report['captures'])==p['captures'],'Fixed48capture cohort incomplete')
            report['timing_window_seconds']=time.monotonic()-timing_start
            report['process_context_after']=process_snapshot()
            report['status']='complete_all_fixed_pairs_retained'
    except BaseException as error:
        report.update(status='failed_or_incomplete_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        report['owned_workspace_removed']=work is not None and not work.exists();save()
    print(json.dumps(dict(status=report['status'],captures=len(report['captures']),workspace_removed=report['owned_workspace_removed'])),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B')
    (prepare if args.phase=='prepare'else execute)(args)


if __name__=='__main__':main()
