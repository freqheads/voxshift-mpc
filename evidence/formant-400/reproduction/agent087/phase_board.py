#!/usr/bin/env python3
"""F400 declared phase-subset policy, composed with existing DSP Lab/host APIs.

No reference hosting, signal generation, build, waveform fitting or reserved-data
access. `preflight` reads existing agent001 archives only. `select` requires the
coordinator's complete combined R/S declaration. `render` additionally requires
an explicit, hashed combined-ready signal naming the frozen selection.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import sys

import numpy as np
from scipy.io import wavfile

ROOT = Path('/private/tmp/voxshift-formant-400')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'comparison'))
from candidate_host import DEFAULTS
from run import reference_controls
from dsp_lab.archive import validate_capture_archive
from dsp_lab.audio import read_float32_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import harmonic_components
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.waveform import compare

PLAN = ROOT / 'evidence/formant-400/phase-selection-plan.json'
AGENT001 = Path('/private/tmp/voxshift-f400-agent001')
CONDITIONS = ('phase_abrupt-180', 'history-125', 'history-500', 'gap-160ms')
FORMANTS = (-3, 3)
HARMONICS = (2, 3)
CASE_IDS = tuple(f'{condition}-F{formant:+d}' for condition in ('baseline', *CONDITIONS)
                 for formant in FORMANTS)
CONTROL_IDS = ('P001-control', 'P001-availability-control')
PROJECTION = {'sample_rate_hz': 48000, 'frequency_hz': 250, 'start_frame': 144000,
              'stop_frame': 240000, 'harmonics': [1, 2, 3], 'channel': 0,
              'phase_floor_dbfs': -80, 'relative_to_strongest_floor_db': -60}


def read(path):
    return json.loads(Path(path).read_text())


def record(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def checked(entry):
    path = Path(entry['path']).resolve(strict=True)
    if sha256(path) != entry['sha256']:
        raise ValueError('File identity changed: ' + str(path))
    return path


def fresh_json(path, value):
    path = Path(path).resolve()
    if path.exists():
        raise FileExistsError('Preserve existing evidence: ' + str(path))
    write_json(path, value)


def runtime():
    """Record the executed interpreter, adapter and package source identities."""
    import dsp_lab.audio, dsp_lab.archive, dsp_lab.hosts, dsp_lab.metrics
    import dsp_lab.provenance, dsp_lab.waveform
    modules = (dsp_lab.audio, dsp_lab.archive, dsp_lab.hosts, dsp_lab.metrics,
               dsp_lab.provenance, dsp_lab.waveform)
    return {'dsp_lab': toolchain(), 'python': sys.version,
            'python_executable': record(sys.executable), 'platform': platform.platform(),
            'packages': {name: importlib.metadata.version(name) for name in
                         ('numpy', 'scipy', 'freqheads-dsp-lab')},
            'files': [record(__file__), record(ROOT / 'comparison/candidate_host.py'),
                      record(ROOT / 'comparison/run.py'),
                      *[record(module.__file__) for module in modules]]}


def measure(audio):
    """Unfitted exact-frequency H1..H3 projection at the declared raw frames."""
    z = harmonic_components(audio, PROJECTION['frequency_hz'], 48000,
                            start_frame=144000, stop_frame=240000,
                            max_harmonics=3, channel=0)
    levels = 20 * np.log10(np.maximum(np.abs(z), 1e-20))
    reliable = (levels >= -80) & (levels >= float(max(levels)) - 60)
    return {'complex': [[float(v.real), float(v.imag)] for v in z],
            'dbfs': levels.tolist(), 'raw_phase_rad': np.angle(z).tolist(),
            'phase_reliable': reliable.tolist(),
            'phase_rad': [float(np.angle(v)) if good else None
                          for v, good in zip(z, reliable)]}


def wrapped(value):
    return math.atan2(math.sin(value), math.cos(value))


def contrast_score(rows):
    """Keep all sixteen declared contrasts; one unreliable member blocks ranking."""
    by_id = {row['id']: row for row in rows}
    if len(by_id) != len(rows) or set(by_id) - set(CASE_IDS):
        raise ValueError('Unexpected or duplicate board rows')
    contrasts = []
    for condition in CONDITIONS:
        for formant in FORMANTS:
            cid, bid = f'{condition}-F{formant:+d}', f'baseline-F{formant:+d}'
            for harmonic in HARMONICS:
                index = harmonic - 1
                item = {'id': f'{cid}/H{harmonic}', 'condition_id': cid,
                        'baseline_id': bid, 'harmonic': harmonic, 'formant': formant}
                deltas, reliabilities, missing = {}, {}, []
                for role in ('reference', 'candidate'):
                    pair = []
                    for identifier in (cid, bid):
                        measurement = by_id.get(identifier, {}).get('measurements', {}).get(role)
                        if measurement is None:
                            missing.append(identifier + '/' + role)
                        pair.append(measurement)
                    if all(value is not None for value in pair):
                        condition_m, baseline_m = pair
                        deltas[role] = wrapped(condition_m['raw_phase_rad'][index]
                                               - baseline_m['raw_phase_rad'][index])
                        reliabilities[role] = {
                            'condition': bool(condition_m['phase_reliable'][index]),
                            'baseline': bool(baseline_m['phase_reliable'][index])}
                reliable = not missing and all(all(v.values()) for v in reliabilities.values())
                error = abs(wrapped(deltas['candidate'] - deltas['reference'])) if not missing else None
                item.update(condition_minus_baseline_phase_rad=deltas,
                            phase_reliability=reliabilities, missing=missing,
                            reliable=reliable, raw_absolute_wrapped_error_rad=error,
                            scored_error_rad=error if reliable else None)
                contrasts.append(item)
    assert len(contrasts) == 16 and len({c['id'] for c in contrasts}) == 16
    rankable = len(rows) == 10 and all(c['reliable'] for c in contrasts)
    return {'contrast_count': 16, 'reliable_contrast_count': sum(c['reliable'] for c in contrasts),
            'rankable': rankable,
            'phase_score_rad': float(np.mean([c['scored_error_rad'] for c in contrasts])) if rankable else None,
            'contrasts': contrasts,
            'score_policy': 'Equal-weight mean absolute wrapped error of condition-minus-baseline H2/H3 phase versus reference; 4 conditions x 2 formants x 2 harmonics. Zero primary development weight.'}


def existing_board():
    """Validate only the predeclared existing diagnostic captures; no new capture."""
    plan = read(PLAN)
    if plan['projection'] != PROJECTION or tuple(plan['case_ids']) != CASE_IDS:
        raise ValueError('Predeclared projection or case list changed')
    config_path = checked(plan['reference_config'])
    if config_path != AGENT001 / 'config.json':
        raise ValueError('Expected existing agent001 diagnostic config')
    config = read(config_path)
    public = read(ROOT / 'evidence/formant-400/agent001-report.json')
    original_report_path = checked(public['original_report'])
    original_report = read(original_report_path)
    if (config['sample_rate'], config['block'], config['frames']) != (48000, 128, 288000):
        raise ValueError('Existing diagnostic dimensions changed')
    if config['dsp_lab'] != toolchain():
        raise ValueError('DSP Lab differs from existing diagnostic runtime')
    all_cases = {c['id']: c for c in config['cases']}
    originals = {r['id']: r for r in original_report['rows']}
    cases, identities = [], [record(PLAN), record(config_path), record(original_report_path)]
    reference_audio = {}
    for identifier in CASE_IDS:
        case = dict(all_cases[identifier])
        inp = checked({'path': case['input'], 'sha256': case['input_sha256']})
        directory = AGENT001 / identifier
        ref_path = directory / 'reference/output.wav'
        manifest_path = directory / 'reference/manifest.json'
        if sha256(manifest_path) != originals[identifier]['reference_manifest_sha256']:
            raise ValueError('Original reference manifest changed: ' + identifier)
        controls = {**DEFAULTS, 'Formant': case['formant']}
        reference = validate_capture_archive(
            manifest_path, inp, ref_path, plugin_path=Path(config['reference']),
            expected={'sample_rate': 48000, 'block_size': 128, 'normalization': 'none',
                      'host_latency_compensation': False, 'reset': 'fresh instance, reset=False',
                      'settings': reference_controls(controls)},
            readback=reference_controls(controls), numeric_atol=.05)
        if reference['plugin_sha256'] != config['reference_bundle_hashes']:
            raise ValueError('Existing reference bundle identity differs')
        source, audio = read_float32_stereo(inp, 48000), read_float32_stereo(ref_path, 48000)
        if source.shape != (288000, 2) or audio.shape != source.shape:
            raise ValueError('Existing diagnostic frame shape differs')
        projection = measure(audio)
        expected = originals[identifier]['measurements']['reference']
        if not np.allclose(projection['complex'], expected['complex'][:3], atol=1e-15, rtol=0):
            raise ValueError('Existing reference projection did not reproduce')
        case.update(input=record(inp), reference_audio=record(ref_path),
                    reference_manifest=record(manifest_path), reference_measurement=projection,
                    reference_readback=reference['readback'],
                    reference_reported_latency_samples=reference['reported_latency_samples'])
        identities.extend([case['input'], case['reference_audio'], case['reference_manifest']])
        cases.append(case)
        reference_audio[identifier] = audio
    return {'cases': cases, 'identities': identities, 'reference_config': record(config_path),
            'original_report': record(original_report_path), 'reference_bundle_sha256': config['reference_bundle_hashes']}, reference_audio


def summary_outcome(path):
    """Read unchanged development values; no new model or output evaluation."""
    path = Path(path).resolve(strict=True)
    summary = read(path)
    candidate = summary['candidate']
    identifier = candidate['candidate_id']
    is_control = bool(summary['separate_control'] or candidate.get('reuse_only', False))
    success = summary.get('status') in ('measured_development', 'reused_exact_parent_control')
    finite = all(isinstance(summary.get(k), (float, int)) and math.isfinite(summary[k])
                 for k in ('score_db', 'dR_db', 'dS_db'))
    complete = (summary.get('case_count') == 154 and len(summary.get('rows', [])) == 154
                and len({r['id'] for r in summary.get('rows', [])}) == 154
                and sum(r['actual_input_class'] == 'natural' and r['settings']['Formant'] != 0
                        for r in summary.get('rows', [])) == 96)
    rankable = bool(success and finite and complete and summary.get('rankable')
                    and summary.get('all_metrics_finite') and summary.get('all_audio_finite'))
    eligible = rankable and not is_control and summary['score_db'] < 0
    if bool(summary.get('development_eligible')) != eligible:
        raise ValueError('Development eligibility differs from declared rule: ' + identifier)
    worst = summary.get('worst_shifted_metric_regression_vs_B088_db')
    if worst is None and rankable:
        worst = max(v['change_db'] for v in summary['aggregate']['shifted']['fixed_delay']['vs_B088']['all']['worst_metric_regressions'].values())
    if rankable and (not isinstance(worst, (int, float)) or not math.isfinite(worst)):
        raise ValueError('Missing finite worst shifted component: ' + identifier)
    return {'candidate_id': identifier, 'summary': record(path), 'separate_control': is_control,
            'rankable': rankable, 'development_eligible': eligible,
            'score_db': summary.get('score_db'), 'dR_db': summary.get('dR_db'),
            'dS_db': summary.get('dS_db'), 'worst_shifted_component_db': worst}, summary


def select_subset(outcomes):
    """Declared union: eight primary and eight worst-component eligible models."""
    identifiers = [v['candidate_id'] for v in outcomes]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError('Duplicate development configurations')
    eligible = [v for v in outcomes if v['rankable'] and v['development_eligible'] and not v['separate_control']]
    primary = sorted(eligible, key=lambda v: (v['score_db'], v['candidate_id']))[:8]
    worst = sorted(eligible, key=lambda v: (v['worst_shifted_component_db'], v['score_db'], v['candidate_id']))[:8]
    selected = sorted({v['candidate_id'] for v in primary + worst})
    return {'primary_eight': [v['candidate_id'] for v in primary],
            'worst_component_eight': [v['candidate_id'] for v in worst], 'selected_ids': selected}


def candidate_identity(outcome, summary):
    path = checked(outcome['summary'])
    if summary.get('parent_reuse'):
        raise ValueError('Reused parent controls never enter phase subset or named baselines')
    build_path = checked({'path': str(path.parent / 'build.json'),
                          'sha256': summary['build_provenance_sha256']})
    build = read(build_path)
    binary = checked({'path': build['binary'], 'sha256': summary['candidate_sha256']})
    if build['binary_sha256'] != summary['candidate_sha256'] or build['definitions'] != summary['definitions']:
        raise ValueError('Build, definitions or binary linkage differs')
    sources = [record(checked({'path': str(path.parent / name), 'sha256': digest}))
               for name, digest in summary['source_sha256'].items()]
    manifest = checked({'path': str(path.parent / 'manifest.json'), 'sha256': summary['manifest_sha256']})
    model = checked({'path': str(path.parent / 'model-provenance.json'), 'sha256': summary['model_provenance_sha256']})
    if summary['dsp_lab'] != toolchain() or (summary['rate'], summary['block']) != (48000, 128):
        raise ValueError('Candidate development runtime/rate/block differs')
    calibration = summary['calibration']
    if set(calibration) != {'f100', 'f200', 'f300'}:
        raise ValueError('Require all three existing neutral calibrations')
    if len({v['candidate_offset_frames'] for v in calibration.values()}) != 1:
        raise ValueError('Candidate cross-suite fixed neutral offsets differ')
    for value in calibration.values():
        delays = value['measured_impulse_peak_delay_samples']
        if value['candidate_offset_frames'] != delays['candidate'] - delays['reference']:
            raise ValueError('Calibration offset differs from measured neutral delays')
    host = ROOT / 'comparison/candidate_host.py'
    if summary['tracked_sha256'][str(host)] != sha256(host):
        raise ValueError('Existing candidate host changed since candidate development')
    return {**outcome, 'candidate': summary['candidate'], 'binary': record(binary),
            'build': record(build_path), 'definitions': summary['definitions'],
            'source_files': sources, 'model_provenance': record(model), 'manifest': record(manifest),
            'generator_sha256': summary['generator_sha256'], 'calibration': calibration,
            'framework_sha256': summary['framework_sha256'],
            'study_summary_sha256': summary['study_summary_sha256'], 'dsp_lab': summary['dsp_lab']}


def selection(declaration_path, output):
    declaration = read(declaration_path)
    if declaration.get('status') != 'complete_combined_R_S_development':
        raise ValueError('Coordinator complete combined R/S declaration is required')
    expected = declaration['expected_candidate_ids']
    if (len(expected) != 110 or len(set(expected)) != 110
            or {f'R{i:03d}' for i in range(5, 85)} - set(expected)
            or sum(i.startswith('S') for i in expected) != 30):
        raise ValueError('Require complete 80 R plus 30 S declaration including four reused controls')
    outcomes, summaries = [], {}
    for item in declaration['summaries']:
        outcome, summary = summary_outcome(checked(item))
        outcomes.append(outcome)
        summaries[outcome['candidate_id']] = summary
    if len(outcomes) != 110 or {o['candidate_id'] for o in outcomes} != set(expected):
        raise ValueError('Complete exact combined outcome set is required')
    reused = [s for s in summaries.values() if s['candidate'].get('reuse_only', False)]
    if len(reused) != 4:
        raise ValueError('Require the four declared reused S controls, excluded from selection')
    union = select_subset(outcomes)
    controls = []
    for entry in declaration['controls']:
        control, summary = summary_outcome(checked(entry))
        if not control['separate_control'] or control['development_eligible']:
            raise ValueError('Named source controls must remain ineligible')
        controls.append(candidate_identity(control, summary))
    if len(controls) != 2 or {c['candidate_id'] for c in controls} != set(CONTROL_IDS):
        raise ValueError('Require exact P001 and availability-only named baselines')
    board, _ = existing_board()
    report = {'status': 'frozen_phase_subset_before_candidate_board_render',
              'created_utc': datetime.now(timezone.utc).isoformat(),
              'combined_declaration': record(declaration_path), 'phase_plan': record(PLAN),
              'outcomes': outcomes, **union,
              'candidates': [candidate_identity(next(o for o in outcomes if o['candidate_id'] == i), summaries[i])
                             for i in union['selected_ids']],
              'controls': controls, 'existing_board': board, 'runtime': runtime(),
              'projection': PROJECTION, 'expected_contrast_count': 16,
              'timing_policy': 'Raw unshifted captures; exact absolute projection frames 144000..240000. Condition-minus-baseline phase cancels each processor constant delay. Existing one-neutral-impulse offset retained for provenance; no phase or delay fitting.',
              'conclusion': 'Declared diagnostic subset only; no fresh qualification, match, listening, or installation verdict.'}
    fresh_json(output, report)
    return report


def verify_identity(item):
    for name in ('summary', 'binary', 'build', 'model_provenance', 'manifest'):
        checked(item[name])
    for source in item['source_files']:
        checked(source)


def candidate_capture(item, case, directory):
    """Thin policy adapter; existing candidate_host and DSP Lab own transport."""
    directory.mkdir(parents=True, exist_ok=False)
    source_path = checked(case['input'])
    source = read_float32_stereo(source_path, 48000)
    controls = {**DEFAULTS, 'Formant': case['formant']}
    write_json(directory / 'candidate-config.json', {'plugin': str(checked(item['binary'])),
               'rate': 48000, 'block': 128, 'controls': controls})
    output = render_float32([sys.executable, ROOT / 'comparison/candidate_host.py',
                            directory / 'candidate-config.json', directory / 'candidate-manifest.json'], source)
    wavfile.write(directory / 'candidate.wav', 48000, output)
    manifest = read(directory / 'candidate-manifest.json')
    manifest.update(input_sha256=sha256(source_path), output_sha256=sha256(directory / 'candidate.wav'))
    write_json(directory / 'candidate-manifest.json', manifest)
    if (manifest['plugin_sha256'] != item['binary']['sha256'] or manifest['settings'] != controls
            or manifest['sample_rate'] != 48000 or manifest['block_size'] != 128
            or manifest['frames'] != 288000 or manifest['program'] != 0
            or manifest['normalization'] != 'none' or manifest['host_latency_compensation'] is not False
            or manifest['reset'] != 'fresh instance; controls before mains-on'
            or manifest['dsp_lab'] != toolchain()
            or set(manifest['readback']) != set(controls)
            or any(abs(manifest['readback'][key]['units'] - value) > 1e-4 for key, value in controls.items())):
        raise ValueError('Candidate capture controls, readback, runtime, or timing differs')
    if manifest['reported_latency_samples'] != item['calibration']['f100']['reported_latency_samples']['candidate']:
        raise ValueError('Candidate reported latency differs from neutral calibration')
    persisted = read_float32_stereo(directory / 'candidate.wav', 48000)
    if persisted.shape != source.shape or not np.array_equal(output, persisted):
        raise ValueError('Saved candidate capture differs')
    return persisted, manifest


def render(selection_path, ready_path, output):
    ready = read(ready_path)
    if ready.get('status') != 'combined_ready_for_phase_board' or checked(ready['selection']) != Path(selection_path).resolve(strict=True):
        raise ValueError('Explicit combined-ready signal must identify this exact frozen subset')
    frozen = read(selection_path)
    if checked(ready['combined_declaration']) != checked(frozen['combined_declaration']):
        raise ValueError('Ready signal and selection combined declarations differ')
    if frozen['status'] != 'frozen_phase_subset_before_candidate_board_render' or frozen['runtime'] != runtime():
        raise ValueError('Selection status or runtime changed')
    for item in [frozen['phase_plan'], *frozen['existing_board']['identities']]:
        checked(item)
    for item in frozen['candidates'] + frozen['controls']:
        verify_identity(item)
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / 'frozen.json', {'selection': record(selection_path), 'ready_signal': record(ready_path),
                                      'runtime': runtime()})
    results = []
    for item in frozen['candidates'] + frozen['controls']:
        identifier = item['candidate_id']
        rows, failures = [], []
        for case in frozen['existing_board']['cases']:
            directory = output / identifier / case['id']
            print('Capture', identifier, case['id'], flush=True)
            row = {'id': case['id'], 'input': case['input'],
                   'reference_audio': case['reference_audio'], 'reference_manifest': case['reference_manifest'],
                   'measurements': {'reference': case['reference_measurement']},
                   'reference_readback': case['reference_readback'],
                   'reference_reported_latency_samples': case['reference_reported_latency_samples']}
            try:
                candidate, manifest = candidate_capture(item, case, directory)
                reference = read_float32_stereo(checked(case['reference_audio']), 48000)
                row.update(candidate_audio=record(directory / 'candidate.wav'),
                           candidate_manifest=record(directory / 'candidate-manifest.json'),
                           candidate_readback=manifest['readback'],
                           candidate_reported_latency_samples=manifest['reported_latency_samples'],
                           raw_full=compare(reference, candidate, 48000),
                           raw_declared_window=compare(reference[144000:240000], candidate[144000:240000], 48000))
                row['measurements']['candidate'] = measure(candidate)
                row['status'] = 'measured'
            except Exception as error:
                directory.mkdir(parents=True, exist_ok=True)
                row.update(status='failed', error=f'{type(error).__name__}: {error}')
                failures.append({'id': case['id'], 'error': row['error']})
                write_json(directory / 'failure.json', {'status': 'failed', 'rankable': False,
                                                       'error': row['error'], 'retry_count': 0})
            write_json(directory / 'measurement.json', row)
            rows.append(row)
        scored = contrast_score(rows)
        if failures:
            scored.update(rankable=False, phase_score_rad=None)
        result = {'candidate_id': identifier, 'identity': item, 'rows': rows, **scored,
                  'status': 'measured_diagnostic' if not failures else 'failed_diagnostic',
                  'failures': failures, 'retry_count': 0, 'new_reference_captures': 0,
                  'new_candidate_capture_attempts': 10}
        write_json(output / identifier / 'summary.json', result)
        results.append(result)
        verify_identity(item)
        print(json.dumps({'candidate_id': identifier, 'rankable': result['rankable'],
                          'reliable_contrast_count': result['reliable_contrast_count'],
                          'phase_score_rad': result['phase_score_rad']}), flush=True)
    for entry in frozen['existing_board']['identities']:
        checked(entry)
    eligible_ranked = sorted([r for r in results if r['rankable'] and not r['identity']['separate_control']],
                             key=lambda r: (r['phase_score_rad'], r['candidate_id']))
    report = {'status': 'completed_phase_subset_measurement', 'selection': record(selection_path),
              'ready_signal': record(ready_path), 'runtime': runtime(), 'projection': PROJECTION,
              'timing_policy': frozen['timing_policy'], 'results': results,
              'ranked_eligible_subset': [{'candidate_id': r['candidate_id'], 'phase_score_rad': r['phase_score_rad']}
                                         for r in eligible_ranked],
              'unrankable': [r['candidate_id'] for r in results if not r['rankable']],
              'conclusion': 'Descriptive mechanism metric within declared subset only; no superiority across unmeasured configurations, fresh qualification, sonic match, listening verdict, or installation.'}
    write_json(output / 'summary.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('preflight'); p.add_argument('--output', type=Path, required=True)
    p = sub.add_parser('select'); p.add_argument('--declaration', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    p = sub.add_parser('render'); p.add_argument('--selection', type=Path, required=True); p.add_argument('--ready', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'preflight':
        board, _ = existing_board()
        result = {'status': 'prepared_no_candidate_board_renders', 'existing_board': board,
                  'runtime': runtime(), 'projection': PROJECTION, 'cases': len(board['cases']),
                  'expected_contrast_count': 16, 'new_candidate_renders': 0, 'new_reference_captures': 0}
        fresh_json(args.output, result)
    elif args.command == 'select':
        result = selection(args.declaration, args.output)
    else:
        result = render(args.selection, args.ready, args.output)
    print(json.dumps({'status': result['status'], 'output': str(args.output)}), flush=True)


if __name__ == '__main__':
    main()
