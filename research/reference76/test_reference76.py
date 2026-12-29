"""Source/parameter checks only: never build, load a plugin or read recordings."""
from pathlib import Path
import ast
import copy
import importlib.util
import unittest


HERE = Path(__file__).resolve().parent


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


recipe = module(HERE / 'reference76.py', 'reference76_test_recipe')
metric = module(HERE / 'metrics76.py', 'reference76_test_metric')
adapter = module(HERE.parents[1] / 'comparison/candidate_host.py', 'reference76_test_adapter')


class SourceAndParameterChecks(unittest.TestCase):
    def test_exact24_conditions(self):
        rows = recipe.case_rows()
        self.assertEqual(len(rows), 24)
        self.assertEqual(len({r['id'] for r in rows}), 24)
        self.assertEqual([r['role'] for r in rows].count('reference'), 8)
        for start in range(0, 24, 3):
            group = rows[start:start + 3]
            self.assertEqual(tuple(r['role'] for r in group), recipe.ROLES)
            self.assertEqual(group[1]['controls'], group[2]['controls'])
            self.assertEqual([r['latency_policy'] for r in group], [None, 'fixed', 'adaptive'])

    def test_deep_house_output0_label_and_reference_units(self):
        rows = [r for r in recipe.case_rows() if r['state'] == 'deep_house_output0']
        for row in rows:
            if row['role'] == 'reference':
                self.assertEqual(row['controls']['drive'], 1.5)
                self.assertEqual(row['controls']['mix'], 55.)
                self.assertNotIn('output', row['controls'])
            else:
                self.assertEqual(row['controls']['Output'], 0.)
                self.assertEqual(row['controls']['Pitch'], -12.)
                self.assertEqual(row['controls']['Formant'], -3.)
                self.assertEqual(row['controls']['Drive'], 15.)

    def test_reference_link_first_and_complete_unlinked_controls(self):
        self.assertEqual(recipe.ORDER[0], 'formantlink')
        self.assertEqual(recipe.CONTROL_ORDER[0], 'Link=0')
        for row in recipe.case_rows():
            if row['role'] == 'reference':
                self.assertEqual(tuple(row['controls']), recipe.ORDER)
                self.assertIs(row['controls']['formantlink'], False)
            else:
                actions = adapter.control_actions(row['controls'], recipe.CONTROL_ORDER)
                self.assertEqual(actions[0], ('Link', 0))

    def test_reference_numeric_tolerance_and_exact_typed_discrete_values(self):
        wanted = dict(formantlink=False, shiftmode='Transpose', drive=1.5)
        self.assertTrue(recipe.reference_readback_matches(dict(wanted, drive=1.5000005), wanted))
        self.assertFalse(recipe.reference_readback_matches(dict(wanted, drive=1.500002), wanted))
        self.assertFalse(recipe.reference_readback_matches(dict(wanted, formantlink=0), wanted))
        self.assertFalse(recipe.reference_readback_matches(dict(wanted, shiftmode='Robot'), wanted))
        self.assertFalse(recipe.reference_readback_matches(dict(wanted, drive=True), wanted))

    def test_supports_keep_partial_windows_and_body_tail_boundary(self):
        rows = metric.supports(10001, 6001)
        for window in (441, 2205):
            body = [(lo, hi) for label, lo, hi in rows if label == f'body_{window}frames']
            tail = [(lo, hi) for label, lo, hi in rows if label == f'tail_{window}frames']
            self.assertEqual(body[0][0], 0)
            self.assertEqual(body[-1][1], 6001)
            self.assertEqual(tail[0][0], 6001)
            self.assertEqual(tail[-1][1], 10001)
            self.assertTrue(all(a[1] == b[0] for a, b in zip(body, body[1:])))
            self.assertTrue(all(a[1] == b[0] for a, b in zip(tail, tail[1:])))
            self.assertLess(body[-1][1] - body[-1][0], window)

    def test_prepare_has_no_decode_build_or_host_calls(self):
        tree = ast.parse((HERE / 'reference76.py').read_text())
        prepare = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'prepare')
        names = {n.func.id for n in ast.walk(prepare) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        self.assertTrue(names.isdisjoint({'read_stereo', 'read_float32_stereo', 'run_mpc_build', 'render_float32', 'build', 'execute'}))

    def test_preaudio_snapshot_occurs_after_start_and_before_first_audio_loop(self):
        text = (HERE.parents[1] / 'comparison/candidate_host.py').read_text()
        start = text.index('dispatch(71)  # startProcess')
        observation = text.index("selected_latency['before_audio']", start)
        loop = text.index('for start in range(0, len(source), block):', observation)
        self.assertLess(start, observation)
        self.assertLess(observation, loop)

    def test_actual_compiler_policy_accepts_bound_sdk_and_rejects_override(self):
        binary = Path('/tmp/reference76-test/voxshift.dylib')
        binding = dict(invocation='/usr/bin/c++', libcxx_header_policy=['-isystem', '/SDK/usr/include/c++/v1'])
        log = '    $ /usr/bin/c++ -isystem /SDK/usr/include/c++/v1 -O2 -o /tmp/reference76-test/voxshift.dylib source.cpp\n'
        recipe.verify_native_compile_log(log, binary, binding)
        for replacement in ('-Ofast', '-O2 -ffast-math', '-O2 -ffp-contract=off'):
            with self.assertRaisesRegex(ValueError, 'compiler/arithmetic'):
                recipe.verify_native_compile_log(log.replace('-O2', replacement), binary, binding)


class LatencyObservationChecks(unittest.TestCase):
    def dispatch(self, opcode, *, index, value):
        self.assertEqual(opcode, 50)
        self.assertEqual(index, adapter.LATENCY_VENDOR_INDEX)
        return {0: 1, 1: 1, 3: 2048, 4: 1}[value]

    def test_reads_accepted_policy_and_live_without_setting(self):
        indices = []
        result = adapter.latency_observation(self.dispatch, lambda i: indices.append(i) or 1., 14, 2048)
        self.assertEqual(indices, [13])
        self.assertEqual(result['accepted_policy'], 1)
        self.assertEqual(result['applied_latency_samples'], 2048)
        self.assertEqual(result['live_normalized'], 1.)

    def test_older_api1_can_report_missing_live_without_invalid_read(self):
        result = adapter.latency_observation(self.dispatch, lambda i: self.fail('Unexpected old-ABI read'), 13, 2048)
        self.assertIsNone(result['live_normalized'])
        self.assertIsNone(result['live_parameter_index'])

    def test_nonboolean_live_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Live'):
            adapter.latency_observation(self.dispatch, lambda i: .5, 14, 2048)

    def manifest(self, case):
        live = float(case['latency_policy'] == 'adaptive')
        applied = 0 if live and case['state'] == 'neutral' else 2048
        observed = dict(accepted_policy=int(live), adaptive_capable=True,
            applied_latency_samples=applied, live_parameter_index=13, live_normalized=live)
        return dict(settings=case['controls'], frames=10000, sample_rate=44100, block_size=128,
            host_latency_compensation=False, normalization='none',
            latency_policy=dict(api_version=1, adaptive_capable=True, selection='selected',
                effective=case['latency_policy'], before_audio=copy.deepcopy(observed), after_audio=copy.deepcopy(observed)),
            ui_snapshot=[{}] * 13 + [dict(name='Live', normalized=live)],
            readback={name: dict(units=value) for name, value in case['controls'].items()})

    def test_current_live_before_and_after_audio_required(self):
        for case in recipe.case_rows():
            if case['role'] == 'reference':
                continue
            manifest = self.manifest(case)
            recipe.verify_candidate_manifest(manifest, case, 10000)
            manifest['latency_policy']['before_audio']['live_normalized'] = 1. - manifest['latency_policy']['before_audio']['live_normalized']
            with self.assertRaisesRegex(ValueError, 'before_audio'):
                recipe.verify_candidate_manifest(manifest, case, 10000)

    def test_shifted_adaptive_stays_on_delayed_path(self):
        case = next(r for r in recipe.case_rows() if r['state'] == 'pitch_down12' and r['role'] == 'studio_live_on')
        manifest = self.manifest(case)
        manifest['latency_policy']['after_audio']['applied_latency_samples'] = 0
        with self.assertRaisesRegex(ValueError, 'after_audio'):
            recipe.verify_candidate_manifest(manifest, case, 10000)


if __name__ == '__main__': unittest.main()
