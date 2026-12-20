#!/usr/bin/env python3
"""One-pass VoxShift frozen validation policy; hosting/metrics stay in DSP Lab.

The root authorizes this entry point only after finalists are explicitly frozen.
See manifest-schema.json for the required, predeclared identities and classes.
"""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace

_early = argparse.ArgumentParser(add_help=False)
_early.add_argument('--comparison-dir', type=Path, default=Path.cwd()/'comparison')
_known, _ = _early.parse_known_args()
sys.path.insert(0, str(_known.comparison_dir.resolve(strict=True)))
import formant_study as study
from dsp_lab.provenance import sha256, write_json

FORMANTS = [-12., -6., -3., 0., 3., 6., 12.]
METRICS = {'snr_db': 1, 'correlation': 1, 'residual_rms_dbfs': -1,
           'envelope_rmse': -1, 'spectral_magnitude_rmse_db': -1,
           'absolute_level_delta_db': -1}


def check_file(entry):
    path = Path(entry['path']).resolve(strict=True)
    if sha256(path) != entry['sha256']:
        raise ValueError('Frozen file hash mismatch: ' + str(path))
    return path


def measurements(row, mode):
    result = dict(row[mode])
    result['absolute_level_delta_db'] = abs(result['level_delta_db'])
    return result


def aggregate(rows, labels, nonzero):
    """Exactly half each actual class; equal probes, then equal formants."""
    selected = [r for r in rows if not nonzero or r['settings']['Formant'] != 0]
    result = {}
    for mode in ('raw', 'fixed_delay'):
        classes = {}
        for label in ('natural', 'synthetic'):
            probes = {}
            for probe in labels:
                if labels[probe] != label:
                    continue
                members = [r for r in selected if r['id'].split('/')[0] == probe]
                values = {}
                for metric in METRICS:
                    items = [measurements(r, mode)[metric] for r in members]
                    values[metric] = (sum(items)/len(items)
                                      if items and all(x is not None and math.isfinite(x) for x in items)
                                      else None)
                probes[probe] = values
            classes[label] = {'probes': probes, 'mean': {
                m: sum(p[m] for p in probes.values())/len(probes)
                if all(p[m] is not None for p in probes.values()) else None for m in METRICS}}
        result[mode] = {'classes': classes, 'class_balanced_mean': {
            m: (classes['natural']['mean'][m] + classes['synthetic']['mean'][m])/2
            if all(classes[c]['mean'][m] is not None for c in classes) else None for m in METRICS}}
    return result


def validate_matrix(summary, probes):
    if summary['rate'] != 48000 or summary['block'] != 128:
        raise ValueError('Validation requires 48000 Hz / 128 frames')
    expected = {(p, f) for p in probes for f in FORMANTS}
    actual = [(r['id'].split('/')[0], float(r['settings']['Formant'])) for r in summary['rows']]
    if len(actual) != 42 or set(actual) != expected or len(set(actual)) != 42:
        raise ValueError('Expected the exact six-input / seven-formant matrix')
    if any(r['settings'] != study.controls(r['settings']['Formant']) for r in summary['rows']):
        raise ValueError('Isolated formant controls differ')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--baseline-summary', type=Path, required=True)
    parser.add_argument('--comparison-dir', type=Path, default=Path.cwd()/'comparison')
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    manifest = study.read_json(args.manifest)
    if manifest.get('status') != 'finalists frozen':
        raise ValueError('A frozen finalist manifest is required')
    candidates = manifest['candidates']
    for frozen_file in manifest.get('frozen_manifest_linkage', []):
        check_file(frozen_file)
    probes = [p['id'] for p in manifest['probes']]
    labels = {p['id']: p['class'] for p in manifest['probes']}
    if len(probes) != 6 or len(labels) != 6 or set(labels.values()) != {'natural', 'synthetic'}:
        raise ValueError('Declare exactly six unique probes with both actual classes')
    if not 1 <= len(candidates) <= 3 or len({c['id'] for c in candidates}) != len(candidates):
        raise ValueError('Freeze one to three unique finalists')
    for c in candidates:
        if Path(c['id']).name != c['id'] or c['id'] in ('.', '..'):
            raise ValueError('Candidate ID must be a directory basename')
        check_file(c['binary'])
        if not c['sources']:
            raise ValueError('Frozen source identities are required')
        for source in c['sources']:
            check_file(source)
    inputs = [check_file(e) for e in manifest['inputs']]
    baseline_path = args.baseline_summary.resolve(strict=True)
    baseline = study.read_json(baseline_path)
    validate_matrix(baseline, probes)
    if baseline['candidate_sha256'] != manifest['baseline_binary_sha256']:
        raise ValueError('Fresh baseline is not the frozen original binary')
    reference = Path(manifest.get('reference_path', str(study.REFERENCE)))
    baseline_rows = {r['id']: r for r in baseline['rows']}
    destination = args.output_root.resolve()
    report_path = args.report.resolve()
    if report_path.exists() or any((destination/c['id']).exists() for c in candidates):
        raise FileExistsError('One-pass validation refuses existing results')
    identity = {'manifest': str(args.manifest.resolve()), 'manifest_sha256': sha256(args.manifest),
                'baseline_summary': str(baseline_path), 'baseline_summary_sha256': sha256(baseline_path),
                'adapter_sha256': sha256(__file__),
                'frozen_manifest_linkage': manifest.get('frozen_manifest_linkage', [])}
    report = {'status': 'fresh_validation', 'identity': identity,
              'created_utc': datetime.now(timezone.utc).isoformat(),
              'classes': labels, 'policy': 'Frozen candidates only; no fitting, tuning or selection. '
              'Raw and one neutral impulse fixed delay; historical heldout labels ignored. '
              'Equal class weights 50/50; equal probes within class; equal formants within probe.',
              'baseline_aggregate_all': aggregate(baseline['rows'], labels, False),
              'baseline_aggregate_nonzero': aggregate(baseline['rows'], labels, True),
              'candidates': []}
    write_json(report_path.parent/'started.json', identity)
    for candidate in candidates:
        output = destination/candidate['id']
        summary = study.run(SimpleNamespace(
            rate=48000, block=128, formants=','.join(map(str, FORMANTS)),
            input=inputs, probes=','.join(probes), split='all', plan=False,
            candidate=check_file(candidate['binary']), reference=reference,
            reuse_reference=baseline_path.parent, output=output,
            candidate_source=[check_file(e) for e in candidate['sources']],
            candidate_define=candidate.get('defines', [])))
        validate_matrix(summary, probes)
        summary.update(split='fresh_validation', split_membership={p:'fresh_validation' for p in probes},
                       actual_input_classes=labels, frozen_validation=identity)
        rows = []
        for row in summary['rows']:
            row.update(split='fresh_validation', actual_input_class=labels[row['id'].split('/')[0]])
            write_json(output/row['path']/'comparison.json', row)
            before = baseline_rows[row['id']]
            item = {'id': row['id'], 'settings': row['settings'], 'split': 'fresh_validation',
                    'actual_input_class': row['actual_input_class'], 'baseline': before, 'candidate': row,
                    'delta_candidate_minus_baseline': {}, 'improvement': {}}
            for mode in ('raw', 'fixed_delay'):
                a, b = measurements(row, mode), measurements(before, mode)
                delta = {m:a[m]-b[m] if a[m] is not None and b[m] is not None else None for m in METRICS}
                item['delta_candidate_minus_baseline'][mode] = delta
                item['improvement'][mode] = {m:delta[m]*direction if delta[m] is not None else None
                                             for m, direction in METRICS.items()}
            rows.append(item)
        write_json(output/'summary.json', summary)
        run = study.read_json(output/'run.json')
        run.update(split='fresh_validation', split_membership=summary['split_membership'],
                   actual_input_classes=labels, frozen_validation=identity)
        write_json(output/'run.json', run)
        study.listening_page(output, summary['rows'])
        worst = {}
        for subset in ('all', 'nonzero'):
          worst[subset] = {}
          subset_rows = [r for r in rows if subset == 'all' or r['settings']['Formant'] != 0]
          for mode in ('raw', 'fixed_delay'):
            worst[subset][mode] = {}
            for metric in METRICS:
                eligible = [r for r in subset_rows if r['improvement'][mode][metric] is not None]
                worst[subset][mode][metric] = {
                    'worst': min(({'id': r['id'], 'improvement': r['improvement'][mode][metric],
                                   'delta': r['delta_candidate_minus_baseline'][mode][metric]}
                                  for r in eligible), key=lambda r:r['improvement'], default=None),
                    'regression_count': sum(r['improvement'][mode][metric] < 0 for r in eligible),
                    'undefined_count': len(subset_rows)-len(eligible)}
        for file in [candidate['binary'], *candidate['sources'], *manifest['inputs']]:
            check_file(file)
        aggregate_all = aggregate(summary['rows'], labels, False)
        aggregate_nonzero = aggregate(summary['rows'], labels, True)
        mixed_score = {}
        for subset, values in [('all', aggregate_all), ('nonzero', aggregate_nonzero)]:
            mixed_score[subset] = {}
            for mode in ('raw', 'fixed_delay'):
                baseline_mean = report['baseline_aggregate_'+subset][mode]['class_balanced_mean']
                mean = values[mode]['class_balanced_mean']
                mixed_score[subset][mode] = 0.5 * (
                    mean['residual_rms_dbfs'] - baseline_mean['residual_rms_dbfs'] +
                    mean['spectral_magnitude_rmse_db'] - baseline_mean['spectral_magnitude_rmse_db'])
        report['candidates'].append({'id': candidate['id'], 'output': str(output),
            'frozen_identity': candidate, 'calibration': summary['calibration'],
            'aggregate_all': aggregate_all,
            'aggregate_nonzero': aggregate_nonzero,
            'declared_mixed_db_score': mixed_score,
            'declared_mixed_db_score_policy': '0.5*(class-balanced residual_rms_dbfs delta + class-balanced spectral_magnitude_rmse_db delta); negative improves; descriptive only, no selection',
            'worst_metric_regressions': worst, 'rows': rows})
        write_json(report_path, report)
    report['completed'] = True
    write_json(report_path, report)
    print(report_path)


if __name__ == '__main__':
    main()
