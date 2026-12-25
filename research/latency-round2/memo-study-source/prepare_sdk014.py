"""VoxShift-only source/selector binding over existing SDK013 study transport.

Prepare a new prospective diagnostic-only three-variant source bundle. No build,
plan authorization, plugin load, timing, install or unsafe historical copy.
"""
from pathlib import Path
import argparse,json,re,shutil
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,write_json,toolchain
Q_SHA='0aaf817bde43c0d4e9724be198bda543d7af90e35b7192a327c756b8fb374995'
ENGINE_SHA='f7561544e2a4fb2ca8a3f9d2a3111faaf1756e553d1803b69478f3112be2ed16'
SAFE_SHA='443323c80e1c4440f9c309e6da59ad40c8d195e26e1d74b4a37bbcd3251dc68a'
p=argparse.ArgumentParser();p.add_argument('--pin',required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--quality',type=Path,required=True);args=p.parse_args()
OUT=Path('/private/tmp/voxshift-latency2/root/sdk-source014');OLD=Path('/private/tmp/voxshift-latency2/root/sdk-build013/freeze')
assert re.fullmatch('[0-9a-f]{40}',args.pin),'Complete published commit required'
package=toolchain();assert package['source_commit']==args.pin and not package.get('editable_install')
assert re.fullmatch('[0-9a-f]{64}',Q_SHA) and re.fullmatch('[0-9a-f]{64}',ENGINE_SHA),'Root must bind PASS097memo2 quality/source before preparation'
assert args.quality.is_file() and sha256(args.quality)==Q_SHA;quality=json.loads(args.quality.read_text());c=quality['cohort'];pairs=quality['unfiltered_pair_counts']
assert quality['completed'] and quality['pass'] and c['complete'] and quality['baseline0_rawexact100variant2']==250
assert c['case_triplets']==250 and c['actual_core_captures']==750
assert c['unchanged_numeric_diagnostic_spectral_quietHF_applicable_harmonic_gates_pass'] and c['thresholds_supports_normalization_fixtures_order_unchanged']
assert set(pairs)=={'0-1','0-2','1-2'}
for pair,e in pairs.items():
 assert e['output_bytes_exact']==e['all_ten_stems_bytes_exact']==e['complete_snapshots_exact']==250
 assert e['serialized_diagnostics_bytes_exact']==e['parsed_diagnostics_exact']==(250 if pair=='1-2' else 0)
assert quality['unfiltered_diagnostic_difference_paths']=={'0-1':{'$.engine_bytes':250},'0-2':{'$.engine_bytes':250},'1-2':{}}
assert quality['actual_engine_sizes']=={'0':[3012312],'1':[3012360],'2':[3012360]} and quality['engine_layout_delta_bytes']=={'0':0,'1':48,'2':48}
assert quality['source_hashes']['LowLatencyVoiceEngine.h']==ENGINE_SHA
assert quality['safe_numeric_projection']['sha256']==SAFE_SHA and quality['safe_numeric_projection']['not_hermetic_historical_replay']
assert len(quality['source_hashes'])==14 and len(quality['shared_header_hashes'])==44
assert set(quality['composition_selectors'])=={'0','1','2'} and all(quality['composition_selectors'][str(i)]['VOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO']==i for i in range(3))
assert {f.name for f in args.source.iterdir()}==set(quality['source_hashes']) and all(f.is_file() and not f.is_symlink() for f in args.source.iterdir()),'Expected exact14regular consumer source files'
for name,digest in quality['source_hashes'].items():assert sha256(args.source/name)==digest,(name,'source changed')
include=get_include();shared={f.name:sha256(f)for f in(include/'dsp_lab').glob('*.hpp')};assert shared==quality['shared_header_hashes'],'Published44header bytes differ'
headers={name:digest for name,digest in quality['source_hashes'].items()if name.endswith('.h')};assert len(headers)==13
assert not OUT.exists();OUT.mkdir();(OUT/'source').mkdir()
def ident(f):return {'path':str(f),'sha256':sha256(f)}
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
s=(OLD/'driver.py').read_text();s=replace(s,"PIN = '95f53805efe73e0b6058492df14a5d1f84de9f54'","PIN = '"+args.pin+"'")
# Retain SDK013 three-source cardinality; only new memo-mode allowlist changes.
anchor="('VOXSHIFT_RESEARCH_BOUNDED_NATURAL_EXP', (0,1))";s=replace(s,anchor,anchor+", ('VOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO', (0,1,2))")
# SDK013 already copies only its safe-policy and prospective-workload payloads.
# Preserve those source paths/transport/gates verbatim; do not repeat old rewrites.
(OUT/'driver.py').write_text(s)
for n in ('workload079-prospective.json','quality_gate_root092.py'):shutil.copyfile(OLD/n,OUT/n)
for a,b in (('probe.cpp','probe-root092.cpp'),('rolling100_workload079.hpp','rolling100_workload079.hpp')):shutil.copyfile(OLD/a,OUT/'source'/b)
(OUT/'safe-policy').mkdir();safe=OLD/'campaign-policy-v1.json';assert sha256(safe)==SAFE_SHA;shutil.copyfile(safe,OUT/'safe-policy/policy-v1.json')
spec=json.loads((OLD/'comparison-spec.json').read_text());hits=0
for item in spec['quality_sources']:
 if Path(item['path']).name=='policy-v1.json':item.update(ident(OUT/'safe-policy/policy-v1.json'));hits+=1
assert hits==1 and 'prior_inactive_payload_fault_equivalence'not in spec
spec.update(schema='voxshift-latency2-sdk014-diagnostic-policy-v1',scope='BUILD ONLY. Best009all3 baseline vs exact repeated-control exp2 memoization.097memo2 750capture complete quality and exact published44 shared bytes required before separately authorized root timing; no production admission.',planning_blocked=True,parent_spec=ident(OLD/'comparison-spec.json'),numerical_policy_projection=ident(safe),excluded_historical_payloads=['old campaign policy','old cohort input-identity payload'],historical_payloads_copied=False)
write_json(OUT/'comparison-spec.json',spec)
implementation=OUT/'IMPLEMENTATION-FREEZE.json';write_json(implementation,dict(base_commit='45f15faaa168fc026977cfe53abc034d1105ed61',headers=headers,consumer_source=quality['source_hashes'],shared_headers=shared,pin=args.pin,quality=ident(args.quality),source=ident(args.source/'LowLatencyVoiceEngine.h'),script=ident(Path(__file__)),parent_driver=ident(OLD/'driver.py'),scope='New exact memo source/macro binding; unchanged default/cadence/history/density/acceptance/FP recipes; all timing separately authorized'))
settings=OUT/'rolling-settings.json';parent_protocol=json.loads((OLD/'protocol.json').read_text());write_json(settings,parent_protocol['variants']['next-compact-divide-exp']['settings'])
variants=[]
for index,name in enumerate(('memo-original','memo-exp2','memo-divide-exp2')):
 source=OUT/(name+'-source');shutil.copytree(args.source,source)
 defs={**quality['fixed_selectors'],**quality['composition_selectors'][str(index)],'VOXSHIFT_STUDIO_RENDERER':0,'VOXSHIFT_GUIDED_STEREO_RENDERER':0,'VOXSHIFT_RUNTIME_PROFILE':3,'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT':1,'VOXSHIFT_RESEARCH_CACHED_READ_SESSION':1,'VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT':0,'VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC':0}
 wrapper=source/'VoxShift.cpp';wrapper.write_text(''.join('#define '+k+' '+str(v)+'\n'for k,v in defs.items())+wrapper.read_text())
 decl=dict(variant=name,profile=3,description='Best009compact+divide+exp baseline; memo mode='+str(index),defines_at_start_of_single_wrapper_tu=defs,implementation=ident(implementation),shared_include_source=str(include),shared_include_layout='dsp-lab/'+name+'/include',public_include_root=str(include),required_include_order=[str(source),str(include)],generic_headers_separate=True,no_generic_source_copy_in_plugin=True,shared_header_sha256=shared,overlay_sha256=shared,plugin_headers_sha256=headers,plugin_header_sha256=headers['LowLatencyVoiceEngine.h'],paired_real_fft=True,cached_read_session=True,certified_periodic=False,build_policy_sidecar=str(implementation),quality='Bound097memo2 250triplets750captures; allthreepairs exactoutput/10stems/snapshots250; rawdiagonlyenginebytes+48 for0vs1/2,1vs2exact. Mode1 cachesdivisionresult+exp2;mode2cachesclampedsemitonesanddivision+exp2. StableRNE/functioncontext/FPlifetime; FPflags/errno/traps/eventsideeffects not reproduced. Naturalonly. ActualSDK OWN/CROSS before timings; no admission.',root_identical_tuning_tokens=['-Xclang','-tune-cpu','-Xclang','cortex-a76'])
 variants.append(dict(id=name,kind='rolling',source=str(source),settings=str(settings),channel_policy='shared',declared_research=decl,optional_external_dependency={}))
write_json(OUT/'variants.json',variants);write_json(OUT/'PREPARATION.json',dict(script=ident(Path(__file__)),pin=args.pin,driver=ident(OUT/'driver.py'),quality=ident(args.quality),variants=ident(OUT/'variants.json'),timing_authorized=False,historical_private_payloads_copied=False));print(OUT)
