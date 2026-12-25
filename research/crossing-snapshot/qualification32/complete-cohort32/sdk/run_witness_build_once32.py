"""One authorized compile-only witness recipe through maintained run_case."""
from pathlib import Path
import argparse
import os
import subprocess
import sys
import time
import json
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import run_case
from run_sdk32_build_once import old_projects_snapshot

OUT=Path(__file__).resolve().parent
Q=Path('/private/tmp/voxshift-interleave30-qualification')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--contraction',choices=('production','off'),required=True)
    args=parser.parse_args()
    receipt=OUT/('outer-witness-build32-'+args.contraction+'-process.json')
    if receipt.exists():raise FileExistsError(receipt)
    checked=json.loads((OUT/'source-check32.json').read_text())
    for name,digest in checked['files'].items():
        if sha256(OUT/name)!=digest:raise ValueError('Reviewed witness preparation changed: '+name)
    prior=json.loads((Q/'build30.json').read_text())
    current=json.loads((OUT/'build32.json').read_text())
    if current['status']!='built_candidate_only_no_audio_no_timing':
        raise ValueError('Admitted actual SDK32 build required')
    projects={'projects':dict(prior['projects'],candidate32=current['candidate32'])}
    previous=old_projects_snapshot(projects)
    command=[sys.executable,'-B',str(OUT/'build_witness32.py'),'--contraction',args.contraction]
    log_path=OUT/('outer-witness-build32-'+args.contraction+'.log')
    record={'schema':'voxshift-snapshot32-authorized-witness-build-process-v1',
        'status':'running','contraction':args.contraction,'argv':command,
        'started_unix':time.time(),'dsp_lab':toolchain(),
        'python':{'path':sys.executable,'sha256':sha256(sys.executable)},
        'runner_sha256':sha256(__file__),
        'reviewed_source_check':{'path':str(OUT/'source-check32.json'),'sha256':sha256(OUT/'source-check32.json')},
        'admitted_sdk32_build':{'path':str(OUT/'build32.json'),'sha256':sha256(OUT/'build32.json')},
        'SDK_project_files_before':previous,'witness_execution':False}
    write_json(receipt,record)
    try:
        with log_path.open('w') as log:
            ran=run_case(command,stdout=log,stderr=subprocess.STDOUT,timeout=180,
                env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
        record.update(actual_completed_process_args=list(map(str,ran.args)),returncode=ran.returncode,
            status='witness_compile_process_exit_zero' if ran.returncode==0 else 'failed_retained',
            run_case_returned_after_owned_workspace_cleanup=True)
        if ran.returncode:raise RuntimeError('Compile-only witness recipe failed; retain and stop')
    except BaseException as error:
        record.update(status='failed_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        record['ended_unix']=time.time()
        record['log']={'path':str(log_path),'sha256':sha256(log_path)}
        record['SDK_project_files_unchanged']=old_projects_snapshot(projects)==previous
        record['SDK_project_file_count']=len(previous)
        artifact=OUT/('witness-build32-'+args.contraction+'.json')
        if artifact.exists():record['build_receipt']={'path':str(artifact),'sha256':sha256(artifact)}
        write_json(receipt,record)
    print(receipt,flush=True)
    if not record['SDK_project_files_unchanged']:raise ValueError('An existing SDK project changed')


if __name__=='__main__':main()
