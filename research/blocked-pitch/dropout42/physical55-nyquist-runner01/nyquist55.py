"""Source-prepared direct target-builder Nyquist controls; root reviews first.

This thin consumer adapter reuses frozen physical54 dependency/build composition
and DSP Lab process/workspace/provenance APIs. No audio input/output is read or
written. Native coefficient tests are distinct from callback/host qualification.
"""
from pathlib import Path
import argparse,copy,importlib.util,json,resource,shutil,sys
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent;DROP=HERE.parent;REPO=DROP.parents[2]
OWN=REPO/'evidence/blocked-pitch/dropout42';SOURCE=Path('plugins/VoxShift/src')
CONTROL=DROP/'physical55-control-runner01/control55.py'
P55=DROP/'physical-phase55-consumer01/source-plan.json'
P55_SHA='38d242de4287d5e671cb4b33877045e3438c3f0231ac8e82f30daa5165482879'
CPP=HERE/'nyquist55.cpp'
POLICIES=(dict(id='production',flags=[]),dict(id='contraction-off',flags=['-ffp-contract=off']))
ROLES=(dict(id='integrated55-off',enabled=0),dict(id='integrated55-on',enabled=1))
ERROR_LIMIT=1.e-6


def need(ok,message):
    if not ok:raise ValueError(message)


def identity(path):
    p=Path(path);return dict(path=str(p.absolute()),sha256=sha256(p),bytes=p.stat().st_size)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m


def bindings():
    need(sha256(P55)==P55_SHA,'Frozen55 source plan changed')
    control=load(CONTROL,'nyquist55_existing_consumer_composition')
    pilot,parts,d55,p54,r54,observer=control.bindings()
    return control,parts,d55,p54


def prepare(args):
    control,parts,d55,p54=bindings()
    out=args.output.absolute();need(out.is_relative_to(OWN) and not out.exists(),'Fresh Nyquist55 plan child required');out.mkdir(parents=True)
    inventory=copy.deepcopy(p54['candidate_source_inventory']);inventory['LowLatencyVoiceEngine.h']={k:d55['engine'][k] for k in ('sha256','bytes')}
    inventory.pop('PhysicalPhaseBirth54.h');inventory['PhysicalPhaseBirth55.h']={k:d55['policy'][k] for k in ('sha256','bytes')}
    plan=dict(schema='voxshift-direct-nyquist55-plan-v1',status='source_prepared_not_compiled_or_run',recipe=identity(__file__),
        control_adapter=identity(CONTROL),source55_plan=identity(P55),cpp=identity(CPP),tools=toolchain(),
        compiler=p54['compiler'],compiler_system_include=p54['compiler_system_include'],flags=p54['flags'],
        base_project=p54['base_project'],source_inventory=inventory,include=p54['include'],header_inventory=p54['header_inventory'],
        shared_header_origin=p54['shared_header_origin'],supplemental_shared_header=p54['supplemental_shared_header'],
        candidate_header=d55['engine'],candidate_policy=d55['policy'],policies=list(POLICIES),roles=list(ROLES),
        controls=dict(builders=['ordinary-fixed2048','packed-adaptive'],cases_per_binary=32,public_cases_per_binary=24,
            public_rates=[44100,48000,96000],public_pitch_ratios=[.5,2.],public_formant_ratios=[.5,2.],
            internal=[dict(id='captured220_live110_pitchup',rate=44100,source_hz=220,live_hz=110,P=2,F=1),
                dict(id='captured220_live880_pitchdown',rate=44100,source_hz=220,live_hz=880,P=.5,F=1),
                dict(id='exact_nyquist220p5_h50',rate=44100,source_hz=220.5,live_hz=110,P=2,F=1),
                dict(id='clamped_output3600_h1_h2',rate=8000,source_hz=1000,live_hz=65,P=8,F=1)],
            probe_harmonics=[1,2,3,49,50,51,100],channels=2,source_coefficient_magnitude=.1,
            source_phase_radians='.17*h+.23*channel',source_support='actual source Nyquist and selected table source maximum',
            envelope='Finite flat R4: coefficient mapping is identity so aliases are isolated; not natural-envelope fidelity'),
        gates=dict(absolute_unfitted_common_coefficient_error_limit=ERROR_LIMIT,
            active='Every32case current captured/clamped law passes, <=64 cache exact, materialized Float32 table FFT within fixed limit, full-order metadata exact',
            disabled='Every32case follows the original liveHz cutoff within the same fixed coefficient bound and full-order metadata; all8 internal cases must differ from captured/clamped law',
            both='Builder accepted, complete source coefficients byte-exact, target finite. No fitted amplitude/phase/delay or normalization',
            scope='Direct actual target methods with authored internal generation data, not host/control readback or full audio processing'),
        bounds=dict(outer_seconds=180,explicit_child_seconds=30,serial=True,core_soft_limit=0),
        no_audio_or_device=True,no_callback_CPU_quality_default_or_production_claim=True)
    write_json(out/'plan.json',plan);shutil.copyfile(__file__,out/'nyquist55.used.py');shutil.copyfile(CPP,out/'nyquist55.used.cpp')
    print(json.dumps(identity(out/'plan.json')))


def preflight(path):
    control,parts,d55,p54=bindings();plan=json.loads(Path(path).read_text())
    need(plan['schema']=='voxshift-direct-nyquist55-plan-v1' and plan['recipe']==identity(__file__)
         and plan['control_adapter']==identity(CONTROL) and plan['source55_plan']==identity(P55) and plan['cpp']==identity(CPP)
         and plan['policies']==list(POLICIES) and plan['roles']==list(ROLES) and plan['flags']==p54['flags']
         and plan['gates']['absolute_unfitted_common_coefficient_error_limit']==ERROR_LIMIT,'Reviewed Nyquist55 plan changed')
    for key in ('compiler','candidate_header','candidate_policy','supplemental_shared_header'):
        need(identity(plan[key]['path'])==plan[key],'Frozen Nyquist55 source changed: '+key)
    return plan,(control,parts,d55,p54)


def score(rows,enabled):
    need(len(rows)==32 and sum(row['accepted_public_extremes'] for row in rows)==24,'Complete32case cohort required')
    keys=[(x['id'],x['builder'],x['rate'],x['source_hz'],x['live_hz'],x['P'],x['F']) for x in rows]
    need(len(set(keys))==32,'Duplicate or missing authored case')
    for row in rows:
        need(row['integrated55_compile_enabled']==enabled and row['builder_accepted'] and row['source_coefficients_byte_exact'] and row['target_finite'],'Target safety/source guard failed')
        need(len(row['bins'])==14,'All seven bins/both channels required')
        legacy_max=0
        for item in row['bins']:
            need(item['absolute_unfitted_error']>=0.,'Invalid coefficient error')
            value=complex(*item['materialized']);source=complex(*item['input'])
            if item['legacy_live_allowed']:legacy_max=max(legacy_max,item['h'])
            expected=source if item['legacy_live_allowed'] else 0j
            item['legacy_unfitted_error']=abs(value-expected)
        if enabled:
            need(row['captured_clamped_law_passed'] and all(x['passed'] and x['absolute_unfitted_error']<=ERROR_LIMIT for x in row['bins']),'Captured/clamped Nyquist control failed')
        else:
            need(all(x['legacy_unfitted_error']<=ERROR_LIMIT for x in row['bins']) and row['full_maximum_significant_order']==legacy_max,'Disabled role no longer follows original liveHz law')
            if not row['accepted_public_extremes']:need(not row['captured_clamped_law_passed'],'Internal null control failed to expose original mismatch')
    return dict(cases=len(rows),public_cases=24,internal_cases=8,all_source_byte_exact=True,all_targets_finite=True,
        captured_clamped_pass_count=sum(x['captured_clamped_law_passed'] for x in rows),
        max_unfitted_captured_error=max(x['absolute_unfitted_error'] for row in rows for x in row['bins']),
        max_unfitted_legacy_error=max(x['legacy_unfitted_error'] for row in rows for x in row['bins']))


def execute(args):
    plan,allparts=preflight(args.plan);control,parts,d55,p54=allparts
    _,cap,n,b,bridge,old,columns,protected,gen,sourceinv,tools,physical,pcm=parts
    need(sha256(args.plan)==args.reviewed_plan_sha,'Root must review exact Nyquist55 plan')
    out=args.output.absolute();need(out.is_relative_to(OWN) and not out.exists(),'Fresh Nyquist55 result child required');out.mkdir(parents=True)
    report=dict(schema='voxshift-direct-nyquist55-result-v1',status='started',plan=identity(args.plan),builds=[],captures=[],
        interpretation_blocked=True,no_audio_or_device=True,timing_scored=False,quality_promotion=False)
    core=resource.getrlimit(resource.RLIMIT_CORE);work=None
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(plan['include'],include)
            shutil.copyfile(plan['supplemental_shared_header']['path'],include/'dsp_lab/runtime_harmonic_phase_alignment.hpp')
            sdk=work/'physical55';shutil.copytree(plan['base_project']['sdk'],sdk)
            shutil.copyfile(plan['candidate_header']['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h')
            shutil.copyfile(plan['candidate_policy']['path'],sdk/SOURCE/'PhysicalPhaseBirth55.h')
            need(b.inventory(include)==plan['header_inventory'] and b.inventory(sdk/SOURCE)==plan['source_inventory']
                 and all(b.inventory(sdk/p)==v for p,v in plan['base_project']['support_inventory'].items()),'Actual source/shared/support closure differs')
            probe=work/'nyquist55.cpp';shutil.copyfile(CPP,probe)
            for policy in POLICIES:
                for spec in ROLES:
                    name=policy['id']+'-'+spec['id'];binary=work/name;dep=out/(name+'.d')
                    role=bridge.Role(name,sdk,include,plan['shared_header_origin'],tuple(plan['flags']),plan['source_inventory'],plan['header_inventory'],plan['base_project']['support_inventory'])
                    argv=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*policy['flags'],*plan['flags'],
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_TEST_APPLIED_PITCH48=1','-DVOXSHIFT_TEST_CAPTURE_REPRESENTATION50=1','-DVOXSHIFT_TEST_SOURCE_CLOCK51=1',
                        '-DVOXSHIFT_OBSERVE_PHYSICAL_PHASE54=1','-DVOXSHIFT_TEST_PHYSICAL_PHASE54=1','-DVOXSHIFT_OBSERVE_INTEGRATED_PHASE55=1','-DVOXSHIFT_TEST_INTEGRATED_PHASE55='+str(spec['enabled']),
                        '-DVOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54=0','-DVOXSHIFT_TEST_FRESH_ENTRY52=0','-DVOXSHIFT_TEST_RELEASED_ENTRY53=0','-DVOXSHIFT_DROPOUT42_TRACE=0',
                        '-isystem',plan['compiler_system_include'],'-I'+str(sdk/SOURCE),'-I'+str(sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row=dict(id=name,argv=argv,status='compile_started');report['builds'].append(row);write_json(out/'result.json',report)
                    child=run_case(argv,capture_output=True,text=True,timeout=30);row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);child.check_returncode()
                    row.update(status='compiled',binary=identity(binary),dependencies=bridge.prove_dependencies(dep,role,extra_sources={probe:sha256(probe)}))
                    capture=dict(id=name,argv=[str(binary)],status='started');report['captures'].append(capture);write_json(out/'result.json',report)
                    child=run_case([str(binary)],capture_output=True,text=True,timeout=30)
                    capture.update(returncode=child.returncode,stderr=child.stderr,raw_stdout=child.stdout);write_json(out/'result.json',report);child.check_returncode()
                    rows=[json.loads(line) for line in child.stdout.splitlines() if line.strip()]
                    capture['rows']=rows;capture['summary']=score(rows,spec['enabled']);capture['status']='target_controls_complete';capture.pop('raw_stdout');write_json(out/'result.json',report)
                    binary.unlink()
            need(preflight(args.plan)[0]==plan,'Nyquist55 source/plan changed before completion')
            report.update(status='both_target_builders_nyquist_controls_complete',interpretation_blocked=False)
    except BaseException as error:
        report.update(status='failure_retained_interpretation_blocked',error_type=type(error).__name__,error=str(error));raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,core);report['owned_workspace_removed']=work is not None and not work.exists();write_json(out/'result.json',report)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    p=sub.add_parser('prepare');p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('execute');p.add_argument('--plan',type=Path,required=True);p.add_argument('--reviewed-plan-sha',required=True);p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Use-I-B without-O');(prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':main()
