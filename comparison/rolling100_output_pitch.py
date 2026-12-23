"""Independent full-output pitch diagnosis for frozen Rolling100 traces.

This VoxShift adapter fixes the source cohort, observer policy and expected
trajectory. DSP Lab's ``yin_f0`` owns every pitch estimate. Expected F0 is
never supplied to that selector. Dense curves remain in the local run folder.
There is no waveform, gain, phase, polarity or delay fitting.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import sha256, toolchain, write_json

PIN = 'efad9cf9ab572b5a75f5a61f5e653a7e1c720c61'
RATE = 48000
POLICY = {
    'schema': 'voxshift-rolling100-output-pitch-policy-v1',
    'objective': 'Independently select F0 from complete final output, with raw/ideal calibration and unchanged 25-cent pitch criterion; diagnostic cohort only.',
    'observer': {'api': 'dsp_lab.pitch.yin_f0', 'fmin': 25., 'fmax': 2200.,
                 'threshold': .15, 'rms_floor': 1e-6, 'channel': 0,
                 'window_frames': 4800, 'hop_frames': 240,
                 'first_window_frame': 0, 'evaluation_start_frame': 4800},
    'truth': 'Mean forward phase increment over the exact window support, (phase[b-1]-phase[a])*Fs/(b-a-1), times declared P. No fitted offset. Window-average diagnostic, not instantaneous pitch or latency.',
    'acceptance_cents': 25.,
    'error_controls_cents': [-1200., -50., -20., 20., 50., 1200.],
    'phase_modulation_control': {'amplitude_cycles': .012, 'frequency_hz': 100.},
    'static_calibration_hz': [32.5, 55., 65., 110., 200., 440., 1000., 2000.],
    'calibration': 'Raw source and ideal 0.2*sin(2*pi*P*phase) use exactly the same observer. A window is qualified for the output 25-cent verdict only if both raw and ideal are voiced and within 25 cents of their own declared support truth. All unqualified/output-unvoiced/error windows remain in the report.',
    'ambiguity': 'Retain all shared-YIN local-minimum candidates. Multiple lag minima are not automatically independent fundamentals or octave uncertainty. First descending minimum remains the fixed selected estimate.',
    'limits': ['A 100-ms offline observation window cannot establish sub-5-ms response, instantaneous pitch, transient duration finer than its support, listening or production qualification.',
               'Overlapping 5-ms hops are correlated observations; interval unions describe affected analysis supports, not exact audible failure durations.',
               'Sine sources do not qualify vocal formants. No private audio, hardware, native wrapper or CPU qualification.'],
}


def identity():
    data = toolchain()
    if data.get('editable_install') or data.get('source_commit') != PIN:
        raise ValueError('Published noneditable efad DSP Lab installation required')
    return data


def prepare(provenance: Path, output: Path, overlap: Path | None = None):
    package = identity()
    manifest = json.loads(provenance.read_text())
    cases = []
    for case in manifest['cases']:
        path = Path(case['raw']).resolve()
        if sha256(path) != case['raw_sha256']:
            raise ValueError('Original source trace hash mismatch: ' + str(path))
        cases.append({**case, 'profile': 'original040', 'raw': str(path)})
    dependencies = {str(provenance.resolve()): sha256(provenance)}
    if overlap is not None:
        study = json.loads(overlap.read_text())
        dependencies[str(overlap.resolve())] = sha256(overlap)
        for profile, info in study['profiles'].items():
            for case, result in zip(manifest['cases'], info['cases']):
                if case['name'] != result['name']:
                    raise ValueError('Overlap cohort order mismatch')
                path = overlap.parent / profile / (case['name'] + '.f64')
                if sha256(path) != result['raw_sha256']:
                    raise ValueError('Overlap source trace hash mismatch')
                cases.append({**case, 'profile': 'factorial-' + profile,
                              'raw': str(path.resolve()),
                              'raw_sha256': result['raw_sha256']})
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / 'freeze.json', {
        'policy': POLICY, 'dsp_lab': package,
        'adapter_sha256': sha256(Path(__file__)),
        'provenance_sha256': dependencies, 'cases': cases,
        'source_columns': manifest['columns'],
        'source_engine_sha256': manifest['frozen_header_sha256']['LowLatencyVoiceEngine.h'],
        'status': 'frozen before any observer results',
    })


def compact(estimate):
    return {k: estimate[k] for k in ['voiced', 'frequency_hz', 'confidence',
                                    'rms', 'reason', 'candidates']}


def cents(observed, expected):
    return None if not observed['voiced'] else float(1200 * np.log2(observed['frequency_hz'] / expected))


def support_unions(rows, key):
    spans = []
    for row in rows:
        if not row[key]:
            continue
        a, b = row['support']
        if spans and a <= spans[-1][1]:
            spans[-1][1] = max(b, spans[-1][1])
        else:
            spans.append([a, b])
    return spans


def run(freeze_path: Path, output: Path):
    identity()
    freeze = json.loads(freeze_path.read_text())
    if freeze['policy'] != POLICY or freeze['adapter_sha256'] != sha256(Path(__file__)):
        raise ValueError('Frozen policy or adapter changed')
    for path, value in freeze['provenance_sha256'].items():
        if sha256(Path(path)) != value:
            raise ValueError('Source report changed')
    for case in freeze['cases']:
        if sha256(Path(case['raw'])) != case['raw_sha256']:
            raise ValueError('Frozen trace changed')
    output.mkdir(parents=True, exist_ok=False)
    observer = POLICY['observer']
    width, hop = observer['window_frames'], observer['hop_frames']
    settings = {key: observer[key] for key in ['fmin', 'fmax', 'threshold', 'rms_floor', 'channel']}
    report = {'freeze_sha256': sha256(freeze_path), 'policy': POLICY,
              'dsp_lab': identity(), 'static_calibration': [], 'cases': []}
    # Control calibration precedes every output observation. No retuning follows.
    t = np.arange(width, dtype=np.float64) / RATE
    for f0 in POLICY['static_calibration_hz']:
        signal = .2 * np.sin(2 * np.pi * f0 * t)
        observed = yin_f0(signal, RATE, **settings)
        error = cents(observed, f0)
        report['static_calibration'].append({'source_hz': f0,
            'observed': compact(observed), 'error_cents': error,
            'passed': error is not None and abs(error) <= POLICY['acceptance_cents']})
    for case in freeze['cases']:
        data = np.fromfile(case['raw'], dtype=np.float64).reshape(-1, len(freeze['source_columns']))
        phase, raw, audio = data[:, 0], data[:, 1], data[:, 2]
        ideal = .2 * np.sin(2 * np.pi * case['P'] * phase)
        controls = {str(c): .2 * np.sin(2 * np.pi * case['P'] * phase * np.exp2(c / 1200.)) for c in POLICY['error_controls_cents']}
        modulation = POLICY['phase_modulation_control']
        controls['phase-modulation'] = .2 * np.sin(2 * np.pi * (case['P'] * phase + modulation['amplitude_cycles'] * np.sin(2 * np.pi * modulation['frequency_hz'] * np.arange(len(phase)) / RATE)))
        rows = []
        path = output / (case['profile'] + '--' + case['name'] + '-curves.jsonl')
        with path.open('x') as curves:
            for first in range(observer['first_window_frame'], len(audio) - width + 1, hop):
                last = first + width
                frequency = float((phase[last-1] - phase[first]) * RATE / (last-first-1))
                truth = case['P'] * frequency
                signals = {'raw': raw, 'ideal': ideal, 'output': audio, **controls}
                estimates = {name: yin_f0(signal, RATE, start_frame=first, stop_frame=last, **settings) for name, signal in signals.items()}
                # Full raw/ideal/final-output YIN curves retain independent
                # selection evidence. Controls retain detached candidates and
                # analysis settings rather than duplicating their dense curves.
                curve_record = {name: estimates[name] for name in ['raw', 'ideal', 'output']}
                curve_record.update({name: {**compact(estimates[name]), 'analysis': estimates[name]['analysis']} for name in controls})
                curves.write(json.dumps({'support': [first, last], 'observations': curve_record}, separators=(',', ':')) + '\n')
                raw_error = cents(estimates['raw'], frequency)
                ideal_error = cents(estimates['ideal'], truth)
                error = cents(estimates['output'], truth)
                calibrated = all(v is not None and abs(v) <= POLICY['acceptance_cents'] for v in [raw_error, ideal_error])
                in_evaluation = first >= observer['evaluation_start_frame']
                row = {'support': [first, last], 'source_mean_truth_hz': frequency,
                       'target_mean_truth_hz': truth, 'evaluation': in_evaluation,
                       'source_error_cents': raw_error, 'ideal_error_cents': ideal_error,
                       'calibrated': calibrated, 'output': compact(estimates['output']),
                       'output_error_cents': error,
                       'output_unvoiced': not estimates['output']['voiced'],
                       'output_over25c': error is not None and abs(error) > POLICY['acceptance_cents'],
                       'qualified_error': in_evaluation and calibrated and (error is None or abs(error) > POLICY['acceptance_cents']),
                       'controls': {name: {'error_cents': cents(estimates[name], truth), 'observation': compact(estimates[name])} for name in controls}}
                rows.append(row)
        selected = [r for r in rows if r['evaluation']]
        qualified = [r for r in selected if r['calibrated']]
        errors = [abs(r['output_error_cents']) for r in qualified if r['output_error_cents'] is not None]
        item = {'profile': case['profile'], 'name': case['name'], 'P': case['P'],
                'trace_sha256': case['raw_sha256'], 'rows': rows,
                'curves': {'path': str(path.resolve()), 'sha256': sha256(path)},
                'counts': {'all_windows': len(rows), 'evaluation_windows': len(selected),
                           'calibrated_evaluation_windows': len(qualified),
                           'calibration_inconclusive_windows': len(selected)-len(qualified),
                           'qualified_output_unvoiced': sum(r['output_unvoiced'] for r in qualified),
                           'qualified_output_over25c': sum(r['output_over25c'] for r in qualified)},
                'max_abs_output_error_cents_in_qualified_windows': max(errors, default=None),
                'qualified_failed_analysis_support_unions': support_unions(selected, 'qualified_error'),
                'output_unvoiced_analysis_support_unions': support_unions(selected, 'output_unvoiced'),
                'status': 'diagnostic-calibrated-windows-pass' if qualified and all(not r['qualified_error'] for r in selected) else 'diagnostic-failures-or-inconclusive'}
        report['cases'].append(item)
        write_json(output / 'summary.json', report)
        print(case['profile'], case['name'], item['counts'], item['max_abs_output_error_cents_in_qualified_windows'], flush=True)
    report['source_hashes_unchanged'] = all(sha256(Path(case['raw'])) == case['raw_sha256'] for case in freeze['cases'])
    report['status'] = 'completed-diagnostic-only'
    write_json(output / 'summary.json', report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('prepare')
    p.add_argument('--provenance', type=Path, required=True)
    p.add_argument('--overlap', type=Path)
    p.add_argument('--output', type=Path, required=True)
    r = sub.add_parser('run')
    r.add_argument('--freeze', type=Path, required=True)
    r.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'prepare':
        prepare(args.provenance, args.output, args.overlap)
    else:
        run(args.freeze, args.output)


if __name__ == '__main__':
    main()
