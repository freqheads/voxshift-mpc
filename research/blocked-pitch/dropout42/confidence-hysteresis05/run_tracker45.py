"""One bounded production-FP four-arm component matrix, same frozen68 fixtures."""
from pathlib import Path
import importlib.util
import json
import resource
import shutil
import signal
import sys
import time
from dsp_lab import cpp
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
PREV=HERE.parent/'confidence-hysteresis04'
OUT=REPO/'evidence/blocked-pitch/dropout42/confidence-tracker05-run01'
PROBE_SHA='f40aecf5dac2127edc5c261d8152b2d453bb6ac9d4df80fc478aa1e084066dcb'
PLAN_SHA='5cdee7301602da18f9182bfc82d0db749ab2c74934bf9438fb4bcbdfea2d0d7d'

def main():
    spec=importlib.util.spec_from_file_location('confidence45_retained44_adapter',PREV/'run_tracker44.py')
    prev=importlib.util.module_from_spec(spec);sys.modules[spec.name]=prev;spec.loader.exec_module(prev)
    require=prev.require
    require(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B')
    require(sha256(HERE/'confidence_release45.cpp')==PROBE_SHA and sha256(HERE/'PROSPECTIVE_PLAN.json')==PLAN_SHA,'Frozen05 source changed')
    require(sha256(prev.PROBE)==prev.PROBE_SHA and sha256(PREV/'PROSPECTIVE_PLAN.json')==prev.PLAN_SHA,'Frozen04 changed')
    binding=json.loads((PREV/'PROSPECTIVE_PLAN.json').read_text())
    for group in binding['source'].values():
        for item in group.values():require(sha256(REPO/item['path'])==item['sha256'],'Frozen04 header changed')
    require(toolchain()['source_commit']=='a78841f89c93baeea496ae19b5ce8a5354c995ee','Established tools required')
    origin=json.loads(prev.ROLE_PLAN.read_text())['roles'][0]
    require(len(origin['flags'])==32 and sha256(prev.CXX)==origin['compiler']['sha256'],'Installed flags/compiler changed')
    headers=Path(origin['candidate']['identity']['include']);bridge=prev.load_bridge();preserve=bridge.historical()
    require(preserve.inventory(headers)==origin['candidate']['headers'] and preserve.inventory(prev.ORIGINAL)==origin['source_inventory'],'Installed58/source closure changed')
    OUT.mkdir(exist_ok=False);started=time.monotonic();workspace=None
    record=dict(schema='voxshift-confidence45-component-result-v1',status='prepared',plugin_render=False,audio_generated=False,device_action=False,CPU_timing_claim=False)
    def remaining():
        seconds=180.-(time.monotonic()-started)
        if seconds<=0:raise TimeoutError('Complete180second bound expired')
        return min(120.,seconds)
    def deadline(signum,frame):raise TimeoutError('Complete180second bound expired')
    old_alarm=signal.getsignal(signal.SIGALRM);old_core=resource.getrlimit(resource.RLIMIT_CORE)
    signal.signal(signal.SIGALRM,deadline);signal.alarm(180);resource.setrlimit(resource.RLIMIT_CORE,(0,old_core[1]))
    try:
        with audio_workspace() as workspace:
            sdk=workspace/'sdk';source=sdk/'plugins/VoxShift/src';shutil.copytree(prev.ORIGINAL,source)
            for name in binding['source']['candidate']:shutil.copyfile(PREV/'candidate/src'/name,source/name)
            include=workspace/'shared58';shutil.copytree(headers,include)
            probe=workspace/'confidence_release45.cpp';oldprobe=workspace/'confidence_release44.cpp'
            shutil.copyfile(HERE/probe.name,probe);shutil.copyfile(prev.PROBE,oldprobe)
            role=bridge.Role('unchanged04-four-arm-matrix',sdk,include,prev.PIN,tuple(origin['flags']),preserve.inventory(source),preserve.inventory(include),{})
            target=workspace/'matrix45';dep=OUT/'production-matrix.d'
            argv=[str(prev.CXX),'-std=c++17','-O2','-fno-fast-math','-pthread',*origin['flags'],'-DVOXSHIFT_HYSTERESIS44_CANDIDATE=1',
                '-I'+str(source),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(target)]
            version=run_case([str(prev.CXX),'--version'],capture_output=True,text=True,timeout=remaining());version.check_returncode()
            plan=dict(schema='voxshift-confidence45-exact-execution-plan-v1',recipe_sha256=sha256(__file__),prospective_plan_sha256=PLAN_SHA,
                probe05_sha256=PROBE_SHA,probe04_sha256=prev.PROBE_SHA,policy04_sha256=prev.PLAN_SHA,
                parent_adapter_sha256=sha256(PREV/'run_tracker44.py'),role=bridge.role_record(role),
                compiler=dict(path=str(prev.CXX),sha256=sha256(prev.CXX),version=version.stdout),
                python=dict(path=sys.executable,sha256=sha256(sys.executable)),tools=toolchain(),
                cpp_module_sha256=sha256(cpp.__file__),tools_default_include_not_used=str(cpp.get_include()),
                build_argv=argv,run_argv=[str(target)],FP_mode='production',core_soft_limit=0,complete_wall_bound_seconds=180,
                case_grid=68,source_F0_used_only_for_metrics=True,source_or_grid_tuning=False,private_media_opened=False,
                retained04_reference_summary_sha256=sha256(REPO/'evidence/blocked-pitch/dropout42/confidence-tracker04-run01/production-release85-summary.json'))
            write_json(OUT/'execution-plan.json',plan);shutil.copyfile(__file__,OUT/Path(__file__).name)
            record['execution_plan_sha256']=sha256(OUT/'execution-plan.json');write_json(OUT/'result.json',record)
            built=run_case(argv,capture_output=True,text=True,timeout=remaining())
            record.update(build_returncode=built.returncode,build_stdout=built.stdout,build_stderr=built.stderr);write_json(OUT/'result.json',record);built.check_returncode()
            record['binary_sha256']=sha256(target)
            record['dependencies']=bridge.prove_dependencies(dep,role,extra_sources={probe:PROBE_SHA,oldprobe:prev.PROBE_SHA})
            actual=record['dependencies']['actual_dependencies'];require('dsp_lab/runtime_blocked_yin.hpp' in actual['shared'] and len(actual['extra'])==2,'Backend6/frozen04 probe dependency missing')
            ran=run_case([str(target)],capture_output=True,text=True,timeout=remaining())
            record.update(run_returncode=ran.returncode,run_stderr=ran.stderr,stdout_sha256=__import__('hashlib').sha256(ran.stdout.encode()).hexdigest())
            (OUT/'stdout.txt').write_text(ran.stdout);write_json(OUT/'result.json',record);ran.check_returncode()
            summary=json.loads(ran.stdout);require(summary['case_count']==68 and len(summary['cases'])==68,'Fixed68 grid incomplete')
            require(all(c['mismatches']==0 for c in summary['cases']),'Actual raw/entry/curve invariant failed')
            write_json(OUT/'summary.json',summary)
            old=json.loads((REPO/'evidence/blocked-pitch/dropout42/confidence-tracker04-run01/production-release85-summary.json').read_text())
            comparisons=[]
            for a,b in zip(old['cases'],summary['cases']):
                require(tuple(a[k] for k in ['id','rate','phase_cycles','noise_peak','frames'])==tuple(b[k] for k in ['id','rate','phase_cycles','noise_peak','frames']),'04/05 fixed case identity differs')
                comparisons.append(dict(id=a['id'],rate=a['rate'],phase_cycles=a['phase_cycles'],
                    global_unset_legacy_summary_exact=a['default']==b['arms']['global-unset']['legacy04_counts'],
                    global_release_legacy_summary_exact=a['release85']==b['arms']['global-release85']['legacy04_counts']))
            write_json(OUT/'retained04-summary-comparison.json',comparisons)
            require(all(c['global_unset_legacy_summary_exact'] and c['global_release_legacy_summary_exact'] for c in comparisons),'Global legacy counters differ from04; retain context difference')
            require(sha256(OUT/'execution-plan.json')==record['execution_plan_sha256'],'Frozen execution plan changed')
            target.unlink();record.update(status='same68_four_selector_release_arms_completed_production_FP',owned_binary_removed=not target.exists(),retained04_global_summary_counters_exact=True)
    except BaseException as error:
        record.update(status='failure_retained',error_type=type(error).__name__,error=str(error))
        if hasattr(error,'stderr'):record['failure_stderr']=str(error.stderr)
        raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,old_core)
        record.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=workspace is not None and not workspace.exists())
        write_json(OUT/'result.json',record)
    print(json.dumps(dict(status=record['status'],elapsed_seconds=record['elapsed_seconds'],owned_workspace_removed=record['owned_workspace_removed'])))

if __name__=='__main__':main()
