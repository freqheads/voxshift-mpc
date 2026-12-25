"""SOURCE RECIPE ONLY: existing telemetry probe plus post-callback fixture POD."""
from pathlib import Path
import json
import os
import subprocess
import sys
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,toolchain,write_json

PIN='000e7576c145216fbe9337f85f4b565112726754'
OUT=Path(__file__).resolve().parent


def main():
    package=toolchain();assert package['source_commit']==PIN and not package.get('editable_install')
    freeze=json.loads((OUT/'preparation-manifest-cold-stage02.json').read_text())
    source=OUT/'alternative_telemetry_probe_cold_stage02.cpp'
    assert sha256(source)==freeze['files'][source.name]['sha256']
    assert sha256(OUT/'cold_stage02_abi.hpp')==freeze['files']['cold_stage02_abi.hpp']['sha256']
    receipt=OUT/'probe-build-cold-stage02.json';assert not receipt.exists()
    sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
    record={'schema':'voxshift-cold-stage02-probe-build-v1','dsp_lab':package,
            'source_sha256':sha256(source),'abi_sha256':sha256(OUT/'cold_stage02_abi.hpp'),'builds':{},
            'diagnostic_only':True,'production_cpu_admission':False}
    os.environ['ZIG_GLOBAL_CACHE_DIR']=str(OUT/'caches/probe-cold-stage02-global')
    os.environ['ZIG_LOCAL_CACHE_DIR']=str(OUT/'caches/probe-cold-stage02-local')
    for target in ('native','arm64'):
        command=(['c++','-isystem',str(sdk/'usr/include/c++/v1')] if target=='native' else
                 [sys.executable,'-m','ziglang','c++','-target','aarch64-linux-gnu.2.31','-mcpu=cortex_a55'])
        binary=OUT/('probe-cold-stage02-'+target)
        command+=['-std=c++17','-O2','-I'+str(get_include()),'-I'+str(OUT),'-MD','-MF',str(OUT/('probe-cold-stage02-'+target+'.d')),str(source),'-o',str(binary)]
        ran=subprocess.run(command,text=True,capture_output=True,timeout=180)
        row=record['builds'][target]={'argv':command,'returncode':ran.returncode,'stdout':ran.stdout,'stderr':ran.stderr}
        if binary.is_file():row.update(path=str(binary),sha256=sha256(binary),bytes=binary.stat().st_size)
        write_json(receipt,record);assert ran.returncode==0


if __name__=='__main__':main()
