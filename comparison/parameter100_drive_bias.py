#!/usr/bin/env python3
"""Derive/build C033, a discrete own-source Drive bias orientation experiment.

Only the frozen baseline's rational-shaper bias sign and its matching zero
reference change. SDK Builder compilation is delegated to the existing P100
native helper. No plugin is loaded, installed or rendered; no audio is read.
The numerical helper is an analytic transfer law, never a plugin substitute.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import shutil

import numpy as np
from dsp_lab.provenance import sha256, write_json

try:
    from . import parameter100_native as native
except ImportError:
    import parameter100_native as native

ROOT = Path(__file__).resolve().parents[1]
BASELINE_BUILD = ROOT / 'evidence/parameter-100/baseline-build.json'
BASELINE_BUILD_SHA = '90fcb450793024ab0ad3a5ed5c4f9b992781d552c95a71c7f6b6acfe348cedda'
BASELINE_REPORT = Path('/private/tmp/voxshift-p100-runs/baseline-001/report.json')
BASELINE_REPORT_SHA = 'b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'
RATIONALE = ROOT / 'evidence/parameter-100/agent031-drive-baseline.json'
RATIONALE_SHA = '06f3b410f33837733679c831a2cbf1a3b2ebc6b4ca065f54d994edd5cf269934'
NATIVE_HELPER_SHA = 'a69806439db737c782cfa32abc06ad0eee08542c80d394a2cb9f545cbefca2ef'
OLD = '''        float bias=0.12f*amount,v=x*(1+amount*24)+bias;
        float clipped=(v/(1+std::fabs(v))-bias/(1+bias))/(1+amount*2);'''
NEW = '''        float bias=-0.12f*amount,v=x*(1+amount*24)+bias;
        float clipped=(v/(1+std::fabs(v))-bias/(1+std::fabs(bias)))/(1+amount*2);'''
DRIVE_PERCENT = (0, 5, 10, 25, 50, 75, 100)
INPUT_PEAK_DBFS = (-30, -18, -6)
DEFINITION = {
    'candidate_id': 'C033',
    'algorithm': 'frozen-baseline-rational-drive-negative-bias',
    'parent': 'P100 frozen original STFT baseline, not C006/C007 or current production source',
    'source_law': 'bias=-0.12*a; g=1+24*a; c=1+2*a; S=(1-a)*x+a*((g*x+b)/(1+abs(g*x+b))-b/(1+abs(b)))/c',
    'exact_real_law_identity': 'S_minus(x,a)=-S_plus(-x,a)',
    'unchanged': ['pre-gain', 'compensation', 'inner and outer Drive blends',
                  '10 Hz DC blocker', 'control smoothing', 'STFT engine',
                  'eleven-parameter ABI', 'presets', 'meter/state code'],
    'neutral_or_gain_correction': None,
    'magnitude_or_compression_correction_claim': False,
    'latency_samples': 2048,
    'tail_samples': 2048,
    'acceptance': 'Source-law correctness and complete isolated native build only; no reference-fidelity or listening verdict',
}


def _verify(records):
    for item in records:
        if sha256(item['path']) != item['sha256']:
            raise ValueError('Source/provenance input changed: ' + item['path'])


def source_transfer(samples, drive_percent, *, bias_sign=-1):
    """Evaluate settled static OWN S(x,a), before the outer Drive/DC blend.

    ``samples`` is a finite real scalar or array of linear amplitudes; Drive
    is physical percent 0..100. ``bias_sign`` is the discrete -1 candidate or
    +1 baseline. Return a detached float64 ndarray with the same shape. No
    smoothing, STFT, audio I/O, host, mutable state or native prediction is
    supplied. Nonfinite/boolean Drive, invalid sign or nonfinite arithmetic
    raises ValueError. The input is never changed or retained.
    """
    if isinstance(drive_percent, (bool, np.bool_)):
        raise ValueError('Drive must be finite physical percent 0..100')
    try:
        drive = float(drive_percent)
        if np.iscomplexobj(samples):
            raise ValueError('Real samples required')
        values = np.asarray(samples, dtype=np.float64)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError('Finite real samples and Drive required') from error
    if (not math.isfinite(drive) or not 0 <= drive <= 100
            or isinstance(bias_sign, (bool, np.bool_)) or bias_sign not in (-1, 1)
            or not np.isfinite(values).all()):
        raise ValueError('Finite samples, Drive0..100 and sign -1/+1 required')
    amount = drive / 100
    if amount == 0:
        return values.copy()
    bias = bias_sign * .12 * amount
    with np.errstate(over='ignore', invalid='ignore'):
        v = values * (1 + 24 * amount) + bias
        clipped = (v / (1 + np.abs(v)) - bias / (1 + abs(bias))) / (1 + 2 * amount)
        result = values + (clipped - values) * amount
    if not np.isfinite(result).all():
        raise ValueError('Nonfinite source-law arithmetic')
    return np.array(result, dtype=np.float64, copy=True)


def analytic_calibration(*, phase_points=32768):
    """Return fixed own-law checks and 21 settled-sine spectral predictions.

    This is a 48 kHz, 220 Hz analytic periodic-input calculation, not a native
    render. Periodic quadrature computes static Fourier coefficients H1..H8;
    the exact linear 10 Hz high-pass response and outer Drive blend are then
    applied to each coefficient. Every declared Drive/level remains visible.
    Binary float32 arithmetic, startup, STFT and actual control behavior need
    separate coordinator-authorized native captures. No reference fit or pass
    tolerance is introduced. ``phase_points`` must be an integer >=4096.
    """
    if isinstance(phase_points, bool) or not isinstance(phase_points, int) or phase_points < 4096:
        raise ValueError('At least4096 integer quadrature points required')
    grid = np.r_[np.linspace(-8, 8, 16385), -1.e-12, 0., 1.e-12]
    checks = []
    for drive in DRIVE_PERCENT:
        amount = drive / 100
        positive = source_transfer(-grid, drive, bias_sign=1)
        negative = source_transfer(grid, drive)
        slope = (1 - amount) + amount * (1 + 24 * amount) / ((1 + 2 * amount) * (1 + .12 * amount) ** 2)
        step = 1.e-7
        measured_slope = float((source_transfer(step, drive) - source_transfer(-step, drive)) / (2 * step))
        checks.append({
            'drive_percent': drive,
            'finite_samples': int(negative.size),
            'all_finite': bool(np.isfinite(negative).all()),
            'symmetry_max_abs_error': float(np.max(np.abs(negative + positive))),
            'zero_input_static_output': float(source_transfer(0., drive)),
            'drive0_identity_max_abs_error': float(np.max(np.abs(negative - grid))) if drive == 0 else None,
            'analytic_static_slope_at_zero': slope,
            'symmetric_difference_slope_at_zero': measured_slope,
            'slope_absolute_error': abs(measured_slope - slope),
            'steady_constant_input_output_law_after_outer_dc_blend': '(1-a)*input; highpass DC gain=0',
            'steady_dc_input_gain': 1 - amount,
        })
    phase = np.arange(phase_points, dtype=np.float64) * (2 * math.pi / phase_points)
    projections = np.exp(-1j * np.arange(1, 9)[:, None] * phase)
    rows = []
    pole = math.exp(-2 * math.pi * 10 / 48000)
    for drive in DRIVE_PERCENT:
        amount = drive / 100
        harmonics = np.arange(1, 9)
        z_inverse = np.exp(-2j * math.pi * harmonics * 220 / 48000)
        highpass = (1 - z_inverse) / (1 - pole * z_inverse)
        for level in INPUT_PEAK_DBFS:
            peak = 10 ** (level / 20)
            samples = peak * np.sin(phase)
            coefficients = []
            static_means = []
            for sign in (1, -1):
                shaped = source_transfer(samples, drive, bias_sign=sign)
                coefficient = 2 * (projections @ shaped) / phase_points
                output = amount * highpass * coefficient
                output[0] += (1 - amount) * (-1j * peak)
                coefficients.append(output)
                static_means.append(float(np.mean(shaped)))
            plus, minus = coefficients
            levels = [20 * np.log10(np.maximum(np.abs(value), 1.e-12)) for value in coefficients]
            rows.append({
                'drive_percent': drive, 'input_peak_dbfs': level,
                'baseline_h1_h8_peak_dbfs': levels[0].tolist(),
                'candidate_h1_h8_peak_dbfs': levels[1].tolist(),
                'candidate_minus_baseline_magnitude_db': (levels[1] - levels[0]).tolist(),
                'same_sine_even_reversal_max_complex_error': float(np.max(np.abs(minus[1::2] + plus[1::2]))),
                'same_sine_odd_preservation_max_complex_error': float(np.max(np.abs(minus[::2] - plus[::2]))),
                'static_shaper_mean_baseline_candidate': static_means,
                'steady_output_dc_linear': 0.,
            })
    return {'schema': 'voxshift-p100-c033-source-calibration-v1',
            'kind': 'own_source_analytic_not_native_or_reference_measurement',
            'phase_points': phase_points, 'sample_rate': 48000, 'frequency_hz': 220,
            'source_law_checks': checks, 'all_drive_and_level_rows': rows,
            'scope': 'No STFT/startup/smoothing approximation or native/reference/render/listening claim',
            'remaining_gaps': 'Sign reversal preserves same-sine harmonic magnitudes and odd phase; measured level-dependent compression and magnitude gaps remain unresolved.'}


def generate_project(output, *, baseline_build=BASELINE_BUILD):
    """Create a NEW source-attested C033 project from the frozen baseline.

    ``output`` must not exist. The exact baseline build/report/rationale and
    every own-source/framework file are verified before copying. Only the two
    declared lines differ; entry/manifest remain byte-identical. Raises on any
    changed input. Owns only the new output tree; never loads any binary.
    """
    native.runtime()
    output = Path(output).resolve()
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    baseline_build = Path(baseline_build).resolve(strict=True)
    _verify([{'path': str(baseline_build), 'sha256': BASELINE_BUILD_SHA},
             {'path': str(BASELINE_REPORT), 'sha256': BASELINE_REPORT_SHA},
             {'path': str(RATIONALE), 'sha256': RATIONALE_SHA},
             {'path': native.__file__, 'sha256': NATIVE_HELPER_SHA}])
    build = json.loads(baseline_build.read_text())
    _verify([build['binary'], build['manifest'], *build['source_files'], *build['framework_files'],
             {key: build['sdk_builder'][key] for key in ('path', 'sha256')}])
    if build['dsp_lab']['source_commit'] != native.DSP_LAB_COMMIT or build['build_definitions']:
        raise ValueError('Expected the pinned unmodified baseline build')
    source = Path(build['project'])
    header = source / 'src/VoiceEngine.h'
    patched = native.replace_once(header.read_text(), OLD, NEW)
    (output / 'src').mkdir(parents=True)
    for item in build['source_files']:
        destination = output / Path(item['path']).relative_to(source)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item['path'], destination)
    shutil.copy2(build['manifest']['path'], output / 'plugin.json')
    (output / 'src/VoiceEngine.h').write_text(patched)
    provenance = {
        'schema': 'voxshift-p100-native-source-v1', 'status': 'generated_no_hosting',
        'definition': DEFINITION,
        'build_definitions': {'VOXSHIFT_EXPERIMENTAL_FORMANT': 0, 'P100_OBSERVER_EXPORT': 0},
        'generator': native.record(__file__), 'template': native.record(header),
        'builder_helper': native.record(native.__file__),
        'baseline_build_report': native.record(baseline_build),
        'measured_baseline_report': native.record(BASELINE_REPORT),
        'measured_bias_rationale': native.record(RATIONALE),
        'parent_binary': build['binary'],
        'parent_files': [*build['source_files'], build['manifest'], *build['framework_files'],
                         {key: build['sdk_builder'][key] for key in ('path', 'sha256')}],
        'source_files': [native.record(p) for p in sorted((output / 'src').rglob('*')) if p.is_file()],
        'manifest': native.record(output / 'plugin.json'), 'project': str(output),
        'source_law': 'Only OLD->NEW two-line rational-shaper patch; no other own-source changes.',
        'host_loads': 0, 'audio_renders': 0, 'reference_accesses': 0,
    }
    write_json(output / 'model-provenance.json', provenance)
    return provenance


def build_project(project, report_path=None):
    """Compile C033 with the existing SDK Builder integration; never host.

    Complete source/build/provenance chain is checked before and after. Report
    includes exact compiler arguments, binary/source/framework hashes and no
    capture claim. A new build directory is required by the shared helper.
    """
    project = Path(project).resolve(strict=True)
    provenance = json.loads((project / 'model-provenance.json').read_text())
    additional = [provenance[key] for key in ('builder_helper', 'baseline_build_report',
                  'measured_baseline_report', 'measured_bias_rationale', 'parent_binary')]
    _verify([*additional, *provenance['parent_files']])
    source = (project / 'src/VoiceEngine.h').read_text()
    if native.replace_once(source, NEW, OLD) != Path(provenance['template']['path']).read_text():
        raise ValueError('C033 must be exactly the declared two-line baseline patch')
    report = native.build_project(project, report_path)
    _verify([*additional, *provenance['parent_files']])
    report.update({'drive_bias_generator': native.record(__file__),
                   'builder_helper': provenance['builder_helper'],
                   'baseline_build_report': provenance['baseline_build_report'],
                   'measured_baseline_report': provenance['measured_baseline_report'],
                   'measured_bias_rationale': provenance['measured_bias_rationale'],
                   'parent_binary': provenance['parent_binary'],
                   'parent_source_and_framework_files': provenance['parent_files'],
                   'candidate_source_change': 'Only negative bias plus bias/(1+abs(bias)) zero reference',
                   'capture_authorization': 'Not granted by this build; coordinator approval required'})
    write_json(Path(report_path) if report_path else project / 'build-provenance.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--report', type=Path)
    parser.add_argument('--calibration-report', type=Path)
    args = parser.parse_args()
    result = generate_project(args.project)
    if args.calibration_report:
        write_json(args.calibration_report, analytic_calibration())
    if args.build:
        result = build_project(args.project, args.report)
    print(json.dumps({'status': result['status'], 'project': result['project'],
                      'binary': result.get('binary'), 'host_loads': 0, 'audio_renders': 0}))


if __name__ == '__main__':
    main()
