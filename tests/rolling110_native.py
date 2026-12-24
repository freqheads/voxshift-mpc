#!/usr/bin/env python3
"""Actual native SDK processReplacing checks and descriptive Mac callback timings.

Supply the locally compiled SDK library and native probe. Signals, float32
transport, pitch observation, scratch cleanup and provenance come from DSP Lab.
No recording, network, installation or application restart is involved.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform

import numpy as np

from dsp_lab.benchmark import validate_sample
from dsp_lab.hosts import render_float32
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import time_axis, tone, stereo, normal_noise
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
RATE, BLOCK, WARMUP, ITERATIONS = 44100, 128, 242, 2048


def observe(samples, channel=0):
    result = yin_f0(samples, RATE, fmin=20., fmax=3000., threshold=.15, rms_floor=1.e-6,
                    start_frame=len(samples)-RATE//2, stop_frame=len(samples), channel=channel)
    return {key: result[key] for key in ('voiced', 'reason', 'frequency_hz', 'period_samples',
                                        'confidence', 'rms', 'candidates')}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--control-contract', choices=('fused', 'separate'), default='fused',
                        help='SDK binary32 Output mapping arithmetic of the supplied build; never fitted to audio')
    args = parser.parse_args()
    plugin, probe = args.plugin.resolve(strict=True), args.probe.resolve(strict=True)
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    # The SDK stores normalized Float controls. With contracted min+range*norm,
    # nominal 0 dB maps to +7.152557e-7 dB, hence Float gain 1.000000119.
    # Freeze this source-derived expectation before captures; do not infer gain
    # from a rendered sample or silently require mathematically exact unity.
    output_norm = np.float32(24./36.)
    output_db = np.float32(float(output_norm)*36.-24.) if args.control_contract=='fused' else np.float32(
        np.float32(output_norm*np.float32(36.))+np.float32(-24.))
    output_gain = np.float32(10.**float(np.float32(output_db/np.float32(20.))))
    count = (WARMUP+ITERATIONS)*BLOCK
    t = time_axis(RATE, count)
    cases = []
    for hz in (65., 90., 109.5, 110., 110.5, 220., 800.):
        source = stereo(tone(t, hz, .2), tone(t, hz, .14))
        for pitch in (-12, 12):
            cases.append({'name': f'f{hz}-p{pitch}', 'source': source,
                          'pitch': pitch, 'formant': -pitch, 'expected_hz': hz*(2.**(pitch/12.) if hz>=110. else 1.),
                          'exact_dry': hz<110.})
    source = stereo(tone(t, 90., .18)+tone(t, 15000., .025),
                    tone(t, 90., .126)+tone(t, 15000., .0175))
    cases.append({'name': 'low90-fullband', 'source': source, 'pitch': 12, 'formant': -12, 'exact_dry': True})
    cases.append({'name': 'uncertain-noise', 'source': stereo(normal_noise(.02, count, seed=110)),
                  'pitch': 12, 'formant': -12, 'exact_dry': True})
    impulse = np.zeros((BLOCK*8, 2), dtype=np.float32)
    impulse[0] = [.25, -.125]
    cases.append({'name': 'cold-impulse', 'source': impulse, 'pitch': 12, 'formant': -12, 'exact_dry': True})
    package = toolchain()
    report = {
        'schema': 'voxshift-rolling110-native-validation-v2', 'status': 'frozen-before-captures',
        'objective': 'Actual native SDK audio and complete128-frame processReplacing cost with zero queued samples.',
        'platform': platform.platform(), 'machine': platform.machine(), 'dsp_lab': package,
        'plugin': {'path': str(plugin), 'sha256': sha256(plugin)},
        'probe': {'path': str(probe), 'sha256': sha256(probe), 'source_sha256': sha256(ROOT/'tests/rolling110_native_probe.cpp')},
        'runner_sha256': sha256(Path(__file__)),
        'source_headers_sha256': {p.name: sha256(p) for p in sorted((ROOT/'plugins/VoxShift/src').glob('*.h'))},
        'cases_frozen': [{key: value for key, value in case.items() if key!='source'} |
                         {'source_samples_sha256': __import__('hashlib').sha256(case['source'].astype('<f4').tobytes()).hexdigest(),
                          'frames': len(case['source'])} for case in cases],
        'policy': {'rate': RATE, 'block': BLOCK, 'warmup_callbacks': WARMUP, 'measured_callbacks': ITERATIONS,
                   'deadline_ms': BLOCK/RATE*1000, 'pitch_error_cents': 25,
                   'latency_samples': 0, 'whole_output_timed_vs_untimed': 'exact bytes',
                   'low_or_uncertain_native_output': 'exact numeric current input times source-derived accepted Float gain; signed-zero differences permitted',
                   'output_control': {'contract': args.control_contract, 'normalized': float(output_norm),
                                      'accepted_db': float(output_db), 'gain': float(output_gain)},
                   'timing': 'Every callback retained, including cold/warmup; no averaging away outliers.'},
        'limits': ['Mac native SDK library and SDK host lifecycle, not physical MPC hardware or installed audio host.',
                   'Source/parameter preparation is outside clocks; complete processReplacing and meter publication are inside.',
                   'No sub-5ms transformed-response or physical monitoring latency claim; startup is immediate dry.'],
        'retained_oracle_correction': 'Native001 required exact unity for nominal0dB, ignoring the SDK contracted normalized-Float mapping. That run and its failures remain retained. This run requires exact output using the declared source-derived gain without fitting or tolerance.',
        'calibration': [], 'cases': [],
    }
    write_json(out/'summary.json', report)
    for hz in sorted({case['expected_hz'] for case in cases if 'expected_hz' in case}):
        fixture = stereo(tone(t, hz, .2))
        result = observe(fixture)
        error = float(1200*np.log2(result['frequency_hz']/hz)) if result['voiced'] else None
        entry = {'hz': hz, 'observation': result, 'error_cents': error,
                 'passed': error is not None and abs(error)<=25.}
        report['calibration'].append(entry)
    if not all(item['passed'] for item in report['calibration']):
        report['status'] = 'calibration-failed'
        write_json(out/'summary.json', report)
        return 1
    write_json(out/'summary.json', report)
    try:
        for case in cases:
            assert sha256(plugin)==report['plugin']['sha256'] and sha256(probe)==report['probe']['sha256']
            source = case['source']
            captures, metadata = [], []
            with audio_workspace() as scratch:
                for timed in (False, True):
                    path = scratch/('timed.json' if timed else 'preflight.json')
                    command = [str(probe), str(plugin), str(RATE), str(BLOCK), str(path),
                               str(case['pitch']), str(case['formant']), str(int(timed))]
                    captures.append(render_float32(command, source))
                    metadata.append(json.loads(path.read_text()))
            reference, candidate = captures
            before, after = metadata
            physical = np.array([0, case['pitch'], case['formant'], 0, 0, 0, 100, 0], dtype=np.float32)
            normalized = (physical-np.array([-24,-12,-12,0,0,0,0,0],dtype=np.float32))/np.array([36,24,24,1,2,100,100,1],dtype=np.float32)
            checks = {
                'timed_own_exact': reference.tobytes()==candidate.tobytes(),
                'zero_reported_latency': before['latency_samples']==after['latency_samples']==0,
                'controls_match': before['normalized_controls']==after['normalized_controls'] and
                                  np.allclose(after['normalized_controls'], normalized, rtol=0, atol=1.e-7),
                'frames_exact': before['frames']==after['frames']==len(source),
                'callback_count': len(after['callbacks'])==len(source)//BLOCK,
            }
            if case.get('exact_dry'):
                expected = (source.astype(np.float64)*float(output_gain)).astype(np.float32)
                checks['exact_current_dry_at_accepted_gain'] = bool(np.array_equal(candidate, expected))
            entry = {key: value for key, value in case.items() if key!='source'}
            entry['checks'] = checks
            entry['preflight'] = before
            entry['timed'] = after
            if 'expected_hz' in case:
                entry['pitch_observations'] = []
                for channel in (0,1):
                    observation = observe(candidate, channel)
                    error = float(1200*np.log2(observation['frequency_hz']/case['expected_hz'])) if observation['voiced'] else None
                    entry['pitch_observations'].append({'channel': channel, 'observation': observation, 'error_cents': error})
                    checks[f'pitch_ch{channel}'] = error is not None and abs(error)<=25.
            samples = [validate_sample({'wall_seconds': row[0], 'cpu_seconds': row[1],
                                        'iterations': 1, 'warmup_iterations': 0})
                       for row in after['callbacks']]
            rows = np.asarray([[row['wall_seconds'], row['cpu_seconds']] for row in samples])
            cohorts = {'all_callbacks_including_cold': rows}
            if len(rows)>WARMUP:
                cohorts.update(warmup=rows[:WARMUP], measured=rows[WARMUP:])
            entry['timing'] = {}
            for name, values in cohorts.items():
                stats = {'callbacks': len(values)}
                for index, key in enumerate(('wall', 'cpu')):
                    values_ms = values[:,index]*1000
                    stats[key+'_ms'] = {'mean': float(values_ms.mean()),
                                       'p99': float(np.percentile(values_ms,99)),
                                       'max': float(values_ms.max()),
                                       'misses_ge_deadline': int(np.count_nonzero(values_ms>=BLOCK/RATE*1000))}
                entry['timing'][name] = stats
            entry['passed'] = all(checks.values())
            report['cases'].append(entry)
            write_json(out/'summary.json', report)
            print(case['name'], 'PASS' if entry['passed'] else 'FAIL', flush=True)
        report['passed'] = all(case['passed'] for case in report['cases'])
        report['mac_callback_deadline_met'] = all(
            case['timing']['all_callbacks_including_cold']['wall_ms']['misses_ge_deadline']==0
            for case in report['cases'])
        report['status'] = 'passed' if report['passed'] else 'failed'
    except Exception as error:
        report.update(status='failed', passed=False, error=repr(error))
        write_json(out/'summary.json', report)
        raise
    write_json(out/'summary.json', report)
    print(json.dumps({'passed': report['passed'], 'summary': str(out/'summary.json')}))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
