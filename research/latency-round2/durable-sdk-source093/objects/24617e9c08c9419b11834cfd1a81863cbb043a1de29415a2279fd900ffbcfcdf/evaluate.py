"""VoxShift frozen-policy adapter for source-bound rolling-engine probes.

Shared mechanisms are imported, never copied: float32 process transport,
single-case disposable media, atomic finite provenance, RMS/waveform witnesses,
and worker007's explicitly hashed generic residual-metric proposal. This module
owns only campaign fixtures, thresholds, required comparisons and verdicts.
No alignment, fitting, normalization, limiter, timing or device operation occurs.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys

import numpy as np

from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, write_json
from dsp_lab.waveform import compare, stats
from dsp_lab.workspace import audio_workspace

ROOT = Path('/private/tmp/voxshift-throughput100')
OWN = ROOT / 'workers/010'
SOURCE = Path('/private/tmp/voxshift-throughput-100/comparison/throughput100_cases.py')
METRIC = ROOT / 'workers/007/quality.py'
METRIC_SHA = '71831bd1e6689f1b99b612ba0a8a96d601dc7364afba1793f15a480d7535bdf7'
POLICY_SHA = '964ee114bb4960059be361178875c4e28d1163a3d6e1b62f994aad2760c62370'
STEMS = ('periodicL', 'periodicR', 'innovationL', 'innovationR', 'wetL', 'wetR',
         'dryL', 'dryR', 'outputL', 'outputR')
UNASSESSED = [
    'independent selected-output pitch and absolute synthetic pitch',
    'local spectral/band/harmonic and identifiable formant gates',
    'coherent stereo frequency/phase/ratio gates',
    'calibrated feature-recognition latency and new event coverage',
    'native/VST3 ABI/control/state/allocation and callback-partition suites',
    'finite-extreme/subnormal/injected-failure and >=1 second tail suites',
    'private natural vocals, listening acceptance, CPU and actual ARM admission',
]


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


assert sha256(METRIC) == METRIC_SHA, 'Generic metric changed; do not evaluate'
windowed_residual_metrics = load_module(METRIC, 'throughput100_frozen007').windowed_residual_metrics


def read(path):
    return json.loads(Path(path).read_text())


def identity(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': sha256(path)}


def baseline_paths(fp, name):
    prefix = ROOT / 'baseline/captures' / (fp + '-' + name)
    return prefix.with_suffix('.f32'), prefix.with_suffix('.json'), Path(str(prefix) + '.json.stems.f32')


def context(source, reference, rate):
    """Freeze VoxShift's exact input/reference-only active/dropout decisions."""
    step = max(1, round(rate * .010))
    rows = []
    for start in range(0, len(source), step):
        stop = min(start + step, len(source))
        inp = [rms(source[start:stop, c], dtype=np.float64) for c in range(2)]
        ref = [rms(reference[start:stop, c], dtype=np.float64) for c in range(2)]
        rows.append({'start_frame': start, 'stop_frame': stop,
                     'input_rms_fs': inp, 'reference_rms_fs': ref,
                     'active': [i >= 10**(-50/20) or r >= .001 for i, r in zip(inp, ref)],
                     'input_active': [i >= 10**(-50/20) for i in inp],
                     'baseline_dropout': [i >= 10**(-50/20) and r < .001*i
                                          for i, r in zip(inp, ref)]})
    return rows


def apply_numeric_policy(whole, local, frozen_context, policy):
    """Apply the frozen VoxShift scalar policy to generic measurements."""
    failures = []
    def require(gate, actual, limit, *, channel, window=None, absolute=False):
        tested = abs(actual) if absolute else actual
        if tested > limit:
            failures.append({'gate': gate, 'channel': channel, 'window': window,
                             'actual': actual, 'limit': limit, 'absolute': absolute})
    ar = policy['unfitted_arithmetic_gate']
    for m in whole['supports'][0]['channels']:
        c = m['channel']
        m['snr_db'] = None if m['residual_rms_fs'] == 0 else float(-20*np.log10(m['nrms']))
        m['zero_residual'] = m['residual_rms_fs'] == 0
        if m['reference_rms_fs'] >= ar['whole_case_if_reference_rms_at_least']:
            for gate, field, limit, absolute in [
                ('whole_nrms', 'nrms', ar['whole_case_max_nrms_E_over_R'], False),
                ('whole_residual_rms', 'residual_rms_fs', ar['whole_case_max_residual_rms_fs'], False),
                ('whole_peak_error', 'max_abs_error_fs', ar['whole_case_max_absolute_sample_error_fs'], False),
                ('whole_level_delta', 'level_delta_db', ar['whole_case_max_absolute_level_delta_db'], True),
            ]:
                require(gate, m[field], limit, channel=c, absolute=absolute)
        else:
            require('quiet_residual_rms', m['residual_rms_fs'], ar['quiet_case_max_residual_rms_fs'], channel=c)
            require('quiet_peak_error', m['max_abs_error_fs'], ar['quiet_case_max_absolute_sample_error_fs'], channel=c)
        require('whole_peak_increase', m['peak_increase_fs'], .005, channel=c)
        require('whole_dc_difference', m['residual_dc_fs'], 1e-5, channel=c, absolute=True)
        require('adjacent_residual_peak', m['max_adjacent_residual_difference_fs'], .005, channel=c)
    for index, (support, frozen) in enumerate(zip(local['supports'], frozen_context)):
        assert (support['start_frame'], support['stop_frame']) == (frozen['start_frame'], frozen['stop_frame'])
        for m in support['channels']:
            c = m['channel']
            if frozen['active'][c]:
                require('active10ms_nrms', m['nrms'], ar['local_windows']['max_nrms'], channel=c, window=index)
                require('active10ms_adjacent_residual_rms', m['adjacent_residual_rms_fs'], .0005, channel=c, window=index)
            if frozen['active'][c] and m['reference_rms_fs'] >= .001:
                require('active10ms_envelope_delta', m['level_delta_db'],
                        ar['local_windows']['max_absolute_envelope_delta_db_when_reference_rms_at_least_0_001'],
                        channel=c, window=index, absolute=True)
            dropout = frozen['input_active'][c] and m['candidate_rms_fs'] < .001*frozen['input_rms_fs'][c]
            m['baseline_dropout'] = frozen['baseline_dropout'][c]
            m['candidate_dropout'] = bool(dropout)
            m['frozen_active'] = frozen['active'][c]
            m['input_rms_fs'] = frozen['input_rms_fs'][c]
            if dropout and not frozen['baseline_dropout'][c]:
                failures.append({'gate': 'new_active10ms_dropout', 'channel': c, 'window': index,
                                 'actual': m['candidate_rms_fs'], 'limit': .001*frozen['input_rms_fs'][c]})
    return failures


def numeric_report(reference, candidate, frozen_context, rate, policy):
    whole = windowed_residual_metrics(reference, candidate, supports=[(0, len(reference))],
                                     normalization_floor=1e-12, level_floor=1e-12)
    local = windowed_residual_metrics(reference, candidate,
                supports=[(r['start_frame'], r['stop_frame']) for r in frozen_context],
                normalization_floor=1e-4, level_floor=1e-12)
    failures = apply_numeric_policy(whole, local, frozen_context, policy)
    # Raw-jump policy is edgewise, and deliberately distinct from residual edges.
    r64, c64 = np.asarray(reference, np.float64), np.asarray(candidate, np.float64)
    rjump, cjump = np.abs(np.diff(r64, axis=0)), np.abs(np.diff(c64, axis=0))
    raw = []
    for channel in range(2):
        rframes = np.flatnonzero(rjump[:, channel] > .5)
        cframes = np.flatnonzero(cjump[:, channel] > .5)
        raw.append({'channel': channel,
                    'reference_max_fs': float(np.max(rjump[:, channel])),
                    'candidate_max_fs': float(np.max(cjump[:, channel])),
                    'reference_over_0_5fs': [{'right_frame': int(k+1), 'change_fs': float(rjump[k, channel])} for k in rframes],
                    'candidate_over_0_5fs': [{'right_frame': int(k+1), 'change_fs': float(cjump[k, channel])} for k in cframes]})
        for k in cframes[rjump[cframes, channel] <= .49]:
            failures.append({'gate': 'new_raw_jump', 'channel': channel, 'right_frame': int(k+1),
                             'candidate_change_fs': float(cjump[k, channel]), 'reference_change_fs': float(rjump[k, channel])})
    residual = c64-r64
    return {'whole': whole, 'local10ms': local, 'raw_jumps': raw,
            'absolute_residual_quantiles': [
                {'channel': c, 'probabilities': [0, .5, .95, .99, 1],
                 'values_fs': np.quantile(np.abs(residual[:, c]), [0, .5, .95, .99, 1], method='linear').tolist()}
                for c in range(2)],
            'global_waveform_descriptive': compare(r64, c64, rate, offset=0) if len(reference) >= 1024 else None,
            'reference_stats_descriptive': stats(r64), 'candidate_stats_descriptive': stats(c64),
            'failures': failures, 'pass': not failures}


def diagnostic_report(reference, candidate):
    failures, rows = [], []
    if candidate['samples'] != reference['samples'] or candidate['latency_samples'] != reference['latency_samples'] or candidate['latency_samples'] != 0:
        failures.append({'gate': 'transport_samples_or_latency', 'reference': {k:reference[k] for k in ('samples','latency_samples')},
                         'candidate': {k:candidate[k] for k in ('samples','latency_samples')}})
    if [r['frame'] for r in candidate['snapshots']] != [r['frame'] for r in reference['snapshots']]:
        failures.append({'gate': 'snapshot_clock'})
        return {'pass': False, 'failures': failures, 'snapshots': rows}
    for r, c in zip(reference['snapshots'], candidate['snapshots']):
        re, ce = r['engine'], c['engine']
        ro, co = re['snapshot']['observation'], ce['snapshot']['observation']
        frame = r['frame']
        both = bool(ro['voiced'] and co['voiced'] and ro['sourceHz'] > 0 and co['sourceHz'] > 0)
        cents = float(1200*np.log2(co['sourceHz']/ro['sourceHz'])) if both else None
        row = {'frame': frame, 'reference_voiced': ro['voiced'], 'candidate_voiced': co['voiced'],
               'reference_source_hz': ro['sourceHz'], 'candidate_source_hz': co['sourceHz'],
               'both_voiced_source_hz_change_cents': cents,
               'reference_inconclusive_flags': {k: ro[k] for k in ('pitchReady','modelValid','templateValid','pitchProvisional','pitchIntegerMultipleAmbiguity','pitchLowerFundamentalUnexcluded','pitchCrossingYinConflict')},
               'candidate_flags': {k: co[k] for k in ('pitchReady','modelValid','templateValid','pitchProvisional','pitchIntegerMultipleAmbiguity','pitchLowerFundamentalUnexcluded','pitchCrossingYinConflict')},
               'changed_observation_fields': [k for k in ro if ro[k] != co[k]],
               'failure_counters': {}}
        if both and abs(cents) > 5:
            failures.append({'gate': 'diagnostic_source_hz_change', 'frame': frame, 'actual_cents': cents, 'limit_cents': 5})
        if ro['voiced'] and not co['voiced']:
            failures.append({'gate': 'new_diagnostic_unvoiced', 'frame': frame})
        for key in ('samples', 'latencySamples'):
            if ro[key] != co[key]:
                failures.append({'gate': 'observation_clock_or_latency', 'frame': frame, 'field': key, 'reference': ro[key], 'candidate': co[key]})
        for key in ('sampleIndex', 'resetEpoch', 'sampleRate'):
            if re['guidance'][key] != ce['guidance'][key]:
                failures.append({'gate': 'guidance_clock', 'frame': frame, 'field': key, 'reference': re['guidance'][key], 'candidate': ce['guidance'][key]})
        for key in ro:
            if key.endswith('Failures') or key in ('futureReadAttempts', 'staleReadAttempts'):
                row['failure_counters'][key] = {'reference': ro[key], 'candidate': co[key]}
                if co[key] > ro[key]:
                    failures.append({'gate': 'new_failure_counter', 'frame': frame, 'field': key, 'reference': ro[key], 'candidate': co[key]})
        if ce['schedule']['failures'] > re['schedule']['failures']:
            failures.append({'gate': 'new_schedule_failure', 'frame': frame, 'reference': re['schedule']['failures'], 'candidate': ce['schedule']['failures']})
        if re['snapshot']['settings'] != ce['snapshot']['settings']:
            failures.append({'gate': 'settings_changed', 'frame': frame})
        for key in ('modelValid', 'templateValid', 'sourcePhaseClockUncapped'):
            if ro[key] and not co[key]:
                failures.append({'gate': 'new_diagnostic_state_failure', 'frame': frame, 'field': key})
        rows.append(row)
    return {'pass': not failures, 'failures': failures, 'snapshots': rows,
            'scope': 'same source-bound snapshot supports; internal sourceHz is not independent output pitch'}


def calibrate():
    policy = read(ROOT/'policy-v1.json')
    t = np.arange(4800)/48000
    reference = np.column_stack((.1*np.sin(2*np.pi*220*t), .07*np.sin(2*np.pi*220*t+.7))).astype(np.float32)
    controls = {'identity': reference.copy(), 'gain_0_2db': reference*10**(.2/20),
                'delay1': np.roll(reference, 1, axis=0), 'isolated_0_02fs': reference.copy(),
                'stereo_right_gain_0_2db': reference.copy(), 'stereo_right_phase_2deg': reference.copy(),
                'boundary_0_02fs': reference.copy(), 'quiet_identity': np.zeros_like(reference)}
    controls['isolated_0_02fs'][700, 0] += .02
    controls['boundary_0_02fs'][480, 1] += .02
    controls['stereo_right_gain_0_2db'][:, 1] *= 10**(.2/20)
    controls['stereo_right_phase_2deg'][:, 1] = .07*np.sin(2*np.pi*220*t+.7+np.deg2rad(2))
    rows = []
    for name, candidate in controls.items():
        ref = np.zeros_like(reference) if name == 'quiet_identity' else reference
        report = numeric_report(ref, candidate, context(ref, ref, 48000), 48000, policy)
        expected = name in ('identity', 'quiet_identity')
        rows.append({'control': name, 'expected_pass': expected, 'observed_pass': report['pass'],
                     'correct_outcome': report['pass'] == expected, 'report': report})
    report = {'schema': 'throughput100-voxshift-policy-calibration-v1', 'controls': rows,
              'pass': all(r['correct_outcome'] for r in rows),
              'generic_calibration': identity(ROOT/'workers/007/calibration-results.json'),
              'scope': 'scalar policy composition only; no independent pitch/spectral/stereo recognition calibration claim'}
    write_json(OWN/'calibration.json', report)
    return report


def freeze(build_path, destination):
    """Read only references and freeze every dependency before candidate access."""
    destination = Path(destination)
    destination.mkdir(exist_ok=False, parents=True)
    assert sha256(ROOT/'policy-v1.json') == POLICY_SHA
    cohort, build = read(ROOT/'cohort-v1.json'), read(build_path)
    assert sha256(SOURCE) == cohort['generator_sha256']
    assert build['policy_sha256'] == POLICY_SHA
    assert build['cohort_sha256'] == sha256(ROOT/'cohort-v1.json')
    assert read(OWN/'calibration.json')['pass']
    source_module = load_module(SOURCE, 'throughput100_fixtures_freeze')
    cases = source_module.cases()
    assert source_module.manifest() == cohort['cases']
    summary = read(ROOT/'baseline/captures/summary.json')
    assert summary['capture_complete'] and len(summary['cases']) == 2*len(cases)
    lookup = {(r['fp'], r['name']): r for r in summary['cases']}
    all_context = {}
    for fp in ('production', 'off'):
        for case in cases:
            out, meta, stems = baseline_paths(fp, case.name)
            record = lookup[fp, case.name]
            for p, k in ((out,'output_sha256'), (meta,'diagnostics_sha256'), (stems,'stems_sha256')):
                assert sha256(p) == record[k], str(p)
            reference = np.fromfile(out, '<f4').reshape(-1, 2)
            source = source_module.source(case)
            assert hashlib.sha256(source.tobytes()).hexdigest() == record['input_sha256']
            assert len(reference) == len(source) == record['frames']
            all_context[fp+'-'+case.name] = {'input_sha256': record['input_sha256'],
                'reference_output': identity(out), 'reference_stems': identity(stems),
                'reference_diagnostics': identity(meta), 'windows': context(source, reference, case.rate)}
    for entry in build['builds']:
        assert sha256(entry['argv'][-1]) == entry['binary_sha256']
        assert sha256(entry['actual_pitch_header']) == entry['pitch_header_sha256']
    baseline_build = read(ROOT/'baseline/build.json')
    for entry in baseline_build['builds']:
        assert sha256(entry['argv'][-1]) == entry['binary_sha256']
    plugin_root = Path('/private/tmp/voxshift-throughput-100/plugins/VoxShift/src')
    source_headers = [identity(plugin_root/name) for name in baseline_build['source_headers']]
    assert {Path(row['path']).name:row['sha256'] for row in source_headers} == baseline_build['source_headers']
    installed_headers = Path('/private/tmp/voxshift-rolling100-history-pin-env/lib/python3.13/site-packages/dsp_lab/include/dsp_lab')
    frozen = {'schema': 'throughput100-worker010-evaluation-freeze-v1',
        'driver': identity(__file__), 'metric': identity(METRIC), 'policy': identity(ROOT/'policy-v1.json'),
        'cohort': identity(ROOT/'cohort-v1.json'), 'fixture_generator': identity(SOURCE),
        'candidate_build': identity(build_path), 'candidate_build_contents': build,
        'baseline_build': identity(ROOT/'baseline/build.json'),
        'baseline_build_contents': baseline_build,
        'baseline_plugin_source_headers': source_headers,
        'installed_shared_headers': [identity(p) for p in sorted(installed_headers.glob('*.hpp'))],
        'support_implementations': [identity(inspect.getsourcefile(f)) for f in
                                    (render_float32, audio_workspace, rms, compare, stats, sha256, write_json)],
        'python': sys.version, 'executable': sys.executable, 'numpy': np.__version__,
        'baseline_summary': identity(ROOT/'baseline/captures/summary.json'),
        'calibration': identity(OWN/'calibration.json'),
        'generic_metric_calibration': identity(ROOT/'workers/007/calibration-results.json'),
        'generic_metric_tests': identity(ROOT/'workers/007/test-results.json'),
        'supports': all_context, 'screen_ids': cohort['screen_ids'],
        'normalization_floors': {'whole': 1e-12, 'local10ms': 1e-4, 'level': 1e-12},
        'audio_policy': 'candidate media only in dsp_lab.workspace.audio_workspace; references read only',
        'scope_not_assessed': UNASSESSED}
    write_json(destination/'freeze.json', frozen)
    return frozen


def check_freeze(frozen):
    for key in ('driver','metric','policy','cohort','fixture_generator','candidate_build',
                'baseline_build','baseline_summary','calibration','generic_metric_calibration','generic_metric_tests'):
        item = frozen[key]
        assert sha256(item['path']) == item['sha256'], 'Frozen dependency changed: '+key
    for entry in frozen['candidate_build_contents']['builds']:
        assert sha256(entry['argv'][-1]) == entry['binary_sha256']
        assert sha256(entry['actual_pitch_header']) == entry['pitch_header_sha256']
    for entry in frozen['baseline_build_contents']['builds']:
        assert sha256(entry['argv'][-1]) == entry['binary_sha256']
    for group in ('baseline_plugin_source_headers', 'installed_shared_headers', 'support_implementations'):
        for item in frozen[group]:
            assert sha256(item['path']) == item['sha256'], 'Frozen source changed: '+item['path']


def evaluate_case(case, fp, binary, frozen, destination, *, strict=False):
    """Render once, retain scalar+metadata, release candidate media on return."""
    out, meta, stemfile = baseline_paths(fp, case.name)
    fcontext = frozen['supports'][fp+'-'+case.name]
    for p, field in ((out, 'reference_output'), (meta, 'reference_diagnostics'), (stemfile, 'reference_stems')):
        assert sha256(p) == fcontext[field]['sha256']
    source_module = load_module(SOURCE, 'throughput100_fixtures_run')
    source = source_module.source(case)
    assert hashlib.sha256(source.tobytes()).hexdigest() == fcontext['input_sha256']
    reference = np.fromfile(out, '<f4').reshape(-1, 2)
    reference_stems = np.fromfile(stemfile, '<f4').reshape(-1, 10)
    reference_meta = read(meta)
    with audio_workspace() as workspace:
        candidate_meta_path = workspace/'capture.json'
        command = [str(binary), *map(str, case.controls), str(case.rate), str(candidate_meta_path), case.scenario]
        output = render_float32(command, source)
        candidate_stem_path = Path(str(candidate_meta_path)+'.stems.f32')
        stems = np.fromfile(candidate_stem_path, '<f4').reshape(-1, 10)
        diagnostics = read(candidate_meta_path)
        assert output.shape == reference.shape and stems.shape == reference_stems.shape
        assert np.isfinite(output).all() and np.isfinite(stems).all()
        assert np.array_equal(output, stems[:, 8:10])
        policy = read(frozen['policy']['path'])
        numeric = numeric_report(reference, output, fcontext['windows'], case.rate, policy)
        diagnostic = diagnostic_report(reference_meta, diagnostics)
        descriptive_stems = windowed_residual_metrics(reference_stems, stems, supports=[(0,len(stems))],
                                         normalization_floor=1e-12, level_floor=1e-12)
        for m in descriptive_stems['supports'][0]['channels']:
            c = m['channel']; m['stem'] = STEMS[c]
            m['exact'] = bool(np.array_equal(reference_stems[:, c], stems[:, c]))
            m['reference_near_full_scale_count'] = stats(reference_stems[:, c:c+1])['clipped_samples']
            m['candidate_near_full_scale_count'] = stats(stems[:, c:c+1])['clipped_samples']
        dry_exact = bool(np.array_equal(reference_stems[:, 6:8], stems[:, 6:8]))
        exact_output_required = case.mix == 0 or case.bypass == 1 or (case.pitch == 0 and case.formant == 0 and case.mode == 0 and case.drive == 0)
        exact_output = bool(np.array_equal(reference, output))
        all_stems_exact = bool(np.array_equal(reference_stems, stems))
        meta_exact = diagnostics == reference_meta
        failures = list(numeric['failures']) + list(diagnostic['failures'])
        if not dry_exact:
            failures.append({'gate': 'dry_stem_not_exact'})
        if exact_output_required and not exact_output:
            failures.append({'gate': 'exact_dry_bypass_neutral_route'})
        if case.kind == 'silence' and np.count_nonzero(output):
            failures.append({'gate': 'cold_silence_not_exact_zero'})
        if strict and not (exact_output and all_stems_exact and meta_exact):
            failures.append({'gate': 'strict_default_control_not_exact', 'output_exact': exact_output,
                             'all_stems_exact': all_stems_exact, 'diagnostics_exact': meta_exact})
        report = {'schema': 'throughput100-worker010-case-v1', 'name': case.name, 'fp': fp,
            'strict_control': strict, 'controls': case.controls, 'scenario': case.scenario, 'rate': case.rate,
            'frames': len(output), 'command': command, 'binary': identity(binary),
            'input_sha256': fcontext['input_sha256'],
            'candidate_output_sha256': hashlib.sha256(output.tobytes()).hexdigest(),
            'candidate_stems_sha256': sha256(candidate_stem_path),
            'candidate_diagnostics_sha256': sha256(candidate_meta_path),
            'reference': {k:v for k,v in fcontext.items() if k!='windows'},
            'output_exact': exact_output, 'all_stems_exact': all_stems_exact, 'dry_stems_exact': dry_exact,
            'exact_output_required': exact_output_required, 'diagnostics_exact': meta_exact,
            'numeric': numeric, 'diagnostic_comparison': diagnostic, 'stems_descriptive': descriptive_stems,
            'diagnostics': diagnostics, 'failures': failures, 'pass': not failures,
            'scope_not_assessed': UNASSESSED,
            'candidate_media_deleted_on_context_exit': True,
            'meter_scope': 'core stems/observations; not native UI publication'}
        write_json(destination/(fp+'-'+case.name+'.json'), report)
    return report


def run(destination, *, screen=False):
    destination = Path(destination)
    frozen = read(destination/'freeze.json'); check_freeze(frozen)
    module = load_module(SOURCE, 'throughput100_fixtures_selection')
    cases = module.cases()
    entries = {r['name']: r for r in frozen['candidate_build_contents']['builds']}
    if screen:
        selected = [c for c in cases if c.name in frozen['screen_ids']]
        configurations = [('production', Path(entries['strict-default']['argv'][-1]))]
        reportfile, folder = destination/'screen-summary.json', destination/'screen'
    else:
        assert read(destination/'screen-summary.json')['pass'], 'Strict control screen failed'
        selected = cases
        configurations = [(fp, Path(entries[fp]['argv'][-1])) for fp in ('production','off')]
        reportfile, folder = destination/'candidate-summary.json', destination/'candidate'
    folder.mkdir(exist_ok=False)
    summary = {'schema': 'throughput100-worker010-summary-v1', 'freeze': identity(destination/'freeze.json'),
               'screen': screen, 'expected_cases': len(selected)*len(configurations), 'cases': [],
               'complete': False, 'scope_not_assessed': UNASSESSED, 'promotion_accepted': False}
    for fp, binary in configurations:
        for case in selected:
            report = evaluate_case(case, fp, binary, frozen, folder, strict=screen)
            summary['cases'].append({'name':case.name, 'fp':fp, 'pass':report['pass'],
                'failure_count':len(report['failures']), 'failures':report['failures'],
                'output_exact':report['output_exact'], 'dry_stems_exact':report['dry_stems_exact'],
                'report':str(folder/(fp+'-'+case.name+'.json'))})
            summary['pass'] = all(r['pass'] for r in summary['cases'])
            write_json(reportfile, summary)
            print(fp, case.name, 'PASS' if report['pass'] else 'FAIL', len(report['failures']), flush=True)
    summary['complete'] = len(summary['cases']) == summary['expected_cases']
    write_json(reportfile, summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('calibrate','freeze','screen','candidate'))
    parser.add_argument('--build', type=Path, default=ROOT/'candidates/neumaier001/build.json')
    parser.add_argument('--destination', type=Path, default=OWN/'neumaier001')
    args = parser.parse_args()
    if args.action == 'calibrate':
        assert calibrate()['pass']
    elif args.action == 'freeze':
        freeze(args.build, args.destination)
    else:
        run(args.destination, screen=args.action == 'screen')


if __name__ == '__main__':
    main()
