"""P100 policy, real loop lifecycle and host-order tests using public doubles."""
import copy
import ctypes as C
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'comparison'))
import candidate_host
import parameter100 as study
import parameter100_features as feature
import run as old_capture
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json


POLICY = ROOT / 'evidence/parameter-100/protocol-v2.json'


class NativeDouble:
    """In-memory test ABI; no library, DSP or vendor code is loaded."""
    def __init__(self, couple=False):
        self.trace, self.processed, self.program, self.lifecycle = [], 0, 0, []
        self.values = [(candidate_host.DEFAULTS[n] - lo) / (hi - lo)
                       for n, lo, hi in candidate_host.PARAMETERS] + [0., 0., 0.]
        names = [p[0] for p in candidate_host.PARAMETERS] + ['Output Meter L', 'Output Meter R', 'Preset']
        @candidate_host.Dispatch
        def dispatch(effect, op, index, value, ptr, opt):
            if op in (1, 12, 71, 72):
                self.lifecycle.append((op, value))
            if op == 2:
                self.program = value
            if op == 3:
                return self.program
            if op in (6, 7, 8) and ptr:
                text = names[index] if op == 8 else ''
                C.memmove(ptr, text.encode() + b'\0', len(text) + 1)
            return 0
        @candidate_host.Set
        def setter(effect, index, value):
            self.trace.append((index, float(value)))
            self.values[index] = float(value)
            if couple and index == 3 and value > .5:
                self.values[1] = .75
        @candidate_host.Get
        def getter(effect, index):
            return self.values[index]
        @candidate_host.Process
        def processor(effect, ins, outs, frames):
            self.processed += frames
            for ch in range(2):
                for i in range(frames):
                    outs[ch][i] = ins[ch][i]
        self.callbacks = [dispatch, setter, getter, processor]
        e = candidate_host.Effect()
        e.magic, e.uniqueID, e.numInputs, e.numOutputs = 0x56737450, 0x467A6852, 2, 2
        e.numParams, e.numPrograms, e.initialDelay = 11, 7, 0
        e.dispatcher, e.setParameter, e.getParameter, e.processReplacing = self.callbacks
        self.effect = e
        def entry(callback):
            return C.pointer(self.effect)
        self.library = SimpleNamespace(VSTPluginMain=entry)


class OrderedNativeHost(unittest.TestCase):
    def run_double(self, root, double, order=None, observation_callback=None):
        binary = root / 'native.dylib'
        binary.write_text('public native double marker')
        source = np.column_stack((np.arange(32), -np.arange(32))).astype(np.float32) / 100
        controls = {**candidate_host.DEFAULTS, 'Pitch': 7, 'Link': 1}
        with patch.object(candidate_host.C, 'CDLL', return_value=double.library):
            output, manifest = candidate_host.render(binary, source, 48000, 11, controls,
                control_order=order, observation_callback=observation_callback)
        return source, output, manifest

    def test_legacy_api_keeps_original_order_and_output(self):
        with tempfile.TemporaryDirectory() as directory:
            double = NativeDouble()
            source, output, manifest = self.run_double(Path(directory), double)
            np.testing.assert_array_equal(output, source)
            self.assertEqual([i for i, _ in double.trace], list(range(8)))
            self.assertNotIn('control_application_order', manifest)

    def test_explicit_unlink_first_link_last_then_full_readback(self):
        order = study.read(POLICY)['static_setting_order']
        with tempfile.TemporaryDirectory() as directory:
            double = NativeDouble()
            source, output, manifest = self.run_double(Path(directory), double, order)
            self.assertEqual([i for i, _ in double.trace], [3, 4, 1, 2, 5, 6, 0, 7, 3])
            self.assertEqual([double.trace[0][1], double.trace[-1][1]], [0., 1.])
            np.testing.assert_array_equal(source, output)
            self.assertTrue(manifest['requested_state_available'])

    def test_coupled_unavailable_state_is_not_rendered_or_restored(self):
        order = study.read(POLICY)['static_setting_order']
        with tempfile.TemporaryDirectory() as directory:
            double = NativeDouble(couple=True)
            with self.assertRaises(candidate_host.ControlStateUnavailable) as error:
                self.run_double(Path(directory), double, order)
            self.assertEqual(double.processed, 0)
            self.assertEqual(error.exception.manifest['unavailable_controls'], ['Pitch'])
            self.assertFalse(error.exception.manifest['audio_processed'])
            self.assertEqual(len(double.trace), 9)

    def test_invalid_order_rejected_before_loading(self):
        with patch.object(candidate_host.C, 'CDLL') as load:
            with self.assertRaises(ValueError):
                candidate_host.render('never-loaded', np.zeros((8, 2), np.float32), 48000, 128,
                                      candidate_host.DEFAULTS, control_order=['Pitch', 'read_all'])
            load.assert_not_called()
    def test_observation_callback_runs_suspended_before_close_and_keeps_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            double = NativeDouble()
            observed = {'counter': 32, 'units': 'frames'}
            def observe(library, effect):
                self.assertIs(library, double.library)
                self.assertEqual(double.lifecycle[-2:], [(72, 0), (12, 0)])
                self.assertNotIn((1, 0), double.lifecycle)
                return observed
            source, output, manifest = self.run_double(Path(directory), double, observation_callback=observe)
            np.testing.assert_array_equal(output, source)
            self.assertEqual(double.lifecycle[-1], (1, 0))
            observed['counter'] = -1
            self.assertEqual(manifest['native_observation']['counter'], 32)
    def test_invalid_observation_still_closes_instance(self):
        with tempfile.TemporaryDirectory() as directory:
            double = NativeDouble()
            with self.assertRaises(TypeError):
                self.run_double(Path(directory), double, observation_callback=lambda lib, effect: {'bad': object()})
            self.assertEqual(double.lifecycle[-1], (1, 0))


class ReferenceDouble:
    def __init__(self, couple=False):
        object.__setattr__(self, 'values', old_capture.reference_controls(candidate_host.DEFAULTS))
        object.__setattr__(self, 'parameters', {key: None for key in self.values})
        object.__setattr__(self, 'trace', [])
        object.__setattr__(self, 'couple', couple)
        object.__setattr__(self, 'processed', 0)
        object.__setattr__(self, 'reported_latency_samples', 0)
        object.__setattr__(self, 'is_instrument', False)
    def __setattr__(self, name, value):
        if name in self.values:
            self.trace.append((name, value))
            self.values[name] = value
            if self.couple and name == 'formantlink' and value:
                self.values['pitch_semitones'] = 3.
        else:
            object.__setattr__(self, name, value)
    def __getattr__(self, name):
        return self.values[name]
    def __call__(self, source, rate, **kwargs):
        self.processed += source.shape[1]
        return source


class OrderedReferenceHost(unittest.TestCase):
    def test_reference_actual_setter_order_and_unavailable_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inp, plugin = root / 'input.wav', root / 'reference.vst3'
            wavfile.write(inp, 48000, np.zeros((4096, 2), np.float32))
            plugin.mkdir(); (plugin / 'marker').write_text('normal-host double only')
            native = {**candidate_host.DEFAULTS, 'Pitch': 7, 'Link': 1}
            fake = ReferenceDouble(couple=True)
            config = {'plugin': str(plugin), 'input': str(inp), 'output': str(root / 'capture'),
                      'rate': 48000, 'block': 128, 'controls': old_capture.reference_controls(native),
                      'native_controls': native, 'control_order': study.read(POLICY)['static_setting_order']}
            with patch.object(old_capture, 'load_plugin', return_value=fake):
                old_capture.reference_worker(config)
            manifest = study.read(root / 'capture/manifest.json')
            self.assertEqual(fake.trace[0], ('formantlink', False))
            self.assertEqual(fake.trace[-1], ('formantlink', True))
            self.assertEqual(fake.processed, 0)
            self.assertEqual(manifest['status'], 'control_state_unavailable')
            self.assertEqual(manifest['readback']['pitch_semitones'], 3)
            self.assertFalse((root / 'capture/output.wav').exists())


def loop_measurement(audio, profile, policy, delay=0):
    """Small deterministic measurement double; full feature math is tested below."""
    return {'full': {'frames': len(audio)}, 'measured_neutral_delay_added_frames': delay,
            'windows': [{'index': 0, 'band_mean_power_dbfs': [[-20., -20.]] * 29,
                         'rms_per_channel': [.1, .1],
                         'pitch': {'frequency_hz': 125.}}]}


class LoopSupport:
    def artifact(self, path, text='public synthetic fixture'):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return study.record(path)
    def setup_plan(self, root):
        policy = study.read(POLICY)
        # Bind this synthetic policy to the test's declared runtime. The
        # archived protocol itself keeps its acquisition-time dependency pin.
        policy['dsp_lab_commit'] = study.PIN
        policy['cases'] = [copy.deepcopy(next(row for row in policy['cases'] if row['family'] == family and row['value'] == value))
                           for family, value in [('Pitch', 0), ('Drive', 100)]]
        for row in policy['cases']:
            row['profiles'] = ['H125']
        alias = copy.deepcopy(policy['cases'][0]); alias['id'] = 'pitch-neutral-alias'
        policy['cases'].append(alias)
        policy['natural_primary_ids'] = []
        policy['natural_anchor_case_ids'] = []
        policy['counts']['distinct_native_sonic'] = policy['counts']['distinct_reference_sonic'] = 2
        policy['retention']['stop_free_space_gib'] = 0
        write_json(root / 'policy.json', policy)
        write_json(root / 'development.json', {'inputs': []})
        src = self.artifact(root / 'project/src/VoxShift.cpp')
        manifest = self.artifact(root / 'project/plugin.json', '{}')
        binary = self.artifact(root / 'project/build/native/voxshift.dylib', 'native marker')
        framework = self.artifact(root / 'framework/header.h')
        builder = self.artifact(root / 'sdk-builder.py')
        build = {'project': str(root / 'project'), 'binary': binary, 'manifest': manifest,
                 'source_files': [src], 'framework_files': [framework], 'sdk_builder': {
                     **builder, 'compile_commands': [{'output': binary['path'], 'argv': ['unit-cxx', '-o', binary['path'], src['path']]}]}}
        write_json(root / 'build.json', build)
        write_json(root / 'runtime.json', {'dsp_lab': toolchain(), 'python': sys.executable, 'guard_records': [framework]})
        reference = root / 'reference.vst3'; reference.mkdir(); (reference / 'marker').write_text('reference marker')
        plan = study.make_plan(root / 'policy.json', root / 'development.json', root / 'build.json', root / 'runtime.json', reference)
        write_json(root / 'plan.json', plan)
        write_json(root / 'authorization.json', {'status': 'authorized_parameter100_signal_capture',
                   'plan_sha256': sha256(root / 'plan.json'), 'mode': 'baseline'})
        return plan
    def native(self, config_path, source, manifest_path):
        config = study.read(config_path)
        values = config['controls']
        raw = {'settings': values, 'readback': {name: {'normalized': (values[name] - low) / (high - low), 'units': values[name]}
                for name, low, high in candidate_host.PARAMETERS}, 'reported_latency_samples': 0,
               'sample_rate': config['rate'], 'block_size': config['block'], 'frames': len(source), 'program': 0,
               'reset': 'fresh instance; controls before mains-on', 'normalization': 'none',
               'host_latency_compensation': False, 'plugin_sha256': sha256(config['plugin']), 'dsp_lab': toolchain(),
               'control_application_order': config['control_order'],
               'ui_snapshot': [{'index': i, 'name': name, 'normalized': (values[name] - low) / (high - low)}
                               for i, (name, low, high) in enumerate(candidate_host.PARAMETERS)]}
        write_json(manifest_path, raw)
        return source.copy()
    def reference(self, config_path, log_path):
        config = study.read(config_path)
        case = Path(config['output']); case.mkdir()
        data = study.read_float32_stereo(config['input'], config['rate'])
        wavfile.write(case / 'output.wav', config['rate'], data)
        write_json(case / 'manifest.json', {'status': 'captured', 'settings': config['controls'], 'readback': config['controls'],
                  'reported_latency_samples': 0, 'sample_rate': config['rate'], 'block_size': config['block'],
                  'reset': 'fresh instance, reset=False', 'host_latency_compensation': False, 'normalization': 'none',
                  'dsp_lab': toolchain(), 'plugin_sha256': bundle_hashes(config['plugin']),
                  'input_sha256': sha256(config['input']), 'output_sha256': sha256(case / 'output.wav'),
                  'control_application_order': config['control_order']})


class CaptureLifecycle(LoopSupport, unittest.TestCase):
    def setUp(self):
        # These injected host doubles declare the currently installed library,
        # independently of the archival P100 capture pin. Keep the production
        # PIN and old capture records unchanged when build tooling advances.
        pin=patch.object(study,'PIN',toolchain()['source_commit'])
        pin.start()
        self.addCleanup(pin.stop)

    def test_declared_runtime_pin_mismatch_stops_before_capture(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            self.setup_plan(root)
            with patch.object(study,'PIN','different-declared-test-cohort'):
                with self.assertRaisesRegex(ValueError,'Bound noneditable published runtime differs'):
                    self.run_baseline(root)
            self.assertFalse((root/'capture').exists())

    def run_baseline(self, root, native=None, reference=None):
        with patch.object(feature, 'measure_audio', side_effect=loop_measurement):
            return study.capture_baseline(root / 'plan.json', sha256(root / 'plan.json'), root / 'capture',
                root / 'authorization.json', native_runner=native or self.native, reference_runner=reference or self.reference)
    def test_full_loop_dedup_retention_and_private_summary_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan = self.setup_plan(root)
            self.assertEqual(len(plan['native_cases']), 2)
            self.assertEqual(len(plan['tags']), 3)
            report = self.run_baseline(root)
            self.assertEqual(report['completed_audio_outputs'], 14)
            self.assertEqual(len(list((root / 'capture').rglob('output.wav'))), 14)
            self.assertEqual(report['auxiliary_outputs_executed_by_this_driver'], 0)
            for bank in report['captures'].values():
                for case in bank.values():
                    self.assertTrue(case['independent_second_read_and_feature_recomputation'])
            public = json.dumps(study.public_summary(report))
            self.assertNotIn(str(root), public)
            self.assertNotIn('pcm_sha256', public)
    def test_existing_output_and_mutated_source_fail_before_any_runner(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); self.setup_plan(root)
            (root / 'capture').mkdir()
            with self.assertRaises(FileExistsError): self.run_baseline(root)
            (root / 'capture').rmdir()
            (root / 'project/src/VoxShift.cpp').write_text('changed source')
            with self.assertRaises(ValueError): self.run_baseline(root)
            self.assertFalse((root / 'capture').exists())
    def test_readback_mismatch_is_unrankable_and_existing_raw_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); self.setup_plan(root)
            def corrupt(config, source, manifest):
                data = self.native(config, source, manifest)
                raw = study.read(manifest); raw['readback']['Pitch']['units'] = 9
                write_json(manifest, raw)
                return data
            with self.assertRaises(ValueError): self.run_baseline(root, native=corrupt)
            report = study.read(root / 'capture/report.json')
            self.assertEqual(report['status'], 'failed_unrankable_no_retry')
            self.assertTrue(list((root / 'capture/reference').rglob('output.wav')))
            self.assertTrue((root / 'capture/native/CAL-neutral/host-manifest.json').is_file())
    def test_reference_source_identity_rejected_before_wrapper_enrichment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); self.setup_plan(root)
            def corrupt(config, log):
                self.reference(config, log)
                case = Path(study.read(config)['output']); raw = study.read(case / 'manifest.json')
                raw['plugin_sha256'] = {'wrong': '0' * 64}; write_json(case / 'manifest.json', raw)
            with self.assertRaises(ValueError): self.run_baseline(root, reference=corrupt)
            self.assertTrue((root / 'capture/reference/CAL-neutral/output.wav').is_file())
            self.assertEqual(study.read(root / 'capture/report.json')['status'], 'failed_unrankable_no_retry')
    def test_child_failure_accessible_partial_stdout_and_files_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); self.setup_plan(root)
            def failed(config, source, manifest):
                self.native(config, source, manifest)
                raise study.subprocess.CalledProcessError(1, ['public-double'], output=b'partial binary output')
            with self.assertRaises(study.subprocess.CalledProcessError): self.run_baseline(root, native=failed)
            saved = root / 'capture/native/CAL-neutral/accessible-partial-stdout.f32'
            self.assertEqual(saved.read_bytes(), b'partial binary output')
    def test_candidate_disposes_only_verified_success_and_keeps_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); plan = self.setup_plan(root); self.run_baseline(root)
            ids = study.candidate_case_ids(plan)
            write_json(root / 'candidate-auth.json', {'status': 'authorized_parameter100_signal_capture',
                       'plan_sha256': sha256(root / 'plan.json'), 'mode': 'candidate',
                       'candidate_build_sha256': sha256(root / 'build.json'),
                       'baseline_report_sha256': sha256(root / 'capture/report.json'),
                       'selected_native_ids': ids, 'retain_audio': False})
            with patch.object(feature, 'measure_audio', side_effect=loop_measurement):
                report = study.evaluate_candidate(root / 'plan.json', sha256(root / 'plan.json'), root / 'capture',
                    sha256(root / 'capture/report.json'), root / 'build.json', sha256(root / 'build.json'),
                    root / 'candidate', root / 'candidate-auth.json', native_runner=self.native)
            self.assertTrue(report['broad_success_audio_disposed'])
            self.assertFalse(list((root / 'candidate').rglob('*.wav')))
            public = json.dumps(study.public_candidate_summary(report))
            self.assertNotIn(str(root), public)
            self.assertNotIn('pcm_sha256', public)
            for case in report['rows']:
                data = study.read(case['result']['path'])
                self.assertTrue(Path(data['capture']['persistent_metadata']['host_manifest']['path']).is_file())
    def test_candidate_failure_preserves_owned_workspace_without_reference_recapture(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); plan = self.setup_plan(root); self.run_baseline(root)
            write_json(root / 'candidate-auth.json', {'status': 'authorized_parameter100_signal_capture',
                       'plan_sha256': sha256(root / 'plan.json'), 'mode': 'candidate',
                       'candidate_build_sha256': sha256(root / 'build.json'),
                       'baseline_report_sha256': sha256(root / 'capture/report.json'),
                       'selected_native_ids': study.candidate_case_ids(plan), 'retain_audio': False})
            calls = []
            def failed(config, source, manifest):
                calls.append(str(config))
                data = self.native(config, source, manifest)
                if len(calls) == 6:
                    raise study.subprocess.CalledProcessError(1, ['public-double'], output=b'partial')
                return data
            with patch.object(feature, 'measure_audio', side_effect=loop_measurement), \
                    patch.object(study, '_reference_runner') as reference, \
                    self.assertRaises(study.subprocess.CalledProcessError):
                study.evaluate_candidate(root / 'plan.json', sha256(root / 'plan.json'), root / 'capture',
                    sha256(root / 'capture/report.json'), root / 'build.json', sha256(root / 'build.json'),
                    root / 'candidate', root / 'candidate-auth.json', native_runner=failed)
            reference.assert_not_called()
            report = study.read(root / 'candidate/report.json')
            self.assertEqual(report['status'], 'failed_unrankable_no_retry')
            saved = Path(report['failed_workspace_preservation']['path'])
            self.assertTrue(saved.is_dir())
            self.assertGreaterEqual(len(list(saved.rglob('output.wav'))), 5)
            self.assertTrue(list(saved.rglob('accessible-partial-stdout.f32')))


class FeaturePolicy(unittest.TestCase):
    def test_all_synthetic_shapes_duration_and_source_gains_are_deterministic(self):
        policy = study.read(POLICY)
        for name in ('H125', 'H250', 'D220', 'CSTEP', 'BURST', 'ZERO', 'IMPULSE', 'METER'):
            first, metadata = feature.fixture(name, policy)
            second, again = feature.fixture(name, policy)
            self.assertEqual(first.shape, (policy['profiles'][name]['frames'], 2))
            self.assertEqual(first.dtype, np.float32)
            np.testing.assert_array_equal(first, second)
            self.assertEqual(metadata, again)
        source, _ = feature.fixture('ZERO', policy)
        self.assertFalse(np.any(source))
    def test_known_shape_recovery_and_audio_ownership(self):
        policy = study.read(POLICY)
        frequency = np.arange(1, 65) * 125
        for shift in (-12, -6, 0, 6, 12):
            levels = 20 * np.log10(feature.envelope(frequency / 2 ** (shift / 12))) - 20
            result = feature.shape_fit(frequency, levels, policy)
            self.assertAlmostEqual(result['shift_st'], shift, places=8)
            self.assertAlmostEqual(result['profiled_level_offset_db'], -20, places=8)
            self.assertNotIsInstance(result['confidence'], bool)
        source, _ = feature.fixture('H125', policy); original = source.copy()
        result = feature.measure_audio(source, 'H125', policy)
        np.testing.assert_array_equal(source, original)
        self.assertAlmostEqual(result['windows'][0]['pitch']['frequency_hz'], 125, delta=.05)
    def test_mix_rank_deficiency_is_finite_json_not_fake_identification(self):
        source = np.zeros((4096, 2), np.float32)
        result = feature.mix_diagnostics(source, source, source, [0, 4096])
        self.assertEqual(result['status'], 'inconclusive_rank_deficient')
        json.dumps(result, allow_nan=False)
    def test_natural_pitch_comparison_retains_missing_frame_coverage(self):
        policy = study.read(POLICY)
        reference = loop_measurement(np.zeros((1, 2)), '', policy)
        candidate = copy.deepcopy(reference)
        reference['pitch_frames'] = [
            {'source_time_frames': [12000, 16096], 'observation': {'frequency_hz': 125., 'voiced': True}},
            {'source_time_frames': [12960, 17056], 'observation': {'frequency_hz': None, 'voiced': False}}]
        candidate['pitch_frames'] = [
            {'source_time_frames': [12000, 16096], 'observation': {'frequency_hz': 250., 'voiced': True}},
            {'source_time_frames': [12960, 17056], 'observation': {'frequency_hz': 250., 'voiced': True}}]
        measured = feature.compare_features(reference, candidate, policy)['natural_pitch_comparison']
        self.assertEqual(measured['total_frame_count'], 2)
        self.assertEqual(measured['jointly_selected_period_count'], 1)
        self.assertEqual(measured['first_minimum_median_absolute_cents'], 1200)
        self.assertIsNone(measured['frames'][1]['first_minimum_delta_cents'])


if __name__ == '__main__':
    unittest.main()
