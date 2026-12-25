"""Prospective compile-only actual-member witnesses. No target execution here."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace
from build_sdk32 import OUT,Q,prepared32


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--contraction',choices=('production','off'),required=True)
    args=parser.parse_args()
    old,binding,package,headers,versions,build30,selected,expected,plan=prepared32()
    build_path=OUT/'build32.json';build=json.loads(build_path.read_text())
    if build.get('status')!='built_candidate_only_no_audio_no_timing' or build['dsp_lab']!=package:
        raise ValueError('Matching completed candidate32 SDK build required')
    if build['candidate32']['definitions']!=selected or build['candidate32']['source14']!=expected:
        raise ValueError('Candidate SDK definitions/source changed')
    for relative,digest in build['candidate32']['binaries'].items():
        if sha256(Path(build['candidate32']['path'])/relative)!=digest:raise ValueError('Built candidate library changed')
    manifest_row=plan['execution_manifest30']
    if old.ident(manifest_row['path'])!=manifest_row:raise ValueError('Actual30 execution source closure changed')
    prior=json.loads(Path(manifest_row['path']).read_text())
    hook=Q/'fixtures/realtime_lifecycle_probe.cpp'
    if sha256(hook)!=prior['compiled_dependencies']['files'][str(hook)]:
        raise ValueError('Actual compiled30 allocation-hook fixture changed')
    receipt=OUT/('witness-build32-'+args.contraction+'.json')
    if receipt.exists():raise FileExistsError(receipt)
    source=OUT/'fixtures/engine32.cpp'
    record={'schema':'voxshift-snapshot32-actual-member-build-v1','status':'building_not_executed',
        'contraction':args.contraction,'dsp_lab':package,'shared_headers':headers,
        'compiler_files':binding['compiler_files'],'tool_versions':versions,
        'source':old.ident(source),'allocation_hooks':old.ident(hook),
        'sdk_build32':old.ident(build_path),'actual_sdk_build30':old.ident(Q/'build30.json'),
        'builder':old.ident(__file__),'builds':{},
        'future_run_contract':{'roles':{'baseline30':0,'candidate32':1},'frames':11025,
            'rate':44100,'floats_per_frame':10,'bytes':441000,
            'required':'Full output+8stems exact across partners within each contraction; actual flag0/1, adaptive/tracker activity, finite/layout/allocation0/read/model gates. No execution in this recipe.'}}
    write_json(receipt,record)
    (OUT/'witness-binaries').mkdir(exist_ok=True)
    cache=None
    try:
        with audio_workspace() as cache:
            os.environ['ZIG_GLOBAL_CACHE_DIR']=str(cache/'zig-global')
            os.environ['ZIG_LOCAL_CACHE_DIR']=str(cache/'zig-local')
            for role,flag in (('baseline30',0),('candidate32',1)):
                project=build30['projects']['candidate'] if role=='baseline30' else build['candidate32']
                expected_source=binding['source_files']['current'] if role=='baseline30' else expected
                actual_source=Path(project['path'])/'src'
                if old.source_map(actual_source)!=expected_source:raise ValueError('Actual SDK source14 changed')
                definitions=dict(project['definitions'])
                # Baseline SDK has implicit snapshot0; witness makes that value explicit.
                definitions['VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT']=flag
                for target in ('native','arm64'):
                    prefix=[binding['native_cxx_launch']] if target=='native' else [sys.executable,'-m','ziglang','c++',
                        '-target','aarch64-linux-gnu.2.31','-mcpu=cortex_a55']
                    binary=OUT/'witness-binaries'/(role+'-'+args.contraction+'-'+target)
                    dep=cache/(role+'-'+target+'.d')
                    flags=['-std=c++17','-O2','-I'+str(get_include()),'-I'+str(actual_source),'-I'+str(Q/'fixtures'),
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_SNAPSHOT32_EXPECT_FLAG='+str(flag)]
                    if args.contraction=='off':flags+=['-ffp-contract=off']
                    flags+=['-D'+k+'='+str(v) for k,v in definitions.items()]
                    command=prefix+flags+['-MD','-MF',str(dep),str(source),'-o',str(binary)]
                    ran=subprocess.run(command,capture_output=True,text=True,timeout=240)
                    row={'argv':command,'returncode':ran.returncode,'stdout':ran.stdout,'stderr':ran.stderr,
                        'actual_sdk_role':'candidate' if role=='baseline30' else 'candidate32',
                        'source14':expected_source,'definitions':definitions}
                    if binary.is_file():row['binary']=old.ident(binary)
                    if dep.is_file():row['dependency_file']={'sha256':sha256(dep),'text':dep.read_text()}
                    record['builds'][role+'-'+target]=row;write_json(receipt,record)
                    if ran.returncode:raise RuntimeError('Actual-member witness compile failed')
        record['status']='built_actual_member_witnesses_not_executed'
    except BaseException as error:
        record.update(status='failed_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        record['owned_compiler_cache_removed']=cache is None or not cache.exists()
        record['retained_artifacts_reason']='Explicit witness executables retained only for separately authorized root execution; no run by builder.'
        write_json(receipt,record)


if __name__=='__main__':main()
