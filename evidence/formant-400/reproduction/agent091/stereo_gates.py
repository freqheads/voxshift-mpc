#!/usr/bin/env python3
"""VoxShift F400 native stereo routing gates; no fidelity/reference capture.

Shared signals, native subprocess transport, scalar metrics and provenance come
from DSP Lab. VoxShift owns these fixed recipes, routing comparisons and bounds.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import db, rms
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.signals import linear_fade, normal_noise, stereo, time_axis, tone

ROOT = Path('/private/tmp/voxshift-formant-400')
sys.path.insert(0, str(ROOT / 'comparison'))
from candidate_host import DEFAULTS

RATE = 48000
BLOCK = 128
FORMANTS = (0, -3, 3, -12, 12)
ATOL = 1e-6
SEEDS = {'left': 40009101, 'right': 40009102}
HOST = ROOT / 'comparison/candidate_host.py'


def policy():
    return {
        'objective': 'Functional stereo routing, symmetry and isolation using actual compiled VoxShift VST2; no fidelity, listening or hardware conclusion.',
        'sample_rate': RATE, 'block_size': BLOCK, 'formants': list(FORMANTS),
        'controls': {**DEFAULTS, 'Formant': 'each explicitly declared formant'},
        'seeds': SEEDS,
        'timing': 'fresh process and instance per render; controls before mains-on; 0.25 s leading silence, 2 s active, 1 s trailing silence; raw uncompensated timing; nothing discarded',
        'acceptance': {
            'routing': 'Every whole-capture maximum absolute channel-swap, duplicate-mono or induced silent-channel transfer error <= 1e-6 FS; equality is measured without fitted gain, phase, polarity or delay.',
            'strict_channel_independence': 'For differing-pitch and anti-phase inputs, each stereo channel must equal its corresponding separately rendered duplicate-mono channel within 1e-6 FS, across both whole capture and fixed steady window. This separate property can fail from inherited shared-tracker behavior and remains reported.',
            'finite': 'Every capture must have exactly the input frame count, finite float32 stereo output and checked physical control readback (adapter rejects failures).',
            'silent_channel': 'Raw zero-input output is measured and preserved. Only attributable transfer subtracts the same-channel fresh zero-input capture with identical controls and length; this is not an alteration of saved output.',
            'anti_phase': 'Raw channel sum is descriptive because inherited even-order color and shared additive startup need not be odd-symmetric; sign-reversed channel swap remains a hard routing gate.',
            'no_regression': 'No automatic baseline-relative tolerance or exclusion. Each processor receives the same absolute tests; inherited failures remain failures of the named property.'
        },
        'fixed_steady_window_frames': [round(.9 * RATE), round(2.1 * RATE)],
        'input_recipe': 'L:173 Hz sine peak .14 + 346 Hz .045 + 519 Hz .020 phase .13; R:281 Hz .12 +562 Hz .035 phase .27 +843 Hz .015; independent Gaussian sd .0003 with listed seeds; 30ms linear fades. No peak normalization or resampling.',
        'failure_policy': 'No retries, replacement, normalization, trimming or threshold changes; each failed capture is retained and prevents a complete pass.',
    }


def fixtures():
    t = time_axis(RATE, 2 * RATE)
    left = (tone(t, 173, .14) + tone(t, 346, .045)
            + .020 * np.sin(2 * np.pi * 519 * t + .13)
            + normal_noise(.0003, len(t), seed=SEEDS['left']))
    right = (tone(t, 281, .12) + .035 * np.sin(2 * np.pi * 562 * t + .27)
             + tone(t, 843, .015)
             + normal_noise(.0003, len(t), seed=SEEDS['right']))
    fade = linear_fade(t, 2., .03)
    left, right = left * fade, right * fade
    z = np.zeros_like(left)
    probes = {
        'silence': stereo(z),
        'different_pitch': stereo(left, right),
        'different_pitch_swapped': stereo(right, left),
        'mono_left': stereo(left),
        'mono_right': stereo(right),
        'left_only': stereo(left, z),
        'right_only': stereo(z, right),
        'anti_phase': stereo(left, -left),
        'anti_phase_swapped': stereo(-left, left),
        'mono_negative_left': stereo(-left),
    }
    return {name: np.pad(data, ((RATE // 4, RATE), (0, 0)))
            for name, data in probes.items()}


def metrics(data):
    a = np.asarray(data, dtype=np.float64)
    value = rms(a, dtype=np.float64)
    return {'max_abs_fs': float(np.max(np.abs(a))), 'rms_fs': value,
            'rms_dbfs': db(value), 'nonzero_samples': int(np.count_nonzero(a))}


def difference(actual, expected):
    error = np.asarray(actual, dtype=np.float64) - np.asarray(expected, dtype=np.float64)
    return {**metrics(error), 'within_1e_6_fs': bool(np.max(np.abs(error)) <= ATOL),
            'byte_equal': bool(np.asarray(actual).tobytes() == np.asarray(expected).tobytes())}


def identity(item):
    binary = Path(item['binary']).resolve()
    project = Path(item['source_project']).resolve()
    archive = Path(item['source_archive']).resolve()
    provenance = Path(item['build_identity']).resolve()
    sources = {str(p): sha256(p) for p in sorted((project / 'src').rglob('*')) if p.is_file()}
    sources[str(project / 'plugin.json')] = sha256(project / 'plugin.json')
    return {'label': item['label'], 'binary': str(binary), 'binary_sha256': sha256(binary),
            'source_project': str(project), 'source_files_sha256': sources,
            'source_archive': {'path': str(archive), 'sha256': sha256(archive)},
            'build_identity': {'path': str(provenance), 'sha256': sha256(provenance)}}


def analyze(outputs):
    y = outputs
    begin, end = policy()['fixed_steady_window_frames']
    checks = {
        'different_pitch_channel_swap': difference(y['different_pitch_swapped'], y['different_pitch'][:, ::-1]),
        'anti_phase_channel_swap': difference(y['anti_phase_swapped'], y['anti_phase'][:, ::-1]),
    }
    for name in ('silence', 'mono_left', 'mono_right', 'mono_negative_left'):
        checks[name + '_duplicate_channels'] = difference(y[name][:, 0], y[name][:, 1])
    checks['left_only_no_induced_right_signal'] = difference(y['left_only'][:, 1], y['silence'][:, 1])
    checks['right_only_no_induced_left_signal'] = difference(y['right_only'][:, 0], y['silence'][:, 0])
    independence = {}
    for name, a, b in (
        ('different_pitch_left_vs_mono', y['different_pitch'][:, 0], y['mono_left'][:, 0]),
        ('different_pitch_right_vs_mono', y['different_pitch'][:, 1], y['mono_right'][:, 1]),
        ('anti_phase_left_vs_mono', y['anti_phase'][:, 0], y['mono_left'][:, 0]),
        ('anti_phase_right_vs_negative_mono', y['anti_phase'][:, 1], y['mono_negative_left'][:, 1]),
        ('left_only_active_vs_mono', y['left_only'][:, 0], y['mono_left'][:, 0]),
        ('right_only_active_vs_mono', y['right_only'][:, 1], y['mono_right'][:, 1]),
    ):
        independence[name] = {'whole_capture': difference(a, b),
                              'fixed_steady_window': difference(a[begin:end], b[begin:end])}
    silence = y['silence']
    raw_silence = {
        'whole_capture': metrics(silence),
        'leading_quarter_second': metrics(silence[:RATE // 4]),
        'first_100ms': metrics(silence[:RATE // 10]),
        'fixed_steady_window': metrics(silence[begin:end]),
        'last_half_second': metrics(silence[-RATE // 2:]),
        'first_nonzero_frame': next((int(i) for i in range(len(silence)) if np.any(silence[i] != 0)), None),
        'peak_frame': int(np.argmax(np.abs(silence[:, 0]))),
        'interpretation': 'Raw output from an actually silent stereo input; not crosstalk. No startup samples are excluded from the saved capture or routing gates.'
    }
    anti = y['anti_phase']
    anti_phase = {
        'raw_sum_whole_capture': metrics(anti[:, 0].astype(np.float64) + anti[:, 1]),
        'raw_sum_steady': metrics(anti[begin:end, 0].astype(np.float64) + anti[begin:end, 1]),
        'sum_minus_matched_silence_steady': metrics(
            anti[begin:end, 0].astype(np.float64) + anti[begin:end, 1]
            - silence[begin:end, 0].astype(np.float64) - silence[begin:end, 1]),
        'interpretation': 'Descriptive even-order/common-startup response; zero anti-phase sum is not the declared routing property.'
    }
    return {'routing_checks': checks,
            'routing_pass': all(row['within_1e_6_fs'] for row in checks.values()),
            'strict_independence_checks': independence,
            'strict_independence_pass': all(view['within_1e_6_fs'] for row in independence.values() for view in row.values()),
            'raw_zero_input_output': raw_silence, 'anti_phase_measurements': anti_phase,
            'outputs': {name: {'left': metrics(data[:, 0]), 'right': metrics(data[:, 1])} for name, data in y.items()}}


def run(args):
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    spec_path = args.targets.resolve()
    spec = json.loads(spec_path.read_text())
    items = spec['targets']
    labels = [item['label'] for item in items]
    if not items or len(labels) != len(set(labels)):
        raise ValueError('Provide distinct processor labels')
    before = {item['label']: identity(item) for item in items}
    runtime_paths = [HOST, Path(__file__).resolve(), ROOT / 'requirements-dsp-lab.txt',
                     ROOT / 'docs/DSP_LAB.md', ROOT / 'evidence/formant-400/PROTOCOL.md']
    import dsp_lab.hosts, dsp_lab.signals, dsp_lab.metrics, dsp_lab.provenance
    runtime_paths += [Path(m.__file__) for m in (dsp_lab.hosts, dsp_lab.signals, dsp_lab.metrics, dsp_lab.provenance)]
    runtime_hashes = {str(p): sha256(p) for p in runtime_paths}
    report = {
        'agent': '091', 'created_utc': datetime.now(timezone.utc).isoformat(),
        'policy': policy(), 'targets_manifest': {'path': str(spec_path), 'sha256': sha256(spec_path)},
        'runtime': {'python': sys.executable, 'python_version': sys.version,
                    'python_sha256': sha256(Path(sys.executable).resolve()),
                    'numpy_version': np.__version__, 'platform': platform.platform(),
                    'dsp_lab': toolchain(), 'runtime_files_sha256': runtime_hashes,
                    'repository_git_head': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()},
        'processor_identity_before': before, 'captures': [], 'rows': [], 'failures': [],
    }
    write_json(out / 'declaration.json', report)
    probes = fixtures()
    (out / 'inputs').mkdir()
    inputs = {}
    for name, source in probes.items():
        path = out / 'inputs' / (name + '.wav')
        wavfile.write(path, RATE, source)
        inputs[name] = {'path': str(path), 'sha256': sha256(path), 'frames': len(source),
                        'peak_fs': float(np.max(np.abs(source)))}
    report['inputs'] = inputs
    write_json(out / 'input-manifest.json', {'policy': policy(), 'inputs': inputs})
    write_json(out / 'summary.json', report)
    for item in items:
        label = item['label']
        for formant in FORMANTS:
            outputs = {}
            for name, source in probes.items():
                case = out / label / ('formant-%+d' % formant) / name
                case.mkdir(parents=True, exist_ok=False)
                controls = {**DEFAULTS, 'Formant': formant}
                config = {'plugin': before[label]['binary'], 'rate': RATE, 'block': BLOCK, 'controls': controls}
                write_json(case / 'config.json', config)
                try:
                    audio = render_float32([sys.executable, HOST, case / 'config.json', case / 'manifest.json'], source)
                    wavfile.write(case / 'output.wav', RATE, audio)
                    manifest = json.loads((case / 'manifest.json').read_text())
                    if manifest['plugin_sha256'] != before[label]['binary_sha256']:
                        raise ValueError('Captured binary hash differs from preflight identity')
                    readback_pass = all(abs(manifest['readback'][key]['units'] - value) <= 1e-5 for key, value in controls.items())
                    if not readback_pass:
                        raise ValueError('Physical readback mismatch')
                    manifest.update(input_sha256=inputs[name]['sha256'], output_sha256=sha256(case / 'output.wav'))
                    write_json(case / 'manifest.json', manifest)
                    outputs[name] = audio
                    report['captures'].append({'processor': label, 'formant': formant, 'probe': name,
                        'status': 'captured', 'manifest': str(case / 'manifest.json'),
                        'manifest_sha256': sha256(case / 'manifest.json'), 'output_sha256': sha256(case / 'output.wav'),
                        'reported_latency_samples': manifest['reported_latency_samples'], 'readback_pass': readback_pass})
                except Exception as error:
                    failure = {'processor': label, 'formant': formant, 'probe': name,
                               'type': type(error).__name__, 'error': str(error), 'directory': str(case)}
                    if isinstance(error, subprocess.CalledProcessError) and error.output is not None:
                        (case / 'failed-stdout.bin').write_bytes(error.output)
                    write_json(case / 'failure.json', failure)
                    report['failures'].append(failure)
                write_json(out / 'summary.json', report)
            if len(outputs) == len(probes):
                row = {'processor': label, 'formant': formant, **analyze(outputs)}
                report['rows'].append(row)
                write_json(out / label / ('formant-%+d' % formant) / 'measurements.json', row)
            print(label, 'formant', formant, 'captured', len(outputs), '/', len(probes), flush=True)
            write_json(out / 'summary.json', report)
    after = {item['label']: identity(item) for item in items}
    report['processor_identity_after'] = after
    report['all_processor_identities_unchanged'] = before == after
    report['all_runtime_hashes_unchanged'] = all(sha256(p) == digest for p, digest in runtime_hashes.items())
    report['complete'] = not report['failures'] and len(report['captures']) == len(items) * len(FORMANTS) * len(probes) and len(report['rows']) == len(items) * len(FORMANTS)
    report['routing_pass'] = report['complete'] and report['all_processor_identities_unchanged'] and report['all_runtime_hashes_unchanged'] and all(row['routing_pass'] for row in report['rows'])
    report['strict_independence_pass'] = report['complete'] and all(row['strict_independence_pass'] for row in report['rows'])
    report['conclusion'] = 'Absolute routing gates and the separate strict channel-independence property are reported independently; raw startup, anti-phase sums and every failed property are retained. These synthetic functional probes establish no reference fidelity, sonic identity, listening or hardware verdict.'
    write_json(out / 'summary.json', report)
    print(json.dumps({key: report[key] for key in ('complete', 'routing_pass', 'strict_independence_pass')}, sort_keys=True), flush=True)
    return 0 if report['routing_pass'] and report['strict_independence_pass'] else 2


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--targets', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    try:
        return run(args)
    except Exception as error:
        if args.output.is_dir():
            write_json(args.output / 'run-failure.json', {'type': type(error).__name__, 'error': str(error)})
        raise


if __name__ == '__main__':
    raise SystemExit(main())
