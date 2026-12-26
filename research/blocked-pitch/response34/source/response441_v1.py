"""Prospective VERSION1 native44100 port of the frozen051/058 recognizer.

No execution during source preparation. All old48k files remain unchanged.
Time spans round UP to whole target-rate frames; no resampling or threshold fit.
"""
import math
import numpy as np
from dsp_lab.metrics import harmonic_trajectory_projection
from dsp_lab.signals import stereo,time_axis,tone

RATE=44100
FRAMES=44100
def frames(milliseconds):return int(math.ceil(milliseconds*RATE/1000.))
POLICY={
    'schema':'voxshift-common32-response441-recognizer-v1',
    'sample_rate':RATE,'frames':FRAMES,
    'frame_conversion':'ceil(duration_ms*44100/1000); never shorten declared spans; native analytic synthesis, no resampling',
    'observer':{'windows_frames':[45,89,221,441,882],
        'nominal_windows_ms':[1,2,5,10,20],
        'actual_windows_ms':[n*1000/RATE for n in (45,89,221,441,882)],
        'hop_frames':12,'actual_hop_ms':12*1000/RATE,
        'last_endpoint_after_event_frames':2646,
        'actual_last_scan_endpoint_frames':2640,'actual_last_scan_endpoint_ms':2640*1000/RATE,
        'maximum_basis_leakage':.25,'maximum_condition_number':10,
        'minimum_target_amplitude':.001,'minimum_target_to_source_amplitude_ratio':2.,
        'sustained_frames':89,'actual_minimum_sustained_ms':89*1000/RATE},
    'calibration_delay_frames':441,'calibration_delay_ms':10,
    'calibration':['correct target tag','wrong unshifted tag','all zero','correct target delayed441frames'],
    'support':'Same rank5 rectangular common harmonic basis for exact ratios.5/2 only; full sampled support and later confirmation endpoint retained.',
    'limits':['New target-rate calibration required; no48k pass inheritance.',
        'Unqualified windows receive no candidate transformation verdict.',
        'No independent fundamental/formant-envelope truth or amplitude-fidelity/settling claim.',
        'First difference, zero queue and internal acquisition are not transformed-feature confirmation.']}


def fixtures(parent48,envelope):
    """Mirror declared48k event families by analytic target-rate construction.

    Reuse the original source envelope and input-only analytic RMS policy.
    Events round UP from their declared48k time; old bytes/IDs remain historical.
    """
    axis=time_axis(RATE,FRAMES)
    def harmonic(f0):
        h=np.arange(1,int(.45*RATE//f0)+1)
        amplitudes=envelope(h*f0)
        gain=10**(-18/20)/np.sqrt(.5*np.sum(amplitudes**2))
        body=sum(tone(axis+1/(4*k*f0),k*f0,a) for k,a in zip(h,amplitudes))*gain
        return stereo(body).astype(np.float32),float(gain)
    result=[]
    for item in parent48:
        if item['rate']!=48000:continue
        row={k:v for k,v in item.items() if k not in ('base','pair')}
        row['parent48_id']=item['id'];row['id']='target441-v1-'+item['id']
        row['rate']=RATE;row['analysis']='response441-v1-independent-calibration'
        event=int(math.ceil(item['event_frame']*RATE/48000.))
        row['event_frame']=event
        base,gain=harmonic(item['source_hz']);row['input_gain']=gain
        if item['cohort']=='cold-paired-onset':base[:event]=0
        if item['cohort']=='warm-am-tag':
            base=(base.astype(float)*(.65+.35*np.sin(2*np.pi*5*axis))[:,None]).astype(np.float32)
        if item['cohort']=='changing-note-tag':
            old_hz=float(item['id'].split('-')[1]);prior,_=harmonic(old_hz)
            base[:event]=prior[:event]
        if item['cohort']=='independent-stereo-tag':
            left,_=harmonic(110.);right,_=harmonic(220.)
            base=np.column_stack((left[:,0],.7*right[:,1])).astype(np.float32)
        base[frames(900):]=0
        ftag=item['source_hz']*item['tag_harmonic']
        tag=tone(axis+1/(4*ftag),ftag,.01)
        extra=np.zeros((FRAMES,2),np.float64)
        stop=min(FRAMES,event+frames(150))
        channels=(item['channel'],) if item['cohort']=='independent-stereo-tag' else (0,1)
        for channel in channels:extra[event:stop,channel]=tag[event:stop]
        pair=(base.astype(np.float64)+extra).astype(np.float32)
        row['control_step']=None if item['control_step'] is None else dict(item['control_step'],frame=event)
        row['reset_frame']=int(math.ceil(item['reset_frame']*RATE/48000.)) if item['reset_frame']>=0 else -1
        row.update(base=base,pair=pair,event_time_ms=event*1000/RATE)
        if not np.array_equal(base[:event],pair[:event]):raise ValueError('Target-rate paired prefixes differ')
        result.append(row)
    return result


def band_observation(audio,f0,h,P,first,last,policy=None):
    if P not in (.5,2.):raise ValueError('Version1 supports only frozen exact octave ratios')
    base=f0/2 if P==.5 else f0
    indices=(2*h,h) if P==.5 else (h,2*h)
    phase=np.arange(len(audio),dtype=np.float64)*base/RATE
    r=harmonic_trajectory_projection(np.asarray(audio)[:,None],phase,RATE,
        harmonic_indices=indices,start_frame=first,stop_frame=last,window='rectangular')
    source,target=map(float,r.magnitudes);o=POLICY['observer']
    conditioned=r.basis_rank==5 and r.max_basis_leakage<=o['maximum_basis_leakage'] and r.condition_number<=o['maximum_condition_number']
    recognized=conditioned and target>=o['minimum_target_amplitude'] and target>=source*o['minimum_target_to_source_amplitude_ratio']
    return dict(source_amplitude=source,target_amplitude=target,basis_rank=r.basis_rank,
        max_basis_leakage=r.max_basis_leakage,condition_number=r.condition_number,
        conditioned=bool(conditioned),recognized=bool(recognized))


def scan(audio,item,width,policy=None):
    event=item['event_frame'];o=POLICY['observer']
    rows=[];run_start=confirmed=first=None
    for after in range(o['hop_frames'],o['last_endpoint_after_event_frames']+1,o['hop_frames']):
        stop=event+after
        row=band_observation(audio,item['source_hz'],item['tag_harmonic'],
            2**(item['pitch_st']/12),stop-width,stop)
        row.update(support=[stop-width,stop],after_event_frames=after,
                   after_event_ms=after*1000/RATE,support_ms=[(stop-width)*1000/RATE,stop*1000/RATE])
        rows.append(row)
        if row['recognized']:
            if first is None:first=after
            if run_start is None:run_start=after
            if confirmed is None and after-run_start>=o['sustained_frames']:
                confirmed=dict(run_start_after_event_frames=run_start,confirmed_after_event_frames=after,
                    run_start_after_event_ms=run_start*1000/RATE,confirmed_after_event_ms=after*1000/RATE)
        else:run_start=None
    return dict(window_frames=width,actual_window_ms=width*1000/RATE,
        first_recognized_after_event_frames=first,sustained=confirmed,rows=rows)


def calibration(item,policy=None):
    event=item['event_frame'];axis=time_axis(RATE,FRAMES)
    tag=item['source_hz']*item['tag_harmonic']
    target=tone(axis,tag*2**(item['pitch_st']/12),.01)
    source=tone(axis,tag,.01);delay=POLICY['calibration_delay_frames']
    signals={name:np.zeros(FRAMES) for name in ('correct','source','zero','delayed441')}
    signals['correct'][event:]=target[event:];signals['source'][event:]=source[event:]
    signals['delayed441'][event+delay:]=target[event+delay:]
    entries=[]
    for width in POLICY['observer']['windows_frames']:
        scans={name:scan(signal,item,width) for name,signal in signals.items()}
        correct=scans['correct']['first_recognized_after_event_frames']
        delayed=scans['delayed441']['first_recognized_after_event_frames']
        passed=correct is not None and delayed is not None and delayed>=delay and all(
            scans[name]['first_recognized_after_event_frames'] is None for name in ('source','zero'))
        entries.append(dict(window_frames=width,actual_window_ms=width*1000/RATE,
                            passed=bool(passed),scans=scans))
    return entries
