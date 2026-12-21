#!/usr/bin/env python3
"""Verify retained Robot study and interpret predeclared steady families only."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256, write_json
import parameter100 as core
import parameter100_features as features
import parameter100_pitch_family as families


def compact_family(family, target):
    f = family['adjudicated_fundamental_hz']
    error = 1200 * math.log2(f / target) if f is not None else None
    return {'status': family['status'], 'fundamental_hz': f,
        'error_cents': error, 'within_original20cent_screen': abs(error) <= 20 if error is not None else None,
        'supported_primitive_family_candidates_hz': family['supported_primitive_family_candidates_hz'],
        'all_yin_candidate_hz': [r['frequency_hz'] for r in family['yin_observation']['candidates']],
        'all_yin_grid_statuses': [r['status'] for r in family['all_yin_candidate_grids']],
        'intended_witness_status': family['intended_grid_witness']['status']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('plan', 'report', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('plan-sha', 'report-sha'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    plan = core.read(core.checked_file({'path': str(args.plan), 'sha256': args.plan_sha}))
    report = core.read(core.checked_file({'path': str(args.report), 'sha256': args.report_sha}))
    if (report['status'] != 'complete_measured_baseline' or report['plan_sha256'] != args.plan_sha
            or report['execution_backend'] != 'normal_licensed_interfaces'
            or report['completed_audio_outputs'] != 70 or report['unavailable_states'] != 0
            or report['auxiliary_outputs_executed_by_this_driver'] != 0 or len(report['rows']) != 30):
        raise ValueError('Exact complete70output normal licensed report required')
    for rec in [plan['protocol'], plan['preparation_source'], *plan['source_records'],
                *plan['analysis_source_records'], plan['build'], plan['runtime'], *plan['build_records']]:
        core.checked_file(rec)
    policy = plan['policy']
    readbacks, levels = {}, {}
    retained_outputs = 0
    # Core already performed two WAV reads and exact recomputation for every sonic/silence capture.
    # This independent pass rechecks every referenced file; it reopens PCM for all15steady pairs.
    for processor in ('reference', 'native'):
        readbacks[processor] = {'capture_count': 0, 'settings_verified': True,
                               'readback_aggregate_sha256': None}
        snapshots = []
        bank = {**report['captures'][processor], **{'CAL-' + k:v for k,v in report['calibrations'][processor].items()}}
        for key, capture in bank.items():
            if capture['status'] != 'captured' or not capture['audio_retained']:
                raise ValueError('All declared output audio must be retained')
            for name in ('output', 'manifest', 'host_manifest', 'config', 'measurement'):
                if name in capture:
                    core.checked_file(capture[name])
            host = core.read(capture['host_manifest']['path'])
            snapshots.append({'id': key, 'controls': capture['controls'], 'readback': host['readback']})
            if processor == 'native':
                core._native_manifest(host, capture, plan, read_float32_stereo(capture['output']['path'], policy['sample_rate']))
            else:
                expected = core.reference_controls(capture['controls'])
                if host['settings'] != expected:
                    raise ValueError('Reference settings differ')
                for name, value in expected.items():
                    actual = host['readback'][name]
                    if isinstance(value, (float, int)) and not isinstance(value, bool):
                        if abs(actual - value) > .05:
                            raise ValueError('Reference numeric readback differs')
                    elif actual != value:
                        raise ValueError('Reference enum/bool readback differs')
            readbacks[processor]['capture_count'] += 1
            retained_outputs += 1
        readbacks[processor]['readback_aggregate_sha256'] = core._key(snapshots)
        silence = report['captures'][processor]['SILENCE']
        measured = core.read(silence['measurement']['path'])
        levels[processor] = {'silence_full': measured['raw']['full']}
    detailed = {'private': True, 'plan_sha256': args.plan_sha,
                'capture_report_sha256': args.report_sha, 'rows': []}
    rows = []
    for tag in report['rows']:
        if tag['profile'] not in policy['robot_measurement_policy']['steady_scope']:
            continue
        pitch = tag['controls']['Pitch']
        target = 440 * 2 ** ((60 + pitch - 69) / 12)
        row = {'profile': tag['profile'], 'source_hz': policy['profiles'][tag['profile']]['f0_hz'],
               'pitch': pitch, 'target_midi_A440': 60 + pitch, 'target_hz': target,
               'processors': {}, 'candidate_minus_reference_cents': {}}
        detail = {'profile': tag['profile'], 'pitch': pitch, 'processors': {}}
        for processor, key in (('reference', 'reference_id'), ('native', 'native_id')):
            capture = report['captures'][processor][tag[key]]
            if (capture['controls'] != tag['controls'] or not capture['independent_second_read_and_feature_recomputation']):
                raise ValueError('Matching controls and core independent recomputation required')
            audio = read_float32_stereo(core.checked_file(capture['output']), policy['sample_rate'])
            measured = core.read(core.checked_file(capture['measurement']))
            delay = report['calibrations'][processor]['neutral']['impulse_peak_delay_samples_per_channel'][0]
            recomputed = {view: features.measure_audio(audio, tag['profile'], policy, offset)
                          for view, offset in (('raw', 0), ('fixed_neutral_time', delay))}
            if recomputed != measured:
                raise ValueError('Independent PCM read/core feature recomputation differs')
            row['processors'][processor] = {'full_raw': measured['raw']['full'], 'views': {}}
            detail['processors'][processor] = {}
            for view in ('raw', 'fixed_neutral_time'):
                windows = measured[view]['windows']
                if len(windows) != 1:
                    raise ValueError('Single predeclared steady window required')
                w = windows[0]
                params = dict(audio=audio, sample_rate=policy['sample_rate'], pitch_observation=w['pitch'],
                    start_frame=w['observed_frames'][0], stop_frame=w['observed_frames'][1], channel=0)
                observed = families.measure_pitch_family(**params)
                witnessed = families.measure_pitch_family(**params, intended_frequency_hz=target)
                if {k:v for k,v in witnessed.items() if k != 'intended_grid_witness'} != {k:v for k,v in observed.items() if k != 'intended_grid_witness'}:
                    raise ValueError('Intended witness altered observed interpretation')
                detail['processors'][processor][view] = witnessed
                row['processors'][processor]['views'][view] = compact_family(witnessed, target)
        for view in ('raw', 'fixed_neutral_time'):
            comparison = families.compare_pitch_families(detail['processors']['reference'][view], detail['processors']['native'][view])
            row['candidate_minus_reference_cents'][view] = comparison['candidate_minus_reference_cents']
        rows.append(row)
        detailed['rows'].append(detail)
    if len(rows) != 15 or retained_outputs != 70:
        raise ValueError('Exact15steady pairs/70outputs required')
    groups = []
    for processor in ('reference', 'native'):
        for pitch in (-12, 0, 12):
            members = [r for r in rows if r['pitch'] == pitch]
            observations = [r['processors'][processor]['views']['fixed_neutral_time'] for r in members]
            resolved = [r for r in observations if r['fundamental_hz'] is not None]
            notes = [69 + 12 * math.log2(r['fundamental_hz'] / 440) for r in resolved]
            groups.append({'processor': processor, 'pitch': pitch, 'total': 5,
                'statuses': dict(Counter(r['status'] for r in observations)),
                'resolved': len(resolved), 'within20cent': sum(r['within_original20cent_screen'] is True for r in observations),
                'failed20cent': sum(r['within_original20cent_screen'] is False for r in observations),
                'unresolved': sum(r['within_original20cent_screen'] is None for r in observations),
                'supported_midi_range_A440': [min(notes), max(notes)] if notes else None,
                'supported_source_spread_cents': 100 * (max(notes) - min(notes)) if notes else None,
                'pitch0_intercept_minus_MIDI60_cents_by_source': [{'source_hz': m['source_hz'],
                    'cents': m['processors'][processor]['views']['fixed_neutral_time']['error_cents']} for m in members] if pitch == 0 else None})
    diagnostic_path = args.report.parent / 'agent051-full-steady-families.json'
    if diagnostic_path.exists():
        raise FileExistsError(diagnostic_path)
    write_json(diagnostic_path, detailed)
    calibrations = {p:{n:{k:c[k] for k in ('impulse_peak_delay_samples_per_channel', 'peak_per_channel', 'reported_latency_samples')}
                         for n,c in bank.items()} for p,bank in report['calibrations'].items()}
    summary = {'schema': 'voxshift-p100-robot-steady-observations-v1',
        'status': 'verified_actual_retained_audio_no_new_render',
        'plan_sha256': args.plan_sha, 'capture_report_sha256': args.report_sha,
        'protocol_sha256': plan['protocol']['sha256'], 'analysis_source_sha256': sha256(__file__),
        'native_binary_sha256': plan['native_binary']['sha256'],
        'family_helper_sha256': sha256(families.__file__),
        'retained_outputs': 70, 'steady_pairs_analyzed': 15, 'later_role_pairs': 15,
        'readbacks': readbacks, 'calibrations': calibrations, 'silence': levels,
        'steady_source_time_frames': policy['analysis']['H_source_time_frames'],
        'family_policy': families.POLICY, 'groups': groups, 'rows': rows,
        'private_full_diagnostics_sha256': sha256(diagnostic_path),
        'limits': policy['robot_measurement_policy']['native_source_law'],
        'interpretation_policy': policy['robot_measurement_policy']['interpretation'],
        'deferred': 'Acquisition, BURST gap/release/reacquisition and full natural-family analyses remain for assigned later roles. No listening/sonic-equivalence or hardware qualification claim.',
        'analysis_plugin_loads': 0, 'analysis_audio_renders': 0}
    write_json(args.output, summary)
    print(json.dumps({'output': {'path': str(args.output), 'sha256': sha256(args.output)},
        'groups': groups, 'public_bytes': args.output.stat().st_size,
        'private_diagnostics_sha256': sha256(diagnostic_path)},indent=2),flush=True)


if __name__ == '__main__':
    main()
