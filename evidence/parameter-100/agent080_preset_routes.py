"""P100: seven native factory selectors versus seven manual control vectors.

Existing concept-test helpers own host ABI/lifecycle/process/chunk; DSP Lab owns
audio reads, provenance and JSON. Only VoxShift recipes and assertions live here.
"""
from datetime import datetime, timezone
import base64
import ctypes as C
import json
from pathlib import Path
import shutil
import sys
import traceback

import numpy as np
from scipy.io import wavfile
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import toolchain, write_json

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'comparison'), str(ROOT / 'mpc-skin/tests'), str(ROOT / 'scripts')]
import parameter100 as core
import parameter100_features as features
import test_concept_ui as native
from candidate_host import PARAMETERS, control_actions
from presets import parse_chunk

EVIDENCE = ROOT / 'evidence/parameter-100'
PLAN = EVIDENCE / 'agent080-prospective-plan.json'
PUBLIC = EVIDENCE / 'agent080-native-presets.json'
RUN = Path('/private/tmp/voxshift-p100-runs/agent080-presets-001')
RATE, BLOCK, PRE, BODY, TAIL = 48000, 128, 12000, 96000, 48000
FRAMES = PRE + BODY + TAIL
NAMES = ['Neutral', 'Deep House', 'High Double', 'Dark Formant', 'Hard Tune', 'Robot C5', 'Linked Tape']
IDS = ['output', 'pitch', 'formant', 'link', 'mode', 'drive', 'mix', 'bypass', 'meter_left', 'meter_right', 'preset']
MODE = 'agent080-native-presets'


def now():
    return datetime.now(timezone.utc).isoformat()


def expected_normalized(values):
    return [float(np.float32((v - low) / (high - low)))
            for v, (_, low, high) in zip(values, PARAMETERS)]


def prepare():
    if PLAN.exists() or RUN.exists():
        raise FileExistsError('Never replace an existing plan or capture directory')
    policy = core.read(EVIDENCE / 'protocol-v2.json')
    build_path = EVIDENCE / 'agent011-tracker-build.json'
    build = core.read(build_path)
    records = core._build_records(build)
    runtime_path = EVIDENCE / 'runtime-attestation.json'
    runtime = core.read(runtime_path)
    if runtime['python'] != sys.executable or runtime['dsp_lab'] != toolchain() or toolchain()['source_commit'] != core.PIN:
        raise ValueError('Use the bound published noneditable runtime')
    guards = {'native_binary': build['binary'], 'source_records': [],
              'capture_storage_root': str(RUN.parent), 'policy': {'retention': policy['retention']}}
    planned_bytes = 15 * FRAMES * 8 + 2 * 1024 ** 2
    core._guard(guards, RUN.parent, planned_bytes)
    source, preparation = features.fixture('H125', policy)
    if source.shape != (FRAMES, 2):
        raise ValueError('Unexpected frozen H125 frame count')
    RUN.mkdir()
    input_path = RUN / 'H125-input.wav'
    wavfile.write(input_path, RATE, source)
    if not np.array_equal(read_float32_stereo(input_path, RATE), source):
        raise ValueError('Prepared input readback differs')
    cases = []
    for index, (name, values) in enumerate(zip(NAMES, native.PROGRAMS)):
        controls = {parameter[0]: value for parameter, value in zip(PARAMETERS, values)}
        actions = control_actions(controls, policy['static_setting_order'])
        for route in ('preset', 'manual'):
            cases.append({'id': f'P{index:02d}-{route}', 'preset_index': index, 'preset_name': name,
                          'route': route, 'controls': controls, 'physical_eight': values,
                          'normalized_eight': expected_normalized(values),
                          'expected_program': index if route == 'preset' else 0,
                          'expected_selector': float(np.float32(index / 6)) if route == 'preset' else 0.,
                          'manual_setter_actions': actions if route == 'manual' else None})
    methods = [Path(__file__), Path(native.__file__), Path(core.__file__), Path(features.__file__),
               ROOT / 'comparison/candidate_host.py', ROOT / 'scripts/presets.py']
    plan = {
        'schema': 'voxshift-p100-native-preset-plan-v1', 'created_utc': now(),
        'objective': 'Functional native preset-to-audio binding: seven parameter-10 factory selections versus seven equivalent manual eight-control vectors, including raw audio, selector/program, full parameter/chunk state and headroom. Own-build exact route equality is the functional criterion; no Little AlterBoy bit identity, listening or MPC hardware claim.',
        'execution_authorization': 'No plugin loading until root authorizes this exact plan SHA256.',
        'build': core.record(build_path), 'build_records': records, 'native_binary': build['binary'],
        'runtime': core.record(runtime_path), 'runtime_python': sys.executable, 'runtime_dsp_lab': toolchain(),
        'protocol': core.record(EVIDENCE / 'protocol-v2.json'),
        'source_records': [core.record(p) for p in methods],
        'policy': {'retention': policy['retention']}, 'capture_storage_root': str(RUN.parent),
        'retained_directory': str(RUN), 'planned_retained_audio_outputs': 14,
        'planned_input_plus_outputs_and_metadata_bytes_upper': planned_bytes,
        'storage_before': {'free_bytes': shutil.disk_usage(RUN.parent).free,
                           'existing_shared_persistent_bytes': sum(p.stat().st_size for p in RUN.parent.rglob('*') if p.is_file())},
        'sample_rate': RATE, 'maximum_block_frames': BLOCK, 'frames': FRAMES,
        'segments': {'preroll_frames': PRE, 'body_frames': BODY, 'tail_frames': TAIL},
        'input': core.record(input_path), 'input_preparation': preparation, 'profile': policy['profiles']['H125'],
        'native_parameter_ids': IDS, 'original_program_indices_and_names': dict(enumerate(NAMES)),
        'robot_compatibility': 'Original index5 and name Robot C5 retained. C011 synthesis target is MIDI60 at A440; no rename or state-ID change.',
        'lifecycle': [
            'Fresh existing native.loaded(path=C011,rate=48000,block=128) per case: double-open, baseline program0, resume.',
            'Before any processing: suspend via dispatch(12,value=0). Preset route sets parameter10=index/6. Manual route explicitly selects baseline program0, then all eight controls normalized in frozen static setter order.',
            'Identical final lifecycle on both routes: dispatch(10,opt=48000), dispatch(11,value=128), dispatch(12,value=1). This invokes prepare/reset with final controls, resetting tracker, phase, delays, meters and smoothing. The first process call also consumes pending program reset in both routes.',
            'Capture pre-audio full state, then pass all156000 input frames once through existing native.process in128-frame blocks (last96). No warmup, discard, delay/gain/polarity fit or normalization; all startup/preroll/tail retained.',
            'Capture final full state and raw float32 output. Close through existing loaded context. Never apply a state restore or select a target program to homogenize manual selector identity.'
        ],
        'acceptance': {
            'metadata': 'VST2 UID FzhR, stereo2in/2out,11parameters and7programs; original program name/readback and exact original11 stateIDs.',
            'state': 'Pre and post all eight normalized values exactly equal the declared float32 normalized vector. Preset route selector/program retain index; manual route selector/program retain0. Chunk plain values must reproduce expected normalised-to-plain float32 conversion exactly. All8 sonic entries and meter entries agree exactly within each pair. Full chunks/decoded states retained; only preset value and two-byte extra program identity may differ forindices1..6.',
            'audio': 'For each pair, exact array equality and zero unfitted maximum absolute difference across all156000frames, including both channels/startup/tail. Independent WAV rereads must exactly reproduce captured float32 arrays. No reference fidelity threshold.',
            'headroom': 'Every output finite, nonzero and absolute peak<1. Report peak linear/dBFS, positive headroom dB and count of absolute samples>=1; no output adjustment.'
        },
        'cases': cases, 'failure_policy': 'One attempt per14 prospectively declared cases. Retain all outputs/configs/chunks/details and failed attempts. No overwrite, hidden retry, threshold/input change or deletion. Continue declared cases after per-case Python errors; preserve accessible blockwise output.',
        'plugin_host_loads': 0, 'audio_renders': 0,
    }
    write_json(PLAN, plan)
    print(json.dumps({'plan': core.record(PLAN), 'driver': core.record(Path(__file__)),
                      'inputs': 1, 'planned_outputs': 14, 'plugin_host_loads': 0,
                      'planned_bytes_upper': planned_bytes}, indent=2))


def text(dispatch, op, index=0):
    buffer = C.create_string_buffer(128)
    dispatch(op, index=index, ptr=C.cast(buffer, C.c_void_p))
    return buffer.value.decode()


def snapshot(effect, dispatch):
    e = effect.contents
    data = native.chunk(dispatch)
    plain, extra = parse_chunk(data)
    return {'normalized': [float(e.getParameter(effect, i)) for i in range(e.numParams)],
            'program': int(dispatch(3)), 'program_name': text(dispatch, 5),
            'plain_state': plain, 'extra_state_hex': extra.hex(),
            'state_base64': base64.b64encode(data).decode(), 'state_bytes': len(data),
            'state_ids': list(plain), 'reported_latency_samples': int(e.initialDelay),
            'num_programs': int(e.numPrograms), 'num_parameters': int(e.numParams),
            'unique_id': int(e.uniqueID), 'channels': [int(e.numInputs), int(e.numOutputs)]}


def state_checks(state, row):
    values = row['normalized_eight']
    expected_plain = [float(np.float32(np.float32(n) * np.float32(high - low) + np.float32(low)))
                      for n, (_, low, high) in zip(values, PARAMETERS)]
    return {
        'eight_normalized_exact': state['normalized'][:8] == values,
        'eight_plain_float32_exact': list(state['plain_state'].values())[:8] == expected_plain,
        'selector_exact': state['normalized'][10] == row['expected_selector'],
        'program_exact': state['program'] == row['expected_program'],
        'program_name_exact': state['program_name'] == NAMES[row['expected_program']],
        'extra_state_exact': state['extra_state_hex'] == bytes([1, row['expected_program']]).hex(),
        'metadata_exact': state['num_programs'] == 7 and state['num_parameters'] == 11
                          and state['state_ids'] == IDS and state['unique_id'] == 0x467A6852 and state['channels'] == [2, 2],
    }


def levels(audio):
    peak = float(np.max(np.abs(audio.astype(float))))
    peak_db = float(20 * np.log10(peak)) if peak else None
    return {'finite': bool(np.isfinite(audio).all()), 'frames': len(audio), 'peak_linear': peak,
            'peak_dbfs': peak_db, 'headroom_db': -peak_db if peak_db is not None else None,
            'rms_full_dbfs': float(20 * np.log10(np.sqrt(np.mean(audio.astype(float) ** 2)))) if peak else None,
            'absolute_samples_ge_unity': int(np.count_nonzero(np.abs(audio) >= 1)),
            'headroom_pass': bool(np.isfinite(audio).all() and 0 < peak < 1)}


def pair_state(a, b, index):
    plain_a, plain_b = a['plain_state'], b['plain_state']
    differences = [key for key in IDS if plain_a[key] != plain_b[key]]
    expected = [] if index == 0 else ['preset']
    return {'full_chunk_exact': a['state_base64'] == b['state_base64'],
            'differing_state_ids': differences,
            'normalized_eight_exact': a['normalized'][:8] == b['normalized'][:8],
            'sonic_and_meter_plain_exact': all(plain_a[key] == plain_b[key] for key in IDS[:10]),
            'expected_selector_identity_difference_only': differences == expected
                and a['extra_state_hex'] == bytes([1, index]).hex() and b['extra_state_hex'] == '0100'
                and a['program'] == index and b['program'] == 0}


def execute(plan_sha, authorization_path):
    plan = core.read(core.checked_file({'path': str(PLAN), 'sha256': plan_sha}))
    authorization = core.read(authorization_path)
    if authorization.get('plan_sha256') != plan_sha or authorization.get('status') != 'authorized_parameter100_signal_capture' or authorization.get('mode') != MODE:
        raise PermissionError('Exact root plan/mode authorization required')
    if (RUN / 'report.json').exists() or PUBLIC.exists():
        raise FileExistsError('Never retry or overwrite a prior run')
    runtime = core.read(plan['runtime']['path'])
    if runtime['python'] != sys.executable or runtime['dsp_lab'] != toolchain():
        raise ValueError('Pinned runtime mismatch')
    for record in [plan['build'], plan['runtime'], plan['protocol'], plan['input'], *plan['build_records'],
                   *plan['source_records'], *runtime['guard_records']]:
        core.checked_file(record)
    core._guard(plan, RUN, plan['planned_input_plus_outputs_and_metadata_bytes_upper'])
    report = {'schema': 'voxshift-p100-native-preset-report-v1', 'started_utc': now(),
              'plan': core.record(PLAN), 'authorization': core.record(authorization_path),
              'native_binary': plan['native_binary'], 'runtime': plan['runtime'], 'cases': [], 'pairs': [],
              'completed_audio_outputs': 0, 'plugin_host_loads_attempted': 0, 'status': 'running',
              'reference_host_loads': 0, 'normalization': 'none', 'delay_gain_polarity_fit': 'none'}
    write_json(RUN / 'report.json', report)
    snapshots = {}
    for row in plan['cases']:
        case = RUN / row['id']
        case.mkdir()
        write_json(case / 'config.json', row)
        output, processed = np.zeros((FRAMES, 2), np.float32), 0
        detail = {'id': row['id'], 'config': core.record(case / 'config.json'), 'input': plan['input']}
        try:
            core._guard(plan, RUN, FRAMES * 8 + 131072)
            source = read_float32_stereo(core.checked_file(plan['input']), RATE)
            report['plugin_host_loads_attempted'] += 1
            with native.loaded(path=plan['native_binary']['path'], rate=RATE, block=BLOCK) as (effect, dispatch, events, cache):
                dispatch(12, value=0)
                if row['route'] == 'preset':
                    effect.contents.setParameter(effect, 10, row['preset_index'] / 6)
                else:
                    dispatch(2, value=0)
                    for name, value in row['manual_setter_actions']:
                        index = [p[0] for p in PARAMETERS].index(name)
                        _, low, high = PARAMETERS[index]
                        effect.contents.setParameter(effect, index, (value - low) / (high - low))
                dispatch(10, opt=RATE)
                dispatch(11, value=BLOCK)
                dispatch(12, value=1)
                before = snapshot(effect, dispatch)
                for start in range(0, FRAMES, BLOCK):
                    stop = min(start + BLOCK, FRAMES)
                    output[start:stop] = native.process(effect, source[start:stop], BLOCK)
                    processed = stop
                after = snapshot(effect, dispatch)
            path = case / 'output.wav'
            wavfile.write(path, RATE, output)
            second = read_float32_stereo(path, RATE)
            second_rate, independent = wavfile.read(path)
            detail.update(output=core.record(path), before=before, after=after,
                          before_checks=state_checks(before, row), after_checks=state_checks(after, row),
                          wav_readback_exact=bool(np.array_equal(second, output) and second_rate == RATE
                                                  and independent.dtype == np.float32 and np.array_equal(independent, output)),
                          measurements=levels(second), status='completed')
            detail['all_functional_checks_pass'] = (all(detail['before_checks'].values())
                and all(detail['after_checks'].values()) and detail['wav_readback_exact']
                and detail['measurements']['headroom_pass'])
            snapshots[row['id']] = {'before': before, 'after': after}
            report['completed_audio_outputs'] += 1
        except BaseException:
            detail.update(status='failed_preserved_no_retry', exception=traceback.format_exc(), processed_frames=processed,
                          all_functional_checks_pass=False)
            partial = case / 'accessible-partial-output.wav'
            wavfile.write(partial, RATE, output[:processed])
            detail['accessible_partial_output'] = core.record(partial)
        write_json(case / 'native-evidence.json', detail)
        report['cases'].append({key: value for key, value in detail.items() if key not in ('before', 'after', 'exception')})
        report['cases'][-1]['evidence'] = core.record(case / 'native-evidence.json')
        write_json(RUN / 'report.json', report)
    for index, name in enumerate(NAMES):
        aid, bid = f'P{index:02d}-preset', f'P{index:02d}-manual'
        if aid not in snapshots or bid not in snapshots:
            report['pairs'].append({'preset_index': index, 'preset_name': name, 'pass': False, 'missing_completed_pair': True})
            continue
        a = read_float32_stereo(RUN / aid / 'output.wav', RATE)
        b = read_float32_stereo(RUN / bid / 'output.wav', RATE)
        before = pair_state(snapshots[aid]['before'], snapshots[bid]['before'], index)
        after = pair_state(snapshots[aid]['after'], snapshots[bid]['after'], index)
        exact = bool(np.array_equal(a, b))
        report['pairs'].append({'preset_index': index, 'preset_name': name, 'raw_audio_exact': exact,
            'maximum_absolute_sample_difference': float(np.max(np.abs(a.astype(float) - b.astype(float)))),
            'differing_sample_count': int(np.count_nonzero(a != b)), 'before_state': before, 'after_state': after,
            'pass': exact and all(before[k] and after[k] for k in
                ('normalized_eight_exact', 'sonic_and_meter_plain_exact', 'expected_selector_identity_difference_only'))})
    report['status'] = ('complete_native_functional_pass' if report['completed_audio_outputs'] == 14
        and all(row['all_functional_checks_pass'] for row in report['cases'])
        and all(pair['pass'] for pair in report['pairs']) else 'complete_native_functional_failure')
    report['finished_utc'] = now()
    core._guard(plan, RUN)
    write_json(RUN / 'report.json', report)
    public = dict(report)
    public['retained_report'] = core.record(RUN / 'report.json')
    public['scope'] = 'Actual C011 own-build route functional check only. Original indices/names/IDs preserved; Robot C5 compatibility label targets MIDI60. All14 raw outputs retained. No Little AlterBoy fidelity, listening or MPC hardware claim.'
    write_json(PUBLIC, public)
    print(json.dumps({'status': report['status'], 'completed_audio_outputs': report['completed_audio_outputs'],
                      'report': core.record(RUN / 'report.json'), 'public': core.record(PUBLIC)}, indent=2))


if __name__ == '__main__':
    if sys.argv[1:] == ['prepare']:
        prepare()
    elif len(sys.argv) == 4 and sys.argv[1] == 'execute':
        execute(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit('prepare | execute EXACT_PLAN_SHA ROOT_AUTHORIZATION_JSON')
