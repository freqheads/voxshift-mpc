"""Two actual-native Live-on steady-pitch nonvacuity checks.

This is a VoxShift fixture/control/acceptance adapter. DSP Lab supplies signals,
hosting/float transport, pitch and residual metrics, provenance and scratch.
No recording, licensed reference, audio device or timing benchmark is used.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import resource
import shutil
import subprocess
import sys
import time

import numpy as np

from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.hosts import render_float32
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.quality import windowed_residual_metrics
from dsp_lab.signals import stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace, run_case

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'plugins/VoxShift'
ADAPTER=ROOT/'comparison/candidate_host.py'
PIN='58b0d3df78611089b80d910fad3a3295360c69d2'
RATE,BLOCK,LEADING,BODY,TAIL=44100,128,4410,88200,4410
START,STOP=LEADING+44100,LEADING+66150
ORDER=['Link=0','Output','Pitch','Formant','Mode','Drive','Mix','Bypass','Link=requested','read_all']
SETTINGS=[dict(Output=0.,Pitch=p,Formant=0.,Link=0.,Mode=0.,Drive=0.,Mix=100.,Bypass=0.) for p in (-12.,12.)]
PITCH=dict(fmin=50.,fmax=1000.,threshold=.15,rms_floor=1.e-6,start_frame=START,stop_frame=STOP)


def need(ok,text):
    if not ok:raise ValueError(text)


def identity(path):
    path=Path(path).resolve()
    return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def pcm_hash(audio):
    return hashlib.sha256(np.ascontiguousarray(audio,dtype='<f4').tobytes()).hexdigest()


def builder_policy():
    # Reuse VoxShift's established actual-SDK compiler/argv binding. This module
    # performs no audio, reference loading or experiment execution on import.
    path=ROOT/'research/reference76/reference76.py'
    spec=importlib.util.spec_from_file_location('live_switch_existing_build_policy',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def signal(frequency=220.):
    wave=tone(time_axis(RATE,BODY),frequency,.15)
    values=stereo(np.concatenate((np.zeros(LEADING),wave,np.zeros(TAIL))),
                  np.concatenate((np.zeros(LEADING),.7*wave,np.zeros(TAIL))))
    return np.ascontiguousarray(values,dtype=np.float32)


def prepare(output):
    need(not output.exists(),'Fresh output path required')
    need(toolchain()['source_commit']==PIN,'Use the declared safe-setup published dependency pin')
    compiler=builder_policy().compiler_binding()
    audio=signal()
    plan=dict(schema='voxshift-live-shifted-pitch-plan-v1',status='frozen_before_native_build_and_captures',
        recipe=identity(__file__),adapter=identity(ADAPTER),builder_policy=identity(ROOT/'research/reference76/reference76.py'),
        source_inventory=dict(src=bundle_hashes(SOURCE/'src'),plugin_json=identity(SOURCE/'plugin.json')),
        framework_inventory=bundle_hashes(ROOT/'framework'),
        sdk_scripts_inventory=bundle_hashes(ROOT/'scripts'),sdk_version=identity(ROOT/'VERSION'),
        runtime_include=str(get_include()),runtime_inventory=bundle_hashes(get_include()),
        compiler=compiler,tools=toolchain(),rate=RATE,block=BLOCK,
        fixture=dict(input_hz=220.,left_amplitude=.15,right_scale=.7,phase_radians=0.,
            leading_frames=LEADING,body_frames=BODY,tail_frames=TAIL,total_frames=len(audio),
            final_callback_frames=len(audio)%BLOCK or BLOCK,source_f32_sha256=pcm_hash(audio),
            normalization='none; Float32 packing once; no resampling or waveform fit'),
        cases=[dict(id='pitch-minus12' if c['Pitch']<0 else 'pitch-plus12',controls=c,
            expected_hz=220.*2.**(c['Pitch']/12.)) for c in SETTINGS],
        expected_captures=2,control_order=ORDER,latency_policy='adaptive',
        fixed_analysis=dict(**PITCH,start_seconds_after_voice=1.,stop_seconds_after_voice=1.5,
            pitch_error_cents_max=25.,channels=[0,1],calibration_hz=[110.,220.,440.]),
        nonvacuity=dict(region=[START,STOP],minimum_relative_residual_rms=.01,
            dry='Input times Float32 gain computed from accepted normalized Output under the bound default-contraction mapping; never fitted',
            input_normalized_output_comparison='Complete Float32 bytes must differ as well; 1% late-region residual excludes mere rounding noise'),
        protocol=['Actual14parameterVxLtAPI2; acceptedLive1; activeengineRolling; applied/reported0 before/after',
            'Accepted eight physical controls normalized within1e-6; native physical within4e-6',
            'Fresh native instance/process per capture; controls before mains-on; no discarded audio frames',
            'Both fixed cases retained even if a signal-quality criterion fails; no retries'],
        bounds=dict(build_seconds=120,capture_seconds=45,whole_seconds=600),
        CPU_timing=False,device=False,private_audio=False,reference_plugin=False,
        scope='Steady synthetic transformed-output nonvacuity only; not arbitrary pitch accuracy, listening, attack latency or callback deadline acceptance')
    output.mkdir(parents=True);write_json(output/'plan.json',plan)
    return plan


def build(plan_path,project,sdk):
    plan=json.loads(plan_path.read_text())
    need(bundle_hashes(project/'src')==plan['source_inventory']['src'] and
        sha256(project/'plugin.json')==plan['source_inventory']['plugin_json']['sha256'],'Build source changed')
    code=run_mpc_build(sdk,[str(project),'--target','native','--toolchain','gcc','--no-ui','--verbose',
        '--define','VOXSHIFT_STUDIO_RENDERER=1','--define','VOXSHIFT_GUIDED_STEREO_RENDERER=0'])
    need(code==0,'Native builder failed')


def execute(output):
    plan=prepare(output)
    report=dict(schema='voxshift-live-shifted-pitch-result-v1',status='started',plan=identity(output/'plan.json'),
        builds=[],calibration=[],cases=[],captures_started=0,captures_completed=0,
        CPU_timing=False,device=False,private_audio=False,reference_plugin=False)
    save=lambda:write_json(output/'result.json',report)
    started=time.monotonic();work=None;core=resource.getrlimit(resource.RLIMIT_CORE);save()
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        # Signal-only calibration is not another plugin capture and gets no
        # candidate/target hint inside the shared stationary pitch estimator.
        for hz in plan['fixed_analysis']['calibration_hz']:
            calibration=signal(hz)
            for channel in (0,1):
                observed=yin_f0(calibration,RATE,channel=channel,**PITCH)
                error=1200.*math.log2(observed['frequency_hz']/hz) if observed['voiced'] else None
                row=dict(hz=hz,channel=channel,observation=observed,error_cents=error,
                    passed=error is not None and abs(error)<=25.)
                report['calibration'].append(row)
        save();need(all(row['passed'] for row in report['calibration']),'Frozen pitch observer calibration failed')
        with audio_workspace() as work:
            report['owned_workspace']=str(work);sdk=work/'sdk';project=work/'VoxShift'
            sdk.mkdir();project.mkdir()
            shutil.copytree(SOURCE/'src',project/'src');shutil.copyfile(SOURCE/'plugin.json',project/'plugin.json')
            for name in ('framework','scripts'):shutil.copytree(ROOT/name,sdk/name)
            shutil.copyfile(ROOT/'VERSION',sdk/'VERSION')
            need(bundle_hashes(sdk/'framework')==plan['framework_inventory'] and bundle_hashes(sdk/'scripts')==plan['sdk_scripts_inventory'],'Copied SDK differs')
            command=[sys.executable,'-I','-B',str(Path(__file__).resolve()),'--build-plan',str(output/'plan.json'),'--project',str(project),'--sdk',str(sdk)]
            row=dict(command=command);report['builds'].append(row);save()
            child=run_case(command,timeout=120,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            (output/'build.log').write_text(child.stdout);row.update(returncode=child.returncode,log=identity(output/'build.log'));save();child.check_returncode()
            suffix='.dylib' if sys.platform=='darwin' else '.so'
            binary=project/'build/native'/('voxshift'+suffix)
            row['binary']=identity(binary);row['compiler_argv']=builder_policy().verify_native_compile_log(child.stdout,binary,plan['compiler'])
            audio=signal();need(pcm_hash(audio)==plan['fixture']['source_f32_sha256'],'Frozen input changed')
            capture_plan=dict(original_plan=report['plan'],binary=row['binary'],compiler_argv=row['compiler_argv'],
                runtime_inventory=plan['runtime_inventory'],source_inventory=plan['source_inventory'],
                fixture=plan['fixture'],cases=plan['cases'],analysis=plan['fixed_analysis'],nonvacuity=plan['nonvacuity'])
            write_json(output/'capture-plan.json',capture_plan);report['capture_plan']=identity(output/'capture-plan.json');save()
            for case in plan['cases']:
                need(time.monotonic()-started<plan['bounds']['whole_seconds']-45.,'Intact-capture budget exhausted')
                need(sha256(binary)==row['binary']['sha256'],'Frozen binary changed')
                config=work/(case['id']+'.json');manifest_path=output/(case['id']+'-manifest.json')
                write_json(config,dict(plugin=str(binary),rate=RATE,block=BLOCK,controls=case['controls'],
                    program=0,telemetry=False,control_order=ORDER,latency_policy='adaptive'))
                command=[sys.executable,'-I','-B',str(ADAPTER),str(config),str(manifest_path)]
                result=dict(id=case['id'],settings=case['controls'],expected_hz=case['expected_hz'],command=command,status='started')
                report['cases'].append(result);report['captures_started']+=1;save()
                captured=render_float32(command,audio,timeout=45)
                report['captures_completed']+=1
                manifest=json.loads(manifest_path.read_text());result['manifest']=identity(manifest_path);save()
                need(captured.shape==audio.shape and np.isfinite(captured).all(),'Nonfinite/incomplete native capture')
                need(manifest['plugin_sha256']==row['binary']['sha256'] and manifest['frames']==len(audio),'Captured binary/input metadata differs')
                latency=manifest['latency_policy']
                need(latency['api_version']==2 and latency['effective']=='adaptive','Actual dual-engine policy unavailable')
                for key in ('before_audio','after_audio'):
                    observed=latency[key]
                    need(observed['live_normalized']==1. and observed['active_engine']=='rolling' and
                        observed['applied_latency_samples']==0 and observed['reported_latency_samples']==0,'Actual live route is not rolling/zero-queue')
                need(len(manifest['ui_snapshot'])==14 and manifest['reported_latency_samples']==0,'Current14parameter contract changed')
                output_db=np.float32(manifest['readback']['Output']['units'])
                gain=np.float32(10.**float(np.float32(output_db/np.float32(20.))))
                dry=np.asarray(audio.astype(np.float64)*float(gain),dtype=np.float32)
                residual=windowed_residual_metrics(dry,captured,supports=[(0,len(audio)),(START,STOP)],normalization_floor=1.e-8,level_floor=1.e-8)
                result.update(status='captured',frames=len(captured),output_f32_sha256=pcm_hash(captured),
                    finite=True,declared_dry_gain=float(gain),whole_output_differs_from_dry=not np.array_equal(captured,dry),
                    residual_metrics=residual,pitch=[])
                for channel in (0,1):
                    observed=yin_f0(captured,RATE,channel=channel,**PITCH)
                    error=1200.*math.log2(observed['frequency_hz']/case['expected_hz']) if observed['voiced'] else None
                    result['pitch'].append(dict(channel=channel,observation=observed,error_cents=error,
                        passed=error is not None and abs(error)<=25.))
                late=residual['supports'][1]['channels']
                result['checks']=dict(finite=True,whole_output_differs_dry=result['whole_output_differs_from_dry'],
                    late_residual_nontrivial=all(value['nrms']>.01 for value in late),
                    both_channel_target_pitch=all(value['passed'] for value in result['pitch']),
                    actual_rolling_zero_queue=True)
                result['passed']=all(result['checks'].values());save()
                del captured,dry,residual
            need(report['captures_completed']==2,'Declared two-capture cohort incomplete')
            need(bundle_hashes(SOURCE/'src')==plan['source_inventory']['src'] and
                identity(SOURCE/'plugin.json')==plan['source_inventory']['plugin_json'] and bundle_hashes(get_include())==plan['runtime_inventory'] and
                identity(ADAPTER)==plan['adapter'] and identity(__file__)==plan['recipe'],'Bound source changed during execution')
            report.update(status='complete_two_cases_all_outcomes_retained',complete_cohort=True,
                passed=all(case['passed'] for case in report['cases']))
    except BaseException as error:
        report.update(status='failed_or_incomplete_retained',passed=False,error_type=type(error).__name__,error=str(error));raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=work is not None and not work.exists());save()
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path);parser.add_argument('--build-plan',type=Path)
    parser.add_argument('--project',type=Path);parser.add_argument('--sdk',type=Path)
    args=parser.parse_args()
    if args.build_plan:build(args.build_plan.resolve(),args.project.resolve(),args.sdk.resolve())
    else:
        if args.output is None:parser.error('--output NEW is required')
        report=execute(args.output.resolve());print(json.dumps(dict(status=report['status'],passed=report['passed'],captures=report['captures_completed'])))
