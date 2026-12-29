"""Post-run scalar categorization only; no source compilation or audio reads."""
from pathlib import Path
import json
import sys
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / 'evidence/adaptive72/engine-run01'
RESULT = RUN / 'result.json'
RESULT_SHA = '9ed1337e8eded5f99998c7b5acc74de5603d333cc9c4e6f8f17a41a158a90e50'
PAYLOADS = ('complete_PCM_sha256', 'all169_sha256', 'current_tables_sha256',
            'current_tables_bytes', 'raw_sidecar_sha256', 'raw_sidecar_bytes')
TRACKER_STREAMS = ('raw_YIN', 'near_global_selection', 'provisional', 'confirmed', 'selected')
COUNTERS = ('render_eligibility_withdrawals', 'model_valid_withdrawals', 'current_model_active_withdrawals',
    'render_eligible_frames', 'model_valid_frames', 'current_model_active_frames',
    'correct_confirmed_within35c_below_floor_frames', 'correct_confirmed_below_floor_and_model_inactive_frames',
    'release_weight_positive_while_current_model_inactive_frames',
    'nonzero_periodic_stem_while_current_model_inactive_frames')


def need(value, message):
    if not value:
        raise ValueError(message)


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def main():
    need(sys.flags.isolated and sys.dont_write_bytecode, 'Use -I -B')
    need(sha256(RESULT) == RESULT_SHA, 'Sealed72 result changed')
    report = json.loads(RESULT.read_text())
    need(report['passed'] and report['complete_cohort'] and report['captures_completed'] == 224,
         'Complete protocol cohort required')
    rows, roots = [], [Path(report['owned_workspace'])]
    for pointer in report['cases']:
        path = Path(pointer['case_file'])
        need(identity(path) == pointer['case_identity'], 'Sealed case changed')
        case = json.loads(path.read_text())
        roles = {row['role']: row for row in case['roles']}
        off, on = (roles[name] for name in ('OFF-TRACE1', 'ON-TRACE1'))
        need(off['protected169_sha256'] == on['protected169_sha256'], 'Raw tracker/evidence fields changed')
        need(all(off['quality_descriptive']['streams'][s] == on['quality_descriptive']['streams'][s]
                 for s in TRACKER_STREAMS), 'Tracker descriptive streams changed')
        a, b = (role['render_boundary_descriptive']['configured_entry_observations'] for role in (off, on))
        comparisons = {name: dict(OFF=a[name], ON=b[name], ON_minus_OFF=b[name] - a[name]) for name in COUNTERS}
        pair = dict(id=case['id'], FP=case['FP'], case=identity(path),
            OFF_ON_payload_exact={key: off[key] == on[key] for key in PAYLOADS},
            upstream_tracker_protected_exact=True, all5_tracker_descriptive_streams_exact=True,
            parent71_ON_literal_exact=roles['literal-TRACE1']['parent71_ON_baseline_exact']['passed'],
            entry_observation_counters=comparisons,
            actual_prepared_release_hz=on['metadata']['actual_prepared_render_release_hz'],
            legitimate_below_entry_retained_frames=on['render_boundary_descriptive'][
                'eligible_retained_below_entry_after_previous_eligibility_frames'],
            model_carrier={label: role['quality_descriptive']['streams']['model_carrier']['whole_transport']
                           for label, role in (('OFF', off), ('ON', on))},
            all_events_model_carrier=[dict(event={key: value for key, value in before.items() if key != 'streams'},
                OFF=before['streams']['model_carrier'], ON=after['streams']['model_carrier'])
                for before, after in zip(off['quality_descriptive']['events'], on['quality_descriptive']['events'])],
            complete_transport_raw_levels={label: role['quality_descriptive']['raw_levels']
                                           for label, role in (('OFF', off), ('ON', on))},
            event_local_transient_amplitudes_measured=False)
        rows.append(pair)
        roots.append(Path(case['owned_workspace']))
    need(len(rows) == 56 and len(roots) == 57 and all(not path.exists() for path in roots),
         'Full56 cells and cleanup of all57 runtime workspaces required')
    summary = dict(schema='voxshift-adaptive72-postrun-scalar-categorization-v1', result=identity(RESULT),
        recipe=identity(__file__), method='Copy exact saved OFF/ON scalar fields and payload hashes; counter delta is ON minus OFF. No audio/trace reads, fitting, new thresholds or capture.',
        cases=rows, cells=56,
        counts=dict(complete_PCM_exact_cells=sum(row['OFF_ON_payload_exact']['complete_PCM_sha256'] for row in rows),
            all169_exact_cells=sum(row['OFF_ON_payload_exact']['all169_sha256'] for row in rows),
            current_tables_exact_cells=sum(row['OFF_ON_payload_exact']['current_tables_sha256'] for row in rows),
            raw_sidecar_exact_cells=sum(row['OFF_ON_payload_exact']['raw_sidecar_sha256'] for row in rows),
            fewer_current_model_withdrawal_cells=sum(row['entry_observation_counters']['current_model_active_withdrawals']['ON_minus_OFF'] < 0 for row in rows),
            equal_current_model_withdrawal_cells=sum(row['entry_observation_counters']['current_model_active_withdrawals']['ON_minus_OFF'] == 0 for row in rows),
            more_current_model_withdrawal_cells=sum(row['entry_observation_counters']['current_model_active_withdrawals']['ON_minus_OFF'] > 0 for row in rows)),
        configured_entry_hz=110, entry_observation_counter_names_refer_to_entry_not_release=True,
        model_carrier_availability='Existing actual current-model mask; extra active/correct/wrong frames do not prove a listening result.',
        protocol_and_safety_passed=True, tracker71_failed_gates_overridden=False,
        listening_acceptance=False, CPU_timing=False, production_acceptance=False,
        arithmetic_seams_and_eligible110_to_below_release_transition='UNRUN',
        dense_payloads_retained=False, no_new_capture=True)
    out = RUN / 'scalar-categorization.json'
    cleanup = RUN / 'cleanup-receipt.json'
    need(not out.exists() and not cleanup.exists(), 'Fresh scalar/cleanup records required')
    write_json(out, summary)
    write_json(cleanup, dict(schema='voxshift-adaptive72-runtime-cleanup-v1', result=identity(RESULT),
        analysis_recipe=identity(__file__), runtime_workspaces=57,
        roots=[dict(path=str(path), exists=path.exists()) for path in roots],
        all_runtime_roots_removed=True, plan_freeze_retained='Prepared source copies remain for root-owned post-validation cleanup; no active runtime dependency.',
        no_process_or_capture_started=True))
    print(json.dumps(dict(summary=identity(out), cleanup=identity(cleanup), counts=summary['counts']), indent=2))


if __name__ == '__main__':
    main()
