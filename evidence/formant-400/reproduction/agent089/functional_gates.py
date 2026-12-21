#!/usr/bin/env python3
"""F400 agent089: plugin policy for neutral/dry/bypass/latency native gates.

Only synthetic inputs are generated. No private F400 inputs or vendor plugin
are read. DSP Lab supplies process transport, signal primitives and metrics;
the existing VoxShift candidate_host supplies all native ABI/control handling.
Fresh-instance reset repeats are intentionally distinct from same-instance reset.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import normal_noise, stereo, time_axis, tone
from dsp_lab.waveform import compare


WORKTREE = Path('/private/tmp/voxshift-formant-400')
HOST = WORKTREE/'comparison/candidate_host.py'
sys.path.insert(0, str(HOST.parent))
from candidate_host import DEFAULTS

B088 = Path('/private/tmp/voxshift-f300-comparators/B088/project/build/native/voxshift.dylib')
B088_SHA = '078780f61411ebdf1cf4345fed50d8c7c848615f6c8769b54b9ed6284f1b6ac4'
RATE = 48000
BLOCKS = (128, 37, 512)
N = 57600
IMPULSE_AT = 12000
EXPECTED_REPORTED = 2417
EXPECTED_WET_PEAK = 2419
EXPECTED_DRY_DELAY = 2417
TRANSPARENT_ATOL = 1e-6
MAPPING = {
    'neutral': {},
    'dry-neutral': {'Mix': 0},
    'dry-stress': {'Pitch': 7, 'Formant': -6, 'Drive': 80, 'Mix': 0},
    'dry-trim': {'Output': -12, 'Pitch': -12, 'Formant': 12, 'Drive': 100, 'Mix': 0},
    'bypass-stress': {'Output': 12, 'Pitch': 12, 'Formant': -12, 'Drive': 100,
                      'Mix': 65, 'Bypass': 1},
    'bypass-robot-link': {'Output': -24, 'Pitch': -7, 'Formant': 6, 'Link': 1,
                          'Mode': 2, 'Drive': 100, 'Mix': 100, 'Bypass': 1},
}


def digest(audio):
    return hashlib.sha256(np.asarray(audio, dtype='<f4').tobytes()).hexdigest()


def probes():
    """Explicit level/seed recipes; no normalization or resampling."""
    impulse = np.zeros((N, 2), dtype=np.float32)
    impulse[IMPULSE_AT] = [.25, -.125]
    noise = np.zeros((N, 2), dtype=np.float32)
    noise[12000:36000] = normal_noise(.0625, (24000, 2), seed=400089).astype(np.float32)
    t = time_axis(RATE, 24000)
    tones = np.zeros((N, 2), dtype=np.float32)
    tones[12000:36000] = stereo(tone(t, 220, amplitude=.125),
                               tone(t, 331, amplitude=.0625)).astype(np.float32)
    return {'impulse': impulse, 'noise': noise, 'tones': tones,
            'silence': np.zeros((N, 2), dtype=np.float32)}


def delta(expected, actual):
    return {'sample_array_equal': bool(np.array_equal(expected, actual)),
            'byte_equal': digest(expected) == digest(actual),
            'different_sample_count': int(np.count_nonzero(expected != actual)),
            'max_abs_error': float(np.max(np.abs(actual.astype(np.float64)-expected.astype(np.float64))))}


def fixed_source(source, gain):
    expected = np.zeros_like(source)
    expected[EXPECTED_DRY_DELAY:] = source[:-EXPECTED_DRY_DELAY]*gain
    return expected


def policy():
    return {
        'agent': '089', 'objective': 'Actual native functional mapping/latency preservation; no fidelity verdict',
        'sample_rate': RATE, 'blocks': list(BLOCKS), 'frames_per_probe': N,
        'controls': {name: {**DEFAULTS, **setting} for name, setting in MAPPING.items()},
        'synthetic_recipe': {
            'impulse': {'frame': IMPULSE_AT, 'left': .25, 'right': -.125},
            'noise': {'seed': 400089, 'normal_sigma': .0625, 'active': [12000, 36000]},
            'tones': {'frequency_hz': [220, 331], 'amplitude': [.125, .0625], 'active': [12000, 36000]},
            'all': {'pre_roll_frames': 12000, 'trailing_frames': 21600,
                    'normalization': 'none', 'resampling': 'none', 'dtype': 'float32'}},
        'acceptance': {
            'readback': 'existing candidate_host checks all eight explicit controls at normalized atol 1e-6',
            'neutral_preservation': 'byte and sample-array identity with known-source B088',
            'dry_bypass_preservation': {'max_abs_error_atol': TRANSPARENT_ATOL,
                                        'byte_identity': 'reported separately; bypass cancellation can round differently'},
            'dry_bypass_source_mapping': {'fixed_delay_frames': EXPECTED_DRY_DELAY,
                                           'max_abs_error_atol': TRANSPARENT_ATOL,
                                           'gain': 'dry obeys Output; bypass ignores Output'},
            'reported_latency_samples': EXPECTED_REPORTED,
            'neutral_impulse_peak_delay_samples': EXPECTED_WET_PEAK,
            'dry_bypass_impulse_peak_delay_samples': EXPECTED_DRY_DELAY,
            'candidate_to_B088_fixed_offset_samples': 0,
            'fresh_process_reset_repeat': 'byte and sample-array identity'},
        'timing': 'one independent neutral impulse calibration per processor; fixed candidate-to-B088 offset across cases; raw views retained; dry/bypass path delays are explicit assertions, never fitted alignment',
        'reset': 'fresh process / fresh instance per capture; controls before mains-on; no discarded warmup; no host latency compensation',
        'scope': '48 kHz synthetic functional gates only; same-instance reset belongs to another gate; wet neutral is colored, and transparency to delayed input is not asserted',
        'failure_policy': 'preserve every attempted capture and failed assertion; continue independent cases; no retries or replacement cases',
    }


class Runner:
    def __init__(self, output, signals):
        self.output = output
        self.signals = signals
        self.rows = []
        self.cache = {}

    def assertion(self, name, passed, **evidence):
        row = {'id': name, 'pass': bool(passed), **evidence}
        self.rows.append(row)
        return row

    def capture(self, identity, plugin, probe, mode, block=128, repeat=0):
        key = (identity, probe, mode, block, repeat)
        if key in self.cache:
            return self.cache[key]
        directory = self.output/'captures'/identity/f'{probe}-{mode}-b{block}-r{repeat}'
        directory.mkdir(parents=True, exist_ok=False)
        setting = {'Formant': int(mode.removeprefix('formant'))} if mode.startswith('formant') else MAPPING[mode]
        controls = {**DEFAULTS, **setting}
        config = {'plugin': str(plugin), 'rate': RATE, 'block': block, 'controls': controls}
        write_json(directory/'config.json', config)
        source = self.signals[probe]
        try:
            audio = render_float32([sys.executable, HOST, directory/'config.json', directory/'manifest.json'], source)
            manifest = json.loads((directory/'manifest.json').read_text())
            self.assertion('capture/'+('/'.join(map(str, key))),
                           manifest['reported_latency_samples'] == EXPECTED_REPORTED and not manifest['host_latency_compensation'],
                           manifest=str(directory/'manifest.json'),
                           output_sha256=digest(audio), input_sha256=digest(source),
                           reported_latency_samples=manifest['reported_latency_samples'],
                           peak=float(np.max(np.abs(audio))), rms=float(rms(audio, dtype=np.float64)))
            write_json(directory/'scalars.json', self.rows[-1])
            result = (audio, manifest)
        except Exception as error:
            failed = {'id': 'capture/'+('/'.join(map(str, key))), 'pass': False,
                      'error': str(error), 'error_type': type(error).__name__}
            self.rows.append(failed)
            write_json(directory/'failure.json', failed)
            result = None
        self.cache[key] = result
        return result

    def calibrate(self, identity, plugin):
        captured = self.capture(identity, plugin, 'impulse', 'neutral')
        if captured is None:
            return None
        audio, manifest = captured
        delays = [int(np.argmax(np.abs(audio[:, ch])))-IMPULSE_AT for ch in range(2)]
        evidence = {'measured_peak_delay_samples': delays,
                    'reported_latency_samples': manifest['reported_latency_samples']}
        self.assertion(f'{identity}/neutral-calibration', delays == [EXPECTED_WET_PEAK]*2,
                       **evidence)
        return evidence

    def mapping(self, identity, plugin, calibration, baseline_calibration):
        offset = None
        if calibration is not None and baseline_calibration is not None:
            offset = calibration['measured_peak_delay_samples'][0]-baseline_calibration['measured_peak_delay_samples'][0]
        self.assertion(f'{identity}/single-fixed-neutral-offset', offset == 0,
                       fixed_offset_samples=offset, expected=0)
        for mode in MAPPING:
            for probe in ('impulse', 'noise', 'tones', 'silence'):
                captured = self.capture(identity, plugin, probe, mode)
                baseline = self.capture('known-source-B088', B088, probe, mode)
                if captured is None or baseline is None:
                    continue
                audio, _ = captured
                base, _ = baseline
                preservation = delta(base, audio)
                preserved = (preservation['byte_equal'] and preservation['sample_array_equal']) if mode == 'neutral' else preservation['max_abs_error'] <= TRANSPARENT_ATOL
                self.assertion(f'{identity}/{probe}/{mode}/B088-preservation', preserved,
                               criterion='byte identity' if mode == 'neutral' else f'max_abs_error <= {TRANSPARENT_ATOL}',
                               **preservation)
                if probe != 'silence' and offset is not None:
                    # The same neutral offset applies even to dry/bypass and all signals.
                    write_json(self.output/'captures'/identity/f'{probe}-{mode}-b128-r0'/'B088-comparison.json',
                               {'raw': compare(base, audio, RATE),
                                'fixed_neutral_offset': compare(base, audio, RATE, offset),
                                'offset_samples': offset})
                if mode != 'neutral':
                    gain = 1 if mode.startswith('bypass') else 10**(MAPPING[mode].get('Output', 0)/20)
                    reconstruction = delta(fixed_source(self.signals[probe], gain), audio)
                    self.assertion(f'{identity}/{probe}/{mode}/fixed-source-mapping',
                                   reconstruction['max_abs_error'] <= TRANSPARENT_ATOL,
                                   expected_delay_samples=EXPECTED_DRY_DELAY, gain=gain,
                                   atol=TRANSPARENT_ATOL, **reconstruction)
        for block in BLOCKS:
            for mode in ('neutral', 'dry-stress', 'bypass-stress'):
                captured = self.capture(identity, plugin, 'impulse', mode, block)
                canonical = self.capture(identity, plugin, 'impulse', mode, 128)
                if captured is None or canonical is None:
                    continue
                audio = captured[0]
                delays = [int(np.argmax(np.abs(audio[:, ch])))-IMPULSE_AT for ch in range(2)]
                expected = EXPECTED_WET_PEAK if mode == 'neutral' else EXPECTED_DRY_DELAY
                self.assertion(f'{identity}/b{block}/{mode}/fixed-latency', delays == [expected]*2,
                               measured_impulse_peak_delay_samples=delays,
                               fixed_expected_delay_samples=expected)
                independence = delta(canonical[0], audio)
                self.assertion(f'{identity}/b{block}/{mode}/block-preservation',
                               independence['byte_equal'], **independence)
        for probe, mode in (('noise', 'neutral'), ('noise', 'dry-stress'),
                            ('noise', 'bypass-stress'), ('tones', 'formant6'),
                            ('tones', 'formant-12')):
            original = self.capture(identity, plugin, probe, mode)
            repeated = self.capture(identity, plugin, probe, mode, repeat=1)
            if original is not None and repeated is not None:
                repeated_delta = delta(original[0], repeated[0])
                self.assertion(f'{identity}/{probe}/{mode}/fresh-process-reset-repeat',
                               repeated_delta['byte_equal'], **repeated_delta)


def assignments(values):
    result = {}
    for value in values:
        identity, path = value.split('=', 1)
        if not identity or any(ch not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for ch in identity):
            raise ValueError('Use a simple alphanumeric candidate ID')
        if identity in result:
            raise ValueError('Duplicate candidate ID')
        result[identity] = path
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', action='append', default=[], metavar='ID=ABSOLUTE_BINARY')
    parser.add_argument('--expected-sha', action='append', default=[], metavar='ID=SHA256')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--plan', action='store_true')
    args = parser.parse_args()
    if args.plan:
        print(json.dumps(policy(), indent=2))
        return 0
    if not args.output or not args.candidate:
        parser.error('--output and at least one --candidate are required')
    candidates = {key: Path(value).resolve() for key, value in assignments(args.candidate).items()}
    expected_shas = assignments(args.expected_sha)
    if set(expected_shas) != set(candidates):
        parser.error('Provide one --expected-sha per candidate, including preflight controls')
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    runner = None
    try:
        if sha256(B088) != B088_SHA:
            raise ValueError('Known-source B088 binary changed')
        identities = {identity: sha256(path) for identity, path in candidates.items()}
        if identities != expected_shas:
            raise ValueError('Candidate binary SHA disagrees with explicit freeze')
        signals = probes()
        write_json(args.output/'policy.json', policy())
        frozen = {'created_utc': datetime.now(timezone.utc).isoformat(),
                  'agent': '089', 'dsp_lab': toolchain(), 'python': sys.executable,
                  'script_sha256': sha256(__file__), 'candidate_host_sha256': sha256(HOST),
                  'git_head': subprocess.check_output(['git', '-C', WORKTREE, 'rev-parse', 'HEAD'], text=True).strip(),
                  'known_source_B088': {'binary': str(B088), 'sha256': B088_SHA},
                  'candidates': {key: {'binary': str(path), 'sha256': identities[key]} for key, path in candidates.items()},
                  'input_float32_sha256': {key: digest(audio) for key, audio in signals.items()},
                  'no_private_inputs_or_vendor_capture': True}
        write_json(args.output/'frozen.json', frozen)
        runner = Runner(args.output, signals)
        baseline_calibration = runner.calibrate('known-source-B088', B088)
        for identity, plugin in candidates.items():
            calibration = runner.calibrate(identity, plugin)
            runner.mapping(identity, plugin, calibration, baseline_calibration)
        runner.assertion('candidate-binaries-unchanged',
                         {key: sha256(path) for key, path in candidates.items()} == identities)
        runner.assertion('known-source-B088-unchanged', sha256(B088) == B088_SHA)
        runner.assertion('candidate-host-unchanged', sha256(HOST) == frozen['candidate_host_sha256'])
        runner.assertion('gate-script-unchanged', sha256(__file__) == frozen['script_sha256'])
        passed = all(row['pass'] for row in runner.rows)
        summary = {'status': 'passed' if passed else 'failed', 'pass': passed,
                   'objective': policy()['objective'], 'policy': policy(), 'provenance': frozen,
                   'row_count': len(runner.rows), 'failed_row_count': sum(not row['pass'] for row in runner.rows),
                   'rows': runner.rows,
                   'scope': policy()['scope'], 'no_reference_fidelity_claim': True}
        write_json(args.output/'summary.json', summary)
        print(json.dumps({'summary': str(args.output/'summary.json'), 'pass': passed,
                          'rows': len(runner.rows), 'failed': summary['failed_row_count']}))
        return 0 if passed else 1
    except Exception as error:
        write_json(args.output/'failure.json', {'status': 'failed', 'pass': False,
                   'error': str(error), 'error_type': type(error).__name__,
                   'rows': [] if runner is None else runner.rows})
        raise


if __name__ == '__main__':
    raise SystemExit(main())
