"""Blocked drafting history. Do not execute; final recipes have reviewed manual corrections."""
raise SystemExit("Historical source generator is blocked; use frozen reviewed qualification recipes.")
"""Source-only qualification preparation; imports no campaign or DSP package."""
from pathlib import Path
import ast,hashlib,json,shutil
OUT=Path('/private/tmp/voxshift-twosum29-qualification')
ROOT=Path('/private/tmp/voxshift-rolling-twosum29')
FOUND=Path('/private/tmp/voxshift-finite-render28/studies/finite-only')
OWNER=Path('/private/tmp/voxshift-twosum29-consumer-validation')
PIN='a565afbbbfeeaeebe193451c12f1a19dc6deb69a'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ident(p):return {'path':str(p),'sha256':sha(p)}
def put(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def files(p):return {q.name:sha(q) for q in sorted(p.iterdir()) if q.is_file()}
proposal=Path('/private/tmp/voxshift-twosum29-source/source-proposal.json');p=json.loads(proposal.read_text())
source_roots={'reference':Path('/private/tmp/voxshift-pitch-band-cpu/projects/reference/src'),'candidate':ROOT/'plugins/VoxShift/src'}
source_files={role:files(path) for role,path in source_roots.items()}
assert source_files['candidate']==p['source_files']['candidate']==files(Path('/private/tmp/voxshift-twosum29-source/candidate'))
assert all(len(value)==14 for value in source_files.values())
assert source_files['candidate']['VoxShiftRenderer.h']=='3f10a782c0d01f7a95fe3f3982601e72a858d7f3192b5fb9ad2672400597306a'
include=Path('/private/tmp/voxshift-twosum29-published-env/lib/python3.13/site-packages/dsp_lab/include/dsp_lab');headers={q.name:sha(q) for q in sorted(include.glob('*.hpp'))};assert len(headers)==59
full26=Path('/private/tmp/voxshift-rolling-startup/evidence/cache-span-runs/bindings/source-binding26.json');prior=json.loads(full26.read_text())['compositions']['full']['definitions'];selected=dict(prior,VOXSHIFT_RESEARCH_PITCH_BACKEND=4)
assert len(selected)==27 and selected['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP']==1
assert not {'VOXSHIFT_RESEARCH_FINITE_RENDER_FFT','VOXSHIFT_RESEARCH_RENDER_FFT_BANK'}&set(selected)
put(OUT/'composition-definitions29-full.json',selected)
common=['VOXSHIFT_STUDIO_RENDERER=0','VOXSHIFT_GUIDED_STEREO_RENDERER=0','VOXSHIFT_RUNTIME_PROFILE=3','VOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1','VOXSHIFT_RESEARCH_CACHED_READ_SESSION=1']
basebinding=json.loads((FOUND/'source-binding28.json').read_text())
closure=OWNER/'closure-guardfix01.json';c=json.loads(closure.read_text());assert c['source14_postcheck']['hashes']==source_files['candidate']
fixture=OUT/'fixtures';fixture.mkdir(exist_ok=True)
for name,path in [('rolling110_gate_probe.cpp',ROOT/'tests/rolling110_gate_probe.cpp'),('realtime_lifecycle_probe.cpp',OWNER/'fixtures/realtime_lifecycle_probe.cpp'),('engine29.cpp',OWNER/'fixtures/engine29.cpp')]:shutil.copyfile(path,fixture/name)
assert sha(fixture/'engine29.cpp')=='cc800d58d80b6480aea5385d6041c69840edf04dc43ba4bd4878c270b7510e28'
backend={'identity':'deferred8 separate-storage SoA TwoSum rolling pitch trial','consumer_selector':4,'requested_backend':4,'ARM_compiled_backend':2,'non_ARM_compiled_backend':0,'lag_storage':1,'lag_update':1,'startup_update':1,'maximum_pending_samples':7,
 'shared_type':'dsp_lab::runtime::NeumaierRollingYin<neon4SoATwoSum,deferred8,deferred8>','render_path':'Original ordinary PreparedRadix2FFT/PairedRealFFT; neither rejected28 render opt-in is present.',
 'scope':'Actual selected member type proven by existing test friend and suspended receipts; no per-lag dynamic SIMD counter or universal layout claim.'}
studio=Path('/private/tmp/voxshift-vst-link-ci-audit/corrected29-guardfix01/receipt.json')
refs={'consumer_correctness_closure':ident(closure),'Studio29_guardfix01':ident(studio) if studio.is_file() else {'path':str(studio),'sha256':'PENDING_FINAL_STUDIO29_RECEIPT'}}
put(OUT/'completed-owner-receipts29.json',refs)
binding={'schema':'voxshift-twosum29-qualification-source-binding-v1','status':'source_only_unbuilt_no_qualification_execution','shared_pin':PIN,'dsp_lab':{'package':'freqheads-dsp-lab','version':'1.2.0.dev29','source_commit':PIN},'shared_headers':headers,'source_roots':{role:str(path) for role,path in source_roots.items()},'source_files':source_files,'reference_definitions':common,'candidate_backend':backend,'compositions':{'full':{'definitions':selected}},'quality_source_bindings':basebinding['quality_source_bindings'],
 'fixtures':{q.name:ident(q) for q in fixture.iterdir() if q.is_file()},'bound_inputs':{'original17_build':ident(Path('/private/tmp/voxshift-pitch-band-cpu/build.json')),'parent20':ident(Path('/private/tmp/voxshift-pitch-band-cpu/device-plan.json')),'full26_definitions':ident(full26),'final_source_proposal':ident(proposal),'published_install':ident(Path('/private/tmp/voxshift-twosum29-source/published-install-binding29.json')),'plugin_json':ident(ROOT/'plugins/VoxShift/plugin.json'),'framework':ident(ROOT/'framework/mpc_plugin.h'),'host_source':ident(Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/scripts/host-sim/host_sim.cpp'))},
 'owner_receipts':ident(OUT/'completed-owner-receipts29.json'),'changed_consumer14_headers':['VoxShiftRuntimePolicy.h','VoxShiftRenderer.h'],'original_one_header_proposal_and_failed_guard_preserved_by_owner':True}
put(OUT/'source-binding29.json',binding)
shutil.copyfile(FOUND/'alternative_telemetry_probe.cpp',OUT/'alternative_telemetry_probe.cpp')
tel=json.loads((FOUND/'telemetry-probe-source28.json').read_text());tel['schema']='voxshift-twosum29-telemetry-source-v1';tel['status']='source_only_uncompiled_unexecuted';tel['derived']=ident(OUT/'alternative_telemetry_probe.cpp');tel['target_shared_pin']=PIN;tel['prior_source_receipt']=ident(FOUND/'telemetry-probe-source28.json');tel.pop('probe28_outputs',None);tel['probe29_outputs']={target:str(OUT/('probe29-'+target)) for target in ('native','arm64')};put(OUT/'telemetry-probe-source29.json',tel)
quality=(FOUND/'alternative_quality28.py').read_text().replace('dev28','dev29').replace('pin28','pin29');(OUT/'alternative_quality29.py').write_text(quality)
proto=json.loads((Path('/private/tmp/voxshift-finite-render28')/'original20-inputs-controls28.json').read_text());proto['schema']='voxshift-twosum29-frozen-original20-v1';put(OUT/'original20-inputs-controls29.json',proto)
# The existing SDK builder is retained, with explicit candidate/source identity.
build=(FOUND/'build_render_fft28.py').read_text().replace('study28_policy','twosum29_policy').replace('/private/tmp/voxshift-rolling-startup',str(ROOT)).replace('28','29').replace('candidate_render_plan','candidate_backend')
build=build.replace('original17 COMMON5 reference and exact29 candidate','original17 COMMON5 reference and exact27 selector4 candidate').replace("'voxshift-render-fft29-gated-build-v1'","'voxshift-twosum29-gated-build-v1'").replace("'prior-full26-backend2-startup1-with-'+STUDY","'prior-full26-selector4-deferred8-startup1'")
build=build.replace('Original17-source COMMON5 fresh shared29 reference versus frozen current14 prior-full26/backend2/startup1/all27 plus one render-plan opt-in; exact29 definitions.','Original17-source COMMON5 fresh shared29 reference versus frozen guardfix01 current14 full26-selector4/startup1 candidate; exact27 definitions and ordinary Prepared/Paired render path.')
(OUT/'build_twosum29.py').write_text(build)
probe=(FOUND/'build_telemetry_probe28.py').read_text().replace('study28_policy','twosum29_policy').replace('6fd999b8fa89183fc27d8815918e4b2e60a3b5ca',PIN).replace('28','29');(OUT/'build_telemetry_probe29.py').write_text(probe)
# Callback execution bodies remain untouched; only planning/provenance labels change.
text=(FOUND/'compare_render_fft28.py').read_text().replace('study28_policy','twosum29_policy').replace('6fd999b8fa89183fc27d8815918e4b2e60a3b5ca',PIN).replace('28','29').replace('candidate_render_plan','candidate_backend')
text=text.replace('Separate dev29 adaptive render-plan priority screen','Separate rolling deferred8 SoA TwoSum29 priority screen').replace("'voxshift-render-fft29-gated-build-v1'","'voxshift-twosum29-gated-build-v1'").replace("'voxshift-render-fft29-full-priority-callback-plan-v1'","'voxshift-twosum29-full-priority-callback-plan-v1'").replace("'voxshift-render-fft29-full-priority-callback-result-v1'","'voxshift-twosum29-full-priority-callback-result-v1'")
text=text.replace("'prior-full26-backend2-startup1-with-'+STUDY","'prior-full26-selector4-deferred8-startup1'")
text=text.replace("policy_path=OWN.parent/'render-fft-trial-policy29.json'","policy_path=OWN.parent/'source-binding29.json'")
text=text.replace("backend!=binding['candidate_backend'] or backend['policy_source']!=ident(policy_path)","backend!=binding['candidate_backend']")
text=text.replace("value['candidate_backend']['policy_source']!=ident(policy_path) or value['candidate_backend']!=json.loads(Path(value['build_receipt']['path']).read_text())['candidate_backend']","value['candidate_backend']!=json.loads(Path(value['build_receipt']['path']).read_text())['candidate_backend']")
text=text.replace("'voxshift-render-fft29-routing-usage-functional-v1'","'voxshift-twosum29-routing-functional-v1'")
text=text.replace('Separate study29 exact29 composition required','Shared29 selector4/startup1 exact27 composition required').replace('Separate adaptive render-plan candidate/new plan','Separate deferred8 SoA TwoSum candidate/new plan').replace('Callback fixture has no suspended per-plan counters; the separate functional witness binds actual shared usage/fallback/allocation evidence.','Callback fixture has no per-lag SIMD counter; separate actual-member/type/layout/allocation witnesses remain explicit.')
(OUT/'compare_twosum29.py').write_text(text)
for q in OUT.glob('*.py'):ast.parse(q.read_text(),filename=str(q))
print(json.dumps({'prepared_source_only':True,'candidate_definition_count':27,'source14_changed_headers':binding['changed_consumer14_headers'],'shared_header_count':59,'Studio_receipt_final':studio.is_file()}))
