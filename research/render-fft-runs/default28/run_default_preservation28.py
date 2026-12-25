"""Future root exit-bound entry point; existing DSP Lab owns process/scratch."""
from pathlib import Path
import argparse,json,sys,time
from dsp_lab.workspace import run_case
from dsp_lab.provenance import sha256,write_json
OUT=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pin',required=True);p.add_argument('--compiler',default='c++');args=p.parse_args()
    receipt=OUT/'process28.json';log=OUT/'process28.log';output=OUT/'result28.json'
    if any(path.exists() for path in (receipt,log,output)):raise FileExistsError('Fresh exit-bound output paths required')
    command=[sys.executable,str(OUT/'default_preservation28.py'),'--pin',args.pin,'--compiler',args.compiler,'--output',str(output)]
    row={'schema':'voxshift-default28-process-exit-v1','argv':command,'returncode':None,'started_unix':time.time(),'result':None,'log':None,'passed':False,'recipe_sha256':sha256(OUT/'default_preservation28.py'),'preparation_manifest_sha256':sha256(OUT/'preparation-manifest28.json')}
    write_json(receipt,row)
    try:
        with log.open('w') as stream:result=run_case(command,stdout=stream,stderr=stream)
        row['returncode']=result.returncode
        if output.is_file():
            row['result']={'path':str(output),'sha256':sha256(output)}
            report=json.loads(output.read_text());row['passed']=result.returncode==0 and report.get('passed') is True and report.get('status')=='passed_declared_source_layout_exact_output_cohort'
    except BaseException as error:row['error']=repr(error);raise
    finally:
        row['ended_unix']=time.time()
        if log.is_file():row['log']={'path':str(log),'sha256':sha256(log)}
        write_json(receipt,row)
    print(receipt)
    if not row['passed']:raise SystemExit(1)
if __name__=='__main__':main()
