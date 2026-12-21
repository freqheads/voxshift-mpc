#!/usr/bin/env python3
"""Summarize existing P100 Formant descriptors; never load or fit audio."""
import argparse
import ast
import hashlib
import json
import math
import sys
from pathlib import Path

EXPECTED_BASELINE = 'b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'
ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / 'evidence/parameter-100'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def db(value):
    return 20 * math.log10(max(value, 1e-30))


def extent(values):
    return [min(values), max(values)] if values else None


def shape_summary(shape, intended, floor):
    grid, loss = shape['shift_grid_st'], shape['loss_curve_db2']
    assert len(grid) == len(loss) and loss
    best = min(range(len(loss)), key=loss.__getitem__)
    assert grid[best] == shape['shift_st']
    assert abs(math.sqrt(loss[best]) - shape['fit_rms_db']) < 1e-12
    near = [i for i, value in enumerate(loss) if value <= loss[best] + shape['near_minimum_delta_db2']]
    intervals = []
    for index in near:
        if not intervals or index != intervals[-1][-1] + 1:
            intervals.append([index])
        else:
            intervals[-1].append(index)
    width = grid[near[-1]] - grid[near[0]]
    assert abs(width - shape['near_minimum_width_st']) < 1e-12
    minima = [i for i in range(1, len(loss) - 1)
              if loss[i] <= loss[i - 1] and loss[i] <= loss[i + 1] and i != best]
    minima.sort(key=loss.__getitem__)
    shift = shape['shift_st']
    return {
        'shift_st': shift, 'envelope_ratio': 2 ** (shift / 12),
        'shift_minus_intended_st': shift - intended,
        'fitted_direction': 'up' if shift > 0 else 'down' if shift < 0 else 'neutral',
        'harmonic_count': shape['harmonic_count'],
        'fit_rms_db': shape['fit_rms_db'],
        'near_minimum_width_st': width,
        'near_minimum_intervals_st': [[grid[item[0]], grid[item[-1]]] for item in intervals],
        'next_local_minimum': None if not minima else {
            'shift_st': grid[minima[0]], 'loss_above_best_db2': loss[minima[0]] - loss[best]},
        'profiled_common_level_offset_db': shape['profiled_level_offset_db'],
        'raw_harmonic_level_range_dbfs': extent(shape['raw_levels_dbfs']),
        'raw_harmonic_cells_below_shape_floor': sum(v < floor for v in shape['raw_levels_dbfs']),
        'best_at_search_boundary': best in (0, len(grid) - 1),
    }


def band_union(ref, native, spec):
    indices = spec['shape_band_indices']
    a = [ref['band_mean_power_dbfs'][i] for i in indices]
    b = [native['band_mean_power_dbfs'][i] for i in indices]
    peak_a = [max(x[c] for x in a) for c in (0, 1)]
    peak_b = [max(x[c] for x in b) for c in (0, 1)]
    masks = []
    errors = []
    selected = []
    floor_counts = [0, 0]
    for local, original in enumerate(indices):
        for channel in (0, 1):
            av, bv = a[local][channel], b[local][channel]
            active_a = av >= spec['active_absolute_floor_dbfs'] and av >= peak_a[channel] - spec['active_within_each_output_peak_db']
            active_b = bv >= spec['active_absolute_floor_dbfs'] and bv >= peak_b[channel] - spec['active_within_each_output_peak_db']
            masks.append((active_a, active_b))
            if active_a or active_b:
                delta = max(bv, spec['shape_floor_dbfs']) - max(av, spec['shape_floor_dbfs'])
                selected.append(delta)
                errors.append((abs(delta), original, channel, delta))
                floor_counts[0] += av < spec['shape_floor_dbfs']
                floor_counts[1] += bv < spec['shape_floor_dbfs']
    offset = sum(selected) / len(selected) if selected else None
    # A band is listed once even where synthetic stereo duplicates its channels.
    top = []
    for _, index, channel, delta in sorted(errors, reverse=True):
        if any(item['band_hz'] == spec['edges_hz'][index:index + 2] for item in top):
            continue
        top.append({'band_hz': spec['edges_hz'][index:index + 2], 'channel': channel,
                    'native_minus_lab_db_after_declared_floor': delta})
        if len(top) == 3:
            break
    return {
        'active_union_cells': sum(x or y for x, y in masks),
        'lab_only_active_cells': sum(x and not y for x, y in masks),
        'native_only_active_cells': sum(y and not x for x, y in masks),
        'shared_active_cells': sum(x and y for x, y in masks),
        'absolute_band_rms_error_db': math.sqrt(sum(x*x for x in selected) / len(selected)) if selected else None,
        'shape_only_profiled_level_offset_db': offset,
        'shape_only_band_rms_error_db': math.sqrt(sum((x-offset)**2 for x in selected) / len(selected)) if selected else None,
        'active_union_floor_cells_lab_native': floor_counts,
        'largest_absolute_band_differences': top,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, default=Path('/private/tmp/voxshift-p100-runs/baseline-001/report.json'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert digest(args.baseline) == EXPECTED_BASELINE
    report = read(args.baseline)
    assert report['completed_audio_outputs'] == 338 and report['status'] == 'complete_measured_baseline'
    policy_path = EVIDENCE / 'protocol-v2.json'
    policy = read(policy_path)
    calibration_path = EVIDENCE / 'shape-calibration.json'
    calibration = read(calibration_path)
    proof_path = EVIDENCE / 'agent004-calibration-source-equivalence.json'
    proof = read(proof_path)
    feature_path = ROOT / 'comparison/parameter100_features.py'
    assert digest(feature_path) == proof['current_feature_file_sha256']
    source = feature_path.read_text()
    node = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == 'shape_fit')
    shape_source = '\n'.join(source.splitlines()[node.lineno - 1:node.end_lineno]) + '\n'
    assert hashlib.sha256(shape_source.encode()).hexdigest() == proof['shape_fit_function_sha256']
    assert calibration['descriptor_source_sha256'] == proof['calibrated_source_sha256']
    assert calibration['policy_sha256'] == digest(policy_path)
    family_path = EVIDENCE / 'agent012-baseline-pitch-family.json'
    family = read(family_path)
    assert family['baseline_report_sha256'] == EXPECTED_BASELINE
    family_rows = {r['id']: r for r in family['rows'] if r['family'] == 'Formant'}
    public_path = EVIDENCE / 'baseline-summary.json'
    public_rows = {r['id']: r for r in read(public_path)['rows']}
    measurement_paths = set()
    measurement_digests = []
    rows = []
    for row in report['rows']:
        if row['family'] != 'Formant':
            continue
        assert row['feature_comparison'] == public_rows[row['id']]['feature_comparison']
        intended = row['controls']['Formant']
        synthetic = row['profile'] in ('H125', 'H250')
        alias = row['profile'] if synthetic else 'natural-anchor-' + str(int(row['profile'][1:]))
        item = {'id': alias + '/' + row['case_id'], 'expected_shift_st': intended,
                'expected_envelope_ratio': 2 ** (intended / 12),
                'synthetic_analytic_envelope_applicable': synthetic}
        if synthetic:
            ideal = next(r for r in calibration['rows']
                         if r['source_f0_hz'] == int(row['profile'][1:]) and
                         r['pitch_st'] == 0 and r['formant_st'] == intended and r['common_level_db'] == 0)
            item['related_ideal_pitch0_calibration'] = {
                key: ideal[key] for key in ('harmonic_count', 'shift_st', 'fit_rms_db', 'near_minimum_width_st')}
        measurements = {}
        for backend, id_key in [('native', 'native_id'), ('reference', 'reference_id')]:
            cap = report['captures'][backend][row[id_key]]
            path = Path(cap['measurement']['path'])
            assert digest(path) == cap['measurement']['sha256']
            measurement_paths.add(path)
            measurement_digests.append(cap['measurement']['sha256'])
            measurements[backend] = read(path)
            fixed = measurements[backend]['fixed_neutral_time']
            assert len(fixed['windows']) == 1
            window = fixed['windows'][0]
            output = {'window_rms_dbfs_per_channel': [db(v) for v in window['rms_per_channel']]}
            if synthetic:
                output['shape'] = shape_summary(window['shape_fit'], intended, policy['analysis']['bands']['shape_floor_dbfs'])
                pitch = family_rows[row['id']][backend]
                assert pitch['status'] == 'supported_present_fundamental'
                output['existing_family_adjudication'] = {
                    key: pitch[key] for key in ('status', 'adjudicated_fundamental_hz', 'resolved_frequency_minus_intended_cents')}
            else:
                assert 'shape_fit' not in window
                output['shape_resolution'] = 'unavailable: natural source is outside the calibrated synthetic-envelope model'
            item['lab' if backend == 'reference' else backend] = output
        for view in ('fixed_neutral_time', 'raw'):
            union = band_union(measurements['reference'][view]['windows'][0],
                               measurements['native'][view]['windows'][0], policy['analysis']['bands'])
            existing = row['feature_comparison'][view]['windows'][0]
            assert union['active_union_cells'] == existing['active_band_channel_cells']
            assert union['native_only_active_cells'] == existing['candidate_only_active_band_channel_cells']
            for derived, recorded in [('absolute_band_rms_error_db', 'absolute_band_rms_error_db'),
                                      ('shape_only_profiled_level_offset_db', 'shape_only_profiled_level_offset_db'),
                                      ('shape_only_band_rms_error_db', 'shape_only_rms_error_db')]:
                assert abs(union[derived] - existing[recorded]) < 1e-9
            union['native_minus_lab_window_rms_db_per_channel'] = existing['rms_level_delta_db_per_channel']
            if view == 'fixed_neutral_time':
                item['fixed_neutral_time_band_comparison'] = union
            else:
                item['raw_view_comparison'] = {key: value for key, value in union.items()
                                               if key != 'largest_absolute_band_differences'}
                if synthetic:
                    item['raw_minus_fixed_shape_shift_st_native_lab'] = [
                        measurements[b]['raw']['windows'][0]['shape_fit']['shift_st'] -
                        measurements[b]['fixed_neutral_time']['windows'][0]['shape_fit']['shift_st']
                        for b in ('native', 'reference')]
        if synthetic:
            item['native_minus_lab_fitted_shift_st'] = item['native']['shape']['shift_st'] - item['lab']['shape']['shift_st']
        rows.append(item)
    assert len(rows) == 26 and sum(r['synthetic_analytic_envelope_applicable'] for r in rows) == 18
    synth = [r for r in rows if r['synthetic_analytic_envelope_applicable']]
    natural = [r for r in rows if not r['synthetic_analytic_envelope_applicable']]
    result = {
        'schema': 'voxshift-p100-agent017-formant-envelope-v1',
        'status': 'complete_existing_descriptor_audit',
        'baseline_report_sha256': EXPECTED_BASELINE,
        'baseline_outputs_verified_by_parent': 338,
        'scope': 'All 18 Formant H125/H250 states and four anonymous natural anchors at both endpoints; retained descriptors only.',
        'provenance': {'baseline': str(args.baseline), 'public_baseline_summary_sha256': digest(public_path),
                       'python': sys.executable,
                       'policy_sha256': digest(policy_path), 'shape_calibration_sha256': digest(calibration_path),
                       'calibration_source_equivalence_sha256': digest(proof_path),
                       'existing_pitch_family_sha256': digest(family_path),
                       'shape_fit_function_sha256': proof['shape_fit_function_sha256'],
                       'unique_measurement_files_hash_checked': len(measurement_paths),
                       'measurement_digest_multiset_sha256': hashlib.sha256('\n'.join(sorted(measurement_digests)).encode()).hexdigest(),
                       'script_sha256': digest(Path(__file__)),
                       'full_loss_curves': 'Existing measurement JSON files referenced by the complete local baseline report; no curves or individual PCM hashes republished.'},
        'measurement_policy': {'equation': 'E(f)=.03 exp(-f/9000)+exp(-.5((f-800)/180)^2)+.7 exp(-.5((f-1600)/240)^2)+.5 exp(-.5((f-3200)/360)^2); compare dB(E(f/2^(s/12)))',
                               'shift_grid_st': policy['analysis']['shape_fixture_fit']['shift_grid_st'],
                               'band_hz': policy['analysis']['shape_fixture_fit']['frequency_band_hz'],
                               'near_minimum_delta_db2': .25,
                               'shape_floor_dbfs': policy['analysis']['bands']['shape_floor_dbfs'],
                               'spectral_active_floor_dbfs': policy['analysis']['bands']['active_absolute_floor_dbfs'],
                               'spectral_active_within_each_output_peak_db': policy['analysis']['bands']['active_within_each_output_peak_db'],
                               'neutral_delay_frames_native_lab': [2048, 2419],
                               'offset_interpretation': 'The existing common dB offset is a shape-only diagnostic. It never changes captured audio or raw absolute levels.',
                               'resolution_interpretation': '0.05-st search spacing and +0.25-dB2 near-minimum widths are descriptive, not confidence intervals or pass flags.'},
        'calibration': {key: calibration[key] for key in ('evaluations', 'unique_harmonic_shift_grids', 'max_abs_shift_error_st', 'max_abs_profiled_offset_error_db', 'max_fit_rms_db', 'near_minimum_width_st_range', 'input_floor_active_cases')},
        'aggregate': {
            'native_max_abs_shift_error_st': max(abs(r['native']['shape']['shift_minus_intended_st']) for r in synth),
            'lab_max_abs_shift_error_st': max(abs(r['lab']['shape']['shift_minus_intended_st']) for r in synth),
            'max_abs_native_minus_lab_fitted_shift_st': max(abs(r['native_minus_lab_fitted_shift_st']) for r in synth),
            'native_fit_rms_db_range': extent([r['native']['shape']['fit_rms_db'] for r in synth]),
            'lab_fit_rms_db_range': extent([r['lab']['shape']['fit_rms_db'] for r in synth]),
            'synthetic_near_minimum_width_st_range': extent([r[b]['shape']['near_minimum_width_st'] for r in synth for b in ('native', 'lab')]),
            'synthetic_nonconnected_near_minimum_sets': sum(len(r[b]['shape']['near_minimum_intervals_st']) != 1 for r in synth for b in ('native', 'lab')),
            'synthetic_shape_floor_cells': sum(r[b]['shape']['raw_harmonic_cells_below_shape_floor'] for r in synth for b in ('native', 'lab')),
            'synthetic_absolute_band_rms_error_db_range': extent([r['fixed_neutral_time_band_comparison']['absolute_band_rms_error_db'] for r in synth]),
            'synthetic_shape_only_band_rms_error_db_range': extent([r['fixed_neutral_time_band_comparison']['shape_only_band_rms_error_db'] for r in synth]),
            'synthetic_native_minus_lab_window_rms_db_range': extent([v for r in synth for v in r['fixed_neutral_time_band_comparison']['native_minus_lab_window_rms_db_per_channel']]),
            'natural_absolute_band_rms_error_db_range': extent([r['fixed_neutral_time_band_comparison']['absolute_band_rms_error_db'] for r in natural]),
            'natural_shape_only_band_rms_error_db_range': extent([r['fixed_neutral_time_band_comparison']['shape_only_band_rms_error_db'] for r in natural]),
            'natural_native_minus_lab_window_rms_db_range': extent([v for r in natural for v in r['fixed_neutral_time_band_comparison']['native_minus_lab_window_rms_db_per_channel']]),
            'max_abs_raw_fixed_fitted_shift_delta_st': max(abs(v) for r in synth for v in r['raw_minus_fixed_shape_shift_st_native_lab'])},
        'rows': rows,
        'limits': ['The existing family report establishes input-f0 preservation for all 18 synthetic Formant rows in both processors; no family estimator is rerun.',
                   'First YIN and strongest partial alone are not fundamental adjudications. Sparse sampling, weak/subfloor evidence and model mismatch do not become a pass from a narrow minimum.',
                   'Related ideal pitch-zero calibration rows use exact fundamental grids, which include the 8-kHz endpoint; measured slightly higher first-YIN grids omit that endpoint. They are calibration context, not identical sampled grids.',
                   'Natural anchors have no calibrated E-envelope shift estimate; no direction, ratio, width or pitch-family claim is made for those rows.',
                   'No new signal score, pooled score, listening result or sonic-identity verdict.'],
        'new_audio_reads': 0, 'new_audio_fits': 0, 'host_loads': 0, 'renders': 0,
        'dsp_runtime_source_changes': [], 'private_input_or_manifest_reads': 0,
    }
    args.output.write_text(json.dumps(result, separators=(',', ':'), allow_nan=False) + '\n')
    print(json.dumps({'output': str(args.output), 'bytes': args.output.stat().st_size,
                      'rows': len(rows), 'aggregate': result['aggregate']}, indent=2))


if __name__ == '__main__':
    main()
