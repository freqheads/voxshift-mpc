"""First actual-RealtimeEngine 48 kHz functional/transport study.

Run ``prepare --output NEW`` before ``run --freeze NEW/freeze.json --output NEW``.
Preparation observes only generated inputs and freezes their hashes, controls,
metrics and unchanged parent gates. Rendering uses DSP Lab's byte transport,
installed C++ include discovery, scratch lifetime and provenance. This adapter
owns VoxShift-specific fixtures/thresholds; it never fits or alters captures.
The descriptive legacy shape estimator reports its level offset separately.
No listening, native wrapper, device, natural-vocal or CPU claim is made here.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
from scipy.signal import find_peaks

from dsp_lab.cpp import get_include
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import db, harmonic_levels, rms
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace

from parameter100_features import _pitch_observation, envelope, shape_fit
from parameter100_pitch_family import measure_pitch_family

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / 'tests/realtime_voice_probe.cpp'
ENGINE = ROOT / 'plugins/VoxShift/src'
PARENT_POLICY = ROOT / 'tests/fixtures/realtime-renderer-policy.json'
PARENT_POLICY_HASH = '4e3e3edd6ace37bc26409331ba146e5f3943d0acd2a9f4b13f349d610d88a725'
RATE = 48000
GRID = [[p, f] for p in (-12, 0, 12) for f in (-12, 0, 12)]
STEMS = ['periodicL', 'periodicR', 'innovationL', 'innovationR', 'wetL', 'wetR',
         'dryL', 'dryR', 'outputL', 'outputR']
OBSERVATIONS = ['frame', 'samples', 'modelUpdates', 'modelFailures', 'pitchUpdates',
                'voicedSamples', 'unmodelledSamples', 'templateUpdates', 'futureReadAttempts',
                'sourceHz', 'confidence', 'pitchRatio', 'formantRatio', 'warp',
                'templateAgeSamples', 'maximumTemplateAgeSamples', 'coefficientAgeSamples',
                'pitchReady', 'voiced', 'modelValid', 'templateValid', 'latencySamples',
                'modelOrder', 'modelWindow', 'pitchWindow', 'staleReadAttempts', 'filterFailures',
                'periodicExcitationL', 'periodicExcitationR', 'innovationExcitationL', 'innovationExcitationR',
                'analysisModelErrorL', 'analysisModelErrorR', 'modelGainL', 'modelGainR']
ANALYSIS = {'sample_rate': RATE, 'analysis': {
    'yin': {'fmin_hz': 35., 'fmax_hz': 1200., 'threshold': .15, 'rms_floor': 1e-6},
    'bands': {'shape_floor_dbfs': -120.},
    'shape_fixture_fit': {'frequency_band_hz': [200., 7000.], 'shift_grid_st': [-15., 15., .05]}}}


def digest(data):
    return hashlib.sha256(np.asarray(data, dtype='<f4').tobytes()).hexdigest()


def harmonic(f0=110., formant_st=0., frames=72000):
    """Fixed cosine phases, input-only analytic RMS gain, no candidate access."""
    t = time_axis(RATE, frames)
    h = np.arange(1, int(.45 * RATE // f0) + 1)
    amplitudes = envelope(h * f0 / 2 ** (formant_st / 12))
    gain = 10 ** (-18 / 20) / np.sqrt(.5 * np.sum(amplitudes ** 2))
    body = sum(tone(t + 1 / (4 * k * f0), k * f0, a) for k, a in zip(h, amplitudes)) * gain
    return stereo(body).astype(np.float32), float(gain)


def fixtures():
    base, gain = harmonic()
    pair = base.copy()
    event = 38400
    t = time_axis(RATE, len(base))
    h = np.arange(1, int(.45 * RATE // 110) + 1)
    # One unpredictable, declared material perturbation with continuous F0.
    # No time/frequency/event identity is supplied to the renderer.
    extra = sum(tone(t + 1 / (4 * k * 110), k * 110, a * (.25 if k % 3 == 1 else -.1))
                for k, a in zip(h, envelope(h * 110))) * gain
    pair[event:] += stereo(extra)[event:].astype(np.float32)
    sine = stereo(tone(t, 110., 10 ** (-18 / 20))).astype(np.float32)
    impulse = np.zeros((24000, 2), np.float32)
    impulse[4800] = [.125, .125]
    return {'harmonic110': base, 'sine110': sine, 'paired_perturbation': pair, 'impulse': impulse}


def resonances(audio, f0, first, last):
    """Detect peaks independently, then interpolate three neighboring log bins.

    Frequencies are projected at the observed fundamental, never a fitted target.
    The three most prominent (>3 dB) local envelope maxima below8kHz are sorted
    by frequency. Source-only calibration determines identifiable indices.
    """
    if not f0:
        return {'centers_hz': [], 'all_detected_peaks': [], 'levels_dbfs': [], 'frequencies_hz': []}
    levels = np.asarray(harmonic_levels(audio, f0, RATE, start_frame=first,
                                      stop_frame=last, max_harmonics=int(8000 // f0)), float)
    peaks, properties = find_peaks(levels, prominence=3.)
    rows = []
    for j, k in enumerate(peaks):
        if k == 0 or k == len(levels) - 1:
            continue
        a, b, c = levels[k - 1:k + 2]
        divisor = a - 2 * b + c
        offset = float(np.clip(.5 * (a - c) / divisor, -.5, .5)) if divisor < 0 else 0.
        rows.append({'frequency_hz': float((k + 1 + offset) * f0),
                     'level_dbfs': float(b), 'prominence_db': float(properties['prominences'][j])})
    picked = sorted(sorted(rows, key=lambda r: r['prominence_db'], reverse=True)[:3],
                    key=lambda r: r['frequency_hz'])
    return {'centers_hz': [r['frequency_hz'] for r in picked], 'all_detected_peaks': rows,
            'levels_dbfs': levels.tolist(), 'frequencies_hz': (np.arange(1, len(levels) + 1) * f0).tolist()}


def observed(audio, kind, expected_hz, start=36000, stop=60000):
    core = _pitch_observation(audio, start, stop, ANALYSIS)
    family = measure_pitch_family(audio, RATE, pitch_observation=core,
                                  start_frame=start, stop_frame=stop,
                                  intended_frequency_hz=expected_hz)
    # A pure sine cannot satisfy the independently calibrated harmonic-family
    # sieve. Its YIN result and strongest spectral peak remain separate evidence.
    hz = core['frequency_hz'] if kind == 'sine110' and core['voiced'] else family['adjudicated_fundamental_hz']
    return {'core': core, 'family': family, 'selected_hz': hz,
            'pitch_error_cents': float(1200 * np.log2(hz / expected_hz)) if hz else None,
            'selection': 'sine_YIN_single_harmonic_calibration' if kind == 'sine110' else 'blind_primitive_harmonic_family'}


def queue_policy(latency_samples):
    """Declare output/stem queue timing, separately from transformed response."""
    if latency_samples not in (0, 64):
        raise ValueError('Expected output queue must be 0 or 64 samples')
    return {
        'reported_delay_target_samples': latency_samples,
        'clock_policy': f'Stems delayed{latency_samples}/output-aligned; observations current model after tick; no silent clock equivalence.',
    }


def check_capture_contract(metadata, policy):
    """Reject queue/readback or stem corruption before interpreting sound metrics."""
    if metadata.get('latency_samples') != policy['reported_delay_target_samples']:
        raise ValueError('Actual renderer queue differs from frozen expected latency')
    for field in ('wet_reconstruction_max_absolute_error', 'output_stem_max_absolute_error'):
        value = metadata.get(field)
        if value is None or not np.isfinite(value) or value < 0 or value > policy['thresholds'][field]:
            raise ValueError('Actual renderer stem contract failed: ' + field)


def prepare(output, latency_samples=0):
    queue = queue_policy(latency_samples)
    output.mkdir(parents=True, exist_ok=False)
    if sha256(PARENT_POLICY) != PARENT_POLICY_HASH:
        raise ValueError('Parent policy changed; require explicit review before another freeze')
    data = fixtures()
    source = observed(data['harmonic110'], 'harmonic110', 110.)
    sine = observed(data['sine110'], 'sine110', 110.)
    calibration = {}
    for pitch, formant in GRID:
        ideal, gain = harmonic(110 * 2 ** (pitch / 12), formant)
        peaks = resonances(ideal, 110 * 2 ** (pitch / 12), 36000, 60000)
        targets = np.array([800., 1600., 3200.]) * 2 ** (formant / 12)
        centers = peaks['centers_hz']
        errors = [float(12 * np.log2(c / target)) for c, target in zip(centers, targets)]
        identifiable = [i for i, error in enumerate(errors) if abs(error) <= 1.]
        calibration[f'{pitch},{formant}'] = {'input_sha256': digest(ideal), 'fixed_input_gain': gain,
            'raw_centers_hz': centers, 'true_centers_hz': targets.tolist(), 'errors_st': errors,
            'identifiable_resonance_indices': identifiable, 'qualified': len(centers) == 3 and len(identifiable) >= 2}
    policy = {'schema': 'voxshift-realtime-initial48-policy-v2', 'parent_policy_sha256': PARENT_POLICY_HASH,
        'sample_rate': RATE, 'block': 128, 'in_place': False, 'grid_pitch_formant_st': GRID,
        'controls': {'mode': 0, 'drive': 0., 'mix': 1., 'bypass': False, 'link': False, 'linear_gain': 1.},
        'stationary_frames': [36000, 60000], 'fixture_frames': {n: len(v) for n, v in data.items()},
        'execution_order': 'Static nine-grid first. Timing fixtures require --include-timing after parent review; broader qualification never automatic.',
        'paired_event_frame': 38400,
        'paired_difference_observation_frames': [48000, 67200],
        'impulse_frame': 4800, **queue,
        'thresholds': {'pitch_absolute_cents_max': 25., 'formant_identifiable_center_error_st_max': 1.,
                       'octave_up_source_exclusive_odd_power_db_relative_to_wet_rms_max': -30.,
                       'transport_strictly_below_ms': 2., 'transport_engineering_max_samples': 64,
                       'first_response_absolute_amplitude': .001, 'wet_reconstruction_max_absolute_error': 4 * float(np.finfo(np.float32).eps),
                       'output_stem_max_absolute_error': 0.},
        'resonance_estimator': 'Top3 >3dB-prominent independent harmonic-amplitude peaks, local3-point log interpolation; observed f0 only; source-only ideal-grid calibration.',
        'shape_fit_role': 'Descriptive only; explicit profiled dB offset does not change audio or primary formant gate.',
        'timing_scope': 'Raw paired STEP difference first/peak/centroid/percentiles over remaining33600frames; energy moments depend on finite observation duration, not a bulk-delay estimate. Later correct pitch does not backdate early transformed transport. Periodic and innovation separated.',
        'observer_window_samples': 19200, 'stems_columns_f32': STEMS, 'observations_columns_f64': OBSERVATIONS,
        'output_audio_fitting': False, 'source_normalization': 'Fixed analytic input RMS only; none on captures.',
        'qualification_limits': 'First synthetic functional diagnostic only; not full latency/quality/listening/device qualification.'}
    freeze = {'schema': 'voxshift-realtime-initial48-freeze-v2', 'policy': policy,
        'source_sha256': {name: digest(values) for name, values in data.items()},
        'source_qualification': {'harmonic110': source, 'sine110': sine, 'ideal_grid_resonances': calibration},
        'qualified_before_capture': source['family']['status'] == 'supported_present_fundamental'
            and source['pitch_error_cents'] is not None and abs(source['pitch_error_cents']) <= 25
            and sine['pitch_error_cents'] is not None and abs(sine['pitch_error_cents']) <= 25
            and all(r['qualified'] for r in calibration.values()),
        'adapter_sha256': sha256(__file__), 'probe_sha256': sha256(PROBE), 'dsp_lab': toolchain(),
        'renderer_source_sha256': sha256(ENGINE / 'LowLatencyVoiceEngine.h') if (ENGINE / 'LowLatencyVoiceEngine.h').is_file() else None}
    write_json(output / 'freeze.json', freeze)
    print(output / 'freeze.json')
    return freeze


def build(folder, development, *, extra_flags=()):
    include = get_include()
    package = toolchain()
    if package.get('editable_install') and not development:
        raise ValueError('Editable DSP Lab requires --development-runtime; never final qualification')
    header = ENGINE / 'LowLatencyVoiceEngine.h'
    if not header.is_file():
        raise FileNotFoundError(header)
    flags = ['-std=c++17', '-O2', '-fvisibility=hidden', '-fvisibility-inlines-hidden',
             '-ffunction-sections', '-fdata-sections']
    if sys.platform == 'darwin':
        sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
        flags += ['-isystem', str(sdk / 'usr/include/c++/v1')]
    compiler = os.environ.get('CXX', 'c++')
    binary = folder / 'realtime_voice_probe'
    command = [compiler, *flags, *extra_flags, '-I' + str(ENGINE), '-I' + str(include), str(PROBE), '-o', str(binary)]
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    (folder / 'compile.log').write_text(result.stdout)
    result.check_returncode()
    distribution = importlib.metadata.distribution('freqheads-dsp-lab')
    record = {'command': command, 'compiler_version': subprocess.check_output([compiler, '--version'], text=True),
              'binary_sha256': sha256(binary), 'probe_sha256': sha256(PROBE), 'dsp_lab': package,
              'dsp_lab_direct_url': json.loads(distribution.read_text('direct_url.json') or '{}'),
              'installed_include': str(include), 'development_runtime_explicit': development,
              'source_sha256': {str(p.relative_to(ROOT)): sha256(p) for p in sorted(ENGINE.glob('*.h'))},
              'shared_header_sha256': {str(p.relative_to(include)): sha256(p) for p in sorted(include.rglob('*.hpp'))},
              'git_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
              'git_status': subprocess.check_output(['git', 'status', '--short'], cwd=ROOT, text=True)}
    write_json(folder / 'build.json', record)
    return binary, record


def timing(audio, event):
    values = np.asarray(audio[event:], float)
    amplitude = np.max(np.abs(values), axis=1)
    energy = np.mean(values ** 2, axis=1)
    total = float(energy.sum())
    above = np.flatnonzero(amplitude > .001)
    peak = int(np.argmax(amplitude)) if len(amplitude) and amplitude.max() else None
    return {'event_frame': event, 'first_above_minus60dbfs_samples': int(above[0]) if len(above) else None,
            'peak_samples': peak, 'peak_absolute': float(amplitude.max()) if len(amplitude) else 0.,
            'energy_centroid_samples': float(np.dot(np.arange(len(energy)), energy) / total) if total else None,
            'energy_percentile_samples': {str(p): int(np.searchsorted(np.cumsum(energy), total * p / 100))
                                          for p in (10, 50, 90)} if total else {},
            'rms_dbfs': db(rms(values)), 'timing_is_raw_no_alignment_or_gain_fit': True}


def capture(binary, scratch, evidence, name, source, pitch, formant):
    stems_path, observations_path = scratch / (name + '.stems'), scratch / (name + '.observations')
    command = [binary, pitch, formant, RATE, 128, 0, stems_path, observations_path, '-']
    audio = render_float32(command, source)
    stems = np.fromfile(stems_path, '<f4').reshape((-1, 10))
    rows = np.fromfile(observations_path, '<f8').reshape((-1, len(OBSERVATIONS)))
    metadata = json.loads(Path(str(stems_path) + '.json').read_text())
    if stems.shape[0] != source.shape[0] or not np.isfinite(stems).all() or not np.isfinite(rows).all():
        raise ValueError('Invalid actual-engine stem/observation contract')
    metadata['audio_sha256'] = digest(audio)
    metadata['stems_sha256'] = sha256(stems_path)
    metadata['observations_sha256'] = sha256(observations_path)
    metadata['command'] = [str(s) for s in command]
    metadata['last_observation'] = dict(zip(OBSERVATIONS, rows[-1].tolist()))
    metadata['maximum_observations'] = dict(zip(OBSERVATIONS, np.max(rows, axis=0).tolist()))
    evidence.mkdir(parents=True, exist_ok=True)
    retained_trace = evidence / (name + '.observations.f64')
    shutil.copyfile(observations_path, retained_trace)
    metadata['retained_nonaudio_observation_trace'] = str(retained_trace)
    return audio, stems, rows, metadata


def run(freeze_path, output, development, include_timing=False):
    freeze = json.loads(freeze_path.read_text())
    if freeze['adapter_sha256'] != sha256(__file__) or freeze['probe_sha256'] != sha256(PROBE):
        raise ValueError('Adapter/probe changed after freeze; prepare another source-only freeze before rendering')
    if not freeze['qualified_before_capture']:
        raise ValueError('Source qualification failed before renderer capture; see freeze.json')
    if freeze.get('renderer_source_sha256') != sha256(ENGINE / 'LowLatencyVoiceEngine.h'):
        raise ValueError('Renderer source changed after freeze; freeze the source again before rendering')
    data = fixtures()
    if freeze['source_sha256'] != {name: digest(values) for name, values in data.items()}:
        raise ValueError('Regenerated source bytes differ from freeze')
    output.mkdir(parents=True, exist_ok=False)
    binary, provenance = build(output, development)
    report = {'schema': 'voxshift-realtime-initial48-report-v2', 'freeze_path': str(freeze_path),
              'freeze_sha256': sha256(freeze_path), 'build': provenance, 'cases': [],
              'status': 'in_progress', 'include_timing': include_timing,
              'no_waveform_fitting_or_normalization': True}
    write_json(output / 'summary.json', report)
    with audio_workspace() as temporary:
        scratch = Path(temporary)
        for pitch, formant in GRID:
            case = {'pitch_st': pitch, 'formant_st': formant, 'captures': {}, 'static': {}, 'timing': {}}
            captured = {}
            for name, source in data.items():
                if not include_timing and name not in ('harmonic110', 'sine110'):
                    continue
                audio, stems, rows, metadata = capture(binary, scratch, output / 'observations', f'p{pitch}f{formant}-{name}', source, pitch, formant)
                captured[name] = (audio, stems, rows)
                case['captures'][name] = metadata
                check_capture_contract(metadata, freeze['policy'])
                if name in ('harmonic110', 'sine110'):
                    result = observed(audio, name, 110 * 2 ** (pitch / 12))
                    result['pitch_gate'] = result['pitch_error_cents'] is not None and abs(result['pitch_error_cents']) <= 25
                    if name == 'harmonic110':
                        peaks = resonances(audio, result['selected_hz'], 36000, 60000)
                        calibration = freeze['source_qualification']['ideal_grid_resonances'][f'{pitch},{formant}']
                        errors = [float(12 * np.log2(c / target)) for c, target in zip(peaks['centers_hz'], calibration['true_centers_hz'])]
                        indices = calibration['identifiable_resonance_indices']
                        result['formant_centers'] = peaks
                        result['formant_errors_st'] = errors
                        result['source_calibrated_identifiable_indices'] = indices
                        result['formant_gate'] = len(errors) == 3 and all(abs(errors[i]) <= 1 for i in indices)
                        result['descriptive_shape_fit'] = shape_fit(peaks['frequencies_hz'], peaks['levels_dbfs'], ANALYSIS)
                        levels = harmonic_levels(stems[:, 4:6].copy(), 110., RATE, start_frame=36000,
                                                 stop_frame=60000, max_harmonics=72)
                        odd_power = sum(10 ** (v / 10) / 2 for v in levels[::2])
                        wet_rms = rms(stems[36000:60000, 4:6])
                        result['source_exclusive_odd_power_db_relative_to_wet_rms'] = float(10 * np.log10(max(odd_power, 1e-30) / max(wet_rms ** 2, 1e-30)))
                        result['octave_up_leakage_gate'] = None if pitch != 12 else result['source_exclusive_odd_power_db_relative_to_wet_rms'] <= -30
                        result['stem_pitch'] = {label: observed(stems[:, a:b].copy(), 'harmonic110', 110 * 2 ** (pitch / 12))
                                                for label, a, b in [('periodic', 0, 2), ('innovation', 2, 4), ('wet', 4, 6)]}
                    case['static'][name] = result
            if include_timing:
                base, perturbed = (captured[n] for n in ('harmonic110', 'paired_perturbation'))
                event = freeze['policy']['paired_event_frame']
                case['paired_prefix_exact_audio'] = bool(np.array_equal(base[0][:event], perturbed[0][:event]))
                case['paired_prefix_exact_stems'] = bool(np.array_equal(base[1][:event], perturbed[1][:event]))
                if not case['paired_prefix_exact_audio'] or not case['paired_prefix_exact_stems']:
                    raise ValueError('Paired inputs have different output before their event')
                for label, a, b in [('periodic', 0, 2), ('innovation', 2, 4), ('wet', 4, 6), ('output', 8, 10)]:
                    difference = (perturbed[1][:, a:b] - base[1][:, a:b]).astype(np.float32)
                    case['timing'][label] = timing(difference, event)
                    case['timing'][label]['late_difference_pitch_observation'] = observed(
                        difference, 'harmonic110', 110 * 2 ** (pitch / 12), 48000, 67200)
                    case['timing'][label]['early_transform_verdict'] = 'unestablished; later stationary frequency cannot backdate first difference response'
                impulse = captured['impulse']
                case['impulse_timing'] = {label: timing(impulse[1][:, a:b], 4800)
                                         for label, a, b in [('periodic', 0, 2), ('innovation', 2, 4), ('wet', 4, 6), ('dry', 6, 8), ('output', 8, 10)]}
            harmonic_result = case['static']['harmonic110']
            case['static_functional_gates_pass'] = harmonic_result['pitch_gate'] and harmonic_result['formant_gate'] and (
                harmonic_result['octave_up_leakage_gate'] is not False) and case['static']['sine110']['pitch_gate']
            report['cases'].append(case)
            write_json(output / 'summary.json', report)
            print(f'P{pitch:+} F{formant:+}: static gates {case["static_functional_gates_pass"]}', flush=True)
    report['all_static_functional_gates_pass'] = all(row['static_functional_gates_pass'] for row in report['cases'])
    report['status'] = 'initial_functional_pass_transport_unestablished' if report['all_static_functional_gates_pass'] else 'functional_failure_stop_before_broader_qualification'
    report['audio_retained'] = False
    report['next_scope'] = 'Parent review required before broader rates/CPU/natural validation; no automatic expansion.'
    write_json(output / 'summary.json', report)
    print(output / 'summary.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    pre = commands.add_parser('prepare', help='Freeze source qualification before any renderer capture')
    pre.add_argument('--output', type=Path, required=True)
    pre.add_argument('--latency-samples', type=int, choices=(0, 64), default=0,
                     help='Expected explicit output/stem queue; R4=0, earlier revisions=64. Not transformed-response latency.')
    render = commands.add_parser('run', help='Compile actual engine and execute the frozen first cohort')
    render.add_argument('--freeze', type=Path, required=True)
    render.add_argument('--output', type=Path, required=True)
    render.add_argument('--development-runtime', action='store_true')
    render.add_argument('--include-timing', action='store_true', help='Add preregistered timing fixtures; static cohort is the first default gate')
    args = parser.parse_args()
    if args.command == 'prepare':
        prepare(args.output.resolve(), args.latency_samples)
    else:
        run(args.freeze.resolve(), args.output.resolve(), args.development_runtime, args.include_timing)


if __name__ == '__main__':
    main()
