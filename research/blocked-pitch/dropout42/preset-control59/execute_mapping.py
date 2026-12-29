"""Bounded mapping-only adapter using DSP Lab and the unchanged SDK host.

No work runs on import. Exactly two clean2cd native builds and four mapping
queries are permitted. The probe's audio mode is never invoked here.
"""
from pathlib import Path
import argparse,importlib.util,json,os,resource,shlex,shutil,signal,struct,sys,time
from dsp_lab.cpp import get_include,run_mpc_build
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];OWN=ROOT/'evidence/blocked-pitch/dropout42'
SOURCE_PLAN=OWN/'preset-control59-source-plan01/plan.json'
SOURCE_SHA='21c2cc2ebbd06bb000365bfa0f9a6d0589ffe3b2a368602cd5ab6797de877a79'
PROBE_SHA='9f34fb95f5e89f22571ff1ac5733f500dfcc589b87ba2114db12fcac79340e9b'
TOOLS='3160e600016fb92effabd4c3dd222598dac817c8'
IDS=['output','pitch','formant','link','mode','drive','mix','bypass','meter_left','meter_right','preset','clip_left','clip_right','live']
PROGRAMS=['Neutral','Deep House','High Double','Dark Formant','Hard Tune','Robot C5','Linked Tape']


def need(ok,message):
    if not ok:raise ValueError(message)


def ident(path):
    p=Path(path).resolve();return dict(path=str(p),sha256=sha256(p),bytes=p.stat().st_size)


def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m


def bound_source():
    need(sha256(SOURCE_PLAN)==SOURCE_SHA and toolchain()['source_commit']==TOOLS and not toolchain().get('editable_install'),'Exact reviewed source plan/tools required')
    p=json.loads(SOURCE_PLAN.read_text());need(p['probe']['sha256']==PROBE_SHA and ident(p['probe_origin']['path'])==p['probe_origin'] and ident(p['probe']['path'])==p['probe'],'Reviewed SDK probe changed')
    inv=load(ROOT/'research/blocked-pitch/worker41/loading41.py','mapping59_existing_inventory')
    sdk=Path(p['sdk_snapshot']);need(inv.inventory(sdk/'plugins/VoxShift/src')==p['source_inventory']
        and all(inv.inventory(sdk/k)==v for k,v in p['support_inventory'].items()) and inv.inventory(Path(p['include']))==p['header_inventory'],'Frozen mapping source/support/runtime closure changed')
    need(p['source_inventory']['LowLatencyVoiceEngine.h']['sha256']=='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'
        and len(p['flags'])==32 and len(p['header_inventory'])==65 and p['runtime_source_commit']=='58b0d3df78611089b80d910fad3a3295360c69d2','Clean2cd/full32/runtime58/65 required')
    return p,inv


def prepare(args):
    p,inv=bound_source();out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned mapping execution plan required');out.mkdir()
    files=[Path(__file__),ROOT/'research/blocked-pitch/worker41/heap_bridge41.py',ROOT/'research/blocked-pitch/worker41/loading41.py',SOURCE_PLAN]
    plan=dict(schema='voxshift-exact-preset-sdk-mapping-execution-plan-v1',status='frozen_not_built_loaded_queried_or_rendered',
        recipe=ident(__file__),sources=[ident(x) for x in files],source_plan=ident(SOURCE_PLAN),tools=toolchain(),python=ident(sys.executable),automatic_tools_include=str(get_include().resolve(strict=True)),
        SDK_arguments=['--target','native','--toolchain','gcc','--native-toolchain','system','--no-presets','--no-ui','--no-validate','--mac-sign','none','--win-sign','none','--verbose'],
        FP=p['FP'],profiles=[x['id'] for x in p['profiles']],expected_builds=2,expected_queries=4,
        allowed_probe_mode='mapping',no_stdin_or_PCM_output=True,
        checks=dict(native_counts=[14,7],ordered_IDs=IDS,ordered_programs=PROGRAMS,
            finite_and_range='All14 normalized readbacks finite/in[0,1], all14 plain readbacks finite/in their actualSDK description ranges',
            Float_bits='Both double-expanded17digit arrays reproduce their rawuint32 Float bits exactly; no sixdigit transport or crossFP physical equality',
            profiles='Actual factory program1 and declared Mix setter; first8 controls identical between profiles exceptMix, within eachFP',
            actual_frame_work='SDK library/source full32 and actual dependencies prove clean2cd/runtime58; host source/support proof excludes borrowed ABI; no SDK edits'),
        bounds=dict(outer_seconds=300,SDK_child_seconds=90,host_compile_seconds=30,query_seconds=15,serial=True,core_soft_limit=0),
        execution_scope='Root separately authorizes ONLY mapping on unchanged ABI; prior59 DSP pause remains for bridges/private48captures/candidate render',
        prohibited=['audio decode','private audio access','probe render mode','PCM bridge','candidate58/59 DSP render','device','install','restart','Git','network','dependency installation','default/pin changes'],
        cleanup='DSP Lab audio_workspace owns all SDK/project/include copies, libraries, host probes, modules/caches and temp files; retain bounded logs, depfiles, artifact hashes and exact mapping JSON only',
        no_engine_arithmetic_PCM_quality_CPU_or_hardware_acceptance=True)
    shutil.copyfile(__file__,out/'execute_mapping.used.py');write_json(out/'plan.json',plan);print(json.dumps(ident(out/'plan.json')))


def child(path):
    j=json.loads(path.read_text());need(j['schema']=='voxshift-preset-sdk-native-child-v1' and toolchain()['source_commit']==TOOLS,'Bound native mapping child required')
    own=Path(j['owned_workspace']).resolve();need(all(Path(j[k]).resolve().is_relative_to(own) for k in ('sdk','project','include','depfile')),'Native mapping child escaped workspace')
    installed=get_include().resolve(strict=True);need(str(installed)==j['automatic_tools_include'],'Automatic tools header root changed')
    flags=[*j['flags'],'-I'+j['include'],'-isystem',str(installed),'-fno-fast-math',*j['FP_flags']]
    result=run_mpc_build(Path(j['sdk']),[j['project'],*j['SDK_arguments']],extra_flags=flags,target_flags={'native':['-MD','-MF',j['depfile']]})
    if result:raise SystemExit(result)


def preflight(path):
    e=json.loads(path.read_text());p,inv=bound_source()
    need(e['schema']=='voxshift-exact-preset-sdk-mapping-execution-plan-v1' and e['recipe']==ident(__file__)
        and e['source_plan']==ident(SOURCE_PLAN) and e['tools']==toolchain() and e['FP']==p['FP']
        and e['profiles']==[x['id'] for x in p['profiles']],'Exact reviewed mapping execution plan required')
    for item in [e['python'],*e['sources']]:need(ident(item['path'])==item,'Bound mapping source changed: '+item['path'])
    return e,p,inv


def validate_mapping(meta,profile):
    need(meta['schema']=='voxshift-exact-preset-sdk-mapping-v1' and meta['profile']==profile and meta['mode']=='mapping'
        and meta['rate']==44100 and meta['block']==128 and meta['frames']==0 and meta['latency_samples']==0
        and meta['timed'] is False and meta['factory_program']==1 and meta['outside_callback_RNE_preserved'],'Actual mapping-only metadata contract changed')
    description=meta['actual_sdk_parameter_schema'];params=description['params']
    need(len(params)==14 and [x['id'] for x in params]==IDS and [x['name'] for x in description['programs']]==PROGRAMS
        and description['programs'][1]['values']==[-3,-12,-3,0,0,15,55,0],'Actual ordered14/seven-program factory contract changed')
    import math
    for values,bits,normalized in [('normalized_Float14','normalized_uint32_bits14',True),('plain_Float14','plain_uint32_bits14',False)]:
        need(len(meta[values])==len(meta[bits])==14,'Full14 actual Float/bits readbacks required')
        for index,(value,pattern) in enumerate(zip(meta[values],meta[bits])):
            need(type(value) in (int,float) and math.isfinite(value),'Nonfinite actualSDK Float readback')
            low,high=(0.,1.) if normalized else (params[index]['min'],params[index]['max'])
            need(low<=value<=high,'ActualSDK Float outside declared range')
            need(type(pattern) is int and 0<=pattern<2**32 and struct.unpack('=I',struct.pack('=f',value))[0]==pattern,'17digit Float and rawuint32 readback differ')
    return dict(all14_normalized_finite_and_in_unit_range=True,all14_plain_finite_and_in_actual_range=True,all28_Float_bit_patterns_exact=True,
        IDs14_and_programs7_exact=True,frame_count_zero=True,probe_mode_mapping_only=True)


def execute(args):
    e,p,inv=preflight(args.plan);need(sha256(args.plan)==args.reviewed_plan_sha,'Review exact mapping plan before execution')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned mapping result required');out.mkdir()
    report=dict(schema='voxshift-exact-preset-sdk-mapping-result-v1',status='started',plan=ident(args.plan),roles={},
        private_audio_accessed=False,audio_decoded=False,PCM_bridge=False,probe_render_mode=False,device_action=False,CPU_timing_scored=False)
    start=time.monotonic();deadline=start+300;work=None;old_alarm=signal.getsignal(signal.SIGALRM);core=resource.getrlimit(resource.RLIMIT_CORE)
    def expired(signum,frame):raise TimeoutError('Original300-second mapping-only window expired')
    def remaining(limit):
        value=deadline-time.monotonic()-2.;need(value>0,'Original mapping-only window exhausted');return min(float(limit),value)
    signal.signal(signal.SIGALRM,expired);signal.alarm(300);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    def save():write_json(out/'result.json',report)
    try:
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(p['include'],include);runner=work/'execute_mapping.py';shutil.copyfile(__file__,runner)
            bridge=load(ROOT/'research/blocked-pitch/worker41/heap_bridge41.py','mapping59_existing_dependency_proof')
            env=dict(os.environ,PIP_NO_INDEX='1',PYTHONDONTWRITEBYTECODE='1')
            for variable,folder in [('CLANG_MODULE_CACHE_PATH','clang-cache'),('XDG_CACHE_HOME','xdg-cache'),('TMPDIR','tmp')]:
                directory=work/folder;directory.mkdir();env[variable]=str(directory)
            for fp in e['FP']:
                name=fp['id'];sdk=work/('sdk-'+name);shutil.copytree(p['sdk_snapshot'],sdk)
                project=sdk/'plugins/VoxShift';dep=work/(name+'-library.d')
                row=dict(status='build_started',FP=fp,queries=[]);report['roles'][name]=row;save()
                job=dict(schema='voxshift-preset-sdk-native-child-v1',owned_workspace=str(work),sdk=str(sdk),project=str(project),include=str(include),depfile=str(dep),
                    flags=p['flags'],FP_flags=fp['extra_flags'],SDK_arguments=e['SDK_arguments'],automatic_tools_include=e['automatic_tools_include'])
                jobpath=work/(name+'-job.json');write_json(jobpath,job)
                built=run_case([sys.executable,'-I','-B',str(runner),'--child',str(jobpath)],capture_output=True,text=True,timeout=remaining(90),env=env)
                log=out/(name+'-SDK-build.log');log.write_text(built.stdout+built.stderr);row.update(build_returncode=built.returncode,build_log=ident(log));save();built.check_returncode()
                role=bridge.Role(name,sdk,include,p['runtime_source_commit'],tuple(p['flags']),p['source_inventory'],p['header_inventory'],p['support_inventory'])
                commands=[shlex.split(line.strip()[2:]) for line in log.read_text().splitlines() if line.strip().startswith('$ ')]
                actual=[cmd for cmd in commands if str(dep) in cmd];need(len(actual)==1,'One actual native compiler invocation required');command=actual[0];row['actual_compile_argv']=command
                need('-O2' in command and '-fno-fast-math' in command and '-I'+str(include) in command and '-isystem' in command and e['automatic_tools_include'] in command
                    and all(flag in command for flag in p['flags']) and (('-ffp-contract=off' in command)==(name=='off'))
                    and not any(flag in command for flag in ('-Ofast','-ffast-math','-flto')),'Actual native composition/FP/runtime differs')
                shutil.copyfile(dep,out/(name+'-library.d'));row['library_dependencies']=bridge.prove_dependencies(dep,role)
                library=project/'build/native/voxshift.dylib';row['library']=ident(library)
                metadata=json.loads((project/'build/params.json').read_text());row['native_metadata']=metadata;save()
                need(len(metadata['params'])==14 and metadata['numPrograms']==7 and metadata['programs']==PROGRAMS,'Actual built native14/seven schema changed')
                probe=work/(name+'-sdk_controls.cpp');shutil.copyfile(p['probe']['path'],probe);need(sha256(probe)==PROBE_SHA,'Owned reviewed probe differs')
                binary=work/(name+'-sdk-controls');hostdep=work/(name+'-host.d')
                argv=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math',*fp['extra_flags'],'-isystem',p['compiler_system_include'],
                    '-I'+str(sdk/'framework'),'-I'+str(sdk/'scripts/host-sim'),'-MD','-MF',str(hostdep),str(probe),'-o',str(binary)]
                compiled=run_case(argv,capture_output=True,text=True,timeout=remaining(30),env=env)
                row['host_compile']=dict(argv=argv,returncode=compiled.returncode,stdout=compiled.stdout,stderr=compiled.stderr);save();compiled.check_returncode()
                shutil.copyfile(hostdep,out/(name+'-host.d'));row['host_dependencies']=bridge.prove_dependencies(hostdep,role,extra_sources={probe:PROBE_SHA},require_shared=False)
                row['host_binary']=ident(binary)
                for profile in e['profiles']:
                    target=work/(name+'-'+profile+'.json');argv=[str(binary),str(library),profile,'mapping',str(target)]
                    queried=run_case(argv,input='',capture_output=True,text=True,timeout=remaining(15),env=env)
                    query=dict(profile=profile,argv=argv,returncode=queried.returncode,stdout=queried.stdout,stderr=queried.stderr);row['queries'].append(query);save();queried.check_returncode()
                    need(queried.stdout=='','Mapping-only probe emitted unexpected bytes')
                    meta=json.loads(target.read_text());query['metadata']=meta;save();query['checks']=validate_mapping(meta,profile);save()
                factory,wet=[q['metadata'] for q in row['queries']]
                for key in ('normalized_uint32_bits14','plain_uint32_bits14'):
                    need(all(factory[key][i]==wet[key][i] for i in range(8) if i!=6),'Profile changed a sound control other than Mix')
                row.update(status='two_exact_mapping_queries_complete',first8_controls_equal_except_mix=True);save()
            need(preflight(args.plan)[0]==e,'Mapping inputs changed during execution')
            need(len(report['roles'])==2 and sum(len(x['queries']) for x in report['roles'].values())==4,'Declared two-build/four-query cohort incomplete')
            report['status']='two_actual_native_builds_four_exact_mapping_queries_complete'
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(owned_workspace_removed=work is not None and not work.exists(),elapsed_wall_seconds_not_CPU=time.monotonic()-start);save()


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--child',type=Path);sub=parser.add_subparsers(dest='phase')
    q=sub.add_parser('prepare');q.add_argument('--output',required=True,type=Path)
    q=sub.add_parser('execute');q.add_argument('--plan',required=True,type=Path);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',required=True,type=Path)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B')
    if args.child:need(args.phase is None,'Child/phase exclusive');child(args.child)
    else:need(args.phase is not None,'prepare/execute required');(prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':main()
