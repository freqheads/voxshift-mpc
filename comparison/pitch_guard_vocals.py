"""VoxShift pitch-guard build and private natural-vocal qualification adapter.

The SDK builds the actual plugin; DSP Lab owns audio decoding, renderer
transport, metrics, hashes and workspaces. This module owns only VoxShift's
profiles, controls and fixed qualification policy. No device writes occur.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from types import SimpleNamespace
import warnings

import numpy as np
from dsp_lab.audio import read_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
PIN = 'e6f2cd33f65ef3605825783325dd7b4bb6aed670'
CASES = {
    'manual': {}, 'pitch-up': {'Pitch': 12}, 'pitch-down': {'Pitch': -12},
    'formant-up': {'Formant': 12}, 'formant-down': {'Formant': -12},
    'quantize': {'Mode': 1}, 'robot': {'Mode': 2},
}
DEFAULTS = dict(Output=0, Pitch=0, Formant=0, Link=0, Mode=0,
                Drive=0, Mix=100, Bypass=0)


def identity(allow_development=False, *, expected_pin=PIN):
    """Require an immutable installed revision; preserve the historical pin.

    A newer consumer must request its own full commit explicitly. The optional
    development escape applies only to editable installs, never another frozen
    published revision.
    """
    result = toolchain()
    if result.get('source_commit') != expected_pin or result.get('editable_install'):
        if not (allow_development and result.get('editable_install')):
            raise ValueError('Use this checkout\'s published DSP Lab pin')
        result['development_only'] = True
    return result


def build(args, *, expected_pin=PIN):
    """Freeze local source into a fresh SDK project and build one profile.

    Allocation/setup happens here, outside any CPU measurement. The original
    wrapper, parameter IDs, arithmetic settings and latency policies are used.
    An explicit define selects guard0/1/2 and optional voice-band0/1. All shared
    headers come from the installed immutable DSP Lab package.
    """
    runtime = identity(getattr(args, 'allow_development_runtime', False), expected_pin=expected_pin)
    from dsp_lab.cpp import get_include
    shared_headers = {str(p.relative_to(get_include())): sha256(p)
                      for p in sorted(get_include().rglob('*.hpp'))}
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    project = folder / 'project'
    source_project = args.source_project.resolve(strict=True)
    shutil.copytree(source_project / 'src', project / 'src')
    shutil.copyfile(source_project / 'plugin.json', project / 'plugin.json')
    sys.path.insert(0, str(ROOT / 'scripts'))
    spec = importlib.util.spec_from_file_location('pitch_guard_sdk', ROOT / 'scripts/build.py')
    sdk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sdk)
    definitions = [f'VOXSHIFT_PITCH_GUARD_PROFILE={args.profile}',
                   f'VOXSHIFT_PITCH_GUARD_VOICE_BAND={args.voice_band}']
    namespace = SimpleNamespace(toolchain='gcc', native_toolchain='system', zig=None,
                                debug=False, define=definitions,
                                mac_sign='auto', win_sign='auto')
    builder = sdk.Builder(namespace, str(project), json.loads((project / 'plugin.json').read_text()))
    commands = []
    original_compile = builder.compile

    def recorded_compile(label, argv, output, *extra, **kwargs):
        commands.append({'label': label, 'argv': list(map(str, argv))})
        return original_compile(label, argv, output, *extra, **kwargs)

    builder.compile = recorded_compile
    library = folder / ('voxshift.dylib' if platform.system() == 'Darwin' else 'voxshift.so')
    if not builder.build_native(str(library)):
        raise RuntimeError('Native compiler unavailable')
    diagnostic = {}
    if not getattr(args, 'skip_guard_probe', False):
        probe = folder / 'engine-probe'
        probe_source = ROOT / 'tests/pitch_correction_guard_probe.cpp'
        probe_argv = sdk.find_system_cxx() + [
            '-std=c++17', '-O2', '-I' + str(project / 'src'),
            *['-D' + definition for definition in definitions],
        ]
        from dsp_lab.cpp import include_flags
        probe_argv += include_flags() + [str(probe_source), '-o', str(probe)]
        subprocess.run(probe_argv, check=True)
        commands.append({'label': 'diagnostic_engine_probe', 'argv': probe_argv})
        diagnostic = {'probe': str(probe), 'probe_sha256': sha256(probe),
                      'probe_source_sha256': sha256(probe_source)}
    if shared_headers != {str(p.relative_to(get_include())): sha256(p)
                          for p in sorted(get_include().rglob('*.hpp'))}:
        raise RuntimeError('Shared runtime headers changed during compilation')
    write_json(folder / 'build.json', {
        'schema': 'voxshift-pitch-guard-native-build-v1',
        'profile': args.profile, 'voice_band': bool(args.voice_band),
        'library': str(library), 'library_sha256': sha256(library),
        **diagnostic,
        'source_sha256': {p.name: sha256(p) for p in sorted((project / 'src').iterdir()) if p.is_file()},
        'definitions': definitions, 'commands': commands, 'dsp_lab': runtime,
        'runtime_headers_sha256': shared_headers,
        'source_project': str(source_project),
        'adapter_sha256': sha256(__file__),
        'git_head': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip(),
    })
    print(folder / 'build.json')


def audio_summary(source, output, rate, *, latency_samples=2048):
    """Return unfitted signal witnesses, not a perceptual quality verdict.

    Input-time windows use the declared delay (default2048samples preserves the
    historical guard study); no gain/delay/polarity is fitted. A dropout flag
    means an active10ms input window(≥−50dBFS) has
    output below0.001of input RMS. A click witness counts raw adjacent changes
    over0.5FS and is not itself a click detector. Preserve all such flags.
    """
    if isinstance(latency_samples, bool) or not isinstance(latency_samples, int) or latency_samples < 0:
        raise ValueError('Declared alignment must be a nonnegative integer sample count')
    block = max(1, round(rate * .010))
    aligned = output[latency_samples:latency_samples + len(source)]
    count = min(len(source), len(aligned)) // block
    a = source[:count * block].reshape(count, block, 2).astype(np.float64)
    b = aligned[:count * block].reshape(count, block, 2).astype(np.float64)
    ar = np.sqrt(np.mean(a*a, axis=(1, 2)))
    br = np.sqrt(np.mean(b*b, axis=(1, 2)))
    active = ar >= 10**(-50/20)
    dropouts = np.flatnonzero(active & (br < ar * .001))
    difference = np.abs(np.diff(output.astype(np.float64), axis=0))
    return {
        'all_finite': bool(np.isfinite(output).all()),
        'input_rms': float(rms(source)), 'output_rms': float(rms(output)),
        'channel_peak': np.max(np.abs(output), axis=0).astype(float).tolist(),
        'output_sha256_float32': __import__('hashlib').sha256(output.astype('<f4').tobytes()).hexdigest(),
        'frames': len(output), 'declared_alignment_samples': latency_samples,
        'active_10ms_windows': int(np.count_nonzero(active)),
        'dropout_10ms_windows': dropouts.tolist(),
        'raw_adjacent_changes_over_halfscale': int(np.count_nonzero(difference > .5)),
        'max_adjacent_change': float(np.max(difference)),
        'tail_last20ms_peak': float(np.max(np.abs(output[-max(1, round(rate*.020)):]))),
    }


def capture(args):
    """Render every manifest clip locally, full length and native rate/stereo.

    Requires a frozen policy JSON. Per render: fresh actual-plugin process,
    100ms silence preroll, complete unnormalized clip,1s zero tail, block128,
    FixedStudio latency. Reports persist; dense audio is disposable unless
    --retain-audio explicitly selects local audition output. No upload occurs.
    Exact manual-mode equality is required between all profiles. Automatic
    differences and safety flags are reported without inventing an F0 truth.
    """
    runtime = identity()
    destination = args.output.resolve()
    destination.mkdir(parents=True, exist_ok=False)
    manifest = json.loads(args.manifest.read_text())
    policy = json.loads(args.policy.read_text())
    if (policy.get('schema') != 'voxshift-pitch-guard-natural-policy-v1' or
            policy.get('common_controls') != DEFAULTS or
            policy.get('case_controls') != {name: value for name, value in CASES.items() if value} or
            policy.get('preroll_ms') != 100 or policy.get('zero_tail_ms') != 1000):
        raise ValueError('Capture implementation does not match declared policy')
    builds = [json.loads(path.read_text()) for path in args.build]
    requested_profiles = sorted((row['profile'], bool(row['voice_band'])) for row in policy['profiles'])
    actual_profiles = sorted((row['profile'], bool(row['voice_band'])) for row in builds)
    if actual_profiles != requested_profiles:
        raise ValueError('Build profiles differ from frozen natural policy')
    if set(args.cases.split(',')) != set(policy['cases']):
        raise ValueError('Case cohort differs from frozen natural policy')
    if len({json.dumps(record['source_sha256'], sort_keys=True) for record in builds}) != 1:
        raise ValueError('Variants must use exactly the same source snapshot')
    for record in builds:
        if sha256(record['library']) != record['library_sha256']:
            raise ValueError('Native library changed after freezing')
        if 'probe' in record and sha256(record['probe']) != record['probe_sha256']:
            raise ValueError('Engine probe changed after freezing')
    report = {
        'schema': 'voxshift-pitch-guard-natural-vocals-v1', 'status': 'running',
        'policy': policy, 'policy_sha256': sha256(args.policy),
        'manifest_sha256': sha256(args.manifest), 'builds': builds,
        'dsp_lab': runtime, 'adapter_sha256': sha256(__file__), 'clips': [],
        'scope': 'Actual compiled native output, local full-rate vocals; no ground-truth F0 or listening verdict.',
    }
    write_json(destination / 'summary.json', report)
    try:
        with audio_workspace() as scratch:
            for clip in manifest['records']:
                report['current'] = {'clip': clip['id'], 'phase': 'verify_and_decode_local_copy'}
                write_json(destination / 'summary.json', report)
                path = Path(clip['local_path']).resolve(strict=True)
                if sha256(path) != clip['local_sha256']:
                    raise ValueError('Clip changed after acquisition: ' + clip['id'])
                rate = int(clip['local_probe']['sample_rate'])
                with warnings.catch_warnings(record=True) as caught:
                    source = read_stereo(path, sample_rate=rate)
                source = np.asarray(source, dtype=np.float32)
                if len(source) != clip['local_probe']['frames']:
                    raise ValueError('Decoder changed sample count')
                preroll = np.zeros((round(.1*rate), 2), dtype=np.float32)
                audio = np.concatenate((preroll, source, np.zeros((rate, 2), dtype=np.float32)))
                item = {'id': clip['id'], 'input_sha256': clip['local_sha256'],
                        'rate': rate, 'source_frames': len(source),
                        'decode_warnings': [str(w.message) for w in caught], 'cases': {}}
                report['clips'].append(item)
                for case in args.cases.split(','):
                    controls = {**DEFAULTS, **CASES[case]}
                    results = []
                    item['cases'][case] = {'controls': controls, 'renders': results}
                    for record in builds:
                        report['current'] = {'clip': clip['id'], 'case': case,
                                             'profile': record['profile'],
                                             'voice_band': record['voice_band']}
                        write_json(destination / 'summary.json', report)
                        name = f"{clip['id']}--{case}--p{record['profile']}--band{int(record['voice_band'])}"
                        configuration = scratch / 'render.json'
                        observation = destination / (name + '.json')
                        write_json(configuration, {'plugin': record['library'], 'rate': rate,
                                                    'block': 128, 'controls': controls,
                                                    'latency_policy': 'fixed'})
                        output = render_float32([sys.executable, ROOT / 'comparison/candidate_host.py',
                                                 configuration, observation], audio)
                        summary = audio_summary(audio[:-rate], output, rate)
                        observed = json.loads(observation.read_text())
                        if observed['reported_latency_samples'] != 2048:
                            raise ValueError('Native fixed latency changed')
                        summary.update(profile=record['profile'], voice_band=record['voice_band'],
                                       observation_file=observation.name)
                        results.append(summary)
                        if controls['Mode'] and 'probe' in record:
                            trace_path = scratch / 'trace.f64'
                            # Match the accepted normalized SDK control, including
                            # Output0's small Float/FMA mapping residue; no audio fit.
                            exponent = np.float32(np.float32(observed['readback']['Output']['units']) / np.float32(20))
                            gain = float(np.power(np.float32(10), exponent))
                            summary['engine_probe_accepted_linear_gain'] = gain
                            engine_output = render_float32([
                                record['probe'], 'native-' + case, rate, 128, 0, trace_path, '-',
                                repr(gain)], audio)
                            summary['engine_probe_matches_native_exactly'] = bool(
                                np.array_equal(output, engine_output))
                            if not summary['engine_probe_matches_native_exactly']:
                                raise ValueError('Diagnostic Engine does not match actual native output')
                            if record['profile'] > 0:
                                summary['diagnostics'] = trace_summary(trace_path, rate, len(audio))
                        if args.retain_audio:
                            from scipy.io import wavfile
                            wavfile.write(destination / (name + '.wav'), rate, output)
                    manual = controls['Mode'] == 0
                    equal = len({x['output_sha256_float32'] for x in results}) == 1
                    item['cases'][case] = {'controls': controls, 'renders': results,
                                           'exact_all_profiles': equal,
                                           'manual_preservation_pass': equal if manual else None}
                    write_json(destination / 'summary.json', report)
                    print(clip['id'], case, 'exact=' + str(equal), flush=True)
                    if manual and not equal:
                        raise ValueError('Manual-mode preservation failure; evidence retained')
    except Exception as error:
        report['status'] = 'failed'
        report['error'] = repr(error)
        write_json(destination / 'summary.json', report)
        raise
    report['status'] = 'complete'
    report.pop('current', None)
    report['listening_acceptance'] = 'not assessed'
    write_json(destination / 'summary.json', report)


def trace_summary(path, rate, frames):
    """Summarize the frozen32column actual-Engine trace with time weights.

    The probe stores every estimate/event/STFT decision. Between rows the last
    observed flag is held; coverage counts those explicit durations. Confidence
    and trusted coverage describe the algorithm, not externally verified F0.
    """
    trace = np.fromfile(path, dtype=np.float64).reshape(-1, 32)
    if not len(trace) or not np.isfinite(trace).all():
        raise ValueError('Invalid diagnostic trace')
    times = trace[:, 0].astype(np.int64)
    if (times[0] != 0 or times[-1] >= frames or
            np.any(np.diff(times) <= 0) or np.any(trace[:, 0] != times)):
        raise ValueError('Nonmonotonic or out-of-range diagnostic timestamps')
    ends = np.append(times[1:], frames)
    start, stop = round(.1*rate), frames-rate
    durations = np.maximum(0, np.minimum(ends, stop)-np.maximum(times, start))
    voiced = trace[:, 21] != 0
    trusted = trace[:, 22] != 0
    total = int(np.sum(durations))
    voiced_frames = int(np.sum(durations[voiced]))
    trusted_frames = int(np.sum(durations[trusted]))
    return {
        'trace_rows': len(trace),
        'estimate_updates': int(trace[-1, 3]),
        'novelty_events': int(trace[-1, 4]),
        'innovation_events': int(trace[-1, 5]),
        'accepted_pitches': int(trace[-1, 6]),
        'body_frames': total, 'voiced_frames': voiced_frames,
        'trusted_frames': trusted_frames,
        'voiced_body_fraction': voiced_frames / max(1, total),
        'trusted_body_fraction': trusted_frames / max(1, total),
        'scope': 'Time-weighted self-diagnostics; F0 not ground-truth verified.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    b = commands.add_parser('build')
    b.add_argument('--profile', required=True, type=int, choices=(0, 1, 2))
    b.add_argument('--voice-band', type=int, default=1, choices=(0, 1))
    b.add_argument('--output', type=Path, required=True)
    b.add_argument('--source-project', type=Path, default=ROOT / 'plugins/VoxShift')
    b.add_argument('--skip-guard-probe', action='store_true',
                   help='Build a custom source snapshot without the guard-specific diagnostic probe')
    b.set_defaults(run=build)
    c = commands.add_parser('capture')
    c.add_argument('--build', action='append', type=Path, required=True)
    c.add_argument('--manifest', type=Path, required=True)
    c.add_argument('--policy', type=Path, required=True)
    c.add_argument('--output', type=Path, required=True)
    c.add_argument('--cases', default=','.join(CASES))
    c.add_argument('--retain-audio', action='store_true')
    c.set_defaults(run=capture)
    args = parser.parse_args()
    args.run(args)


if __name__ == '__main__':
    main()
