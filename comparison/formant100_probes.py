#!/usr/bin/env python3
"""Predeclared f100 mechanism development board (39 paired captures).

Examples: python comparison/formant100_probes.py --plan
  python comparison/formant100_probes.py --output /private/tmp/new-board
  python comparison/formant100_probes.py --output /private/tmp/new-candidate \
      --candidate /path/candidate.dylib --reuse-reference /private/tmp/new-board

48 kHz, 128-frame blocks; all samples are identical stereo float32. Fresh
process/instance per case is owned by run.capture_pair/formant_study.rerender.
Full WAVs survive errors; failure.json records completed pairs. No implicit
cleanup or output overwriting occurs: delete the explicitly selected directory
manually after retaining reports. Missing binaries, inconsistent archives,
invalid readbacks and failed hosts raise and stop. --plan performs no hosting
and creates no files. Units: frames at 48000 Hz, frequencies Hz, phases radians,
levels dBFS (complex amplitudes use DSP Lab's sine amplitude convention).
This is a mechanism hypothesis baseline, with no identity/promotion verdict.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from dsp_lab.audio import read_float32_stereo
from dsp_lab.signals import time_axis, tone, stereo, normal_noise
from dsp_lab.metrics import harmonic_components
from dsp_lab.provenance import sha256, bundle_hashes, toolchain, write_json
from dsp_lab.waveform import compare
from run import capture_pair, REFERENCE, source_identity, reference_controls
from formant_study import rerender

PLAN=Path(__file__).resolve().parents[1]/'evidence/formant-100/agent002-probe-plan.json'
BASELINE=Path('/private/tmp/voxshift-formant-lab/.sdk-tools/formant-models/original.dylib')
SR=48000
BLOCK=128
PHASE_FLOOR_DBFS=-80.
PHASE_RELATIVE_FLOOR_DB=-60.


def fixtures(plan):
    """Compose the exact 36 conditions, neutral impulse, and two exact repeats.

    Attack/release are linear, each ceil(2*48000/frequency) samples, endpoints
    inclusive 0..1 and 1..0. E uses two-period 250 Hz ramps per segment;
    D uses the 250 Hz fundamental. No normalization or random draws are hidden.
    """
    cases=[]
    def add(name, n, segments, freq, regions, **meta):
        x=np.zeros(n,dtype=np.float32)
        for onset,values in segments:
            x[onset:onset+len(values)]=values
        for f in (-3,0,3):
            cases.append(dict(id=f'{name}/formant-{f:+d}',formant=f,source=stereo(x),
                frequency_hz=freq,regions=regions,segments_frames=[[a,a+len(v)] for a,v in segments],**meta))
    def ramp(x, freq):
        x=np.asarray(x,dtype=np.float32).copy();n=int(np.ceil(2*SR/freq))
        x[:n]*=np.linspace(0,1,n,dtype=np.float32)
        x[-n:]*=np.linspace(1,0,n,dtype=np.float32)
        return x
    def sine(n,f,a,phase=0):
        return ramp(tone(time_axis(SR,n)+phase/(2*np.pi*f),f,a),f)
    a=10**(-30/20)
    for p,phase,shift in [('p0',0,0),('p90',np.pi/2,0),('p0',0,48),('p90',np.pi/2,48),('p45',np.pi/4,0)]:
        add(f'A-clock-{p}-shift{shift}',192000,[(12000+shift,sine(96000,250,a,phase))],250,[[48000,96000]],phase_rad=phase,onset_shift_frames=shift)
    for f in (237.5,437.5):
        add(f'B-fractional-{f:g}',204000,[(12000,sine(144000,f,a))],f,[[48000,144000]])
    onset=12000; seg=[];regions=[]
    for gap in [1008,14448,96048,0]:
        seg.append((onset,sine(48000,250,a)));regions.append([onset+12000,onset+36000]);onset+=48000+gap
    assert onset+48000==363504
    add('C-memory',363504,seg,250,regions)
    a=10**(-18/20);t=time_axis(SR,144000)
    pulse=sum(tone(t+1/(4*h*250),h*250,a/12) for h in range(1,13))
    two=.8*tone(t,250,a)+.2*tone(t,625,a)
    for name,values in [('pulse',pulse),('two-tone',two)]:
        add('D-shape-'+name,204000,[(12000,ramp(values,250))],250,[[48000,144000]])
    noise=normal_noise(a/np.sqrt(2),48000,seed=20261220)
    add('E-confidence',204000,[(12000,sine(48000,250,a)),(60000,ramp(noise,250)),(108000,sine(48000,250,a))],250,[[24000,48000],[72000,96000],[120000,144000]],noise_seed=20261220)
    add('Z-startup',192000,[],250,[[0,48000],[48000,96000],[96000,144000],[144000,192000]])
    assert len(cases)==36
    impulse=np.zeros((96000,2),dtype=np.float32);impulse[12000]=.25
    cal=dict(id='calibration',formant=0,source=impulse,frequency_hz=250,regions=[[0,96000]],segments_frames=[[12000,12001]])
    repeats=[]
    for name in ['A-clock-p0-shift0/formant-+3','B-fractional-437.5/formant--3']:
        original=next(c for c in cases if c['id']==name)
        repeats.append({**original,'id':'repeat-'+name,'repeat_of':name})
    return [cal]+cases+repeats


def projections(audio, case):
    """Recording-time complex projections on declared regions and four subwindows.

    No offset, gain, polarity or phase fitting. Meaningful phase requires both
    amplitude >= -80 dBFS and >= strongest component minus 60 dB. H2-H1 means
    arg(H2)-2arg(H1), wrapped to [-pi,pi]; otherwise JSON null.
    """
    out=[];freq=case['frequency_hz']
    for start,stop in case['regions']:
        windows=[(start,stop)]+[(int(a),int(b)) for a,b in zip(np.linspace(start,stop,5)[:-1],np.linspace(start,stop,5)[1:])]
        for a,b in windows:
            channels=[]
            for ch in range(2):
                c=harmonic_components(audio,freq,SR,start_frame=a,stop_frame=b,max_harmonics=12,channel=ch)
                db=20*np.log10(np.maximum(np.abs(c),1e-15));valid=(db>=PHASE_FLOOR_DBFS)&(db>=max(db)+PHASE_RELATIVE_FLOOR_DB)
                sidefreq=[freq-25,freq+25,625]
                sc=[harmonic_components(audio,f,SR,start_frame=a,stop_frame=b,max_harmonics=1,channel=ch)[0] for f in sidefreq]
                channels.append({'complex':[[float(v.real),float(v.imag)] for v in c], 'amplitude_dbfs':db.tolist(),
                    'phase_meaningful':valid.tolist(),'phase_rad':[float(np.angle(v)) if ok else None for v,ok in zip(c,valid)],
                    'H2_minus_2H1_phase_rad':float(np.angle(c[1]*np.conj(c[0])**2)) if valid[0] and valid[1] else None,
                    'diagnostic_components_hz':sidefreq,'diagnostic_complex':[[float(v.real),float(v.imag)] for v in sc]})
            out.append({'start_frame':a,'stop_frame':b,'whole_region':(a==start and b==stop),'channels':channels})
    return out



def board_diagnostics(root, rows):
    """Source-known shift residual and fixed -60 dBFS event crossings.

    The 48-frame shift is declared by the source, never estimated from audio.
    Crossing time is an amplitude threshold diagnostic, not a pitch-lock claim;
    retained preceding tails may already exceed it on memory/reacquisition cases.
    """
    shifts=[];events=[]
    for phase in ('p0','p90'):
        for f in (-3,0,3):
            base=root/f'A-clock-{phase}-shift0/formant-{f:+d}'
            moved=root/f'A-clock-{phase}-shift48/formant-{f:+d}'
            roles={}
            for role,rel in [('reference','reference/output.wav'),('candidate','candidate.wav')]:
                a=read_float32_stereo(base/rel,SR);b=read_float32_stereo(moved/rel,SR)
                roles[role]={'full':compare(a[:-48],b[48:],SR),
                    'declared_steady_region':compare(a[48000:96000],b[48048:96048],SR)}
            shifts.append({'phase':phase,'formant':f,'source_shift_frames':48,'diagnostic_only':True,'roles':roles})
    for row in rows:
        if row['id']=='calibration' or row.get('repeat_of'):continue
        values={}
        for role,rel in [('reference','reference/output.wav'),('candidate','candidate.wav')]:
            audio=read_float32_stereo(root/row['path']/rel,SR);crossings=[]
            for start,stop in row['segments_frames']:
                hits=np.flatnonzero(np.max(np.abs(audio[start:stop]),axis=1)>=.001)
                delay=int(hits[0]) if len(hits) else None
                crossings.append({'input_start_frame':start,'input_stop_frame':stop,'delay_frames':delay,
                    'delay_ms':1000*delay/SR if delay is not None else None,
                    'delay_pitch_cycles':delay*row['frequency_hz']/SR if delay is not None else None,
                    'preceding_10ms_already_above_threshold':bool(np.any(np.abs(audio[max(0,start-480):start])>=.001))})
            values[role]=crossings
        events.append({'id':row['id'],'roles':values})
    result={'source_known_shift_equivariance':shifts,'event_crossings':events,'event_threshold_dbfs':-60,
        'limitations':'Crossings measure amplitude onset/reappearance, not recovered pitch confidence. Complex harmonic phase uses independent explicit strength flags.'}
    write_json(root/'board-diagnostics.json',result)
    return result


def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--plan',action='store_true',help='print 39-case matrix; no files or hosting')
    ap.add_argument('--output',type=Path,help='required for capture; must not exist')
    ap.add_argument('--candidate',type=Path,default=BASELINE)
    ap.add_argument('--reference',type=Path,default=REFERENCE)
    ap.add_argument('--candidate-source',type=Path,action='append',default=[])
    ap.add_argument('--candidate-define',action='append',default=[])
    ap.add_argument('--reuse-reference',type=Path,help='previous complete core run, hash verified; no vendor hosting')
    args=ap.parse_args();plan=json.loads(PLAN.read_text());cases=fixtures(plan)
    public=[{k:v for k,v in c.items() if k!='source'}|{'frames':len(c['source'])} for c in cases]
    if args.plan:
        print(json.dumps({'profile':plan['profile'],'sample_rate':SR,'block_size':BLOCK,'pairs':len(cases),'cases':public},indent=2));return
    if args.output is None:ap.error('--output is required unless --plan')
    candidate=args.candidate.resolve(strict=True);reference=args.reference.resolve(strict=True)
    archive=args.reuse_reference.resolve(strict=True) if args.reuse_reference else None
    if archive:
        old=json.loads((archive/'summary.json').read_text())
        if old['profile']!=plan['profile'] or old['completed_pairs']!=39 or old['plan_sha256']!=sha256(PLAN):
            raise ValueError('Archive must be a complete matching predeclared core board')
    root=args.output.resolve();root.mkdir(parents=True,exist_ok=False);(root/'inputs').mkdir()
    provenance={'profile':plan['profile'],'objective':'development mechanism hypothesis baseline only','plan_sha256':sha256(PLAN),
        'predeclared_plan':plan,'script_sha256':sha256(__file__),'source':source_identity(),'dsp_lab':toolchain(),
        'candidate_sha256':sha256(candidate),'candidate_path':str(candidate),'reference_sha256':bundle_hashes(reference),
        'candidate_source_sha256':{str(p.resolve(strict=True)):sha256(p) for p in args.candidate_source},'candidate_defines':args.candidate_define,
        'rate':SR,'block':BLOCK,'created_utc':datetime.now(timezone.utc).isoformat(),'cases':public,
        'reuse_reference':str(archive) if archive else None,'archive_summary_sha256':sha256(archive/'summary.json') if archive else None,
        'ramp_policy':'linear inclusive endpoints, ceil(2 periods); E ramps each segment using 250 Hz; D at 250 Hz',
        'phase_policy':{'absolute_floor_dbfs':PHASE_FLOOR_DBFS,'relative_to_strongest_floor_db':PHASE_RELATIVE_FLOOR_DB},
        'comparison_policy':'Full raw waveform and one neutral impulse peak calibration fixed for all cases; no per-case fitting'}
    write_json(root/'run.json',provenance);rows=[];offset=0;delays={};repeats=[]
    try:
        for case in cases:
            name=case['id'];print(('Re-render ' if archive else 'Capture ')+name,flush=True)
            source=case['source'];path=root/'inputs'/(name.replace('/','_')+'.wav');wavfile.write(path,SR,source)
            settings={**plan['fixed_controls'],'Formant':case['formant']}
            if archive:
                directory,ref,cand,rm,cm=rerender(root,name,archive/name,path,source,SR,BLOCK,settings,candidate,reference)
            else:
                directory,ref,cand,rm,cm=capture_pair(root,name,path,source,SR,BLOCK,settings,reference,candidate)
            if name=='calibration':
                for role,audio in [('reference',ref),('candidate',cand)]:
                    peaks=[int(np.argmax(np.abs(audio[:,ch])))-12000 for ch in range(2)]
                    if peaks[0]!=peaks[1] or np.max(np.abs(audio))<1e-6:raise ValueError('Invalid neutral impulse '+role)
                    delays[role]=peaks[0]
                offset=delays['candidate']-delays['reference']
                write_json(root/'calibration.json',{'peak_delay_samples':delays,'candidate_offset_frames':offset,'policy':'one fixed neutral calibration'})
            row={**{k:v for k,v in case.items() if k!='source'},'path':name,'frames':len(source),'settings':settings,
                'reference_readback':rm['readback'],'candidate_readback':cm['readback'],'input_sha256':sha256(path),
                'reported_latency_samples':{r:m['reported_latency_samples'] for r,m in [('reference',rm),('candidate',cm)]},
                'manifest_sha256':{'reference':sha256(directory/'reference/manifest.json'),'candidate':sha256(directory/'candidate-manifest.json')},
                'output_sha256':{'reference':sha256(directory/'reference/output.wav'),'candidate':sha256(directory/'candidate.wav')},
                'raw':compare(ref,cand,SR),'fixed_delay':compare(ref,cand,SR,offset),
                'projections':{role:projections(audio,case) for role,audio in [('input',source),('reference',ref),('candidate',cand)]}}
            if 'repeat_of' in case:
                target=root/case['repeat_of'];check={'id':name,'repeat_of':case['repeat_of'],'roles':{}}
                for role,audio,rel in [('reference',ref,'reference/output.wav'),('candidate',cand,'candidate.wav')]:
                    previous=read_float32_stereo(target/rel,SR)
                    check['roles'][role]={'samples_identical':bool(np.array_equal(previous,audio)),'raw':compare(previous,audio,SR)}
                repeats.append(check);row['repeat_check']=check
            write_json(directory/'mechanism.json',row);rows.append(row)
            write_json(root/'progress.json',{'completed_pairs':len(rows),'last_case':name})
        diagnostics=board_diagnostics(root,rows)
        write_json(root/'summary.json',{**provenance,'status':'measured_development_only','completed_pairs':len(rows),
            'new_vendor_captures':0 if archive else len(rows),'candidate_renders':len(rows),'calibration_delay_samples':delays,
            'fixed_offset_frames':offset,'repeat_checks':repeats,'board_diagnostics':diagnostics,'rows':rows,
            'limits':['No identity or promotion claim; diagnostic synthetic stimuli only.',
                'Finite-window leakage affects fractional periods and sideband diagnostics; weak phase is undefined.',
                'Startup/tail included in waveform metrics; neutral impulse peak is a convention, not formant-specific group delay.',
                'No automation or additional block/rate probes were acquired.']})
        print(f'Completed {len(rows)} pairs: {root}/summary.json',flush=True)
    except Exception as error:
        write_json(root/'failure.json',{'status':'failed','completed_pairs':len(rows),'error':str(error)});raise

if __name__=='__main__':main()
