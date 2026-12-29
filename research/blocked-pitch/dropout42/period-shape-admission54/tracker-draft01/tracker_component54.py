"""Source-prepared tracker adapter. Execute only after exact-plan root review."""
from pathlib import Path
import argparse
import hashlib
import json
import resource
import shutil
import signal
import sys
import time

from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

REPO=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
NATURAL_PLAN=REPO/'evidence/blocked-pitch/dropout42/natural-chronology50-plan02/plan.json'
SOURCE=Path('plugins/VoxShift/src')
TOOLS='3160e600016fb92effabd4c3dd222598dac817c8'
PATCH_SHA='879022b53ad629048d9b5c39a652b793d460a570538c9896f05e8cdbcbc6d80b'
PATCHED_SHA='e435e8bc8d35a18ad2609f7491a47a0ff692342a75145517e828793091c3567a'
OLD_RECIPE=HERE.parent/'confidence-hysteresis04/confidence_release44.cpp'

def need(ok,message):
    if not ok:raise ValueError(message)

def identity(path):
    path=Path(path);return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)

def inventory(root):
    root=Path(root);return {str(p.relative_to(root)):dict(sha256=sha256(p),bytes=p.stat().st_size) for p in sorted(root.rglob('*')) if p.is_file()}

def prepare(args):
    out=args.plan.resolve();need(not out.exists(),'Fresh execution plan required')
    origin=json.loads(NATURAL_PLAN.read_text());source=json.loads((HERE/'source-plan.json').read_text());component=json.loads((HERE/'TRACKER_COMPONENT_PLAN.json').read_text())
    project=origin['projects']['original97'];sdk=Path(project['sdk']);inc=Path(origin['include'])
    need(inventory(sdk/SOURCE)==project['source_inventory'] and inventory(inc)==origin['header_inventory'],'Complete frozen natural50 baseline changed')
    bindings=[identity(p) for p in [HERE/'source-plan.json',HERE/'TRACKER_COMPONENT_PLAN.json',HERE/'tracker-component54.cpp',OLD_RECIPE,HERE/'src/AdaptiveVoiceTracker.h',HERE/'src/LowLatencyVoiceEngine.h',HERE/'shared-patches/runtime_period_hints.hpp.patch',HERE.parent/'natural-chronology50-consumer01/src/AdaptiveVoiceTracker.h',HERE.parent/'natural-chronology50-consumer01/src/LowLatencyVoiceEngine.h']]
    need(source['revision']==2 and component['case_count']==28 and sha256(HERE/'shared-patches/runtime_period_hints.hpp.patch')==PATCH_SHA,'Final source proposal binding changed')
    record=dict(schema='voxshift-admission54-tracker-execution-plan-v1',status='prepared_NOT_authorized_to_execute',recipe=identity(__file__),
        component_plan=identity(HERE/'TRACKER_COMPONENT_PLAN.json'),natural_plan=identity(NATURAL_PLAN),bound_files=bindings,tools=toolchain(),python=identity(sys.executable),
        compiler=origin['compiler'],system_include='/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',flags=origin['flags'],
        base_project=str(sdk),base_source_inventory=project['source_inventory'],base_framework_inventory=project['support_inventory']['framework'],
        include=str(inc),header_inventory=origin['header_inventory'],patch_sha256=PATCH_SHA,expected_patched_header_sha256=PATCHED_SHA,
        complete_wall_bound_seconds=480,per_compile_bound_seconds=30,per_execute_bound_seconds=75,core_soft_limit=0,serial=True,
        roles=[dict(id='original',macro=0,patched=False),dict(id='query-added-macro0',macro=0,patched=True),dict(id='period-shape54-on',macro=1,patched=True)],
        FP_modes=dict(production=[],off=['-ffp-contract=off']),case_count=28,full_old68_still_required=True,
        new_input_policy='DSP Lab tone at (arange(8820)/44100 + phase_cycles/hz), sum declared amplitudes in float64; exact envelope then one little-endian Float32 conversion. Time0 global phase continues through silent lead. No normalization/resampling.',
        no_real_audio=True,no_reference_host=True,no_device=True,no_engine_samples=True,no_production_pin_change=True,no_CPU_or_sonic_acceptance=True,
        exact_gate='All legacy direct sample fields and full published CMNDF curves exact against original namespace; original/macro0 complete summaries and complete input+analysis hashes exact within each FP policy.',
        signal_gate='Preserve all negative counts. Newly routed invalid known-component periods, complete raw-support silence or pure noise block promotion; valid longer component period remains wrong F0. Positive requires earlier correct observable-F0 route on at least one declared positive.',
        result_scope='Tracker/policy component only. No engine output rendered; arbitrary periodicity does not prove rendered pitch/formant/level behavior. No universal correctness or zero-miss claim.',
        cleanup='DSP Lab-owned workspace finally removes all exact experiment copies, source/header patch staging, diagnostic programs, raw vectors/analysis and input files. Retain source/commands/hashes/counters/failures only.')
    need(record['tools']['source_commit']==TOOLS,'Maintained36 tools required');write_json(out,record);print(json.dumps(dict(plan=identity(out))))

def inputs54(root):
    # Imported only inside the separately root-approved execution branch.
    import numpy as np
    from dsp_lab.signals import tone
    root.mkdir();t=np.arange(8820,dtype=np.float64)/44100.;n=np.arange(8820)
    configs={'ramped440-shape':[(440.,1.)],'weak220-strong440':[(220.,.03),(440.,.30)],'absent220-only440':[(440.,.30)],'weak80-strong240-below-gate':[(80.,.03),(240.,.30)]}
    rows=[]
    for phase_index,phase in enumerate([0.,.25]):
        for name,partials in configs.items():
            x=np.zeros(8820,dtype=np.float64)
            for hz,amplitude in partials:x+=tone(t+phase/hz,hz,amplitude)
            if name=='ramped440-shape':
                env=np.zeros(8820,dtype=np.float64);mask=(n>=882)&(n<3528);env[mask]=.002*np.power(125.,(n[mask]-882)/2646.);env[(n>=3528)&(n<6174)]=.25;x*=env
            else:x*=((n>=882)&(n<6174))
            path=root/(name+'-phase'+str(phase_index)+'.f32');np.asarray(x,dtype='<f4').tofile(path);rows.append(identity(path))
    return rows

def execute(args):
    need(args.reviewed_plan_sha256 and sha256(args.plan)==args.reviewed_plan_sha256,'Exact reviewed plan hash required')
    plan=json.loads(args.plan.read_text());need(sha256(__file__)==plan['recipe']['sha256'],'Reviewed tracker runner changed')
    need(plan['schema']=='voxshift-admission54-tracker-execution-plan-v1' and toolchain()==plan['tools'],'Reviewed execution tools changed')
    for f in plan['bound_files']:need(sha256(f['path'])==f['sha256'],'Bound tracker source changed: '+f['path'])
    need(sha256(sys.executable)==plan['python']['sha256'] and sha256(plan['compiler']['path'])==plan['compiler']['sha256'],'Python/compiler changed')
    output=args.output.resolve();output.mkdir(exist_ok=False);started=time.monotonic();work=None
    core=resource.getrlimit(resource.RLIMIT_CORE);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]));old_alarm=signal.getsignal(signal.SIGALRM)
    def expired(signum,frame):raise TimeoutError('Frozen tracker phase wall bound expired')
    signal.signal(signal.SIGALRM,expired);signal.alarm(plan['complete_wall_bound_seconds'])
    result=dict(schema='voxshift-admission54-tracker-result-v1',status='prepared',execution_plan=identity(args.plan),modes={},device_action=False,engine_samples=0,output_audio_rendered=False,CPU_timing_scored=False)
    try:
        with audio_workspace() as work:
            result['owned_workspace']=str(work);base=Path(plan['base_project']);need(inventory(base/SOURCE)==plan['base_source_inventory'] and inventory(base/'framework')==plan['base_framework_inventory'],'Bound baseline source/framework changed')
            original=work/'original';shutil.copytree(base/SOURCE,original)
            for name in ['AdaptiveVoiceTracker.h','LowLatencyVoiceEngine.h']:shutil.copyfile(HERE.parent/'natural-chronology50-consumer01/src'/name,original/name)
            fixture=work/'fixture';fixture.mkdir();shutil.copyfile(OLD_RECIPE,fixture/OLD_RECIPE.name)
            probe=work/'tracker54.cpp';shutil.copyfile(HERE/'tracker-component54.cpp',probe)
            prepared=work/'inputs';result['new_inputs']=inputs54(prepared);write_json(output/'result.json',result)
            roles={}
            for role in plan['roles']:
                directory=work/role['id'];source=directory/'src';inc=directory/'src/dsp_lab/include';shutil.copytree(original,source)
                shutil.copytree(plan['include'],inc);need(inventory(inc)==plan['header_inventory'],'Full copied header closure changed')
                if role['patched']:
                    for name in ['AdaptiveVoiceTracker.h','LowLatencyVoiceEngine.h']:shutil.copyfile(HERE/'src'/name,source/name)
                    cmd=['/usr/bin/patch','--batch','-p1','-d',str(directory),'-i',str(HERE/'shared-patches/runtime_period_hints.hpp.patch')]
                    patched=run_case(cmd,capture_output=True,text=True,timeout=10);patched.check_returncode()
                    need(sha256(inc/'dsp_lab/runtime_period_hints.hpp')==plan['expected_patched_header_sha256'],'Isolated DSP Lab patch differs')
                roles[role['id']]=dict(source=source,include=inc,role=role)
            for mode,extra in plan['FP_modes'].items():
                result['modes'][mode]={};summaries={};raw_hashes={}
                for name,role in roles.items():
                    binary=work/(mode+'-'+name);dep=output/(mode+'-'+name+'.d');prefix=work/(mode+'-'+name+'-vectors')
                    argv=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*plan['flags'],*extra,
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_TEST_APPLIED_PITCH48=1','-DVOXSHIFT_TEST_PERIOD_SHAPE_ADMISSION54='+str(role['role']['macro']),
                        '-isystem',plan['system_include'],'-I'+str(work),'-I'+str(role['source']),'-I'+str(base/'framework'),'-I'+str(role['include']),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row=dict(build_argv=argv,source_inventory=inventory(role['source']),header_inventory=inventory(role['include']));result['modes'][mode][name]=row;write_json(output/'result.json',result)
                    child=run_case(argv,capture_output=True,text=True,timeout=plan['per_compile_bound_seconds']);row.update(build_returncode=child.returncode,build_stdout=child.stdout,build_stderr=child.stderr);write_json(output/'result.json',result);child.check_returncode()
                    row['binary_sha256']=sha256(binary);row['dependency']=identity(dep)
                    dependencies=dep.read_text();need(str(role['source']/'AdaptiveVoiceTracker.h') in dependencies and str(original/'AdaptiveVoiceTracker.h') in dependencies and str(role['include']/'dsp_lab/runtime_period_hints.hpp') in dependencies,'Actual original/candidate/shared dependencies missing')
                    cmd=[str(binary),str(prepared),str(prefix)];child=run_case(cmd,capture_output=True,text=True,timeout=plan['per_execute_bound_seconds']);row.update(run_argv=cmd,run_returncode=child.returncode,run_stderr=child.stderr)
                    (output/(mode+'-'+name+'-stdout.txt')).write_text(child.stdout);write_json(output/'result.json',result);child.check_returncode()
                    summary=json.loads(child.stdout);need(summary['case_count']==28 and len(summary['cases'])==28 and all(c['legacy_mismatches']==0 for c in summary['cases']),'Tracker component completeness/legacy invariant failed')
                    need(summary['engine_samples']==0 and not summary['output_audio_rendered'] and not summary['device_action'],'Tracker-only scope changed')
                    rows=[]
                    for i,c in enumerate(summary['cases']):
                        a=Path(str(prefix)+'-'+str(i)+'-input.f32');b=Path(str(prefix)+'-'+str(i)+'-analysis.f64')
                        need(a.stat().st_size==c['frames']*4 and b.stat().st_size==c['frames']*8,'Complete input/analysis stream missing')
                        rows.append(dict(id=c['id'],phase_cycles=c['phase_cycles'],input_sha256=sha256(a),analysis_sha256=sha256(b)));a.unlink();b.unlink()
                    row['complete_input_analysis_hashes']=rows;raw_hashes[name]=rows;summaries[name]=summary
                    write_json(output/(mode+'-'+name+'-summary.json'),summary);row['summary']=identity(output/(mode+'-'+name+'-summary.json'));binary.unlink();row['owned_binary_removed']=not binary.exists();write_json(output/'result.json',result)
                need(summaries['original']==summaries['query-added-macro0'] and raw_hashes['original']==raw_hashes['query-added-macro0'],'Macro0 changed complete summary/input/analysis')
                need(raw_hashes['original']==raw_hashes['period-shape54-on'],'Enabled altered authored input/analysis')
                cases=summaries['period-shape54-on']['cases'];bad=sum(c[k] for c in cases for k in ['route_invalid_known_component_period','route_complete_raw_support_silent','route_noise_only'])
                positive=[c for c in cases if c['id'] in ['clean220','ramped440-shape'] and c['first_correct_shape_without_legacy_frame']>=0 and (c['first_correct_legacy_confirmed_frame']<0 or c['first_correct_shape_without_legacy_frame']<c['first_correct_legacy_confirmed_frame'])]
                result['modes'][mode]['component_acceptance']=dict(macro0_exact=True,negative_failure_frames=bad,declared_positive_benefit_cases=[dict(id=c['id'],phase_cycles=c['phase_cycles'],shape=c['first_correct_shape_without_legacy_frame'],legacy=c['first_correct_legacy_confirmed_frame']) for c in positive],passes_component_gate=bad==0 and bool(positive))
            result['status']='fixed28_component_completed_gates_recorded_not_audio_or_CPU_acceptance'
    except BaseException as error:
        result.update(status='failure_retained',error=repr(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        result.update(owned_workspace_removed=work is not None and not work.exists(),elapsed_wall_seconds_not_CPU_measurement=time.monotonic()-started);write_json(output/'result.json',result)
    need(result['owned_workspace_removed'],'Tracker workspace cleanup incomplete')
    print(json.dumps(dict(status=result['status'],result=str(output/'result.json'),cleanup_verified=True)))

def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    p=sub.add_parser('prepare');p.add_argument('--plan',type=Path,required=True)
    p=sub.add_parser('execute');p.add_argument('--plan',type=Path,required=True);p.add_argument('--reviewed-plan-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B');(prepare if args.phase=='prepare' else execute)(args)

if __name__=='__main__':main()
