"""Root-delegated bounded state/default-release checks; no audio/device timing."""
from pathlib import Path
import copy
import importlib.util
import json
import resource
import shutil
import sys
import time

from dsp_lab.provenance import ArtifactSnapshot,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
OLD=HERE.parent/'diagnostic42.py'
with ArtifactSnapshot() as snapshot:
    if snapshot.sha256(OLD)!='6a5432ea100e624cc30006b0bad6a65a01d1090204533d96129f33e405058c6b':
        raise ValueError('Unchanged diagnostic helper required')
spec=importlib.util.spec_from_file_location('voxshift_short_gap46_unit_helpers',OLD)
old=importlib.util.module_from_spec(spec);sys.modules[spec.name]=old;spec.loader.exec_module(old)


def main():
    tools=old.tools();plan_id,plan=old.read_bound(HERE/'PROSPECTIVE_PLAN.json')
    old.require(plan_id['sha256']=='395ff2df6a5303ca6add6e1ab2f15657f3e9f00ef7465829521876f256c412c0',
                'Exact root-reviewed source plan required')
    base_id,base=old.read_bound(old.OWN/'first-selector-trace-plan01/plan.json')
    old.require(base_id['sha256']=='dda401beb794c156b4609d7e400f9111c81e95b751207ba3c7868212519b9842',
                'Exact installed32flag role required')
    role=copy.deepcopy(base['roles'][0])
    old.require(len(role['flags'])==32 and role['candidate']['identity']['toolchain']['source_commit']==old.PIN,
                'Installed32flags and immutable58shared headers required')
    old.require(old.identity(role['compiler']['path'])==role['compiler'],'Exact installed-role compiler required')
    for source in plan['source'].values():
        for value in source.values():
            actual=old.identity(value['path'])
            old.require({key:actual[key] for key in value}==value,'Reviewed source changed')
    actual=old.identity(plan['unit']['path'])
    old.require({key:actual[key] for key in plan['unit']}==plan['unit'],'Reviewed tiny probe changed')
    out=old.output(old.OWN/'short-gap-unit01')
    original_core=resource.getrlimit(resource.RLIMIT_CORE)
    grant={'expires_unix':time.time()+120.}
    report=dict(schema='voxshift-short-gap46-local-unit-result-v1',status='started',recipe=old.identity(__file__),
        root_delegation='Bounded120s local unit under production/off FP, exact32flags/backend6/runtime3/shared58; focused old default release probe allowed.',
        source_plan=plan_id,installed_role_plan=base_id,tools=tools,flags32=role['flags'],
        compiler=role['compiler'],builds=[],runs=[],owned_workspace_removed=False,
        forced_include_context='Unchanged MPC framework header included for consistent dependency proof; original test CPP bytes unchanged.',
        scope='Tiny current-guidance state controls plus unmodified default0 release probe. Guidance forces Hz; no natural smoother trajectory/audio quality/CPU/SDK/ARM/device acceptance.',
        device_action=False,timing_scored=False,audio_retained=False,old_test_source_edited=False)
    work=None
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,original_core[1]))
        with audio_workspace() as work:
            sdk=work/'sdk'
            shutil.copytree(Path(role['freeze'])/old.SOURCE_RELATIVE,sdk/old.SOURCE_RELATIVE)
            shutil.copytree(Path(role['freeze'])/'framework',sdk/'framework')
            old.require(old.inventory(sdk/old.SOURCE_RELATIVE)==role['source_inventory'] and
                        old.inventory(sdk/'framework')==role['framework_inventory'] and
                        old.inventory(role['candidate']['identity']['include'])==role['candidate']['headers'],
                        'Complete installed source/support/shared closure changed')
            for name,value in plan['source'].items():
                shutil.copyfile(value['candidate']['path'],sdk/old.SOURCE_RELATIVE/name)
            role['freeze']=str(sdk);role['source_inventory']=old.inventory(sdk/old.SOURCE_RELATIVE)
            probes=[('short-gap-state',Path(plan['unit']['path'])),
                    ('ordinary-default-release',REPO/'tests/realtime_voicing_release_probe.cpp')]
            frozen=[]
            for name,path in probes:
                target=work/(name+'.cpp');shutil.copyfile(path,target)
                frozen.append((name,target,old.identity(path),old.identity(target)))
            report['source_inventory']=role['source_inventory'];report['framework_inventory']=role['framework_inventory']
            report['shared_headers']=role['candidate']['headers'];report['probes']=[dict(id=n,original=a,frozen=b) for n,_,a,b in frozen]
            write_json(out/'result.json',report)
            for mode,extra in [('production',[]),('contract-off',['-ffp-contract=off'])]:
                for name,source,original,frozen_id in frozen:
                    role['frozen_probe']=frozen_id
                    binary=work/(name+'-'+mode);dep=out/(binary.name+'.d')
                    argv=[role['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*role['flags'],
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1',*extra,
                        '-include',str(sdk/'framework/mpc_plugin.h'),
                        '-I'+str(sdk/old.SOURCE_RELATIVE),'-I'+str(sdk/'framework'),
                        '-I'+role['candidate']['identity']['include'],'-MD','-MF',str(dep),str(source),'-o',str(binary)]
                    row=dict(id=name,FP=mode,argv=argv,status='child_started');report['builds'].append(row)
                    write_json(out/'result.json',report)
                    child=run_case(argv,capture_output=True,text=True,timeout=old.remaining(grant,30))
                    row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
                    child.check_returncode();row.update(status='compiled',binary=old.identity(binary),dependencies=old.prove_dependencies(dep,role))
                    run=dict(id=name,FP=mode,argv=[str(binary)],status='child_started');report['runs'].append(run)
                    write_json(out/'result.json',report)
                    child=run_case([str(binary)],capture_output=True,text=True,timeout=old.remaining(grant,30))
                    run.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
                    child.check_returncode();result=json.loads(child.stdout);run.update(status='passed',result=result)
                    if name=='short-gap-state':old.require(result['passed'] is True,'State controls failed')
                    else:
                        old.require(result['allocation_positive_control'] and all(r['passed'] for r in result['release']) and
                                    result['natural_silence_new_note']['passed'], 'Ordinary default0 release/reentry contract failed')
                    write_json(out/'result.json',report)
        report['status']='four_native_state_and_default_release_runs_passed'
    except BaseException as error:
        report.update(status='failure_retained',error=repr(error));raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,original_core)
        report['owned_workspace_removed']=work is not None and not work.exists()
        write_json(out/'result.json',report)


if __name__=='__main__':main()
