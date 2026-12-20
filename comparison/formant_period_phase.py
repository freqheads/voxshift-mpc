#!/usr/bin/env python3
"""VoxShift period/start-phase probe through the normally licensed reference.

The profile fixes 48 kHz/128 frames, -18 dBFS, 100/250/500 Hz, phases 0/pi2,
and Formant -3/0/+3; all other controls use the isolated-formant policy.
Capture/transport, signal primitives, complex harmonic measurements and provenance
come from DSP Lab and the existing VoxShift adapter. No binary code is read.
"""
from pathlib import Path
import argparse,json,sys
import numpy as np
from scipy.io import wavfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'comparison'))
from run import capture_pair,REFERENCE,source_identity
from dsp_lab.signals import time_axis,tone,stereo
from dsp_lab.provenance import sha256,write_json,toolchain
from dsp_lab.waveform import compare
from dsp_lab.metrics import harmonic_components
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,required=True,help='new local output directory')
parser.add_argument('--candidate',type=Path,required=True,help='actual native candidate binary')
parser.add_argument('--reference',type=Path,default=REFERENCE)
parser.add_argument('--candidate-define',action='append',default=[],help='actual candidate compile definitions')
parser.add_argument('--candidate-source',type=Path,action='append',default=[])
parser.add_argument('--plan',action='store_true')
args=parser.parse_args()
if args.plan:
 print('period-phase-v1: 18 pairs; 48kHz/128frames; -18dBFS; 100/250/500Hz; phase0/pi2; Formant-3/0/+3')
 raise SystemExit(0)
OUT=args.output.resolve()
OUT.mkdir(parents=True,exist_ok=False)
(OUT/'inputs').mkdir()
SR=48000;BLOCK=128;AMP=10**(-18/20)
CAND=args.candidate.resolve(strict=True)
REFERENCE=args.reference.resolve(strict=True)
rows=[]
for freq in (100,250,500):
 for phase_name,phase in (('zero',0.),('quarter',np.pi/2)):
  t=time_axis(SR,SR*2)
  source=stereo(tone(t+phase/(2*np.pi*freq),freq,AMP))
  source=np.pad(source,((SR//4,SR),(0,0)))
  source_path=OUT/'inputs'/f'tone-{freq}-{phase_name}.wav'
  wavfile.write(source_path,SR,source)
  assert source.dtype==np.float32
  def harmonic(y):
   z=y[SR:2*SR,0].astype(float)
   c=harmonic_components(y,freq,SR,start_frame=SR,stop_frame=2*SR,max_harmonics=8)
   db=20*np.log10(np.maximum(np.abs(c),1e-15))
   relph=np.angle(np.exp(1j*(np.angle(c)-np.arange(1,9)*np.angle(c[0]))))
   return {'complex_harmonics':[[float(v.real),float(v.imag)] for v in c],'harmonics_dbfs':db.tolist(),'harmonics_dbc':(db-db[0]).tolist(),'relative_phase_rad':relph.tolist(),'dc':float(z.mean()),'rms_dbfs':float(20*np.log10(max(np.sqrt(np.mean(z*z)),1e-15))),'fundamental_phase_rad':float(np.angle(c[0]))}
  inp=harmonic(source)
  for formant in (-3,0,3):
   name=f'tone-{freq}-{phase_name}/formant-{formant:+d}'
   print('Capture',name,flush=True)
   directory,reference,candidate,rm,cm=capture_pair(OUT,name,source_path,source,SR,BLOCK,{'Formant':formant},REFERENCE,CAND)
   measurements={label:harmonic(y) for label,y in (('reference',reference),('candidate',candidate))}
   for m in measurements.values():
    phi=np.angle(np.exp(1j*(m['fundamental_phase_rad']-inp['fundamental_phase_rad'])))
    m['input_relative_fundamental_gain_db']=m['harmonics_dbfs'][0]-inp['harmonics_dbfs'][0]
    m['input_relative_fundamental_phase_rad']=float(phi)
    m['input_relative_fundamental_phase_periods']=float(phi/(2*np.pi))
    m['harmonic_inputphase_normalized_complex']=[ [float(v.real),float(v.imag)] for v in (np.array([complex(*v) for v in m['complex_harmonics']])*np.exp(-1j*np.arange(1,9)*inp['fundamental_phase_rad'])/AMP)]
   row={'id':name,'frequency_hz':freq,'period_samples':SR/freq,'input_start_phase_rad':phase,'formant_semitones':formant,'input_level_dbfs':-18,'input':inp,'measurements':measurements,'raw':compare(reference,candidate,SR),'manifest_sha256':{'reference':sha256(directory/'reference/manifest.json'),'candidate':sha256(directory/'candidate-manifest.json')},'input_sha256':sha256(source_path)}
   write_json(directory/'period-phase.json',row);rows.append(row)
write_json(OUT/'summary.json',{'status':'measurement_only_not_sonic_parity','dsp_lab':toolchain(),'source':source_identity(),'candidate_sha256':sha256(CAND),'candidate_build_definitions':args.candidate_define,'candidate_source_sha256':{str(p.resolve()):sha256(p) for p in args.candidate_source},'analysis_script_sha256':sha256(__file__),'rate':SR,'block':BLOCK,'input_policy':'Pure stereo sine at -18 dBFS peak; two seconds active; 250ms leading silence; one-second tail.','analysis_policy':'Unfitted exact-frequency harmonic projections over absolute t=1..2s; raw full-capture metrics retained; no fitted gain, delay, or polarity.','rows':rows})
for r in rows:
 print(r['id'],*(f"{role}: g1={m['input_relative_fundamental_gain_db']:.3f}, ph1cycles={m['input_relative_fundamental_phase_periods']:.4f}, H2={m['harmonics_dbc'][1]:.2f}, ph2rel={m['relative_phase_rad'][1]:.3f}" for role,m in r['measurements'].items()))
