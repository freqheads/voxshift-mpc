"""Compile-only actual-active-member34 witnesses; this recipe runs no witness."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace, run_case
_spec=importlib.util.spec_from_file_location('blocked34_common',Path(__file__).with_name('common34.py'))
_common=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_common)
OUT,prepared,ident,source_map,dependencies=(_common.OUT,_common.prepared,_common.ident,_common.source_map,_common.dependencies)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--contraction',choices=('production','off'),required=True)
    parser.add_argument('--root-authorized-compile-only',action='store_true',required=True)
    args=parser.parse_args();stage='witness-'+args.contraction;context=prepared(stage)
    build_path=OUT/'build34.json';build=json.loads(build_path.read_text())
    release=json.loads((OUT/'execution-release34.json').read_text())
    if ident(build_path)!=release.get('admitted_build34') or build.get('status')!='built_candidate_only_no_audio_no_timing' or not build.get('bindings_unchanged') or build['after']!=context:
        # The release stage set may expand between build and witness. prepared()
        # returns only bound source/runtime/compiler state, not the release body.
        raise ValueError('Root-admitted matching candidate34 build required before witness compiles')
    candidate=build['candidate34']
    if candidate['source14']!=context['candidate_source14'] or candidate['definitions']!=context['definitions28']:
        raise ValueError('Actual built candidate source/composition differs')
    for relative,digest in candidate['binaries'].items():
        if sha256(Path(candidate['path'])/relative)!=digest: raise ValueError('Built candidate34 library changed')
    receipt=OUT/('witness-build34-'+args.contraction+'.json')
    if receipt.exists(): raise FileExistsError(receipt)
    destination=OUT/'witness-binaries';destination.mkdir(exist_ok=True)
    record={'schema':'voxshift-blocked34-actual-active-member-build-v1','status':'building_not_executed',
        'contraction':args.contraction,'before':context,'sdk_build34':ident(build_path),'builder':ident(__file__),
        'source':ident(OUT/'fixtures/engine34.cpp'),'allocation_hooks':context['plan']['allocation_hooks'],'builds':{},
        'future_run_contract':{'frames':11025,'rate':44100,'floats_per_frame':10,'bytes':441000,
            'layout':['periodicL','periodicR','innovationL','innovationR','wetL','wetR','dryL','dryR','left','right'],
            'normal_exit':0,'forced_allocation_exit':23,'cross_role_wet_bits_required':False,
            'required':'Actual active adaptive fullRange type/layout/state/phase/clock/activity and reset/storage/allocation proof; own-stream and complete-consumer numeric gates are separately authorized, not claimed by compiling.'}}
    write_json(receipt,record);cache=None;old_cache={key:os.environ.get(key) for key in ('ZIG_GLOBAL_CACHE_DIR','ZIG_LOCAL_CACHE_DIR')}
    try:
        with audio_workspace() as cache:
            os.environ['ZIG_GLOBAL_CACHE_DIR']=str(cache/'zig-global');os.environ['ZIG_LOCAL_CACHE_DIR']=str(cache/'zig-local')
            specs=[('baseline32',context['baseline32'],5,False),('candidate34',candidate,6,False),('candidate34-forced',candidate,6,True)]
            for role,project,selector,forced in specs:
                root=Path(project['path'])/'src';expected=context['candidate_source14'] if selector==6 else context['baseline32']['source14']
                if source_map(root)!=expected: raise ValueError('Actual SDK member witness source14 changed')
                include=get_include() if selector==6 else Path(context['plan']['baseline_runtime30_include'])
                for target in ('native','arm64'):
                    prefix=[context['legacy']['native_cxx_launch']] if target=='native' else [context['zig_python_launch'],'-m','ziglang','c++','-target','aarch64-linux-gnu.2.31','-mcpu=cortex_a55']
                    binary=destination/(role+'-'+args.contraction+'-'+target);dep=cache/(role+'-'+target+'.d')
                    definitions=project['definitions']
                    if len(definitions)!=28 or definitions['VOXSHIFT_RESEARCH_PITCH_BACKEND']!=selector or definitions['VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT']!=1:
                        raise ValueError('Actual full28 selector5/6 snapshot1 roles required')
                    flags=['-std=c++17','-O2',*(['-ffp-contract=off'] if args.contraction=='off' else []),
                        '-I'+str(include),'-I'+str(root),'-I'+str(Path(context['plan']['allocation_hooks']['path']).parent),
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_BLOCKED34_EXPECT_SELECTOR='+str(selector),
                        '-DVOXSHIFT_LIFECYCLE_FORCE_ALLOCATION='+str(int(forced)),
                        *['-D'+key+'='+str(value) for key,value in definitions.items()]]
                    command=prefix+flags+['-MD','-MF',str(dep),str(OUT/'fixtures/engine34.cpp'),'-o',str(binary)]
                    entry={'argv':command,'actual_sdk_role':role,'target':target,'source14':expected,'definitions28':definitions,
                        'runtime_role':'published32' if selector==6 else 'published30','forced_allocation_positive_control':forced}
                    record['builds'][role+'-'+target]=entry;write_json(receipt,record)
                    ran=run_case(command,capture_output=True,text=True,timeout=240)
                    entry.update(actual_completed_process_args=list(ran.args),returncode=ran.returncode,stdout=ran.stdout,stderr=ran.stderr)
                    write_json(receipt,record);ran.check_returncode()
                    if not binary.is_file() or not dep.is_file():
                        raise ValueError('Successful witness compile requires both binary and dependency file')
                    entry['binary']=ident(binary)
                    saved=OUT/(role+'-'+args.contraction+'-'+target+'.d');saved.write_bytes(dep.read_bytes())
                    entry['dependency_file']=ident(saved);entry['compiled_dependencies']=dependencies(dep,root,include,selector==6,
                        (context['plan']['allocation_hooks']['path'],OUT/'fixtures/engine34.cpp'))
                    write_json(receipt,record)
        record['after']=prepared(stage);record['bindings_unchanged']=record['before']==record['after']
        if not record['bindings_unchanged']: raise ValueError('Actual witness source/runtime/compiler binding changed')
        record['status']='built_actual_active_member_witnesses_not_executed'
    except BaseException as error:
        record.update(status='failed_retained',error=repr(error));raise
    finally:
        for key,value in old_cache.items():
            if value is None: os.environ.pop(key,None)
            else: os.environ[key]=value
        record['owned_compiler_cache_removed']=cache is not None and not cache.exists()
        record['retained_artifacts_reason']='Witness executables retained only for separately authorized execution; no witness or target execution by this recipe.'
        write_json(receipt,record)


if __name__=='__main__': main()
