"""P100's four original native STATE outputs; compose the existing P080 ABI.

Preparing hashes public synthetic input and source only. Loading the plugin is
possible only through execute with a root authorization for the exact plan SHA.
"""
import base64
import json
from pathlib import Path
import shutil
import sys
import traceback

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent080_preset_routes_v2 as original

recipe = original.recipe
core, native, np, wavfile = recipe.core, recipe.native, recipe.np, recipe.wavfile
read_audio, write_json = recipe.read_float32_stereo, recipe.write_json
ROOT, EVIDENCE = recipe.ROOT, recipe.EVIDENCE
PLAN = EVIDENCE / 'agent082-prospective-plan.json'
PUBLIC = EVIDENCE / 'agent082-native-state.json'
DOC = EVIDENCE / 'agent082-native-state.md'
AUDIT = EVIDENCE / 'agent082-state-boundary-audit.md'
RUN = Path('/private/tmp/voxshift-p100-runs/agent082-state-001')
MODE = 'agent082-native-state'
BASELINE = {'path': '/private/tmp/voxshift-p100-runs/baseline-001/report.json',
            'sha256': 'b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'}
RATE, BLOCK, FRAMES = recipe.RATE, recipe.BLOCK, recipe.FRAMES


def prepare():
    if PLAN.exists() or RUN.exists() or PUBLIC.exists():
        raise FileExistsError('Never replace a plan or retry a capture')
    policy_path = EVIDENCE / 'protocol-v2.json'
    policy = core.read(core.checked_file({'path': str(policy_path), 'sha256':
        '95d86518bbdca850c1052a7377c7659c2483f7195097e2278c45fb65654fc956'}))
    if policy['auxiliary_capture_budget']['state_cases'] != 4:
        raise ValueError('The original four STATE cases are the entire budget')
    baseline = core.read(core.checked_file(BASELINE))
    source_record = baseline['inputs']['H125']
    source = read_audio(core.checked_file(source_record), RATE)
    if source.shape != (FRAMES, 2):
        raise ValueError('Original baseline H125 shape differs')
    expected, preparation = recipe.features.fixture('H125', policy)
    if not np.array_equal(source, expected):
        raise ValueError('Baseline H125 differs from the unchanged public fixture')
    build_path = EVIDENCE / 'agent011-tracker-build.json'
    build = core.read(build_path)
    records = core._build_records(build)
    runtime_path = EVIDENCE / 'runtime-attestation.json'
    runtime = core.read(runtime_path)
    if runtime['python'] != sys.executable or runtime['dsp_lab'] != recipe.toolchain() or recipe.toolchain()['source_commit'] != core.PIN:
        raise ValueError('Use the frozen published noneditable runtime')
    fixture_path = ROOT / 'tests/fixtures/voxshift-0.1.0-state.json'
    fixture = core.read(fixture_path)
    legacy_bytes = base64.b64decode(fixture['chunk_base64'], validate=True)
    legacy_plain, legacy_extra = recipe.parse_chunk(legacy_bytes)
    if list(legacy_plain) != recipe.IDS[:8] or legacy_extra or len(fixture['normalized']) != 8:
        raise ValueError('Unexpected original legacy fixture layout')
    edited_values = list(native.PROGRAMS[1])
    edited_normalized = recipe.expected_normalized(edited_values)
    edits = [[1, .67231], [0, .31234]]
    for index, value in edits:
        edited_normalized[index] = float(np.float32(value))
        _, low, high = recipe.PARAMETERS[index]
        edited_values[index] = low + value * (high - low)
    cases = []
    for case_id, route in [('S01-edited-direct', 'edited_direct'),
                           ('S02-edited-restored', 'edited_restored')]:
        cases.append({'id': case_id, 'pair': 'edited_Deep_House', 'route': route,
            'physical_eight': edited_values, 'normalized_eight': edited_normalized,
            'expected_program': 1, 'expected_selector': float(np.float32(1 / 6)),
            'edit_normalized_actions': edits})
    legacy_values = [legacy_plain[key] for key in recipe.IDS[:8]]
    controls = {entry[0]: value for entry, value in zip(recipe.PARAMETERS, legacy_values)}
    physical_actions = recipe.control_actions(controls, policy['static_setting_order'])
    manual_actions = []
    for name, value in physical_actions:
        index = [entry[0] for entry in recipe.PARAMETERS].index(name)
        manual_actions.append([index, 0. if name == 'Link' and value == 0 else fixture['normalized'][index]])
    for case_id, route in [('S03-legacy-restored', 'legacy_restored'),
                           ('S04-legacy-manual', 'legacy_manual')]:
        cases.append({'id': case_id, 'pair': 'legacy_0_1_controls', 'route': route,
            'physical_eight': legacy_values, 'normalized_eight': fixture['normalized'],
            'expected_program': 0, 'expected_selector': 0.,
            'manual_normalized_actions': manual_actions})
    methods = [Path(__file__), Path(original.__file__), Path(recipe.__file__), Path(native.__file__),
        Path(core.__file__), Path(recipe.features.__file__), ROOT / 'comparison/candidate_host.py',
        ROOT / 'scripts/presets.py', AUDIT]
    planned_bytes = 4 * FRAMES * 8 + 2 * 1024 ** 2
    plan = {'schema': 'voxshift-p100-native-state-plan-v1', 'created_utc': recipe.now(),
        'objective': 'Complete only the four original native auxiliary STATE outputs: edited Deep House direct versus save/select Robot/restore, and legacy 0.1 fixture restore versus identical eight normalized controls in program0. Actual paired observed state/PCM equality after identical final reset; no ideal float-arithmetic bit assertion.',
        'execution_authorization': 'No plugin loading or audio until root authorizes this exact plan SHA256.',
        'mode': MODE, 'build': core.record(build_path), 'build_records': records,
        'native_binary': build['binary'], 'runtime': core.record(runtime_path),
        'runtime_python': sys.executable, 'runtime_dsp_lab': recipe.toolchain(),
        'protocol': core.record(policy_path), 'baseline_report': BASELINE,
        'input': source_record, 'input_preparation': preparation, 'profile': policy['profiles']['H125'],
        'input_retention': 'Verified alias to original immutable public synthetic baseline H125; no regenerated capture input.',
        'legacy_fixture': core.record(fixture_path),
        'source_records': [core.record(path) for path in methods],
        'policy': {'retention': policy['retention']}, 'capture_storage_root': str(RUN.parent),
        'retained_directory': str(RUN), 'planned_retained_audio_outputs': 4,
        'planned_input_plus_outputs_and_metadata_bytes_upper': planned_bytes,
        'storage_before': {'free_bytes': shutil.disk_usage(RUN.parent).free,
            'existing_shared_persistent_bytes': sum(p.stat().st_size for p in RUN.parent.rglob('*') if p.is_file())},
        'sample_rate': RATE, 'maximum_block_frames': BLOCK, 'frames': FRAMES,
        'segments': {'preroll_frames': recipe.PRE, 'body_frames': recipe.BODY, 'tail_frames': recipe.TAIL},
        'native_parameter_ids': recipe.IDS,
        'original_program_indices_and_names': dict(enumerate(recipe.NAMES)),
        'lifecycle': [
            'Fresh existing native.loaded(C011,48000,128) for each of exactly four cases; no processing in setup.',
            'Suspend; edited pair selects parameter10=1/6, then Pitch=.67231 and Output=.31234 normalized. Restored route alone saves full chunk, selects original Robot C5 index5 through parameter10=5/6, snapshots that state, then restores the saved edited chunk using existing native.restore.',
            'Legacy-restored route applies the unchanged tests/fixtures/voxshift-0.1.0-state.json bytes. Legacy-manual route selects program0 and applies the exact fixture eight normalized values in the original static setter order. Legacy source contains eight original IDs and no extra program state; both routes retain program0.',
            'Every case uses the SAME final suspend, rate48000, block128, resume sequence: dispatch12=0, dispatch10 opt48000, dispatch11 value128, dispatch12=1. Prepare/reset uses final controls, clears engine/smoothing/meters; first process also consumes the pending program/state reset.',
            'Snapshot full state/readbacks/chunk before audio; process all156000 input frames once,128 per callback except final96; retain entire250ms preroll,2s body and1s tail. Snapshot final state/chunk and preserve raw float32 PCM. No warmup, discarded samples, gain/delay/polarity fit, output pad or normalization.'
        ],
        'acceptance': {
            'requested_controls': 'Original native normalized absolute1e-6 and physical absolute1e-4 before/after; original program/index/name/selector, two-byte extra identity and11 IDs preserved. Save full values and signed deltas; no separately predicted plain-float bit comparison.',
            'route': 'Edited restore returns1; original saved edited chunk exact immediately after restore and after final reset; intervening Robot index/name/selector and all eight requested controls checked. Legacy restore returns1. Direct route and legacy-manual issue no restore. All intermediate snapshots/chunks retained.',
            'pairs': 'Within each pair require exact observed all11 normalized values, program/name, entire decoded plain state, extra bytes and full serialized chunk, before and after processing. Require exact observed stereo float32 PCM across the full unfitted stream, zero differing samples and maximum difference0.',
            'audio': 'Independent DSP Lab and scipy WAV reads exactly reproduce the captured float32 array. Finite/nonzero156000frames; peak/headroom and count abs>=1 retained. Headroom criterion matches080: peak<1; do not clip or normalize failures.'},
        'cases': cases,
        'source_boundary_audit': core.record(AUDIT),
        'failure_policy': 'One attempt per declared case, exactly four maximum plugin loads and outputs; no hidden retry or overwrite. Keep full/partial PCM, configs, all available pre/intermediate/post states, chunks, return values and tracebacks even on failure. Continue declared cases after per-case Python errors. Guard stops prevent further loading. Report begins before first load; no malformed-state captures.',
        'plugin_host_loads': 0, 'audio_renders': 0}
    core._guard(plan, RUN.parent, planned_bytes)
    if plan['storage_before']['existing_shared_persistent_bytes'] + planned_bytes > 3 * 2 ** 30:
        raise OSError('Projected shared3GiB persistent budget exceeded')
    write_json(PLAN, plan)
    print(json.dumps({'plan': core.record(PLAN), 'driver': core.record(Path(__file__)),
        'planned_outputs': 4, 'plugin_host_loads': 0, 'planned_bytes_upper': planned_bytes,
        'source_boundary_audit': core.record(AUDIT)}, indent=2))


def paired_state(a, b):
    return {'normalized_all_eleven_exact': a['normalized'] == b['normalized'],
        'program_exact': a['program'] == b['program'], 'program_name_exact': a['program_name'] == b['program_name'],
        'decoded_plain_state_exact': a['plain_state'] == b['plain_state'],
        'extra_bytes_exact': a['extra_state_hex'] == b['extra_state_hex'],
        'full_serialized_chunk_exact': a['state_base64'] == b['state_base64'],
        'metadata_exact': all(a[key] == b[key] for key in ('state_ids', 'reported_latency_samples',
            'num_programs', 'num_parameters', 'unique_id', 'channels'))}


def execute(plan_sha, authorization_path):
    plan = core.read(core.checked_file({'path': str(PLAN), 'sha256': plan_sha}))
    authorization = core.read(authorization_path)
    if authorization.get('plan_sha256') != plan_sha or authorization.get('status') != 'authorized_parameter100_signal_capture' or authorization.get('mode') != MODE:
        raise PermissionError('Exact root plan/mode authorization required')
    if RUN.exists() or PUBLIC.exists():
        raise FileExistsError('Never retry or overwrite a prior run')
    runtime = core.read(core.checked_file(plan['runtime']))
    if runtime['python'] != sys.executable or runtime['dsp_lab'] != recipe.toolchain() or recipe.toolchain()['source_commit'] != core.PIN:
        raise ValueError('Pinned runtime mismatch')
    for record in [plan['build'], plan['runtime'], plan['protocol'], plan['baseline_report'], plan['input'],
            plan['legacy_fixture'], *plan['build_records'], *plan['source_records'], *runtime['guard_records']]:
        core.checked_file(record)
    core._guard(plan, RUN.parent, plan['planned_input_plus_outputs_and_metadata_bytes_upper'])
    storage_used = sum(p.stat().st_size for p in RUN.parent.rglob('*') if p.is_file())
    if storage_used + plan['planned_input_plus_outputs_and_metadata_bytes_upper'] > 3 * 2 ** 30:
        raise OSError('Projected shared3GiB persistent budget exceeded')
    RUN.mkdir()
    report = {'schema': 'voxshift-p100-native-state-report-v1', 'started_utc': recipe.now(),
        'plan': core.record(PLAN), 'driver': core.record(Path(__file__)),
        'authorization': core.record(authorization_path), 'native_binary': plan['native_binary'],
        'runtime': plan['runtime'], 'source_boundary_audit': plan['source_boundary_audit'],
        'input': plan['input'], 'cases': [], 'pairs': [], 'completed_audio_outputs': 0,
        'plugin_host_loads_attempted': 0, 'reference_host_loads': 0,
        'malformed_state_host_calls': 0, 'status': 'running',
        'normalization': 'none', 'delay_gain_polarity_fit': 'none'}
    write_json(RUN / 'report.json', report)
    completed = {}
    fixture = core.read(plan['legacy_fixture']['path'])
    for row in plan['cases']:
        case = RUN / row['id']
        case.mkdir()
        write_json(case / 'config.json', row)
        output, processed = np.zeros((FRAMES, 2), np.float32), 0
        detail = {'id': row['id'], 'config': core.record(case / 'config.json'), 'input': plan['input'],
            'route_snapshots': {}, 'route_checks': {}, 'processed_frames': 0}
        def persist():
            write_json(case / 'native-evidence.json', detail)
        def take(label, effect, dispatch):
            value = recipe.snapshot(effect, dispatch)
            detail['route_snapshots'][label] = value
            chunk_path = case / (label + '.chunk')
            chunk_path.write_bytes(base64.b64decode(value['state_base64']))
            detail.setdefault('chunk_records', {})[label] = core.record(chunk_path)
            persist()
            return value
        persist()
        try:
            core._guard(plan, RUN, FRAMES * 8 + 131072)
            source = read_audio(core.checked_file(plan['input']), RATE)
            report['plugin_host_loads_attempted'] += 1
            write_json(RUN / 'report.json', report)
            with native.loaded(path=plan['native_binary']['path'], rate=RATE, block=BLOCK) as (effect, dispatch, events, cache):
                dispatch(12, value=0)
                take('initial_suspended', effect, dispatch)
                if row['route'].startswith('edited_'):
                    effect.contents.setParameter(effect, 10, 1 / 6)
                    for index, value in row['edit_normalized_actions']:
                        effect.contents.setParameter(effect, index, value)
                    saved = take('edited_configured', effect, dispatch)
                    detail['route_checks']['edited_requested_controls'] = all(original.state_checks(saved, row).values())
                    if row['route'] == 'edited_restored':
                        saved_bytes = base64.b64decode(saved['state_base64'])
                        effect.contents.setParameter(effect, 10, 5 / 6)
                        robot = take('intervening_Robot', effect, dispatch)
                        robot_row = {'physical_eight': native.PROGRAMS[5],
                            'normalized_eight': recipe.expected_normalized(native.PROGRAMS[5]),
                            'expected_program': 5, 'expected_selector': float(np.float32(5 / 6))}
                        detail['route_checks']['intervening_robot_requested_controls'] = all(original.state_checks(robot, robot_row).values())
                        detail['restore_return'] = int(native.restore(dispatch, saved_bytes))
                        restored = take('edited_restored', effect, dispatch)
                        detail['route_checks']['restore_return_one'] = detail['restore_return'] == 1
                        detail['route_checks']['edited_chunk_restored_exact'] = all(paired_state(saved, restored).values())
                elif row['route'] == 'legacy_restored':
                    legacy_bytes = base64.b64decode(fixture['chunk_base64'], validate=True)
                    legacy_path = case / 'legacy-input.chunk'
                    legacy_path.write_bytes(legacy_bytes)
                    detail['legacy_input_chunk'] = core.record(legacy_path)
                    detail['restore_return'] = int(native.restore(dispatch, legacy_bytes))
                    detail['route_checks']['restore_return_one'] = detail['restore_return'] == 1
                    take('legacy_restored', effect, dispatch)
                elif row['route'] == 'legacy_manual':
                    dispatch(2, value=0)
                    for index, value in row['manual_normalized_actions']:
                        effect.contents.setParameter(effect, index, value)
                    take('legacy_manual_configured', effect, dispatch)
                else:
                    raise ValueError('Undeclared route')
                dispatch(12, value=0)
                dispatch(10, opt=RATE)
                dispatch(11, value=BLOCK)
                dispatch(12, value=1)
                before = take('before_audio', effect, dispatch)
                detail['before_checks'] = original.state_checks(before, row)
                if row['route'].startswith('edited_'):
                    detail['route_checks']['edited_chunk_preserved_after_final_reset'] = all(paired_state(saved, before).values())
                persist()
                for start in range(0, FRAMES, BLOCK):
                    stop = min(start + BLOCK, FRAMES)
                    output[start:stop] = native.process(effect, source[start:stop], BLOCK)
                    processed = stop
                after = take('after_audio', effect, dispatch)
                detail['after_checks'] = original.state_checks(after, row)
            output_path = case / 'output.wav'
            wavfile.write(output_path, RATE, output)
            second = read_audio(output_path, RATE)
            independent_rate, independent = wavfile.read(output_path)
            detail.update(output=core.record(output_path), processed_frames=processed,
                wav_readback_exact=bool(np.array_equal(second, output) and independent_rate == RATE
                    and independent.dtype == np.float32 and np.array_equal(independent, output)),
                measurements=recipe.levels(second), status='completed')
            detail['all_functional_checks_pass'] = (all(detail['before_checks'].values())
                and all(detail['after_checks'].values()) and all(detail['route_checks'].values())
                and detail['wav_readback_exact'] and detail['measurements']['headroom_pass'])
            completed[row['id']] = {'before': before, 'after': after, 'output': detail['output']}
            report['completed_audio_outputs'] += 1
        except BaseException:
            detail.update(status='failed_preserved_no_retry', exception=traceback.format_exc(),
                processed_frames=processed, all_functional_checks_pass=False)
            partial = case / 'accessible-partial-output.wav'
            wavfile.write(partial, RATE, output[:processed])
            detail['accessible_partial_output'] = core.record(partial)
        persist()
        report['cases'].append({key: value for key, value in detail.items()
            if key not in ('route_snapshots', 'before_checks', 'after_checks', 'exception', 'chunk_records')})
        report['cases'][-1]['evidence'] = core.record(case / 'native-evidence.json')
        write_json(RUN / 'report.json', report)
    for pair_name, aid, bid in [('edited_Deep_House', 'S01-edited-direct', 'S02-edited-restored'),
                              ('legacy_0_1_controls', 'S03-legacy-restored', 'S04-legacy-manual')]:
        if aid not in completed or bid not in completed:
            report['pairs'].append({'pair': pair_name, 'pass': False, 'missing_completed_pair': True})
            continue
        a, b = completed[aid], completed[bid]
        before, after = paired_state(a['before'], b['before']), paired_state(a['after'], b['after'])
        aa, bb = [read_audio(core.checked_file(value['output']), RATE) for value in (a, b)]
        exact = bool(np.array_equal(aa, bb))
        report['pairs'].append({'pair': pair_name, 'case_ids': [aid, bid], 'raw_audio_exact': exact,
            'maximum_absolute_sample_difference': float(np.max(np.abs(aa.astype(float) - bb.astype(float)))),
            'differing_sample_count': int(np.count_nonzero(aa != bb)), 'before_state': before,
            'after_state': after, 'pass': exact and all(before.values()) and all(after.values())})
    report['status'] = ('complete_native_functional_pass' if report['completed_audio_outputs'] == 4
        and all(row['all_functional_checks_pass'] for row in report['cases'])
        and all(pair['pass'] for pair in report['pairs']) else 'complete_native_functional_failure')
    report['finished_utc'] = recipe.now()
    core._guard(plan, RUN)
    write_json(RUN / 'report.json', report)
    public = {key: value for key, value in report.items() if key != 'input'}
    public['retained_report'] = core.record(RUN / 'report.json')
    public['scope'] = 'Four original auxiliary STATE outputs only, C011 own-build functional route equality, original controls/programs/IDs preserved. No malformed-state runtime, reference fidelity, listener, hardware or ARM claim.'
    write_json(PUBLIC, public)
    DOC.write_text('# P100 native STATE routes\n\nStatus: `' + report['status'] + '`. Completed ' + str(report['completed_audio_outputs'])
        + '/4 original outputs; all full/partial PCM, intermediate states, readbacks, chunks and configs retained.\n\n'
        + 'The two pairs use the same final suspend/prepare/resume reset and the original H125 baseline input at48kHz/128frames. '
        + 'Requested-control checks use original1e-6 normalized/1e-4 physical tolerances; paired observed state and full raw PCM must be exact. '
        + 'No ideal float conversion bit model is an acceptance gate.\n\n'
        + 'Pair results: ' + '; '.join(pair['pair'] + '=' + str(pair['pass']) for pair in report['pairs']) + '. '
        + 'See `agent082-native-state.json` for scalar/provenance and retained case evidence.\n\n'
        + 'Invalid-state conclusions in `agent082-state-boundary-audit.md` remain source-only. No malformed state was sent to the plugin.\n')
    print(json.dumps({'status': report['status'], 'completed_audio_outputs': report['completed_audio_outputs'],
        'report': core.record(RUN / 'report.json'), 'public': core.record(PUBLIC)}, indent=2))


if __name__ == '__main__':
    if sys.argv[1:] == ['prepare']:
        prepare()
    elif len(sys.argv) == 4 and sys.argv[1] == 'execute':
        execute(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit('prepare | execute EXACT_PLAN_SHA ROOT_AUTHORIZATION_JSON')
