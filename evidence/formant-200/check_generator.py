#!/usr/bin/env python3
"""Check frozen F200 generated models without reading any audio or private data."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'comparison'))
import formant200_models as models
from dsp_lab.provenance import sha256, write_json


def run(model_root, report):
    manifest_path = model_root/'candidates.json'
    manifest = json.loads(manifest_path.read_text())
    rows = manifest['candidates']
    keys = ('phase_offset', 'support_scale', 'gain_exponent', 'placement')
    assert len(rows) == 84 and len({tuple(r[k] for k in keys) for r in rows}) == 84
    expected = models.grid()
    for row, declared in zip(rows, expected, strict=True):
        assert {k: row[k] for k in declared} == declared
        project = Path(row['project_dir'])
        provenance = json.loads((project/'model-provenance.json').read_text())
        assert provenance['declaration'] == row
        assert provenance['generator_sha256'] == sha256(Path(models.__file__))
        for path, digest in provenance['source_sha256'].items():
            assert sha256(project/path) == digest
        assert sha256(project/'plugin.json') == provenance['manifest_sha256']
    # Independent normalized-T equation check, at both edges and center of S.
    for row in rows:
        for j in range(257):
            ratio = .5*4**(j/256)
            support = row['support_scale']/ratio
            phase = row['phase_offset']
            for distance in (-support, 0, support):
                excursion = ratio*distance+phase*(ratio-1)-distance
                assert abs(excursion) <= abs(ratio-1)*(support+phase)+1e-12
    source = (model_root/'C058/src/VoiceEngine.h').read_text()
    for text, args in ((source.replace('ratio,0.5f', 'ratio,0.4f'), (1., 1., .5)),
                       (source, (1.6, 1., .5))):
        try:
            models.patch_grain(text, *args)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid patch accepted')
    frozen = json.loads((ROOT/'evidence/formant-100/finalists-frozen.json').read_text())
    originals = {r['candidate_id']: r for r in frozen['candidates']}
    anchors = {}
    for row in rows:
        if row['exact_anchor']:
            project = Path(row['project_dir'])
            hashes = {Path(p).name: h for p, h in originals[row['exact_anchor']]['source_sha256'].items()}
            for name, digest in hashes.items():
                assert sha256(project/'src'/name) == digest
            anchors[row['candidate_id']] = {'original': row['exact_anchor'], 'source_sha256': hashes}
    sdk = subprocess.run(['xcrun', '--show-sdk-path'], check=True, capture_output=True,
                         text=True).stdout.strip()
    native_ids = ('C004', 'C058', 'C059', 'C086', 'C087')
    for candidate in native_ids:
        command = ['c++', '-std=c++17', '-isysroot', sdk, '-isystem',
                   str(Path(sdk)/'usr/include/c++/v1'), '-x', 'c++', '-fsyntax-only',
                   str(model_root/candidate/'src/VoiceEngine.h')]
        command += ['-D'+str(k)+'='+str(v) for k, v in models.DEFINITIONS.items()]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stderr)
    result = {'status': 'passed', 'audio_read': False, 'unique_grid_members': 84,
              'source_excursion_checks': 84*257*3, 'ratio_domain': [.5, 2.],
              'native_header_checks': list(native_ids), 'macos_sdk': sdk,
              'failure_guards': ['changed_anchor_rejected', 'off_grid_phase_rejected'],
              'manifest_sha256': sha256(manifest_path),
              'generator_sha256': sha256(Path(models.__file__)),
              'check_script_sha256': sha256(Path(__file__)), 'anchors': anchors,
              'limits': 'Equation and source correctness checks; no fidelity/listening/hardware claim'}
    write_json(report, result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--models', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.models, args.report), indent=2))
