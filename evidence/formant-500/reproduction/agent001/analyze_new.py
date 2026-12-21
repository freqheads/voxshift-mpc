"""Analyze frozen F500 normal-I/O board; no new capture, tuning, or audio fits."""
from pathlib import Path
import json,sys
import numpy as np
sys.path.insert(0,'/private/tmp/voxshift-f500-agent001')
import probe
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import harmonic_components
from dsp_lab.provenance import sha256,write_json,bundle_hashes
from dsp_lab.waveform import compare

OUT=probe.OUT;DEST=probe.DEST;SR=probe.SR;REGION=probe.REGION
def wrap(x):return np.angle(np.exp(1j*x))
def db(x):return float(20*np.log10(max(float(abs(x)),1e-20)))
def measure(a):
 z=harmonic_components(a,250,SR,start_frame=REGION[0],stop_frame=REGION[1],max_harmonics=8,channel=0)
 levels=np.array([db(x) for x in z]);good=(levels>=-80)&(levels>=max(levels)-60)
 return {'complex':probe.cx(z),'levels_dbfs':levels.tolist(),'phase_reliable':good.tolist()},z,good

def main():
 config=json.loads((OUT/'config.json').read_text());assert sha256(probe.__file__)==config['script_sha256']
 assert (OUT/'capture-complete.json').exists()
 audio={};data={};rows=[];checks=[];refs={};reference_repeat=[];repeat=[]
 for c in config['cases']:
  rm,cm=probe.validate(c,config);d=OUT/c['id']
  a={'input':read_float32_stereo(c['input'],SR),'reference':read_float32_stereo(d/'reference/output.wav',SR),'native':read_float32_stereo(d/'candidate.wav',SR)}
  row={**c,'measurements':{},'reference_readback':rm['readback'],'native_readback':cm['readback'],'latency':{'reference':rm['reported_latency_samples'],'native':cm['reported_latency_samples']},'hashes':{'reference_manifest':sha256(d/'reference/manifest.json'),'native_manifest':sha256(d/'candidate-manifest.json'),'reference_audio':sha256(d/'reference/output.wav'),'native_audio':sha256(d/'candidate.wav')}}
  for role in ('input','reference','native'):
   m,z,good=measure(a[role]);row['measurements'][role]=m;data[(c['id'],role)]=(z,good)
  row['raw_full_reference_vs_native']=compare(a['reference'],a['native'],SR)
  row['raw_steady_reference_vs_native']=compare(a['reference'][REGION[0]:REGION[1]],a['native'][REGION[0]:REGION[1]],SR)
  key=(c['name'],c['formant'])
  if key in refs:reference_repeat.append({'case':c['id'],'prior':refs[key],'reference_sample_byte_equal':np.array_equal(a['reference'],audio[refs[key]]['reference'])})
  else:refs[key]=c['id']
  if c['repeat_of']:
   repeat.append({'case':c['id'],'repeat_of':c['repeat_of'],'input_byte_equal':np.array_equal(a['input'],audio[c['repeat_of']]['input']),'reference_sample_byte_equal':np.array_equal(a['reference'],audio[c['repeat_of']]['reference']),'native_sample_byte_equal':np.array_equal(a['native'],audio[c['repeat_of']]['native'])})
  rows.append(row);audio[c['id']]=a
 lookup={(x['name'],x['formant'],x['control']):x for x in config['cases'] if not x['repeat_of']}
 contrasts=[];laws=[];aliases=[];grid=[];increments=[]
 for c in config['cases']:
  if c['repeat_of'] or c['kind']=='baseline':continue
  base=lookup[('baseline',c['formant'],c['control'])];a=audio[c['id']];b=audio[base['id']]
  assert np.array_equal(a['input'][REGION[0]:REGION[1]],b['input'][REGION[0]:REGION[1]])
  for role in ('reference','native'):
   z,good=data[(c['id'],role)];bz,bgood=data[(base['id'],role)];good=good&bgood
   delta=wrap(np.angle(z)-np.angle(bz));resid=a[role][REGION[0]:REGION[1]].astype(float)-b[role][REGION[0]:REGION[1]].astype(float)
   recovery=[]
   for start in range(120000,238081,1920):
    residual=a[role][start:start+1920].astype(float)-b[role][start:start+1920].astype(float)
    recovery.append({'start_frame':start,'frames':1920,'residual_rms_dbfs':db(np.sqrt(np.mean(residual*residual)))})
   contrasts.append({'id':c['id'],'kind':c['kind'],'value':c['value'],'formant':c['formant'],'control':c['control'],'role':role,'input_suffix_sample_byte_equal':True,'phase_rad':delta.tolist(),'reliable':good.tolist(),'late_residual_rms_dbfs':db(np.sqrt(np.mean(resid*resid))),'H3_minus_2H2_rad':float(wrap(delta[2]-2*delta[1])),'recovery':recovery})
 for formant in (-3,3):
  r=2**(formant/12);freq={'zero':0.,'f*r':250*r,'f/r':250/r,'f*(r-1)':250*(r-1),'f*(1-1/r)':250*(1-1/r),'-f*r':-250*r,'-f/r':-250/r,'-f*(r-1)':-250*(r-1),'-f*(1-1/r)':-250*(1-1/r)}
  for control in ('B088','S003','R067'):
   for role in ('reference','native'):
    points=[next(x for x in contrasts if x['kind']=='gap' and x['value']==g and x['formant']==formant and x['control']==control and x['role']==role) for g in probe.GAPS]
    times=np.array(probe.GAPS)/SR;phis=np.array([x['phase_rad'] for x in points]);reliable=np.array([x['reliable'] for x in points])
    assert np.all(reliable[:,1:3])
    for name,nu in freq.items():
     error=wrap(phis[:,1:3]-2*np.pi*nu*times[:,None]*np.arange(1,3)[None,:])
     ie=[]
     for j in range(3):
      for k in range(j):ie.append(wrap((phis[j,1:3]-phis[k,1:3])-2*np.pi*nu*(times[j]-times[k])*np.arange(1,3)))
     laws.append({'formant':formant,'control':control,'role':role,'law':name,'frequency_hz':nu,'H2_mae_rad':float(np.mean(abs(error[:,0]))),'H2_H3_mae_rad':float(np.mean(abs(error))),'errors_rad':error.tolist(),'nonzero_gap_increment_H2_H3_mae_rad':float(np.mean(np.abs(ie)))})
    principal={-3:-1.0507855904901122,3:-1.112908000063384}[formant]
    for k in range(-10,11):
     nu=principal+50*k;error=wrap(phis[:,1:3]-2*np.pi*nu*times[:,None]*np.arange(1,3)[None,:])
     aliases.append({'formant':formant,'control':control,'role':role,'old_alias_k':k,'frequency_hz':nu,'H2_mae_rad':float(np.mean(abs(error[:,0]))),'H2_H3_mae_rad':float(np.mean(abs(error)))})
    frequencies=np.linspace(-500,500,1000001);error=wrap(phis[:,1,None]-2*np.pi*times[:,None]*frequencies[None,:]);score=np.mean(abs(error),axis=0)
    minima=np.r_[0,np.nonzero((score[1:-1]<=score[:-2])&(score[1:-1]<=score[2:]))[0]+1,len(score)-1]
    ordered=sorted(({'frequency_hz':float(frequencies[i]),'H2_mae_rad':float(score[i]),'boundary':i in (0,len(score)-1)} for i in minima),key=lambda x:x['H2_mae_rad'])
    grid.append({'formant':formant,'control':control,'role':role,'search_hz':[-500,500],'step_hz':.001,'all_local_minima_sorted':ordered,'scope':'Predeclared descriptive phase-parameter grid only; no waveform fit.','H1_abs_max_rad':float(max(abs(phis[:,0]))),'H3_minus_2H2_mae_rad':float(np.mean(abs(wrap(phis[:,2]-2*phis[:,1]))))})
 # Second read/projection pass guards retained scalar export against stale arrays.
 for c in config['cases']:
  for role,path in [('reference',OUT/c['id']/'reference/output.wav'),('native',OUT/c['id']/'candidate.wav')]:
   a=read_float32_stereo(path,SR);z=harmonic_components(a,250,SR,start_frame=REGION[0],stop_frame=REGION[1],max_harmonics=8,channel=0)
   assert np.array_equal(z,data[(c['id'],role)][0]);checks.append({'case':c['id'],'role':role,'projection_equal':True,'audio_sha256':sha256(path)})
 assert bundle_hashes(probe.REFERENCE)==config['reference_bundle_hashes'];probe.control_identities()
 result={'status':'measured_once_and_second_pass_verified','new_pairs':32,'explicit_repeat_pairs':4,'config_sha256':sha256(OUT/'config.json'),'analysis_script_sha256':sha256(__file__),'dsp_lab':config['dsp_lab'],'reference_version':config['reference_version'],'reference_bundle_file_count':105,'all_reference_bundle_hashes_unchanged':True,'all_frozen_control_hashes_unchanged':True,'rows':rows,'contrasts':contrasts,'fixed_law_scores':laws,'frozen_old_alias_predictions':aliases,'descriptive_phase_grids':grid,'technical_reference_repeat_checks':reference_repeat,'explicit_repeat_checks':repeat,'second_pass_checks':checks,'all_technical_reference_samples_equal':all(x['reference_sample_byte_equal'] for x in reference_repeat),'all_explicit_repeat_samples_equal':all(x['reference_sample_byte_equal'] and x['native_sample_byte_equal'] and x['input_byte_equal'] for x in repeat),'limitations':config['limitations']}
 write_json(OUT/'report.json',result);write_json(DEST/'agent001-report.json',result)
 print(json.dumps({'reference':{'grid_minima':[{'formant':x['formant'],'best':x['all_local_minima_sorted'][:4],'H1_abs_max_rad':x['H1_abs_max_rad'],'H3_minus_2H2_mae_rad':x['H3_minus_2H2_mae_rad']} for x in grid if x['control']=='B088' and x['role']=='reference'],'aliases':sorted([x for x in aliases if x['control']=='B088' and x['role']=='reference'],key=lambda x:x['H2_mae_rad'])[:8]},'native_gaps':[x for x in contrasts if x['kind']=='gap' and x['role']=='native'],'history':[x for x in contrasts if x['kind']=='history'],'repeats_equal':result['all_explicit_repeat_samples_equal'],'technical_refs_equal':result['all_technical_reference_samples_equal']},indent=2))

if __name__=='__main__':main()
