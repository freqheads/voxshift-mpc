"""Publish only scalar outcomes from the completed fixed Adaptive74 screen."""
from pathlib import Path
from collections import Counter
import argparse
import json

from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
OWN = ROOT/'evidence/adaptive74'
STREAMS = ('raw','selection','provisional','confirmed','selected')
BODY_FIELDS = ('correct_within35c_frames','wrong_over35c_frames',
               'invalid_available_frequency_frames','pitch_unavailable_on_active_frames')
GAP_FIELDS = ('first_available_frame','body_truth_active_frames','body_truth_active_unavailable_frames',
              'cold_prefix_truth_active_unavailable_frames','gap_runs','gap_total_frames','gap_maximum_frames')
RESPONSE_FIELDS = ('event_frame','kind','stream','metric','OFF_offset_frames','ON_offset_frames')


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path.relative_to(ROOT)),sha256=sha256(path),bytes=path.stat().st_size)


def build():
    run = OWN/'qualification-run02'
    result_path = run/'result.json'
    result = json.loads(result_path.read_text())
    plan_path = OWN/'qualification-plan03/plan.json'
    plan = json.loads(plan_path.read_text())
    assert result['complete_cohort'] and result['captures_completed'] == 924 and len(result['cases']) == 308
    cleanup = json.loads((run/'cleanup-receipt.json').read_text())
    assert cleanup['all_runtime_roots_absent'] and cleanup['runtime_roots_count'] == 309
    cases = []
    null_buckets = Counter()
    joint_failure_cells = response_failure_cells = active_cells = inert_cells = 0
    failure_map = {}
    for row in result['failures']:
        failure_map.setdefault((row['id'],row['FP']),[]).append(row['label'])
    prior = {(row['id'],row['FP']) for row in plan['original71_failed_joint_cells']}
    prior_rows = []
    primary_rows = []
    for pointer in result['cases']:
        case_path = Path(pointer['case_file'])
        assert identity(case_path)['sha256'] == pointer['case_identity']['sha256']
        case = json.loads(case_path.read_text())
        baseline,on = case['roles'][0],case['roles'][2]
        counts = on['metadata']['extension_diagnostics']
        active_cells += counts['accepted_publications'] > 0
        inert_cells += counts['accepted_publications'] == 0
        joint_failure_cells += not case['joint']['passed']
        response_failure_cells += not case['joint']['response_gate']['passed']
        bnull,onull = baseline['absolute_pure_null'],on['absolute_pure_null']
        if bnull['applicable']:
            bucket = ('baselinePASS' if bnull['passed'] else 'baselineFAIL')+'/'+('ONPASS' if onull['passed'] else 'ONFAIL')
            null_buckets[bucket] += 1
        row = dict(id=case['id'],FP=case['FP'],rate=case['input']['rate'],kind=case['input']['kind'],
            source_Float32_sha256=case['input']['source_Float32_sha256'],
            truth_Float64_sha256=case['input']['truth_Float64_sha256'],raw_case=identity(case_path),
            extension_counts=[counts[name] for name in plan['extension_diagnostic_names']],
            original6_counts=on['metadata']['diagnostics'],
            body_counts={role:{name:[r['quality']['streams'][name]['body'][field] for field in BODY_FIELDS]
                              for name in STREAMS} for role,r in (('baseline',baseline),('ON',on))},
            truth_active_gaps={role:{name:[r['gaps'][name]['truth_active_quality'][field] for field in GAP_FIELDS]
                                    for name in ('selected','confirmed')}
                               for role,r in (('baseline',baseline),('ON',on))},
            absolute_pure_null_applicable=bnull['applicable'],baseline_absolute_pure_null_passed=bnull['passed'],
            ON_absolute_pure_null_passed=onull['passed'],joint_passed=case['joint']['passed'],
            joint_mask_failures=case['joint']['mask_failures'],
            response_failures=[[r[field] for field in RESPONSE_FIELDS] for r in case['joint']['response_gate']['failures']],
            gap_failed_checks=[name for name,passed in case['gap_gate']['checks'].items() if not passed],
            failed_check_labels=failure_map.get((case['id'],case['FP']),[]),
            extension_protocol_passed=on['extension_gate']['passed'],
            fullfield_sha256={role:r['complete_fullfield_sha256'] for role,r in (('baseline',baseline),('ON',on))},
            curve_sha256=on['complete_curve_sha256'])
        if (case['id'],case['FP']) in prior:
            prior_rows.append(dict(id=case['id'],FP=case['FP'],joint_passed=case['joint']['passed']))
        if 'primary48_nonvacuity' in case or 'primary_noisy_gap_benefit' in case:
            record = dict(id=case['id'],FP=case['FP'],accepted=counts['accepted_publications'],
                numeric_nonvacuity_or_gap_benefit=case.get('primary48_nonvacuity',case.get('primary_noisy_gap_benefit')),
                strict_joint_passed=case['joint']['passed'],strict_gap_and_unavailable_passed=case['gap_gate']['passed'],
                strict_combined_acceptance=case['joint']['passed'] and case['gap_gate']['passed'],
                body_counts=row['body_counts'],truth_active_gaps=row['truth_active_gaps'])
            primary_rows.append(record)
        cases.append(row)
    assert len(prior_rows) == 12 and all(not row['joint_passed'] for row in prior_rows)
    assert not any(row['critical'] for row in result['failures'])
    return dict(schema='voxshift-adaptive74-public-rejection-summary-v1',
        status='complete_fixed_cohort_quality_rejected',protocol_passed=True,quality_acceptance=False,
        production_acceptance=False,CPU_timing=False,listening_acceptance=False,device=False,renderer_called=False,
        counts=dict(fixtures=154,FP_policies=['production','off'],builds=6,case_FP_cells=308,captures=924,
            checks=len(result['checks']),critical_failures=0,failed_quality_checks=len(result['failures']),
            failed_check_labels=dict(Counter(row['label'] for row in result['failures'])),
            joint_failure_cells=joint_failure_cells,response_failure_cells=response_failure_cells,
            extension_active_cells=active_cells,inert_exact_cells=inert_cells,runtime_roots_absent=309,
            independent_truth_mask_gap_tests=6,independent_JSON_metadata_tests=2),
        harness_elapsed_seconds=result['elapsed_seconds'],harness_elapsed_is_not_CPU_timing=True,
        absolute_pure_null_buckets=dict(null_buckets),original71_transition_quality_passed=False,
        original71_transition_failures=prior_rows,
        precision='Original6 counters exact PERFRAME; all original71 accepted lag/period/Hz/confidence retained at winning publications. New13 final counts/reset/partitions and actual added-rerank totals checked; publication-only placement source-reviewed, not runtime per-publication cadence-proven.',
        gap_definition='Quality mask=(frame<body_frames)&(truth>0)&(frame>=first_available)&!available. Contiguous masked runs break at inactive truth. Coldprefix and appendedtail separate. Legacy73 interval0..body output retained locally as descriptive only. Evidence gaps are not audio silence or callback misses.',
        absolute_body_columns=list(BODY_FIELDS),truth_active_gap_columns=list(GAP_FIELDS),
        extension_diagnostic_columns=plan['extension_diagnostic_names'],response_failure_columns=list(RESPONSE_FIELDS),
        primary=primary_rows,cases=cases,
        provenance=dict(plan=identity(plan_path),result=identity(result_path),cleanup=identity(run/'cleanup-receipt.json'),
            ended_preparation_cleanup=identity(run/'ended-preparation-cleanup.json'),
            runner=identity(ROOT/'research/adaptive74/qualify74.py'),summarizer=identity(__file__),
            candidate=identity(ROOT/'research/adaptive74/src/AdaptiveVoiceTracker.h'),
            metadata_observer=identity(ROOT/'research/adaptive74/probe74.cpp'),
            baseline_tracker=identity(ROOT/'research/adaptive71/src/AdaptiveVoiceTracker.h'),
            tools_commit=plan['tools']['source_commit'],runtime_commit=plan['runtime_source_commit']),
        prior_incomplete_attempt=dict(plan=identity(OWN/'qualification-plan02/plan.json'),result=identity(OWN/'qualification-run01/result.json'),
            original_runner=identity(ROOT/'research/adaptive74/history/qualify74.plan02.py'),
            partial_case=identity(OWN/'qualification-run01/production-sine-65.json'),
            cleanup=identity(OWN/'qualification-run01/failure-cleanup-receipt.json'),
            completed_captures=3,saved_detailed_roles=['baseline','OFF'],ON_detail_saved=False,
            retained_ON='Completion ledger and protocol/quality checks, including failed absolute-null gate. Detailed ON row failed JSON serialization and was not reconstructed or backfilled.',
            repair='Two NumPy equality booleans converted to builtin bool for JSON only; separate source-bound independent review and release preceded complete run02. DSP/source policy/fixtures/thresholds unchanged.',
            original_attempt_remains_incomplete=True),
        limitations=['All486failedqualitychecks and all12earlier transition failures remain failures.',
            'Preserving original71 winners does not force downstream confirmation history to remain equal after additional accepted publications.',
            'Pure-tone baseline errors are separate from candidate newlywrong/lostcorrect masks; inactive periods and coldprefix cannot be favorable exclusions.',
            'No threshold, bounds, confidence, history, queue or renderer changes; no post-capture factor tuning.',
            'No complete-engine, vocal/listening, ARM/MPC, concurrent-project callback, CPU/deadline, audio-latency or production acceptance.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=OWN/'summary.json')
    args = parser.parse_args()
    summary = build()
    encoded = json.dumps(summary,allow_nan=False)
    assert len(json.loads(encoded)['cases']) == 308
    assert not any(prefix in encoded for prefix in ('/Users/','/private/','/Volumes/'))
    write_json(args.output,summary)
    print(json.dumps(identity(args.output)))


if __name__ == '__main__':
    main()
