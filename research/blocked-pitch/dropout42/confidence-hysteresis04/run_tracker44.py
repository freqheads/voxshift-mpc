"""Frozen04 tracker-only adapter: four serial local programs, no audio/device."""
from pathlib import Path
import importlib.util
import json
import resource
import shutil
import signal
import sys
import time

from dsp_lab import cpp
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

REPO=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
OUT=REPO/'evidence/blocked-pitch/dropout42/confidence-tracker04-run01'
ROLE_PLAN=REPO/'evidence/blocked-pitch/dropout42/first-selector-trace-plan01/plan.json'
ORIGINAL=HERE.parent/'confidence-hysteresis03/original/src'
BRIDGE=REPO/'research/blocked-pitch/worker41/heap_bridge41.py'
PIN='58b0d3df78611089b80d910fad3a3295360c69d2'
CXX=Path('/private/tmp/dsp-lab-magnitude25-tools/c++')
PROBE=HERE/'confidence_release44.cpp'
PROBE_SHA='3a018103c9226ec3074070e7cb8ed68ab2a5865de0f794ecdab53ab96c828695'
PLAN_SHA='3126c86c2df950f6d0adad290ffd973fa228b9dd00bf67cd65b9841e6f92191b'
PATCH_SHA='d68acf93a2c27f361e7f40f8fa1cbf6063afc1d390af2ee510f1ef7cb86f2e1b'

def require(ok,message):
    if not ok: raise ValueError(message)

def load_bridge():
    spec=importlib.util.spec_from_file_location('confidence44_exact_bridge',BRIDGE)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    return module

def main():
    require(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B')
    require(sha256(PROBE)==PROBE_SHA and sha256(HERE/'PROSPECTIVE_PLAN.json')==PLAN_SHA and
        sha256(HERE/'current-curve-release85.patch')==PATCH_SHA,'Frozen04 source/plan changed')
    binding=json.loads((HERE/'PROSPECTIVE_PLAN.json').read_text())
    for group in binding['source'].values():
        for item in group.values(): require(sha256(REPO/item['path'])==item['sha256'],'Frozen header changed')
    origin=json.loads(ROLE_PLAN.read_text())['roles'][0]
    require(origin['id']=='near-global' and len(origin['flags'])==32,'Installed32flag role required')
    require(sha256(CXX)==origin['compiler']['sha256'],'Qualified compiler wrapper changed')
    require(toolchain()['source_commit']=='a78841f89c93baeea496ae19b5ce8a5354c995ee','Use established NumPy-equipped tools package')
    headers=Path(origin['candidate']['identity']['include'])
    require(origin['candidate']['identity']['toolchain']['source_commit']==PIN,'Explicit published58 runtime identity required')
    bridge=load_bridge();preserve=bridge.historical()
    require(preserve.inventory(headers)==origin['candidate']['headers'],'Full64 shared header closure differs')
    require(preserve.inventory(ORIGINAL)==origin['source_inventory'],'Original16 installed source differs')
    OUT.mkdir(exist_ok=False)
    started=time.monotonic();workspace=None;record=dict(schema='voxshift-confidence44-tracker-result-v1',
        status='prepared',modes={},plugin_render=False,audio_generated=False,device_action=False,
        timing_scored=False,production_edited=False)
    def remaining():
        seconds=240.-(time.monotonic()-started)
        if seconds<=0: raise TimeoutError('Complete240second bound expired')
        return min(90.,seconds)
    def deadline(signum,frame): raise TimeoutError('Complete240second bound expired')
    old_alarm=signal.getsignal(signal.SIGALRM);signal.signal(signal.SIGALRM,deadline);signal.alarm(240)
    old_core=resource.getrlimit(resource.RLIMIT_CORE)
    resource.setrlimit(resource.RLIMIT_CORE,(0,old_core[1]))
    try:
        with audio_workspace() as workspace:
            selected=workspace/'shared58';shutil.copytree(headers,selected)
            probe=workspace/PROBE.name;shutil.copyfile(PROBE,probe)
            roles={}
            for name in ['original','release85']:
                sdk=workspace/name;source=sdk/'plugins/VoxShift/src';shutil.copytree(ORIGINAL,source)
                if name=='release85':
                    for filename in binding['source']['candidate']:
                        shutil.copyfile(HERE/'candidate/src'/filename,source/filename)
                roles[name]=bridge.Role(name,sdk,selected,PIN,tuple(origin['flags']),preserve.inventory(source),
                    preserve.inventory(selected),{})
            version=run_case([str(CXX),'--version'],capture_output=True,text=True,timeout=remaining())
            version.check_returncode()
            base=['-std=c++17','-O2','-fno-fast-math','-pthread',*origin['flags']]
            recipe=dict(schema='voxshift-confidence44-exact-execution-plan-v1',recipe_sha256=sha256(__file__),
                frozen_policy_sha256=PLAN_SHA,patch_sha256=PATCH_SHA,probe_sha256=PROBE_SHA,
                source_role_plan=dict(path=str(ROLE_PLAN),sha256=sha256(ROLE_PLAN)),
                bridge=dict(path=str(BRIDGE),sha256=sha256(BRIDGE)),
                compiler=dict(path=str(CXX),sha256=sha256(CXX),version=version.stdout),
                python=dict(path=sys.executable,sha256=sha256(sys.executable)),tools=toolchain(),
                cpp_module=dict(path=cpp.__file__,sha256=sha256(cpp.__file__)),
                workspace_api='DSP Lab audio_workspace/run_case/cpp; established a788 tools, explicitly bound published58 compiled headers',
                tools_default_cpp_include_not_used=str(cpp.get_include()),selected_compiled_header_pin=PIN,
                environment_preflight_failure='confidence-tracker04-preflight01; no build/run happened there',
                roles={name:bridge.role_record(role) for name,role in roles.items()},
                base_argv_flags=base,FP_modes={'production':[],'off':['-ffp-contract=off']},
                program_modes={'original':0,'release85':1},case_count_per_program=68,
                runs_per_FP=2,complete_wall_bound_seconds=240,per_process_timeout_seconds=90,
                core_soft_limit=0,old_core_limit=list(old_core),serial=True,
                scope='Tracker only; original vs patched DEFAULT summary counters, not full accepted-stream equality; within patched direct raw/curve/entry bit proof',
                no_grid_extension=True,no_private_recordings=True,no_plugin_render=True,no_audio_generated=True,
                cleanup='All copied source/header trees, binaries and process working directories owned by audio_workspace finally cleanup')
            write_json(OUT/'execution-plan.json',recipe)
            shutil.copyfile(__file__,OUT/Path(__file__).name)
            record['execution_plan_sha256']=sha256(OUT/'execution-plan.json')
            write_json(OUT/'result.json',record)
            for mode,extra in recipe['FP_modes'].items():
                record['modes'][mode]={'programs':{}}
                for name,macro in recipe['program_modes'].items():
                    role=roles[name];target=workspace/(mode+'-'+name);dep=OUT/(mode+'-'+name+'.d')
                    argv=[str(CXX),*base,*extra,'-DVOXSHIFT_HYSTERESIS44_CANDIDATE='+str(macro),
                        '-I'+str(role.sdk/'plugins/VoxShift/src'),'-I'+str(selected),
                        '-MD','-MF',str(dep),str(probe),'-o',str(target)]
                    row=dict(build_argv=argv,run_argv=[str(target)],macro=macro)
                    record['modes'][mode]['programs'][name]=row
                    write_json(OUT/'result.json',record)
                    built=run_case(argv,capture_output=True,text=True,timeout=remaining())
                    row.update(build_returncode=built.returncode,build_stdout=built.stdout,build_stderr=built.stderr)
                    write_json(OUT/'result.json',record);built.check_returncode()
                    row['binary_sha256']=sha256(target)
                    row['dependencies']=bridge.prove_dependencies(dep,role,extra_sources={probe:PROBE_SHA})
                    actual=row['dependencies']['actual_dependencies']
                    require('AdaptiveVoiceTracker.h' in actual['source'] and 'LowLatencyVoiceEngine.h' in actual['source'] and
                        'dsp_lab/runtime_blocked_yin.hpp' in actual['shared'],'Required consumer/backend6 dependency absent')
                    ran=run_case([str(target)],capture_output=True,text=True,timeout=remaining())
                    row.update(run_returncode=ran.returncode,run_stderr=ran.stderr,stdout_sha256=__import__('hashlib').sha256(ran.stdout.encode()).hexdigest())
                    (OUT/(mode+'-'+name+'-stdout.txt')).write_text(ran.stdout)
                    write_json(OUT/'result.json',record);ran.check_returncode()
                    summary=json.loads(ran.stdout);require(summary['case_count']==68 and len(summary['cases'])==68,'Fixed68 grid incomplete')
                    require(summary['release85_armed']==macro,'Wrong probe macro')
                    require(all(c['mismatches']==0 for c in summary['cases']),'Raw/curve/entry invariant failed')
                    write_json(OUT/(mode+'-'+name+'-summary.json'),summary)
                    row['summary_file']=mode+'-'+name+'-summary.json';row['summary_sha256']=sha256(OUT/row['summary_file'])
                    target.unlink();row['owned_binary_removed']=not target.exists()
                    write_json(OUT/'result.json',record)
                a=json.loads((OUT/(mode+'-original-summary.json')).read_text())
                b=json.loads((OUT/(mode+'-release85-summary.json')).read_text())
                comparisons=[]
                for x,y in zip(a['cases'],b['cases']):
                    require(tuple(x[k] for k in ['id','rate','phase_cycles','noise_peak','frames'])==tuple(y[k] for k in ['id','rate','phase_cycles','noise_peak','frames']),'Case identity differs')
                    comparisons.append(dict(id=x['id'],rate=x['rate'],phase_cycles=x['phase_cycles'],default_summary_exact=x['default']==y['default']))
                write_json(OUT/(mode+'-crossprogram-default-comparison.json'),comparisons)
                require(all(c['default_summary_exact'] for c in comparisons),'Crossprogram default counters differ')
                record['modes'][mode]['default_summary_counters_exact']=True
                write_json(OUT/'result.json',record)
            require(sha256(OUT/'execution-plan.json')==record['execution_plan_sha256'],'Frozen execution plan changed')
            require(preserve.inventory(headers)==origin['candidate']['headers'] and
                preserve.inventory(ORIGINAL)==origin['source_inventory'],'Protected origins changed')
            record['status']='all68cases_original_and_release85_completed_both_FP'
    except BaseException as error:
        record.update(status='failure_retained',error_type=type(error).__name__,error=str(error))
        if hasattr(error,'stderr'):record['failure_stderr']=str(error.stderr)
        raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm)
        resource.setrlimit(resource.RLIMIT_CORE,old_core)
        record.update(elapsed_seconds=time.monotonic()-started,
            owned_workspace_removed=workspace is not None and not workspace.exists())
        write_json(OUT/'result.json',record)
    print(json.dumps(dict(status=record['status'],elapsed_seconds=record['elapsed_seconds'],owned_workspace_removed=record['owned_workspace_removed'])))

if __name__=='__main__':main()
