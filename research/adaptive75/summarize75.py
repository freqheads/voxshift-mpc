"""Publish VoxShift scalar outcomes while excluding full observation payloads."""
from pathlib import Path
from collections import Counter
import argparse
import json

from dsp_lab.provenance import sha256,write_json

ROOT = Path(__file__).resolve().parents[2]
STREAMS = ('raw','selection','provisional','confirmed','selected')
BODY = ('correct_within35c_frames','wrong_over35c_frames','invalid_available_frequency_frames',
        'pitch_unavailable_on_active_frames')
GAPS = ('first_available_frame','body_truth_active_frames','body_truth_active_unavailable_frames',
        'cold_prefix_truth_active_unavailable_frames','gap_runs','gap_total_frames','gap_maximum_frames')
RESPONSE = ('event_frame','kind','stream','metric','OFF_offset_frames','ON_offset_frames')
ROLES = {'baseline':'baseline71','OFF':'proposal74','ON':'guard75'}
PRIMARY = {'weak-F0-dominant-H4-110','missing-H2-H3-110','pure-H4-physical440',
    'weak110-H4-fs48000-phase0','weak110-H4-fs48000-phase0.37',
    'weak110-to-pure440-noise0.001-fs44100-phase0',
    'weak110-to-pure440-noise0.001-fs44100-phase0.37',
    'weak110-to-pure440-noise0.001-fs48000-phase0',
    'weak110-to-pure440-noise0.001-fs48000-phase0.37',
    'pure400-fs44100-phase0.37','pure-1000-fs44100-phase0','pure-1000-fs48000-phase0'}


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path.relative_to(ROOT)),sha256=sha256(path),bytes=path.stat().st_size)


def build(run):
    result_path = run/'result.json'
    result = json.loads(result_path.read_text())
    plan_path = Path(result['plan']['path'])
    assert identity(plan_path)['sha256'] == result['plan']['sha256']
    plan = json.loads(plan_path.read_text())
    assert plan['cohort']=='full' and len(plan['fixtures'])==154 and plan['captures']==924
    assert result['complete_cohort'] and result['captures_completed'] == plan['captures']
    assert len(result['cases']) == plan['case_FP_cells']
    cases = []
    pure = {name:Counter() for name in ('baseline71','proposal74')}
    wrong = {}
    for pointer in result['cases']:
        path = Path(pointer['case_file'])
        assert identity(path)['sha256'] == pointer['case_identity']['sha256']
        case = json.loads(path.read_text())
        roles = {ROLES[row['role']]:row for row in case['roles']}
        on = roles['guard75']
        for name in ('baseline71','proposal74'):
            if on['absolute_pure_null']['applicable']:
                before,after = roles[name]['absolute_pure_null']['passed'],on['absolute_pure_null']['passed']
                pure[name][('beforePASS' if before else 'beforeFAIL')+'/'+('afterPASS' if after else 'afterFAIL')] += 1
        row = dict(id=case['id'],FP=case['FP'],rate=case['input']['rate'],kind=case['input']['kind'],
            source_Float32_sha256=case['input']['source_Float32_sha256'],truth_Float64_sha256=case['input']['truth_Float64_sha256'],
            raw_case=identity(path),
            body_counts={name:{stream:[r['quality']['streams'][stream]['body'][field] for field in BODY]
                              for stream in STREAMS} for name,r in roles.items()},
            truth_active_gaps={name:{stream:[r['gaps'][stream]['truth_active_quality'][field] for field in GAPS]
                                    for stream in ('selected','confirmed')} for name,r in roles.items()},
            absolute_pure_null_applicable=on['absolute_pure_null']['applicable'],
            absolute_pure_null_passed={name:r['absolute_pure_null']['passed'] for name,r in roles.items()},
            joint_passed={ROLES[name]:case['joint_vs_'+name]['passed'] for name in ('baseline','OFF')},
            joint_mask_failures={ROLES[name]:case['joint_vs_'+name]['mask_failures'] for name in ('baseline','OFF')},
            response_failures={ROLES[name]:[[r[field] for field in RESPONSE]
                for r in case['joint_vs_'+name]['response_gate']['failures']] for name in ('baseline','OFF')},
            gap_failed_checks=[name for name,passed in case['gap_gate']['checks'].items() if not passed],
            guard_counts=on['metadata']['guard_diagnostics'],
            proposal71_counts=on['metadata']['diagnostics'],
            proposal74_counts=on['metadata']['extension_diagnostics'],
            guard_multiple_counts=on['metadata']['guard_period_multiple_proposals'],
            guard_protocol_passed=on['guard_gate']['passed'],
            fullfield_sha256={name:r['complete_fullfield_sha256'] for name,r in roles.items()},
            complete_curve_sha256=on['complete_curve_sha256'])
        cases.append(row)
        totals = wrong.setdefault(case['FP'],{name:Counter() for name in ROLES.values()})
        for name,r in roles.items():
            for stream in ('selection','confirmed','selected'):
                totals[name][stream] += r['quality']['streams'][stream]['body']['wrong_over35c_frames']
    roots = [Path(result['owned_workspace']),*[Path(p['owned_workspace']) for p in result['cases']]]
    assert all(not root.exists() for root in roots)
    labels = Counter(row['label'] for row in result['failures'])
    critical = sum(bool(row['critical']) for row in result['failures'])
    origins = json.loads(Path(plan['header_origins']['path']).read_text())
    assert len(origins['headers']) == 66 and origins['whole_tree_published_commit'] is None
    summary = dict(schema='voxshift-adaptive75-public-rejection-summary-v1',
        status='complete_fixed_rejection_screen',protocol_passed=critical==0,quality_acceptance=not result['failures'],
        production_acceptance=False,renderer_called=False,private_audio=False,device=False,CPU_timing=False,
        counts=dict(fixtures=len(plan['fixtures']),FP_policies=[r['id'] for r in plan['FP']],builds=len(result['builds']),
            captures=result['captures_completed'],case_FP_cells=len(cases),checks=len(result['checks']),
            critical_failures=critical,failed_quality_checks=len(result['failures'])-critical,failed_check_labels=dict(labels),
            applicable_null_cells=sum(pure['baseline71'].values()),runtime_roots_verified_absent=len(roots)),
        absolute_pure_null_buckets={name:dict(counts) for name,counts in pure.items()},
        wrong_body_frames_by_FP_and_stream={fp:{name:dict(streams) for name,streams in role.items()} for fp,role in wrong.items()},
        wrong_totals_are_frame_sums_not_distinct_events_or_audio_dropouts=True,
        body_count_columns=list(BODY),truth_active_gap_columns=list(GAPS),response_failure_columns=list(RESPONSE),
        guard_observation_limit='Scores and restoration snapshots are producer observations checked against public source clocks, original earliest lag, decisions and counters; sinc samples and earliest fitted period are not independently recomputed.',
        primary=[r for r in cases if r['id'] in PRIMARY],cases=cases,
        provenance=dict(plan=identity(plan_path),result=identity(result_path),header_origins=identity(plan['header_origins']['path']),
            shared_header_composition=origins,composition_id=plan['shared_composition_id'],
            tools=plan['tools'],source_header=identity(ROOT/'research/adaptive75/src/AdaptiveVoiceTracker.h'),
            probe=identity(ROOT/'research/adaptive75/probe75.cpp'),runner=identity(ROOT/'research/adaptive75/qualify75.py'),
            audit=identity(ROOT/'research/adaptive75/audit75.py'),summarizer=identity(__file__),
            shared_contract_summary=identity(ROOT/'evidence/adaptive75/shared-contracts01/summary.json')),
        historical_origin_correction=plan['historical_origin_correction'],
        initial_focused17_executed=False,
        limitations=['All quality failures remain false; improved aggregate counts cannot cancel per-frame or genuine-change regressions.',
            'The guard cannot advance an unchanged71/74proposal and may inherit its32-frame confirmation availability loss.',
            'No physical interpolation or period-uncertainty certificate; 1e-6 and sparse-reference energy thresholds are declared engineering policy.',
            'No complete-engine, vocal/listening, format, ARM/MPC, concurrent-project callback, CPU/deadline or production acceptance.',
            'Raw plans/cases and failed setup records remain local; generated traces, curves, JSONL and executables were removed.'])
    for filename in ('cleanup-receipt.json','ended-preparation-cleanup.json'):
        if (run/filename).exists():
            summary['provenance'][filename.removesuffix('.json').replace('-','_')] = identity(run/filename)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,default=ROOT/'evidence/adaptive75/qualification-run01')
    parser.add_argument('--output',type=Path,default=ROOT/'evidence/adaptive75/summary.json')
    args = parser.parse_args()
    summary = build(args.run.resolve())
    encoded = json.dumps(summary,allow_nan=False)
    assert not any(prefix in encoded for prefix in ('/Users/','/private/','/Volumes/'))
    write_json(args.output,summary)
    print(json.dumps(identity(args.output)))


if __name__ == '__main__':
    main()
