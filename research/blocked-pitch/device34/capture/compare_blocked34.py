#!/usr/bin/env python3
"""SDK32-to-blocked34 full-stream qualification and unchanged priority screen over the existing SDK/DSP Lab host.

No compiler, installer, app restart, scheduling or recording support. Root supplies
fresh matched SDK binaries/receipt. All device execution is through existing
VerifiedRemote; native float32 transport and timing/pairing are existing APIs.
"""
from __future__ import annotations
import argparse
import contextlib
import subprocess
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
from dsp_lab.provenance import sha256, write_json
from dsp_lab.signals import time_axis, tone, stereo, normal_noise, log_sweep
from dsp_lab.workspace import audio_workspace
from device34_policy import (OUT,Q30,SDK34,STUDY,READY,SOURCE,TOOLS,operation,ready,
    prerequisites,libraries,role_origins,tracker_contract,plan_contract,plan_origin_contract,read_json,
    ident as bound_ident,file_identity)

PIN = 'f3918c06f135b2a4a621f492a584627b6115c55f'
RATE, BLOCK, WARMUP, ITERATIONS, PAIRS = 44100, 128, 242, 2048, 6
FRAMES = (WARMUP + ITERATIONS) * BLOCK
DEADLINE = BLOCK / RATE
OWN = Path(__file__).resolve()
PROBE_SOURCE = Q30 / 'alternative_telemetry_probe.cpp'
PROBE_RECEIPT = Q30 / 'probe-build30-production.json'
QUALITY_ADAPTER = OWN.parent / 'alternative_quality30.py'
DEFAULT_REMOTE_ADAPTER = Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/comparison/rolling100_arm_functional.py')
DEFAULT_SDK = Path('/private/tmp/voxshift-latency2/root/sdk-build014/freeze')



def quality_module():
    spec=importlib.util.spec_from_file_location('voxshift_safe_software_quality',QUALITY_ADAPTER)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    return module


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




def timing_case_order():
    # Retained prospective timing order: rich220 down first, followed by
    # both rich110.5 directions and recovery/robot stresses. All original20 IDs remain exactly once; preflights stay original.
    priority=('rich-220-p-12','rich-110.5-p+12','rich-110.5-p-12','recovery110.5-p+12','recovery220-p-12','rich220-hf-robot-drive100')
    original=[case['id'] for case in cases()]
    result=[*priority,*[case_id for case_id in original if case_id not in priority]]
    if len(result)!=20 or len(set(result))!=20 or set(result)!=set(original):
        raise ValueError('Priority timing order must contain all original20 cases exactly once')
    return result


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


def plan(args):
    if args.output.exists():raise FileExistsError(args.output)
    with operation() as ctx:
        execution=ready(ctx)
        authorization=bound_ident(ctx,args.root_authorization) if args.root_authorization else None
        if args.target_identity=='native' and authorization:raise ValueError('Native planning cannot consume ARM authorization')
        gates=prerequisites(ctx,args.target_identity,authorization)
        target_libraries=libraries(ctx,args.target_identity)
        expected_quality=ctx['quality_plan']['frozen_named_quality_source_bindings']
        if quality_module().source_binding()!=expected_quality:raise ValueError('Unchanged named quality functions/policy required')
        rows=cases()
        for case in rows:case['generated_synthetic_sha256']=hashlib.sha256(source(case).tobytes()).hexdigest()
        if rows!=ctx['quality_plan']['inputs']['cases']:raise ValueError('Original20 full-source input/control identities changed')
        parent=read_json(ctx,args.parent_input_plan)
        if parent['cases']!=rows or bound_ident(ctx,args.parent_input_plan)!=ctx['quality_plan']['inputs']['parent']:
            raise ValueError('Original immutable parent input plan required')
        target='native' if args.target_identity=='native' else 'arm64'
        probe=ctx['old_build_receipts']['probe-production']['builds']['probe-'+target]['binary']
        value=dict(schema='voxshift-blocked34-full-priority-callback-plan-v1',study=STUDY,
            adapter=bound_ident(ctx,OWN),execution_binding=bound_ident(ctx,READY),source_binding=bound_ident(ctx,SOURCE),
            compiled_runtimes=ctx['compiled_runtimes'],capture_tools=ctx['tools']['package'],capture_tools_binding=bound_ident(ctx,TOOLS),
            parent_input_plan=bound_ident(ctx,args.parent_input_plan),build_receipt=bound_ident(ctx,SDK34/'build34.json'),
            role_origins=role_origins(ctx),quality_receipt=gates['quality'],native_member_witness=gates['native_witness'],
            libraries=target_libraries,probe=probe,probe_source=bound_ident(ctx,PROBE_SOURCE),probe_recipe=bound_ident(ctx,PROBE_RECEIPT),
            quality_adapter=bound_ident(ctx,QUALITY_ADAPTER),quality_source_binding=expected_quality,
            remote_adapter=execution['remote_adapter'],sdk_snapshot=execution['transport_sdk_snapshot'],
            cases=rows,orders=[list(order) for order in paired_order(PAIRS)],timing_case_order=timing_case_order(),
            rate=RATE,block=BLOCK,warmup=WARMUP,iterations=ITERATIONS,deadline_seconds=DEADLINE,
            candidate_composition='full',build_kind='current14-sdk32-snapshot1-selector5-to6-blocked8-runtime30-to32',
            tracker_contract=tracker_contract(),target_identity=args.target_identity,
            root_arm_authorization=authorization,arm_member_witness=gates['arm_witness'],
            role_policy={'quality-reference':'Reused actual30 original17-source COMMON5 numerical reference',
                         'pin17-reference':'Original frozen17 target-matched COMMON5 exact anchor',
                         'reference':'Reused actual SDK32 current14 full28 selector5 snapshot1 baseline, published30 runtime',
                         'candidate':'SDK34 current14 full28 selector6 snapshot1, actual BlockedRollingYin8, published32 f391 runtime'},
            artifact_contract='Explicit per-role runtime/source/library origins. Original17/COMMON5 reference bridge remains exact. Baseline32 to candidate34 arithmetic is intentionally nonexact and uses unchanged numeric/spectral/pitch gates. Capture-tools31 is separately bound.',
            policy=ctx['policy34'])
        plan_contract(value)
    write_json(args.output.resolve(),value)
    print(args.output.resolve())


def validate_plan(ctx,path,value=None):
    value=read_json(ctx,path) if value is None else value  # JSON-first; identities below reuse these exact bytes.
    if (value.get('schema')!='voxshift-blocked34-full-priority-callback-plan-v1' or value.get('study')!=STUDY
            or value.get('adapter')!=bound_ident(ctx,OWN) or value.get('execution_binding')!=bound_ident(ctx,READY)
            or value.get('source_binding')!=bound_ident(ctx,SOURCE) or value.get('compiled_runtimes')!=ctx['compiled_runtimes']
            or value.get('capture_tools')!=ctx['tools']['package'] or value.get('capture_tools_binding')!=bound_ident(ctx,TOOLS)):
        raise ValueError('Separate exact34 runtime/tooling/source/plan identity required')
    plan_contract(value)
    if value.get('target_identity') not in ('native','device'):raise ValueError('Explicit target plan required')
    gates=prerequisites(ctx,value['target_identity'],value['root_arm_authorization'])
    if value['quality_receipt']!=gates['quality'] or value['native_member_witness']!=gates['native_witness'] or value['arm_member_witness']!=gates['arm_witness']:
        raise ValueError('Actual completed34 functional/member prerequisites changed')
    if value['target_identity']=='native' and value['root_arm_authorization'] is not None:raise ValueError('Native plan cannot consume ARM authorization')
    for key in ('parent_input_plan','build_receipt','probe_source','probe_recipe','probe','remote_adapter','quality_adapter'):
        if bound_ident(ctx,value[key]['path'])!=value[key]:raise ValueError('Bound plan artifact changed: '+key)
    expected_libraries=libraries(ctx,value['target_identity'])
    if value['libraries']!=expected_libraries or value['role_origins']!=role_origins(ctx):
        raise ValueError('Exact four actual artifact origins/target libraries required')
    target='native' if value['target_identity']=='native' else 'arm64'
    expected_probe=ctx['old_build_receipts']['probe-production']['builds']['probe-'+target]['binary']
    execution=ready(ctx)
    if (value['probe']!=expected_probe or value['build_receipt']!=bound_ident(ctx,SDK34/'build34.json')
            or value['remote_adapter']!=execution['remote_adapter'] or value['sdk_snapshot']!=execution['transport_sdk_snapshot']):
        raise ValueError('Actual production30 probe/runtime32-compiled candidate34/verified transport binding differs')
    if value['parent_input_plan']!=ctx['quality_plan']['inputs']['parent']:
        raise ValueError('Original immutable parent input-plan identity changed')
    expected_quality=ctx['quality_plan']['frozen_named_quality_source_bindings']
    if value['quality_source_binding']!=expected_quality or quality_module().source_binding()!=expected_quality:
        raise ValueError('Frozen named quality functions/policy changed')
    if (value['cases']!=ctx['quality_plan']['inputs']['cases']
            or [{k:v for k,v in row.items() if k!='generated_synthetic_sha256'} for row in value['cases']]!=cases()
            or value['timing_case_order']!=timing_case_order() or value['policy']!=ctx['policy34']):
        raise ValueError('Original20 complete source/control/order/acceptance policy changed')
    return value


def read_plan(path,*,expected_identity=None,expected_target=None,expected_origins=None,
              expected_libraries=None,return_identity=False):
    # Exactly one fresh complete closure per existing setup/execute boundary.
    with operation() as ctx:
        value=read_json(ctx,path);identity=bound_ident(ctx,path)
        plan_origin_contract(value,identity,expected_identity=expected_identity,expected_target=expected_target,
                             expected_origins=expected_origins,expected_libraries=expected_libraries)
        value=validate_plan(ctx,path,value=value)
    return (value,identity) if return_identity else value




def describe(rows):
    # Existing native helper uses NumPy percentiles; retain the same linear rule.
    values = np.asarray(rows, dtype=float)[:,:2]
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
    if args.preflights_only and args.target!='native':
        raise ValueError('--preflights-only is native-only; it is not a reduced device cohort')
    value,plan_identity=read_plan(args.plan,expected_target=args.target,return_identity=True)
    if value['target_identity']!=args.target:raise ValueError('Native/device plans are separate and target-bound')
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    if not args.quiet_window or args.target not in ('native','device'): raise ValueError('Root must name the active serial quiet window')
    report=dict(schema='voxshift-blocked34-full-priority-callback-result-v1',status='preflights',plan=plan_identity,
        target=args.target,quiet_window=args.quiet_window,started_unix=time.time(),observer_calibration=[],
        scope=value['policy']['limits'],preflights={},pairs={},comparisons={},device={},temporary_cleanup='pending')
    report['tracker_contract']=value['tracker_contract']
    report['compiled_runtimes']=value['compiled_runtimes']
    report['capture_tools']=value['capture_tools']
    report['preflights_only']=args.preflights_only
    report['timing_started']=False
    report['cpu_admission']=False
    report['timing_case_order']=value['timing_case_order']
    report['preflight_case_order']=[case['id'] for case in value['cases']]
    report['recorded_timing_case_starts']=[]
    save=lambda:write_json(out/'summary.json',report)
    remote=None;directory=None
    probe=value['probe']['path'];libraries={k:v['path'] for k,v in value['libraries'].items()}
    owned=[];workspace_paths=[];cleanup_error=None
    report['baseline32_to34_bridges']={}
    report['case_cleanup']={}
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
            created=text('mktemp -d /tmp/voxshift-pitch-band.XXXXXX').strip()
            if not created.startswith('/tmp/voxshift-pitch-band.') or any(c.isspace() for c in created):raise ValueError('Bad owned directory')
            directory=created
            # Register every exact path before upload so partial tar failures clean up.
            owned=[directory+'/probe',*[directory+'/'+label+'.so' for label in libraries],directory+'/metadata.json']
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
        quality=quality_module().Quality(out/'numerical-quality',RATE,value['quality_source_binding'])
        # Independent recognizer calibration precedes plugin captures and timings.
        calibration_time=time_axis(RATE,FRAMES)
        for hz in (110.,400.,440.,1600.):
            calibration=stereo(tone(calibration_time,hz,.2),tone(calibration_time,hz,.14)).astype('<f4')
            report['observer_calibration'].append(pitch_check(calibration,hz))
        save()
        if not all(row['passed'] for row in report['observer_calibration']):
            raise ValueError('Independent pitch observer calibration failed before captures')
        def execute(case,label,timed,tag,scratch_override=None,retain=False):
            current=read_plan(args.plan,expected_identity=plan_identity,expected_target=args.target,
                              expected_origins=value['role_origins'],expected_libraries=value['libraries'])
            if current!=value:raise ValueError('Initial complete render plan changed between children')
            data=source(case)
            if hashlib.sha256(data.tobytes()).hexdigest()!=case['generated_synthetic_sha256']:raise ValueError('Generated diagnostic changed')
            scope=contextlib.nullcontext(scratch_override) if scratch_override is not None else audio_workspace()
            with scope as scratch:
                if scratch_override is None:workspace_paths.append(Path(scratch))
                metadata=directory+'/metadata.json' if remote else str(Path(scratch)/'metadata.json')
                argv=[probe,libraries[label],str(RATE),str(BLOCK),metadata,str(case['pitch']),str(case['formant']),str(int(timed)),
                      str(case['drive']),str(case['mode']),str(case['mix']),str(case['bypass']),str(case['link']),str(case['output'])]
                child={'argv':argv,'returncode':None,'transport':'VerifiedRemote.run' if remote else 'dsp_lab.hosts.render_float32', 'started_unix':time.time()}
                partial={'argv':argv,'child_process':child,'status':'child_running'}
                write_json(out/(tag+'.json'),partial)
                try:
                    if remote:
                        rc,raw,stderr=remote.run(shlex.join(argv),stdin=data.tobytes(),timeout=240)
                        child.update(returncode=rc,stderr=stderr,exit_evidence='Actual VerifiedRemote.run returncode')
                        write_json(out/(tag+'.json'),partial)
                        if rc:raise RuntimeError('Actual SDK probe failed: '+stderr)
                        record=json.loads(text('cat '+shlex.quote(metadata)))
                    else:
                        try:
                            audio=render_float32(argv,data)
                        except subprocess.CalledProcessError as error:
                            child.update(returncode=error.returncode,actual_failed_argv=error.cmd,stderr=repr(error.stderr),exit_evidence='Actual render_float32 CalledProcessError')
                            raise
                        raw=audio.astype('<f4').tobytes()
                        child.update(returncode=0,exit_evidence='render_float32 returned normally after its subprocess.run(check=True); successful guarded API return establishes actual exit0; the API does not return CompletedProcess')
                        write_json(out/(tag+'.json'),partial)
                        record=json.loads(Path(metadata).read_text())
                finally:
                    child['ended_unix']=time.time()
                    write_json(out/(tag+'.json'),partial)
                if len(raw)!=FRAMES*8 or not np.isfinite(np.frombuffer(raw,dtype='<f4')).all():raise ValueError('Invalid full synthetic output')
                output_audio=np.frombuffer(raw,dtype='<f4').reshape(FRAMES,2)
                if not timed and label!='reference' and case['fixture']=='rich' and case['hz'] in (220.,800.) and abs(case['pitch'])==12:
                    expected_hz=case['hz']*2.**(case['pitch']/12.)
                    record['unfitted_output_pitch']=pitch_check(output_audio,expected_hz)
                if record['frames']!=FRAMES or record['rate']!=RATE or record['block']!=BLOCK or record['latency_samples']!=0 or record['timed']!=timed:
                    raise ValueError('Executed native contract differs')
                callback_rows=np.asarray(record['callbacks'],dtype=float)
                if callback_rows.shape!=(WARMUP+ITERATIONS,4) or not np.isfinite(callback_rows).all():raise ValueError('Every finite cold/warmup/measured callback row is required')
                if timed:
                    for row in record['callbacks']:validate_sample(dict(wall_seconds=row[0],cpu_seconds=row[1],iterations=1,warmup_iterations=0))
                elif any(row[0] or row[1] for row in record['callbacks']):raise ValueError('Untimed preflight contains timings')
                fp=record.get('fp_environment',{})
                if not fp.get('all_observed_round_to_nearest') or not fp.get('observed_caller_fpcr_preserved'):
                    raise ValueError('Actual observed RNE/callerFPCR lifetime gate failed')
                if timed and args.target=='device' and any(row[2]<0 or row[3]<0 for row in record['callbacks']):
                    raise ValueError('Actual ARM callback CPU boundary telemetry unavailable')
                physical=np.asarray([case[k] for k in ('output','pitch','formant','link','mode','drive','mix','bypass')],dtype=np.float32)
                expected=(physical-np.asarray([-24,-12,-12,0,0,0,0,0],dtype=np.float32))/np.asarray([36,24,24,1,2,100,100,1],dtype=np.float32)
                if not np.allclose(record['normalized_controls'],expected,rtol=0,atol=1.e-7):raise ValueError('Actual native controls differ')
                own={'output_sha256':hashlib.sha256(raw).hexdigest(),'normalized_controls':record['normalized_controls'],
                     'rate':record['rate'],'block':record['block'],'frames':record['frames'],'latency_samples':record['latency_samples'],'clock':record['clock'],'fp_environment':fp}
                if not timed and label!='reference':quality.accept(case,'reference' if label=='quality-reference' else label,data,output_audio,own)
                write_json(out/(tag+'.json'),dict(argv=argv,child_process=child,status='passed_child_and_metadata_gates',output_scope='Only generated synthetic float32; complete case arrays/bytes compared before workspace cleanup, then discarded',own=own,metadata=record))
                return (record,own,output_audio,raw) if retain else (record,own)
        # Original60 preserve COMMON5/frozen17/candidate order. Add20 baseline30
        # captures without changing the numerical reference or12 pitch checks.
        for case in value['cases']:
            cid=case['id'];report['preflights'][cid]={}
            with audio_workspace() as case_scratch:
                workspace_paths.append(Path(case_scratch))
                candidate_audio=None;candidate_raw=None;candidate_record=None;candidate_own=None
                for label in ('quality-reference','pin17-reference','candidate'):
                    record,own,output_audio,raw=execute(case,label,False,cid+'-'+label+'-preflight',case_scratch,True)
                    report['preflights'][cid][label]={'own':own,'unfitted_output_pitch':record.get('unfitted_output_pitch')}
                    if label=='candidate':candidate_audio,candidate_raw,candidate_record,candidate_own=output_audio,raw,record,own
                record,own,output_audio,raw=execute(case,'reference',False,cid+'-reference-preflight',case_scratch,True)
                report['preflights'][cid]['reference']={'own':own,'unfitted_output_pitch':None}
                arrays=bool(np.array_equal(output_audio,candidate_audio))
                full_bytes=raw==candidate_raw and output_audio.tobytes()==candidate_audio.tobytes()
                controls=own['normalized_controls']==candidate_own['normalized_controls']
                metadata_keys=('schema','rate','block','frames','latency_samples','timed','clock','normalized_controls','fp_environment')
                metadata_exact=all(record[k]==candidate_record[k] for k in metadata_keys)
                # Context and limits depend only on source/baseline, never on
                # a fit to the candidate. Reuse the unchanged helper bodies.
                pair_numeric_context=quality.numeric['context'](source(case),output_audio,RATE)
                pair_numeric=quality.numeric['numeric_report'](output_audio,candidate_audio,pair_numeric_context,RATE,quality.policy)
                pair_spectral_context=quality.spectral['reference_context'](source(case),output_audio,RATE,None,
                    quality_module().harmonic_plan(case,len(output_audio),RATE))
                pair_spectral=quality.spectral['apply_gate'](candidate_audio,RATE,pair_spectral_context)
                bridge={'schema':'voxshift-blocked34-baseline32-candidate34-sdk-numeric-comparison-v1','case':cid,
                        'array_equal':arrays,'full_output_bytes_exact':full_bytes,'accepted_controls_exact':controls,
                        'relevant_metadata_exact':metadata_exact,'compared_before_case_workspace_cleanup':True,
                        'reference_own':own,'candidate_own':candidate_own,'frames':FRAMES,'channels':2,
                        'exactness_is_descriptive':True,'numeric':pair_numeric,'spectral':pair_spectral,
                        'pass':bool(controls and metadata_exact and pair_numeric['pass'] and pair_spectral['pass'])}
                write_json(out/(cid+'-baseline32-candidate34-bridge.json'),bridge)
                report['baseline32_to34_bridges'][cid]=bridge
                if not bridge['pass']:raise ValueError('Complete baseline32/candidate34 numeric/spectral/control/FP gate failed')
                del candidate_audio,candidate_raw,candidate_record,candidate_own,output_audio,raw
            report['case_cleanup'][cid]={'workspace':str(case_scratch),'removed':not Path(case_scratch).exists()}
            if not report['case_cleanup'][cid]['removed']:raise RuntimeError('Case audio workspace cleanup failed')
            save()
        pitch_gates=[row['unfitted_output_pitch'] for variants in report['preflights'].values() for row in variants.values() if row['unfitted_output_pitch'] is not None]
        report['all_untimed_output_pitch_gates_pass']=len(pitch_gates)==12 and all(row['passed'] for row in pitch_gates)
        save()
        if not report['all_untimed_output_pitch_gates_pass']:
            raise ValueError('Untimed rich220/800 output pitch gate failed; all preflights retained, no timing')
        report['numerical_quality']=quality.summary()
        save()
        if not report['numerical_quality']['pass']:raise ValueError('All20 unchanged numerical/spectral/quietHF/harmonic or original17/fresh COMMON5 gate failed before timing')
        report['all_declared_preflights_completed']=sum(len(rows) for rows in report['preflights'].values())==80
        if not report['all_declared_preflights_completed']:
            raise ValueError('Original60 plus20 baseline32 own preflights are mandatory')
        report['preflight_counts']={'primary_quality_roles':60,'additional_baseline32':20,'total':80,'independent_stereo_pitch_checks':len(pitch_gates)}
        report['all20_baseline32_candidate34_numeric_stream_gates_pass']=len(report['baseline32_to34_bridges'])==20 and all(row['pass'] for row in report['baseline32_to34_bridges'].values())
        if not report['all20_baseline32_candidate34_numeric_stream_gates_pass']:raise ValueError('All20 baseline32/candidate34 numeric stream gates are mandatory')
        if args.preflights_only:
            report.update(status='completed_native_preflights_only_no_timing_no_cpu_admission',
                          no_timing_or_cpu_admission=True,all_declared_cases_timed=False,
                          absolute_headroom_pass=None,comparative_no_increase_observed=None)
            save()
        else:
            report['timing_started']=True
            report['status']='timing';report['prospective_early_stop']=None;save()
            timing_cases={case['id']:case for case in value['cases']}
            for case_id in value['timing_case_order']:
                case=timing_cases[case_id]
                report['recorded_timing_case_starts'].append(case_id);save()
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
                failing={cohort:metrics['wall'] for cohort,metrics in cohort_stats['candidate'].items()
                         if metrics['wall']['misses_ge_deadline']>0 or metrics['wall']['p99']>.0024 or metrics['wall']['max']>=DEADLINE}
                if failing:
                    report['prospective_early_stop']={'after_complete_case':case['id'],'completed_pairs':PAIRS,'candidate_failed_cohorts':failing,
                        'rule':value['policy']['conditional_stop'],'remaining_cases_not_timed':[case_id for case_id in value['timing_case_order'] if case_id not in report['comparisons']]}
                    save();break
            report['all_declared_cases_timed']=len(report['comparisons'])==len(value['cases'])
            report['deadline_count_no_increase_observed_among_timed_cases']=all(g['deadline_count_no_worse'] for c in report['comparisons'].values() for g in c['gates'].values())
            report['deadline_count_no_increase_observed']=report['all_declared_cases_timed'] and report['deadline_count_no_increase_observed_among_timed_cases']
            report['comparative_no_increase_observed']=report['all_declared_cases_timed'] and all(g[k] for c in report['comparisons'].values() for g in c['gates'].values() for k in ('deadline_count_no_worse','p99_no_worse','maximum_no_worse'))
            report['absolute_headroom_pass']=report['all_declared_cases_timed'] and all(g[k] for c in report['comparisons'].values() for g in c['gates'].values() for k in ('absolute_zero_misses','absolute_max_below_deadline','mean_headroom','p99_headroom'))
            report['status']='stopped_by_prospective_case_gate' if report['prospective_early_stop'] else 'completed_descriptive_callback_comparison';save()
    except Exception as error:
        report.update(status='failed_retained',error=repr(error));save();raise
    finally:
        local_closed=all(not path.exists() for path in workspace_paths)
        report['all_local_audio_workspaces_removed']=local_closed
        if not local_closed:cleanup_error=RuntimeError('Owned local audio workspace remains')
        if remote:
            try:
                if directory:
                    rc,_,err=remote.text('rm -f '+shlex.join(owned),timeout=60)
                    if rc:raise RuntimeError(err)
                    rc,_,err=remote.text('rmdir '+shlex.quote(directory),timeout=60)
                    if rc:raise RuntimeError(err)
                    report['temporary_cleanup']='Exact owned binaries/metadata and empty remote directory removed'
                else:report['temporary_cleanup']='No remote directory was created'
            except BaseException as error:
                cleanup_error=error;report['temporary_cleanup']='Cleanup failure retained: '+repr(error)
            try:remote.close()
            except BaseException as error:
                cleanup_error=error;report['temporary_cleanup']='Remote close failure retained: '+repr(error)
        else:report['temporary_cleanup']='DSP Lab audio_workspace scopes closed; no generated audio retained'
        report['cleanup_passed']=local_closed and cleanup_error is None
        if not report['cleanup_passed']:report.update(status='failed_retained',cleanup_error=repr(cleanup_error),cpu_admission=False)
        report['ended_unix']=time.time();report['finalized_after_cleanup']=True;save()
        if cleanup_error is not None:raise cleanup_error
    print(out/'summary.json')

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('plan');s.add_argument('--output',type=Path,required=True)
    s.add_argument('--target-identity',choices=('native','device'),required=True)
    s.add_argument('--root-authorization',type=Path)
    s.add_argument('--parent-input-plan',type=Path,default=Path('/private/tmp/voxshift-pitch-band-cpu/device-plan.json'));s.set_defaults(func=plan)
    s=sub.add_parser('run');s.add_argument('--plan',type=Path,required=True);s.add_argument('--target',choices=('native','device'),required=True);s.add_argument('--quiet-window',required=True);s.add_argument('--preflights-only',action='store_true');s.add_argument('--output',type=Path,required=True);s.set_defaults(func=run)
    args=p.parse_args();args.func(args)

if __name__=='__main__':
    from device34_policy import cli_boundary
    with cli_boundary('compare'):
        main()
