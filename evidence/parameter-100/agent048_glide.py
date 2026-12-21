#!/usr/bin/env python3
"""Bounded target-independent audit of the retained prospective QGLIDE windows."""
import argparse
from collections import Counter
import gzip
import io
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from dsp_lab.audio import read_float32_stereo
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import sha256, write_json
import parameter100 as core
import parameter100_features as features
import parameter100_pitch_family as families

DATA = Path('/private/tmp/voxshift-p100-runs/agent045-quantize-boundaries-002')
EVIDENCE = ROOT / 'evidence/parameter-100'
REPORT_SHA = '22a61914087b05dd5cb607eb69e16b2b4d7600904a71acc89a6062d56e451af2'
PLAN_SHA = '7e7d9b0b45b50ba17e04c52ae5a2f3911faf140ae6adf8a42d73ff90fac8b0dd'
PROTOCOL_SHA = '71ba32331f7380539035ae2546ef924f0363f8f839c09f3f0bf9a89cfd15c916'


def checked(record):
    return core.checked_file(record)


def midi(hz):
    return 69 + 12 * math.log2(hz / 440) if hz is not None else None


def distribution(values):
    return ({'count': len(values), 'min': min(values), 'median': float(np.median(values)),
             'p95': float(np.percentile(values, 95)), 'max': max(values)} if values else {'count': 0})


def runs(rows):
    result = []
    for row in rows:
        label = row['nearest_note_label']
        if not result or result[-1]['label'] != label:
            result.append({'label': label, 'first_index': row['index'], 'last_index': row['index'], 'count': 1})
        else:
            result[-1]['last_index'] = row['index']
            result[-1]['count'] += 1
    return result


def envelope(rows, lower, upper, windows):
    # This selects observation records only, never a candidate pitch family.
    first = next((r['index'] for r in rows if r['nearest_note_label'] == upper), None)
    if first is None:
        return {'lower': lower, 'upper': upper, 'status': 'upper_unobserved'}
    last = next((r['index'] for r in reversed(rows[:first]) if r['nearest_note_label'] == lower), None)
    if last is None:
        return {'lower': lower, 'upper': upper, 'status': 'prior_lower_unobserved', 'first_upper_index': first}
    return {'lower': lower, 'upper': upper, 'status': 'bounded_observation_envelope',
            'last_lower_index': last, 'first_upper_index': first,
            'source_coordinate_envelope_frames': [windows[last][0], windows[first][1]],
            'center_separation_ms': (first - last) * 20,
            'intervening_labels': [r['nearest_note_label'] for r in rows[last+1:first]],
            'later_lower_indices': [r['index'] for r in rows[first+1:] if r['nearest_note_label'] == lower]}


def summarize(rows, windows):
    labels = sorted({r['nearest_note_label'] for r in rows if r['nearest_note_label'] is not None})
    groups = []
    for label in labels:
        group = [r for r in rows if r['nearest_note_label'] == label]
        errors = [100 * (r['midi_A440'] - label) for r in group]
        groups.append({'label': label, 'count': len(group), 'first_index': group[0]['index'],
                       'last_index': group[-1]['index'],
                       'midi_range': [min(r['midi_A440'] for r in group), max(r['midi_A440'] for r in group)],
                       'signed_cents_to_own_label': distribution(errors),
                       'absolute_cents_to_own_label': distribution([abs(x) for x in errors])})
    return {'window_count': len(rows), 'voiced_count': sum(r['voiced'] for r in rows),
            'reason_counts': dict(Counter(r['yin_reason'] for r in rows)),
            'family_status_counts': dict(Counter(r['status'] for r in rows)),
            'unresolved_indices': [r['index'] for r in rows if r['midi_A440'] is None],
            'yin_candidate_count_range': [min(r['yin_candidate_count'] for r in rows), max(r['yin_candidate_count'] for r in rows)],
            'observed_nearest_note_groups': groups, 'contiguous_label_runs': runs(rows),
            'adjacent_increasing_observation_envelopes': [envelope(rows, a, b, windows)
                for a, b in zip(labels, labels[1:]) if b == a + 1],
            'rms_linear': distribution([r['rms'] for r in rows])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=EVIDENCE/'agent048-glide-scalars.json')
    parser.add_argument('--private-output', type=Path, default=DATA/'agent048-full-glide-diagnostics.json.gz')
    args = parser.parse_args()
    for path in (args.output, args.private_output):
        if path.exists():
            raise FileExistsError(path)
    method_path = EVIDENCE/'agent048-glide-method.json'
    method = core.read(method_path)
    if method['capture_report_sha256'] != REPORT_SHA:
        raise ValueError('Method binding differs')
    report = core.read(checked({'path': str(DATA/'report.json'), 'sha256': REPORT_SHA}))
    plan = core.read(checked({'path': str(DATA/'plan.json'), 'sha256': PLAN_SHA}))
    checked({'path': str(EVIDENCE/'agent045-quantize-boundary-protocol.json'), 'sha256': PROTOCOL_SHA})
    if (report['completed_audio_outputs'] != 26 or report['unavailable_states'] != 0
            or report['plan_sha256'] != PLAN_SHA or report['status'] != 'complete_measured_baseline'
            or report['execution_backend'] != 'normal_licensed_interfaces'
            or not report['source_runtime_inputs_unchanged']):
        raise ValueError('Require exact complete unchanged normally hosted retained dataset')
    policy = plan['policy']
    windows = policy['quantize_boundary_measurement_policy']['dynamic_frame_schedule']['source_time_frames']
    if windows != [[12000+960*j, 16096+960*j] for j in range(96)]:
        raise ValueError('Prospective schedule differs')
    if policy['quantize_boundary_measurement_policy']['family_policy'] != families.POLICY:
        raise ValueError('Family policy changed')
    records = [*plan['source_records'], *plan['analysis_source_records']]
    for record in records:
        checked(record)
    tag = next(r for r in report['rows'] if r['profile'] == 'QGLIDE')
    expected_controls = {'Output':0.,'Pitch':0.,'Formant':0.,'Link':0,'Mode':1,'Drive':0.,'Mix':100.,'Bypass':0}
    if tag['controls'] != expected_controls:
        raise ValueError('QGLIDE controls differ')
    verified = [report['inputs']['QGLIDE']]
    audio = {'source': read_float32_stereo(checked(report['inputs']['QGLIDE']), policy['sample_rate'])}
    calibration = {}
    for processor, key, expected_delay in (('native','native_id',2048), ('reference','reference_id',2419)):
        captured = report['captures'][processor][tag[key]]
        if captured['controls'] != expected_controls or not captured['independent_second_read_and_feature_recomputation']:
            raise ValueError('Require exact independently recomputed capture')
        for name in ('output','manifest','host_manifest','config','measurement'):
            checked(captured[name]); verified.append(captured[name])
        audio[processor] = read_float32_stereo(checked(captured['output']), policy['sample_rate'])
        impulse = report['calibrations'][processor]['neutral']
        for name in ('output','manifest','host_manifest','config'):
            checked(impulse[name]); verified.append(impulse[name])
        if impulse['impulse_peak_delay_samples_per_channel'] != [expected_delay, expected_delay]:
            raise ValueError('Neutral delay differs')
        calibration[processor] = {'measured_neutral_delay_samples_per_channel': impulse['impulse_peak_delay_samples_per_channel'],
                                  'reported_latency_samples': captured['reported_latency_samples']}
    diagnostics = {'private': True, 'capture_report_sha256': REPORT_SHA,
                   'method_sha256': sha256(method_path), 'observations': {}}
    compact = {}
    yin = policy['analysis']['yin']
    for name, processor, offset in [('source','source',0), ('raw_native','native',0),
            ('raw_reference','reference',0), ('fixed_native','native',2048), ('fixed_reference','reference',2419)]:
        details, rows = [], []
        for index, window in enumerate(windows):
            start, stop = [f+offset for f in window]
            observation = features._pitch_observation(audio[processor], start, stop, policy)
            full_yin = yin_f0(audio[processor], policy['sample_rate'], fmin=yin['fmin_hz'], fmax=yin['fmax_hz'],
                threshold=yin['threshold'], rms_floor=yin['rms_floor'], start_frame=start, stop_frame=stop, channel=0)
            if any(observation[k] != full_yin[k] for k in ('voiced','reason','frequency_hz','period_samples','rms','confidence','candidates')):
                raise ValueError('Full YIN differs from matching core observation')
            family = families.measure_pitch_family(audio[processor], policy['sample_rate'], pitch_observation=observation,
                start_frame=start, stop_frame=stop, channel=0)
            hz = family['adjudicated_fundamental_hz']
            note = midi(hz)
            rows.append({'index': index, 'status': family['status'], 'voiced': observation['voiced'],
                'yin_reason': observation['reason'], 'yin_first_midi_A440': midi(observation['frequency_hz']),
                'yin_candidate_count': len(observation['candidates']), 'rms': observation['rms'],
                'midi_A440': note, 'nearest_note_label': math.floor(note+.5) if note is not None else None,
                'supported_primitive_family_candidates_hz': family['supported_primitive_family_candidates_hz']})
            details.append({'index': index, 'full_yin': full_yin, 'family': family})
        compact[name] = rows
        diagnostics['observations'][name] = details
        print(json.dumps({'completed': name, 'resolved': sum(r['midi_A440'] is not None for r in rows)}), flush=True)
    # All observed family decisions above are fixed before known-input witnesses.
    nominal_notes = [55+5*j/399 for j in range(400)]
    witness = []
    for index, (start, stop) in enumerate(windows):
        first, last = (start-12000)//240, (stop-1-12000)//240
        possibilities = sorted({math.floor(m+.5) for m in nominal_notes[first:last+1]})
        witness.append({'index': index, 'held_step_indices': [first,last],
            'midi_range': [nominal_notes[first],nominal_notes[last]],
            'round_input_notes': possibilities, 'mixed_round_input_notes': len(possibilities)>1})
    comparisons = {}
    for view in ('raw','fixed'):
        nr, rr = compact[view+'_native'], compact[view+'_reference']
        both = [(n, r) for n, r in zip(nr, rr) if n['midi_A440'] is not None and r['midi_A440'] is not None]
        diffs = [100*(n['midi_A440']-r['midi_A440']) for n,r in both]
        comparisons[view] = {'joint_resolved_count': len(both), 'unresolved_either_count': 96-len(both),
            'candidate_minus_reference_cents': distribution(diffs),
            'absolute_candidate_minus_reference_cents': distribution([abs(x) for x in diffs]),
            'descriptive_label_agreement_count': sum(n['nearest_note_label']==r['nearest_note_label'] for n,r in both),
            'descriptive_label_disagreement_indices': [n['index'] for n,r in both if n['nearest_note_label']!=r['nearest_note_label']]}
    witness_summary = {}
    boundaries = [(note, 12000+next(j for j,m in enumerate(nominal_notes) if m>=note+.5)*240) for note in range(55,60)]
    for name, rows in compact.items():
        same, different, unknown, mixed = [], [], [], []
        for w,r in zip(witness,rows):
            if w['mixed_round_input_notes']:
                mixed.append(w['index'])
            elif r['nearest_note_label'] is None:
                unknown.append(w['index'])
            elif r['nearest_note_label'] in w['round_input_notes']:
                same.append(w['index'])
            else:
                different.append(w['index'])
        transitions=[]
        for lower,boundary in boundaries:
            obs=envelope(rows,lower,lower+1,windows)
            obs['nominal_boundary_body_seconds']=(boundary-12000)/48000
            if 'source_coordinate_envelope_frames' in obs:
                obs['observation_envelope_relative_to_nominal_boundary_ms']=[(v-boundary)/48 for v in obs['source_coordinate_envelope_frames']]
            transitions.append(obs)
        witness_summary[name]={'single_nominal_label_window_count':96-len(mixed),
            'single_nominal_label_agreement_count':len(same), 'single_nominal_label_disagreement_indices':different,
            'single_nominal_label_unresolved_indices':unknown, 'mixed_nominal_label_indices':mixed,
            'nominal_boundary_observation_envelopes':transitions}
    diagnostics['compact_contours']=compact
    diagnostics['separate_known_input_witness']=witness
    diagnostics['separate_witness_summary']=witness_summary
    with args.private_output.open('xb') as destination:
        with gzip.GzipFile(filename='',mode='wb',fileobj=destination,mtime=0) as zipped:
            with io.TextIOWrapper(zipped,encoding='utf-8') as stream:
                json.dump(diagnostics,stream,sort_keys=True,separators=(',',':'),allow_nan=False)
    summary={'schema':'voxshift-p100-agent048-glide-scalars-v1',
        'status':'verified_retained_actual_audio_no_new_render', 'capture_report_sha256':REPORT_SHA,
        'plan_sha256':PLAN_SHA,'protocol_sha256':PROTOCOL_SHA,'method_sha256':sha256(method_path),
        'analysis_source_sha256':sha256(__file__),'native_binary_sha256':plan['native_binary']['sha256'],
        'data_records_aggregate_sha256':core.aggregate_digest(verified) if hasattr(core,'aggregate_digest') else
            __import__('hashlib').sha256(json.dumps(verified,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
        'verified_data_record_count':len(verified),'analysis_dependency_records_verified':len(records),
        'private_full_curves_sha256':sha256(args.private_output),'private_full_curves_bytes':args.private_output.stat().st_size,
        'window_count':96,'window_frames':4096,'window_ms':4096/48,'hop_frames':960,'hop_ms':20,
        'calibration':calibration,'family_policy':families.POLICY,
        'observed':{name:summarize(rows,windows) for name,rows in compact.items()},
        'native_reference':comparisons,'separate_known_input_witness':witness_summary,
        'performed':{'new_captures':0,'plugin_host_loads':0,'source_runtime_edits':0,'heldout_access':False},
        'limits':['Nearest-integer labels are descriptive; retain within-label variation and unresolved frames.',
            'The observer is stationary but the fixture changes every5ms. Family support is window evidence, not proof of a stationary output.',
            'Observation envelopes include85.333ms windows and20ms hop. They are not exact physical switches or isolated internal tracker delays.',
            'Nominal round(input) witnesses do not reveal an internal tracker decision. Source law round(input)+Pitch was separately tested; no new law-defect claim follows.',
            'No20cent pass, timing/gain/polarity/frequency fit, normalization or sonic/listening-equivalence claim.']}
    write_json(args.output,summary)
    print(json.dumps({'output':str(args.output),'sha256':sha256(args.output),'bytes':args.output.stat().st_size,
        'full_curves_sha256':summary['private_full_curves_sha256'],
        'resolved_counts':{name:96-len(row['unresolved_indices']) for name,row in summary['observed'].items()},
        'native_reference':comparisons},indent=2))


if __name__ == '__main__':
    main()
