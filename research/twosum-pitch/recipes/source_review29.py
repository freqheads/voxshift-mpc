"""Stdlib-only source/AST/hash audit. Never imports qualification/DSP recipes."""
from pathlib import Path
import ast,collections,copy,hashlib,json

OUT=Path(__file__).resolve().parent
FOUND=Path('/private/tmp/voxshift-finite-render28/studies/finite-only')
ENV=Path('/private/tmp/voxshift-twosum29-published-env/lib/python3.13/site-packages')

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def ident(path):return {'path':str(Path(path).resolve()),'sha256':sha(path)}
def load(path):return json.loads(Path(path).read_text())
def match(row):assert ident(row['path'])=={k:row[k] for k in ('path','sha256')},row['path']
def tree(path):return ast.parse(Path(path).read_text(),filename=str(path))
def node(path,name):return next(n for n in tree(path).body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==name)
def dump(value):return ast.dump(value,include_attributes=False)
def numbers(value):return [n.value for n in ast.walk(value) if isinstance(n,ast.Constant) and isinstance(n.value,(float,int)) and not isinstance(n.value,bool)]

LABELS={
 'voxshift-render-fft28-full-priority-callback-result-v1':'voxshift-twosum29-full-priority-callback-result-v1',
 'candidate_render_plan':'candidate_backend',
 'All20 unfitted numerical/spectral/quietHF/harmonic or pin17-to-pin28bridge gate failed before timing':'All20 unfitted numerical/spectral/quietHF/harmonic or pin17-to-pin29bridge gate failed before timing',
 'compare_render_fft28.py':'compare_twosum29.py',
 'original20-inputs-controls28.json':'original20-inputs-controls29.json',
 'pin17_pin28_exact_pass':'pin17_pin29_exact_pass',
 'voxshift-render-fft28-admission-v1':'voxshift-twosum29-admission-v1',
 'voxshift-render-fft28-process-exit-v1':'voxshift-twosum29-process-exit-v1',
 '28.json':'29.json',
 '28.log':'29.log',
 'Thin VoxShift dev28 numerical policy adapter; no historical cohort/policy imports.\n\nOnly named function definitions from retained plugin policy SOURCE are loaded.\nTheir imports, top-level statements, historical paths, fixtures and entry points\nnever execute. DSP Lab supplies all residual, STFT-band and harmonic metrics.\n':'Thin VoxShift dev29 numerical policy adapter; no historical cohort/policy imports.\n\nOnly named function definitions from retained plugin policy SOURCE are loaded.\nTheir imports, top-level statements, historical paths, fixtures and entry points\nnever execute. DSP Lab supplies all residual, STFT-band and harmonic metrics.\n',
 'voxshift-alternative-pin17-pin28-reference-bridge-v1':'voxshift-alternative-pin17-pin29-reference-bridge-v1',
}
class Labels(ast.NodeTransformer):
 def visit_Constant(self,value):
  if isinstance(value.value,str):value.value=LABELS.get(value.value,value.value)
  return value
 def visit_ImportFrom(self,value):
  if value.module=='compare_render_fft28':value.module='compare_twosum29'
  return value

def normalized(value):return dump(Labels().visit(copy.deepcopy(value)))
def equivalent(old,new,name):
 a=node(old,name);b=node(new,name)
 assert normalized(a)==dump(b),(str(new),name,'AST drift beyond explicit labels')
 return {'name':name,'old_AST_sha256':hashlib.sha256(dump(a).encode()).hexdigest(),'new_AST_sha256':hashlib.sha256(dump(b).encode()).hexdigest(),'equal_after_explicit_labels':True,'numeric_literals_exact':numbers(a)==numbers(b)}

def main():
 binding=load(OUT/'source-binding29.json');proof={'schema':'voxshift-twosum29-static-source-review-v1','scope':'Source/AST/file/JSON identity only. No qualification module import, plan/input generation, build, library load, capture or device execution.','passed':False,'checks':{}}
 for path in sorted(OUT.rglob('*.py')):tree(path)
 proof['checks']['all_python_AST_parse']=True
 for role,path in binding['source_roots'].items():
  actual={p.name:sha(p) for p in sorted(Path(path).iterdir()) if p.is_file()}
  assert actual==binding['source_files'][role] and len(actual)==14
 proposal=load(binding['bound_inputs']['final_source_proposal']['path'])
 assert proposal['source_base_commit']=='db261ca10d7c7db6efe448fb203400171a056f49'
 assert proposal['source_files']['candidate']==binding['source_files']['candidate']
 changed=sorted(k for k,v in proposal['source_files']['baseline'].items() if binding['source_files']['candidate'][k]!=v)
 assert changed==['VoxShiftRenderer.h','VoxShiftRuntimePolicy.h']
 assert binding['source_files']['candidate']['VoxShiftRuntimePolicy.h']=='c0e8726ea41e154b5ed1af83ecef7b51ab0895746be41f34a387e8d4afac738f'
 assert binding['source_files']['candidate']['VoxShiftRenderer.h']=='3f10a782c0d01f7a95fe3f3982601e72a858d7f3192b5fb9ad2672400597306a'
 proof['checks']['current14_and_two_header_guardfix01']=changed
 headers={p.name:sha(p) for p in sorted((ENV/'dsp_lab/include/dsp_lab').glob('*.hpp'))}
 assert headers==binding['shared_headers'] and len(headers)==59
 metadata=load(ENV/'freqheads_dsp_lab-1.2.0.dev29.dist-info/direct_url.json')
 assert metadata['vcs_info']['commit_id']==binding['shared_pin']=='a565afbbbfeeaeebe193451c12f1a19dc6deb69a' and not metadata.get('dir_info',{}).get('editable')
 assert headers['runtime_pitch_neumaier.hpp']=='2441ee734764c91404fcaf3100ee61dd1a41e434864dd92a015908914ded48b8'
 proof['checks']['published29_noneditable_59_headers']=True
 for row in binding['bound_inputs'].values():match(row)
 for row in binding['fixtures'].values():match(row)
 match(binding['owner_receipts'])
 selected=load(OUT/'composition-definitions29-full.json');old=load(binding['bound_inputs']['full26_definitions']['path'])['compositions']['full']['definitions']
 assert selected==dict(old,VOXSHIFT_RESEARCH_PITCH_BACKEND=4)==binding['compositions']['full']['definitions'] and len(selected)==27
 assert selected['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP']==1 and old['VOXSHIFT_RESEARCH_PITCH_BACKEND']==2
 assert not {'VOXSHIFT_RESEARCH_FINITE_RENDER_FFT','VOXSHIFT_RESEARCH_RENDER_FFT_BANK'}&set(selected)
 assert binding['reference_definitions']==['VOXSHIFT_STUDIO_RENDERER=0','VOXSHIFT_GUIDED_STEREO_RENDERER=0','VOXSHIFT_RUNTIME_PROFILE=3','VOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1','VOXSHIFT_RESEARCH_CACHED_READ_SESSION=1']
 proof['checks']['full26_only_backend2_to4_COMMON5_reference']=True
 parent=load(binding['bound_inputs']['parent20']['path']);inputs=load(OUT/'original20-inputs-controls29.json')
 assert inputs['cases']==parent['cases'] and len(inputs['cases'])==20
 assert inputs['cases']==load(FOUND/'original20-inputs-controls28.json')['cases']
 proof['checks']['original20_input_and_control_metadata_exact']=True
 for path,row in binding['quality_source_bindings'].items():
  assert sha(path)==row['sha256']
  if 'functions' in row:
   text=Path(path).read_text();found={n.name:n for n in tree(path).body if isinstance(n,ast.FunctionDef)}
   for name,digest in row['functions'].items():assert hashlib.sha256(ast.get_source_segment(text,found[name]).encode()).hexdigest()==digest
 proof['checks']['public010_024_named_quality_functions_and_safe_policy_exact']=True
 oldc=FOUND/'compare_render_fft28.py';newc=OUT/'compare_twosum29.py'
 proof['execution_AST']=[equivalent(oldc,newc,name) for name in ('quality_module','ident','source','cases','timing_case_order','observe_pitch','pitch_check','describe','run')]
 olda=FOUND/'admit_render_fft28.py';newa=OUT/'admit_twosum29.py'
 proof['admission_AST']=[equivalent(olda,newa,name) for name in ('process','callbacks','result_admission')]
 assert normalized(tree(FOUND/'alternative_quality28.py'))==dump(tree(OUT/'alternative_quality29.py'))
 proof['checks']['whole_quality_adapter_AST_exact_after_explicit_labels']=True
 for path in (oldc,newc,olda,newa):
  assignment=next(n for n in tree(path).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Tuple) and [v.id for v in t.elts]==['RATE','BLOCK','WARMUP','ITERATIONS','PAIRS'] for t in n.targets))
  assert ast.literal_eval(assignment.value)==(44100,128,242,2048,6)
 assert collections.Counter(numbers(tree(oldc)))==collections.Counter(numbers(tree(newc)))
 proof['checks']['all_compare_numeric_literals_exact_and_constants_44100_128_242_2048_6']=True
 run=node(newc,'run');execute=next(n for n in ast.walk(run) if isinstance(n,ast.FunctionDef) and n.name=='execute')
 oldexecute=next(n for n in ast.walk(node(oldc,'run')) if isinstance(n,ast.FunctionDef) and n.name=='execute')
 assert dump(execute)==dump(oldexecute)
 stops=[n for n in ast.walk(run) if isinstance(n,ast.DictComp) and isinstance(n.key,ast.Name) and n.key.id=='cohort']
 assert len(stops)==1 and '.0024' in ast.unparse(stops[0]) and 'mean' not in ast.unparse(stops[0])
 proof['checks']['nested_execute_exact_full60_pitch12_quality20_OWN_six_pairs_and_original_stop']=True
 for name in ('engine29.cpp','realtime_lifecycle_probe.cpp','rolling110_gate_probe.cpp'):
  expected={'engine29.cpp':'cc800d58d80b6480aea5385d6041c69840edf04dc43ba4bd4878c270b7510e28','realtime_lifecycle_probe.cpp':'a7db20ca849779aec7f927cb1048828889a2042d21b14a334e468971380756ac','rolling110_gate_probe.cpp':'f72a97e82b4d4243c6e123553142e29e50b4ca32b90dcca61da76e1deadd194d'}
  assert sha(OUT/'fixtures'/name)==expected[name]
 assert sha(OUT/'alternative_telemetry_probe.cpp')==sha(FOUND/'alternative_telemetry_probe.cpp')=='1e812c80cc56c9891d12c355d6b0d3121f84693f5f57297a5cdd696aad133f21'
 proof['checks']['routing_lifecycle_actual_member_and_telemetry_sources_exact']=True
 refs=load(binding['owner_receipts']['path'])
 for row in refs.values():match(row)
 closure=load(refs['consumer_correctness_closure']['path']);studio=load(refs['Studio29_guardfix01']['path'])
 assert closure['source14_postcheck']['hashes']==studio['source14']==binding['source_files']['candidate']
 assert closure['package29']==studio['toolchain']==binding['dsp_lab']
 for row in closure['processes'].values():
  match(row['process']);match(row['log']);actual=load(row['process']['path']);assert row['returncode']==actual['returncode']==0
  if 'result' in row:match(row['result']);assert load(row['result']['path'])['passed'] is True
 assert closure['status']=='passed_declared_final_guardfix01_correctness_cohort' and studio['status']=='passed-final-guardfix01-local-Studio-scopes'
 proof['checks']['completed_owner_receipts_exact_not_rerun']=refs
 forbidden=('/workers/070/','/workers/094/','/workers/060/')
 for path in OUT.rglob('*'):
  if path.is_file() and path.suffix in ('.py','.json','.md','.cpp') and 'source-preparation-history' not in path.parts and path.name!='source_review29.py':assert not any(v in path.read_text() for v in forbidden),str(path)
 for path in sorted((OUT/'source-preparation-history').glob('*.py')):
  assert isinstance(tree(path).body[1],ast.Raise),'Historical generator must fail before any imports/reads/writes'
 proof['checks']['no_forbidden_payload_references_and_preparers_blocked']=True
 proof['passed']=True;proof['audited_files']={str(p.relative_to(OUT)):sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.suffix in ('.py','.json','.cpp') and p.name not in ('source-review29.json','preparation-manifest29.json')}
 output=OUT/'source-review29.json';output.write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps({'passed':True,'output':str(output),'sha256':sha(output),'checks':len(proof['checks'])},indent=2))

if __name__=='__main__':main()
