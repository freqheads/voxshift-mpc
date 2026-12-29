"""Thin actual-engine regression adapter; execute only after root plan review."""
from pathlib import Path
import argparse
import json
import resource
import shutil
import signal
import sys
import time

from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
LIVE=REPO/'plugins/VoxShift/src'
PIN='3160e600016fb92effabd4c3dd222598dac817c8'
OLD_ENGINE='ac695370085c10a9fbe198e8167992d04551e21467b29bb351375c23d795ebfa'
NEW_ENGINE='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'
FLAGS_PLAN=REPO/'evidence/blocked-pitch/dropout42/natural-phase55-plan04/plan.json'
UNCHANGED={'partial-boundary','tiny-partial-boundary','valid-cycle-zero-weight','valid-cycle-full-weight','partial-tick','tiny-partial-tick','legacy-path'}
RAW={'neutral-reentry','mix0-reentry','bypass-reentry'}
FULL={'full-boundary','shifted-reentry',*RAW}

def need(ok,message):
    if not ok:raise ValueError(message)
def ident(path):
    p=Path(path);return dict(path=str(p.resolve()),sha256=sha256(p),bytes=p.stat().st_size)
def inventory(root):
    p=Path(root);return {str(x.relative_to(p)):dict(sha256=sha256(x),bytes=x.stat().st_size) for x in sorted(p.rglob('*')) if x.is_file()}

def prepare(args):
    need(not args.plan.exists(),'Fresh unit56 plan required')
    need(sha256(LIVE/'LowLatencyVoiceEngine.h')==OLD_ENGINE and sha256(HERE/'baseline/LowLatencyVoiceEngine.h')==OLD_ENGINE and sha256(HERE/'src/LowLatencyVoiceEngine.h')==NEW_ENGINE,'Reviewed current-source header bindings changed')
    need(toolchain()['source_commit']==PIN,'Frozen3160 tools required')
    include=get_include();old=json.loads(FLAGS_PLAN.read_text());flags=old['flags']
    need('-DVOXSHIFT_RESEARCH_HEAP_STAGED_SETUP=1' in flags and '-DVOXSHIFT_RESEARCH_PITCH_BACKEND=6' in flags,'Current heap/backend composition required')
    plan=dict(schema='voxshift-production-reentry56-unit-plan-v1',status='source_prepared_root_review_required_no_compile_or_run',
        recipe=ident(__file__),source_plan=ident(HERE/'source-plan.json'),probe=ident(HERE/'reentry56_probe.cpp'),
        baseline=ident(HERE/'baseline/LowLatencyVoiceEngine.h'),candidate=ident(HERE/'src/LowLatencyVoiceEngine.h'),patch=ident(HERE/'released-entry.patch'),
        tools=toolchain(),python=ident(sys.executable),compiler=ident('/usr/bin/clang++'),system_include='/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
        live_source=str(LIVE),live_header_inventory=inventory(LIVE),include=str(include),header_inventory=inventory(include),
        flags=flags,flags_origin=ident(FLAGS_PLAN),FP_modes=dict(production=[],off=['-ffp-contract=off']),rates=[44100,48000],case_count=24,
        roles=['baseline','fixed'],serial=True,core_soft_limit=0,bounds=dict(compile_seconds=30,execute_seconds=60,outer_seconds=360),
        boundary_scope='Existing compile-time friend arranges cycleValid=false with exact0/.5/1e-12 weights and cycleValid=true with0/1 after real tick warmup; actual captureCycle builds and commits real tables. P changes from.5 to2 for an observable stale/fresh target contrast. No tracker result is fabricated.',
        stream_scope='Actual sample tick:90ms220Hz harmonic input,100ms true silence,90ms330Hz. Separate neutral/Mix0/Bypass exact raw routes and nonadaptive ungated legacy-settings path. Partial-tick loss is explicitly injected after warmup, not labelled natural acquisition.',
        fixed_gate='All24 candidate cases pass; full released boundaries self-pair fresh tables and actual first reader blend equals the fresh target exactly; every positive residual and valid-cycle state retains the previous generation.',
        baseline_positive_control='Baseline must fail exactly the ten full-release state cases while passing all partial/legacy cases. Raw-route output remains exact even though baseline has the stale re-entry index defect.',
        preservation='Every current-model source/target byte artifact exact baseline/fixed; partial/tiny-partial/legacy complete output and summaries exact; neutral/Mix0/Bypass complete output exact and independently sample-equal to raw input. Shifted output difference reported, not a sonic acceptance claim.',
        no_private_recordings=True,no_device_reference_host_or_CPU_test=True,
        qualification_limit='Current70/15 source plus named predicate, two rates and two arithmetic policies. Historical53 natural80/10 evidence is not substituted. No runtime-profile0/native wrapper/ARM/concurrent-project/listening claim.',
        cleanup='DSP Lab-owned workspace removes all copied sources/headers, binaries and synthetic output/model files; retain concise metadata/hashes and failures only.')
    write_json(args.plan,plan);print(json.dumps(ident(args.plan)))

def execute(args):
    need(sha256(args.plan)==args.reviewed_plan_sha,'Exact root-reviewed unit plan required')
    p=json.loads(args.plan.read_text());need(p['tools']==toolchain() and p['recipe']==ident(__file__),'Unit tools or runner changed')
    for k in ['source_plan','probe','baseline','candidate','patch','python','compiler','flags_origin']:need(ident(p[k]['path'])==p[k],'Bound unit56 input changed: '+k)
    need(inventory(p['live_source'])==p['live_header_inventory'] and inventory(p['include'])==p['header_inventory'],'Complete current source/header closure changed')
    out=args.output.resolve();out.mkdir(exist_ok=False);start=time.monotonic();work=None
    report=dict(schema='voxshift-production-reentry56-unit-result-v1',status='started',plan=ident(args.plan),modes={},
        historical53_reused_as_current_acceptance=False,no_private_audio=True,device_action=False,CPU_timing_scored=False)
    core=resource.getrlimit(resource.RLIMIT_CORE);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]));old_alarm=signal.getsignal(signal.SIGALRM)
    def expired(signum,frame):raise TimeoutError('Complete reentry56 unit bound expired')
    signal.signal(signal.SIGALRM,expired);signal.alarm(p['bounds']['outer_seconds'])
    try:
        version=run_case([p['compiler']['path'],'--version'],capture_output=True,text=True,timeout=10);version.check_returncode();report['compiler_version']=version.stdout
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(p['include'],include)
            probe=work/'reentry56_probe.cpp';shutil.copyfile(p['probe']['path'],probe)
            for mode,extra in p['FP_modes'].items():
                report['modes'][mode]={};summaries={};artifacts={}
                for role in p['roles']:
                    source=work/(mode+'-'+role+'-source');shutil.copytree(p['live_source'],source)
                    shutil.copyfile(p['candidate' if role=='fixed' else 'baseline']['path'],source/'LowLatencyVoiceEngine.h')
                    binary=work/(mode+'-'+role);outputs=work/(mode+'-'+role+'-outputs');outputs.mkdir();dep=out/(mode+'-'+role+'.d')
                    argv=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*p['flags'],*extra,'-DVOXSHIFT_REALTIME_TEST_ACCESS=1',
                        '-isystem',p['system_include'],'-I'+str(source),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row=dict(build_argv=argv,source_inventory=inventory(source));report['modes'][mode][role]=row;write_json(out/'result.json',report)
                    built=run_case(argv,capture_output=True,text=True,timeout=p['bounds']['compile_seconds']);row.update(build_returncode=built.returncode,build_stdout=built.stdout,build_stderr=built.stderr);write_json(out/'result.json',report);built.check_returncode()
                    row['binary_sha256']=sha256(binary);row['dependency']=ident(dep)
                    need(str(source/'LowLatencyVoiceEngine.h') in dep.read_text() and str(probe) in dep.read_text(),'Actual isolated engine/probe dependency missing')
                    cmd=[str(binary),str(outputs)];ran=run_case(cmd,capture_output=True,text=True,timeout=p['bounds']['execute_seconds'])
                    row.update(run_argv=cmd,run_returncode=ran.returncode,stdout=ran.stdout,stderr=ran.stderr);write_json(out/'result.json',report)
                    summary=json.loads(ran.stdout);summaries[role]=summary;write_json(out/(mode+'-'+role+'-summary.json'),summary)
                    need(summary['case_count']==24 and len(summary['cases'])==24,'Full declared engine matrix incomplete')
                    need(all(c.get('finite_safe',c.get('captured_and_safe',True)) for c in summary['cases']),'Engine safety control failed')
                    failed=[(c['id'],c['rate']) for c in summary['cases'] if not c['passed']]
                    if role=='fixed':need(ran.returncode==0 and summary['passed'] and not failed,'Candidate re-entry regression failed')
                    else:need(ran.returncode==1 and set(failed)=={(name,rate) for name in FULL for rate in p['rates']},'Baseline positive control did not expose exactly full-release defect')
                    need(all(c['raw_route_exact'] for c in summary['cases'] if c['id'] in RAW),'Neutral/raw route differs from actual input')
                    artifacts[role]=inventory(outputs);row['artifact_hashes']=artifacts[role]
                    binary.unlink();shutil.rmtree(outputs);row['owned_binary_and_outputs_removed']=not binary.exists() and not outputs.exists();write_json(out/'result.json',report)
                a,b=summaries['baseline'],summaries['fixed'];aa={(c['id'],c['rate']):c for c in a['cases']};bb={(c['id'],c['rate']):c for c in b['cases']}
                need(set(aa)==set(bb),'Case identity changed')
                need(all(aa[key]==bb[key] for key in aa if key[0] in UNCHANGED),'Partial/legacy summary changed')
                comparisons=[]
                for name,x in artifacts['baseline'].items():
                    y=artifacts['fixed'][name];kind=name.rsplit('-',1)[0]
                    required=name.endswith('.model') or kind in (UNCHANGED|RAW)
                    if required:need(x==y,'Unchanged model/partial/legacy/raw complete bytes changed: '+name)
                    comparisons.append(dict(file=name,exact=x==y,exact_required=required))
                report['modes'][mode]['comparisons']=comparisons
                report['modes'][mode]['preservation_passed']=True;write_json(out/'result.json',report)
            need(inventory(p['live_source'])==p['live_header_inventory'],'Live source changed during isolated unit run')
            report['status']='all_current_engine_reentry_controls_and_positive_controls_passed'
    except BaseException as error:
        report.update(status='failure_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(owned_workspace_removed=work is not None and not work.exists(),elapsed_wall_seconds_not_CPU_measurement=time.monotonic()-start);write_json(out/'result.json',report)
    need(report['owned_workspace_removed'],'Owned reentry56 workspace cleanup incomplete');print(json.dumps(dict(status=report['status'],result=str(out/'result.json'))))

def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--plan',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B');(prepare if args.phase=='prepare' else execute)(args)

if __name__=='__main__':main()
