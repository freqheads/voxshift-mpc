"""Independent raw Opt40 scalar audit; no rendering, device or timing API."""
from pathlib import Path
from collections import Counter
import argparse, hashlib, json, math, tarfile
import numpy as np

HERE=Path(__file__).resolve().parent
PERIOD=128/44100
HEADROOM=.8*PERIOD
ROLES=['baseline40','cache40','combined40']
COLUMNS=['wall_seconds','process_cpu_seconds','cpu_before','cpu_after','start_frame','scheduled_ns','arrival_ns','finish_ns','arrival_lateness_ns','arrival_deadline_miss','completion_deadline_miss','callback_cost_miss']

def digest(data):return hashlib.sha256(data).hexdigest()
def dump(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')

def phase(case,frame):
    if case['zero_frames']:
        pre=case['pre_frames'];end=pre+case['zero_frames']
        if frame<pre:return 'initial_active_first100ms' if frame<4410 else 'initial_active_after100ms'
        if frame<end:
            age=frame-pre
            return 'quiet_first100ms' if age<4410 else 'quiet_100ms_to1s' if age<44100 else 'quiet_after1s'
        return 'reentry_first100ms' if frame-end<4410 else 'reentry_after100ms'
    return 'startup_first100ms' if frame<4410 else 'active_after100ms'

def stats(a):
    if not len(a):return dict(rows=0)
    miss=a[:,0]>=PERIOD;cpu=a[:,1]>=PERIOD
    return dict(rows=len(a),cost_misses=int(miss.sum()),headroom_breaches=int((a[:,0]>HEADROOM).sum()),
        process_cpu_ge_period=int(cpu.sum()),wall_misses_with_process_cpu_ge_period=int((miss&cpu).sum()),
        wall_misses_with_process_cpu_below_period=int((miss&~cpu).sum()),
        max_wall_ms=float(a[:,0].max()*1000),max_process_cpu_ms=float(a[:,1].max()*1000),
        wall_median_p95_p99_ms=(np.quantile(a[:,0],[.5,.95,.99],method='linear')*1000).tolist(),
        process_cpu_median_p95_p99_ms=(np.quantile(a[:,1],[.5,.95,.99],method='linear')*1000).tolist(),
        miss_wall_minus_process_cpu_median_ms=float(np.median((a[miss,0]-a[miss,1])*1000)) if miss.any() else None)

def endpoint_masks(a):
    before=a[:,2];after=a[:,3];same=before==after
    low=np.isin(before,[0,1,2,3]);high=np.isin(before,[4,5,6,7])
    end_low=np.isin(after,[0,1,2,3]);end_high=np.isin(after,[4,5,6,7])
    result={'same_endpoint_0_3':same&low,'same_endpoint_4_7':same&high,
      'migrating_0_3_to_4_7':~same&low&end_high,'migrating_4_7_to_0_3':~same&high&end_low,
      'migrating_within_0_3':~same&low&end_low,'migrating_within_4_7':~same&high&end_high}
    used=np.zeros(len(a),dtype=bool)
    for mask in result.values():assert not np.any(used&mask);used|=mask
    result['other_endpoints']=~used
    assert sum(int(mask.sum()) for mask in result.values())==len(a)
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path)
    args=parser.parse_args()
    manifest=json.loads((HERE/'input-manifest.json').read_text())
    by_original={x['original_path']:x for x in manifest}
    by_relative={x['snapshot_relative']:x for x in manifest}
    archived={};archive_identity=None
    if args.archive:
        archive_identity=dict(path=str(args.archive.resolve()),sha256=digest(args.archive.read_bytes()))
        required={x['sha256'] for x in manifest};sizes={x['bytes'] for x in manifest}
        with tarfile.open(args.archive) as archive:
            for member in archive:
                if member.isfile() and member.size in sizes:
                    data=archive.extractfile(member).read();sha=digest(data)
                    if sha in required:archived.setdefault(sha,(data,member.name))
        assert required<=set(archived),sorted(required-set(archived))
    consumed={}
    def raw(relative):
        item=by_relative[relative]
        if args.archive:data=archived[item['sha256']][0]
        else:data=(HERE/'input-snapshot'/relative).read_bytes()
        assert len(data)==item['bytes'] and digest(data)==item['sha256']
        consumed[relative]=item['sha256'];return data
    def read(relative):return json.loads(raw(relative))
    def identified(identity):
        item=by_original[identity['path']]
        assert identity['sha256']==item['sha256']
        return read(item['snapshot_relative'])
    plan=read('prepared/pilot-plan36.json');prep=read('prepared/pilot-prepare36.json')
    acceptance=read('prepared/pilot-acceptance36.json');started=read('prepared/pilot-started36.json')
    binding=read('prepared/tools40-binding.json');summary=read('raw/summary.json')
    wrapper=read('evidence/wrapper-run.json');grant=identified(wrapper['release'])
    exported=read('evidence/screening-evaluation.json');read('evidence/provisional-screening-evaluation.json')
    assert plan['role_order']==list(plan['libraries'])==ROLES
    assert summary['status']=='completed_all_requested_own_pairs_not_complete_production_admission'
    assert summary['finalized'] and summary['cleanup_passed'] and summary['owned_remote_directory_removed'] and summary['remote_closed']
    assert not any(summary.get(k) for k in ['error','cleanup_error','close_error','retained_remote_for_review'])
    assert wrapper['status']=='complete24_screen_within_root_window_descriptive_only'
    assert wrapper['monotonic_window_completed'] and wrapper['final_screen_export_observed_inside_monotonic_window']
    assert 0<=wrapper['final_screen_export_observed_elapsed_seconds']<=wrapper['elapsed_seconds']<=300
    assert grant['created_unix']<=wrapper['started_unix']<=summary['started_unix']<=summary['ended_unix']<=wrapper['ended_unix']<=grant['expires_unix']
    assert started['release']==wrapper['release']==exported['root_release']
    assert summary['plan']['sha256']==by_relative['prepared/pilot-plan36.json']['sha256']
    assert exported['preparation']['sha256']==by_relative['prepared/pilot-prepare36.json']['sha256']
    for field in ['plan_sha256','preparation_sha256','acceptance_sha256']:
        relative={'plan_sha256':'prepared/pilot-plan36.json','preparation_sha256':'prepared/pilot-prepare36.json','acceptance_sha256':'prepared/pilot-acceptance36.json'}[field]
        assert grant[field]==by_relative[relative]['sha256']
    assert grant['owners_fresh_ACK_complete'] is False and grant['root_device_readiness_accepted'] is True
    idle=identified(grant['ui_idle_record']);readiness=identified(grant['root_readiness_record'])
    assert idle['ack_received'] is False and idle['metadata_idle'] and idle['tool_actions_observed']==0
    assert readiness['owner_ACK_records']==grant['owner_ACK_records'] and readiness['root_readiness_decision']==grant['root_readiness_decision']
    assert all(0<x['delegated_seconds']<=x['requested_seconds'] for x in wrapper['SDK_timeout_delegations'])
    commands=summary['remote_commands'];assert all(x['returncode']==0 for x in commands)
    assert any(x['command']=='rmdir '+summary['owned_remote_directory'] and x['returncode']==0 for x in commands)
    expected_hashes={name:value['sha256'] for name,value in summary['uploaded_files'].items()}
    remote_hashes=[{line.split()[-1].rsplit('/',1)[-1]:line.split()[0] for line in op['stdout'].splitlines()} for op in commands if op['command'].startswith('sha256sum ')]
    assert len(remote_hashes)==2 and all(value==expected_hashes for value in remote_hashes)
    captures=[];paced={role:[] for role in ROLES};own={role:[] for role in ROLES};counterexamples=[];case_results=[]
    original_cell={(x['case'],x['role']):x for x in summary['cells']};assert len(original_cell)==len(summary['cells'])==12
    for case in plan['cases']:
        reference=None
        for role in ROLES:
            pair=[]
            for is_paced in [False,True]:
                tag=case['id']+'-'+role+('-paced' if is_paced else '-own-oracle')
                entry=read('raw/'+tag+'.json');meta=identified(entry['metadata.json'])
                for key in ['stderr.log','process.pid']:
                    item=by_original[entry[key]['path']];assert item['sha256']==entry[key]['sha256'];raw(item['snapshot_relative'])
                assert entry['status']=='completed' and entry['returncode']==0 and not entry.get('error') and not entry.get('cleanup_error')
                assert grant['created_unix']<=entry['started_unix']<=entry['ended_unix']<=grant['expires_unix']
                assert entry['argv'][1].endswith('/'+role+'.so') and entry['argv'][2:4]==['44100','128']
                assert meta['schema']=='voxshift-practical35-native-lifecycle-probe-v1' and meta['status']=='completed'
                assert meta['rate']==44100 and meta['block']==128 and meta['frames']==case['frames'] and meta['callbacks']==case['frames']//128
                assert meta['paced'] is is_paced and meta['elapsed_idles_enabled'] is is_paced and meta['in_place'] and meta['latency_samples']==0
                assert meta['kind']=='none' and meta['event_callback']==meta['end_callback']==meta['requested_idle_seconds']==0
                assert meta['row_columns']==COLUMNS and meta['period_nanoseconds_ceil']==2902495 and meta['exact_cost_deadline_seconds']==PERIOD
                assert [(c['where'],c['callback']) for c in meta['controls']]==[('prepared',0),('complete',case['frames']//128)]
                lo=np.array([-24,-12,-12,0,0,0,0,0],dtype='<f4');hi=np.array([12,12,12,1,2,100,100,1],dtype='<f4')
                physical=np.array([case['controls'][k] for k in ['Output','Pitch','Formant','Link','Mode','Drive','Mix','Bypass']],dtype='<f4')
                norm=((physical-lo)/(hi-lo)).view('<u4')
                assert all(np.array_equal(np.array(c['normalized'],dtype='<f4').view('<u4'),norm) for c in meta['controls'])
                fp=meta['fp_environment'];assert fp['setup']==fp['prepared']==fp['complete'] and fp['all_callback_caller_FP_preserved']
                assert fp['setup']['round_to_nearest'] and fp['setup']['fpcr_available']
                stable=dict(output_sha256=entry['output_sha256'],controls=meta['controls'],fp=fp)
                if reference is None:reference=stable
                assert stable==reference
                a=np.asarray(meta['rows'],dtype=np.float64);assert a.shape==(case['frames']//128,12) and np.isfinite(a).all()
                assert np.all(a[:,0]>0) and np.all(a[:,1]>=0) and np.all(a[:,2:]>=0) and np.all(a[:,2:]==np.floor(a[:,2:]))
                assert np.array_equal(a[:,4],np.arange(len(a))*128) and np.array_equal(a[:,11],a[:,0]>=PERIOD)
                if is_paced:
                    assert np.array_equal(a[:,5],np.arange(len(a))*2902495)
                    assert np.all(a[:,6]>=a[:,5]) and np.all(a[:,7]>=a[:,6]) and np.array_equal(a[:,8],a[:,6]-a[:,5])
                    assert np.array_equal(a[:,9],a[:,6]>=a[:,5]+2902495) and np.array_equal(a[:,10],a[:,7]>=a[:,5]+2902495)
                else:assert not np.any(a[:,5:11])
                metrics=entry['metrics'];assert metrics['callback_rows']==len(a)
                measured=dict(mean_seconds=float(a[:,0].mean()),p99_seconds=float(np.percentile(a[:,0],99,method='linear')),maximum_seconds=float(a[:,0].max()),misses_ge_exact_budget=int((a[:,0]>=PERIOD).sum()))
                assert metrics['operation_cost']==measured
                assert metrics['cadence']['applicable'] is is_paced
                if is_paced:
                    assert metrics['cadence']['arrival_deadline_misses']==int(a[:,9].sum()) and metrics['cadence']['completion_deadline_misses']==int(a[:,10].sum()) and metrics['cadence']['maximum_arrival_lateness_ns']==int(a[:,8].max())
                record=dict(tag=tag,role=role,case=case['id'],paced=is_paced,metadata=entry['metadata.json'],entry_sha256=by_relative['raw/'+tag+'.json']['sha256'],rows=len(a),output_sha256=entry['output_sha256'],stats=stats(a))
                captures.append(record);pair.append((entry,meta))
                (paced if is_paced else own)[role].append((case,a,entry['metadata.json']))
                if is_paced:
                    labels=np.array([phase(case,int(f)) for f in a[:,4]])
                    groups=endpoint_masks(a)
                    def row_record(index):
                        row=a[index]
                        return dict(role=role,case=case['id'],callback=int(index),start_frame=int(row[4]),source_seconds=float(row[4]/44100),phase=str(labels[index]),wall_ms=float(row[0]*1000),whole_process_cpu_ms=float(row[1]*1000),cpu_before=int(row[2]),cpu_after=int(row[3]),cost_miss=bool(row[0]>=PERIOD),headroom_breach=bool(row[0]>HEADROOM),arrival_deadline_miss=bool(row[9]),completion_deadline_miss=bool(row[10]),metadata=entry['metadata.json'])
                    misses=np.flatnonzero(a[:,0]>=PERIOD);head=np.flatnonzero(a[:,0]>HEADROOM)
                    result=dict(role=role,case=case['id'],overall=stats(a),endpoint_cohorts={name:stats(a[mask]) for name,mask in groups.items()},phase_partition={label:stats(a[labels==label]) for label in dict.fromkeys(labels)},first_cost_miss=row_record(int(misses[0])) if len(misses) else None,first_headroom_breach=row_record(int(head[0])) if len(head) else None,worst_wall=row_record(int(np.argmax(a[:,0]))),worst_process_cpu=row_record(int(np.argmax(a[:,1]))),cpu_start_counts=dict(Counter(str(int(x)) for x in a[:,2])),cpu_end_counts=dict(Counter(str(int(x)) for x in a[:,3])))
                    result['phase_endpoint_context']={}
                    for label in dict.fromkeys(labels):
                        selected=a[labels==label]
                        result['phase_endpoint_context'][str(label)]=dict(
                            cpu_start_counts=dict(Counter(str(int(x)) for x in selected[:,2])),
                            cpu_end_counts=dict(Counter(str(int(x)) for x in selected[:,3])),
                            endpoint_cohorts={name:stats(selected[mask]) for name,mask in endpoint_masks(selected).items()})
                    case_results.append(result)
                    counterexamples.extend(row_record(int(index)) for index in head)
            cell=original_cell[(case['id'],role)]
            assert cell['complete_own_output_exact'] and cell['controls_exact'] and cell['caller_FP_exact'] and cell['metrics']==pair[1][0]['metrics']
    roles={}
    for role in ROLES:
        a=np.concatenate([value[1] for value in paced[role]])
        metrics=dict(paced_callbacks=len(a),callback_cost_misses=int((a[:,0]>=PERIOD).sum()),headroom_breaches=int((a[:,0]>HEADROOM).sum()),maximum_wall_seconds=float(a[:,0].max()),arrival_deadline_misses=int(a[:,9].sum()),completion_deadline_misses=int(a[:,10].sum()),cpu_start_counts=dict(Counter(str(int(x)) for x in a[:,2])),cpu_end_counts=dict(Counter(str(int(x)) for x in a[:,3])),migrations=int((a[:,2]!=a[:,3]).sum()))
        assert metrics==exported['roles'][role],(role,metrics,exported['roles'][role])
        assert exported['role_callback_gate'][role] is bool(metrics['callback_cost_misses']==metrics['headroom_breaches']==0)
        cohorts=endpoint_masks(a)
        roles[role]=dict(exported_metrics_exact=True,overall=stats(a),endpoint_cohorts={name:stats(a[mask]) for name,mask in cohorts.items()},per_start_cpu={str(cpu):stats(a[a[:,2]==cpu]) for cpu in range(8)},migrating_rows=int((a[:,2]!=a[:,3]).sum()),unpaced_own_oracle_stats=stats(np.concatenate([x[1] for x in own[role]])))
    assert len(captures)==24 and sum(x['rows'] for x in captures if x['paced'])==10347
    assert sum(x['rows'] for x in captures if not x['paced'])==10347
    for item in manifest:raw(item['snapshot_relative'])
    report=dict(schema='voxshift-opt40-independent-device-scalar-audit-v1',status='all_raw_records_and_exported_scalars_verified_all_roles_fail',input_archive=archive_identity,inputs_verified=len(consumed),captures=24,paced_rows=10347,unpaced_rows=10347,deadline_ms=PERIOD*1000,headroom_ms=HEADROOM*1000,all_paced_rows_in_overall_admission=True,row_exclusions=0,roles=roles,case_results=case_results,root_gate=exported['role_callback_gate'],controller_cleanup_verified_from_local_receipts=True,wrapper_elapsed_seconds=wrapper['elapsed_seconds'],root_window_seconds=grant['expires_unix']-grant['created_unix'],output_controls_and_captured_FP_digest_fields_exact=True,raw_pcm_recompared=False,scope='Independent scalar/file-identity audit only; raw PCM was not retained. No rerender, new timing, device or topology query. Endpoint groupings are descriptive, not proven residency, CPU topology or causal speedup.',phase_policy='Disjoint callback-start partitions: first100ms; in quiet case pre, quiet first100ms/100ms-to1s/after1s, reentry first100ms/after100ms. No partition affects admission.',cpu_clock_scope='Recorded whole-process CPU clock, not isolated callback-thread CPU. Wall-minus-processCPU is descriptive and never subtracted from admission.')
    dump(HERE/'audit.json',report)
    dump(HERE/'capture-verification.json',captures)
    with (HERE/'all-paced-admission-counterexamples.jsonl').open('w') as stream:
        for item in counterexamples:stream.write(json.dumps(item,allow_nan=False)+'\n')
    dump(HERE/'input-verification.json',dict(archive=archive_identity,verified_files=consumed))
    print(json.dumps(dict(status=report['status'],captures=24,paced_rows=10347,unpaced_rows=10347,roles={role:roles[role]['overall'] for role in ROLES},admission_counterexample_rows=len(counterexamples)),indent=2))

if __name__=='__main__':main()
