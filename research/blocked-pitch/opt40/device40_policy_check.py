"""Offline Opt40 device-policy controls; no subprocess, socket or device use.

The existing policy is imported unchanged. All controller/transport artifacts
are owned synthetic fixtures or unittest mocks. This is not a probe execution.
"""
from pathlib import Path
import argparse
import copy
from collections import Counter
import importlib.util
import json
import resource
import socket
import subprocess
import sys
import types
import unittest
from unittest import mock

import numpy as np
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace

REPO = Path(__file__).resolve().parents[3]
SOURCE = Path(__file__).with_name('device40.py')
OWNERS = {'01a28c82-ff32-7571-812d-45ac422e0238',
          '01a2966d-d544-7de2-a4e9-bc352d0717fd',
          '01a2ab54-debf-7872-bf62-f31d97d0b56b'}
CHECKS = []
WORKSPACES = []
POLICY = None


def case_fixture(name='policy-case', frames=256):
    return dict(id=name, frames=frames, controls=dict(Output=0, Pitch=12,
        Formant=-12, Link=0, Mode=0, Drive=0, Mix=100, Bypass=0))


def metadata(case, paced):
    fp = dict(rounding=0, round_to_nearest=True, fpcr_available=True,
              fpcr_hex='0000000000000000')
    controls = [float(np.float32(2 / 3)), 1., 0., 0., 0., 0., 1., 0.]
    return dict(schema='voxshift-practical35-native-lifecycle-probe-v1',
        status='completed', paced=paced, elapsed_idles_enabled=paced, in_place=True,
        controls=[dict(where='prepared', callback=0, normalized=list(controls)),
                  dict(where='complete', callback=case['frames'] // 128, normalized=list(controls))],
        fp_environment=dict(setup=copy.deepcopy(fp), prepared=copy.deepcopy(fp),
                            complete=copy.deepcopy(fp), all_callback_caller_FP_preserved=True))


class PolicyControls(unittest.TestCase):
    def setUp(self):
        self.context = audio_workspace()
        self.scratch = self.context.__enter__()
        WORKSPACES.append(self.scratch)
        self.root = self.scratch / 'owned-fixture-root'
        self.root.mkdir()
        self.out = self.scratch / 'owned-fixture-results'
        self.out.mkdir()
        self.controller_path = self.root / 'fake-controller.py'
        self.controller_path.write_text('# Nonexecuted owned source identity fixture.\n' +
                                        "assert grant['owners_fresh_ACK_complete']is True\n")
        for name in ['pilot-plan36.json', 'pilot-prepare36.json', 'pilot-acceptance36.json']:
            (self.root / name).write_text('{}\n')
        self.prep = dict(controller=POLICY.ident(self.controller_path))
        self.grant = dict(approved=True, owners_fresh_ACK_complete=True,
            host='192.168.1.20', accepts_buffered_rows_on_hard_failure=True,
            scope=POLICY.SCOPE, controller_ROOT_override=str(self.root),
            plan_sha256=sha256(self.root / 'pilot-plan36.json'),
            preparation_sha256=sha256(self.root / 'pilot-prepare36.json'),
            acceptance_sha256=sha256(self.root / 'pilot-acceptance36.json'),
            adapter_sha256=sha256(self.controller_path), device40_adapter_sha256=sha256(SOURCE),
            created_unix=1000., expires_unix=1300., owner_ACK_records=[
                dict(thread_id=value, ready=True, message='Owned synthetic ACK fixture', received_unix=999.)
                for value in sorted(OWNERS)])
        self.release_path = self.root / 'fake-release.json'
        self.release_path.write_text(json.dumps(self.grant))

    def tearDown(self):
        self.context.__exit__(None, None, None)

    def positive(self, name, function):
        result = function()
        CHECKS.append(dict(control=name, expected='accept', observed='accept'))
        return result

    def rejection(self, name, function, error_type=ValueError):
        with self.assertRaises(error_type) as error:
            function()
        CHECKS.append(dict(control=name, expected='reject', observed='reject', error=str(error.exception)))

    def release_call(self, grant=None, now=1001.):
        self.release_path.write_text(json.dumps(self.grant if grant is None else grant))
        with mock.patch.object(POLICY, 'ROOT', self.root), mock.patch.object(POLICY.time, 'time', return_value=now):
            return POLICY.release(self.release_path, self.prep, fresh=True)

    def test_release_owner_expiry_and_source_controls(self):
        self.assertEqual(POLICY.OWNERS, OWNERS)
        self.positive('exact-authorized-owner-set', self.release_call)
        for label, edit in [
            ('unauthorized-owner', lambda g: g['owner_ACK_records'][0].update(thread_id='arbitrary-owner')),
            ('duplicate-owner', lambda g: g['owner_ACK_records'][0].update(thread_id=g['owner_ACK_records'][1]['thread_id'])),
            ('window-over300', lambda g: g.update(expires_unix=1300.001)),
            ('nonfinite-expiry', lambda g: g.update(expires_unix=float('inf'))),
            ('stale-owner-ack', lambda g: g['owner_ACK_records'][0].update(received_unix=99.)),
            ('changed-wrapper-hash', lambda g: g.update(device40_adapter_sha256='0' * 64)),
        ]:
            value = copy.deepcopy(self.grant)
            edit(value)
            self.rejection(label, lambda value=value: self.release_call(value))
        self.rejection('expired-release', lambda: self.release_call(now=1300.))
        self.controller_path.write_text('# Edited OWNED fixture, never production source.\n')
        self.rejection('edited-controller-source', self.release_call)

    def test_optimization_rejected_before_file_or_transport_use(self):
        fake_sys = types.SimpleNamespace(flags=types.SimpleNamespace(isolated=1, optimize=1),
                                         dont_write_bytecode=True)
        with mock.patch.object(POLICY, 'sys', fake_sys), mock.patch.object(POLICY, 'read', side_effect=AssertionError('File read before optimization rejection')):
            self.rejection('optimized-python', POLICY.preflight)

    def readiness_fixture(self):
        """Synthetic receipts only: never read or amend real coordination data."""
        derived = self.root / 'fake-derived-controller.py'
        derived.write_text(self.controller_path.read_text().replace(
            POLICY.ORIGINAL_PREDICATE, POLICY.READINESS_PREDICATE, 1))
        self.prep['root_readiness_controller'] = POLICY.ident(derived)
        proof = self.root / 'fake-derivation.json'
        write_json(proof, dict(original=self.prep['controller'], derived=POLICY.ident(derived),
            replacement_count=1, old_predicate=POLICY.ORIGINAL_PREDICATE,
            new_predicate=POLICY.READINESS_PREDICATE))
        self.prep['root_readiness_derivation'] = POLICY.ident(proof)
        grant = copy.deepcopy(self.grant)
        grant.update(owners_fresh_ACK_complete=False, coordination_mode=POLICY.READINESS_MODE,
                     root_device_readiness_accepted=True,
                     adapter_sha256=sha256(derived),
                     owner_ACK_records=[a for a in grant['owner_ACK_records'] if a['thread_id'] != POLICY.UI_OWNER],
                     root_readiness_decision=dict(accepted=True, reason='OFFLINE synthetic explicit root decision', decided_unix=999.))
        idle_path = self.root / 'fake-ui-idle.json'
        readiness_path = self.root / 'fake-root-readiness.json'
        idle = dict(schema='voxshift-opt40-ui-idle-readiness-v1', thread_id=POLICY.UI_OWNER,
                    ack_received=False, completed_empty_replies=3, metadata_idle=True,
                    tool_actions_observed=0, observed_unix=999., metadata=dict(
                        thread=dict(id=POLICY.UI_OWNER, status=dict(type='idle')),
                        turns=[dict(status='completed', error=None, commandOrToolActions=[],
                                    publicMessages=[dict(text='')]) for unused in range(3)]))
        readiness = dict(schema='voxshift-opt40-root-device-readiness-v1',
                         owners_fresh_ACK_complete=False, root_device_readiness_accepted=True,
                         coordination_mode=POLICY.READINESS_MODE,
                         owner_ACK_records=copy.deepcopy(grant['owner_ACK_records']),
                         root_readiness_decision=copy.deepcopy(grant['root_readiness_decision']),
                         ui_idle_record_path=str(idle_path))
        return grant, idle_path, idle, readiness_path, readiness

    def readiness_call(self, edit=None):
        grant, idle_path, idle, readiness_path, readiness = self.readiness_fixture()
        if edit is not None:
            edit(grant, idle, readiness)
        write_json(idle_path, idle)
        write_json(readiness_path, readiness)
        grant.update(ui_idle_record=POLICY.ident(idle_path), root_readiness_record=POLICY.ident(readiness_path))
        return self.release_call(grant)

    def test_explicit_two_actual_ack_readiness_mode(self):
        self.assertEqual(POLICY.UI_OWNER, '01a2966d-d544-7de2-a4e9-bc352d0717fd')
        self.assertEqual(POLICY.READINESS_MODE, 'root_readiness_two_acks_ui_idle')
        accepted = self.positive('two-actual-acks-ui-idle-root-decision', self.readiness_call)
        self.assertFalse(accepted['owners_fresh_ACK_complete'])
        self.assertEqual({a['thread_id'] for a in accepted['owner_ACK_records']}, OWNERS - {POLICY.UI_OWNER})
        self.assertEqual(POLICY.selected_controller_binding(self.prep, accepted), self.prep['root_readiness_controller'])
        self.assertEqual(POLICY.selected_controller_binding(self.prep, self.grant), self.prep['controller'])
        negatives = [
            ('fake-ui-ack-in-fallback', lambda g, i, r: g['owner_ACK_records'].append(copy.deepcopy(self.grant['owner_ACK_records'][1]))),
            ('wrong-actual-ack-id', lambda g, i, r: g['owner_ACK_records'][0].update(thread_id='unauthorized-owner')),
            ('fallback-missing-mode', lambda g, i, r: g.pop('coordination_mode')),
            ('root-readiness-not-accepted', lambda g, i, r: g.update(root_device_readiness_accepted=False)),
            ('stale-root-decision', lambda g, i, r: g['root_readiness_decision'].update(decided_unix=99.)),
            ('stale-ui-idle-receipt', lambda g, i, r: i.update(observed_unix=99.)),
            ('idle-receipt-wrong-owner', lambda g, i, r: i.update(thread_id='different-owner')),
            ('invented-ui-ack-flag', lambda g, i, r: i.update(ack_received=True)),
            ('missing-ui-metadata', lambda g, i, r: i.pop('metadata')),
            ('raw-ui-not-idle', lambda g, i, r: i['metadata']['thread'].update(status=dict(type='running'))),
            ('raw-ui-tool-action', lambda g, i, r: i['metadata']['turns'][0].update(commandOrToolActions=['fake-action'])),
            ('raw-ui-message-not-empty', lambda g, i, r: i['metadata']['turns'][0]['publicMessages'][0].update(text='not empty')),
            ('root-record-decision-mismatch', lambda g, i, r: r['root_readiness_decision'].update(reason='different decision')),
        ]
        for label, edit in negatives:
            self.rejection(label, lambda edit=edit: self.readiness_call(edit), (ValueError, KeyError))

    def test_one_predicate_controller_derivation(self):
        self.assertEqual(POLICY.ORIGINAL_PREDICATE, "grant['owners_fresh_ACK_complete']is True")
        self.assertEqual(POLICY.READINESS_PREDICATE, "grant['root_device_readiness_accepted']is True")
        self.readiness_fixture()
        self.positive('exact-one-predicate-controller-derivation', lambda: POLICY.validate_controller_derivation(self.prep))
        path = Path(self.prep['root_readiness_controller']['path'])
        path.write_text(path.read_text() + '# An extra OWNED fixture edit.\n')
        self.prep['root_readiness_controller'] = POLICY.ident(path)
        proof = Path(self.prep['root_readiness_derivation']['path'])
        value = json.loads(proof.read_text())
        value['derived'] = self.prep['root_readiness_controller']
        write_json(proof, value)
        self.prep['root_readiness_derivation'] = POLICY.ident(proof)
        self.rejection('extra-derived-controller-edit', lambda: POLICY.validate_controller_derivation(self.prep))

    def test_actual_prepared_controller_derivation_read_only(self):
        prep = json.loads((POLICY.ROOT / 'pilot-prepare36.json').read_text())
        self.positive('actual-prepared-controller-one-predicate-proof', lambda: POLICY.validate_controller_derivation(prep))

    def test_exact_control_fp_schema_and_checkpoint_controls(self):
        case = case_fixture()
        valid = metadata(case, True)
        self.positive('valid-exact-observation', lambda: POLICY.exact_observation_contract(valid, case, True))
        edits = [
            ('wrong-schema', lambda m: m.update(schema='wrong-schema')),
            ('wrong-pacing', lambda m: m.update(paced=False)),
            ('wrong-checkpoint', lambda m: m['controls'][1].update(callback=1)),
            ('one-ulp-control-change', lambda m: m['controls'][0]['normalized'].__setitem__(1, float(np.nextafter(np.float32(1), np.float32(0))))),
            ('changed-fp-snapshot', lambda m: m['fp_environment']['complete'].update(fpcr_hex='0000000001000000')),
            ('caller-fp-not-preserved', lambda m: m['fp_environment'].update(all_callback_caller_FP_preserved=False)),
        ]
        for label, edit in edits:
            changed = copy.deepcopy(valid)
            edit(changed)
            self.rejection(label, lambda changed=changed: POLICY.exact_observation_contract(changed, case, True))

    def test_complete_output_digest_control_and_fp_equality(self):
        valid = metadata(case_fixture(), False)
        expected = dict(output_sha256='a' * 64, controls=valid['controls'], fp=valid['fp_environment'])
        self.positive('same-complete-observation', lambda: POLICY.require_complete_observation(expected, copy.deepcopy(expected), 'fixture'))
        for key, value in [('output_sha256', 'b' * 64), ('controls', []), ('fp', {})]:
            changed = copy.deepcopy(expected)
            changed[key] = value
            self.rejection('corrupt-complete-' + key, lambda changed=changed: POLICY.require_complete_observation(expected, changed, 'fixture'))

    def good_wrapper(self):
        return dict(status='complete24_screen_within_root_window_descriptive_only',
            monotonic_window_completed=True, elapsed_seconds=299., started_unix=1000.5,
            ended_unix=1299.5, release=POLICY.ident(self.release_path),
            final_screen_export_observed_inside_monotonic_window=True)

    def test_provisional_and_late_receipts_cannot_export_eligibility(self):
        valid = self.good_wrapper()
        self.positive('successful-bounded-wrapper', lambda: POLICY.require_successful_wrapper(valid, self.grant))
        for label, edit in [
            ('provisional-wrapper', lambda w: w.update(status='provisional_no_eligibility')),
            ('failed-wrapper', lambda w: w.update(status='INCOMPLETE_failure_retained_no_retry')),
            ('monotonic-window-not-completed', lambda w: w.update(monotonic_window_completed=False)),
            ('final-export-not-within-window', lambda w: w.update(final_screen_export_observed_inside_monotonic_window=False)),
            ('monotonic-window-over300', lambda w: w.update(elapsed_seconds=300.001)),
            ('nonfinite-wrapper-elapsed', lambda w: w.update(elapsed_seconds=float('nan'))),
            ('wrapper-after-root-expiry', lambda w: w.update(ended_unix=1300.001)),
        ]:
            changed = copy.deepcopy(valid)
            edit(changed)
            self.rejection(label, lambda changed=changed: POLICY.require_successful_wrapper(changed, self.grant))

    def test_remaining_timeout_clamp_and_expiry(self):
        class NoNetworkRemote:
            def __init__(self):
                self.calls = []

            def run(self, script, stdin=None, timeout=60):
                self.calls.append(dict(script=script, stdin=stdin, timeout=timeout))
                return 0, b'offline-fixture', ''

        state = dict(SDK_timeout_delegations=[])
        remote = POLICY.screen_remote_class(NoNetworkRemote, 100., state)()
        with mock.patch.object(POLICY.time, 'monotonic', return_value=70.):
            self.positive('timeout-clamped-to-reserve', lambda: remote.run('OFFLINE', stdin=b'x', timeout=60))
            self.assertEqual(remote.calls[-1]['timeout'], 20.)
            self.positive('shorter-caller-timeout-preserved', lambda: remote.run('OFFLINE', timeout=5))
            self.assertEqual(remote.calls[-1]['timeout'], 5.)
        count = len(remote.calls)
        with mock.patch.object(POLICY.time, 'monotonic', return_value=90.):
            self.rejection('no-remote-call-after-reserve', lambda: remote.run('OFFLINE', timeout=60))
        with mock.patch.object(POLICY.time, 'monotonic', return_value=70.):
            for timeout in [0, -1, float('inf'), float('nan')]:
                self.rejection('invalid-timeout-' + str(timeout), lambda timeout=timeout: remote.run('OFFLINE', timeout=timeout))
        self.assertEqual(len(remote.calls), count)

    def test_immediate_digest_mismatch_retains_counterexample(self):
        case = case_fixture()
        plan = dict(fixture_source=dict(path=str(self.root / 'fixture.py')),
                    observation_adapter=dict(path=str(self.root / 'observer.py')),
                    remote_adapter=dict(path=str(self.root / 'remote.py')))
        fixture = types.SimpleNamespace(digest=lambda value: {'input': 'input-digest',
                                                               'A': 'a' * 64, 'B': 'b' * 64}[value])
        observer = types.SimpleNamespace(observation=lambda *args: dict(callback_rows=2))
        controller = types.SimpleNamespace()
        modules = {plan['fixture_source']['path']: fixture,
                   plan['observation_adapter']['path']: observer}
        controller.load = lambda source, name: modules[str(source)]

        def simulate_two_completed_outputs(args):
            source = controller.load(Path(plan['fixture_source']['path']), 'fixture')
            check = controller.load(Path(plan['observation_adapter']['path']), 'observer')
            self.assertEqual(source.digest('input'), 'input-digest')
            check.observation(metadata(case, False), case, False)
            source.digest('A')
            # A later source digest must not be mistaken for an observed output.
            self.assertEqual(source.digest('input'), 'input-digest')
            check.observation(metadata(case, True), case, True)
            source.digest('B')

        controller.run = simulate_two_completed_outputs
        with mock.patch.object(POLICY, 'ROOT', self.root), mock.patch.object(POLICY, 'OUT', self.out), \
                mock.patch.object(POLICY, 'preflight', return_value=(self.prep, plan, {}, controller)), \
                mock.patch.object(POLICY, 'load', return_value=controller), \
                mock.patch.object(POLICY, 'release', return_value=self.grant), \
                mock.patch.object(POLICY, 'evaluate', side_effect=AssertionError('Mismatched output reached evaluation')), \
                mock.patch.object(POLICY.time, 'monotonic', return_value=10.), \
                mock.patch.object(POLICY.time, 'time', return_value=1001.):
            self.rejection('immediate-output-mismatch-retained', lambda: POLICY.run(self.release_path))
        retained = json.loads((self.out / 'wrapper-run.json').read_text())
        self.assertEqual(retained['status'], 'INCOMPLETE_failure_retained_no_retry')
        counterexample = retained['cross_role_counterexample']
        self.assertEqual(counterexample['expected']['output_sha256'], 'a' * 64)
        self.assertEqual(counterexample['actual']['output_sha256'], 'b' * 64)
        self.assertEqual(counterexample['expected']['controls'], counterexample['actual']['controls'])
        self.assertIn('fp', counterexample['actual'])
        self.assertTrue(counterexample['phase'])

    def test_provisional_report_promotion_is_explicit(self):
        provisional = dict(status='provisional_no_eligibility', role_callback_gate={role: True for role in POLICY.ROLES})
        state = self.good_wrapper()
        with mock.patch.object(POLICY, 'OUT', self.out), mock.patch.object(POLICY.time, 'monotonic', return_value=100.):
            self.positive('bounded-provisional-promotion', lambda: POLICY.promote_provisional_screen(provisional, state, 200., 0.))
        self.assertEqual(provisional['status'], 'provisional_no_eligibility')
        final = json.loads((self.out / 'screening-evaluation.json').read_text())
        self.assertEqual(final['status'], 'complete_screen_descriptive_only')
        self.assertTrue(final['eligibility_requires_successful_wrapper'])
        self.assertTrue(state['final_screen_export_observed_inside_monotonic_window'])

    def test_late_final_export_invalidates_receipt(self):
        """Mock a slow final evidence write; never run a controller or clock wait."""
        clock = dict(monotonic=10., wall=1001., injected=False)
        fake_plan = dict(fixture_source=dict(path=str(self.root / 'fixture.py')),
                         observation_adapter=dict(path=str(self.root / 'observer.py')),
                         remote_adapter=dict(path=str(self.root / 'remote.py')))
        fake_controller = types.SimpleNamespace(load=lambda *args: types.SimpleNamespace(),
                                               run=lambda args: None)
        original_write = POLICY.write_json

        def fake_evaluate(*, provisional=False):
            report = dict(status='provisional_no_eligibility' if provisional else 'complete_screen_descriptive_only',
                          role_callback_gate={role: True for role in POLICY.ROLES})
            POLICY.write_json(self.out / ('provisional-screening-evaluation.json' if provisional else 'screening-evaluation.json'), report)
            return report

        def slow_final_write(path, value):
            original_write(path, value)
            if Path(path).name == 'screening-evaluation.json' and not clock['injected']:
                clock.update(monotonic=400., wall=1391., injected=True)

        with mock.patch.object(POLICY, 'ROOT', self.root), mock.patch.object(POLICY, 'OUT', self.out), \
                mock.patch.object(POLICY, 'preflight', return_value=(self.prep, fake_plan, {}, fake_controller)), \
                mock.patch.object(POLICY, 'load', return_value=fake_controller), \
                mock.patch.object(POLICY, 'release', return_value=self.grant), \
                mock.patch.object(POLICY, 'evaluate', side_effect=fake_evaluate), \
                mock.patch.object(POLICY, 'write_json', side_effect=slow_final_write), \
                mock.patch.object(POLICY.time, 'monotonic', side_effect=lambda: clock['monotonic']), \
                mock.patch.object(POLICY.time, 'time', side_effect=lambda: clock['wall']):
            self.rejection('late-final-eligibility-export', lambda: POLICY.run(self.release_path), TimeoutError)
        self.assertTrue(clock['injected'], 'Negative did not reach the final export')
        wrapper = json.loads((self.out / 'wrapper-run.json').read_text())
        self.assertNotEqual(wrapper['status'], 'complete24_screen_within_root_window_descriptive_only')
        final = json.loads((self.out / 'screening-evaluation.json').read_text())
        self.assertFalse(final['eligibility_export_valid'])


def main():
    global POLICY
    if sys.flags.optimize:
        raise RuntimeError('Run policy checks without Python optimization')
    resource.setrlimit(resource.RLIMIT_CORE, (0, resource.getrlimit(resource.RLIMIT_CORE)[1]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.relative_to(REPO / 'evidence/blocked-pitch/opt40')
    output.mkdir(parents=True, exist_ok=False)
    bound = [SOURCE, SOURCE.with_name('device40_prepare.py'), SOURCE.with_name('device40_guard.sh'),
             SOURCE.with_name('device40_finalize.py'), SOURCE.with_name('device40_readiness.py'),
             SOURCE.parent.parent / 'budget36/pilot/device36.py',
             Path('/private/tmp/voxshift-opt40-device40/prepared01/controller40-root-readiness.py')]
    before = {str(path): sha256(path) for path in bound}
    spec = importlib.util.spec_from_file_location('opt40_policy_under_test', SOURCE)
    POLICY = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(POLICY)
    forbidden = AssertionError('Offline controls attempted a subprocess/socket operation')
    with mock.patch.object(subprocess, 'run', side_effect=forbidden), \
            mock.patch.object(subprocess, 'Popen', side_effect=forbidden), \
            mock.patch.object(socket, 'socket', side_effect=forbidden), \
            mock.patch.object(socket, 'create_connection', side_effect=forbidden):
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(PolicyControls)
        with (output / 'unittest.log').open('w') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    after = {name: sha256(Path(name)) for name in before}
    record = dict(schema='voxshift-opt40-offline-policy-controls-v1', passed=result.wasSuccessful(),
        tests=result.testsRun, failures=[(str(t), e) for t, e in result.failures],
        errors=[(str(t), e) for t, e in result.errors], controls=CHECKS,
        source_before=before, source_after=after, source_unchanged=before == after,
        recipe_sha256=sha256(__file__), all_owned_workspaces_removed=all(not path.exists() for path in WORKSPACES),
        subprocess_or_network_allowed=False, builds=False, probes=False, cpu_timing=False, device_action=False)
    write_json(output / 'result.json', record)
    (output / 'used-device40_policy_check.py').write_bytes(Path(__file__).read_bytes())
    print(json.dumps(dict(passed=record['passed'], tests=record['tests'],
                          controls=len(CHECKS), source_unchanged=record['source_unchanged'])))
    return 0 if record['passed'] and record['source_unchanged'] and record['all_owned_workspaces_removed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
