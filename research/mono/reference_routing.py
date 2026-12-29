"""Measure the installed reference's channel topology with synthetic inputs.

The fixture/control policy is VoxShift-specific. DSP Lab supplies the normal
plugin loader, control application, signals, metrics, provenance and scratch
lifecycle. No protected music, private vocal, licensing inspection, external
fetch, hardware or installation is involved.
"""
from pathlib import Path
import hashlib
import importlib.metadata
import json
import signal
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
HOST_SITE = ROOT / '.venv/lib/python3.13/site-packages'
# Explicit existing optional host dependency; DSP Lab remains the running
# tools316 package, ahead of this appended site. No package is installed.
sys.path.append(str(HOST_SITE))

import numpy as np
from dsp_lab.hosts import apply_controls, load_plugin
from dsp_lab.metrics import rms
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.signals import time_axis, tone, stereo
from dsp_lab.workspace import audio_workspace

PLUGIN = Path('/Library/Audio/Plug-Ins/VST3/Soundtoys/LittleAlterBoy.vst3')
OUT = ROOT / 'evidence/mono/reference-routing01'
RATE, BLOCK = 44100, 128
FRAMES = RATE * 3
BASE = dict(formantlink=False, bypass=False, shiftmode='Transpose',
            pitch_semitones=0., formant_semitones=0., drive=0., mix=100.)
CONTROL = {
    'neutral_wet100': BASE,
    'shift_wet100': dict(BASE, pitch_semitones=-12., formant_semitones=-3.),
    'shift_Mix0': dict(BASE, pitch_semitones=-12., formant_semitones=-3., mix=0.),
    'shift_Bypass': dict(BASE, pitch_semitones=-12., formant_semitones=-3., bypass=True),
}


def digest(values):
    return hashlib.sha256(np.ascontiguousarray(values, dtype='<f4').tobytes()).hexdigest()


def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError('Use the declared tools interpreter with -I -B')
    if toolchain()['source_commit'] != '3160e600016fb92effabd4c3dd222598dac817c8':
        raise ValueError('The tools316 package must precede the explicit host dependency')
    if OUT.exists():
        raise ValueError('Fresh output required; no favorable overwrite')
    OUT.mkdir(parents=True)
    report = dict(schema='voxshift-installed-reference-mono-routing-v1',
        objective='Observe channel topology and fixed routing identities, not sound parity',
        status='started', tools=toolchain(), pedalboard=importlib.metadata.version('pedalboard'),
        host_dependency=str(HOST_SITE), recipe=dict(path=str(Path(__file__).resolve()),sha256=sha256(__file__)),
        reference_bundle=str(PLUGIN), reference_hashes=bundle_hashes(PLUGIN),
        rate=RATE, block=BLOCK, reset='fresh instance/reset=False/raw host timing',
        normalization='none', fitting='none', audio_retained=False, cases=[], identities=[],
        prior_sandbox_load_failure=dict(loaded=False, cause='Normal license service IPC denied by restricted sandbox; same normal host loads outside sandbox',
            license_or_system_settings_changed=False),
        bus_metadata_limit='Pedalboard does not expose advertised bus counts; accepted actual input/output shapes are reported',
        private_audio=False, device_action=False, license_protection_inspection=False)
    save=lambda:write_json(OUT/'result.json',report)
    started=time.monotonic();work=None;old_alarm=signal.getsignal(signal.SIGALRM)
    def expired(signum,frame):
        raise TimeoutError('Original180second routing window exhausted')
    signal.signal(signal.SIGALRM,expired);signal.alarm(180)
    try:
        with audio_workspace() as work:
            report['owned_workspace']=str(work)
            t=time_axis(RATE,FRAMES)
            x=np.ascontiguousarray(tone(t,220.,.15)+tone(t,440.,.05)+tone(t,660.,.025),dtype=np.float32)
            y=np.ascontiguousarray(tone(t,330.,.11)+tone(t,660.,.025),dtype=np.float32)
            x[:RATE//4]=0.;x[2*RATE:]=0.;y[:RATE//4]=0.;y[2*RATE:]=0.
            zero=np.zeros(FRAMES,dtype=np.float32)
            fixtures=dict(equal=stereo(x,x),left_only=stereo(x,zero),right_only=stereo(zero,x),
                antiphase=stereo(x,-x),unequal=stereo(x,.25*x),different_tones=stereo(x,y))
            outputs={}
            def capture(control_id,fixture_id,source):
                plugin=load_plugin(PLUGIN)
                applied=apply_controls(plugin,CONTROL[control_id],numeric_atol=1.e-6)
                output=np.asarray(plugin(np.ascontiguousarray(source.T),RATE,buffer_size=BLOCK,reset=False))
                if output.ndim==1:output=output[None,:]
                output=np.ascontiguousarray(output.T,dtype=np.float32)
                if output.ndim!=2 or len(output)!=len(source) or not np.isfinite(output).all():
                    raise ValueError('Unexpected actual reference shape/finite result')
                channels=output.shape[1]
                row=dict(control=control_id,fixture=fixture_id,settings=CONTROL[control_id],readback=applied,
                    input_channels=source.shape[1],output_channels=channels,frames=len(source),
                    input_sha256=digest(source),output_sha256=digest(output),
                    reported_latency_samples=int(plugin.reported_latency_samples),
                    rms_lr=[float(rms(output[:,ch],dtype=np.float64))for ch in range(channels)],
                    peak_lr=[float(np.max(np.abs(output[:,ch])))for ch in range(channels)],
                    output_lr_max_abs_difference=float(np.max(np.abs(output[:,0].astype(np.float64)-output[:,1])))if channels==2 else None,
                    output_lr_exact=bool(np.array_equal(output[:,0],output[:,1]))if channels==2 else None)
                report['cases'].append(row);save()
                print(json.dumps({k:row[k]for k in ('control','fixture','output_channels','rms_lr','output_lr_max_abs_difference')}),flush=True)
                return output
            for control in CONTROL:
                for name,source in fixtures.items():
                    outputs[(control,name)]=capture(control,name,np.ascontiguousarray(source,dtype=np.float32))
                # Raw mono bus acceptance; no invented bus metadata.
                outputs[(control,'mono_input')]=capture(control,'mono_input',x[:,None])
                if control in ('neutral_wet100','shift_wet100'):
                    # Both alternatives are fixed before captures, never fitted.
                    for name in ('unequal','different_tones'):
                        original=fixtures[name];mid=np.ascontiguousarray((original[:,0]+original[:,1])*.5,dtype=np.float32)
                        folded=np.ascontiguousarray(stereo(mid,mid),dtype=np.float32)
                        rendered=capture(control,name+'_mid_dual',folded)
                        actual=outputs[(control,name)]
                        report['identities'].append(dict(control=control,fixture=name,
                            alternative='Fixed Float32 (L+R)/2 duplicated to stereo',
                            complete_PCM_exact=bool(np.array_equal(actual,rendered)),
                            maximum_absolute_difference=float(np.max(np.abs(actual.astype(np.float64)-rendered.astype(np.float64))))))
                        save()
            for control in CONTROL:
                left,right,equal,anti=[outputs[(control,n)]for n in ('left_only','right_only','equal','antiphase')]
                report['identities'].append(dict(control=control,
                    left_right_input_routing_complete_PCM_exact=bool(np.array_equal(left,right)),
                    antiphase_output_peak=float(np.max(np.abs(anti))),
                    equal_minus_twice_left_max_abs=float(np.max(np.abs(equal.astype(np.float64)-2*left.astype(np.float64))))))
            report['status']='complete_all_fixed_captures_retained_as_scalars'
            report['captures_completed']=len(report['cases'])
            save()
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',error_type=type(error).__name__,error=str(error))
        raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm)
        report.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=work is not None and not work.exists())
        save()
    print(json.dumps(dict(result=str(OUT/'result.json'),status=report['status'],captures=report['captures_completed'])),flush=True)


if __name__=='__main__':main()
