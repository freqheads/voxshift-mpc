"""VoxShift policy composition for complete synthetic SDK cross preflights.

Existing shared DSP Lab residual/STFT/harmonic mechanisms and unchanged010/024
plugin acceptance functions are imported by exact hash. No transport, metric,
threshold, estimator or fit is implemented here. Whole full outputs, every
channel/window, startup/warmup/tails and full raw observer records are retained.
"""
from pathlib import Path
import hashlib,importlib.util,json,math,re,sys
import numpy as np
from dsp_lab.provenance import sha256,write_json
_spec=None;_E=None;_S=None
def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def verify_sources(path):
 global _spec,_E,_S
 _spec=json.loads(Path(path).read_text())
 for row in _spec['quality_sources']:
  if sha256(row['path'])!=row['sha256']:raise ValueError('Frozen quality source changed: '+row['path'])
 paths={Path(x['path']).name:x['path']for x in _spec['quality_sources']}
 _E=module(paths['evaluate.py'],'worker082_existing010');_S=module(paths['run.py'],'worker082_existing024')
 shared=next(x for x in _spec['quality_sources']if x['path']=='/private/tmp/dsp-lab-throughput-100/src/dsp_lab/quality.py')
 generic=module(shared['path'],'worker082_shared_quality')
 if shared['sha256']!=_E.METRIC_SHA:raise ValueError('Shared residual API differs from frozen010 mechanism')
 _E.windowed_residual_metrics=generic.windowed_residual_metrics
 return True
def calibrate(destination):
 destination=Path(destination);destination.mkdir(parents=True,exist_ok=False)
 _E.OWN=destination/'scalar';_E.OWN.mkdir();_S.OWN=destination/'spectral';_S.OWN.mkdir()
 a=_E.calibrate();b=_S.calibration()
 result=dict(pass_all=bool(a['pass']and b['pass']),scalar=dict(path=str(_E.OWN/'calibration.json'),sha256=sha256(_E.OWN/'calibration.json'),controls=len(a['controls'])),spectral=dict(path=str(_S.OWN/'calibration.json'),sha256=sha256(_S.OWN/'calibration.json'),controls=len(b['controls'])),scope='Existing010 scalar and024 broad-band calibration only; no independentpitch/formant/finebin/stereo oracle claim')
 write_json(destination/'summary.json',result)
 if not result['pass_all']:raise ValueError('Existing metric calibration failed before any candidate outputs')
 return result
def planar(path):
 a=np.fromfile(path,'<f4')
 if len(a)==0 or len(a)%2:raise ValueError('Incomplete generated planarfloat32 payload')
 return a.reshape(2,-1).T.copy()
def harmonic(case,source_frames,frames):
 name=case['case'];hz=None;pitch=7
 match=re.fullmatch(r'v079-grid-(65|110|220|800)-p(m12|z0|p12)-f(m12|z0|p12)',name)
 if match:hz=float(match[1]);pitch={'m12':-12,'z0':0,'p12':12}[match[2]]
 elif name in('harmonic65','harmonic110','harmonic220','harmonic800'):hz=float(name[8:])
 elif name.startswith('v079-stereo-'):hz=220.;pitch=12
 elif name in('v079-dry','v079-bypass'):hz=110.;pitch=0
 else:return dict(applicable=False,reason='Prospectively nonstationary/mode/control/drive/quiet source; every full scalar and complete broad-band support still scored')
 f=hz*2**(pitch/12);rate=case['rate'];regions=[]
 for start in range(0,frames,source_frames):
  a=start+round(.12*rate);b=min(start+round(.58*rate),frames)
  if b>a:regions.append(dict(name='template-'+str(start//source_frames)+'-steady',start_frame=a,stop_frame=b))
 return dict(applicable=True,frequency_hz=f,max_harmonics=min(32,int((rate/2-1)/f)),regions=regions,grid='Declared native sourceHz times nominal acceptedPitch; differential designated-grid preservation, not independentF0/sourcegrid rejection')
def prepare_reference(audio,case,path):
 source=planar(audio['input']);reference=planar(audio['output'])
 expected=(case['warmup']+case['iterations'])*case['block']
 if len(reference)!=expected:raise ValueError('Reference complete framecount differs')
 repeated=np.tile(source,(math.ceil(expected/len(source)),1))[:expected]
 context=dict(schema='worker082-pre-candidate-full-reference-context-v1',case=case,input_sha256=sha256(audio['input']),reference_sha256=sha256(audio['output']),reference_frames=expected,source_template_frames=len(source),before_candidate_output_access=True,numeric=_E.context(repeated,reference,case['rate']),spectral=_S.reference_context(repeated,reference,case['rate'],None,harmonic(case,len(source),expected)))
 write_json(path,context);return dict(path=str(path),sha256=sha256(path))
def observer_and_controls(reference,candidate):
 failures=[];changed=[]
 for key in('audio_parameters_normalized','reported_latency_samples','host_notifications'):
  if reference[key]!=candidate[key]:failures.append(dict(gate='cross_exact_'+key))
 if reference['files']['input']!=candidate['files']['input']:failures.append(dict(gate='cross_exact_complete_input'))
 r,c=reference['observer'],candidate['observer']
 if r['settings']!=c['settings']:failures.append(dict(gate='cross_exact_settings'))
 for key in r['observation']:
  a,b=r['observation'][key],c['observation'].get(key)
  if a!=b:changed.append(dict(field=key,reference=a,candidate=b))
  if isinstance(a,(int,bool))and(a!=b or type(a)is not type(b)):failures.append(dict(gate='cross_exact_integer_boolean_observer',field=key,reference=a,candidate=b))
  if key=='sourceHz'and a!=b:failures.append(dict(gate='cross_exact_tracker_sourceHz',reference=a,candidate=b))
 rw,cw=reference['workload079'],candidate['workload079']
 if rw['schema']!=cw['schema']or rw['state_before_prepare_hex']!=cw['state_before_prepare_hex']:failures.append(dict(gate='cross_exact_initial_state_schema'))
 rt,ct=rw['control_trace'],cw['control_trace'];telemetry=[]
 if len(rt)!=len(ct):failures.append(dict(gate='cross_control_trace_count'))
 for index,(a,b)in enumerate(zip(rt,ct)):
  for key in a:
   if key!='all13_accepted_float_bits'and a[key]!=b.get(key):failures.append(dict(gate='cross_exact_control_event',index=index,field=key))
  aa,bb=a['all13_accepted_float_bits'],b['all13_accepted_float_bits']
  for parameter in list(range(8))+[10]:
   if aa[parameter]!=bb[parameter]:failures.append(dict(gate='cross_exact_editable_control_bits',index=index,parameter=parameter,reference=aa[parameter],candidate=bb[parameter]))
  telemetry.append(dict(index=index,reference=[aa[i]for i in(8,9,11,12)],candidate=[bb[i]for i in(8,9,11,12)]))
 return dict(pass_all=not failures,failures=failures,changed_observation_fields=changed,parsed_observers_exact=r==c,serialized_observers_exact=reference['observer_serialized']==candidate['observer_serialized'],terminal_state_bytes_exact=rw['state_after_process_hex']==cw['state_after_process_hex'],all13_telemetry_bits=telemetry,terminal_state_policy='Complete raw states and all13 telemetry preserved; cross requires initialstate and all editable acceptedcontrols exact. Terminal state includes outputmeters, which depend on the bounded numerical output; full terminalstate exactness remains mandatory OWN. Stateformat/extra implementation is unchanged frozenwrapper source, separately tested native/stateworkers.',preset_counter_scope='Terminal preset counters describe finalresetepoch only;095 freshprefixes remain separate admissiongate')
def evaluate(reference_audio,candidate_audio,case,binding,reference_record,candidate_record,destination):
 if sha256(binding['path'])!=binding['sha256']:raise ValueError('Pre-candidate referencecontext changed')
 context=json.loads(Path(binding['path']).read_text())
 if sha256(reference_audio['input'])!=context['input_sha256']or sha256(reference_audio['output'])!=context['reference_sha256']:raise ValueError('Frozen reference/input changed')
 if sha256(candidate_audio['input'])!=context['input_sha256']:raise ValueError('Candidate saw different complete synthetic input')
 r,c=planar(reference_audio['output']),planar(candidate_audio['output'])
 policy=json.loads(next(Path(x['path']).read_text()for x in _spec['quality_sources']if Path(x['path']).name=='policy-v1.json'))
 numeric=_E.numeric_report(r,c,context['numeric'],case['rate'],policy)
 spectral=_S.apply_gate(c,case['rate'],context['spectral'])
 structural=observer_and_controls(reference_record,candidate_record)
 exact_required=case['case']in('v079-dry','v079-bypass')
 exact=bool(np.array_equal(r,c))
 result=dict(schema='worker082-actual-execution-cross-quality-v1',case=case,reference_context=binding,full_reference_record_sha256=hashlib.sha256(json.dumps(reference_record,sort_keys=True).encode()).hexdigest(),full_candidate_record_sha256=hashlib.sha256(json.dumps(candidate_record,sort_keys=True).encode()).hexdigest(),input_sha256=context['input_sha256'],reference_output_sha256=sha256(reference_audio['output']),candidate_output_sha256=sha256(candidate_audio['output']),policy_sha256=next(x['sha256']for x in _spec['quality_sources']if Path(x['path']).name=='policy-v1.json'),numeric=numeric,spectral=spectral,observer_controls=structural,exact_static_dry_bypass_required=exact_required,exact_full_output=exact,pass_all=bool(numeric['pass']and spectral['pass']and structural['pass_all']and(not exact_required or exact)),limits=['Differential scalar/local broad-band/designatedharmonic preservation only; independentpitch/formant/stereo/response/listening/physical admission separate.','All raw parsedANDserialized observers retained; no projection used for OWN; cross editablecontrols exact and telemetry explicitly retained.','Independentnote stress remains outside commonvoice soundcontract; required CPUcase still receives numerical preservation gates.'])
 result['pass']=result['pass_all'];write_json(destination,result)
 return dict(path=str(destination),sha256=sha256(destination),pass_all=result['pass_all'],**{'pass':result['pass_all']},scalar_pass=numeric['pass'],spectral_pass=spectral['pass'],observer_controls_pass=structural['pass_all'],exact_static_dry_bypass_pass=not exact_required or exact,actual_full_frames=len(c),complete_raw_cross_records_retained=True)
