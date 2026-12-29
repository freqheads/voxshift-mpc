"""Authorized pure-query controls; isolated DSP Lab patch, no consumer execution."""
from pathlib import Path
import argparse
import json
import resource
import shutil
import signal
import sys
import time

from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

REPO=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
PLAN_SHA='a5a98da393f2eea31dcdd93e8c27822b33dd789ba0866bf0f12c438064547a92'
PATCH_SHA='879022b53ad629048d9b5c39a652b793d460a570538c9896f05e8cdbcbc6d80b'
BASE_SHA='5dcc077e719241373d8c58356f84ebb1766575167afce56517bd64184b5c7e22'
TOOLS='3160e600016fb92effabd4c3dd222598dac817c8'
COMPILER=Path('/usr/bin/clang++')
SYSTEM=Path('/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1')
BASE=REPO/'evidence/blocked-pitch/dropout42/natural-chronology50-plan02/freeze/include/dsp_lab/runtime_period_hints.hpp'

def need(ok,message):
    if not ok: raise ValueError(message)

def identity(path):
    path=Path(path);return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B')
    need(sha256(HERE/'source-plan.json')==PLAN_SHA and sha256(HERE/'shared-patches/runtime_period_hints.hpp.patch')==PATCH_SHA and sha256(BASE)==BASE_SHA,'Reviewed source binding changed')
    need(toolchain()['source_commit']==TOOLS,'Frozen maintained tools required')
    output=args.output.resolve();output.mkdir(exist_ok=False);work=None;start=time.monotonic()
    core=resource.getrlimit(resource.RLIMIT_CORE);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    old_alarm=signal.getsignal(signal.SIGALRM)
    def expired(signum,frame):raise TimeoutError('Complete pure-query phase120second bound exceeded')
    signal.signal(signal.SIGALRM,expired);signal.alarm(120)
    record=dict(schema='voxshift-admission54-pure-query-result-v1',status='prepared',tools=toolchain(),python=identity(sys.executable),
        source_plan=identity(HERE/'source-plan.json'),patch=identity(HERE/'shared-patches/runtime_period_hints.hpp.patch'),baseline=identity(BASE),
        unit_source=identity(HERE/'query_units54.cpp'),runner=identity(__file__),compiler=identity(COMPILER),core_soft_limit=0,
        timeouts_seconds=dict(compile=30,execute=10,outer=120),modes={},audio_generated=False,tracker_executed=False,engine_executed=False,
        device_action=False,CPU_timing_scored=False,production_Git_or_pin_changed=False,
        scope='Pure const-query vectors only. Isolated DSP Lab source component experiment; unpublished patch is not a maintained consumer integration.',
        retained_preflight_failure='An initial metadata import used dsp_lab.runner; correct maintained API is dsp_lab.workspace. No compile or signal execution occurred there.')
    try:
        version=run_case([str(COMPILER),'--version'],capture_output=True,text=True,timeout=10);version.check_returncode()
        record['compiler']['version']=version.stdout
        with audio_workspace() as work:
            root=work/'dsp-lab-query54';header=root/'src/dsp_lab/include/dsp_lab/runtime_period_hints.hpp';header.parent.mkdir(parents=True)
            shutil.copyfile(BASE,header);old=work/'baseline/dsp_lab/runtime_period_hints.hpp';old.parent.mkdir(parents=True);shutil.copyfile(BASE,old)
            patch=['/usr/bin/patch','--batch','-p1','-d',str(root),'-i',str(HERE/'shared-patches/runtime_period_hints.hpp.patch')]
            applied=run_case(patch,capture_output=True,text=True,timeout=10)
            record['materialization']=dict(argv=patch,returncode=applied.returncode,stdout=applied.stdout,stderr=applied.stderr)
            applied.check_returncode();record['isolated_shared_header']=identity(header);record['owned_workspace']=str(work)
            probe=work/'query_units54.cpp';shutil.copyfile(HERE/'query_units54.cpp',probe)
            for mode,extra in [('production',[]),('off',['-ffp-contract=off'])]:
                binary=work/('query54-'+mode);dep=output/(mode+'.d')
                argv=[str(COMPILER),'-std=c++17','-O2','-fno-fast-math','-Wall','-Wextra',*extra,'-isystem',str(SYSTEM),'-I'+str(work),'-I'+str(header.parents[1]),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                row=dict(build_argv=argv);record['modes'][mode]=row;write_json(output/'result.json',record)
                built=run_case(argv,capture_output=True,text=True,timeout=30);row.update(build_returncode=built.returncode,build_stdout=built.stdout,build_stderr=built.stderr)
                write_json(output/'result.json',record);built.check_returncode();row['binary_sha256']=sha256(binary)
                row['dependency_file']=identity(dep);need(str(header) in dep.read_text() and str(old) in dep.read_text(),'Both actual original/patched shared headers required')
                ran=run_case([str(binary)],capture_output=True,text=True,timeout=10);row.update(run_argv=[str(binary)],run_returncode=ran.returncode,run_stderr=ran.stderr)
                (output/(mode+'-stdout.txt')).write_text(ran.stdout);write_json(output/'result.json',record);ran.check_returncode()
                summary=json.loads(ran.stdout);need(summary['case_count']==10 and len(summary['cases'])==10 and all(x['passed'] for x in summary['cases']),'Fixed pure-query controls incomplete')
                need(summary['tracker_samples']==summary['engine_samples']==0 and not summary['audio_generated'] and not summary['device_action'],'Authorized scope changed')
                write_json(output/(mode+'-summary.json'),summary);row['summary']=identity(output/(mode+'-summary.json'))
                binary.unlink();row['owned_binary_removed']=not binary.exists();write_json(output/'result.json',record)
            a=json.loads((output/'production-summary.json').read_text());b=json.loads((output/'off-summary.json').read_text())
            record['FP_summary_exact']=a==b
            need(sha256(BASE)==BASE_SHA and sha256(HERE/'source-plan.json')==PLAN_SHA,'Frozen sources changed during phase')
            record['status']='all10_pure_query_controls_passed_both_FP'
    except BaseException as error:
        record.update(status='failure_retained',error=repr(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        record.update(owned_workspace_removed=work is not None and not work.exists(),elapsed_wall_seconds_not_CPU_measurement=time.monotonic()-start)
        write_json(output/'result.json',record)
    need(record['owned_workspace_removed'],'Owned workspace cleanup incomplete')
    print(json.dumps(dict(status=record['status'],cleanup_verified=True,result=str(output/'result.json'))))

if __name__=='__main__':main()
