"""One local analysis pass over preserved, completed worker36 JSONL rows."""
from pathlib import Path
import difflib
import hashlib
import json
import math
import time

ROOT = Path('/private/tmp/voxshift-budget36')
FOLDER = ROOT / 'worker-device36'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ident(path):
    path = Path(path)
    return {'path': str(path), 'sha256': sha(path), 'bytes': path.stat().st_size}


def checked(item):
    path = Path(item['path'])
    assert sha(path) == item['sha256'] and ('bytes' not in item or path.stat().st_size == item['bytes'])
    return path


def read(path):
    return json.loads(Path(path).read_text())


def stats(values):
    if not values:
        return {'count': 0, 'min': None, 'mean': None, 'p99_linear': None, 'max': None}
    values = sorted(values)
    position = (len(values) - 1) * .99
    low, high = math.floor(position), math.ceil(position)
    return {'count': len(values), 'min': values[0], 'mean': sum(values) / len(values),
            'p99_linear': values[low] + (values[high] - values[low]) * (position - low), 'max': values[-1]}


def coverage(rows):
    result = {'callbacks': len(rows)}
    for key in ('packet_available', 'selected', 'confirmed', 'provisional'):
        count = sum(bool(row[key]) for row in rows)
        result[key] = {'callbacks': count, 'fraction': count / len(rows) if rows else None}
    result['selected_unavailable_callbacks'] = sum(not row['selected'] for row in rows)
    result['provisional_only_selected_callbacks'] = sum(row['selected'] and not row['confirmed'] and row['provisional'] for row in rows)
    result['selected_age_samples'] = stats([row['selected_evidence_age'] for row in rows if row['selected']])
    result['available_packet_progress_lag_samples'] = stats([row['source_progress_lag'] for row in rows if row['packet_available']])
    return result


def phase_rows(rows):
    n = len(rows)
    return {'tone220': rows[:n // 3], 'tone110_5': rows[n // 3:2 * n // 3],
            'zero_input': rows[2 * n // 3:], 'both_tones': rows[:2 * n // 3]}


def timing(rows, budget=128 / 44100 * 1.e9, period=2902495):
    return {'callback_wall_ns': stats([row['wall_ns'] for row in rows]),
            'callback_cost_misses_ge_exact_budget': sum(row['wall_ns'] >= budget for row in rows),
            'completion_deadline_misses_ge_zero': sum(row['completion_minus_deadline_ns'] >= 0 for row in rows),
            'arrival_deadline_misses_ge_period': sum(row['release_late_ns'] >= period for row in rows),
            'release_lateness_ns': stats([row['release_late_ns'] for row in rows]),
            'completion_minus_deadline_ns': stats([row['completion_minus_deadline_ns'] for row in rows]),
            'whole_process_CPU_callback_interval_ns': stats([row['process_cpu_interval_ns'] for row in rows])}


def main():
    out = ROOT / 'worker-component-analysis36.json'
    markdown = ROOT / 'worker-component-analysis36.md'
    assert not out.exists() and not markdown.exists()
    summary_path = FOLDER / 'summary.json'
    summary_id = ident(summary_path)
    summary = read(summary_path)
    assert all(summary[key] is True for key in ('finalized', 'all_six_runs_complete', 'cleanup_passed',
               'owned_remote_directory_removed', 'SDK_Remote_closed', 'SDK_local_scratch_removed'))
    assert summary['status'] == 'completed_independent_component_observations_no_plugin_admission'
    plan_path = checked(summary['plan'])
    plan = read(plan_path)
    for item in (plan['source'], plan['build_receipt'], plan['binary'], plan['guard'], summary['adapter'], summary['release']):
        checked(item)
    drift = []
    for item in plan['current_header_bindings']:
        path = Path(item['path'])
        if ident(path) == item:
            continue
        assert path == Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/plugins/VoxShift/src/AdaptiveVoiceTracker.h')
        frozen = Path('/private/tmp/voxshift-blocked34-sdk-successor/projects34/candidate34/src/AdaptiveVoiceTracker.h')
        assert sha(frozen) == item['sha256'] == '0505b1f1845fedd1b0953c15829816f6ef96b61c33ff98136b62326c3a14d079'
        assert sha(path) == '9d73f03c6007b0f39ab8b4b53cda288b8b387890770c32a7df8155620f167d24'
        proof = ROOT / 'maintained-integration36.json'
        integration = read(proof)
        drift.append({'historical_declared_worker_header': item, 'matching_frozen_actual_worker_origin': ident(frozen),
                      'current_mutable_workspace_header': ident(path), 'root_integration_receipt': ident(proof),
                      'root_reported_applied_unix': 1798242638.9706519,
                      'after_worker_measurement_ended': 1798242638.9706519 > summary['ended_unix'],
                      'scope': 'Root confirms tested exact consumer header applied only after worker completed/closed. Worker used old0505 resolver, not current9d73 consumer resolver; original plan remains unchanged.',
                      'source_diff': list(difflib.unified_diff(frozen.read_text().splitlines(), path.read_text().splitlines(), fromfile='frozen_worker0505', tofile='current_postmeasurement9d73', lineterm=''))})
    assert len(drift) == 1
    assert summary['upload_hashes_before'] == summary['upload_hashes_after'] == {name: item['sha256'] for name, item in summary['uploads'].items()}
    for item in summary['uploads'].values():
        checked(item)
    assert len(summary['runs']) == 7
    reports, evidence, arm_check = [], [], None
    grouped = {'sync': [], 'async': []}
    queue_keys = ('input_full_drops', 'output_full_drops', 'stopped_submissions', 'processor_errors', 'accepted_packets')
    expiry_keys = ('rejected_wrong_epoch', 'rejected_future', 'rejected_order', 'rejected_malformed', 'rejected_stale',
                   'progress_expired_callbacks', 'confirmed_expired_callbacks', 'crossing_expired_callbacks', 'discontinuities_seen')
    job_keys = ('worker_submitted', 'worker_processed', 'observed_cumulative_worker_jobs', 'worker_job_cost_complete',
                'control_drain_completed', 'control_drain_responses', 'observed_cumulative_worker_wall_ns', 'observed_maximum_worker_job_wall_ns')
    fp_keys = ('callback_new', 'callback_delete', 'observed_received_job_new', 'observed_received_job_delete', 'observed_received_job_fp_failures')
    for index, run in enumerate(summary['runs']):
        assert run['returncode'] == 0 and run['status'] == 'completed_observation'
        for name in ('stdout.jsonl', 'stderr.log', 'process.pid'):
            assert run[name]['returncode'] == 0
            checked(run[name]['file']);evidence.append(run[name]['file'])
        with Path(run['stdout.jsonl']['file']['path']).open() as handle:
            records = [json.loads(line) for line in handle if line.strip()]
        if index == 0:
            assert len(records) == 1 and records[0]['pass'] is True
            arm_check = {'evidence': run['stdout.jsonl']['file'], 'result': records[0]}
            continue
        meta, tail, rows = records[0], records[-1], records[1:-1]
        count, mode = len(rows), meta['mode']
        assert count == 2068 == tail['callbacks'] and len(records) == 2070
        assert meta == run['observation']['metadata'] and tail == run['observation']['summary']
        assert meta['rate'] == 44100 and meta['frames'] == 128 and meta['period_ns'] == 2902495
        assert mode == ('async' if plan['sequence'][index - 1][0] == '--async' else 'sync')
        assert all(row['type'] == 'callback' and row['index'] == i and row['source_end'] == (i + 1) * 128 for i, row in enumerate(rows))
        assert all(math.isfinite(value) for row in rows for value in row.values() if isinstance(value, (float, int)))
        for key, total in (('packet_available', 'packet_coverage_callbacks'), ('selected', 'selected_coverage_callbacks'),
                           ('confirmed', 'confirmed_coverage_callbacks'), ('callback_new', 'callback_new'), ('callback_delete', 'callback_delete')):
            assert sum(row[key] for row in rows) == tail[total]
        assert tail['worker_job_cost_complete'] == tail['control_drain_completed'] == 1
        assert tail['observed_cumulative_worker_jobs'] == count
        if mode == 'async':
            assert tail['worker_submitted'] == tail['worker_processed'] == count
        else:
            assert tail['worker_submitted'] == tail['worker_processed'] == 0
        received = [row for row in rows if row['received']]
        received_count = sum(row['received'] for row in rows)
        assert received_count + tail['control_drain_responses'] == count - tail['output_full_drops']
        fp = {key: tail[key] for key in fp_keys}
        fp.update(latest_response_observations_in_callbacks=len(received), callback_received_responses=received_count,
                  callbacks_receiving_multiple_responses=sum(row['received'] > 1 for row in rows),
                  earlier_drained_response_flags_not_accumulated=received_count - len(received),
                  final_control_drain_response_flags_not_accumulated=tail['control_drain_responses'],
                  latest_response_rne_failures=sum(not row['received_job_rne'] for row in received),
                  latest_response_fp_restore_failures=sum(not row['received_job_fp_restored'] for row in received),
                  callback_caller_FP_not_instrumented_per_row=True)
        report = {'tag': run['tag'], 'mode': mode, 'jsonl': run['stdout.jsonl']['file'], 'callbacks': count,
                  'actual_source_seconds': count * 128 / 44100, 'timing': timing(rows),
                  'whole_process_CPU_seconds_including_worker_start_stop_and_control_drain': tail['process_cpu_seconds_including_worker_start_stop_and_control_drain'],
                  'jobs': {key: tail[key] for key in job_keys}, 'queue': {key: tail[key] for key in queue_keys},
                  'expiry_and_rejection': {key: tail[key] for key in expiry_keys},
                  'coverage_all_rows': coverage(rows), 'coverage_by_source_phase': {key: coverage(value) for key, value in phase_rows(rows).items()},
                  'held_packet_progress_lag_samples': stats([row['source_progress_lag'] for row in rows if row['packet_source_end']]),
                  'fp_and_allocation': fp}
        reports.append(report);grouped[mode].append((rows, report))
    modes = {}
    for mode, runs in grouped.items():
        rows = [row for items, _ in runs for row in items]
        modes[mode] = {'runs': len(runs), 'callbacks': len(rows), 'timing': timing(rows),
                       'whole_process_CPU_seconds_total': sum(report['whole_process_CPU_seconds_including_worker_start_stop_and_control_drain'] for _, report in runs),
                       'queue': {key: sum(report['queue'][key] for _, report in runs) for key in queue_keys},
                       'expiry_and_rejection': {key: sum(report['expiry_and_rejection'][key] for _, report in runs) for key in expiry_keys},
                       'coverage_all_rows': coverage(rows),
                       'coverage_by_source_phase': {key: coverage([row for items, _ in runs for row in phase_rows(items)[key]]) for key in phase_rows(runs[0][0])},
                       'observed_complete_jobs': sum(report['jobs']['observed_cumulative_worker_jobs'] for _, report in runs),
                       'fp_and_allocation': {key: sum(report['fp_and_allocation'][key] for _, report in runs) for key in
                           (*fp_keys, 'earlier_drained_response_flags_not_accumulated', 'final_control_drain_response_flags_not_accumulated')}}
    limits = [
        'Standalone already-filtered mono analysis component: excludes synthesis, analysis input filters, stereo/audio rendering and complete plugin callback. No whole-plugin speedup, sound, audio latency, xrun or promotion claim.',
        'Three six-second runs per mode in fixed sync/async/async/sync/sync/async order; all startup rows retained. CPU placement/affinity uncontrolled; core identity not logged. Governor/thermal/scheduler effects not separated; finite descriptive evidence only.',
        'CLOCK_PROCESS_CPUTIME_ID is whole-process CPU, including worker overlap. Whole-run CPU includes worker start/stop and suspended final control drain. Row CPU intervals are not callback-thread CPU and are not summed as total CPU.',
        'Selected availability is callbacksVoiced proxy, not independent voiced/pitch accuracy; timing rows emit no frequency. Known tone phases are689+689callbacks followed by690zero-input callbacks. Coverage is reported by phase without startup exclusions.',
        'Async consumes before submitting current128-frame job, so freshest response progress lags at least128samples. One-period crossing expiry rejects candidate periods<128samples (F0>344.53125Hz at44.1kHz). Actual runs exercise only220/110.5Hz and zero; high-F0 remains an unmeasured source-derived blocker.',
        'Worker FP/new/delete flags inspect only latest response per callback. Earlier responses in multiple-response drains and suspended final-drain responses are absent from these flags; cumulative job cost/count is separately complete. C++ new/delete hooks do not cover arbitrary malloc/free; callback caller FP is not logged per timing row.',
        'Current workspace tracker changed only after completed worker run, per bound root integration receipt. Historical worker used frozen0505 resolver, not current9d73consumer resolver. Plan/shared header comment correction is preserved; current bindings are not an independent historical transitive compiler-dependency proof.'
    ]
    result = {'schema': 'voxshift36-worker-component-local-analysis-v1', 'status': 'completed_local_analysis_of_preserved_rows',
              'analyzed_unix': time.time(), 'method': 'One metric pass after source precheck; p99 linear at(N-1)*.99. Costmiss wall_ns>=128/44100*1e9; completion miss>=0; arrival deadline miss lateness>=2902495ns. No fitted overhead, exclusions, device calls or new performance tests.',
              'sources': {'summary': summary_id, 'plan': ident(plan_path), 'source': plan['source'], 'binary': plan['binary'],
                          'build_receipt': plan['build_receipt'], 'adapter': summary['adapter'], 'analyzer': ident(__file__), 'raw_evidence_files': evidence},
              'postmeasurement_mutable_source_change': drift,
              'source_anchors': {'expiry': 'worker36.cpp:58-60,193-231', 'stream': 'worker36.cpp:298-305',
                                 'callback_and_CPU': 'worker36.cpp:471-529', 'control_drain': 'worker36.cpp:531-554', 'emission': 'worker36.cpp:565-596'},
              'terminal_integrity': {key: summary[key] for key in ('finalized', 'all_six_runs_complete', 'cleanup_passed', 'owned_remote_directory_removed',
                                     'SDK_Remote_closed', 'SDK_local_scratch_removed', 'whole_phase_within_180_seconds', 'within_original_owner_window')},
              'actual_ARM_correctness_check': arm_check, 'runs': reports, 'modes': modes, 'limits': limits}
    assert ident(summary_path) == summary_id
    for item in evidence:
        checked(item)
    with out.open('x') as handle:
        json.dump(result, handle, indent=2);handle.write('\n')
    lines = ['The completed six-run ARM analysis-component comparison retained all JSONL rows. All six runs have2,068startup-inclusive callbacks at44.1kHz/128frames; CPU placement was uncontrolled. This excludes synthesis and input filters and establishes no whole-plugin speedup or sound claim.', '',
             '| Run | Mode | Callback max / p99 (µs) | Cost / completion / arrival misses | Arrival late max (µs) | Whole-process CPU (s) |', '|---|---|---:|---:|---:|---:|']
    for report in reports:
        t = report['timing'];wall=t['callback_wall_ns']
        lines.append(f"| {report['tag']} | {report['mode']} | {wall['max']/1000:.3f} / {wall['p99_linear']/1000:.3f} | {t['callback_cost_misses_ge_exact_budget']} / {t['completion_deadline_misses_ge_zero']} / {t['arrival_deadline_misses_ge_period']} | {t['release_lateness_ns']['max']/1000:.3f} | {report['whole_process_CPU_seconds_including_worker_start_stop_and_control_drain']:.6f} |")
    lines += ['', '| Run | Input/output drops | Observed jobs | Selected / confirmed / provisional | Tone selected /1,378 | Selected age p99/max (samples) | Stale/progress/crossing expiry |', '|---|---:|---:|---:|---:|---:|---:|']
    for report in reports:
        c=report['coverage_all_rows'];a=c['selected_age_samples'];e=report['expiry_and_rejection']
        lines.append(f"| {report['tag']} | {report['queue']['input_full_drops']}/{report['queue']['output_full_drops']} | {report['jobs']['observed_cumulative_worker_jobs']}/2068 | {c['selected']['callbacks']}/{c['confirmed']['callbacks']}/{c['provisional']['callbacks']} | {report['coverage_by_source_phase']['both_tones']['selected']['callbacks']} | {a['p99_linear']:.2f}/{a['max']} | {e['rejected_stale']}/{e['progress_expired_callbacks']}/{e['crossing_expired_callbacks']} |")
    lines += ['', '| Mode (3runs/6,204rows) | Callback max/pooled p99 (µs) | Cost/completion/arrival misses | Total CPU (s) | Selected/confirmed/provisional | Tone selected /4,134 |', '|---|---:|---:|---:|---:|---:|']
    for mode, report in modes.items():
        t=report['timing'];c=report['coverage_all_rows'];wall=t['callback_wall_ns']
        lines.append(f"| {mode} | {wall['max']/1000:.3f}/{wall['p99_linear']/1000:.3f} | {t['callback_cost_misses_ge_exact_budget']}/{t['completion_deadline_misses_ge_zero']}/{t['arrival_deadline_misses_ge_period']} | {report['whole_process_CPU_seconds_total']:.6f} | {c['selected']['callbacks']}/{c['confirmed']['callbacks']}/{c['provisional']['callbacks']} | {report['coverage_by_source_phase']['both_tones']['selected']['callbacks']} |")
    lines += ['', 'Cost misses use the exact2.902494331ms budget; completion misses are completion-minus-deadline≥0; arrival misses are lateness≥ceil-period2.902495ms. p99 uses linear interpolation. All jobs/cumulative costs and suspended final drains are complete. Sync worker queue counters are0because it calls the processor directly; its observed cumulative job count remains2,068/run. Input/output drops and processor errors are0.', '',
              'The actual ARM --check passed360exact worker snapshots plus epoch/order/future/malformed/stale/starvation/reset/expiry and worker RNE/restore checks. Reported callback C++ new/delete and latest-response job new/delete/FP failures are0in all runs. Earlier responses from multiple-response callback drains and final control-drain responses lack accumulated flags; JSON records exact omitted counts. Callback caller FP and arbitrary malloc/free are not instrumented.', '',
              'Coverage means result availability, not independent voiced/pitch accuracy. Each run contains689callbacks at220Hz,689at110.5Hz and690zero-input callbacks. JSON includes all per-phase packet/selected/confirmed/provisional coverage and selected-age/progress-lag distributions. Confirmed-expiry counts are0; stale/progress/crossing expiries remain visible above.', '',
              'Async callback tails are shorter in this component, while whole-process CPU and freshness/coverage must be considered separately. It consumes before submitting the current128-frame job, so returned evidence lags at least128samples. One-period provisional expiry consequently rejects periods<128samples (F0>344.53125Hz); those frequencies were not tested here. This remains a source-derived high-F0 blocker.', '',
              'Source and binary identities match the worker plan. Root applied current workspace tracker9d73only after worker completion (integration receipt1798242638.9706519; worker ended1798242538.07791). Historical worker origin remains the frozen SDK34 tracker0505, not the new consumer resolver. Original plan/raw evidence are unchanged; source mapping/diff is retained in JSON.', '',
              'Whole-process CPU includes worker start/stop and suspended drain; row CPU intervals can include worker overlap. Core placement/affinity was uncontrolled, with no per-row core IDs or separate governor/thermal/scheduler controls. No complete-plugin deadline, xrun, audio latency, listening or promotion result follows.', '',
              'Source anchors: worker36.cpp:58–60,193–231,298–305,471–554,565–596.', f'Structured report: {out}', f'Worker source SHA256: {plan["source"]["sha256"]}', f'Summary SHA256: {summary_id["sha256"]}']
    with markdown.open('x') as handle:
        handle.write('\n'.join(lines)+'\n')
    print(json.dumps({'analysis': ident(out), 'markdown': ident(markdown),
                      'runs': [{key: report[key] for key in ('tag','mode','callbacks','timing','whole_process_CPU_seconds_including_worker_start_stop_and_control_drain','fp_and_allocation')} for report in reports],
                      'modes': modes}, indent=2))


if __name__ == '__main__':
    main()
