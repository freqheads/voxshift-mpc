#!/usr/bin/env python3
"""Reduce hash-checked retained QBOUND families; never read or render audio."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from dsp_lab.provenance import sha256, write_json
import parameter100 as core
import parameter100_pitch_family as families

EVIDENCE = ROOT / 'evidence' / 'parameter-100'
RUN = Path('/private/tmp/voxshift-p100-runs/agent045-quantize-boundaries-002')
EXPECTED = {
    'report': '22a61914087b05dd5cb607eb69e16b2b4d7600904a71acc89a6062d56e451af2',
    'plan': '7e7d9b0b45b50ba17e04c52ae5a2f3911faf140ae6adf8a42d73ff90fac8b0dd',
    'scalars': 'd3b9e6985c05c94f3cb955fd6bd52e3001de92cb7a7203e99c523cd34ab06075',
    'observations': 'a1c4ae9696ca8b8785adaad06056f49bee620f5e413f5871c5ee87a0f11ae7f2',
    'diagnostics': '256d4e8b5a446a580c59804bb0866b39dd8613905a5a0ec9ce312fe576742b82',
    'method': '56aa65744828a1fe5191bf625125f41609994e4651e7839601180e6c73b52f4a',
}
VIEWS = ('raw', 'fixed_neutral_time')
PROCESSORS = ('native', 'reference')


def checked_json(path, digest):
    return core.read(core.checked_file({'path': str(path), 'sha256': digest}))


def compact_family_agrees(full, compact):
    hz = full['adjudicated_fundamental_hz']
    midi = 69 + 12 * math.log2(hz / 440) if hz is not None else None
    assert compact['status'] == full['status']
    assert compact['fundamental_hz'] == hz
    assert compact['midi_A440'] == midi
    assert compact['supported_primitive_family_candidates_hz'] == full['supported_primitive_family_candidates_hz']
    assert compact['yin_candidate_count'] == len(full['yin_observation']['candidates'])
    assert compact['rms'] == full['yin_observation']['rms']
    assert full['policy'] == families.POLICY


def source_entry(row):
    source = row['independently_measured_source']
    return {
        'plateau_index': row['plateau_index'],
        'source_time_frames': row['source_time_frames'],
        'status': source['status'],
        'midi_A440': source['midi_A440'],
        'supported_primitive_family_candidates_hz': source['supported_primitive_family_candidates_hz'],
        'nearest_note_options': source['nearest_note_options'],
        'yin_candidate_count': source['yin_candidate_count'],
        'rms': source['rms'],
    }


def transition_bracket(rows, indices, view, processor, coordinate):
    values = []
    for index in indices:
        row = rows[index]
        observed = row['views'][view][processor]
        options = observed['nearest_note_options']
        note = options[0] if observed['status'] == 'supported_present_fundamental' and len(options) == 1 else None
        x = (row['source_midi_A440'] if coordinate == 'known_fixture_MIDI'
             else row['independently_measured_source']['midi_A440'])
        values.append((x, note, index))
    values.sort()
    labels = [v[1] for v in values]
    if any(v is None for v in labels) or sorted(labels) != labels or set(labels) != {57, 58}:
        return {'status': 'unresolved_or_not_single_monotone_transition', 'labels_by_increasing_input': labels}
    low = max(v for v in values if v[1] == 57)
    high = min(v for v in values if v[1] == 58)
    return {
        'status': 'conditional_closed_conservative_interval',
        'source_MIDI_interval': [low[0], high[0]],
        'width_cents': 100 * (high[0] - low[0]),
        'relative_to_nominal_57_5_cents': [100 * (low[0] - 57.5), 100 * (high[0] - 57.5)],
        'bounding_plateau_indices': [low[2], high[2]],
        'labels_by_increasing_input': labels,
        'endpoint_inclusion': 'unspecified; closed interval is conservative',
    }


def reduce_pairs(rows):
    result = []
    for i in range(6):
        j = 11 - i
        up, down = rows[i], rows[j]
        assert up['source_midi_A440'] == down['source_midi_A440']
        role = ('initial_startup_vs_descent_endpoint' if i == 0 else
                'ascending_vs_same_pitch_turnaround_repeat' if i == 5 else
                'opposing_predecessor_directions_interior')
        entry = {
            'known_source_midi_A440': up['source_midi_A440'],
            'role': role,
            'ascending_source': source_entry(up),
            'descending_source': source_entry(down),
            'independent_source_descending_minus_ascending_cents': 100 * (
                down['independently_measured_source']['midi_A440'] - up['independently_measured_source']['midi_A440']),
            'views': {},
        }
        for view in VIEWS:
            entry['views'][view] = {}
            for processor in PROCESSORS:
                a, b = (row['views'][view][processor] for row in (up, down))
                delta = 100 * (b['midi_A440'] - a['midi_A440']) if a['midi_A440'] is not None and b['midi_A440'] is not None else None
                entry['views'][view][processor] = {
                    'statuses': [a['status'], b['status']],
                    'ascending_descending_MIDI': [a['midi_A440'], b['midi_A440']],
                    'ascending_descending_nearest_note_options': [a['nearest_note_options'], b['nearest_note_options']],
                    'same_observed_note_class': (a['nearest_note_options'] == b['nearest_note_options']
                        if a['status'] == b['status'] == 'supported_present_fundamental' else None),
                    'descending_minus_ascending_cents': delta,
                    'supported_primitive_family_candidates_hz': [a['supported_primitive_family_candidates_hz'], b['supported_primitive_family_candidates_hz']],
                    'ascending_descending_rms': [a['rms'], b['rms']],
                    'ascending_descending_observed_frames': [a['observed_frames'], b['observed_frames']],
                }
        result.append(entry)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=EVIDENCE / 'agent046-quantize-history.json')
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    report = checked_json(RUN / 'report.json', EXPECTED['report'])
    assert report['status'] == 'complete_measured_baseline'
    assert report['completed_audio_outputs'] == 26 and report['unavailable_states'] == 0
    assert report['execution_backend'] == 'normal_licensed_interfaces'
    assert report['source_runtime_inputs_unchanged']
    plan = checked_json(RUN / 'plan.json', EXPECTED['plan'])
    assert report['plan_sha256'] == EXPECTED['plan']
    records = list(report['inputs'].values())
    for kind in ('captures', 'calibrations'):
        for bank in report[kind].values():
            for capture in bank.values():
                assert capture['status'] == 'captured' and capture['audio_retained']
                keys = ['output', 'manifest', 'host_manifest', 'config']
                if kind == 'captures':
                    assert capture['independent_second_read_and_feature_recomputation']
                    keys.append('measurement')
                records.extend(capture[key] for key in keys)
    for record in records:
        core.checked_file(record)
    assert len(records) == 132
    dependencies = [plan['protocol'], plan['preparation_source'], plan['build'], plan['runtime'],
                    *plan['source_records'], *plan['analysis_source_records'], *plan['build_records']]
    for record in dependencies:
        core.checked_file(record)
    scalars = checked_json(EVIDENCE / 'agent045-quantize-boundary-scalars.json', EXPECTED['scalars'])
    observations = checked_json(EVIDENCE / 'agent045-quantize-boundary-observations.json', EXPECTED['observations'])
    diagnostics = checked_json(RUN / 'agent045-full-boundary-diagnostics.json', EXPECTED['diagnostics'])
    method = checked_json(EVIDENCE / 'agent046-quantize-history-method.json', EXPECTED['method'])
    root_verification = core.read(EVIDENCE / 'agent045-root-verification.json')
    assert root_verification['report_sha256'] == EXPECTED['report']
    assert root_verification['original_indexed_artifacts_verified'] == 147
    assert diagnostics['capture_report_sha256'] == observations['capture_report_sha256'] == EXPECTED['report']
    assert observations['family_policy'] == families.POLICY
    rows = observations['static_rows']
    assert len(rows) == len(diagnostics['source']) == len(diagnostics['rows']) == 12
    assert [r['source_midi_A440'] for r in rows] == plan['policy']['quantize_boundary_measurement_policy']['QBOUND']['midi_A440']
    all_families, missing = [], []
    for i, row in enumerate(rows):
        assert row['plateau_index'] == diagnostics['rows'][i]['plateau_index'] == i
        compact_family_agrees(diagnostics['source'][i], row['independently_measured_source'])
        all_families.append(diagnostics['source'][i])
        if row['independently_measured_source']['status'] != 'supported_present_fundamental':
            missing.append({'plateau_index': i, 'processor': 'source', 'status': row['independently_measured_source']['status']})
        for view in VIEWS:
            s = scalars['rows'][view][i]
            expected_row = [row['source_midi_A440'], row['independently_measured_source']['midi_A440'],
                row['views'][view]['native']['midi_A440'], row['views'][view]['reference']['midi_A440'],
                row['views'][view]['native']['nominal_expected_error_cents'],
                row['views'][view]['reference']['nominal_expected_error_cents'],
                row['views'][view]['candidate_minus_reference_cents']]
            assert s == expected_row
            for processor in PROCESSORS:
                full = diagnostics['rows'][i]['views'][view][processor]
                observed = row['views'][view][processor]
                compact_family_agrees(full, observed)
                assert full['observed_frames'] == observed['observed_frames']
                all_families.append(full)
                if observed['status'] != 'supported_present_fundamental':
                    missing.append({'plateau_index': i, 'view': view, 'processor': processor, 'status': observed['status']})
    pairs = reduce_pairs(rows)
    thresholds, pair_summary = {}, {}
    for view in VIEWS:
        thresholds[view], pair_summary[view] = {}, {}
        for processor in PROCESSORS:
            thresholds[view][processor] = {}
            for coordinate in ('known_fixture_MIDI', 'independent_source_estimator_MIDI'):
                up = transition_bracket(rows, range(6), view, processor, coordinate)
                down = transition_bracket(rows, range(6, 12), view, processor, coordinate)
                entry = {'ascending': up, 'descending': down}
                if all('source_MIDI_interval' in v for v in (up, down)):
                    lu, uu = up['source_MIDI_interval']
                    ld, ud = down['source_MIDI_interval']
                    signed = [100 * (lu - ud), 100 * (uu - ld)]
                    entry['conditional_signed_hysteresis_interval_cents'] = signed
                    entry['conditional_conventional_nonnegative_hysteresis_interval_cents'] = [max(0, signed[0]), signed[1]] if signed[1] >= 0 else None
                    entry['zero_hysteresis_compatible'] = signed[0] <= 0 <= signed[1]
                thresholds[view][processor][coordinate] = entry
            selected = [p['views'][view][processor] for p in pairs]
            pair_summary[view][processor] = {
                'same_observed_note_class_pairs': sum(v['same_observed_note_class'] is True for v in selected),
                'opposing_predecessor_interior_pairs_same_class': sum(
                    p['role'] == 'opposing_predecessor_directions_interior' and p['views'][view][processor]['same_observed_note_class'] is True for p in pairs),
                'maximum_absolute_pair_output_delta_cents': max(abs(v['descending_minus_ascending_cents']) for v in selected if v['descending_minus_ascending_cents'] is not None),
                'note_classes_in_capture_order': [r['views'][view][processor]['nearest_note_options'] for r in rows],
            }
    native_source_record = next(v for v in plan['build_records'] if v['path'].endswith('/src/VoiceEngine.h'))
    native_source = core.checked_file(native_source_record).read_text()
    for witness in ('std::round(note)', 'std::array<float,512> ring_', 'if(++clock_>=256)', 'constexpr int N=2048,H=256', 's.phase[k]=first_?'):
        assert witness in native_source
    result = {
        'schema': 'voxshift-p100-quantize-history-observations-v1',
        'status': 'bounded_actual_retained_family_reduction_complete',
        'analysis_source_sha256': sha256(__file__),
        'method_sha256': EXPECTED['method'],
        'method': method,
        'evidence_binding': {**{k + '_sha256': v for k, v in EXPECTED.items() if k != 'method'},
            'protocol_sha256': plan['protocol']['sha256'],
            'native_binary_sha256': plan['native_binary']['sha256'],
            'native_captured_VoiceEngine_h_sha256': native_source_record['sha256'],
            'root147_artifact_attestation_sha256': sha256(EVIDENCE / 'agent045-root-verification.json')},
        'verification': {'all_referenced_capture_input_records_hash_checked': len(records),
            'source_build_runtime_dependency_records_hash_checked': len(dependencies),
            'root_original_archive_artifact_count': 147,
            'retained_output_count': 26, 'new_audio_reads': 0, 'new_estimators': 0,
            'plugin_loads': 0, 'new_renders': 0, 'target_adjudication_changes': 0,
            'scalar_observation_full_family_consistency_checks': 'all60 family results and24 scalar rows exact'},
        'family_retention': {'source_family_count': 12, 'output_family_count': 48,
            'status_counts': dict(Counter(v['status'] for v in all_families)),
            'missing_or_ambiguous': missing,
            'all_full_YIN_candidates_and_primitive_alternatives_retained': True,
            'source_alternatives': [source_entry(row) for row in rows],
            'unchanged_policy': families.POLICY,
            'detailed_grids_reference': 'retained Agent045 full family diagnostics, bound by diagnostics_sha256'},
        'timing_and_levels': {'sample_rate': 48000, 'plateau_duration_ms': 500,
            'source_late_window_relative_to_plateau_ms': [300, 500],
            'window_duration_ms': 200,
            'raw_effective_source_age_window_ms': {p: [300 - 1000 * observations['calibration'][p]['neutral_delay_samples_per_channel'][0] / 48000,
                500 - 1000 * observations['calibration'][p]['neutral_delay_samples_per_channel'][0] / 48000] for p in PROCESSORS},
            'neutral_delay_samples': {p: observations['calibration'][p]['neutral_delay_samples_per_channel'] for p in PROCESSORS},
            'reported_latency_samples': {p: observations['calibration'][p]['reported_latency_samples'] for p in PROCESSORS},
            'raw_levels_DC_peaks_startup_tail_masks': 'Original complete outputs and measurement records remain retained; digest-bound capture report and Agent045 observations preserve all levels/timing. Pair RMS and exact windows are also included here.',
            'gain_delay_polarity_frequency_fits': 0},
        'paired_same_physical_notes': pairs,
        'paired_summary': pair_summary,
        'conditional_effective_steady_transition_bounds': thresholds,
        'native_source_audit': {
            'quantize_expression': 'shift += std::round(tracked_MIDI) - tracked_MIDI, in Mode1 while voiced; Pitch offset is applied separately',
            'explicit_note_hysteresis': 'No separate selected-note latch or ascending/descending threshold in the audited Quantize expression.',
            'history_mechanisms': ['Three recursive input lowpass states feed a512-sample decimated tracker ring.',
                'At48kHz the decimation is4; tracker analysis is every256 decimated samples, about21.333ms, with42.667ms ring span.',
                '2048-sample STFT frames,256-sample hops, previous-frame phase/frequency and overlap-add state retain synthesis history.'],
            'limit': 'Hard rounding has no explicit note hysteresis; tracker, recursive filters and frame/synthesis history still permit effective history dependence. No private reference implementation was inspected.'},
        'interpretation': [
            'All six physical-pitch pairs have the same observed note class in both views for both processors; the four interior pairs approach from opposing directions. The endpoint pair roles are explicitly limited.',
            'Native nominal effective transition brackets are57.49..57.51 in both directions; reference brackets are57.45..57.49 in both directions. These are conditional sampled-response intervals, not internal quantizer thresholds.',
            'The reference bracket is shifted below the nominal57.5 boundary in both directions. Its same MIDI58-class response at both57.49 plateaus does not demonstrate a history split; effective detector/threshold bias remains distinct from hysteresis.',
            'The one-cent nominal boundary margins at57.49/57.51 and unknown internal tracker decisions prevent a quantization-law defect conclusion from nominal-side disagreement. No family or target adjudication changes are made.',
            'Zero signed hysteresis is compatible; same-class pairs cannot establish its exact absence. Under a conventional nonnegative two-threshold model, the nominal-grid bounds are0..2cents native and0..4cents reference for this schedule only.',
            'Only aggregate late200ms observations within500ms plateaus are measured. No transition timestamp, every-sample stability, asymptotic response, history below the source grid, dynamic-contour, listening or sonic-equivalence claim follows.'
        ],
    }
    write_json(args.output, result)
    print(json.dumps({'output': args.output.name, 'sha256': sha256(args.output), 'bytes': args.output.stat().st_size,
        'paired_summary': pair_summary, 'nominal_transition_bounds': {p: thresholds['fixed_neutral_time'][p]['known_fixture_MIDI'] for p in PROCESSORS},
        'missing_or_ambiguous': missing}, indent=2))


if __name__ == '__main__':
    main()
