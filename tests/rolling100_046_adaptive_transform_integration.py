"""Opt-in actual engine per-generation source-band transforms and fixed preservation.

Run with immutable DSP Lab efad and --output NEW --before FROZEN_PRE046_HEADERS.
Synthetic controlled-source tests only; no hardware, listening or quality/default gate.
"""
from __future__ import annotations
import argparse
import dataclasses
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

from dsp_lab.cpp import get_include
from dsp_lab.metrics import harmonic_trajectory_projection
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[1]
PIN = 'efad9cf9ab572b5a75f5a61f5e653a7e1c720c61'


def encode(value):
    if isinstance(value, complex):
        return [value.real, value.imag]
    raise TypeError(type(value).__name__)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--before', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    frozen = output / 'frozen'
    shutil.copytree(ROOT / 'plugins/VoxShift/src', frozen)
    probes = ['rolling100_046_adaptive_transform_probe.cpp', 'rolling100_040_legacy_probe.cpp']
    for name in probes:
        shutil.copy2(Path(__file__).with_name(name), output / name)
    shutil.copy2(__file__, output / Path(__file__).name)
    package = toolchain()
    if package.get('editable_install') or package.get('source_commit') != PIN:
        raise RuntimeError('Immutable efad9cf required')
    include = get_include()
    compiler = os.environ.get('CXX', 'c++')
    flags = ['-std=c++17', '-O2', '-Wall', '-Wextra', '-pedantic']
    if platform.system() == 'Darwin':
        sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip()
        flags += ['-isystem', sdk + '/usr/include/c++/v1']
    hashes = {p.name: sha256(p) for p in frozen.glob('*.h')}
    report = {
        'schema': 'voxshift-rolling100-046-integration-v1', 'status': 'running',
        'objective': 'Integrate opt-in captured-source adaptive cycle sizes and common2048 FFT coefficients without changing fixed2048 audio.',
        'limits': ['Synthetic actual-engine only; no native wrapper, device, listening, CPU timing, vocals or production promotion.',
                   'The 192k/65Hz witness holds tracker frequency at known truth; it cannot qualify F0 tracking.',
                   'No universal output Nyquist, changing-note alias or latency claim from source oversampling.',
                   'Wide bounded storage increases engine size; memory and CPU device qualification remain.'],
        'prospective_gates': {
            'legacy': 'Exact unfitted output, stems and49 observations, five rates ×six prior profiles, automation/reset/tail, FP off/fast.',
            'adaptive': '60 capture/size/stereo/fault/reset combinations across five rates, fourF0 and three envelopes, FP off/fast.',
            'raw_source_witness': '192k/65Hz h1200 amplitude .018..022; h848 folded amplitude <.0002; historical folded+mirror >.018.',
            'callback_cpp_allocations_and_deallocations': 0,
            'live_render': 'Diagnostic unfitted known-band projection only. No independent pitch, formant, listening or latency gate.'},
        'dsp_lab': package, 'python': sys.executable, 'source_sha256': hashes,
        'before_sha256': {p.name: sha256(p) for p in args.before.glob('*.h')},
        'test_sha256': {name: sha256(output / name) for name in probes},
        'runner_sha256': sha256(Path(__file__)),
        'compiler_version': subprocess.check_output([compiler, '--version'], text=True), 'runs': {}}
    destination = output / 'summary.json'
    write_json(destination, report)
    import numpy as np
    for fp in ['off', 'fast']:
        row = {'builds': [], 'legacy': {}, 'render': {}}
        report['runs'][fp] = row
        for name, source, probe in [('actual', frozen, probes[0]),
                                    ('before', args.before, probes[1]), ('after', frozen, probes[1])]:
            binary = output / (name + '-' + fp)
            command = [compiler, *flags, '-ffp-contract=' + fp, '-I' + str(include), '-I' + str(source),
                       str(output / probe), '-o', str(binary)]
            built = subprocess.run(command, capture_output=True, text=True, timeout=90)
            row['builds'].append({'name': name, 'command': command, 'returncode': built.returncode,
                                  'stdout': built.stdout, 'stderr': built.stderr})
            write_json(destination, report)
            if built.returncode:
                raise RuntimeError(built.stderr)
            row['builds'][-1]['binary_sha256'] = sha256(binary)
            if name == 'actual':
                result = subprocess.run([str(binary)], capture_output=True, text=True, timeout=90)
                row['actual'] = {'returncode': result.returncode, 'stderr': result.stderr,
                                 'result': json.loads(result.stdout)}
                for mode in ['fixed', 'adaptive']:
                    path = output / ('render-' + mode + '-' + fp + '.f32')
                    with path.open('wb') as stream:
                        subprocess.run([str(binary), 'render', mode], stdout=stream, check=True, timeout=90)
                    audio = np.fromfile(path, dtype='<f4').reshape(-1, 4)
                    phase = np.arange(len(audio)) * 32.5 / 192000.
                    values = {'sha256': sha256(path), 'frames': len(audio), 'sample_rate': 192000,
                              'source_hz': 65., 'source_harmonic': 1200, 'pitch_ratio': .5, 'formant_ratio': .5,
                              'tracker_policy': 'held at supplied65Hz via test-only friend; real voicing and production capture/render code',
                              'projection': {}}
                    for ch, label in enumerate(['input', 'output', 'periodic', 'innovation']):
                        metric = harmonic_trajectory_projection(audio, phase, 192000., harmonic_indices=[1, 848, 1200, 1696, 2400],
                            start_frame=76800, channel=ch, window='rectangular')
                        values['projection'][label] = json.loads(json.dumps(dataclasses.asdict(metric), default=encode))
                    row['render'][mode] = values
            else:
                path = output / ('legacy-' + name + '-' + fp + '.bin')
                with path.open('wb') as stream:
                    subprocess.run([str(binary)], stdout=stream, check=True, timeout=180)
                row['legacy'][name] = {'sha256': sha256(path), 'bytes': path.stat().st_size}
            write_json(destination, report)
        row['legacy_bitwise_equal'] = row['legacy']['before'] == row['legacy']['after']
        row['passed'] = row['legacy_bitwise_equal'] and row['actual']['result']['passed'] and row['actual']['returncode'] == 0
        write_json(destination, report)
    report['frozen_sources_unchanged'] = hashes == {p.name: sha256(p) for p in frozen.glob('*.h')}
    report['status'] = 'passed' if all(r['passed'] for r in report['runs'].values()) and report['frozen_sources_unchanged'] else 'failed'
    write_json(destination, report)
    print(json.dumps({'status': report['status'], 'summary': str(destination)}, indent=2))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
