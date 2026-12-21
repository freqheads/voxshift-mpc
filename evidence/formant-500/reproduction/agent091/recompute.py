"""F500 independent retained-evidence reconstruction and pre-diagnostic selection.

No rendering, new reserved data, source mutation or disposed-audio rehash occurs.
DSP Lab supplies provenance; the frozen F500 adapter supplies matrix/catalog and
aggregate policy. This file selects and audits plugin-specific evidence fields.
"""
from pathlib import Path
from collections import Counter
import argparse
import json
import statistics
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'comparison'))
import formant500 as runner
import formant500_models as models
from candidate_host import PARAMETERS
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from formant300_validation import dependency_paths

EVIDENCE = ROOT / 'evidence/formant-500'
OUT = EVIDENCE / 'reproduction/agent091'
RUNS = Path('/private/tmp/voxshift-f500-runs')
EXPECTED = [f'T{i:03}' for i in range(5, 85)]


def read(path):
    return json.loads(Path(path).read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-complete', action='store_true')
    args = parser.parse_args()
    inventory = {}

    def checked(path, expected=None):
        path = Path(path).resolve(strict=True)
        key = str(path)
        if key not in inventory:
            inventory[key] = sha256(path)
        actual = inventory[key]
        if expected is not None:
            assert actual == expected, ('digest', key, actual, expected)
        return {'path': key, 'sha256': actual}

    catalog_path = EVIDENCE / 'development-catalog.json'
    catalog, comparators, inputs, tracked = runner.load_catalog(catalog_path)
    for path, digest in tracked.items():
        checked(path, digest)
    seal_path = EVIDENCE / 'development-seal.json'
    seal_record = checked(seal_path, '76613acf7e56dcb2c2b85bbe7ae636ecbd79b6d386659fa250822ebbb850f5d4')
    seal = read(seal_path)
    assert seal['configuration_ids'] == EXPECTED
    assert seal['status'] == 'frozen_before_first_primary_grid_render'
    assert seal['cases_per_configuration'] == 210 and seal['primary_cases_per_configuration'] == 132
    assert seal['primary_grid_authorized'] is True
    for key in ('precontrol_seal', 'manifest', 'catalog', 'protocol', 'independent_native_audit',
                'independent_source_review', 'dirty_reset_audit', 'source_controls', 'tests'):
        checked(**{'path': seal[key]['path'], 'expected': seal[key]['sha256']})
    precontrol = read(seal['precontrol_seal']['path'])
    assert checked(seal['precontrol_seal']['path'])['sha256'] == seal['precontrol_seal_sha256']
    for item in precontrol['records'] + precontrol['dependency_files']:
        checked(item['path'], item['sha256'])
    runtime_paths = {str(p) for p in dependency_paths()}
    assert {r['path'] for r in precontrol['dependency_files']} == runtime_paths
    assert toolchain() == catalog['dsp_lab'] == seal['dsp_lab'] == precontrol['dsp_lab']
    assert precontrol['framework_sha256'] == bundle_hashes(ROOT / 'framework')
    assert precontrol['sdk_sha256'] == bundle_hashes(ROOT / 'scripts')
    compiler = precontrol['compiler']
    checked(compiler['compiler_path'], compiler['compiler_sha256'])
    checked(compiler['backend_path'], compiler['backend_sha256'])
    checked(compiler['sdk_settings']['path'], compiler['sdk_settings']['sha256'])
    manifest_path = Path(seal['manifest']['path'])
    manifest = read(manifest_path)
    checked(models.__file__, seal['generator_sha256'])
    checked(runner.__file__, seal['adapter_sha256'])
    candidates = {c['candidate_id']: c for c in manifest['candidates']}
    assert list(candidates) == EXPECTED
    # Check every sealed preflight binary/source identity too; these are native
    # own-source artifacts, and no protected reference code is interpreted.
    for item in precontrol['compiled_inputs']:
        checked(item['binary'], item['binary_sha256'])
        project = Path(item['argv'][0])
        assert bundle_hashes(project / 'src') == item['source_sha256']
    for candidate in manifest['candidates'] + manifest['separate_controls']:
        assert models.validate_project(candidate, manifest) == precontrol['source_projects'][candidate['candidate_id']]

    audited = []
    missing = []
    group_records = []
    historical_reference_audio_paths = set()
    counts = Counter()
    for identifier in EXPECTED:
        root = RUNS / identifier
        if not (root / 'summary.json').exists():
            missing.append(identifier)
            continue
        summary = read(root / 'summary.json')
        frozen = read(root / 'frozen.json')
        build = read(root / 'build.json')
        readback = read(root / 'readback.json')
        retention = read(root / 'audio-retention.json')
        candidate = candidates[identifier]
        assert summary['candidate'] == frozen['candidate'] == candidate
        # The runner replaces its human-readable plan selection_score with the
        # aggregate's precise field path when combining frozen+measured.
        assert all(summary[k] == v for k, v in frozen.items() if k != 'selection_score')
        assert frozen['selection_score'] == '132 shifted natural cases, fixed-delay mixed change versus B088'
        assert summary['selection_score'] == 'aggregate.shifted.fixed_delay.vs_B088.natural.mixed_score_db'
        assert 'control' not in candidate and candidate['exact_anchor'] is None
        assert identifier not in {c['candidate_id'] for c in manifest['separate_controls']}
        assert summary['separate_control'] is False
        assert summary['status'] == 'measured_development' and summary['rankable'] is True
        assert summary['new_reference_capture'] is False and summary['split'] == 'development'
        assert summary['case_count'] == readback['case_count'] == 210
        assert summary['primary_case_count'] == 132 and summary['natural_input_count'] == 22
        assert summary['diagnostic_input_count'] == 8
        assert summary['dsp_lab'] == frozen['dsp_lab'] == toolchain()
        assert summary['model_identity'] == models.validate_project(candidate, manifest)
        assert summary['model_identity'] == precontrol['source_projects'][identifier]
        checked(root / 'manifest.json', summary['manifest_sha256'])
        assert summary['manifest_sha256'] == seal['manifest']['sha256']
        checked(catalog_path, summary['catalog_sha256'])
        checked(models.__file__, summary['generator_sha256'])
        checked(root / 'model-provenance.json', summary['model_provenance_sha256'])
        project = Path(candidate['project_dir'])
        assert read(root / 'model-provenance.json') == read(project / 'model-provenance.json')
        assert bundle_hashes(root / 'project/src') == bundle_hashes(project / 'src')
        assert sha256(root / 'project/plugin.json') == sha256(project / 'plugin.json')
        assert set(summary['source_sha256']) == {'project/plugin.json', *('project/src/' + p for p in bundle_hashes(project / 'src'))}
        for path, digest in summary['source_sha256'].items():
            checked(root / path, digest)
        for path, digest in summary['tracked_sha256'].items():
            checked(path, digest)
        assert runtime_paths.issubset(summary['tracked_sha256'])
        assert all(summary['tracked_sha256'][str(p)] == h for p, h in tracked.items())
        assert summary['framework_sha256'] == precontrol['framework_sha256']
        definitions = [f'{k}={v}' for k, v in sorted(candidate['definitions'].items())]
        assert build['definitions'] == summary['definitions'] == definitions
        assert build['build_argv'] == [str(root / 'project'), '--target', 'native', '--toolchain', 'gcc',
                                       '--native-toolchain', 'system',
                                       *[v for d in definitions for v in ('--define', d)]]
        for key in ('compiler_path', 'compiler_sha256', 'compiler_version'):
            assert build[key] == compiler[key]
        assert build['compiler'] == compiler['compiler_command']
        binary_record = checked(build['binary'], build['binary_sha256'])
        assert build['binary_sha256'] == summary['candidate_sha256']
        assert Path(build['binary']) == root / 'project/build/native/voxshift.dylib'
        checked(root / 'build.json', summary['build_provenance_sha256'])
        checked(root / 'readback.json', summary['independent_readback_sha256'])
        assert readback['calibration_case_count'] == len(readback['calibration']) == 4
        assert readback['all_metrics_equal'] is True
        assert readback['control_replay'] is summary['control_replay'] is None
        assert retention == {**runner.AUDIO_RETENTION, 'status': 'verified_then_disposed',
                             'case_count': 210, 'calibration_case_count': 4,
                             'original_workspace': retention['original_workspace']}
        assert summary['audio_retention'] == runner.AUDIO_RETENTION
        assert not Path(retention['original_workspace']).exists()
        assert not list(root.rglob('*.wav'))
        assert not (root / 'failure.json').exists() and not (root / 'failed-audio-workspace').exists()

        studies = {suite: read(root / 'studies' / suite / 'summary.json') for suite in runner.SUITES}
        recomputed = runner.aggregate(studies, comparators)
        assert len(readback['rows']) == len(recomputed['rows']) == 210
        assert len({r['id'] for r in recomputed['rows']}) == 210
        for row in recomputed['rows']:
            row.update(readback['rows'][row['id']])
        for key, value in recomputed.items():
            assert summary[key] == value, (identifier, 'reconstructed', key)
        assert summary['development_eligible'] == (summary['score_db'] < 0)
        assert summary['all_metrics_finite'] is summary['all_audio_finite'] is True
        old_worst = recomputed['aggregate']['shifted']['fixed_delay']['vs_B088']['all']['worst_metric_regressions']
        assert summary['worst_shifted_metric_regression_vs_B088_db'] == max(v['change_db'] for v in old_worst.values())

        captures = []
        offsets = set()
        for suite, study in studies.items():
            study_root = root / 'studies' / suite
            checked(study_root / 'summary.json', summary['study_summary_sha256'][suite])
            assert study['status'] == 'measured'
            assert study['candidate_sha256'] == summary['candidate_sha256']
            assert study['dsp_lab'] == toolchain()
            assert study['calibration'] == summary['calibration'][suite] == read(study_root / 'calibration.json')
            cal = study['calibration']
            measured = cal['measured_impulse_peak_delay_samples']
            assert cal['candidate_offset_frames'] == measured['candidate'] - measured['reference']
            offsets.add(cal['candidate_offset_frames'])
            assert [p['sha256'] for p in study['user_inputs']] == [sha256(p) for p in inputs[suite]]
            for row in study['rows']:
                assert row['path'] == row['id']
                case = study_root / row['path']
                assert read(case / 'comparison.json') == row
                for view in runner.VIEWS:
                    metric = row[view]
                    assert metric['candidate_offset_frames'] == (0 if view == 'raw' else cal['candidate_offset_frames'])
                    assert metric['sample_rate'] == 48000 and metric['normalization'] == 'none'
                captures.append((suite + '/' + row['id'], case, row['settings'], False, cal))
            captures.append((suite + '/calibration', study_root / 'calibration', runner.study.controls(0), True, cal))
        assert len(offsets) == 1
        for case_id, case, settings, calibration, cal in captures:
            suite = case_id.split('/')[0]
            data = readback['calibration'][suite] if calibration else readback['rows'][case_id]
            cm = read(case / 'candidate-manifest.json')
            rm = read(case / 'reference/manifest.json')
            reuse = read(case / 'reference-reuse.json')
            checked(case / 'candidate-manifest.json', data['capture_manifest_sha256']['candidate'])
            checked(case / 'reference/manifest.json', data['capture_manifest_sha256']['reference'])
            checked(Path(reuse['source_case']) / 'reference/manifest.json', reuse['source_manifest_sha256'])
            checked(Path(reuse['source_case']) / 'reference/output.wav', data['audio_sha256']['reference'])
            historical_reference_audio_paths.add(str((Path(reuse['source_case']) / 'reference/output.wav').resolve()))
            assert reuse['source_manifest_sha256'] == data['capture_manifest_sha256']['reference']
            assert cm['plugin_sha256'] == summary['candidate_sha256']
            assert cm['settings'] == settings and rm['settings'] == runner.reference_controls(settings)
            assert cm['readback'] == data['candidate_readback']
            assert rm['readback'] == data['reference_readback'] == runner.reference_controls(settings)
            assert cm['input_sha256'] == rm['input_sha256'] == data['audio_sha256']['input']
            assert cm['output_sha256'] == data['audio_sha256']['candidate']
            assert rm['output_sha256'] == data['audio_sha256']['reference']
            # The licensed-reference archive manifest has no frames field;
            # lengths are retained by the independent readback and metrics.
            assert cm['frames'] == data['frames']
            assert rm['plugin_sha256'] == studies[suite]['reference_sha256']
            assert cm['sample_rate'] == rm['sample_rate'] == 48000
            assert cm['block_size'] == rm['block_size'] == 128
            assert cm['dsp_lab'] == rm['dsp_lab'] == toolchain()
            assert cm['program'] == 0
            assert cm['normalization'] == rm['normalization'] == 'none'
            assert cm['host_latency_compensation'] is rm['host_latency_compensation'] is False
            assert cm['reset'] == 'fresh instance; controls before mains-on'
            assert rm['reset'] == 'fresh instance, reset=False'
            latencies = {'candidate': cm['reported_latency_samples'], 'reference': rm['reported_latency_samples']}
            assert latencies == data['reported_latency_samples'] == cal['reported_latency_samples']
            assert data['all_audio_finite'] is True
            if not calibration:
                assert data['all_metrics_finite'] is True
                source_row, = [r for r in studies[suite]['rows'] if r['id'] == case_id.split('/', 1)[1]]
                assert all(source_row[v]['original_frames'] == data['frames'] for v in runner.VIEWS)
            for name, lower, upper in PARAMETERS:
                assert abs(cm['readback'][name]['units'] - settings[name]) <= 1e-4
                assert abs(cm['readback'][name]['normalized'] - (settings[name] - lower) / (upper - lower)) <= 1e-6
            counts['capture_manifest_pairs'] += 1
        for path in sorted(root.rglob('*.json')):
            checked(path)

        natural_shifted = [r for r in recomputed['rows'] if r['actual_input_class'] == 'natural' and r['settings']['Formant'] != 0]
        assert len(natural_shifted) == 132
        worst_rows = [{'id': row['id'], 'comparator': name, 'metric': metric,
                       'change_db': row['fixed_delay']['vs_' + name]['change_db'][metric]}
                      for row in natural_shifted for name in ('original', 'B088') for metric in runner.METRICS]
        worst = max(r['change_db'] for r in worst_rows)
        entry = {'candidate_id': identifier, 'summary': checked(root / 'summary.json'), 'binary': binary_record,
                 'frozen': checked(root / 'frozen.json'), 'build': checked(root / 'build.json'),
                 'readback': checked(root / 'readback.json'), 'retention': checked(root / 'audio-retention.json'),
                 'score_db': summary['score_db'], 'dR_db': summary['dR_db'], 'dS_db': summary['dS_db'],
                 'eligible': summary['development_eligible'], 'both_mean_components_below_zero_vs_B088': summary['dR_db'] < 0 and summary['dS_db'] < 0,
                 'worst_natural_shifted_component_regression_both_original_B088_db': worst,
                 'worst_natural_shifted_ties': [r for r in worst_rows if r['change_db'] == worst],
                 'retained_scalar_rows_reconstructed_exactly': 210,
                 'raw_fixed_all_aggregate_and_row_fields_equal': True,
                 'capture_manifest_pairs_verified': len(captures), 'cross_suite_neutral_offsets': sorted(offsets),
                 'broad_audio_files_rehashed': 0,
                 'component_comparisons': {name: summary['aggregate']['shifted']['fixed_delay']['vs_' + name]['natural']
                                           for name in runner.COMPARATORS}}
        audited.append(entry)
        # Preserve complete all-case regressions and per-input component groups,
        # complementing the already retained by-suite/by-direction aggregate.
        per_input = {}
        regression_rows = []
        for view in runner.VIEWS:
            per_input[view] = {}
            for name in runner.COMPARATORS:
                key = 'vs_' + name
                per_input[view][key] = {}
                for probe in sorted({r['suite'] + '/' + r['probe'] for r in recomputed['rows']}):
                    members = [r for r in recomputed['rows'] if r['suite'] + '/' + r['probe'] == probe]
                    per_input[view][key][probe] = {}
                    for direction, rows in [('all', members), ('neutral', [r for r in members if r['settings']['Formant'] == 0]),
                                            ('negative', [r for r in members if r['settings']['Formant'] < 0]),
                                            ('positive', [r for r in members if r['settings']['Formant'] > 0]),
                                            ('shifted', [r for r in members if r['settings']['Formant'] != 0])]:
                        per_input[view][key][probe][direction] = {
                            'case_count': len(rows),
                            'mean_change_db': {m: statistics.mean(r[view][key]['change_db'][m] for r in rows) for m in runner.METRICS},
                            'median_change_db': {m: statistics.median(r[view][key]['change_db'][m] for r in rows) for m in runner.METRICS},
                            'mixed_score_db': statistics.mean(r[view][key]['mixed_score_db'] for r in rows)}
                for row in recomputed['rows']:
                    for metric in runner.METRICS:
                        delta = row[view][key]['change_db'][metric]
                        if delta > 0:
                            regression_rows.append({'id': row['id'], 'input_class': row['actual_input_class'],
                                                    'formant': row['settings']['Formant'], 'view': view,
                                                    'comparator': name, 'metric': metric, 'change_db': delta})
        detail_path = OUT / (identifier + '-groups-regressions.json')
        write_json(detail_path, {'candidate_id': identifier, 'summary': entry['summary'],
                                'per_input': per_input, 'all_positive_component_regressions': regression_rows,
                                'by_suite_direction_and_absolute_rows': 'All fields reconstructed exactly; retained in bound summary.'})
        entry['groups_and_all_regressions'] = checked(detail_path)
        counts['cases'] += 210
        counts['primary_cases'] += 132
        counts['calibrations'] += 4
        print(json.dumps({'candidate_id': identifier, 'passed': True, 'score_db': summary['score_db']}), flush=True)

    complete = not missing
    combined_path = EVIDENCE / 'combined-development.json'
    write_json(combined_path, {'status': 'complete_F500_development' if complete else 'incomplete_not_ranked',
                              'expected_candidate_ids': EXPECTED, 'summaries': [r['summary'] for r in audited],
                              'missing_candidate_ids': missing, 'development_seal': seal_record,
                              'meaning': '80 non-control configurations, 210 cases and 132 primary each; all F100-F400 inputs are development; no new F500 reserved access.'})
    report = {'schema': 'voxshift-f500-agent091-retained-reconstruction-v1',
              'status': 'all_80_retained_evidence_and_scalar_reconstruction_passed' if complete else 'incomplete_no_final_ranking',
              'passed': True, 'complete': complete, 'expected_candidate_ids': EXPECTED, 'missing_candidate_ids': missing,
              'configuration_count': len(audited), 'counts': dict(counts), 'runtime': toolchain(),
              'development_seal': seal_record, 'combined_development': checked(combined_path),
              'catalog_tracked_count': len(tracked), 'runtime_dependency_count': len(runtime_paths),
              'preflight_compiled_inputs_checked': len(precontrol['compiled_inputs']),
              'retained_broad_audio_files_rehashed': 0, 'native_renders_by_agent091': 0,
              'retained_historical_reference_audio_files_rehashed': len(historical_reference_audio_paths),
              'new_f500_private_access': False, 'models': audited,
              'audit_driver_failures': [
                  {'log': checked(OUT / 'recompute-attempt001.log'), 'reason': 'Driver assumed every frozen field was unchanged in final summary. Runner intentionally replaces the plan selection_score description with the aggregate field path; exact expected values are now checked.'},
                  {'log': checked(OUT / 'recompute-attempt002.log'), 'reason': 'Driver assumed explicit control:false on non-controls. Manifest uses absent control key for all80 primary declarations; absence and nonmembership in separate_controls are now checked.'},
                  {'log': checked(OUT / 'recompute-attempt003.log'), 'reason': 'Driver assumed frames in archived reference manifest. This schema has no such field; retained independent-readback/candidate lengths and both raw/fixed original_frames are now checked.'}],
              'limitations': ['This is retained-scalar/provenance reconstruction. Successful broad audio was explicitly disposed after the original 210+4 independent native audio readbacks; it is unavailable for rehash or listening.',
                             'All raw/fixed aggregate and row fields were recomputed exactly from retained per-suite scalar dictionaries with the unchanged formant500.aggregate and verified historical catalog; no audio metric was recomputed from disposed broad audio.',
                             'Finite-audio, impulse-peak and sample-readback claims are checked for consistency against retained capture/readback records; they are not fresh waveform measurements.',
                             'No new reserved identities, private manifest/input/output, protected implementation, reference hosting, native rendering, source/dependency changes, fitting, missing-case imputation or qualification claim.']}
    if complete:
        eligible = [r for r in audited if r['eligible']]
        primary = sorted(eligible, key=lambda r: (r['score_db'], r['candidate_id']))
        worst = sorted(eligible, key=lambda r: (r['worst_natural_shifted_component_regression_both_original_B088_db'], r['candidate_id']))
        subset_ids = sorted({r['candidate_id'] for r in primary[:8] + worst[:8]})
        subset = []
        for identifier in subset_ids:
            entry = next(r for r in audited if r['candidate_id'] == identifier)
            subset.append({**{k: entry[k] for k in ('candidate_id', 'summary', 'binary', 'score_db', 'dR_db', 'dS_db',
                                                    'both_mean_components_below_zero_vs_B088', 'worst_natural_shifted_component_regression_both_original_B088_db')},
                           'subset_roles': [role for role, group in [('lowest_primary_up_to_8', primary[:8]), ('lowest_worst_up_to_8', worst[:8])] if entry in group]})
        deterministic = []
        for role, ranking in [('lowest_primary', primary), ('lowest_worst', worst)]:
            if not ranking:
                continue
            winner = ranking[0]
            previous = next((r for r in deterministic if r['binary']['sha256'] == winner['binary']['sha256']), None)
            if previous:
                previous['selection_roles'].append(role)
            else:
                deterministic.append({k: winner[k] for k in ('candidate_id', 'summary', 'binary', 'score_db', 'dR_db', 'dS_db',
                                                            'worst_natural_shifted_component_regression_both_original_B088_db')})
                deterministic[-1]['selection_roles'] = [role]
        config_path = Path('/private/tmp/voxshift-f500-agent001/config.json')
        config = read(config_path)
        names = ['baseline', 'gap-1111f', 'gap-2765f', 'gap-4983f', 'history-125', 'history-500']
        cases = []
        for name in names:
            for formant in (-3, 3):
                case, = [c for c in config['cases'] if c['name'] == name and c['formant'] == formant
                         and c['control'] == 'B088' and c['repeat_of'] is None]
                case_root = config_path.parent / case['id']
                cases.append({'id': f'{name}-F{formant:+d}', 'name': name, 'formant': formant,
                              'existing_case_id': case['id'], 'reference_case_id': case['id'],
                              'input': checked(case['input'], case['input_sha256']),
                              'reference_manifest': checked(case_root / 'reference/manifest.json'),
                              'reference_audio': checked(case_root / 'reference/output.wav')})
        plan = {'schema': 'voxshift-f500-phase-selection-plan-v1',
                'status': 'declared_after_all80_complete_before_any_new_candidate_diagnostic_render',
                'all_80_complete': True,
                'development_reconstruction': {'path': str(EVIDENCE / 'agent091-report.json')},
                'combined_development': checked(combined_path), 'development_seal': seal_record,
                'reference_config': checked(config_path), 'case_ids': [c['id'] for c in cases], 'cases': cases,
                'runtime': toolchain(),
                'eligible_count': len(eligible), 'candidate_scope': 'Deduplicated union of up to8 lowest-primary and up to8 lowest-worst eligible non-control configurations; negative mixed primary mean required.',
                'candidates': subset, 'lowest_primary_top8': [r['candidate_id'] for r in primary[:8]],
                'lowest_worst_top8': [r['candidate_id'] for r in worst[:8]],
                'primary_ranking': [r['candidate_id'] for r in primary], 'worst_ranking': [r['candidate_id'] for r in worst],
                'primary_tie_break': 'Ascending score_db, then candidate_id.',
                'worst_definition': 'Maximum fixed-neutral-offset residual-RMS or spectral-magnitude component delta among all132 natural shifted cases across BOTH original and B088 comparators.',
                'worst_tie_break': 'Ascending worst value, then candidate_id.',
                'deterministic_selected_slots': deterministic,
                'mechanistic_slot_status': 'held_for_agent092_diagnostics; no final third selected',
                'mechanistic_eligibility': 'Additional exact distinct binary from this declared subset; negative mixed mean AND dR_db<0 AND dS_db<0 versus B088. Do not force a third.',
                'score': 'Equally weighted mean absolute wrapped-angle error of all20 candidate-vs-reference condition-minus-baseline H2/H3 phase contrasts: five conditions times two formants times two harmonics. Zero primary weight.',
                'metric_continuity': 'F400 used mean absolute wrapped contrast error. Root clarified before this declaration and before any candidate diagnostic rendering that MAE remains the mechanistic selection score; the initial RMSE proposal was superseded before data. RMSE and maximum absolute wrapped error remain descriptive only.',
                'contrast_definition': 'For each condition/formant/harmonic, delta=angle(exp(i*(phase_condition-phase_baseline))); error=angle(exp(i*(delta_candidate-delta_reference))). Use all20 without fitting or dropping.',
                'contrast_order': [{'condition': name, 'formant': formant, 'harmonic': harmonic}
                                   for name in names[1:] for formant in (-3, 3) for harmonic in (2, 3)],
                'mechanistic_tie_break': 'Ascending mean absolute wrapped contrast error, then primary score_db, then candidate_id.',
                'descriptive_metrics': ['wrapped_angle_rmse_rad', 'maximum_absolute_wrapped_error_rad', 'all20_per_contrast_errors_rad'],
                'projection': {'sample_rate_hz': 48000, 'frequency_hz': 250, 'start_frame': 144000, 'stop_frame': 240000,
                               'harmonics': list(range(1, 9)), 'selected_harmonics': [2, 3], 'channel': 0,
                               'phase_floor_dbfs': -80, 'relative_to_strongest_floor_db': -60},
                'reliability': 'Every selected H2/H3 in condition AND baseline, candidate AND reference, must be >=-80 dBFS AND within60 dB of the strongest H1..H8 measured in that same projection.',
                'complete_required': True,
                'missing_or_unreliable_phase': 'Retain evidence and mark diagnostic model unrankable. No contrast dropping, missing-case imputation, gain/delay/polarity/phase fitting or forced alternative.',
                'source_policy': 'Use DSP Lab harmonic_components and existing F500001/086 interpretation; candidate_host/DSP Lab render frozen own-source native binaries only. Existing reference/input board only; no new reference capture or new F500 private access.',
                'private_access_gate': 'No new F500 private access before final at-most3 exact finalist selection, complete source/binary/build/compiler/backend/SDK/runtime/reference/adapter/protocol freeze, and independent094 public-only attestation.'}
        write_json(EVIDENCE / 'phase-selection-plan.json', plan)
        report.update({'eligible_count': len(eligible), 'both_components_improve_vs_B088_count': sum(r['both_mean_components_below_zero_vs_B088'] for r in eligible),
                       'primary_ranking': [r['candidate_id'] for r in primary], 'worst_ranking': [r['candidate_id'] for r in worst],
                       'phase_subset_ids': subset_ids, 'deterministic_selected_slots': deterministic,
                       'phase_selection_plan': checked(EVIDENCE / 'phase-selection-plan.json'),
                       'final_third_held': True})
    write_json(OUT / 'checked-files.json', [{'path': p, 'sha256': h} for p, h in sorted(inventory.items())])
    report['checked_file_inventory'] = {'path': str(OUT / 'checked-files.json'), 'sha256': sha256(OUT / 'checked-files.json')}
    report['checked_file_count'] = len(inventory)
    report['reproducer'] = {'path': str(Path(__file__).resolve()), 'sha256': sha256(__file__)}
    write_json(EVIDENCE / 'agent091-report.json', report)
    print(json.dumps({'complete': complete, 'configurations': len(audited), 'missing': missing,
                      'report': str(EVIDENCE / 'agent091-report.json'), 'checked_files': len(inventory)}), flush=True)
    if args.require_complete and missing:
        raise SystemExit('Incomplete grid; no final ranking or phase declaration emitted.')


if __name__ == '__main__':
    main()
