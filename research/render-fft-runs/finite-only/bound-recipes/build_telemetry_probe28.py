"""Compile unchanged telemetry fixture with published28 clocks; new outputs only."""
from pathlib import Path
import os
import subprocess
import sys
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,toolchain,write_json

PIN='6fd999b8fa89183fc27d8815918e4b2e60a3b5ca'
OUT=Path(__file__).resolve().parent


def main():
    from study28_policy import bound
    bound()
    package=toolchain();assert not PIN.startswith('PENDING_') and package['source_commit']==PIN and not package.get('editable_install')
    source=OUT/'alternative_telemetry_probe.cpp';source_receipt=OUT/'telemetry-probe-source28.json'
    import json
    expected=json.loads(source_receipt.read_text());assert sha256(source)==expected['derived']['sha256']
    receipt=OUT/'probe-build28.json';assert not receipt.exists()
    sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
    record={'schema':'voxshift-startup28-telemetry-probe-build-v1','dsp_lab':package,'source_sha256':sha256(source),
            'source_receipt':{'path':str(source_receipt),'sha256':sha256(source_receipt)},'builds':{}}
    os.environ['ZIG_GLOBAL_CACHE_DIR']=str(OUT/'zig28-probe-global');os.environ['ZIG_LOCAL_CACHE_DIR']=str(OUT/'zig28-probe-local')
    for target in ('native','arm64'):
        command=(['c++','-isystem',str(sdk/'usr/include/c++/v1')] if target=='native' else
                 [sys.executable,'-m','ziglang','c++','-target','aarch64-linux-gnu.2.31','-mcpu=cortex_a55'])
        binary=OUT/('probe28-'+target)
        command+=['-std=c++17','-O2','-I'+str(get_include()),'-MD','-MF',str(OUT/('probe28-'+target+'.d')),str(source),'-o',str(binary)]
        ran=subprocess.run(command,text=True,capture_output=True,timeout=180)
        row=record['builds'][target]={'argv':command,'returncode':ran.returncode,'stdout':ran.stdout,'stderr':ran.stderr}
        if binary.is_file():row.update(path=str(binary),sha256=sha256(binary),bytes=binary.stat().st_size)
        write_json(receipt,record);assert ran.returncode==0,row;print(target,'probe28 built',flush=True)


if __name__=='__main__':main()
