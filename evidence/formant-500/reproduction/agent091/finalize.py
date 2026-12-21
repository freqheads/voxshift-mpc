"""Independently reread the retained F500 diagnostic board and select finalists.

DSP Lab owns finite reads, harmonic projections, waveform metrics and hashing.
This adapter checks only F500 artifact bindings, declared contrast arithmetic,
fixed eligibility and deterministic finalist/tie rules. It performs no capture.
"""
from datetime import datetime, timezone
from pathlib import Path
import importlib.util
import json
import math
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'comparison'))
import formant500 as development
import formant500_models as models
from candidate_host import PARAMETERS
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import harmonic_components
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.waveform import compare

EVIDENCE = ROOT / 'evidence/formant-500'
OUT = EVIDENCE / 'reproduction/agent091'
AUDIO = Path('/private/tmp/voxshift-f500-agent092-diagnostic-audio-v3')
CONDITIONS = ('gap-1111f', 'gap-2765f', 'gap-4983f', 'history-125', 'history-500')
FORMS = (-3, 3)


def read(path):
    return json.loads(Path(path).read_text())


def wrapped(value):
    return math.atan2(math.sin(value), math.cos(value))


def projection(audio, phase_math=False):
    z = harmonic_components(audio, 250, 48000, start_frame=144000,
                            stop_frame=240000, max_harmonics=8, channel=0)
    levels = 20 * np.log10(np.maximum(np.abs(z), 1e-20))
    return {'complex': [[float(v.real), float(v.imag)] for v in z],
            'levels_dbfs': levels.tolist(),
            'raw_phase_rad': ([math.atan2(v.imag, v.real) for v in z] if phase_math else np.angle(z).tolist()),
            'phase_reliable': ((levels >= -80) & (levels >= max(levels) - 60)).tolist()}


def score(rows):
    """F500's fixed twenty condition/baseline H2/H3 contrasts; no fitting."""
    contrasts = []
    for condition in CONDITIONS:
        for formant in FORMS:
            cid, bid = f'{condition}-F{formant:+d}', f'baseline-F{formant:+d}'
            for harmonic in (2, 3):
                deltas, reliability = {}, {}
                for role in ('reference', 'candidate'):
                    cond, base = rows[cid][role], rows[bid][role]
                    deltas[role] = wrapped(cond['raw_phase_rad'][harmonic - 1] - base['raw_phase_rad'][harmonic - 1])
                    reliability[role] = {'condition': bool(cond['phase_reliable'][harmonic - 1]),
                                         'baseline': bool(base['phase_reliable'][harmonic - 1])}
                reliable = all(all(v.values()) for v in reliability.values())
                signed = wrapped(deltas['candidate'] - deltas['reference'])
                contrasts.append({'id': f'{cid}/H{harmonic}', 'condition_id': cid, 'baseline_id': bid,
                                  'formant': formant, 'harmonic': harmonic,
                                  'condition_minus_baseline_phase_rad': deltas, 'reliability': reliability,
                                  'missing': [], 'reliable': reliable,
                                  'raw_signed_wrapped_error_rad': signed,
                                  'raw_absolute_wrapped_error_rad': abs(signed),
                                  'scored_error_rad': abs(signed) if reliable else None})
    rankable = len(rows) == 12 and all(c['reliable'] for c in contrasts)
    errors = [c['scored_error_rad'] for c in contrasts] if rankable else []
    return {'contrast_count': 20, 'reliable_contrast_count': sum(c['reliable'] for c in contrasts),
            'rankable': rankable, 'phase_mae_rad': float(np.mean(errors)) if rankable else None,
            'descriptive_phase_rmse_rad': float(np.sqrt(np.mean(np.square(errors)))) if rankable else None,
            'descriptive_phase_max_rad': max(errors) if rankable else None, 'contrasts': contrasts}


def main():
    selection_path = EVIDENCE / 'agent091-selection.json'
    if selection_path.exists():
        raise FileExistsError('Preserve final selection; do not reselect or overwrite.')
    inventory = {}

    def checked(path_or_record, digest=None):
        if isinstance(path_or_record, dict):
            path, expected = path_or_record['path'], path_or_record['sha256']
        else:
            path, expected = path_or_record, digest
        path = Path(path).resolve(strict=True)
        if str(path) not in inventory:
            inventory[str(path)] = sha256(path)
        actual = inventory[str(path)]
        assert expected is None or expected == actual, ('hash', str(path))
        return {'path': str(path), 'sha256': actual}

    plan_record = checked(EVIDENCE / 'phase-selection-plan.json', 'e25072e65f9399db2a28c33f95ad31d0c11bd737523cb7d846ca22bc23239214')
    audit_record = checked(EVIDENCE / 'agent091-report.json', '784b1cb6e18b2e8fc831679655800324b58430e4848b1f5f07e361cea541fbdc')
    public_record = checked(EVIDENCE / 'agent092-diagnostics.json', '12671c677826596fa485e83818fcc5e106d6d3c2271354a93f085cf6b6f589db')
    local_record = checked(AUDIO / 'summary.json', '5aaab3aceb08281e3ddf33483169a52f0e45151acde809a779296be4190ed988')
    freeze_record = checked('/private/tmp/voxshift-f500-agent092-diagnostic-freeze-v3.json', '58fe72ae7c57dc7f2f418d8714704e3fda5be89864633412eeeb87303da1ced9')
    plan, audit = read(plan_record['path']), read(audit_record['path'])
    public, local, freeze = read(public_record['path']), read(local_record['path']), read(freeze_record['path'])
    assert {k: v for k, v in local.items() if k != 'local_full_results'} == public
    assert audit['complete'] is True and audit['configuration_count'] == 80 and not audit['missing_candidate_ids']
    assert plan['all_80_complete'] is True
    checked(audit['checked_file_inventory'])
    checked(audit['combined_development'])
    checked(plan['development_seal'])
    assert freeze['status'] == 'frozen_before_any_selected_candidate_diagnostic_capture'
    assert freeze['phase_selection_plan'] == plan_record
    assert freeze['selected_candidate_captures_so_far'] == freeze['new_reference_captures'] == 0
    assert freeze['private_F500_access'] is False
    execution = read(AUDIO / 'execution-freeze.json')
    execution_record = checked(AUDIO / 'execution-freeze.json')
    assert execution['freeze'] == freeze_record
    authorization_record = checked(execution['authorization'])
    authorization = read(authorization_record['path'])
    assert authorization['status'] == 'root_authorized_diagnostic_subset'
    assert authorization['phase_selection_plan_sha256'] == plan_record['sha256']
    assert authorization['diagnostic_freeze_sha256'] == freeze_record['sha256']
    assert authorization['selected_models'] == [c['candidate_id'] for c in plan['candidates']]
    assert authorization['capture_count'] == 192 and authorization['new_reference_captures'] == 0
    assert authorization['private_F500_access'] is False
    assert public['phase_selection_plan_sha256'] == plan_record['sha256']
    assert public['diagnostic_freeze_sha256'] == freeze_record['sha256']
    assert public['runtime'] == freeze['runtime'] == execution['runtime']
    assert public['runtime']['dsp_lab'] == toolchain()
    for entry in freeze['runtime']['files']:
        checked(entry)
    checked(freeze['runtime']['interpreter'])
    assert public['executing_adapter_sha256'] == authorization['reviewed_adapter_sha256'] == freeze['runtime']['files'][0]['sha256']
    # Reuse the frozen diagnostic adapter's existing provenance validators,
    # never its render/capture entry points. Phase arithmetic below is separate.
    adapter_path = freeze['runtime']['files'][0]['path']
    spec = importlib.util.spec_from_file_location('f500_frozen_phase_adapter', adapter_path)
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    assert adapter.runtime() == freeze['runtime']
    adapter.authorize(freeze, freeze_record['path'], authorization)
    adapter.check_plan(plan)
    adapter.verify_common_runtime(freeze['common_runtime'])
    assert freeze['common_runtime']['dependency_count'] == 3449
    for entry in freeze['common_runtime']['identities']:
        checked(entry)
    checked(freeze['preparation_tests'])
    assert public['projection'] == freeze['projection'] == adapter.PROJECTION
    assert public['timing'] == freeze['timing'] == adapter.TIMING
    assert public['all20_mandatory'] is True and public['new_reference_captures'] == 0
    assert public['new_private_F500_access'] is False

    by_development = {r['candidate_id']: r for r in audit['models']}
    assert len(by_development) == 80
    for entry in by_development.values():
        checked(entry['summary'])
    eligible = [r for r in by_development.values() if r['eligible']]
    primary = sorted(eligible, key=lambda r: (r['score_db'], r['candidate_id']))
    worst = sorted(eligible, key=lambda r: (r['worst_natural_shifted_component_regression_both_original_B088_db'], r['candidate_id']))
    assert [r['candidate_id'] for r in primary] == plan['primary_ranking']
    assert [r['candidate_id'] for r in worst] == plan['worst_ranking']
    assert set(c['candidate_id'] for c in plan['candidates']) == {r['candidate_id'] for r in primary[:8] + worst[:8]}
    assert len(plan['candidates']) == len(freeze['candidates']) == len(local['local_full_results']) == 16

    # Independently reread the existing input/reference/B088 recordings. The
    # old normal-I/O board is development evidence; no control is rerendered.
    board = freeze['existing_board']
    for entry in board['identities']:
        checked(entry)
    config = read(board['reference_config']['path'])
    old_report = read(board['reference_report']['path'])
    old_rows = {r['id']: r for r in old_report['rows']}
    cases = {c['id']: c for c in board['cases']}
    case_ids = [c['id'] for c in plan['cases']]
    references, inputs, b088_measurements = {}, {}, {}
    for declared in plan['cases']:
        case = cases[declared['id']]
        for key in ('id', 'existing_case_id', 'formant', 'input', 'reference_audio', 'reference_manifest'):
            assert declared[key] == case[key]
        source = read_float32_stereo(checked(case['input'])['path'], 48000)
        reference = read_float32_stereo(checked(case['reference_audio'])['path'], 48000)
        assert source.shape == reference.shape == (288000, 2)
        rm = read(checked(case['reference_manifest'])['path'])
        assert rm['settings'] == rm['readback'] == development.reference_controls(development.study.controls(case['formant']))
        assert rm['input_sha256'] == case['input']['sha256']
        assert rm['output_sha256'] == case['reference_audio']['sha256']
        assert rm['sample_rate'] == 48000 and rm['block_size'] == 128
        assert rm['normalization'] == 'none' and rm['host_latency_compensation'] is False
        assert rm['reset'] == 'fresh instance, reset=False'
        assert rm['plugin_sha256'] == board['reference_bundle_hashes']
        measured = projection(reference)
        assert measured == case['measurements']['reference']
        references[case['id']], inputs[case['id']] = (reference, measured), source
        old = old_rows[case['existing_case_id']]
        b088_path = Path(case['reference_audio']['path']).parents[1] / 'candidate.wav'
        b088 = read_float32_stereo(checked(b088_path, old['hashes']['native_audio'])['path'], 48000)
        assert b088.shape == source.shape
        native = projection(b088, phase_math=True)
        assert native['complex'] == case['measurements']['candidate']['complex']
        assert native['raw_phase_rad'] == case['measurements']['candidate']['raw_phase_rad']
        assert native['phase_reliable'] == case['measurements']['candidate']['phase_reliable']
        assert np.max(np.abs(np.asarray(native['levels_dbfs']) - case['measurements']['candidate']['levels_dbfs'])) < 1e-12
        b088_measurements[case['id']] = {'reference': measured, 'candidate': native}
    for case_id, case in cases.items():
        assert np.array_equal(inputs[case_id][144000:240000], inputs[f"baseline-F{case['formant']:+d}"][144000:240000])
    b088_score = score(b088_measurements)
    for key, value in b088_score.items():
        assert public['known_B088_existing_only'][key] == value, ('B088', key)

    recomputed = []
    positive_changes = []
    for item, retained, published in zip(freeze['candidates'], local['local_full_results'], public['results']):
        identifier = item['candidate_id']
        assert identifier == retained['candidate_id'] == published['candidate_id']
        assert retained == read(AUDIO / identifier / 'summary.json')
        assert retained['identity'] == item
        adapter.verify_identity(item)
        for entry in item['identities']:
            checked(entry)
        checked(item['binary'])
        checked(item['summary'])
        assert item['binary'] == by_development[identifier]['binary']
        assert item['summary'] == by_development[identifier]['summary']
        assert retained['capture_attempt_count'] == published['capture_attempt_count'] == 12
        assert retained['retry_count'] == published['retry_count'] == 0
        assert retained['failures'] == published['failures'] == []
        assert len(retained['rows']) == len(retained['independent_second_reads']) == published['independent_second_read_count'] == 12
        assert [r['id'] for r in retained['rows']] == case_ids
        assert {p.name for p in (AUDIO / identifier).iterdir() if p.is_dir()} == set(case_ids)
        measured_rows = {}
        for row, pub_row, reread in zip(retained['rows'], published['case_scalars'], retained['independent_second_reads']):
            case = cases[row['id']]
            assert all(row[k] == v for k, v in pub_row.items())
            assert reread['case_id'] == row['id']
            assert reread['raw_components_equal'] is reread['raw_metrics_equal'] is reread['controls_and_shape_equal'] is True
            assert row['candidate_audio'] == reread['candidate_audio']
            assert row['candidate_manifest'] == reread['candidate_manifest']
            assert case['input'] == reread['input'] and case['reference_audio'] == reread['reference_audio']
            audio_record = checked(row['candidate_audio'])
            manifest_record = checked(row['candidate_manifest'])
            assert Path(audio_record['path']).parent == AUDIO / identifier / row['id']
            audio = read_float32_stereo(audio_record['path'], 48000)
            assert audio.shape == tuple(row['shape']) == (288000, 2)
            manifest = read(manifest_record['path'])
            assert manifest['plugin_sha256'] == item['binary']['sha256']
            assert manifest['input_sha256'] == case['input']['sha256']
            assert manifest['output_sha256'] == row['candidate_output_sha256'] == audio_record['sha256']
            settings = development.study.controls(case['formant'])
            assert manifest['settings'] == settings
            assert manifest['sample_rate'] == 48000 and manifest['block_size'] == 128
            assert manifest['frames'] == 288000 and manifest['program'] == 0
            assert manifest['normalization'] == 'none' and manifest['host_latency_compensation'] is False
            assert manifest['reset'] == 'fresh instance; controls before mains-on'
            assert manifest['dsp_lab'] == toolchain()
            assert manifest['readback'] == row['readback']
            for name, lower, upper in PARAMETERS:
                assert abs(manifest['readback'][name]['units'] - settings[name]) <= 1e-4
                assert abs(manifest['readback'][name]['normalized'] - (settings[name] - lower) / (upper - lower)) <= 1e-6
            assert manifest['reported_latency_samples'] == row['reported_latency_samples'] == item['calibration']['f100']['reported_latency_samples']['candidate']
            assert all(c['reported_latency_samples']['candidate'] == row['reported_latency_samples'] for c in item['calibration'].values())
            config_path = Path(audio_record['path']).parent / 'candidate-config.json'
            assert read(config_path) == {'plugin': item['binary']['path'], 'rate': 48000, 'block': 128, 'controls': settings}
            checked(config_path)
            first_path = Path(audio_record['path']).parent / 'measurement-first-read.json'
            first = read(first_path)
            assert all(row[k] == v for k, v in first.items())
            checked(first_path)
            reference, reference_measurement = references[row['id']]
            measurement = projection(audio)
            assert row['measurements'] == {'reference': reference_measurement, 'candidate': measurement}
            assert compare(reference, audio, 48000) == row['raw_full']
            assert compare(reference[144000:240000], audio[144000:240000], 48000) == row['raw_coherent_window']
            measured_rows[row['id']] = {'reference': reference_measurement, 'candidate': measurement}
        calculated = score(measured_rows)
        for contrast, baseline in zip(calculated['contrasts'], b088_score['contrasts']):
            assert contrast['id'] == baseline['id']
            contrast['known_B088_absolute_wrapped_error_rad'] = baseline['raw_absolute_wrapped_error_rad']
            delta = contrast['raw_absolute_wrapped_error_rad'] - baseline['raw_absolute_wrapped_error_rad']
            contrast['descriptive_error_change_vs_existing_B088_rad'] = delta
            if delta > 0:
                positive_changes.append({'candidate_id': identifier, **contrast})
        for key, value in calculated.items():
            assert retained[key] == published[key] == value, (identifier, key)
        assert calculated['rankable'] is True and calculated['reliable_contrast_count'] == 20
        recomputed.append({'candidate_id': identifier, **{k: v for k, v in calculated.items() if k != 'contrasts'},
                           'contrasts': calculated['contrasts'], 'development': item['development_summary'],
                           'binary': item['binary'], 'summary': item['summary'],
                           'both_mean_components_below_B088': item['dR_db'] < 0 and item['dS_db'] < 0})
        print(json.dumps({'candidate_id': identifier, 'verified_retained_audio': 12,
                          'phase_mae_rad': calculated['phase_mae_rad']}), flush=True)
    assert len(list(AUDIO.rglob('candidate.wav'))) == 192
    assert not list(AUDIO.rglob('failure.json'))
    # Recheck public execution/runtime and all selected binaries after reading.
    adapter.verify_common_runtime(freeze['common_runtime'])
    assert adapter.runtime() == freeze['runtime']
    for item in freeze['candidates']:
        adapter.verify_identity(item)

    # Preserve all320 contrasts and all positive B088 componentwise diagnostic
    # changes. MAE is zero-primary-weight development evidence, not a pass gate.
    phase_ranking = sorted(recomputed, key=lambda r: (r['phase_mae_rad'], by_development[r['candidate_id']]['score_db'], r['candidate_id']))
    assert public['ranked_declared_subset'] == [{'candidate_id': r['candidate_id'], 'phase_mae_rad': r['phase_mae_rad']} for r in phase_ranking]
    selected, selected_hashes = [], set()
    for role, winner in [('lowest_primary', primary[0]), ('lowest_worst', worst[0])]:
        if winner['binary']['sha256'] in selected_hashes:
            next(c for c in selected if c['binary_sha256'] == winner['binary']['sha256'])['selection_roles'].append(role)
            continue
        phase = next(r for r in recomputed if r['candidate_id'] == winner['candidate_id'])
        selected.append({'candidate_id': winner['candidate_id'], 'selection_role': role, 'selection_roles': [role],
                         'summary': winner['summary'], 'binary': winner['binary'], 'binary_sha256': winner['binary']['sha256'],
                         'score_db': winner['score_db'], 'dR_db': winner['dR_db'], 'dS_db': winner['dS_db'],
                         'worst_shifted_component_db': winner['worst_natural_shifted_component_regression_both_original_B088_db'],
                         'phase_score_rad': phase['phase_mae_rad']})
        selected_hashes.add(winner['binary']['sha256'])
    mechanism_eligible, mechanism_excluded = [], []
    for row in phase_ranking:
        current = by_development[row['candidate_id']]
        reasons = []
        if not current['eligible']:
            reasons.append('nonnegative_primary_or_noneligible')
        if not current['dR_db'] < 0 or not current['dS_db'] < 0:
            reasons.append('both_mean_components_not_below_zero_vs_B088')
        if row['binary']['sha256'] in selected_hashes:
            reasons.append('exact_binary_already_selected')
        if not row['rankable']:
            reasons.append('incomplete_or_unreliable_diagnostic')
        if reasons:
            mechanism_excluded.append({'candidate_id': row['candidate_id'], 'reasons': reasons})
        else:
            mechanism_eligible.append(row)
    if mechanism_eligible:
        phase = mechanism_eligible[0]
        winner = by_development[phase['candidate_id']]
        selected.append({'candidate_id': winner['candidate_id'], 'selection_role': 'additional_mechanistic_alternative',
                         'selection_roles': ['additional_mechanistic_alternative'], 'summary': winner['summary'],
                         'binary': winner['binary'], 'binary_sha256': winner['binary']['sha256'],
                         'score_db': winner['score_db'], 'dR_db': winner['dR_db'], 'dS_db': winner['dS_db'],
                         'worst_shifted_component_db': winner['worst_natural_shifted_component_regression_both_original_B088_db'],
                         'phase_score_rad': phase['phase_mae_rad']})
    assert len(selected) <= 3 and len({c['binary_sha256'] for c in selected}) == len(selected)
    for entry in selected:
        summary = read(entry['summary']['path'])
        entry['candidate'] = summary['candidate']
        entry['build'] = checked(Path(entry['summary']['path']).parent / 'build.json', summary['build_provenance_sha256'])
        assert summary['development_eligible'] is True and summary['score_db'] < 0 and summary['separate_control'] is False
        checked(entry['binary'])

    diagnostic_audit_path = EVIDENCE / 'agent091-diagnostic-audit.json'
    write_json(OUT / 'finalize-checked-files.json', [{'path': p, 'sha256': h} for p, h in sorted(inventory.items())])
    diagnostic_audit = {'schema': 'voxshift-f500-agent091-independent-diagnostic-audit-v1', 'passed': True,
                        'phase_selection_plan': plan_record, 'diagnostic_freeze': freeze_record,
                        'root_authorization': authorization_record, 'execution_freeze': execution_record,
                        'public_diagnostics': public_record, 'local_full_diagnostics': local_record,
                        'native_candidate_audio_files_reread_rehashed_projected': 192,
                        'existing_reference_audio_files_reread_rehashed_projected': 12,
                        'existing_B088_audio_files_reread_rehashed_projected': 12,
                        'independently_recomputed_full_and_coherent_metric_pairs': 192,
                        'independently_recomputed_contrasts': 320, 'reliable_contrasts': 320,
                        'rankable_models': 16, 'new_native_renders': 0, 'new_reference_captures': 0,
                        'new_f500_private_access': False, 'runtime_dependency_count': 3449,
                        'runtime_checked_before_after': True, 'all_diagnostic_case_records_exact': True,
                        'known_B088_existing_only': b088_score,
                        'models': recomputed, 'all_positive_per_contrast_error_changes_vs_existing_B088': positive_changes,
                        'positive_per_contrast_error_change_count': len(positive_changes),
                        'all16_mean_phase_errors_worse_than_existing_B088': all(r['phase_mae_rad'] > b088_score['phase_mae_rad'] for r in recomputed),
                        'checked_file_count': len(inventory), 'checked_files': checked(OUT / 'finalize-checked-files.json'),
                        'reproducer': checked(__file__),
                        'scope': 'Independent retained audio/metric/phase/provenance readback only. No render, new reservation access, source/dependency edit, fit, threshold change or qualification claim.'}
    write_json(diagnostic_audit_path, diagnostic_audit)
    primary_ties = [r['candidate_id'] for r in primary if r['score_db'] == primary[0]['score_db']]
    worst_ties = [r['candidate_id'] for r in worst if r['worst_natural_shifted_component_regression_both_original_B088_db'] == worst[0]['worst_natural_shifted_component_regression_both_original_B088_db']]
    mechanism_ties = ([r['candidate_id'] for r in mechanism_eligible if r['phase_mae_rad'] == mechanism_eligible[0]['phase_mae_rad']] if mechanism_eligible else [])
    selection = {'schema': 'voxshift-f500-agent091-final-selection-v1',
                 'status': 'finalists_selected_before_reserved_access', 'created_utc': datetime.now(timezone.utc).isoformat(),
                 'selection_rule': 'At most3 exact distinct eligible binaries. Lowest primary (score_db, candidate_id); lowest worst (maximum natural shifted component regression across BOTH original/B088 fixed-neutral-offset views, candidate_id); additional declared-subset mechanistic alternative (all20 wrapped-angle MAE, primary score_db, candidate_id), requiring BOTH mean components<0 vsB088 and skipping selected binary hashes. No forced extra.',
                 'candidates': selected, 'combined_development': checked(audit['combined_development']),
                 'independent_development_audit': audit_record, 'phase_selection_plan': plan_record,
                 'diagnostic_freeze': freeze_record, 'root_diagnostic_authorization': authorization_record,
                 'phase_board': local_record, 'public_phase_board': public_record,
                 'independent_diagnostic_audit': checked(diagnostic_audit_path),
                 'phase_subset_ids': [c['candidate_id'] for c in plan['candidates']],
                 'complete_80_configuration_ranking': {'primary': plan['primary_ranking'], 'worst': plan['worst_ranking']},
                 'phase_ranking_with_fixed_tie_rule': [{'candidate_id': r['candidate_id'], 'phase_mae_rad': r['phase_mae_rad'],
                                                        'score_db': by_development[r['candidate_id']]['score_db']} for r in phase_ranking],
                 'mechanistic_eligible_additional_ranking': [r['candidate_id'] for r in mechanism_eligible],
                 'mechanistic_exclusions': mechanism_excluded,
                 'ties': {'lowest_primary_equal_score_ids': primary_ties, 'lowest_worst_equal_value_ids': worst_ties,
                          'mechanistic_equal_MAE_ids': mechanism_ties, 'unresolved_ties': False,
                          'tie_resolution': 'Primary/worst ties use ID; mechanistic ties use primary score then ID. No metric rounding or tolerance is used for selection.'},
                 'diagnostic_weight_in_primary': 0,
                 'metric_continuity': plan['metric_continuity'],
                 'diagnostic_regressions': {'known_B088_MAE_rad': b088_score['phase_mae_rad'],
                                            'all16_MAE_worse_than_B088': diagnostic_audit['all16_mean_phase_errors_worse_than_existing_B088'],
                                            'positive_per_contrast_error_changes_vs_B088': len(positive_changes),
                                            'all320_retained_in_independent_audit': True,
                                            'eligibility_note': 'No B088 phase-improvement threshold was predeclared. The additional slot is lowest valid MAE within the declared subset with both mean components<0; selection makes no mechanistic-superiority claim.'},
                 'new_f500_private_access': False,
                 'remaining_private_access_gates': ['Complete exact source/binary/build/compiler/backend/SDK/runtime/reference/adapter/protocol freeze.',
                                                   'Independent094 public-only attestation of that completed seal before new reserved access.'],
                 'qualification_claim': False, 'production_changed': False, 'installed_plugin_changed': False,
                 'limitations': ['All broad development audio was explicitly disposed after its original independent readback; broad metrics were reconstructed from retained scalar evidence, not fresh waveform remeasurement.',
                                 'Selected diagnostic audio remains retained and was independently reread here; this diagnostic has zero primary weight and covers only the declared16-model subset at Formant±3.',
                                 'Every declared model has worse diagnostic MAE than existing B088. Selection of an additional relative subset alternative does not establish phase fidelity, sonic identity, fresh qualification, listening or hardware acceptance.',
                                 'No private access, retuning, replacement, new selection criterion, source/dependency edit, rerender, control/reference capture, installation, merge or promotion occurred.']}
    write_json(selection_path, selection)
    print(json.dumps({'status': selection['status'], 'selected': [{'candidate_id': c['candidate_id'], 'role': c['selection_role'],
                      'binary_sha256': c['binary_sha256']} for c in selected],
                      'selection_sha256': sha256(selection_path), 'diagnostic_audit_sha256': sha256(diagnostic_audit_path),
                      'positive_contrast_changes_vs_B088': len(positive_changes)}), flush=True)


if __name__ == '__main__':
    main()
