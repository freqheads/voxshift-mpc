"""Scalar policy/transport boundaries; these tests do not host a plugin or vocal."""
from pathlib import Path
import sys
import unittest

import numpy as np
from dsp_lab.provenance import write_json
from dsp_lab.workspace import audio_workspace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'comparison'))
from pitch_guard_vocals import audio_summary
from realtime_vocals import (CLIP_IDS, DEFAULTS, PARAMETERS, clip_records, host_checks,
                             load_policy, meter_summary, POLICY, require_ready,
                             worker_configuration, CONTROL_ORDER)
from candidate_host import control_actions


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


if __name__ == '__main__':
    unittest.main()
