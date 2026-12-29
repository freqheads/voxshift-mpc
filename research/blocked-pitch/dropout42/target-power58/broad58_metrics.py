"""VoxShift's frozen controlled-source definitions and unfitted objectives.

DSP Lab owns signals, independent YIN, spectral projections and level metrics.
This module supplies named fixtures, analysis supports and interpretation only.
No fixture truth is passed to the engine. No output is normalized or fitted.
"""
import math
import numpy as np
from dsp_lab.metrics import db, harmonic_levels, harmonic_trajectory_projection, rms
from dsp_lab.pitch import yin_f0
from dsp_lab.signals import normal_noise, stereo, time_axis, tone

POLICY = dict(before_seconds=.05,stationary_body_seconds=1.,moving_body_seconds=1.2,tail_seconds=.1,
    source_analytic_rms_dbfs=-18.,right_gain=.7,edge_fade_seconds=.005,
    stationary_analysis_body_seconds=[.4,.9],moving_plateaus_body_seconds=[[.15,.35],[.55,.75],[.95,1.15]],
    AM_analysis_body_seconds=[.2,1.0],event_body_seconds=[.4,.8],
    yin=dict(fmin=40.,fmax=1200.,threshold=.15,rms_floor=1.e-6),pitch_cents=25.,formant_semitones=1.,
    odd_source_leakage_dBr=-30.,formant_centres_hz=[800.,1600.,3200.],
    extra_negative_controls=['white-noise-only','vowel-noise-minus20dB','vowel-noise-0dB','digital-silence'],
    random_seed=580058,known_AM=dict(hz=5.,offset=.65,depth=.35),
    interpretation='No perceptual pass threshold exists for AM/continuity/response; retain raw changes and do not promote from peak reduction.')

def envelope(frequency):
    f=np.asarray(frequency,dtype=np.float64)
    # Existing P100 authored H envelope, copied as fixture policy, not a DSP
    # implementation. Its exact expression/order is frozen in this source.
    return .03*np.exp(-f/9000)+np.exp(-.5*((f-800)/180)**2)+.7*np.exp(-.5*((f-1600)/240)**2)+.5*np.exp(-.5*((f-3200)/360)**2)

def fixture(recipe,rate):
    moving='initial_phase_cycles'in recipe;body=POLICY['moving_body_seconds'] if moving else POLICY['stationary_body_seconds']
    n=round(body*rate);t=time_axis(rate,n);family=recipe['family'];initial=recipe.get('initial_phase_cycles',0.)
    f0=np.full(n,float(recipe.get('source_hz',220.)))
    if family.startswith('continuous-'):
        notes=[float(x) for x in family.split('-')[1:]]
        f0=np.where(t<.4,notes[0],np.where(t<.8,notes[1],notes[2]))
    phase=initial+np.concatenate(([0.],np.cumsum(f0[:-1],dtype=np.float64)))/rate
    H=min(40,int(math.floor(.45*rate/float(f0.max()))));harmonics=np.arange(1,H+1)
    if family=='pure-tone':harmonics=np.array([1]);amplitudes=np.ones((1,n))
    elif family=='equal-H20':harmonics=np.arange(1,min(20,H)+1);amplitudes=np.ones((len(harmonics),n))
    elif family=='high-harmonic-removal':
        harmonics=np.arange(1,int(math.floor(.45*rate/float(f0.max())))+1)
        amplitudes=np.broadcast_to(np.where(harmonics[:,None]<=3,1./harmonics[:,None],.08),(len(harmonics),n)).copy()
    else:amplitudes=envelope(harmonics[:,None]*f0[None,:])
    gain=10.**(POLICY['source_analytic_rms_dbfs']/20.)/math.sqrt(.5*float(np.sum(amplitudes[:,0]**2)))
    amp=np.ones(n)
    if family=='AM5Hz-depth035-offset065':amp=.65+.35*np.sin(2*np.pi*5*t)
    elif family.startswith('attack'):
        seconds=float(family.removeprefix('attack').removesuffix('ms'))*.001;amp=.15+.85*np.clip((t-.4)/seconds,0.,1.)
    elif family=='decay20ms':amp=1.-.85*np.clip((t-.4)/.020,0.,1.)
    fade=np.minimum(1.,np.minimum(t/.005,(body-t)/.005));amp*=np.maximum(0.,fade)
    mono=np.zeros(n)
    for j,h in enumerate(harmonics):mono+=amplitudes[j]*tone(phase/220.,220.*h)
    mono*=gain*amp
    if family in POLICY['extra_negative_controls']:
        if family=='white-noise-only':mono=normal_noise(.08,n,seed=POLICY['random_seed'])*np.maximum(0.,fade)
        elif family=='digital-silence':mono=np.zeros(n)
        else:mono+=normal_noise(10.**(-18/20)*(.1 if family=='vowel-noise-minus20dB' else 1.),n,seed=POLICY['random_seed'])
    before=round(.05*rate);tail=round(.1*rate);audio=np.zeros((before+n+tail,2),np.float32);audio[before:before+n]=stereo(mono,.7*mono)
    return audio,dict(before=before,body=n,tail=tail,gain=gain,harmonics=harmonics.tolist(),phase=phase,f0=f0,amplitude=amp)

def ideal(recipe,rate,info):
    P=2.**(recipe['pitch_st']/12.);F=2.**(recipe['formant_st']/12.);phase=info['phase']*P;f0=info['f0'];n=len(phase);body=np.zeros(n)
    for h in info['harmonics']:
        if np.max(h*P*f0)>=rate*.5:continue
        if recipe['family']=='pure-tone':a=np.ones(n)
        elif recipe['family']=='equal-H20':a=np.full(n,1. if 1.<=h*P/F<=20 else 0.)
        elif recipe['family']=='high-harmonic-removal':
            q=h*P/F;maximum=max(info['harmonics'])
            a=np.full(n,(1./q if q<=3. else .08) if 1.<=q<=maximum else 0.)
        else:a=envelope(h*P*f0/F)
        body+=a*tone(phase/220.,220.*h)
    body*=info['gain']*info['amplitude'];out=np.zeros((info['before']+n+info['tail'],2),np.float32);out[info['before']:info['before']+n]=stereo(body,.7*body);return out

def _pitch(audio,rate,start,stop):
    r=yin_f0(audio,rate,start_frame=start,stop_frame=stop,**POLICY['yin'])
    return {k:r[k] for k in ('voiced','frequency_hz','confidence','reason','rms','candidates')}

def _shape(audio,rate,start,stop,f0,F):
    H=min(120,int((min(rate*.49,8000.)-1)//f0));levels=harmonic_levels(audio,f0,rate,start_frame=start,stop_frame=stop,max_harmonics=H,channel=0)
    frequencies=f0*np.arange(1,len(levels)+1);out=[]
    for centre in POLICY['formant_centres_hz']:
        target=centre*F;mask=(frequencies>=target/2.**.25)&(frequencies<=target*2.**.25)
        where=np.flatnonzero(mask)
        out.append(None if len(where)<2 else float(frequencies[where[np.argmax(np.asarray(levels)[where])]]))
    return out

def _leakage(audio,rate,start,stop,source_hz):
    phase=time_axis(rate,len(audio))*source_hz
    q=harmonic_trajectory_projection(audio,phase,rate,start_frame=start,stop_frame=stop,harmonic_indices=(1,2,3,4,5,6,7,8),window='rectangular')
    odd=sum(q.powers[::2]);even=sum(q.powers[1::2]);valid=q.basis_rank==17 and q.condition_number is not None and q.condition_number<=10 and q.max_basis_leakage<=.25
    return dict(qualified=bool(valid and even>1.e-12),dBr=10*math.log10(max(odd,1.e-30)/max(even,1.e-30)),condition=q.condition_number,max_basis_leakage=q.max_basis_leakage,
        interpretation='Limited raw projection component-power proxies on eight supplied source-grid harmonics; not an additive physical output-power decomposition')

def measure(audio,source,recipe,rate,info,ideal_audio,trace,calibration=None):
    before=info['before'];family=recipe['family'];moving='initial_phase_cycles'in recipe
    if calibration is None:calibration={}
    windows=POLICY['moving_plateaus_body_seconds'] if family.startswith('continuous-') else [POLICY['stationary_analysis_body_seconds']]
    result=dict(raw_peak=np.max(np.abs(audio),axis=0).astype(float).tolist(),raw_rms=[rms(audio[:,c],dtype=np.float64) for c in (0,1)],
        correction_rms=[rms(audio[:,c]-source[:,c],dtype=np.float64) for c in (0,1)],max_sample_step=float(np.max(np.abs(np.diff(audio[:,0])))),
        windows=[],AM=None,response=None,quality_gates=[],unidentifiable=[])
    if family in ('white-noise-only','digital-silence'):
        modelled=int(np.count_nonzero((trace[:,4]!=0)&(trace[:,5]!=0)))
        result['negative_modelled_frames']=modelled;result['quality_gates'].append(dict(name='negative-control-no-model',passed=modelled==0));return result
    P=2.**(recipe['pitch_st']/12.);F=2.**(recipe['formant_st']/12.)
    for lo,hi in windows:
        start=before+round(lo*rate);stop=before+round(hi*rate);fsource=float(info['f0'][round((lo+hi)*.5*rate)]);expected=fsource*P
        key=('pitch',start,stop)
        if key not in calibration:calibration[key]=_pitch(ideal_audio,rate,start,stop)
        control=calibration[key];observed=_pitch(audio,rate,start,stop)
        identifiable=bool(control['voiced'] and abs(1200*math.log2(control['frequency_hz']/expected))<=POLICY['pitch_cents'])
        error=1200*math.log2(observed['frequency_hz']/expected) if observed['voiced'] else None
        row=dict(start=start,stop=stop,expected_hz=expected,independent_pitch=observed,ideal_pitch=control,pitch_identifiable=identifiable,pitch_error_cents=error,
            render_eligible_fraction=float(np.mean(trace[start:stop,5]!=0)),voiced_weight_mean=float(np.mean(trace[start:stop,7])))
        if identifiable:result['quality_gates'].append(dict(name='independent-pitch',start=start,passed=error is not None and abs(error)<=25.))
        else:result['unidentifiable'].append(dict(name='independent-pitch',start=start,reason='ideal-target control did not identify requested F0'))
        if family=='three-formant-800-1600-3200':
            key=('shape',start,stop)
            if key not in calibration:calibration[key]=_shape(ideal_audio,rate,start,stop,expected,F)
            measured=_shape(audio,rate,start,stop,expected,F);known=calibration[key];row['formant_peaks_hz']=measured;row['ideal_formant_peaks_hz']=known
            for j,(a,b) in enumerate(zip(measured,known)):
                target=POLICY['formant_centres_hz'][j]*F;valid=b is not None and abs(12*math.log2(b/target))<=1.
                if valid:result['quality_gates'].append(dict(name='formant-location',centre_hz=target,passed=a is not None and abs(12*math.log2(a/target))<=1.))
                else:result['unidentifiable'].append(dict(name='formant-location',centre_hz=target,reason='ideal harmonic-grid control unresolved'))
        if recipe['pitch_st']==12.:
            key=('leakage',start,stop)
            if key not in calibration:calibration[key]=_leakage(ideal_audio,rate,start,stop,fsource)
            leak=_leakage(audio,rate,start,stop,fsource);control_leak=calibration[key];row['odd_source_leakage']=leak;row['ideal_odd_source_leakage']=control_leak
            if control_leak['qualified'] and control_leak['dBr']<=-30.:
                result['quality_gates'].append(dict(name='octave-up-source-odd-leakage',start=start,passed=leak['qualified'] and leak['dBr']<=-30.))
            else:result['unidentifiable'].append(dict(name='octave-up-source-odd-leakage',start=start,reason='ideal-target leakage control unqualified'))
        result['windows'].append(row)
    if family=='AM5Hz-depth035-offset065':
        lo,hi=POLICY['AM_analysis_body_seconds'];start=before+round(lo*rate);stop=before+round(hi*rate);base=220.*P;k=round(base/5.)
        phase=time_axis(rate,len(audio))*5.;q=harmonic_trajectory_projection(audio,phase,rate,start_frame=start,stop_frame=stop,harmonic_indices=(k-1,k,k+1),window='rectangular')
        key=('AM',start,stop)
        if key not in calibration:calibration[key]=harmonic_trajectory_projection(ideal_audio,phase,rate,start_frame=start,stop_frame=stop,harmonic_indices=(k-1,k,k+1),window='rectangular')
        idealq=calibration[key]
        result['AM']=dict(magnitudes=list(q.magnitudes),ideal_magnitudes=list(idealq.magnitudes),sideband_to_carrier=[q.magnitudes[x]/q.magnitudes[1] if q.magnitudes[1]>0 else None for x in (0,2)],
            expected_ratio=.35/(2*.65),qualified_basis=q.basis_rank==7 and q.condition_number is not None and q.condition_number<=10 and q.max_basis_leakage<=.25,
            acceptance=None,reason='No AM-error threshold was declared; descriptive only')
    if moving:
        result['response']=[]
        for seconds in POLICY['event_body_seconds']:
            event=before+round(seconds*rate);stop=min(len(audio),event+round(.020*rate));mask=trace[event:stop,4]*trace[event:stop,5]>0
            result['response'].append(dict(event_frame=event,window_stop=stop,modelled_frames=int(mask.sum()),
                correction_rms=rms(audio[event:stop,0]-source[event:stop,0],dtype=np.float64),raw_peak=float(np.max(np.abs(audio[event:stop,0]))),
                source_hz_first=float(trace[event,1]),source_hz_last=float(trace[stop-1,1]),acceptance=None,
                interpretation='source-aligned20ms observations; not target recognition or acquisition/latency acceptance'))
    return result
