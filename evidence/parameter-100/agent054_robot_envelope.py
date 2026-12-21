#!/usr/bin/env python3
"""Bounded Formant=0 Robot E-envelope audit on observed, adjudicated grids."""
import argparse
import ast
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import sys

import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import harmonic_levels, rms
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / 'evidence/parameter-100'
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100_features import shape_fit
from agent017_formant_envelope import shape_summary

CAPTURE = Path('/private/tmp/voxshift-p100-runs/agent051-robot-001')
PIN = '63643e8aa908042e96864ad5cbc1815e4a34211c'
BINDINGS = {
    'report': (CAPTURE / 'report.json', 'b42752b49b0ec2ffcd3a4b8f5d801d5cae309c75c365fa3153cc7c07d331b659'),
    'plan': (Path('/private/tmp/voxshift-p100-agent051/execution-plan.json'), 'f2e18f5d33e155daf80f2d4e7a5b8d7ba9e8664f4178bb2f61344bb9b832579e'),
    'observations': (EVIDENCE / 'agent051-robot-steady-observations.json', '7e72451cb1b47ac956bf97ab2db7644d3e9e36e55975fef5db96dcaf8850fde9'),
    'families': (CAPTURE / 'agent051-full-steady-families.json', '6e16694c318e2c8ada6394cc3224997b97fdb39688261744bda285c63954713d'),
    'pitch_law': (EVIDENCE / 'agent052-robot-pitch-law.json', '14354e2c9f62ca2b18b3b04db0319c53c81f40dee7caae99bcf5387fbbfe8589'),
    'calibration': (EVIDENCE / 'shape-calibration.json', '2300307c2dfd42be77477317456723c508c9520aa8a118f3adbfdb8d8b0434a4'),
    'equivalence': (EVIDENCE / 'agent004-calibration-source-equivalence.json', '525d5a3def7bd6553167be4371a09749a363693e2777277c8456e0efbb4a4431'),
    'protocol': (EVIDENCE / 'protocol-v2.json', '95d86518bbdca850c1052a7377c7659c2483f7195097e2278c45fb65654fc956'),
}
SOURCES = (65, 110, 220, 440, 880)
PITCHES = (-12, 0, 12)
VIEWS = ('raw', 'fixed_neutral_time')


def aggregate(items):
    return hashlib.sha256('\n'.join(sorted(items)).encode()).hexdigest()


def extent(values):
    return [min(values), max(values)] if values else None


def levels(audio):
    return {'frames': len(audio),
            'rms_per_channel': [rms(audio[:, c], dtype=np.float64) for c in (0, 1)],
            'dc_per_channel': np.mean(audio.astype(float), axis=0).tolist(),
            'peak_per_channel': np.max(np.abs(audio), axis=0).astype(float).tolist(),
            'at_or_above_unit_full_scale_samples': np.sum(np.abs(audio) >= 1, axis=0).astype(int).tolist()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--markdown', type=Path, required=True)
    parser.add_argument('--curves', type=Path, required=True)
    args = parser.parse_args()
    if any(p.exists() for p in (args.output, args.markdown, args.curves)):
        raise FileExistsError('All retained outputs require new names')
    bound = {}
    for name, (path, digest) in BINDINGS.items():
        if sha256(path) != digest:
            raise ValueError('Bound input digest mismatch: ' + name)
        bound[name] = json.loads(path.read_text())
    report, plan = bound['report'], bound['plan']
    policy, observations = plan['policy'], bound['observations']
    proof, calibration = bound['equivalence'], bound['calibration']
    if not (report['status'] == 'complete_measured_baseline' and report['completed_audio_outputs'] == 70
            and report['unavailable_states'] == 0 and report['plan_sha256'] == BINDINGS['plan'][1]
            and report['execution_backend'] == 'normal_licensed_interfaces'
            and observations['capture_report_sha256'] == BINDINGS['report'][1]
            and observations['private_full_diagnostics_sha256'] == BINDINGS['families'][1]
            and bound['families']['capture_report_sha256'] == BINDINGS['report'][1]):
        raise ValueError('Exact actual Robot study required')
    direct = json.loads(importlib.metadata.distribution('freqheads-dsp-lab').read_text('direct_url.json'))
    if direct['vcs_info']['commit_id'] != PIN or direct.get('dir_info', {}).get('editable', False):
        raise ValueError('Required noneditable DSP Lab pin differs')
    feature_path = ROOT / 'comparison/parameter100_features.py'
    if sha256(feature_path) != proof['current_feature_file_sha256']:
        raise ValueError('Frozen feature source differs from calibration equivalence')
    source = feature_path.read_text()
    node = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == 'shape_fit')
    function = '\n'.join(source.splitlines()[node.lineno - 1:node.end_lineno]) + '\n'
    if (hashlib.sha256(function.encode()).hexdigest() != proof['shape_fit_function_sha256']
            or calibration['descriptor_source_sha256'] != proof['calibrated_source_sha256']
            or calibration['policy_sha256'] != BINDINGS['protocol'][1]):
        raise ValueError('Unchanged calibrated E fit required')
    for key in ('shape_fixture_fit', 'bands'):
        if policy['analysis'][key] != bound['protocol']['analysis'][key]:
            raise ValueError('Calibrated shape policy differs')

    observed = {(r['profile'], int(r['pitch'])): r for r in observations['rows']}
    families = {(r['profile'], int(r['pitch'])): r for r in bound['families']['rows']}
    if set(observed) != {('RH' + str(f), p) for f in SOURCES for p in PITCHES}:
        raise ValueError('Exact 15 steady-pair scope required')
    family_checks = 0
    for key, row in observed.items():
        for processor in ('native', 'reference'):
            for view in VIEWS:
                a = row['processors'][processor]['views'][view]
                b = families[key]['processors'][processor][view]
                for short, long in (('status', 'status'), ('fundamental_hz', 'adjudicated_fundamental_hz'),
                                    ('supported_primitive_family_candidates_hz', 'supported_primitive_family_candidates_hz')):
                    if a[short] != b[long]:
                        raise ValueError('Compact and full adjudication differ')
                family_checks += 1

    verified = {}

    def check(rec):
        path = Path(rec['path'])
        if path not in verified:
            if sha256(path) != rec['sha256']:
                raise ValueError('Capture/input/source digest mismatch')
            verified[path] = rec['sha256']
        elif verified[path] != rec['sha256']:
            raise ValueError('Conflicting retained digest')
        return path

    # Synthetic inputs only. No natural input descriptors, manifests or audio are opened.
    for f in SOURCES:
        check(report['inputs']['RH' + str(f)])
    for rec in [plan['protocol'], plan['preparation_source'], *plan['source_records'],
                *plan['analysis_source_records'], plan['build'], plan['runtime'], *plan['build_records']]:
        check(rec)
    rows = [r for r in report['rows'] if r['profile'] in {'RH' + str(f) for f in SOURCES}]
    if len(rows) != 15:
        raise ValueError('Exact steady report roster required')
    delays = {}
    for processor in ('native', 'reference'):
        neutral = report['calibrations'][processor]['neutral']
        for name in ('output', 'manifest', 'host_manifest', 'config', 'measurement'):
            if name in neutral:
                check(neutral[name])
        ds = neutral['impulse_peak_delay_samples_per_channel']
        if ds[0] != ds[1]:
            raise ValueError('Stereo neutral delays differ')
        delays[processor] = int(ds[0])
        for row in rows:
            cap = report['captures'][processor][row[processor + '_id']]
            if (cap['status'] != 'captured' or not cap['audio_retained'] or cap['controls'] != row['controls']
                    or row['controls']['Formant'] != 0 or row['controls']['Mode'] != 2):
                raise ValueError('All full retained Mode2 Formant0 captures required')
            for name in ('output', 'manifest', 'host_manifest', 'config', 'measurement'):
                check(cap[name])
            manifest = json.loads(Path(cap['manifest']['path']).read_text())
            host = json.loads(Path(cap['host_manifest']['path']).read_text())
            if (manifest['input_sha256'] != report['inputs'][row['profile']]['sha256']
                    or manifest['output_sha256'] != cap['output']['sha256']):
                raise ValueError('Captured input/output binding differs')
            if processor == 'native':
                physical = {k: host['readback'][k]['units'] for k in ('Pitch', 'Formant', 'Mode')}
                expected = {'Pitch': row['controls']['Pitch'], 'Formant': 0, 'Mode': 2}
            else:
                physical = {k: host['readback'][k] for k in ('pitch_semitones', 'formant_semitones', 'shiftmode')}
                expected = {'pitch_semitones': row['controls']['Pitch'], 'formant_semitones': 0, 'shiftmode': 'Robot'}
            if physical != expected:
                raise ValueError('Physical Pitch/Formant/Robot readback differs')

    # Hash checks precede every PCM read. Read each retained synthetic input once.
    input_summaries = []
    for f in SOURCES:
        name = 'RH' + str(f)
        audio = read_float32_stereo(report['inputs'][name]['path'], policy['sample_rate'])
        if hashlib.sha256(audio.astype('<f4').tobytes()).hexdigest() != plan['inputs'][name]['pcm_sha256']:
            raise ValueError('Synthetic source PCM identity differs')
        input_summaries.append({'source_hz': f, 'full': levels(audio), 'body': levels(audio[12000:108000])})

    compact_rows, full_rows = [], []
    floor = policy['analysis']['bands']['shape_floor_dbfs']
    shape_count = 0
    for row in rows:
        key = (row['profile'], int(row['controls']['Pitch']))
        record = {'source_hz': observed[key]['source_hz'], 'pitch_st': key[1], 'processors': {}}
        detail = {'source_hz': record['source_hz'], 'pitch_st': key[1], 'processors': {}}
        for processor in ('native', 'reference'):
            cap = report['captures'][processor][row[processor + '_id']]
            audio = read_float32_stereo(cap['output']['path'], policy['sample_rate'])
            if audio.shape != (156000, 2):
                raise ValueError('Full retained stereo body required')
            measurement = json.loads(Path(cap['measurement']['path']).read_text())
            full = levels(audio)
            for field, value in full.items():
                if value != measurement['raw']['full'][field]:
                    raise ValueError('Raw absolute descriptor recomputation differs: ' + field)
            full = measurement['raw']['full']
            views, detail_views = {}, {}
            for view in VIEWS:
                delay = delays[processor] if view == 'fixed_neutral_time' else 0
                start, stop = [v + delay for v in policy['analysis']['H_source_time_frames']]
                win = measurement[view]['windows'][0]
                steady = levels(audio[start:stop])
                if win['observed_frames'] != [start, stop] or steady['rms_per_channel'] != win['rms_per_channel']:
                    raise ValueError('Existing steady window/RMS differs')
                family = observed[key]['processors'][processor]['views'][view]
                item = {'family_status': family['status'], 'observed_fundamental_hz': family['fundamental_hz'],
                        'supported_alternatives_hz': family['supported_primitive_family_candidates_hz'],
                        'steady_frames': [start, stop], 'steady_levels': steady,
                        'body_frames': [12000 + delay, 108000 + delay],
                        'body_levels': levels(audio[12000 + delay:108000 + delay]), 'shape': None}
                detailed_view = dict(item)
                f0 = family['fundamental_hz']
                if f0 is not None:
                    if family['status'] != 'supported_present_fundamental':
                        raise ValueError('No non-supported family may select an envelope grid')
                    raw = harmonic_levels(audio, f0, policy['sample_rate'], start_frame=start, stop_frame=stop,
                                          max_harmonics=min(256, int(8000 // f0)), channel=0)
                    frequencies = (np.arange(1, len(raw) + 1) * f0).tolist()
                    fitted = shape_fit(frequencies, raw, policy)
                    # Expected zero is introduced only after the observed-grid fit is complete.
                    summary = shape_summary(fitted, 0, floor)
                    summary['postfit_shift_minus_expected_zero_st'] = summary.pop('shift_minus_intended_st')
                    summary['selected_cells_at_projection_floor'] = sum(v <= -239.999 for v in fitted['raw_levels_dbfs'])
                    summary['selected_cells_below_family_absolute_floor'] = sum(v < -80 for v in fitted['raw_levels_dbfs'])
                    summary['selected_cells_more_than_40db_below_peak'] = sum(v < max(fitted['raw_levels_dbfs']) - 40 for v in fitted['raw_levels_dbfs'])
                    item['shape'] = summary
                    detailed_view.update(harmonic_frequencies_hz=frequencies, raw_harmonic_levels_dbfs=raw,
                                         shape_fit=fitted, shape=summary)
                    shape_count += 1
                else:
                    item['shape_coverage'] = 'unresolved observed family; no envelope grid, fit, or target substitution'
                    detailed_view['shape_coverage'] = item['shape_coverage']
                views[view], detail_views[view] = item, detailed_view
            record['processors'][processor] = {'full': full, 'views': views}
            detail['processors'][processor] = {'full': full, 'views': detail_views}
        compact_rows.append(record)
        full_rows.append(detail)

    summaries = []
    for processor in ('native', 'reference'):
        for view in VIEWS:
            cells = [r['processors'][processor]['views'][view] for r in compact_rows]
            fits = [r['shape'] for r in cells if r['shape'] is not None]
            summaries.append({'processor': processor, 'view': view, 'resolved_of15': len(fits),
                              'shift_st_range': extent([r['shift_st'] for r in fits]),
                              'fit_rms_db_range': extent([r['fit_rms_db'] for r in fits]),
                              'near_minimum_width_st_range': extent([r['near_minimum_width_st'] for r in fits]),
                              'common_offset_db_range': extent([r['profiled_common_level_offset_db'] for r in fits]),
                              'shape_floor_cells': sum(r['raw_harmonic_cells_below_shape_floor'] for r in fits),
                              'search_boundary_minima': sum(r['best_at_search_boundary'] for r in fits),
                              'disconnected_near_minimum_sets': sum(len(r['near_minimum_intervals_st']) != 1 for r in fits)})
    group_ranges = []
    for processor in ('native', 'reference'):
        for dimension, values in (('source_hz', SOURCES), ('pitch_st', PITCHES)):
            for value in values:
                group = [r for r in compact_rows if r[dimension] == value]
                fitted = [r['processors'][processor]['views']['fixed_neutral_time']['shape'] for r in group]
                fits = [r for r in fitted if r is not None]
                group_ranges.append({'processor': processor, dimension: value, 'resolved': len(fits), 'total': len(group),
                                     'shift_st_range': extent([r['shift_st'] for r in fits]),
                                     'fit_rms_db_range': extent([r['fit_rms_db'] for r in fits])})
    raw_fixed = [abs(r['processors'][p]['views']['raw']['shape']['shift_st'] -
                     r['processors'][p]['views']['fixed_neutral_time']['shape']['shift_st'])
                 for r in compact_rows for p in ('native', 'reference')
                 if all(r['processors'][p]['views'][v]['shape'] is not None for v in VIEWS)]
    local = {'schema': 'voxshift-p100-agent054-full-curves-v1', 'private': True,
             'capture_report_sha256': BINDINGS['report'][1], 'rows': full_rows}
    write_json(args.curves, local)
    result = {
        'schema': 'voxshift-p100-agent054-robot-envelope-v1', 'status': 'complete_bounded_observed_grid_audit',
        'objective': 'Describe Formant0 Robot envelope on independently supported observed output grids; no fidelity pass threshold.',
        'provenance': {'bound_input_digests': {k: v[1] for k, v in BINDINGS.items()}, 'dsp_lab_pin': PIN,
                       'script_sha256': sha256(__file__), 'shape_fit_function_sha256': proof['shape_fit_function_sha256'],
                       'shape_summary_helper_sha256': sha256(EVIDENCE / 'agent017_formant_envelope.py'),
                       'checked_file_count': len(verified), 'checked_digest_multiset_sha256': aggregate(verified.values()),
                       'family_observation_equalities_checked': family_checks,
                       'local_full_curves': {'path': str(args.curves), 'sha256': sha256(args.curves), 'bytes': args.curves.stat().st_size},
                       'candidate_binary_sha256': plan['native_binary']['sha256']},
        'policy': {'sample_rate': policy['sample_rate'], 'block_size': policy['block_size'],
                   'reference': 'Little AlterBoy 5.5.4.18982, normal licensed interface',
                   'controls': 'Mode2 Robot; Formant0; Pitch -12/0/+12; Link0 Drive0 Mix100 Output0 Bypass0',
                   'steady_source_frames': policy['analysis']['H_source_time_frames'], 'body_source_frames': [12000, 108000],
                   'neutral_delay_frames': delays, 'timing': 'raw plus one neutral delay per processor; no per-case alignment',
                   'shape_band_hz': policy['analysis']['shape_fixture_fit']['frequency_band_hz'],
                   'shift_grid_st': policy['analysis']['shape_fixture_fit']['shift_grid_st'], 'shape_floor_dbfs': floor,
                   'near_minimum_delta_db2': .25, 'projection': 'DSP Lab Hann harmonic_levels, channel0, observed f0, max256 through8000Hz',
                   'offset': 'One profiled common dB offset is a diagnostic; raw audio/levels are unchanged',
                   'target_use': 'Expected shift0 is a postfit witness only; target MIDI/frequency never selects or rescues a grid'},
        'summaries': summaries, 'fixed_view_group_ranges': group_ranges,
        'max_abs_raw_fixed_fitted_shift_delta_st': max(raw_fixed), 'inputs': input_summaries, 'rows': compact_rows,
        'performed': {'synthetic_input_wav_reads': 5, 'output_wav_reads': 30, 'harmonic_projections': shape_count,
                      'unchanged_shape_fits': shape_count, 'pitch_estimators': 0, 'host_loads': 0, 'renders': 0,
                      'natural_or_heldout_audio_reads': 0, 'core_runtime_source_changes': 0},
        'limits': ['Six unresolved processor states remain unresolved in both views; no alternative-family rescue fit.',
                   'Analytic calibration checks the E-model equation, common-offset mechanism and ideal grids, not the accuracy of Robot spectral fits.',
                   'Reference E-model residuals can be large. A narrow +0.25dB2 minimum is not an accuracy interval or physical-formant confidence.',
                   'Floor clamping, sparse harmonic sampling, weak cells, disconnected minima and model mismatch remain explicit.',
                   'Cross-Pitch/source ranges describe this15pair domain only; missing cells prevent a complete invariant envelope claim.',
                   'No formant defect, sonic identity, listening, natural-material or hardware conclusion follows from these fits alone.']}
    args.output.write_text(json.dumps(result, separators=(',', ':'), allow_nan=False) + '\n')
    fixed = {s['processor']: s for s in summaries if s['view'] == 'fixed_neutral_time'}
    lines = ['# Agent054 Robot Formant0 envelope audit', '',
             'The actual15steady-pair Robot study yields envelope diagnostics for10/15native and14/15reference states in each timing view. Six processor states remain unresolved; none receives an envelope grid or fit.', '',
             'DSP Lab projects harmonic levels only at Agent051/052’s adjudicated observed fundamentals. The unchanged calibrated `parameter100_features.shape_fit` searches the existing E-model with one diagnostic common dB offset. Expected shift0 is examined only after fitting. No pitch estimator, target-grid selection, rescue fitting, new hosting or rendering occurs.', '',
             '| Processor | Resolved/15 | Fitted shift range (st) | Model residual RMS range (dB) | Near-minimum width range (st) |',
             '|---|---:|---:|---:|---:|']
    for p in ('native', 'reference'):
        s = fixed[p]
        ranges = ['..'.join(f'{x:.3f}' for x in s[k]) for k in ('shift_st_range', 'fit_rms_db_range', 'near_minimum_width_st_range')]
        lines.append(f"| {p} | {s['resolved_of15']} | {' | '.join(ranges)} |")
    lines += ['', 'Fixed-neutral view below: each fit is shift st / residual dB / near-minimum width st. “Unresolved” preserves the independent family decision.', '',
              '| Source Hz | Pitch st | Native fit | Reference fit |', '|---:|---:|---|---|']
    for r in compact_rows:
        cells = []
        for p in ('native', 'reference'):
            s = r['processors'][p]['views']['fixed_neutral_time']['shape']
            cells.append('Unresolved' if s is None else f"{s['shift_st']:+.2f} / {s['fit_rms_db']:.2f} / {s['near_minimum_width_st']:.2f}")
        lines.append(f"| {r['source_hz']} | {r['pitch_st']:+d} | {' | '.join(cells)} |")
    lines += ['', 'These shifts describe how the E-model fits the retained harmonic magnitudes; they are not calibrated physical formant measurements. Reference model residuals are often poor, so a shifted or narrow minimum does not establish a Formant-control defect. The exact-model calibration does not turn model mismatch into accuracy confidence.', '',
              f"Raw-versus-fixed fitted-shift differences reach{max(raw_fixed):.2f}st. Both views remain in the JSON. Full output RMS/DC/peaks, full-body and steady RMS/DC/peaks, diagnostic offsets, floor counts, every raw harmonic level and complete loss curves are retained. No audio level, gain, delay or polarity is fitted or changed.", '',
              'Unresolved native cases are65Hz at all three Pitch values and110/220Hz at+12; unresolved reference is65Hz/+12. All alternatives stay bound to the original full family evidence. Natural material is outside this role.', '',
              f"Capture report SHA256:`{BINDINGS['report'][1]}`. All5synthetic input files and30output captures’ output/manifest/host/config/measurement files were checked before PCM access;60compact/full family observations agree. Frozen source/build/runtime and neutral calibration records were also checked. Aggregate checked-file digest:`{result['provenance']['checked_digest_multiset_sha256']}`.", '',
              f"Local full curves:`{args.curves}`; SHA256:`{sha256(args.curves)}`. Compact JSON:`{args.output.name}`. Reproduce with the pinned interpreter and `evidence/parameter-100/agent054_robot_envelope.py --output <fresh-json> --markdown <fresh-md> --curves <fresh-local-json>`. All outputs refuse overwrite. No listening, identity, natural-material, hardware or universal source-invariance verdict is made."]
    args.markdown.write_text('\n'.join(lines) + '\n')
    print(json.dumps({'status': result['status'], 'output': str(args.output), 'output_bytes': args.output.stat().st_size,
                      'markdown_bytes': args.markdown.stat().st_size, 'curves_bytes': args.curves.stat().st_size,
                      'summaries': summaries, 'performed': result['performed']}))


if __name__ == '__main__':
    main()
