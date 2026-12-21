#!/usr/bin/env python3
"""Retained actual Robot Pitch0 natural study; no plugin loads or new renders."""
import argparse
from collections import Counter
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256, write_json
import parameter100 as core
import parameter100_features as features
import parameter100_pitch_family as families

REPORT = Path('/private/tmp/voxshift-p100-runs/agent051-robot-001/report.json')
REPORT_SHA = 'b42752b49b0ec2ffcd3a4b8f5d801d5cae309c75c365fa3153cc7c07d331b659'
PLAN = Path('/private/tmp/voxshift-p100-agent051/execution-plan.json')
PLAN_SHA = 'f2e18f5d33e155daf80f2d4e7a5b8d7ba9e8664f4178bb2f61344bb9b832579e'
METHOD = ROOT / 'evidence/parameter-100/agent053-natural-method.json'
TARGET = 440 * 2 ** ((60 - 69) / 12)
IDS = ['D001', 'D002', 'D003', 'D004']
VIEWS = ['raw', 'fixed_neutral_time']
OFFSETS = {'source': 0, 'native': 2048, 'reference': 2419}


def checked(rec):
    return core.checked_file(rec)


def read_bound(path, digest):
    return core.read(checked({'path': str(path), 'sha256': digest}))


def distribution(values):
    values = sorted(values)
    if not values:
        return {'count': 0, 'minimum': None, 'median': None, 'maximum': None}
    return {'count': len(values), 'minimum': values[0],
            'median': statistics.median(values), 'maximum': values[-1]}


def cents(frequency, other=TARGET):
    return 1200 * math.log2(frequency / other)


def summarize(rows, source_rows=None, output=False):
    selected = [r for r in rows if r['f0'] is not None]
    supported = [f for r in rows for f in r['supported']]
    summary = {
        'total_frames': len(rows), 'voiced_frames': sum(r['voiced'] for r in rows),
        'unvoiced_frames': sum(not r['voiced'] for r in rows),
        'yin_reasons': dict(Counter(r['yin_reason'] for r in rows)),
        'family_statuses': dict(Counter(r['status'] for r in rows)),
        'resolved_present_fundamental_frames': len(selected),
        'unresolved_frames': len(rows) - len(selected),
        'first_yin_observation_hz_not_family_verdict': distribution([r['first_yin'] for r in rows if r['first_yin'] is not None]),
        'all_yin_alternatives_total': sum(r['yin_count'] for r in rows),
        'all_yin_alternative_grid_statuses': dict(sum((Counter(r['grid_statuses']) for r in rows), Counter())),
        'supported_primitive_alternative_hz_not_assigned_f0': distribution(supported),
        'frames_with_any_primitive_alternative': sum(bool(r['supported']) for r in rows),
        'resolved_fundamental_hz': distribution([r['f0'] for r in selected]),
        'rms_left_per_frame': distribution([r['rms'] for r in rows]),
    }
    if output:
        summary['resolved_minus_MIDI60_cents'] = distribution([cents(r['f0']) for r in selected])
        summary['resolved_absolute_target_error_cents'] = distribution([abs(cents(r['f0'])) for r in selected])
        summary['descriptive_resolved_within_original20cent_band'] = sum(abs(cents(r['f0'])) <= 20 for r in selected)
        summary['descriptive_resolved_outside_original20cent_band'] = sum(abs(cents(r['f0'])) > 20 for r in selected)
        summary['unresolved_cannot_supply_target_result'] = len(rows) - len(selected)
    if source_rows is not None:
        assert len(rows) == len(source_rows)
        source_confirmed = [r for r, s in zip(rows, source_rows) if s['f0'] is not None]
        summary['source_confirmed_frames'] = len(source_confirmed)
        summary['source_unconfirmed_frames_retained'] = len(rows) - len(source_confirmed)
        for label, included in (
                ('source_confirmed_subset', source_confirmed),
                ('source_unconfirmed_subset_retained', [r for r, s in zip(rows, source_rows) if s['f0'] is None])):
            supported_subset = [r for r in included if r['f0'] is not None]
            summary[label] = {
                'total_frames': len(included),
                'family_statuses': dict(Counter(r['status'] for r in included)),
                'resolved_frames': len(supported_subset),
                'resolved_minus_MIDI60_cents': distribution([cents(r['f0']) for r in supported_subset]),
                'within_original20cent_band_descriptive': sum(abs(cents(r['f0'])) <= 20 for r in supported_subset),
            }
    return summary


def comparison(reference, native, source):
    counts = Counter()
    deltas, confirmed_deltas = [], []
    for ref, nat, src in zip(reference, native, source):
        jointly = ref['f0'] is not None and nat['f0'] is not None
        counts['jointly_supported' if jointly else 'one_or_both_unresolved'] += 1
        counts['reference_supported' if ref['f0'] is not None else 'reference_unresolved'] += 1
        counts['native_supported' if nat['f0'] is not None else 'native_unresolved'] += 1
        if jointly:
            value = cents(nat['f0'], ref['f0'])
            deltas.append(value)
            if src['f0'] is not None:
                confirmed_deltas.append(value)
    return {'total_frames': len(source), 'counts': dict(counts),
            'candidate_minus_reference_cents_jointly_supported_only': distribution(deltas),
            'absolute_candidate_minus_reference_cents_jointly_supported_only': distribution([abs(x) for x in deltas]),
            'source_confirmed_jointly_supported_deltas_cents': distribution(confirmed_deltas),
            'source_unconfirmed_jointly_supported_frames_retained': len(deltas) - len(confirmed_deltas)}


def observe(audio, pitch_frames, offset, detail, profile, series, schedule):
    rows = []
    if [r['source_time_frames'] for r in pitch_frames] != schedule:
        raise ValueError('Natural frame roster differs from declared complete original schedule')
    for frame_index, (record, bounds) in enumerate(zip(pitch_frames, schedule)):
        start, stop = (x + offset for x in bounds)
        family = families.measure_pitch_family(audio, 48000,
            pitch_observation=record['observation'], start_frame=start, stop_frame=stop, channel=0)
        # No intended frequency is passed: the target cannot alter any observed grid or decision.
        if family['intended_grid_witness'] is not None:
            raise ValueError('Unexpected target witness')
        compact = {'f0': family['adjudicated_fundamental_hz'], 'status': family['status'],
            'voiced': record['observation']['voiced'], 'yin_reason': record['observation']['reason'],
            'first_yin': record['observation']['frequency_hz'], 'yin_count': len(record['observation']['candidates']),
            'rms': record['observation']['rms'],
            'supported': family['supported_primitive_family_candidates_hz'],
            'grid_statuses': [r['status'] for r in family['all_yin_candidate_grids']]}
        rows.append(compact)
        detail.write(json.dumps({'type': 'frame', 'profile': profile, 'series': series,
            'frame_index': frame_index, 'source_time_frames': bounds, 'observed_frames': [start, stop],
            'family': family}, separators=(',', ':')) + '\n')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--detail', type=Path, required=True)
    parser.add_argument('--markdown', type=Path, required=True)
    args = parser.parse_args()
    if any(p.exists() for p in (args.output, args.detail, args.markdown)):
        raise FileExistsError('Use fresh evidence output names')
    method = core.read(METHOD)
    if method['analysis_source_sha256'] != sha256(__file__):
        raise ValueError('Declared analysis script changed')
    plan, report = read_bound(PLAN, PLAN_SHA), read_bound(REPORT, REPORT_SHA)
    policy = plan['policy']
    if (report['status'] != 'complete_measured_baseline' or report['plan_sha256'] != PLAN_SHA
            or report['execution_backend'] != 'normal_licensed_interfaces'
            or report['completed_audio_outputs'] != 70 or report['unavailable_states'] != 0
            or report['auxiliary_outputs_executed_by_this_driver'] != 0
            or not report['source_runtime_inputs_unchanged']):
        raise ValueError('Exact complete licensed capture required')
    verified = []
    for rec in [plan['protocol'], plan['preparation_source'], *plan['source_records'],
                *plan['analysis_source_records'], plan['build'], plan['runtime'], *plan['build_records']]:
        checked(rec)
        verified.append(rec)
    if sha256(families.__file__) != method['family_helper_sha256']:
        raise ValueError('Unchanged helper required')
    first, last = policy['analysis']['natural_pitch_source_body_frames']
    length, hop = (policy['analysis'][k] for k in ('natural_pitch_frames', 'natural_pitch_hop'))
    schedule = [[s, s + length] for s in range(first, last - length + 1, hop)]
    if schedule != method['all_source_time_frames'] or len(schedule) != 96 or (length, hop) != (4096, 960):
        raise ValueError('Original96-frame 4096/960 schedule required')
    for processor in ('native', 'reference'):
        if report['calibrations'][processor]['neutral']['impulse_peak_delay_samples_per_channel'] != [OFFSETS[processor]] * 2:
            raise ValueError('Fixed original neutral delay differs')
    tags = [r for r in report['rows'] if r['profile'] in IDS and r['controls']['Pitch'] == 0]
    if [r['profile'] for r in tags] != IDS or any(r['controls']['Mode'] != 2 for r in tags):
        raise ValueError('Exact four Pitch0 Robot natural pairs required')
    # Verify and read every declared source/output/measurement before any family outcome.
    bank = {}
    for tag in tags:
        profile = tag['profile']
        source_rec = report['inputs'][profile]
        source = read_float32_stereo(checked(source_rec), 48000)
        verified.append(source_rec)
        if hashlib.sha256(source.astype('<f4').tobytes()).hexdigest() != plan['inputs'][profile]['pcm_sha256']:
            raise ValueError('Original complete input differs from plan')
        bank[profile] = {'source': source, 'outputs': {}, 'measured': {}}
        for processor, id_key in [('native', 'native_id'), ('reference', 'reference_id')]:
            capture = report['captures'][processor][tag[id_key]]
            if (capture['status'] != 'captured' or not capture['audio_retained']
                    or capture['controls'] != tag['controls']
                    or not capture['independent_second_read_and_feature_recomputation']):
                raise ValueError('Unchanged retained capture and independently recomputed core measurements required')
            for key in ('output', 'manifest', 'host_manifest', 'config', 'measurement'):
                checked(capture[key])
                verified.append(capture[key])
            audio = read_float32_stereo(capture['output']['path'], 48000)
            host = core.read(capture['host_manifest']['path'])
            if processor == 'native':
                core._native_manifest(host, capture, plan, audio)
            else:
                expected = core.reference_controls(capture['controls'])
                if host['settings'] != expected:
                    raise ValueError('Reference settings differ')
                for key, value in expected.items():
                    actual = host['readback'][key]
                    if isinstance(value, (float, int)) and not isinstance(value, bool):
                        if abs(actual - value) > .05:
                            raise ValueError('Reference physical readback differs')
                    elif actual != value:
                        raise ValueError('Reference enum/bool readback differs')
            measured = core.read(capture['measurement']['path'])
            for view in VIEWS:
                expected_offset = 0 if view == 'raw' else OFFSETS[processor]
                if (measured[view]['measured_neutral_delay_added_frames'] != expected_offset
                        or [r['source_time_frames'] for r in measured[view]['pitch_frames']] != schedule):
                    raise ValueError('Existing complete natural measurements differ from original schedule')
            bank[profile]['outputs'][processor] = audio
            bank[profile]['measured'][processor] = measured
    # Inputs have no saved source core pitch measurement; use unchanged core method on all exact frames.
    for profile in IDS:
        bank[profile]['source_measured'] = features.measure_audio(bank[profile]['source'], profile, policy, 0)
    profile_summaries, aggregate_rows = [], {name: [] for name in ['source', *[v + '_' + p for v in VIEWS for p in ('native', 'reference')]]}
    with args.detail.open('xb') as raw_detail, gzip.GzipFile(filename='', mode='wb',
            fileobj=raw_detail, compresslevel=6, mtime=0) as compressed_detail, \
            io.TextIOWrapper(compressed_detail, encoding='utf-8') as detail:
        detail.write(json.dumps({'type': 'binding', 'private': True, 'capture_report_sha256': REPORT_SHA,
            'method_sha256': sha256(METHOD), 'all_source_time_frames': schedule,
            'verified_records_aggregate_sha256': core._key(verified)}, separators=(',', ':')) + '\n')
        for profile in IDS:
            data = bank[profile]
            src_measure = data['source_measured']
            source_rows = observe(data['source'], src_measure['pitch_frames'], 0, detail, profile, 'source', schedule)
            aggregate_rows['source'].extend(source_rows)
            result = {'profile': profile, 'source': summarize(source_rows),
                'raw_source_levels': src_measure['full'],
                'source_body_rms_per_channel': src_measure['windows'][0]['rms_per_channel'],
                'processors': {}, 'comparisons': {}}
            view_rows = {}
            for processor in ('native', 'reference'):
                measured = data['measured'][processor]
                result['processors'][processor] = {
                    'raw_levels': measured['raw']['full'],
                    'body_rms_per_channel_by_view': {v: measured[v]['windows'][0]['rms_per_channel'] for v in VIEWS},
                    'views': {}}
                for view in VIEWS:
                    offset = 0 if view == 'raw' else OFFSETS[processor]
                    rows = observe(data['outputs'][processor], measured[view]['pitch_frames'], offset,
                                   detail, profile, view + '_' + processor, schedule)
                    view_rows[(view, processor)] = rows
                    aggregate_rows[view + '_' + processor].extend(rows)
                    result['processors'][processor]['views'][view] = summarize(rows, source_rows, True)
            for view in VIEWS:
                result['comparisons'][view] = comparison(view_rows[(view, 'reference')], view_rows[(view, 'native')], source_rows)
            profile_summaries.append(result)
            print(json.dumps({'completed_profile': profile, 'source_statuses': result['source']['family_statuses'],
                'fixed_output_statuses': {p: result['processors'][p]['views']['fixed_neutral_time']['family_statuses'] for p in ('native', 'reference')}}), flush=True)
    levels = {}
    for processor in ('native', 'reference'):
        capture = report['captures'][processor]['SILENCE']
        checked(capture['output'])
        measured = core.read(checked(capture['measurement']))
        levels[processor] = measured['raw']['full']
    groups = {}
    for view in VIEWS:
        groups[view] = {
            p: summarize(aggregate_rows[view + '_' + p], aggregate_rows['source'], True)
            for p in ('native', 'reference')}
        groups[view]['comparison'] = comparison(aggregate_rows[view + '_reference'], aggregate_rows[view + '_native'], aggregate_rows['source'])
        groups[view]['between_natural_resolved_median_spread_cents'] = {}
        for processor in ('native', 'reference'):
            medians = [r['processors'][processor]['views'][view]['resolved_minus_MIDI60_cents']['median'] for r in profile_summaries]
            supported_medians = [x for x in medians if x is not None]
            groups[view]['between_natural_resolved_median_spread_cents'][processor] = (
                max(supported_medians) - min(supported_medians) if supported_medians else None)
    output = {'schema': 'voxshift-p100-agent053-actual-robot-natural-v1',
        'status': 'complete_bounded_actual_four_pitch0_pairs_no_new_render',
        'capture_report_sha256': REPORT_SHA, 'plan_sha256': PLAN_SHA,
        'method_sha256': sha256(METHOD), 'analysis_source_sha256': sha256(__file__),
        'family_helper_sha256': sha256(families.__file__), 'native_binary_sha256': plan['native_binary']['sha256'],
        'verified_analysis_records_count': len(verified), 'verified_records_aggregate_sha256': core._key(verified),
        'scope': {'natural_pairs': 4, 'output_wavs': 8, 'frames_per_series': 96,
            'source_family_frames': 384, 'output_family_frames_both_views': 1536,
            'target_midi_A440': 60, 'target_hz': TARGET, 'Pitch': 0, 'Mode': 2,
            'sample_rate': 48000, 'frame_length': 4096, 'hop': 960,
            'source_time_start_frames': [schedule[0][0], schedule[-1][0]],
            'offsets_once': OFFSETS, 'all_declared_audio_read_before_family_outcome': True},
        'source': summarize(aggregate_rows['source']), 'profiles': profile_summaries,
        'aggregate': groups, 'silence_raw_full_including_startup': levels,
        'private_full_curve_compressed_sha256': sha256(args.detail),
        'private_full_curve_compressed_bytes': args.detail.stat().st_size,
        'interpretation': [
            'Every original frame, unvoiced reason, YIN alternative and primitive-grid alternative is retained locally; missing/ambiguous frames are never assigned a target.',
            'Output family judgments use the unchanged helper without any intended-frequency argument; target errors are calculated only after independent present-fundamental adjudication.',
            'The 20cent band is descriptive on these natural frames; original stationary acceptance does not establish a dynamic-natural pass/fail rule.',
            'Source-unconfirmed and quiet D002 frames remain explicit; their absent/weak H1 is not a DSP failure and is not replaced by MIDI60.',
            'Raw full stereo levels include startup and tail; the fixed view adds only the independently measured neutral offset once. No gain, delay, polarity or frequency fit.',
            'Four natural materials and descriptive resolved subsets cannot establish universal source invariance, tracker telemetry, perceived pitch or sonic identity.'],
        'performed': {'new_renders': 0, 'plugin_loads': 0, 'source_core_runtime_changes': 0, 'heldout_access': False}}
    write_json(args.output, output)
    args.markdown.write_text(markdown(output), encoding='utf-8')
    print(json.dumps({'summary_sha256': sha256(args.output), 'summary_bytes': args.output.stat().st_size,
        'detail_compressed_bytes': args.detail.stat().st_size,
        'public_total_bytes': args.output.stat().st_size + args.markdown.stat().st_size + METHOD.stat().st_size + Path(__file__).stat().st_size,
        'aggregate_fixed': groups['fixed_neutral_time']}, indent=2), flush=True)


def markdown(output):
    lines = ['# Agent053 actual Robot Pitch0 natural evidence', '',
        'All four original anonymous development materials remain at their original levels. All 96 original 4096-frame windows at 960-frame hops per material were retained in raw and fixed-neutral views. No render or source/runtime change occurred.', '',
        '| Material | Source voiced/resolved of96 | Native fixed resolved / within20c | Reference fixed resolved / within20c | Joint fixed |',
        '|---|---:|---:|---:|---:|---:|']
    for row in output['profiles']:
        src = row['source']
        nat = row['processors']['native']['views']['fixed_neutral_time']
        ref = row['processors']['reference']['views']['fixed_neutral_time']
        joint = row['comparisons']['fixed_neutral_time']['counts'].get('jointly_supported', 0)
        lines.append(f"| {row['profile']} | {src['voiced_frames']}/{src['resolved_present_fundamental_frames']} | {nat['resolved_present_fundamental_frames']}/{nat['descriptive_resolved_within_original20cent_band']} | {ref['resolved_present_fundamental_frames']}/{ref['descriptive_resolved_within_original20cent_band']} | {joint} |")
    lines += ['', '“Within20c” is a descriptive count among independently resolved output families against MIDI60 (261.625565301Hz); every unresolved frame remains outside that count. The original stationary 20cent screen does not create a natural dynamic pass/fail rule.', '']
    for p in ('native', 'reference'):
        g = output['aggregate']['fixed_neutral_time'][p]
        e = g['resolved_minus_MIDI60_cents']
        lines.append(f"{p.title()} fixed-neutral: {g['resolved_present_fundamental_frames']}/384 present-fundamental frames; statuses {json.dumps(g['family_statuses'], sort_keys=True)}. Supported target errors span {e['minimum']} to {e['maximum']}c (median {e['median']}c).")
    comp = output['aggregate']['fixed_neutral_time']['comparison']
    lines += ['', f"Joint fixed-neutral support: {comp['counts'].get('jointly_supported', 0)}/384. Native-minus-reference cents, only where both fundamentals are independently supported: {json.dumps(comp['candidate_minus_reference_cents_jointly_supported_only'], sort_keys=True)}.", '',
        'Quiet D002 and every source-unconfirmed frame remain explicit. Missing or weak H1, multiple primitive families, off-grid evidence and no voiced periodicity remain distinct observations. They are neither DSP failures nor forced target notes. Source range/voicing coverage, all individual missing counts, both output views, raw stereo RMS/DC/peaks, silence/startup and source-confirmed/unconfirmed subsets are in the scalar JSON; every frame and all YIN/grid alternatives are bound by the local compressed full-curve digest.', '',
        'Output family decisions never receive an intended target. Sources use the unchanged core measurements at the exact original frames; outputs reuse hash-bound existing core observations. The unchanged family helper interprets every alternative. One neutral offset is added once (native2048/reference2419); no per-case delay/gain/polarity/frequency fit. Natural nonstationarity and the helper’s stationary assumptions limit support; no universal invariance, listening or sonic-identity conclusion follows.', '',
        f"Report SHA256: `{REPORT_SHA}`. Plan SHA256: `{PLAN_SHA}`. Method SHA256: `{output['method_sha256']}`. Family helper SHA256: `{output['family_helper_sha256']}`. Full local compressed curve SHA256: `{output['private_full_curve_compressed_sha256']}`.", '',
        'Reproduce with fresh output paths:', '', '```sh',
        '/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent053_analyze.py --output /private/tmp/agent053-repro.json --detail /private/tmp/agent053-repro.jsonl.gz --markdown /private/tmp/agent053-repro.md', '```', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    main()
