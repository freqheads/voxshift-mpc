"""Separate59 verification with the frozen58 corpus, objectives and DSP Lab APIs.

Every original recipe/rate/stage is retained. Quality failures never shorten
the fixed stage; only the original intact-case/window guard may defer a suffix.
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
base=load(OLD/'broad58.py','broad59_frozen_adapter');unit=base.unit;metrics=base.metrics
quick=load(HERE/'stress59.py','broad59_validated_quick');power=quick.power
need=unit.need;identity=unit.identity;digest=base.digest

def accepted(path,kind):
    r=json.loads(path.read_text())
    if kind=='quick':need(r['quick_pass'] and r['status']=='quick331_complete_numerical_result_only' and r['owned_workspace_removed'] and not r['remaining_roles'],'Complete seven-capture quick59 required')
    else:need(r['passed'] and r['status']=='schema_rejections_and_boundary_properties_passed_no_audio_qualification' and r['owned_workspace_removed'],'Complete boundary/schema59 controls required')
    return r

def prepare(args):
    inv,bridge=unit.helpers();need(toolchain()['source_commit']=='3160e600016fb92effabd4c3dd222598dac817c8','Tools316 required')
    need(sha256(HERE/'src/LowLatencyVoiceEngine.h')==quick.SOURCE59 and sha256(HERE/'source-plan.json')==quick.PLAN59,'Reviewed guarded source59 required')
    prior_path=OWN/'target-power58-broad-plan03/plan.json';need(sha256(prior_path)=='8c1bbdab365aedb330b387a74cc7c2e71ed0f101242ac80d0eecde1694377e24','Frozen58 broad plan changed')
    prior=json.loads(prior_path.read_text());base.accepted_unit(args.accepted_unit_result);accepted(args.accepted_quick_result,'quick');boundary=accepted(args.accepted_boundary_result,'boundary')
    need(boundary['source59']['sha256']==quick.SOURCE59,'Boundary controls must use exact reviewed59 source')
    for x in prior['inputs']:
        if x['path'] in [str((OLD/n).resolve()) for n in ('broad58_metrics.py','broad58_probe.cpp','broad58.py','unit58.py','source-plan.json','CONTRACT.md')]:need(identity(x['path'])==x,'Original58 source/fixture/objective changed')
    need(inv.inventory(unit.LIVE)==prior['live_inventory'] and inv.inventory(Path(prior['include']))==prior['header_inventory'],'Original source/runtime closure changed')
    need((HERE/'stress59_probe.cpp').read_text()==quick.recipe_source.build((OLD/'broad58_probe.cpp').read_text()),'Validated source-derived power40 probe required')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh broad59 plan required');out.mkdir()
    inputs=[Path(__file__),HERE/'stress59.py',HERE/'stress59_recipe.py',HERE/'stress59_metrics.py',HERE/'stress59_probe.cpp',HERE/'power59_observer.inc',HERE/'source-plan.json',HERE/'CONTRACT.md',
        OLD/'broad58.py',OLD/'broad58_probe.cpp',OLD/'broad58_metrics.py',OLD/'unit58.py',OLD/'source-plan.json',OLD/'CONTRACT.md',OLD/'baseline/LowLatencyVoiceEngine.h',OLD/'src/LowLatencyVoiceEngine.h',HERE/'src/LowLatencyVoiceEngine.h',
        args.accepted_unit_result.resolve(),args.accepted_quick_result.resolve(),args.accepted_boundary_result.resolve(),prior_path,Path(inv.__file__),Path(bridge.__file__)]
    roles=[dict(id='literal2cd',header=identity(OLD/'baseline/LowLatencyVoiceEngine.h'),candidate=0,enabled=0,selector=0,extended=False,probe=identity(OLD/'broad58_probe.cpp')),
        dict(id='policy-off',header=identity(HERE/'src/LowLatencyVoiceEngine.h'),candidate=1,enabled=0,selector=0,extended=True,probe=identity(HERE/'stress59_probe.cpp')),
        dict(id='policy-on',header=identity(HERE/'src/LowLatencyVoiceEngine.h'),candidate=1,enabled=1,selector=2,extended=True,probe=identity(HERE/'stress59_probe.cpp'))]
    # Reuse the ORIGINAL prospectively frozen input/ideal manifests; they are
    # checked percase against the exact unchanged fixture before any render.
    p=dict(schema='voxshift-target-power59-broad-plan-v1',status='all_original58_fixtures_ideals_gates_preserved_before59_render',recipe=identity(__file__),
        inputs=[identity(x) for x in dict.fromkeys(inputs)],tools=toolchain(),compiler=prior['compiler'],system_include=prior['system_include'],base_sdk=prior['base_sdk'],support_inventory=prior['support_inventory'],
        include=prior['include'],runtime_source_commit=prior['runtime_source_commit'],header_inventory=prior['header_inventory'],live_inventory=prior['live_inventory'],flags=prior['flags'],stages=prior['stages'],
        roles=roles,recipes=prior['recipes'],rates=prior['rates'],counts=prior['counts'],fixture_policy=prior['fixture_policy'],fixture_hashes=prior['fixture_hashes'],ideal_hashes=prior['ideal_hashes'],
        original_recipe_count=prior['original_recipe_count'],additional_negative_control_count=prior['additional_negative_control_count'],control_policy=prior['control_policy'],trace=prior['trace'],gates=prior['gates'],bounds=prior['bounds'],
        original58_plan=identity(prior_path),accepted_quick=identity(args.accepted_quick_result),accepted_boundary=identity(args.accepted_boundary_result),
        source59=identity(HERE/'src/LowLatencyVoiceEngine.h'),selector=dict(ON=2,OFF=0,explicit_enum_and_actual_prepared_assertion=True),
        power40=dict(version=1,columns=40,reasons=11,complete_grouped_ledger=True,capped_exact_power_unqualified=True,
            actual_capped_table_energy='Et*appliedScale^2/2048^2; original32*Float32epsilon tolerance; no Es-equality claim',
            ON_retained='Every40-field commit row as compact scalar array plus independently validated counter ledger',OFF_retained='Exact rowhash, complete ledger, final counters and reason histogram; no measured power is requested'),
        continuation=prior['continuation'],required_stages=[x['id'] for x in prior['stages']],
        no_private_audio=True,no_device_or_install=True,no_CPU_timing=True,no_perceptual_or_default_acceptance=True,
        cleanup=prior['cleanup'],regression_notification='Append first and every newly failing original quality objective versus literal to new-regressions.jsonl immediately; continue unchanged stage')
    need(len(p['recipes'])==280 and len(p['flags'])==32 and p['bounds']['stage_outer_seconds']==600 and p['bounds']['intact_next_case_guard_seconds']==48,'Original corpus/setup/bounds required')
    write_json(out/'plan.json',p);print(json.dumps(identity(out/'plan.json')))

def detached_power(raw,selector,keep_rows,trace):
    delta=np.r_[trace[0,45],np.diff(trace[:,45])]
    need(np.all(delta>=0.) and np.all(delta==delta.astype(np.int64)) and np.all(delta%2==0.),'Exact two-table update ledger required')
    if raw.size:
        observed=power.observe(raw,selector);observed.pop('events')
        frames=raw.reshape(-1,40)[:,0].astype(np.int64);need(np.all((frames>=0)&(frames<len(trace))),'Actual commit frames in capture required')
        actual=np.bincount(frames,minlength=len(trace));update_complete=bool(np.array_equal(actual,delta/2.))
    else:
        update_complete=bool(np.all(delta==0.));observed=dict(schema='voxshift-stress59-power40-v1',version=1,columns=40,reasons=11,selector=selector,
            commit_count=0,reason_counts={str(i):0 for i in range(11)},complete_commit_counter_ledger=update_complete,empty_commit_stream_proven_by_zero_actual_table_updates=update_complete,
            final_cumulative_counters=[0]*11,counter_mismatch_frames=[],capped_count=0,all_caps_exact2_and_unqualified=True,exact_power_claim_excludes_capped=True,audible_continuity_acceptance=None)
    observed['actual_target_update_ledger_complete']=update_complete;observed['actual_target_table_updates']=int(trace[-1,45])
    observed['complete_commit_counter_ledger']=observed['complete_commit_counter_ledger'] and update_complete
    observed['commit_rows_sha256']=digest(raw);observed['fields']=power.FIELDS
    if keep_rows:observed['rows']=raw.reshape(-1,40).tolist()
    return observed

def execute(args):
    inv,bridge=unit.helpers();p=json.loads(args.plan.read_text());need(sha256(args.plan)==args.reviewed_plan_sha,'Exact reviewed broad59 plan required')
    need(p['recipe']==identity(__file__) and p['tools']==toolchain(),'Broad59 source/tools changed')
    for x in p['inputs']+[p['compiler']]:need(identity(x['path'])==x,'Bound broad59 source/prerequisite changed: '+x['path'])
    accepted(Path(p['accepted_quick']['path']),'quick');accepted(Path(p['accepted_boundary']['path']),'boundary')
    need(inv.inventory(unit.LIVE)==p['live_inventory'] and inv.inventory(Path(p['include']))==p['header_inventory'],'Source/runtime closure changed')
    stage=next(x for x in p['stages'] if x['id']==args.stage);out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned broad59 stage required');out.mkdir();(out/'cases').mkdir()
    fixed=[(rate,r) for rate in p['rates'] for r in p['recipes']];need(0<=args.start_index<len(fixed),'Fixed never-attempted ordinal required')
    continuation=None
    if args.start_index:
        need(args.continuation_of is not None,'A completed prior bounded result must prove the fixed never-attempted suffix')
        prior=json.loads(args.continuation_of.read_text());need(prior['plan']==identity(args.plan) and prior['stage']==stage and prior['owned_workspace_removed']
            and prior['status']=='bounded_stop_remaining_fixed_ordinals_unrun' and prior['remaining_ordinals'] and prior['remaining_ordinals'][0]==args.start_index,'Exact same-stage first never-attempted ordinal required')
        continuation=identity(args.continuation_of)
    else:need(args.continuation_of is None,'A first stage must not claim a continuation')
    report=dict(schema='voxshift-target-power59-broad-result-v1',status='started',plan=identity(args.plan),stage=stage,start_index=args.start_index,builds={},cases=[],completed_cases=0,planned_cases=len(fixed),
        no_CPU_claim=True,no_private_audio=True,device_action=False,audio_retained=False,remaining_ordinals=list(range(args.start_index,len(fixed))),quality_passes=0,quality_failures=0,unidentifiable_checks=0,
        identifiable_by_objective={},new_quality_failures_vs_literal=0,cap_commits=0,cap_table_checks=0,complete_commit_ledgers=0,continuation_of=continuation)
    started=time.monotonic();work=None;old_alarm=signal.getsignal(signal.SIGALRM);core=resource.getrlimit(resource.RLIMIT_CORE)
    def expire(signum,frame):raise TimeoutError('Prospective600second broad59-stage bound expired')
    signal.signal(signal.SIGALRM,expire);signal.alarm(p['bounds']['stage_outer_seconds']);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(p['include'],include);shutil.copyfile(HERE/'power59_observer.inc',work/'power59_observer.inc');binaries={}
            for role in p['roles']:
                name=role['id'];sdk=work/name;shutil.copytree(p['base_sdk'],sdk);shutil.rmtree(sdk/unit.SOURCE);shutil.copytree(unit.LIVE,sdk/unit.SOURCE);shutil.copyfile(role['header']['path'],sdk/unit.SOURCE/'LowLatencyVoiceEngine.h')
                probe=work/Path(role['probe']['path']).name
                if not probe.exists():shutil.copyfile(role['probe']['path'],probe)
                binding=bridge.Role(name,sdk,include,p['runtime_source_commit'],tuple(p['flags']),inv.inventory(sdk/unit.SOURCE),p['header_inventory'],p['support_inventory']);binary=work/(name+'.bin');dep=out/(name+'.d')
                argv=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*p['flags'],*stage['extra_flags'],'-DVOXSHIFT_REALTIME_TEST_ACCESS=1',
                    '-DVOXSHIFT_TARGET_POWER58_CANDIDATE='+str(role['candidate']),'-DVOXSHIFT_TARGET_POWER58_ON='+str(role['enabled']),'-DVOXSHIFT_TARGET_POWER58_FIXED_TRANSFORM='+str(int(stage['fixed2048']))]
                if role['extended']:argv.append('-DVOXSHIFT_TARGET_POWER59_SELECTOR='+str(role['selector']))
                argv+=['-isystem',p['system_include'],'-I'+str(sdk/unit.SOURCE),'-I'+str(sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                row=dict(argv=argv);report['builds'][name]=row;write_json(out/'result.json',report);built=run_case(argv,capture_output=True,text=True,timeout=p['bounds']['compile_seconds']);row.update(returncode=built.returncode,stdout=built.stdout,stderr=built.stderr);write_json(out/'result.json',report);built.check_returncode()
                extra={probe:sha256(probe)}
                if role['extended']:extra[work/'power59_observer.inc']=sha256(work/'power59_observer.inc')
                row.update(binary_sha256=sha256(binary),dependencies=bridge.prove_dependencies(dep,binding,extra_sources=extra));binaries[name]=binary
            for ordinal in range(args.start_index,len(fixed)):
                if time.monotonic()-started>600-p['bounds']['intact_next_case_guard_seconds']:report['status']='bounded_stop_remaining_fixed_ordinals_unrun';break
                rate,recipe=fixed[ordinal];case=dict(ordinal=ordinal,rate=rate,recipe=recipe,roles={},structural_pass=True,errors=[]);case_dir=work/('case-'+str(ordinal));case_dir.mkdir()
                try:
                    audio,info=metrics.fixture(recipe,rate);reference=metrics.ideal(recipe,rate,info)
                    need(digest(audio)==p['fixture_hashes'][base.fixture_key(recipe,rate)]['sha256'] and digest(reference)==p['ideal_hashes'][f'{rate}/{recipe["id"]}'],'Frozen ORIGINAL synthetic input/ideal bytes changed')
                    baseline=None;calibration={}
                    for role in p['roles']:
                        name=role['id'];prefix=case_dir/name;command=[str(binaries[name]),str(prefix),str(rate),str(len(audio)),str(recipe['pitch_st']),str(recipe['formant_st']),name]
                        row=dict(command=command,status='capture_attempt_started');case['roles'][name]=row
                        final=render_float32(command,audio,timeout=p['bounds']['render_seconds']);trace=np.fromfile(str(prefix)+'.trace',dtype='<f8').reshape(len(audio),46)
                        births=np.fromfile(str(prefix)+'.births',dtype='<f8').reshape(-1,10);meta=json.loads(Path(str(prefix)+'.json').read_text());sourcehash=sha256(str(prefix)+'.sources')
                        need(np.isfinite(trace).all() and np.isfinite(births).all(),'Nonfinite observer data')
                        row.update(status='complete_capture_observed',PCM_sha256=digest(final),protected_sha256=digest(trace[:,base.PROTECTED]),trace_sha256=digest(trace),source_tables_sha256=sourcehash,metadata=meta,
                            power=base._power(trace,births),signal=metrics.measure(final,audio,recipe,rate,info,reference,trace,calibration),capped_table_energy=power.capped_table_checks(births,trace))
                        if baseline is None:baseline={k:row[k] for k in quick.HASH_FIELDS}
                        row['safety_pass']=meta['latency_samples']==0 and all(meta[k]==0 for k in ('model_failures','filter_failures','future_reads','stale_reads'))
                        row['protected_source_equal']=row['protected_sha256']==baseline['protected_sha256'] and row['source_tables_sha256']==baseline['source_tables_sha256']
                        row['complete_equal']=row['PCM_sha256']==baseline['PCM_sha256'] and row['trace_sha256']==baseline['trace_sha256']
                        structural=row['safety_pass'] and row['protected_source_equal'] and row['power']['energy_pass'] and row['capped_table_energy']['passed']
                        if name=='policy-off':structural=structural and row['complete_equal']
                        if role['enabled'] and recipe['pitch_st']==recipe['formant_st']:structural=structural and row['PCM_sha256']==baseline['PCM_sha256']
                        if role['extended']:
                            need(meta['policy_selector']==role['selector'] and meta['power_sidecar_version']==1 and meta['power_sidecar_columns']==40 and meta['power_sidecar_reasons']==11,'Explicit selector2/0 and version40/counter11 required')
                            raw=np.fromfile(str(prefix)+'.power59',dtype='<f8');row['power40']=detached_power(raw,role['selector'],keep_rows=bool(role['enabled']),trace=trace)
                            structural=structural and row['power40']['complete_commit_counter_ledger'] and row['power40']['all_caps_exact2_and_unqualified']
                            if role['enabled']:structural=structural and row['power40']['reason_counts']['9']==0
                            report['complete_commit_ledgers']+=int(row['power40']['complete_commit_counter_ledger']);report['cap_commits']+=row['power40']['capped_count'];report['cap_table_checks']+=row['capped_table_energy']['checks']
                        row['structural_pass']=bool(structural);case['structural_pass']=case['structural_pass'] and bool(structural);row['status']='all_applicable_checks_observed'
                        for file in case_dir.glob(name+'.*'):file.unlink()
                    checks=case['roles']['policy-on']['signal']['quality_gates'];prior_checks=case['roles']['literal2cd']['signal']['quality_gates'];need(len(checks)==len(prior_checks),'Original metric calibration applicability changed')
                    report['quality_passes']+=sum(x['passed'] for x in checks);report['quality_failures']+=sum(not x['passed'] for x in checks);report['unidentifiable_checks']+=len(case['roles']['policy-on']['signal']['unidentifiable'])
                    for check in checks:report['identifiable_by_objective'][check['name']]=report['identifiable_by_objective'].get(check['name'],0)+1
                    new=[dict(literal=a,candidate=b) for a,b in zip(prior_checks,checks) if a['passed'] and not b['passed']]
                    case['quality_comparison']=dict(new_failures=len(new),prior_failures_improved=sum(not a['passed'] and b['passed'] for a,b in zip(prior_checks,checks)),new_failure_checks=new,
                        interpretation='Absolute outcomes remain; no perceptual/AM/onset acceptance follows from lower levels or numerical improvements')
                    report['new_quality_failures_vs_literal']+=len(new)
                    if new:
                        notice=dict(kind='new_quality_failure_versus_literal',ordinal=ordinal,rate=rate,recipe=recipe,new_failures=new)
                        with (out/'new-regressions.jsonl').open('a') as log:log.write(json.dumps(notice,separators=(',',':'))+'\n');log.flush()
                except Exception as error:case.update(structural_pass=False,error_type=type(error).__name__,error=str(error));case['errors'].append(str(error))
                finally:shutil.rmtree(case_dir);case['owned_case_files_removed']=not case_dir.exists()
                if not case['structural_pass']:
                    with (out/'new-regressions.jsonl').open('a') as log:log.write(json.dumps(dict(kind='structural_or_execution_failure',ordinal=ordinal,rate=rate,recipe=recipe,errors=case['errors']),separators=(',',':'))+'\n');log.flush()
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
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='phase',required=True)
    q=s.add_parser('prepare');q.add_argument('--accepted-unit-result',type=Path,required=True);q.add_argument('--accepted-quick-result',type=Path,required=True);q.add_argument('--accepted-boundary-result',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
    q=s.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--stage',required=True);q.add_argument('--start-index',type=int,default=0);q.add_argument('--continuation-of',type=Path);q.add_argument('--output',type=Path,required=True)
    a=p.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B');(prepare if a.phase=='prepare' else execute)(a)
if __name__=='__main__':main()
