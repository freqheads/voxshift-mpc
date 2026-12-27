"""Emit target assembly from the retained complete consumer source context.

The output is stack/code-generation evidence, not a replacement package or an
executed ARM binary. DSP Lab owns the include discovery/workspace/provenance.
"""
from pathlib import Path
import argparse
import json
import os
import re
import subprocess
import tarfile

from dsp_lab.cpp import get_include
from dsp_lab.inspection import inspect_binary
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

parser=argparse.ArgumentParser()
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--fixed-header',type=Path,required=True)
args=parser.parse_args()
repo=Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')
archive=repo/'evidence/blocked-pitch/host38/preparation01/preparation-records.tar.gz'
out=args.output.resolve();out.mkdir(exist_ok=False)
fixed=args.fixed_header.resolve();fixed_data=fixed.read_bytes()
record=dict(schema='voxshift-host38-full-context-arm64-stack-v1',dsp_lab=toolchain(),
            source_archive=str(archive),source_archive_sha256=sha256(archive),
            fixed_header=str(fixed),fixed_header_sha256=sha256(fixed),
            target='aarch64-linux-gnu.2.31',cpu='cortex_a55',
            comparison='Same retained complete source, compiler, target, definitions and SDK headers; only supplied HostProfile header changes',
            arm_execution=False,new_package_built=False,variants=[])
write_json(out/'plan.json',record)
scratch=None
try:
    with tarfile.open(archive) as bundle:
        prior=json.load(bundle.extractfile('consumer38-tools01/result.json'))
        names=[n for n in bundle.getnames() if n.startswith('consumer38-tools01/source/') and bundle.getmember(n).isfile()]
        sources={Path(n).name:bundle.extractfile(n).read() for n in names}
    import hashlib
    for name,data in sources.items():
        assert hashlib.sha256(data).hexdigest()==prior['source'][name]['sha256'],name
    record['frozen_source_hashes']={n:hashlib.sha256(data).hexdigest() for n,data in sources.items()}
    record['sdk_framework_hashes']={n:binding['sha256'] for n,binding in prior['sdk_source'].items() if n.startswith('framework/')}
    for name,digest in record['sdk_framework_hashes'].items():assert sha256(repo/name)==digest,name
    assert sha256(repo/'scripts/exports.map')==prior['sdk_source']['scripts/exports.map']['sha256']
    assert record['frozen_source_hashes']['VoxShiftHostProfile.h']=='356622dff8a6532ac173c196c4145d8e4603f952afcc977377459e250044616b'
    with audio_workspace() as scratch:
        environment=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(scratch/'zig-global'),ZIG_LOCAL_CACHE_DIR=str(scratch/'zig-local'))
        for role in ['frozen','fixed']:
            source_dir=scratch/role;source_dir.mkdir()
            for name,data in sources.items():(source_dir/name).write_bytes(data)
            if role=='fixed':(source_dir/'VoxShiftHostProfile.h').write_bytes(fixed_data)
            binary=source_dir/'voxshift-arm64.so';dep=source_dir/'arm64.d'
            argv=['/private/tmp/voxshift-interleave30-published-env/bin/python','-m','ziglang','c++',
                  '-std=c++17','-fPIC','-shared','-fvisibility=hidden','-fvisibility-inlines-hidden','-ffunction-sections','-fdata-sections',
                  '-Wall','-Wextra','-O2','-I'+str(get_include()),'-I'+str(repo/'framework'),'-I'+str(source_dir),
                  *prior['builds']['profile']['definitions'],
                  '-DVOXSHIFT_HOST_PROFILE_DIRECTORY="/tmp/voxshift-host-profile38"',
                  '-Wl,--gc-sections','-Wl,--version-script='+str(repo/'scripts/exports.map'),
                  '-target','aarch64-linux-gnu.2.31','-mcpu=cortex_a55','-MD','-MF',str(dep),str(source_dir/'VoxShift.cpp'),'-o',str(binary)]
            built=subprocess.run(argv,env=environment,capture_output=True,text=True,timeout=120)
            row=dict(role=role,argv=argv,returncode=built.returncode,stdout=built.stdout,stderr=built.stderr,
                     header_sha256=sha256(source_dir/'VoxShiftHostProfile.h'))
            record['variants'].append(row);write_json(out/'result.json',record)
            if built.returncode:raise RuntimeError(role+' target compile/link failed')
            dependency=dep.read_text();(out/(role+'-arm64.d')).write_text(dependency)
            assert str(source_dir/'VoxShiftHostProfile.h') in dependency
            inspection=inspect_binary(binary,mode='disassemble',tool='/usr/bin/objdump')
            lines=inspection['stdout'].splitlines()
            start=next(i for i,line in enumerate(lines) if '<_ZN15voxshift_detail17NativeHostProfile7serviceEv>:' in line)
            prologue=lines[start:start+32];frame=0
            for line in prologue[1:]:
                if re.search(r'\bbl\s',line):break
                match=re.search(r'\[sp,\s*#-(0x[0-9a-f]+|\d+)\]!',line)
                if match:frame+=int(match[1],0)
                match=re.search(r'\bsub\s+sp,\s*sp,\s*#(0x[0-9a-f]+|\d+)(?:,\s*lsl\s*#(0x[0-9a-f]+|\d+))?',line)
                if match:frame+=int(match[1],0)<<(int(match[2],0) if match[2] else 0)
            assert frame,'No actual compiler service frame evidence'
            row.update(binary_sha256=sha256(binary),service_frame_bytes=frame,source_header_dependency_exact=True,
                       diagnostic_link_symbols_retained=True,qualified_strip_flag_omitted_for_symbol_names=True,
                       inspection_command=inspection['command'],prologue='\n'.join(prologue))
            (out/(role+'-service-prologue.txt')).write_text(row['prologue']+'\n')
            if role=='frozen':assert row['service_frame_bytes']==138592,'Full-source control does not match qualified binary frame'
            write_json(out/'result.json',record)
        record['status']='completed full-source target-frame comparison'
finally:
    record['owned_workspace_removed']=scratch is not None and not scratch.exists()
    write_json(out/'result.json',record)
print(json.dumps({row['role']:row.get('service_frame_bytes') for row in record['variants']}))
