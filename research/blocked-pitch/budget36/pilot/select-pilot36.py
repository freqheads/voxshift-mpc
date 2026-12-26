"""Read completed SDK36 pilot evidence and apply its frozen selection policy."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import sys

ROOT = Path('/private/tmp/voxshift-budget36')
ROLES = ['baseline34', 'zero-final', 'aligned-final', 'nominal-final', 'consumer-exact']
EXACT = ['zero-final', 'consumer-exact']
RESEARCH = ['nominal-final', 'aligned-final']


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ident(path):
    return {'path': str(path), 'sha256': sha(path)}


def read(path):
    return json.loads(Path(path).read_text())


def identity(item, *, parent=None):
    path = Path(item['path'])
    require(path.is_file() and not path.is_symlink(), 'Missing/nonregular evidence: ' + str(path))
    if parent is not None:
        require(path.resolve().parent == parent.resolve(), 'Evidence outside capture directory')
    require(sha(path) == item['sha256'], 'Changed evidence: ' + str(path))
    return path


def select(summary_path):
    # Never process live metadata or produce a provisional winner.
    if not summary_path.exists():
        return {'status': 'not_ready_no_completed_summary', 'selection': None}
    summary = read(summary_path)
    if summary.get('status') != 'completed_all_requested_own_pairs_not_complete_production_admission' or not summary.get('finalized'):
        return {'status': 'not_ready_or_incomplete_no_selection', 'selection': None,
                'observed_status': summary.get('status'), 'observed_cells': len(summary.get('cells', [])),
                'summary': ident(summary_path)}
    require(summary.get('cleanup_passed') is True and summary.get('owned_remote_directory_removed') is True
            and summary.get('remote_closed') is True and not summary.get('retained_remote_for_review')
            and not summary.get('error') and not summary.get('cleanup_error'), 'Completion/cleanup gates incomplete')

    plan_path = ROOT / 'pilot-plan36.json'
    prep_path = ROOT / 'pilot-prepare36.json'
    acceptance_path = ROOT / 'pilot-acceptance36.json'
    plan, prep, policy = read(plan_path), read(prep_path), read(acceptance_path)
    require(summary['plan'] == ident(plan_path) and prep['plan'] == ident(plan_path), 'Plan identity mismatch')
    started_path = ROOT / 'pilot-started36.json'
    started = read(started_path)
    release_path = identity(started['release'])
    release = read(release_path)
    require(release['approved'] is True and release['owners_fresh_ACK_complete'] is True
            and release['host'] == '192.168.1.20' and release['accepts_buffered_rows_on_hard_failure'] is True,
            'Root release scope differs')
    require(release['plan_sha256'] == sha(plan_path) and release['preparation_sha256'] == sha(prep_path)
            and release['acceptance_sha256'] == sha(acceptance_path)
            and release['adapter_sha256'] == sha(ROOT / 'device36.py'), 'Released source/policy identities differ')
    require(release['created_unix'] <= started['started_unix'] <= summary['started_unix']
            <= summary['ended_unix'] <= release['expires_unix'] <= release['created_unix'] + 1500,
            'Completed run is outside the declared1500-second root window')

    # Retain the initial sandbox-denied setup in every final result. It had no
    # measured cells; this never describes the whole setup as flawless/single.
    retry_path = ROOT / 'pilot-transport-retry36.json'
    retry = read(retry_path)
    require(retry['schema'] == 'voxshift36-retained-precontact-setup-failure-v1'
            and retry['cells'] == 0 and retry['remote_commands'] == 0
            and retry['plan_changed'] is False and retry['original_summary_preserved_unchanged'] is True,
            'Retained precontact failure/retry declaration differs')
    prior_root = Path(retry['preserved_at'])
    require(prior_root.resolve() == (ROOT / 'pilot-history36/sandbox-denied-precontact').resolve(),
            'Unexpected prior setup evidence directory')
    prior_summary_path = prior_root / 'device36-pilot/summary.json'
    prior_started_path = prior_root / 'pilot-started36.json'
    prior_summary, prior_started = read(prior_summary_path), read(prior_started_path)
    require(prior_summary.get('status', '').startswith('INCOMPLETE') and not prior_summary.get('cells')
            and not prior_summary.get('remote_commands') and not prior_summary.get('owned_remote_directory')
            and not prior_summary.get('active') and prior_summary['plan'] == ident(plan_path),
            'Original setup is not the declared precontact zero-cell failure')
    require(prior_started['release'] == started['release'], 'Setup retry used a different root release')
    require(list((prior_root / 'device36-pilot').glob('*.json')) == [prior_summary_path],
            'Unexpected capture evidence in declared precontact attempt')
    precontact = {'retry_declaration': ident(retry_path), 'original_summary': ident(prior_summary_path),
                  'original_started_marker': ident(prior_started_path), 'original_status': prior_summary['status'],
                  'original_error': prior_summary.get('error'), 'cells': 0, 'remote_commands': 0,
                  'same_frozen_plan_and_release': True, 'measured_capture_retried': False}
    require(plan['role_order'] == ROLES and set(plan['libraries']) == set(ROLES), 'Frozen five roles changed')
    require(len(plan['cases']) == 4 and len({c['id'] for c in plan['cases']}) == 4, 'Four unique frozen cases required')
    require(prep['cells'] == 20 and prep['captures_if_root_released'] == 40 and summary['expected_cells'] == 20, 'Frozen20/40 counts required')
    budget = 128 / 44100
    require(policy['rate'] == 44100 and policy['block'] == 128 and policy['exact_budget_seconds'] == budget,
            'Frozen44100/128 budget changed')
    require(policy['maximum_callback_fraction'] == .8 and policy['maximum_callback_seconds'] == .8 * budget
            and policy['wall_cost_misses_required'] == 0 and policy['startup_excluded'] is False,
            'Frozen zero-miss/20percent headroom/startup policy changed')
    require(policy['all_requested_cases_required'] is True and policy['all_own_output_control_FP_pairs_required'] is True
            and policy['exact_tier'] == EXACT and policy['research_only_tier'] == RESEARCH,
            'Frozen tier/full-cohort policy changed')
    require(policy['role_selection_priority'] == EXACT + RESEARCH, 'Frozen tie priority changed')
    expected_uploads = {'probe': plan['probe'], 'guard.sh': plan['guard'],
                        **{role + '.so': plan['libraries'][role] for role in ROLES}}
    require(summary['uploaded_files'] == expected_uploads, 'Uploaded artifact identities differ from sealed plan')

    binding = read(identity(prep['source_origins']['tools_binding']))
    require(binding['pass'] is True and sys.flags.isolated and Path(sys.prefix).resolve() == Path(binding['prefix']).resolve(),
            'Use the isolated original practical35 tools interpreter')
    from dsp_lab import hosts
    from dsp_lab.provenance import toolchain
    require(toolchain() == binding['toolchain'] and sha(hosts.__file__) == binding['hosts_module']['sha256'],
            'Actual old-tools runtime binding differs')
    observer_path = identity(plan['observation_adapter'])
    spec = importlib.util.spec_from_file_location('pilot36_frozen_observer_selection', observer_path)
    observer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(observer)

    expected = {(case['id'], role) for case in plan['cases'] for role in ROLES}
    require(len(summary['cells']) == 20, 'All20 own pairs required')
    cells = {(cell['case'], cell['role']): cell for cell in summary['cells']}
    require(len(cells) == 20 and set(cells) == expected, 'Missing/duplicate/extra cell')
    results = {role: {'wall_cost_misses': 0, 'maximum_callback_wall_seconds': 0.,
                      'callback_rows': 0, 'cases': 0} for role in ROLES}
    output_hashes = {}
    capture_identities = []
    directory = summary_path.parent
    for case in plan['cases']:
        for role in ROLES:
            cell = cells[(case['id'], role)]
            require(all(cell.get(key) is True for key in ('complete_own_output_exact', 'controls_exact', 'caller_FP_exact')),
                    'Own pair/control/FP failed: ' + str((case['id'], role)))
            entries, metadata, metrics = [], [], []
            for paced in (False, True):
                tag = case['id'] + '-' + role + ('-paced' if paced else '-own-oracle')
                path = directory / (tag + '.json')
                entry = read(path)
                require(entry['tag'] == tag and entry['status'] == 'completed' and entry['returncode'] == 0
                        and not entry.get('error') and not entry.get('cleanup_error'), 'Incomplete capture: ' + tag)
                require(isinstance(entry['output_sha256'], str) and len(entry['output_sha256']) == 64
                        and all(c in '0123456789abcdef' for c in entry['output_sha256']), 'Invalid output hash')
                require(entry['argv'][1].endswith('/' + role + '.so') and entry['argv'][2:4] == ['44100', '128']
                        and entry['argv'][-2:] == [str(int(paced)), str(int(paced))], 'Capture argv policy differs')
                meta = read(identity(entry['metadata.json'], parent=directory))
                for name in ('stderr.log', 'process.pid'):
                    identity(entry[name], parent=directory)
                observed = observer.observation(meta, case, paced)
                require(observed == entry['metrics'], 'Frozen observation metrics differ')
                capture_identities.append(ident(path))
                entries.append(entry);metadata.append(meta);metrics.append(observed)
            require(entries[0]['output_sha256'] == entries[1]['output_sha256'], 'Own output hashes differ')
            require(metadata[0]['controls'] == metadata[1]['controls']
                    and metadata[0]['fp_environment'] == metadata[1]['fp_environment'], 'Own controls/FP differ')
            require(cell['metrics'] == metrics[1], 'Summary paced metrics differ from validated metadata')
            wall = metrics[1]['operation_cost']
            maximum, misses = wall['maximum_seconds'], wall['misses_ge_exact_budget']
            require(math.isfinite(maximum) and maximum > 0 and isinstance(misses, int) and misses >= 0,
                    'Invalid wall callback metrics')
            row = results[role]
            row['wall_cost_misses'] += misses
            row['maximum_callback_wall_seconds'] = max(row['maximum_callback_wall_seconds'], maximum)
            row['callback_rows'] += metrics[1]['callback_rows'];row['cases'] += 1
            output_hashes[(case['id'], role)] = entries[1]['output_sha256']

    cross_role = {}
    for role in EXACT:
        mismatches = [case['id'] for case in plan['cases']
                      if output_hashes[(case['id'], role)] != output_hashes[(case['id'], 'baseline34')]]
        cross_role[role] = {'all_four_A55_outputs_match_baseline34': not mismatches,
                            'mismatching_cases': mismatches}
    for role, row in results.items():
        row['observed_maximum_headroom_fraction'] = 1 - row['maximum_callback_wall_seconds'] / budget
        row['performance_eligible'] = row['wall_cost_misses'] == 0 and row['maximum_callback_wall_seconds'] <= policy['maximum_callback_seconds']
        row['exact_tier_eligible'] = role in EXACT and row['performance_eligible'] and cross_role[role]['all_four_A55_outputs_match_baseline34']
        row['research_only_eligible'] = role in RESEARCH and row['performance_eligible']
    exact = [role for role in EXACT if results[role]['exact_tier_eligible']]
    research = [role for role in RESEARCH if results[role]['research_only_eligible']]
    choose = lambda roles: min(roles, key=lambda role: (results[role]['maximum_callback_wall_seconds'], policy['role_selection_priority'].index(role)))
    if exact:
        selection = {'role': choose(exact), 'kind': 'finite_pilot_exact_output_tier_winner'}
    elif research:
        selection = {'role': choose(research), 'kind': 'performance_only_research_lead_not_production'}
    else:
        selection = None
    return {'status': 'completed_evidence_validated_selection_evaluated',
            'summary': ident(summary_path), 'plan': ident(plan_path), 'preparation': ident(prep_path),
            'acceptance': ident(acceptance_path), 'root_release': ident(release_path),
            'started_marker': ident(started_path), 'retained_precontact_setup_failure': precontact,
            'selector': ident(Path(__file__)), 'cells_validated': 20, 'captures_validated': 40,
            'exact_callback_budget_seconds': budget, 'roles': results,
            'A55_cross_role_output_hash_gates': cross_role, 'selection': selection,
            'capture_entry_identities': capture_identities,
            'limits': ['Finite standalone synthetic pilot only; no universal deadline, actual-app/xrun, physical-latency, listening or default-promotion claim.',
                       'Output equality uses controller-recorded SHA256 of complete unfitted outputs; raw PCM was intentionally not retained and is not rehashed by this selector.',
                       'Cadence observations remain in complete metadata; frozen selection criteria are callback wall-cost zero misses and observed maximum20percent headroom.']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--summary', type=Path, default=ROOT / 'device36-pilot/summary.json')
    args = parser.parse_args()
    try:
        result = select(args.summary)
    except Exception as error:
        print(json.dumps({'status': 'evidence_gate_failed_no_selection', 'selection': None,
                          'error': repr(error)}, indent=2))
        raise SystemExit(1)
    print(json.dumps(result, indent=2))
