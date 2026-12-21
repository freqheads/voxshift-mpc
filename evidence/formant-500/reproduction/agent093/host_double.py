"""Test-only VoxShift static manifest double; never loads a plugin or native ABI."""
import json
from pathlib import Path
import sys

import numpy as np
from dsp_lab.provenance import sha256, toolchain, write_json


def main():
    config_path, manifest_path = map(Path, sys.argv[1:3])
    config = json.loads(config_path.read_text())
    mode = Path(config['plugin']).read_text()
    raw = sys.stdin.buffer.read()
    source = np.frombuffer(raw, dtype='<f4').reshape(-1, 2)
    parameters = [('Output', -24, 12), ('Pitch', -12, 12), ('Formant', -12, 12),
                  ('Link', 0, 1), ('Mode', 0, 2), ('Drive', 0, 100),
                  ('Mix', 0, 100), ('Bypass', 0, 1)]
    manifest = {'settings': config['controls'], 'readback': {
        name: {'units': config['controls'][name],
               'normalized': (config['controls'][name]-lo)/(hi-lo)}
        for name, lo, hi in parameters},
        'reported_latency_samples': 2048, 'sample_rate': config['rate'],
        'block_size': config['block'], 'frames': len(source), 'program': 0,
        'reset': 'fresh instance; controls before mains-on',
        'host_latency_compensation': False, 'normalization': 'none',
        'plugin_sha256': sha256(config['plugin']), 'dsp_lab': toolchain(),
        'test_double': True}
    if mode.startswith('manifest:'):
        key = mode.split(':', 1)[1]
        replacements = {'plugin_sha256': '0'*64, 'settings': {}, 'sample_rate': 1,
                        'block_size': 1, 'frames': 1, 'program': 1,
                        'reset': 'reused instance', 'host_latency_compensation': True,
                        'normalization': 'peak', 'dsp_lab': {},
                        'reported_latency_samples': -1}
        manifest[key] = replacements[key]
    if mode == 'nonfinite-readback':
        # JSON NaN is deliberately malformed; the adapter must reject it.
        manifest['readback']['Pitch']['units'] = float('nan')
        manifest_path.write_text(json.dumps(manifest))
    else:
        write_json(manifest_path, manifest)
    if mode == 'exit':
        write_json(manifest_path.with_name('worker-failure.json'), {'test_double': True})
        raise RuntimeError('intentional test-double child failure')
    output = np.array(source, copy=True)
    if mode == 'short':
        output = output[:-1]
    if mode == 'nonfinite':
        output[0, 0] = float('nan')
    if mode == 'mutate-binary':
        Path(config['plugin']).write_text('changed after frozen preflight')
    sys.stdout.buffer.write(output.astype('<f4').tobytes())


if __name__ == '__main__':
    main()
