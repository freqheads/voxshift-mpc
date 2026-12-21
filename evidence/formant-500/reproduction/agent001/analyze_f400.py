"""F500 declared analysis of existing F400 normal-I/O history captures only."""
from pathlib import Path
import json, sys
import numpy as np
sys.path.insert(0, '/private/tmp/voxshift-formant-500/comparison')
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import harmonic_components
from dsp_lab.provenance import sha256, write_json

OLD=Path('/private/tmp/voxshift-f400-agent001')
OUT=Path('/private/tmp/voxshift-f500-agent001')
DEST=Path('/private/tmp/voxshift-formant-500/evidence/formant-500')
SR=48000; REGION=(144000,240000); H=np.arange(1,9)

def wrap(x): return np.angle(np.exp(1j*x))
def main():
 report=json.loads((OLD/'report.json').read_text());config=json.loads((OLD/'config.json').read_text())
 rows={c['id']:c for c in report['rows']}; data={}; checks=[]
 for c in config['cases']:
  for role,path in [('reference',OLD/c['id']/'reference/output.wav'),('B088',OLD/c['id']/'candidate.wav')]:
   audio=read_float32_stereo(path,SR)
   z=harmonic_components(audio,250,SR,start_frame=REGION[0],stop_frame=REGION[1],max_harmonics=8,channel=0)
   published=rows[c['id']]['measurements']['reference' if role=='reference' else 'candidate']['complex']
   prior=np.array([complex(*v) for v in published])
   assert np.array_equal(z,prior),(c['id'],role)
   checks.append(dict(case=c['id'],role=role,output_sha256=sha256(path),projection_equal=True))
   data[(c['kind'],c['value'],c['formant'],role)]=z
 hypotheses=[]; observations=[]; summaries=[]
 for formant in (-3,3):
  r=2**(formant/12)
  # Each is a fixed, declared circular missing-clock law, not an audio fit.
  frequencies={'zero':0.,'f*r':250*r,'f/r':250/r,'f*(r-1)':250*(r-1),'f*(1-1/r)':250*(1-1/r),
   '-f*r':-250*r,'-f/r':-250/r,'-f*(r-1)':-250*(r-1),'-f*(1-1/r)':-250*(1-1/r)}
  for role in ('reference','B088'):
   base=data[('baseline',0,formant,role)]
   gaps=[];phis=[]
   for gap in (.02,.04,.08,.16):
    z=data[('gap',gap,formant,role)]; delta=wrap(np.angle(z)-np.angle(base)); gaps.append(gap);phis.append(delta)
    observations.append(dict(formant=formant,role=role,gap_seconds=gap,phase_rad=delta.tolist(),h3_minus_2h2_rad=float(wrap(delta[2]-2*delta[1]))))
   gaps=np.array(gaps);phis=np.array(phis)
   for name,freq in frequencies.items():
    errors=wrap(phis[:,1:3]-2*np.pi*freq*gaps[:,None]*np.arange(1,3)[None,:])
    hypotheses.append(dict(formant=formant,role=role,law=name,clock_frequency_hz=freq,H2_mae_rad=float(np.mean(abs(errors[:,0]))),H2_H3_mae_rad=float(np.mean(abs(errors))),errors_rad=errors.tolist()))
   # Descriptive principal branch only: all 50 Hz aliases are identical on this grid.
   principal=float(np.sum(gaps*phis[:,1])/(2*np.pi*np.sum(gaps*gaps)))
   residual=wrap(phis[:,1]-2*np.pi*principal*gaps)
   summaries.append(dict(formant=formant,role=role,descriptive_H2_principal_slope_hz=principal,principal_H2_mae_rad=float(np.mean(abs(residual))),exact_alias_period_hz=50.,equivalent_hz=[principal+50*k for k in range(-3,4)],H3_vs_2H2_mae_rad=float(np.mean(abs(wrap(phis[:,2]-2*phis[:,1]))))))
 result=dict(status='existing_F400_audio_recomputed',objective='Development mechanism constraints, not exact vendor identification or sonic equivalence',inputs='Existing F400 26 pairs only; no new licensed I/O; no F500 reserved access',audio_projection_checks=checks,all_52_projections_exact=True,source_report_sha256=sha256(OLD/'report.json'),source_config_sha256=sha256(OLD/'config.json'),region=list(REGION),sample_rate=SR,observations=observations,fixed_circular_hypotheses=hypotheses,descriptive_slopes=summaries,
  law_convention='Predicted delta phase Hh = 2*pi*(h-1)*frequency_hz*gap_seconds. Both signs retained. f=250 Hz. H1 is not used to infer clock state. This restricted single-clock law may omit direct/nonlinear paths.',
  limitations=['20ms integer grid aliases any inferred clock frequency modulo 50Hz; fitting principal branch cannot identify low-frequency drift.','All gap boundaries lie on whole input cycles and may conflate silence gating with retained tracker state.','Both formant signs show similar H2 slopes, contrary to a simple sign-changing (r-1) or (1-1/r) law, but transition phase and nonlinear mixture are confounded.','H3 approximately 2*H2 supports one latent phase but does not determine oscillator rate, resampling ratio, tracker algorithm or architecture.','Descriptive slope is parameter analysis only; no gain/delay/phase/polarity audio fitting or normalization.'])
 write_json(OUT/'existing-F400-analysis.json',result);write_json(DEST/'agent001-existing-F400.json',result)
 print(json.dumps({'summaries':summaries,'reference_hypotheses':[r for r in hypotheses if r['role']=='reference']},indent=2))

if __name__=='__main__': main()
