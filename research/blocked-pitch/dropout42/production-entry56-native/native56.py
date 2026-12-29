"""Bounded offline SDK-native qualifier. Source/plan preparation is not a build.

Four actual native artifacts: Studio/a788 and common rolling/58, each default
and contraction-off. DSP Lab owns SDK builds, child processes and workspaces.
No ARM, VST3, UI, signing, install, device, network, Git or timing operation.
"""
from pathlib import Path
import argparse,contextlib,importlib.util,json,os,re,shlex,shutil,struct,sys
from dsp_lab.cpp import get_include,run_mpc_build
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent;DROP=HERE.parent;ROOT=DROP.parents[2]
OWN=ROOT/'evidence/blocked-pitch/dropout42';LIVE=ROOT/'plugins/VoxShift'
TOOLS='3160e600016fb92effabd4c3dd222598dac817c8'
STUDIO='a78841f89c93baeea496ae19b5ce8a5354c995ee';ROLLING='58b0d3df78611089b80d910fad3a3295360c69d2'
CANDIDATE=DROP/'production-released-entry56/src/LowLatencyVoiceEngine.h'
CANDIDATE_SHA='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'
RECIPE=ROOT/'evidence/analysis-band70-15k-source01/OFFLINE_QUALIFICATION_COMMANDS.md'
STUDIO_RECEIPT=ROOT/'evidence/analysis-band70-15k-source01/a788-runtime-acquisition.json'
STUDIO_PLAN=ROOT/'evidence/blocked-pitch/opt40/preservation01/runs/combined01/plan.json'
ROLLING_PLAN=OWN/'handoff48-plan03/plan.json'
BRIDGE=ROOT/'research/blocked-pitch/worker41/heap_bridge41.py'
INVENTORY=ROOT/'research/blocked-pitch/worker41/loading41.py'
ROLES=[dict(id=renderer+'-'+fp,renderer=renderer,fp=fp) for renderer in ('studio','rolling') for fp in ('default','off')]
HOST_CELLS=[dict(rate=44100,block=128),dict(rate=48000,block=37),dict(rate=48000,block=511)]
PROGRAMS=[dict(name=name,values=values) for name,values in [
    ('Neutral',[0,0,0,0,0,0,100,0]),('Deep House',[-3,-12,-3,0,0,15,55,0]),
    ('High Double',[-3,12,2,0,0,5,35,0]),('Dark Formant',[0,0,-3,0,0,10,100,0]),
    ('Hard Tune',[-3,0,0,0,1,35,100,0]),('Robot C5',[-3,0,0,0,2,25,100,0]),('Linked Tape',[-3,-5,-5,1,0,10,100,0])]]
PARAMETERS=[dict(index=i,id=name,kind=kind,min=lo,max=hi,default=default,choices=choices) for i,(name,kind,lo,hi,default,choices) in enumerate([
    ('output','float',-24,12,0,[]),('pitch','float',-12,12,0,[]),('formant','float',-12,12,0,[]),
    ('link','bool',0,1,0,[]),('mode','choice',0,2,0,['Transpose','Quantize','Robot']),
    ('drive','float',0,100,0,[]),('mix','float',0,100,100,[]),('bypass','bool',0,1,0,[]),
    ('meter_left','float',0,1,0,[]),('meter_right','float',0,1,0,[]),
    ('preset','choice',0,6,0,[p['name'] for p in PROGRAMS]),('clip_left','bool',0,1,0,[]),
    ('clip_right','bool',0,1,0,[]),('live','bool',0,1,0,[])])]
NORMALIZED_DEFAULTS=[2./3.,.5,.5,0,0,0,1,0,0,0,0,0,0,0]
# host_sim::jsonFloat serializes the native Float value with exactly %.6g.
# Its dump is a decimal transport, not an exact Float-bit representation.
NORMALIZED_DUMP_DEFAULTS=[float(format(struct.unpack('=f',struct.pack('=f',x))[0],'.6g')) for x in NORMALIZED_DEFAULTS]


def need(ok,message):
    if not ok:raise ValueError(message)


def ident(path):
    path=Path(path).resolve();return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m


def bindings():
    need(sys.platform=='darwin','This bounded native SDK qualifier is macOS-specific')
    need(toolchain().get('source_commit')==TOOLS and not toolchain().get('editable_install'),'Immutable tools316 required')
    need(sha256(CANDIDATE)==CANDIDATE_SHA,'Reviewed two-site entry56 candidate changed')
    inv=load(INVENTORY,'native56_existing_inventory')
    studio=json.loads(STUDIO_RECEIPT.read_text());historical=json.loads(STUDIO_PLAN.read_text());rolling=json.loads(ROLLING_PLAN.read_text())
    studio_headers=historical['shared_header_inventories']['candidate']
    need(studio['source_commit']==STUDIO and studio['headers']==studio_headers and len(studio_headers)==64
         and inv.inventory(Path(studio['include']))==studio_headers,'Exact acquired ordinary a78864 runtime required')
    need(rolling['base_shared_pin']==ROLLING and len(rolling['header_inventory'])==65
         and inv.inventory(Path(rolling['include']))==rolling['header_inventory'],'Exact actual rolling5865 runtime required')
    flags=rolling['flags'];need(len(flags)==32,'Entire actual32-definition rolling composition required')
    required={'VOXSHIFT_RUNTIME_PROFILE':'3','VOXSHIFT_RESEARCH_PITCH_BACKEND':'6','VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP':'1',
        'VOXSHIFT_HYBRID_ANALYSIS_WORKER':'0','VOXSHIFT_HOST_PROFILE':'0','VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS':'0',
        'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT':'1','VOXSHIFT_RESEARCH_CACHED_READ_SESSION':'1','VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO':'1'}
    need(all('-D'+k+'='+v in flags for k,v in required.items()) and not any('VOXSHIFT_TEST_' in f or 'VOXSHIFT_OBSERVE_' in f for f in flags),
        'Actual rolling flags changed or source instrumentation added')
    return inv,studio,studio_headers,rolling,flags


def prepare(args):
    inv,studio,studio_headers,rolling,flags=bindings();out=args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned native56 plan required');out.mkdir()
    freeze=out/'freeze';sdk=freeze/'sdk';sdk.mkdir(parents=True)
    for part in ('framework','scripts'):shutil.copytree(ROOT/part,sdk/part)
    shutil.copyfile(ROOT/'VERSION',sdk/'VERSION');project=sdk/'plugins/VoxShift';project.mkdir(parents=True)
    shutil.copytree(LIVE/'src',project/'src');shutil.copyfile(CANDIDATE,project/'src/LowLatencyVoiceEngine.h')
    shutil.copyfile(LIVE/'plugin.json',project/'plugin.json');(project/'scripts').mkdir();shutil.copyfile(LIVE/'scripts/verify_audio.py',project/'scripts/verify_audio.py')
    runtimes={}
    for renderer,pin,source,headers in [('studio',STUDIO,studio['include'],studio_headers),('rolling',ROLLING,rolling['include'],rolling['header_inventory'])]:
        destination=freeze/('runtime-'+renderer);shutil.copytree(source,destination)
        need(inv.inventory(destination)==headers,'Copied explicit runtime differs')
        runtimes[renderer]=dict(source_commit=pin,include=str(destination),header_inventory=headers)
    files=[Path(__file__),RECIPE,STUDIO_RECEIPT,STUDIO_PLAN,ROLLING_PLAN,BRIDGE,INVENTORY,CANDIDATE,
        ROOT/'VERSION',LIVE/'plugin.json',LIVE/'scripts/verify_audio.py']
    plan=dict(schema='voxshift-entry56-offline-native-plan-v1',status='source_prepared_no_build_or_execution',recipe=ident(__file__),
        sources=[ident(p) for p in files],tools=toolchain(),python=ident(sys.executable),automatic_tools_include=str(get_include().resolve(strict=True)),
        sdk_snapshot=str(sdk),support_inventory={k:inv.inventory(sdk/k) for k in ('framework','scripts')},version=ident(sdk/'VERSION'),
        source_inventory=inv.inventory(project/'src'),plugin_json=ident(project/'plugin.json'),verify_script=ident(project/'scripts/verify_audio.py'),
        live_input_inventories={str(path):inv.inventory(path) for path in (ROOT/'framework',ROOT/'scripts',LIVE/'src')},
        runtimes=runtimes,rolling_flags=flags,studio_flags=['-DVOXSHIFT_STUDIO_RENDERER=1','-DVOXSHIFT_GUIDED_STEREO_RENDERER=0'],
        roles=ROLES,host_cells=HOST_CELLS,
        SDK_arguments=['--target','native','--toolchain','gcc','--native-toolchain','system','--no-presets','--no-ui','--no-validate','--mac-sign','none','--win-sign','none','--verbose'],
        compiler_policy='SDK ordinary production-O2 with-fno-fast-math; separate-ffp-contract=off; no LTO/Ofast/fast-math',
        include_policy='Explicit-I selected runtime plus-isystem automatic tools316 root; every actualDSPdependency must resolve into selected runtime',
        wrapper_contract=dict(parameters=14,ordered_parameters=PARAMETERS,old13_prefix=PARAMETERS[:13],normalized_defaults=NORMALIZED_DEFAULTS,
            normalized_dump_defaults=NORMALIZED_DUMP_DEFAULTS,normalized_dump_transport='Exact SDK jsonFloat %.6g serialization of nativeFloat32, not a tolerance or Float-bit readback',
            programs=PROGRAMS,host_error_counts=0,required_state_roundtrip=True,Studio_does_not_include_LowLatency=True,
            correction='Current source appends live at native index13; failedrun01 retained stale13-count recipe, no productABI change'),
        verification=dict(renderers=['studio','rolling'],FP='default_only',script_unmodified=True,expected_neutral_latency={'studio':2048,'rolling':0},
            neutral_policy_origin='Current source defaults Live0/FixedStudio; VoxShiftRenderer initialLatencySamples StudioN2048/rolling0; no fitted alignment',
            shifted_Studio_latency=2048,shifted_rolling_latency=0,independent_note_rolling_observation='Preserve original false/nonrequired result; not a passing common-source assertion'),
        prerequisites='At execute, bind accepted unit58 and full current70/15 vocal result paths; require completed guards and verified cleanup before any build.',
        bounds=dict(outer_seconds=720,SDK_child_seconds=180,host_seconds=45,verification_seconds=180,serial=True,core_soft_limit=0),
        no_extra_Studio_baseline_build=True,no_UI_sign_validate_ARM_VST3_device_Git_network_or_install=True,
        no_CPU_latency_listening_or_sound_parity_claim=True,
        cleanup='All SDK copies/projects/runtime copies/binaries/module caches and generated verificationWAV/log scratch removed by DSP Lab workspace; retain concise source/dependency/artifact hashes, scalar reports and bounded logs.')
    shutil.copyfile(__file__,out/'native56.used.py');write_json(out/'plan.json',plan);print(json.dumps(ident(out/'plan.json')))


def preflight(path):
    p=json.loads(path.read_text());inv,studio,headers,rolling,flags=bindings()
    need(p['schema']=='voxshift-entry56-offline-native-plan-v1' and p['recipe']==ident(__file__) and p['tools']==toolchain()
        and p['roles']==ROLES and p['host_cells']==HOST_CELLS and p['rolling_flags']==flags,'Exact reviewed native56 plan required')
    for item in [p['python'],*p['sources']]:need(ident(item['path'])==item,'Bound native56 source changed: '+item['path'])
    need(all(inv.inventory(Path(path))==inventory for path,inventory in p['live_input_inventories'].items()),'Live source/support changed since native56 freeze')
    sdk=Path(p['sdk_snapshot']);project=sdk/'plugins/VoxShift'
    need(inv.inventory(project/'src')==p['source_inventory'] and ident(project/'plugin.json')==p['plugin_json'] and ident(project/'scripts/verify_audio.py')==p['verify_script'],
        'Frozen candidate project changed')
    need({k:inv.inventory(sdk/k) for k in ('framework','scripts')}==p['support_inventory'] and ident(sdk/'VERSION')==p['version'],'Frozen SDK support changed')
    for r in p['runtimes'].values():need(inv.inventory(Path(r['include']))==r['header_inventory'],'Frozen selected runtime changed')
    return p,inv


def child(jobpath):
    """One actual SDK build; parent bounds this entire child to180seconds."""
    j=json.loads(jobpath.read_text());need(j['schema']=='voxshift-entry56-native-child-v1' and toolchain()['source_commit']==TOOLS,'Bound native child required')
    own=Path(j['owned_workspace']).resolve();need(all(Path(j[k]).resolve().is_relative_to(own) for k in ('sdk','project','runtime','depfile')),'Build escaped owned workspace')
    installed=get_include().resolve(strict=True);need(str(installed)==j['automatic_tools_include'],'Automatic tools316 include changed')
    flags=[*j['role_flags'],'-I'+j['runtime'],'-isystem',str(installed),'-fno-fast-math',*j['FP_flags']]
    code=run_mpc_build(Path(j['sdk']),[j['project'],*j['SDK_arguments']],extra_flags=flags,target_flags={'native':['-MD','-MF',j['depfile']]})
    if code:raise SystemExit(code)


def prerequisites(unitpath,vocalpath,rolling_headers):
    u=json.loads(unitpath.read_text());v=json.loads(vocalpath.read_text());vp=json.loads(Path(v['plan']['path']).read_text())
    need(ident(Path(v['plan']['path']))==v['plan'],'Accepted vocal result plan identity changed')
    need(u['schema']=='voxshift-realtime-reentry-report-v1' and u['owned_workspace_removed']
        and u['status']=='all24_current_reentry_controls_passed_both_FP_policies'
        and u['runtime_headers']['source_commit']==ROLLING and u['complete_runtime_header_inventory']==rolling_headers,
        'Strict maintained actual58 unit acceptance and cleanup required; research/tools316 reports are not substitutes')
    need(u['source_sha256'][str((LIVE/'src/LowLatencyVoiceEngine.h').resolve())]==CANDIDATE_SHA
        and len(u['runs'])==2 and {r['contraction'] for r in u['runs']}=={'production','off'}
        and all(r['returncode']==0 and r['result']['passed'] and r['result']['case_count']==24
            and len(r['result']['cases'])==24 and all(c['passed'] for c in r['result']['cases']) for r in u['runs']),
        'Maintained unit candidate/full24-case two-FP matrix differs')
    for source in (ROOT/'tests/test_realtime_reentry.py',ROOT/'tests/realtime_reentry_probe.cpp'):
        need(u['source_sha256'][str(source.resolve())]==sha256(source),'Maintained accepted unit source/probe changed')
    need(v['status']=='full_current70_15_vocals_exact_invariants_and_raw_signals_complete' and not v['interpretation_blocked'] and v['owned_workspace_removed'],
        'Accepted completed current70/15 full vocal result required')
    need(vp['runtime_source_commit']==ROLLING and vp['header_inventory']==rolling_headers and vp['candidate']['sha256']==CANDIDATE_SHA,'Vocal qualifier used different runtime/source')
    return dict(unit=ident(unitpath),unit_runtime_origin='Strict maintained actual58 result plus exact65 header inventory',vocals=ident(vocalpath),vocal_plan=ident(Path(v['plan']['path'])))


def execute(args):
    import resource,signal
    p,inv=preflight(args.plan);need(sha256(args.plan)==args.reviewed_plan_sha,'Root must review exact native56 plan')
    acceptance=prerequisites(args.accepted_unit_result.resolve(),args.accepted_vocal_result.resolve(),p['runtimes']['rolling']['header_inventory'])
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned native56 result required');out.mkdir()
    result=dict(schema='voxshift-entry56-offline-native-result-v1',status='started',plan=ident(args.plan),prerequisites=acceptance,roles={},
        CPU_timing_scored=False,device_action=False,installed_artifact=False,verification_audio_retained=False)
    core=resource.getrlimit(resource.RLIMIT_CORE);previous_alarm=signal.getsignal(signal.SIGALRM);work=None
    def expired(signum,frame):raise TimeoutError('Native56 outer720-second bound expired; remaining roles incomplete')
    resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]));signal.signal(signal.SIGALRM,expired);signal.alarm(720)
    try:
        with audio_workspace() as work:
            result['owned_workspace']=str(work);sdk=work/'sdk';shutil.copytree(p['sdk_snapshot'],sdk)
            runner=work/'native56.py';shutil.copyfile(__file__,runner);need(sha256(runner)==p['recipe']['sha256'],'Owned child runner differs')
            bridge=load(BRIDGE,'native56_existing_role_dependency_proof');runtime_paths={}
            for name,runtime in p['runtimes'].items():
                include=work/('runtime-'+name);shutil.copytree(runtime['include'],include);need(inv.inventory(include)==runtime['header_inventory'],'Actual owned runtime differs');runtime_paths[name]=include
            env=dict(os.environ)
            for variable,folder in [('CLANG_MODULE_CACHE_PATH','clang-cache'),('XDG_CACHE_HOME','xdg-cache'),('TMPDIR','tmp')]:
                directory=work/folder;directory.mkdir();env[variable]=str(directory)
            for spec in ROLES:
                name=spec['id'];renderer=spec['renderer'];runtime=p['runtimes'][renderer];include=runtime_paths[renderer]
                project=work/('project-'+name);shutil.copytree(sdk/'plugins/VoxShift',project)
                roleflags=p['studio_flags'] if renderer=='studio' else p['rolling_flags'];FP=[] if spec['fp']=='default' else ['-ffp-contract=off'];dep=work/(name+'.d')
                job=dict(schema='voxshift-entry56-native-child-v1',owned_workspace=str(work),sdk=str(sdk),project=str(project),runtime=str(include),depfile=str(dep),
                    role_flags=roleflags,FP_flags=FP,SDK_arguments=p['SDK_arguments'],automatic_tools_include=p['automatic_tools_include'])
                jobpath=work/(name+'-job.json');write_json(jobpath,job);argv=[str(sys.executable),'-I','-B',str(runner),'--child',str(jobpath)]
                record=dict(status='build_started',spec=spec,build_argv=argv,job=job,host_checks=[]);result['roles'][name]=record;write_json(out/'result.json',result)
                built=run_case(argv,capture_output=True,text=True,timeout=180,env=env);log=out/(name+'-sdk-build.log');log.write_text(built.stdout+built.stderr)
                record.update(build_returncode=built.returncode,build_log=ident(log));write_json(out/'result.json',result);built.check_returncode()
                commands=[shlex.split(line.strip()[2:]) for line in log.read_text().splitlines() if line.strip().startswith('$ ')]
                actual=[command for command in commands if str(dep) in command];need(len(actual)==1,'One actual native compiler argv required');command=actual[0]
                need('-I'+str(include) in command and '-isystem' in command and p['automatic_tools_include'] in command
                    and '-O2' in command and '-fno-fast-math' in command and not any(x in command for x in ('-Ofast','-ffast-math','-flto')),'Actual native flags/include routing changed')
                need(all(f in command for f in roleflags) and (('-ffp-contract=off' in command)==(spec['fp']=='off')),'Actual renderer/FP composition incomplete')
                role=bridge.Role(name,sdk,include,runtime['source_commit'],tuple(roleflags),p['source_inventory'],runtime['header_inventory'],p['support_inventory'])
                record['dependencies']=bridge.prove_dependencies(dep,role,project_source=project/'src');record['actual_compile_argv']=command
                source_deps=record['dependencies']['actual_dependencies']['source'];need('VoxShift.cpp' in source_deps,'Actual wrapper dependency missing')
                need(('LowLatencyVoiceEngine.h' in source_deps)==(renderer=='rolling'),'Renderer include boundary violated')
                record['Studio_rolling_header_excluded']=renderer=='studio' and 'LowLatencyVoiceEngine.h' not in source_deps
                shutil.copyfile(dep,out/(name+'.d'));library=project/'build/native/voxshift.dylib';host=sdk/'.sdk-tools/host_sim'
                need(library.is_file() and host.is_file(),'Native library/host missing; no skip acceptance')
                metadata=json.loads((project/'build/params.json').read_text())
                record.update(library_sha256=sha256(library),host_sha256=sha256(host),metadata=metadata);write_json(out/'result.json',result)
                need(len(metadata['params'])==14 and metadata['numPrograms']==7 and metadata['programs']==[x['name'] for x in PROGRAMS],
                    'Current native14/seven-program counts or ordered names changed')
                need([x['index'] for x in metadata['params']]==list(range(14))
                    and [x['default'] for x in metadata['params']]==NORMALIZED_DUMP_DEFAULTS,
                    'Actual initial normalized dump serialization/index order changed')
                describe_argv=[str(host),str(library),'describe'];described=run_case(describe_argv,capture_output=True,text=True,timeout=45,env=env)
                record['description']=dict(argv=describe_argv,returncode=described.returncode,stdout=described.stdout,stderr=described.stderr)
                write_json(out/'result.json',result);described.check_returncode()
                description=json.loads(described.stdout);record['description']['result']=description;write_json(out/'result.json',result)
                actual_parameters=[{k:x[k] for k in PARAMETERS[0]} for x in description['params']]
                record['ordered14_ID_and_value_contract_exact']=actual_parameters==PARAMETERS
                record['old13_prefix_exact']=actual_parameters[:13]==PARAMETERS[:13]
                write_json(out/'result.json',result)
                need(record['ordered14_ID_and_value_contract_exact'] and record['old13_prefix_exact'] and description['programs']==PROGRAMS
                    and description['vst']['numParams']==14 and description['vst']['numPrograms']==7,
                    'Actual SDK ordered14 IDs/plain values/old13 prefix/seven preset values changed')
                for cell in HOST_CELLS:
                    command=[str(host),str(library),'test','--seconds','0.3','--sr',str(cell['rate']),'--block',str(cell['block']),'--seed','1234']
                    tested=run_case(command,capture_output=True,text=True,timeout=45,env=env);text=tested.stdout+tested.stderr;hostlog=out/(name+'-'+str(cell['rate'])+'-'+str(cell['block'])+'-host.log');hostlog.write_text(text)
                    matches=re.findall(r'Result:\s+(PASS(?: with warnings)?)\s+\((\d+) passed, (\d+) warnings, (\d+) failures\)',text)
                    row=dict(cell=cell,argv=command,returncode=tested.returncode,log=ident(hostlog),summary=matches[-1] if matches else None)
                    record['host_checks'].append(row);write_json(out/'result.json',result)
                    need(tested.returncode==0 and len(matches)==1 and int(matches[0][3])==0 and 'state round-trip: all 14 parameters restored from the chunk' in text
                        and 'MPC load sequence:' in text and 'prepare: speaker arrangement' in text and '7 program(s)' in text,'Actual SDK host test failed or skipped required state/load/program checks')
                if spec['fp']=='default':
                    verification=project/'scripts/verify_audio.py';need(sha256(verification)==p['verify_script']['sha256'],'Verification script changed')
                    command=[str(sys.executable),'-I','-B',str(verification),'--host',str(host),'--plugin',str(library),'--renderer',renderer,'--expected-neutral-latency',str(p['verification']['expected_neutral_latency'][renderer])]
                    verified=run_case(command,capture_output=True,text=True,timeout=180,env=env);verifylog=out/(name+'-verify.log');verifylog.write_text(verified.stdout+verified.stderr)
                    verification_root=project/'build/verification';reportpath=verification_root/'report.json'
                    record['verification']=dict(argv=command,returncode=verified.returncode,log=ident(verifylog),generated_file_hashes=inv.inventory(verification_root) if verification_root.exists() else {})
                    if reportpath.exists():
                        payload=json.loads(reportpath.read_text());record['verification']['result']=payload;shutil.copyfile(reportpath,out/(name+'-verification.json'))
                    write_json(out/'result.json',result);need(verified.returncode==0 and reportpath.exists(),'Actual production verification failed or missing')
                    need(payload['renderer']==renderer and payload['expected_shifted_latency_samples']==(2048 if renderer=='studio' else 0)
                        and payload['checks'] and all(c['passed'] for c in payload['checks']),'Unmodified functional signal assertions failed')
                    if renderer=='rolling':
                        observed=[x for x in payload['observations'] if x['name']=='stereo pitch independence'];need(len(observed)==1 and observed[0]['required'] is False,'Original independent-note rolling observation missing/relabelled')
                record['status']='native_wrapper_and_applicable_functional_checks_complete';write_json(out/'result.json',result)
                shutil.rmtree(project);record['owned_project_removed']=not project.exists()
            need(preflight(args.plan)[0]==p,'Native source/runtime/support inputs changed during qualification')
            result['status']='four_native_artifacts_twelve_host_cells_and_two_functional_reports_complete'
    except BaseException as error:
        result.update(status='failure_or_incomplete_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,previous_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        result['owned_workspace_removed']=work is not None and not work.exists();write_json(out/'result.json',result)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--child',type=Path)
    sub=parser.add_subparsers(dest='phase');q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    q.add_argument('--accepted-unit-result',type=Path,required=True);q.add_argument('--accepted-vocal-result',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B')
    if args.child:need(args.phase is None,'Child and phase are exclusive');child(args.child)
    else:need(args.phase is not None,'prepare/execute phase required');(prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':main()
