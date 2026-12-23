"""VoxShift-specific synthetic diagnosis for the rolling-renderer campaign.

DSP Lab owns signals, audio transport, scratch, metrics and provenance. This
adapter declares the source recipes, candidate settings and observations only.
No development measurement is a listening or sub-5 ms acceptance verdict.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from dsp_lab.metrics import db, harmonic_levels, rms
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import sha256, write_json
from dsp_lab.signals import linear_fade, normal_noise, stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace

from parameter100_features import envelope
from realtime_validation import (ENGINE, OBSERVATIONS, PROBE, build, capture,
                                 check_capture_contract, digest, queue_policy,
                                 timing)

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / 'tests/fixtures/rolling100-policy.json'
RATE = 48000
FRAMES = 57600
GRID = [(12, -12), (12, 0), (12, 12), (-12, 0), (0, -12), (0, 0), (0, 12)]
PROFILES = {
    'r5-default': [],
    'dense64-fastgain': ['-DVOXSHIFT_ROLLING100_CAPTURE_MS=1.3333333333333333',
                         '-DVOXSHIFT_ROLLING100_GAIN_SECONDS=0.00015'],
    'dense48-gain350us': ['-DVOXSHIFT_ROLLING100_CAPTURE_MS=1.0',
                         '-DVOXSHIFT_ROLLING100_GAIN_SECONDS=0.00035'],
    'dense48-gain750us': ['-DVOXSHIFT_ROLLING100_CAPTURE_MS=1.0',
                         '-DVOXSHIFT_ROLLING100_GAIN_SECONDS=0.00075'],
    'r6-window': ['-DVOXSHIFT_ROLLING100_CAPTURE_MS=1.0',
                  '-DVOXSHIFT_ROLLING100_GAIN_SECONDS=0.00035',
                  '-DVOXSHIFT_ROLLING100_WINDOW_PERIODS=1.0'],
    'r6-phase': ['-DVOXSHIFT_ROLLING100_CAPTURE_MS=1.0',
                 '-DVOXSHIFT_ROLLING100_GAIN_SECONDS=0.00035',
                 '-DVOXSHIFT_ROLLING100_WINDOW_PERIODS=1.0',
                 '-DVOXSHIFT_ROLLING100_STABLE_PHASE=1'],
    'r6-phase-envelope': ['-DVOXSHIFT_ROLLING100_CAPTURE_MS=1.0',
                          '-DVOXSHIFT_ROLLING100_GAIN_SECONDS=0.00035',
                          '-DVOXSHIFT_ROLLING100_WINDOW_PERIODS=1.0',
                          '-DVOXSHIFT_ROLLING100_STABLE_PHASE=1',
                          '-DVOXSHIFT_ROLLING100_ENVELOPE_NARROW=1'],
}


def fixtures():
    """Known voiced recipes; phase integration is this fixture's composition."""
    t = time_axis(RATE, FRAMES)
    active_t = np.clip(t - .1, 0, .9)
    active = (t >= .1) & (t < 1.)
    fade = linear_fade(active_t, .9, .01) * active
    specs = {
        'steady65': np.full(FRAMES, 65.),
        'steady110': np.full(FRAMES, 110.),
        'steady220': np.full(FRAMES, 220.),
        'am110': np.full(FRAMES, 110.),
        'vibrato110': 110 * np.exp2(50 * tone(active_t, 6.) / 1200),
        'glide110to220': 110 * np.exp2(active_t / .9),
        'material110': np.full(FRAMES, 110.),
    }
    result = {}
    for name, hz in specs.items():
        phase_time = np.cumsum(hz) / RATE
        h = np.arange(1, int(.45 * RATE // float(np.max(hz))) + 1)
        reference_hz = float(hz[round(.4 * RATE)])
        weights = envelope(h * reference_hz)
        fixed_gain = 10 ** (-18 / 20) / np.sqrt(.5 * np.sum(weights ** 2))
        body = np.zeros(FRAMES)
        for k, weight in zip(h, weights):
            # All recipes share the same unchanging analytic input gain.
            amplitude = envelope(k * hz)
            if name == 'material110':
                amplitude = amplitude * np.where(t >= .613, 1.25 if k % 3 == 1 else .9, 1.)
            body += tone(phase_time + 1 / (4 * k), k, amplitude)
        if name == 'am110':
            body *= .65 + .35 * tone(active_t, 5.)
        body *= fixed_gain * fade
        result[name] = {'audio': stereo(body).astype(np.float32), 'frequency_hz': hz,
                        'fixed_input_gain': float(fixed_gain)}
    return result


def source_hashes():
    return {str(p.relative_to(ROOT)): sha256(p)
            for p in [Path(__file__), PROBE, POLICY,
                ROOT / 'comparison/realtime_validation.py', ROOT / 'comparison/parameter100_features.py',
                *[ENGINE / name for name in ('VoiceEngine.h', 'PitchCorrectionGuard.h',
                    'LowLatencyVoiceEngine.h', 'CycleEnvelopePolicy.h', 'CyclePhasePolicy.h')]]}


def prepare(folder):
    data = fixtures()
    folder.mkdir(parents=True, exist_ok=False)
    frozen_sources = source_hashes()
    import shutil
    for relative in frozen_sources:
        destination = folder / 'sources' / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, destination)
    write_json(folder / 'freeze.json', {
        'schema': 'voxshift-rolling100-development-freeze-v1',
        'sources': frozen_sources, 'fixtures': {
            name: {'audio_sha256': digest(item['audio']), 'frames': FRAMES,
                   'fixed_input_gain': item['fixed_input_gain']}
            for name, item in data.items()},
        'rate_hz': RATE, 'grid': GRID, 'candidate_flags': PROFILES,
        'scope': 'Exploratory synthetic stem diagnosis; not natural/listening/device/latency acceptance.',
        'pitch_observer': {'search_hz': [25, 2000], 'threshold': .15,
                           'rms_floor': 1e-6, 'windows_seconds': [[.4, .56], [.7, .86]]},
        'queue_contract': {**queue_policy(0), 'thresholds': {
            'wet_reconstruction_max_absolute_error': 4 * float(np.finfo(np.float32).eps),
            'output_stem_max_absolute_error': 0.}},
        'material_event_frame': round(.613 * RATE),
        'no_output_normalization_or_fitted_alignment': True,
    })


def levels(audio, f0):
    values = harmonic_levels(audio, f0, RATE, start_frame=19200,
                             stop_frame=40800, max_harmonics=72)
    # Source-exclusive odd harmonics only isolate leakage at octave-up.
    odd = sum(10 ** (v / 10) / 2 for v in values[::2])
    return {'rms_dbfs': float(db(rms(audio[19200:40800]))),
            'source_odd_mean_square': float(odd)}


def run(freeze_path, folder, profile):
    freeze = json.loads(freeze_path.read_text())
    if freeze['sources'] != source_hashes():
        raise ValueError('Sources changed after prospective freeze')
    data = fixtures()
    if {n: digest(v['audio']) for n, v in data.items()} != {
            n: v['audio_sha256'] for n, v in freeze['fixtures'].items()}:
        raise ValueError('Source recipe changed')
    folder.mkdir(parents=True, exist_ok=False)
    binary, provenance = build(folder, False, extra_flags=freeze['candidate_flags'][profile])
    if freeze['sources'] != source_hashes():
        raise ValueError('Source changed during candidate compilation')
    report = {'schema': 'voxshift-rolling100-development-report-v1',
              'freeze_sha256': sha256(freeze_path), 'profile': profile,
              'build': provenance, 'cases': [], 'status': 'running',
              'scope': freeze['scope'], 'audio_retained': False}
    with audio_workspace() as scratch:
        for name, item in data.items():
            for pitch, formant in GRID:
                if freeze['sources'] != source_hashes():
                    raise ValueError('Source changed during development captures')
                tag = f'{name}-p{pitch:+d}f{formant:+d}'
                audio, stems, rows, metadata = capture(binary, Path(scratch), folder / 'observations',
                                                      tag, item['audio'], pitch, formant)
                check_capture_contract(metadata, freeze['queue_contract'])
                counters = metadata['maximum_observations']
                runtime_checks = {key: counters[key] == 0 for key in (
                    'modelFailures', 'futureReadAttempts', 'staleReadAttempts', 'filterFailures')}
                record = {'id': tag, 'source': name, 'pitch_st': pitch, 'formant_st': formant,
                          'audio_sha256': metadata['audio_sha256'],
                          'metadata': metadata, 'peak_absolute': float(np.max(abs(audio))),
                          'pitch_windows': [], 'runtime_checks': runtime_checks,
                          'all_runtime_checks_pass': all(runtime_checks.values())}
                for first, last in freeze['pitch_observer']['windows_seconds']:
                    a, b = round(first * RATE), round(last * RATE)
                    obs = yin_f0(audio, RATE, fmin=25., fmax=2000., threshold=.15,
                                 rms_floor=1e-6, start_frame=a, stop_frame=b, channel=0)
                    expected = float(np.mean(item['frequency_hz'][a:b]) * 2 ** (pitch / 12))
                    record['pitch_windows'].append({
                        'source_expected_hz': expected / 2 ** (pitch / 12),
                        'output_expected_hz': expected, 'voiced': bool(obs['voiced']),
                        'observed_hz': obs['frequency_hz'], 'confidence': obs['confidence'],
                        'error_cents': float(1200 * np.log2(obs['frequency_hz'] / expected))
                        if obs['voiced'] else None})
                if name in ('steady65', 'steady110', 'steady220', 'am110'):
                    f0 = float(item['frequency_hz'][0])
                    record['stems'] = {label: levels(stems[:, a:b], f0)
                        for label, a, b in [('periodic', 0, 2), ('innovation', 2, 4), ('wet', 4, 6)]}
                gains = rows[:, OBSERVATIONS.index('modelGainL')]
                selected = (rows[:, 0] >= 19200) & (rows[:, 0] < 40800)
                record['sparse_model_gain'] = {key: float(value) for key, value in {
                    'min': gains[selected].min(), 'max': gains[selected].max(),
                    'mean': gains[selected].mean(), 'std': gains[selected].std()}.items()}
                if name == 'material110':
                    record['material_event_frame'] = freeze['material_event_frame']
                    record['limits'] = 'No paired reference yet: do not interpret raw activity as event response.'
                report['cases'].append(record)
                write_json(folder / 'summary.json', report)
                print(tag, flush=True)
    report['all_runtime_checks_pass'] = all(row['all_runtime_checks_pass'] for row in report['cases'])
    report['status'] = 'complete_diagnostic_only' if report['all_runtime_checks_pass'] else 'complete_with_runtime_failures'
    write_json(folder / 'summary.json', report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('prepare'); p.add_argument('--output', type=Path, required=True)
    r = commands.add_parser('run'); r.add_argument('--freeze', type=Path, required=True)
    r.add_argument('--output', type=Path, required=True); r.add_argument('--profile', choices=PROFILES, required=True)
    args = parser.parse_args()
    if args.command == 'prepare':
        prepare(args.output.resolve())
    else:
        run(args.freeze.resolve(), args.output.resolve(), args.profile)


if __name__ == '__main__':
    main()
