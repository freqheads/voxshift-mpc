"""Agent033 frozen actual-core transfer invariants; opt-in, synthetic inputs only.

prepare freezes recipes, exact bytes' hashes, source snapshots and gates before
run compiles/captures. DSP Lab owns signal primitives, includes, float transport,
workspace and provenance. The adapter composes VoxShift controls and assertions.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import normal_noise, stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
PIN = 'efad9cf9ab572b5a75f5a61f5e653a7e1c720c61'
PROBE = Path('tests/rolling100_033_control_probe.cpp')
SELF = Path('tests/rolling100_033_control_properties.py')
RATES = [8000, 44100, 48000, 96000, 192000]
SETTINGS = dict(maxCaptureIntervalMs=1., modelGainTimeSeconds=.00035,
                minimumPitchWindowPeriods=1., maximumFormantSemitones=24.,
                envelopeProfile='vocal180Hz2F0', stabilizeTargetPhase=True,
                initializePitchFromFirstEstimate=True, invalidateModelOnUnvoiced=True)
BASE = dict(pitch=7., formant=-5., drive=.65, mix=1., gain=1., bypass=False, mode=0, link=False)
POLICY = {
    'schema': 'voxshift-rolling100-agent033-control-policy-v1',
    'objective': 'Actual RealtimeEngine control transfer properties and C++ tick/reset allocation checks. No sound-reference, listening, host/device or CPU-deadline qualification.',
    'rates_hz': RATES, 'settings': SETTINGS, 'profile': 'r6-phase-envelope',
    'latency_samples': 0, 'alignment_samples': 0, 'gain_fit': False,
    'reset': 'Each capture prepares and resets a fresh instance to its exact static controls before frame0; hot reset after last output. All frames including startup/tail tested.',
    'exact_routes': 'Numeric Float equality, allowing either signed zero: neutral P/F=0 mode0 Drive0 yields sanitized dry times accepted Float gain; Mix0 with nonzero P/F yields sanitized dry times Float gain; reset Bypass=true yields sanitized dry independent of Drive/Gain/Mode/Mix/Link.',
    'input_sanitation': 'Expected route uses finite Float input clamped independently to +/-8. No normalization or output clamp.',
    'mix_relation': 'Separate fresh identical instances at Mix0, Mix1, Mix=m; compare y_m with (1-m)*y_0+m*y_1 in Float64. Other controls identical; m is accepted Float32.',
    'gain_relation': 'Separate fresh identical instances differ only in static Output Gain; compare y_g against accepted Float32 g times y_1 in Float64.',
    'rounding_bound': 'For Mix: abs(m)*ulp32(y_1)+ulp32(y_m)+16*eps64*(abs(y_0)+abs(y_1)+abs(expected))+minsub32. For Gain: abs(g)*ulp32(y_1)+ulp32(y_g)+16*eps64*(abs(y_1)+abs(expected))+minsub32. ulp32 is max spacing to adjacent finite Float32 values. This conservative envelope accounts for quantization of each observed Float endpoint and double arithmetic; no gain/delay fit and no global absolute floor.',
    'nonlinearity': 'With P/F0 mode0 Mix1 Gain1, Drive0 must preserve input scaling within the same Float envelope; Drive0.8 full-vs-half input must differ from linear scaling by >1e-4 peak and >1e-5 RMS over active body.',
    'dc_stability': 'Separate neutral constant stereo DC capture at Drive1: last20ms of 350ms DC body and last20ms of650ms zero tail each peak<=1e-6; all outputs finite, full output peak<=4. No output normalization.',
    'allocation_scope': 'Reuse existing realtime_lifecycle_probe.cpp scalar/array/aligned C++ new/delete interceptor; zero during every tick and cold/hot explicit reset. Compile forced-new/delete positive control for both scopes. Direct C allocation, library internals, locking and deadlines are not proved.',
    'ordinary_diagnostics': 'Asymmetric regular and DC captures require zero model/filter/history failure counters. Stress finite extremes retain diagnostics independently; fallback counts do not replace transfer assertions.',
    'failure_policy': 'Retain all failed scalar checks and first causal witness per check with exact Float hex, source recipe/hash, controls, causal prefix and short output window. No engine edits or threshold relaxation.',
}


def digest(values):
    import hashlib
    return hashlib.sha256(np.asarray(values, dtype='<f4').tobytes()).hexdigest()


def fixtures(rate):
    before, body, tail = [round(x*rate) for x in (.02, .18, .65)]
    t = time_axis(rate, body)
    l = tone(t,137,.16)+tone(t,274,.055)+tone(t,411,.017)+normal_noise(.0005,body,seed=33001)
    r = .61*tone(t+1/(11*137),137,.16)-tone(t,274,.039)+normal_noise(.0003,body,seed=33002)
    regular = np.zeros((before+body+tail,2),np.float32)
    regular[before:before+body] = stereo(l,r)
    quiet = stereo(tone(time_axis(rate,64),997,1e-20), tone(time_axis(rate,64),619,3e-25))
    bits = np.array([1,2,3,7,31,1023,0x007fffff,0x80000001,0x80000002,0x807fffff,0,0x80000000],'<u4')
    sub = np.resize(bits,128).view('<f4').reshape(64,2)
    huge = np.array([[np.finfo(np.float32).max,-np.finfo(np.float32).max], [8.5,-9.], [1e20,-1e20],[-8.,8.]],np.float32)
    huge = np.tile(huge,(8,1))
    voiced = regular[before:before+body]
    stress = np.concatenate((quiet,sub,voiced,quiet,sub,huge,quiet,sub,np.zeros((tail,2),np.float32)))
    active = stereo(.31+tone(t,137,.24)+tone(t,411,.07),-.19+tone(t,137,.13)+tone(t,274,.04))
    nonlinear = np.zeros_like(regular); nonlinear[before:before+body]=active
    dc_body = round(.35*rate)
    dc = np.zeros((before+dc_body+tail,2),np.float32);dc[before:before+dc_body] = [.27,-.19]
    return {
        'asymmetric': (regular,dict(body_start=before,body_stop=before+body,tail=tail)),
        'stress': (stress,dict(quiet_frames_each=64,subnormal_frames_each=64,extreme_frames=32,body_start=128,body_stop=128+body,tail=tail)),
        'nonlinear': (nonlinear,dict(body_start=before,body_stop=before+body,tail=tail)),
        'nonlinear-half': ((nonlinear*.5).astype(np.float32),dict(body_start=before,body_stop=before+body,tail=tail)),
        'dc': (dc,dict(body_start=before,body_stop=before+dc_body,tail=tail)),
    }


def source_paths():
    return [PROBE,SELF,Path('tests/realtime_lifecycle_probe.cpp'),*sorted(p.relative_to(ROOT) for p in (ROOT/'plugins/VoxShift/src').glob('*.h'))]


def prepare(folder):
    package = toolchain()
    if package.get('source_commit')!=PIN or package.get('editable_install'):
        raise ValueError('Fresh published-pin environment required')
    folder.mkdir(parents=True,exist_ok=False)
    sources={str(p):sha256(ROOT/p) for p in source_paths()}
    for p in source_paths():
        dest=folder/'sources'/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/p,dest)
    inc=get_include()
    shared={str(p.relative_to(inc)):sha256(p) for p in sorted(inc.rglob('*.hpp'))}
    flags=['-std=c++17','-O2','-fvisibility=hidden','-fvisibility-inlines-hidden','-ffunction-sections','-fdata-sections']
    if platform.system()=='Darwin':
        sdk=subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip()
        flags+=['-isystem',str(Path(sdk)/'usr/include/c++/v1')]
    compiler=os.environ.get('CXX','c++')
    inventory={str(rate):{name:dict(sha256=digest(audio),frames=len(audio),markers=markers)
               for name,(audio,markers) in fixtures(rate).items()} for rate in RATES}
    write_json(folder/'policy.json',POLICY)
    write_json(folder/'freeze.json',dict(schema='voxshift-agent033-freeze-v1',policy=POLICY,policy_sha256=sha256(folder/'policy.json'),
        source_sha256=sources,shared_header_sha256=shared,inputs=inventory,dsp_lab=package,compiler=compiler,flags=flags,
        compiler_version=subprocess.check_output([compiler,'--version'],text=True),
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        note='This manifest and source snapshots were written before any compilation/capture. Inputs generated twice and required byte-identical hashes.'))
    print(folder/'freeze.json',flush=True)


def ulp32(values):
    x=np.asarray(values,dtype=np.float32)
    return np.maximum(np.abs(np.nextafter(x,np.float32(np.inf)).astype(np.float64)-x.astype(np.float64)),
                      np.abs(x.astype(np.float64)-np.nextafter(x,np.float32(-np.inf)).astype(np.float64)))


def run(folder):
    freeze_path=folder/'freeze.json'; frozen=json.loads(freeze_path.read_text())
    if frozen['policy']!=POLICY or sha256(folder/'policy.json')!=frozen['policy_sha256']:
        raise ValueError('Frozen policy changed')
    if toolchain()!=frozen['dsp_lab'] or toolchain().get('source_commit')!=PIN:
        raise ValueError('Pinned package changed')
    for relative,value in frozen['source_sha256'].items():
        if sha256(folder/'sources'/relative)!=value or sha256(ROOT/relative)!=value:
            raise ValueError('Frozen/live source mismatch before capture: '+relative)
    inc=get_include()
    if {str(p.relative_to(inc)):sha256(p) for p in sorted(inc.rglob('*.hpp'))}!=frozen['shared_header_sha256']:
        raise ValueError('Installed shared headers changed')
    data={rate:fixtures(rate) for rate in RATES}
    for rate,items in data.items():
        for name,(source,_) in items.items():
            if digest(source)!=frozen['inputs'][str(rate)][name]['sha256']:
                raise ValueError('Frozen input bytes changed')
    captures=folder/'captures';captures.mkdir(exist_ok=False)
    report=dict(schema='voxshift-agent033-control-report-v1',status='running',freeze_sha256=sha256(freeze_path),
        policy=POLICY,builds=[],captures=[],checks=[],failures=[],sources_unchanged=None,
        qualification='Actual-core scalar sample-tick functional proof only; no wrapper/device/listening/CPU claim.')
    def save():write_json(folder/'summary.json',report)
    def check(name,passed,**details):
        row=dict(name=name,passed=bool(passed),**details);report['checks'].append(row)
        if not passed:report['failures'].append(row)
        save();return row
    with audio_workspace() as scratch_name:
        scratch=Path(scratch_name);binaries={}
        for forced in (False,True):
            binary=folder/('control-probe-forced' if forced else 'control-probe')
            cmd=[frozen['compiler'],*frozen['flags'],'-DVOXSHIFT_LIFECYCLE_FORCE_ALLOCATION='+str(int(forced)),
                 '-I'+str(folder/'sources/plugins/VoxShift/src'),'-I'+str(inc),str(folder/'sources'/PROBE),'-o',str(binary)]
            build=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
            report['builds'].append(dict(command=cmd,returncode=build.returncode,stdout=build.stdout,stderr=build.stderr,binary_sha256=sha256(binary) if binary.exists() else None))
            save();build.check_returncode();binaries[forced]=binary
        cache={}
        def capture(rate,fixture,c,forced=False):
            accepted={k:(float(np.float32(v)) if k in ('pitch','formant','drive','mix','gain') else v) for k,v in c.items()}
            key=(rate,fixture,json.dumps(accepted,sort_keys=True),forced)
            if key in cache:return cache[key]
            case='case-'+str(len(report['captures'])).zfill(3);meta=scratch/(case+'.json')
            block=[1,37,128,511][len(report['captures'])%4]
            cmd=[binaries[forced],rate,*[accepted[k] for k in ('pitch','formant','drive','mix','gain')],int(c['bypass']),c['mode'],int(c['link']),block,meta,1]
            source=data[rate][fixture][0]
            audio=render_float32(cmd,source);metadata=json.loads(meta.read_text())
            row=dict(id=case,rate=rate,fixture=fixture,input_sha256=digest(source),output_sha256=digest(audio),metadata=metadata)
            write_json(captures/(case+'.json'),row);report['captures'].append(row)
            if forced:
                check(case+'-allocation-positive-control',all(metadata[x]>0 for x in ('tick_cpp_allocations','tick_cpp_deallocations','reset_cpp_allocations','reset_cpp_deallocations')),case=case)
            else:
                check(case+'-noalloc-zeroqueue',metadata['latency_samples']==0 and all(metadata[x]==0 for x in ('tick_cpp_allocations','tick_cpp_deallocations','reset_cpp_allocations','reset_cpp_deallocations','nonfinite_output_frames')),case=case)
                if fixture!='stress':
                    check(case+'-ordinary-diagnostics',all(metadata[x]==0 for x in ('maximum_model_failures','maximum_filter_failures','maximum_future_reads','maximum_stale_reads')),case=case)
            result=(audio,row);cache[key]=result;return result
        def compare(name,rate,fixture,actual_row,expected,bound=None,relation=None):
            actual,row=actual_row;actual64=actual.astype(np.float64);expected=np.asarray(expected,dtype=np.float64)
            error=abs(actual64-expected);threshold=np.zeros_like(error) if bound is None else bound
            failed=error>threshold;passed=not np.any(failed)
            detail=dict(rate=rate,fixture=fixture,case=row['id'],max_absolute_error=float(error.max()),
                        max_declared_bound=float(np.max(threshold)),relation=relation or 'Exact numeric Float equality')
            if not passed:
                frame,channel=np.argwhere(failed)[0];frame=int(frame);channel=int(channel)
                witness=folder/'witnesses'/(name+'-'+str(rate)+'-'+fixture+'.json');witness.parent.mkdir(exist_ok=True)
                source=data[rate][fixture][0];prefix=witness.with_suffix('.prefix.f32');source[:frame+1].astype('<f4').tofile(prefix)
                excerpt=actual[max(0,frame-8):frame+9].copy();out=witness.with_suffix('.output-window.f32');excerpt.astype('<f4').tofile(out)
                detail['witness']=str(witness)
                write_json(witness,dict(schema='voxshift-agent033-first-failure-v1',name=name,rate=rate,fixture=fixture,frame=frame,channel=channel,
                    actual=float(actual[frame,channel]),actual_hex=float(actual[frame,channel]).hex(),
                    expected=float(expected[frame,channel]),expected_hex=float(expected[frame,channel]).hex(),
                    absolute_error=float(error[frame,channel]),declared_bound=float(threshold[frame,channel]),
                    raw_input_frame=[float(x).hex() for x in source[frame]],controls=row['metadata']['controls'],case=row['id'],
                    source_sha256=row['input_sha256'],causal_input_prefix=str(prefix),causal_input_prefix_sha256=sha256(prefix),
                    output_window=str(out),output_window_sha256=sha256(out),output_window_start=max(0,frame-8),freeze_sha256=sha256(freeze_path)))
            check(name,passed,**detail)
        base=dict(BASE);neutral=dict(BASE,pitch=0.,formant=0.,drive=0.,mix=.37)
        capture(8000,'asymmetric',base,True)
        for rate in RATES:
            for fixture in ('asymmetric','stress'):
                source=data[rate][fixture][0];dry=np.clip(source.astype(np.float64),-8.,8.)
                for gain in (.7,1.6):
                    c=dict(neutral,gain=gain)
                    result=capture(rate,fixture,c)
                    expected=(dry*float(np.float32(gain))).astype(np.float32)
                    compare('neutral-drive0-gain'+str(gain),rate,fixture,result,expected)
                for gain in (.25,.7,1.,1.6):
                    c=dict(base,mix=0.,gain=gain)
                    result=capture(rate,fixture,c)
                    expected=(dry*float(np.float32(gain))).astype(np.float32)
                    compare('mix0-dry-gain'+str(gain),rate,fixture,result,expected)
                for mode,drive,gain,mix,link in ((0,0.,.25,.17,False),(1,.65,1.6,.83,False),(2,1.,4.,1.,True)):
                    c=dict(base,bypass=True,mode=mode,drive=drive,gain=gain,mix=mix,link=link)
                    compare('reset-bypass-mode'+str(mode),rate,fixture,capture(rate,fixture,c),dry.astype(np.float32))
                endpoint0=capture(rate,fixture,dict(base,mix=0.))[0]
                endpoint1=capture(rate,fixture,dict(base,mix=1.))[0]
                middle=capture(rate,fixture,dict(base,mix=.37))
                m=float(np.float32(.37));expected=(1-m)*endpoint0.astype(np.float64)+m*endpoint1.astype(np.float64)
                bound=abs(m)*ulp32(endpoint1)+ulp32(middle[0])+16*np.finfo(np.float64).eps*(abs(endpoint0.astype(np.float64))+abs(endpoint1.astype(np.float64))+abs(expected))+float(np.nextafter(np.float32(0),np.float32(1)))
                compare('static-mix-separate-instances',rate,fixture,middle,expected,bound,'y_m=(1-m)y_0+m*y_1; no fit')
                for gain in (.7,1.6):
                    result=capture(rate,fixture,dict(base,mix=.37,gain=gain));g=float(np.float32(gain))
                    expected=g*middle[0].astype(np.float64)
                    bound=abs(g)*ulp32(middle[0])+ulp32(result[0])+16*np.finfo(np.float64).eps*(abs(middle[0].astype(np.float64))+abs(expected))+float(np.nextafter(np.float32(0),np.float32(1)))
                    compare('output-gain-homogeneity-'+str(gain),rate,fixture,result,expected,bound,'y_g=g*y_gain1; no fit')
                # Release this fixture's cached arrays; scalar evidence already saved.
                cache={k:v for k,v in cache.items() if not (k[0]==rate and k[1]==fixture)}
            c=dict(neutral,mix=1.,gain=1.)
            for drive in (0.,.8):
                full=capture(rate,'nonlinear',dict(c,drive=drive));half=capture(rate,'nonlinear-half',dict(c,drive=drive))
                error=full[0].astype(np.float64)-2*half[0].astype(np.float64)
                markers=data[rate]['nonlinear'][1];body=error[markers['body_start']:markers['body_stop']]
                peak=float(abs(body).max());error_rms=float(rms(body))
                if drive==0.:
                    bound=2*ulp32(half[0])+ulp32(full[0])+16*np.finfo(np.float64).eps*(abs(full[0].astype(np.float64))+2*abs(half[0].astype(np.float64)))+float(np.nextafter(np.float32(0),np.float32(1)))
                    compare('drive0-input-scaling-control',rate,'nonlinear',full,2*half[0].astype(np.float64),bound)
                else:
                    check('drive-adds-nonlinearity',peak>1e-4 and error_rms>1e-5,rate=rate,peak_scaling_residual=peak,rms_scaling_residual=error_rms,full_case=full[1]['id'],half_case=half[1]['id'])
            dc,row=capture(rate,'dc',dict(c,drive=1.));markers=data[rate]['dc'][1];last20=round(.02*rate)
            dc_peak=float(abs(dc[markers['body_stop']-last20:markers['body_stop']]).max());tail_peak=float(abs(dc[-last20:]).max());peak=float(abs(dc).max())
            check('drive-dc-tail-stability',dc_peak<=1e-6 and tail_peak<=1e-6 and peak<=4.,rate=rate,last20ms_dc_body_peak=dc_peak,last20ms_zero_tail_peak=tail_peak,whole_output_peak=peak,case=row['id'])
            print('Completed',rate,'Hz; failures:',len(report['failures']),flush=True)
            cache.clear()
    report['sources_unchanged']=all(sha256(ROOT/p)==v and sha256(folder/'sources'/p)==v for p,v in frozen['source_sha256'].items())
    report['source_snapshot_unchanged']=all(sha256(folder/'sources'/p)==v for p,v in frozen['source_sha256'].items())
    report['status']='passed' if not report['failures'] and report['sources_unchanged'] else 'failed'
    report['passing_checks']=sum(row['passed'] for row in report['checks']);report['failing_checks']=len(report['failures'])
    report['successful_audio_retained']=False;report['failed_causal_witnesses_retained']=True
    save();print(folder/'summary.json',flush=True)
    return 0 if report['status']=='passed' else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','run']);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();folder=args.output.resolve()
    if args.command=='prepare':prepare(folder);return 0
    return run(folder)

if __name__=='__main__':sys.exit(main())
