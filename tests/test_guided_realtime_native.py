"""Guided opt-in/native observer contracts; normal discovery renders no audio.

Compiled API checks are explicit: python tests/test_guided_realtime_native.py
--output /absolute/new/directory -v. No CPU, hardware or listening claim.
"""
from __future__ import annotations

import argparse
import copy
import ctypes as C
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'comparison'))
import candidate_host
import realtime_native as native

OPTIONS = None
PROFILE = {
    'maxCaptureIntervalMs': 1, 'modelGainTimeSeconds': .00035,
    'minimumPitchWindowPeriods': 1, 'maximumFormantSemitones': 24,
    'initializePitchFromFirstEstimate': True, 'invalidateModelOnUnvoiced': True,
    'adaptivePitchAnalysis': True, 'allowProvisionalPitch': True,
    'preferStableYinOnCrossingConflict': True, 'analysisReference': 'stableEnergyChannel',
    'stabilizeTargetPhase': False, 'scaleSourcePhaseResiduals': False,
    'envelopeProfile': 'sourceLineNaturalCubic', 'cycleTransformMode': 'adaptiveSourceOversampled',
}


def payload():
    snapshot = {
        'schema': 'voxshift-realtime-observer-v2', 'settings': PROFILE.copy(),
        'observation': {name: 0 for name in ('modelFailures', 'filterFailures',
            'futureReadAttempts', 'staleReadAttempts', 'sourcePhaseFailures',
            'analysisReferenceInvalidFrames', 'modelUpdates', 'targetTableUpdates')},
        'sourcePhaseC1': {'coefficient': [[0., 0.], [0., 0.]], 'peakMagnitude': [0., 0.]},
    }
    snapshot['observation']['samples'] = 2
    node = {'snapshot': snapshot, 'guidance': {
        'accepted': 2, 'rejected': 0, 'localDecisions': 0, 'used': True,
        'sampleIndex': 1, 'resetEpoch': 3, 'sampleRate': 48000.,
        'sourceHz': 220., 'inputPhase': .1, 'outputPhase': .2, 'valid': True,
        'crossing': False, 'capture': {'due': False, 'serial': 1,
                                     'intervalSamples': 48, 'blendSamples': 32}},
        'schedule': {name: 0 for name in ('attempts', 'commits', 'missedBusy',
            'failures', 'lastSerial', 'lastCaptureSample', 'blendPosition', 'blendLength')}}
    return {'schema': 'voxshift-realtime-observer-v3', 'renderer_family': 'causal-cycle',
            'channel_policy': 'guided', 'latency_samples': 0, 'engine_instances': 3,
            'render_lanes': 2, 'engine_bytes': 9411672,
            'aggregate': copy.deepcopy(snapshot), 'reference': copy.deepcopy(node),
            'lanes': [copy.deepcopy(node), copy.deepcopy(node)]}


def library(value):
    class Query:
        def __init__(self):
            self.encoded = json.dumps(value).encode() + b'\0'

        def __call__(self, effect, destination, count):
            if destination is not None and count >= len(self.encoded):
                C.memmove(destination, self.encoded, len(self.encoded))
            return len(self.encoded)
    return SimpleNamespace(voxshift_realtime_observer_v3=Query())


class GuidedNativeBoundary(unittest.TestCase):
    def test_optin_selects_fixed_class_and_complete_observer(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            default = native.generate(folder / 'default', PROFILE, observer_version=2)
            explicit = native.generate(folder / 'explicit', PROFILE, observer_version=2,
                                       channel_policy='shared')
            self.assertEqual(default, explicit)
            self.assertEqual((folder / 'default/src/VoxShift.cpp').read_bytes(),
                             (folder / 'explicit/src/VoxShift.cpp').read_bytes())
            record = native.generate(folder / 'guided', PROFILE, observer_version=3,
                                     channel_policy='guided')
            wrapper = (folder / 'guided/src/VoxShift.cpp').read_text()
            self.assertEqual(record['dsp_class'], 'vox::GuidedStereoRealtimeEngine')
            self.assertEqual(record['channel_policy'], 'guided')
            self.assertEqual(record['renderer_family'], 'causal-cycle')
            self.assertEqual(record['setup_settings'], PROFILE)
            self.assertIn('#include "GuidedStereoRealtimeEngine.h"', wrapper)
            self.assertIn('engine.lane(0)', wrapper)
            self.assertIn('engine.lane(1)', wrapper)
            self.assertIn('engine.common()', wrapper)
            self.assertIn(native.observer_export(), wrapper)
            self.assertIn(native.observer_export_v2(), wrapper)
            self.assertIn(native.observer_export_v3(), wrapper)

    def test_invalid_policy_or_incomplete_abi_fails_before_creating_destination(self):
        for policy, version in [('guided', 1), ('guided', 2), ('shared', 3),
                                ('dual', 3), ('guided;abort()', 3), (True, 3), (None, 3)]:
            with self.subTest(policy=policy, version=version), tempfile.TemporaryDirectory() as directory:
                destination = Path(directory) / 'project'
                with self.assertRaises(ValueError):
                    native.generate(destination, observer_version=version, channel_policy=policy)
                self.assertFalse(destination.exists())

    def test_old_validator_cannot_silently_enable_guided_in_frozen_vocal_adapter(self):
        with self.assertRaises(ValueError):
            native.validate_observer_version(3)
        self.assertEqual(native.validate_observer_version(3, allow_guided=True), 3)
        query = candidate_host.observer_from_configuration(
            {'realtime_observation': True, 'realtime_observer_version': 3})
        self.assertIs(query.func, native.observe)
        self.assertEqual(query.keywords, {'observer_version': 3})

    def test_readback_is_detached_and_contains_all_three_engines(self):
        value = payload()
        observed = native.observe(library(value), None, observer_version=3)
        self.assertEqual(observed, value)
        observed['lanes'][1]['snapshot']['settings']['maxCaptureIntervalMs'] = 5
        self.assertEqual(value['lanes'][1]['snapshot']['settings']['maxCaptureIntervalMs'], 1)

    def test_offline_validator_reuses_native_contract_without_mutating_json(self):
        value = payload();before = copy.deepcopy(value)
        self.assertIs(native.validate_observation(value, 3), value)
        self.assertEqual(value, before)
        for invalid in (None, [], 'value', {'schema': 'voxshift-realtime-observer-v3'}):
            with self.subTest(payload=invalid), self.assertRaises(ValueError):
                native.validate_observation(invalid, 3)

    def test_rejects_wrong_choice_missing_right_lane_and_reference(self):
        mutations = [lambda v: v.update(channel_policy='shared'),
                     lambda v: v.update(renderer_family='other'),
                     lambda v: v.update(lanes=v['lanes'][:1]),
                     lambda v: v.update(reference=None),
                     lambda v: v.update(engine_instances=2),
                     lambda v: v.update(latency_samples=1)]
        for mutate in mutations:
            value = payload();mutate(value)
            with self.subTest(payload=value), self.assertRaises(ValueError):
                native.observe(library(value), None, observer_version=3)

    def test_rejects_right_lane_and_reference_settings_clocks_or_failure_omissions(self):
        for index in (0, 1, 2):
            for kind in ('settings', 'samples', 'epoch', 'rate', 'phase', 'counter', 'schedule', 'packet'):
                value = payload();node = [value['reference'], *value['lanes']][index]
                if kind == 'settings': node['snapshot']['settings']['maxCaptureIntervalMs'] = 5
                if kind == 'samples': node['snapshot']['observation']['samples'] = 3
                if kind == 'epoch': node['guidance']['resetEpoch'] = 2
                if kind == 'rate': node['guidance']['sampleRate'] = 44100
                if kind == 'phase': node['guidance']['inputPhase'] = 1
                if kind == 'counter': del node['snapshot']['observation']['modelFailures']
                if kind == 'schedule': del node['schedule']['failures']
                if kind == 'packet': del node['guidance']['capture']
                with self.subTest(engine=index, kind=kind), self.assertRaises(ValueError):
                    native.observe(library(value), None, observer_version=3)


class GuidedCompiledContracts(unittest.TestCase):
    def test_final_class_packet_schedule_failure_and_allocation_contracts(self):
        if OPTIONS is None:
            self.skipTest('Opt-in: --output NEW_DIRECTORY')
        if toolchain().get('source_commit') != native.CURRENT_RUNTIME_PIN or toolchain().get('editable_install'):
            self.fail('Use the immutable current DSP Lab pin')
        output = OPTIONS.output.resolve();output.mkdir(parents=True, exist_ok=False)
        source = ROOT / 'plugins/VoxShift/src'
        flags = ['c++', '-std=c++17', '-O2', '-I' + str(get_include()), '-I' + str(source)]
        if platform.system() == 'Darwin':
            sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
            flags += ['-isystem', str(sdk / 'usr/include/c++/v1')]
        report = {'sources': {str(p): sha256(p) for p in [source / 'LowLatencyVoiceEngine.h',
            source / 'GuidedStereoRealtimeEngine.h', Path(__file__)]}, 'runs': []}
        write_json(output / 'freeze.json', report)
        for fp in ('off', 'fast'):
            for name in ('guided_stereo_realtime_probe', 'guided_realtime_packet_probe',
                         'guided_realtime_schedule_probe'):
                probe = ROOT / 'tests' / (name + '.cpp');binary = output / (name + '-' + fp)
                command = flags + ['-ffp-contract=' + fp, str(probe), '-o', str(binary)]
                built = subprocess.run(command, capture_output=True, text=True, timeout=90)
                self.assertEqual(built.returncode, 0, built.stderr)
                result = subprocess.run([str(binary)], capture_output=True, text=True, timeout=90)
                row = {'fp': fp, 'probe_sha256': sha256(probe), 'command': command,
                       'binary_sha256': sha256(binary), 'returncode': result.returncode,
                       'result': json.loads(result.stdout), 'stderr': result.stderr}
                report['runs'].append(row);write_json(output / 'summary.json', report)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue(row['result']['passed'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parsed, remaining = parser.parse_known_args()
    if parsed.output is not None:
        OPTIONS = parsed
    unittest.main(argv=[__file__, *remaining])
