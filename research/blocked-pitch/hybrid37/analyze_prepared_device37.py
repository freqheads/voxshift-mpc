"""Offline attribution of the finite Prepared37 SDK run; no device or new timing.

VoxShift owns case/source-phase/CPU-endpoint grouping. DSP Lab supplies timing
validation, the existing frozen descriptive summary implementation and provenance.
Every raw callback stays in its original metadata; no admission exclusion/filter.
"""
from pathlib import Path
import argparse
from collections import Counter
import importlib.util
import json
import math
import numpy as np
from dsp_lab.benchmark import validate_sample, _summary
from dsp_lab.provenance import sha256, toolchain, write_json
import dsp_lab.benchmark as benchmark

ROLES=('reference37','prepared37')
RATE,BLOCK=44100,128
BUDGET=BLOCK/RATE


def load(path):
    spec=importlib.util.spec_from_file_location('prepared37_retained_observer_for_offline_analysis',path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def seconds(values):
    # Reuse this exact source-bound DSP Lab descriptive helper. No ratios,
    # causal speedup percentages, fitted corrections or generic local statistics.
    values=list(map(float,values))
    result=_summary(values) if values else {'count':0,'undefined_count':0,'minimum':None,'median':None,'maximum':None,'mad':None}
    # Same NumPy linear percentile convention as the frozen observation helper.
    result['p99']=float(np.percentile(values,99,method='linear')) if values else None
    return result


def stats(rows):
    if not len(rows):return {'callbacks':0}
    wall,cpu=rows[:,0],rows[:,1]
    wm,cm=wall>=BUDGET,cpu>=BUDGET
    return {'callbacks':len(rows),'wall_seconds':seconds(wall),'process_cpu_seconds':seconds(cpu),
        'wall_minus_process_cpu_seconds':seconds(wall-cpu),
        'wall_cost_misses':int(wm.sum()),'process_CPU_cost_misses':int(cm.sum()),
        'wall_and_process_CPU_misses':int((wm&cm).sum()),'wall_only_misses':int((wm&~cm).sum()),
        'process_CPU_only_misses':int((~wm&cm).sum()),
        'wall_miss_process_cpu_seconds':seconds(cpu[wm]),
        'wall_miss_wall_minus_process_cpu_seconds':seconds((wall-cpu)[wm]),
        'arrival_deadline_misses':int(rows[:,9].sum()),'completion_deadline_misses':int(rows[:,10].sum()),
        'endpoint_migrations':int((rows[:,2]!=rows[:,3]).sum()),
        'recorded_start_CPU_counts':dict(Counter(str(int(x))for x in rows[:,2]))}


def phases(case,rows):
    start=rows[:,4]
    if not case['zero_frames']:
        return np.where(start<RATE,'startup_first1s','continuous_after1s')
    pre,post=case['pre_frames'],case['pre_frames']+case['zero_frames']
    result=np.full(len(rows),'',dtype='<U32')
    result[start<RATE]='startup_first1s'
    result[(start>=RATE)&(start<pre)]='initial_sound_after1s'
    result[(start>=pre)&(start<pre+RATE)]='source_zero_first1s'
    result[(start>=pre+RATE)&(start<post)]='source_zero_after1s'
    result[(start>=post)&(start<post+RATE)]='reentry_first1s'
    result[start>=post+RATE]='reentry_after1s'
    assert np.all(result!='')
    return result


def describe_pair(reference,candidate):
    # Same case, same callback-index arrays, identical full outputs. Equal start/
    # end CPU IDs are observed endpoints; intervening migration/frequency unknown.
    assert len(reference)==len(candidate)
    common=(reference[:,2]==reference[:,3])&(candidate[:,2]==candidate[:,3])&(reference[:,2]==candidate[:,2])
    return {'same_callback_index_matching_stable_CPU_endpoints':int(common.sum()),
        'reference':stats(reference[common]),'prepared':stats(candidate[common]),
        'prepared_minus_reference_wall_seconds':seconds((candidate[:,0]-reference[:,0])[common]),
        'prepared_minus_reference_process_cpu_seconds':seconds((candidate[:,1]-reference[:,1])[common]),
        'prepared_process_CPU_greater_callbacks':int(((candidate[:,1]>reference[:,1])&common).sum()),
        'prepared_process_CPU_less_callbacks':int(((candidate[:,1]<reference[:,1])&common).sum()),
        'causal_interpretation':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('/private/tmp/voxshift-hybrid37/prepared-device37'))
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();root=args.root.resolve();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    plan=json.loads((root/'pilot-plan36.json').read_text());verdict=json.loads((root/'prepared-diagnostic37.json').read_text())
    assert plan['role_order']==list(ROLES) and verdict['all_cross_role_signal_gates_passed_before_performance_scoring']
    observer_id=plan['observation_adapter'];assert sha256(observer_id['path'])==observer_id['sha256'];observer=load(observer_id['path'])
    record={'schema':'voxshift-prepared37-offline-attribution-v1','scope':'All retained rows, offline only; exploratory grouping never changes failed admission.',
        'recipe':{'path':str(Path(__file__).resolve()),'sha256':sha256(__file__)},'analysis_tools':toolchain(),
        'shared_summary_helper':{'module':benchmark.__file__,'sha256':sha256(benchmark.__file__),'function':'dsp_lab.benchmark._summary; existing version-bound private helper, no new generic statistics'},
        'plan_sha256':sha256(root/'pilot-plan36.json'),'verdict_sha256':sha256(root/'prepared-diagnostic37.json'),
        'row_columns':observer.ROW_COLUMNS,'exact_budget_seconds':BUDGET,'maximum_gate_seconds':.8*BUDGET,
        'grouping_policy':{'admission_filter':'none','steady':'callback start_frame>=44100; the callback straddling1s stays in first1s',
          'source_phases':'All phase membership derives only from frozen pre/zero/post frame counts; sourcezero does not assert filter state is zero.',
          'CPU_endpoints':'Each ID0..7 and endpoint equality/difference; endpoints cannot prove no intervening migration. CPU0..3/A55 and4..7/A76 family labels only reference prior topology, not measured frequency.',
          'common_index':'Additional descriptive view only: same case+callbackindex+equal before/after CPU across both roles; no rows removed from admission.',
          'orders':'One reference then prepared process per case, no alternating repeat; scheduling/frequency/cache exposure remain confounded.'},
        'captures':[],'cases':[],'aggregates':{},'matched_index_strata':[],'same_CPU_phase_distribution_comparisons':[],
        'limits':['No device/build/render/newtiming/privateaudio work; all data are retained synthetic SDK metadata.',
          'ProcessCPU is the existing process clock, not callbackthreadCPU. Clock edges include different observation overhead; small negative wall−CPU values are retained.',
          'No ratios or causal speedup percentages; equal CPU endpoint strata do not control frequency, intervening migration, cache or chronological load.',
          'Whole finite diagnostic remains failed, irrespective of any favorable subset.']}
    grouped={paced:{role:[]for role in ROLES}for paced in (False,True)}
    original={paced:{role:[]for role in ROLES}for paced in (False,True)}
    supplemental={paced:{role:[]for role in ROLES}for paced in (False,True)}
    for case in plan['cases']:
        c={'case':case['id'],'scope':'supplementary65'if case['id'].startswith('supplementary')else'original4','modes':{}}
        for paced in (False,True):
            label='paced'if paced else'unpaced_descriptive';c['modes'][label]={};pair={};labels=None
            for role in ROLES:
                tag=case['id']+'-'+role+('-paced'if paced else'-own-oracle')
                entry_path=root/'device36-pilot'/(tag+'.json');entry=json.loads(entry_path.read_text())
                meta_id=entry['metadata.json'];assert sha256(meta_id['path'])==meta_id['sha256']
                meta=json.loads(Path(meta_id['path']).read_text());validated=observer.observation(meta,case,paced)
                assert validated==entry['metrics'];rows=np.asarray(meta['rows'],dtype=np.float64)
                assert rows.shape==(case['frames']//BLOCK,12) and np.isfinite(rows).all()
                for w,cpu in rows[:,:2]:validate_sample({'wall_seconds':float(w),'cpu_seconds':float(cpu),'iterations':1,'warmup_iterations':0})
                phase=phases(case,rows);labels=phase if labels is None else labels;assert np.array_equal(labels,phase)
                row={'all':stats(rows),'by_source_phase':{},'by_source_phase_and_CPU_family':{},'by_start_CPU':{},'by_endpoint_relation':{},'after1s':stats(rows[rows[:,4]>=RATE])}
                for p in dict.fromkeys(phase):row['by_source_phase'][p]=stats(rows[phase==p])
                for p in dict.fromkeys(phase):row['by_source_phase_and_CPU_family'][p]={name:stats(rows[(phase==p)&mask])for name,mask in [('start0_3',rows[:,2]<4),('start4_7',rows[:,2]>=4)]}
                for cpu in range(8):row['by_start_CPU'][str(cpu)]=stats(rows[rows[:,2]==cpu])
                for name,mask in [('same_recorded_CPU',rows[:,2]==rows[:,3]),('different_recorded_CPU',rows[:,2]!=rows[:,3]),('start0_3',rows[:,2]<4),('start4_7',rows[:,2]>=4)]:row['by_endpoint_relation'][name]=stats(rows[mask])
                c['modes'][label][role]=row;pair[role]=rows
                grouped[paced][role].append(rows)
                (supplemental if c['scope']=='supplementary65'else original)[paced][role].append(rows)
                record['captures'].append({'tag':tag,'metadata':meta_id,'entry_sha256':sha256(entry_path),'validated_rows':len(rows)})
            r,p=pair[ROLES[0]],pair[ROLES[1]]
            c['modes'][label]['matched_callback_indices']=describe_pair(r,p)
            c['modes'][label]['matched_callback_indices_by_CPU_family']={name:describe_pair(r[mask],p[mask])for name,mask in [('reference_start0_3',r[:,2]<4),('reference_start4_7',r[:,2]>=4)]}
            for phase in dict.fromkeys(labels):
                mask=labels==phase
                for cpu in range(8):
                    rm=mask&(r[:,2]==cpu)&(r[:,3]==cpu);pm=mask&(p[:,2]==cpu)&(p[:,3]==cpu)
                    both=mask&(r[:,2]==cpu)&(r[:,3]==cpu)&(p[:,2]==cpu)&(p[:,3]==cpu)
                    if rm.any()or pm.any():
                        rs,ps=stats(r[rm]),stats(p[pm]);record['same_CPU_phase_distribution_comparisons'].append({'case':case['id'],'mode':label,'phase':phase,'CPU':cpu,'reference':rs,'prepared':ps,
                          'prepared_minus_reference_process_CPU_median_seconds':ps['process_cpu_seconds']['median']-rs['process_cpu_seconds']['median']if rm.any()and pm.any()else None})
                    if both.any():record['matched_index_strata'].append({'case':case['id'],'mode':label,'phase':phase,'CPU':cpu,**describe_pair(r[both],p[both])})
        record['cases'].append(c)
    for paced in (False,True):
        label='paced'if paced else'unpaced_descriptive';record['aggregates'][label]={}
        for role in ROLES:
            allrows=np.concatenate(grouped[paced][role]);assert len(allrows)==64777
            record['aggregates'][label][role]={'all':stats(allrows),'original4':stats(np.concatenate(original[paced][role])),
                'supplementary65':stats(np.concatenate(supplemental[paced][role])),
                'after1s_per_case':stats(allrows[allrows[:,4]>=RATE]),
                'by_start_CPU':{str(cpu):stats(allrows[allrows[:,2]==cpu])for cpu in range(8)},
                'by_endpoint_relation':{name:stats(allrows[mask])for name,mask in [('same_recorded_CPU',allrows[:,2]==allrows[:,3]),('different_recorded_CPU',allrows[:,2]!=allrows[:,3]),('start0_3',allrows[:,2]<4),('start4_7',allrows[:,2]>=4)]}}
            if paced:
                assert record['aggregates'][label][role]['all']['wall_cost_misses']==verdict['roles'][role]['wall_cost_misses']
                assert record['aggregates'][label][role]['all']['wall_seconds']['maximum']==verdict['roles'][role]['maximum_callback_wall_seconds']
    write_json(out/'analysis.json',record)
    # Concise policy-level summary; full distributions remain in analysis.json.
    def ms(value):return '—' if value is None else f'{value*1000:.6f}'
    lines=['# Prepared37 offline callback attribution','',
        'Both roles fail the unchanged finite gate. Every callback remains counted; these are descriptive groups, not alternative admission passes.',
        '', '| Paced role | Rows | Wall misses | Also process-CPU misses | Wall-only misses | Miss CPU median / p99 / max (ms) |',
        '| --- | ---: | ---: | ---: | ---: | --- |']
    for role in ROLES:
        s=record['aggregates']['paced'][role]['all'];q=s['wall_miss_process_cpu_seconds']
        lines.append(f"| {role} | {s['callbacks']} | {s['wall_cost_misses']} | {s['wall_and_process_CPU_misses']} | {s['wall_only_misses']} | {ms(q['median'])} / {ms(q['p99'])} / {ms(q['maximum'])} |")
    lines += ['', 'Most wall-cost misses also exceed the budget in measured whole-process CPU. They are not explained solely by wall-only scheduling delay. Process CPU is not callback-thread CPU.', '',
        '| Case | Reference wall / CPU misses | Prepared wall / CPU misses | Reference miss CPU median / p99 / max (ms) | Prepared miss CPU median / p99 / max (ms) |',
        '| --- | ---: | ---: | --- | --- |']
    for case in record['cases']:
        values=[]
        for role in ROLES:
            s=case['modes']['paced'][role]['all'];q=s['wall_miss_process_cpu_seconds'];values.append((s,q))
        (r,rq),(p,pq)=values
        lines.append(f"| {case['case']} | {r['wall_cost_misses']} / {r['process_CPU_cost_misses']} | {p['wall_cost_misses']} / {p['process_CPU_cost_misses']} | {ms(rq['median'])} / {ms(rq['p99'])} / {ms(rq['maximum'])} | {ms(pq['median'])} / {ms(pq['p99'])} / {ms(pq['maximum'])} |")
    lines += ['', '| Cohort | Rows per role | Reference wall / CPU misses | Prepared wall / CPU misses |',
        '| --- | ---: | ---: | ---: |']
    for key,name in [('original4','Original four'),('supplementary65','65 Hz supplement'),('after1s_per_case','Starts after one second in each case')]:
        r,p=(record['aggregates']['paced'][role][key]for role in ROLES)
        lines.append(f"| {name} | {r['callbacks']} | {r['wall_cost_misses']} / {r['process_CPU_cost_misses']} | {p['wall_cost_misses']} / {p['process_CPU_cost_misses']} |")
    lines += ['', '| Source phase | Rows per role | Reference wall / CPU misses | Prepared wall / CPU misses |',
        '| --- | ---: | ---: | ---: |']
    phase_totals={}
    for case in record['cases']:
        for role in ROLES:
            for phase,s in case['modes']['paced'][role]['by_source_phase'].items():
                v=phase_totals.setdefault(phase,{}).setdefault(role,[0,0,0]);v[0]+=s['callbacks'];v[1]+=s['wall_cost_misses'];v[2]+=s['process_CPU_cost_misses']
    for phase,v in phase_totals.items():
        r,p=(v[role]for role in ROLES);assert r[0]==p[0]
        lines.append(f'| {phase} | {r[0]} | {r[1]} / {r[2]} | {p[1]} / {p[2]} |')
    lines += ['', '| Recorded CPU start | Reference rows; wall / CPU misses | Prepared rows; wall / CPU misses |',
        '| --- | ---: | ---: |']
    for cpu in range(8):
        r,p=(record['aggregates']['paced'][role]['by_start_CPU'][str(cpu)]for role in ROLES)
        lines.append(f"| {cpu} | {r['callbacks']}; {r['wall_cost_misses']} / {r['process_CPU_cost_misses']} | {p['callbacks']}; {p['wall_cost_misses']} / {p['process_CPU_cost_misses']} |")
    lines += ['', '| CPU endpoint relation | Reference rows; wall / CPU misses | Prepared rows; wall / CPU misses |',
        '| --- | ---: | ---: |']
    for relation in ('same_recorded_CPU','different_recorded_CPU'):
        r,p=(record['aggregates']['paced'][role]['by_endpoint_relation'][relation]for role in ROLES)
        lines.append(f"| {relation} | {r['callbacks']}; {r['wall_cost_misses']} / {r['process_CPU_cost_misses']} | {p['callbacks']}; {p['wall_cost_misses']} / {p['process_CPU_cost_misses']} |")
    lines += ['', 'These partitions retain all startup and source-zero callbacks. Source-zero labels describe input support, not a claim that filter/history state is zero. Starts after one second are an additional view only.', '',
        '| Continuous case | Same-index matching stable CPU endpoints | Prepared CPU greater / lower | Median prepared−reference process CPU (ms) |',
        '| --- | ---: | ---: | ---: |']
    for case in record['cases']:
        if 'continuous'not in case['case']:continue
        s=case['modes']['paced']['matched_callback_indices']
        lines.append(f"| {case['case']} | {s['same_callback_index_matching_stable_CPU_endpoints']} | {s['prepared_process_CPU_greater_callbacks']} / {s['prepared_process_CPU_less_callbacks']} | {ms(s['prepared_minus_reference_process_cpu_seconds']['median'])} |")
    lines += ['', 'These matching-index observations argue against the prepared-input scratch/address change itself being slower in the continuous cases. They do not establish a causal speedup: runs were serial with one order, frequencies and intervening migrations were not measured, and endpoint equality is incomplete placement evidence.', '',
        'The complete callback remains too expensive on many recorded 0–3 starts. More active callbacks starting there gave the prepared run more opportunities to miss; that is a placement confound, not permission to omit them. A small exact cursor/address improvement may reduce work but this run supplies no evidence it can bring 6 ms tails under 2.322 ms.', '',
        'No new device/build/render/timing/audio operation was performed. Raw source rows are untouched and must remain in the root lossless archive. The recipe validates the inherited full-row/control/FP contracts and uses source-bound DSP Lab timing validation/descriptive summaries, plus the inherited linear-percentile convention.']
    (out/'REPORT.md').write_text('\n'.join(lines)+'\n')
    print(out/'analysis.json')


if __name__=='__main__':main()
