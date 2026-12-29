"""Root-authorized matched nonregression; original strict oracle failures retained."""
from pathlib import Path
import copy
import difflib
import importlib.util
import json
import resource
import shutil
import sys
import time

from dsp_lab.provenance import write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
spec=importlib.util.spec_from_file_location('voxshift_shortgap46_prior_execution',HERE/'run_unit46.py')
prior=importlib.util.module_from_spec(spec);sys.modules[spec.name]=prior;spec.loader.exec_module(prior)
old=prior.old


def main():
    tools=old.tools();plan_id,plan=old.read_bound(HERE/'PROSPECTIVE_PLAN.json')
    old.require(plan_id['sha256']=='395ff2df6a5303ca6add6e1ab2f15657f3e9f00ef7465829521876f256c412c0','Reviewed source plan required')
    base_id,base=old.read_bound(old.OWN/'first-selector-trace-plan01/plan.json');installed=base['roles'][0]
    old.require(base_id['sha256']=='dda401beb794c156b4609d7e400f9111c81e95b751207ba3c7868212519b9842' and
                len(installed['flags'])==32 and old.identity(installed['compiler']['path'])==installed['compiler'],
                'Exact installed flags/source/compiler binding required')
    for source in plan['source'].values():
        for value in source.values():
            actual=old.identity(value['path']);old.require({k:actual[k] for k in value}==value,'Source changed')
    unit_id=old.identity(plan['unit']['path']);old.require(unit_id['sha256']==plan['unit']['sha256'],'Exact unit source required')
    original_path=REPO/'tests/realtime_voicing_release_probe.cpp';original=original_path.read_text()
    before='        dsp_lab::runtime::RollingYin loss;dsp_lab::runtime::RollingYinConfig config;'
    after='        decltype(e->pitchTracker_) loss;dsp_lab::runtime::RollingYinConfig config;'
    old.require(original.count(before)==1,'Unique type-only release test adaptation required')
    adapted=original.replace(before,after,1)
    out=old.output(old.OWN/'short-gap-unit03')
    (out/'backend6-release-test-type-only.patch').write_text(''.join(difflib.unified_diff(
        original.splitlines(keepends=True),adapted.splitlines(keepends=True),
        fromfile='a/tests/realtime_voicing_release_probe.cpp',tofile='b/tests/realtime_voicing_release_probe.cpp')))
    report=dict(schema='voxshift-short-gap46-local-unit-followup-v1',status='started',recipe=old.identity(__file__),
        source_plan=plan_id,installed_role_plan=base_id,prior_attempt=old.identity(old.OWN/'short-gap-unit02/result.json'),tools=tools,
        root_delegation='<=120s total, <=30s per process. Matched installed versus API-default0, identical type-only backend6 test adapter and both FP modes. Preserve original strict oracle FAIL, require exact scalar/outcome equality; no threshold change.',
        adapted_test_original=old.identity(original_path),adapted_test_patch=old.identity(out/'backend6-release-test-type-only.patch'),
        type_adapter='Only dsp_lab::runtime::RollingYin loss becomes decltype(e->pitchTracker_) loss. Original fixtures/assertions/config/arithmetic unchanged.',
        forced_include_context='Frozen unchanged MPC framework header in both roles for complete dependency proof; not an engine/test assertion edit.',
        builds=[],runs=[],owned_workspace_removed=False,device_action=False,timing_scored=False,audio_retained=False,
        scope='Matched nonregression only. Original strict periodic1e-12 oracle failure remains FAIL. Runtime3 float-path incompatibility is a hypothesis, not a proven cause; no sonic/CPU/SDK/ARM/device acceptance.')
    grant={'expires_unix':time.time()+120.};old_core=resource.getrlimit(resource.RLIMIT_CORE);work=None
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,old_core[1]))
        with audio_workspace() as work:
            roles={}
            for name in ('installed','api-default0'):
                role=copy.deepcopy(installed);sdk=work/name
                shutil.copytree(Path(installed['freeze'])/old.SOURCE_RELATIVE,sdk/old.SOURCE_RELATIVE)
                shutil.copytree(Path(installed['freeze'])/'framework',sdk/'framework')
                old.require(old.inventory(sdk/old.SOURCE_RELATIVE)==installed['source_inventory'] and
                            old.inventory(sdk/'framework')==installed['framework_inventory'],'Original closure changed')
                if name!='installed':
                    shutil.copyfile(plan['source']['LowLatencyVoiceEngine.h']['candidate']['path'],sdk/old.SOURCE_RELATIVE/'LowLatencyVoiceEngine.h')
                if name=='short-gap5ms':
                    shutil.copyfile(plan['source']['VoxShiftRenderer.h']['candidate']['path'],sdk/old.SOURCE_RELATIVE/'VoxShiftRenderer.h')
                role.update(id=name,freeze=str(sdk),source_inventory=old.inventory(sdk/old.SOURCE_RELATIVE));roles[name]=role
            old.require(old.inventory(installed['candidate']['identity']['include'])==installed['candidate']['headers'],'Exact64shared header closure required')
            unit=work/'short_gap46_probe.cpp';shutil.copyfile(plan['unit']['path'],unit)
            release=work/'backend6-release-type-adapted.cpp';release.write_text(adapted)
            jobs=[]
            jobs += [(role,mode,release,extra) for mode,extra in [('production',[]),('contract-off',['-ffp-contract=off'])]
                     for role in ('installed','api-default0')]
            report['roles']={name:dict(source_inventory=r['source_inventory'],framework_inventory=r['framework_inventory'],flags32=r['flags']) for name,r in roles.items()}
            report['shared_headers']=installed['candidate']['headers'];report['adapted_test_frozen']=old.identity(release)
            write_json(out/'result.json',report)
            for role_name,mode,source,extra in jobs:
                role=roles[role_name];sdk=Path(role['freeze']);role['frozen_probe']=old.identity(source)
                binary=work/(role_name+'-'+mode);dep=out/(binary.name+'.d')
                argv=[role['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*role['flags'],
                    '-DVOXSHIFT_REALTIME_TEST_ACCESS=1',*extra,'-include',str(sdk/'framework/mpc_plugin.h'),
                    '-I'+str(sdk/old.SOURCE_RELATIVE),'-I'+str(sdk/'framework'),'-I'+role['candidate']['identity']['include'],
                    '-MD','-MF',str(dep),str(source),'-o',str(binary)]
                row=dict(role=role_name,FP=mode,argv=argv,status='child_started');report['builds'].append(row);write_json(out/'result.json',report)
                child=run_case(argv,capture_output=True,text=True,timeout=old.remaining(grant,30));row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
                child.check_returncode();row.update(status='compiled',binary=old.identity(binary),dependencies=old.prove_dependencies(dep,role))
                run=dict(role=role_name,FP=mode,argv=[str(binary)],status='child_started');report['runs'].append(run);write_json(out/'result.json',report)
                child=run_case([str(binary)],capture_output=True,text=True,timeout=old.remaining(grant,30));run.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
                old.require(child.returncode in (0,1),'Unexpected test process exit')
                result=json.loads(child.stdout)
                run.update(status='original_strict_oracle_passed' if child.returncode==0 else 'original_strict_oracle_failed',result=result)
                positive=bool(result['allocation_positive_control'] and result['natural_silence_new_note']['passed'])
                for case in result['release']:
                    positive=positive and all(case[key] for key in ('warmed_shifted','eligibility_revoked_tables_retained','elapsed_release_envelope','finite_safe_history'))
                    positive=positive and case['cpp_allocations']==0 and case['cpp_deallocations']==0 and case['first_release_correction']>1.e-4 and case['max_audio_oracle_error']<1.e-7
                run['all_other_original_positive_flags']=positive
                old.require(positive,'A positive contract beyond the retained periodic numerical failure changed')
                write_json(out/'result.json',report)
        comparisons=[];report['matched_comparisons']=comparisons
        for mode in ('production','contract-off'):
            rows=[r for r in report['runs'] if r['FP']==mode]
            old.require(len(rows)==2 and [r['role'] for r in rows]==['installed','api-default0'],'Complete matched pair required')
            exact=rows[0]['returncode']==rows[1]['returncode'] and rows[0]['stdout']==rows[1]['stdout'] and rows[0]['result']==rows[1]['result']
            comparisons.append(dict(FP=mode,all_scalar_JSON_and_outcomes_exact=exact,before_returncode=rows[0]['returncode'],after_returncode=rows[1]['returncode']))
            old.require(exact,'API-default0 changed an original scalar or outcome')
        report.update(status='matched_nonregression_complete_original_strict_oracle_failure_retained',matched_comparisons=comparisons,nonregression_exact=True,original_strict_oracle_passed=all(r['returncode']==0 for r in report['runs']))
    except BaseException as error:
        report.update(status='failure_retained',error=repr(error));raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,old_core);report['owned_workspace_removed']=work is not None and not work.exists();write_json(out/'result.json',report)


if __name__=='__main__':main()
