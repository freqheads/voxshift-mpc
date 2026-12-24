"""Prospective actual-engine crossing-conflict precedence experiment.

DSP Lab supplies signals, capture, metrics, workspaces and provenance. This
adapter owns the VoxShift profile, archived response cohort and pass criteria.
No private recordings, installation, output fitting or production promotion.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT=Path(__file__).resolve().parents[1]
PIN='efad9cf9ab572b5a75f5a61f5e653a7e1c720c61'
BEFORE='35b1834148c4a2e87a3d44b5e06a2a6619b1d2f12fd301c99280a4bfab34e76d'
COUNTERS=['modelFailures','futureReadAttempts','staleReadAttempts','filterFailures']

def identity():
    p=toolchain()
    if p.get('editable_install') or p.get('source_commit')!=PIN:
        raise ValueError('Published noneditable efad runtime required')
    return p

def load_response(folder):
    sys.path.insert(0,str(folder/'response-adapters'))
    spec=importlib.util.spec_from_file_location('conflict_frozen_response',folder/'response-adapters/rolling100_feature_response.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def hashes(folder):
    return {str(p.relative_to(folder)):sha256(p) for p in sorted(folder.rglob('*')) if p.is_file()}

def prepare(before, response_freeze, trace_probe, output):
    package=identity()
    if sha256(before/'LowLatencyVoiceEngine.h')!=BEFORE:
        raise ValueError('Original source-origin35b source required')
    old=json.loads(response_freeze.read_text())
    if old['policy'].get('candidate_header_sha256')!=BEFORE or len(old['fixtures'])!=15:
        raise ValueError('Exact058 response cohort required')
    output.mkdir(parents=True,exist_ok=False)
    shutil.copytree(before,output/'before')
    shutil.copytree(ROOT/'plugins/VoxShift/src',output/'after')
    shutil.copytree(response_freeze.parent/'adapters',output/'response-adapters')
    shutil.copyfile(response_freeze,output/'response-freeze.json')
    shutil.copyfile(trace_probe,output/'trace.cpp')
    for name in ['rolling100_040_legacy_probe.cpp','rolling100_037_adaptive_probe.cpp']:
        shutil.copyfile(ROOT/'tests'/name,output/name)
    probe=(response_freeze.parent/old['probe']).read_text()
    if 'preferStableYinOnCrossingConflict' in probe:raise ValueError('Response baseline already changes policy')
    (output/'candidate-probe.cpp').write_text(probe.replace('engine.prepare(float(rate),settings);',
        'settings.preferStableYinOnCrossingConflict=true;\n    engine.prepare(float(rate),settings);'))
    shutil.copyfile(__file__,output/'runner.py')
    response=load_response(output)
    data=response.fixtures(old['policy'])
    if any(response.digest(item[k])!=decl[k+'_sha256']
           for item,decl in zip(data,old['fixtures']) for k in ['base','pair']):
        raise ValueError('Archived input fixture differs')
    policy={'schema':'voxshift-rolling100-crossing-conflict-policy-v1',
      'objective':'Prefer stable high-confidence full-range YIN when crossing hints conflict; keep conflicting evidence and ambiguity visible. No claim of octave certainty.',
      'before_header_sha256':BEFORE,'runtime':package,'cohort':old['policy'],
      'change':'Only preferStableYinOnCrossingConflict=true relative to058 source-origin R4; defaultfalse preserves all existing policies.',
      'gates':{'legacy_output_stems_49_observations':'exact bytes five rates/six profiles/both contraction policies',
        'tag_source_pitch_max_absolute_cents':25,'final_output_stationary_pitch_max_absolute_cents':25,
        'ordinary_runtime_counters':COUNTERS,'early_800_1000_first_supported_model':'unchanged',
        'conflict_visibility':'Every preferred conflicting estimate remains contradictory and integer-multiple ambiguous.'},
      'limits':['YIN can retain wrong harmonics/missing fundamentals; weak-fundamental controls remain reported.',
        'Independent100ms output-pitch windows cannot qualify instantaneous pitch or <5ms response.',
        'Original058 recognition/calibration thresholds and all15 case identities remain unchanged.',
        'No native/VST3/hardware/CPU/listening or production-default qualification.']}
    write_json(output/'freeze.json',{'policy':policy,'sources':hashes(output)})
    return output/'freeze.json'

def build(folder,source,probe,name,fp):
    sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip()) if sys.platform=='darwin' else None
    cmd=[os.environ.get('CXX','c++'),'-std=c++17','-O2','-fvisibility=hidden','-fvisibility-inlines-hidden',
         '-ffunction-sections','-fdata-sections','-ffp-contract='+fp]
    if sdk:cmd+=['-isystem',str(sdk/'usr/include/c++/v1')]
    binary=folder/name
    cmd+=['-I'+str(source),'-I'+str(get_include()),str(probe),'-o',str(binary)]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
    entry={'argv':cmd,'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
    if r.returncode:raise RuntimeError(json.dumps(entry))
    entry['binary_sha256']=sha256(binary)
    return binary,entry

def run(freeze_path,output):
    identity();f=freeze_path.parent;freeze=json.loads(freeze_path.read_text())
    if freeze['sources']!={k:sha256(f/k) for k in freeze['sources']}:raise ValueError('Frozen source differs')
    output.mkdir(parents=True,exist_ok=False)
    old=json.loads((f/'response-freeze.json').read_text());policy=old['policy']
    response=load_response(f);data=response.fixtures(policy)
    report={'freeze_sha256':sha256(freeze_path),'policy':freeze['policy'],'builds':[],
      'preservation':{},'early_models':{},'traces':{},'cases':[],'status':'running'}
    def save():write_json(output/'summary.json',report)
    save()
    for fp in ['off','fast']:
        streams=[]
        for label in ['before','after']:
            binary,entry=build(output,f/label,f/'rolling100_040_legacy_probe.cpp','legacy-'+label+'-'+fp,fp)
            report['builds'].append(entry)
            raw=output/('legacy-'+label+'-'+fp+'.bin')
            with raw.open('wb') as h:r=subprocess.run([str(binary)],stdout=h,stderr=subprocess.PIPE,timeout=180)
            if r.returncode:raise RuntimeError(r.stderr)
            streams.append({'sha256':sha256(raw),'bytes':raw.stat().st_size})
            raw.unlink() # Scalar hashes survive; no need to retain large synthetic streams.
        report['preservation'][fp]={'before':streams[0],'after':streams[1],'exact':streams[0]==streams[1]}
        for label in ['before','candidate']:
            text=(f/'rolling100_037_adaptive_probe.cpp').read_text()
            if label=='candidate':text=text.replace('vox::RealtimeSettings settings;',
                'vox::RealtimeSettings settings;settings.preferStableYinOnCrossingConflict=true;')
            probe=output/('early-'+label+'-'+fp+'.cpp');probe.write_text(text)
            binary,entry=build(output,f/('before' if label=='before' else 'after'),probe,'early-'+label+'-'+fp,fp)
            report['builds'].append(entry)
            r=subprocess.run([str(binary)],capture_output=True,text=True,timeout=180)
            result=json.loads(r.stdout)
            report['early_models'][fp+'-'+label]={'returncode':r.returncode,'result':result}
        save()
    # Source/YIN/crossing diagnosis observes every actual tick, including newer counters.
    for enabled in [False,True]:
        label='candidate' if enabled else 'default'
        text=(f/'trace.cpp').read_text().replace('// CONFLICT_SETTING',
             's.preferStableYinOnCrossingConflict='+str(enabled).lower()+';')
        probe=output/(label+'-trace.cpp');probe.write_text(text)
        binary,entry=build(output,f/'after',probe,label+'-trace','off');report['builds'].append(entry)
        rows=[]
        for hz in [65,110,220,800]:
            item=next(i for i in data if i['source_hz']==hz and i['pitch_st']==-12)
            r=subprocess.run([str(binary),str(item['pitch_st']),str(item['formant_st'])],
                input=item['pair'].tobytes(),capture_output=True,timeout=90)
            if r.returncode:raise RuntimeError(r.stderr)
            raw=output/(label+'-'+str(hz)+'.f64');raw.write_bytes(r.stdout)
            x=np.frombuffer(r.stdout,dtype=np.float64).reshape(-1,32)
            z=x[item['event_frame']:item['event_frame']+2880]
            err=1200*np.log2(np.maximum(z[:,2],1e-30)/hz)
            overrides=z[:,29]>0
            rows.append({'source_hz':hz,'trace_sha256':sha256(raw),'source_hz_range':[float(z[:,2].min()),float(z[:,2].max())],
                'wrong_source_frames':int((np.abs(err)>25).sum()),'maximum_source_error_cents':float(np.abs(err).max()),
                'conflict_frames':int((z[:,7]>0).sum()),'preferred_conflict_frames':int(overrides.sum()),
                'conflict_override_publications':int(z[-1,30]-x[item['event_frame']-1,30]),
                'all_preferred_keep_ambiguity':bool(np.all(z[overrides,28]>0)),
                'new_flags_agree':bool(np.array_equal(z[:,29],z[:,31])),
                'all_ordinary_new_counter_zero':bool(np.all(x[:,20:27]==0))})
        report['traces'][label]=rows;save()
    # Calibrations precede candidate captures. Reuse original058 recognizer unchanged.
    report['calibration']=[{'case':old['fixtures'][i],'windows':response.calibration(item,policy)}
                            for i,item in enumerate(data)];save()
    binary,entry=build(output,f/'after',f/'candidate-probe.cpp','candidate-capture','off')
    report['builds'].append(entry)
    with audio_workspace() as scratch:
        for index,item in enumerate(data):
            captures=[response.capture(binary,Path(scratch),output/'observations',
                'case%02d-%s'%(index,name),item[name],item['pitch_st'],item['formant_st']) for name in ['base','pair']]
            a,astems,_,ameta=captures[0];b,bstems,_,bmeta=captures[1]
            delta=b.astype(np.float64)-a.astype(np.float64);stems=bstems.astype(np.float64)-astems.astype(np.float64)
            event=item['event_frame'];P=2**(item['pitch_st']/12)
            row={'case':old['fixtures'][index],'prefix_output_exact':bool(np.array_equal(a[:event],b[:event])),
                'captures':{'base':ameta,'pair':bmeta},'runtime_counters_zero':all(meta['maximum_observations'][k]==0 for meta in [ameta,bmeta] for k in COUNTERS),
                'projections':{name:[response.scan(signal,item,width,policy) for width in policy['observer']['windows_frames']]
                  for name,signal in [('output',delta[:,0]),('periodic',stems[:,0]),('innovation',stems[:,2])]},
                'output_peak':float(np.max(np.abs(b))),'delta_sha256':hashlib.sha256(delta.tobytes()).hexdigest(),'output_pitch':[]}
            for offset in [0,2400]:
                first,last=event+offset,event+offset+4800
                cfg=dict(fmin=25.,fmax=2200.,threshold=.15,rms_floor=1e-6,start_frame=first,stop_frame=last)
                source=yin_f0(item['pair'],48000,**cfg);observed=yin_f0(b,48000,**cfg)
                t=np.arange(len(b))/48000;ideal=.2*np.sin(2*np.pi*item['source_hz']*P*t)
                target=yin_f0(ideal,48000,**cfg)
                def error(o,hz):return float(1200*np.log2(o['frequency_hz']/hz)) if o['voiced'] else None
                qualified=source['voiced'] and target['voiced'] and abs(error(source,item['source_hz']))<=25 and abs(error(target,item['source_hz']*P))<=25
                e=error(observed,item['source_hz']*P)
                row['output_pitch'].append({'support':[first,last],'source':source,'ideal':target,'observed':observed,
                  'source_and_ideal_qualified':bool(qualified),'error_cents':e,
                  'gate':bool(observed['voiced'] and abs(e)<=25) if qualified else None})
            report['cases'].append(row);save()
    report['frozen_sources_unchanged']=freeze['sources']=={k:sha256(f/k) for k in freeze['sources']}
    report['status']='complete-diagnostic-not-production-qualified';report['audio_retained']=False
    save();print(output/'summary.json')

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('prepare');a.add_argument('--before',type=Path,required=True);a.add_argument('--response-freeze',type=Path,required=True)
    a.add_argument('--trace-probe',type=Path,required=True);a.add_argument('--output',type=Path,required=True)
    a=sub.add_parser('run');a.add_argument('--freeze',type=Path,required=True);a.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.command=='prepare':print(prepare(a.before.resolve(),a.response_freeze.resolve(),a.trace_probe.resolve(),a.output.resolve()))
    else:run(a.freeze.resolve(),a.output.resolve())
if __name__=='__main__':main()
