"""One authorized candidate SDK build via the maintained owned run_case transport."""
from pathlib import Path
import json
import os
import subprocess
import sys
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import run_case

OUT=Path(__file__).resolve().parent
Q=Path('/private/tmp/voxshift-interleave30-qualification')


def old_projects_snapshot(build):
    rows={}
    for role,project in build['projects'].items():
        for path in sorted(Path(project['path']).rglob('*')):
            if path.is_file():
                stat=path.stat()
                rows[str(path)]={'sha256':sha256(path),'bytes':stat.st_size,
                    'mtime_ns':stat.st_mtime_ns,'inode':stat.st_ino}
    return rows


def main():
    receipt=OUT/'outer-build32-process.json'
    if receipt.exists():raise FileExistsError(receipt)
    checked=json.loads((OUT/'source-check32.json').read_text())
    for name,digest in checked['files'].items():
        if sha256(OUT/name)!=digest:raise ValueError('Reviewed preparation changed: '+name)
    prior=json.loads((Q/'build30.json').read_text())
    previous=old_projects_snapshot(prior)
    command=[sys.executable,'-B',str(OUT/'build_sdk32.py')]
    record={'schema':'voxshift-snapshot32-authorized-sdk-build-process-v1',
        'status':'running','argv':command,'python':{'path':sys.executable,'sha256':sha256(sys.executable)},
        'dsp_lab':toolchain(),'runner_sha256':sha256(__file__),
        'reviewed_source_check':{'path':str(OUT/'source-check32.json'),'sha256':sha256(OUT/'source-check32.json')},
        'old_project_files_before':previous,'witness_compilation_or_execution':False}
    write_json(receipt,record)
    log_path=OUT/'outer-build32.log'
    try:
        with log_path.open('w') as log:
            ran=run_case(command,stdout=log,stderr=subprocess.STDOUT,timeout=180,
                env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
        record.update(actual_completed_process_args=list(map(str,ran.args)),returncode=ran.returncode,
            status='candidate_sdk_build_process_exit_zero' if ran.returncode==0 else 'failed_retained',
            run_case_returned_after_owned_workspace_cleanup=True)
        if ran.returncode:raise RuntimeError('Candidate-only SDK build failed; retain and stop')
    except BaseException as error:
        record.update(status='failed_retained',error_type=type(error).__name__,error=str(error))
        raise
    finally:
        record['log']={'path':str(log_path),'sha256':sha256(log_path)}
        record['old_project_files_unchanged']=old_projects_snapshot(prior)==previous
        record['old_project_file_count']=len(previous)
        build=OUT/'build32.json'
        if build.exists():record['build_receipt']={'path':str(build),'sha256':sha256(build)}
        write_json(receipt,record)
    print(receipt,flush=True)
    if not record['old_project_files_unchanged']:raise ValueError('An old SDK project changed')


if __name__=='__main__':main()
