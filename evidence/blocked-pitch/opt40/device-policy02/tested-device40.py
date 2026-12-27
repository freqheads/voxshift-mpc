"""Thin Opt40 standalone ARM screening policy over the unchanged SDK controller.

check/evaluate are offline. run additionally requires the root's fresh, exact,
single-use release and owner ACKs; this module creates no release itself.
"""
from pathlib import Path
import argparse
from collections import Counter
import importlib.util
import json
import math
import os
import resource
import sys
import time

import numpy as np
from dsp_lab import hosts
from dsp_lab.benchmark import validate_sample
from dsp_lab.provenance import sha256, toolchain, write_json

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
ROOT = Path('/private/tmp/voxshift-opt40-device40/prepared01')
OUT = REPO / 'evidence/blocked-pitch/opt40/device-screen01'
ROLES = ['baseline40', 'cache40', 'combined40']
SCOPE = 'voxshift-opt40-three-role-four-case-standalone-ARM-screen'
PIN = '3ef60db5648d3bdf6fcd728e77b0e7751f8469e3'
PERIOD = 128 / 44100
OWNERS = {'01a28c82-ff32-7571-812d-45ac422e0238',
          '01a2966d-d544-7de2-a4e9-bc352d0717fd',
          '01a2ab54-debf-7872-bf62-f31d97d0b56b'}
UI_OWNER = '01a2966d-d544-7de2-a4e9-bc352d0717fd'
READINESS_MODE = 'root_readiness_two_acks_ui_idle'
ORIGINAL_PREDICATE = "grant['owners_fresh_ACK_complete']is True"
READINESS_PREDICATE = "grant['root_device_readiness_accepted']is True"


def require(value, message):
    if not value:
        raise ValueError(message)


def ident(path):
    path = Path(path).resolve(strict=True)
    return dict(path=str(path), sha256=sha256(path))


def read(path):
    return json.loads(Path(path).read_text())


def checked(item):
    require(ident(item['path']) == {key: item[key] for key in ('path', 'sha256')},
            'Changed frozen input: ' + item['path'])
    return Path(item['path'])


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact_observation_contract(meta, case, paced):
    require(meta['schema'] == 'voxshift-practical35-native-lifecycle-probe-v1' and
            meta['status'] == 'completed' and meta['paced'] is paced and
            meta['elapsed_idles_enabled'] is paced and meta['in_place'] is True,
            'Exact original ARM probe schema/pacing contract required')
    require([(item['where'], item['callback']) for item in meta['controls']] ==
            [('prepared', 0), ('complete', case['frames'] // 128)], 'Control checkpoint schedule changed')
    lo = np.asarray([-24, -12, -12, 0, 0, 0, 0, 0], dtype='<f4')
    hi = np.asarray([12, 12, 12, 1, 2, 100, 100, 1], dtype='<f4')
    physical = np.asarray([case['controls'][key] for key in
                           ['Output', 'Pitch', 'Formant', 'Link', 'Mode', 'Drive', 'Mix', 'Bypass']], dtype='<f4')
    expected = ((physical - lo) / (hi - lo)).view('<u4')
    require(all(np.array_equal(np.asarray(item['normalized'], dtype='<f4').view('<u4'), expected)
                for item in meta['controls']), 'Accepted normalized control bits differ')
    fp = meta['fp_environment']
    require(fp['setup'] == fp['prepared'] == fp['complete'] and
            fp['all_callback_caller_FP_preserved'] is True, 'Complete caller FP snapshots differ')


def require_complete_observation(expected, actual, case):
    require(actual == expected, 'Complete cross-role/own output digest, controls or FP differs: ' + case)


def require_successful_wrapper(wrapper, grant):
    require(wrapper['status'] == 'complete24_screen_within_root_window_descriptive_only' and
            wrapper['monotonic_window_completed'] is True and
            type(wrapper['elapsed_seconds']) in (int, float) and
            math.isfinite(wrapper['elapsed_seconds']) and 0 <= wrapper['elapsed_seconds'] <= 300 and
            wrapper['final_screen_export_observed_inside_monotonic_window'] is True and
            grant['created_unix'] <= wrapper['started_unix'] <= wrapper['ended_unix'] <= grant['expires_unix'],
            'Successful bounded monotonic wrapper receipt required for exported screening eligibility')


def screen_remote_class(base, deadline, state):
    """Target300-second policy only; every transport operation stays SDK-owned."""
    class Screen40Remote(base):
        def run(self, script, stdin=None, timeout=60):
            remaining = deadline - time.monotonic() - 10.
            require(math.isfinite(remaining) and remaining > 0 and
                    type(timeout) in (int, float) and math.isfinite(timeout) and timeout > 0,
                    'Root300-second network budget exhausted; reserve SDK close/evidence')
            bounded = min(float(timeout), remaining)
            state['SDK_timeout_delegations'].append(dict(requested_seconds=timeout, delegated_seconds=bounded))
            return super().run(script, stdin=stdin, timeout=bounded)
    return Screen40Remote


def selected_controller_binding(prep, grant):
    if grant.get('owners_fresh_ACK_complete') is True:
        return prep['controller']
    require(grant.get('owners_fresh_ACK_complete') is False and
            grant.get('coordination_mode') == READINESS_MODE, 'Explicit root-readiness mode required')
    require('root_readiness_controller' in prep, 'Bound root-readiness controller is required')
    return prep['root_readiness_controller']


def validate_controller_derivation(prep):
    original = checked(prep['controller']).read_text()
    derived = checked(prep['root_readiness_controller']).read_text()
    require(original.count(ORIGINAL_PREDICATE) == 1 and
            derived == original.replace(ORIGINAL_PREDICATE, READINESS_PREDICATE, 1),
            'Readiness controller must differ by exactly one authorized admission predicate')
    proof = read(checked(prep['root_readiness_derivation']))
    require(proof['original'] == prep['controller'] and proof['derived'] == prep['root_readiness_controller'] and
            proof['replacement_count'] == 1 and proof['old_predicate'] == ORIGINAL_PREDICATE and
            proof['new_predicate'] == READINESS_PREDICATE,
            'Exact controller derivation proof differs')


def promote_provisional_screen(report, state, deadline, began_monotonic):
    require(time.monotonic() <= deadline, 'Root window expired before final screen publication')
    final = dict(report, status='complete_screen_descriptive_only', eligibility_requires_successful_wrapper=True,
                 wrapper_receipt_path=str(OUT / 'wrapper-run.json'), root_release=state['release'])
    target = OUT / 'screening-evaluation.json'
    write_json(target, final)
    observed = time.monotonic()
    state['final_screen_export_observed_elapsed_seconds'] = observed - began_monotonic
    state['final_screen_export_observed_inside_monotonic_window'] = observed <= deadline
    if observed > deadline:
        final.update(status='INCOMPLETE_late_publication_no_eligibility', eligibility_export_valid=False)
        state.update(status='INCOMPLETE_failure_retained_no_retry',
                     error='Final screening publication exceeded monotonic root expiry')
        write_json(target, final)
        write_json(OUT / 'wrapper-run.json', state)
        raise TimeoutError('Final screening publication exceeded monotonic root expiry')


def preflight():
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
            not os.environ.get('MPC_SSH_BIN'), 'Use isolated -I -B tools, no optimize/SSH override')
    prep = read(ROOT / 'pilot-prepare36.json')
    require(prep['ready'] is True and prep['status'] == 'ready_offline_root_release_required_no_device_execution' and
            prep['owned_build_workspace_removed'] is True and prep['device_action'] is False,
            'Completed offline preparation is required')
    for item in [*prep['frozen_inputs'], prep['wrapper'], prep['controller'], prep['plan'], prep['acceptance'],
                 *prep['libraries'].values(), prep['probe_build']['binary'], prep['probe_build']['dependency']]:
        checked(item)
    if 'root_readiness_controller' in prep:
        validate_controller_derivation(prep)
    binding = read(checked(prep['source_origins']['tools_binding']))
    require(binding['pass'] is True and toolchain() == prep['tools'] == binding['toolchain'] and
            toolchain()['source_commit'] == PIN and
            Path(sys.prefix).resolve() == Path(binding['prefix']).resolve() and
            Path(sys.executable).resolve() == Path(binding['interpreter']['path']).resolve() and
            sha256(sys.executable) == binding['interpreter']['sha256'] and
            ident(hosts.__file__) == binding['hosts_module'], 'Published interpreter/transport binding changed')
    plan, acceptance = read(ROOT / 'pilot-plan36.json'), read(ROOT / 'pilot-acceptance36.json')
    require(plan['role_order'] == list(plan['libraries']) == ROLES and
            plan['probe'] == prep['probe_build']['binary'] and plan['libraries'] == prep['libraries'],
            'Exact three qualified ARM roles/probe required')
    bench = load(HERE / 'bench40.py', 'device40_frozen_native_declarations')
    expected = bench.cases()
    require(len(plan['cases']) == 4 and all({key: actual[key] for key in base} == base
            for actual, base in zip(plan['cases'], expected)), 'Four frozen native cases changed')
    require(sum(case['frames'] // 128 for case in plan['cases']) * len(ROLES) == 10347 and
            acceptance['cells'] == 12 and acceptance['captures'] == 24 and acceptance['paced_callbacks'] == 10347 and
            acceptance['root_window_seconds'] == 300 and acceptance['startup_excluded'] is False and
            acceptance['fit'] == 'none' and acceptance['exact_budget_seconds'] == PERIOD and
            acceptance['maximum_callback_seconds'] == .8 * PERIOD and
            acceptance['all_own_and_cross_role_output_controls_FP_exact_required'] is True and
            acceptance['descriptive_only'] is True and acceptance['paired_speedup_claim'] is False,
            'Complete24-capture /10347-row /300-second descriptive gate changed')
    controller = load(checked(prep['controller']), 'device40_unchanged_budget36_controller')
    controller.ROOT = ROOT
    remote = controller.load(checked(plan['remote_adapter']), 'device40_sdk_file_identity_only')
    require(remote.sdk_python_dependencies(Path(plan['sdk'])) == prep['sdk_python_files'], 'SDK Python closure changed')
    return prep, plan, acceptance, controller


def release(path, prep, *, fresh):
    grant = read(path)
    require(grant['approved'] is True and
            grant['host'] == '192.168.1.20' and grant['accepts_buffered_rows_on_hard_failure'] is True and
            grant['scope'] == SCOPE and grant['controller_ROOT_override'] == str(ROOT),
            'Exact root-owned device-only release/ACKs/buffered-failure acceptance required')
    for key, file in [('plan_sha256', ROOT / 'pilot-plan36.json'),
                      ('preparation_sha256', ROOT / 'pilot-prepare36.json'),
                      ('acceptance_sha256', ROOT / 'pilot-acceptance36.json'),
                      ('adapter_sha256', Path(selected_controller_binding(prep, grant)['path'])),
                      ('device40_adapter_sha256', Path(__file__))]:
        require(grant[key] == sha256(file), 'Released source/policy identity differs: ' + key)
    begin, end = grant['created_unix'], grant['expires_unix']
    require(all(type(value) in (int, float) and math.isfinite(value) for value in [begin, end]) and
            begin < end <= begin + 300, 'Finite root window at most300 seconds required')
    acks = grant['owner_ACK_records']
    complete = grant.get('owners_fresh_ACK_complete') is True
    expected_owners = OWNERS if complete else OWNERS - {UI_OWNER}
    require(isinstance(acks, list) and len(acks) == len(expected_owners) and
            {a['thread_id'] for a in acks} == expected_owners,
            'The exact actual owner ACK records are required; no fabricated UI ACK')
    for ack in acks:
        require(ack['ready'] is True and isinstance(ack['thread_id'], str) and bool(ack['thread_id']) and
                isinstance(ack['message'], str) and bool(ack['message']) and
                type(ack['received_unix']) in (int, float) and math.isfinite(ack['received_unix']) and
                begin - 900 <= ack['received_unix'] <= begin, 'Fresh owner ACK message/time required')
    if not complete:
        require(grant.get('root_device_readiness_accepted') is True and grant['coordination_mode'] == READINESS_MODE,
                'Explicit root readiness decision required when the UI ACK is absent')
        decision = grant['root_readiness_decision']
        require(decision['accepted'] is True and isinstance(decision['reason'], str) and decision['reason'].strip() and
                type(decision['decided_unix']) in (int, float) and math.isfinite(decision['decided_unix']) and
                begin - 900 <= decision['decided_unix'] <= begin, 'Fresh explicit root readiness rationale/time required')
        readiness = read(checked(grant['root_readiness_record']))
        require(readiness['schema'] == 'voxshift-opt40-root-device-readiness-v1' and
                readiness['owners_fresh_ACK_complete'] is False and readiness['root_device_readiness_accepted'] is True and
                readiness['coordination_mode'] == READINESS_MODE and readiness['owner_ACK_records'] == acks and
                readiness['root_readiness_decision'] == decision and
                Path(readiness['ui_idle_record_path']).resolve() == Path(grant['ui_idle_record']['path']).resolve(),
                'Bound root readiness record must exactly match the released decision/actual ACKs/UI receipt')
        idle = read(checked(grant['ui_idle_record']))
        require(idle['schema'] == 'voxshift-opt40-ui-idle-readiness-v1' and idle['thread_id'] == UI_OWNER and
                idle['ack_received'] is False and idle['completed_empty_replies'] == 3 and idle['metadata_idle'] is True and
                idle['tool_actions_observed'] == 0 and type(idle['observed_unix']) in (int, float) and
                math.isfinite(idle['observed_unix']) and begin - 900 <= idle['observed_unix'] <= begin,
                'Fresh exact UI idle metadata receipt must state no ACK')
        metadata = idle['metadata']
        require(metadata['thread']['id'] == UI_OWNER and metadata['thread']['status'] == {'type': 'idle'} and
                len(metadata['turns']) == 3 and all(turn['status'] == 'completed' and turn['error'] is None and
                    turn['commandOrToolActions'] == [] and bool(turn['publicMessages']) and
                    all(isinstance(message['text'], str) and not message['text'].strip()
                        for message in turn['publicMessages']) for turn in metadata['turns']),
                'Bound UI receipt must contain the original three empty completed turns and no tool actions')
    if fresh:
        require(begin <= time.time() < end, 'Root release is not current')
        require(end - time.time() > 120, 'Insufficient bounded window; no device contact')
    return grant


def evaluate(*, provisional=False):
    prep, plan, acceptance, controller = preflight()
    folder = ROOT / 'device36-pilot'
    summary = read(folder / 'summary.json')
    require(summary['status'] == 'completed_all_requested_own_pairs_not_complete_production_admission' and
            summary['finalized'] is True and summary['cleanup_passed'] is True and
            summary['owned_remote_directory_removed'] is True and summary['remote_closed'] is True and
            not summary.get('retained_remote_for_review') and not summary.get('error'),
            'Complete captures and exact-owned cleanup required before screening')
    started = read(ROOT / 'pilot-started36.json')
    grant = release(checked(started['release']), prep, fresh=False)
    if not provisional:
        wrapper = read(OUT / 'wrapper-run.json')
        require_successful_wrapper(wrapper, grant)
        require(wrapper['release'] == started['release'], 'Wrapper and controller release identities differ')
    require(grant['created_unix'] <= started['started_unix'] <= summary['started_unix'] <=
            summary['ended_unix'] <= grant['expires_unix'], 'Controller exceeded root300-second window')
    observer = controller.load(checked(plan['observation_adapter']), 'device40_unchanged_observation')
    samples, roles, captures = {}, {}, []
    expected_cells = {(case['id'], role) for case in plan['cases'] for role in ROLES}
    require(len(summary['cells']) == len(expected_cells) and
            {(c['case'], c['role']) for c in summary['cells']} == expected_cells,
            'Missing/extra/duplicate role/case cell')
    for case in plan['cases']:
        reference = None
        for role in ROLES:
            aggregate = roles.setdefault(role, dict(paced_callbacks=0, callback_cost_misses=0,
                headroom_breaches=0, maximum_wall_seconds=0., arrival_deadline_misses=0,
                completion_deadline_misses=0, cpu_start_counts=Counter(), cpu_end_counts=Counter(), migrations=0))
            for paced in [False, True]:
                tag = case['id'] + '-' + role + ('-paced' if paced else '-own-oracle')
                entry = read(folder / (tag + '.json'))
                require(entry['status'] == 'completed' and entry['returncode'] == 0 and
                        not entry.get('error') and not entry.get('cleanup_error') and
                        grant['created_unix'] <= entry['started_unix'] <= entry['ended_unix'] <= grant['expires_unix'],
                        'Incomplete or out-of-window capture: ' + tag)
                meta = read(checked(entry['metadata.json']))
                exact_observation_contract(meta, case, paced)
                require(observer.observation(meta, case, paced) == entry['metrics'], 'Original observation gate differs')
                stable = dict(output_sha256=entry['output_sha256'], controls=meta['controls'], fp=meta['fp_environment'])
                if reference is None:
                    reference = stable
                require_complete_observation(reference, stable, tag)
                rows = np.asarray(meta['rows'], dtype=np.float64)
                for row in rows:
                    validate_sample(dict(wall_seconds=float(row[0]), cpu_seconds=float(row[1]),
                                         iterations=1, warmup_iterations=0))
                captures.append(dict(tag=tag, role=role, paced=paced, metadata=entry['metadata.json'],
                                     output_sha256=entry['output_sha256'], all_output_controls_FP_exact=True))
                if paced:
                    sample = validate_sample(dict(wall_seconds=float(rows[:, 0].sum()),
                        cpu_seconds=float(rows[:, 1].sum()), iterations=len(rows), warmup_iterations=0))
                    samples[tag] = sample
                    aggregate['paced_callbacks'] += len(rows)
                    aggregate['callback_cost_misses'] += int(np.count_nonzero(rows[:, 0] >= PERIOD))
                    aggregate['headroom_breaches'] += int(np.count_nonzero(rows[:, 0] > .8 * PERIOD))
                    aggregate['maximum_wall_seconds'] = max(aggregate['maximum_wall_seconds'], float(rows[:, 0].max()))
                    aggregate['arrival_deadline_misses'] += int(rows[:, 9].sum())
                    aggregate['completion_deadline_misses'] += int(rows[:, 10].sum())
                    aggregate['cpu_start_counts'].update(str(int(v)) for v in rows[:, 2])
                    aggregate['cpu_end_counts'].update(str(int(v)) for v in rows[:, 3])
                    aggregate['migrations'] += int(np.count_nonzero(rows[:, 2] != rows[:, 3]))
    require(len(captures) == 24 and sum(r['paced_callbacks'] for r in roles.values()) == 10347,
            'All24 captures/all10347 paced rows required')
    report = dict(schema='voxshift-opt40-device-screen-evaluation-v1',
        status='provisional_no_eligibility' if provisional else 'complete_screen_descriptive_only',
        preparation=ident(ROOT / 'pilot-prepare36.json'), captures=captures, roles=roles, summed_callback_samples=samples,
        own_and_cross_role_complete_output_controls_FP_exact=True, all_paced_callbacks_included=True,
        clock_filtering='none', clock_fitting='none', retries=0, causal_speedup_inferred=False,
        role_callback_gate={role: values['callback_cost_misses'] == 0 and values['headroom_breaches'] == 0
                            for role, values in roles.items()},
        installed_app_or_full_workload_accepted=False, scope=acceptance['scope'])
    if not provisional:
        report['successful_monotonic_wrapper'] = ident(OUT / 'wrapper-run.json')
    write_json(OUT / ('provisional-screening-evaluation.json' if provisional else 'screening-evaluation.json'), report)
    return report


def run(path):
    began_wall, began_monotonic = time.time(), time.monotonic()
    initial_grant = read(path)
    expiry = initial_grant['expires_unix']
    require(type(expiry) in (int, float) and math.isfinite(expiry), 'Finite root expiry required')
    deadline = began_monotonic + expiry - began_wall
    core_limit = resource.getrlimit(resource.RLIMIT_CORE)
    resource.setrlimit(resource.RLIMIT_CORE, (0, core_limit[1]))
    state = dict(schema='voxshift-opt40-device-wrapper-run-v1', status='preflight',
                 started_unix=began_wall, release=ident(path), SDK_timeout_delegations=[])
    try:
        prep, plan, acceptance, controller = preflight()
        grant = release(path, prep, fresh=True)
        require(grant == initial_grant, 'Root release changed during preflight')
        binding = selected_controller_binding(prep, grant)
        controller = load(checked(binding), 'device40_selected_admission_controller')
        controller.ROOT = ROOT
        require(not (ROOT / 'pilot-started36.json').exists(), 'Single-use claim already exists; no retry')
        original_load = controller.load
        pending = None
        cross_role_references = {}

        def load_with_target_timeout_policy(source, name):
            nonlocal pending
            module = original_load(source, name)
            if Path(source).resolve() == Path(plan['observation_adapter']['path']).resolve():
                original_observation = module.observation

                def strong_observation(meta, case, paced):
                    nonlocal pending
                    result = original_observation(meta, case, paced)
                    exact_observation_contract(meta, case, paced)
                    pending = dict(case=case['id'], controls=meta['controls'], fp=meta['fp_environment'])
                    return result

                module.observation = strong_observation
            if Path(source).resolve() == Path(plan['fixture_source']['path']).resolve():
                original_digest = module.digest

                def cross_role_checked_digest(audio):
                    nonlocal pending
                    digest = original_digest(audio)
                    if pending is not None:
                        key = pending['case']
                        stable = dict(output_sha256=digest, controls=pending['controls'], fp=pending['fp'])
                        if key not in cross_role_references:
                            cross_role_references[key] = stable
                        if stable != cross_role_references[key]:
                            state['cross_role_counterexample'] = dict(
                                phase='complete_output_digest_after_validated_metadata_before_next_capture',
                                case=key, expected=cross_role_references[key], actual=stable)
                            write_json(OUT / 'wrapper-run.json', state)
                        require_complete_observation(cross_role_references[key], stable, key)
                        pending = None
                    return digest

                module.digest = cross_role_checked_digest
            if Path(source).resolve() == Path(plan['remote_adapter']['path']).resolve():
                original_factory = module.remote_class

                def bounded_remote_factory(sdk):
                    base = original_factory(sdk)
                    return screen_remote_class(base, deadline, state)

                module.remote_class = bounded_remote_factory
            return module

        controller.load = load_with_target_timeout_policy
        state['status'] = 'controller_running'
        write_json(OUT / 'wrapper-run.json', state)
        controller.run(argparse.Namespace(release=str(path)))
        require(time.monotonic() <= deadline, 'Controller cleanup exceeded root expiry; no screening acceptance')
        provisional = evaluate(provisional=True)
        require(time.monotonic() <= deadline, 'Final validation exceeded root expiry; no screening acceptance')
        state['status'] = 'complete24_screen_within_root_window_descriptive_only'
        promote_provisional_screen(provisional, state, deadline, began_monotonic)
    except BaseException as error:
        state.update(status='INCOMPLETE_failure_retained_no_retry', error_type=type(error).__name__, error=str(error))
        raise
    finally:
        completed_monotonic = time.monotonic()
        within_window = completed_monotonic <= deadline
        if state['status'] == 'complete24_screen_within_root_window_descriptive_only' and not within_window:
            state.update(status='INCOMPLETE_failure_retained_no_retry',
                         error='Final wrapper completion exceeded monotonic root expiry')
            target = OUT / 'screening-evaluation.json'
            if target.exists():
                invalid = read(target)
                invalid.update(status='INCOMPLETE_late_completion_no_eligibility', eligibility_export_valid=False)
                write_json(target, invalid)
        state.update(ended_unix=time.time(), parent_core_soft_limit_during_run=0,
                     elapsed_seconds=completed_monotonic - began_monotonic,
                     monotonic_window_completed=within_window,
                     capture_timeout_cleanup_reserve_seconds=45, SDK_run_close_evidence_reserve_seconds=10,
                     unchanged_SDK_close_timeout_seconds=5, device_install_restart_transport=False)
        write_json(OUT / 'wrapper-run.json', state)
        resource.setrlimit(resource.RLIMIT_CORE, core_limit)
    require(state['status'] == 'complete24_screen_within_root_window_descriptive_only',
            'No final eligibility after incomplete wrapper')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('check')
    commands.add_parser('evaluate')
    execute = commands.add_parser('run')
    execute.add_argument('--release', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'check':
        prep, plan, acceptance, unused = preflight()
        print(json.dumps(dict(ready=True, roles=ROLES, captures=24, paced_callbacks=10347, network_action=False)))
    elif args.command == 'evaluate':
        print(json.dumps(dict(status=evaluate()['status'])))
    else:
        run(args.release.resolve(strict=True))
