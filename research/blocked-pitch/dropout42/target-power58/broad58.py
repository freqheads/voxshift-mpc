"""Bounded controlled candidate58 study; no private recordings or device work.

Four independently bounded stages preserve all276 authored recipes, both native
rates and literal/OFF/ON roles. Generic transport, signals/metrics, provenance,
process bounds and scratch cleanup are maintained DSP Lab APIs. This file owns
the VoxShift source/control composition and finite prospective acceptance.
"""
from pathlib import Path
import argparse,hashlib,json,resource,shutil,signal,sys,time
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OWN=ROOT/'evidence/blocked-pitch/dropout42'
import importlib.util
def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
unit=load(HERE/'unit58.py','broad58_maintained_unit_adapter')
metrics=load(HERE/'broad58_metrics.py','broad58_local_objectives')
need=unit.need;identity=unit.identity
BASE='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'
CANDIDATE='2a624c98366a528a84a2971655a65459b80d7d89788544a04edd9cdb89c71eaf'
PROTECTED=list(range(26))+[44,45]

def digest(data):return hashlib.sha256(np.asarray(data).tobytes()).hexdigest()

def accepted_unit(path):
    d=json.loads(path.read_text());need(d['all_firststage_gates_passed'] and d['owned_workspace_removed']
        and d['candidate_source_sha256']==CANDIDATE,'Complete accepted supported firststage required')
    for pathid,fp in d['paths'].items():
        for mode,roles in fp.items():
            need(set(roles)=={'literal2cd','policy-off','policy-on'},'All source roles required')
            for role,row in roles.items():need(row['build_returncode']==0 and row['run_returncode']==0 and row['summary']['passed'],'Firststage failure cannot license broad run')
    return d

def fixture_key(recipe,rate):return json.dumps([rate,recipe['family'],recipe.get('source_hz'),recipe.get('initial_phase_cycles')],separators=(',',':'))

def prepare(args):
    inv,bridge=unit.helpers();need(toolchain()['source_commit']=='3160e600016fb92effabd4c3dd222598dac817c8','Tools316 required')
    done=accepted_unit(args.accepted_unit_result.resolve());prior=json.loads(Path(done['plan']['path']).read_text());source=json.loads((HERE/'source-plan.json').read_text())
    need(len(source['stationary_cases'])==108 and len(source['moving_cases'])==168,'All frozen original recipes required')
    need(sha256(unit.LIVE/'LowLatencyVoiceEngine.h')==BASE and sha256(HERE/'src/LowLatencyVoiceEngine.h')==CANDIDATE,'Reviewed engine identities required')
    flags=source['flags'];need(len(flags)==32 and '-DVOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1'in flags,'Supported full32 flags required')
    recipes=[*source['stationary_cases'],*source['moving_cases']]
    for family in metrics.POLICY['extra_negative_controls']:
        recipes.append(dict(id=family+'-P-12-F-3',family=family,source_hz=220.,pitch_st=-12.,formant_st=-3.))
    need(len({x['id'] for x in recipes})==280,'Original recipes plus four separately labelled controls required')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'New owned broad plan required');out.mkdir()
    fixture_hashes={};ideals={}
    # No renderer or audio source is opened in preparation. Freeze generated
    # synthetic bytes BEFORE any candidate render or signal metric is computed.
    for rate in (44100,48000):
        previous_key=None
        for recipe in recipes:
            key=fixture_key(recipe,rate)
            if key!=previous_key:audio,info=metrics.fixture(recipe,rate);previous_key=key
            h=digest(audio);need(key not in fixture_hashes or fixture_hashes[key]['sha256']==h,'Input sharing changed fixture bytes')
            fixture_hashes[key]=dict(sha256=h,frames=len(audio),dtype='little-endianFloat32stereo',input_only_gain=info['gain'])
            ideals[f'{rate}/{recipe["id"]}']=digest(metrics.ideal(recipe,rate,info))
    stages=[dict(id=path+'-'+fp,fixed2048=fixed,FP=fp,extra_flags=[] if fp=='production' else ['-ffp-contract=off'])
        for path,fixed in [('adaptive-packed',False),('ordinary-fixed2048',True)] for fp in ('production','off')]
    inputs=[Path(__file__),HERE/'broad58_probe.cpp',HERE/'broad58_metrics.py',HERE/'unit58.py',HERE/'source-plan.json',HERE/'CONTRACT.md',HERE/'baseline/LowLatencyVoiceEngine.h',HERE/'src/LowLatencyVoiceEngine.h',args.accepted_unit_result.resolve(),Path(prior['recipe']['path'])]
    p=dict(schema='voxshift-target-power58-broad-plan-v1',status='all_generated_inputs_frozen_before_render_or_metrics',
        recipe=identity(__file__),inputs=[identity(x) for x in dict.fromkeys(inputs)],accepted_unit=identity(args.accepted_unit_result),
        source_plan=identity(HERE/'source-plan.json'),probe=identity(HERE/'broad58_probe.cpp'),tools=toolchain(),
        compiler=prior['compiler'],system_include=prior['system_include'],base_sdk=prior['base_sdk'],support_inventory=prior['support_inventory'],
        include=prior['include'],runtime_source_commit=prior['runtime_source_commit'],header_inventory=prior['header_inventory'],
        live_inventory=inv.inventory(unit.LIVE),flags=flags,stages=stages,roles=prior['roles'],recipes=recipes,
        original_recipe_count=276,additional_negative_control_count=4,rates=[44100,48000],counts=dict(stages=4,builds=12,cases_per_stage=560,captures_per_stage=1680,total_captures=6720),
        fixture_policy=metrics.POLICY,fixture_hashes=fixture_hashes,ideal_hashes=ideals,
        control_policy=dict(mode='Transpose',gain=1.,drive=0.,mix=1.,link=False,bypass=False,phase_settings=[False,False],minimum_render_hz=110.,analysis_band_hz=[70,15000],block=128),
        trace=dict(dtype='Float64',columns=46,protected_columns=PROTECTED,source_table_stream='Every new actual generation: header4uint64 +L/R originalFloat source tables',
            source_and_state_no_tolerance=True,power_and_audio_dependent_columns='32..40 and26..31',birth_energy_tolerance=float(32.*np.finfo(np.float32).eps)),
        gates=dict(OFF_complete_PCM_trace_sources='exact literal2cd',ON_protected_trace_sources='exact literal2cd',ON_proportional_PCM='exact literal2cd',
            all_safety_counters_zero=True,queued_samples=0,independent_pitch_cents=25.,identified_formant_peak_semitones=1.,identified_octave_up_odd_leak_dBr=-30.,
            minimum_identifiable_checks_per_stage={'independent-pitch':1,'formant-location':1,'octave-up-source-odd-leakage':1},
            unidentifiable='Explicitly unqualified; never counted as pass. All original cases retained.',
            AM_continuity_response='No validated numeric acceptance threshold; raw observations only. No delay/phase/gain fit or output normalization.'),
        bounds=dict(stage_outer_seconds=600,compile_seconds=30,render_seconds=15,intact_next_case_guard_seconds=48,serial=True),
        continuation='If the intact-case/window guard expires, retain all completed cases/failures and defer only never-attempted fixed ordinals with explicit --start-index; never rerun completed observations.',
        no_private_audio=True,no_device_or_install=True,no_CPU_timing=True,no_perceptual_or_default_acceptance=True,
        cleanup='DSP Lab audio_workspace owns binaries/source/runtime/PCM/traces/table streams. Delete each role files immediately after detached scalar extraction; each case in finally; whole stage context handles all failures. Only source/plan/dependency/artifact/PCM hashes, scalar reports retained.')
    write_json(out/'plan.json',p);print(json.dumps(identity(out/'plan.json')))

def _power(trace,births):
    updates=np.r_[False,np.diff(trace[:,45])!=0];r=trace[updates];reason=r[:,33].astype(int)
    matched=births[:,6].astype(bool)&(births[:,4]==3)&(births[:,5]!=0) if len(births) else np.zeros(0,dtype=bool)
    expected=births[:,7]/2048.**2 if len(births) else np.zeros(0)
    errors=np.abs(births[matched,8]-expected[matched])/np.maximum(expected[matched],1.e-30) if len(births) else np.zeros(0)
    return dict(updates=len(r),reason_counts={str(int(x)):int(np.count_nonzero(reason==x)) for x in np.unique(reason)},
        minimum_scale=float(r[:,32].min()) if len(r) else None,maximum_scale=float(r[:,32].max()) if len(r) else None,nonunity_updates=int(np.count_nonzero(r[:,32]!=1.)),
        matched_birth_energy_checks=int(matched.sum()),maximum_matched_birth_table_AC_relative_error=float(errors.max()) if len(errors) else None,
        maximum_birth_DC_absolute_error=float(births[:,9].max()) if len(births) else None,
        energy_pass=bool(np.all(errors<=32.*np.finfo(np.float32).eps)),
        events=[dict(frame=int(i),target_sample=int(trace[i,44]),alpha=float(trace[i,32]),reason=int(trace[i,33]),measured=bool(trace[i,34]),qualified=bool(trace[i,35]))
            for i in np.flatnonzero(updates)],unqualified_energy_is_not_a_pass=True)

def execute(args):
    inv,bridge=unit.helpers();p=json.loads(args.plan.read_text());need(sha256(args.plan)==args.reviewed_plan_sha,'Exact root-reviewed broad plan required')
    need(p['recipe']==identity(__file__) and p['tools']==toolchain(),'Broad source/tools changed')
    for x in p['inputs']+[p['compiler']]:need(identity(x['path'])==x,'Bound source/prerequisite changed: '+x['path'])
    accepted_unit(Path(p['accepted_unit']['path']));need(inv.inventory(unit.LIVE)==p['live_inventory'] and inv.inventory(Path(p['include']))==p['header_inventory'],'Source/runtime closure changed')
    stage=next(x for x in p['stages'] if x['id']==args.stage);out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned stage result required');out.mkdir();(out/'cases').mkdir()
    fixed=[(rate,recipe) for rate in p['rates'] for recipe in p['recipes']];need(0<=args.start_index<len(fixed),'Fixed never-attempted ordinal required')
    report=dict(schema='voxshift-target-power58-broad-result-v1',status='started',plan=identity(args.plan),stage=stage,start_index=args.start_index,
        builds={},cases=[],completed_cases=0,planned_cases=len(fixed),no_CPU_claim=True,no_private_audio=True,device_action=False,audio_retained=False,
        remaining_ordinals=list(range(args.start_index,len(fixed))),quality_passes=0,quality_failures=0,unidentifiable_checks=0,identifiable_by_objective={},new_quality_failures_vs_literal=0)
    started=time.monotonic();work=None;old_alarm=signal.getsignal(signal.SIGALRM);core=resource.getrlimit(resource.RLIMIT_CORE)
    def expire(signum,frame):raise TimeoutError('Prospective600second broad-stage bound expired')
    signal.signal(signal.SIGALRM,expire);signal.alarm(p['bounds']['stage_outer_seconds']);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(p['include'],include);probe=work/'broad58_probe.cpp';shutil.copyfile(p['probe']['path'],probe)
            binaries={}
            for role in p['roles']:
                name=role['id'];sdk=work/name;shutil.copytree(p['base_sdk'],sdk);shutil.rmtree(sdk/unit.SOURCE);shutil.copytree(unit.LIVE,sdk/unit.SOURCE);shutil.copyfile(role['header']['path'],sdk/unit.SOURCE/'LowLatencyVoiceEngine.h')
                binding=bridge.Role(name,sdk,include,p['runtime_source_commit'],tuple(p['flags']),inv.inventory(sdk/unit.SOURCE),p['header_inventory'],p['support_inventory']);binary=work/(name+'.bin');dep=out/(name+'.d')
                argv=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*p['flags'],*stage['extra_flags'],'-DVOXSHIFT_REALTIME_TEST_ACCESS=1',
                    '-DVOXSHIFT_TARGET_POWER58_CANDIDATE='+str(role['candidate']),'-DVOXSHIFT_TARGET_POWER58_ON='+str(role['enabled']),'-DVOXSHIFT_TARGET_POWER58_FIXED_TRANSFORM='+str(int(stage['fixed2048'])),
                    '-isystem',p['system_include'],'-I'+str(sdk/unit.SOURCE),'-I'+str(sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                row=dict(argv=argv);report['builds'][name]=row;write_json(out/'result.json',report);built=run_case(argv,capture_output=True,text=True,timeout=p['bounds']['compile_seconds']);row.update(returncode=built.returncode,stdout=built.stdout,stderr=built.stderr);write_json(out/'result.json',report);built.check_returncode()
                row.update(binary_sha256=sha256(binary),dependencies=bridge.prove_dependencies(dep,binding,extra_sources={probe:sha256(probe)}));binaries[name]=binary
            for ordinal in range(args.start_index,len(fixed)):
                if time.monotonic()-started>600-p['bounds']['intact_next_case_guard_seconds']:
                    report['status']='bounded_stop_remaining_fixed_ordinals_unrun';break
                rate,recipe=fixed[ordinal];case=dict(ordinal=ordinal,rate=rate,recipe=recipe,roles={},structural_pass=True,errors=[]);case_dir=work/('case-'+str(ordinal));case_dir.mkdir()
                try:
                    audio,info=metrics.fixture(recipe,rate);reference=metrics.ideal(recipe,rate,info)
                    need(digest(audio)==p['fixture_hashes'][fixture_key(recipe,rate)]['sha256'] and digest(reference)==p['ideal_hashes'][f'{rate}/{recipe["id"]}'],'Frozen synthetic input/ideal bytes changed')
                    baseline=None;calibration={}
                    for role in p['roles']:
                        name=role['id'];prefix=case_dir/name;command=[str(binaries[name]),str(prefix),str(rate),str(len(audio)),str(recipe['pitch_st']),str(recipe['formant_st']),name]
                        final=render_float32(command,audio,timeout=p['bounds']['render_seconds']);trace=np.fromfile(str(prefix)+'.trace',dtype='<f8').reshape(len(audio),46)
                        birthraw=np.fromfile(str(prefix)+'.births',dtype='<f8');births=birthraw.reshape(-1,10);meta=json.loads(Path(str(prefix)+'.json').read_text());sourcehash=sha256(str(prefix)+'.sources')
                        need(np.isfinite(trace).all() and np.isfinite(births).all(),'Nonfinite observer data')
                        row=dict(command=command,PCM_sha256=digest(final),protected_sha256=digest(trace[:,PROTECTED]),trace_sha256=digest(trace),source_tables_sha256=sourcehash,
                            metadata=meta,power=_power(trace,births),signal=metrics.measure(final,audio,recipe,rate,info,reference,trace,calibration))
                        row['safety_pass']=meta['latency_samples']==0 and all(meta[k]==0 for k in ['model_failures','filter_failures','future_reads','stale_reads'])
                        if baseline is None:baseline={k:row[k] for k in ['PCM_sha256','protected_sha256','trace_sha256','source_tables_sha256']}
                        row['protected_source_equal']=row['protected_sha256']==baseline['protected_sha256'] and row['source_tables_sha256']==baseline['source_tables_sha256']
                        row['complete_equal']=row['PCM_sha256']==baseline['PCM_sha256'] and row['trace_sha256']==baseline['trace_sha256']
                        proportional=recipe['pitch_st']==recipe['formant_st'];structural=row['safety_pass'] and row['protected_source_equal'] and row['power']['energy_pass']
                        if name=='policy-off':structural=structural and row['complete_equal']
                        if role['enabled'] and proportional:structural=structural and row['PCM_sha256']==baseline['PCM_sha256']
                        row['structural_pass']=bool(structural);case['structural_pass']=case['structural_pass'] and bool(structural);case['roles'][name]=row
                        for file in case_dir.glob(name+'.*'):file.unlink()
                    checks=case['roles']['policy-on']['signal']['quality_gates'];report['quality_passes']+=sum(x['passed'] for x in checks);report['quality_failures']+=sum(not x['passed'] for x in checks);report['unidentifiable_checks']+=len(case['roles']['policy-on']['signal']['unidentifiable'])
                    for check in checks:report['identifiable_by_objective'][check['name']]=report['identifiable_by_objective'].get(check['name'],0)+1
                    prior_checks=case['roles']['literal2cd']['signal']['quality_gates'];need(len(checks)==len(prior_checks),'Metric calibration applicability changed between roles')
                    case['quality_comparison']=dict(new_failures=sum(a['passed'] and not b['passed'] for a,b in zip(prior_checks,checks)),
                        prior_failures_improved=sum(not a['passed'] and b['passed'] for a,b in zip(prior_checks,checks)),
                        interpretation='Absolute outcomes remain in each role; a lower peak or step is not an artifact verdict.')
                    report['new_quality_failures_vs_literal']+=case['quality_comparison']['new_failures']
                except Exception as error:case.update(structural_pass=False,error_type=type(error).__name__,error=str(error));case['errors'].append(str(error))
                finally:shutil.rmtree(case_dir);case['owned_case_files_removed']=not case_dir.exists()
                name=f'{ordinal:04d}-{rate}.json';write_json(out/'cases'/name,case);report['cases'].append(dict(ordinal=ordinal,file='cases/'+name,sha256=sha256(out/'cases'/name),structural_pass=case['structural_pass']));report['completed_cases']+=1;report['remaining_ordinals']=list(range(ordinal+1,len(fixed)));write_json(out/'result.json',report)
            else:report['status']='all_fixed_stage_cases_complete_quality_outcomes_retained'
            report['all_structural_passed']=all(x['structural_pass'] for x in report['cases'])
            report['minimum_identifiable_coverage_met']=all(report['identifiable_by_objective'].get(k,0)>=n for k,n in p['gates']['minimum_identifiable_checks_per_stage'].items())
            report['numeric_quality_qualified']=not report['remaining_ordinals'] and report['all_structural_passed'] and report['quality_failures']==0 and report['unidentifiable_checks']==0 and report['minimum_identifiable_coverage_met']
            report['AM_continuity_response_acceptance']=False
    except BaseException as error:report.update(status='failure_or_incomplete_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,core);report['owned_workspace_removed']=work is not None and not work.exists();report['elapsed_wall_seconds_not_CPU']=time.monotonic()-started;write_json(out/'result.json',report)

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--accepted-unit-result',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--stage',required=True);q.add_argument('--start-index',type=int,default=0);q.add_argument('--output',type=Path,required=True)
    a=p.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B');(prepare if a.phase=='prepare' else execute)(a)
if __name__=='__main__':main()
