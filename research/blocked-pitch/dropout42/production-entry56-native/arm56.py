"""Thin rolling-only ARM compile adapter over native56 and maintained SDK tools.

Preparation freezes source identities only. Execution builds native/ARM32/ARM64
with run_mpc_build(target=all), proves actual dependencies with Worker41's
existing Role helper, and inspects ARM ELF using the frozen SDK validator.
No device, audio execution, UI, install, signing, network or package retention.
"""
from pathlib import Path
import argparse,importlib.util,json,os,shlex,shutil,signal,sys
from dsp_lab.cpp import get_include,run_mpc_build
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent
NATIVE=HERE/'native56.py'
spec=importlib.util.spec_from_file_location('arm56_native_adapter',NATIVE)
native=importlib.util.module_from_spec(spec);sys.modules[spec.name]=native;spec.loader.exec_module(native)
need=native.need;ident=native.ident
ROOT=native.ROOT;OWN=native.OWN
ARM_RECIPE=ROOT/'evidence/analysis-band70-15k-source01/ARM_COMPILE_PLAN.md'
# Explicit executable remains fixed when this thin adapter is copied to scratch.
ZIG=Path('/Users/cnolet/Documents/New project 2/shared-runtime-dsp/.venv/lib/python3.13/site-packages/ziglang/zig')
ZIG_SHA='90b31f6630e0489bc4f6fd41b70dcfde8fce434636cff15a61d57061b10a4abb'
TARGETS={'arm32':dict(triple='arm-linux-gnueabihf.2.31',cpu='cortex_a17',ELF_class=1,machine=40),
         'arm64':dict(triple='aarch64-linux-gnu.2.31',cpu='cortex_a55',ELF_class=2,machine=183)}


def zig_identity():
    need(ZIG.is_file() and sha256(ZIG)==ZIG_SHA,'Use only exact existing direct Zig executable; no bootstrap')
    std=ZIG.parent/'lib/std/std.zig';need(std.is_file(),'Existing Zig stdlib required')
    version=run_case([str(ZIG),'version'],capture_output=True,text=True,timeout=10)
    need(version.returncode==0 and version.stdout.strip()=='0.13.0','Existing Zig version probe failed; no fallback/bootstrap')
    return dict(executable=ident(ZIG),stdlib_anchor=ident(std),version='0.13.0')


def accepted_native(path,plan):
    result=json.loads(path.read_text())
    need(result['status']=='four_native_artifacts_twelve_host_cells_and_two_functional_reports_complete'
         and result['owned_workspace_removed'] and result['plan']==ident(plan),'Complete bound native qualification required')
    need(set(result['roles'])=={r['id'] for r in native.ROLES},'Four native renderer/arithmetic roles required')
    for name,role in result['roles'].items():
        need(role['status']=='native_wrapper_and_applicable_functional_checks_complete'
             and role['ordered14_ID_and_value_contract_exact'] and role['old13_prefix_exact']
             and len(role['host_checks'])==3 and all(c['returncode']==0 and c['summary']==['PASS','20','0','0'] for c in role['host_checks']),
             'Accepted native metadata/state/host evidence incomplete')
        used='LowLatencyVoiceEngine.h' in role['dependencies']['actual_dependencies']['source']
        need(used==name.startswith('rolling-'),'Studio must exclude edited header, rolling must include it')
    return result


def prepare(args):
    p,inv=native.preflight(args.native_plan.resolve());accepted_native(args.accepted_native_result.resolve(),args.native_plan.resolve())
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned ARM56 plan required');out.mkdir()
    plan=dict(schema='voxshift-entry56-arm-compile-plan-v1',status='frozen_not_built',recipe=ident(__file__),native_adapter=ident(NATIVE),
        native_plan=ident(args.native_plan),accepted_native_result=ident(args.accepted_native_result),ARM_recipe=ident(ARM_RECIPE),
        tools=toolchain(),python=ident(sys.executable),zig=zig_identity(),renderer='rolling',FP='production_default',
        runtime=p['runtimes']['rolling'],source_inventory=p['source_inventory'],rolling_flags=p['rolling_flags'],
        SDK_arguments=['--target','all','--toolchain','zig','--native-toolchain','system','--zig',str(ZIG),
            '--no-presets','--no-ui','--no-validate','--mac-sign','none','--win-sign','none','--verbose'],
        targets=TARGETS,native_contract=p['wrapper_contract'],
        omission='No extra Studio ARM build: accepted native actual dependency proof excludes changed2cd header for ordinary Studio',
        policies=dict(compiler='SDK-O2 plus-fno-fast-math; full32 rolling definitions/heap1; no TEST/OBSERVE or fastmath/LTO',
            includes='Explicit selected rolling58 runtime-I and automatictools316-isystem; prove actualdependencies for all3 targets',
            metadata='Current14 ordered realIDs/plainvalues/old13/sevenpresets via native SDK describe; no13-count stale recipe',
            ELF='Frozen SDK Elf reader; ARM32 class1/machine40, ARM64 class2/machine183, littleendianET_DYN and definedexportVSTPluginMain',
            caches='DSP Lab owned workspace for Zig global/local, clang/module, XDG and temporary output; PIP_NO_INDEX1',
            restrictions='No dependency install/bootstrap/network/ARMexecution/device/install/restart/UI/signing/default/pin/production edits',
            interpretation='Compilation and ELF/dependency proofs only; not hardware loading, quality, callback/deadline/zero-miss/listening acceptance'),
        bounds=dict(outer_seconds=600,SDK_child_seconds=540,serial=True),
        cleanup='All SDK/project/runtime copies, artifacts and compiler caches removed with DSP Lab workspace; retain plan/source identities, logs, depfiles, ELF facts and artifact hashes')
    shutil.copyfile(__file__,out/'arm56.used.py');write_json(out/'plan.json',plan);print(json.dumps(ident(out/'plan.json')))


def preflight(path):
    p=json.loads(path.read_text());need(p['schema']=='voxshift-entry56-arm-compile-plan-v1' and p['recipe']==ident(__file__)
        and p['native_adapter']==ident(NATIVE) and p['tools']==toolchain() and p['zig']==zig_identity(),'Exact reviewed ARM56 tools/recipe required')
    for item in (p['native_plan'],p['accepted_native_result'],p['ARM_recipe'],p['python']):need(ident(item['path'])==item,'Bound ARM56 input changed: '+item['path'])
    np,inv=native.preflight(Path(p['native_plan']['path']));accepted_native(Path(p['accepted_native_result']['path']),Path(p['native_plan']['path']))
    need(p['rolling_flags']==np['rolling_flags'] and p['runtime']==np['runtimes']['rolling'] and p['source_inventory']==np['source_inventory']
        and p['targets']==TARGETS and p['native_contract']==np['wrapper_contract'],'ARM56 renderer/source/ABI composition differs')
    return p,np,inv


def child(path):
    j=json.loads(path.read_text());need(j['schema']=='voxshift-entry56-arm-child-v1' and toolchain()['source_commit']==native.TOOLS,'Bound ARM56 child required')
    own=Path(j['owned_workspace']).resolve();need(all(Path(j[k]).resolve().is_relative_to(own) for k in ('sdk','project','runtime'))
        and all(Path(p).resolve().is_relative_to(own) for p in j['depfiles'].values()),'ARM build escaped workspace')
    need(sha256(ZIG)==ZIG_SHA and Path(j['zig']).resolve()==ZIG.resolve(),'Existing direct Zig identity changed')
    flags=[*j['rolling_flags'],'-I'+j['runtime'],'-isystem',str(get_include().resolve(strict=True)),'-fno-fast-math']
    code=run_mpc_build(Path(j['sdk']),[j['project'],*j['SDK_arguments']],extra_flags=flags,
        target_flags={target:['-MD','-MF',dep] for target,dep in j['depfiles'].items()})
    if code:raise SystemExit(code)


def execute(args):
    import resource
    p,np,inv=preflight(args.plan);need(sha256(args.plan)==args.reviewed_plan_sha,'Review exact ARM56 plan before execution')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned ARM56 output required');out.mkdir()
    result=dict(schema='voxshift-entry56-arm-compile-result-v1',status='started',plan=ident(args.plan),targets={},
        device_action=False,ARM_executed=False,CPU_timing_scored=False,package_retained=False)
    prior=signal.getsignal(signal.SIGALRM);core=resource.getrlimit(resource.RLIMIT_CORE);work=None
    def expired(signum,frame):raise TimeoutError('ARM56 outer600-second compile-only bound expired')
    signal.signal(signal.SIGALRM,expired);signal.alarm(600);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        with audio_workspace() as work:
            result['owned_workspace']=str(work);sdk=work/'sdk';shutil.copytree(np['sdk_snapshot'],sdk)
            project=work/'project-rolling';shutil.copytree(sdk/'plugins/VoxShift',project)
            include=work/'runtime-rolling';shutil.copytree(p['runtime']['include'],include)
            need(inv.inventory(include)==p['runtime']['header_inventory'],'Owned ARM runtime differs')
            for source in (Path(__file__),NATIVE):shutil.copyfile(source,work/source.name)
            deps={t:work/(t+'.d') for t in ('native','arm32','arm64')}
            job=dict(schema='voxshift-entry56-arm-child-v1',owned_workspace=str(work),sdk=str(sdk),project=str(project),runtime=str(include),
                depfiles={k:str(v) for k,v in deps.items()},zig=str(ZIG),rolling_flags=p['rolling_flags'],SDK_arguments=p['SDK_arguments'])
            jobpath=work/'job.json';write_json(jobpath,job);env=dict(os.environ,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONDONTWRITEBYTECODE='1')
            for variable,folder in [('ZIG_GLOBAL_CACHE_DIR','zig-global'),('ZIG_LOCAL_CACHE_DIR','zig-local'),('CLANG_MODULE_CACHE_PATH','clang-cache'),('XDG_CACHE_HOME','xdg-cache'),('TMPDIR','tmp')]:
                directory=work/folder;directory.mkdir();env[variable]=str(directory)
            argv=[str(sys.executable),'-I','-B',str(work/'arm56.py'),'--child',str(jobpath)]
            result.update(build_argv=argv,job=job);write_json(out/'result.json',result)
            built=run_case(argv,capture_output=True,text=True,timeout=540,env=env);log=out/'SDK-build.log';log.write_text(built.stdout+built.stderr)
            result.update(build_returncode=built.returncode,build_log=ident(log));write_json(out/'result.json',result);built.check_returncode()
            commands=[shlex.split(line.strip()[2:]) for line in log.read_text().splitlines() if line.strip().startswith('$ ')]
            bridge=native.load(native.BRIDGE,'arm56_existing_dependency_proof')
            role=bridge.Role('rolling-default',sdk,include,p['runtime']['source_commit'],tuple(p['rolling_flags']),p['source_inventory'],p['runtime']['header_inventory'],np['support_inventory'])
            validator=native.load(sdk/'scripts/validate.py','arm56_frozen_SDK_ELF_reader')
            # Retain every compiled target's available facts before any
            # architecture/flag/dependency acceptance assertion.
            for target,dep in deps.items():
                actual=[cmd for cmd in commands if str(dep) in cmd];record=dict(actual_compile_candidates=actual);result['targets'][target]=record
                if len(actual)==1:record['actual_compile_argv']=actual[0]
                if dep.exists():shutil.copyfile(dep,out/(target+'.d'));record['retained_depfile']=ident(out/(target+'.d'))
                candidates=list((project/'build').rglob('voxshift'+('.dylib' if target=='native' else '-'+target+'.so')))
                record['artifact_candidates']=[str(x) for x in candidates]
                if len(candidates)==1:
                    artifact=candidates[0];record['artifact']=ident(artifact)
                    if target in TARGETS:
                        elf=validator.Elf(artifact.read_bytes());exports=[n for n,binding,defined in elf.dynamic_symbols() if n=='VSTPluginMain' and defined and binding in (1,2)]
                        record['ELF']=dict(ELF_class=elf.cls,machine=elf.e_machine,type=elf.e_type,little_endian=elf.little,VSTPluginMain_exports=len(exports),needed=elf.needed(),required_versions=elf.required_versions())
                write_json(out/'result.json',result)
            metadata=json.loads((project/'build/params.json').read_text());result['metadata']=metadata;write_json(out/'result.json',result)
            described=run_case([str(sdk/'.sdk-tools/host_sim'),str(project/'build/native/voxshift.dylib'),'describe'],capture_output=True,text=True,timeout=30,env=env)
            result['description']=dict(returncode=described.returncode,stdout=described.stdout,stderr=described.stderr);write_json(out/'result.json',result)
            for target,dep in deps.items():
                record=result['targets'][target];need(len(record['actual_compile_candidates'])==1,'One actual compiler invocation per ARM56 target required')
                cmd=record['actual_compile_argv']
                need('-I'+str(include) in cmd and '-isystem' in cmd and str(get_include().resolve(strict=True)) in cmd
                    and all(f in cmd for f in p['rolling_flags']) and '-O2' in cmd and '-fno-fast-math' in cmd
                    and not any(f in cmd for f in ('-Ofast','-ffast-math','-flto','-ffp-contract=off')),'Actual ARM56 flags/runtime differ')
                if target in TARGETS:
                    t=TARGETS[target];need(cmd[0]==str(ZIG) and '-target' in cmd and t['triple'] in cmd and '-mcpu='+t['cpu'] in cmd,'Actual ARM CPU/triple differs')
                record['dependencies']=bridge.prove_dependencies(dep,role,project_source=project/'src')
                need('LowLatencyVoiceEngine.h' in record['dependencies']['actual_dependencies']['source'],'Rolling edited header missing from actual target')
                need(len(record['artifact_candidates'])==1,'Exactly one actual artifact per target required')
                if target in TARGETS:
                    elf=record['ELF'];need(elf['ELF_class']==TARGETS[target]['ELF_class'] and elf['machine']==TARGETS[target]['machine']
                        and elf['type']==3 and elf['little_endian'] and elf['VSTPluginMain_exports']==1,'Wrong ARM ELF identity or exported entry')
                write_json(out/'result.json',result)
            need(len(metadata['params'])==14 and metadata['numPrograms']==7 and metadata['programs']==[x['name'] for x in native.PROGRAMS]
                and [x['index'] for x in metadata['params']]==list(range(14)) and [x['default'] for x in metadata['params']]==native.NORMALIZED_DUMP_DEFAULTS,'Current native14/seven contract differs')
            described.check_returncode()
            description=json.loads(described.stdout);actual=[{k:x[k] for k in native.PARAMETERS[0]} for x in description['params']]
            need(actual==native.PARAMETERS and actual[:13]==native.PARAMETERS[:13] and description['programs']==native.PROGRAMS
                and description['vst']['numParams']==14 and description['vst']['numPrograms']==7,'Actual ordered14 IDs/old13/plain values/presets differ')
            need(preflight(args.plan)[0]==p,'ARM56 source/support/runtime changed during compilation')
            result['status']='rolling_native_ARM32_ARM64_compile_ELF_dependency_and14_contract_complete'
    except BaseException as error:
        result.update(status='failure_or_incomplete_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,prior);resource.setrlimit(resource.RLIMIT_CORE,core)
        result['owned_workspace_removed']=work is not None and not work.exists();write_json(out/'result.json',result)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--child',type=Path);sub=parser.add_subparsers(dest='phase')
    q=sub.add_parser('prepare');q.add_argument('--native-plan',required=True,type=Path);q.add_argument('--accepted-native-result',required=True,type=Path);q.add_argument('--output',required=True,type=Path)
    q=sub.add_parser('execute');q.add_argument('--plan',required=True,type=Path);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',required=True,type=Path)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B')
    if args.child:need(args.phase is None,'Child and phase exclusive');child(args.child)
    else:need(args.phase is not None,'prepare/execute required');(prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':main()
