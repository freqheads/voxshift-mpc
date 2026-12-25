"""Independent retained-row audit; reads JSON only, launches no DSP or transport."""
from pathlib import Path
import hashlib
import json
import math
import re
import numpy as np

OUT = Path(__file__).resolve().parents[1]
DEST = OUT / 'audit'
H = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
summary_path = OUT / 'summary.json'
summary_hash = H(summary_path)
summary = json.loads(summary_path.read_text())
plan_path = Path(summary['plan']['path'])
plan = json.loads(plan_path.read_text())
deadline = 128 / 44100
warmup, iterations = 242, 2048
cohorts = ('all_callbacks_including_cold', 'warmup', 'measured')
labels = ('reference', 'candidate')
errors, files, checks = [], {}, 0

def check(ok, location):
    global checks
    checks += 1
    if not ok:
        errors.append(location)

def same(actual, expected, location):
    if isinstance(expected, dict):
        check(isinstance(actual, dict) and set(actual) == set(expected), location + ':keys')
        if isinstance(actual, dict):
            for k, v in expected.items():
                if k in actual:
                    same(actual[k], v, location + '/' + str(k))
    elif isinstance(expected, float):
        check(isinstance(actual, (int, float)) and math.isfinite(actual) and actual == expected,
              location + ':' + repr(actual) + '!=' + repr(expected))
    else:
        check(actual == expected, location)

def describe(arr, with_counts=False):
    result = {}
    for name, part in (('all_callbacks_including_cold', arr), ('warmup', arr[:warmup]), ('measured', arr[warmup:])):
        result[name] = stats(part)
        if with_counts:
            result[name] = dict(callbacks=len(part), **result[name])
    return result

def stats(arr):
    return {clock: dict(mean=float(arr[:, i].mean()),
                        p99=float(np.percentile(arr[:, i], 99, method='linear')),
                        max=float(arr[:, i].max()),
                        misses_ge_deadline=int(np.count_nonzero(arr[:, i] >= deadline)))
            for i, clock in enumerate(('wall', 'cpu'))}

def load(path):
    files[path.name] = dict(sha256=H(path), bytes=path.stat().st_size)
    return json.loads(path.read_text())

check(H(plan_path) == summary['plan']['sha256'], 'plan binding')
check((plan['rate'], plan['block'], plan['warmup'], plan['iterations'], plan['deadline_seconds']) ==
      (44100, 128, warmup, iterations, deadline), 'fixed plan')
check(plan['orders'] == [['reference', 'candidate'], ['candidate', 'reference']] * 3, 'AB/BA plan order')
case_ids = [c['id'] for c in plan['cases']]
check(len(case_ids) == 20 and len(set(case_ids)) == 20, 'twenty unique cases')
for key in ('pairs', 'preflights', 'comparisons'):
    check(set(summary[key]) == set(case_ids), key + ':case set')
check(summary['status'] == 'completed_descriptive_callback_comparison', 'complete status')
check(summary['target'] == 'device', 'actual device target')
check(summary['all_untimed_output_pitch_gates_pass'] is True, 'recorded preflight pitch gate')
check(len(summary['observer_calibration']) == 4 and all(c['passed'] for c in summary['observer_calibration']), 'calibration records')
expected_names = set()
for case_id in case_ids:
    for label in labels:
        expected_names.add(f'{case_id}-{label}-preflight.json')
        for i in range(6): expected_names.add(f'{case_id}-pair{i}-{label}.json')
actual_names = {p.name for p in OUT.iterdir() if p.is_file() and
                re.search(r'(?:-pair\d+-(?:reference|candidate)|-(?:reference|candidate)-preflight)\.json$', p.name)}
check(actual_names == expected_names, 'exact 240 timed +40 preflight files')
all_arrays = {label: [] for label in labels}
case_results = {}
own_identities = 0
pitch_checks = 0
run_order_checks = 0
for case in plan['cases']:
    cid = case['id']
    preflights = {}
    for label in labels:
        record = load(OUT / f'{cid}-{label}-preflight.json')
        preflights[label] = record
        meta, own = record['metadata'], record['own']
        check(meta['timed'] is False, cid + label + ':untimed')
        check(len(meta['callbacks']) == warmup + iterations and all(row == [0, 0] for row in meta['callbacks']), cid + label + ':zero preflight clocks')
        check(own == summary['preflights'][cid][label]['own'], cid + label + ':summary preflight own')
        if meta.get('unfitted_output_pitch') is not None:
            pitch_checks += 1
            check(meta['unfitted_output_pitch']['passed'] and all(c['passed'] for c in meta['unfitted_output_pitch']['channels']), cid + label + ':raw pitch gate')
        check(own['frames'] == 293120 and own['rate'] == 44100 and own['block'] == 128 and own['latency_samples'] == 0, cid + label + ':own timeline')
    pairs = summary['pairs'][cid]
    check(pairs['pair_count'] == 6 and len(pairs['pairs']) == 6 and pairs['filtering'] == 'none', cid + ':six unfiltered pairs')
    by_label = {label: [] for label in labels}
    for i in range(6):
        pair = pairs['pairs'][i]
        check(pair['pair_index'] == i and pair['metadata']['order'] == plan['orders'][i], cid + f':pair{i}:order')
        run_order_checks += 1
        stat_order = [label for label in labels]
        stat_order.sort(key=lambda label: (OUT / f'{cid}-pair{i}-{label}.json').stat().st_mtime_ns)
        check(stat_order == plan['orders'][i], cid + f':pair{i}:file-write order')
        for label in labels:
            path = OUT / f'{cid}-pair{i}-{label}.json'
            record = load(path)
            meta, own = record['metadata'], record['own']
            arr = np.asarray(meta['callbacks'], dtype=np.float64)
            check(arr.shape == (warmup + iterations, 2), path.name + ':raw row count')
            check(bool(np.isfinite(arr).all()) and bool((arr[:, 0] > 0).all()) and bool((arr[:, 1] >= 0).all()), path.name + ':finite nonnegative clocks')
            check(meta['timed'] is True and meta['rate'] == 44100 and meta['block'] == 128 and meta['frames'] == 293120 and meta['latency_samples'] == 0, path.name + ':actual timeline')
            check(own == preflights[label]['own'], path.name + ':own output/control identity')
            own_identities += 1
            check(all(own[k] == meta[k] for k in ('normalized_controls', 'rate', 'block', 'frames', 'latency_samples', 'clock')), path.name + ':own/meta consistency')
            check(re.fullmatch('[0-9a-f]{64}', own['output_sha256']) is not None, path.name + ':recorded output digest')
            argv = record['argv']
            check(len(argv) == 14 and argv[1].endswith('/' + label + '.so') and argv[2:4] == ['44100', '128'] and argv[7] == '1', path.name + ':executed argv')
            expected_controls = [str(case[k]) for k in ('drive', 'mode', 'mix', 'bypass', 'link', 'output')]
            check(argv[5:7] == [str(case['pitch']), str(case['formant'])] and argv[8:] == expected_controls, path.name + ':physical controls')
            same(pair['metadata']['callback_summary'][label], describe(arr, True), path.name + ':run statistics')
            same(pair[label], dict(wall_seconds=float(arr[warmup:, 0].sum()), cpu_seconds=float(arr[warmup:, 1].sum()), iterations=iterations, warmup_iterations=warmup), path.name + ':measured batch sums')
            by_label[label].append(arr)
            all_arrays[label].append(arr)
    recomputed = {}
    for label in labels:
        series = by_label[label]
        splits = dict(all_callbacks_including_cold=np.concatenate(series),
                      warmup=np.concatenate([a[:warmup] for a in series]),
                      measured=np.concatenate([a[warmup:] for a in series]))
        recomputed[label] = {name: stats(arr) for name, arr in splits.items()}
    same(summary['comparisons'][cid]['cohorts'], recomputed, cid + ':aggregate statistics')
    gates = {}
    for cohort in cohorts:
        a, b = [recomputed[label][cohort]['wall'] for label in labels]
        gates[cohort] = dict(deadline_count_no_worse=b['misses_ge_deadline'] <= a['misses_ge_deadline'],
                            p99_no_worse=b['p99'] <= a['p99'], maximum_no_worse=b['max'] <= a['max'],
                            absolute_zero_misses=b['misses_ge_deadline'] == 0, absolute_max_below_deadline=b['max'] < deadline,
                            mean_headroom=b['mean'] <= .002, p99_headroom=b['p99'] <= .0024)
    same(summary['comparisons'][cid]['gates'], gates, cid + ':gates')
    case_results[cid] = dict(statistics=recomputed, gates=gates)

check(pitch_checks == 8, 'eight raw untimed independent pitch gates')
flags = {
    'deadline_count_no_increase_observed': all(g['deadline_count_no_worse'] for c in case_results.values() for g in c['gates'].values()),
    'comparative_no_increase_observed': all(g[k] for c in case_results.values() for g in c['gates'].values() for k in ('deadline_count_no_worse', 'p99_no_worse', 'maximum_no_worse')),
    'absolute_headroom_pass': all(g[k] for c in case_results.values() for g in c['gates'].values() for k in ('absolute_zero_misses', 'absolute_max_below_deadline', 'mean_headroom', 'p99_headroom')),
}
for k, v in flags.items(): check(summary[k] == v, 'top-level gate:' + k)
global_stats = {}
for label in labels:
    arrs = all_arrays[label]
    splits = dict(all_callbacks_including_cold=np.concatenate(arrs),
                  warmup=np.concatenate([a[:warmup] for a in arrs]),
                  measured=np.concatenate([a[warmup:] for a in arrs]))
    global_stats[label] = {name: dict(callbacks=len(arr), **stats(arr)) for name, arr in splits.items()}
    check(len(splits['all_callbacks_including_cold']) == 274800, label + ':complete global callbacks')
    check(len(splits['warmup']) == 29040 and len(splits['measured']) == 245760, label + ':warmup measured partition')
    for clock in ('wall', 'cpu'):
        check(global_stats[label]['all_callbacks_including_cold'][clock]['misses_ge_deadline'] ==
              global_stats[label]['warmup'][clock]['misses_ge_deadline'] + global_stats[label]['measured'][clock]['misses_ge_deadline'], label + clock + ':miss partition')
check(H(summary_path) == summary_hash, 'summary unchanged during audit')
case_increases = {name: [cid for cid, c in case_results.items() if c['statistics']['candidate'][name]['wall']['misses_ge_deadline'] > c['statistics']['reference'][name]['wall']['misses_ge_deadline']] for name in cohorts}
manifest = DEST / 'raw-file-index.json'
manifest.write_text(json.dumps(dict(schema='voxshift-pitch-band-raw-file-index-v1', files=files), indent=2) + '\n')
report = dict(schema='voxshift-pitch-band-independent-raw-audit-v1', passed=not errors,
              checks=checks, mismatch_count=len(errors), mismatches=errors,
              summary=dict(path=str(summary_path), sha256=summary_hash), plan=dict(path=str(plan_path), sha256=H(plan_path)),
              audit_source_sha256=H(Path(__file__)), raw_file_index=dict(path=str(manifest), sha256=H(manifest)),
              timed_files=240, untimed_preflight_files=40, own_record_identities=own_identities,
              independent_pitch_preflight_checks=pitch_checks, recorded_pair_order_checks=run_order_checks,
              callback_rows=549600, deadline_seconds=deadline, missed_when='wall_or_cpu_seconds >=128/44100, each clock reported separately',
              all_raw_arrays_preserved=True, filtering='none; every stored row included in all/cold, warmup, and measured recomputation',
              global_statistics=global_stats, case_deadline_count_increases=case_increases, recomputed_summary_gates=flags,
              cases=case_results,
              limits=['Read-only raw JSON/statistics audit; no DSP, device, network, compiler or new timing.',
                      'Recorded output/control OWN identities were checked against untimed records; discarded audio cannot be independently rehashed.',
                      'Pair order checked against recorded metadata and retained file-write chronology; no independent device execution-order trace.',
                      'Callback deadline observations are separate from installed audio-device underrun counters.'])
result = DEST / 'audit-result.json'
result.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(dict(passed=not errors, checks=checks, mismatch_count=len(errors), first_mismatches=errors[:10],
                      global_statistics=global_stats, increased_case_counts={k:len(v) for k,v in case_increases.items()},
                      gates=flags, result=str(result)), indent=2))
raise SystemExit(bool(errors))
