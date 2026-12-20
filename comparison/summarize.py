#!/usr/bin/env python3
"""Export scalar evidence from local captures; never copy audio or vendor binaries."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from dsp_lab.provenance import sha256, write_json

FIELDS = ('residual_rms_dbfs', 'snr_db', 'correlation', 'level_delta_db',
          'spectral_magnitude_rmse_db', 'envelope_rmse')


def summarize(directory):
    data = json.loads((directory/'summary.json').read_text())
    rows = []
    for row in data['rows']:
        case = directory/row['path']
        manifests = {label: json.loads((case/name).read_text()) for label, name in
                     [('reference', 'reference/manifest.json'), ('candidate', 'candidate-manifest.json')]}
        rows.append({'id': row['id'], 'settings': row['settings'],
                     'reference_readback': row['reference_settings'],
                     'raw': {k: row['raw'][k] for k in FIELDS},
                     'fixed_delay': {k: row['fixed_delay'][k] for k in FIELDS},
                     'reference_stats': row['raw']['reference'], 'candidate_stats': row['raw']['candidate'],
                     'input_sha256': manifests['candidate']['input_sha256'],
                     'output_sha256': {label: m['output_sha256'] for label, m in manifests.items()}})
    ref = json.loads((directory/'calibration/reference/manifest.json').read_text())
    candidate = json.loads((directory/'calibration/candidate-manifest.json').read_text())
    return {'run': directory.name, 'case_count': data['case_count'], 'sample_rate': data['rate'],
            'block_size': data['block'], 'dsp_lab': data['dsp_lab'], 'source': data['source'],
            'calibration': data['calibration'], 'policy': data['policy'],
            'reference_plugin_sha256': ref['plugin_sha256'],
            'candidate_plugin_sha256': candidate['plugin_sha256'], 'rows': rows}


def repeat_check(baseline, other):
    rows = json.loads((other/'summary.json').read_text())['rows']
    result = []
    for row in rows:
        paths = [baseline/row['path'], other/row['path']]
        for role, name in [('reference', 'reference/output.wav'), ('candidate', 'candidate.wav')]:
            rate_a, a = wavfile.read(paths[0]/name)
            rate_b, b = wavfile.read(paths[1]/name)
            if rate_a != rate_b or a.shape != b.shape:
                raise ValueError('Repeat comparison requires identical rate and frame/channel counts')
            result.append({'id': row['id'], 'role': role, 'sample_bytes_identical': a.tobytes() == b.tobytes(),
                           'max_absolute_error': float(np.max(np.abs(a.astype('float64')-b)))})
    return {'baseline': baseline.name, 'other': other.name, 'comparisons': result}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('runs', nargs='+', type=Path)
    ap.add_argument('--output', required=True, type=Path)
    ap.add_argument('--repeat-against', type=Path, help='compare selected same-rate repeat/block runs against this baseline')
    ap.add_argument('--repeat-run', type=Path, action='append', default=[])
    ap.add_argument('--installer', type=Path)
    args = ap.parse_args()
    runs = [summarize(p) for p in args.runs]
    result = {'status': 'measurements_complete_not_sonic_parity', 'case_pairs': sum(r['case_count'] for r in runs),
              'runs': runs, 'notes': [
                  'Actual VoxShift VST2 vs normally licensed Little AlterBoy VST3; no DSP model substitution.',
                  'All metrics are unfitted; fixed-delay metrics use one neutral impulse calibration per run.',
                  'Fresh-instance startup transients, preroll and one-second tails are retained.',
                  'Captured Little AlterBoy wet silence has a decaying startup DC transient; VoxShift is silent.',
                  'No listening verdict, universal fidelity threshold or MPC hardware claim is asserted.'],
              'repeat_checks': [repeat_check(args.repeat_against, p) for p in args.repeat_run]}
    if args.installer:
        result['installer'] = {'name': args.installer.name, 'sha256': sha256(args.installer),
                               'bytes': args.installer.stat().st_size}
    write_json(args.output, result)
    print(f"Exported {result['case_pairs']} comparison pairs to {args.output}")


if __name__ == '__main__':
    main()
