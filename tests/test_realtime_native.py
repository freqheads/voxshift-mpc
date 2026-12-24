"""Setup-profile boundaries; normal discovery does not build or render audio."""
from pathlib import Path
import ctypes as C
import json
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from dsp_lab.provenance import sha256

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'comparison'))
import pitch_guard_vocals
import realtime_native
import realtime_vocals


CUSTOM = {
    'maxCaptureIntervalMs': 1,
    'modelGainTimeSeconds': .00035,
    'minimumPitchWindowPeriods': 1,
    'maximumFormantSemitones': 24,
    'initializePitchFromFirstEstimate': True,
    'invalidateModelOnUnvoiced': True,
    'stabilizeTargetPhase': False,
    'envelopeProfile': 'r4SignificantLines',
}
ADAPTIVE = {
    **CUSTOM,
    'stabilizeTargetPhase': True,
    'scaleSourcePhaseResiduals': True,
    'adaptivePitchAnalysis': True,
    'allowProvisionalPitch': True,
    'preferStableYinOnCrossingConflict': False,
    'analysisReference': 'stableEnergyChannel',
    'cycleTransformMode': 'adaptiveSourceOversampled',
    'envelopeProfile': 'vocal180Hz2F0',
}


class NativeSetupProfiles(unittest.TestCase):
    def test_natural_source_line_profile_is_explicit_and_read_back(self):
        profile = {'envelopeProfile': 'sourceLineNaturalCubic'}
        self.assertEqual(realtime_native.validate_settings(profile), profile)
        self.assertIn('vox::CycleEnvelopeProfile::sourceLineNaturalCubic',
                      realtime_native.prepare_sequence(profile))
        self.assertIn('sourceLineNaturalCubic', realtime_native.observer_export_v2())
        self.assertNotIn('sourceLineNaturalCubic', realtime_native.prepare_sequence(None))

    def test_stable_yin_conflict_preference_is_explicit_and_read_back(self):
        name = 'preferStableYinOnCrossingConflict'
        for flag in (True, False):
            self.assertEqual(realtime_native.validate_settings({name: flag}), {name: flag})
            self.assertIn('realtimeSettings.' + name + '=' + str(flag).lower() + ';',
                          realtime_native.prepare_sequence({name: flag}))
        for value in (0, 1, 'true', None):
            with self.assertRaises(ValueError):
                realtime_native.validate_settings({name: value})
        self.assertNotIn(name, realtime_native.prepare_sequence(None))
        self.assertIn('settings.' + name, realtime_native.observer_export_v2())
        self.assertIn('value.pitchConflictOverrides', realtime_native.observer_export_v2())
        self.assertIn('value.pitchConfirmedDespiteCrossingConflict', realtime_native.observer_export_v2())

    def test_observer_version_rejects_invalid_values_before_destination(self):
        for version in (True, False, 0, 4, '2', 2., None, [], {}):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as temporary:
                project = Path(temporary) / 'project'
                with self.assertRaises(ValueError):
                    realtime_native.generate(project, observer_version=version)
                self.assertFalse(project.exists())
                with self.assertRaises(ValueError):
                    realtime_native.observe(object(), None, observer_version=version)

    def test_v2_generation_preserves_v1_export_and_adds_only_explicit_abi(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)
            default = realtime_native.generate(path / 'default')
            explicit = realtime_native.generate(path / 'v1', observer_version=1)
            current = realtime_native.generate(path / 'v2', ADAPTIVE, observer_version=2)
            text = (path / 'default/src/VoxShift.cpp').read_text()
            self.assertEqual(text, (path / 'v1/src/VoxShift.cpp').read_text())
            self.assertEqual(default, explicit)
            self.assertNotIn('observer_version', default)
            self.assertNotIn('voxshift_realtime_observer_v2', text)
            self.assertNotIn('realtimeSettings()const', text)
            newer = (path / 'v2/src/VoxShift.cpp').read_text()
            self.assertIn(realtime_native.observer_export(), newer)
            self.assertIn(realtime_native.observer_export_v2(), newer)
            self.assertEqual(newer.count('auto realtimeSettings()const'), 1)
            self.assertEqual(current['observer_version'], 2)
            self.assertEqual(current['setup_settings'], ADAPTIVE)
            self.assertIn('sourcePhaseFailures', newer)
            self.assertIn('pitchEvidenceOldestAgeSamples', newer)
            self.assertIn('analysisReferenceSwitches', newer)

    def test_observe_v2_reads_detached_complete_payload_and_checks_boundary(self):
        settings = {
            **{name: ADAPTIVE[name] for name in realtime_native.NUMERIC_SETTINGS},
            **{name: ADAPTIVE[name] for name in realtime_native.BOOLEAN_SETTINGS},
            **{name: ADAPTIVE[name] for name in realtime_native.ENUM_SETTINGS},
        }
        payload = {'schema': 'voxshift-realtime-observer-v2', 'observation': {
            'samples': 2**63+7, 'sourcePhaseFailures': 9, 'pitchProvisional': True},
            'settings': settings, 'sourcePhaseC1': {'coefficient': [[0., 1.], [-1., 0.]],
                                                   'peakMagnitude': [1., 1.]}}

        class Query:
            def __init__(self, encoded):
                self.encoded = encoded
                self.calls = 0

            def __call__(self, effect, destination, count):
                self.calls += 1
                if destination is not None and count >= len(self.encoded):
                    C.memmove(destination, self.encoded, len(self.encoded))
                return len(self.encoded)

        def library(value):
            return SimpleNamespace(voxshift_realtime_observer_v2=Query(
                json.dumps(value).encode() + b'\0'))

        native = library(payload)
        observed = realtime_native.observe(native, None, observer_version=2)
        self.assertEqual(observed, payload)
        self.assertEqual(native.voxshift_realtime_observer_v2.calls, 2)
        self.assertIsNot(observed['settings'], settings)
        for invalid in (
                {**payload, 'schema': 'voxshift-realtime-observer-v1'},
                {**payload, 'settings': {}},
                {**payload, 'settings': {**settings, 'cycleTransformMode': 'INVALID'}},
                {**payload, 'observation': {'samples': float('nan')}},
                {**payload, 'observation': None}):
            with self.subTest(payload=invalid), self.assertRaises(ValueError):
                realtime_native.observe(library(invalid), None, observer_version=2)
        short = SimpleNamespace(voxshift_realtime_observer_v2=Query(b'\0'))
        with self.assertRaises(ValueError):
            realtime_native.observe(short, None, observer_version=2)
        oversized = SimpleNamespace(voxshift_realtime_observer_v2=Query(b'x'*16385))
        with self.assertRaises(ValueError):
            realtime_native.observe(oversized, None, observer_version=2)

    def test_accepts_partial_settings_and_copies_input(self):
        for settings in ({}, CUSTOM, ADAPTIVE, {'modelGainTimeSeconds': .00015},
                         {'maxCaptureIntervalMs': 0, 'minimumPitchWindowPeriods': 2,
                          'maximumFormantSemitones': 12}):
            with self.subTest(settings=settings):
                validated = realtime_native.validate_settings(settings)
                self.assertEqual(validated, settings)
                self.assertIsNot(validated, settings)
        for name, (_, values) in realtime_native.ENUM_SETTINGS.items():
            for value in values:
                with self.subTest(name=name, value=value):
                    self.assertEqual(realtime_native.validate_settings({name: value}),
                                     {name: value})

    def test_rejects_unknown_fields_and_cpp_injection(self):
        for settings in (None, [], 'text', {'unknown': 1}, {0: 1},
                         {'envelopeProfile': 'r4SignificantLines;std::abort()'},
                         {'maxCaptureIntervalMs': '1;std::abort()'}):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                realtime_native.validate_settings(settings)

    def test_rejects_invalid_numeric_types_nonfinite_and_ranges(self):
        invalid = {
            'maxCaptureIntervalMs': [-1, 5.000001],
            'modelGainTimeSeconds': [-1, 0],
            'minimumPitchWindowPeriods': [-.01, 2.000001],
            'maximumFormantSemitones': [11.999, 24.001],
        }
        for name, values in invalid.items():
            for value in [*values, True, False, None, '1', [], {},
                          float('nan'), float('inf'), -float('inf'), 10**400]:
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    realtime_native.validate_settings({name: value})

    def test_flags_require_actual_json_booleans(self):
        for name in realtime_native.BOOLEAN_SETTINGS:
            for value in (0, 1, 0., 'true', None, [], {}):
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    realtime_native.validate_settings({name: value})
        for name in realtime_native.BOOLEAN_SETTINGS:
            for value in (True, False):
                self.assertEqual(realtime_native.validate_settings({name: value}),
                                 {name: value})

    def test_enums_reject_wrong_types_unknown_spellings_and_cpp(self):
        for name in realtime_native.ENUM_SETTINGS:
            for value in (1, True, None, [], {}, 'unknown', 'fixed2048;std::abort()',
                          'vox::CycleTransformMode::fixed2048', 'LegacyMid'):
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    realtime_native.validate_settings({name: value})

    def test_json_loader_rejects_duplicate_unknown_and_nonfinite_fields(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'settings.json'
            for text in ('{"maxCaptureIntervalMs":1,"maxCaptureIntervalMs":2}',
                         '{"maxCaptureIntervalMs":NaN}', '{"modelGainTimeSeconds":Infinity}',
                         '{"unknown":true}', '[]'):
                with self.subTest(text=text):
                    path.write_text(text)
                    with self.assertRaises(ValueError):
                        realtime_native.load_settings(path)
            path.write_text('{"maxCaptureIntervalMs":1,"stabilizeTargetPhase":false}')
            self.assertEqual(realtime_native.load_settings(path),
                             {'maxCaptureIntervalMs': 1, 'stabilizeTargetPhase': False})

    def test_default_prepare_sequence_is_unchanged(self):
        expected = 'engine_.prepare(float(sr));setLatency(engine_.latencySamples());'
        self.assertEqual(realtime_native.prepare_sequence(None), expected)
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary) / 'project'
            record = realtime_native.generate(project)
            wrapper = (project / 'src/VoxShift.cpp').read_text()
            self.assertEqual(wrapper.count(expected), 1)
            self.assertNotIn('vox::RealtimeSettings realtimeSettings;', wrapper)
            self.assertIsNone(record['setup_settings'])
            self.assertEqual(record['setup_cpp'], expected)
            self.assertEqual(record['source_sha256']['VoxShift.cpp'], sha256(project / 'src/VoxShift.cpp'))

    def test_custom_assignments_are_only_at_quiescent_prepare(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary) / 'project'
            record = realtime_native.generate(project, CUSTOM)
            wrapper = (project / 'src/VoxShift.cpp').read_text()
            self.assertEqual(record['setup_settings'], CUSTOM)
            self.assertEqual(record['expected_runtime_pin'], realtime_native.CURRENT_RUNTIME_PIN)
            self.assertEqual(wrapper.count(record['setup_cpp']), 1)
            self.assertIn('void prepare(double sr,int)', wrapper)
            prepare = wrapper.index('void prepare(double sr,int)')
            process = wrapper.index('void process(', prepare)
            setup = wrapper.index(record['setup_cpp'])
            self.assertLess(prepare, setup)
            self.assertLess(setup, process)
            self.assertEqual(wrapper.count('realtimeSettings.initializePitchFromFirstEstimate=true;'), 1)
            self.assertEqual(wrapper.count('realtimeSettings.invalidateModelOnUnvoiced=true;'), 1)
            self.assertEqual(wrapper.count('realtimeSettings.stabilizeTargetPhase=false;'), 1)
            self.assertIn('realtimeSettings.envelopeProfile=vox::CycleEnvelopeProfile::r4SignificantLines;', wrapper)
            self.assertIn('enum{Output,Pitch,Formant,Link,Mode,Drive,Mix,Bypass,MeterL,MeterR,Preset,ClipL,ClipR};', wrapper)
            self.assertEqual(record['source_sha256']['VoxShift.cpp'], sha256(project / 'src/VoxShift.cpp'))

    def test_invalid_settings_do_not_create_destination(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary) / 'project'
            with self.assertRaises(ValueError):
                realtime_native.generate(project, {'maxCaptureIntervalMs': -1})
            self.assertFalse(project.exists())

    def test_new_profiles_emit_exact_whitelisted_cpp_at_prepare(self):
        sequence = realtime_native.prepare_sequence(ADAPTIVE)
        reversed_settings = dict(reversed(list(ADAPTIVE.items())))
        self.assertEqual(sequence, realtime_native.prepare_sequence(reversed_settings))
        for name in ('scaleSourcePhaseResiduals', 'adaptivePitchAnalysis', 'allowProvisionalPitch'):
            self.assertEqual(sequence.count('realtimeSettings.' + name + '=true;'), 1)
        self.assertIn('realtimeSettings.analysisReference=vox::VoiceAnalysisReferencePolicy::stableEnergyChannel;', sequence)
        self.assertIn('realtimeSettings.cycleTransformMode=vox::CycleTransformMode::adaptiveSourceOversampled;', sequence)
        self.assertIn('realtimeSettings.envelopeProfile=vox::CycleEnvelopeProfile::vocal180Hz2F0;', sequence)
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary) / 'project'
            record = realtime_native.generate(project, ADAPTIVE)
            wrapper = (project / 'src/VoxShift.cpp').read_text()
            self.assertEqual(record['setup_settings'], ADAPTIVE)
            self.assertEqual(wrapper.count(sequence), 1)
            self.assertLess(wrapper.index('void prepare(double sr,int)'), wrapper.index(sequence))
            self.assertLess(wrapper.index(sequence), wrapper.index('void process('))

    def test_partial_flags_do_not_implicitly_enable_related_experiments(self):
        for settings, absent in (
                ({'scaleSourcePhaseResiduals': True}, 'stabilizeTargetPhase'),
                ({'allowProvisionalPitch': True}, 'adaptivePitchAnalysis')):
            sequence = realtime_native.prepare_sequence(settings)
            self.assertNotIn('realtimeSettings.' + absent + '=', sequence)

    def test_historical_identity_default_and_explicit_current_pin(self):
        old = pitch_guard_vocals.PIN
        current = realtime_native.CURRENT_RUNTIME_PIN
        self.assertEqual(old, 'e6f2cd33f65ef3605825783325dd7b4bb6aed670')
        for installed in (old, current):
            with patch.object(pitch_guard_vocals, 'toolchain', return_value={'source_commit': installed}):
                matching = {} if installed == old else {'expected_pin': current}
                self.assertEqual(pitch_guard_vocals.identity(**matching)['source_commit'], installed)
                different = {'expected_pin': current} if installed == old else {}
                with self.assertRaises(ValueError):
                    pitch_guard_vocals.identity(**different)

    def test_final_identity_rejects_editable_even_at_matching_pin(self):
        current = realtime_native.CURRENT_RUNTIME_PIN
        with patch.object(pitch_guard_vocals, 'toolchain',
                          side_effect=lambda: {'source_commit': current, 'editable_install': True}):
            with self.assertRaises(ValueError):
                pitch_guard_vocals.identity(expected_pin=current)
            self.assertTrue(pitch_guard_vocals.identity(True, expected_pin=current)['development_only'])
        with patch.object(pitch_guard_vocals, 'toolchain', return_value={'source_commit': '0'*40}):
            with self.assertRaises(ValueError):
                pitch_guard_vocals.identity(True, expected_pin=current)

    def test_build_forwards_explicit_pin_without_changing_legacy_default(self):
        args = SimpleNamespace(allow_development_runtime=False)
        for expected in (pitch_guard_vocals.PIN, realtime_native.CURRENT_RUNTIME_PIN):
            with self.subTest(expected=expected), patch.object(
                    pitch_guard_vocals, 'identity', side_effect=RuntimeError('stop before build')) as identity:
                keyword = {} if expected == pitch_guard_vocals.PIN else {'expected_pin': expected}
                with self.assertRaisesRegex(RuntimeError, 'stop before build'):
                    pitch_guard_vocals.build(args, **keyword)
                identity.assert_called_once_with(False, expected_pin=expected)

    def test_current_vocal_prepare_and_freeze_require_current_pin(self):
        for call in (lambda: realtime_vocals.prepare(SimpleNamespace()),
                     lambda: realtime_vocals.validate_frozen(
                         {'schema': 'voxshift-realtime-natural-freeze-v1'})):
            with patch.object(realtime_vocals, 'identity', side_effect=RuntimeError('pin checked')) as identity:
                with self.assertRaisesRegex(RuntimeError, 'pin checked'):
                    call()
                identity.assert_called_once_with(expected_pin=realtime_native.CURRENT_RUNTIME_PIN)


if __name__ == '__main__':
    unittest.main()
