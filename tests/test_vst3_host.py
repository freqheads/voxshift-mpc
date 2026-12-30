"""Actual exported VST3/native boundary checks, using DSP Lab's real host loader.

Build both formats first. Unbuilt formats produce an explicit skip, not host
acceptance. Native/export cohorts retain reset=False and compare complete
float32 output bytes without gain/delay/polarity fitting or compensation.
VOXSHIFT_TEST_VST3_BUNDLE and VOXSHIFT_TEST_NATIVE_LIBRARY may select explicit
fresh artifacts; the repository defaults remain available when unset.
Saved-state replay compares complete output after the same public reset=True
initialization on each instance and reports that lifecycle separately.
Successful transient audio is disposable; failure audio and scalar provenance
survive in a fresh ignored measurements/vst3-host run directory.
"""
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import importlib.util
import os
from pathlib import Path
import platform
import shutil
import sys
from threading import Event, Thread, Timer, current_thread, main_thread
import time
import unittest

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
BUNDLE = Path(os.environ.get('VOXSHIFT_TEST_VST3_BUNDLE',
    str(ROOT / 'desktop/build/VoxShift_artefacts/Release/VST3/VoxShift.vst3'))).expanduser().resolve()
NATIVE = Path(os.environ.get('VOXSHIFT_TEST_NATIVE_LIBRARY',
    str(ROOT / 'plugins/VoxShift/build/native' / ('voxshift' + SUFFIX)))).expanduser().resolve()
AUDIO_HOST_KEYS = ('output_db', 'pitch_st', 'formant_st', 'link', 'mode', 'drive', 'mix', 'bypass')
HOST_KEYS = (*AUDIO_HOST_KEYS, 'live')
# The native renderer keeps its original eight physical sound controls. Live
# uses its existing explicit latency selector and is read back at appended 13;
# none of the released sound/control/telemetry indices move.
NATIVE_PARAMETER_NAMES = (
    'Output', 'Pitch', 'Formant', 'Link', 'Mode', 'Drive', 'Mix', 'Bypass',
    'Output Meter L', 'Output Meter R', 'Preset', 'Output Clip L', 'Output Clip R', 'Live')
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
    controls = {key: float(np.float32((physical[name] - lower) / (upper - lower)))
                for key, (name, lower, upper) in zip(AUDIO_HOST_KEYS, PARAMETERS)}
    live = float(physical.get('Live', 0))
    if live not in (0., 1.):
        raise ValueError('Live must be explicitly Off or On')
    controls['live'] = live
    return controls


def linked_snapshot(normalized):
    """Canonical bulk coordinates; enabling Link adopts Pitch for both knobs."""
    if set(normalized) != set(HOST_KEYS):
        raise ValueError('Every VST3 control, including Live, must be explicit')
    accepted = dict(normalized)
    if accepted['link'] >= .5:
        accepted['formant_st'] = accepted['pitch_st']
    return accepted


def native_controls(normalized):
    # The requested normalized Float is exactly representable in a Python
    # double. Decode it without display-text quantization; native render's
    # physical->normalized setter then delivers that same Float.
    if set(normalized) != set(HOST_KEYS):
        raise ValueError('Native comparison requires the accepted Live control')
    return {name: lower + normalized[key] * (upper - lower)
            for key, (name, lower, upper) in zip(AUDIO_HOST_KEYS, PARAMETERS)}


def native_latency_policy(normalized):
    if set(normalized) != set(HOST_KEYS) or normalized['live'] not in (0., 1.):
        raise ValueError('Native comparison requires an accepted boolean Live control')
    return 'adaptive' if normalized['live'] == 1. else 'fixed'


def native_snapshot(manifest):
    """Read the current native schema, preserving its original 13 fields."""
    snapshot = manifest['ui_snapshot']
    if tuple(item['index'] for item in snapshot) != tuple(range(14)):
        raise ValueError('Current native snapshot must retain the original 13 fields and Live at 13')
    if tuple(item['name'] for item in snapshot) != NATIVE_PARAMETER_NAMES:
        raise ValueError('Native parameter names/order changed')
    controls = {key: manifest['readback'][parameter[0]]['normalized']
                for key, parameter in zip(AUDIO_HOST_KEYS, PARAMETERS)}
    controls['live'] = float(snapshot[13]['normalized'])
    return controls


class HostControlContract(unittest.TestCase):
    """Consumer mapping checks; actual plugin acceptance remains below."""

    def test_live_is_explicit_without_changing_original_sound_controls(self):
        fixed = normalized_controls(DEFAULTS)
        live = normalized_controls({**DEFAULTS, 'Live': 1})
        self.assertEqual(set(fixed), set(HOST_KEYS))
        self.assertEqual(fixed['live'], 0.)
        self.assertEqual(live['live'], 1.)
        self.assertEqual({key: live[key] for key in AUDIO_HOST_KEYS},
                         {key: fixed[key] for key in AUDIO_HOST_KEYS})
        self.assertEqual(native_controls(fixed), native_controls(live))
        self.assertEqual(set(native_controls(live)), set(DEFAULTS))
        self.assertEqual(native_latency_policy(fixed), 'fixed')
        self.assertEqual(native_latency_policy(live), 'adaptive')

    def test_incomplete_or_nonboolean_live_is_not_silently_dropped(self):
        incomplete = normalized_controls(DEFAULTS)
        del incomplete['live']
        for mapping in (linked_snapshot, native_controls, native_latency_policy):
            with self.subTest(mapping=mapping.__name__), self.assertRaises(ValueError):
                mapping(incomplete)
        with self.assertRaises(ValueError):
            normalized_controls({**DEFAULTS, 'Live': .5})

    def test_native_snapshot_reads_appended_live_and_preserves_original13_order(self):
        accepted = normalized_controls({**DEFAULTS, 'Live': 1})
        manifest = {
            'readback': {parameter[0]: {'normalized': accepted[key]}
                         for key, parameter in zip(AUDIO_HOST_KEYS, PARAMETERS)},
            'ui_snapshot': [dict(index=index, name=name, normalized=1. if index == 13 else 0.)
                            for index, name in enumerate(NATIVE_PARAMETER_NAMES)]}
        self.assertEqual(native_snapshot(manifest), accepted)
        # This current-artifact check does not alter legacy 13-float saved-state
        # readers. An old native binary cannot certify the new Live contract.
        manifest['ui_snapshot'] = manifest['ui_snapshot'][:13]
        with self.assertRaises(ValueError):
            native_snapshot(manifest)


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
            'acceptance': 'Native/export reset=False cohorts require exact complete interleaved little-endian float32 output bytes without gain/delay/polarity fitting or compensation, finite samples and exact normalized Float readbacks including Live. Live off requires Studio2048; Live on requires actual rolling DSP with zero fixed queue for both neutral and shifted processing, with the same accepted policy in both formats. Saved-state replay separately requires exact complete output after the same public reset=True initialization; its actual callback delivery and reset policy are recorded in the state check.',
            'input_policy': 'Locally generated synthetic asymmetric harmonic vocal-like stereo,4096 leading zero frames, half-second body,8192 chronological zero tail; no recordings/resampling/normalization',
            'link_policy': 'Link ON snaps visible Formant to exact normalized Pitch; a changed linked gesture makes both coordinates equal the primary control through full endpoints; Link OFF retains both positions. Bulk native/export cases use the explicitly recorded accepted equal-coordinate snapshot.',
            'live_policy': 'Default Off; appended native index 13/VST3 audio index 8. Every current host/state snapshot includes Live; the native renderer keeps its original eight-control API and delivers Live through its explicit fixed/adaptive selector with actual index 13 readback. Legacy 13-float state readers are unchanged.',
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
        accepted = linked_snapshot(normalized)
        plugin = load_plugin(BUNDLE)
        self.assertEqual(plugin.name, 'VoxShift')
        parameters = plugin.parameters
        self.assertEqual(set(parameters), set(HOST_KEYS) | {'program'})
        self.assertEqual(float(parameters['live'].raw_value), 0., 'Fresh VST3 must default Live off')
        # The host's synthetic program parameter is distinct from the eight
        # sound controls plus Live; select it before all setters.
        parameters['program'].raw_value = program / (len(PROGRAMS) - 1)
        self.assertEqual(parameters['program'].string_value, PROGRAMS[program])
        # Whole snapshots use equal linked coordinates before enabling Link.
        # The interactive case separately verifies the actual ON snap from an
        # unequal unlinked pair; bulk setup does not imitate that gesture.
        parameters['link'].raw_value = 0.0
        for key in HOST_KEYS:
            if key != 'link':
                parameters[key].raw_value = accepted[key]
        parameters['link'].raw_value = accepted['link']
        delivered = {key: float(parameters[key].raw_value) for key in HOST_KEYS}
        self.assertEqual(delivered, accepted, 'Actual VST3 normalized delivery differs from the exact accepted linked snapshot')
        return plugin, delivered

    def host_audio(self, plugin, source, rate, block, *, reset=False, expected_latency=2048):
        output = plugin(source.T.copy(), rate, buffer_size=block, reset=reset)
        output = np.asarray(output, dtype=np.float32).T.copy()
        self.assertEqual(output.shape, source.shape)
        self.assertTrue(np.isfinite(output).all(), 'Nonfinite actual VST3 output')
        self.assertEqual(plugin.reported_latency_samples, expected_latency)
        return output

    def state_replay_snapshot(self, plugin, restored):
        """Explicit main-thread provider flush and public complete-state replay."""
        self.assertIs(current_thread(), main_thread(), 'Host state operations require the main thread')
        before = {key: float(plugin.parameters[key].raw_value) for key in HOST_KEYS}
        state = bytes(plugin.raw_state)  # Pedalboard 0.9.26 flushes its controller dispatcher here.
        after = {key: float(plugin.parameters[key].raw_value) for key in HOST_KEYS}
        restored.raw_state = state
        replayed = {key: float(restored.parameters[key].raw_value) for key in HOST_KEYS}
        return state, replayed, {
            'before_flush_host_cache': before, 'after_flush_host_cache': after,
            'state_replayed_controller': replayed,
            'scope': 'Public complete-state restore into a second real instance; host stream ordering applies. '
                     'This is state-replay evidence, not a direct component-state decoder or proof from a live controller cache.'}

    def compare_case(self, name, source, rate, block, normalized, program=0, *, expected_latency=2048):
        accepted = linked_snapshot(normalized)
        row = {'case': name, 'sample_rate': rate, 'block_size': block,
               'frames': len(source), 'program': program, 'input_sha256': audio_hash(source),
               'requested_normalized': normalized, 'accepted_normalized': accepted,
               'expected_latency_samples': expected_latency,
               'native_latency_policy_requested': native_latency_policy(accepted)}
        with audio_workspace() as temporary:
            try:
                plugin, delivered = self.load(normalized, program)
                actual = self.host_audio(plugin, source, rate, block, expected_latency=expected_latency)
                expected, native = render_native(NATIVE, source, rate, block, native_controls(accepted),
                                                 program=program, control_order=CONTROL_ORDER,
                                                 latency_policy=native_latency_policy(accepted))
                native_delivered = native_snapshot(native)
                row.update(vst3_normalized=delivered, native_normalized=native_delivered,
                           vst3_latency_samples=int(plugin.reported_latency_samples),
                           native_latency_samples=native['reported_latency_samples'],
                           native_latency_policy=native['latency_policy'],
                           vst3_output_sha256=audio_hash(actual), native_output_sha256=audio_hash(expected),
                           output_bytes=len(raw_bytes(actual)))
                (temporary / 'vst3.f32').write_bytes(raw_bytes(actual))
                (temporary / 'native.f32').write_bytes(raw_bytes(expected))
                self.assertEqual(native_delivered, delivered, 'Native and VST3 normalized controls differ')
                self.assertEqual(native['latency_policy']['effective'], native_latency_policy(accepted))
                self.assertEqual(native['reported_latency_samples'], expected_latency)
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
            live = self.compare_case('live-neutral-impulse', source, 48000, 128,
                                     normalized_controls({**DEFAULTS, 'Live': 1}), expected_latency=0)
            captured['live_neutral'] = live
            self.assertEqual([int(np.argmax(np.abs(live[:, channel]))) for channel in (0, 1)], [0, 0])
            live_dry = self.compare_case('live-bypassed-impulse', source, 48000, 128,
                normalized_controls({**DEFAULTS, 'Live': 1, 'Mix': 0, 'Bypass': 1}), expected_latency=0)
            captured['live_dry'] = live_dry
            self.assertEqual(raw_bytes(live_dry), raw_bytes(source),
                             'Live-on neutral Bypass must have the exact unbuffered dry timeline')
            captured['live_shifted'] = self.compare_case('live-shifted-impulse', source, 48000, 128,
                normalized_controls({**DEFAULTS, 'Live': 1, 'Pitch': 7, 'Formant': -3}), expected_latency=0)
            self.report['checks'].append({'case': 'actual-host-live-analytic-latency', 'exact': True,
                'accepted_live': 1., 'neutral_reported_samples': 0, 'neutral_peak_frames': [0, 0],
                'bypassed_dry_exact_unbuffered': True, 'analytic_dry_sha256': audio_hash(source),
                'shifted_reported_samples': 0,
                'native_comparison_policy': 'Explicit adaptive policy in native and accepted Live=1 in VST3; complete output bytes remain exact.'})
            self.save()
        except BaseException as error:
            self.retain_postcondition_failure('latency', error, captured)
            raise

    def test_03_actual_host_live_state_roundtrip(self):
        if current_thread() is not main_thread():
            self.skipTest('Pedalboard controller/state delivery requires the main thread')
        normalized = normalized_controls({**DEFAULTS, 'Live': 1})
        first, delivered = self.load(normalized)
        restored = load_plugin(BUNDLE)
        captured = {}
        try:
            source = fixture(48000)
            captured['delivery'] = self.host_audio(first, source, 48000, 128, expected_latency=0)
            saved, replayed, probe = self.state_replay_snapshot(first, restored)
            self.assertEqual(delivered, normalized)
            self.assertEqual(replayed, normalized, 'Current VST3 state did not restore Live on')
            self.assertGreater(len(saved), 0)
            self.assertEqual(bytes(restored.raw_state), saved)
            captured['first'] = self.host_audio(first, source, 48000, 128, reset=True, expected_latency=0)
            captured['restored'] = self.host_audio(restored, source, 48000, 128, reset=True, expected_latency=0)
            self.assertEqual(raw_bytes(captured['first']), raw_bytes(captured['restored']),
                             'Live-on complete state changed output after identical public resets')
            self.assertEqual(bytes(first.raw_state), saved)
            self.assertEqual(bytes(restored.raw_state), saved)
            self.report['checks'].append({'case': 'actual-host-live-state', 'exact': True,
                'sample_rate': 48000, 'block_size': 128, 'frames': len(source),
                'input_sha256': audio_hash(source), 'accepted_normalized': normalized,
                'delivered_normalized': delivered, 'state_replayed_normalized': replayed,
                'state_replay': probe, 'state_bytes': len(saved),
                'state_sha256': hashlib.sha256(saved).hexdigest(),
                'first_output_sha256': audio_hash(captured['first']),
                'restored_output_sha256': audio_hash(captured['restored']),
                'reported_latency_samples': 0,
                'lifecycle': 'Live=1 set before first preparation; state serialized/replayed on main; both complete renders use reset=True with no fitted delay/gain.'})
            self.save()
        except BaseException as error:
            self.retain_postcondition_failure('live-state', error, captured)
            raise

    def exercise_edited_state_roundtrip(self, first, restored):
        """Serialize program, control and state operations on the main thread."""
        normalized = normalized_controls({**DEFAULTS, 'Pitch': 5, 'Formant': -2, 'Drive': 37, 'Mix': 61})
        # Non-display-grid values exercise storage of normalized Float controls.
        normalized.update(output_db=float(np.float32(.2712345)), formant_st=float(np.float32(.713579)), mix=float(np.float32(.424242)))
        row = {'case': 'actual-host-state', 'program': 4, 'requested_normalized': normalized}
        captured = {}
        try:
            parameters = first.parameters
            source = fixture(48000)
            row.update(sample_rate=48000, block_size=128, frames=len(source), input_sha256=audio_hash(source))
            # Drain fresh bulk-setup input queues before selecting another program.
            captured['initial_delivery'] = self.host_audio(first, source, 48000, 128)
            bytes(first.raw_state)  # Explicit main-thread controller delivery boundary.
            parameters['program'].raw_value = 4 / (len(PROGRAMS) - 1)
            captured['factory_delivery'] = self.host_audio(first, source, 48000, 128)
            factory_expected = normalized_controls({**DEFAULTS, 'Output': -3, 'Mode': 1, 'Drive': 35})
            factory_state, factory_replayed, factory_probe = self.state_replay_snapshot(first, restored)
            row.update(factory_expected_normalized=factory_expected,
                       factory_state_replayed_normalized=factory_replayed,
                       factory_delivery_probe=factory_probe,
                       factory_delivery_output_sha256=audio_hash(captured['factory_delivery']),
                       factory_state_sha256=hashlib.sha256(factory_state).hexdigest(),
                       program_delivery_barrier='Main-thread actual reset=False callback, explicit provider dispatcher flush and public state replay before edited setters')
            self.assertEqual(parameters['program'].string_value, PROGRAMS[4])
            self.assertEqual(factory_replayed, factory_expected,
                             'Factory state replay must match before edited controls are written')
            # A dispatcher flush does not refresh the first instance's stale
            # controller/cache values. Publicly restore its accepted factory
            # state before edits, so Mode 0 is a real change from factory Mode .5.
            # This explicit setup restore resets DSP history on the next block;
            # it occurs before edited delivery, never within the uneven burst.
            first.raw_state = factory_state
            factory_synced = {key: float(first.parameters[key].raw_value) for key in HOST_KEYS}
            self.assertEqual(factory_synced, factory_expected)
            self.assertEqual(bytes(first.raw_state), factory_state)
            row.update(factory_setup_synchronized_normalized=factory_synced,
                       factory_setup_policy='Main-thread public restore of the already accepted factory state synchronizes controller/cache; it requests a DSP-history reset before edited delivery.')
            parameters['link'].raw_value = 0.0
            for key in HOST_KEYS:
                if key != 'link':
                    parameters[key].raw_value = normalized[key]
            parameters['link'].raw_value = normalized['link']
            self.assertEqual({key: float(parameters[key].raw_value) for key in HOST_KEYS}, normalized)
            captured['edited_delivery'] = self.host_audio(first, source, 48000, 128)
            self.assertEqual({key: float(parameters[key].raw_value) for key in HOST_KEYS}, normalized)
            saved, replayed_controls, edited_probe = self.state_replay_snapshot(first, restored)
            self.assertGreater(len(saved), 0)
            self.assertEqual(replayed_controls, normalized)
            row.update(edited_state_replayed_normalized=replayed_controls, edited_delivery_probe=edited_probe,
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

    def test_04_actual_host_link_snap_static_states_and_zero_pitch(self):
        captured = {}
        try:
            source = fixture(48000)
            base = {**DEFAULTS, 'Pitch': 6}
            off = normalized_controls(base)
            on = normalized_controls({**base, 'Link': 1})
            snapped_off = normalized_controls({**base, 'Formant': 6})
            first_off = self.compare_case('link-off-before-snap', source, 48000, 128, off)
            captured['first_off'] = first_off
            link_on = self.compare_case('link-on-snapped', source, 48000, 128, on)
            captured['link_on'] = link_on
            after_snap = self.compare_case('link-off-after-snap', source, 48000, 128, snapped_off)
            captured['after_snap'] = after_snap
            self.assertEqual(raw_bytes(link_on), raw_bytes(after_snap),
                             'Equal visible coordinates differ between ordinary linked and unlinked static rendering')
            self.assertNotEqual(raw_bytes(first_off), raw_bytes(link_on),
                                'Snapping Formant from 0 to +6 did not change this wet diagnostic output')
            zero_off = self.compare_case('link-zero-pitch-off', source, 48000, 128, normalized_controls(DEFAULTS))
            captured['zero_off'] = zero_off
            zero_on = self.compare_case('link-zero-pitch-on', source, 48000, 128, normalized_controls({**DEFAULTS, 'Link': 1}))
            captured['zero_on'] = zero_on
            self.assertEqual(raw_bytes(zero_off), raw_bytes(zero_on), 'Link changed sound with zero Pitch and Formant')
            self.report['checks'].append({'case': 'actual-host-link-static-snap', 'exact': True,
                                          'linked_snapshot_formant_equals_pitch': True,
                                          'equal_linked_and_unlinked_coordinates_have_equal_output': True,
                                          'original_unequal_coordinates_have_different_output': True,
                                          'zero_pitch_link_outputs_equal': True})
            self.save()
        except BaseException as error:
            self.retain_postcondition_failure('link', error, captured)
            raise

    def exercise_link_gestures(self, plugin, restored):
        """Main-thread transactions with actual callback and state-flush barriers."""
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
            state, actual, probe = self.state_replay_snapshot(plugin, restored)
            row = {'step': name, 'expected_normalized': dict(expected),
                   'immediate_host_cache': immediate, 'after_process_host_cache': after_process,
                   'state_replay': probe, 'state_sha256': hashlib.sha256(state).hexdigest(),
                   'output_sha256': audio_hash(output),
                   'exact': actual == expected}
            steps.append(row)
            self.assertEqual(actual, expected,
                             'State replay differs from the exact expected normalized pair: ' + name)
            return state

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
            parameters['formant_st'].raw_value = .75
            settle('same_value_formant_echo_keeps_accepted_pair')
            parameters['formant_st'].raw_value = .625
            expected.update(pitch_st=.625, formant_st=.625)
            settle('formant_moves_pitch')

            # Deliver Link-off in its own actual callback. A VST3 host can
            # coalesce off/on writes and separately defer controller updates.
            # Every transaction also completes a main-thread provider flush.
            parameters['link'].raw_value = 0.0
            expected['link'] = 0.0
            independent_setup = settle('unlink_keeps_equal_positions')
            # Bulk independent setup must start with synchronized caches too:
            # Pitch .75 otherwise equals its stale pre-Formant-move cache and
            # may be suppressed although accepted Pitch is now .625.
            plugin.raw_state = independent_setup
            self.assertEqual(snapshot(), expected)
            steps[-1]['independent_setup_policy'] = 'Main-thread public restore synchronizes the accepted unlinked setup before the unequal pair; resets history on its next callback. No restore occurs in the 96-gesture burst.'
            parameters['pitch_st'].raw_value = .75
            parameters['formant_st'].raw_value = .875
            expected.update(pitch_st=.75, formant_st=.875)
            settle('independent_unequal_coordinates_delivered')
            parameters['link'].raw_value = 1.0
            expected.update(link=1.0, formant_st=.75)
            settle('enable_snaps_formant_to_unchanged_pitch')
            parameters['pitch_st'].raw_value = 1.0
            expected.update(pitch_st=1.0, formant_st=1.0)
            settle('pitch_reaches_full_upper_endpoint')
            parameters['formant_st'].raw_value = 0.0
            expected.update(pitch_st=0.0, formant_st=0.0)
            settle('formant_reaches_full_lower_endpoint')
            parameters['formant_st'].raw_value = 1.0
            expected.update(pitch_st=1.0, formant_st=1.0)
            settle('formant_reaches_full_upper_endpoint')
            parameters['pitch_st'].raw_value = 0.0
            expected.update(pitch_st=0.0, formant_st=0.0)
            settle('pitch_reaches_full_lower_endpoint')
            pitch_float = float(np.float32(.713579))
            parameters['pitch_st'].raw_value = pitch_float
            expected.update(pitch_st=pitch_float, formant_st=pitch_float)
            settle('pitch_preserves_exact_non_grid_float_in_both_controls')
            formant_float = float(np.float32(.2712345))
            parameters['formant_st'].raw_value = formant_float
            expected.update(pitch_st=formant_float, formant_st=formant_float)
            settle('formant_preserves_exact_non_grid_float_in_both_controls')
            parameters['link'].raw_value = 0.0
            expected['link'] = 0.0
            settle('unlink_keeps_positions')
            parameters['pitch_st'].raw_value = .5
            expected['pitch_st'] = .5
            settle('unlinked_pitch_independent')
            parameters['formant_st'].raw_value = .375
            expected['formant_st'] = .375
            settle('unlinked_formant_independent')
            parameters['link'].raw_value = 1.0
            expected.update(link=1.0, formant_st=.5)
            settle('relink_snaps_to_current_pitch')
            parameters['link'].raw_value = 0.0
            expected['link'] = 0.0
            settle('final_unlink_keeps_both_positions')
        except BaseException as error:
            self.report['failures'].append({'case': 'actual-host-link-gestures', 'steps': steps})
            self.retain_postcondition_failure('actual-host-link-gestures', error, captured)
            raise
        self.report['checks'].append({'case': 'actual-host-link-gestures', 'exact': True,
                                      'steps': steps,
                                      'setter_policy': 'One main-thread writer; actual callback and explicit provider raw_state flush/state-replay barriers between Link-off, independent unequal pair setup and Link-on. Enabling Link must leave Pitch unchanged and snap Formant exactly to Pitch. Moves set only the primary control and require exact state-replayed Float equality through both endpoints; disabling preserves positions. Visible controller publication is checked separately.'})
        self.save()

    def exercise_uneven_link_burst(self, plugin, restored):
        """Main-thread primary gestures with exact public state replay per callback."""
        parameters = plugin.parameters
        source = fixture(48000)
        block = 128
        expected = normalized_controls({**DEFAULTS, 'Link': 1})
        steps, outputs = [], []
        cursor = 0

        def controller():
            return {key: float(parameters[key].raw_value) for key in HOST_KEYS}

        def replay():
            state, actual, probe = self.state_replay_snapshot(plugin, restored)
            return actual, hashlib.sha256(state).hexdigest(), probe

        try:
            parameters['link'].raw_value = 1.0
            outputs.append(self.host_audio(plugin, source[:block], 48000, block))
            cursor += block
            baseline, baseline_state_hash, baseline_probe = replay()
            self.assertEqual(baseline, expected, 'Uneven Link burst baseline state replay is incorrect')
            for index in range(96):
                primary = 'formant_st' if index % 17 == 8 else 'pitch_st'
                value = float(np.float32(((index * 37 + 11) % 101) / 100))
                if index == 0:
                    value = 0.0
                elif index == 1:
                    value = 1.0
                elif index == 95:
                    value = float(np.float32(.7312345))
                parameters[primary].raw_value = value
                immediate = controller()
                output = self.host_audio(plugin, source[cursor:cursor + block], 48000, block)
                outputs.append(output)
                after_callback = controller()
                expected.update(pitch_st=value, formant_st=value)
                replayed, state_hash, probe = replay()
                row = {'index': index, 'primary': primary, 'requested_normalized': value,
                       'input_frame_start': cursor, 'frames': block,
                       'expected_normalized': dict(expected),
                       'immediate_controller': immediate,
                       'after_callback_controller': after_callback,
                       'state_replayed_normalized': replayed, 'state_replay': probe,
                       'state_sha256': state_hash, 'output_sha256': audio_hash(output),
                       'exact_state_replay': replayed == expected}
                steps.append(row)
                self.assertEqual(replayed, expected,
                                 'Linked state-replayed coordinates diverged during uneven serialized burst: ' + str(index))
                cursor += block
            # Drain the same chronological fixture, including its zero tail,
            # without another gesture or an intermediate feedback wait.
            outputs.append(self.host_audio(plugin, source[cursor:], 48000, block))
            actual = controller()
            final_replayed, final_state_hash, final_probe = replay()
            self.assertEqual(final_replayed, expected, 'Linked state replay drifted after the burst tail')
            complete_output = np.concatenate(outputs)
            self.assertEqual(complete_output.shape, source.shape)
            self.report['checks'].append({'case': 'actual-host-link-uneven-burst', 'exact': True,
                'sample_rate': 48000, 'block_size': block, 'frames': len(source),
                'input_sha256': audio_hash(source), 'output_sha256': audio_hash(complete_output),
                'baseline_state_replayed_normalized': baseline, 'baseline_state_sha256': baseline_state_hash,
                'baseline_state_replay': baseline_probe,
                'primary_writes': {'pitch_st': 90, 'formant_st': 6}, 'steps': steps,
                'final_host_cache': actual, 'final_state_replayed_normalized': final_replayed,
                'final_state_replay': final_probe,
                'final_state_sha256': final_state_hash,
                'delivery_policy': 'One main-thread writer, one primary write before each 128-frame callback; no counterpart setter or intermediate controller-feedback wait. Each callback is followed by an explicit provider raw_state flush/public replay into the second real instance. Immediate host caches are diagnostic only. Exact one-second visible feedback checks are separate.',
                'audio_scope': 'Finite chronological actual-host continuation after the preceding Link gestures, with the complete declared fixture and tail. Output hashes are provenance; this control-delivery stress is separate from native/export static waveform equality and does not claim arbitrary concurrent-writer safety.'})
            self.save()
        except BaseException as error:
            self.report['failures'].append({'case': 'actual-host-link-uneven-burst', 'steps': steps,
                                            'error': repr(error)})
            self.retain_postcondition_failure('actual-host-link-uneven-burst', error,
                {'output': np.concatenate(outputs)} if outputs else {})
            raise

    def test_05_actual_host_link_coordinates_and_edited_state_roundtrip(self):
        if current_thread() is not main_thread():
            self.skipTest('Pedalboard controller/state delivery requires the main thread')
        plugin, _ = self.load(normalized_controls(DEFAULTS))
        restored = load_plugin(BUNDLE)
        try:
            self.exercise_edited_state_roundtrip(plugin, restored)
            self.exercise_link_gestures(plugin, restored)
            self.exercise_uneven_link_burst(plugin, restored)
        except BaseException:
            state, replayed, probe = self.state_replay_snapshot(plugin, restored)
            failure = self.destination / 'main-thread-state-postcondition-failure'
            failure.mkdir(exist_ok=True)
            (failure / 'state.vst3-state').write_bytes(state)
            # Pedalboard wraps encoded component/controller streams. Preserve
            # small state bytes in uploaded JSON; a raw XML scan cannot decode it.
            write_json(failure / 'state-inspection.json', {
                'case': 'main-thread-state-after-failure', 'state_replay': probe,
                'state_bytes': len(state), 'state_sha256': hashlib.sha256(state).hexdigest(),
                'raw_state_hex': state.hex(), 'state_replayed_normalized': replayed})
            raise

    def test_07_actual_host_visible_link_feedback(self):
        if current_thread() is not main_thread():
            self.skipTest('Pedalboard public editor lifecycle requires the main thread')
        source = fixture(48000)
        editor_started = time.monotonic()
        editor_budget = 20.0
        lifecycles = []
        for primary, value in (('pitch_st', .75), ('formant_st', .625)):
            # Each instance has one changed worker gesture. Complete all bulk
            # and state work on main before entering the blocking editor loop.
            plugin, _ = self.load(normalized_controls(DEFAULTS))
            restored = load_plugin(BUNDLE)
            self.host_audio(plugin, source, 48000, 128)
            bytes(plugin.raw_state)
            parameters = plugin.parameters
            parameters['program'].raw_value = 4 / (len(PROGRAMS) - 1)
            parameters['link'].raw_value = 1.0
            self.host_audio(plugin, source, 48000, 128)
            factory_expected = normalized_controls({**DEFAULTS, 'Output': -3, 'Mode': 1, 'Drive': 35, 'Link': 1})
            _, factory_replayed, factory_probe = self.state_replay_snapshot(plugin, restored)
            self.assertEqual(factory_replayed, factory_expected)
            expected = dict(factory_expected, pitch_st=value, formant_st=value)
            close = Event()
            watchdog_fired = Event()
            errors, captured = [], {}
            row = {'case': 'visible-link-feedback', 'primary': primary,
                   'requested_normalized': value, 'expected_normalized': expected,
                   'factory_state_replay': factory_probe,
                   'sample_rate': 48000, 'block_size': 128, 'frames': len(source),
                   'input_sha256': audio_hash(source)}

            def snapshot():
                return {key: float(parameters[key].raw_value) for key in HOST_KEYS}

            def work():
                try:
                    # Program feedback changes several cache coordinates, so
                    # equality observes actual editor-loop delivery, not a cache
                    # already filled by our explicit setters. Preserve the
                    # separate ten-second cold-start gate and one-second move.
                    started = time.monotonic()
                    factory = snapshot()
                    row['factory_initial_host_cache'] = factory
                    while factory != factory_expected and time.monotonic() - started < 10.0 and not close.is_set():
                        time.sleep(.01)
                        factory = snapshot()
                    row.update(factory_feedback_normalized=factory,
                               factory_feedback_budget_seconds=10.0,
                               factory_feedback_elapsed_seconds=time.monotonic() - started)
                    self.assertEqual(factory, factory_expected, 'Factory editor feedback did not establish readiness')
                    # JUCE performEdit readback also enters Pedalboard's next
                    # input queue. Drain that stable feedback before the sole
                    # changed primary; no state call or peer setter runs here.
                    captured['feedback_drain'] = self.host_audio(plugin, source, 48000, 128)
                    self.assertEqual(snapshot(), factory_expected)
                    parameters[primary].raw_value = value
                    row['immediate_host_cache'] = snapshot()
                    captured['gesture'] = self.host_audio(plugin, source, 48000, 128)
                    actual = snapshot()
                    row['after_process_host_cache'] = actual
                    started = time.monotonic()
                    while actual != expected and time.monotonic() - started < 1.0 and not close.is_set():
                        time.sleep(.01)
                        actual = snapshot()
                    row.update(eventual_controller=actual, feedback_budget_seconds=1.0,
                               feedback_elapsed_seconds=time.monotonic() - started)
                    self.assertEqual(actual, expected, 'Visible linked feedback did not reach the exact normalized pair')
                except BaseException as error:
                    errors.append(error)
                finally:
                    close.set()

            def stop_on_deadline():
                watchdog_fired.set()
                close.set()

            remaining = editor_budget - (time.monotonic() - editor_started)
            self.assertGreater(remaining, 0, 'Actual host/editor lifecycle exceeded its twenty-second budget')
            worker = Thread(target=work, name='VoxShift-single-gesture-writer', daemon=True)
            watchdog = Timer(remaining, stop_on_deadline)
            watchdog.daemon = True
            worker.start()
            watchdog.start()
            try:
                plugin.show_editor(close)
            finally:
                close.set()
                watchdog.cancel()
                worker.join(timeout=3.0)
                lifecycles.append({'primary': primary, 'worker_finished': not worker.is_alive(),
                                   'watchdog_fired': watchdog_fired.is_set()})
                self.report['editor_lifecycle'] = {'budget_seconds': editor_budget,
                    'elapsed_seconds': time.monotonic() - editor_started, 'instances': lifecycles}
                self.save()
            self.assertFalse(worker.is_alive(), 'Actual host/editor writer did not finish within its bounded window')
            self.assertFalse(watchdog_fired.is_set(), 'Actual host/editor lifecycle exceeded its bounded window')
            state, replayed, probe = self.state_replay_snapshot(plugin, restored)
            row.update(final_state_replay=probe, final_state_sha256=hashlib.sha256(state).hexdigest(),
                       output_sha256={name: audio_hash(output) for name, output in captured.items()},
                       writer_policy='One changed primary per fresh instance after exact factory feedback and a callback draining that feedback. State operations occur on main outside the public editor lifecycle.',
                       scope='Actual native editor loop and programmatic host setter; no GUI-touch or arbitrary concurrent-writer claim')
            if errors:
                row['error'] = repr(errors[0])
                self.report['failures'].append(row)
                self.retain_postcondition_failure('visible-link-feedback-' + primary, errors[0], captured)
                raise errors[0]
            self.assertEqual(replayed, expected, 'Linked state replay drifted after editor close/provider flush')
            row['exact'] = True
            self.report['checks'].append(row)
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
                                            native_controls(normalized), control_order=CONTROL_ORDER,
                                            latency_policy=native_latency_policy(normalized))
            captured['native_stereo'] = expected
            native_delivered = native_snapshot(native)
            self.assertEqual(delivered, native_delivered)
            self.assertEqual(native['latency_policy']['effective'], native_latency_policy(normalized))
            self.assertEqual(native['reported_latency_samples'], 2048)
            self.assertEqual(raw_bytes(actual), raw_bytes(expected[:, :1]),
                             'Actual mono VST3 differs from canonical duplicated-input native left output')
            self.report['checks'].append({'case': 'actual-host-mono', 'exact': True,
                'input_channels': 1, 'output_channels': actual.shape[1], 'sample_rate': 48000,
                'block_size': 128, 'frames': len(mono), 'input_sha256': audio_hash(mono),
                'vst3_output_sha256': audio_hash(actual), 'native_left_output_sha256': audio_hash(expected[:, :1]),
                'requested_normalized': normalized, 'vst3_normalized': delivered,
                'native_normalized': native_delivered, 'reported_latency_samples': 2048,
                'native_latency_policy': native['latency_policy'],
                'channel_policy': 'mono VST3 input compared with native stereo input duplicated from mono; exact left output'})
            self.save()
        except BaseException as error:
            self.retain_postcondition_failure('mono', error, captured)
            raise


if __name__ == '__main__':
    unittest.main()
