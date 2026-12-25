"""Read-only fresh raw support excerpts for every retained device29 miss."""
from pathlib import Path
import csv,hashlib,json

ROOT=Path('/private/tmp/voxshift-twosum29-qualification')
OUT=Path(__file__).resolve().parent
DEADLINE=128/44100
H=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
J=lambda p:json.loads(Path(p).read_text())
I=lambda p:{'path':str(p),'sha256':H(p)}


def main():
    audit_path=OUT/'device-audit.json';audit=J(audit_path)
    assert H(audit_path)=='3fa7a9dde00920328b642f7b177b206212e319a10896665812417f301dc4fb84'
    folder=Path(audit['summary']['path']).parent;summary=J(audit['summary']['path'])
    assert I(audit['summary']['path'])==audit['summary']
    window=J(audit['device_window']['path']);assert I(audit['device_window']['path'])==audit['device_window']
    process=J(audit['source_process']['path'])
    assert window['state']=='closed' and window['ended_unix']>=process['ended_unix'] and window['CPU_admitted'] is False
    def annotate(index,row):
        return {'callback_index_zero_based':index,'callback_ordinal_one_based':index+1,
                'cohort':'warmup' if index<242 else 'measured','start_frame':index*128,'stop_frame_exclusive':(index+1)*128,
                'wall_seconds':row[0],'cpu_seconds':row[1],'wall_minus_process_CPU_seconds':row[0]-row[1],
                'wall_miss_ge_deadline':row[0]>=DEADLINE,'CPU_miss_ge_deadline':row[1]>=DEADLINE,
                'cpu_before':row[2],'cpu_after':row[3]}
    supports=[]
    for miss in audit['all_wall_or_CPU_deadline_misses']:
        source=Path(miss['raw_file']);assert H(source)==audit['raw_JSON_hashes'][source.name]
        raw=J(source);rows=raw['metadata']['callbacks'];index=miss['callback_index_zero_based']
        assert rows[index]==[miss['wall_seconds'],miss['cpu_seconds'],miss['cpu_before'],miss['cpu_after']]
        other='candidate' if miss['role']=='reference' else 'reference'
        paired=folder/f"{miss['case']}-pair{miss['pair']}-{other}.json"
        assert H(paired)==audit['raw_JSON_hashes'][paired.name]
        praw=J(paired);prows=praw['metadata']['callbacks'];indices=range(max(0,index-2),min(2290,index+3))
        supports.append({'miss':miss,'source':I(source),'neighborhood_radius_callbacks':2,
                         'own_neighbors':[annotate(n,rows[n]) for n in indices],
                         'paired_role':other,'paired_source':I(paired),'paired_same_callback_index':annotate(index,prows[index]),
                         'paired_neighbors':[annotate(n,prows[n]) for n in indices],
                         'same_index_candidate_minus_reference':{key:(rows[index][n]-prows[index][n])*(1 if miss['role']=='candidate' else -1) for n,key in enumerate(('wall_seconds','cpu_seconds'))}})
    headroom=[]
    for cid in audit['timed_cases']:
        item=audit['recomputed_comparisons'][cid];candidate=item['cohorts']['candidate']
        absolute=all(g[key] for g in item['gates'].values() for key in ('absolute_zero_misses','absolute_max_below_deadline','mean_headroom','p99_headroom'))
        comparative=all(g[key] for g in item['gates'].values() for key in ('deadline_count_no_worse','p99_no_worse','maximum_no_worse'))
        for cohort,clocks in candidate.items():
            w=clocks['wall'];c=clocks['cpu']
            headroom.append({'case':cid,'cohort':cohort,'wall_mean_ms':1000*w['mean'],'wall_p99_ms':1000*w['p99'],'wall_max_ms':1000*w['max'],
                             'wall_misses_ge_deadline':w['misses_ge_deadline'],'CPU_mean_ms':1000*c['mean'],'CPU_p99_ms':1000*c['p99'],'CPU_max_ms':1000*c['max'],
                             'CPU_misses_ge_deadline':c['misses_ge_deadline'],'wall_max_headroom_ms':1000*(DEADLINE-w['max']),
                             'all_three_cohorts_absolute_case_pass':absolute,'all_three_cohorts_comparative_case_pass':comparative})
    flags={key:summary[key] for key in ('status','timing_started','all_declared_cases_timed','cpu_admission','absolute_headroom_pass','comparative_no_increase_observed','deadline_count_no_increase_observed','deadline_count_no_increase_observed_among_timed_cases')}
    assert flags=={'status':'stopped_by_prospective_case_gate','timing_started':True,'all_declared_cases_timed':False,'cpu_admission':False,'absolute_headroom_pass':False,'comparative_no_increase_observed':False,'deadline_count_no_increase_observed':False,'deadline_count_no_increase_observed_among_timed_cases':False}
    candidate=[v for v in supports if v['miss']['role']=='candidate'];reference=[v for v in supports if v['miss']['role']=='reference']
    assert len(candidate)==1 and len(reference)==6
    value={'schema':'voxshift-twosum29-device-miss-support-v1','audit':I(audit_path),'summary':audit['summary'],'source_process':audit['source_process'],
           'nominal_callback_deadline_seconds':DEADLINE,'miss_supports':supports,'candidate_headroom_by_case_and_cohort':headroom,'actual_summary_flags':flags,
           'absolute_case_pass_count':sum(v['all_three_cohorts_absolute_case_pass'] for v in headroom if v['cohort']=='all_callbacks_including_cold'),
           'comparative_case_pass_count':sum(v['all_three_cohorts_comparative_case_pass'] for v in headroom if v['cohort']=='all_callbacks_including_cold'),
           'candidate_wall_miss_count':sum(v['miss']['wall_miss_ge_deadline'] for v in candidate),'candidate_CPU_miss_count':sum(v['miss']['cpu_miss_ge_deadline'] for v in candidate),
           'reference_wall_miss_count':sum(v['miss']['wall_miss_ge_deadline'] for v in reference),'reference_CPU_miss_count':sum(v['miss']['cpu_miss_ge_deadline'] for v in reference),
           'closed_device_window':audit['device_window'],'no_CPU_admission':True,
           'limits':['Neighbor and paired same-index rows are descriptive support from the one recorded device window, not causal controls.',
                     'CPU endpoints observe callback boundaries only. Equal endpoints do not rule out migration away and back; process CPU is not exclusive attribution to one function or thread.',
                     'No callback rerun, device call, row exclusion, threshold change, cross-window speedup or quiet-Mac claim.']}
    output=OUT/'miss-support.json';output.write_text(json.dumps(value,indent=2)+'\n')
    table=OUT/'candidate-headroom.csv'
    with table.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(headroom[0]));writer.writeheader();writer.writerows(headroom)
    print(json.dumps({'report':I(output),'headroom':I(table),'candidate_miss':candidate[0],
                      'absolute_case_pass_count':value['absolute_case_pass_count'],'comparative_case_pass_count':value['comparative_case_pass_count']},indent=2))


if __name__=='__main__':main()
