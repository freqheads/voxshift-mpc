#!/usr/bin/env python3
"""F400 agent094: plugin-owned seeded levels/onsets/tails functional recipes.

Shared signal/metric/transport/provenance mechanisms come from DSP Lab; native
VoxShift lifecycle and control semantics come unchanged from candidate_host.py.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode = True
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import db, rms
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import linear_fade, normal_noise, stereo, time_axis, tone

ROOT = Path('/private/tmp/voxshift-formant-400')
TASK = Path('/private/tmp/voxshift-f400-agent094')
HOST = ROOT / 'comparison/candidate_host.py'
sys.path.insert(0, str(HOST.parent))
from candidate_host import DEFAULTS

RATE, BLOCK = 48000, 128
FORMANTS = [-12, -3, 0, 3, 12]
LEVELS_DB = [-90, -72, -54, -36, -18, -6, -1]
PRE, ACTIVE, TAIL = 12288, 36864, 98304
GAPS = [1024, 12288, 49152]
VOICE_FRAMES, NOISE_FRAMES = 24576, 8192
WEIGHTS = [.45, .22, .12, .08, .05, .03, .02, .015, .01, .005]
PHASE_SEED, NOISE_SEED = 400094, 400095
ENVELOPE_FRAMES = 480
FLOORS_DBFS = [-60, -90, -120]
COMPARATOR_BINARIES = {
    'original': Path('/private/tmp/voxshift-f300-comparators/original/project/build/native/voxshift.dylib'),
    'B088': Path('/private/tmp/voxshift-f300-comparators/B088/project/build/native/voxshift.dylib'),
}


def digest(audio):
    return hashlib.sha256(np.asarray(audio, dtype='<f4').tobytes()).hexdigest()


def stats(audio):
    x = np.asarray(audio)
    finite = bool(np.isfinite(x).all())
    result = {'frames': len(x), 'finite': finite, 'sha256': digest(x)}
    if finite and len(x):
        nz = np.flatnonzero(np.any(x != 0, axis=1))
        energy = rms(x, dtype=np.float64)
        result.update(peak=float(np.max(np.abs(x))), rms=energy,
                      rms_dbfs=float(db(energy)), db_floor_amplitude=1e-12,
                      sample_count_abs_gt_1=int(np.count_nonzero(np.abs(x) > 1)),
                      sample_count_abs_ge_pcm16_fullscale=int(np.count_nonzero(np.abs(x) >= 1-2**-15)),
                      first_nonzero_frame=int(nz[0]) if len(nz) else None,
                      last_nonzero_frame=int(nz[-1]) if len(nz) else None,
                      max_adjacent_step=float(np.max(np.abs(np.diff(x.astype(np.float64), axis=0)))) if len(x) > 1 else 0,
                      channels=[{'peak': float(np.max(np.abs(x[:, c]))),
                                 'rms': float(rms(x[:, c], dtype=np.float64)),
                                 'dc': float(np.mean(x[:, c], dtype=np.float64))} for c in range(2)])
    return result


def voice(frames):
    t = time_axis(RATE, frames)
    phases = normal_noise(1., len(WEIGHTS), seed=PHASE_SEED)
    x = sum(weight*tone(t + phase/(2*np.pi*173*k), 173*k)
            for k, (weight, phase) in enumerate(zip(WEIGHTS, phases), start=1))
    return x * linear_fade(t, frames/RATE, .005)


def sequence(burst, kind):
    pieces = [np.zeros((PRE, 2), dtype=np.float32)]
    regions, end = [], PRE
    for i in range(4):
        pieces.append(burst)
        regions.append({'name': f'{kind}-burst-{i}', 'start': end, 'end': end+len(burst)})
        end += len(burst)
        gap = GAPS[i] if i < 3 else TAIL
        pieces.append(np.zeros((gap, 2), dtype=np.float32))
        end += gap
    return np.concatenate(pieces), regions


def fixtures():
    sources, descriptions = {}, {}
    for level in LEVELS_DB:
        key = f'level-{level:+d}db'
        source = np.zeros((PRE+ACTIVE+TAIL, 2), dtype=np.float32)
        source[PRE:PRE+ACTIVE] = stereo(voice(ACTIVE) * 10**(level/20))
        sources[key] = source
        descriptions[key] = {'kind': 'voiced-level', 'declared_multiplier_db': level,
                             'regions': [{'name': 'voiced', 'start': PRE, 'end': PRE+ACTIVE}]}
    sources['voiced-gaps'], regions = sequence(stereo(voice(VOICE_FRAMES)*10**(-12/20)), 'voiced')
    descriptions['voiced-gaps'] = {'kind': 'voiced-gap-reacquisition', 'declared_multiplier_db': -12, 'regions': regions}
    noise_t = time_axis(RATE, NOISE_FRAMES)
    noise = normal_noise(10**(-18/20), NOISE_FRAMES, seed=NOISE_SEED)
    noise *= linear_fade(noise_t, NOISE_FRAMES/RATE, .005)
    sources['noise-burst-gaps'], regions = sequence(stereo(noise), 'noise')
    descriptions['noise-burst-gaps'] = {'kind': 'seeded-noise-burst-gap-reacquisition', 'declared_sigma_dbfs': -18, 'regions': regions}
    sources['silence'] = np.zeros((max(map(len, sources.values())), 2), dtype=np.float32)
    descriptions['silence'] = {'kind': 'fresh-silence-startup', 'regions': []}
    return sources, descriptions


def policy():
    return {
        'agent': '094', 'objective': 'Actual native level/onset/gap/reacquisition/tail functional checks; descriptive amplitude/envelope baselines',
        'rate': RATE, 'block': BLOCK, 'formants': FORMANTS,
        'controls': DEFAULTS, 'fresh_repetitions': 2,
        'levels_db': LEVELS_DB, 'leading_frames': PRE, 'level_active_frames': ACTIVE,
        'final_silent_tail_frames': TAIL, 'gap_frames': GAPS,
        'voice': {'fundamental_hz': 173, 'fixed_harmonic_weights': WEIGHTS,
                  'phase_draw': 'DSP Lab normal_noise(1,10,seed), used as radians', 'phase_seed': PHASE_SEED,
                  'fade_seconds': .005, 'level_meaning': 'fixed declared multiplier on the sum of fixed harmonics; no measured peak/RMS normalization'},
        'noise': {'seed': NOISE_SEED, 'sigma_dbfs': -18, 'draws': NOISE_FRAMES, 'repeated_burst_bytes': True, 'fade_seconds': .005},
        'hard_checks': ['Every planned native capture completes with finite stereo float32 output of unchanged frame count',
                        'All eight explicit control readbacks checked by unchanged candidate_host at normalized atol 1e-6',
                        'Every independent fresh-process repetition is byte-identical and sample-array-identical',
                        'Inputs, script, adapter, plan, binary and declared source identities are unchanged throughout execution'],
        'descriptive_only': {'clip_counts': 'abs(sample)>1 and abs(sample)>=1-2^-15; not an audibility/release threshold',
                             'envelope_window_frames': ENVELOPE_FRAMES,
                             'tail_reporting_floors_dbfs': FLOORS_DBFS,
                             'tail_floor_meaning': 'last 10ms RMS bin above each stated numeric floor after final nonzero-input region, right censoring retained; not a perceptual/release threshold',
                             'startup': 'absolute zero-input startup and matched stimulus startup remain separate, including original/B088',
                             'silence_baseline': 'same-clock windows show stimulus/silence raw peak and RMS, plus scalar differences only; no audio subtraction'},
        'timing': 'fresh process and instance per capture; existing candidate_host double-open/program0/controls-before-mains lifecycle; no discarded warmup; no latency compensation, fitting, normalization, trimming or per-case offsets',
        'audio': 'all input and output interleaved little-endian float32 bytes retained locally under a fresh output directory; no vendor or private F400 input accessed',
        'failure_policy': 'retain every attempted capture/failure; continue independent cases; no retries, replacements, exclusions or changed criteria',
        'scope': 'Synthetic functional evidence at 48kHz/block128 only; no reference-fidelity, listening, hardware or release verdict',
        'manifest_schema': {'processors': [{'id': 'original|B088|exact-finalist-id', 'role': 'original|B088|finalist', 'binary': '/absolute/file', 'binary_sha256': '64 hex', 'source_sha256': {'/optional/source/path': '64 hex'}}]},
    }


def envelope(audio):
    result = []
    for start in range(0, len(audio), ENVELOPE_FRAMES):
        chunk = audio[start:start+ENVELOPE_FRAMES]
        result.append({'start': start, 'end': start+len(chunk),
                       'peak': float(np.max(np.abs(chunk))),
                       'rms': float(rms(chunk, dtype=np.float64)),
                       'channel_rms': [float(rms(chunk[:, c], dtype=np.float64)) for c in range(2)]})
    return result


def observations(audio, description):
    result = {'all': stats(audio), 'startup_4096': stats(audio[:4096]),
              'startup_leading_silence': stats(audio[:PRE]), 'last_4096': stats(audio[-4096:]),
              'onsets': [], 'envelope_10ms': envelope(audio)}
    for region in description['regions']:
        start, end = region['start'], region['end']
        result['onsets'].append({**region, 'first_4096': stats(audio[start:start+4096]),
                                 'input_clock_active_window': stats(audio[start:end]),
                                 'first_4096_after_input_end': stats(audio[end:end+4096]),
                                 'boundary_step': float(np.max(np.abs(audio[start].astype(np.float64)-audio[start-1].astype(np.float64))))})
    if description['regions']:
        last_end = description['regions'][-1]['end']
        tail = audio[last_end:]
        bins = [rms(tail[i:i+ENVELOPE_FRAMES], dtype=np.float64) for i in range(0, len(tail), ENVELOPE_FRAMES)]
        floors = {}
        for floor in FLOORS_DBFS:
            above = [i for i, value in enumerate(bins) if value > 10**(floor/20)]
            floors[str(floor)] = {'last_bin_end_after_input_end_frames': min((above[-1]+1)*ENVELOPE_FRAMES, len(tail)) if above else None,
                                 'right_censored': bool(above and above[-1] == len(bins)-1),
                                 'above_bin_count': len(above)}
        result['tail'] = {'input_end_frame': last_end, 'absolute': stats(tail),
                          'first_4096': stats(tail[:4096]), 'last_4096': stats(tail[-4096:]),
                          'last_bin_above_numeric_floor': floors}
    return result


def prepare():
    if (TASK/'PREDECLARATION.json').exists():
        raise ValueError('Predeclaration already exists; preserve the original')
    sources, desc = fixtures()
    again, _ = fixtures()
    declarations = {key: {**desc[key], 'input': stats(value),
                          'recipe_repeat_byte_equal': digest(value) == digest(again[key])} for key, value in sources.items()}
    report = {'created_utc': datetime.now(timezone.utc).isoformat(), 'policy': policy(),
              'script_sha256': sha256(__file__), 'adapter_sha256': sha256(HOST),
              'dsp_lab': toolchain(), 'fixtures': declarations,
              'input_self_check': all(row['recipe_repeat_byte_equal'] and row['input']['finite'] for row in declarations.values()),
              'planned_captures_per_processor': len(sources)*len(FORMANTS)*2}
    write_json(TASK/'PREDECLARATION.json', report)
    return report


def run(manifest_path, output, preflight):
    declaration = json.loads((TASK/'PREDECLARATION.json').read_text())
    if declaration['script_sha256'] != sha256(__file__) or declaration['adapter_sha256'] != sha256(HOST):
        raise ValueError('Prepared script/adapter identity changed')
    entries = json.loads(Path(manifest_path).read_text())['processors']
    if not entries or len({row['id'] for row in entries}) != len(entries):
        raise ValueError('Expected nonempty unique processor IDs')
    if preflight:
        if {row['id'] for row in entries} != set(COMPARATOR_BINARIES):
            raise ValueError('Preflight permits exactly original/B088 comparators')
        if any(Path(row['binary']).resolve() != COMPARATOR_BINARIES[row['id']].resolve() for row in entries):
            raise ValueError('Preflight path is not a known-source comparator')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    sources, desc = fixtures()
    if any(digest(value) != declaration['fixtures'][key]['input']['sha256'] for key, value in sources.items()):
        raise ValueError('Prepared fixture bytes changed')
    tracked = {str(p): sha256(p) for p in [Path(__file__), TASK/'PLAN.md', TASK/'PREDECLARATION.json', Path(manifest_path), HOST]}
    for row in entries:
        if sha256(row['binary']) != row['binary_sha256']:
            raise ValueError('Binary hash mismatch: '+row['id'])
        tracked[row['binary']] = row['binary_sha256']
        for path, expected in row.get('source_sha256', {}).items():
            if sha256(path) != expected:
                raise ValueError('Source hash mismatch: '+path)
            tracked[path] = expected
    inputs = output/'inputs'
    inputs.mkdir()
    for key, source in sources.items():
        (inputs/(key+'.f32')).write_bytes(source.astype('<f4').tobytes())
    report = {'status': 'running', 'preflight': preflight, 'policy': policy(), 'declaration': declaration,
              'manifest_sha256': sha256(manifest_path), 'tracked_before': tracked, 'processors': {}, 'failures': []}
    write_json(output/'summary.json', report)
    for entry in entries:
        row = {'identity': entry, 'cases': {}, 'checks': {}}
        report['processors'][entry['id']] = row
        for formant in FORMANTS:
            outputs = {}
            for key in ['silence'] + [k for k in sources if k != 'silence']:
                source = sources[key]
                case_id = f'f{formant:+d}/{key}'
                case = {'captures': [], 'replay': None}
                row['cases'][case_id] = case
                primary = None
                for repeat in range(2):
                    directory = output/'captures'/entry['id']/f'f{formant:+d}'/key/f'repeat-{repeat}'
                    directory.mkdir(parents=True, exist_ok=False)
                    config = {'plugin': entry['binary'], 'rate': RATE, 'block': BLOCK,
                              'controls': {**DEFAULTS, 'Formant': formant}}
                    write_json(directory/'config.json', config)
                    try:
                        audio = render_float32([sys.executable, '-B', HOST, directory/'config.json', directory/'manifest.json'], source)
                        (directory/'output.f32').write_bytes(audio.astype('<f4').tobytes())
                        manifest = json.loads((directory/'manifest.json').read_text())
                        observation = observations(audio, desc[key])
                        capture = {'complete': True, 'repeat': repeat, 'manifest': str(directory/'manifest.json'),
                                   'audio': str(directory/'output.f32'), 'observations': observation,
                                   'reported_latency_samples': manifest['reported_latency_samples']}
                        write_json(directory/'observations.json', capture)
                        case['captures'].append(capture)
                        if repeat == 0:
                            primary = audio
                            outputs[key] = audio
                        elif primary is not None:
                            case['replay'] = {'byte_equal': digest(primary) == digest(audio),
                                              'sample_array_equal': bool(np.array_equal(primary, audio))}
                    except Exception:
                        failure = {'processor': entry['id'], 'case': case_id, 'repeat': repeat, 'traceback': traceback.format_exc()}
                        write_json(directory/'failure.json', failure)
                        case['captures'].append({'complete': False, 'repeat': repeat, 'failure': failure})
                        report['failures'].append(failure)
                if key != 'silence' and key in outputs and 'silence' in outputs:
                    comparisons = []
                    windows = [('startup_4096', 0, 4096), ('leading_silence', 0, PRE)]
                    windows += [(r['name'], r['start'], r['end']) for r in desc[key]['regions']]
                    windows += [('post_last_input', desc[key]['regions'][-1]['end'], len(source))]
                    for name, start, end in windows:
                        stimulus, silence = stats(outputs[key][start:end]), stats(outputs['silence'][start:end])
                        comparisons.append({'name': name, 'start': start, 'end': end,
                                            'stimulus_raw': stimulus, 'silence_raw': silence,
                                            'stimulus_minus_silence_scalar_peak': stimulus['peak']-silence['peak'],
                                            'stimulus_minus_silence_scalar_rms': stimulus['rms']-silence['rms'],
                                            'audio_subtraction': False})
                    case['silence_baseline_same_clock_windows'] = comparisons
                write_json(output/'summary.json', report)
            print(f"{entry['id']} formant {formant:+d} completed; failures={len(report['failures'])}", flush=True)
        cases = list(row['cases'].values())
        row['checks'] = {
            'complete_case_count': len(cases) == len(sources)*len(FORMANTS),
            'all_planned_captures_finite_and_complete': all(len(c['captures']) == 2 and all(a['complete'] and a['observations']['all']['finite'] for a in c['captures']) for c in cases),
            'all_fresh_repetitions_byte_and_array_equal': all(c['replay'] is not None and all(c['replay'].values()) for c in cases),
        }
        write_json(output/'summary.json', report)
    report['tracked_after'] = {path: sha256(path) for path in tracked}
    report['tracked_unchanged'] = report['tracked_after'] == tracked
    report['gate_pass'] = report['tracked_unchanged'] and not report['failures'] and all(all(row['checks'].values()) for row in report['processors'].values())
    report['status'] = 'passed' if report['gate_pass'] else 'failed'
    write_json(output/'summary.json', report)
    print(json.dumps({'summary': str(output/'summary.json'), 'gate_pass': report['gate_pass'], 'failures': len(report['failures'])}), flush=True)
    return 0 if report['gate_pass'] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare', action='store_true')
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--preflight', action='store_true')
    args = parser.parse_args()
    if args.prepare:
        result = prepare()
        print(json.dumps({'input_self_check': result['input_self_check'], 'planned_captures_per_processor': result['planned_captures_per_processor'], 'declaration': str(TASK/'PREDECLARATION.json')}))
        return 0 if result['input_self_check'] else 1
    if not args.manifest or not args.output:
        parser.error('--manifest and --output required')
    return run(args.manifest, args.output, args.preflight)


if __name__ == '__main__':
    raise SystemExit(main())
