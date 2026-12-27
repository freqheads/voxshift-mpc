#!/usr/bin/env python3
"""Verify exact same-platform DSP output against the pre-extraction revision.

No audio is retained. Use --reference to select another existing local commit;
use --output for a surviving JSON report. DSP Lab owns compilation, temporary
source export, result comparison and cleanup. This adapter owns the probe,
reference revision, compiler policy and any plugin-specific build profiles.
"""
import argparse
import json
from pathlib import Path
import platform
import subprocess
from dsp_lab.cpp import compare_git_revision, get_include

ROOT=Path(__file__).resolve().parents[1]
# P100 intentionally corrected Robot and the tracker before this extraction.
# Compare the same behavior: this immutable commit still has the local kernels.
REFERENCE='ba4fdae87889c9c8f4021a6e4669252de7ecfc8c'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference',default=REFERENCE)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--compiler',default='c++')

    parser.add_argument('--fp-contract',choices=['off','on','compiler-default'],default='compiler-default')
    parser.add_argument('--component',choices=['audio','fft'],default='audio')
    args=parser.parse_args()
    flags=['-std=c++17','-O2']
    if args.fp_contract!='compiler-default':flags.append('-ffp-contract='+args.fp_contract)
    if platform.system()=='Darwin':
        sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
        flags+=['-isystem',str(sdk/'usr/include/c++/v1')]
    includes=[get_include()]

    reports=[]
    for profile in [0,1,2]:
        extra=[f'-DVOXSHIFT_EXPERIMENTAL_FORMANT={profile}']
        source=ROOT/'tests'/('runtime_reuse_fft_probe.cpp' if args.component=='fft' else 'runtime_reuse_probe.cpp')
        report=compare_git_revision(source,ROOT,args.reference,
            source_paths=['plugins/VoxShift/src'],include_subdirs=['plugins/VoxShift/src'],
            extra_includes=includes,compiler=args.compiler,flags=flags+extra,timeout=180)
        report['profile']=profile
        reports.append(report)
        print('profile',profile,'PASS' if report['equal'] else 'FAIL',report['variants'][0]['bytes'],'bytes')
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps({'comparisons':reports},indent=2)+'\n')
    return 0 if all(report['equal'] for report in reports) else 1

if __name__=='__main__':raise SystemExit(main())
