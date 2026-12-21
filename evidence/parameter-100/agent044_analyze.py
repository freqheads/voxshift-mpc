#!/usr/bin/env python3
"""Interpret the six prospectively declared Quantize states; never host audio."""
import argparse
import copy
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


def target_error(observed, intended):
    return 1200 * math.log2(observed / intended) if observed is not None else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--plan-sha', required=True)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--report-sha', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    plan = core.read(core.checked_file({'path': str(args.plan), 'sha256': args.plan_sha}))
    report = core.read(core.checked_file({'path': str(args.report), 'sha256': args.report_sha}))
    if (report['status'] != 'complete_measured_baseline' or report['plan_sha256'] != args.plan_sha
            or report['execution_backend'] != 'normal_licensed_interfaces'
            or report['completed_audio_outputs'] != 22 or report['unavailable_states'] != 0
            or report['auxiliary_outputs_executed_by_this_driver'] != 0):
        raise ValueError('Require the complete exact22-output normal capture report')
    for record in [plan['protocol'], plan['preparation_source'], *plan['source_records'],
                   *plan['analysis_source_records']]:
        core.checked_file(record)
    policy = plan['policy']
    hypothesis_by_key = {(row['profile'], row['pitch_semitones']): row
                         for row in plan['prospective_hypotheses']}
    if len(hypothesis_by_key) != 6 or len(report['rows']) != 6:
        raise ValueError('Exact six prospective states required')
    diagnostics = {'private': True, 'capture_report_sha256': args.report_sha,
                   'plan_sha256': args.plan_sha, 'rows': []}
    output_rows = []
    for tag in report['rows']:
        if tag['status'] != 'measured':
            raise ValueError('Every declared sonic row must be measured')
        hypothesis = hypothesis_by_key[(tag['profile'], tag['controls']['Pitch'])]
        detailed = {'id': tag['id'], 'controls': tag['controls'], 'hypotheses': hypothesis,
                    'processors': {}}
        public = {'profile': tag['profile'], 'controls': tag['controls'],
                  'hypotheses': hypothesis, 'processors': {}, 'comparisons': {}}
        for processor, key in (('reference', 'reference_id'), ('native', 'native_id')):
            capture = report['captures'][processor][tag[key]]
            if (capture['status'] != 'captured' or capture['controls'] != tag['controls']
                    or not capture['audio_retained']
                    or not capture['independent_second_read_and_feature_recomputation']):
                raise ValueError('Complete matching retained capture required')
            for name in ('output', 'manifest', 'host_manifest', 'config', 'measurement'):
                core.checked_file(capture[name])
            audio = read_float32_stereo(core.checked_file(capture['output']), policy['sample_rate'])
            measured = core.read(core.checked_file(capture['measurement']))
            delay = report['calibrations'][processor]['neutral']['impulse_peak_delay_samples_per_channel'][0]
            recomputed = {name: features.measure_audio(audio, tag['profile'], policy, offset)
                          for name, offset in (('raw', 0), ('fixed_neutral_time', delay))}
            if measured != recomputed:
                raise ValueError('Independent analyzer PCM reread/core feature recomputation differs')
            detailed['processors'][processor] = {'measurement': measured, 'views': {}}
            public['processors'][processor] = {'reported_latency_samples': capture['reported_latency_samples'],
                'full_raw_levels_and_timing': measured['raw']['full'], 'views': {}}
            for view in ('raw', 'fixed_neutral_time'):
                windows = measured[view]['windows']
                if len(windows) != 1:
                    raise ValueError('Exact stationary window required')
                window = windows[0]
                params = dict(audio=audio, sample_rate=policy['sample_rate'],
                    pitch_observation=window['pitch'], start_frame=window['observed_frames'][0],
                    stop_frame=window['observed_frames'][1], channel=0)
                source_hz = hypothesis['source_intended_round_input_then_add_pitch_hz']
                alternative_hz = hypothesis['alternative_add_pitch_then_round_hz']
                source = families.measure_pitch_family(**params, intended_frequency_hz=source_hz)
                alternative = families.measure_pitch_family(**params, intended_frequency_hz=alternative_hz)
                source_observed = {k:v for k,v in source.items() if k != 'intended_grid_witness'}
                alternative_observed = {k:v for k,v in alternative.items() if k != 'intended_grid_witness'}
                if source_observed != alternative_observed:
                    raise ValueError('Target witnesses altered observed family interpretation')
                fundamental = source['adjudicated_fundamental_hz']
                source_error = target_error(fundamental, source_hz)
                alternative_error = target_error(fundamental, alternative_hz)
                detail = {'observed_family': source_observed,
                          'source_intended_grid_witness': source['intended_grid_witness'],
                          'alternative_grid_witness': alternative['intended_grid_witness']}
                compact = {'source_time_frames': window['source_time_frames'],
                    'observed_frames': window['observed_frames'],
                    'neutral_delay_added_frames': measured[view]['measured_neutral_delay_added_frames'],
                    'rms_per_channel': window['rms_per_channel'],
                    'band_mean_power_dbfs': window['band_mean_power_dbfs'],
                    'family_status': source['status'], 'adjudicated_fundamental_hz': fundamental,
                    'supported_primitive_family_candidates_hz': source['supported_primitive_family_candidates_hz'],
                    'all_yin_candidates': source['yin_observation']['candidates'],
                    'dominant_spectral_partials': source['yin_observation']['dominant_spectral_partials'],
                    'candidate_grids': [{k:g[k] for k in ('frequency_hz','status',
                        'prominent_index_gcd','fundamental_prominent','primitive_family_supported',
                        'matched_retained_spectral_power_fraction',
                        'weighted_spectral_grid_rms_residual_bins','prominent_harmonic_indices',
                        'raw_odd_minus_even_db')} for g in source['all_yin_candidate_grids']],
                    'source_intended_error_cents': source_error,
                    'alternative_error_cents': alternative_error,
                    'source_intended_within_original20cent_screen':
                        abs(source_error) <= 20 if source_error is not None else None,
                    'alternative_within_same20cent_descriptive_screen':
                        abs(alternative_error) <= 20 if alternative_error is not None else None,
                    'screen_role': 'Source intended control screen; alternative and reference outcomes descriptive. Unresolved remains null.',
                }
                detailed['processors'][processor]['views'][view] = detail
                public['processors'][processor]['views'][view] = compact
        for view in ('raw', 'fixed_neutral_time'):
            reference = detailed['processors']['reference']['views'][view]['observed_family']
            native = detailed['processors']['native']['views'][view]['observed_family']
            # The comparator requires the complete family schema, including a separate witness.
            reference = {**reference, 'intended_grid_witness': None}
            native = {**native, 'intended_grid_witness': None}
            compared = families.compare_pitch_families(reference, native)
            public['comparisons'][view] = {k:compared[k] for k in
                ('candidate_minus_reference_cents', 'status', 'acceptance')}
        diagnostics['rows'].append(detailed)
        output_rows.append(public)
    calibrations = {processor: {name: {key:capture[key] for key in
        ('impulse_peak_delay_samples_per_channel', 'peak_per_channel', 'reported_latency_samples')}
        for name, capture in contexts.items()} for processor, contexts in report['calibrations'].items()}
    diagnostics_path = args.report.parent / 'agent044-full-family-diagnostics.json'
    if diagnostics_path.exists():
        raise FileExistsError(diagnostics_path)
    write_json(diagnostics_path, diagnostics)
    summary = {'schema': 'voxshift-p100-quantize-order-observations-v1',
        'status': 'verified_actual_retained_audio_no_new_render',
        'plan_sha256': args.plan_sha, 'capture_report_sha256': args.report_sha,
        'analysis_source_sha256': sha256(__file__), 'family_helper_sha256': sha256(families.__file__),
        'protocol_sha256': plan['protocol']['sha256'],
        'native_binary_sha256': plan['native_binary']['sha256'],
        'host_loads_by_analysis': 0, 'audio_renders_by_analysis': 0,
        'captured_outputs': report['completed_audio_outputs'], 'sonic_pairs': len(output_rows),
        'calibrations': calibrations, 'family_policy': copy.deepcopy(families.POLICY),
        'stationary_source_intended_abs_cents_screen': 20,
        'alignment_gain_frequency_policy': 'Original complete audio; raw and one neutral-delay fixed view. No per-case alignment, output normalization, gain/polarity/frequency fit or target-guided family selection.',
        'rows': output_rows,
        'limits': 'Six synthetic stationary Quantize states; source-intended and alternative order targets are separate from measured fundamentals. No tracking-completeness, perceived-pitch, listening-acceptance or sonic-equivalence verdict.',
    }
    write_json(args.output, summary)
    print(json.dumps({'output': {'path': str(args.output), 'sha256': sha256(args.output)},
                     'private_diagnostics': {'path': str(diagnostics_path), 'sha256': sha256(diagnostics_path)},
                     'rows': [{'profile':row['profile'], 'pitch':row['controls']['Pitch'],
                         **{processor: row['processors'][processor]['views']['fixed_neutral_time']
                            ['adjudicated_fundamental_hz'] for processor in ('reference','native')}}
                         for row in output_rows]}, indent=2), flush=True)


if __name__ == '__main__':
    main()
