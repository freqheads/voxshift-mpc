"""Candidate-only SDK34 build recipe; pending32 binding fails before any compiler."""
import contextlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace
_spec=importlib.util.spec_from_file_location('blocked34_common',Path(__file__).with_name('common34.py'))
_common=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_common)
OUT,prepared,ident,source_map,dependencies=(_common.OUT,_common.prepared,_common.ident,_common.source_map,_common.dependencies)


def main():
    if sys.argv[1:]!=['--root-authorized-build-only']: raise SystemExit('Root build authorization required')
    context=prepared('sdk-build');plan=context['plan'];legacy=context['legacy']
    receipt=OUT/'build34.json'
    if receipt.exists(): raise FileExistsError(receipt)
    project=OUT/'projects34/candidate34';project.mkdir(parents=True,exist_ok=False)
    shutil.copytree(OUT/plan['candidate_source14'],project/'src');shutil.copyfile(plan['plugin_json'],project/'plugin.json')
    sdk=OUT/'sdk/candidate34';sdk.mkdir(parents=True,exist_ok=False)
    for relative,target in legacy['sdk_source_links'].items():
        prefix='sdk/candidate/'
        if relative.startswith(prefix):
            link=sdk/relative[len(prefix):];link.parent.mkdir(parents=True,exist_ok=True)
            link.symlink_to(target,target_is_directory=Path(target).is_dir())
    helper=legacy['external_source_files']['sdk_host_helper'];helper_out=sdk/'.sdk-tools/host_sim'
    helper_out.parent.mkdir(exist_ok=False);shutil.copy2(helper['path'],helper_out);os.utime(helper_out,None)
    if sha256(helper_out)!=helper['sha256'] or helper_out.stat().st_mtime<(sdk/'scripts/host-sim/host_sim.cpp').stat().st_mtime:
        raise ValueError('Bound metadata helper would change or rebuild')
    (OUT/'dependencies').mkdir(exist_ok=False)
    arguments=[str(project),'--target','arm64','--toolchain','zig','--native-toolchain','system',
        '--zig',context['zig_python_launch'],'--no-presets','--no-ui','--no-validate','--verbose']
    flags=['-D'+key+'='+str(value) for key,value in context['definitions28'].items()]
    target_flags={target:['-MD','-MF',str(OUT/'dependencies'/('candidate34-'+target+'.d'))] for target in ('native','arm64')}
    record={'schema':'voxshift-blocked34-sdk-build-v1','status':'building_candidate_only','before':context,
        'builder':ident(__file__),'baseline32':{'reused_actual_library_role':True,'build':context['baseline_build32'],'project':context['baseline32']},
        'candidate34':{'path':str(project),'source14':context['candidate_source14'],'definitions':context['definitions28'],
            'sdk_view':str(sdk),'sdk_arguments':arguments,'extra_flags':flags,'target_flags':target_flags,'sdk_metadata_helper':ident(helper_out)},
        'scope':'SDK native+A55 builds and ordinary metadata dump only; no audio, host qualification, witness execution or timing.'}
    write_json(receipt,record);cache=None;old_cache={key:os.environ.get(key) for key in ('ZIG_GLOBAL_CACHE_DIR','ZIG_LOCAL_CACHE_DIR')}
    try:
        log_path=OUT/'candidate34-build.log'
        with audio_workspace() as cache:
            os.environ['ZIG_GLOBAL_CACHE_DIR']=str(cache/'zig-global');os.environ['ZIG_LOCAL_CACHE_DIR']=str(cache/'zig-local')
            with log_path.open('w') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
                code=run_mpc_build(sdk,arguments,extra_flags=flags,target_flags=target_flags)
        record['candidate34'].update(returncode=code,build_log=ident(log_path))
        if code!=0: raise RuntimeError('Candidate34 SDK build failed or returned no exact exit code')
        binaries=[p for p in (project/'build').rglob('*') if p.is_file() and p.suffix in ('.dylib','.so')]
        if len(binaries)!=2: raise ValueError('Exactly one native and one ARM library required')
        record['candidate34']['binaries']={str(p.relative_to(project)):sha256(p) for p in sorted(binaries)}
        record['candidate34']['compiled_dependencies']={target:dependencies(OUT/'dependencies'/('candidate34-'+target+'.d'),project/'src',get_include(),True) for target in ('native','arm64')}
        before=Path(context['baseline32']['path'])/'build/params.json';after=project/'build/params.json'
        previous,actual=json.loads(before.read_text()),json.loads(after.read_text())
        if previous!=actual or len(actual['params'])!=13 or actual['numPrograms']!=7: raise ValueError('Original13-parameter/7-program metadata differs')
        record['metadata_contract']={'baseline32':ident(before),'candidate34':ident(after),'complete_dump_equal':True,
            'parameters':13,'programs':7,'source_contract':plan['native_contract_source'],'native_ID_or_state_roundtrip_proven':False}
        if source_map(project/'src')!=context['candidate_source14']: raise ValueError('Compiled candidate source14 changed')
        record['after']=prepared('sdk-build');record['bindings_unchanged']=record['before']==record['after']
        if not record['bindings_unchanged']: raise ValueError('Actual source/compiler/runtime binding changed')
        record['status']='built_candidate_only_no_audio_no_timing'
    except BaseException as error:
        record.update(status='failed_retained',error=repr(error));raise
    finally:
        for key,value in old_cache.items():
            if value is None: os.environ.pop(key,None)
            else: os.environ[key]=value
        record['owned_compiler_cache_removed']=cache is not None and not cache.exists()
        record['retained_artifacts_reason']='Candidate SDK libraries and project metadata only for separately authorized follow-up; old SDK32 artifacts unchanged.'
        write_json(receipt,record)


if __name__=='__main__': main()
