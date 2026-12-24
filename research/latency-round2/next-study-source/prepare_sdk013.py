"""VoxShift-only source/selector binding over the existing SDK study adapter.

This prepares a new prospective diagnostic-only study. It neither authorizes
nor starts timing, and copies no historical private policy/cohort payloads.
"""
from pathlib import Path
import argparse,json,shutil
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json,toolchain
p=argparse.ArgumentParser();p.add_argument('--pin',required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--quality',type=Path,required=True);args=p.parse_args()
ROOT=Path('/private/tmp/voxshift-latency-round2');OUT=Path('/private/tmp/voxshift-latency2/root/sdk-source013');OLD=Path('/private/tmp/voxshift-latency2/root/sdk-build012/freeze')
assert toolchain()['source_commit']==args.pin and not toolchain().get('editable_install')
assert args.quality.is_file();quality=json.loads(args.quality.read_text())
assert quality['completed'] and quality['pass'] and quality['cohort']['complete']
assert quality['cohort']['case_triplets']==250 and quality['cohort']['actual_core_captures']==750 and quality['cohort']['policy_failures']==0
assert quality['cohort']['thresholds_offsets_fits_masks_supports_seeds_order_unchanged']
assert quality['actual_engine_sizes']=={'0':[3011912],'1':[3012312],'2':[3012312]}
for name,digest in quality['source_hashes'].items():assert sha256(args.source/name)==digest,(name,'source changed')
for name,digest in quality['shared_header_hashes'].items():assert sha256(get_include()/'dsp_lab'/name)==digest,(name,'published header differs')
assert not OUT.exists();OUT.mkdir();(OUT/'source').mkdir()
def ident(f):return {'path':str(f),'sha256':sha256(f)}
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
s=(OLD/'driver.py').read_text();s=replace(s,"PIN = '2eee12f04f6883c447615d6c4f16ecaf4d028ac7'","PIN = '"+args.pin+"'")
s=replace(s,'len(spec) != 4','len(spec) != 3').replace('exactly four explicit','exactly three explicit').replace('All four source variants','All three source variants')
anchor="('VOXSHIFT_RESEARCH_PITCH_BACKEND', (0,1,2))"
s=replace(s,anchor,anchor+", ('VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS', (0,1)), ('VOXSHIFT_RESEARCH_NATURAL_SINGLE_DIVIDE', (0,1)), ('VOXSHIFT_RESEARCH_BOUNDED_NATURAL_EXP', (0,1))")
s=replace(s,"shutil.copyfile(ROOT.parent/'voxshift-throughput100/policy-v1.json', output/'campaign-policy-v1.json')","shutil.copyfile(Path(__file__).parent/'safe-policy/policy-v1.json', output/'campaign-policy-v1.json')")
s=replace(s,"shutil.copyfile(ROOT.parent/'voxshift-throughput100/cohort-v1.json', output/'campaign-cohort-v1.json')","shutil.copyfile(Path(__file__).parent/'workload079-prospective.json', output/'campaign-cohort-v1.json')")
s=replace(s,"'scope': 'Unchanged NEW campaign numerical policy/cohort; quality qualification is separate from exact same-variant timed/preflight identity'","'scope': 'NEW diagnostic-only numerical policy projection and declared workload manifest; numerical gate unchanged; unsafe historical policy/cohort excluded; not a historical hermetic replay'")
(OUT/'driver.py').write_text(s)
for n in ('workload079-prospective.json','quality_gate_root092.py'):shutil.copyfile(OLD/n,OUT/n)
for a,b in (('probe.cpp','probe-root092.cpp'),('rolling100_workload079.hpp','rolling100_workload079.hpp')):shutil.copyfile(OLD/a,OUT/'source'/b)
(OUT/'safe-policy').mkdir();safe=Path('/private/tmp/voxshift-latency2/root/safe-unfitted-arithmetic-policy.json');shutil.copyfile(safe,OUT/'safe-policy/policy-v1.json')
spec=json.loads((OLD/'comparison-spec.json').read_text());sources=spec['quality_sources'];hits=0
for item in sources:
 if Path(item['path']).name=='policy-v1.json':item.update(ident(OUT/'safe-policy/policy-v1.json'));hits+=1
assert hits==1
for key in ('prior_inactive_payload_fault_equivalence',):spec.pop(key,None)
spec.update(schema='voxshift-latency2-sdk013-diagnostic-policy-v1',scope='BUILD ONLY. Best008approxSoA baseline vs compact+singledivide, plus bounded Natural exp.100 complete quality and exact published shared bytes required before separately authorized root timing.',planning_blocked=True,parent_spec=ident(OLD/'comparison-spec.json'),numerical_policy_projection=ident(safe),excluded_historical_payloads=['old campaign policy','old cohort input-identity payload'],historical_payloads_copied=False)
write_json(OUT/'comparison-spec.json',spec)
include=get_include();headers={f.name:sha256(f)for f in args.source.glob('*.h')};shared={f.name:sha256(f)for f in(include/'dsp_lab').glob('*.hpp')}
assert len(headers)==13,headers.keys()
assert {p.name for p in args.source.iterdir() if p.is_file()}==set(headers)|{'VoxShift.cpp'},'Expected exact14file consumer source closure'
implementation=OUT/'IMPLEMENTATION-FREEZE.json';write_json(implementation,dict(base_commit='45f15faaa168fc026977cfe53abc034d1105ed61',headers=headers,shared_headers=shared,pin=args.pin,quality=ident(args.quality),source=ident(args.source/'LowLatencyVoiceEngine.h'),script=ident(Path(__file__)),scope='New source/macro binding, no default/cadence/history/density/acceptance changes; all timing separately authorized'))
settings=OUT/'rolling-settings.json';parent_protocol=json.loads((OLD/'protocol.json').read_text());write_json(settings,parent_protocol['variants']['final-approx-soa']['settings'])
# The existing actual generated fixture and control recipes remain unchanged.
variants=[]
for index,name in enumerate(('next-original','next-compact-divide','next-compact-divide-exp')):
 source=OUT/(name+'-source');shutil.copytree(args.source,source)
 defs=dict(VOXSHIFT_STUDIO_RENDERER=0,VOXSHIFT_GUIDED_STEREO_RENDERER=0,VOXSHIFT_RUNTIME_PROFILE=3,VOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1,VOXSHIFT_RESEARCH_CACHED_READ_SESSION=1,VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT=0,VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC=0,VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS=0,VOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY=0,VOXSHIFT_RESEARCH_SKIP_NON_R4_METADATA=1,VOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE=1,VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR=0,VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS=0,VOXSHIFT_RESEARCH_PAIRED_CACHE_EVALUATION=0,VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION=2,VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY=1,VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS=1,VOXSHIFT_RESEARCH_PITCH_BACKEND=2,VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE=1,VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE=1,VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE=1,VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS=int(index>0),VOXSHIFT_RESEARCH_NATURAL_SINGLE_DIVIDE=int(index>0),VOXSHIFT_RESEARCH_BOUNDED_NATURAL_EXP=int(index>1))
 wrapper=source/'VoxShift.cpp';wrapper.write_text(''.join('#define '+k+' '+str(v)+'\n'for k,v in defs.items())+wrapper.read_text())
 decl=dict(variant=name,profile=3,description='Best008approxSoA baseline; next source-bound optional composition '+str(index),defines_at_start_of_single_wrapper_tu=defs,implementation=ident(implementation),shared_include_source=str(include),shared_include_layout='dsp-lab/'+name+'/include',public_include_root=str(include),required_include_order=[str(source),str(include)],generic_headers_separate=True,no_generic_source_copy_in_plugin=True,shared_header_sha256=shared,overlay_sha256=shared,plugin_headers_sha256=headers,plugin_header_sha256=headers['LowLatencyVoiceEngine.h'],paired_real_fft=True,cached_read_session=True,certified_periodic=False,build_policy_sidecar=str(implementation),quality='Bound final100 complete consumer quality plus actualSDK OWN/CROSS before any timings; no production admission',root_identical_tuning_tokens=['-Xclang','-tune-cpu','-Xclang','cortex-a76'])
 variants.append(dict(id=name,kind='rolling',source=str(source),settings=str(settings),channel_policy='shared',declared_research=decl,optional_external_dependency={}))
write_json(OUT/'variants.json',variants);write_json(OUT/'PREPARATION.json',dict(script=ident(Path(__file__)),pin=args.pin,driver=ident(OUT/'driver.py'),quality=ident(args.quality),variants=ident(OUT/'variants.json'),timing_authorized=False,historical_private_payloads_copied=False));print(OUT)
