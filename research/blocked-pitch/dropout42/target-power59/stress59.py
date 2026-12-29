"""One frozen ordinal331 regression, seven captures; no broad/product study.

DSP Lab owns transport, provenance, bounds and temporary workspaces. This
adapter owns only source composition, the fixed VoxShift controls and gates.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,resource,shutil,signal,sys,time
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OLD=HERE.parent/'target-power58';OWN=ROOT/'evidence/blocked-pitch/dropout42'
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
unit=load(OLD/'unit58.py','stress59_frozen_unit')
broad=load(OLD/'broad58.py','stress59_frozen_broad')
metrics=broad.metrics;power=load(HERE/'stress59_metrics.py','stress59_power_metrics')
recipe_source=load(HERE/'stress59_recipe.py','stress59_probe_recipe')
need=unit.need;identity=unit.identity;digest=broad.digest
SOURCE59='c7da13ba55883916b1a7386537cef2ef112a44de2d80a8dd74bd41a4bedc2a84'
PLAN59='4fd0b8c0d5ada4fc193c4cdc226c3d719808c1094403e8d468fc35c26b6a0ec5'
WITNESS='d87f94654c15137f721a24832c7329cced5eb5a4b61a895cd904a288dbf59d95'
HASH_FIELDS=('PCM_sha256','protected_sha256','trace_sha256','source_tables_sha256')

def prepare(args):
    inv,bridge=unit.helpers();need(toolchain()['source_commit']=='3160e600016fb92effabd4c3dd222598dac817c8','Tools316 required')
    source_path=HERE/'source-plan.json';need(sha256(source_path)==PLAN59 and sha256(HERE/'src/LowLatencyVoiceEngine.h')==SOURCE59,'Reviewed guarded59 source required')
    source=json.loads(source_path.read_text());prior_path=OWN/'target-power58-broad-plan03/plan.json'
    need(sha256(prior_path)=='8c1bbdab365aedb330b387a74cc7c2e71ed0f101242ac80d0eecde1694377e24','Original frozen broad plan changed')
    prior=json.loads(prior_path.read_text())
    original_metrics=next(x for x in prior['inputs'] if x['path']==str((OLD/'broad58_metrics.py').resolve()))
    need(identity(OLD/'broad58_metrics.py')==original_metrics,'Original frozen metric/fixture source changed')
    witness_path=OWN/'target-power58-broad-adaptive-production-run01/cases/0331-48000.json';need(sha256(witness_path)==WITNESS,'Original failed331 witness changed')
    witness=json.loads(witness_path.read_text());fixture=witness['recipe'];rate=witness['rate'];audio,info=metrics.fixture(fixture,rate);ideal=metrics.ideal(fixture,rate,info)
    need(digest(audio)=='3f17d2120f2618d2b843740f212e9c21007d6f26db9315ae8b98982f31f522bf','Exact original generated fixture required')
    need(digest(audio)==prior['fixture_hashes'][broad.fixture_key(fixture,rate)]['sha256']
        and digest(ideal)==prior['ideal_hashes'][f'{rate}/{fixture["id"]}'],'Original frozen input AND ideal hashes required')
    need((HERE/'stress59_probe.cpp').read_text()==recipe_source.build((OLD/'broad58_probe.cpp').read_text()),'Exact frozen probe extension required')
    roles=[]
    for name,header,candidate,selector,extended,negative in [
        ('literal2cd',OLD/'baseline/LowLatencyVoiceEngine.h',0,0,False,'literal2cd'),
        ('58-off',OLD/'src/LowLatencyVoiceEngine.h',1,0,False,'policy-off'),
        ('58-on',OLD/'src/LowLatencyVoiceEngine.h',1,1,False,'policy-on'),
        ('58-on-sidecar',OLD/'src/LowLatencyVoiceEngine.h',1,1,True,'policy-on'),
        ('59-off',HERE/'src/LowLatencyVoiceEngine.h',1,0,True,'literal2cd'),
        ('59-selector1',HERE/'src/LowLatencyVoiceEngine.h',1,1,True,'policy-on'),
        ('59-on',HERE/'src/LowLatencyVoiceEngine.h',1,2,True,None)]:
        roles.append(dict(id=name,header=identity(header),candidate=candidate,selector=selector,enabled=int(selector!=0),
            extended=extended,probe=identity(HERE/'stress59_probe.cpp' if extended else OLD/'broad58_probe.cpp'),
            original_negative_role=negative,expected_hashes={k:witness['roles'][negative][k] for k in HASH_FIELDS} if negative else None))
    inputs=[Path(__file__),HERE/'stress59_metrics.py',HERE/'stress59_recipe.py',HERE/'stress59_probe.cpp',HERE/'power59_observer.inc',
        source_path,HERE/'CONTRACT.md',HERE/'generate59.py',HERE/'freeze59.py',OLD/'unit58.py',OLD/'broad58.py',OLD/'broad58_probe.cpp',OLD/'broad58_metrics.py',
        OLD/'source-plan.json',OLD/'CONTRACT.md',prior_path,witness_path,Path(inv.__file__),Path(bridge.__file__),*[Path(x['header']['path']) for x in roles]]
    need(inv.inventory(unit.LIVE)==prior['live_inventory'] and inv.inventory(Path(prior['include']))==prior['header_inventory'],'Original source/runtime closure changed')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned stress59 plan required');out.mkdir()
    plan=dict(schema='voxshift-stress59-ordinal331-plan-v1',status='fixed_synthetic_input_and_gates_frozen_before_render',recipe=identity(__file__),
        tools=toolchain(),inputs=[identity(x) for x in dict.fromkeys(inputs)],source59=identity(HERE/'src/LowLatencyVoiceEngine.h'),source59_plan=identity(source_path),
        compiler=prior['compiler'],system_include=prior['system_include'],base_sdk=prior['base_sdk'],support_inventory=prior['support_inventory'],
        include=prior['include'],runtime_source_commit=prior['runtime_source_commit'],header_inventory=prior['header_inventory'],live_inventory=prior['live_inventory'],flags=prior['flags'],
        roles=roles,case=dict(ordinal=331,rate=rate,recipe=fixture,frames=len(audio),input_sha256=digest(audio),ideal_sha256=digest(ideal),input_gain=info['gain'],analysis_start=21600,analysis_stop=45600),
        controls=prior['control_policy'],stage='adaptive-packed-production',fixed2048=False,FP='production',
        original_witness=identity(witness_path),original_clocks={k:witness['roles']['literal2cd']['metadata'][k] for k in ('first_eligible','first_correction')},
        trace=dict(columns=46,protected=broad.PROTECTED,original_bytes_authoritative=True),
        sidecar=dict(version=1,columns=40,reasons=11,selector2_explicit=True,fields=power.FIELDS,retain_absolute_energies=True,
            extended58ON_requires_all_original_hashes_before_interpretation=True),
        gates=dict(original_negative_hashes='Exact all four hashes, with no changed thresholds or replacement observations',
            all_roles_protected_and_original_source='Exact literal2cd',all_roles_clocks='Exact original first eligibility/correction',
            OFF_complete_output_and_trace='Exact literal2cd',selector1_complete_output_and_trace='Exact failed58ON',
            new_ON_independent_pitch_cents=25.,new_ON_odd_source_leakage_dBr=-30.,
            cap_limited_applied_scale=2.,cap_limited_qualified=False,unqualified_never_exact_power_pass=True,
            new_ON_cap_boundary_coverage='At least one matched and one capped commit, no old boostBound fallback',
            complete_commit_ledger='Stable11counter vector perframe; each delta equals observed reason histogram (OFF retains allzero counters)',
            capped_actual_table_energy='Independently measured Et*appliedScale^2/2048^2 at original32*Float32epsilon tolerance; not Es equality',
            no_model_filter_future_stale_failures=True,queued_samples=0,AM_perceptual_or_transformed_onset_acceptance=False),
        bounds=dict(outer_seconds=180,compile_seconds=20,render_seconds=10,serial=True),counts=dict(builds=7,captures=7,semantic_roles=6),
        no_broad59=True,no_extra58_stages=True,no_device=True,no_install=True,no_keys=True,no_private_audio=True,no_CPU_timing=True,
        cleanup='Each role PCM/trace/source/commit sidecar removed after detached scalar extraction; DSP Lab workspace removes copied sources/runtime/binaries even on failure. Keep plan/source/PCM/trace hashes, every failure and scalar per-commit energies.')
    write_json(out/'plan.json',plan);print(json.dumps(identity(out/'plan.json')))

def execute(args):
    inv,bridge=unit.helpers();p=json.loads(args.plan.read_text());need(sha256(args.plan)==args.reviewed_plan_sha,'Exact reviewed stress59 plan required')
    need(p['recipe']==identity(__file__) and p['tools']==toolchain(),'Runner/tools changed')
    for item in p['inputs']+[p['compiler']]:need(identity(item['path'])==item,'Bound quick source changed: '+item['path'])
    need(inv.inventory(unit.LIVE)==p['live_inventory'] and inv.inventory(Path(p['include']))==p['header_inventory'],'Live/runtime closure changed')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned quick result required');out.mkdir()
    report=dict(schema='voxshift-stress59-ordinal331-result-v1',status='started',plan=identity(args.plan),builds={},roles={},quick_pass=False,
        no_broad59=True,no_device=True,no_private_audio=True,no_CPU_claim=True,audio_retained=False,
        planned_roles=[x['id'] for x in p['roles']],remaining_roles=[x['id'] for x in p['roles']])
    started=time.monotonic();work=None;old_alarm=signal.getsignal(signal.SIGALRM);core=resource.getrlimit(resource.RLIMIT_CORE)
    def expire(signum,frame):raise TimeoutError('Prospective180second quick59 bound expired')
    signal.signal(signal.SIGALRM,expire);signal.alarm(p['bounds']['outer_seconds']);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        case=p['case'];audio,info=metrics.fixture(case['recipe'],case['rate']);ideal=metrics.ideal(case['recipe'],case['rate'],info)
        need(len(audio)==case['frames'] and digest(audio)==case['input_sha256'] and digest(ideal)==case['ideal_sha256'],'Frozen fixture/ideal bytes changed')
        calibration={};baseline=None;bridge_passed=False
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(p['include'],include)
            shutil.copyfile(HERE/'power59_observer.inc',work/'power59_observer.inc')
            for role in p['roles']:
                name=role['id'];sdk=work/name;shutil.copytree(p['base_sdk'],sdk);shutil.rmtree(sdk/unit.SOURCE);shutil.copytree(unit.LIVE,sdk/unit.SOURCE)
                shutil.copyfile(role['header']['path'],sdk/unit.SOURCE/'LowLatencyVoiceEngine.h')
                probe=work/Path(role['probe']['path']).name
                if not probe.exists():shutil.copyfile(role['probe']['path'],probe)
                binary=work/(name+'.bin');dep=out/(name+'.d');prefix=work/(name+'-capture')
                binding=bridge.Role(name,sdk,include,p['runtime_source_commit'],tuple(p['flags']),inv.inventory(sdk/unit.SOURCE),p['header_inventory'],p['support_inventory'])
                argv=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*p['flags'],'-DVOXSHIFT_REALTIME_TEST_ACCESS=1',
                    '-DVOXSHIFT_TARGET_POWER58_CANDIDATE='+str(role['candidate']),'-DVOXSHIFT_TARGET_POWER58_ON='+str(role['enabled']),'-DVOXSHIFT_TARGET_POWER58_FIXED_TRANSFORM=0']
                if role['extended']:argv.append('-DVOXSHIFT_TARGET_POWER59_SELECTOR='+str(role['selector']))
                argv+=['-isystem',p['system_include'],'-I'+str(sdk/unit.SOURCE),'-I'+str(sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                built=run_case(argv,capture_output=True,text=True,timeout=p['bounds']['compile_seconds']);row=dict(argv=argv,returncode=built.returncode,stdout=built.stdout,stderr=built.stderr);report['builds'][name]=row;write_json(out/'result.json',report);built.check_returncode()
                extra={probe:sha256(probe)}
                if role['extended']:extra[work/'power59_observer.inc']=sha256(work/'power59_observer.inc')
                row.update(binary_sha256=sha256(binary),dependencies=bridge.prove_dependencies(dep,binding,extra_sources=extra))
                command=[str(binary),str(prefix),str(case['rate']),str(len(audio)),str(case['recipe']['pitch_st']),str(case['recipe']['formant_st']),name]
                r=dict(command=command,status='capture_attempt_started');report['roles'][name]=r;write_json(out/'result.json',report)
                try:
                    final=render_float32(command,audio,timeout=p['bounds']['render_seconds'])
                    trace=np.fromfile(str(prefix)+'.trace',dtype='<f8').reshape(len(audio),46);births=np.fromfile(str(prefix)+'.births',dtype='<f8').reshape(-1,10);meta=json.loads(Path(str(prefix)+'.json').read_text())
                    need(np.isfinite(trace).all() and np.isfinite(births).all(),'Finite original observers required')
                    r.update(status='complete_capture_observed',PCM_sha256=digest(final),protected_sha256=digest(trace[:,broad.PROTECTED]),trace_sha256=digest(trace),source_tables_sha256=sha256(str(prefix)+'.sources'),metadata=meta)
                    r['original_negative_hashes_match']=None if role['expected_hashes'] is None else all(r[k]==v for k,v in role['expected_hashes'].items())
                    if role['expected_hashes'] is not None:need(r['original_negative_hashes_match'],'Original negative witness mismatch: '+name)
                    if baseline is None:baseline=r
                    r['protected_source_match']=all(r[k]==baseline[k] for k in ('protected_sha256','source_tables_sha256'))
                    r['original_clocks_match']=all(meta[k]==v for k,v in p['original_clocks'].items())
                    r['safety_pass']=meta['latency_samples']==0 and all(meta[k]==0 for k in ('model_failures','filter_failures','future_reads','stale_reads'))
                    need(r['protected_source_match'] and r['original_clocks_match'] and r['safety_pass'],'Protected state/source/clocks/safety changed: '+name)
                    if name=='58-on-sidecar':bridge_passed=True
                    if role['extended']:
                        need(bridge_passed,'Extended58ON complete negative bridge must pass before energy interpretation')
                        need(meta['policy_selector']==role['selector'] and meta['power_sidecar_version']==1 and meta['power_sidecar_columns']==40 and meta['power_sidecar_reasons']==11,'Actual selector/version40/counter11 metadata required')
                        r['power_sidecar_sha256']=sha256(str(prefix)+'.power59');sidecar=power.observe(np.fromfile(str(prefix)+'.power59',dtype='<f8'),role['selector'])
                        write_json(out/(name+'-power40.json'),sidecar);r['power40']=identity(out/(name+'-power40.json'))
                        need(sidecar['complete_commit_counter_ledger'],'Incomplete actual commit/counter ledger; rows retained in power40 report')
                        need(sidecar['all_caps_exact2_and_unqualified'],'Cap2/unqualified semantics changed')
                        if name=='59-on':need(sidecar['capped_count']>0 and sidecar['reason_counts']['3']>0 and sidecar['reason_counts']['9']==0,'Actual59 cap-boundary coverage required')
                    r['power']=broad._power(trace,births);r['signal']=metrics.measure(final,audio,case['recipe'],case['rate'],info,ideal,trace,calibration)
                    r['capped_table_energy']=power.capped_table_checks(births,trace)
                    need(r['power']['energy_pass'],'Existing exact matched table-energy gate failed')
                    need(r['capped_table_energy']['passed'],'Capped applied-target table-energy check failed')
                    if name=='59-on':
                        need(r['capped_table_energy']['checks']>=1,'Actual capped birth table-energy coverage required')
                        r['numeric_quality_pass']=all(x['passed'] for x in r['signal']['quality_gates']) and not r['signal']['unidentifiable']
                        need(any(x['name']=='octave-up-source-odd-leakage' for x in r['signal']['quality_gates']),'Original calibrated leakage objective must be identifiable')
                        need(r['numeric_quality_pass'],'59ON failed original pitch/leakage acceptance')
                    r['status']='complete_all_applicable_quick_checks_passed';report['remaining_roles'].remove(name)
                except BaseException as error:
                    r.update(status='attempt_failure_retained',error_type=type(error).__name__,error=str(error));raise
                finally:
                    for file in work.glob(name+'-capture.*'):file.unlink()
                    binary.unlink(missing_ok=True);shutil.rmtree(sdk);write_json(out/'result.json',report)
            need(len(report['roles'])==7 and bridge_passed,'All seven fixed captures required')
            report.update(status='quick331_complete_numerical_result_only',quick_pass=True)
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(owned_workspace_removed=work is not None and not work.exists(),elapsed_wall_seconds_not_CPU=time.monotonic()-started);write_json(out/'result.json',report)

def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B');(prepare if args.phase=='prepare' else execute)(args)
if __name__=='__main__':main()
