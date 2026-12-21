#!/usr/bin/env python3
"""Separately declared original-source 2048-frame functional scope smoke.

This is the root-requested control scope check, added after B088 harness
preflight. It does not change B088/finalist thresholds or perform fidelity work.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, toolchain, write_json

from functional_gates import DEFAULTS, HOST, IMPULSE_AT, MAPPING, RATE, delta, digest, probes

ORIGINAL = Path('/private/tmp/voxshift-f300-comparators/original/project/build/native/voxshift.dylib')
EXPECTED_SHA = '6f2fd82a0a15a3bdd34b68a4a9c5a850d0ce01ed3b49c10b70883bf7483dc46b'
DELAY = 2048
ATOL = 1e-6


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    signals, rows, captures = probes(), [], {}
    frozen = {'objective': 'known-source released original finite/native mapping scope smoke; not B088/finalist fidelity',
              'binary': str(ORIGINAL), 'binary_sha256': EXPECTED_SHA,
              'script_sha256': sha256(__file__), 'candidate_host_sha256': sha256(HOST),
              'synthetic_recipe_script_sha256': sha256(Path(__file__).with_name('functional_gates.py')),
              'dsp_lab': toolchain(), 'rate': RATE, 'block': 128,
              'expected_reported_and_measured_delay_samples': DELAY,
              'fixed_source_mapping_max_abs_error_atol': ATOL,
              'reset': 'fresh process/instance; controls before mains-on',
              'gain_fit': False, 'delay_fit': False, 'normalization': 'none',
              'no_private_inputs_or_vendor_capture': True,
              'cases': {mode: {**DEFAULTS, **MAPPING[mode]} for mode in ('neutral', 'dry-stress', 'bypass-stress')},
              'input_float32_sha256': {key: digest(audio) for key, audio in signals.items()}}
    write_json(output/'policy-and-freeze.json', frozen)
    try:
        if sha256(ORIGINAL) != EXPECTED_SHA:
            raise ValueError('Known-source original binary changed')
        for mode, controls in frozen['cases'].items():
            for probe in ('impulse', 'noise', 'silence'):
                source = signals[probe]
                for repeat in ((0, 1) if probe == 'noise' else (0,)):
                    directory = output/'captures'/f'{probe}-{mode}-r{repeat}'
                    directory.mkdir(parents=True, exist_ok=False)
                    config = {'plugin': str(ORIGINAL), 'rate': RATE, 'block': 128, 'controls': controls}
                    write_json(directory/'config.json', config)
                    try:
                        audio = render_float32([sys.executable, HOST, directory/'config.json', directory/'manifest.json'], source)
                        manifest = json.loads((directory/'manifest.json').read_text())
                        expected = np.zeros_like(source)
                        expected[DELAY:] = source[:-DELAY]
                        difference = delta(expected, audio)
                        latency = [int(np.argmax(np.abs(audio[:, channel])))-IMPULSE_AT for channel in range(2)] if probe == 'impulse' else None
                        row = {'id': f'{probe}/{mode}/r{repeat}',
                               'pass': manifest['reported_latency_samples'] == DELAY and difference['max_abs_error'] <= ATOL and (latency is None or latency == [DELAY]*2),
                               'reported_latency_samples': manifest['reported_latency_samples'],
                               'measured_impulse_peak_delay_samples': latency,
                               'input_sha256': digest(source), 'output_sha256': digest(audio),
                               'peak': float(np.max(np.abs(audio))), 'rms': float(rms(audio, dtype=np.float64)),
                               'fixed_source_mapping': difference}
                        if repeat:
                            repeated = delta(captures[(probe, mode)], audio)
                            row.update(fresh_process_reset_repeat=repeated,
                                       **{'pass': row['pass'] and repeated['byte_equal']})
                        else:
                            captures[(probe, mode)] = audio
                        rows.append(row)
                        write_json(directory/'scalars.json', row)
                    except Exception as error:
                        row = {'id': f'{probe}/{mode}/r{repeat}', 'pass': False,
                               'error': str(error), 'error_type': type(error).__name__}
                        rows.append(row)
                        write_json(directory/'failure.json', row)
        rows.append({'id': 'binary-unchanged', 'pass': sha256(ORIGINAL) == EXPECTED_SHA})
        passed = all(row['pass'] for row in rows)
        result = {'pass': passed, 'row_count': len(rows), 'failed_count': sum(not row['pass'] for row in rows),
                  'policy_and_freeze': frozen, 'rows': rows,
                  'scope': 'Original 2048-frame mapping only; B088/finalists have a separately declared 2417-reported/2419-neutral-wet contract.'}
        write_json(output/'summary.json', result)
        print(json.dumps({'summary': str(output/'summary.json'), 'pass': passed, 'failed': result['failed_count']}))
        return 0 if passed else 1
    except Exception as error:
        write_json(output/'failure.json', {'pass': False, 'error': str(error), 'rows': rows})
        raise


if __name__ == '__main__':
    raise SystemExit(main())
