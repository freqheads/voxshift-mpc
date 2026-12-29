"""Focused mono qualification using existing DSP Lab and VoxShift probes.

Prepare freezes sources/headers only. Execute requires the reviewed plan hash.
No plugin hosting ABI, process transport, depfile parser or workspace manager is
implemented here: existing DSP Lab and the frozen VoxShift adapter supply them.
"""
from pathlib import Path
import argparse, importlib.util, json, math, resource, shutil, signal, sys, time
import numpy as np
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

ROOT=Path(__file__).resolve().parents[2]
OWN=ROOT/'evidence/mono'
ANCESTRY=ROOT/'evidence/blocked-pitch/dropout42/prediction60-completion-plan06/plan.json'
STUDIO=ROOT/'evidence/blocked-pitch/dropout42/production-entry56-native-plan05/freeze/runtime-studio'
ACQUISITION=ROOT/'evidence/analysis-band70-15k-source01/a788-runtime-acquisition.json'
SOURCE=Path('plugins/VoxShift/src')
CORE=ROOT/'tests/mono_core_probe.cpp';NATIVE=ROOT/'tests/mono_native_probe.cpp'
LOADING=ROOT/'research/blocked-pitch/worker41/loading41.py'
DEPENDENCIES=ROOT/'research/blocked-pitch/worker41/heap_bridge41.py'
HISTORICAL=ROOT/'research/blocked-pitch/opt40/preserve40.py'
TOOLS='3160e600016fb92effabd4c3dd222598dac817c8'
STUDIO_PIN='a78841f89c93baeea496ae19b5ce8a5354c995ee'
ROLLING_PIN='58b0d3df78611089b80d910fad3a3295360c69d2'

def need(ok,message):
    if not ok:raise ValueError(message)

def ident(path):
    path=Path(path).resolve();return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m

def helpers():
    # Import only the reused closure/proof functions. The old full experiment
    # bootstrap correctly rejects a changed live engine and is not this study.
    return dict(inv=load(LOADING,'mono_existing_inventory'),
        dependencies=load(DEPENDENCIES,'mono_existing_dependency_proof'))

def prepare(args):
    need(toolchain()['source_commit']==TOOLS,'Exact tools316 required')
    m=helpers();base=json.loads(ANCESTRY.read_text());acq=json.loads(ACQUISITION.read_text())
    need(m['inv'].inventory(Path(base['source_snapshot']))==base['baseline_inventory'],'Frozen current2cd source changed')
    need(base['baseline_inventory']['LowLatencyVoiceEngine.h']['sha256']=='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e','Current2cd baseline required')
    need(m['inv'].inventory(STUDIO)==acq['headers']and len(acq['headers'])==64,'Archived a78864 headers required')
    need(m['inv'].inventory(Path(base['include']))==base['header_inventory']and len(base['header_inventory'])==65,'Runtime58/65 headers required')
    flags=dict(studio=['-DVOXSHIFT_STUDIO_RENDERER=1','-DVOXSHIFT_GUIDED_STEREO_RENDERER=0','-DVOXSHIFT_RUNTIME_PROFILE=0','-DVOXSHIFT_HYBRID_ANALYSIS_WORKER=0'],
        rolling=base['flags'],guided=['-DVOXSHIFT_STUDIO_RENDERER=0','-DVOXSHIFT_GUIDED_STEREO_RENDERER=1','-DVOXSHIFT_RUNTIME_PROFILE=0','-DVOXSHIFT_HYBRID_ANALYSIS_WORKER=0'])
    configs=[]
    for renderer in ('studio','rolling','guided'):
        runtime=STUDIO if renderer!='rolling'else Path(base['include'])
        configs.append(dict(id=renderer,flags=flags[renderer],runtime=str(runtime),pin=STUDIO_PIN if renderer!='rolling'else ROLLING_PIN,
            headers=m['inv'].inventory(runtime),kinds=['native','core']if renderer!='guided'else['core']))
    output=args.output.resolve();need(output.is_relative_to(OWN)and not output.exists(),'Fresh owned plan required');output.mkdir(parents=True)
    candidate=m['inv'].inventory(ROOT/SOURCE);framework=m['inv'].inventory(ROOT/'framework')
    need(framework==base['support_inventory']['framework'],'Canonical framework changed from frozen baseline')
    files=[Path(__file__),CORE,NATIVE,ANCESTRY,ACQUISITION,LOADING,DEPENDENCIES,HISTORICAL,Path(yin_f0.__code__.co_filename)]
    plan=dict(schema='voxshift-mono-focused-plan-v1',status='prepared_no_compiler_or_audio',recipe=ident(__file__),
        inputs=[ident(p)for p in files],tools=toolchain(),compiler=base['compiler'],system_include=base['compiler_system_include'],
        baseline_source=base['source_snapshot'],baseline_inventory=base['baseline_inventory'],candidate_source=str(ROOT/SOURCE),candidate_inventory=candidate,
        framework=str(ROOT/'framework'),support_inventory={'framework':framework},configs=configs,
        FP=[dict(id='production',flags=[]),dict(id='off',flags=['-ffp-contract=off'])],probes=dict(core=ident(CORE),native=ident(NATIVE)),
        cohort=dict(native='Studio and common rolling; frozen/current stereo exact at2rates/10controls, actual mono plus inplace/state/null/meter/invalidcount/layout controls',
            core='Studio/commonrolling/guided,20cases at44.1/48k; single-lane state/work/cache/ignoredR and layout lifecycle',builds=14,runs=14),
        numeric_policy=dict(stereo_preservation='Whole complete unfitted stereo PCM SHA256 equality perrate/control/FP; no fitted alignment or gain',
            Studio_mono='Exact duplicated-stereo.left including immediate path',rolling_mono_max_abs=2.e-5,
            rolling_mono_meaning='Prospective absolute numerical diagnostic (~-94dBFS), not auditory/reference equivalence; retain failure without threshold change',
            raw_null_max_abs=1.e-7,known_pitch_absolute_cents_max=25.,
            known_pitch_measurement=dict(function='dsp_lab.pitch.yin_f0',fmin=35.,fmax=1200.,threshold=.15,rms_floor=1.e-6,
                support='Fixed original probe metadata steady16384:32768,44100Hz; no target supplied to estimator',expected=[220.,110.,440.])),
        bounds=dict(outer_seconds=900,compile_seconds=90,probe_seconds=120,serial=True),
        private_audio=False,device=False,CPU_timing=False,installs=False,
        cleanup='DSP Lab workspace owns source/framework/runtime copies, binaries and raw synthetic artifacts; retain JSON/log/depfile/hash/metrics only')
    write_json(output/'plan.json',plan);print(json.dumps(ident(output/'plan.json')))

def native_nulls(metadata,artifacts,config,check):
    for case in metadata['cases']:
        if case['control']not in(7,8,9):continue
        data=np.fromfile(artifacts/case['file'],dtype='=f4').reshape(-1,2)
        n=np.arange(case['frames']);rate=case['rate'];channels=case['channels'];raw=np.zeros_like(data)
        for ch in range(channels):
            hz=np.where(n<2048,220.,330.)if ch==0 else np.full(len(n),277.)
            phase=2*np.pi*hz*n/rate
            raw[:,ch]=(.13*np.sin(phase)+.035*np.sin(2*phase)+.018*np.cos(3*phase)).astype(np.float32)
        raw[:32]=0.;raw[4096:]=0.
        if channels==1:raw[:,1]=raw[:,0]
        delay=2048 if config.startswith('studio-')and case['control']!=9 else 0
        check(case['applied_latency']==delay,'Declared Studio/Live/rolling timeline',config=config,rate=rate,channels=channels,control=case['control'],reported=case['applied_latency'],expected=delay)
        expected=np.zeros_like(raw)
        expected[delay:]=raw[:len(raw)-delay]if delay else raw
        if case['control']!=8:expected=np.asarray(expected.astype(np.float64)*case['actual_gain'],dtype=np.float32)
        maximum=float(np.max(np.abs(data.astype(np.float64)-expected)))
        check(maximum<=1.e-7,'Raw Mix0/Bypass/Live neutral output',config=config,rate=rate,channels=channels,control=case['control'],maximum_error=maximum,bound=1.e-7,delay=delay)

def execute(args):
    p=json.loads(args.plan.read_text());need(sha256(args.plan)==args.reviewed_plan_sha and p['recipe']==ident(__file__),'Exact reviewed plan required')
    for item in p['inputs']+[p['compiler']]:need(ident(item['path'])==item,'Bound source changed')
    need(toolchain()==p['tools'],'Bound tools changed');m=helpers()
    need(m['inv'].inventory(Path(p['candidate_source']))==p['candidate_inventory']and m['inv'].inventory(Path(p['baseline_source']))==p['baseline_inventory'],'Frozen source boundary changed')
    output=args.output.resolve();need(output.is_relative_to(OWN)and not output.exists(),'Fresh result required');output.mkdir(parents=True)
    report=dict(schema='voxshift-mono-focused-result-v1',status='started',plan=ident(args.plan),builds=[],runs=[],checks=[],failures=[],private_audio=False,device=False,CPU_timing=False)
    save=lambda:write_json(output/'result.json',report)
    def check(ok,label,**context):
        row=dict(passed=bool(ok),label=label,**context);report['checks'].append(row)
        if not ok:report['failures'].append(row)
    start=time.monotonic();deadline=start+900;work=None;old_alarm=signal.getsignal(signal.SIGALRM);core=resource.getrlimit(resource.RLIMIT_CORE)
    def expire(signum,frame):raise TimeoutError('Original focused900second bound exhausted')
    def remaining(seconds):
        left=deadline-time.monotonic()-2.;need(left>0,'Focused bound exhausted');return min(seconds,left)
    signal.signal(signal.SIGALRM,expire);signal.alarm(900);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        with audio_workspace()as work:
            report['owned_workspace']=str(work);snapshots={}
            for role in ('baseline','candidate'):
                sdk=work/role;shutil.copytree(p[role+'_source'],sdk/SOURCE);shutil.copytree(p['framework'],sdk/'framework');snapshots[role]=sdk
            runtimes={}
            for config in p['configs']:
                need(m['inv'].inventory(Path(config['runtime']))==config['headers'],'Selected runtime changed')
                inc=work/('runtime-'+config['id']);shutil.copytree(config['runtime'],inc);runtimes[config['id']]=inc
            probes={}
            for kind,item in p['probes'].items():
                target=work/(kind+'.cpp');shutil.copyfile(item['path'],target);probes[kind]=target
            stereo={}
            for config in p['configs']:
                include=runtimes[config['id']]
                for fp in p['FP']:
                    for kind in config['kinds']:
                        for role in (('baseline','candidate')if kind=='native'else('candidate',)):
                            key='-'.join((config['id'],fp['id'],kind,role));sdk=snapshots[role];source_inventory=p[role+'_inventory'];probe=probes[kind]
                            need(m['inv'].inventory(sdk/SOURCE)==source_inventory and m['inv'].inventory(sdk/'framework')==p['support_inventory']['framework'],'Actual copied source/support changed')
                            binding=m['dependencies'].Role(key,sdk,include,config['pin'],tuple(config['flags']),source_inventory,config['headers'],p['support_inventory'])
                            binary=work/key;dep=output/(key+'.d')
                            argv=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*config['flags'],*fp['flags'],
                                '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_MONO_TEST_ACCESS=1','-DVOXSHIFT_MONO_FEATURE='+str(int(role=='candidate')),
                                '-isystem',p['system_include'],'-I'+str(sdk/SOURCE),'-I'+str(sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                            build=dict(id=key,argv=argv);report['builds'].append(build);save();child=run_case(argv,capture_output=True,text=True,timeout=remaining(90))
                            build.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);save();child.check_returncode()
                            build.update(binary_sha256=sha256(binary),dependencies=m['dependencies'].prove_dependencies(dep,binding,extra_sources={probe:sha256(probe)}));save()
                            artifacts=work/(key+'-outputs');artifacts.mkdir();cmd=[str(binary),str(artifacts)]
                            run=dict(id=key,argv=cmd,role=role,renderer=config['id'],FP=fp['id'],kind=kind);report['runs'].append(run);save()
                            child=run_case(cmd,capture_output=True,text=True,timeout=remaining(120));run.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
                            run['artifacts']={f.name:dict(sha256=sha256(f),bytes=f.stat().st_size)for f in sorted(artifacts.iterdir())if f.is_file()}
                            try:metadata=json.loads(child.stdout)
                            except json.JSONDecodeError:save();child.check_returncode();raise
                            run['metadata']=metadata;check(child.returncode==0 and metadata['passed'],'Complete actual probe matrix',id=key);save();child.check_returncode()
                            if kind=='native':
                                expected=20 if role=='baseline'else 40;check(metadata['case_count']==expected,'Native complete fixed case count',id=key,expected=expected)
                                for case in metadata['cases']:
                                    latency=2048 if config['id']=='studio'and case['control']!=9 else 0
                                    check(case['applied_latency']==latency,'Known format timeline retained',id=key,rate=case['rate'],channels=case['channels'],control=case['control'],expected=latency,reported=case['applied_latency'])
                                subset={c['file']:run['artifacts'][c['file']]for c in metadata['cases']if c['channels']==2}
                                if role=='baseline':stereo[(config['id'],fp['id'])]=subset
                                else:check(subset==stereo[(config['id'],fp['id'])],'Whole native stereo PCM preserved exactly',id=key,cases=len(subset))
                                native_nulls(metadata,artifacts,key,check)
                            else:
                                check(metadata['case_count']==20 and metadata['layout_reprepare_exact'],'Core complete20 controls/layout lifecycle',id=key)
                                pitches=[]
                                for case in metadata['cases']:
                                    if not case['synthetic_output']:continue
                                    audio=np.fromfile(artifacts/case['synthetic_output'],dtype='=f4').reshape(-1,2)
                                    result=yin_f0(audio,case['rate'],fmin=35.,fmax=1200.,threshold=.15,rms_floor=1.e-6,
                                        start_frame=case['suggested_steady_start'],stop_frame=case['suggested_steady_stop'],channel=0)
                                    hz=result['frequency_hz'];error=1200*math.log2(hz/case['known_output_hz'])if hz else None
                                    pitches.append(dict(case=case['id'],expected_hz=case['known_output_hz'],error_cents=error,
                                        observation={k:result[k]for k in ('voiced','reason','frequency_hz','period_samples','rms','confidence','candidates','analysis')}))
                                    check(result['voiced']and error is not None and abs(error)<=25.,'Known-output pitch function without target-guided estimator',id=key,case=case['id'],expected_hz=case['known_output_hz'],error_cents=error,bound=25.)
                                run['known_pitch']=pitches;check(len(pitches)==3,'All three declared actual output pitch controls',id=key)
                            shutil.rmtree(artifacts);binary.unlink();run['owned_artifacts_removed']=not artifacts.exists()and not binary.exists();save()
            need(len(report['builds'])==14 and len(report['runs'])==14,'Fixed14build/14run cohort incomplete')
            need(m['inv'].inventory(Path(p['candidate_source']))==p['candidate_inventory'],'Live source changed during qualification')
            report.update(status='complete_all_outcomes_retained',passed=not report['failures'])
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',passed=False,error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(elapsed_seconds=time.monotonic()-start,owned_workspace_removed=work is not None and not work.exists());save()

def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B');(prepare if args.phase=='prepare'else execute)(args)

if __name__=='__main__':main()
