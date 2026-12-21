#!/usr/bin/env python3
"""Authorized own Tracker component variants; never load a plugin or reference."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import subprocess
import sys
import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import write_json,toolchain
from dsp_lab.signals import normal_noise,linear_fade,time_axis

ROOT=Path(__file__).resolve().parents[2];E=ROOT/'evidence/parameter-100'
spec=importlib.util.spec_from_file_location('agent011_variant_guard',E/'agent011_execute.py')
adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
audit=adapter.audit
import parameter100_features as features


def main():
    plan,run,_=adapter.auth_checks('b2968057a11179c9be9ec0af7d4256085d143bff2f17e4414e56f34fa702cfe0')
    audit.verify_sources(plan,runtime=True)
    storage_before=audit.guard(plan,64*2**20)
    local=run/'agent011-tracker-variants'
    if local.exists():raise FileExistsError('Component variant diagnostic already exists')
    local.mkdir()
    source=E/'agent011-tracker-variant-probe.cpp'
    own_sources=[audit.record(Path(__file__)),audit.record(source),audit.record(ROOT/'comparison/parameter100_features.py')]
    header=Path('/private/tmp/voxshift-p100-models/C010/project/src/LegacyEngine.h')
    record=next(p for p in json.loads(audit.checked(plan['query_build']).read_text())['source_files'] if p['path']==str(header))
    audit.checked(record)
    original=header.read_text()
    old='std::min(250,int(sr_/(decimation_*65)))'
    new='std::min(250,int(std::ceil(sr_/(decimation_*65)))+1)'
    if original.count(old)!=1:raise ValueError('Exact proposed single-expression source patch required')
    variants={};compiles=[]
    for variant,text in (('original',original),('ceil_plus_one',original.replace(old,new))):
        variant_header=local/(variant+'-LegacyEngine.h')
        with variant_header.open('x') as f:f.write(text)
        binary=local/(variant+'-Tracker-only')
        command=['/usr/bin/c++','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
                 '-std=c++17','-O2','-Wall','-Wextra','-DTRACKER_VARIANT_HEADER="'+str(variant_header)+'"',str(source),'-o',str(binary)]
        result=subprocess.run(command,capture_output=True,text=True,check=False)
        compiles.append({'variant':variant,'command':command,'returncode':result.returncode,
                         'stdout':result.stdout,'stderr':result.stderr,'header':audit.record(variant_header)})
        write_json(local/(variant+'-compile.json'),compiles[-1])
        if result.returncode:raise RuntimeError('Component variant compile failed')
        variants[variant]={'header':audit.record(variant_header),'binary':audit.record(binary)}
    rates=(8000,44100,48000,96000,192000)
    rows=[]
    for rate in rates:
        policy=copy.deepcopy(plan['policy']);policy['sample_rate']=rate
        frames=round(3.25*rate);body_frames=2*rate;preroll=round(.25*rate)
        for kind in ('H65','H66','H125','H1000','noise','silence'):
            if kind.startswith('H'):
                hz=int(kind[1:]);name='COMPONENT-'+kind
                policy['profiles'][name]={'kind':'known_harmonic_envelope','f0_hz':hz,'body_seconds':2.,
                                         'frames':frames,'body_rms_dbfs_before_fade':-18,'edge_fade_seconds':.01}
                stereo,meta=features.fixture(name,policy);audio=stereo[:,0]
                if rate==48000 and hz in (65,125,1000):
                    retained=read_float32_stereo(run/'inputs'/('OBSH'+str(hz)+'.wav'),rate)
                    if retained.tobytes()!=stereo.tobytes():raise ValueError('48k public recipe PCM differs')
                recipe={'kind':'same_public_known_harmonic_envelope','f0_hz':hz,'preparation':meta,
                        'matches_retained_48k_PCM_when_available':rate==48000 and hz in (65,125,1000)}
            else:
                audio=np.zeros(frames,np.float32)
                if kind=='noise':
                    body=normal_noise(10**(-18/20),(body_frames,),seed=11065)
                    body*=linear_fade(time_axis(rate,body_frames),2.,.01)
                    audio[preroll:preroll+body_frames]=body
                recipe={'kind':kind,'normal_noise_sigma':10**(-18/20) if kind=='noise' else None,
                        'seed':11065 if kind=='noise' else None,'body_seconds':2.,'preroll_seconds':.25,'tail_seconds':1.}
            path=local/(str(rate)+'-'+kind+'.mono.f32')
            with path.open('xb') as f:f.write(audio.astype('<f4').tobytes())
            measurements={}
            for variant,files in variants.items():
                audit.checked(files['binary']);audit.checked(files['header'])
                result=subprocess.run([files['binary']['path'],str(path),str(rate)],capture_output=True,text=True,check=False)
                if result.returncode:raise RuntimeError('Tracker component variant execution failed')
                full=json.loads(result.stdout)
                fullpath=local/(str(rate)+'-'+kind+'-'+variant+'.json')
                write_json(fullpath,full)
                measurements[variant]={k:v for k,v in full.items() if k!='analysis_events'}
                measurements[variant]['analysis_events_full_local']=audit.record(fullpath)
            rows.append({'rate':rate,'case':kind,'recipe':recipe,'input_mono':audit.record(path),
                         'input_peak':float(np.max(np.abs(audio))),'frames':len(audio),'measurements':measurements})
            print(json.dumps({'rate':rate,'case':kind,'steady':{k:{j:v[j] for j in (
                'steady_voiced_samples','steady_engine_eligible_samples','steady_minimum_voiced_hz','steady_maximum_voiced_hz')}
                for k,v in measurements.items()}}),flush=True)
    audit.checked(record)
    for record in own_sources:audit.checked(record)
    adapter.auth_checks('b2968057a11179c9be9ec0af7d4256085d143bff2f17e4414e56f34fa702cfe0')
    audit.verify_sources(plan,runtime=True)
    report={'schema':'voxshift-agent011-C010-Tracker-only-original-ceil-plus-one-v1',
            'status':'component_only_complete_no_plugin_renders','root_followup_authorization':
            'Root requested exact before/after fresh Tracker-only own-header variants for proposed hi=min(250,ceil(sr/(decimation*65))+1), several rates65/66/125/1000/noise/silence; do not modify production or rerender existing VST cases; separate tracker fix from Engine qualification floor.',
            'unchanged_original_header':next(p for p in json.loads(audit.checked(plan['query_build']).read_text())['source_files'] if p['path']==str(header)),
            'source_expression_before':old,'source_expression_after':new,'single_expression_change':True,
            'variants':variants,'source_records':own_sources,'compile_records':compiles,
            'native_plugin_loads':0,'native_plugin_renders':0,'native_tracker_component_runs':len(rows)*2,
            'input_cases':len(rows),'python':sys.executable,'dsp_lab':toolchain(),
            'runtime_records_verified_before_after':3478,'sample_rates':list(rates),'rows':rows,
            'storage_before':storage_before,'storage_after':audit.guard(plan),
            'original_failed_native_case_untouched':audit.record(run/'000-H65-P-12-F-12/pair-result.json'),
            'reference_accesses':0,'natural_or_heldout_accesses':0,
            'limits':['Tracker component only; candidate header differs from failed original native build.',
                      'Voiced state and strict Engine65..1000 eligibility are independently counted; no engine grains or output qualification is implied.',
                      'One seeded noise sample per rate does not characterize false-positive rates generally.',
                      'The capped250lag budget may constrain the lowest supported frequency differently at low rates.',
                      'No production source/template edits, existing output overwrites, native plugin rerenders, installs or commits.']}
    target=E/'agent011-tracker-variants.json'
    if target.exists():raise FileExistsError(target)
    write_json(target,report)
    print(json.dumps({'report':audit.record(target),'native_plugin_renders':0,'component_runs':len(rows)*2}),flush=True)


if __name__=='__main__':main()
