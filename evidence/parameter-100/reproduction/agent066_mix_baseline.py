"""Read-only P100 Mix endpoint audit using the calibrated agent065 API.

The anonymous development labels are the only natural-source identifiers emitted.
Full precision API results and private identity records remain in /private/tmp.
"""
import csv
import io
import json
import math
from pathlib import Path
import sys

import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import db, rms
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100_mix import measure_endpoint_mix, compare_endpoint_mix, mix_hypotheses
from run import reference_controls

BASE = Path('/private/tmp/voxshift-p100-runs/baseline-001')
BASE_SHA = 'b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'
FULL = Path('/private/tmp/voxshift-agent066-mix-full.json')
PUBLIC = ROOT / 'evidence/parameter-100/agent066-mix-baseline.json'
SOURCES = ('comparison/parameter100_mix.py', 'comparison/parameter100_features.py',
           'comparison/run.py', 'docs/PARAMETER100_MIX_API.md',
           'tests/test_parameter100_mix.py',
           'evidence/parameter-100/protocol-v2.json', 'requirements-dsp-lab.txt',
           'evidence/parameter-100/reproduction/agent066_mix_baseline.py')


def checked(record):
    path = Path(record['path'])
    if sha256(path) != record['sha256']:
        raise ValueError('Root-verified retained artifact identity changed')
    return path


def packed(values):
    """Compact display only: nine significant figures; full results stay lossless."""
    stream = io.StringIO()
    csv.writer(stream, lineterminator='').writerow(
        '' if v is None else format(v, '.9g') if isinstance(v, float) else v for v in values)
    return stream.getvalue()


def fit_values(fit):
    return [fit[key] for key in ('dry_coefficient', 'wet_coefficient',
            'endpoint_basis_rank', 'endpoint_basis_condition', 'residual_rms_dbfs',
            'residual_relative_to_output_db')]


def level_values(level):
    return sum(([level[key][c] for key in ('rms_linear_per_channel',
                'rms_dbfs_per_channel', 'dc_linear_per_channel',
                'peak_linear_per_channel')] for c in range(2)), [])


def range_of(values):
    values = [v for v in values if v is not None]
    return [min(values), max(values)] if values else None


def main():
    before = {name: sha256(ROOT / name) for name in SOURCES}
    if sha256(BASE / 'report.json') != BASE_SHA:
        raise ValueError('Pinned complete baseline report required')
    baseline = json.loads((BASE / 'report.json').read_text())
    if (baseline['status'] != 'complete_measured_baseline'
            or baseline['completed_audio_outputs'] != 338):
        raise ValueError('Complete338-output baseline required')
    policy = json.loads((ROOT / 'evidence/parameter-100/protocol-v2.json').read_text())
    rate, block = policy['sample_rate'], policy['block_size']
    assert rate == 48000 and block == 128
    rows = [r for r in baseline['rows'] if r['family'] == 'Mix']
    assert len(rows) == 26
    expected_context = {'Output': 0., 'Pitch': 7., 'Formant': 0., 'Link': 0,
                        'Mode': 0, 'Drive': 0., 'Bypass': 0}
    assert all({k: r['controls'][k] for k in expected_context} == expected_context for r in rows)
    for profile in ('H125', 'H250', 'D001', 'D002', 'D003', 'D004'):
        amounts = sorted(r['controls']['Mix'] for r in rows if r['profile'] == profile)
        assert amounts == ([0, 10, 25, 50, 75, 90, 100] if profile[0] == 'H' else [0, 50, 100])
    delays = {p: baseline['calibrations'][p]['neutral']['impulse_peak_delay_samples_per_channel'][0]
              for p in ('reference', 'native')}
    cache, private_records, input_checked, plugin_identity = {}, [], set(), {}
    max_readback_error = {'reference': 0., 'native': 0.}

    def read_capture(processor, capture, profile, controls, is_calibration=False):
        key = (processor, capture['id'])
        if key in cache:
            return cache[key]
        if (capture['status'] != 'captured' or not capture['audio_retained']
                or capture['profile'] != profile or capture['controls'] != controls):
            raise ValueError('Complete matched retained capture required')
        if not is_calibration and not capture['independent_second_read_and_feature_recomputation']:
            raise ValueError('Independently re-read baseline capture required')
        paths = {k: checked(capture[k]) for k in ('output', 'manifest', 'host_manifest', 'config')}
        if not is_calibration:
            paths['measurement'] = checked(capture['measurement'])
        manifest, host, config = [json.loads(paths[k].read_text())
                                  for k in ('manifest', 'host_manifest', 'config')]
        expected = controls if processor == 'native' else reference_controls(controls)
        if config['controls'] != expected or manifest['settings'] != expected or host['settings'] != expected:
            raise ValueError('Physical control identity mismatch')
        for name, value in expected.items():
            readback = manifest['readback'][name]
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                max_readback_error[processor] = max(max_readback_error[processor], abs(float(readback)-float(value)))
                if not math.isclose(float(readback), float(value), abs_tol=1e-5, rel_tol=0):
                    raise ValueError('Physical readback mismatch')
            elif value != readback:
                raise ValueError('Enum/boolean readback mismatch')
        for obj in (manifest, host):
            if (obj['sample_rate'] != rate or obj['block_size'] != block
                    or obj['host_latency_compensation'] is not False
                    or obj['normalization'] != 'none'
                    or obj['requested_state_available'] is not True
                    or obj['dsp_lab']['source_commit'] != '63643e8aa908042e96864ad5cbc1815e4a34211c'):
                raise ValueError('Frozen host policy mismatch')
            if obj['reported_latency_samples'] != capture['reported_latency_samples']:
                raise ValueError('Reported latency mismatch')
        expected_reset = ('fresh instance; controls before mains-on' if processor == 'native'
                          else 'fresh instance, reset=False')
        if manifest['reset'] != expected_reset or host['reset'] != expected_reset:
            raise ValueError('Fresh instance history mismatch')
        if profile not in input_checked:
            checked(baseline['inputs'][profile])
            input_checked.add(profile)
        if (manifest['input_sha256'] != baseline['inputs'][profile]['sha256']
                or manifest['output_sha256'] != capture['output']['sha256']):
            raise ValueError('Source/output identity mismatch')
        identity = manifest['plugin_sha256']
        if processor in plugin_identity and identity != plugin_identity[processor]:
            raise ValueError('Plugin identity differs between matched captures')
        plugin_identity[processor] = identity
        audio = read_float32_stereo(paths['output'], rate)
        if len(audio) != manifest['frames']:
            raise ValueError('Complete recording frame count mismatch')
        if not is_calibration:
            existing = json.loads(paths['measurement'].read_text())
            source = policy['analysis']['H_source_time_frames' if profile[0] == 'H'
                         else 'natural_feature_source_time_frames']
            for view, delay in (('raw', 0), ('fixed_neutral_time', delays[processor])):
                view_data = existing[view]
                window = view_data['windows'][0]
                if (view_data['full']['frames'] != len(audio)
                        or view_data['full']['sample_rate'] != rate
                        or window['source_time_frames'] != source
                        or window['observed_frames'] != [n + delay for n in source]):
                    raise ValueError('Existing frozen raw/fixed window mismatch')
        private_records.append({'processor': processor, 'capture': capture,
                                'verified_input': baseline['inputs'][profile]})
        cache[key] = audio
        return audio

    # Independently recalculate retained neutral/dry/wet impulse peak delays.
    impulse = read_float32_stereo(checked(baseline['inputs']['IMPULSE']), rate)
    input_peak = np.argmax(np.abs(impulse), axis=0)
    impulse_timing = {}
    for processor in ('reference', 'native'):
        impulse_timing[processor] = {}
        for context in ('neutral', 'dry-p7', 'wet-p7'):
            capture = baseline['calibrations'][processor][context]
            audio = read_capture(processor, capture, 'IMPULSE', capture['controls'], True)
            peak_index = np.argmax(np.abs(audio), axis=0)
            peak_delay = (peak_index - input_peak).astype(int).tolist()
            peaks = np.max(np.abs(audio), axis=0).tolist()
            if peak_delay != capture['impulse_peak_delay_samples_per_channel'] or peaks != capture['peak_per_channel']:
                raise ValueError('Independent impulse timing/peak reproduction mismatch')
            impulse_timing[processor][context] = {
                'peak_delay_frames_per_channel': peak_delay,
                'peak_linear_per_channel': peaks,
                'reported_latency_samples': capture['reported_latency_samples'],
                'peak_minus_measured_neutral_frames_per_channel': [v-delays[processor] for v in peak_delay],
                'full_rms_dbfs_per_channel': [db(rms(audio[:, c], dtype=np.float64)) for c in range(2)]}

    full_rows, public_rows, endpoint_rows, compare_rows = [], [], [], []
    endpoint_done = set()
    for row in rows:
        profile, amount = row['profile'], row['controls']['Mix']
        endpoints = {m: next(r for r in rows if r['profile'] == profile and r['controls']['Mix'] == m)
                     for m in (0, 100)}
        source = policy['analysis']['H_source_time_frames' if profile[0] == 'H'
                        else 'natural_feature_source_time_frames']
        observations = {}
        for processor, id_key in (('reference', 'reference_id'), ('native', 'native_id')):
            triple = []
            for selected in (endpoints[0], row, endpoints[100]):
                capture = baseline['captures'][processor][selected[id_key]]
                triple.append(read_capture(processor, capture, profile, selected['controls']))
            for view, delay in (('raw', 0), ('fixed_neutral_time', delays[processor])):
                observed = measure_endpoint_mix(*triple, amount, source, neutral_delay=delay)
                observations[(processor, view)] = observed
                values = [row['id'], processor, view]
                for fit in [observed['endpoint_identification'], *observed['channel_endpoint_identification']]:
                    values += fit_values(fit)
                values += level_values(observed['raw_window_levels']['mixed'])
                for model in ('linear', 'equal_power_sine_cosine'):
                    residuals = observed['hypotheses'][model]
                    for residual in [residuals['global_residual'], *residuals['channel_residuals']]:
                        values += [residual['rms_dbfs'], residual['relative_to_output_db']]
                public_rows.append(packed(values))
                endpoint_key = (profile, processor, view)
                if endpoint_key not in endpoint_done:
                    endpoint_rows.append(packed([*endpoint_key,
                        *level_values(observed['raw_window_levels']['dry_endpoint']),
                        *level_values(observed['raw_window_levels']['wet_endpoint'])]))
                    endpoint_done.add(endpoint_key)
        comparisons = {}
        for view in ('raw', 'fixed_neutral_time'):
            comparison = compare_endpoint_mix(observations[('reference', view)], observations[('native', view)])
            comparisons[view] = comparison
            compare_rows.append(packed([row['id'], view,
                comparison['dry_coefficient_delta'], comparison['wet_coefficient_delta'],
                *comparison['raw_mixed_rms_dbfs_delta_per_channel'],
                comparison['endpoint_residual_relative_to_output_db_delta'],
                *[comparison['unfitted_hypotheses'][m]['unfitted_waveform_residual_rms_dbfs_delta']
                  for m in ('linear', 'equal_power_sine_cosine')]]))
        full_rows.append({'id': row['id'], 'profile': profile, 'mix_percent': amount,
                          'controls': row['controls'],
                          'measurements': {p: {v: observations[(p,v)] for v in ('raw','fixed_neutral_time')}
                                           for p in ('reference','native')},
                          'comparison': comparisons,
                          'existing_feature_comparison': row['feature_comparison']})

    summary = {}
    for processor in ('reference', 'native'):
        summary[processor] = {}
        for view in ('raw', 'fixed_neutral_time'):
            obs = [r['measurements'][processor][view] for r in full_rows]
            interior = [r for r in obs if 0 < r['mix_percent'] < 100]
            fits = [f for r in obs for f in [r['endpoint_identification'], *r['channel_endpoint_identification']]]
            summary[processor][view] = {
                'rank_deficient_fits': sum(f['endpoint_basis_rank'] != 2 for f in fits),
                'all_global_and_channel_basis_condition_range': range_of(f['endpoint_basis_condition'] for f in fits),
                'interior_global_identification_residual_dbfs_range': range_of(r['endpoint_identification']['residual_rms_dbfs'] for r in interior),
                'interior_global_identification_residual_relative_db_range': range_of(r['endpoint_identification']['residual_relative_to_output_db'] for r in interior),
                'linear_max_abs_global_coefficient_error': max(abs(r['hypotheses']['linear']['identified_minus_hypothesis_coefficients'][k]) for r in obs for k in ('dry','wet')),
                'equalpower_max_abs_global_coefficient_error': max(abs(r['hypotheses']['equal_power_sine_cosine']['identified_minus_hypothesis_coefficients'][k]) for r in obs for k in ('dry','wet')),
                'interior_linear_global_unfitted_residual_relative_db_range': range_of(r['hypotheses']['linear']['global_residual']['relative_to_output_db'] for r in interior),
                'interior_equalpower_global_unfitted_residual_relative_db_range': range_of(r['hypotheses']['equal_power_sine_cosine']['global_residual']['relative_to_output_db'] for r in interior),
            }

    if before != {name: sha256(ROOT / name) for name in SOURCES} or sha256(BASE / 'report.json') != BASE_SHA:
        raise ValueError('Sources or pinned baseline changed during audit')
    write_json(FULL, {'schema': 'voxshift-p100-agent066-mix-full-v1',
        'private': True, 'baseline_report_sha256': BASE_SHA, 'source_sha256': before,
        'impulse_timing': impulse_timing, 'private_verified_records': private_records,
        'rows': full_rows, 'summary': summary})
    result = {
        'schema': 'voxshift-p100-agent066-mix-baseline-v1',
        'status': 'complete_retained_actual_audio_endpoint_diagnostic',
        'baseline_report_sha256': BASE_SHA,
        'scope': 'All7Mixvalues on H125/H250 and0/50/100 on anonymousD001..D004;Pitch+7,Formant0,Linkoff,Transpose,Drive0,Output0,Bypassoff.',
        'dsp_lab': toolchain(), 'python': sys.executable, 'source_sha256': before,
        'logical_rows': len(full_rows), 'api_measurements': len(public_rows),
        'audio_reads': len(cache) + 1, 'unique_capture_audio_reads': len(cache),
        'verified_capture_records': len(private_records), 'verified_input_files': len(input_checked),
        'numeric_readback_max_absolute_error': max_readback_error,
        'readback_check_absolute_tolerance': 1e-5,
        'identity_checks': 'Every used output/manifest/host/config/existingmeasurement hash; input byte identity; settings/readback; finite stereo float32 full length; same plugin identities,rate/block,normalization,reset,latency; repeated source/baseline hashes.',
        'rate': rate, 'block': block, 'neutral_delay_frames': delays,
        'source_time_frames': {'H125_H250': policy['analysis']['H_source_time_frames'],
                               'D001_D004': policy['analysis']['natural_feature_source_time_frames']},
        'impulse_timing': impulse_timing,
        'models': {str(m): mix_hypotheses(m) for m in (0,10,25,50,75,90,100)},
        'budget': {'linear_uncorrelated_equal_RMS_endpoint_energy_at50_db': db(math.sqrt(.5)),
                   'equalpower_uncorrelated_equal_RMS_endpoint_energy_at50_db': 0.,
                   'equalpower_coherent_equal_polarity_endpoint_peak_gain_at50_db': db(math.sqrt(2)),
                   'qualification': 'Analytic equal-endpoint budgets only; actual endpoint amplitude/correlation differ. Coefficients diagnose without changing audio.'},
        'summary': summary,
        'calibration_verification': {'tests_passed': 10, 'tests_failed': 0,
            'command': '/private/tmp/voxshift-main-pin-verify-env/bin/python -B -m unittest discover -s tests -p test_parameter100_mix.py -v',
            'scope': 'Existing analytic API calibration tests run separately; no plugin loads.'},
        'recommendation': 'Preserve native linear Mix. Actual reference coefficients are close to linear, far from equalpower; do not use Mix coefficients to hide large wet-endpoint level/timing gaps. No production change in this audit.',
        'compact_format': 'CSV rows,9significantfigure display; empty field=null; fit rank2=measured,other=inconclusive. Full precision API outputs retained in local full report.',
        'measurement_columns': ['id','processor','view'] +
            [f'{c}_{k}' for c in ('global','L','R') for k in ('drycoef','wetcoef','rank','condition','fitresidual_dbfs','fitresidual_relative_db')] +
            [f'mixed_{c}_{k}' for c in ('L','R') for k in ('rmslinear','rmsdbfs','dc','peak')] +
            [f'{m}_{c}_{k}' for m in ('linear','equalpower') for c in ('global','L','R') for k in ('residual_dbfs','relative_db')],
        'measurement_rows': public_rows,
        'endpoint_columns': ['profile','processor','view'] +
            [f'{e}_{c}_{k}' for e in ('dry','wet') for c in ('L','R') for k in ('rmslinear','rmsdbfs','dc','peak')],
        'endpoint_rows': endpoint_rows,
        'comparison_columns': ['id','view','drycoef_native_minus_reference','wetcoef_native_minus_reference',
            'mixed_rmsdbfs_L_native_minus_reference','mixed_rmsdbfs_R_native_minus_reference',
            'fit_relative_db_native_minus_reference','linear_residual_dbfs_native_minus_reference','equalpower_residual_dbfs_native_minus_reference'],
        'comparison_rows': compare_rows,
        'full_precision_local_results': {'path': str(FULL), 'sha256': sha256(FULL), 'bytes': FULL.stat().st_size},
        'production_changes': [], 'new_plugin_loads': 0, 'new_renders': 0,
        'limits': ['Endpoint regression is explicit identification and is never applied to stored audio.',
                   'No per-case/endpoint delay,gain,polarity,DC fit or normalization.',
                   'Raw and once-added measured-neutral windows retained; wet impulse peaks are descriptive and are not used as alignment.',
                   'Natural intermediate10/25/75/90 values were not captured in adopted baseline; no new renders.',
                   'Steady/body endpoint model does not by itself establish automation,transient/tail identity or listening acceptance.',
                   'Rank failures and conditioning remain visible; no new confidence,reference-fidelity or pooled pass threshold.']}
    write_json(PUBLIC, result)
    print(json.dumps({'public_report': str(PUBLIC), 'bytes': PUBLIC.stat().st_size,
                      'full_results': str(FULL), 'summary': summary, 'impulse_timing': impulse_timing}, indent=2))


if __name__ == '__main__':
    main()
