"""Predeclared own-native TD-PSOLA preflight, using SDK/DSP Lab transport.

No reference plugin, historical/reserved audio, installation or broad study.
All audio arrays are generated here; reports/hashes survive disposable storage.
"""
import argparse
import contextlib
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
from scipy.signal import find_peaks
from scipy.io import wavfile

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'comparison'),str(ROOT/'scripts')]
import formant500_models as models
from candidate_host import DEFAULTS
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import bundle_hashes,sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace

RATE=48000
PLAN={
    'objective':'Native independent Pitch/Formant TD-PSOLA functional preflight; no fidelity claim.',
    'rate':RATE,'block':128,'duration_seconds':3,'leading_silence_frames':12000,
    'steady_measurement_frames':[96000,132000],
    'tone_hz':250,'tone_peak':.12,
    'vowel_f0_hz':125,'vowel_formants_hz':[750,2000],
    'vowel_gaussian_widths_hz':[130,190],'vowel_second_weight':.7,
    'vowel_harmonics':80,'vowel_floor_gain':'.04/k','vowel_peak':.2,
    'vowel_phase':'all cosines','vowel_endpoint_ramp_frames':384,
    'pitch_formant_matrix_semitones':[-12,0,12],
    'pitch_tolerance_cents':5,'cross_formant_pitch_spread_cents':2,
    'formant_peak_search_fraction':[.7,1.3],
    'formant_peak_tolerance':'one output harmonic spacing +5% expected formant center',
    'fundamental_estimator':'largest zero-padded FFT bin in expected ±2%, parabolic log magnitude',
    'formant_estimator':'largest FFT magnitude harmonic in predeclared ±30% expected-center band',
    'matrix_scope':'all observer/gap/kappa/tau extremes (16), all80 basic neutral/dry/bypass and separate knob checks',
    'audio_retention':'DSP Lab audio_workspace; generated arrays transported directly; hashes/scalars/manifests retained; failures recorded',
    'no_fitted_gain_delay_polarity_phase':True,
}


def fixtures():
    time=np.arange(3*RATE)/RATE
    tone=.12*np.sin(2*np.pi*250*time)
    vowel=np.zeros(len(time))
    for k in range(1,81):
        frequency=k*125
        gain=.04/k+np.exp(-.5*((frequency-750)/130)**2)+.7*np.exp(-.5*((frequency-2000)/190)**2)
        vowel+=gain*np.cos(2*np.pi*frequency*time)
    vowel*=.2/np.max(np.abs(vowel))
    gate=np.ones(len(time));gate[:12000]=0
    gate[12000:12384]=np.linspace(0,1,384);gate[-384:]=np.linspace(1,0,384)
    return {name:np.column_stack((signal*gate,signal*gate)).astype('float32')
            for name,signal in [('tone',tone),('vowel',vowel)]}


def render(binary,source,controls,folder,block=128):
    folder.mkdir(parents=True,exist_ok=False)
    config={'plugin':str(binary),'rate':RATE,'block':block,'controls':{**DEFAULTS,**controls}}
    write_json(folder/'config.json',config)
    output=render_float32([sys.executable,ROOT/'comparison/candidate_host.py',
                          folder/'config.json',folder/'manifest.json'],source)
    manifest=json.loads((folder/'manifest.json').read_text())
    return output,{'input_array_sha256':hashlib.sha256(source.tobytes()).hexdigest(),
        'output_array_sha256':hashlib.sha256(output.tobytes()).hexdigest(),
        'manifest':manifest,'manifest_sha256':sha256(folder/'manifest.json'),
        'finite':bool(np.isfinite(output).all()),'peak':float(np.max(np.abs(output)))}


def spectrum(output):
    signal=output[96000:132000,0].astype('float64')
    nfft=1<<20
    return np.fft.rfftfreq(nfft,1/RATE),np.abs(np.fft.rfft(signal*np.hanning(len(signal)),nfft))


def fundamental(output,expected):
    frequencies,magnitude=spectrum(output)
    indices=np.flatnonzero((frequencies>=expected*.98)&(frequencies<=expected*1.02))
    at=int(indices[np.argmax(magnitude[indices])]); logarithm=np.log(np.maximum(magnitude,1e-30))
    den=logarithm[at-1]-2*logarithm[at]+logarithm[at+1]
    delta=.5*(logarithm[at-1]-logarithm[at+1])/den if abs(den)>1e-20 else 0
    hz=(at+delta)*RATE/(2**20)
    return {'estimated_hz':float(hz),'expected_hz':expected,'cents':float(1200*np.log2(hz/expected)),
            'projection_magnitude':float(magnitude[at])}


def formants(output,pitch,formant):
    frequencies,magnitude=spectrum(output);rows=[]
    peaks,_=find_peaks(magnitude)
    for center in (750,2000):
        expected=center*formant
        selected=peaks[(frequencies[peaks]>=expected*.7)&(frequencies[peaks]<=expected*1.3)]
        at=int(selected[np.argmax(magnitude[selected])])
        measured=float(frequencies[at]); tolerance=125*pitch+.05*expected
        rows.append({'expected_hz':expected,'measured_hz':measured,'absolute_error_hz':abs(measured-expected),
                     'tolerance_hz':tolerance,'pass':abs(measured-expected)<=tolerance})
    return rows


def run(args):
    base=Path(args.models).resolve();out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=False)
    manifest=json.loads((base/'candidates.json').read_text())
    rows=manifest['candidates']+manifest['separate_controls']
    report={'plan':PLAN,'plan_sha256':hashlib.sha256(json.dumps(PLAN,sort_keys=True).encode()).hexdigest(),
            'script_sha256':sha256(__file__),'generator_sha256':sha256(models.__file__),
            'models_manifest_sha256':sha256(base/'candidates.json'),'dsp_lab':toolchain(),
            'compiled':[],'basic':[],'matrix':[],'failures':[]}
    write_json(out/'plan-seal.json',report)
    spec=importlib.util.spec_from_file_location('f500_preflight_sdk',ROOT/'scripts/build.py')
    sdk=importlib.util.module_from_spec(spec);spec.loader.exec_module(sdk)
    for row in rows:
        models.validate_project(row,manifest);project=Path(row['project_dir'])
        binary=project/'build/native/voxshift.dylib'
        definitions=[f'{k}={v}' for k,v in sorted(row['definitions'].items())]
        argv=[str(project),'--target','native','--toolchain','gcc','--native-toolchain','system',
              *[item for definition in definitions for item in ('--define',definition)]]
        with (out/(row['candidate_id']+'-build.log')).open('w') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            builder=sdk.Builder(sdk.parse_args(argv),str(project),sdk.load_manifest(str(project)))
            if not builder.build_native(str(binary)):raise RuntimeError('SDK build failed')
        report['compiled'].append({'id':row['candidate_id'],'binary':str(binary),'binary_sha256':sha256(binary),
                                   'argv':argv,'source_sha256':bundle_hashes(project/'src')})
        write_json(out/'report.json',report);print('compiled',row['candidate_id'],flush=True)
    if args.build_only:return report
    binaries={r['id']:Path(r['binary']) for r in report['compiled']}
    inputs=fixtures()
    with audio_workspace() as scratch:
        scratch=Path(scratch)
        controls={}
        for name,settings in [('neutral',{}),('dry',{'Mix':0}),('bypass',{'Bypass':1})]:
            controls[name]=render(binaries['S003-control'],inputs['tone'],settings,scratch/('control-'+name))[0]
        for row in manifest['candidates']:
            identifier=row['candidate_id'];binary=binaries[identifier]
            for name,settings in [('neutral',{}),('dry',{'Mix':0}),('bypass',{'Bypass':1}),
                                  ('pitch',{'Pitch':12}),('formant',{'Formant':6})]:
                y,metadata=render(binary,inputs['tone'],settings,scratch/(identifier+'-'+name))
                item={'id':identifier,'case':name,**metadata}
                if name in controls:item['byte_equal_S003']=bool(np.array_equal(y,controls[name]))
                else:item['fundamental']=fundamental(y,250*(2 if name=='pitch' else 1))
                report['basic'].append(item)
                if not item.get('byte_equal_S003',True) or (name not in controls and abs(item['fundamental']['cents'])>5):
                    report['failures'].append({'stage':'basic','id':identifier,'case':name})
                    failure=out/'failure-audio';failure.mkdir(exist_ok=True)
                    wavfile.write(failure/(identifier+'-'+name+'.wav'),RATE,y)
            print('basic',identifier,flush=True);write_json(out/'report.json',report)
        extremes=[r for r in manifest['candidates'] if r['phase_velocity_gain'] in (0.,.25) and r['frequency_tau_ms'] in (0.,160.)]
        for row in extremes:
            identifier=row['candidate_id']
            for pitch in (-12,0,12):
                pitch_rows=[];pitch_audio=[]
                for formant in (-12,0,12):
                    name=f'{identifier}-p{pitch}-f{formant}'
                    y,metadata=render(binaries[identifier],inputs['vowel'],{'Pitch':pitch,'Formant':formant},scratch/name)
                    item={'id':identifier,'pitch':pitch,'formant':formant,**metadata,
                        'fundamental':fundamental(y,125*2**(pitch/12)),
                        'formant_peaks':formants(y,2**(pitch/12),2**(formant/12))}
                    report['matrix'].append(item);pitch_rows.append(item);pitch_audio.append((name,y))
                    if abs(item['fundamental']['cents'])>5 or not all(x['pass'] for x in item['formant_peaks']):
                        report['failures'].append({'stage':'matrix','id':identifier,'pitch':pitch,'formant':formant})
                        failure=out/'failure-audio';failure.mkdir(exist_ok=True);wavfile.write(failure/(name+'.wav'),RATE,y)
                cents=[r['fundamental']['cents'] for r in pitch_rows]
                if max(cents)-min(cents)>2:
                    report['failures'].append({'stage':'pitch_independence','id':identifier,'pitch':pitch,'spread_cents':max(cents)-min(cents)})
                    failure=out/'failure-audio';failure.mkdir(exist_ok=True)
                    for name,y in pitch_audio:wavfile.write(failure/(name+'.wav'),RATE,y)
            print('matrix',identifier,flush=True);write_json(out/'report.json',report)
    report['pass']=not report['failures']
    report['sources_unchanged']=all(models.validate_project(r,manifest) for r in rows)
    write_json(out/'report.json',report)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--models',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--build-only',action='store_true')
    run(parser.parse_args())
