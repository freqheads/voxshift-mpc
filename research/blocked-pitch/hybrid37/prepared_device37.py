"""Thin prepared37 SDK diagnostic adapter; only root may release device run.

The retained Budget36 controller is imported unchanged. ROOT is its sole
configuration override. This adapter owns prospective case/acceptance policy,
source bindings and offline cross-role evidence validation, not SSH/process I/O.
"""
from pathlib import Path
import argparse
from collections import Counter
import importlib.util
import json
import math
import os
import sys
import time

from dsp_lab import hosts
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path('/private/tmp/voxshift-hybrid37/prepared-device37')
ROLES = ['reference37', 'prepared37']
ORIGINAL = ['primary-continuous20', 'primary-silence60',
            'secondary-continuous20', 'secondary-silence60']
SUPPLEMENT = 'supplementary-65-continuous20'
SCOPE = 'voxshift-prepared37-two-role-five-case-sdk-diagnostic'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_text())


def ident(path):
    path = Path(path)
    require(path.is_file(), 'Missing bound file: ' + str(path))
    return {'path': str(path), 'sha256': sha256(path)}


def checked(item, parent=None):
    path = Path(item['path'])
    require(ident(path) == {key: item[key] for key in ('path', 'sha256')}, 'Changed bound file: ' + str(path))
    if parent is not None:
        require(not path.is_symlink() and path.resolve().parent == parent.resolve(), 'Nonregular evidence or evidence outside owned capture directory')
    return path


def policy():
    prep, plan, acceptance = (read(ROOT / name) for name in
                             ('pilot-prepare36.json', 'pilot-plan36.json', 'pilot-acceptance36.json'))
    require(prep['schema'] == 'voxshift-prepared37-offline-device-preparation-v1' and prep['ready'] is True,
            'Current derived preparation required')
    require(prep['plan'] == ident(ROOT / 'pilot-plan36.json') and
            prep['acceptance'] == ident(ROOT / 'pilot-acceptance36.json') and
            acceptance['plan'] == prep['plan'], 'Plan/acceptance identity mismatch')
    require(plan['role_order'] == ROLES and list(plan['libraries']) == ROLES, 'Exact two roles required')
    require([case['id'] for case in plan['cases']] == ORIGINAL + [SUPPLEMENT], 'Declared original4+supplement grid required')
    prior = read(checked(prep['inherited_transport_preparation']))
    old_plan = read(checked(prior['plan']))
    require(plan['cases'][:4] == old_plan['cases'], 'Original four cases changed')
    supplement = dict(plan['cases'][4])
    digest = supplement.pop('generated_input_sha256')
    expected = dict(old_plan['cases'][0]);expected.pop('generated_input_sha256')
    expected.update(id=SUPPLEMENT, hz=65.)
    require(supplement == expected and isinstance(digest, str) and len(digest) == 64, 'Prospective65Hz recipe changed')
    budget = 128 / 44100
    require(acceptance['rate'] == 44100 and acceptance['block'] == 128 and
            acceptance['exact_budget_seconds'] == budget and acceptance['maximum_callback_fraction'] == .8 and
            acceptance['maximum_callback_seconds'] == .8 * budget and acceptance['wall_cost_misses_required'] == 0 and
            acceptance['startup_excluded'] is False and acceptance['fit'] == 'none', 'Zero-miss/headroom/startup policy changed')
    require(all(acceptance[key] is True for key in ('all_requested_cases_required',
                'all_own_output_control_FP_pairs_required', 'all_cross_role_complete_output_hashes_required',
                'cross_role_controls_and_FP_required')), 'Complete own/cross-role gates required')
    require(acceptance['cells'] == prep['cells'] == 10 and acceptance['captures'] == prep['captures_if_root_released'] == 20,
            'Ten cells/twenty captures required')
    require(acceptance['original_paced_callbacks_per_role'] == 57886 and
            acceptance['supplementary_paced_callbacks_per_role'] == 6891 and
            acceptance['paced_callbacks_per_role'] == 64777, 'All original and supplemental callback rows required')
    return prep, plan, acceptance


def preflight():
    require(sys.flags.isolated and not sys.flags.optimize and not os.environ.get('MPC_SSH_BIN'),
            'Use isolated nonoptimized bound tools; no SSH override')
    prep, plan, acceptance = policy()
    require(prep['controller_ROOT_override'] == str(ROOT) and prep['maximum_root_window_seconds'] == 900,
            'Exact owned ROOT and fifteen-minute bound required')
    require(prep['wrapper'] == ident(__file__), 'Prepared wrapper changed')
    for item in [*prep['frozen_inputs'], prep['controller'], prep['guard'], prep['probe_build'],
                 plan['probe'], *plan['libraries'].values()]:
        checked(item)
    probe_build = read(ROOT / 'probe37-build.json')
    require(probe_build['returncode'] == 0 and probe_build['temporary_compiler_cache_removed'] is True and
            probe_build['little_endian_AArch64_ELF'] is True and probe_build['binary'] == plan['probe'],
            'Actual rebuilt original-source A55 probe required')
    checked(probe_build['depfile'])
    binding = read(checked(prep['source_origins']['tools_binding']))
    require(binding['pass'] is True and toolchain() == prep['tools'] == binding['toolchain'] and
            Path(sys.prefix).resolve() == Path(binding['prefix']).resolve() and
            Path(sys.executable).resolve() == Path(binding['interpreter']['path']).resolve() and
            sha256(sys.executable) == binding['interpreter']['sha256'] and
            sha256(hosts.__file__) == binding['hosts_module']['sha256'], 'Genuine original tools binding required')
    controller_path = checked(prep['controller'])
    spec = importlib.util.spec_from_file_location('prepared37_unchanged_budget36_controller', controller_path)
    controller = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(controller)
    require(Path(controller.__file__).resolve() == controller_path.resolve(), 'Controller file identity changed')
    controller.ROOT = ROOT  # Explicit sole controller configuration override.
    require(controller.ROOT == ROOT and sha256(controller.__file__) == prep['controller']['sha256'],
            'Unchanged controller plus explicit ROOT override required')
    remote_adapter = controller.load(Path(plan['remote_adapter']['path']), 'prepared37_sdk_source_preflight_only')
    require(remote_adapter.sdk_python_dependencies(Path(plan['sdk'])) == prep['sdk_python_files'], 'Original SDK files changed')
    return prep, plan, acceptance, controller


def release(path, prep, *, fresh):
    grant = read(path)
    require(grant['approved'] is True and grant['owners_fresh_ACK_complete'] is True and
            grant['host'] == '192.168.1.20' and grant['accepts_buffered_rows_on_hard_failure'] is True,
            'Root release/fresh owner ACKs/probe limitation required')
    require(grant['plan_sha256'] == sha256(ROOT / 'pilot-plan36.json') and
            grant['preparation_sha256'] == sha256(ROOT / 'pilot-prepare36.json') and
            grant['acceptance_sha256'] == sha256(ROOT / 'pilot-acceptance36.json') and
            grant['adapter_sha256'] == prep['controller']['sha256'] and
            grant['prepared_adapter_sha256'] == sha256(__file__) and
            grant['controller_ROOT_override'] == str(ROOT) and grant['scope'] == SCOPE,
            'Exact new plan/preparation/acceptance/controller/wrapper/ROOT release required')
    start, end = grant['created_unix'], grant['expires_unix']
    require(all(type(x) in (int, float) and math.isfinite(x) for x in (start, end)) and
            start < end <= start + 900, 'Finite root window at most900seconds required')
    acknowledgements = grant['owner_ACK_records']
    require(isinstance(acknowledgements, list) and len(acknowledgements) == 3 and
            len({item['thread_id'] for item in acknowledgements}) == 3, 'Three distinct exact owner ACK records required')
    for item in acknowledgements:
        require(isinstance(item['thread_id'], str) and item['thread_id'] and item['ready'] is True and
                isinstance(item['message'], str) and item['message'] and
                type(item['received_unix']) in (int, float) and math.isfinite(item['received_unix']) and
                start - 900 <= item['received_unix'] <= start,
                'Fresh owner ACK thread/message/time must be bound by root release')
    if fresh:
        require(start <= time.time() < end, 'Root release is not currently valid')
    return grant


def evaluate():
    # Selection is offline, but still uses the genuine bound transport tools
    # and frozen controller/observer sources rather than unverified imports.
    prep, plan, acceptance, controller = preflight()
    output = ROOT / 'device36-pilot'
    summary_path = output / 'summary.json'
    if not summary_path.exists():
        return {'status': 'not_ready_no_device_summary', 'finite_diagnostic_gate_passed': False,
                'full_workload_qualified': False, 'selection': None}
    summary = read(summary_path)
    if summary.get('status') != 'completed_all_requested_own_pairs_not_complete_production_admission' or not summary.get('finalized'):
        return {'status': 'incomplete_no_performance_acceptance', 'summary': ident(summary_path),
                'observed_status': summary.get('status'), 'finite_diagnostic_gate_passed': False,
                'full_workload_qualified': False, 'selection': None}
    require(summary['cleanup_passed'] is True and summary['owned_remote_directory_removed'] is True and
            summary['remote_closed'] is True and not summary.get('retained_remote_for_review') and
            not summary.get('error') and not summary.get('cleanup_error'), 'All cleanup gates required')
    require(summary['plan'] == prep['plan'] and summary['expected_cells'] == 10, 'Completed plan/cell count differs')
    started = read(ROOT / 'pilot-started36.json')
    grant_path = checked(started['release'])
    grant = release(grant_path, prep, fresh=False)
    require(grant['created_unix'] <= started['started_unix'] < grant['expires_unix'], 'Start outside released window')
    require(started['started_unix'] <= summary['started_unix'] <= summary['ended_unix'] <= grant['expires_unix'],
            'Completed diagnostic exceeded the released900second window; no acceptance')
    observer = controller.load(checked(plan['observation_adapter']), 'prepared37_unchanged_observation')
    expected_cells = {(case['id'], role) for case in plan['cases'] for role in ROLES}
    cells = {(cell['case'], cell['role']): cell for cell in summary['cells']}
    require(len(summary['cells']) == len(cells) == 10 and set(cells) == expected_cells, 'Missing/extra/duplicate cell')
    expected_uploads = {'probe': plan['probe'], 'guard.sh': plan['guard'],
                        **{role + '.so': plan['libraries'][role] for role in ROLES}}
    require(summary['uploaded_files'] == expected_uploads, 'Uploaded identities differ')
    entries, metadata, result_rows, capture_ids = {}, {}, {}, []
    for role in ROLES:
        result_rows[role] = {'cases': 0, 'callback_rows': 0, 'original_callback_rows': 0,
            'supplementary_callback_rows': 0, 'wall_cost_misses': 0, 'maximum_callback_wall_seconds': 0.,
            'arrival_deadline_misses': 0, 'completion_deadline_misses': 0, 'cpu_start_counts': Counter(), 'cpu_migrations': 0}
    for case in plan['cases']:
        for role in ROLES:
            cell = cells[(case['id'], role)]
            require(all(cell[key] is True for key in ('complete_own_output_exact', 'controls_exact', 'caller_FP_exact')),
                    'Original own output/control/FP gate failed')
            observed_metrics = []
            for paced in (False, True):
                tag = case['id'] + '-' + role + ('-paced' if paced else '-own-oracle')
                path = output / (tag + '.json');entry = read(path)
                require(entry['tag'] == tag and entry['status'] == 'completed' and entry['returncode'] == 0 and
                        not entry.get('error') and not entry.get('cleanup_error'), 'Incomplete capture: ' + tag)
                require(grant['created_unix'] <= entry['started_unix'] <= entry['ended_unix'] <= grant['expires_unix'],
                        'Capture outside released window; no acceptance: ' + tag)
                require(entry['argv'][1].endswith('/' + role + '.so') and entry['argv'][2:4] == ['44100', '128'] and
                        entry['argv'][-2:] == [str(int(paced))] * 2, 'Capture argv differs')
                digest = entry['output_sha256']
                require(isinstance(digest, str) and len(digest) == 64 and all(c in '0123456789abcdef' for c in digest), 'Invalid full-output SHA256')
                meta = read(checked(entry['metadata.json'], output))
                for name in ('stderr.log', 'process.pid'):
                    checked(entry[name], output)
                observed = observer.observation(meta, case, paced)
                require(observed == entry['metrics'], 'Original observation validation differs')
                entries[(case['id'], role, paced)] = entry
                metadata[(case['id'], role, paced)] = meta
                observed_metrics.append(observed);capture_ids.append(ident(path))
            a, b = (metadata[(case['id'], role, paced)] for paced in (False, True))
            require(entries[(case['id'], role, False)]['output_sha256'] == entries[(case['id'], role, True)]['output_sha256'] and
                    a['controls'] == b['controls'] and a['fp_environment'] == b['fp_environment'], 'Original own pair differs')
            require(cell['metrics'] == observed_metrics[1], 'Summary metrics differ')
            row = result_rows[role];metrics = observed_metrics[1]
            row['cases'] += 1;row['callback_rows'] += metrics['callback_rows']
            row['supplementary_callback_rows' if case['id'] == SUPPLEMENT else 'original_callback_rows'] += metrics['callback_rows']
            row['wall_cost_misses'] += metrics['operation_cost']['misses_ge_exact_budget']
            row['maximum_callback_wall_seconds'] = max(row['maximum_callback_wall_seconds'], metrics['operation_cost']['maximum_seconds'])
            row['arrival_deadline_misses'] += metrics['cadence']['arrival_deadline_misses']
            row['completion_deadline_misses'] += metrics['cadence']['completion_deadline_misses']
            row['cpu_start_counts'].update(str(int(sample[2])) for sample in b['rows'])
            row['cpu_migrations'] += sum(sample[2] != sample[3] for sample in b['rows'])
    cross = []
    for case in plan['cases']:
        keys = [(case['id'], role, paced) for role in ROLES for paced in (False, True)]
        views = [metadata[key] for key in keys]
        cross.append({'case': case['id'], 'complete_four_output_hashes_exact': len({entries[key]['output_sha256'] for key in keys}) == 1,
            'controls_exact': all(view['controls'] == views[0]['controls'] for view in views),
            'caller_FP_exact': all(view['fp_environment'] == views[0]['fp_environment'] for view in views),
            'output_hashes': {role + ('-paced' if paced else '-own-oracle'): entries[(case['id'], role, paced)]['output_sha256']
                              for role in ROLES for paced in (False, True)}})
    cross_passed = all(all(row[key] is True for key in ('complete_four_output_hashes_exact', 'controls_exact', 'caller_FP_exact')) for row in cross)
    for row in result_rows.values():
        require(row['cases'] == 5 and row['callback_rows'] == 64777 and row['original_callback_rows'] == 57886 and
                row['supplementary_callback_rows'] == 6891, 'An original or supplemental callback was omitted')
        row['cpu_start_counts'] = dict(row['cpu_start_counts'])
        # No eligibility result exists until every own/cross-role signal gate passes.
        row['performance_eligible'] = (row['wall_cost_misses'] == 0 and
            row['maximum_callback_wall_seconds'] <= acceptance['maximum_callback_seconds']) if cross_passed else None
        row['observed_maximum_headroom_fraction'] = 1 - row['maximum_callback_wall_seconds'] / acceptance['exact_budget_seconds']
    passed = cross_passed and result_rows['prepared37']['performance_eligible'] is True
    return {'schema': 'voxshift-prepared37-finite-device-diagnostic-result-v1', 'status': 'completed_evidence_validated',
        'summary': ident(summary_path), 'plan': prep['plan'], 'preparation': ident(ROOT / 'pilot-prepare36.json'),
        'acceptance': prep['acceptance'], 'release': ident(grant_path), 'evaluator': ident(__file__),
        'own_pairs_validated': 10, 'captures_validated': 20, 'cross_role_full_output_gates': cross,
        'all_cross_role_signal_gates_passed_before_performance_scoring': cross_passed,
        'roles': result_rows, 'finite_diagnostic_gate_passed': passed,
        'selection': 'prepared37_finite_diagnostic_gate_only' if passed else None,
        'full_workload_qualified': False, 'capture_entry_identities': capture_ids,
        'limits': ['All startup, continuous, silence and reentry callbacks included; no fitted gain/time/phase/polarity.',
            'Finite standalone SDK synthetic diagnostic; no installed-app/xrun, universal deadline, sound/listening, physical-delay or default qualification.',
            'Output equality validates controller-recorded SHA256 of full unfitted output. Raw generated audio is intentionally disposable.',
            'Endpoint CPU placement is observed, not controlled; unequal placement prevents a causal speedup claim.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('check');sub.add_parser('select')
    run = sub.add_parser('run');run.add_argument('--release', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'check':
        prep, plan, acceptance, controller = preflight()
        print(json.dumps({'ready_offline': True, 'device_action': False, 'root_release_required': True,
                          'preparation': ident(ROOT / 'pilot-prepare36.json'), 'controller_ROOT_override': str(controller.ROOT)}))
    elif args.command == 'select':
        result = evaluate();print(json.dumps(result, indent=2))
    else:
        prep, plan, acceptance, controller = preflight()
        release(args.release, prep, fresh=True)
        try:
            controller.run(args)
        finally:
            try:
                result = evaluate()
            except BaseException as error:
                write_json(ROOT / 'prepared-diagnostic37.json', {
                    'status': 'evidence_gate_failed_no_acceptance', 'error': repr(error),
                    'finite_diagnostic_gate_passed': False, 'full_workload_qualified': False, 'selection': None})
                raise
            else:
                write_json(ROOT / 'prepared-diagnostic37.json', result)


if __name__ == '__main__':
    main()
