"""Index retained callback misses; no DSP or transport execution."""
from pathlib import Path
from collections import Counter, defaultdict
import hashlib
import json

OUT=Path(__file__).resolve().parents[1]
DEST=OUT/'audit'
summary_path=OUT/'summary.json'
summary=json.loads(summary_path.read_text())
plan_path=Path(summary['plan']['path']);plan=json.loads(plan_path.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rate,block,warm=plan['rate'],plan['block'],plan['warmup']
deadline=block/rate
cases={case['id']:case for case in plan['cases']}
misses=[];cpu_only=[];records={};index_hist={label:Counter() for label in ('reference','candidate')}
by_label={label:Counter() for label in ('reference','candidate')}
by_pair={label:Counter() for label in ('reference','candidate')}
for cid,case in cases.items():
    case_rows=[]
    for pair in range(6):
        for label in ('reference','candidate'):
            path=OUT/f'{cid}-pair{pair}-{label}.json'
            d=json.loads(path.read_text())
            for i,(wall,cpu) in enumerate(d['metadata']['callbacks']):
                wall_miss=wall>=deadline;cpu_miss=cpu>=deadline
                if not (wall_miss or cpu_miss):continue
                row=dict(case_id=cid,label=label,pair_index=pair,order=plan['orders'][pair],
                         absolute_callback_index_0=i,callback_number_1=i+1,
                         sample_start_0=i*block,sample_end_exclusive_0=(i+1)*block,
                         audio_time_start_ms=i*block/rate*1000,audio_time_end_ms=(i+1)*block/rate*1000,
                         cohort='cold_warmup' if i<warm else 'measured',
                         wall_ms=wall*1000,cpu_ms=cpu*1000,
                         wall_deadline_excess_us=(wall-deadline)*1e6,
                         cpu_deadline_excess_us=(cpu-deadline)*1e6,
                         wall_miss_ge_deadline=wall_miss,cpu_miss_ge_deadline=cpu_miss,
                         raw_file=path.name,raw_file_sha256=sha(path))
                if wall_miss:
                    misses.append(row);case_rows.append(row)
                    index_hist[label][i]+=1;by_pair[label][pair]+=1
                    by_label[label]['wall_misses']+=1
                    by_label[label]['cold_warmup' if i<warm else 'measured']+=1
                else:cpu_only.append(row)
                if cpu_miss:by_label[label]['cpu_misses']+=1
    records[cid]=dict(fixture=case['fixture'],source_hz=case['hz'],pitch=case['pitch'],formant=case['formant'],
                      mode=case['mode'],drive=case['drive'],
                      wall_misses={label:sum(r['label']==label for r in case_rows) for label in ('reference','candidate')},
                      misses=sorted(case_rows,key=lambda r:(r['pair_index'],r['order'].index(r['label']),r['absolute_callback_index_0'])))
clustering={}
for label,hist in index_hist.items():
    n=sum(hist.values())
    dominant=sorted(hist.items(),key=lambda x:(-x[1],x[0]))
    clustering[label]=dict(wall_miss_count=n,earliest_callback_index_0=min(hist) if hist else None,
                           latest_callback_index_0=max(hist) if hist else None,
                           distinct_callback_indices=len(hist),
                           histogram=[dict(absolute_callback_index_0=i,count=count) for i,count in sorted(hist.items())],
                           most_common=[dict(absolute_callback_index_0=i,count=count,fraction_of_label_misses=count/n) for i,count in dominant[:6]],
                           pair_counts={str(i):by_pair[label][i] for i in range(6)})
report=dict(schema='voxshift-pitch-band-retained-miss-index-v1',
            summary=dict(path=str(summary_path),sha256=sha(summary_path)),
            plan=dict(path=str(plan_path),sha256=sha(plan_path)),
            audit_source_sha256=sha(Path(__file__)),
            rate=rate,block=block,deadline_ms=deadline*1000,warmup_callbacks=warm,
            callback_index_contract='Zero-based chronological callback index since each freshly loaded/prepared run; not a wall-clock timestamp or a campaign-global counter.',
            sample_index_contract='Zero-based half-open [sample_start_0,sample_end_exclusive_0) input range, including all cold callbacks.',
            miss_rule='wall_seconds >= block/rate; CPU misses also marked independently, CPU-only rows separately retained.',
            wall_miss_rows=len(misses),cpu_only_rows=len(cpu_only),
            per_label_counts={label:dict(counts) for label,counts in by_label.items()},
            clustering=clustering,cases=records,cpu_only_misses=cpu_only,
            no_exclusions=True,
            limits=['No callback rerun; every source is retained raw JSON.',
                    'Current probe has no CPU IDs/migration trace and no tracker/model/FFT/capture events or sizes.',
                    'Callback-index clustering alone cannot identify YIN readiness, first capture/FFT, scheduler preemption, core migration, DVFS, cache or initialization cause.',
                    'No wall-minus-CPU scheduler attribution; no installed audio-device underrun counters.',
                    'Cold/warmup rows remain part of the original unchanged acceptance gate.'])
assert len(misses)==95,(len(misses),by_label)
assert by_label['reference']['wall_misses']==36 and by_label['candidate']['wall_misses']==59
assert all(r['absolute_callback_index_0']<warm for r in misses)
p=DEST/'miss-index.json';p.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(output=str(p),wall_miss_rows=len(misses),cpu_only_rows=len(cpu_only),per_label_counts=report['per_label_counts'],clustering=clustering),indent=2))
