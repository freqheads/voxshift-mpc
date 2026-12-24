#!/usr/bin/env python3
"""Bounded public complete-engine integration from the installed full DSP Lab pin.

No historical source export, hardware, private audio or timing is required.
The unchanged full research quality/response/CPU gates remain separate.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys

from dsp_lab.cpp import compare_programs, get_include
from dsp_lab.provenance import sha256, write_json

ROOT=Path(__file__).resolve().parents[1]

def definitions(runtime_build,request,policy,studio=False,implicit=False):
    values={'VOXSHIFT_TEST_EXPECT_STUDIO':int(studio),
            'VOXSHIFT_TEST_EXPECT_PROFILE':policy['profile'],
            'VOXSHIFT_TEST_EXPECT_PAIRED':policy['paired_real_fft'],
            'VOXSHIFT_TEST_EXPECT_SESSION':policy['cached_read_session'],
            'VOXSHIFT_TEST_EXPECT_PERIODIC':policy.get('certified_periodic',0)}
    if not implicit:
        values.update(VOXSHIFT_STUDIO_RENDERER=int(studio),VOXSHIFT_GUIDED_STEREO_RENDERER=0)
    elif not studio:
        values['VOXSHIFT_STUDIO_RENDERER']=0
    return ['-D'+key+'='+str(value) for key,value in values.items()]+[
        '-D'+value for value in runtime_build.definitions(request)]

def dependencies(path):
    tokens=shlex.split(path.read_text().replace('\\\n',' '))
    files=[Path(token).resolve() for token in tokens[1:]]
    if not files or not all(p.is_file() for p in files):
        raise RuntimeError('Compiler dependency record is incomplete: '+str(path))
    return {str(p):sha256(p) for p in files}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True,help='fresh scalar-report directory')
    parser.add_argument('--compiler',default=os.environ.get('CXX','c++'))
    parser.add_argument('--fp-contract',choices=['compiler-default','off','on'],default='compiler-default')
    args=parser.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    policy_path=ROOT/'plugins/VoxShift/runtime-policies.json'
    policies=json.loads(policy_path.read_text())
    by_name={item['name']:item for item in policies['policies']}
    mapping_path=ROOT/'plugins/VoxShift/scripts/runtime_build.py'
    spec=importlib.util.spec_from_file_location('voxshift_public_runtime_build',mapping_path)
    if spec is None or spec.loader is None:raise RuntimeError('Runtime build adapter unavailable')
    runtime_build=importlib.util.module_from_spec(spec)
    previous=sys.dont_write_bytecode;sys.dont_write_bytecode=True
    try:spec.loader.exec_module(runtime_build)
    finally:sys.dont_write_bytecode=previous
    package=runtime_build.check_installed(runtime_build.select('strict','studio',explicit=False),ROOT)
    source=Path(__file__).with_name('throughput_runtime_probe.cpp')
    include=get_include();headers=ROOT/'plugins/VoxShift/src'
    flags=['-std=c++17','-O2','-Wall','-Wextra','-pedantic']
    if args.fp_contract!='compiler-default':flags+=['-ffp-contract='+args.fp_contract]
    if platform.system()=='Darwin':
        sdk=subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip()
        flags+=['-isystem',str(Path(sdk)/'usr/include/c++/v1')]
    report={'schema':'voxshift-public-throughput-runtime-v1','status':'running',
        'objective':'Current public complete-engine reset/automation/tail/common-source integration and declared exact composition witnesses.',
        'dsp_lab':package,'required_full_pin':package['source_commit'],'compiler':args.compiler,'base_flags':flags,
        'runner_sha256':sha256(Path(__file__)),'probe_sha256':sha256(source),
        'policy':{'path':str(policy_path),'sha256':sha256(policy_path)},
        'build_mapping':{'path':str(mapping_path),'sha256':sha256(mapping_path)},
        'requirements_sha256':{name:sha256(ROOT/name) for name in ['requirements-build.txt','requirements-dsp-lab.txt']},
        'source_headers_sha256':{p.name:sha256(p) for p in sorted(headers.glob('*.h'))},
        'fixtures':'Unchanged legacy040 control/220Hz-rich recipe;037 equal/antiphase/left/right/phase cases;44100/48000;200ms including40ms zero tail;reset at75%;NaN/Inf sanitation.',
        'acceptance':'Exact emitted complete output/stem stream for listed witnesses. Each execution independently requires finite output, zero model/filter/read failures, model use, correct sample epoch and zero rolling queue. No new quality threshold.',
        'limits':['Bounded actual-engine check, not complete250 quality, independent pitch/formant truth, SDK/VST3 wrapper, ARM, CPU, response, listening or physical-monitoring qualification.',
                  'Block partition groups tick calls; actual processReplacing lifecycle remains separately qualified.',
                  'The stream contains complete output and rolling8stems. Full raw research diagnostics and actual backend-route use are not claimed by this check.'],
        'comparisons':[]}
    destination=out/'summary.json';write_json(destination,report)
    specs=[('studio-default',by_name['strict'],by_name['strict'],True,True),
           ('rolling-default-strict',by_name['strict'],by_name['strict'],False,True)]
    specs += [(name,by_name[name],by_name[name],False,False)
              for name in ['eager','deferred8','cached-double','cached-float']]
    specs += [('paired-double',by_name['cached-double'],by_name['paired-double'],False,False),
              ('paired-session',by_name['paired-double'],by_name['paired-session'],False,False),
              ('paired-periodic',by_name['paired-session'],by_name['paired-periodic'],False,False)]
    requests=[]
    for name,reference,candidate,studio,implicit in specs:
        renderer='studio' if studio else 'rolling'
        left=runtime_build.select(reference['name'],renderer,explicit=not implicit)
        right=runtime_build.select(candidate['name'],renderer,explicit=True)
        runtime_build.check_installed(left,ROOT);runtime_build.check_installed(right,ROOT)
        requests.append((left,right))
    try:
        for (name,reference,candidate,studio,implicit),(left_request,right_request) in zip(specs,requests):
            ref_md=out/(name+'-reference.d');cand_md=out/(name+'-candidate.d')
            left=flags+definitions(runtime_build,left_request,reference,studio,implicit)+['-DVOXSHIFT_TEST_BLOCK=1','-MD','-MF',str(ref_md)]
            right=flags+definitions(runtime_build,right_request,candidate,studio)+['-DVOXSHIFT_TEST_BLOCK=128','-MD','-MF',str(cand_md)]
            result=compare_programs(source,[headers,include],[headers,include],compiler=args.compiler,
                                    flags=left,candidate_flags=right,timeout=180)
            for variant,md in zip(result['variants'],[ref_md,cand_md]):
                if 'binary_sha256' not in variant:
                    raise RuntimeError('DSP Lab compare_programs lacks binary_sha256; install the required published provenance-capable pin')
                variant['probe_result']=json.loads(variant['stderr'])
                if not variant['probe_result']['passed']:raise RuntimeError('Probe functional failure')
                variant['emitted_dependencies']={'path':str(md),'sha256':sha256(md),'files_sha256':dependencies(md)}
                if str(source.resolve()) not in variant['emitted_dependencies']['files_sha256']:
                    raise RuntimeError('Actual probe absent from compiler dependency closure')
            result.update(name=name,requests={'reference':left_request,'candidate':right_request})
            report['comparisons'].append(result);write_json(destination,report)
            print(name,'PASS' if result['equal'] else 'FAIL',flush=True)
        report['status']='passed' if all(row['equal'] for row in report['comparisons']) else 'failed'
    except Exception as error:
        report['status']='failed';report['error']={'type':type(error).__name__,'message':str(error)}
        if isinstance(error,subprocess.CalledProcessError):
            report['error']['stderr']=error.stderr.decode(errors='replace') if isinstance(error.stderr,bytes) else error.stderr
        write_json(destination,report);raise
    report['source_headers_unchanged']=report['source_headers_sha256']=={p.name:sha256(p) for p in sorted(headers.glob('*.h'))}
    report['configuration_unchanged']=(report['policy']['sha256']==sha256(policy_path)
        and report['build_mapping']['sha256']==sha256(mapping_path)
        and report['requirements_sha256']=={name:sha256(ROOT/name) for name in report['requirements_sha256']})
    report['passed']=report['status']=='passed' and report['source_headers_unchanged'] and report['configuration_unchanged']
    write_json(destination,report)
    print(json.dumps({'passed':report['passed'],'summary':str(destination)}))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
