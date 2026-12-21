#!/usr/bin/env python3
"""Summarize P100's frozen full-matrix development runs without rendering.

Use the recorded interpreter from the repository root. Arguments are an exact
baseline report, one completed candidate report, and a new public JSON path.
All candidate result and persistent acquisition records are hash checked.
Only anonymous case/control descriptors and aggregate digests are exported;
source recordings, source paths and individual input/PCM hashes stay local.
Successful broad-development audio was already independently read twice by
the acquisition driver and disposed. This script cannot reread that audio.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100 import checked_file
from dsp_lab.provenance import sha256, write_json


def read_record(record):
    return json.loads(checked_file(record).read_text())


def distribution(values):
    values = sorted(values)
    return {'count': len(values), 'minimum': min(values) if values else None,
            'median': statistics.median(values) if values else None,
            'maximum': max(values) if values else None}


def summarize(baseline_path, candidate_path, protocol_path):
    baseline = json.loads(baseline_path.read_text())
    candidate = json.loads(candidate_path.read_text())
    if (baseline['status'] != 'complete_measured_baseline'
            or candidate['status'] != 'complete_measured_candidate'
            or candidate['baseline_report_sha256'] != sha256(baseline_path)
            or candidate['plan_sha256'] != baseline['plan_sha256']
            or candidate['selected_native_ids'] != sorted(baseline['captures']['native'].keys() - {'SILENCE'})
            or candidate['completed_audio_outputs'] != 178
            or candidate['unavailable_states'] != 0):
        raise ValueError('Require complete same-plan full-matrix native development results')
    if not (candidate['all_successful_sonic_outputs_independently_read_and_recomputed']
            and candidate['broad_success_audio_disposed']):
        raise ValueError('Broad acquisition verification/cleanup incomplete')
    results = {}
    equal = []
    changed = []
    checked_records = 0
    for item in candidate['rows']:
        result = read_record(item['result'])
        for record in result['capture']['persistent_metadata'].values():
            checked_file(record)
            checked_records += 1
        results[result['id']] = result
        old = baseline['captures']['native'][result['id']]
        destination = equal if result['capture']['output']['sha256'] == old['output']['sha256'] else changed
        destination.append(result['id'])
    for calibration in candidate['calibrations'].values():
        for key, record in calibration.items():
            if key.endswith('_persistent_copy'):
                checked_file(record)
                checked_records += 1
    rows = []
    aggregates = defaultdict(lambda: defaultdict(list))
    if sha256(protocol_path) != '95d86518bbdca850c1052a7377c7659c2483f7195097e2278c45fb65654fc956':
        raise ValueError('Require the original adopted P100 protocol')
    budgets = json.loads(protocol_path.read_text())['proposed_screening_budgets']
    for tag in baseline['rows']:
        result = results[tag['native_id']]
        matches = [r for r in result['reference_comparisons'] if r['reference_id'] == tag['reference_id']]
        analytic_only = tag['output_trim_analytic_only']
        if not analytic_only and (len(matches) != 1 or matches[0]['status'] != 'measured'):
            raise ValueError('Missing or duplicate logical-case reference comparison')
        comparison = matches[0]['features']['fixed_neutral_time'] if not analytic_only else {'windows': []}
        old = tag['feature_comparison']['fixed_neutral_time'] if not analytic_only else {'windows': []}
        windows = []
        for window, previous in zip(comparison['windows'], old['windows'], strict=True):
            levels = window['rms_level_delta_db_per_channel']
            item = {'index': window['index'],
                    'absolute_band_rms_error_db': window['absolute_band_rms_error_db'],
                    'shape_only_rms_error_db': window['shape_only_rms_error_db'],
                    'rms_level_delta_db_per_channel': levels,
                    'absolute_band_error_change_db': window['absolute_band_rms_error_db'] - previous['absolute_band_rms_error_db'],
                    'shape_error_change_db': window['shape_only_rms_error_db'] - previous['shape_only_rms_error_db'],
                    'absolute_level_error_change_db_per_channel': [abs(a)-abs(b) for a, b in zip(levels, previous['rms_level_delta_db_per_channel'], strict=True)]}
            windows.append(item)
            if tag['reference_ranking_weight']:
                group = aggregates[tag['family']]
                for key in ('absolute_band_rms_error_db', 'shape_only_rms_error_db', 'absolute_band_error_change_db', 'shape_error_change_db'):
                    group[key].append(item[key])
                group['absolute_rms_level_delta_db'].extend(abs(v) for v in levels)
                group['absolute_level_error_change_db'].extend(item['absolute_level_error_change_db_per_channel'])
        full = result['measurements']['raw']['full']
        rows.append({'id': tag['id'], 'native_id': tag['native_id'], 'family': tag['family'],
                     'profile': tag['profile'], 'controls': tag['controls'],
                     'reference_ranking_weight': tag['reference_ranking_weight'],
                     'reference_status': 'analytic_output_only' if analytic_only else 'measured',
                     'fixed_neutral_time_windows': windows,
                     'peak_per_channel': full['peak_per_channel'],
                     'at_or_above_unit_full_scale_samples': full['at_or_above_unit_full_scale_samples']})
    family_summary = {family: {key: distribution(values) for key, values in metrics.items()}
                      for family, metrics in aggregates.items()}
    return {'schema': 'voxshift-p100-full-matrix-public-descriptors-v1',
            'status': candidate['status'], 'baseline_report_sha256': sha256(baseline_path),
            'candidate_report_sha256': sha256(candidate_path), 'script_sha256': sha256(__file__),
            'native_binary_sha256': candidate['native_binary']['sha256'],
            'sample_rate': 48000, 'block_size': 128, 'completed_audio_outputs': 178,
            'unique_sonic_outputs': 173, 'calibration_and_silence_outputs': 5,
            'logical_sonic_rows': len(rows), 'unavailable_states': 0,
            'baseline_matching_sonic_and_silence_WAV_hashes': len(equal),
            'changed_sonic_and_silence_WAV_hashes': len(changed), 'changed_ids': changed,
            'persistent_case_records_verified': checked_records,
            'broad_success_audio_disposed': True,
            'all_sonic_outputs_independently_read_and_recomputed_at_acquisition': True,
            'family_descriptive_distributions': family_summary, 'rows': rows,
            'screening_budgets': budgets,
            'scope': 'Development descriptors from every original logical row, no exclusions. Same fixed neutral timing, original bands/windows and union masks; no new alignment, gain or polarity fit. Shape-only errors already profile a common level separately. Changes are against original native baseline, with negative errors indicating improvement. Family distributions pool declared windows/channels descriptively, without a whole-plugin ranking or inferred perceptual acceptance. Output has no reference counterpart and zero comparison weight. Pitch requires separate independent-family adjudication; first-YIN values are deliberately omitted here. No heldout, listening, hardware or sonic identity claim. Disposed audio cannot be independently reread by this summarizer.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--protocol', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    result = summarize(args.baseline, args.candidate, args.protocol)
    write_json(args.output, result)
    print(json.dumps({'output': str(args.output), 'sha256': sha256(args.output),
                      'completed_audio_outputs': result['completed_audio_outputs']}))


if __name__ == '__main__':
    main()
