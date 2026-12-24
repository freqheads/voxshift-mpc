"""Scalar policy/transport boundaries; these tests do not host a plugin or vocal."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'comparison'))
from pitch_guard_vocals import audio_summary
from realtime_vocals import (CLIP_IDS, DEFAULTS, PARAMETERS, clip_records, host_checks,
                             load_policy, meter_summary, POLICY, require_ready,
                             worker_configuration, CONTROL_ORDER, GRID, PARTITIONS,
                             ROLLING100_POLICY, capture, policy_cohort, prepare,
                             validate_frozen, ROLLING100_V3_POLICY, ADDITIONAL_FAILURE_COUNTERS,
                             complete_settings, profile_hash)
from candidate_host import control_actions, observer_from_configuration
from realtime_native import observe


class NaturalSignalBoundaries(unittest.TestCase):
    def test_default2048_alignment_preserves_historical_witness(self):
        source = np.zeros((1000, 2), np.float32);source[100:700] = .1
        output = np.zeros((4096, 2), np.float32);output[2048:3048] = source
        result = audio_summary(source, output, 1000)
        self.assertEqual(result['declared_alignment_samples'], 2048)
        self.assertEqual(result['dropout_10ms_windows'], [])
        self.assertGreater(len(audio_summary(source, output, 1000, latency_samples=64)['dropout_10ms_windows']), 0)

    def test_explicit0_and64_alignment_uses_no_fit(self):
        source = np.zeros((1000, 2), np.float32);source[100:700] = [.1, -.2]
        for latency in (0, 64):
            with self.subTest(latency=latency):
                output = np.zeros((2100, 2), np.float32);output[latency:latency+len(source)] = source
                result = audio_summary(source, output, 1000, latency_samples=latency)
                self.assertEqual(result['declared_alignment_samples'], latency)
                self.assertEqual(result['dropout_10ms_windows'], [])
                self.assertEqual(result['frames'], len(output))
                self.assertEqual(result['tail_last20ms_peak'], 0.)

    def test_invalid_declared_delay_is_rejected(self):
        audio = np.zeros((10, 2), np.float32)
        for delay in (-1, 1.5, True):
            with self.subTest(delay=delay), self.assertRaises(ValueError):
                audio_summary(audio, audio, 1000, latency_samples=delay)

    def test_policy_keeps_registered9_cases(self):
        policy = load_policy(POLICY)
        self.assertEqual(len(policy['pitch_formant_grid_st']), 9)
        self.assertEqual(policy['common_controls'], DEFAULTS)

    def test_missing_clip_cannot_be_silently_excluded(self):
        records = [{'id': name, 'local_sha256': 'a'*64, 'exact_copy_verified': True,
                    'local_probe': {'channels': 2, 'sample_rate': 44100,
                                    'all_samples_finite': True, 'frames': 1000}} for name in CLIP_IDS]
        self.assertEqual(len(clip_records({'records': records})), 10)
        with self.assertRaises(ValueError):
            clip_records({'records': records[:-1]})

    def test_ready_flag_requires_matching_source_identity(self):
        freeze = {'engine_source_sha256': 'a'*64}
        with audio_workspace() as scratch:
            path = scratch / 'ready.json'
            for ready, source in ((False, 'a'*64), (True, 'b'*64)):
                write_json(path, {'ready': ready, 'engine_source_sha256': source})
                with self.assertRaises(ValueError):
                    require_ready(path, freeze)
            write_json(path, {'ready': True, 'engine_source_sha256': 'a'*64})
            self.assertTrue(require_ready(path, freeze)['ready'])
            with self.assertRaises(ValueError):
                require_ready(path, freeze, 'c'*64)
            write_json(path, {'ready': True, 'engine_source_sha256': 'a'*64, 'freeze_sha256': 'c'*64})
            self.assertTrue(require_ready(path, freeze, 'c'*64)['ready'])

    def test_worker_configuration_uses_actual_read_all_contract(self):
        config = worker_configuration('/unused/library', 48000, DEFAULTS)
        self.assertEqual(config['control_order'][-1], 'read_all')
        actions = control_actions(DEFAULTS, config['control_order'])
        self.assertEqual(dict(actions), DEFAULTS)
        with self.assertRaises(ValueError):
            control_actions(DEFAULTS, CONTROL_ORDER[:-1])

    def test_meter_channels_and_ranges_are_independent(self):
        observed = {'meter_trace': [{'frame': 0, 'parameter': 8, 'value': 0.},
                                   {'frame': 100, 'parameter': 8, 'value': .6},
                                   {'frame': 100, 'parameter': 9, 'value': 1.2}]}
        result = meter_summary(observed)
        self.assertTrue(result['left']['finite_in_unit_range'])
        self.assertFalse(result['right']['finite_in_unit_range'])
        self.assertEqual(result['left']['nonzero_events'], 1)

    def test_host_checks_reject_late_control_or_latency_mismatch(self):
        observed = {'readback': {name: {'normalized': (DEFAULTS[name]-lower)/(upper-lower)}
                                 for name, lower, upper in PARAMETERS},
                    'sample_rate': 48000, 'block_size': 128, 'frames': 1000,
                    'reported_latency_samples': 0, 'host_latency_compensation': False,
                    'normalization': 'none', 'native_observation': {'latencySamples': 0,
                    'samples': 1000, 'modelFailures': 0, 'filterFailures': 0,
                    'futureReadAttempts': 0, 'staleReadAttempts': 0}}
        meters = {side: {'finite_in_unit_range': True, 'nonzero_events': 1} for side in ('left', 'right')}
        self.assertTrue(all(host_checks(observed, DEFAULTS, 48000, 1000, 0, meters).values()))
        observed['readback']['Pitch']['normalized'] = 1.
        observed['reported_latency_samples'] = 64
        result = host_checks(observed, DEFAULTS, 48000, 1000, 0, meters)
        self.assertFalse(result['complete_control_readback'])
        self.assertFalse(result['reported_latency'])


class VocalPartitionReadiness(unittest.TestCase):
    """Manifest-only readiness and synthetic host doubles; no vocal is opened."""

    @staticmethod
    def records():
        return [{'id': name, 'local_sha256': 'a'*64, 'exact_copy_verified': True,
                 'local_probe': {'channels': 2, 'sample_rate': 44100,
                                 'all_samples_finite': True, 'frames': 2}}
                for name in CLIP_IDS]

    def prepare_fixture(self, scratch, partition='development', version=2):
        """Use placeholder bytes and invented metadata, never an audio file."""
        manifest = {'records': self.records()}
        for row in manifest['records']:
            if row['id'] in PARTITIONS['reserved']:
                row['local_path'] = '/reserved-input-must-never-be-opened/' + row['id']
            else:
                placeholder = scratch / (row['id'] + '.not-audio')
                placeholder.write_bytes(b'synthetic metadata-only test placeholder')
                row['local_path'] = str(placeholder)
                row['local_sha256'] = sha256(placeholder)
        manifest_path = scratch / 'manifest.json'
        write_json(manifest_path, manifest)
        runtime = {'source_commit': 'f'*40, 'editable_install': False}
        library = scratch / 'library.not-a-plugin'
        library.write_bytes(b'not executable: metadata-only native-build double')
        build = {'schema': 'voxshift-realtime-native-build-v1', 'library': str(library),
                 'library_sha256': sha256(library), 'dsp_lab': runtime,
                 'renderer': {'dsp_class': 'vox::RealtimeEngine',
                              'initial_latency_samples_at_48k': 0},
                 'source_sha256': {'LowLatencyVoiceEngine.h': 'b'*64}}
        build_path = scratch / 'build.json'
        write_json(build_path, build)
        policy = load_policy(ROLLING100_V3_POLICY if version == 3 else
                             ROLLING100_POLICY if version == 2 else POLICY)
        if version >= 2:
            policy.update(partition=partition, cohort_ids=PARTITIONS[partition])
        if version == 3:
            build['renderer'].update(observer_version=2, setup_settings=policy['setup_settings'])
            write_json(build_path, build)
        policy_path = scratch / 'policy.json'
        write_json(policy_path, policy)
        args = SimpleNamespace(manifest=manifest_path, build=build_path, policy=policy_path,
                               latency_samples=0, output=scratch / 'freeze',
                               partition=partition if version >= 2 else None)
        with patch('realtime_vocals.identity', return_value=runtime), \
                patch('realtime_vocals.read_stereo') as decoder, \
                patch('realtime_vocals.render_float32') as renderer:
            prepare(args)
            decoder.assert_not_called()
            renderer.assert_not_called()
        freeze_path = args.output / 'freeze.json'
        return runtime, freeze_path, json.loads(freeze_path.read_text())

    def test_old_v1_policy_and_default_remain_all_ten(self):
        policy = load_policy(POLICY)
        self.assertEqual(sha256(POLICY), 'd9dc7afbf1f6171abbabd4549f81799febe26f6bc0c18dba329b355e65cafd5d')
        self.assertEqual(policy['schema'], 'voxshift-realtime-natural-policy-v1')
        self.assertEqual(policy_cohort(policy), ('all10', CLIP_IDS))
        self.assertNotIn('partition', policy)
        self.assertNotIn('cohort_ids', policy)
        with audio_workspace() as scratch:
            runtime, _, freeze = self.prepare_fixture(scratch, version=1)
            self.assertEqual(freeze['schema'], 'voxshift-realtime-natural-freeze-v1')
            self.assertEqual(len(freeze['clips'])*len(freeze['control_cases']), 90)
            self.assertNotIn('partition', freeze)
            with patch('realtime_vocals.identity', return_value=runtime):
                self.assertEqual(len(validate_frozen(freeze)['records']), 10)

    def test_each_exact_named_cohort_is_accepted_in_original_order(self):
        with audio_workspace() as scratch:
            policy = load_policy(ROLLING100_POLICY)
            for partition, ids in PARTITIONS.items():
                with self.subTest(partition=partition):
                    candidate = {**policy, 'partition': partition, 'cohort_ids': ids}
                    path = scratch / (partition + '.json')
                    write_json(path, candidate)
                    self.assertEqual(policy_cohort(load_policy(path, partition)), (partition, ids))
                    selected = clip_records({'records': self.records()}, ids)
                    self.assertEqual([row['id'] for row in selected], ids)
                    self.assertEqual(len(selected)*len(GRID), {'development': 72, 'reserved': 18, 'all10': 90}[partition])

    def test_missing_extra_reordered_or_invalid_reserved_metadata_fails_first(self):
        rows = self.records()
        invalid_reserved = deepcopy(rows)
        invalid_reserved[6]['local_probe']['channels'] = 1
        for candidate in (rows[:6]+rows[7:], rows+[deepcopy(rows[0])],
                          rows[1:]+rows[:1], invalid_reserved):
            with self.subTest(ids=[r['id'] for r in candidate]), self.assertRaises(ValueError):
                clip_records({'records': candidate}, PARTITIONS['development'])
        # Manifest completeness is validated even before an invalid subset.
        with self.assertRaisesRegex(ValueError, 'all ten canonical'):
            clip_records({'records': rows[:-1]}, ['unknown'])

    def test_unknown_partition_arbitrary_subsets_and_wrong_order_are_rejected(self):
        policy = load_policy(ROLLING100_POLICY)
        with audio_workspace() as scratch:
            for change in ({'partition': 'unknown'}, {'partition': ['development']},
                           {'cohort_ids': CLIP_IDS}, {'cohort_ids': PARTITIONS['development'][::-1]},
                           {'cohort_ids': PARTITIONS['development'][:-1]},
                           {'cohort_ids': PARTITIONS['development']+['unexpected']}):
                write_json(scratch / 'bad.json', {**policy, **change})
                with self.subTest(change=change), self.assertRaises(ValueError):
                    load_policy(scratch / 'bad.json')
            with self.assertRaises(ValueError):
                load_policy(ROLLING100_POLICY, 'reserved')
            with self.assertRaises(ValueError):
                load_policy(POLICY, 'all10')
            with self.assertRaises(ValueError):
                clip_records({'records': self.records()}, CLIP_IDS[:2])

    def test_v2_schema_freezes_transport_no_fitting_and_prior_exposure(self):
        policy = load_policy(ROLLING100_POLICY)
        self.assertEqual(policy['prior_baseline_exposure_ids'], CLIP_IDS)
        self.assertEqual(policy['reservation_scope'], 'prospective_new_candidate_tuning_only')
        changes = [{'schema': 'unknown'}, {'expected_output_queue_samples': 64},
                   {'prior_baseline_exposure_ids': PARTITIONS['development']},
                   {'reservation_scope': 'unseen'}, {'input_contract': {}},
                   {'fitting': {'delay': True, 'gain': False, 'polarity': False}},
                   {'pitch_formant_grid_st': [[0, 0]]},
                   {'host': {**policy['host'], 'block_frames': 64}},
                   {'host': {**policy['host'], 'preroll_ms': 0}},
                   {'host': {**policy['host'], 'zero_tail_ms': 0}},
                   {'host': {**policy['host'], 'serial_only': False}}]
        with audio_workspace() as scratch:
            for change in changes:
                write_json(scratch / 'bad.json', {**policy, **change})
                with self.subTest(change=change), self.assertRaises(ValueError):
                    load_policy(scratch / 'bad.json')
            write_json(scratch / 'bad.json', {**load_policy(POLICY), 'cohort_ids': PARTITIONS['development']})
            with self.assertRaises(ValueError):
                load_policy(scratch / 'bad.json')

    def test_v2_freeze_ready_identity_and_count_contract(self):
        with audio_workspace() as scratch:
            runtime, path, freeze = self.prepare_fixture(scratch)
            self.assertEqual(freeze['partition'], 'development')
            self.assertEqual(freeze['cohort_ids'], PARTITIONS['development'])
            self.assertEqual((freeze['expected_clips'], freeze['expected_cases']), (8, 72))
            self.assertEqual(len(freeze['canonical_clips']), 10)
            with patch('realtime_vocals.identity', return_value=runtime):
                validate_frozen(freeze)
                for key, value in (('partition', 'reserved'), ('cohort_ids', CLIP_IDS),
                                   ('expected_cases', 90), ('expected_latency_samples', 64),
                                   ('engine_source_sha256', 'c'*64)):
                    with self.subTest(key=key), self.assertRaises(ValueError):
                        validate_frozen({**freeze, key: value})
            ready = {'ready': True, 'engine_source_sha256': freeze['engine_source_sha256'],
                     'freeze_sha256': sha256(path), 'partition': freeze['partition'],
                     'cohort_ids': freeze['cohort_ids']}
            ready_path = scratch / 'ready.json'
            write_json(ready_path, ready)
            self.assertTrue(require_ready(ready_path, freeze, sha256(path))['ready'])
            with self.assertRaises(ValueError):
                require_ready(ready_path, freeze)
            for change in ({'partition': 'reserved'}, {'cohort_ids': PARTITIONS['reserved']},
                           {'freeze_sha256': '0'*64}, {'ready': False}):
                write_json(ready_path, {**ready, **change})
                with self.subTest(change=change), self.assertRaises(ValueError):
                    require_ready(ready_path, freeze, sha256(path))

    def test_changed_binary_or_build_metadata_rejected_before_decode(self):
        with audio_workspace() as scratch:
            runtime, path, freeze = self.prepare_fixture(scratch)
            build = deepcopy(freeze['build'])
            build['renderer']['dsp_class'] = 'unexpected::Engine'
            with patch('realtime_vocals.identity', return_value=runtime), \
                    patch('realtime_vocals.read_stereo') as decoder:
                with self.assertRaises(ValueError):
                    validate_frozen({**freeze, 'build': build})
                Path(freeze['build']['library']).write_bytes(b'changed bytes')
                with self.assertRaises(ValueError):
                    validate_frozen(freeze)
                decoder.assert_not_called()

    def test_development_capture_double_excludes_reserved_before_any_path_access(self):
        with audio_workspace() as scratch:
            runtime, path, freeze = self.prepare_fixture(scratch)
            ready = {'ready': True, 'engine_source_sha256': freeze['engine_source_sha256'],
                     'freeze_sha256': sha256(path), 'partition': freeze['partition'],
                     'cohort_ids': freeze['cohort_ids']}
            ready_path = scratch / 'ready.json';write_json(ready_path, ready)
            decoded = []

            def fake_decode(source_path, sample_rate):
                decoded.append(Path(source_path).stem)
                self.assertNotIn(Path(source_path).stem, PARTITIONS['reserved'])
                return np.zeros((2, 2), dtype=np.float32)

            def fake_render(command, audio):
                config = json.loads(Path(command[2]).read_text())
                controls = config['controls']
                write_json(Path(command[3]), {
                    'readback': {name: {'normalized': (controls[name]-lo)/(hi-lo)}
                                 for name, lo, hi in PARAMETERS},
                    'sample_rate': config['rate'], 'block_size': 128, 'frames': len(audio),
                    'reported_latency_samples': 0, 'host_latency_compensation': False,
                    'normalization': 'none', 'plugin_sha256': freeze['build']['library_sha256'],
                    'meter_trace': [{'frame': 0, 'parameter': p, 'value': .5} for p in (8, 9)],
                    'native_observation': {'latencySamples': 0, 'samples': len(audio),
                        'modelFailures': 0, 'filterFailures': 0,
                        'futureReadAttempts': 0, 'staleReadAttempts': 0}})
                return audio.copy()

            with patch('realtime_vocals.identity', return_value=runtime), \
                    patch('realtime_vocals.read_stereo', side_effect=fake_decode), \
                    patch('realtime_vocals.render_float32', side_effect=fake_render), \
                    patch('builtins.print'):
                capture(SimpleNamespace(freeze=path, ready_flag=ready_path,
                                        output=scratch / 'run', retain_audio=False))
            report = json.loads((scratch / 'run/summary.json').read_text())
            self.assertEqual(decoded, PARTITIONS['development'])
            self.assertEqual((report['expected_clips'], report['expected_cases'], report['completed_cases']),
                             (8, 72, 72))
            self.assertEqual(report['schema'], 'voxshift-realtime-natural-report-v2')
            self.assertEqual(report['cohort_ids'], PARTITIONS['development'])
            self.assertEqual(report['prior_baseline_exposure_ids'], CLIP_IDS)
            self.assertEqual({case['clip_id'] for case in report['cases']}, set(PARTITIONS['development']))
            self.assertEqual(report['status'], 'complete_signal_checks_pass')


class VocalObserverV3(unittest.TestCase):
    """Additive observer/schema boundaries on synthetic metadata, never vocals."""

    records = staticmethod(VocalPartitionReadiness.records)
    prepare_fixture = VocalPartitionReadiness.prepare_fixture

    def test_observer_selection_keeps_legacy_callback_and_rejects_invalid_versions(self):
        self.assertIsNone(observer_from_configuration({}))
        self.assertIs(observer_from_configuration({'realtime_observation': True}), observe)
        self.assertIs(observer_from_configuration({'realtime_observation': True,
                                                   'realtime_observer_version': 1}), observe)
        selected = observer_from_configuration({'realtime_observation': True,
                                                'realtime_observer_version': 2})
        self.assertIs(selected.func, observe)
        self.assertEqual(selected.keywords, {'observer_version': 2})
        selected = observer_from_configuration({'realtime_observation': True,
                                                'realtime_observer_version': 3})
        self.assertIs(selected.func, observe)
        self.assertEqual(selected.keywords, {'observer_version': 3})
        # The existing frozen vocal worker remains explicitly v1/v2; guided
        # native hosting has its own prospective setup and readback boundary.
        with self.assertRaises(ValueError):
            worker_configuration('/unused', 48000, DEFAULTS, 3)
        for value in (True, False, 0, 4, 2., '2', None):
            with self.subTest(version=value), self.assertRaises(ValueError):
                observer_from_configuration({'realtime_observation': True,
                                             'realtime_observer_version': value})
            with self.subTest(worker=value), self.assertRaises(ValueError):
                worker_configuration('/unused', 48000, DEFAULTS, value)
        with self.assertRaises(ValueError):
            observer_from_configuration({'realtime_observer_version': 2})
        for invalid in (None, [], 'config'):
            with self.subTest(config=invalid), self.assertRaises(ValueError):
                observer_from_configuration(invalid)
        config = worker_configuration('/unused', 48000, DEFAULTS)
        self.assertNotIn('realtime_observer_version', config)
        self.assertEqual(worker_configuration('/unused', 48000, DEFAULTS, 2),
                         {**config, 'realtime_observer_version': 2})

    def test_v3_policy_rejects_missing_invalid_or_partial_setup_and_counter_coverage(self):
        policy = load_policy(ROLLING100_V3_POLICY, 'development')
        self.assertEqual(complete_settings(policy['setup_settings']), policy['setup_settings'])
        self.assertEqual(policy['cohort_ids'], PARTITIONS['development'])
        self.assertEqual(policy['native_observer_version'], 2)
        with audio_workspace() as scratch:
            for change in ({'native_observer_version': True}, {'native_observer_version': 1},
                           {'setup_settings': {}}, {'setup_settings': {**policy['setup_settings'],
                            'envelopeProfile': 'nonexistent'}}, {'additional_failure_counters_zero': []}):
                write_json(scratch/'bad.json', {**policy, **change})
                with self.subTest(change=change), self.assertRaises(ValueError):
                    load_policy(scratch/'bad.json')

    def test_v3_prepare_requires_real_observer_build_setup_before_audio_and_ready_profile_binding(self):
        with audio_workspace() as scratch:
            runtime, path, freeze = self.prepare_fixture(scratch, version=3)
            self.assertEqual(freeze['schema'], 'voxshift-realtime-natural-freeze-v3')
            self.assertEqual(freeze['profile_sha256'], profile_hash(freeze['setup_settings']))
            self.assertEqual((freeze['expected_clips'], freeze['expected_cases']), (8, 72))
            with patch('realtime_vocals.identity', return_value=runtime):
                validate_frozen(freeze)
                for key, value in (('native_observer_version', 1), ('profile_sha256', 'e'*64),
                                   ('setup_settings', {})):
                    with self.subTest(key=key), self.assertRaises(ValueError):
                        validate_frozen({**freeze, key: value})
            ready = {'ready': True, 'engine_source_sha256': freeze['engine_source_sha256'],
                     'freeze_sha256': sha256(path), 'partition': 'development',
                     'cohort_ids': PARTITIONS['development'], 'native_observer_version': 2,
                     'profile_sha256': freeze['profile_sha256']}
            ready_path = scratch/'ready.json';write_json(ready_path, ready)
            self.assertEqual(require_ready(ready_path, freeze, sha256(path)), ready)
            for change in ({'native_observer_version': True}, {'native_observer_version': 1},
                           {'profile_sha256': 'a'*64}, {'partition': 'reserved'}):
                write_json(ready_path, {**ready, **change})
                with self.subTest(change=change), self.assertRaises(ValueError):
                    require_ready(ready_path, freeze, sha256(path))

    def test_v3_host_checks_nested_payload_copied_settings_and_nonfailure_conflicts(self):
        settings = load_policy(ROLLING100_V3_POLICY)['setup_settings']
        scalar = {'latencySamples': 0, 'samples': 1000, 'modelFailures': 0,
                  'filterFailures': 0, 'futureReadAttempts': 0, 'staleReadAttempts': 0,
                  'sourcePhaseEnabled': False, 'pitchConflictOverrides': 7,
                  'pitchCrossingYinConflict': True,
                  **dict.fromkeys(ADDITIONAL_FAILURE_COUNTERS, 0)}
        observed = {'readback': {name: {'normalized': (DEFAULTS[name]-lo)/(hi-lo)}
                                for name, lo, hi in PARAMETERS},
                    'sample_rate': 48000, 'block_size': 128, 'frames': 1000,
                    'reported_latency_samples': 0, 'host_latency_compensation': False,
                    'normalization': 'none', 'native_observation': {
                        'schema': 'voxshift-realtime-observer-v2', 'observation': scalar,
                        'settings': settings, 'sourcePhaseC1': {}}}
        meters = {side: {'finite_in_unit_range': True, 'nonzero_events': 1} for side in ('left', 'right')}
        self.assertTrue(all(host_checks(observed, DEFAULTS, 48000, 1000, 0, meters, 2, settings).values()))
        altered = deepcopy(observed)
        altered['native_observation']['settings']['preferStableYinOnCrossingConflict'] = False
        self.assertFalse(host_checks(altered, DEFAULTS, 48000, 1000, 0, meters, 2, settings)['runtime_setup_readback'])
        for invalid in (1, False, None):
            altered = deepcopy(observed)
            altered['native_observation']['observation']['analysisReferenceInvalidFrames'] = invalid
            self.assertFalse(host_checks(altered, DEFAULTS, 48000, 1000, 0, meters, 2, settings)['new_native_failure_counters_zero'])

    def test_v3_prepare_rejects_wrong_observer_or_build_setup_before_creating_destination(self):
        with audio_workspace() as scratch:
            runtime, _, freeze = self.prepare_fixture(scratch, version=3)
            for i, change in enumerate(({'observer_version': 1}, {'setup_settings': {}},
                    {'setup_settings': {**freeze['setup_settings'], 'preferStableYinOnCrossingConflict': False}})):
                build = deepcopy(freeze['build']);build['renderer'].update(change)
                write_json(freeze['build_path'], build)
                destination = scratch/('bad-freeze-' + str(i))
                with patch('realtime_vocals.identity', return_value=runtime), \
                        patch('realtime_vocals.read_stereo') as decoder, \
                        patch('realtime_vocals.render_float32') as renderer:
                    with self.assertRaises(ValueError):
                        prepare(SimpleNamespace(manifest=Path(freeze['manifest_path']),
                            build=Path(freeze['build_path']), policy=Path(freeze['policy_path']),
                            partition='development', latency_samples=0, output=destination))
                    decoder.assert_not_called();renderer.assert_not_called()
                self.assertFalse(destination.exists())

    def test_v3_capture_double_keeps_complete_payload_and_excludes_reserved(self):
        with audio_workspace() as scratch:
            runtime, path, freeze = self.prepare_fixture(scratch, version=3)
            ready_path = scratch/'ready.json'
            write_json(ready_path, {'ready': True, 'engine_source_sha256': freeze['engine_source_sha256'],
                'freeze_sha256': sha256(path), 'partition': freeze['partition'],
                'cohort_ids': freeze['cohort_ids'], 'native_observer_version': 2,
                'profile_sha256': freeze['profile_sha256']})
            decoded = []
            def decode(source, sample_rate):
                decoded.append(Path(source).stem)
                self.assertNotIn(Path(source).stem, PARTITIONS['reserved'])
                return np.zeros((2, 2), np.float32)
            def render_case(command, audio):
                config = json.loads(Path(command[2]).read_text())
                self.assertEqual(config['realtime_observer_version'], 2)
                controls = config['controls']
                write_json(Path(command[3]), {'readback': {name: {'normalized': (controls[name]-lo)/(hi-lo)}
                    for name, lo, hi in PARAMETERS}, 'sample_rate': config['rate'], 'block_size': 128,
                    'frames': len(audio), 'reported_latency_samples': 0, 'host_latency_compensation': False,
                    'normalization': 'none', 'plugin_sha256': freeze['build']['library_sha256'],
                    'meter_trace': [{'frame': 0, 'parameter': i, 'value': .5} for i in (8, 9)],
                    'native_observation': {'schema': 'voxshift-realtime-observer-v2',
                        'settings': freeze['setup_settings'], 'sourcePhaseC1': {},
                        'observation': {'latencySamples': 0, 'samples': len(audio), 'modelFailures': 0,
                            'filterFailures': 0, 'futureReadAttempts': 0, 'staleReadAttempts': 0,
                            'sourcePhaseEnabled': False, 'pitchConflictOverrides': 3,
                            **dict.fromkeys(ADDITIONAL_FAILURE_COUNTERS, 0)}}})
                return audio.copy()
            with patch('realtime_vocals.identity', return_value=runtime), \
                    patch('realtime_vocals.read_stereo', side_effect=decode), \
                    patch('realtime_vocals.render_float32', side_effect=render_case), \
                    patch('builtins.print'):
                capture(SimpleNamespace(freeze=path, ready_flag=ready_path,
                                        output=scratch/'run', retain_audio=False))
            report = json.loads((scratch/'run/summary.json').read_text())
            self.assertEqual(decoded, PARTITIONS['development'])
            self.assertEqual(report['completed_cases'], 72)
            self.assertEqual(report['status'], 'complete_signal_checks_pass')
            self.assertEqual(report['schema'], 'voxshift-realtime-natural-report-v3')
            self.assertEqual(report['cases'][0]['native_observation']['observation']['pitchConflictOverrides'], 3)
            self.assertEqual(report['cases'][0]['native_observation']['settings'], freeze['setup_settings'])


if __name__ == '__main__':
    unittest.main()
