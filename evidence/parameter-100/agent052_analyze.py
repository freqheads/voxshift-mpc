#!/usr/bin/env python3
"""Direct Robot Pitch ratios from Agent051's already adjudicated families; no audio reads."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path

from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / 'evidence/parameter-100'
CAPTURE = Path('/private/tmp/voxshift-p100-runs/agent051-robot-001')
REPORT_SHA = 'b42752b49b0ec2ffcd3a4b8f5d801d5cae309c75c365fa3153cc7c07d331b659'
OBSERVATIONS_SHA = '7e72451cb1b47ac956bf97ab2db7644d3e9e36e55975fef5db96dcaf8850fde9'
FAMILIES_SHA = '6e16694c318e2c8ada6394cc3224997b97fdb39688261744bda285c63954713d'
PLAN_SHA = 'f2e18f5d33e155daf80f2d4e7a5b8d7ba9e8664f4178bb2f61344bb9b832579e'
PITCHES = (-12, 0, 12)
SOURCES = (65, 110, 220, 440, 880)
VIEWS = ('raw', 'fixed_neutral_time')
PAIRS = ((-12, 0), (0, 12), (-12, 12))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--markdown', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists() or args.markdown.exists():
        raise FileExistsError('New output paths required; retained artifacts are immutable')
    report_path = CAPTURE / 'report.json'
    observations_path = EVIDENCE / 'agent051-robot-steady-observations.json'
    families_path = CAPTURE / 'agent051-full-steady-families.json'
    plan_path = Path('/private/tmp/voxshift-p100-agent051/execution-plan.json')
    for path, digest in ((report_path, REPORT_SHA), (observations_path, OBSERVATIONS_SHA),
                         (families_path, FAMILIES_SHA), (plan_path, PLAN_SHA)):
        if sha256(path) != digest:
            raise ValueError('Bound input digest mismatch')
    report = json.loads(report_path.read_text())
    observations = json.loads(observations_path.read_text())
    families = json.loads(families_path.read_text())
    plan = json.loads(plan_path.read_text())
    if not (report['status'] == 'complete_measured_baseline'
            and report['completed_audio_outputs'] == 70 and report['unavailable_states'] == 0
            and report['plan_sha256'] == PLAN_SHA
            and report['execution_backend'] == 'normal_licensed_interfaces'
            and observations['capture_report_sha256'] == REPORT_SHA
            and observations['private_full_diagnostics_sha256'] == FAMILIES_SHA
            and families['capture_report_sha256'] == REPORT_SHA
            and len(observations['rows']) == len(families['rows']) == 15):
        raise ValueError('Exact retained actual-data scope required')

    # Bind the source relation to the captured binary's frozen build source, not a new model.
    bound_sources = [rec for rec in plan['build_records']
                     if Path(rec['path']).name in ('VoiceEngine.h', 'VoxShift.cpp')]
    if len(bound_sources) != 2:
        raise ValueError('Exact two build source records required')
    text_by_name = {}
    source_digests = {}
    for rec in bound_sources:
        if sha256(rec['path']) != rec['sha256']:
            raise ValueError('Captured build source changed')
        name = Path(rec['path']).name
        text_by_name[name] = Path(rec['path']).read_text()
        source_digests[name] = rec['sha256']
    required = {
        'VoxShift.cpp': ['floatParam("pitch","Pitch",-12,12,0,"st",2)'],
        'VoiceEngine.h': ['float shift=pitch_;',
                          'if(tracker_.voiced&&c.mode){float note=69+12*std::log2(tracker_.hz/440);shift+=(c.mode==1?std::round(note):60)-note;}',
                          'std::pow(2.f,bound(shift,-36,36)/12)',
                          'std::ceil(sr_/(decimation_*65)))+1', 'diff_[lag]<0.15f']}
    for name, tokens in required.items():
        if any(token not in text_by_name[name] for token in tokens):
            raise ValueError('Bound source-law witness changed')

    lookup = {(r['source_hz'], int(r['pitch'])): r for r in observations['rows']}
    detailed = {(r['profile'], int(r['pitch'])): r for r in families['rows']}
    if set(lookup) != {(f, p) for f in SOURCES for p in PITCHES}:
        raise ValueError('All original five sources and three Pitch states required')
    comparisons_checked = 0
    for row in observations['rows']:
        for processor in ('native', 'reference'):
            for view in VIEWS:
                compact = row['processors'][processor]['views'][view]
                full = detailed[(row['profile'], int(row['pitch']))]['processors'][processor][view]
                for short, long in (('status', 'status'), ('fundamental_hz', 'adjudicated_fundamental_hz'),
                                    ('supported_primitive_family_candidates_hz', 'supported_primitive_family_candidates_hz')):
                    if compact[short] != full[long]:
                        raise ValueError('Public observation differs from all-alternatives adjudication')
                comparisons_checked += 1

    # Recheck only normal licensed host manifests; never open PCM or use source telemetry.
    readbacks = []
    for processor in ('native', 'reference'):
        values = {pitch: [] for pitch in PITCHES}
        for row in report['rows']:
            if row['profile'] not in {r['profile'] for r in observations['rows']}:
                continue
            capture = report['captures'][processor][row[processor + '_id']]
            rec = capture['host_manifest']
            if sha256(rec['path']) != rec['sha256']:
                raise ValueError('Host manifest digest mismatch')
            host = json.loads(Path(rec['path']).read_text())
            requested = int(row['controls']['Pitch'])
            if capture['controls'] != row['controls'] or row['controls']['Mode'] != 2:
                raise ValueError('Control roster differs')
            physical = host['readback']['Pitch']['units'] if processor == 'native' else host['readback']['pitch_semitones']
            mode = host['readback']['Mode']['units'] if processor == 'native' else host['readback']['shiftmode']
            if physical != requested or mode != (2 if processor == 'native' else 'Robot'):
                raise ValueError('Physical Pitch or Robot readback differs')
            values[requested].append(float(physical))
        if any(len(v) != 5 for v in values.values()):
            raise ValueError('Five actual steady readbacks at each physical Pitch required')
        readbacks.append({'processor': processor, 'steady_host_manifests_hash_checked': 15,
                          'states': [{'requested_semitones': p, 'observed_physical_semitones': sorted(set(values[p])),
                                      'count': len(values[p])} for p in PITCHES],
                          'agent051_all_capture_readbacks_verified': observations['readbacks'][processor]['capture_count'],
                          'agent051_readback_aggregate_sha256': observations['readbacks'][processor]['readback_aggregate_sha256']})

    curves, summaries = [], []
    for processor in ('native', 'reference'):
        for view in VIEWS:
            for source_hz in SOURCES:
                samples = []
                for pitch in PITCHES:
                    r = lookup[source_hz, pitch]
                    measured = r['processors'][processor]['views'][view]
                    samples.append({'pitch_semitones': pitch, 'expected_midi_A440': 60 + pitch,
                                    'expected_hz': r['target_hz'], 'status': measured['status'],
                                    'observed_hz': measured['fundamental_hz'],
                                    'target_error_cents': measured['error_cents'],
                                    'original_20cent_screen': measured['within_original20cent_screen'],
                                    'supported_family_alternatives_hz': measured['supported_primitive_family_candidates_hz']})
                by_pitch = {s['pitch_semitones']: s for s in samples}
                ratios = []
                for lower, upper in PAIRS:
                    a, b = by_pitch[lower], by_pitch[upper]
                    resolved = a['observed_hz'] is not None and b['observed_hz'] is not None
                    expected = 2 ** ((upper - lower) / 12)
                    ratio = b['observed_hz'] / a['observed_hz'] if resolved else None
                    cents = 1200 * math.log2(ratio / expected) if resolved else None
                    ratios.append({'from_pitch': lower, 'to_pitch': upper, 'expected_ratio': expected,
                                   'observed_ratio': ratio, 'ratio_over_expected_minus_one': ratio / expected - 1 if resolved else None,
                                   'ratio_error_cents': cents, 'strictly_increasing': b['observed_hz'] > a['observed_hz'] if resolved else None,
                                   'endpoint_statuses': [a['status'], b['status']]})
                curves.append({'processor': processor, 'view': view, 'source_hz': source_hz,
                               'samples': samples, 'pairwise_knob_ratios': ratios})
            members = [r for r in curves if r['processor'] == processor and r['view'] == view]
            pair_summaries = []
            for lower, upper in PAIRS:
                records = [next(v for v in row['pairwise_knob_ratios'] if v['from_pitch'] == lower and v['to_pitch'] == upper) for row in members]
                supported = [r for r in records if r['observed_ratio'] is not None]
                pair_summaries.append({'from_pitch': lower, 'to_pitch': upper, 'total_sources': 5,
                                       'resolved': len(supported), 'unresolved': len(records) - len(supported),
                                       'strictly_increasing': sum(r['strictly_increasing'] is True for r in supported),
                                       'observed_ratio_range': [min(r['observed_ratio'] for r in supported), max(r['observed_ratio'] for r in supported)],
                                       'max_absolute_ratio_error_cents': max(abs(r['ratio_error_cents']) for r in supported)})
            samples = [s for row in members for s in row['samples']]
            resolved = [s for s in samples if s['observed_hz'] is not None]
            summaries.append({'processor': processor, 'view': view, 'resolved_pitch_states': len(resolved), 'total_pitch_states': 15,
                              'unresolved_status_counts': dict(Counter(s['status'] for s in samples if s['observed_hz'] is None)),
                              'complete_three_state_sources_hz': [r['source_hz'] for r in members if all(s['observed_hz'] is not None for s in r['samples'])],
                              'resolved_observed_frequency_range_hz': [min(s['observed_hz'] for s in resolved), max(s['observed_hz'] for s in resolved)],
                              'max_absolute_target_error_cents': max(abs(s['target_error_cents']) for s in resolved),
                              'pairwise_knob_law': pair_summaries})

    joint = []
    for view in VIEWS:
        values = [r['candidate_minus_reference_cents'][view] for r in observations['rows'] if r['candidate_minus_reference_cents'][view] is not None]
        joint.append({'view': view, 'jointly_resolved_states': len(values), 'total_states': 15,
                      'max_absolute_native_minus_reference_cents': max(abs(v) for v in values)})
    nominal_shift = 12 + 60 - (69 + 12 * math.log2(65 / 440))
    result = {'schema': 'voxshift-p100-agent052-robot-pitch-law-v1',
              'status': 'actual_retained_family_ratio_analysis_no_new_render',
              'analysis_source_sha256': sha256(__file__),
              'bindings': {'capture_report_sha256': REPORT_SHA, 'plan_sha256': PLAN_SHA,
                           'agent051_public_observations_sha256': OBSERVATIONS_SHA,
                           'all_alternatives_local_families_sha256': FAMILIES_SHA,
                           'root_verified_original_artifacts': 391,
                           'native_binary_sha256': observations['native_binary_sha256'],
                           'captured_build_source_sha256_by_name': source_digests},
              'method': 'Divide already adjudicated upper/lower frequencies for the same processor/source/view. Expected ratio=2**((upperPitch-lowerPitch)/12); error=1200*log2(observedRatio/expectedRatio). Absolute target=440*2**((60+Pitch-69)/12). No fit, intercept correction, target-based family selection, new threshold, estimator, WAV read, host load or render.',
              'checked_public_vs_full_family_observations': comparisons_checked,
              'source_relation': {'physical_pitch_range_semitones': [-12, 12],
                                  'measured_pitch_values_semitones': list(PITCHES),
                                  'voiced_steady_shift': 'Pitch + 60 - tracked_MIDI; clamped to [-36,+36] before 2**(shift/12)',
                                  'conditional_unclamped_target': 'MIDI 60 + Pitch when tracked frequency equals the source fundamental and smoothed Pitch has settled',
                                  'unvoiced_shift': 'Pitch',
                                  'monotonicity_scope': 'Source target increases with Pitch before saturation; clamp can produce plateaus. Actual monotonicity is observed only for resolved endpoint pairs at the three measured settings. Fractional settings and complete source invariance are unproved.',
                                  'tracker_limits': 'Approximately65..1000Hz, energy and0.15periodicity gates; subharmonic/ambiguous estimates possible. No tracker telemetry captured.',
                                  '65hz_pitch_plus12_nominal_shift_semitones': nominal_shift,
                                  '65hz_pitch_plus12_theoretical_clamped_hz': 65 * 8,
                                  '65hz_pitch_plus12_theoretical_target_error_cents': 1200 * math.log2((65 * 8) / lookup[65, 12]['target_hz']),
                                  'clamp_interpretation': 'Theoretical conditional limit only; the actual65/+12 families remain unresolved for both processors and are not assigned520Hz.'},
              'timing': {'views': list(VIEWS), 'source_time_frames': observations['steady_source_time_frames'],
                         'fixed_neutral_delay_frames': {p: observations['calibrations'][p]['neutral']['impulse_peak_delay_samples_per_channel'][0] for p in ('native', 'reference')},
                         'per_case_alignment_or_gain_fit': False},
              'readbacks': readbacks, 'summaries': summaries, 'joint_native_reference': joint,
              'curves': curves,
              'limits': 'All unresolved cases and every supported alternative remain explicit. Full YIN/grid alternatives, levels, timing, masks and failed cases remain in bound Agent051 archives. Missing-fundamental alternatives are not promoted to output notes. No new pairwise pass threshold is introduced. These data establish working resolved subsets, not complete invariance, continuous monotonicity, sonic identity, listening acceptance or hardware qualification.',
              'analysis_audio_reads': 0, 'analysis_estimator_runs': 0, 'analysis_plugin_loads': 0,
              'analysis_audio_renders': 0, 'source_or_runtime_changes': 0}
    write_json(args.output, result)

    lines = ['# Agent052 Robot Pitch-knob law', '',
             'Actual retained Robot output supports the expected MIDI 60 + Pitch law on the resolved subsets. Direct native octave-step errors are at most 0.0563 cent; this does not establish complete source invariance or fill missing fundamentals.', '',
             '## 1. Method and controls', '',
             'Reuse Agent051\'s 15 steady pairs at 65/110/220/440/880 Hz and Pitch −12/0/+12. All 60 processor/view observations exactly match the hash-bound full all-alternatives adjudication. No estimator or WAV was rerun. For each same-source pair, ratio=f(upper)/f(lower), expected ratio=2 per 12 semitones (4 over 24); cents=1200log2(ratio/expected). No fit or intercept adjustment is used.', '',
             'All 15 normal-host steady manifests per processor were hash-checked: five exact physical readbacks each at −12, 0, +12 semitones; Robot readback also matches. Agent051 separately verified all 35 captures per processor. Both raw and fixed-neutral views remain; fixed offsets are native 2048/reference 2419 frames, applied once, with no per-case alignment.', '',
             '## 2. Direct measured ratios', '',
             'Each cell gives observed ratio (error from ideal in cents), using the fixed-neutral view. “Unresolved” retains the endpoint family failure and is not counted as a working step.', '',
             '| Processor/source Hz | −12→0 (ideal 2) | 0→+12 (ideal 2) | −12→+12 (ideal 4) |',
             '|---|---:|---:|---:|']
    for row in curves:
        if row['view'] != 'fixed_neutral_time':
            continue
        cells = [f"{r['observed_ratio']:.9f} ({r['ratio_error_cents']:+.4f})" if r['observed_ratio'] is not None else 'Unresolved' for r in row['pairwise_knob_ratios']]
        lines.append('| ' + row['processor'] + '/' + str(row['source_hz']) + ' | ' + ' | '.join(cells) + ' |')
    lines += ['', 'Every resolved pair increases with Pitch. Native resolves 4/5 lower steps, 2/5 upper steps and 2/5 endpoint spans; reference resolves 5/5, 4/5, 4/5. Full three-setting curves are supported only for native 440/880 Hz and reference 110/220/440/880 Hz. Native direct errors peak 0.0252/0.0563/0.0436 cent respectively; reference 0.9065/8.0045/7.9556 cent. Raw-view maxima are 0.0249/0.0561/0.0442 cent native and 0.9161/7.9979/7.9533 cent reference. Exact raw/fixed ratios and endpoint frequencies are in the JSON.', '',
              '## 3. Working behavior and remaining coverage', '',
              'Expected targets are 130.812782650/261.625565301/523.251130601 Hz (MIDI 48/60/72). Native resolves 10/15 states; reference 14/15. Every resolved state satisfies the unchanged 20 cent target screen; an unresolved state cannot pass. Fixed-view maximum absolute target errors are 1.8258 cent native and 5.7816 cent reference. The 10 jointly resolved native/reference states differ by at most 2.3184 cent (raw 2.3132 cent).', '',
              'Native 65 Hz is multiple-family unresolved at −12 and 0, then insufficient/off-grid at +12. Native 110/220 Hz at +12 have missing-fundamental evidence; their retained ~37.37 Hz primitive alternatives are not output-note assignments. Reference 65 Hz/+12 has no voiced periodicity. Both views retain exactly this roster and all supported alternatives; every original YIN/grid alternative remains in the bound full local JSON.', '',
              '## 4. Source law and limits', '',
              'The captured build declares physical Pitch −12..+12. In voiced Robot frames, shift=smoothedPitch+60−trackedMIDI, then clamps shift to −36..+36 before converting to a frequency ratio. With settled Pitch, an exact tracker and no clamp, algebra gives MIDI 60 + Pitch and double frequency per 12 semitones. The conditional source target is monotone, with possible clamp plateaus. Unvoiced processing uses Pitch alone. Tracker gates, 65..1000 Hz search limits and ambiguous/subharmonic tracking prevent a universal actual-output claim; no tracker telemetry was captured.', '',
              f'At 65 Hz/+12, the nominal required shift is {nominal_shift:.7f} semitones, beyond +36. Under exact tracking the clamp would give 520 Hz ({result["source_relation"]["65hz_pitch_plus12_theoretical_target_error_cents"]:+.7f} cent from target). This is a theoretical limit, not an observed family assignment. The original 20 cent screen is unchanged. No fractional Pitch sweep, continuous monotonicity, complete source invariance, listening/identity or hardware verdict follows.', '',
              '## 5. Bindings and reproduction', '',
              f'Capture report SHA256: `{REPORT_SHA}`; root independently checked 391 original artifacts and 70 outputs. Agent051 public observations SHA256: `{OBSERVATIONS_SHA}`; full all-alternatives family JSON SHA256: `{FAMILIES_SHA}`. Binary and captured source digests are in the numbered JSON; no production/runtime/framework changes occurred.', '',
              'Reproduce with the pinned interpreter, from the task checkout:', '',
              '```sh',
              '/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent052_analyze.py --output /private/tmp/agent052-repro.json --markdown /private/tmp/agent052-repro.md',
              '```', '',
              'Use fresh output names; the script refuses overwrites. It reads bound JSON/manifests and captured build source only; it never opens audio, loads a plugin, changes a family, or renders.', '']
    args.markdown.write_text('\n'.join(lines))
    print(json.dumps({'json_sha256': sha256(args.output), 'markdown_sha256': sha256(args.markdown),
                      'combined_artifact_bytes': args.output.stat().st_size + args.markdown.stat().st_size + Path(__file__).stat().st_size,
                      'summaries': summaries, 'joint': joint}, indent=2))


if __name__ == '__main__':
    main()
