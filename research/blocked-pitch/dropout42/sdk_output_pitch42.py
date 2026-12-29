"""Independent actual-SDK output-periodicity comparison, bounded120seconds.

Plan first, then execute only its exact approved hash. Same development01..06
native44100 wet100 Deep House controls and complete padded SDK input. Output
YIN sees ONLY its fixed32..2200Hz search; expected0.5ratio is used afterwards.
No normalization/resampling/fitting, device action, CPU timing or audio retention.
"""
from pathlib import Path
import argparse
import collections
import importlib.util
import json
import math
import resource
import shutil
import sys
import time

import numpy as np
import dsp_lab.audio as audio_module
import dsp_lab.hosts as hosts_module
import dsp_lab.pitch as pitch_module
from dsp_lab.hosts import render_float32
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import write_json
from dsp_lab.workspace import audio_workspace

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('voxshift_output_pitch42_splice_helpers', HERE / 'diagnostic42_splice.py')
splice = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = splice
_spec.loader.exec_module(splice)
old = splice.old
require, identity, read_bound = old.require, old.identity, old.read_bound
OWN = splice.OWN
BASE_PLAN = OWN / 'splice-trace-plan01/plan.json'
BASE_RESULT = OWN / 'splice-trace-native01/result.json'
FIRST_RECORD = OWN / 'first-threshold-build01/result.json'
RATE, BLOCK, LIMIT = 44100, 128, 120.
POLICY = dict(rate=RATE, window_frames=3528, hop_frames=441, output_fmin=32., output_fmax=2200.,
    threshold=.15, rms_floor=1e-6, output_confidence_minimum=.90, expected_ratio_after_detection=.5,
    within_absolute_cents=[25., 100.], near_octave_absolute_cents_inclusive=[1050., 1350.],
    all_full_windows_both_channels=True, output_detector_uses_expected_target=False,
    output_active_dbfs_cutoff=None, no_fitting_or_offset=True, initial_source_clock_alignment_samples=0,
    ambiguity='Every multiple below-threshold candidate window counted separately; agreement counts are not passes',
    gaps='Reset adjacent comparison at any unqualified input/output; do not bridge',
    final_tail='Retain inconclusive unevaluated fragments; no short-window YIN',
    phase_limit_seconds=LIMIT, CPU_timing_scored=False)


def tools():
    return dict(base=old.tools(), pitch=identity(pitch_module.__file__), audio=identity(audio_module.__file__),
        hosts=identity(hosts_module.__file__))


def binding():
    base_id, base = splice.preflight(BASE_PLAN)
    previous_id, previous = read_bound(BASE_RESULT)
    first_id, first = read_bound(FIRST_RECORD)
    require(previous['status'] == 'six_development44100_diagnostics_complete' and previous['plan'] == base_id and
            first['status'] == 'actual_native_first_threshold_consumer_sdk_built_and_bound' and
            first['patch_sha256'] == '016b0a2a0756acb19c2a227ce440f46ef855c7ee7a2272778fffdfc99e13f8bc' and
            first['consumer_after_sha256'] == '7ebe931af0900527343e12ff1fd24ed3b631a51f3ead0737341c13e1e7e0b92e' and
            first['render_gate_hz'] == 110 and not first['public_tracker_default_changed'], 'Exact baseline/first selector SDK receipts required')
    candidate = {key: first['artifact'][key] for key in ('path', 'sha256', 'bytes')}
    roles = [dict(id='near-global', library=base['sdk_artifacts']['library']), dict(id='first-threshold', library=candidate)]
    for role in roles:
        require(identity(role['library']['path']) == role['library'], 'Actual SDK library changed')
    return dict(schema='voxshift-dropout42-actual-sdk-output-pitch-plan-v1', recipe=identity(__file__),
        tools=tools(), base_plan=base_id, baseline_result=previous_id, first_sdk_record=first_id,
        helper=identity(HERE / 'diagnostic42_splice.py'), roles=roles, observer=base['sdk_artifacts']['probe'],
        clips=base['clips'], controls=splice.physical(), input_reference=base['input_pitch_reference'], policy=POLICY,
        expected_baseline_output_hashes={c['id']: c['sdk_output_sha256'] for c in previous['cases']},
        expected_normalized_controls={c['id']: c['sdk_metadata']['normalized_controls'] for c in previous['cases']},
        transport=base['transport'], original_prefix_analysis=True, framing_output_included_in_capture_hash=True,
        excluded_file_ids=['splice-07', 'splice-08'], reserved_media_opened=False,
        repo_retention='Generic IDs, hashes, aggregate coverage/reasons/alternatives/cents only; no audio/window sequences/curves',
        claim='Descriptive output periodicity relative to qualified input-window periodicity, not true F0/listening acceptance',
        SDK_artifacts_root_owned=True, device_action=False)


def before_deadline(started):
    remaining = LIMIT - (time.monotonic() - started)
    require(remaining > 0., 'Declared120second analysis guard exhausted; incomplete cells are not passes')
    return remaining


def new_channel():
    return dict(counts=collections.Counter(), output_reasons=collections.Counter(),
        candidate_counts=collections.Counter(), paired_cents=[], unique_candidate_cents=[], multiple_candidate_cents=[],
        previous_pair=None)


def analyze(output, clip, groups, started):
    channels = {}
    for channel in (0, 1):
        state = new_channel(); counts = state['counts']
        for row in sorted(groups[(clip['id'], channel)], key=lambda item: item['window_index']):
            before_deadline(started)
            counts['all_reference_records'] += 1
            if row['kind'] == 'final_tail':
                counts['inconclusive_unevaluated_tail_records'] += 1
                counts['inconclusive_unevaluated_tail_frames'] += row['frames']
                state['previous_pair'] = None
                continue
            first, stop = row['start_frame'], row['stop_frame']
            require(stop - first == 3528 and stop <= clip['frames'], 'Exact original-prefix full support required')
            # Independent detector first: no reference/target enters this call.
            observed = yin_f0(output[first:stop, channel], RATE, fmin=32., fmax=2200., threshold=.15, rms_floor=1e-6)
            before_deadline(started)
            counts['all_full_windows_output_yin_evaluated'] += 1
            state['output_reasons'][observed['reason']] += 1
            alternatives = len(observed['candidates'])
            state['candidate_counts'][str(alternatives)] += 1
            counts['output_multiple_belowthreshold_candidates'] += int(alternatives > 1)
            output_voiced = observed['voiced'] is True
            counts['output_voiced'] += int(output_voiced)
            hz, confidence = observed['frequency_hz'], observed['confidence']
            output_qualified = bool(output_voiced and type(hz) in (int, float) and math.isfinite(hz) and hz > 0. and
                type(confidence) in (int, float) and math.isfinite(confidence) and confidence >= .90)
            counts['output_qualified'] += int(output_qualified)
            counts['output_inconclusive'] += int(not output_qualified)
            counts['output_voiced_below090_confidence'] += int(output_voiced and not output_qualified)
            input_qualified = row['classification'] == 'high_confidence_active_periodicity'
            counts['input_qualified'] += int(input_qualified)
            counts['input_inconclusive'] += int(not input_qualified)
            category = 'both_qualified' if input_qualified and output_qualified else 'input_only' if input_qualified else 'output_only' if output_qualified else 'neither_qualified'
            counts[category] += 1
            if input_qualified and output_qualified:
                source_hz = row['frequency_hz']
                require(row['yin_voiced'] and row['active_input'] and row['confidence'] >= .90 and
                        math.isfinite(source_hz) and source_hz > 0., 'Qualified input label contradicts reference policy')
                # Expected ratio is applied only after independent detection.
                cents = 1200. * math.log2(hz / (source_hz * .5))
                state['paired_cents'].append(cents)
                (state['multiple_candidate_cents'] if alternatives > 1 else state['unique_candidate_cents']).append(cents)
                counts['both_qualified_multiple_candidates'] += int(alternatives > 1)
                counts['both_qualified_unique_candidate'] += int(alternatives == 1)
                counts['within25_cents_descriptive'] += int(abs(cents) <= 25.)
                counts['within100_cents_descriptive'] += int(abs(cents) <= 100.)
                counts['outside100_cents_descriptive'] += int(abs(cents) > 100.)
                counts['near_minus1200_cents'] += int(-1350. <= cents <= -1050.)
                counts['near_plus1200_cents'] += int(1050. <= cents <= 1350.)
                previous = state['previous_pair']
                if previous is not None:
                    require(previous[0] + 1 == row['window_index'], 'Adjacent comparison must not bridge a gap')
                    delta = cents - previous[1]
                    counts['adjacent_both_qualified_pairs'] += 1
                    counts['adjacent_ratio_jump_at_least600c'] += int(abs(delta) >= 600.)
                    counts['adjacent_ratio_jump_near_octave'] += int(1050. <= abs(delta) <= 1350.)
                else:
                    counts['both_qualified_sequence_starts'] += 1
                state['previous_pair'] = (row['window_index'], cents)
            else:
                counts['paired_sequence_gap_resets'] += int(state['previous_pair'] is not None)
                state['previous_pair'] = None
            del observed
        expected = (clip['frames'] - 3528) // 441 + 1
        require(counts['all_full_windows_output_yin_evaluated'] == expected and
                sum(counts[name] for name in ('both_qualified', 'input_only', 'output_only', 'neither_qualified')) == expected,
                'All full windows/qualification cells must be accounted; no silent skips')
        channels[str(channel)] = dict(counts=dict(counts), output_yin_reasons=dict(state['output_reasons']),
            belowthreshold_candidate_count_histogram=dict(state['candidate_counts']),
            both_qualified_signed_cents=old.distribution(state['paired_cents']),
            both_qualified_absolute_cents=old.distribution(np.abs(state['paired_cents'])),
            unique_candidate_signed_cents=old.distribution(state['unique_candidate_cents']),
            multiple_candidate_signed_cents=old.distribution(state['multiple_candidate_cents']),
            agreement_is_not_a_pass=True, ground_truth=False)
    return channels


def execute(args):
    plan_id, plan = read_bound(args.plan)
    require(plan_id['sha256'] == args.approved_plan_sha256 and binding() == plan, 'Exact frozen plan hash/source required before execution')
    out = old.output(args.output)
    result = dict(schema='voxshift-dropout42-actual-sdk-output-pitch-result-v1', status='started', plan=plan_id,
        cases=[], all_windows_accounted=False, no_audio_retained=True, no_dense_rows_or_curves_retained=True,
        device_action=False, CPU_timing_scored=False, expected_target_passed_to_output_detector=False)
    started = time.monotonic(); old_core = resource.getrlimit(resource.RLIMIT_CORE)
    scratch = None
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, old_core[1]))
        groups = splice._splice_reference_groups(plan['input_reference']); records = splice.records()
        for clip in plan['clips']:
            before_deadline(started)
            source, warning_count = splice.decode(records[clip['id']])
            require(old.decoded_hash(source) == clip['decoded_f32_sha256'], 'Decoded original changed')
            transport = np.pad(source, ((0, clip['padding_frames']), (0, 0)))
            for role in plan['roles']:
                before_deadline(started)
                row = dict(id=clip['id'], role=role['id'], status='started', original_frames=clip['frames'],
                    framing_zero_frames=clip['padding_frames'], decode_warning_count=warning_count)
                result['cases'].append(row); write_json(out / 'result.json', result)
                with audio_workspace() as scratch:
                    meta_path = scratch / 'metadata.json'; c = plan['controls']
                    argv = [plan['observer']['path'], role['library']['path'], str(RATE), str(BLOCK), str(meta_path),
                        str(c['Pitch']), str(c['Formant']), '0', str(c['Drive']), str(c['Mode']), str(c['Mix']),
                        str(c['Bypass']), str(c['Link']), str(c['Output'])]
                    output = render_float32(argv, transport, timeout=before_deadline(started))
                    meta = json.loads(meta_path.read_text())
                    require(output.shape == transport.shape and meta['rate'] == RATE and meta['block'] == BLOCK and
                            meta['frames'] == len(transport) and meta['latency_samples'] == 0 and meta['timed'] is False and
                            meta['fp_environment']['all_observed_round_to_nearest'] and
                            meta['fp_environment']['observed_caller_fpcr_preserved'], 'Actual SDK source-clock/FP/transport contract differs')
                    require(np.asarray(meta['normalized_controls'], dtype='<f4').tobytes() ==
                            np.asarray(plan['expected_normalized_controls'][clip['id']], dtype='<f4').tobytes(),
                            'Actual accepted normalized controls differ from frozen wet100 cohort')
                    pcm_hash = old.decoded_hash(output)
                    if role['id'] == 'near-global':
                        require(pcm_hash == plan['expected_baseline_output_hashes'][clip['id']], 'Frozen same-control baseline SDK PCM changed')
                    row.update(complete_padded_output_sha256=pcm_hash, original_prefix=splice.audio_scalars(output[:clip['frames']]),
                        framing_suffix=splice.audio_scalars(output[clip['frames']:]) if clip['padding_frames'] else dict(frames=0),
                        normalized_controls=meta['normalized_controls'], fp_environment=meta['fp_environment'])
                    row['channels'] = analyze(output[:clip['frames']], clip, groups, started)
                    del output
                row.update(status='complete', owned_case_workspace_removed=not scratch.exists())
                write_json(out / 'result.json', result)
            del source, transport
        require(len(result['cases']) == 12 and binding() == plan, 'Complete unchanged two-role/six-source cohort required')
        before_deadline(started)
        result.update(status='all_actual_sdk_output_pitch_windows_complete', all_windows_accounted=True)
    except BaseException as error:
        result.update(status='failure_or_guard_exhaustion_retained_no_pass', error_type=type(error).__name__)
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE, old_core)
        if result['cases'] and result['cases'][-1]['status'] == 'started':
            result['cases'][-1]['owned_case_workspace_removed'] = scratch is None or not scratch.exists()
        result.update(analysis_guard_elapsed_seconds=time.monotonic()-started,
            root_owned_sdk_artifacts_unchanged=all(identity(role['library']['path']) == role['library'] for role in plan['roles']) and
                identity(plan['observer']['path']) == plan['observer'], root_owned_sdk_artifacts_deleted=False)
        write_json(out / 'result.json', result)


def main():
    parser = argparse.ArgumentParser(description=__doc__); sub = parser.add_subparsers(dest='phase', required=True)
    first = sub.add_parser('prepare'); first.add_argument('--output', type=Path, required=True)
    second = sub.add_parser('run')
    for name in ('plan', 'output'): second.add_argument('--' + name, type=Path, required=True)
    second.add_argument('--approved-plan-sha256', required=True)
    args = parser.parse_args()
    if args.phase == 'prepare':
        plan = binding(); out = old.output(args.output)
        shutil.copyfile(__file__, out / Path(__file__).name)
        write_json(out / 'plan.json', plan)
        print(json.dumps(dict(status='frozen_before_any_output_capture', plan=identity(out / 'plan.json'))))
    else:
        execute(args)


if __name__ == '__main__': main()
