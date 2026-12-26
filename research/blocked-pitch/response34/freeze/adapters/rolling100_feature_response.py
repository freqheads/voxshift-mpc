"""VoxShift paired, input-only harmonic-tag response diagnosis.

DSP Lab owns byte transport, scratch lifetime, signals, projections and
provenance. This adapter fixes the plugin profile, source tags, calibration
controls and recognition policy. A recognized expected band is not a complete
pitch/formant, cold-acquisition, audibility or production-latency verdict.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np

from dsp_lab.cpp import get_include
from dsp_lab.metrics import harmonic_trajectory_projection
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace

from realtime_validation import capture, digest, harmonic, timing

PIN = 'efad9cf9ab572b5a75f5a61f5e653a7e1c720c61'
HEADER = '1ef014b253a57a70aea909fbbb4cb44fb7e4b9c946358e100396bf61f7e7b269'
RATE, FRAMES = 48000, 48000
POLICY = {
    'schema': 'voxshift-rolling100-feature-response-policy-v1',
    'objective': 'Observe paired input-only tagged-harmonic response in actual final output, periodic and innovation stems. Calibrate target/source-band recognition before capture. No promotion.',
    'sample_rate': RATE, 'frames': FRAMES, 'block': 128, 'in_place': False,
    'cases': [{'source_hz': f, 'tag_harmonic': h, 'pitch_st': p, 'formant_st': 0}
              for f, h in [(110, 9), (220, 5), (800, 3)] for p in [-12, 12]]
             + [{'source_hz': 110, 'tag_harmonic': 9, 'pitch_st': 12,
                 'formant_st': f} for f in [-12, 12]],
    'input_event': {'seed': 51051, 'frame_draw': [20000, 25000],
                    'tag_amplitude': .01, 'tag_duration_frames': 7200,
                    'recipe': 'Existing harmonic(f0,frames48000) analytic-RMS source. Add .01*cos(2*pi*h*f0*t) only from frozen random event through event+7200; no event metadata reaches engine. Base and paired paths have exact identical prefixes. Both source paths zero from frame43200; no output normalization.'},
    'observer': {'api': 'dsp_lab.metrics.harmonic_trajectory_projection',
                 'windows_frames': [48, 96, 240, 480, 960],
                 'window': 'rectangular', 'hop_frames': 12,
                 'last_endpoint_after_event_frames': 2880,
                 'projection_bands': 'Original tag and intended P-scaled tag in one supplied common harmonic basis; supplied input truth is not passed to renderer or an independent output F0 selector.',
                 'maximum_basis_leakage': .25, 'maximum_condition_number': 10,
                 'minimum_target_amplitude': .001,
                 'minimum_target_to_source_amplitude_ratio': 2.,
                 'sustained_frames': 96},
    'calibration': ['Correct target-frequency tag at input event',
                    'Wrong unshifted tag at input event', 'All zero',
                    'Correct target-frequency tag delayed exactly480frames'],
    'recognition': 'Require full rank, Gram leakage<=.25, condition<=10, raw projected target amplitude>=.001 and at least2x source amplitude. Controls must detect intended tag, reject source/zero, and never recognize delayed tag before480frames. This is a prospective diagnostic recognizer, not a universal quality threshold.',
    'latency': 'First nonzero paired output and first>.001 difference are transport witnesses only. Report earliest target recognition endpoint, start of96frame sustained run, and later endpoint when that run is confirmed. Never backdate confirmation. Windows include actual pre-event zeros and declare their complete support.',
    'limits': ['Known high-harmonic tag response does not qualify fundamental pitch, complete spectral-envelope response, startup acquisition or arbitrary voice transitions.',
               'Raw expected-band projection alone is not independent output pitch or proof that the entire difference is a correctly transformed tag. Candidate artifacts and other changed harmonics can enter those bands.',
               'No gain/phase/delay/polarity fitting, output normalization, limiter or discarded failure. Formant-dependent tag amplitude has no qualified truth model; no amplitude-fidelity/settling claim.',
               'No private recordings, native/VST3/MPC execution, CPU timing or listening. Zero queue is separate from analysis/model age and physical monitoring latency.'],
}


def active_policy(policy=None):
    return POLICY if policy is None else policy


def load_policy(path):
    """Read an explicit input-only response policy; retain the v1 default.

    New policies may select the reviewed source-origin profile and append
    equal-P/F cases. The recognizer, control thresholds and input recipe remain
    exactly the original v1 policy. The renderer receives audio and controls,
    never tag identities, event frames or supplied observer trajectories.
    """
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate response-policy key: '+key)
            result[key] = value
        return result
    policy = json.loads(path.read_text(), object_pairs_hook=unique)
    if not isinstance(policy, dict) or policy.get('schema') != 'voxshift-rolling100-feature-response-policy-v2':
        raise ValueError('Explicit response policy requires schema v2')
    if policy.get('candidate_header_sha256') != '35b1834148c4a2e87a3d44b5e06a2a6619b1d2f12fd301c99280a4bfab34e76d':
        raise ValueError('Unreviewed response candidate header')
    for name in ['sample_rate', 'frames', 'block', 'in_place', 'input_event',
                 'observer', 'calibration', 'recognition', 'latency']:
        if policy.get(name) != POLICY[name]:
            raise ValueError('Original response policy differs: '+name)
    original = POLICY['cases']
    cases = policy.get('cases')
    if not isinstance(cases, list) or cases[:len(original)] != original:
        raise ValueError('Original response cases must remain an exact prefix')
    expected = list(original)
    for f0, harmonic_index in [(65, 13), (110, 9), (220, 5), (800, 3)]:
        for pitch in [-12, 12]:
            case = {'source_hz': f0, 'tag_harmonic': harmonic_index,
                    'pitch_st': pitch, 'formant_st': pitch}
            if case not in expected:
                expected.append(case)
    if cases != expected or policy.get('event_source_hz_order') != [110, 220, 800, 65]:
        raise ValueError('Unreviewed equal-P/F case or source-event draw order')
    profile = policy.get('expected_profile')
    if not isinstance(profile, dict) or profile.get('stabilizeTargetPhase') is not False or profile.get('scaleSourcePhaseResiduals') is not False or profile.get('envelopeProfile') != 'r4SignificantLines':
        raise ValueError('Explicit study requires the reviewed source-origin R4 profile')
    return policy


def identity():
    data = toolchain()
    if data.get('editable_install') or data.get('source_commit') != PIN:
        raise ValueError('Published noneditable efad DSP Lab required')
    return data


def fixtures(policy=None):
    policy = active_policy(policy)
    rng = np.random.default_rng(policy['input_event']['seed'])
    events = {f: int(rng.integers(*policy['input_event']['frame_draw']))
              for f in policy.get('event_source_hz_order', [110, 220, 800])}
    t = time_axis(RATE, FRAMES)
    result = []
    for declaration in policy['cases']:
        f0, h = declaration['source_hz'], declaration['tag_harmonic']
        base, gain = harmonic(f0, frames=FRAMES)
        base[43200:] = 0
        tag = tone(t + 1/(4*h*f0), h*f0, .01)
        event = events[f0]
        extra = np.zeros(FRAMES)
        extra[event:event+7200] = tag[event:event+7200]
        pair = (base.astype(np.float64) + stereo(extra)).astype(np.float32)
        if not np.array_equal(base[:event], pair[:event]):
            raise ValueError('Paired source prefix differs')
        result.append({**declaration, 'event_frame': event,
                       'input_gain': gain, 'base': base, 'pair': pair})
    return result


def prepare(candidate_freeze: Path, output: Path, policy_path=None):
    policy = POLICY if policy_path is None else load_policy(policy_path)
    package = identity()
    candidate = json.loads(candidate_freeze.read_text())
    source = candidate_freeze.parent/'source'
    probe = candidate_freeze.parent/'rolling100_050_candidate_probe.cpp'
    if sha256(source/'LowLatencyVoiceEngine.h') != policy.get('candidate_header_sha256', HEADER):
        raise ValueError('Unreviewed candidate header')
    if policy_path is not None and candidate['policy']['profile'] != policy['expected_profile']:
        raise ValueError('Candidate copied settings differ from explicit policy')
    output.mkdir(parents=True, exist_ok=False)
    shutil.copytree(source, output/'source')
    shutil.copyfile(probe, output/probe.name)
    shutil.copyfile(candidate_freeze, output/'candidate-freeze.json')
    record = {
        'policy': policy, 'dsp_lab': package,
        'profile': candidate['policy']['profile'],
        'source_sha256': {p.name: sha256(p) for p in (output/'source').glob('*') if p.is_file()},
        'probe': probe.name, 'probe_sha256': sha256(probe),
        'candidate_freeze_sha256': sha256(candidate_freeze),
        'adapter_sha256': sha256(Path(__file__)),
        'fixtures': [{k: v for k, v in item.items() if k not in ['base', 'pair']}
                     | {'base_sha256': digest(item['base']), 'pair_sha256': digest(item['pair'])}
                     for item in fixtures(policy)],
        'status': 'frozen before any projections, compilation or captures',
    }
    if policy_path is not None:
        shutil.copyfile(policy_path, output/'response-policy.json')
        archive = output/'adapters'
        archive.mkdir()
        names = [Path(__file__).name, 'realtime_validation.py',
                 'parameter100_features.py', 'parameter100_pitch_family.py']
        for name in names:
            shutil.copyfile(Path(__file__).parent/name, archive/name)
        record.update(policy_sha256=sha256(policy_path),
                      adapter_sources={name: sha256(archive/name) for name in names})
    write_json(output/'freeze.json', record)


@lru_cache(maxsize=6)
def input_phase(frames, base_hz):
    return np.arange(frames, dtype=np.float64)*base_hz/RATE


def band_observation(audio, f0, h, P, first, last, policy=None):
    # P is exactly .5 or2; both expected bands occupy an integer common basis.
    base = f0/2 if P == .5 else f0
    indices = (2*h, h) if P == .5 else (h, 2*h)
    phase = input_phase(len(audio), base)
    r = harmonic_trajectory_projection(
        np.asarray(audio)[:, None], phase, RATE, harmonic_indices=indices,
        start_frame=first, stop_frame=last, window='rectangular')
    source, target = map(float, r.magnitudes)
    observer = active_policy(policy)['observer']
    conditioned = (r.basis_rank == 5
                   and r.max_basis_leakage <= observer['maximum_basis_leakage']
                   and r.condition_number <= observer['maximum_condition_number'])
    recognized = (conditioned and target >= observer['minimum_target_amplitude']
                  and target >= source*observer['minimum_target_to_source_amplitude_ratio'])
    return {'source_amplitude': source, 'target_amplitude': target,
            'basis_rank': r.basis_rank, 'max_basis_leakage': r.max_basis_leakage,
            'condition_number': r.condition_number, 'conditioned': bool(conditioned),
            'recognized': bool(recognized)}


def scan(audio, item, width, policy=None):
    event = item['event_frame']
    observer = active_policy(policy)['observer']
    rows, run_start, confirmed, first = [], None, None, None
    for after in range(observer['hop_frames'], observer['last_endpoint_after_event_frames']+1,
                       observer['hop_frames']):
        stop = event+after
        row = band_observation(audio, item['source_hz'], item['tag_harmonic'],
                               2**(item['pitch_st']/12), stop-width, stop, policy)
        row.update({'support': [stop-width, stop], 'after_event_frames': after})
        rows.append(row)
        if row['recognized']:
            if first is None:
                first = after
            if run_start is None:
                run_start = after
            if confirmed is None and after-run_start >= observer['sustained_frames']:
                confirmed = {'run_start_after_event_frames': run_start,
                             'confirmed_after_event_frames': after}
        else:
            run_start = None
    return {'window_frames': width, 'first_recognized_after_event_frames': first,
            'sustained': confirmed, 'rows': rows}


def calibration(item, policy=None):
    event = item['event_frame']
    t = time_axis(RATE, FRAMES)
    tag_hz = item['source_hz']*item['tag_harmonic']
    target = tone(t, tag_hz*2**(item['pitch_st']/12), .01)
    unshifted = tone(t, tag_hz, .01)
    signals = {'correct': np.zeros(FRAMES), 'source': np.zeros(FRAMES),
               'zero': np.zeros(FRAMES), 'delayed480': np.zeros(FRAMES)}
    signals['correct'][event:] = target[event:]
    signals['source'][event:] = unshifted[event:]
    signals['delayed480'][event+480:] = target[event+480:]
    entries = []
    for width in active_policy(policy)['observer']['windows_frames']:
        scans = {name: scan(signal, item, width, policy) for name, signal in signals.items()}
        correct = scans['correct']['first_recognized_after_event_frames']
        delayed = scans['delayed480']['first_recognized_after_event_frames']
        passed = (correct is not None and delayed is not None and delayed >= 480
                  and all(scans[name]['first_recognized_after_event_frames'] is None
                          for name in ['source', 'zero']))
        entries.append({'window_frames': width, 'passed': passed, 'scans': scans})
    return entries


def run(freeze_path: Path, output: Path):
    identity()
    freeze = json.loads(freeze_path.read_text())
    frozen = freeze_path.parent
    policy = freeze['policy']
    if policy.get('schema') == POLICY['schema']:
        if policy != POLICY:
            raise ValueError('Frozen legacy policy differs')
    else:
        if policy != load_policy(frozen/'response-policy.json') or sha256(frozen/'response-policy.json') != freeze.get('policy_sha256'):
            raise ValueError('Frozen explicit policy differs')
        for name, value in freeze['adapter_sources'].items():
            if sha256(frozen/'adapters'/name) != value:
                raise ValueError('Frozen adapter dependency differs: '+name)
            if sha256(Path(__file__).parent/name) != value:
                raise ValueError('Running adapter dependency differs: '+name)
    if freeze['adapter_sha256'] != sha256(Path(__file__)):
        raise ValueError('Frozen adapter differs')
    for name, digest_value in freeze['source_sha256'].items():
        if sha256(frozen/'source'/name) != digest_value:
            raise ValueError('Frozen source differs: '+name)
    if sha256(frozen/freeze['probe']) != freeze['probe_sha256']:
        raise ValueError('Frozen probe differs')
    data = fixtures(policy)
    if any(digest(item['base']) != declaration['base_sha256']
           or digest(item['pair']) != declaration['pair_sha256']
           for item, declaration in zip(data, freeze['fixtures'])):
        raise ValueError('Frozen inputs differ')
    output.mkdir(parents=True, exist_ok=False)
    report = {'policy': policy, 'profile': freeze['profile'],
              'freeze_sha256': sha256(freeze_path), 'dsp_lab': identity(),
              'scope': 'Standalone actual renderer; no native/hardware/listening/production qualification.',
              'calibration': [], 'cases': [], 'status': 'calibrating'}
    # Every calibration precedes compilation and every candidate capture.
    for item in data:
        report['calibration'].append({'case': {k: v for k, v in item.items() if k not in ['base', 'pair']},
                                      'windows': calibration(item, policy)})
        write_json(output/'summary.json', report)
    flags = ['-std=c++17', '-O2', '-fvisibility=hidden', '-fvisibility-inlines-hidden',
             '-ffunction-sections', '-fdata-sections']
    if sys.platform == 'darwin':
        sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
        flags += ['-isystem', str(sdk/'usr/include/c++/v1')]
    binary = output/'feature_probe'
    argv = [os.environ.get('CXX', 'c++'), *flags, '-I'+str(frozen/'source'),
            '-I'+str(get_include()), str(frozen/freeze['probe']), '-o', str(binary)]
    result = subprocess.run(argv, capture_output=True, text=True, timeout=120)
    report['build'] = {'argv': argv, 'returncode': result.returncode,
                       'stdout': result.stdout, 'stderr': result.stderr}
    write_json(output/'summary.json', report)
    if result.returncode:
        raise RuntimeError(result.stderr)
    report['build']['binary_sha256'] = sha256(binary)
    report['status'] = 'capturing'
    with audio_workspace() as scratch:
        for index, item in enumerate(data):
            tag = f'case{index:02d}'
            captures = []
            for name in ['base', 'pair']:
                captures.append(capture(binary, Path(scratch), output/'observations',
                                        tag+'-'+name, item[name], item['pitch_st'], item['formant_st']))
            (a, astems, _, ameta), (b, bstems, _, bmeta) = captures
            delta = b.astype(np.float64)-a.astype(np.float64)
            stem_delta = bstems.astype(np.float64)-astems.astype(np.float64)
            event = item['event_frame']
            first = np.flatnonzero(np.max(np.abs(delta[event:]), axis=1)>0)
            projections = {}
            for name, signal in [('output', delta[:, 0]), ('periodic', stem_delta[:, 0]),
                                 ('innovation', stem_delta[:, 2])]:
                projections[name] = [scan(signal, item, width, policy)
                                     for width in policy['observer']['windows_frames']]
            row = {'case': {k: v for k, v in item.items() if k not in ['base', 'pair']},
                   'input': freeze['fixtures'][index], 'captures': {'base': ameta, 'pair': bmeta},
                   'prefix_output_byteexact': bool(np.array_equal(a[:event], b[:event])),
                   'first_nonzero_output_after_event_frames': int(first[0]) if len(first) else None,
                   'raw_difference': timing(delta, event), 'projections': projections,
                   'output_peak': float(np.max(np.abs(b))),
                   'delta_f64_sha256': hashlib.sha256(np.asarray(delta, dtype='<f8').tobytes()).hexdigest(),
                   'runtime_counters_zero': all(meta['maximum_observations'][key] == 0
                       for meta in [ameta, bmeta] for key in ['modelFailures', 'futureReadAttempts', 'staleReadAttempts', 'filterFailures'])}
            report['cases'].append(row)
            write_json(output/'summary.json', report)
    report['status'] = 'complete-diagnostic-only'
    report['source_unchanged'] = all(sha256(frozen/'source'/name) == value
                                      for name, value in freeze['source_sha256'].items())
    report['audio_retained'] = False
    report['production_qualified'] = False
    write_json(output/'summary.json', report)
    print(output/'summary.json')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest='command', required=True)
    prep = commands.add_parser('prepare')
    prep.add_argument('--candidate-freeze', type=Path, required=True)
    prep.add_argument('--output', type=Path, required=True)
    prep.add_argument('--policy', type=Path, help='Explicit version-2 policy; omitted retains the original051 declaration')
    go = commands.add_parser('run')
    go.add_argument('--freeze', type=Path, required=True)
    go.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.command == 'prepare':
        prepare(args.candidate_freeze.resolve(), args.output.resolve(),
                args.policy.resolve() if args.policy else None)
    else:
        run(args.freeze.resolve(), args.output.resolve())


if __name__ == '__main__':
    main()
