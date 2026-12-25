"""Build the plugin-specific callback fixture against installed shared clocks."""
from pathlib import Path
import json
import os
import subprocess
import sys
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json

out=Path(__file__).resolve().parent
source=out/'pitch_band_probe.cpp'
sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
record={'schema':'voxshift-pitch-band-probe-build-v1','dsp_lab':toolchain(),
        'source_sha256':sha256(source),'builds':{}}
os.environ['ZIG_GLOBAL_CACHE_DIR']=str(out/'zig-global')
os.environ['ZIG_LOCAL_CACHE_DIR']=str(out/'zig-local')
for target in ('native','arm64'):
    command=(['c++','-isystem',str(sdk/'usr/include/c++/v1')] if target=='native' else
             [sys.executable,'-m','ziglang','c++','-target','aarch64-linux-gnu.2.31','-mcpu=cortex_a55'])
    binary=out/('probe-'+target)
    command+=['-std=c++17','-O2','-I'+str(get_include()),'-MD','-MF',str(out/('probe-'+target+'.d')),str(source),'-o',str(binary)]
    ran=subprocess.run(command,text=True,capture_output=True,timeout=180)
    row=record['builds'][target]={'argv':command,'returncode':ran.returncode,'stdout':ran.stdout,'stderr':ran.stderr}
    if binary.is_file():
        row.update(path=str(binary),sha256=sha256(binary),bytes=binary.stat().st_size)
    write_json(out/'probe-build.json',record)
    assert ran.returncode==0,row
    print(target,'probe built',flush=True)
