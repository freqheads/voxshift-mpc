#!/usr/bin/env python3
"""VoxShift-only detector-band A/B policy over the SDK host/SSH and DSP Lab.

No compiler, installer, app restart, scheduling or recording support. Root supplies
fresh matched SDK binaries/receipt. All device execution is through existing
VerifiedRemote; native float32 transport and timing/pairing are existing APIs.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shlex
import sys
import tarfile
import time
import numpy as np
from dsp_lab.benchmark import paired_order, summarize_pairs, validate_sample
from dsp_lab.hosts import render_float32
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import time_axis, tone, stereo, normal_noise, log_sweep
from dsp_lab.workspace import audio_workspace

PIN = 'a9406cb434876ba8ab3d977e418b573e49b562d4'
RATE, BLOCK, WARMUP, ITERATIONS, PAIRS = 44100, 128, 242, 2048, 6
FRAMES = (WARMUP + ITERATIONS) * BLOCK
DEADLINE = BLOCK / RATE
OWN = Path(__file__).resolve()
PROBE_SOURCE = OWN.parent / 'pitch_band_probe.cpp'
PROBE_RECEIPT = OWN.parent / 'probe-source.json'
DEFAULT_REMOTE_ADAPTER = Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/comparison/rolling100_arm_functional.py')
DEFAULT_SDK = Path('/private/tmp/voxshift-latency2/root/sdk-build014/freeze')


def ident(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def source(case):
    """Plugin-owned procedural diagnostic recipe. No file/library audio input."""
    t = time_axis(RATE, FRAMES)
    hz = case['hz']
    kind = case['fixture']
    def rich(frequency):
        # Fixed input transfer design, no output fitting or normalization.
        value = np.zeros(FRAMES, dtype=np.float64)
        for h in range(1, min(96, int(18000. / frequency)) + 1):
            f = h * frequency
            weight = (0.05 + np.exp(-.5*((f-800.)/170.)**2)
                      + .65*np.exp(-.5*((f-1600.)/240.)**2)
                      + .4*np.exp(-.5*((f-3200.)/400.)**2)) / h
            value += tone(t, f, .13*weight)
        return value
    left = rich(hz)
    right = .7 * left
    if kind in ('boundary-hf', 'hf-rich'):
        left += tone(t, 12000., .045) + tone(t, 15000., .045)
        right += tone(t, 12000., -.0315) + tone(t, 15000., .0315)
    elif kind == 'recovery':
        # Leading, middle and final silence are all timed and retained.
        env = (((t >= .1) & (t < 1.0)) | ((t >= 2.2) & (t < 4.5))).astype(float)
        left *= env; right *= env
        left[int(2.2*RATE)] += .2; right[int(2.2*RATE)] -= .14
    elif kind == 'rich-noise':
        left += normal_noise(.035, FRAMES, seed=7015)
        right += normal_noise(.035, FRAMES, seed=8010)
    elif kind == 'hf-only':
        left = log_sweep(t, 12000., 20000., .16) + tone(t, 15000., .06)
        right = -.7 * left
    elif kind == 'opposite':
        right = -left
    elif kind == 'one-sided-transient':
        right = np.zeros(FRAMES)
        for seconds in (.05, .35, 1.2, 2.9, 4.8):
            left[int(seconds*RATE)] += .2
    result = stereo(left, right).astype('<f4')
    if result.shape != (FRAMES, 2) or not np.isfinite(result).all() or np.max(np.abs(result)) > 1.:
        raise ValueError('Procedural diagnostic source outside predeclared domain')
    return result


def cases():
    rows = []
    def add(name, hz, fixture='rich', pitch=12, formant=-12, mode=0, drive=0):
        rows.append(dict(id=name, hz=hz, fixture=fixture, pitch=pitch, formant=formant,
                         mode=mode, drive=drive, mix=100, bypass=0, link=0, output=0))
    for hz in (65., 90., 109.5, 110.5, 220., 800.):
        for pitch in (-12, 12):
            add(f'rich-{hz:g}-p{pitch:+d}', hz,
                'boundary-hf' if hz == 109.5 else 'rich', pitch, -pitch)
    add('boundary110.5-hf-quantize-drive100', 110.5, 'boundary-hf', mode=1, drive=100)
    add('rich220-hf-robot-drive100', 220., 'hf-rich', -12, 12, mode=2, drive=100)
    add('recovery110.5-p+12', 110.5, 'recovery')
    add('recovery220-p-12', 220., 'recovery', -12, 12)
    add('rich-noise220', 220., 'rich-noise')
    add('hf-only12k20k-robot-drive100', 220., 'hf-only', mode=2, drive=100)
    add('opposite220-quantize-drive100', 220., 'opposite', mode=1, drive=100)
    add('one-sided110.5-transients-robot-drive100', 110.5, 'one-sided-transient', mode=2, drive=100)
    assert len(rows) == 20
    return rows



def observe_pitch(samples, channel):
    result=yin_f0(samples,RATE,fmin=20.,fmax=3000.,threshold=.15,rms_floor=1.e-6,
                  start_frame=len(samples)-RATE//2,stop_frame=len(samples),channel=channel)
    return {key:result[key] for key in ('voiced','reason','frequency_hz','period_samples','confidence','rms')}


def pitch_check(samples, expected_hz):
    channels=[]
    for channel in (0,1):
        observation=observe_pitch(samples,channel)
        frequency=observation['frequency_hz']
        error=float(1200.*np.log2(frequency/expected_hz)) if observation['voiced'] and frequency is not None and np.isfinite(frequency) and frequency>0 else None
        channels.append({'channel':channel,'observation':observation,'error_cents':error,
                         'passed':bool(error is not None and np.isfinite(error) and abs(error)<=25.)})
    return {'expected_hz':expected_hz,'final_observation_seconds':.5,'cents_limit':25.,
            'fitting':'none','channels':channels,'passed':all(row['passed'] for row in channels)}


def package():
    result = toolchain()
    if result.get('source_commit') != PIN or result.get('editable_install'):
        raise ValueError('Use the fresh noneditable pinned DSP Lab dev17 interpreter')
    return result


def plan(args):
    out = args.output.resolve()
    if out.exists(): raise FileExistsError(out)
    root = args.root.resolve(strict=True)
    probe_recipe = json.loads(PROBE_RECEIPT.read_text())
    if sha256(PROBE_SOURCE) != probe_recipe['derived_sha256']:
        raise ValueError('Reviewed probe extension changed')
    rows = cases()
    # Freeze source-only synthetic identities before any plugin output exists.
    for case in rows:
        raw = source(case).tobytes()
        case['generated_synthetic_sha256'] = hashlib.sha256(raw).hexdigest()
    value = dict(schema='voxshift-pitch-band-callback-plan-v1', adapter=ident(OWN),
        package=package(), probe_source=ident(PROBE_SOURCE), probe_recipe=ident(PROBE_RECEIPT),
        build_receipt=ident(args.build_receipt), quality_receipt=ident(args.quality_receipt),
        libraries={'reference': ident(args.baseline), 'candidate': ident(args.candidate)},
        probe=ident(args.probe), remote_adapter=ident(args.remote_adapter),
        sdk_snapshot=str(args.sdk_snapshot.resolve(strict=True)),
        source_root=str(root), cases=rows, orders=paired_order(PAIRS),
        rate=RATE, block=BLOCK, warmup=WARMUP, iterations=ITERATIONS, deadline_seconds=DEADLINE,
        artifact_contract='Root-reviewed matched current wrappers; baseline80/10 versus candidate70/15, same paired-session/dev17 and SDK-O2. Build receipt is authoritative compiled/source/flag evidence; this adapter does not reconstruct a historical wrapper.',
        policy={'no_filtering_or_retries': True, 'comparison': 'Every case and each all/cold/measured cohort: candidate deadline-count,p99,max no greater than reference. Six paired p99/max differences also retained; no post-hoc tolerance.',
                'absolute': 'Candidate zero misses and max<128/44100; mean<=2ms,p99<=2.4ms. Report separately from comparative outcome.',
                'quality': 'Intentional detector change: cross output equality is not required. Root must bind passing source-specific functional/quality receipt before timing. Every timed run must equal its own untimed full output and final controls exactly.',
                'limits': 'Static modes/controls only, no per-callback automation/preset/Link events. Twenty declared diagnostics, not exhaustive61 or worst-case bound. No observer/state/backend execution counters. Actual SDK callback observations do not count installed MPC app/audio-device underruns.'})
    write_json(out, value); print(out)


def read_plan(path):
    value = json.loads(path.read_text())
    if value.get('schema') != 'voxshift-pitch-band-callback-plan-v1' or value['adapter'] != ident(OWN):
        raise ValueError('Unexpected or changed plan/adapter')
    if package() != value['package']: raise ValueError('Pinned interpreter changed')
    for key in ('probe_source', 'probe_recipe', 'build_receipt', 'quality_receipt', 'probe', 'remote_adapter'):
        if ident(value[key]['path']) != value[key]: raise ValueError('Bound artifact changed: '+key)
    for item in value['libraries'].values():
        if ident(item['path']) != item: raise ValueError('Bound library changed')
    if value['orders'] != [list(order) for order in paired_order(PAIRS)]: raise ValueError('Pairing changed')
    expected=cases()
    if [{k:v for k,v in case.items() if k!='generated_synthetic_sha256'} for case in value['cases']] != expected:
        raise ValueError('Workload changed')
    return value


def describe(rows):
    # Existing native helper uses NumPy percentiles; retain the same linear rule.
    values = np.asarray(rows, dtype=float)
    cohorts = {'all_callbacks_including_cold': values,
               'warmup': values[:WARMUP], 'measured': values[WARMUP:]}
    result={}
    for label, part in cohorts.items():
        if len(part)==0: raise ValueError('Incomplete timing cohort')
        result[label]={'callbacks':len(part)}
        for column, clock in enumerate(('wall','cpu')):
            data=part[:,column]
            result[label][clock]={'mean':float(np.mean(data)), 'p99':float(np.percentile(data,99,method='linear')),
                'max':float(np.max(data)), 'misses_ge_deadline':int(np.count_nonzero(data>=DEADLINE))}
    return result


def run(args):
    value=read_plan(args.plan); out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    if not args.quiet_window or args.target not in ('native','device'): raise ValueError('Root must name the active serial quiet window')
    report=dict(schema='voxshift-pitch-band-callback-result-v1',status='preflights',plan=ident(args.plan),
        target=args.target,quiet_window=args.quiet_window,started_unix=time.time(),observer_calibration=[],
        scope=value['policy']['limits'],preflights={},pairs={},comparisons={},device={},temporary_cleanup='pending')
    save=lambda:write_json(out/'summary.json',report)
    remote=None;directory=None
    probe=value['probe']['path'];libraries={k:v['path'] for k,v in value['libraries'].items()}
    owned=[]
    def text(command):
        rc,stdout,stderr=remote.text(command,timeout=60)
        if rc: raise RuntimeError('SDK Remote operation failed: '+stderr)
        return stdout
    try:
        if args.target=='device':
            spec=importlib.util.spec_from_file_location('pitch_band_existing_sdk_policy',value['remote_adapter']['path'])
            policy=importlib.util.module_from_spec(spec);spec.loader.exec_module(policy)
            remote=policy.remote_class(Path(value['sdk_snapshot']))('192.168.1.20')
            for key,command in [('architecture','uname -m'),('kernel','uname -r'),('cpu','cat /proc/cpuinfo'),('load_before','cat /proc/loadavg')]:
                report['device'][key]=text(command)
            if report['device']['architecture'].strip()!='aarch64':raise ValueError('Expected actual ARM64 MPC')
            directory=text('mktemp -d /tmp/voxshift-pitch-band.XXXXXX').strip()
            if not directory.startswith('/tmp/voxshift-pitch-band.') or any(c.isspace() for c in directory):raise ValueError('Bad owned directory')
            # Register every exact path before upload so partial tar failures clean up.
            owned=[directory+'/probe',directory+'/reference.so',directory+'/candidate.so',directory+'/metadata.json']
            payload=io.BytesIO()
            with tarfile.open(fileobj=payload,mode='w') as archive:
                archive.add(probe,arcname='probe')
                for label,path in libraries.items():archive.add(path,arcname=label+'.so')
            rc,_,error=remote.run('tar -xf - -C '+shlex.quote(directory),stdin=payload.getvalue(),timeout=60)
            if rc:raise RuntimeError(error)
            probe=directory+'/probe';libraries={k:directory+'/'+k+'.so' for k in libraries}
            text('chmod 755 '+shlex.join([probe,*libraries.values()]))
            actual={line.split()[-1].rsplit('/',1)[-1]:line.split()[0] for line in text('sha256sum '+shlex.join([probe,*libraries.values()])).splitlines()}
            expected={'probe':value['probe']['sha256'],**{k+'.so':v['sha256'] for k,v in value['libraries'].items()}}
            if actual!=expected:raise ValueError('SDK-transferred binary digest differs')
        # Independent recognizer calibration precedes plugin captures and timings.
        calibration_time=time_axis(RATE,FRAMES)
        for hz in (110.,400.,440.,1600.):
            calibration=stereo(tone(calibration_time,hz,.2),tone(calibration_time,hz,.14)).astype('<f4')
            report['observer_calibration'].append(pitch_check(calibration,hz))
        save()
        if not all(row['passed'] for row in report['observer_calibration']):
            raise ValueError('Independent pitch observer calibration failed before captures')
        def execute(case,label,timed,tag):
            read_plan(args.plan)
            data=source(case)
            if hashlib.sha256(data.tobytes()).hexdigest()!=case['generated_synthetic_sha256']:raise ValueError('Generated diagnostic changed')
            with audio_workspace() as scratch:
                metadata=directory+'/metadata.json' if remote else str(Path(scratch)/'metadata.json')
                argv=[probe,libraries[label],str(RATE),str(BLOCK),metadata,str(case['pitch']),str(case['formant']),str(int(timed)),
                      str(case['drive']),str(case['mode']),str(case['mix']),str(case['bypass']),str(case['link']),str(case['output'])]
                if remote:
                    rc,raw,stderr=remote.run(shlex.join(argv),stdin=data.tobytes(),timeout=240)
                    if rc:raise RuntimeError('Actual SDK probe failed: '+stderr)
                    record=json.loads(text('cat '+shlex.quote(metadata)))
                else:
                    audio=render_float32(argv,data);raw=audio.astype('<f4').tobytes()
                    record=json.loads(Path(metadata).read_text())
                if len(raw)!=FRAMES*8 or not np.isfinite(np.frombuffer(raw,dtype='<f4')).all():raise ValueError('Invalid full synthetic output')
                output_audio=np.frombuffer(raw,dtype='<f4').reshape(FRAMES,2)
                if not timed and case['fixture']=='rich' and case['hz'] in (220.,800.) and abs(case['pitch'])==12:
                    expected_hz=case['hz']*2.**(case['pitch']/12.)
                    record['unfitted_output_pitch']=pitch_check(output_audio,expected_hz)
                if record['frames']!=FRAMES or record['rate']!=RATE or record['block']!=BLOCK or record['latency_samples']!=0 or record['timed']!=timed:
                    raise ValueError('Executed native contract differs')
                if len(record['callbacks'])!=WARMUP+ITERATIONS:raise ValueError('Incomplete callback array')
                if timed:
                    for row in record['callbacks']:validate_sample(dict(wall_seconds=row[0],cpu_seconds=row[1],iterations=1,warmup_iterations=0))
                elif any(a or b for a,b in record['callbacks']):raise ValueError('Untimed preflight contains timings')
                physical=np.asarray([case[k] for k in ('output','pitch','formant','link','mode','drive','mix','bypass')],dtype=np.float32)
                expected=(physical-np.asarray([-24,-12,-12,0,0,0,0,0],dtype=np.float32))/np.asarray([36,24,24,1,2,100,100,1],dtype=np.float32)
                if not np.allclose(record['normalized_controls'],expected,rtol=0,atol=1.e-7):raise ValueError('Actual native controls differ')
                own={'output_sha256':hashlib.sha256(raw).hexdigest(),'normalized_controls':record['normalized_controls'],
                     'rate':record['rate'],'block':record['block'],'frames':record['frames'],'latency_samples':record['latency_samples'],'clock':record['clock']}
                write_json(out/(tag+'.json'),dict(argv=argv,output_scope='Only generated synthetic float32; discarded after digest/finite checks',own=own,metadata=record))
                return record,own
        # ALL forty own preflights precede ANY callback timing.
        for case in value['cases']:
            report['preflights'][case['id']]={}
            for label in ('reference','candidate'):
                record,own=execute(case,label,False,case['id']+'-'+label+'-preflight')
                report['preflights'][case['id']][label]={'own':own,'unfitted_output_pitch':record.get('unfitted_output_pitch')}
            save()
        pitch_gates=[row['unfitted_output_pitch'] for variants in report['preflights'].values() for row in variants.values() if row['unfitted_output_pitch'] is not None]
        report['all_untimed_output_pitch_gates_pass']=len(pitch_gates)==8 and all(row['passed'] for row in pitch_gates)
        save()
        if not report['all_untimed_output_pitch_gates_pass']:
            raise ValueError('Untimed rich220/800 output pitch gate failed; all preflights retained, no timing')
        report['status']='timing';save()
        for case in value['cases']:
            entries=[]
            for index,order in enumerate(value['orders']):
                pair={'order':order,'callback_summary':{}}
                for label in order:
                    record,own=execute(case,label,True,f'{case["id"]}-pair{index}-{label}')
                    if own!=report['preflights'][case['id']][label]['own']:raise ValueError('Timed own full-output/control identity failed')
                    rows=record['callbacks']
                    measured=np.asarray(rows[WARMUP:],dtype=float)
                    pair[label]=dict(wall_seconds=float(measured[:,0].sum()),cpu_seconds=float(measured[:,1].sum()),iterations=ITERATIONS,warmup_iterations=WARMUP)
                    pair['callback_summary'][label]=describe(rows)
                entries.append(pair);report['pairs'][case['id']]=summarize_pairs(entries);save()
            # Preserve boundaries when aggregating warmup and measured cohorts.
            cohort_stats={}
            for label in ('reference','candidate'):
                data=[np.asarray(json.loads((out/f'{case["id"]}-pair{i}-{label}.json').read_text())['metadata']['callbacks']) for i in range(PAIRS)]
                combined={'all_callbacks_including_cold':np.concatenate(data),'warmup':np.concatenate([r[:WARMUP] for r in data]),'measured':np.concatenate([r[WARMUP:] for r in data])}
                cohort_stats[label]={}
                for cohort,arr in combined.items():
                    cohort_stats[label][cohort]={clock:{'mean':float(arr[:,j].mean()),'p99':float(np.percentile(arr[:,j],99,method='linear')),'max':float(arr[:,j].max()),'misses_ge_deadline':int(np.count_nonzero(arr[:,j]>=DEADLINE))} for j,clock in enumerate(('wall','cpu'))}
            gates={}
            for cohort in ('all_callbacks_including_cold','warmup','measured'):
                a,b=(cohort_stats[label][cohort]['wall'] for label in ('reference','candidate'))
                gates[cohort]={'deadline_count_no_worse':b['misses_ge_deadline']<=a['misses_ge_deadline'],'p99_no_worse':b['p99']<=a['p99'],'maximum_no_worse':b['max']<=a['max'],
                    'absolute_zero_misses':b['misses_ge_deadline']==0,'absolute_max_below_deadline':b['max']<DEADLINE,'mean_headroom':b['mean']<=.002,'p99_headroom':b['p99']<=.0024}
            report['comparisons'][case['id']]={'cohorts':cohort_stats,'gates':gates}
            save()
        report['deadline_count_no_increase_observed']=all(g['deadline_count_no_worse'] for c in report['comparisons'].values() for g in c['gates'].values())
        report['comparative_no_increase_observed']=all(g[k] for c in report['comparisons'].values() for g in c['gates'].values() for k in ('deadline_count_no_worse','p99_no_worse','maximum_no_worse'))
        report['absolute_headroom_pass']=all(g[k] for c in report['comparisons'].values() for g in c['gates'].values() for k in ('absolute_zero_misses','absolute_max_below_deadline','mean_headroom','p99_headroom'))
        report['status']='completed_descriptive_callback_comparison';save()
    except Exception as error:
        report.update(status='failed_retained',error=repr(error));save();raise
    finally:
        if remote:
            try:
                if directory:
                    rc,_,err=remote.text('rm -f '+shlex.join(owned),timeout=60)
                    if rc:raise RuntimeError(err)
                    rc,_,err=remote.text('rmdir '+shlex.quote(directory),timeout=60)
                    if rc:raise RuntimeError(err)
                    report['temporary_cleanup']='Exact owned binaries/metadata and empty remote directory removed'
            except Exception as error:report['temporary_cleanup']='Cleanup failure retained: '+repr(error)
            remote.close()
        else:report['temporary_cleanup']='DSP Lab audio_workspace scopes closed; no generated audio retained'
        report['ended_unix']=time.time();save()
    print(out/'summary.json')


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('plan')
    for name in ('baseline','candidate','probe','build-receipt','quality-receipt','root','output'):s.add_argument('--'+name,type=Path,required=True)
    s.add_argument('--remote-adapter',type=Path,default=DEFAULT_REMOTE_ADAPTER);s.add_argument('--sdk-snapshot',type=Path,default=DEFAULT_SDK);s.set_defaults(func=plan)
    s=sub.add_parser('run');s.add_argument('--plan',type=Path,required=True);s.add_argument('--target',choices=('native','device'),required=True);s.add_argument('--quiet-window',required=True);s.add_argument('--output',type=Path,required=True);s.set_defaults(func=run)
    args=p.parse_args();args.func(args)

if __name__=='__main__':main()
