#!/usr/bin/env python3
"""Finalize the scalar summary, retaining initial reports and build provenance.

Run agent022_build_uncompensated.py first in a fresh permitted output tree.
The original source/build recipe stays frozen because its hash is bound by
the completed builds. This finalizer corrects its handwritten H250 rounding
mistake from the already-correct retained scalar values; no DSP/build changes.
"""
from pathlib import Path
import hashlib
import json
import shutil

E = Path(__file__).resolve().parent
B = Path('/private/tmp/voxshift-p100-models/C010-r4-uncompensated')


def record(path):
    p = Path(path)
    return {'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}


def main():
    report_path = E / 'agent022-report.json'
    report = json.loads(report_path.read_text())
    assert 'report_scalar_correction' not in report
    initial_md = Path(report['report']['path'])
    assert record(initial_md) == report['report']
    data_path = E / 'agent022-retained-levels.json'
    assert record(data_path) == report['retained_levels']
    data = json.loads(data_path.read_text())
    stats = {r['profile']: r['max_abs_pattern_residual_dB'] for r in data['within_profile_pattern_residuals']}
    assert abs(stats['H125'] - 0.21980203620222927) < 1e-12
    assert abs(stats['H250'] - 0.3393332333648873) < 1e-12
    archive = B / 'initial-report-before-scalar-correction'
    assert not archive.exists()
    archive.mkdir()
    preserved = []
    for p in (initial_md, report_path):
        q = archive / p.name
        shutil.copy2(p, q)
        assert record(p)['sha256'] == record(q)['sha256']
        preserved.append(record(q))
    inventory = archive / 'inventory.json'
    inventory.write_text(json.dumps({'original_reports': preserved, 'reason': 'Handwritten H250 residual .044 dB omitted the P-12 row; correct max .339333 dB was always in retained-levels.json.'}, separators=(',', ':')) + '\n')
    text = initial_md.read_text()
    assert text.count('within 0.220 and 0.044 dB respectively.') == 1
    initial_md.write_text(text.replace('within 0.220 and 0.044 dB respectively.', 'within 0.220 and 0.339 dB respectively.'))
    report['report'] = record(initial_md)
    report['source_build_recipe'] = report['reproduction']
    report['reproduction'] = record(__file__)
    report['report_scalar_correction'] = {'initial_reports': record(inventory), 'correct_H250_max_residual_dB': stats['H250'], 'scope': 'Human-readable scalar summary only; retained values, source, binaries, ABI and prospective plan unchanged.'}
    report['source_build_interruption'] = record(E / 'agent022_attempt001_timeout.json')
    report_path.write_text(json.dumps(report, separators=(',', ':')) + '\n')
    total = sum(p.stat().st_size for p in E.glob('agent022*') if p.is_file())
    assert total < 100000, total
    print(json.dumps({'report': record(report_path), 'numbered_artifact_bytes': total, 'H250_correct_max_residual_dB': stats['H250']}))


if __name__ == '__main__':
    main()
