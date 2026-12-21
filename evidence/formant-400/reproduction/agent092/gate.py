"""F400 agent092 plugin-owned transition/state recipes; no shared infrastructure copy."""
import sys
sys.dont_write_bytecode = True
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import traceback

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import db, rms
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace

ROOT = Path('/private/tmp/voxshift-formant-400')
TASKDIR = Path('/private/tmp/voxshift-f400-agent092')
RATE, BLOCK = 48000, 128
FORMANTS = [-12, -3, 0, 3, 12]
SEQUENCE = [0, -12, 12, 0, -3, 3, 0, 12, -12, 0, 3, -3, 0]
SEGMENT = 16384
NAMES = ['Output', 'Pitch', 'Formant', 'Link', 'Mode', 'Drive', 'Mix', 'Bypass']
DEFAULTS = dict(Output=0, Pitch=0, Formant=0, Link=0, Mode=0, Drive=0, Mix=100, Bypass=0)


def digest(audio):
    return hashlib.sha256(np.asarray(audio, dtype='<f4').tobytes()).hexdigest()


def stats(audio):
    a = np.asarray(audio)
    finite = bool(np.isfinite(a).all())
    result = {'frames': len(a), 'finite': finite, 'sha256': digest(a)}
    if finite:
        nonzero = np.flatnonzero(np.any(a != 0, axis=1))
        result.update(peak=float(np.max(np.abs(a))), rms=float(rms(a, dtype=np.float64)),
                      rms_dbfs=float(db(rms(a, dtype=np.float64))),
                      first_nonzero_frame=int(nonzero[0]) if len(nonzero) else None,
                      max_adjacent_step=float(np.max(np.abs(np.diff(a.astype(np.float64), axis=0)))) if len(a) > 1 else 0)
    return result


def output_stats(audio):
    return {**stats(audio), 'startup_2048': stats(audio[:2048]),
            'startup_4096': stats(audio[:4096]), 'last_4096': stats(audio[-4096:])}


def compare(a, b):
    residual = np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)
    return {'byte_equal': digest(a) == digest(b), 'array_equal': bool(np.array_equal(a, b)),
            'max_abs_difference': float(np.max(np.abs(residual))),
            'residual_rms': float(rms(residual, dtype=np.float64)),
            'residual_rms_dbfs': float(db(rms(residual, dtype=np.float64))),
            'offset_samples': 0, 'fitting': 'none'}


def harmonic(frames):
    t = time_axis(RATE, frames)
    return stereo(sum(tone(t, 181*k, .12/k) for k in range(1, 9)),
                  sum(tone(t, 233*k, .10/k) for k in range(1, 9))).astype(np.float32)


def fixtures():
    transitions = harmonic(len(SEQUENCE)*SEGMENT)
    burst = harmonic(24576)
    pieces, gaps, starts, pos = [burst], [], [0], len(burst)
    for gap in [6144, 49152, 196608]:
        gaps.append([pos, pos+gap])
        pieces.extend([np.zeros((gap, 2), dtype=np.float32), burst])
        starts.append(pos+gap)
        pos += gap+len(burst)
    gaps.append([pos, pos+49152])
    pieces.append(np.zeros((49152, 2), dtype=np.float32))
    history = np.concatenate(pieces)
    probe = np.concatenate([harmonic(49152), np.zeros((49152, 2), dtype=np.float32)])
    return transitions, history, probe, gaps, starts


def boundary(audio, frame):
    a = np.asarray(audio, dtype=np.float64)
    return {'frame': frame,
            'exact_boundary_step': float(np.max(np.abs(a[frame]-a[frame-1]))),
            'max_adjacent_step_256_frames': float(np.max(np.abs(np.diff(a[frame-128:frame+128], axis=0))))}


def load_abi():
    sys.path.insert(0, str(ROOT/'comparison'))
    spec = importlib.util.spec_from_file_location('voxshift_concept_abi_092', ROOT/'mpc-skin/tests/test_concept_ui.py')
    abi = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(abi)
    return abi


def worker(config_path, metadata_path):
    cfg = json.loads(Path(config_path).read_text())
    metadata = {'configuration': cfg, 'worker_pid': os.getpid(), 'status': 'started'}
    write_json(metadata_path, metadata)
    try:
        abi = load_abi()
        raw = sys.stdin.buffer.read()
        if len(raw) % 8:
            raise ValueError('Truncated stereo float32 input')
        source = np.frombuffer(raw, dtype='<f4').reshape(-1, 2)
        if not len(source) or not np.isfinite(source).all():
            raise ValueError('Expected finite nonempty stereo float32 input')
        metadata['input_sha256'] = digest(source)
        metadata['control_readbacks'] = []

        def controls(effect, values):
            rows = {}
            for name, value in values.items():
                i = NAMES.index(name)
                lo, hi = abi.RANGES[i]
                normalized = (value-lo)/(hi-lo)
                effect.contents.setParameter(effect, i, normalized)
                actual = float(effect.contents.getParameter(effect, i))
                rows[name] = {'requested': value, 'normalized_requested': normalized,
                              'normalized_readback': actual, 'physical_readback': lo+actual*(hi-lo),
                              'within_tolerance': bool(abs(actual-normalized) <= 1e-6)}
            metadata['control_readbacks'].append(rows)

        def snapshot(effect, dispatch):
            return {'program': int(dispatch(3)), 'normalized': [float(effect.contents.getParameter(effect, i)) for i in range(effect.contents.numParams)]}

        with abi.loaded(Path(cfg['binary']), RATE, BLOCK) as (effect, dispatch, _, __):
            e = effect.contents
            if e.magic != 0x56737450 or e.uniqueID != 0x467A6852 or (e.numInputs, e.numOutputs) != (2, 2) or e.numParams != 11:
                raise ValueError('Unexpected VoxShift ABI')
            metadata['reported_latency_samples'] = int(e.initialDelay)
            metadata['abi'] = {'magic': e.magic, 'uniqueID': e.uniqueID, 'params': e.numParams,
                               'inputs': e.numInputs, 'outputs': e.numOutputs}
            controls(effect, {**DEFAULTS, 'Formant': cfg.get('formant', 0)})
            dispatch(12, value=0)
            dispatch(12, value=1)
            mode = cfg['mode']
            if mode == 'transitions':
                output = np.empty_like(source)
                for i, formant in enumerate(SEQUENCE):
                    controls(effect, {'Formant': formant})
                    start, end = i*SEGMENT, (i+1)*SEGMENT
                    output[start:end] = abi.process(effect, source[start:end], BLOCK)
            elif mode == 'history' or mode == 'fresh':
                output = abi.process(effect, source, BLOCK)
            elif mode == 'mains_reset':
                prefix = abi.process(effect, harmonic(49152), BLOCK)
                metadata['prefix'] = output_stats(prefix)
                metadata['before_reset'] = snapshot(effect, dispatch)
                dispatch(12, value=0)
                dispatch(12, value=1)
                metadata['after_reset'] = snapshot(effect, dispatch)
                output = abi.process(effect, source, BLOCK)
            elif mode in ['state_aged', 'state_continuation']:
                dispatch(2, value=3)
                controls(effect, {**DEFAULTS, 'Formant': -3})
                dispatch(12, value=0)
                dispatch(12, value=1)
                prefix = abi.process(effect, harmonic(49152), BLOCK)
                metadata['prefix'] = output_stats(prefix)
                saved = abi.chunk(dispatch)
                metadata['saved_snapshot'] = snapshot(effect, dispatch)
                metadata['chunk_hex'] = saved.hex()
                metadata['chunk_sha256'] = hashlib.sha256(saved).hexdigest()
                if mode == 'state_aged':
                    dispatch(2, value=5)
                    controls(effect, {**DEFAULTS, 'Formant': 12})
                    dirty = abi.process(effect, harmonic(49152), BLOCK)
                    metadata['dirty_history'] = output_stats(dirty)
                    metadata['restore_return'] = int(abi.restore(dispatch, saved))
                    metadata['immediate_restored_snapshot'] = snapshot(effect, dispatch)
                    metadata['immediate_chunk_equal'] = abi.chunk(dispatch) == saved
                output = abi.process(effect, source, BLOCK)
                metadata['after_process_snapshot'] = snapshot(effect, dispatch)
            elif mode == 'state_fresh_chunk':
                saved = bytes.fromhex(cfg['chunk_hex'])
                metadata['restore_return'] = int(abi.restore(dispatch, saved))
                metadata['immediate_restored_snapshot'] = snapshot(effect, dispatch)
                metadata['immediate_chunk_equal'] = abi.chunk(dispatch) == saved
                output = abi.process(effect, source, BLOCK)
                metadata['after_process_snapshot'] = snapshot(effect, dispatch)
            elif mode == 'state_fresh_controls':
                dispatch(2, value=3)
                controls(effect, {**DEFAULTS, 'Formant': -3})
                dispatch(12, value=0)
                dispatch(12, value=1)
                output = abi.process(effect, source, BLOCK)
                metadata['after_process_snapshot'] = snapshot(effect, dispatch)
            else:
                raise ValueError('Unknown plugin recipe: '+mode)
        metadata['output'] = output_stats(output)
        metadata['status'] = 'complete'
        write_json(metadata_path, metadata)
        sys.stdout.buffer.write(output.astype('<f4').tobytes())
    except BaseException:
        metadata['status'] = 'failed'
        metadata['traceback'] = traceback.format_exc()
        write_json(metadata_path, metadata)
        raise


def run(manifest_path, output_dir):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=False)
    entries = json.loads(Path(manifest_path).read_text())['processors']
    tracked = {str(p): sha256(p) for p in [Path(__file__), TASKDIR/'PLAN.md', Path(manifest_path),
               ROOT/'comparison/candidate_host.py', ROOT/'mpc-skin/tests/test_concept_ui.py',
               ROOT/'framework/mpc_plugin.h', ROOT/'plugins/VoxShift/src/VoxShift.cpp']}
    for entry in entries:
        if sha256(entry['binary']) != entry['binary_sha256']:
            raise ValueError('Binary identity mismatch: '+entry['id'])
        tracked[entry['binary']] = entry['binary_sha256']
        for path, expected in entry.get('source_sha256', {}).items():
            if sha256(path) != expected:
                raise ValueError('Source identity mismatch: '+path)
            tracked[path] = expected
    transitions, history, probe, gaps, starts = fixtures()
    report = {'objective': 'Predeclared native functional transitions/reset/history gate; levels and jumps descriptive; no audibility verdict',
              'plan_sha256': sha256(TASKDIR/'PLAN.md'), 'manifest_sha256': sha256(manifest_path),
              'dsp_lab': toolchain(), 'python': sys.version, 'rate': RATE, 'block': BLOCK,
              'audio_policy': 'memory only; DSP Lab float32 subprocess transport; no fitting/normalization/compensation/warmup discard',
              'reset_policy': 'existing own ABI helper double open/program0/mains-on; explicit controls then mains off/on; state restore resets on next process',
              'controls': DEFAULTS, 'formants': FORMANTS, 'sequence': SEQUENCE, 'segment_frames': SEGMENT,
              'fixtures': {key: {'frames': len(value), 'sha256': digest(value), 'input': stats(value)} for key, value in [('transitions', transitions), ('history', history), ('probe', probe)]},
              'history_gaps': gaps, 'history_burst_starts': starts,
              'tracked_before': tracked, 'processors': {}, 'failures': []}
    write_json(out/'report.json', report)

    def acquire(entry, case_id, mode, source, **extras):
        case = out/entry['id']/case_id
        case.mkdir(parents=True, exist_ok=False)
        cfg = {'binary': entry['binary'], 'mode': mode, **extras}
        write_json(case/'config.json', cfg)
        try:
            audio = render_float32([sys.executable, '-B', __file__, '--worker', str(case/'config.json'), str(case/'worker.json')], source)
            metadata = json.loads((case/'worker.json').read_text())
            if metadata['input_sha256'] != digest(source) or metadata['output']['sha256'] != digest(audio):
                raise ValueError('Transport identity mismatch')
            report['processors'][entry['id']]['acquisitions'][case_id] = metadata
            write_json(out/'report.json', report)
            return audio, metadata
        except Exception:
            failure = {'processor': entry['id'], 'case': case_id, 'traceback': traceback.format_exc()}
            write_json(case/'failure.json', failure)
            report['failures'].append(failure)
            write_json(out/'report.json', report)
            return None, None

    with audio_workspace():
        for entry in entries:
            row = {'identity': entry, 'acquisitions': {}, 'transitions': {}, 'history': {}, 'mains_reset': {}, 'state': {}}
            report['processors'][entry['id']] = row
            a, _ = acquire(entry, 'transitions-main', 'transitions', transitions)
            b, _ = acquire(entry, 'transitions-replay', 'transitions', transitions)
            if a is not None:
                row['transitions']['boundaries'] = [{**boundary(a, i*SEGMENT), 'from': SEQUENCE[i-1], 'to': SEQUENCE[i]} for i in range(1, len(SEQUENCE))]
                row['transitions']['segments'] = [output_stats(a[i*SEGMENT:(i+1)*SEGMENT]) for i in range(len(SEQUENCE))]
            if a is not None and b is not None:
                row['transitions']['replay'] = compare(a, b)
            for formant in FORMANTS:
                tag = 'formant'+str(formant)
                hy, _ = acquire(entry, tag+'-history-main', 'history', history, formant=formant)
                hr, _ = acquire(entry, tag+'-history-replay', 'history', history, formant=formant)
                hrow = {}
                if hy is not None:
                    hrow['gaps'] = [{'start': start, 'end': end, 'all': stats(hy[start:end]), 'first4096': stats(hy[start:start+4096]), 'last4096': stats(hy[end-4096:end])} for start, end in gaps]
                    hrow['reacquisition'] = [{**boundary(hy, start), 'first4096': stats(hy[start:start+4096]), 'active_burst': stats(hy[start:start+24576])} for start in starts[1:]]
                if hy is not None and hr is not None:
                    hrow['replay'] = compare(hy, hr)
                row['history'][str(formant)] = hrow
                fresh, _ = acquire(entry, tag+'-reset-fresh', 'fresh', probe, formant=formant)
                reset, _ = acquire(entry, tag+'-reset-aged', 'mains_reset', probe, formant=formant)
                again, _ = acquire(entry, tag+'-reset-replay', 'mains_reset', probe, formant=formant)
                rrow = {}
                if fresh is not None and reset is not None:
                    rrow['aged_reset_vs_fresh'] = compare(reset, fresh)
                if again is not None and reset is not None:
                    rrow['aged_reset_replay'] = compare(reset, again)
                row['mains_reset'][str(formant)] = rrow
            aged, am = acquire(entry, 'state-aged-main', 'state_aged', probe)
            replay, rm = acquire(entry, 'state-aged-replay', 'state_aged', probe)
            continuation, cm = acquire(entry, 'state-continuation', 'state_continuation', probe)
            control, fm = acquire(entry, 'state-fresh-controls', 'state_fresh_controls', probe)
            state = row['state']
            if am is not None:
                clone, clone_meta = acquire(entry, 'state-fresh-chunk', 'state_fresh_chunk', probe, chunk_hex=am['chunk_hex'])
                state['aged_snapshot_restored_exact'] = am['saved_snapshot'] == am['immediate_restored_snapshot']
                state['aged_chunk_restored_exact'] = am['immediate_chunk_equal']
                state['aged_restore_return_success'] = am['restore_return'] == 1
                if clone_meta is not None:
                    state['fresh_snapshot_restored_exact'] = clone_meta['immediate_restored_snapshot'] == am['saved_snapshot']
                    state['fresh_chunk_restored_exact'] = clone_meta['immediate_chunk_equal']
                    state['fresh_restore_return_success'] = clone_meta['restore_return'] == 1
                if clone is not None:
                    state['aged_restore_vs_fresh_chunk'] = compare(aged, clone)
                if replay is not None:
                    state['aged_restore_replay'] = compare(aged, replay)
                    state['saved_chunks_replay_equal'] = am['chunk_hex'] == rm['chunk_hex']
                if control is not None:
                    state['aged_restore_vs_fresh_controls'] = compare(aged, control)
                if continuation is not None:
                    state['restore_vs_continuation_descriptive'] = compare(aged, continuation)
            write_json(out/'report.json', report)
            print(entry['id']+' acquired; failures='+str(len(report['failures'])), flush=True)
    report['tracked_after'] = {p: sha256(p) for p in tracked}
    report['tracked_unchanged'] = all(report['tracked_after'][p] == h for p, h in tracked.items())
    for row in report['processors'].values():
        readbacks = [control['within_tolerance'] for a in row['acquisitions'].values() for group in a['control_readbacks'] for control in group.values()]
        expected_equal = [row['transitions'].get('replay', {}).get('byte_equal', False)]
        expected_equal += [row['history'][str(f)].get('replay', {}).get('byte_equal', False) for f in FORMANTS]
        expected_equal += [row['mains_reset'][str(f)].get(key, {}).get('byte_equal', False) for f in FORMANTS for key in ['aged_reset_vs_fresh', 'aged_reset_replay']]
        state = row['state']
        expected_equal += [state.get(key, False) for key in ['aged_snapshot_restored_exact', 'aged_chunk_restored_exact', 'aged_restore_return_success', 'fresh_snapshot_restored_exact', 'fresh_chunk_restored_exact', 'fresh_restore_return_success', 'saved_chunks_replay_equal']]
        expected_equal += [state.get(key, {}).get('byte_equal', False) for key in ['aged_restore_vs_fresh_chunk', 'aged_restore_replay', 'aged_restore_vs_fresh_controls']]
        row['expectations'] = {'all_acquisitions_finite': all(a['output']['finite'] and all(a.get(key, {'finite': True})['finite'] for key in ['prefix', 'dirty_history']) for a in row['acquisitions'].values()),
                               'readbacks_within_1e_minus6': bool(readbacks) and all(readbacks),
                               'predeclared_replay_reset_state_equalities': all(expected_equal),
                               'expected_acquisitions': 32, 'actual_acquisitions': len(row['acquisitions'])}
        row['expectations']['complete'] = len(row['acquisitions']) == 32
    report['gate_pass'] = not report['failures'] and report['tracked_unchanged'] and all(all(v for k, v in row['expectations'].items() if k not in ['expected_acquisitions', 'actual_acquisitions']) for row in report['processors'].values())
    write_json(out/'report.json', report)
    print('gate_pass='+str(report['gate_pass']), flush=True)
    return 0 if report['gate_pass'] else 1


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--worker':
        worker(sys.argv[2], sys.argv[3])
    else:
        parser = argparse.ArgumentParser()
        parser.add_argument('--manifest', required=True)
        parser.add_argument('--output', required=True)
        args = parser.parse_args()
        raise SystemExit(run(args.manifest, args.output))
