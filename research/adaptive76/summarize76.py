"""Publish bounded scalar findings from completed76, without dense query data."""
from pathlib import Path
from collections import Counter
import importlib.util
import json
import math
import sys

from dsp_lab.provenance import sha256, write_json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OWN=ROOT/'evidence/adaptive76'
RESULT=OWN/'diagnostic-run01/result.json'
EXPECTED_RESULT='252102063575792bf0cf8cdf6ba3cd9ed4c738ad4cc6c2540cbbd3c7a25cc8da'


def need(ok,message):
    if not ok:raise ValueError(message)


def identity(path):
    path=Path(path);return dict(path=str(path.relative_to(ROOT)),sha256=sha256(path),bytes=path.stat().st_size)


def counts(cases):
    classes=Counter();contrasts={};statuses={}
    for case in cases:
        f=case['findings'];classes.update(f['classes'])
        for name,row in f['contrasts'].items():contrasts.setdefault(name,Counter()).update(row)
        for name,row in f['status_counts'].items():statuses.setdefault(name,Counter()).update(row)
    return dict(classes=dict(classes),contrasts={k:dict(v) for k,v in contrasts.items()},statuses={k:dict(v) for k,v in statuses.items()})


def intersection_bounds(row,category,mode='pair_count_rms'):
    veto=row.get('veto_'+category,0);accept=row.get('accept_'+category,0)
    keep=row.get(category+'_'+mode+'_would_keep',0)
    return dict(actual_vetoes=veto,actual_accepts=accept,alternative_total_keeps=keep,
        alternative_keeps_among_actual_vetoes_lower=max(0,keep-accept),
        alternative_keeps_among_actual_vetoes_upper=min(veto,keep))


def witness(w):
    fields=('frame','truth_hz','category','original_disposition','proposed_by71','earliest_hz','proposed_hz',
        'earliest_period','proposed_long_period','derived_short_period','support_source_frame_interval',
        'authored_events_in_support','support_event_is_not_filtered_stationarity_certificate','alternatives')
    result={key:w[key] for key in fields}
    result['original_age_quarter_score_ratios']=[q['normalized_short']/q['normalized_long']
        if q['normalized_long'] not in (None,0.) else None for q in w['chronological_age_quarters']]
    result['quarter_ratios_are_correlated_descriptive_evidence']=True
    return result


def main():
    need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B')
    need(sha256(RESULT)==EXPECTED_RESULT,'Sealed76result changed')
    result=json.loads(RESULT.read_text())
    need(result['complete_cohort'] and result['passed'] and result['tracker_captures_completed']==result['replays_completed']==62
        and result['proposals_completed']==48488 and result['owned_workspace_removed'],'Complete unchanged76 control run required')
    cases=[]
    for pointer in result['cases']:
        path=Path(pointer['case_file']);actual=dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)
        need(actual==pointer['case_identity'] and pointer['owned_workspace_removed'] and not Path(pointer['owned_workspace']).exists(),
            'Case identity/runtimecleanup changed')
        case=json.loads(path.read_text());need(case['archive_bridge_passed'] and case['findings']['original32_and_earliest_independent_exact'],
            'Exact control failed')
        cases.append(case)
    aggregate=counts(cases)
    per_case=[];counterexamples=[]
    for case in cases:
        f=case['findings'];row=dict(id=case['id'],FP=case['FP'],rate=case['input']['rate'],kind=case['input']['kind'],
            source_Float32_sha256=case['input']['source_Float32_sha256'],
            truth_Float64_sha256=case['input']['truth_Float64_sha256'],classes=f['classes'],
            contrasts=f['contrasts'],statuses=f['status_counts'],proposals=f['proposals'],
            tap_accumulations=f['tap_accumulations'],raw_case=identity(Path(next(p['case_file'] for p in result['cases']
                if p['id']==case['id'] and p['FP']==case['FP']))))
        row['nested63_false_veto_intersection_bounds']=intersection_bounds(f['contrasts']['nested63'],'long_correct_earliest_wrong')
        row['nested63_correct_veto_intersection_bounds']=intersection_bounds(f['contrasts']['nested63'],'earliest_correct_long_wrong')
        row['witnesses']=[witness(w) for w in f['witnesses']]
        for w in row['witnesses']:
            if w['original_disposition']==2 and w['category']=='earliest_correct_long_wrong' and w['alternatives']['nested63']['hypothetical_keep_pair_count_rms']==1.:
                counterexamples.append(dict(id=case['id'],FP=case['FP'],raw_case=row['raw_case'],**w))
        per_case.append(row)
    need(len(counterexamples)==6,'All six retained prospective77 counterexamples required')
    hypothesis78=ROOT/'research/adaptive78/HYPOTHESIS.md'
    need(sha256(hypothesis78)=='40cf14cad18035018038bcc33a42e9a17706f9016b5f648141aa536017d44a33',
        'Fixed independently declared78 hypothesis changed')
    posthoc78=[];positive78=[]
    for case in cases:
        for w in case['findings']['witnesses']:
            if w['original_disposition']!=2:continue
            youngest=w['chronological_age_quarters'][0]
            younger_passes=(youngest['reference_energy']>8.e-10 and youngest['normalized_short']>1.e-6
                and youngest['normalized_short']>4.*youngest['normalized_long'])
            nested_passes=w['alternatives']['nested63']['hypothetical_keep_pair_count_rms']==1.
            if not (younger_passes and nested_passes):continue
            row=dict(id=case['id'],FP=case['FP'],frame=w['frame'],category=w['category'],truth_hz=w['truth_hz'],
                earliest_hz=w['earliest_hz'],proposed_hz=w['proposed_hz'],youngest8=youngest,
                nested63=w['alternatives']['nested63'],authored_events_in_support=w['authored_events_in_support'])
            if w['category']=='earliest_correct_long_wrong':posthoc78.append(row)
            elif w['category']=='long_correct_earliest_wrong':positive78.append(row)
    need(len(posthoc78)==2 and all(row['frame']==28962 for row in posthoc78),'Both retained78 counterexamples required')
    both_floors_identical=all(row.get(cat+'_pair_count_rms_would_keep',0)==row.get(cat+'_literal32_sum_would_keep',0)
        for name,row in aggregate['contrasts'].items()
        for cat in ('long_correct_earliest_wrong','earliest_correct_long_wrong','both_correct','both_wrong','inactive_truth'))
    cleanup_path=OWN/'cleanup-receipt.json';cleanup=json.loads(cleanup_path.read_text())
    need(cleanup['status']=='complete' and cleanup['exports_removed'] and cleanup['runtime_roots_absent']
        and cleanup['files']==101,'Ended export cleanup must be verified')
    summary=dict(schema='voxshift76-unchanged75-offline-diagnostic-summary-v1',
        status='complete_exact_controls_prospective63_rescue_has_counterexamples',
        tracker_changed=False,production_acceptance=False,quality_acceptance=False,renderer_called=False,
        private_audio=False,device=False,CPU_timing=False,
        counts=dict(builds=4,tracker_captures=62,offline_replays=62,case_FP_cells=62,fixtures=31,
            proposals=48488,tap_accumulations=2158621824,elapsed_seconds=result['elapsed_seconds'],
            exact_archived_trace_curve_guard_metadata_bridges=62,independent_original_and_earliest_controls=48488),
        aggregate=aggregate,by_FP={fp:counts([case for case in cases if case['FP']==fp]) for fp in ('production','off')},
        nested63_overall_false_veto_intersection_bounds=intersection_bounds(aggregate['contrasts']['nested63'],'long_correct_earliest_wrong'),
        prospective77_rejected=True,prospective77_minimum_known_new_wrong_publications=6,
        prospective77_counterexamples=counterexamples,all_retained_energy_floor_keep_marginals_identical=both_floors_identical,
        posthoc78=dict(hypothesis=identity(hypothesis78),status='rejected_from_existing_retained_witnesses_no_new_capture',
            independent_holdout=False,source_selection_tuned=False,new_tracker_run=False,
            known_wrong_rescues=posthoc78,retained_positive_examples_count=len(positive78),
            rule='Original75 residual veto only: youngest8 original references must passE>8e-10,Es>1e-6,Es>4El,then nested63 same per-pair RMS predicate'),
        interpretation=dict(marginals='Alternative keep counters are grouped by truth category but not jointly by actual-veto versus actual-accept. Exact overall rescue/regression intersections were not retained; public bounds and direct retained witnesses are used instead.',
            false_veto='Long proposal correct and earliest restored selection wrong at current authored truth frame, within35cents.',
            counterexamples='Six specific actual correct-veto publications, two FP policies, would keep the wrong approximately110Hz proposal after physical F0 changes to440Hz.',
            offsets='Fixed ±0.25/±0.5 sample coupled long-period contrasts on32 references; not a fit or tuned correction.',
            event='Source-event inclusion in tap support is descriptive, not proof of filtered stationarity or an online event detector.',
            no_latency_claim='Pitch estimate publications, not measured audible samples/dropouts, callbacks or added output delay.'),
        cases=per_case,provenance=dict(plan=identity(Path(result['plan']['path'])),result=identity(RESULT),
            runner=identity(HERE/'diagnose76.py'),replay_source=identity(HERE/'replay76.cpp'),summarizer=identity(Path(__file__)),
            source75=identity(ROOT/'research/adaptive75/src/AdaptiveVoiceTracker.h'),probe75=identity(ROOT/'research/adaptive75/probe75.cpp')),
        cleanup=dict(all_63_runtime_roots_removed=True,dense_transport_retained=False,ended_freeze_exports_removed=True,
            removed_files=cleanup['files'],removed_bytes=cleanup['bytes'],receipt=identity(cleanup_path),
            executed_prospective_README=identity(OWN/'diagnostic-plan01/README.executed.md'),
            executed_pre_capture_test=identity(OWN/'diagnostic-plan01/test_diagnose76.executed.py')))
    write_json(OWN/'summary.json',summary)
    print(json.dumps(identity(OWN/'summary.json')))


if __name__=='__main__':main()
