#!/usr/bin/env python3
"""Once-only, approved C006 own-source observation audit; never loads a reference.

Each invocation captures one explicitly numbered pair into a new directory.
The existing VoxShift host owns native lifecycle and the private observer owns
ABI interpretation. DSP Lab owns provenance, finite WAV reading and measurements.
No generic native host, transport, fixture generator or metric is copied here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
import candidate_host
import parameter100_features as features
from parameter100_observer import make_observer_callback
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import db, harmonic_levels, rms
from dsp_lab.provenance import sha256, toolchain, write_json

PLAN = ROOT / 'evidence/parameter-100/agent016-prospective-plan.json'
PLAN_SHA = '406615d0560e54f053e43f3128b863e0d0c080b5bb32c515c0e7e56c4983647d'
AUTHORIZATION = ('Root approved exact prospective plan SHA256 ' + PLAN_SHA +
                 ' for once-only 90 own-source outputs (45 pairs), with stated '
                 'retention/storage/runtime/source/ABI guard checks. No reference '
                 'or held-out access, duplicates, retries, installs or source DSP changes.')


def record(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def checked(item):
    path = Path(item['path']).resolve(strict=True)
    if sha256(path) != item['sha256']:
        raise ValueError('Pinned file changed: ' + str(path))
    return path


def load_plan():
    checked({'path': str(PLAN), 'sha256': PLAN_SHA})
    plan = json.loads(PLAN.read_text())
    if sys.executable != plan['python'] or toolchain() != plan['dsp_lab']:
        raise ValueError('Exact pinned interpreter and DSP Lab required')
    return plan


def verify_sources(plan, *, runtime=False):
    for item in [plan['runtime'], plan['query_build'], plan['exportoff_build'],
                 plan['public_protocol_parent'], *plan['source_records']]:
        checked(item)
    for key in ('query_build', 'exportoff_build'):
        build = json.loads(checked(plan[key]).read_text())
        for item in [build['binary'], build['manifest'], build['model_provenance'],
                     *build['source_files'], *build['framework_files'],
                     {k: build['sdk_builder'][k] for k in ('path', 'sha256')}]:
            checked(item)
    if runtime:
        attestation = json.loads(checked(plan['runtime']).read_text())
        if len(attestation['guard_records']) != plan['required_runtime_guard_record_count']:
            raise ValueError('Runtime inventory count differs')
        if attestation['python'] != sys.executable or attestation['dsp_lab'] != toolchain():
            raise ValueError('Runtime identity differs')
        for item in attestation['guard_records']:
            checked(item)


def guard(plan, extra=0):
    storage = Path(plan['storage_root'])
    reserve = plan['policy']['retention']['stop_free_space_gib'] * 2 ** 30
    limit = plan['policy']['retention']['persistent_new_budget_gib'] * 2 ** 30
    parent = storage if storage.exists() else storage.parent
    used = sum(p.stat().st_size for p in storage.rglob('*') if p.is_file()) if storage.exists() else 0
    free = shutil.disk_usage(parent).free
    if free < reserve + extra:
        raise OSError('Minimum free-space reserve reached; no prior files deleted')
    if used + extra > limit:
        raise OSError('Cumulative new-run storage budget would be exceeded')
    return {'cumulative_storage_bytes': used, 'free_bytes': free,
            'limit_bytes': limit, 'reserve_bytes': reserve}


def initialize(plan):
    verify_sources(plan, runtime=True)
    root = Path(plan['proposed_run_directory'])
    if root.exists() or root.is_symlink():
        raise FileExistsError('Once-only run directory already exists')
    before = guard(plan, plan['planned_audio_bytes_upper'])
    root.mkdir(parents=True)
    write_json(root / 'authorization.json', {
        'authorization': AUTHORIZATION, 'plan': record(PLAN),
        'execution_driver': record(Path(__file__)),
        'runtime_records_verified_before_capture': plan['required_runtime_guard_record_count'],
        'storage_before': before, 'plugin_loads': 0, 'native_audio_renders': 0})
    shutil.copy2(PLAN, root / 'prospective-plan.json')
    shutil.copy2(__file__, root / 'execution-driver.py')
    (root / 'inputs').mkdir()
    for name, expected in plan['inputs'].items():
        source, meta = features.fixture(name, plan['policy'])
        if hashlib.sha256(source.astype('<f4').tobytes()).hexdigest() != expected['pcm_sha256']:
            raise ValueError('Public synthetic fixture changed')
        path = root / 'inputs' / (name + '.wav')
        wavfile.write(path, plan['policy']['sample_rate'], source)
        restored = read_float32_stereo(path, plan['policy']['sample_rate'])
        if restored.tobytes() != source.tobytes():
            raise ValueError('Input WAV roundtrip changed samples')
        write_json(path.with_suffix('.json'), {'file': record(path), 'pcm_sha256': expected['pcm_sha256'],
                                             'preparation': meta, 'frames': len(source)})
    print(json.dumps({'status': 'initialized', 'directory': str(root),
                      'driver': record(Path(__file__)), 'plugin_loads': 0}), flush=True)


def timing(audio):
    width = 480  # Declared 10 ms nonoverlapping blocks at the fixed 48 kHz.
    values = np.mean(audio.astype(np.float64) ** 2, axis=1)
    blocks = np.array([np.mean(values[n:n + width]) for n in range(0, len(values), width)])
    indices = np.flatnonzero(blocks >= 10 ** (-60 / 10))
    return {'threshold_rms_dbfs': -60, 'block_frames': width,
            'onset_frame': int(indices[0] * width) if len(indices) else None,
            'last_active_block_end_frame': int(min((indices[-1] + 1) * width, len(audio))) if len(indices) else None,
            'active_blocks': len(indices), 'qualification': 'Descriptive block timing; tail and threshold ambiguity retained'}


def describe(audio, source, row, policy):
    delay = 2048
    first, last = (n + delay for n in policy['analysis']['H_source_time_frames'])
    pitch = features._pitch_observation(audio, first, last, policy)
    target = row['input_hz'] * row['expected_P']
    families = []
    for ratio in (.5, 1., 2.):
        hz = target * ratio
        levels = np.asarray(harmonic_levels(audio, hz, 48000, start_frame=first, stop_frame=last,
                                          max_harmonics=min(256, int(8000 // hz)), channel=0))
        frequencies = np.arange(1, len(levels) + 1) * hz
        families.append({'frequency_hz': hz, 'relative_to_expected': ratio,
                         'harmonic_levels_dbfs': levels.tolist(),
                         'odd_harmonic_mean_square': float(np.sum(10 ** (levels[::2] / 10) / 2)),
                         'even_harmonic_mean_square': float(np.sum(10 ** (levels[1::2] / 10) / 2)),
                         'shape_fit': features.shape_fit(frequencies, levels, policy)})
    result = {'full': {'frames': len(audio), 'finite': bool(np.isfinite(audio).all()),
                       'peak_per_channel': np.max(np.abs(audio), axis=0).astype(float).tolist(),
                       'rms_per_channel': [float(rms(audio[:, ch])) for ch in range(2)],
                       'dc_per_channel': np.mean(audio.astype(float), axis=0).tolist(),
                       'at_or_above_unit_samples': np.sum(np.abs(audio) >= 1, axis=0).astype(int).tolist(),
                       'left_right_max_difference': float(np.max(np.abs(audio[:, 0] - audio[:, 1])))},
              'source_time_window': policy['analysis']['H_source_time_frames'],
              'observed_window': [first, last], 'declared_delay_added_frames': delay,
              'pitch_observation': pitch, 'expected_pitch_hz': target,
              'first_yin_delta_from_expected_cents': float(1200 * np.log2(pitch['frequency_hz'] / target)) if pitch['frequency_hz'] else None,
              'fixed_spectral_family_witnesses': families,
              'input_timing': timing(source), 'output_timing': timing(audio),
              'interpretation': 'All periods and fixed spectral families retained; expected target does not select an observed fundamental'}
    if row['expected_P'] == row['expected_F'] == 1:
        residual = audio[first:last].astype(float) - source[first - delay:last - delay].astype(float)
        result['unity_unfitted_delayed_input_error'] = {'maximum_absolute': float(np.max(np.abs(residual))),
                                                      'rms': float(rms(residual)), 'delay_frames': delay,
                                                      'gain_or_delay_fit': False}
    return result


def invariant_checks(counters, row, frames):
    c = counters
    samples = c['samples']
    p, f = row['expected_P'], row['expected_F']
    checks = {'fixed_cursor': (samples == c['sourceTicks'] == c['inputClock'] == frames
                               and c['sourceClock'] == frames - 2048
                               and c['sourceTimeDiscontinuities'] == 0),
              'static_final_P': abs(c['latestP'] - p) <= 1e-7,
              'static_final_F': abs(c['latestF'] - f) <= 1e-7,
              'delay_and_rate': c['delay'] == 2048 and c['rate'] == 48000,
              'no_counter_overflow_reset': c['counterOverflowResets'] == 0,
              'input_rate_supported': c['invalidRateSamples'] == 0,
              'anchor_age_bound': c['maximumAnchorAge'] <= 48000 / 65 + 1 + 1e-7,
              'kernel_support_bound': c['maximumKernelAbsOffset'] <= c['halfSupport'] + 1e-7,
              'source_excursion_bound': c['maximumReadExcursion'] <= (48000 / 65 + 1) + abs(f - 1) * c['halfSupport'] + 1e-7}
    per_channel = []
    for ch in range(2):
        per_channel.append({
            'channel': ch,
            'qualified_and_fallback_account_for_all_samples': c['qualifiedSamples'][ch] + c['fallbackSamples'][ch] == samples,
            'synthesis_analysis_phase_count_bound': abs(c['synthesisCrossings'][ch] - p * c['analysisCrossings'][ch]) <= (p + 1) * c['seeds'][ch] + 1e-7,
            'zero_stale_future_capacity_anchor_failures': all(c[key][ch] == 0 for key in ('staleReads', 'futureReads', 'capacityFailures', 'anchorAgeFailures')),
            'qualified_weight_bound': (c['qualifiedSamples'][ch] == 0 or c['minimumQualifiedWeight'][ch] >= 1 - 1e-5),
            'grain_contributions_and_qualification_present': c['grainContributions'][ch] > 0 and c['qualifiedSamples'][ch] > 0,
            'queue_capacity_not_reached': c['maximumGrains'][ch] < 1024,
            'qualified_fraction_of_all_retained_frames': c['qualifiedSamples'][ch] / frames,
        })
    return {'global': checks, 'per_channel': per_channel,
            'qualification': 'Named engineering invariants only; unvoiced/edge fallback remains visible and spectra/timing are independent'}


def pair(plan, index):
    if not 0 <= index < len(plan['cases']):
        raise ValueError('Unknown explicit case index')
    verify_sources(plan)
    run = Path(plan['proposed_run_directory'])
    auth = json.loads((run / 'authorization.json').read_text())
    checked(auth['execution_driver'])
    storage = guard(plan, 2 * 156000 * 8 + 65536)
    row = plan['cases'][index]
    case = run / f'{index:03d}-{row["id"]}'
    if case.exists() or case.is_symlink():
        raise FileExistsError('Once-only pair was already attempted: ' + str(case))
    case.mkdir()
    write_json(case / 'pair-started.json', {'index': index, 'case': row, 'storage': storage,
                                           'authorization': record(run / 'authorization.json')})
    source_path = run / 'inputs' / (row['profile'] + '.wav')
    source = read_float32_stereo(source_path, 48000)
    if hashlib.sha256(source.astype('<f4').tobytes()).hexdigest() != plan['inputs'][row['profile']]['pcm_sha256']:
        raise ValueError('Retained public input changed')
    outputs, manifests, rows = {}, {}, []
    try:
        for kind in ('exportoff', 'query'):
            guard(plan, 156000 * 8 + 32768)
            config = {'plugin': plan['binaries'][kind]['path'], 'rate': 48000, 'block': 128,
                      'controls': row['controls'], 'program': 0, 'input': record(source_path),
                      'input_pcm_sha256': plan['inputs'][row['profile']]['pcm_sha256'],
                      'control_order': plan['policy']['static_setting_order'],
                      'observation_enabled': kind == 'query', 'normalization': 'none',
                      'fresh_instance': True, 'single_attempt': True}
            write_json(case / (kind + '-config.json'), config)
            callback = make_observer_callback(plan['query_build'], plan['abi']['layout']) if kind == 'query' else None
            write_json(case / (kind + '-started.json'), {'config': record(case / (kind + '-config.json'))})
            audio, manifest = candidate_host.render(config['plugin'], source, 48000, 128, row['controls'],
                                                    program=0, control_order=config['control_order'],
                                                    observation_callback=callback)
            path = case / (kind + '.wav')
            wavfile.write(path, 48000, audio)
            write_json(case / (kind + '-manifest.json'), manifest)
            restored = read_float32_stereo(path, 48000)
            if restored.shape != source.shape or restored.tobytes() != audio.tobytes():
                raise ValueError('Retained own-plugin output WAV roundtrip differed')
            outputs[kind], manifests[kind] = restored, manifest
            rows.append({'kind': kind, 'audio': record(path), 'manifest': record(case / (kind + '-manifest.json')),
                         'pcm_sha256': hashlib.sha256(restored.astype('<f4').tobytes()).hexdigest(),
                         'frames': len(restored), 'wav_independently_reread_exact': True})
        equal = outputs['exportoff'].tobytes() == outputs['query'].tobytes()
        observation = manifests['query']['native_observation']
        counters = observation['counters']
        write_json(case / 'counters.json', observation)
        metrics = describe(outputs['query'], source, row, plan['policy'])
        write_json(case / 'features.json', metrics)
        invariants = invariant_checks(counters, row, len(source))
        result = {'schema': 'voxshift-agent016-native-observation-pair-v1', 'status': 'captured',
                  'index': index, 'case': row, 'outputs': rows,
                  'export_query_audio_byte_equal': equal,
                  'counter_trust_precondition_met': equal,
                  'counter_scope_limit': 'Export-off retains identical counter/audio calculations; equality tests export/query only',
                  'maximum_audio_difference': float(np.max(np.abs(outputs['query'].astype(float) - outputs['exportoff'].astype(float)))),
                  'raw_counters': counters, 'engineering_invariants': invariants,
                  'features': record(case / 'features.json'), 'reported_delay_samples': manifests['query']['reported_latency_samples'],
                  'observation_manifest': record(case / 'counters.json')}
        write_json(case / 'pair-result.json', result)
        print(json.dumps({'index': index, 'id': row['id'], 'status': 'captured', 'equal': equal,
                          'qualified': counters['qualifiedSamples'], 'fallback': counters['fallbackSamples'],
                          'analysis_hz': counters['latestAnalysisHz'],
                          'first_yin_hz': metrics['pitch_observation']['frequency_hz'],
                          'first_yin_error_cents': metrics['first_yin_delta_from_expected_cents']}), flush=True)
    except BaseException:
        write_json(case / 'failure.json', {'status': 'failed_once_no_retry', 'index': index,
                                          'traceback': traceback.format_exc(),
                                          'accessible_completed_outputs': rows,
                                          'partial_files_retained': True})
        raise


def finalize(plan):
    verify_sources(plan, runtime=True)
    run = Path(plan['proposed_run_directory'])
    auth = json.loads((run / 'authorization.json').read_text())
    checked(auth['execution_driver'])
    rows, failed, unrun = [], [], []
    for index, row in enumerate(plan['cases']):
        path = run / f'{index:03d}-{row["id"]}'
        result = path / 'pair-result.json'
        if result.exists():
            value = json.loads(result.read_text())
            feature = json.loads(checked(value['features']).read_text())
            rows.append({'index': index, 'case': row, 'result': record(result),
                         'export_query_audio_byte_equal': value['export_query_audio_byte_equal'],
                         'reported_delay_samples': value['reported_delay_samples'],
                         'raw_counters': value['raw_counters'],
                         'engineering_invariants': value['engineering_invariants'],
                         'full_audio': feature['full'],
                         'first_yin_hz': feature['pitch_observation']['frequency_hz'],
                         'first_yin_error_cents': feature['first_yin_delta_from_expected_cents'],
                         'pitch_candidates': feature['pitch_observation']['candidates'],
                         'dominant_spectral_partials': feature['pitch_observation']['dominant_spectral_partials'],
                         'fixed_family_shape_fits': [{k: v for k, v in family.items() if k != 'harmonic_levels_dbfs'}
                                                   for family in feature['fixed_spectral_family_witnesses']],
                         'input_timing': feature['input_timing'], 'output_timing': feature['output_timing'],
                         'unity_unfitted_error': feature.get('unity_unfitted_delayed_input_error')})
        elif path.exists():
            failed.append({'index': index, 'id': row['id'], 'directory': str(path)})
        else:
            unrun.append({'index': index, 'id': row['id']})
    report = {'schema': 'voxshift-agent016-own-native-observation-audit-v1',
              'status': 'complete' if len(rows) == 45 else 'incomplete_all_attempts_retained',
              'plan': record(PLAN), 'root_authorization': auth['authorization'],
              'execution_driver': auth['execution_driver'], 'authorization_record': record(run / 'authorization.json'),
              'runtime_guard_records_verified_before_and_after': 3478,
              'runtime': plan['runtime'], 'dsp_lab': toolchain(), 'source_records': plan['source_records'],
              'builds': {'query': plan['query_build'], 'exportoff': plan['exportoff_build']},
              'binary_records': plan['binaries'], 'abi': plan['abi'],
              'completed_pairs': len(rows), 'retained_outputs': 2 * len(rows),
              'failed_pairs': failed, 'unrun_pairs': unrun,
              'all_export_query_pairs_byte_equal': bool(rows) and all(r['export_query_audio_byte_equal'] for r in rows),
              'rows': rows, 'storage_after': guard(plan),
              'no_native_reference_loads': True, 'no_natural_or_heldout_access': True,
              'scope': 'Actual own-source engineering observations only. Export-off includes the same instrumentation arithmetic. Fixed family/YIN/shape/time descriptions do not establish LAB parity, listening acceptance or hardware qualification.',
              'aggregate_counter_limit': 'No per-grain q/u/birth-snapshot trace exists in ABI v1. Read law reviewed in source; latestF and actual spectral-envelope response are separate witnesses, not direct proof of every local read slope.'}
    target = ROOT / 'evidence/parameter-100/agent016-observation-report.json'
    if target.exists():
        raise FileExistsError('Final report already exists')
    write_json(target, report)
    print(json.dumps({'status': report['status'], 'completed_pairs': len(rows),
                      'failed_pairs': len(failed), 'unrun_pairs': len(unrun),
                      'all_equal': report['all_export_query_pairs_byte_equal'], 'report': record(target)}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--initialize', action='store_true')
    group.add_argument('--pair', type=int)
    group.add_argument('--finalize', action='store_true')
    args = parser.parse_args()
    plan = load_plan()
    if args.initialize:
        initialize(plan)
    elif args.pair is not None:
        pair(plan, args.pair)
    else:
        finalize(plan)


if __name__ == '__main__':
    main()
