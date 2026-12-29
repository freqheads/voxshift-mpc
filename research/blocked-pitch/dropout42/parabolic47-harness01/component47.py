"""Source-first 47 component adapter; no execute until root reviews final inputs."""
from pathlib import Path
import argparse
import copy
import importlib.util
import json
import resource
import shutil
import signal
import sys
import time
from dsp_lab import cpp
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
OLD=HERE.parent/'selector_comparison43.cpp'
OLD_PY=HERE.parent/'selector_comparison43.py'
FIXTURE=REPO/'tests/adaptive_voice_tracker_probe.cpp'
OLD_PLAN=REPO/'evidence/blocked-pitch/dropout42/selector-synthetic02/plan.json'
EXPECTED={OLD:'b191b53570c659f489ba4006425b9cabd8bd88048ea4744111d63d3cb86069b5',
    OLD_PY:'5d38bab7cc1859557c7fcf13bcd8103bd84a78efc02b6f13084e55e2a8a07a2d',
    FIXTURE:'66ba158ffc300f0adaed5a061a71b1acb3a5bad01377964233c718929ef4d201',
    OLD_PLAN:'e106861be295981d262b8fdc8b163773f84439184b720d14377bd823b5182ffe'}

def require(ok,message):
    if not ok:raise ValueError(message)

def identity(path):
    p=Path(path).resolve();return dict(path=str(p),sha256=sha256(p),bytes=p.stat().st_size)

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module;spec.loader.exec_module(module);return module

def inputs():
    for path,digest in EXPECTED.items():require(sha256(path)==digest,'Retained original90 source changed: '+str(path))
    old=load(OLD_PY,'parabolic47_exact_selector43_adapter')
    require(sha256(old.BRIDGE)==old.BRIDGE_HASH and sha256(old.CXX)==old.CXX_HASH,'Retained verifier/compiler changed')
    bridge=load(old.BRIDGE,'parabolic47_exact_dependency_verifier');preserve=bridge.historical()
    prior=json.loads(OLD_PLAN.read_text())
    require(preserve.inventory(old.ORIGINAL)==prior['role']['source_inventory'],'Original16 source closure changed')
    require(preserve.inventory(old.HEADERS)==prior['all64_headers'],'Published58 full64 headers changed')
    return old,bridge,preserve,prior

def derived90():
    source=OLD.read_text();needle='    settings.yinSelection=vox::VoiceYinSelection::firstThreshold;first.prepare(settings);'
    require(source.count(needle)==1 and source.count('int main(){')==1,'Unique original90 edit sites required')
    dispatch='#if VOXSHIFT_PARABOLIC47_CANDIDATE\n    settings.yinSelection=vox::VoiceYinSelection::earliestNearRefinedGlobalMinimum;first.prepare(settings);\n#else\n'+needle+'\n#endif'
    value=source.replace(needle,dispatch,1).replace('int main(){','int original90_selector47_capture(){',1)
    hook='        const auto& ra=nearGlobal.tick(analysis);const auto& rb=first.tick(analysis);'
    require(value.count(hook)==1,'Unique post-tick formula observer site required')
    value=value.replace(hook,hook+'publication47(nearGlobal,first);',1)
    return value.replace('    settings.sampleRate=fixture.rate;settings.preferStableYinOnCrossingConflict=true;',
        '    formulaRate47=fixture.rate;settings.sampleRate=fixture.rate;settings.preferStableYinOnCrossingConflict=true;',1)

def prepare(args):
    old,bridge,preserve,prior=inputs()
    require(sha256(args.provider_header)==args.provider_sha,'Final provider header identity differs')
    receipt=json.loads(args.provider_receipt.read_text())
    require(receipt['schema']=='dsp-lab-parabolic47-affected-revision-qualification-v1' and receipt['status']=='affected_tests_passed' and receipt['returncode']==0 and receipt['identities']['src/dsp_lab/include/dsp_lab/runtime_parabolic_minimum.hpp']['sha256']==args.provider_sha,'Final provider qualification does not pass/bind this header')
    consumer_plan=json.loads(args.consumer_plan.read_text())
    require(consumer_plan['shared_helper_binding']['sha256']==args.provider_sha,'Consumer document still binds a different provider revision')
    require(consumer_plan['shared_helper_binding']['final_execution_binding_ready'] and consumer_plan['execution']['provider_numerical_gate_satisfied'],'Consumer numerical binding remains pending')
    declared_receipt=consumer_plan['shared_helper_binding']['affected_qualification']['receipt']
    require(identity(args.provider_receipt)['sha256']==declared_receipt['sha256'],'Consumer and harness qualification receipts differ')
    unit_plan=json.loads(args.scalar_unit_plan.read_text())
    require(unit_plan['schema']=='voxshift-parabolic47-scalar-policy-source-plan-v1' and unit_plan['case_count']==14 and len(unit_plan['cases'])==14,'Scalar14 plan is incomplete')
    require(sha256(args.scalar_unit_source)==unit_plan['source']['sha256'] and unit_plan['consumer_plan']['sha256']==sha256(args.consumer_plan) and unit_plan['shared_provider']['header']['sha256']==args.provider_sha and unit_plan['shared_provider']['affected_qualification_receipt']['sha256']==sha256(args.provider_receipt),'Scalar14 final consumer/provider binding differs')
    names={'AdaptiveVoiceTracker.h':args.consumer_tracker_sha,'LowLatencyVoiceEngine.h':args.consumer_engine_sha}
    declared_sources={Path(v['path']).name:v['sha256'] for v in consumer_plan['source_binding']['candidate_source_identities']}
    for name,digest in names.items():require(sha256(args.consumer_source/name)==digest==declared_sources[name],'Final consumer source identity differs')
    args.output.mkdir(exist_ok=False);out=args.output.resolve();freeze=out/'freeze';freeze.mkdir()
    roles=[]
    for name,macro in [('original',0),('new-api',1)]:
        project=freeze/name;source=project/'plugins/VoxShift/src';shutil.copytree(old.ORIGINAL,source)
        include=project/'include';shutil.copytree(old.HEADERS,include)
        if macro:
            for filename in names:shutil.copyfile(args.consumer_source/filename,source/filename)
            shutil.copyfile(args.provider_header,include/'dsp_lab/runtime_parabolic_minimum.hpp')
        headers=preserve.inventory(include);expected=copy.deepcopy(prior['all64_headers'])
        if macro:expected['dsp_lab/runtime_parabolic_minimum.hpp']={k:identity(args.provider_header)[k] for k in ('sha256','bytes')}
        require(headers==expected,'Closure must be unchanged64 plus only the optional new header')
        roles.append(dict(id=name,macro=macro,project=str(project),include=str(include),source_inventory=preserve.inventory(source),header_inventory=headers))
    probes=freeze/'probes';probes.mkdir();shutil.copyfile(HERE/'component47.cpp',probes/'component47.cpp')
    (probes/'selector47_original90.cpp').write_text(derived90());shutil.copyfile(FIXTURE,probes/'fixture-reference.cpp')
    shutil.copyfile(args.scalar_unit_source,probes/'policy_units47.cpp')
    plan=dict(schema='voxshift-parabolic47-component-source-plan-v1',status='source_frozen_no_compile_or_execution',
        recipe=identity(__file__),original_cpp=identity(OLD),original_python=identity(OLD_PY),fixture=identity(FIXTURE),retained90_plan=identity(OLD_PLAN),
        consumer_plan=identity(args.consumer_plan),consumer_headers={name:identity(args.consumer_source/name) for name in names},
        scalar_unit_source=identity(args.scalar_unit_source),scalar_unit_plan=identity(args.scalar_unit_plan),scalar_case_count=14,
        base_shared_pin=old.PIN,base_shared_header_count=64,provider_header=identity(args.provider_header),provider_qualification_receipt=identity(args.provider_receipt),
        optional_header_provenance='Local unpublished prototype overlay ONLY; not installed, not a new published source_commit. Existing64 remain pinned58.',
        roles=roles,probes={p.name:identity(p) for p in probes.iterdir()},flags=list(prior['role']['flags']),
        compiler=dict(path=str(old.CXX),sha256=sha256(old.CXX)),tools=toolchain(),cpp_module_sha256=sha256(cpp.__file__),
        prior_verifier=identity(old.BRIDGE),
        automatic_compare_programs_header_metadata_scope='compare_programs automatic runtime_headers_sha256 describes the a788 Python tools package, not compiled58/prototype headers; actual role inventories/dependency proofs are authoritative.',
        retained90='Literal matched function/fixture loop/settings/filter calls retained. Only candidate selector dispatch, entry-point rename, and post-tick formula/rate observation hooks differ; fixture expressions/settings unchanged. JSON first_threshold key retains legacy spelling and means active candidate policy.',
        witnesses=dict(profiles=[dict(rate=44100.,f0_metrics_only=220.,equal_harmonics=20),dict(rate=22050.,f0_metrics_only=800.,equal_harmonics=5)],
            phases_cycles=[0.,.25],extra_cases=4,body_seconds=.24,zero_tail_seconds=.04,stationary_input_RMS=.1,
            harmonic_amplitude='.1*sqrt(2/H), identical per harmonic; fundamental phase applied as h*phase',steady_centers_seconds=[.12,.18,.22],
            scalar_lags='Unique actual old/new selected lags, raw first-threshold rounded period, integer global argmin, eligible-refined argmin, first/last actual bounds, and rounded known1T/2T/3T observer-only positions'),
        stationary_mean_scope='Double-evaluated closed form d(tau)=sum A_h^2*(1-cos(omega_h*tau)); filtered variant weights by |actualSectionHP*LP|^2. CMND=tau*d/sum(d1..dtau). Infinite-time means omit finiteW/cross terms/filterstartup; NEVER exact finite-curve oracle. Actual backend ceil bounds retained, not the older analytic note floor bounds.',
        proof='Every raw backend scalar/history/window/clock and full curve at ordinary publications/first/reset exact within matched pairs. Old/new accepted fields may change intentionally; retain all per-case20/35c,availability,octave,tail and ambiguity changes.',
        default_compatibility='Compare each original90 near_global summary (including its retained stream hash) and witness near_global summaries across original/new-API programs; this is summary-level compatibility, not a new full accepted-field stream comparison.',
        execution=dict(requires_root_review=True,FP_modes=['production','off'],independent_replays_per_program_role=2,complete_wall_bound_seconds=240,per_process_timeout_seconds=60,core_soft_limit=0,scalar_execution_owner='lifecycle separate bounded scalar study; not compiled/executed by component adapter'),
        no_F0_to_algorithm=True,no_plugin_SDK_build_or_load=True,no_private_inputs=True,no_ARM_or_device=True,no_audio_files=True,no_CPU_or_listening_claim=True)
    shutil.copyfile(__file__,out/Path(__file__).name);write_json(out/'plan.json',plan)
    print(json.dumps(dict(status=plan['status'],plan=identity(out/'plan.json'))))

def execute(args):
    old,bridge,preserve,prior=inputs();plan=json.loads(args.plan.read_text());plan_id=identity(args.plan)
    require(args.reviewed_plan_sha==plan_id['sha256'],'Explicit reviewed plan SHA does not match')
    require(identity(__file__)==plan['recipe'] and toolchain()==plan['tools'],'Recipe/tools changed after review')
    require(sha256(cpp.__file__)==plan['cpp_module_sha256'],'Bound DSP Lab process helper changed')
    require(sha256(plan['provider_header']['path'])==plan['provider_header']['sha256'],'Final provider source changed')
    for role in plan['roles']:
        require(preserve.inventory(Path(role['project'])/'plugins/VoxShift/src')==role['source_inventory'] and preserve.inventory(role['include'])==role['header_inventory'],'Frozen source/include closure changed')
    for value in plan['probes'].values():require(identity(value['path'])==value,'Frozen probe input changed')
    args.output.mkdir(exist_ok=False);out=args.output.resolve();started=time.monotonic();workspace=None
    record=dict(schema='voxshift-parabolic47-component-result-v1',status='started',plan=plan_id,modes={},audio_generated=False,plugin_SDK_loaded=False,device_action=False,CPU_timing_claim=False)
    old_alarm=signal.getsignal(signal.SIGALRM);old_core=resource.getrlimit(resource.RLIMIT_CORE)
    def expired(signum,frame):raise TimeoutError('Declared240second component wall bound expired')
    def timeout():
        remaining=240.-(time.monotonic()-started)
        if remaining<=0:raise TimeoutError('Declared240second component wall bound expired')
        return min(60.,remaining)
    try:
        signal.signal(signal.SIGALRM,expired);signal.alarm(240);resource.setrlimit(resource.RLIMIT_CORE,(0,old_core[1]))
        with audio_workspace() as workspace:
            local_roles={}
            for item in plan['roles']:
                project=workspace/item['id'];shutil.copytree(item['project'],project)
                local_roles[item['id']]=bridge.Role(item['id'],project,project/'include',plan['base_shared_pin'],tuple(plan['flags']),item['source_inventory'],item['header_inventory'],{})
            probes=workspace/'probes';probes.mkdir()
            for name,value in plan['probes'].items():shutil.copyfile(value['path'],probes/name)
            probe=probes/'component47.cpp';extra={probes/name:value['sha256'] for name,value in plan['probes'].items()}
            base=['-std=c++17','-O2','-Wall','-Wextra',*plan['flags']]
            for fp in plan['execution']['FP_modes']:
                record['modes'][fp]={};summaries={}
                arithmetic=[] if fp=='production' else ['-ffp-contract=off']
                for item in plan['roles']:
                    role=local_roles[item['id']];prefix=fp+'-'+item['id'];flags=[*base,*arithmetic,'-DVOXSHIFT_PARABOLIC47_CANDIDATE='+str(item['macro'])]
                    result=cpp.compare_programs(probe,[role.sdk/'plugins/VoxShift/src',role.include],[role.sdk/'plugins/VoxShift/src',role.include],compiler=plan['compiler']['path'],
                        flags=[*flags,'-MD','-MF',str(out/(prefix+'-replay1.d'))],candidate_flags=[*flags,'-MD','-MF',str(out/(prefix+'-replay2.d'))],timeout=timeout())
                    record['modes'][fp][item['id']]=result;write_json(out/'result.json',record)
                    payloads=[]
                    for variant in result['variants']:
                        payload=json.loads(variant.pop('stderr'));payloads.append(payload)
                        variant['scalar_summary_file']=prefix+'-'+variant['variant']+'-summary.json'
                        write_json(out/variant['scalar_summary_file'],payload)
                        require(payload['original90']['case_count']==90 and len(payload['original90']['cases'])==90 and payload['finite_case_count']==4,'Fixed90+4 cohort incomplete')
                        require(payload['original90']['raw_proof']['mismatches']==0 and payload['finite_raw_proof']['mismatches']==0,'Raw backend/curve/clock invariant failed')
                        for key in ('original90_formula_proof','finite_formula_proof'):
                            v=payload[key];require(v['selected_lag_checks']>0 and not any(v[x] for x in ('period_bit_mismatches','frequency_bit_mismatches','raw_integer_confidence_bit_mismatches')),'Selected period/frequency/raw-confidence formula invariant failed')
                        dep=out/(prefix+('-replay1.d' if variant['variant']=='reference' else '-replay2.d'))
                        variant['dependency_proof']=bridge.prove_dependencies(dep,role,extra_sources=extra)
                        variant['owned_binary_absent']=not Path(variant['build_argv'][-1]).exists()
                    require(result['equal'] and payloads[0]==payloads[1],'Independent own replay changed')
                    write_json(out/(prefix+'-summary.json'),payloads[0]);summaries[item['id']]=payloads[0]
                    if item['id']=='new-api':
                        quality=[]
                        for c in payloads[0]['original90']['cases']:
                            quality.append({k:c[k] for k in ('id','rate','channel','cohort','body_frames','tail_frames')} | dict(old_global=c['near_global'],new_policy=c['first_threshold'],accepted_field_comparison=c['decision_comparison']))
                        for c in payloads[0]['finite_harmonic_witnesses']:
                            quality.append({k:c[k] for k in ('id','rate','fundamental_phase_cycles','body_frames','tail_frames')} | dict(cohort='new_finite_harmonic_witness',old_global=c['near_global'],new_policy=c['candidate_policy'],accepted_field_comparison=c['decision_comparison']))
                        write_json(out/(fp+'-all94-per-case-quality.json'),quality)
                    result['summary_file']=prefix+'-summary.json';record['modes'][fp][item['id']]=result;write_json(out/'result.json',record)
                before,after=summaries['original'],summaries['new-api'];checks=[]
                for a,b in zip(before['original90']['cases'],after['original90']['cases'],strict=True):
                    keys=('id','rate','channel','cohort','body_frames','tail_frames','input_analysis_hash')
                    require(all(a[k]==b[k] for k in keys),'Original90 case/input identity differs')
                    checks.append(dict(id=a['id'],rate=a['rate'],channel=a['channel'],cohort=a['cohort'],default_summary_exact=a['near_global']==b['near_global']))
                for a,b in zip(before['finite_harmonic_witnesses'],after['finite_harmonic_witnesses'],strict=True):
                    require(a['id']==b['id'] and a['input_analysis_hash']==b['input_analysis_hash'],'Finite witness input differs')
                    checks.append(dict(id=a['id'],default_summary_exact=a['near_global']==b['near_global']))
                write_json(out/(fp+'-default-summary-compatibility.json'),checks)
                require(all(c['default_summary_exact'] for c in checks),'Default new-API/global summary changed')
            record['status']='original90_finite4_both_FP_own_replay_and_component_invariants_complete'
    except BaseException as error:
        record.update(status='failure_retained',error=repr(error))
        if hasattr(error,'stderr'):record['failure_stderr']=str(error.stderr)
        raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,old_core)
        record.update(owned_workspace_removed=workspace is not None and not workspace.exists(),elapsed_wall_seconds_not_CPU_measurement=time.monotonic()-started);write_json(out/'result.json',record)
    print(json.dumps(dict(status=record['status'],owned_workspace_removed=record['owned_workspace_removed'])))

def main():
    require(sys.flags.isolated and sys.dont_write_bytecode,'Use isolated -I -B interpreter')
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    p=sub.add_parser('prepare');p.add_argument('--provider-header',type=Path,required=True);p.add_argument('--provider-sha',required=True)
    p.add_argument('--provider-receipt',type=Path,required=True);p.add_argument('--consumer-source',type=Path,required=True);p.add_argument('--consumer-plan',type=Path,required=True)
    p.add_argument('--consumer-tracker-sha',required=True);p.add_argument('--consumer-engine-sha',required=True)
    p.add_argument('--scalar-unit-source',type=Path,required=True);p.add_argument('--scalar-unit-plan',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('execute');p.add_argument('--plan',type=Path,required=True);p.add_argument('--reviewed-plan-sha',required=True);p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();(prepare if args.phase=='prepare' else execute)(args)

if __name__=='__main__':main()
