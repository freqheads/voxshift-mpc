"""Independent retained-row audit, with CPU-boundary and prospective-stop checks."""
from pathlib import Path
from collections import Counter
import hashlib,json,math,re
import numpy as np

OUT=Path(__file__).resolve().parents[1];DEST=OUT/'audit';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
S=OUT/'summary.json';summary_sha=sha(S);s=json.loads(S.read_text());P=Path(s['plan']['path']);p=json.loads(P.read_text())
W,N=242,2048;D=128/44100;labels=('reference','candidate');roles=('reference','pin17-reference','candidate');cohorts=('all_callbacks_including_cold','warmup','measured')
errors=[];checks=0;manifest={};own_count=0;pitch_count=0;fpcr_values=set();rounding_values=set()
def check(ok,where):
 global checks
 checks+=1
 if not ok:errors.append(where)
def same(a,b,where):
 if isinstance(b,dict):
  check(isinstance(a,dict) and set(a)==set(b),where+':keys')
  if isinstance(a,dict):
   for k,v in b.items():
    if k in a:same(a[k],v,where+'/'+str(k))
 else:check(a==b,where)
def load(path):
 path=Path(path);manifest[str(path.relative_to(OUT)) if path.is_relative_to(OUT) else str(path)]={'sha256':sha(path),'bytes':path.stat().st_size}
 return json.loads(path.read_text())
def stats(a):
 return {clock:{'mean':float(a[:,i].mean()),'p99':float(np.percentile(a[:,i],99,method='linear')),'max':float(a[:,i].max()),'misses_ge_deadline':int(np.count_nonzero(a[:,i]>=D))} for i,clock in enumerate(('wall','cpu'))}
def split(a):return {'all_callbacks_including_cold':a,'warmup':a[:W],'measured':a[W:]}
def describe(a):return {k:{'callbacks':len(v),**stats(v)} for k,v in split(a).items()}
def controls(record,case,where,timed):
 a=record['argv'];check(len(a)==14 and a[2:4]==['44100','128'] and a[7]==str(int(timed)),where+':argv timeline')
 check(a[5:7]==[str(case['pitch']),str(case['formant'])] and a[8:]==[str(case[k]) for k in ('drive','mode','mix','bypass','link','output')],where+':physical controls')
 vals=np.asarray([case[k] for k in ('output','pitch','formant','link','mode','drive','mix','bypass')],dtype=np.float32)
 normalized=(vals-np.asarray([-24,-12,-12,0,0,0,0,0],dtype=np.float32))/np.asarray([36,24,24,1,2,100,100,1],dtype=np.float32)
 expected=[float(format(float(x),'.9g')) for x in normalized]
 check(record['own']['normalized_controls']==expected,where+':exact formatted normalized Float controls')
def telemetry(record,where,timed):
 m,o=record['metadata'],record['own'];a=np.asarray(m['callbacks'],dtype=float)
 check(a.shape==(W+N,4),where+':row shape')
 check(bool(np.isfinite(a).all()),where+':finite')
 check(m['frames']==293120 and m['rate']==44100 and m['block']==128 and m['latency_samples']==0 and m['timed']==timed,where+':actual contract')
 check(m['cpu_boundaries']==[row[2:] for row in m['callbacks']],where+':duplicated CPU telemetry')
 check(all(o[k]==m[k] for k in ('normalized_controls','rate','block','frames','latency_samples','clock','fp_environment')),where+':OWN metadata')
 fp=m['fp_environment'];check(fp['all_observed_round_to_nearest'] and fp['observed_caller_fpcr_preserved'],where+':FP gate')
 snaps=[fp[k] for k in ('setup_before_load','preloop_after_prepare','postloop_before_controls_and_close')]
 check(all(x['round_to_nearest'] and x['fpcr_available'] for x in snaps),where+':FP actual snapshots')
 check(len({x['fpcr_hex'] for x in snaps})==1,where+':FP stable endpoints')
 fpcr_values.update(x['fpcr_hex'] for x in snaps);rounding_values.update(x['rounding'] for x in snaps)
 if timed:
  check(bool((a[:,0]>0).all()) and bool((a[:,1]>=0).all()),where+':clocks')
  check(bool(np.equal(a[:,2:],np.floor(a[:,2:])).all()) and all(int(x) in cpuinfo for x in a[:,2:].ravel()),where+':CPU ids')
 else:
  check(bool((a[:,:2]==0).all()) and bool((a[:,2:]==-1).all()),where+':untimed clocks/CPUs')
 return a
# CPU names are mapped from observed implementer/part fields; no performance-cause inference.
cpuinfo={}
for block in s['device']['cpu'].strip().split('\n\n'):
 fields={k.strip():v.strip() for k,v in (line.split(':',1) for line in block.splitlines() if ':' in line)}
 i=int(fields['processor']);impl=fields.get('CPU implementer');part=fields.get('CPU part')
 cpuinfo[i]={'implementer':impl,'part':part,'class':{('0x41','0xd05'):'Arm Cortex-A55',('0x41','0xd0b'):'Arm Cortex-A76'}.get((impl,part),'unmapped')}
check(sha(P)==s['plan']['sha256'],'frozen plan')
for k in ('adapter','probe','probe_source','probe_recipe','quality_adapter','quality_receipt','build_receipt','parent_input_plan','remote_adapter'):check(sha(p[k]['path'])==p[k]['sha256'],'plan binding:'+k)
for k,v in p['libraries'].items():check(sha(v['path'])==v['sha256'],'library binding:'+k)
check((p['rate'],p['block'],p['warmup'],p['iterations'],p['deadline_seconds'])==(44100,128,W,N,D),'fixed contract')
check(p['orders']==[['reference','candidate'],['candidate','reference']]*3,'six AB/BA pairs')
ids=[c['id'] for c in p['cases']];timing_order=p['timing_case_order'];timed_ids=list(s['comparisons']);remaining=timing_order[len(timed_ids):]
check(len(ids)==20 and timed_ids==timing_order[:12],'twelve-case priority prefix')
check(s['recorded_timing_case_starts']==timed_ids and s['timing_case_order']==timing_order,'recorded timing order')
check(s['preflight_case_order']==ids,'original all20 preflight order')
parent=json.loads(Path(p['parent_input_plan']['path']).read_text());check(p['cases']==parent['cases'],'all20 frozen parent inputs+controls')
check(set(s['pairs'])==set(timed_ids) and set(s['preflights'])==set(ids),'case sets')
expected={f'{c}-{l}-preflight.json' for c in ids for l in roles}|{f'{c}-pair{i}-{l}.json' for c in timed_ids for i in range(6) for l in labels}
actual={f.name for f in OUT.iterdir() if f.is_file() and re.search(r'(?:-pair\d+-(?:reference|candidate)|-(?:reference|pin17-reference|candidate)-preflight)\.json$',f.name)}
check(actual==expected and len(expected)==204,'144 timed+60preflight/no8case timings')
pre={};pre_times=[];timed_times=[]
for c in p['cases']:
 cid=c['id'];pre[cid]={}
 for label in roles:
  path=OUT/f'{cid}-{label}-preflight.json';r=load(path);pre_times.append(path.stat().st_mtime_ns);telemetry(r,path.name,False);controls(r,c,path.name,False);pre[cid][label]=r
  check(r['own']==s['preflights'][cid][label]['own'],path.name+':summary own')
  if 'unfitted_output_pitch' in r['metadata']:
   pitch_count+=1;g=r['metadata']['unfitted_output_pitch'];check(g['passed'] and all(v['passed'] for v in g['channels']),path.name+':independent pitch')
 check(pre[cid]['reference']['own']==pre[cid]['pin17-reference']['own'],cid+':recorded whole-output/control/FP pin bridge')
check(pitch_count==12 and s['all_untimed_output_pitch_gates_pass'],'12 independent pitch gates')
check(len(s['observer_calibration'])==4 and all(x['passed'] for x in s['observer_calibration']),'observer calibration')
quality=s['numerical_quality'];check(quality['pass'] and quality['actual_cases']==20 and quality['expected_cases']==20 and quality['calibration_pass'] and quality['numeric_spectral_pass'] and quality['pin17_pin26_exact_pass'],'all20 numerical gates')
check(set(quality['cases'])==set(ids) and set(quality['pin17_bridge'])==set(ids),'quality case sets')
for cid in ids:
 row=quality['cases'][cid];check(sha(row['path'])==row['sha256'],cid+':quality file hash');q=load(Path(row['path']))
 check(row['pass'] and q['pass'] and q['numeric']['pass'] and q['spectral']['pass'],cid+':numerical leaf pass')
 ctx=q['reference_context'];check(sha(ctx['path'])==ctx['sha256'],cid+':reference context hash');context=load(Path(ctx['path']))
 check(context['reference_own']==pre[cid]['reference']['own'],cid+':context reference own')
 bridge=load(OUT/'numerical-quality'/f'{cid}-pin17-bridge.json')
 check(bridge==quality['pin17_bridge'][cid] and bridge['pass'] and bridge['full_output_bytes_exact'] and bridge['accepted_controls_exact'],cid+':bridge leaf')
cal=load(OUT/'numerical-quality/calibration.json');check(cal['pass'] and all(v['correct_outcome'] for v in cal['numeric_controls']),'numeric calibration positive/negative outcomes')
check(sha(cal['spectral']['path'])==cal['spectral']['sha256'] and load(Path(cal['spectral']['path']))['pass'],'spectral calibration hash/pass')
arrays={l:[] for l in labels};cpu_counts={l:Counter() for l in labels};migration={l:0 for l in labels};results={};misses=[];failing_detail=[]
for cid in timed_ids:
 check(s['pairs'][cid]['pair_count']==6 and s['pairs'][cid]['filtering']=='none','six unfiltered pairs:'+cid)
 per={l:[] for l in labels}
 for i,pair in enumerate(s['pairs'][cid]['pairs']):
  check(pair['pair_index']==i and pair['metadata']['order']==p['orders'][i],cid+':pair order')
  chronology=sorted(labels,key=lambda l:(OUT/f'{cid}-pair{i}-{l}.json').stat().st_mtime_ns)
  check(chronology==p['orders'][i],cid+':recorded file-write chronology')
  for label in labels:
   path=OUT/f'{cid}-pair{i}-{label}.json';r=load(path);timed_times.append(path.stat().st_mtime_ns);a=telemetry(r,path.name,True);controls(r,next(c for c in p['cases'] if c['id']==cid),path.name,True)
   check(r['own']==pre[cid][label]['own'],path.name+':recorded timed OWN');own_count+=1
   same(pair['metadata']['callback_summary'][label],describe(a),path.name+':run stats')
   same(pair[label],dict(wall_seconds=float(a[W:,0].sum()),cpu_seconds=float(a[W:,1].sum()),iterations=N,warmup_iterations=W),path.name+':pair batch sums')
   arrays[label].append(a);per[label].append(a);cpu_counts[label].update(int(x) for x in a[:,2]);migration[label]+=int(np.count_nonzero(a[:,2]!=a[:,3]))
   for cb in np.flatnonzero((a[:,0]>=D)|(a[:,1]>=D)):
    misses.append(dict(case_id=cid,pair_index=i,label=label,absolute_callback_index_0=int(cb),sample_start_0=int(cb)*128,wall_ms=float(a[cb,0])*1000,cpu_ms=float(a[cb,1])*1000,cpu_before=int(a[cb,2]),cpu_after=int(a[cb,3]),wall_miss=bool(a[cb,0]>=D),cpu_miss=bool(a[cb,1]>=D),raw_file=path.name))
   if cid==timed_ids[-1]:
    first=a[:16];failing_detail.append(dict(pair_index=i,label=label,first16_cpu_before=first[:,2].astype(int).tolist(),first16_cpu_after=first[:,3].astype(int).tolist(),first16_wall_max_ms=float(first[:,0].max())*1000,first16_cpu_max_ms=float(first[:,1].max())*1000,first16_wall_max_callback_0=int(np.argmax(first[:,0])),first16_cpu_counts={str(k):v for k,v in Counter(first[:,2].astype(int)).items()},cold242=stats(a[:W]),complete_run=stats(a),boundary_changes=int(np.count_nonzero(a[:,2]!=a[:,3]))))
 recomputed={}
 for l in labels:
  aa=per[l];ss={'all_callbacks_including_cold':np.concatenate(aa),'warmup':np.concatenate([x[:W] for x in aa]),'measured':np.concatenate([x[W:] for x in aa])}
  recomputed[l]={k:stats(v) for k,v in ss.items()}
 same(s['comparisons'][cid]['cohorts'],recomputed,cid+':aggregate stats')
 gates={}
 for cohort in cohorts:
  a,b=[recomputed[l][cohort]['wall'] for l in labels]
  gates[cohort]=dict(deadline_count_no_worse=b['misses_ge_deadline']<=a['misses_ge_deadline'],p99_no_worse=b['p99']<=a['p99'],maximum_no_worse=b['max']<=a['max'],absolute_zero_misses=b['misses_ge_deadline']==0,absolute_max_below_deadline=b['max']<D,mean_headroom=b['mean']<=.002,p99_headroom=b['p99']<=.0024)
 same(s['comparisons'][cid]['gates'],gates,cid+':gates');results[cid]={'statistics':recomputed,'gates':gates}
check(max(pre_times)<min(timed_times),'all60 preflight files precede first timed record')
failed={name:m['wall'] for name,m in results[timed_ids[-1]]['statistics']['candidate'].items() if m['wall']['misses_ge_deadline']>0 or m['wall']['p99']>.0024 or m['wall']['max']>=D}
for cid in timed_ids[:-1]:check(not any(m['wall']['misses_ge_deadline']>0 or m['wall']['p99']>.0024 or m['wall']['max']>=D for m in results[cid]['statistics']['candidate'].values()),cid+':no earlier prospective stop')
stop=s['prospective_early_stop'];same(stop['candidate_failed_cohorts'],failed,'prospective stop stats');check(stop['after_complete_case']==timed_ids[-1] and stop['completed_pairs']==6 and stop['remaining_cases_not_timed']==remaining,'correct prospective stop')
check(s['status']=='stopped_by_prospective_case_gate' and not s['all_declared_cases_timed'],'stopped incomplete status')
among=all(g['deadline_count_no_worse'] for c in results.values() for g in c['gates'].values())
check(s['deadline_count_no_increase_observed_among_timed_cases']==among,'among-timed comparative count flag')
for key in ('deadline_count_no_increase_observed','comparative_no_increase_observed','absolute_headroom_pass'):check(s[key] is False,'false full-cohort result flag:'+key)
check(fpcr_values=={'0000000000000000'} and rounding_values=={0},'all observed FPCR and RNE fields are0')

# The preceding source/build/plan audit is immutable and bound to this exact plan.
bound_review=load(OUT.parent/'independent-bound-plan-review26.json')
check(bound_review['ready_for_MPC_target_screen'] and not bound_review['failed_checks'] and len(bound_review['checks'])==177,'177-check source/build/plan review passed')
check(bound_review['plan']==s['plan'],'same independently reviewed bound26 plan')
check(s['temporary_cleanup']=='Exact owned binaries/metadata and empty remote directory removed','exact remote cleanup recorded')


# New span gate: exact full prior25 OWN projection for every20preflight and
# every timed candidate; original clocks/quality/pairing checks above stay intact.
span=p['span_preservation']
for key in ('prior_build','prior_summary'):
 item=span[key];check(sha(item['path'])==item['sha256'],'span bound prior artifact:'+key)
prior_summary=load(span['prior_summary']['path'])
prior_build=load(span['prior_build']['path'])
prior_audit=load(Path(span['prior_summary']['path']).parent/'audit/audit-result.json')
check(prior_audit['passed'] and prior_audit['checks']==1741 and not prior_audit['mismatches'] and prior_audit['summary']['sha256']==span['prior_summary']['sha256'],'span prior25 completed audited summary')
check(prior_build['dsp_lab']['source_commit']=='b4796fbdd031515a6bb59392d12bafedd94d8603','span prior25 immutable pin')
span_fields=('output_sha256','normalized_controls','rate','block','frames','latency_samples')
required={cid:{key:prior_summary['preflights'][cid]['candidate']['own'][key] for key in span_fields} for cid in sorted(ids)}
same(span['required_candidate_outputs'],required,'span all20 required prior candidate OWN projections')
span_records=[]
for cid in ids:
 prior_raw=load(Path(span['prior_summary']['path']).parent/(cid+'-candidate-preflight.json'))
 check(prior_raw['own']==prior_summary['preflights'][cid]['candidate']['own'],'span prior25 actual raw OWN:'+cid)
 captures=[(cid+'-candidate-preflight.json',pre[cid]['candidate'])]
 if cid in timed_ids:
  captures.extend((f'{cid}-pair{i}-candidate.json',load(OUT/f'{cid}-pair{i}-candidate.json')) for i in range(6))
 for name,record in captures:
  tag=Path(name).stem;observed={key:record['own'][key] for key in span_fields}
  expected_span=dict(case=cid,tag=tag,expected=required[cid],observed=observed,passed=True)
  same(record.get('span_preservation'),expected_span,'recorded exact span gate:'+name)
  check(observed==required[cid],'complete candidate output/control/contract exactly prior25:'+name)
  span_records.append({'file':name,'case':cid,'tag':tag,'preflight':name.endswith('-preflight.json'),'output_sha256':observed['output_sha256']})
 for label in ('reference','pin17-reference'):
  check('span_preservation' not in pre[cid][label],'span applies only candidate preflight:'+cid+':'+label)
check(len(span_records)==92 and sum(row['preflight'] for row in span_records)==20,'all20 preflight+72timed candidate span records')
check(s.get('all20_exact_span_preservation_passed') is True and 'span_preservation_failure' not in s,'all20 prospective span gates passed; no mismatched span in this run')
source_review_path=OUT.parent/'independent-span-preservation-source-review-final.json'
source_review=load(source_review_path)
check(sha(source_review_path)=='e7ce9ac3201a76bfd3ba2849988da4c20fe7110943c557ac09b63185a306f31b' and source_review['source_review_passed'] and not source_review['failed_checks'],'span retention implementation independently source-reviewed')
check(source_review['driver']==p['adapter'] and source_review['plan']==s['plan'],'same reviewed retention driver and target plan')
check(sha(OUT.parent/'independent-bound-plan-review26.json')=='7f6201ddd1061a491fb01341866d2b41e959195810873510302191295117a67d','177check plan review immutable hash')

check(sha(S)==summary_sha,'summary unchanged')
global_stats={}
for l in labels:
 aa=arrays[l];ss={'all_callbacks_including_cold':np.concatenate(aa),'warmup':np.concatenate([x[:W] for x in aa]),'measured':np.concatenate([x[W:] for x in aa])}
 global_stats[l]={k:{'callbacks':len(v),**stats(v)} for k,v in ss.items()}
file_index=DEST/'file-index.json';file_index.write_text(json.dumps(manifest,indent=2)+'\n')
report=dict(schema='voxshift-startup26-full-independent-raw-audit-v1',passed=not errors,checks=checks,mismatches=errors,summary={'path':str(S),'sha256':summary_sha},plan={'path':str(P),'sha256':sha(P)},audit_source_sha256=sha(Path(__file__)),raw_file_index={'path':str(file_index),'sha256':sha(file_index)},timed_files=144,untimed_preflight_files=60,timed_recorded_OWN_identities=own_count,untimed_recorded_OWN_identities=60,quality_cases=20,bridge_cases=20,pitch_preflight_gates=pitch_count,timed_cases=timed_ids,untimed_cases=remaining,all_raw_callback_rows_included=329760,deadline_seconds=D,miss_comparison='inclusive>=; no cold or other callback excluded',global_statistics=global_stats,misses=misses,observed_cpu_info=cpuinfo,all_timed_CPU_before_counts={l:{str(k):v for k,v in sorted(c.items())} for l,c in cpu_counts.items()},observed_boundary_changes=migration,FPCR_snapshots=sorted(fpcr_values),rounding_snapshots=sorted(rounding_values),failing_case_first16_and_cold_pair_comparison=failing_detail,prospective_stop=stop,cases=results,limits=['No DSP/device/network/compiler/timing execution; JSON/statistics only.','Output hashes, controls and FP records checked against each untimed OWN record; discarded audio cannot be independently rehashed.','CPU IDs sampled outside measured clocks at callback boundaries. Equal endpoints cannot exclude intervening migration; different endpoints do not identify its timing or cause.','CPU class maps observed implementer0x41/part0xd05 toCortex-A55 and0xd0b toCortex-A76; no per-core frequency/load/performance cause inferred.','FPCR snapshots are outside callbacks; observed zeros plus exact SDK source establish only the reviewed source-bound FZ scope inference.','Twelve timed cases cannot establish results for8untimed cases; all cold/warmup rows remain required.'])
report['span_preservation']={'all20_complete_preflight_outputs_exact_prior25':True,'recorded_candidate_span_gates':len(span_records),'untimed_preflight_span_gates':20,'timed_candidate_span_gates':72,'records':span_records,'prior_build':span['prior_build'],'prior_summary':span['prior_summary'],'failure_retention':'Source-reviewed failure record+summary receipt precede raise; this run contains no span mismatch, so the failure branch was not exercised.'}
R=DEST/'audit-result.json';R.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'passed':not errors,'checks':checks,'mismatch_count':len(errors),'first_mismatches':errors[:8],'timed_files':144,'preflight_files':60,'global_statistics':global_stats,'misses':misses,'cpu_class_map':cpuinfo,'FPCR_values':sorted(fpcr_values),'result':str(R)},indent=2))
raise SystemExit(bool(errors))
