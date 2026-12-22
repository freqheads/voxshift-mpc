"""Actual exported VST3/native boundary checks, using DSP Lab's real host loader.

Build both formats first. Unbuilt formats produce an explicit skip, not host
acceptance. Native/export cohorts retain reset=False and compare complete
float32 output bytes without gain/delay/polarity fitting or compensation.
Saved-state replay compares complete output after the same public reset=True
initialization on each instance and reports that lifecycle separately.
Successful transient audio is disposable; failure audio and scalar provenance
survive in a fresh ignored measurements/vst3-host run directory.
"""
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import importlib.util
from pathlib import Path
import platform
import shutil
import sys
from threading import Event, Thread, Timer, current_thread, main_thread
import time
import unittest
import xml.etree.ElementTree as ET

import numpy as np

from dsp_lab.hosts import load_plugin
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.signals import normal_noise, stereo, time_axis, tone
from dsp_lab.waveform import compare as waveform_compare
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'comparison'))
from candidate_host import DEFAULTS, PARAMETERS, render as render_native

SUFFIX = '.dylib' if sys.platform == 'darwin' else '.dll' if sys.platform == 'win32' else '.so'
BUNDLE = ROOT / 'desktop/build/VoxShift_artefacts/Release/VST3/VoxShift.vst3'
NATIVE = ROOT / 'plugins/VoxShift/build/native' / ('voxshift' + SUFFIX)
HOST_KEYS = ('output_db', 'pitch_st', 'formant_st', 'link', 'mode', 'drive', 'mix', 'bypass')
CONTROL_ORDER = ['Link=0', 'Output', 'Pitch', 'Formant', 'Mode', 'Drive', 'Mix',
                 'Bypass', 'Link=requested', 'read_all']
PROGRAMS = ('Neutral', 'Deep House', 'High Double', 'Dark Formant', 'Hard Tune', 'Robot C5', 'Linked Tape')
CASES = {
    'neutral': {},
    'pitch': {'Output': -3, 'Pitch': 7, 'Formant': -3, 'Drive': 25, 'Mix': 65},
    'formant-down': {'Formant': -12},
    'formant-up': {'Formant': 12},
    'quantize': {'Mode': 1, 'Link': 1, 'Drive': 25},
    'robot': {'Mode': 2, 'Drive': 25},
    'drive': {'Drive': 100},
    'dry': {'Pitch': 7, 'Formant': -3, 'Drive': 25, 'Mix': 0},
    'bypass': {'Output': -12, 'Pitch': 7, 'Formant': -3, 'Drive': 25, 'Bypass': 1},
}


def raw_bytes(audio):
    return np.asarray(audio, dtype='<f4').tobytes(order='C')


def audio_hash(audio):
    return hashlib.sha256(raw_bytes(audio)).hexdigest()


def fixture(rate):
    """Plugin-owned asymmetric harmonic vocal-like input and chronological tail."""
    t = time_axis(rate, rate // 2)
    left = normal_noise(.001, len(t), seed=7201)
    right = normal_noise(.0015, len(t), seed=7202)
    for harmonic in range(1, 15):
        for target, fundamental, scale in ((left, 180, .13), (right, 227, .11)):
            hz = fundamental * harmonic
            envelope = .35 + np.exp(-((hz - 700) / 230) ** 2) + .7 * np.exp(-((hz - 1800) / 400) ** 2)
            target += tone(t, hz, scale * envelope / harmonic)
    leading = np.zeros(4096)
    tail = np.zeros(8192)
    return stereo(np.concatenate((leading, left, tail)), np.concatenate((leading, right, tail)))


def normalized_controls(physical):
    return {key: float(np.float32((physical[name] - lower) / (upper - lower)))
            for key, (name, lower, upper) in zip(HOST_KEYS, PARAMETERS)}


def native_controls(normalized):
    # The requested normalized Float is exactly representable in a Python
    # double. Decode it without display-text quantization; native render's
    # physical->normalized setter then delivers that same Float.
    return {name: lower + normalized[key] * (upper - lower)
            for key, (name, lower, upper) in zip(HOST_KEYS, PARAMETERS)}


@unittest.skipUnless(BUNDLE.is_dir() and NATIVE.is_file() and importlib.util.find_spec('pedalboard'),
                     'Build the exported VoxShift VST3 and native library and install DSP Lab host requirements first')
class VST3Host(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.destination = ROOT / 'measurements/vst3-host' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
        cls.destination.mkdir(parents=True, exist_ok=False)
        cls.bundle_identity = bundle_hashes(BUNDLE)
        cls.native_identity = sha256(NATIVE)
        files = ('desktop/PluginProcessor.cpp', 'desktop/CMakeLists.txt',
                 'plugins/VoxShift/src/VoiceEngine.h', 'plugins/VoxShift/src/VoxShift.cpp',
                 'framework/mpc_plugin.h', 'requirements-dsp-lab.txt', 'tests/test_vst3_host.py')
        cls.report = {
            'schema': 'voxshift-vst3-actual-host-v1', 'status': 'running',
            'host': 'DSP Lab load_plugin / Pedalboard', 'platform': platform.platform(),
            'machine': platform.machine(), 'toolchain': toolchain(),
            'host_versions': {'python': platform.python_version(),
                              'pedalboard': importlib.metadata.version('pedalboard')},
            'native_sha256': cls.native_identity, 'vst3_bundle_sha256': cls.bundle_identity,
            'source_sha256': {name: sha256(ROOT / name) for name in files},
            'acceptance': 'Native/export reset=False cohorts require exact complete interleaved little-endian float32 output bytes without gain/delay/polarity fitting or compensation, finite samples, exact normalized Float readbacks and declared 2048-sample latency. Saved-state replay separately requires exact complete output after the same public reset=True initialization; its actual callback delivery and reset policy are recorded in the state check.',
            'input_policy': 'Locally generated synthetic asymmetric harmonic vocal-like stereo,4096 leading zero frames, half-second body,8192 chronological zero tail; no recordings/resampling/normalization',
            'scope': 'Actual exported VST3 hosted on this computer, compared with actual native library; no device, GUI touch, deadline or other-platform claim',
            'checks': [], 'failures': [], 'test_methods': [],
        }
        cls.save()

    @classmethod
    def save(cls):
        write_json(cls.destination / 'summary.json', cls.report)

    @classmethod
    def tearDownClass(cls):
        changed = (bundle_hashes(BUNDLE) != cls.bundle_identity or sha256(NATIVE) != cls.native_identity)
        if changed:
            cls.report['failures'].append({'case': 'artifact-identity', 'error': 'Plugin binary changed during actual-host verification'})
        cls.report['status'] = 'passed' if not cls.report['failures'] else 'failed'
        cls.save()
        print('Actual VST3 host evidence:', cls.destination / 'summary.json', flush=True)
        if changed:
            raise AssertionError('Plugin binary changed during actual-host verification')

    def run(self, result=None):
        # TestCase.run's public result includes assertions after compare_case
        # returns too. Record those before the suite calls tearDownClass.
        result = self.defaultTestResult() if result is None else result
        completed = super().run(result)
        if hasattr(type(self), 'report'):
            failures = [message for case, message in result.failures + result.errors if case is self]
            skipped = [reason for case, reason in result.skipped if case is self]
            self.report['test_methods'].append({'name': self._testMethodName,
                'status': 'failed' if failures else 'skipped' if skipped else 'passed'})
            if failures:
                self.report['failures'].append({'test': self._testMethodName, 'errors': failures})
            self.save()
        return completed

    def retain_postcondition_failure(self, name, error, arrays):
        failure = self.destination / (name + '-postcondition-failure')
        failure.mkdir(exist_ok=False)
        for label, audio in arrays.items():
            (failure / (label + '.f32')).write_bytes(raw_bytes(audio))
        self.report['failures'].append({'case': name, 'error': repr(error), 'retained_audio': str(failure)})
        self.save()

    def load(self, normalized, program=0):
        plugin = load_plugin(BUNDLE)
        self.assertEqual(plugin.name, 'VoxShift')
        parameters = plugin.parameters
        self.assertEqual(set(parameters), set(HOST_KEYS) | {'program'})
        # The host's synthetic program parameter is distinct from the eight
        # audio controls and can overwrite them; select it before all setters.
        parameters['program'].raw_value = program / (len(PROGRAMS) - 1)
        self.assertEqual(parameters['program'].string_value, PROGRAMS[program])
        # Bulk snapshots set independent visible coordinates before enabling
        # interactive coupling. Otherwise a setter can legitimately move the
        # counterpart and invalidate an earlier requested coordinate.
        parameters['link'].raw_value = 0.0
        for key in HOST_KEYS:
            if key != 'link':
                parameters[key].raw_value = normalized[key]
        parameters['link'].raw_value = normalized['link']
        delivered = {key: float(parameters[key].raw_value) for key in HOST_KEYS}
        self.assertEqual(delivered, normalized, 'Actual VST3 normalized delivery changed a requested Float')
        return plugin, delivered

    def host_audio(self, plugin, source, rate, block, *, reset=False):
        output = plugin(source.T.copy(), rate, buffer_size=block, reset=reset)
        output = np.asarray(output, dtype=np.float32).T.copy()
        self.assertEqual(output.shape, source.shape)
        self.assertTrue(np.isfinite(output).all(), 'Nonfinite actual VST3 output')
        self.assertEqual(plugin.reported_latency_samples, 2048)
        return output

    def compare_case(self, name, source, rate, block, normalized, program=0):
        row = {'case': name, 'sample_rate': rate, 'block_size': block,
               'frames': len(source), 'program': program, 'input_sha256': audio_hash(source),
               'requested_normalized': normalized}
        with audio_workspace() as temporary:
            try:
                plugin, delivered = self.load(normalized, program)
                actual = self.host_audio(plugin, source, rate, block)
                expected, native = render_native(NATIVE, source, rate, block, native_controls(normalized),
                                                 program=program, control_order=CONTROL_ORDER)
                native_delivered = {key: native['readback'][parameter[0]]['normalized']
                                    for key, parameter in zip(HOST_KEYS, PARAMETERS)}
                row.update(vst3_normalized=delivered, native_normalized=native_delivered,
                           vst3_latency_samples=int(plugin.reported_latency_samples),
                           native_latency_samples=native['reported_latency_samples'],
                           vst3_output_sha256=audio_hash(actual), native_output_sha256=audio_hash(expected),
                           output_bytes=len(raw_bytes(actual)))
                (temporary / 'vst3.f32').write_bytes(raw_bytes(actual))
                (temporary / 'native.f32').write_bytes(raw_bytes(expected))
                self.assertEqual(native_delivered, delivered, 'Native and VST3 normalized controls differ')
                self.assertEqual(native['reported_latency_samples'], 2048)
                exact = raw_bytes(expected) == raw_bytes(actual)
                row['exact'] = exact
                if not exact:
                    row['unfitted_diagnostics'] = waveform_compare(expected, actual, rate, offset=0)
                self.assertTrue(exact, 'Actual exported VST3 output differs from native: ' + name)
                self.report['checks'].append(row)
                self.save()
                return actual
            except BaseException as error:
                failure = self.destination / (name + '-' + str(rate) + '-' + str(block) + '-failure')
                failure.mkdir(exist_ok=False)
                for path in temporary.iterdir():
                    if path.is_file():
                        shutil.copyfile(path, failure / path.name)
                row.update(error=repr(error), retained_audio=str(failure))
                self.report['failures'].append(row)
                self.save()
                raise

    def test_01_static_actual_exported_vst3_matches_native(self):
        for rate in (44100, 48000, 96000):
            source = fixture(rate)
            for block in (37, 128, 511):
                for name, settings in CASES.items():
                    self.compare_case(name, source, rate, block,
                                      normalized_controls({**DEFAULTS, **settings}))
        print('PASS actual VST3/native static cohorts:', 81, flush=True)

    def test_02_actual_host_reports_and_preserves_latency(self):
        source = np.zeros((8192, 2), dtype=np.float32)
        source[0] = (.25, -.125)
        captured = {}
        try:
            output = self.compare_case('neutral-impulse', source, 48000, 128,
                                       normalized_controls(DEFAULTS))
            captured['neutral'] = output
            self.assertEqual(int(np.argmax(np.abs(output[:, 0]))), 2048)
            self.assertEqual(int(np.argmax(np.abs(output[:, 1]))), 2048)
            # Native STFT roundoff can produce tiny pre-peak values. Preserve
            # wholewave exactness and report them rather than asserting a new
            # mathematical zero property that the existing engine never had.
            precursor_peak = float(np.max(np.abs(output[:2048])))
            precursor_nonzero = int(np.count_nonzero(output[:2048]))
            # Fully bypassed aligned dry excludes the adapter's Output gain
            # conversion; normalized Float transport can display 0dB while
            # its decoded gain differs minutely from mathematical unity.
            dry = self.compare_case('bypassed-impulse', source, 48000, 128,
                                    normalized_controls({**DEFAULTS, 'Mix': 0, 'Bypass': 1}))
            expected_dry = np.zeros_like(source)
            expected_dry[2048:] = source[:-2048]
            captured.update(dry=dry, analytic_dry=expected_dry)
            self.assertEqual(raw_bytes(dry), raw_bytes(expected_dry),
                             'Bypassed dry path differs from the independent exact 2048-frame delay')
            self.report['checks'].append({'case': 'actual-host-analytic-latency', 'exact': True,
                'reported_samples': 2048, 'neutral_peak_frames': [2048, 2048],
                'neutral_precursor_peak': precursor_peak,
                'neutral_precursor_nonzero_components': precursor_nonzero,
                'bypassed_dry_exact_analytic_delay': True, 'analytic_dry_sha256': audio_hash(expected_dry)})
            self.save()
        except BaseException as error:
            self.retain_postcondition_failure('latency', error, captured)
            raise

    def exercise_edited_state_roundtrip(self, first, restored):
        """Edit a delivered factory program while its real controller is serviced."""
        normalized = normalized_controls({**DEFAULTS, 'Pitch': 5, 'Formant': -2, 'Drive': 37, 'Mix': 61})
        # Non-display-grid values exercise storage of normalized Float controls.
        normalized.update(output_db=float(np.float32(.2712345)), formant_st=float(np.float32(.713579)), mix=float(np.float32(.424242)))
        row = {'case': 'actual-host-state', 'program': 4, 'requested_normalized': normalized}
        captured = {}
        try:
            parameters = first.parameters
            source = fixture(48000)
            row.update(sample_rate=48000, block_size=128, frames=len(source), input_sha256=audio_hash(source))
            parameters['program'].raw_value = 4 / (len(PROGRAMS) - 1)
            captured['factory_delivery'] = self.host_audio(first, source, 48000, 128)
            factory_expected = normalized_controls({**DEFAULTS, 'Output': -3, 'Mode': 1, 'Drive': 35})
            # The worker starts before show_editor() enters its public native
            # loop. Cold hosted AppKit startup can exceed the interactive
            # feedback budget even after component delivery has succeeded.
            # Exact factory feedback gates readiness; subsequent interactive
            # Link moves retain their separate one-second deadline.
            feedback_started = time.monotonic()
            feedback_budget = 10.0
            deadline = feedback_started + feedback_budget
            factory_actual = {key: float(parameters[key].raw_value) for key in HOST_KEYS}
            factory_initial = dict(factory_actual)
            while factory_actual != factory_expected and time.monotonic() < deadline:
                time.sleep(.01)
                factory_actual = {key: float(parameters[key].raw_value) for key in HOST_KEYS}
            feedback_elapsed = time.monotonic() - feedback_started
            factory_state = bytes(first.raw_state)
            restored.raw_state = factory_state
            factory_component = {key: float(restored.parameters[key].raw_value) for key in HOST_KEYS}
            row.update(factory_expected_normalized=factory_expected,
                       factory_delivered_normalized=factory_actual,
                       factory_initial_controller_normalized=factory_initial,
                       factory_startup_feedback_budget_seconds=feedback_budget,
                       factory_startup_feedback_elapsed_seconds=feedback_elapsed,
                       factory_startup_ready=factory_actual == factory_expected,
                       factory_component_normalized_via_state_restore=factory_component,
                       factory_delivery_output_sha256=audio_hash(captured['factory_delivery']),
                       factory_state_sha256=hashlib.sha256(factory_state).hexdigest(),
                       program_delivery_barrier='Actual reset=False fixture callback, exact factory controller feedback and independent component-state restore before edited setters')
            self.assertEqual(parameters['program'].string_value, PROGRAMS[4])
            self.assertEqual(factory_actual, factory_expected,
                             'Factory program feedback must arrive before edited controls are written')
            self.assertEqual(factory_component, factory_expected,
                             'Factory component state differs from controller feedback')
            # Finish the factory program's audio/controller delivery before
            # editing. Its display alone does not prove callback delivery.
            parameters['link'].raw_value = 0.0
            for key in HOST_KEYS:
                if key != 'link':
                    parameters[key].raw_value = normalized[key]
            parameters['link'].raw_value = normalized['link']
            self.assertEqual({key: float(parameters[key].raw_value) for key in HOST_KEYS}, normalized)
            captured['edited_delivery'] = self.host_audio(first, source, 48000, 128)
            self.assertEqual({key: float(parameters[key].raw_value) for key in HOST_KEYS}, normalized)
            saved = bytes(first.raw_state)
            self.assertGreater(len(saved), 0)
            restored.raw_state = saved
            component_controls = {key: float(restored.parameters[key].raw_value) for key in HOST_KEYS}
            self.assertEqual(component_controls, normalized)
            row.update(edited_component_normalized_via_state_restore=component_controls,
                       edited_delivered_normalized={key: float(parameters[key].raw_value) for key in HOST_KEYS})
            self.assertEqual(restored.parameters['program'].string_value, PROGRAMS[4])
            self.assertEqual(bytes(restored.raw_state), saved)
            first_output = self.host_audio(first, source, 48000, 128, reset=True)
            restored_output = self.host_audio(restored, source, 48000, 128, reset=True)
            captured.update(first=first_output, restored=restored_output)
            self.assertEqual(raw_bytes(first_output), raw_bytes(restored_output),
                             'Actual VST3 raw state changed rendering after the same public reset=True initialization')
            self.assertEqual({key: float(first.parameters[key].raw_value) for key in HOST_KEYS}, normalized)
            self.assertEqual({key: float(restored.parameters[key].raw_value) for key in HOST_KEYS}, normalized)
            self.assertEqual(bytes(first.raw_state), saved)
            self.assertEqual(bytes(restored.raw_state), saved)
            # Exercise the exported host/state boundary, not a C++ processor call.
            rejection = 'plugin ignored unsupported state'
            try:
                restored.raw_state = b'not a VoxShift VST3 state'
            except (ValueError, RuntimeError) as error:
                rejection = type(error).__name__
            self.assertEqual({key: float(restored.parameters[key].raw_value) for key in HOST_KEYS}, normalized)
            self.assertEqual(restored.parameters['program'].string_value, PROGRAMS[4])
            self.assertEqual(bytes(restored.raw_state), saved)
            row.update(exact=True, state_bytes=len(saved), state_sha256=hashlib.sha256(saved).hexdigest(),
                       invalid_state_outcome=rejection, first_output_sha256=audio_hash(first_output),
                       restored_output_sha256=audio_hash(restored_output),
                       edited_delivery_output_sha256=audio_hash(captured['edited_delivery']),
                       state_audio_policy='Factory and edited controls delivered through actual reset=False callbacks before save; both replay renders use public reset=True initialization, full-array equality with no gain/delay/polarity fitting. This is saved-state replay, separate from reset=False native/export preservation.')
            self.report['checks'].append(row)
            self.save()
        except BaseException as error:
            row['error'] = repr(error)
            self.report['failures'].append(row)
            self.save()
            self.retain_postcondition_failure('state', error, captured)
            raise

    def test_04_actual_host_link_toggle_and_zero_pitch(self):
        captured = {}
        try:
            source = fixture(48000)
            base = {**DEFAULTS, 'Pitch': 6}
            off = normalized_controls(base)
            on = normalized_controls({**base, 'Link': 1})
            plugin, delivered = self.load(off)
            parameters = plugin.parameters
            parameters['link'].raw_value = 1.0
            self.assertEqual(float(parameters['link'].raw_value), 1.0)
            parameters['link'].raw_value = 0.0
            self.assertEqual({key: float(parameters[key].raw_value) for key in HOST_KEYS}, delivered)
            toggled = self.host_audio(plugin, source, 48000, 128)
            captured['toggled'] = toggled
            first_off = self.compare_case('link-off', source, 48000, 128, off)
            captured['first_off'] = first_off
            link_on = self.compare_case('link-on', source, 48000, 128, on)
            captured['link_on'] = link_on
            last_off = self.compare_case('link-off-repeat', source, 48000, 128, off)
            captured['last_off'] = last_off
            self.assertEqual(raw_bytes(toggled), raw_bytes(first_off), 'Actual Link off/on/off setters did not restore rendering')
            self.assertEqual(raw_bytes(first_off), raw_bytes(last_off))
            self.assertEqual(raw_bytes(first_off), raw_bytes(link_on),
                             'Enabling Link moved otherwise unchanged visible coordinates')
            zero_off = self.compare_case('link-zero-pitch-off', source, 48000, 128, normalized_controls(DEFAULTS))
            captured['zero_off'] = zero_off
            zero_on = self.compare_case('link-zero-pitch-on', source, 48000, 128, normalized_controls({**DEFAULTS, 'Link': 1}))
            captured['zero_on'] = zero_on
            self.assertEqual(raw_bytes(zero_off), raw_bytes(zero_on), 'Link changed sound with zero Pitch and Formant')
            self.report['checks'].append({'case': 'actual-host-link-toggle', 'exact': True,
                                          'off_on_off_setters_restore_readback_and_output': True,
                                          'enabling_link_preserves_coordinates_and_fresh_output': True,
                                          'zero_pitch_link_outputs_equal': True})
            self.save()
        except BaseException as error:
            self.retain_postcondition_failure('link', error, captured)
            raise

    def exercise_link_gestures(self, plugin):
        """One serialized external writer; the host services feedback delivery."""
        parameters = plugin.parameters
        source = fixture(48000)
        expected = normalized_controls(DEFAULTS)
        captured = {}
        steps = []

        def snapshot():
            return {key: float(parameters[key].raw_value) for key in HOST_KEYS}

        def settle(name):
            immediate = snapshot()
            output = self.host_audio(plugin, source, 48000, 128)
            captured[name] = output
            after_process = snapshot()
            deadline = time.monotonic() + 1.0
            actual = after_process
            while actual != expected and time.monotonic() < deadline:
                time.sleep(.01)
                actual = snapshot()
            row = {'step': name, 'expected_normalized': dict(expected),
                   'immediate_controller': immediate, 'after_process_controller': after_process,
                   'eventual_controller': actual, 'output_sha256': audio_hash(output),
                   'exact': actual == expected}
            steps.append(row)
            self.assertEqual(actual, expected,
                             'Coupled controller feedback did not reach the exact expected normalized pair: ' + name)

        try:
            # State validation precedes these gestures on the same instance.
            # Establish Neutral and then Link ON in separate real callbacks;
            # this is explicit interactive setup, not state/audio priming.
            parameters['program'].raw_value = 0.0
            settle('neutral_program_delivered')
            parameters['link'].raw_value = 1.0
            expected['link'] = 1.0
            settle('link_on_before_gestures')
            parameters['pitch_st'].raw_value = .75
            expected.update(pitch_st=.75, formant_st=.75)
            settle('pitch_moves_formant')
            parameters['formant_st'].raw_value = .625
            expected.update(pitch_st=.625, formant_st=.625)
            settle('formant_moves_pitch')

            # Deliver Link-off in its own actual callback. A VST3 host can
            # coalesce off/on writes in one parameter queue, so a rapid series
            # of setters is not an ordered multi-parameter transaction.
            parameters['link'].raw_value = 0.0
            expected['link'] = 0.0
            settle('unlink_before_offset_setup')
            parameters['pitch_st'].raw_value = .75
            parameters['formant_st'].raw_value = .875
            expected.update(pitch_st=.75, formant_st=.875)
            settle('independent_offset_coordinates_delivered')
            parameters['link'].raw_value = 1.0
            expected['link'] = 1.0
            settle('capture_nonzero_offset')
            parameters['pitch_st'].raw_value = 1.0
            expected.update(pitch_st=.875, formant_st=1.0)
            settle('joint_upper_bound')
            parameters['formant_st'].raw_value = 0.0
            expected.update(pitch_st=0.0, formant_st=.125)
            settle('joint_lower_bound')
            parameters['link'].raw_value = 0.0
            expected['link'] = 0.0
            settle('unlink_keeps_positions')
            parameters['pitch_st'].raw_value = .5
            expected['pitch_st'] = .5
            settle('unlinked_pitch_independent')
            parameters['formant_st'].raw_value = .375
            expected['formant_st'] = .375
            settle('unlinked_formant_independent')
        except BaseException as error:
            self.report['failures'].append({'case': 'visible-link-gestures', 'steps': steps})
            self.retain_postcondition_failure('visible-link-gestures', error, captured)
            raise
        self.report['checks'].append({'case': 'visible-link-gestures', 'exact': True,
                                      'steps': steps,
                                      'setter_policy': 'One external writer; actual callback and feedback barriers between Link-off, independent pair setup and Link-on. Interactive moves set only the primary control, never its counterpart.'})
        self.save()

    def test_05_actual_host_link_coordinates_and_edited_state_roundtrip(self):
        if current_thread() is not main_thread():
            self.skipTest('Pedalboard public editor lifecycle requires the main thread')
        plugin, _ = self.load(normalized_controls(DEFAULTS))
        # Actual VST3 construction belongs to the host's main thread. Keep
        # this second fresh instance untouched until the state exercise.
        restored = load_plugin(BUNDLE)
        close = Event()
        watchdog_fired = Event()
        errors = []
        editor_started = time.monotonic()
        editor_budget = 20.0

        def work():
            try:
                self.exercise_edited_state_roundtrip(plugin, restored)
                self.exercise_link_gestures(plugin)
            except BaseException as error:
                errors.append(error)
            finally:
                close.set()

        # Use the host's public editor lifecycle rather than creating a local
        # platform event-pump framework. One serialized external control writer
        # operates while the main thread services the actual native UI loop.
        worker = Thread(target=work, name='VoxShift-host-control-writer', daemon=True)

        def stop_on_deadline():
            watchdog_fired.set()
            close.set()

        watchdog = Timer(editor_budget, stop_on_deadline)
        watchdog.daemon = True
        worker.start()
        watchdog.start()
        try:
            plugin.show_editor(close)
        finally:
            close.set()
            watchdog.cancel()
            worker.join(timeout=3.0)
            self.report['editor_lifecycle'] = {
                'budget_seconds': editor_budget,
                'elapsed_seconds': time.monotonic() - editor_started,
                'watchdog_fired': watchdog_fired.is_set(),
                'worker_finished': not worker.is_alive(),
                'startup_readiness': 'Exact factory controller feedback within its separate ten-second startup gate before edited setters; interactive Link feedback remains one second',
            }
            self.save()
        self.assertFalse(worker.is_alive(), 'Actual host/editor control writer did not finish within the bounded window')
        self.assertFalse(watchdog_fired.is_set(), 'Actual host/editor lifecycle exceeded its bounded window')
        if errors:
            # Capture the component's own state on the main thread after the
            # host editor closes. Its canonical coordinates distinguish stale
            # controller feedback from an actual coupled-state error.
            before_state = {key: float(plugin.parameters[key].raw_value) for key in HOST_KEYS}
            state = bytes(plugin.raw_state)
            failure = self.destination / 'controller-feedback-postcondition-failure'
            failure.mkdir(exist_ok=True)
            (failure / 'after-editor-close.vst3-state').write_bytes(state)
            roots = []
            cursor = 0
            while True:
                start = state.find(b'<VOXSHIFT_VST3', cursor)
                if start < 0:
                    break
                end = state.find(b'/>', start)
                if end < 0:
                    break
                roots.append(dict(ET.fromstring(state[start:end+2]).attrib))
                cursor = end + 2
            details = {'case': 'controller-feedback-state-after-editor-close',
                'before_raw_state_controller': before_state,
                'after_raw_state_controller': {key: float(plugin.parameters[key].raw_value) for key in HOST_KEYS},
                'canonical_xml_roots': roots, 'state_bytes': len(state),
                'state_sha256': hashlib.sha256(state).hexdigest(), 'retained_state': str(failure)}
            write_json(failure / 'state-inspection.json', details)
            self.report['failures'].append(details)
            self.save()
            raise errors[0]
        for row in self.report['checks']:
            if row['case'] in ('visible-link-gestures', 'actual-host-state'):
                row.update(
                    event_loop='Pedalboard show_editor(close_event) public native editor lifecycle',
                    writer_policy='One serialized external parameter/audio writer while the main thread services the GUI; no arbitrary concurrent-writer guarantee')
        self.save()

    def test_06_actual_host_mono_negotiation_matches_duplicated_native_left(self):
        captured = {}
        try:
            stereo_source = fixture(48000)
            mono = stereo_source[:, :1].copy()
            duplicated = stereo(mono[:, 0])
            normalized = normalized_controls({**DEFAULTS, 'Pitch': -7, 'Formant': 3, 'Drive': 15, 'Mix': 72})
            plugin, delivered = self.load(normalized)
            actual = np.asarray(plugin(mono.T.copy(), 48000, buffer_size=128, reset=False), dtype=np.float32).T.copy()
            captured['actual_mono'] = actual
            self.assertEqual(actual.shape, mono.shape, 'Actual host did not negotiate mono input/output')
            self.assertTrue(np.isfinite(actual).all())
            self.assertEqual(plugin.reported_latency_samples, 2048)
            expected, native = render_native(NATIVE, duplicated, 48000, 128,
                                            native_controls(normalized), control_order=CONTROL_ORDER)
            captured['native_stereo'] = expected
            native_delivered = {key: native['readback'][parameter[0]]['normalized']
                                for key, parameter in zip(HOST_KEYS, PARAMETERS)}
            self.assertEqual(delivered, native_delivered)
            self.assertEqual(raw_bytes(actual), raw_bytes(expected[:, :1]),
                             'Actual mono VST3 differs from canonical duplicated-input native left output')
            self.report['checks'].append({'case': 'actual-host-mono', 'exact': True,
                'input_channels': 1, 'output_channels': actual.shape[1], 'sample_rate': 48000,
                'block_size': 128, 'frames': len(mono), 'input_sha256': audio_hash(mono),
                'vst3_output_sha256': audio_hash(actual), 'native_left_output_sha256': audio_hash(expected[:, :1]),
                'requested_normalized': normalized, 'vst3_normalized': delivered,
                'native_normalized': native_delivered, 'reported_latency_samples': 2048,
                'channel_policy': 'mono VST3 input compared with native stereo input duplicated from mono; exact left output'})
            self.save()
        except BaseException as error:
            self.retain_postcondition_failure('mono', error, captured)
            raise


if __name__ == '__main__':
    unittest.main()
