"""Target-specific load-only subprocess fixture; not a CPU benchmark."""
from pathlib import Path
import argparse
import json
import platform
import shutil
import subprocess
import sys

from dsp_lab.cpp import include_flags
from dsp_lab.inspection import inspect_binary
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

parser=argparse.ArgumentParser()
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--header',type=Path,required=True)
args=parser.parse_args()
out=args.output.resolve();out.mkdir(exist_ok=False)
source=Path(__file__).with_name('service-stack-fixture.cpp')
header=args.header.resolve()
shutil.copy2(source,out/source.name);shutil.copy2(header,out/'VoxShiftHostProfile.h')
shutil.copy2(Path(__file__),out/'run-small-stack.py')
record=dict(schema='voxshift-host38-small-stack-load-only-run-v1',
            scope='Native macOS arm64 explicit pthread stack; exact frozen service via private-access fixture; no audio, prepare, hardware or performance measurement',
            platform=platform.platform(),python=sys.executable,dsp_lab=toolchain(),
            source_sha256=sha256(source),header_sha256=sha256(header),driver_sha256=sha256(__file__),
            variant='frozen' if sha256(header)=='356622dff8a6532ac173c196c4145d8e4603f952afcc977377459e250044616b' else 'explicit isolated candidate',
            execution_order=[524288,131072],core_policy='RLIMIT_CORE=0; alternate-stack fatal signal handler writes signal marker and exits128+signal',
            runtime_limit='Actual Linux/MPC stack and crash PC unobserved; Docker daemon/qemu unavailable. No controlled-default pthread API on macOS; direct service seam used.',cases=[])
write_json(out/'plan.json',record)
scratch=None
try:
    with audio_workspace() as scratch:
        binary=scratch/'service-stack-fixture'
        argv=['/private/tmp/dsp-lab-magnitude25-tools/c++','-std=c++17','-O2','-fno-fast-math','-pthread','-Wall','-Wextra','-Werror','-pedantic',
              '-I'+str(out),*include_flags(),'-MD','-MF',str(scratch/'native.d'),
              '-DVOXSHIFT_HOST_PROFILE_DIRECTORY="'+str(scratch/'reports')+'"',str(out/source.name),'-o',str(binary)]
        built=subprocess.run(argv,capture_output=True,text=True,timeout=60)
        record['build']=dict(argv=argv,returncode=built.returncode,stdout=built.stdout,stderr=built.stderr)
        write_json(out/'result.json',record)
        if built.returncode:raise RuntimeError('Build failed; diagnostics retained')
        dependency=(scratch/'native.d').read_text()
        (out/'native.d').write_text(dependency)
        expected_header=str(out/'VoxShiftHostProfile.h').replace(' ','\\ ')
        assert expected_header in dependency, 'Supplied per-case header not used by compiler'
        record['used_header_dependency']=str(out/'VoxShiftHostProfile.h')
        record['used_header_sha256']=sha256(out/'VoxShiftHostProfile.h')
        assert record['used_header_sha256']==record['header_sha256']
        record['binary_sha256']=sha256(binary)
        inspection=inspect_binary(binary,mode='disassemble',tool='/usr/bin/objdump')
        (out/'native-disassembly.txt').write_text(inspection.pop('stdout'))
        record['inspection']=inspection
        for stack in record['execution_order']:
            argv=[str(binary),str(stack)]
            result=run_case(argv,capture_output=True,text=True,timeout=10)
            row=dict(argv=argv,requested_stack_bytes=stack,returncode=result.returncode,stdout=result.stdout,stderr=result.stderr,
                     classified='pass' if result.returncode==0 else 'signal trapped' if 'FAULT_SIG' in result.stderr else 'failure')
            if result.returncode==0:row['metadata']=json.loads(result.stdout)
            record['cases'].append(row);write_json(out/'result.json',record)
            print(json.dumps(row),flush=True)
            if stack==524288 and result.returncode:
                record['small_stack_not_run_reason']='Generous-stack baseline failed; preserve/setup diagnosis first';break
        record['status']='completed; inspect independent pass/fault outcomes'
finally:
    record['owned_workspace_removed']=scratch is not None and not scratch.exists()
    write_json(out/'result.json',record)
