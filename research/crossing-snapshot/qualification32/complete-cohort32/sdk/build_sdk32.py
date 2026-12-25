"""Prospective candidate-only SDK32 build. DO NOT RUN during the quiet hold."""
from pathlib import Path
import contextlib
import importlib.util
import json
import os
import shutil
import sys
from dsp_lab.cpp import run_mpc_build
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace

OUT=Path(__file__).resolve().parent
Q=Path('/private/tmp/voxshift-interleave30-qualification')


def prepared32():
    plan=json.loads((OUT/'preparation32.json').read_text())
    row=plan['reused_builder']
    if sha256(row['path'])!=row['sha256']:raise ValueError('Reviewed30 builder changed')
    spec=importlib.util.spec_from_file_location('snapshot32_reused_sdk30_builder',row['path'])
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    binding,package,headers,versions=old.prepared()
    if old.ident(Q/'source-binding30.json')!=plan['runtime']['binding']:
        raise ValueError('Exact frozen30 compiler/SDK/header binding required')
    if old.ident(Q/'build30.json')!=plan['actual_build30']:
        raise ValueError('Actual prior three-role build receipt changed')
    build30=json.loads((Q/'build30.json').read_text())
    expected=dict(binding['source_files']['current'])
    expected['AdaptiveVoiceTracker.h']=plan['snapshot32']['header_sha256']
    payload=OUT/plan['snapshot32']['candidate_source14']
    if len(expected)!=14 or old.source_map(payload)!=expected:
        raise ValueError('Expected exact source14 plus immutable snapshot32 header')
    for key in ('patch','whole_engine_summary'):
        if old.ident(plan['snapshot32'][key]['path'])!=plan['snapshot32'][key]:
            raise ValueError('Validated snapshot32 lineage changed')
    selected=json.loads((OUT/'composition32-candidate.json').read_text())
    if len(selected)!=28 or selected!=dict(binding['definitions']['candidate'],
            VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT=1):
        raise ValueError('Only snapshot1 may be added to recorded full27 selector5')
    for role,source_role in (('candidate','current'),('quality_reference','original17')):
        project=build30['projects'][role]
        if (project['source14']!=binding['source_files'][source_role] or
                old.source_map(Path(project['path'])/'src')!=project['source14'] or
                project['definitions']!=binding['definitions'][role]):
            raise ValueError('Reused actual baseline/quality role changed')
        for relative,digest in project['binaries'].items():
            if sha256(Path(project['path'])/relative)!=digest:
                raise ValueError('Reused actual30 library changed')
    anchor=plan['roles']['historical17_anchor']
    if old.ident(anchor['path'])!={k:anchor[k] for k in ('path','sha256')}:
        raise ValueError('Historical17 build identity changed')
    original17=json.loads(Path(anchor['path']).read_text())
    if (original17['dsp_lab']['source_commit']!=anchor['runtime_pin'] or
            original17['projects']['reference']['source_headers']!=binding['source_files']['original17'] or
            original17['definitions']!=[k+'='+str(v) for k,v in binding['definitions']['quality_reference'].items()]):
        raise ValueError('Historical17 source/COMMON5/runtime role changed')
    if old.ident(plan['execution_manifest30']['path'])!=plan['execution_manifest30']:
        raise ValueError('Actual30 execution manifest changed')
    execution=json.loads(Path(plan['execution_manifest30']['path']).read_text())
    probe_row=execution['build_receipts']['probe-production']
    if old.ident(probe_row['path'])!=probe_row:raise ValueError('Actual30 probe receipt changed')
    probe=json.loads(Path(probe_row['path']).read_text())
    if (probe['kind']!='probe' or probe['contraction']!='production' or probe['dsp_lab']!=package or
            probe['sdk_build']!=old.ident(Q/'build30.json') or set(probe['builds'])!={'probe-native','probe-arm64'}):
        raise ValueError('Existing published30 ABI2 probe roles differ')
    if old.ident(probe['source']['path'])!=probe['source']:
        raise ValueError('Existing production30 probe source changed')
    for row in probe['builds'].values():
        if row['returncode']!=0 or old.ident(row['binary']['path'])!=row['binary']:
            raise ValueError('Actual production30 probe binary changed')
    return old,binding,package,headers,versions,build30,selected,expected,plan


def main():
    old,binding,package,headers,versions,build30,selected,expected,plan=prepared32()
    receipt=OUT/'build32.json'
    if receipt.exists():raise FileExistsError(receipt)
    project=OUT/'projects32/candidate32';project.mkdir(parents=True,exist_ok=False)
    shutil.copytree(OUT/plan['snapshot32']['candidate_source14'],project/'src')
    shutil.copyfile(Q/'plugin.json',project/'plugin.json')
    sdk=OUT/'sdk/candidate32';sdk.mkdir(parents=True,exist_ok=False)
    for relative,target in binding['sdk_source_links'].items():
        prefix='sdk/candidate/'
        if not relative.startswith(prefix):continue
        link=sdk/relative[len(prefix):];link.parent.mkdir(parents=True,exist_ok=True)
        link.symlink_to(target,target_is_directory=Path(target).is_dir())
    helper=binding['external_source_files']['sdk_host_helper']
    helper_out=sdk/'.sdk-tools/host_sim';helper_out.parent.mkdir(exist_ok=False)
    shutil.copy2(helper['path'],helper_out);os.utime(helper_out,None)
    if sha256(helper_out)!=helper['sha256'] or helper_out.stat().st_mtime<(sdk/'scripts/host-sim/host_sim.cpp').stat().st_mtime:
        raise ValueError('Bound metadata helper would change or rebuild')
    (OUT/'dependencies').mkdir(exist_ok=False)
    arguments=[str(project),'--target','arm64','--toolchain','zig','--native-toolchain','system',
        '--zig',sys.executable,'--no-presets','--no-ui','--no-validate','--verbose']
    extra=['-D'+k+'='+str(v) for k,v in selected.items()]
    target_flags={t:['-MD','-MF',str(OUT/'dependencies'/('candidate32-'+t+'.d'))] for t in ('native','arm64')}
    execution=json.loads(Path(plan['execution_manifest30']['path']).read_text())
    probe_row=execution['build_receipts']['probe-production']
    probe=json.loads(Path(probe_row['path']).read_text())
    record={'schema':'voxshift-snapshot32-sdk-build-v1','status':'building_candidate_only',
        'dsp_lab':package,'shared_headers':headers,'compiler_files':binding['compiler_files'],
        'tool_versions':versions,'source_binding30':old.ident(Q/'source-binding30.json'),
        'preparation32':old.ident(OUT/'preparation32.json'),'builder':old.ident(__file__),
        'composition32':old.ident(OUT/'composition32-candidate.json'),
        'baseline30':{'reused':True,'actual_build':old.ident(Q/'build30.json'),'actual_role':'candidate','project':build30['projects']['candidate']},
        'quality_reference30':{'reused':True,'actual_build':old.ident(Q/'build30.json'),'actual_role':'quality_reference','project':build30['projects']['quality_reference']},
        'historical17_anchor':{'identity':plan['roles']['historical17_anchor'],
            'actual_role':'reference','actual_metadata':json.loads(Path(plan['roles']['historical17_anchor']['path']).read_text())},
        'reused_probe30':{'receipt':probe_row,'builds':probe['builds'],'source':probe['source'],
            'action':'Reused actual production ABI2 binaries, not rebuilt or run by this recipe.'},
        'candidate32':{'path':str(project),'source14':expected,'definitions':selected,
            'sdk_view':str(sdk),'sdk_arguments':arguments,'extra_flags':extra,'target_flags':target_flags,
            'sdk_metadata_helper':old.ident(helper_out)},
        'capture_tooling':'No ArtifactSnapshot31 dependency selected or imported; compiled runtime remains published30.'}
    write_json(receipt,record)
    cache_scope=None
    try:
        log_path=OUT/'candidate32-build.log'
        with audio_workspace() as cache_scope:
            os.environ['ZIG_GLOBAL_CACHE_DIR']=str(cache_scope/'zig-global')
            os.environ['ZIG_LOCAL_CACHE_DIR']=str(cache_scope/'zig-local')
            with log_path.open('w') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
                code=run_mpc_build(sdk,arguments,extra_flags=extra,target_flags=target_flags)
        record['candidate32'].update(returncode=code,build_log=old.ident(log_path))
        if code:raise RuntimeError('Candidate32 SDK build failed')
        binaries=[p for p in (project/'build').rglob('*') if p.is_file() and p.suffix in ('.dylib','.so')]
        if len(binaries)!=2:raise ValueError('Exactly one native and one ARM library required')
        record['candidate32']['binaries']={str(p.relative_to(project)):sha256(p) for p in sorted(binaries)}
        baseline_params=Path(build30['projects']['candidate']['path'])/'build/params.json'
        actual_params=project/'build/params.json'
        before,after=json.loads(baseline_params.read_text()),json.loads(actual_params.read_text())
        if before!=after or len(after['params'])!=13 or after['numPrograms']!=7:
            raise ValueError('Original metadata parameter/program contract changed')
        record['metadata_contract']={'baseline':old.ident(baseline_params),'candidate':old.ident(actual_params),
            'complete_dump_equal':True,'parameters':13,'programs':7,
            'declared_source_IDs':plan['native_contract_source']['parameter_ids'],
            'unchanged_wrapper_source':{'path':str(project/'src/VoxShift.cpp'),'sha256':sha256(project/'src/VoxShift.cpp')},
            'native_ID_and_state_roundtrip_proven':False,'limit':'id:null dump does not verify native ID strings or saved-state behavior.'}
        if old.source_map(project/'src')!=expected:raise ValueError('Compiled source14 changed')
        prepared32()
        record['status']='built_candidate_only_no_audio_no_timing'
    except BaseException as error:
        record.update(status='failed_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        record['owned_compiler_cache_removed']=cache_scope is None or not cache_scope.exists()
        record['retained_artifacts_reason']='Candidate SDK libraries/project metadata remain for separately authorized follow-up; reused old projects untouched.'
        write_json(receipt,record)


if __name__=='__main__':main()
