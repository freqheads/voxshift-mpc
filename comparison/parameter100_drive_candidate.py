#!/usr/bin/env python3
"""C035 own-source Drive hypothesis, periodic predictions and SDK derivation.

This module owns VoxShift's constrained Drive equations. DSP Lab supplies
signals, scalar metrics, provenance and the existing SDK build integration.
Predictions synthesize an analytic periodic sine response; they do not load
plugins, read reference PCM, predict startup, or establish listening fidelity.
Only generate_project/build_project write files. Existing outputs are refused.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
from pathlib import Path
import shutil

import numpy as np

from dsp_lab.metrics import harmonic_components, rms
from dsp_lab.provenance import sha256, write_json
from dsp_lab.signals import time_axis, tone

try:
    from . import parameter100_native as native
except ImportError:
    import parameter100_native as native

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / 'evidence/parameter-100/baseline-build.json'
PARENT_SHA = '90fcb450793024ab0ad3a5ed5c4f9b992781d552c95a71c7f6b6acfe348cedda'
PARAMETERS = {'pre_gain_scale': 32., 'pre_gain_power': 1.5,
              'compensation_scale': 4.2, 'compensation_power': 1.9,
              'blend_power': .5, 'tanh_fraction': 1., 'bias_scale': -.12}
DEFINITION = {
    'candidate_id': 'C035',
    'algorithm': 'own-source-tanh-Drive-with-common-power-taper-and-two-retapered-blends',
    'status': 'exploratory_source_candidate_not_selected_or_promoted',
    'parameters': PARAMETERS,
    'equations': ['d=clamp(smoothed_Drive_percent/100,0,1)', 't=sqrt(d)',
                  'k=1+32*d^1.5', 'c=1+4.2*d^1.9', 'b=-0.12*t',
                  's=(tanh(k*x+b)-tanh(b))/c', 'inner=(1-t)*x+t*s',
                  'output=(1-t)*x+t*HP10Hz(inner)'],
    'Drive0': 'Exactly original path; saturate returns x and outer blend is zero.',
    'neutral_gain': 'No neutral pad: absolute reference and neutral-relative Drive errors reported separately.',
    'unchanged': 'Frozen baseline STFT, all other controls, smoothing, 10Hz blocker, ABI/state/presets/manifest.',
    'objective': 'Reduce measured input-level-dependent Drive gain/compression error with one common control law; no waveform identity objective.',
    'limits': 'No oversampling/alias qualification, native render, natural-input assessment, listening acceptance or sonic identity claim.',
}


def _parameters(parameters):
    values = copy.deepcopy(PARAMETERS if parameters is None else parameters)
    if set(values) != set(PARAMETERS) or any(not math.isfinite(float(v)) for v in values.values()):
        raise ValueError('Complete finite own-source model parameters required')
    if (values['pre_gain_scale'] < 0 or values['compensation_scale'] < 0
            or min(values['pre_gain_power'], values['compensation_power'], values['blend_power']) <= 0
            or not 0 <= values['tanh_fraction'] <= 1):
        raise ValueError('Positive powers, nonnegative scales and blend fraction0..1 required')
    return values


def periodic_prediction(drive_percent, input_peak_dbfs, *, parameters=None, baseline=False):
    """Describe a settled220Hz sine under the OWN transfer, at48kHz.

    Uses one50ms/11cycle coherent period and the exact discrete10Hz blocker
    transfer in periodic steady state. All gain/H1..H8/phase/RMS/peak metrics
    compose published DSP Lab primitives; no captured audio is read or fitted.
    Analytic double precision differs from native float/STFT/transient paths.
    Controls are physical percent0..100; input level is finite dBFS peak.
    Returns detached JSON scalars. Invalid settings raise ValueError.
    """
    drive, level = float(drive_percent), float(input_peak_dbfs)
    if not math.isfinite(drive) or not math.isfinite(level) or not 0 <= drive <= 100:
        raise ValueError('Drive0..100 and finite input peak dBFS required')
    peak = 10 ** (level / 20)
    if not math.isfinite(peak) or peak <= 0:
        raise ValueError('Finite positive input amplitude required')
    params = _parameters(parameters)
    d = drive / 100
    x = tone(time_axis(48000, 2400), 220, peak)
    if baseline:
        t, k, c, bias, fraction = d, 1 + 24*d, 1 + 2*d, .12*d, 0.
    else:
        t = d ** params['blend_power']
        k = 1 + params['pre_gain_scale'] * d ** params['pre_gain_power']
        c = 1 + params['compensation_scale'] * d ** params['compensation_power']
        bias, fraction = params['bias_scale'] * t, params['tanh_fraction']
    if d == 0:
        output = x.copy()
    else:
        v = k*x + bias
        rational = v / (1 + np.abs(v)) - bias / (1 + abs(bias))
        tangent = np.tanh(v) - np.tanh(bias)
        shaped = ((1-fraction)*rational + fraction*tangent) / c
        inner = (1-t)*x + t*shaped
        frequency = np.fft.rfftfreq(len(inner), 1/48000)
        z = np.exp(-2j*np.pi*frequency/48000)
        highpass = (1-z) / (1-math.exp(-2*math.pi*10/48000)*z)
        # Explicit analytic settled linear-filter transfer, not alignment or fitting.
        filtered = np.fft.irfft(np.fft.rfft(inner)*highpass, n=len(inner))
        output = (1-t)*x + t*filtered
    components = harmonic_components(output[:, None], 220, 48000, max_harmonics=8)
    levels = 20*np.log10(np.maximum(abs(components), 1e-12))
    phases = np.angle(components, deg=True)
    relative = [float((phases[n-1]-n*phases[0]+180)%360-180) for n in range(2,9)]
    return {'kind': 'own_source_periodic_prediction_not_native_or_reference_measurement',
            'drive_percent': drive, 'input_peak_dbfs': level,
            'settled_control_law': {'blend': t, 'pre_gain': k, 'compensation': c,
                                    'bias': bias, 'tanh_fraction': fraction},
            'h1_gain_db': float(levels[0]-level),
            'harmonic_levels_dbfs': levels.tolist(),
            'h2_h8_dbc': (levels[1:]-levels[0]).tolist(),
            'raw_relative_phase_h2_h8_degrees': relative,
            'rms_gain_db': 20*math.log10(rms(output)/(peak/math.sqrt(2))),
            'dc_linear': float(np.mean(output)), 'peak_linear': float(np.max(abs(output))),
            'small_signal_or_native_claim': False}


def _verify(items):
    for item in items:
        if sha256(item['path']) != item['sha256']:
            raise ValueError('Source/provenance input changed: '+item['path'])


def patch_header(source):
    """Apply only the declared C035 law to the exact frozen baseline header."""
    old = '''    static float saturate(float x,float amount){
        float bias=0.12f*amount,v=x*(1+amount*24)+bias;
        float clipped=(v/(1+std::fabs(v))-bias/(1+bias))/(1+amount*2);
        return x+(clipped-x)*amount;
    }'''
    new = '''    static float driveBlend(float amount){return std::sqrt(bound(amount,0.f,1.f));}
    static float saturate(float x,float amount){
        const float d=bound(amount,0.f,1.f);
        if(d==0.f)return x;
        const float blend=driveBlend(d),preGain=1.f+32.f*std::pow(d,1.5f);
        const float compensation=1.f+4.2f*std::pow(d,1.9f),bias=-0.12f*blend;
        const float clipped=(std::tanh(x*preGain+bias)-std::tanh(bias))/compensation;
        return x+(clipped-x)*blend;
    }'''
    source = native.replace_once(source, old, new)
    return native.replace_once(source, 'wet+=(dc-wet)*drive_;',
                               'wet+=(dc-wet)*driveBlend(drive_);')


def generate_project(output):
    """Snapshot minimum frozen-baseline SDK sources and patch only Drive."""
    native.runtime()
    output = Path(output).resolve()
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    if sha256(PARENT) != PARENT_SHA:
        raise ValueError('Expected exact frozen baseline build report')
    parent = json.loads(PARENT.read_text())
    items = [*parent['source_files'], parent['manifest'], parent['binary'],
             *parent['framework_files'], {k: parent['sdk_builder'][k] for k in ('path','sha256')}]
    _verify(items)
    source = Path(parent['project'])
    (output/'src').mkdir(parents=True)
    original = (source/'src/VoiceEngine.h').read_text()
    (output/'src/VoiceEngine.h').write_text(patch_header(original))
    shutil.copy2(source/'src/VoxShift.cpp', output/'src/VoxShift.cpp')
    shutil.copy2(source/'plugin.json', output/'plugin.json')
    provenance = {'schema': 'voxshift-p100-native-source-v1', 'status': 'generated_no_hosting',
        'definition': DEFINITION, 'project': str(output),
        'build_definitions': {'P100_OBSERVER_EXPORT': 0},
        'build_definition_note': 'Unused macro supplied only for unchanged existing build-report schema.',
        'generator': native.record(__file__), 'template': native.record(__file__),
        'parent_build_report': native.record(PARENT), 'parent_files': items,
        'source_files': [native.record(p) for p in sorted((output/'src').iterdir())],
        'manifest': native.record(output/'plugin.json'),
        'host_loads': 0, 'audio_renders': 0, 'reference_accesses': 0,
        'production_or_installed_artifact_changed': False}
    write_json(output/'model-provenance.json', provenance)
    _verify(items)
    return provenance


def build_project(project, report_path=None):
    """Use the unchanged SDK integration and preserve complete derivation proof."""
    project = Path(project).resolve(strict=True)
    provenance = json.loads((project/'model-provenance.json').read_text())
    _verify([provenance['parent_build_report'], *provenance['parent_files']])
    report = native.build_project(project, report_path)
    report.update(parent_build_report=provenance['parent_build_report'],
                  parent_files=provenance['parent_files'], builder_helper=native.record(native.__file__))
    _verify([provenance['parent_build_report'], *provenance['parent_files']])
    write_json(Path(report_path) if report_path else project/'build-provenance.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = generate_project(args.project)
    if args.build:
        result = build_project(args.project,args.report)
    print(json.dumps({'status': result['status'], 'project': result['project'],
                      'binary': result.get('binary'), 'host_loads': 0, 'audio_renders': 0}))


if __name__ == '__main__':
    main()
