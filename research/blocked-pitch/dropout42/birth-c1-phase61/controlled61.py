"""Small synthetic h1 bridge using unchanged maintained probes plus supplement.

Prepare reads source/JSON only. Execute needs root-reviewed exact plan and a
separate root instruction. DSP Lab owns process, source/build/audio scratch and
provenance. No private audio, listening key, ABI host, device or default edit.
"""
from pathlib import Path
import argparse,copy,importlib.util,json,resource,shutil,signal,sys,time
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OWN=ROOT/'evidence/blocked-pitch/dropout42'
BASEPLAN=OWN/'prediction60-completion-plan06/plan.json'
TOOLS='3160e600016fb92effabd4c3dd222598dac817c8';RUNTIME='58b0d3df78611089b80d910fad3a3295360c69d2'
SOURCE=Path('plugins/VoxShift/src')
ROLES=[dict(id='literal2cd',candidate=False,active=0),dict(id='derivativeOFF',candidate=True,active=0),dict(id='derivativeON',candidate=True,active=1)]
PROBES={'reentry24':ROOT/'tests/realtime_reentry_probe.cpp','phasePolicy':ROOT/'tests/cycle_phase_policy_probe.cpp','supplement':HERE/'controlled61.cpp'}


def need(value,why):
    if not value:raise ValueError(why)


def ident(path):
    path=Path(path).resolve();return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module


def functions():
    return load(HERE.parent/'prediction60/experiment60.py','birth61_reused60_helpers').modules()


def prepare(args):
    need(toolchain()['source_commit']==TOOLS and not toolchain().get('editable_install'),'Immutable tools316 required')
    m=functions();base=json.loads(BASEPLAN.read_text());source=json.loads((HERE/'source-plan.json').read_text())
    need(base['runtime_source_commit']==RUNTIME and len(base['flags'])==32 and len(base['header_inventory'])==65,'Existing runtime58/full32 proof required')
    need(ident(source['candidate']['path'])==source['candidate'] and ident(source['baseline']['path'])==source['baseline']
        and source['baseline']['sha256']=='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e','Frozen current2cd derivative required')
    need(m['inv'].inventory(Path(base['source_snapshot']))==base['baseline_inventory'] and m['inv'].inventory(Path(base['include']))==base['header_inventory'],'Existing source/runtime snapshot changed')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned controlled61 plan required');out.mkdir()
    files=[Path(__file__),*PROBES.values(),HERE/'source-plan.json',HERE/'prepare61.py',HERE/'CONTRACT.md',HERE/'CONTROL_PLAN.md',
        HERE/'src/LowLatencyVoiceEngine.h',ROOT/'plugins/VoxShift/src/CyclePhasePolicy.h',HERE.parent/'prediction60/experiment60.py',BASEPLAN,
        m['full'].LOADING,m['full'].BRIDGE]
    candidate_inventory=copy.deepcopy(base['baseline_inventory']);candidate_inventory['LowLatencyVoiceEngine.h']={k:source['candidate'][k] for k in ('sha256','bytes')}
    p=dict(schema='voxshift-birth61-small-synthetic-plan-v1',status='prepared_no_compile_render_or_private_audio',recipe=ident(__file__),
        sources=[ident(path) for path in files],tools=toolchain(),source_proposal=ident(HERE/'source-plan.json'),
        source_snapshot=base['source_snapshot'],baseline_inventory=base['baseline_inventory'],candidate=source['candidate'],candidate_inventory=candidate_inventory,
        include=base['include'],header_inventory=base['header_inventory'],runtime_source_commit=RUNTIME,flags=base['flags'],
        compiler=base['compiler'],compiler_system_include=base['compiler_system_include'],base_sdk=base['base_sdk'],support_inventory=base['support_inventory'],
        roles=ROLES,FP=[dict(id='production',flags=[]),dict(id='off',flags=['-ffp-contract=off'])],probes={key:ident(value) for key,value in PROBES.items()},
        expected_builds=14,expected_runs=14,reentry_cases_per_run=24,supplement_cases_per_run=10,
        source_gain_invariant_rows=33,supplement_rate=44100,reentry_rates=[44100,48000],
        assertions=['Literal/derivativeOFF JSON and complete original output/model/protected/table artifacts exact within each FP',
            'All original24 reentry guards and all maintained phase-policy assertions preserved',
            'ON supplement protected rows and raw table files exact versus literal; only target offsets/reads/audio and phase counters may differ',
            'Actual warmup then injected full/partial/tiny/ordinary/alias/weak/stereo/invalid/unequal-N boundaries; no F0 tracking inference',
            'Would-be5/16 reference versus negative previous4/16 distinguishes the pre-overwrite tick',
            'Qualified nonzero, full no-reference, weak/stereo rejection and invalid-reference no-attempt outcomes explicit',
            'Target offset applied exactly once, source reads invariant, retune retains offset, reset clears metadata, cold failed capture attempted/nonaccepted',
            'Lifecycle algebraic negative control and31/32 nonwitness retained separately'],
        bounds=dict(outer_seconds=180,compile_seconds=25,probe_seconds=25,serial=True,core_soft_limit=0),
        no_private_audio=True,no_keys=True,no_device=True,no_CPU_or_listening_or_release_claim=True,
        cleanup='DSP Lab audio_workspace owns source/include/SDK/bin/model/PCM/table/protected scratch; retain JSON/logs/depfiles and hashes only')
    shutil.copyfile(__file__,out/'controlled61.used.py');write_json(out/'plan.json',p);print(json.dumps(ident(out/'plan.json')))


def execute(args):
    started=time.monotonic();p=json.loads(args.plan.read_text());need(sha256(args.plan)==args.reviewed_plan_sha and p['recipe']==ident(__file__),'Exact root-reviewed controlled61 plan required')
    need(p['roles']==ROLES and p['tools']==toolchain(),'Exact roles/tools required')
    for item in p['sources']:need(ident(item['path'])==item,'Bound source changed: '+item['path'])
    need(ident(p['compiler']['path'])==p['compiler'],'Bound compiler changed')
    m=functions();need(m['inv'].inventory(Path(p['source_snapshot']))==p['baseline_inventory'] and m['inv'].inventory(Path(p['include']))==p['header_inventory'],'Source/runtime closure changed')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned result required');out.mkdir()
    report=dict(schema='voxshift-birth61-small-synthetic-result-v1',status='started',plan=ident(args.plan),builds=[],runs=[],checks=[],failures=[],
        private_audio=False,keys_accessed=False,device_action=False,CPU_timing_scored=False)
    save=lambda:write_json(out/'result.json',report)
    def check(ok,label,**values):
        row=dict(label=label,passed=bool(ok),**values);report['checks'].append(row)
        if not ok:report['failures'].append(row)
    deadline=started+180;work=None;core=resource.getrlimit(resource.RLIMIT_CORE);previous=signal.getsignal(signal.SIGALRM)
    def expired(signum,frame):raise TimeoutError('Original180second synthetic window expired; remaining ordinals incomplete/no retry')
    def remaining(limit):
        left=deadline-time.monotonic()-2.;need(left>0,'Original bound exhausted');return min(float(limit),left)
    signal.signal(signal.SIGALRM,expired);signal.alarm(max(1,int(deadline-time.monotonic())));resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(p['include'],include)
            exported={}
            for name,item in p['probes'].items():
                target=work/(name+'.cpp');shutil.copyfile(item['path'],target);exported[name]=target
            saved={}
            for fp in p['FP']:
                for role in p['roles']:
                    key=fp['id']+'-'+role['id'];sdk=work/key;shutil.copytree(p['base_sdk'],sdk);shutil.rmtree(sdk/SOURCE);shutil.copytree(p['source_snapshot'],sdk/SOURCE)
                    if role['candidate']:shutil.copyfile(p['candidate']['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h')
                    inventory=p['candidate_inventory'] if role['candidate'] else p['baseline_inventory']
                    need(m['inv'].inventory(sdk/SOURCE)==inventory and all(m['inv'].inventory(sdk/name)==value for name,value in p['support_inventory'].items()),'Actual role source/support changed')
                    binding=m['dependencies'].Role(key,sdk,include,RUNTIME,tuple(p['flags']),inventory,p['header_inventory'],p['support_inventory'])
                    kinds=['reentry24','supplement']+(['phasePolicy'] if role['id']=='literal2cd' else [])
                    for kind in kinds:
                        name=key+'-'+kind;binary=work/name;dep=out/(name+'.d');probe=exported[kind]
                        argv=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*p['flags'],*fp['flags'],
                            '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_TEST_BIRTH_C1_PHASE61='+str(role['active']),
                            '-isystem',p['compiler_system_include'],'-I'+str(sdk/SOURCE),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                        build=dict(id=name,argv=argv);report['builds'].append(build);save()
                        child=run_case(argv,capture_output=True,text=True,timeout=remaining(25));build.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);save();child.check_returncode()
                        build.update(binary_sha256=sha256(binary),dependencies=m['dependencies'].prove_dependencies(dep,binding,extra_sources={probe:sha256(probe)},require_shared=kind!='phasePolicy'));save()
                        target=work/(name+'-output');target.mkdir();command=[str(binary)]+([] if kind=='phasePolicy' else [str(target)])
                        run=dict(id=name,arithmetic=fp['id'],role=role['id'],kind=kind,argv=command,status='started');report['runs'].append(run);save()
                        rendered=run_case(command,capture_output=True,text=True,timeout=remaining(25));run.update(returncode=rendered.returncode,stdout=rendered.stdout,stderr=rendered.stderr);save();rendered.check_returncode()
                        metadata=json.loads(rendered.stdout);artifacts={str(path.relative_to(target)):dict(sha256=sha256(path),bytes=path.stat().st_size) for path in sorted(target.iterdir()) if path.is_file()}
                        run.update(status='complete',metadata=metadata,artifacts=artifacts);saved[(fp['id'],role['id'],kind)]=run
                        check(metadata['passed'],'all unchanged '+kind+' assertions',arithmetic=fp['id'],role=role['id'])
                        if kind=='reentry24':check(metadata['case_count']==24 and len(metadata['cases'])==24,'complete original24 case matrix',arithmetic=fp['id'],role=role['id'])
                        if kind=='supplement':check(len(metadata['cases'])==10,'complete compact10 boundary cases',arithmetic=fp['id'],role=role['id'])
                        save()
                for kind in ('reentry24','supplement'):
                    literal=saved[(fp['id'],'literal2cd',kind)];off=saved[(fp['id'],'derivativeOFF',kind)];on=saved[(fp['id'],'derivativeON',kind)]
                    check(literal['metadata']==off['metadata'] and literal['artifacts']==off['artifacts'],'complete literal/OFF metadata/artifact bridge: '+kind,arithmetic=fp['id'])
                    suffix=('.model',) if kind=='reentry24' else ('.protected','.tables')
                    baseline={key:value for key,value in literal['artifacts'].items() if key.endswith(suffix)}
                    candidate={key:value for key,value in on['artifacts'].items() if key.endswith(suffix)}
                    check(bool(baseline) and baseline==candidate,'ON source/gain/innovation/raw-table invariants: '+kind,arithmetic=fp['id'])
            need(len(report['builds'])==14 and len(report['runs'])==14,'Declared14build/14run cohort incomplete')
            for item in p['sources']:need(ident(item['path'])==item,'Bound source changed during run')
            report.update(status='synthetic_gate_complete_all_failures_retained',passed=not report['failures'])
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',passed=False,error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,previous);resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=work is not None and not work.exists());save()


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B')
    if args.phase=='prepare':prepare(args)
    else:execute(args)


if __name__=='__main__':main()
