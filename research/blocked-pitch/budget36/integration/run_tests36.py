"""Run the already-built unchanged adapter and prior six-method host wrapper."""
from pathlib import Path
import json
import os
import sys
import time

sys.dont_write_bytecode=True
import dsp_lab
from dsp_lab.provenance import sha256,bundle_hashes,toolchain,write_json
from dsp_lab.workspace import run_case

ROOT=Path('/private/tmp/voxshift-budget36/integration36')
TOOLS=Path('/private/tmp/voxshift-blocked34-format-env')

def ident(path):return {'path':str(path),'sha256':sha256(path)}
def write(record):write_json(ROOT/'desktop-test-processes.json',record)
def main():
    assert Path(sys.prefix).resolve()==TOOLS and Path(dsp_lab.__file__).resolve().is_relative_to(TOOLS)
    assert not (ROOT/'desktop-test-processes.json').exists()
    built=json.loads((ROOT/'desktop-build.json').read_text());sdk=json.loads((ROOT/'sdk-build.json').read_text())
    adapter=Path(built['artifacts']['adapter_test']['path']);bundle=Path(built['artifacts']['vst3_bundle'])
    assert ident(adapter)==built['artifacts']['adapter_test'] and bundle_hashes(bundle)==built['artifacts']['vst3_files']
    record={'schema':'voxshift-budget36-published-exact-desktop-test-processes-v1','status':'running','started_unix':time.time(),
        'compiled_runtime':sdk['runtime'],'capture_tools':{'package':toolchain(),'python':sys.executable,'module':dsp_lab.__file__},
        'build_gate':ident(ROOT/'desktop-build.json'),'driver':ident(Path(__file__)),'stages':[]}
    write(record)
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PIP_NO_INDEX='1')
    env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None)
    try:
        for name,args in [('unchanged-adapter-tests',[str(adapter)]),
                          ('prior-six-actual-host-methods',[sys.executable,'-B',str(ROOT/'host_worker36.py')])]:
            assert ident(adapter)==built['artifacts']['adapter_test'] and bundle_hashes(bundle)==built['artifacts']['vst3_files']
            row={'stage':name,'actual_requested_argv':args,'attempt':1};record['stages'].append(row);write(record)
            result=run_case(args,env=env,capture_output=True,text=True,timeout=900)
            log=ROOT/(name+'.log');log.write_text(result.stdout+'\nSTDERR:\n'+result.stderr)
            row.update(actual_completed_argv=list(result.args),returncode=result.returncode,log=ident(log));write(record)
            print(name+' exit='+str(result.returncode),flush=True)
            if result.returncode:raise RuntimeError(name+' first attempt failed; diagnostics retained before any environment correction')
        assert ident(adapter)==built['artifacts']['adapter_test'] and bundle_hashes(bundle)==built['artifacts']['vst3_files']
        record['artifacts_unchanged']=True;record['status']='passed_unchanged_adapter_and_same_six_actual_host_methods'
    except BaseException as error:record.update(status='failed_retained_no_retry',error=repr(error));raise
    finally:
        record.update(ended_unix=time.time(),cleanup='DSP Lab run_case removed each process workspace; host wrapper additionally removed per-suite source view and generated/failure audio. Actual binaries and compact first-attempt logs/coverage remain retained.')
        write(record)

if __name__=='__main__':main()
