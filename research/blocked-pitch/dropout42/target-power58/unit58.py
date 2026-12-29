"""Thin first-stage candidate58 adapter using existing shared host/workspace APIs.

This stage reuses the maintained reentry probe and adds scalar/actual-target
unit controls. The broad stationary/AM/natural cohorts remain separate UNRUN.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json, resource, shutil, signal, sys, time
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OWN=ROOT/'evidence/blocked-pitch/dropout42'
SOURCE=Path('plugins/VoxShift/src');LIVE=ROOT/SOURCE
BASE='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'
CANDIDATE='2a624c98366a528a84a2971655a65459b80d7d89788544a04edd9cdb89c71eaf'


def need(ok,message):
    if not ok:raise ValueError(message)


def identity(path):
    path=Path(path).resolve();return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m


def helpers():
    inv=load(ROOT/'research/blocked-pitch/worker41/loading41.py','unit58_existing_inventory')
    bridge=load(ROOT/'research/blocked-pitch/worker41/heap_bridge41.py','unit58_existing_dep_proof')
    return inv,bridge


def prepare(args):
    inv,bridge=helpers();need(toolchain()['source_commit']=='3160e600016fb92effabd4c3dd222598dac817c8','Tools316 required')
    need(sha256(LIVE/'LowLatencyVoiceEngine.h')==BASE and sha256(HERE/'src/LowLatencyVoiceEngine.h')==CANDIDATE,'Reviewed source58 changed')
    g=load(HERE/'unit58_observer.py','unit58_source_derivative')
    need((HERE/'unit58_probe.cpp').read_text()==g.build((ROOT/'tests/realtime_reentry_probe.cpp').read_text()),'Exact existing reentry probe extension required')
    source=json.loads((HERE/'source-plan.json').read_text());done=json.loads((OWN/'production-entry56-vocals-run02/result.json').read_text())
    original=json.loads(Path(done['plan']['path']).read_text());runtime=json.loads((OWN/'handoff48-plan03/plan.json').read_text())
    need(inv.inventory(Path(runtime['include']))==runtime['header_inventory'],'Exact58 runtime closure required')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned unit58 plan required');out.mkdir()
    inputs=[Path(__file__),HERE/'unit58_observer.py',HERE/'unit58_probe.cpp',HERE/'source-plan.json',HERE/'CONTRACT.md',HERE/'baseline/LowLatencyVoiceEngine.h',HERE/'src/LowLatencyVoiceEngine.h',ROOT/'tests/realtime_reentry_probe.cpp',Path(inv.__file__),Path(bridge.__file__)]
    plan=dict(schema='voxshift-target-power58-firststage-unit-plan-v1',status='source_prepared_no_compile_or_execution',recipe=identity(__file__),
        inputs=[identity(p) for p in inputs],tools=toolchain(),runtime_source_commit=runtime['base_shared_pin'],include=runtime['include'],header_inventory=runtime['header_inventory'],
        compiler=original['compiler'],system_include=original['compiler_system_include'],base_sdk=original['base_sdk'],support_inventory=original['support_inventory'],
        live_source=str(LIVE),live_inventory=inv.inventory(LIVE),probe=identity(HERE/'unit58_probe.cpp'),
        path_variants=source['path_variants'],FP_modes={'production':[],'off':['-ffp-contract=off']},
        roles=[dict(id='literal2cd',header=identity(HERE/'baseline/LowLatencyVoiceEngine.h'),candidate=0,enabled=0),
            dict(id='policy-off',header=identity(HERE/'src/LowLatencyVoiceEngine.h'),candidate=1,enabled=0),
            dict(id='policy-on',header=identity(HERE/'src/LowLatencyVoiceEngine.h'),candidate=1,enabled=1)],
        counts=dict(builds=12,original_actual_engine_cases_per_run=24,new_ON_property_cases_per_run=31),
        bounds=dict(outer_seconds=180,compile_seconds=25,run_seconds=25),
        scope='FIRST STAGE ONLY: maintained actual-reentry24 cases with current rollingSettings plus candidate31 numerical/AC/DC/actual-tune/transaction properties. Direct retunes are friend-triggered after real acquisition, not arbitrary-voice pitch/AM or64sample cadence acceptance.',
        gates=dict(all_roles_actual_reentry24=True,all_ON_properties31=True,off_complete_PCM_models_and_summaries='exact literal2cd',
            actual_matched_nonunity_energy='At least one real matched nonunity tune per rate/path/FP; independent table AC energy gate required. Fallback energy explicitly null/unqualified.',
            on_neutral_mix0_bypass_complete_PCM='exact literal2cd',on_current_source_model_bytes='exact literal2cd',
            actual_table_AC_C1_relative_tolerance=32.*(2.**-23),actual_table_DC_absolute_tolerance=32.*(2.**-23),
            no_model_filter_future_stale_failures=True,second_channel_transaction='finite channel1 DC65 passes AC prepass, stages channel0, then fails actual inverse-table >64 guard; old BOTH tables,C1,all power metadata,P/F,targetSample and reason counts retained',
            all_fallbacks_retained=True),
        unrun_separate_required=['source-plan108stationary','source-plan168movingAMcontinuity','full04-06','128frameCPU','ARM/product/nativehost','listening'],
        no_audio_or_binaries_retained=True,no_MPC_or_install=True,no_CPU_claim=True,no_production_promotion=True)
    write_json(out/'plan.json',plan);print(json.dumps(identity(out/'plan.json')))


def execute(args):
    inv,bridge=helpers();p=json.loads(args.plan.read_text());need(sha256(args.plan)==args.reviewed_plan_sha,'Exact root-reviewed firststage plan required')
    need(p['recipe']==identity(__file__) and p['tools']==toolchain(),'Runner/tools changed')
    for item in p['inputs']+[p['compiler']]:need(identity(item['path'])==item,'Bound unit58 source changed: '+item['path'])
    need(inv.inventory(LIVE)==p['live_inventory'] and inv.inventory(Path(p['include']))==p['header_inventory'],'Live/runtime closure changed')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned unit58 result required');out.mkdir()
    start=time.monotonic();work=None;core=resource.getrlimit(resource.RLIMIT_CORE);old_alarm=signal.getsignal(signal.SIGALRM)
    report=dict(schema='voxshift-target-power58-firststage-unit-result-v1',status='started',plan=identity(args.plan),candidate_source_sha256=CANDIDATE,
        paths={},all_firststage_gates_passed=False,broad_cohorts_unrun=p['unrun_separate_required'],audio_retained=False,device_action=False,CPU_timing_claim=False)
    def expired(signum,frame):raise TimeoutError('Complete180s firststage bound expired')
    signal.signal(signal.SIGALRM,expired);signal.alarm(p['bounds']['outer_seconds']);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(p['include'],include)
            probe=work/'unit58_probe.cpp';shutil.copyfile(p['probe']['path'],probe)
            for path in p['path_variants']:
                report['paths'][path['id']]={}
                for mode,extra in p['FP_modes'].items():
                    runs={};report['paths'][path['id']][mode]=runs;artifacts={};summaries={}
                    for role in p['roles']:
                        name=path['id']+'-'+mode+'-'+role['id'];sdk=work/name;shutil.copytree(p['base_sdk'],sdk);shutil.rmtree(sdk/SOURCE);shutil.copytree(LIVE,sdk/SOURCE)
                        shutil.copyfile(role['header']['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h');binary=work/(name+'.bin');outputs=work/(name+'-outputs');outputs.mkdir();dep=out/(name+'.d')
                        expected=inv.inventory(sdk/SOURCE);binding=bridge.Role(name,sdk,include,p['runtime_source_commit'],tuple(path['flags']),expected,p['header_inventory'],p['support_inventory'])
                        argv=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*path['flags'],*extra,'-DVOXSHIFT_REALTIME_TEST_ACCESS=1',
                            '-DVOXSHIFT_TARGET_POWER58_CANDIDATE='+str(role['candidate']),'-DVOXSHIFT_TARGET_POWER58_ON='+str(role['enabled']),
                            '-DVOXSHIFT_TARGET_POWER58_FIXED_TRANSFORM='+str(path['fixed_transform']),
                            '-isystem',p['system_include'],'-I'+str(sdk/SOURCE),'-I'+str(sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                        row=dict(build_argv=argv);runs[role['id']]=row;write_json(out/'result.json',report)
                        built=run_case(argv,capture_output=True,text=True,timeout=p['bounds']['compile_seconds']);row.update(build_returncode=built.returncode,build_stdout=built.stdout,build_stderr=built.stderr);write_json(out/'result.json',report);built.check_returncode()
                        row.update(binary_sha256=sha256(binary),dependencies=bridge.prove_dependencies(dep,binding,extra_sources={probe:sha256(probe)}))
                        child=run_case([str(binary),str(outputs)],capture_output=True,text=True,timeout=p['bounds']['run_seconds']);row.update(run_returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);write_json(out/'result.json',report)
                        summary=json.loads(child.stdout);summaries[role['id']]=summary;row['summary']=summary;need(child.returncode==0 and summary['passed'] and summary['case_count']==24,'Actual reentry/firststage property failure')
                        if role['enabled']:need(summary['target_power58']['case_count']==31 and summary['target_power58']['passed'],'All31 new properties required')
                        elif role['id']=='policy-off':need(summary==summaries['literal2cd'],'OFF entire summary differs')
                        artifacts[role['id']]=inv.inventory(outputs);row['artifacts']=artifacts[role['id']]
                        source_models={}
                        for file in outputs.glob('*.model'):
                            raw=file.read_bytes();need(len(raw)%16==0,'Actual Float stereo source/target table shape required');n=len(raw)//16
                            source_models[file.name]=hashlib.sha256(raw[:4*n]+raw[8*n:12*n]).hexdigest()
                        row['source_models']=source_models
                        if role['id']=='policy-off':need(artifacts[role['id']]==artifacts['literal2cd'],'OFF complete PCM/models differ')
                        if role['enabled']:
                            need(source_models==runs['literal2cd']['source_models'],'ON original source models changed')
                            for name,item in artifacts[role['id']].items():
                                if name.endswith('.f32') and name.rsplit('-',1)[0] in {'neutral-reentry','mix0-reentry','bypass-reentry'}:
                                    need(item==artifacts['literal2cd'][name],'ON raw/identity complete PCM changed')
                        binary.unlink();shutil.rmtree(outputs);shutil.rmtree(sdk);row['owned_binary_outputs_sources_removed']=not binary.exists() and not outputs.exists() and not sdk.exists();write_json(out/'result.json',report)
            need(inv.inventory(LIVE)==p['live_inventory'],'Live source changed during source-isolated unit stage')
            report.update(status='firststage_unit_controls_passed_broad_quality_unqualified',all_firststage_gates_passed=True)
    except BaseException as error:
        report.update(status='failure_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(owned_workspace_removed=work is not None and not work.exists(),elapsed_wall_seconds_not_CPU=time.monotonic()-start);write_json(out/'result.json',report)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    a=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B');(prepare if a.phase=='prepare' else execute)(a)


if __name__=='__main__':main()
