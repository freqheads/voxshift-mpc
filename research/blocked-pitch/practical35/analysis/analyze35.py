"""Read-only, plugin-specific phase analysis of finalized practical35 metadata.

Run with the frozen tools interpreter. No capture, device, audio or repo writes.
The existing adapter validates its capture contract; DSP Lab owns provenance
hashing and finite timing-sample validation. All rows enter one disjoint phase.
"""
from pathlib import Path
import importlib.util
import json
import math

import numpy as np
from dsp_lab.benchmark import validate_sample
from dsp_lab.provenance import sha256, write_json

BASE = Path('/private/tmp/voxshift-practical35-device')
OUT = BASE / 'analysis35'
SUMMARY = BASE / 'device35-first/summary.json'
PLAN = Path('/private/tmp/voxshift-practical35-recovery/plan35-f391.json')
BUDGET = 128 / 44100
WINDOW = 242
METRICS = ('wall_cost', 'process_cpu_cost', 'arrival_deadline', 'completion_deadline', 'any')
spec = importlib.util.spec_from_file_location('frozen_device35', BASE / 'device35.py')
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)  # Import only; its guarded run() is never called.


def ident(path):
    path = Path(path)
    return {'path': str(path), 'sha256': sha256(path)}


def checked(identity):
    assert sha256(identity['path']) == identity['sha256'], identity
    return json.loads(Path(identity['path']).read_text())


def partition(case, n):
    pre = case['pre_frames'] // 128
    zero = case['zero_frames'] // 128
    markers = {'capture_start': 0}
    recovery = None
    if zero:
        markers.update(source_zero_start=pre, source_return=pre + zero)
        recovery = (pre + zero, 'transport_return' if case['kind'] == 'transport' else 'source_return')
        if case['kind'] == 'transport':
            markers.update(transport_playing_false=pre, transport_playing_true=pre + zero)
    elif case['kind'] in ('idle', 'suspend'):
        name = 'mains_resume' if case['kind'] == 'suspend' else 'elapsed_idle_return'
        markers[name] = pre
        recovery = (pre, name)
    labels = np.full(n, 'later_continuous', dtype=object)
    if pre:
        labels[:pre] = 'voiced_before_transition_after_initial'
    if zero:
        labels[pre:pre + zero] = 'source_zero'
    if recovery:
        start, name = recovery
        labels[start:] = 'voiced_after_recovery'
        labels[start:min(start + WINDOW, n)] = 'recovery_first242_' + name
        assert start >= WINDOW and start + WINDOW <= n
    labels[:min(WINDOW, n)] = 'initial_242_historical_comparison'
    phases = {}
    coverage = np.zeros(n, dtype=int)
    for label in dict.fromkeys(labels):
        ids = np.flatnonzero(labels == label)
        coverage[ids] += 1
        cuts = np.flatnonzero(np.diff(ids) != 1) + 1
        ranges = [[int(x[0]), int(x[-1] + 1)] for x in np.split(ids, cuts)]
        phases[label] = {'callback_ranges_half_open': ranges, 'indices': ids}
    assert np.all(coverage == 1)
    return labels, phases, markers


def flags_for(rows, paced):
    flags = {'wall_cost': rows[:, 0] >= BUDGET, 'process_cpu_cost': rows[:, 1] >= BUDGET}
    flags['arrival_deadline'] = rows[:, 9].astype(bool) if paced else None
    flags['completion_deadline'] = rows[:, 10].astype(bool) if paced else None
    flags['any'] = np.logical_or.reduce([x for x in flags.values() if x is not None])
    return flags


def stats(rows, paced):
    if not len(rows):
        return {'callback_rows': 0}
    sample = validate_sample({'wall_seconds': float(rows[:, 0].sum()),
        'cpu_seconds': float(rows[:, 1].sum()), 'iterations': len(rows)})
    result = {'callback_rows': len(rows), 'raw_total_sample': sample}
    for name, column in [('wall_cost', 0), ('process_cpu_cost', 1)]:
        values = rows[:, column]
        result[name] = {'mean_seconds': float(values.mean()),
            'p99_seconds': float(np.percentile(values, 99, method='linear')),
            'maximum_seconds': float(values.max()),
            'misses_ge_exact_budget': int(np.count_nonzero(values >= BUDGET))}
    flags = flags_for(rows, paced)
    result['arrival_deadline_misses'] = int(flags['arrival_deadline'].sum()) if paced else None
    result['completion_deadline_misses'] = int(flags['completion_deadline'].sum()) if paced else None
    result['any_metric_miss_rows'] = int(flags['any'].sum())
    result['maximum_arrival_lateness_ns'] = int(rows[:, 8].max()) if paced else None
    result['within_callback_CPU_endpoint_changes'] = int(np.count_nonzero(rows[:, 2] != rows[:, 3]))
    result['wall_miss_CPU_below_budget'] = int(np.count_nonzero(flags['wall_cost'] & ~flags['process_cpu_cost']))
    result['CPU_miss_wall_below_budget'] = int(np.count_nonzero(flags['process_cpu_cost'] & ~flags['wall_cost']))
    return result


def worst_streak(flag, markers):
    if flag is None:
        return None
    spans = np.diff(np.r_[False, flag, False].astype(int))
    starts, ends = np.flatnonzero(spans == 1), np.flatnonzero(spans == -1)
    if not len(starts):
        return {'callbacks': 0}
    j = int(np.argmax(ends - starts))
    lo, hi = int(starts[j]), int(ends[j])
    return {'callbacks': hi - lo, 'callback_range_half_open': [lo, hi],
        'first_start_frame': lo * 128, 'last_start_frame': (hi - 1) * 128,
        'transition_markers_strictly_inside': {k: v for k, v in markers.items() if lo < v < hi}}


def main():
    summary, plan = json.loads(SUMMARY.read_text()), json.loads(PLAN.read_text())
    for key in ('all_requested_cells_completed', 'cleanup_passed', 'exact_owned_remote_directory_removed',
                'SDK_Remote_closed', 'SDK_local_scratch_removed', 'all_local_workspaces_removed', 'finalized_after_cleanup'):
        assert summary[key] is True, key
    assert summary['CPU_admission'] is False and summary['audio_retained'] is False
    for value in summary['bindings'].values():
        checked(value)
    freeze = checked(summary['bindings']['source_freeze'])
    for filename, expected_sha in freeze['files'].items():
        assert sha256(BASE / filename) == expected_sha
    checked(summary['authorization'])
    assert ident(PLAN) == summary['bindings']['native_plan']
    cases = {c['id']: c for c in plan['cases']}
    expected = {(case, role) for case in cases for role in ('reference', 'candidate')}
    actual = {(c['case'], c['role']) for c in summary['cells']}
    assert len(summary['cells']) == len(actual) == 30 and actual == expected
    result = {'schema': 'voxshift-practical35-phase-analysis-v1',
        'inputs': {'summary': ident(SUMMARY), 'plan': ident(PLAN), 'adapter': ident(BASE / 'device35.py'),
            'analysis_source': ident(__file__)},
        'policy': {'rate': 44100, 'block': 128, 'exact_cost_budget_seconds': BUDGET,
            'cadence_period_nanoseconds_ceil': 2902495, 'historical_window_callbacks': WINDOW,
            'historical_window_policy': 'First 242 callbacks are descriptive historical-comparison windows, never warmup, excluded or exempt.',
            'percentile': "numpy.percentile(method='linear')", 'phase_ranges': 'zero-based half-open callback indices',
            'idle_policy': 'Intentional no-callback gaps rebase cadence; they are not dropped/catch-up callback slots.',
            'clock_policy': 'Wall operation cost, process CPU cost, cadence arrival and cadence completion are separate metrics.',
            'streak_policy': 'Consecutive processed callback rows, never concatenated across captures; may span intentional elapsed gaps.',
            'migration_policy': 'CPU endpoint observations only; no scheduler/causal inference.',
            'scope': 'Synthetic standalone SDK diagnostic only; no actual MPC app Stop/Play, xrun, listening, physical latency or production/default admission.'},
        'audit': {'cells': 30, 'captures': 60, 'all_input_identities_verified': True,
            'all_complete_output_comparisons_recorded_exact': True, 'all_controls_and_caller_FP_exact': True,
            'all_per_cell_metrics_recomputed_exact': True, 'all_rows_in_exactly_one_disjoint_phase': True,
            'all_original_rows_retained': True, 'raw_inputs_modified': False, 'audio_recomparison': 'Not repeated; original audio removed after live exact comparison.'},
        'captures': [], 'aggregate': {}, 'miss_rows': []}
    buckets = {}
    for cell in summary['cells']:
        case = cases[cell['case']]
        for key in ('complete_output_bytes_exact', 'controls_exact', 'caller_FP_exact', 'compared_before_audio_workspace_close'):
            assert cell[key] is True, (cell['case'], key)
        pair = []
        for capture, paced in [('arm_own_oracle', False), ('paced_observation', True)]:
            controller = checked(cell[capture])
            assert controller['status'] == 'completed_observation' and controller['child']['returncode'] == 0
            assert controller['case'] == cell['case'] and controller['role'] == cell['role']
            assert controller['process_cleanup'] == 'published_process_gone_or_pid_reused'
            meta = checked(controller['metadata.json'])
            for sidecar in ('stderr.log', 'process.pid'):
                assert sha256(controller[sidecar]['path']) == controller[sidecar]['sha256']
            measured = adapter.observation(meta, case, paced)
            assert measured == controller['metrics']
            if paced:
                assert measured == cell['metrics']
            rows = np.asarray(meta['rows'], dtype=float)
            labels, phases, markers = partition(case, len(rows))
            kind = 'paced' if paced else 'arm_own_oracle_unpaced'
            name = f"{cell['case']}:{cell['role']}:{kind}"
            flags = flags_for(rows, paced)
            entry = {'id': name, 'case': cell['case'], 'role': cell['role'], 'capture_type': kind,
                'controller': cell[capture], 'metadata': controller['metadata.json'],
                'markers_callback_index': markers, 'all_rows': stats(rows, paced), 'phases': {},
                'worst_consecutive_processed_row_streak': {m: worst_streak(flags[m], markers) for m in METRICS},
                'between_adjacent_rows_CPU_endpoint_changes': int(np.count_nonzero(rows[:-1, 3] != rows[1:, 2])),
                'setup_and_lifecycle_events_outside_callback_cost': meta['events']}
            outside = np.array([not (x == 'initial_242_historical_comparison' or x.startswith('recovery_first242_')) for x in labels])
            entry['outside_initial_and_recovery_windows'] = stats(rows[outside], paced)
            for phase, data in phases.items():
                ids = data['indices']
                entry['phases'][phase] = {'callback_ranges_half_open': data['callback_ranges_half_open'], **stats(rows[ids], paced)}
                buckets.setdefault((kind, cell['role'], phase), []).append(rows[ids])
            buckets.setdefault((kind, cell['role'], 'ALL'), []).append(rows)
            buckets.setdefault((kind, cell['role'], 'OUTSIDE_INITIAL_AND_RECOVERY'), []).append(rows[outside])
            assert sum(x['callback_rows'] for x in entry['phases'].values()) == len(rows)
            for metric in ('wall_cost', 'process_cpu_cost'):
                assert sum(x[metric]['misses_ge_exact_budget'] for x in entry['phases'].values()) == entry['all_rows'][metric]['misses_ge_exact_budget']
            for metric in ('arrival_deadline_misses', 'completion_deadline_misses', 'any_metric_miss_rows'):
                if entry['all_rows'][metric] is not None:
                    assert sum(x[metric] for x in entry['phases'].values()) == entry['all_rows'][metric]
            for i in np.flatnonzero(flags['any']):
                i = int(i)
                result['miss_rows'].append({'capture_id': name, 'metadata_sha256': controller['metadata.json']['sha256'],
                    'row_index': i, 'start_frame': i * 128, 'phase': labels[i],
                    'metric_flags': {m: bool(flags[m][i]) if flags[m] is not None else None for m in METRICS},
                    'wall_seconds': float(rows[i, 0]), 'process_cpu_seconds': float(rows[i, 1]),
                    'cpu_before': int(rows[i, 2]), 'cpu_after': int(rows[i, 3]),
                    'offsets_from_markers': {k: {'callbacks': i - v, 'frames': (i - v) * 128,
                        'processed_seconds': (i - v) * 128 / 44100} for k, v in markers.items()}})
            result['captures'].append(entry)
            pair.append((controller, meta))
        assert pair[0][0]['output'] == pair[1][0]['output']
        assert pair[0][1]['controls'] == pair[1][1]['controls']
        assert pair[0][1]['fp_environment'] == pair[1][1]['fp_environment']
    for (kind, role, phase), groups in buckets.items():
        result['aggregate'].setdefault(kind, {}).setdefault(role, {})[phase] = stats(np.concatenate(groups), kind == 'paced')
    result['audit']['total_raw_rows'] = sum(c['all_rows']['callback_rows'] for c in result['captures'])
    assert result['audit']['total_raw_rows'] == 303268
    independent = json.loads((BASE / 'device35-first/root-wall-cpu-audit35.json').read_text())
    assert independent['summary_sha256'] == sha256(SUMMARY)
    for role in ('reference', 'candidate'):
        actual = result['aggregate']['paced'][role]['ALL']
        audit = independent['roles'][role]
        assert actual['callback_rows'] == audit['callbacks']
        assert actual['wall_cost']['misses_ge_exact_budget'] == audit['wall_misses']
        assert actual['process_cpu_cost']['misses_ge_exact_budget'] == audit['process_cpu_misses']
        assert actual['within_callback_CPU_endpoint_changes'] == audit['cpu_id_migrations']
        assert math.isclose(actual['process_cpu_cost']['maximum_seconds'] * 1000, audit['max_process_cpu_ms'], abs_tol=1e-10)
    result['audit']['root_independent_wall_CPU_counts_crosscheck'] = ident(BASE / 'device35-first/root-wall-cpu-audit35.json')
    write_json(OUT / 'phase-analysis35.json', result)
    print(json.dumps({'output': ident(OUT / 'phase-analysis35.json'), 'audit': result['audit'],
        'paced': result['aggregate']['paced']}, indent=2))


if __name__ == '__main__':
    main()
