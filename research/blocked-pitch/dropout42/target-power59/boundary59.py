"""Schema syntax controls and no-audio boundary units; DSP Lab owns execution."""
from pathlib import Path
import argparse,importlib.util,json,resource,shutil,signal,sys,time
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OWN=ROOT/'evidence/blocked-pitch/dropout42'
def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
unit=load(HERE.parent/'target-power58/unit58.py','boundary59_existing_unit_helpers');need=unit.need;identity=unit.identity

def prepare(args):
    inv,bridge=unit.helpers();source=json.loads((HERE/'source-plan.json').read_text());prior=json.loads((OWN/'target-power58-unit-plan04/plan.json').read_text())
    need(sha256(HERE/'source-plan.json')=='4fd0b8c0d5ada4fc193c4cdc226c3d719808c1094403e8d468fc35c26b6a0ec5','Reviewed guarded59 sourceplan required')
    rows=[]
    for group,sweep in enumerate(source['boundary_sweeps']):
        for v in sweep['values']:rows.append('{'+str(group)+','+float(v['nominal_requested']).hex()+','+v['source_hex']+','+v['target_hex']+'},')
    (HERE/'boundary59_vectors.inc').write_text('// Exact prospective source-plan vectors; nominal is NOT the comparison oracle.\n'+'\n'.join(rows)+'\n')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh boundary plan required');out.mkdir()
    stress=OWN/'target-power59-stress331-run01/result.json'
    need(sha256(stress)=='91f82f1aebfdbb9a394885e5cbd38bd129ac6bd0b8148d8553554f47961d4efb','Exact completed quick331 result required')
    files=[Path(__file__),stress,HERE/'source-plan.json',HERE/'CONTRACT.md',HERE/'boundary59_probe.cpp',HERE/'boundary59_vectors.inc',HERE/'power59_observer.inc',
        HERE/'reject_old39_observer.cpp',HERE/'accept_nonobserver.cpp',HERE/'accept_observer40.cpp',HERE/'src/LowLatencyVoiceEngine.h',HERE/'baseline/LowLatencyVoiceEngine.h']
    plan=dict(schema='voxshift-boundary59-schema-unit-plan-v1',status='source_only_no_compile_or_execution',recipe=identity(__file__),inputs=[identity(x) for x in files],
        source59=identity(HERE/'src/LowLatencyVoiceEngine.h'),completed_quick331=identity(stress),tools=toolchain(),runtime_source_commit=prior['runtime_source_commit'],include=prior['include'],header_inventory=prior['header_inventory'],
        compiler=prior['compiler'],system_include=prior['system_include'],base_sdk=prior['base_sdk'],support_inventory=prior['support_inventory'],live_inventory=prior['live_inventory'],
        flags=prior['path_variants'][0]['flags'],FP_modes=prior['FP_modes'],normal_vectors=len(rows),safe_corners=12,
        syntax=[dict(id='old39-rejected',file='reject_old39_observer.cpp',success=False),dict(id='normal-production-accepted',file='accept_nonobserver.cpp',success=True),dict(id='new40-accepted',file='accept_observer40.cpp',success=True)],
        roles=[dict(id='frozen58-selector1',header=identity(HERE/'baseline/LowLatencyVoiceEngine.h'),source59=0,selector=1),
            dict(id='59-selector1-negative',header=identity(HERE/'src/LowLatencyVoiceEngine.h'),source59=1,selector=1),
            dict(id='59-OFF',header=identity(HERE/'src/LowLatencyVoiceEngine.h'),source59=1,selector=0),
            dict(id='59-ON-selector2',header=identity(HERE/'src/LowLatencyVoiceEngine.h'),source59=1,selector=2)],
        counts=dict(syntax_only_compiles=6,property_builds=8,property_runs=8),bounds=dict(outer_seconds=180,compile_seconds=20,run_seconds=20),
        gates=dict(old39='MUST reject -fsyntax-only with exact schema/version tag; NEVER run',normal_and40='Must pass syntax-only',
            actual59ONselector=2,continuity='All valid normals incl unqualifiedcap; actualcomputed requested, nonexpansive/monotone16eps',
            old_discontinuity='Expected and required negative control',old59mode1_compatibility='All scalar rows and counters summaries exact frozen58selector1',
            old_invalid_and_PeqF='Original exactalpha1 reasons and skip preserved',DC_stereo='Every nonDC coefficient exact sharedscalar multiply; exactDC bytes at five declared balances'),
        no_audio_callbacks=True,no_PCM_or_natural_or_performance_acceptance=True,no_device=True,no_keys=True,
        cleanup='Shared DSP Lab workspace owns all sources/includes/binaries; retain scalar rows/compiler logs/dependency receipts including failures')
    write_json(out/'plan.json',plan);print(json.dumps(identity(out/'plan.json')))

def execute(args):
    inv,bridge=unit.helpers();p=json.loads(args.plan.read_text());need(sha256(args.plan)==args.reviewed_plan_sha and p['recipe']==identity(__file__) and p['tools']==toolchain(),'Exact reviewed boundary plan/tools required')
    for x in p['inputs']+[p['compiler']]:need(identity(x['path'])==x,'Bound boundary source changed')
    need(inv.inventory(unit.LIVE)==p['live_inventory'] and inv.inventory(Path(p['include']))==p['header_inventory'],'Live/runtime closure changed')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned boundary result required');out.mkdir();work=None;start=time.monotonic()
    report=dict(schema='voxshift-boundary59-schema-unit-result-v1',status='started',plan=identity(args.plan),source59=p['source59'],modes={},passed=False,audio_callbacks=0,no_audio=True,no_device=True,no_CPU_claim=True)
    old=signal.getsignal(signal.SIGALRM);core=resource.getrlimit(resource.RLIMIT_CORE)
    def expired(signum,frame):raise TimeoutError('Original180s schema/boundary bound expired')
    signal.signal(signal.SIGALRM,expired);signal.alarm(180);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    def save():write_json(out/'result.json',report)
    try:
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(p['include'],include)
            for mode,extra in p['FP_modes'].items():
                rows={};report['modes'][mode]=rows
                for role in p['roles']:
                    name=mode+'-'+role['id'];sdk=work/name;shutil.copytree(p['base_sdk'],sdk);shutil.rmtree(sdk/unit.SOURCE);shutil.copytree(unit.LIVE,sdk/unit.SOURCE);shutil.copyfile(role['header']['path'],sdk/unit.SOURCE/'LowLatencyVoiceEngine.h')
                    for file in ('boundary59_probe.cpp','boundary59_vectors.inc','power59_observer.inc','reject_old39_observer.cpp','accept_nonobserver.cpp','accept_observer40.cpp'):shutil.copyfile(HERE/file,sdk/file)
                    binding=bridge.Role(name,sdk,include,p['runtime_source_commit'],tuple(p['flags']),inv.inventory(sdk/unit.SOURCE),p['header_inventory'],p['support_inventory'])
                    base=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*p['flags'],*extra,'-DVOXSHIFT_REALTIME_TEST_ACCESS=1',
                        '-isystem',p['system_include'],'-I'+str(sdk/unit.SOURCE),'-I'+str(sdk/'framework'),'-I'+str(include)]
                    result={};rows[role['id']]=result;save()
                    if role['id']=='59-ON-selector2':
                        result['syntax']=[]
                        for syntax in p['syntax']:
                            command=[*base,'-fsyntax-only',str(sdk/syntax['file'])];child=run_case(command,capture_output=True,text=True,timeout=20)
                            r=dict(id=syntax['id'],argv=command,returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);result['syntax'].append(r);save()
                            if syntax['success']:need(child.returncode==0,'Expected positive syntax control failed')
                            else:need(child.returncode!=0 and 'Target_power59_observer_requires_explicit_version1_11counters_40columns' in child.stderr,'Old39 observer failed to reject with explicit version/schema tag')
                    dep=out/(name+'.d');binary=work/(name+'.bin');command=[*base,'-DBOUNDARY59_SOURCE='+str(role['source59']),'-DBOUNDARY59_SELECTOR='+str(role['selector']),'-MD','-MF',str(dep),str(sdk/'boundary59_probe.cpp'),'-o',str(binary)]
                    child=run_case(command,capture_output=True,text=True,timeout=20);result['build']=dict(argv=command,returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);save();child.check_returncode()
                    result['dependencies']=bridge.prove_dependencies(dep,binding,extra_sources={sdk/'boundary59_probe.cpp':sha256(sdk/'boundary59_probe.cpp'),sdk/'boundary59_vectors.inc':sha256(sdk/'boundary59_vectors.inc')})
                    child=run_case([str(binary)],capture_output=True,text=True,timeout=20);result.update(run_returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);save()
                    summary=json.loads(child.stdout);result['summary']=summary;save();need(child.returncode==0 and summary['passed'] and summary['actual_selector']==role['selector'] and summary['audio_callbacks']==0,'Boundary policy property failed')
                    need(summary['normal_vector_count']==p['normal_vectors'] and summary['row_count']==p['normal_vectors']+p['safe_corners'],'Full frozen boundary/corner matrix required')
                    if role['id']=='59-selector1-negative':need(summary==dict(rows['frozen58-selector1']['summary'],source59=True),'Source59 legacy selector1 scalar behavior changed')
                    binary.unlink();shutil.rmtree(sdk);result['owned_binary_and_sdk_removed']=not binary.exists() and not sdk.exists();save()
            report.update(status='schema_rejections_and_boundary_properties_passed_no_audio_qualification',passed=True)
    except BaseException as error:report.update(status='failure_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old);resource.setrlimit(resource.RLIMIT_CORE,core);report.update(owned_workspace_removed=work is not None and not work.exists(),elapsed_wall_seconds_not_CPU=time.monotonic()-start);save()

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='phase',required=True);q=s.add_parser('prepare');q.add_argument('--output',required=True,type=Path)
    q=s.add_parser('execute');q.add_argument('--plan',required=True,type=Path);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',required=True,type=Path)
    a=p.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B');(prepare if a.phase=='prepare' else execute)(a)
if __name__=='__main__':main()
