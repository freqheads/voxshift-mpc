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
        self.controller_path.write_text('# Nonexecuted owned source identity fixture.\n')
        for name in ['pilot-plan36.json', 'pilot-prepare36.json', 'pilot-acceptance36.json']:
            (self.root / name).write_text('{}\n')
        self.prep = dict(controller=dict(path=str(self.controller_path)))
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
    before = {str(path): sha256(path) for path in [SOURCE, SOURCE.with_name('device40_prepare.py'),
                                                 SOURCE.with_name('device40_guard.sh')]}
    spec = importlib.util.spec_from_file_location('opt40_policy_under_test', SOURCE)
    POLICY = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(POLICY)
    forbidden = AssertionError('Offline controls attempted a subprocess/socket operation')
    with mock.patch.object(subprocess, 'run', side_effect=forbidden), \
            mock.patch.object(subprocess, 'Popen', side_effect=forbidden), \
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
