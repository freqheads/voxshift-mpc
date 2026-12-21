"""F500 fixed normal-I/O history diagnostics using existing VoxShift adapters."""
from pathlib import Path
from datetime import datetime, timezone
import json, math, plistlib, sys
import numpy as np
from scipy.io import wavfile
sys.path.insert(0, '/private/tmp/voxshift-formant-500/comparison')
from run import capture_pair, REFERENCE, reference_controls
from candidate_host import DEFAULTS
from dsp_lab.audio import read_float32_stereo
from dsp_lab.archive import validate_capture_archive
from dsp_lab.metrics import harmonic_components
from dsp_lab.provenance import sha256, write_json, toolchain, bundle_hashes
from dsp_lab.waveform import compare

OUT=Path('/private/tmp/voxshift-f500-agent001')
DEST=Path('/private/tmp/voxshift-formant-500/evidence/formant-500')
SEAL=Path('/private/tmp/voxshift-formant-400/evidence/formant-400/finalists-frozen.json')
SR=48000; BLOCK=128; FREQ=250.; AMP=10**(-30/20); FRAMES=288000
ON=12000; OFF=252000; CHANGE=108000; REGION=(144000,240000)
GAPS=(1111,2765,4983)

def wrap(x): return np.angle(np.exp(1j*x))
def db(x): return float(20*np.log10(max(float(abs(x)),1e-20)))
def cx(z): return [[float(x.real),float(x.imag)] for x in z]
def settings(f): return {**DEFAULTS,'Formant':f}

def make_source(kind,value):
 t=np.arange(FRAMES)/SR; base=np.sin(2*np.pi*FREQ*t)
 if kind=='history':
  early=np.sin(2*np.pi*value*t); blend=np.zeros(FRAMES)
  blend[CHANGE:CHANGE+4800]=np.linspace(0,1,4800); blend[CHANGE+4800:]=1
  signal=early*(1-blend)+base*blend
 else:
  signal=base.copy()
  if kind=='gap': signal[CHANGE:CHANGE+value]=0
 env=np.zeros(FRAMES);env[ON:OFF]=1;env[ON:ON+384]=np.linspace(0,1,384);env[OFF-384:OFF]=np.linspace(1,0,384)
 signal=signal*env*AMP
 return np.column_stack([signal,signal]).astype('float32')

def control_identities():
 seal=json.loads(SEAL.read_text()); controls={}
 for name in ('B088','S003','R067'):
  if name=='B088':
   entries=seal['comparators']
   if isinstance(entries,dict): item=entries[name]
   else:item=next(x for x in entries if x.get('candidate_id',x.get('id'))==name)
  else:item=next(x for x in seal['candidates'] if x['candidate_id']==name)
  path=item.get('binary',item.get('candidate'))
  assert path and sha256(path)==item['binary_sha256'],(name,path)
  assert all(sha256(p)==h for p,h in item['source_sha256'].items())
  controls[name]={'binary':path,'binary_sha256':item['binary_sha256'],'source_sha256':item['source_sha256']}
 return seal,controls

def prepare():
 if (OUT/'config.json').exists(): raise FileExistsError('Preserve existing declaration')
 seal,controls=control_identities(); expected=seal['reference_sha256']; current=bundle_hashes(REFERENCE)
 assert current==expected and len(current)==105
 with (REFERENCE/'Contents/Info.plist').open('rb') as f: info=plistlib.load(f)
 version=info.get('CFBundleVersion')
 assert version=='5.5.4.18982',version
 (OUT/'inputs').mkdir(exist_ok=False)
 inputs={}
 for name,kind,value in [('baseline','baseline',0)]+[(f'gap-{g}f','gap',g) for g in GAPS]+[(f'history-{f}','history',f) for f in (125,500)]:
  path=OUT/'inputs'/(name+'.wav'); wavfile.write(path,SR,make_source(kind,value))
  inputs[name]={'name':name,'kind':kind,'value':value,'input':str(path),'input_sha256':sha256(path)}
 cases=[]
 for name in inputs:
  for formant in (-3,3):
   names=('B088','S003','R067') if not name.startswith('history') or formant==3 else ('B088',)
   for control in names:cases.append({**inputs[name],'id':f'{name}-F{formant:+d}-{control}','formant':formant,'control':control,'repeat_of':None})
 assert len(cases)==32
 for name in ('baseline','gap-4983f'):
  for formant in (-3,3):
   prior=next(x for x in cases if x['name']==name and x['formant']==formant and x['control']=='B088')
   cases.append({**prior,'id':prior['id']+'-repeat','repeat_of':prior['id']})
 config={'status':'declared_before_new_licensed_I/O','created_utc':datetime.now(timezone.utc).isoformat(),'objective':'Discriminate retained gap-phase aliases and pitch conditioning; architecture constraints only, not exact vendor equations or sonic identity.','new_pair_limit':32,'explicit_repeat_limit':4,'cases':cases,'controls':controls,'sample_rate':SR,'block':BLOCK,'frames':FRAMES,'base_frequency_hz':FREQ,'peak_dbfs':-30,'onset_frame':ON,'offset_frame':OFF,'change_frame':CHANGE,'steady_region':list(REGION),'phase_floor_dbfs':-80,'phase_relative_floor_db':-60,'gap_frames':list(GAPS),'gap_sample_gcd':math.gcd(*GAPS),'old_grid_alias_hz':50,'new_grid_exact_alias_hz':48000,'history_crossfade_frames':4800,'ramps_frames':384,'policy':'Fresh process/instance per reference and native capture via existing run.capture_pair and candidate_host + DSP Lab. reset=False, complete raw output, no latency compensation, waveform alignment, gain/delay/phase/polarity fitting or normalization. No retries or overwrite; partial failure stays. All previous F100-F400 is development; no new F500 reserved material. Every processor uses explicit Pitch0/Drive0/Mix100/Linkoff/Transpose/Output0/bypassoff; only Formant±3 varies.','reference':str(REFERENCE),'reference_version':version,'reference_bundle_hashes':current,'seal_path':str(SEAL),'seal_sha256':sha256(SEAL),'script_sha256':sha256(__file__),'dsp_lab':toolchain(),
 'hypotheses':{'latent_clock':'For each reliable harmonic h, delta phase=(h-1)*2*pi*nu*gap, plus any measurable transient departure. H1 should remain near zero if a latent grain/window phase accounts for differences.','fixed_ratio_laws':'nu in {0,+/-f*r,+/-f/r,+/-f*(r-1),+/-f*(1-1/r)}, r=2^(F/12), f=250. Compare circular phase errors without fitting.','old_alias_predictions':'Use F400 principal H2 slopes -1.0507855904901122Hz(F-3),-1.112908000063384Hz(F+3), each plus50*kHz for integer k=-10..10, as frozen out-of-grid predictions. Report every alias, not a unique exact law.','gap_increment_laws':'Also compare pairwise nonzero-gap phase increments to suppress any gap-entry constant; fixed frequency laws remain unfitted.','pitch_conditioning':'125/500Hz conditioning precedes exactly identical250Hz suffix. Persistent phase of reference vs controls motivates frequency-history state, while convergence supports reacquisition.','descriptive_frequency':'Grid-search phase-contrast residual over -500..500Hz at0.001Hz spacing, no intercept, and label as descriptive phase-parameter analysis. Retain all local minima and boundaries. This is not audio fitting.','repeat':'Four explicit exact repeats, baseline and4983framegap F±3B088. Require byte equality but preserve failures.'},
 'limitations':['Finite integer-sample gap grid aliases modulo48kHz; continuous clock identification remains model dependent.','Non-whole-cycle gap ends have different source boundary discontinuities; tracker/transition effects can mimic phase integration.','Harmonic mixtures need not obey a single-clock law; weak harmonics are recorded without phase claims.','Baseline reference instances duplicated across control pairs are technical repetitions and not independent material.','Pitch-conditioning uses the same F400 development recipe to compare exact frozen native controls; no independent novelty or qualification claim.']}
 write_json(OUT/'config.json',config);write_json(DEST/'agent001-policy.json',config)
 print(json.dumps({'new_pairs':32,'explicit_repeats':4,'reference_files':len(current),'version':version,'gap_ms':[g/SR*1000 for g in GAPS],'controls':{k:v['binary_sha256'] for k,v in controls.items()}},indent=2))

def validate(c,config):
 case=OUT/c['id'];inp=Path(c['input']);controls=settings(c['formant']);candidate=config['controls'][c['control']]
 assert sha256(inp)==c['input_sha256']
 rm=validate_capture_archive(case/'reference/manifest.json',inp,case/'reference/output.wav',plugin_path=REFERENCE,expected={'sample_rate':SR,'block_size':BLOCK,'normalization':'none','host_latency_compensation':False,'reset':'fresh instance, reset=False','settings':reference_controls(controls)},readback=reference_controls(controls),numeric_atol=.05)
 assert rm['plugin_sha256']==config['reference_bundle_hashes']
 cm=json.loads((case/'candidate-manifest.json').read_text())
 assert cm['plugin_sha256']==candidate['binary_sha256'] and cm['input_sha256']==sha256(inp) and cm['output_sha256']==sha256(case/'candidate.wav')
 assert cm['settings']==controls and all(abs(cm['readback'][k]['units']-v)<1e-4 for k,v in controls.items())
 return rm,cm

def capture():
 config=json.loads((OUT/'config.json').read_text());assert sha256(__file__)==config['script_sha256']
 control_identities();assert bundle_hashes(REFERENCE)==config['reference_bundle_hashes']
 for c in config['cases']:
  case=OUT/c['id']
  if case.exists(): raise FileExistsError('Preserve existing/partial capture; no automatic retry '+str(case))
  print('CAPTURE',c['id'],flush=True)
  try:
   inp=Path(c['input']);audio=read_float32_stereo(inp,SR)
   capture_pair(OUT,c['id'],inp,audio,SR,BLOCK,settings(c['formant']),REFERENCE,Path(config['controls'][c['control']]['binary']))
   validate(c,config)
  except Exception as e:
   write_json(OUT/'capture-failure.json',{'status':'failed_no_retry','case':c,'error':str(e),'complete_before_failure':[x['id'] for x in config['cases'] if (OUT/x['id']/'reference/manifest.json').exists()]})
   raise
 assert bundle_hashes(REFERENCE)==config['reference_bundle_hashes'];control_identities()
 write_json(OUT/'capture-complete.json',{'status':'complete_once','pairs':36,'new_pairs':32,'explicit_repeats':4,'config_sha256':sha256(OUT/'config.json')})
 print('COMPLETE 32 new pairs +4 explicit repeats',flush=True)

if __name__=='__main__':
 if '--prepare' in sys.argv: prepare()
 else: capture()
