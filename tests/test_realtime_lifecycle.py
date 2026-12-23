"""Actual R4 Engine lifecycle/RT checks, separate from frozen sound studies.

Run with the immutable DSP Lab environment::

  python tests/test_realtime_lifecycle.py --output /absolute/new/report -v

DSP Lab owns include discovery, float transport, disposable audio, signals and
provenance. These tests own VoxShift controls, timing and functional assertions.
No native-wrapper, device, CPU-deadline, listening or sonic-parity claim follows.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import unittest

import numpy as np

from dsp_lab.cpp import get_include
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import linear_fade, normal_noise, stereo, time_axis, tone
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / 'plugins/VoxShift/src'
PROBE = ROOT / 'tests/realtime_lifecycle_probe.cpp'
EXPECTED_ENGINE = 'ceee89374854d04f647dc7ff917a66e8ea7bb5af41a68557aadcc21a3180233e'
EXPECTED_PIN = 'e6f2cd33f65ef3605825783325dd7b4bb6aed670'
FIELDS = ['frame', 'samples', 'pitchUpdates', 'modelUpdates', 'modelFailures', 'templateUpdates',
          'futureReadAttempts', 'staleReadAttempts', 'filterFailures', 'sourceHz', 'confidence',
          'pitchRatio', 'formantRatio', 'tableGeneration', 'targetTableUpdates', 'pitchReady',
          'voiced', 'modelValid', 'templateValid', 'sourceTableAgeSamples', 'targetTableAgeSamples',
          'controlTableAgeSamples', 'sourceSupportOldestAgeSamples', 'sourceSupportNewestAgeSamples',
          'tableBlendWeight', 'templateAgeSamples', 'modelGainL', 'modelGainR']
POLICY = {
    'schema': 'voxshift-realtime-lifecycle-policy-v2-R4-zero-output-ring', 'engine_sha256': EXPECTED_ENGINE,
    'dsp_lab_pin': EXPECTED_PIN, 'rates_hz': [8000, 44100, 48000, 96000, 192000],
    'callback_partitions': [1, 37, 128, 511], 'reported_delay_samples': 0,
    'tail_last20ms_peak_max': 1e-6, 'active10ms_rms_min_relative_to_fixed_input': .001,
    'fixture': '25ms preroll,650ms fixed harmonic+small seeded fullband noise,1050ms tail; tail padded to128frames. Ten-ms input-only edge fade. Stereo right=0.7left.',
    'lifecycle': 'prepare is quiescent setup and may allocate; tick and explicit reset measured separately. Reprepare visits alternate rate then original rate before reset.',
    'allocation_scope': 'C++ scalar/array/aligned new/delete during tick/reset, with a compiled positive control in BOTH scopes. Direct C allocator/library-internal behavior and deadlines are not established.',
    'automation': 'Absolute-sample31ms epochs; P/F endpoints,mode0/1/2,Drive,Mix>=0.35,Gain>=0.5,Link andBypass; no callback-dependent control timing.',
    'latency_claim': 'Prospective R4 policy requires exact0sample neutral/dry/bypass routes after physical output-ring removal. This does not establish0sample transformed-material acquisition, source/template age, host or device latency.',
    'observer_trace_columns_f64': FIELDS,
    'qualification': 'Actual sample-tick lifecycle/finite-output checks; no native block-host, device, parallel-thread safety or listening qualification.',
}
# This candidate-frozen cohort is opt-in. Ordinary unittest discovery must not
# create reports or silently exercise another engine/package revision.
OPTIONS = None


def digest(values):
    return hashlib.sha256(np.asarray(values, dtype='<f4').tobytes()).hexdigest()


def declared_route(source):
    delay = POLICY['reported_delay_samples']
    expected = np.zeros_like(source)
    if delay:
        expected[delay:] = source[:-delay]
    else:
        expected[:] = source
    return expected


def fixture(rate):
    before, body, tail = (round(seconds * rate) for seconds in (.025, .650, 1.050))
    time = time_axis(rate, body)
    voice = (tone(time, 110., .08) + tone(time, 220., .04) + tone(time, 330., .025)
             + normal_noise(.001, body, seed=3041))
    voice *= linear_fade(time, body / rate, .010)
    frames = int(np.ceil((before + body + tail) / 128)) * 128
    audio = np.zeros((frames, 2), np.float32)
    audio[before:before + body] = stereo(voice, .7 * voice)
    return audio, {'body_start': before, 'body_stop': before + body, 'frames': frames,
                   'tail_frames': frames - before - body}


class RealtimeLifecycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if OPTIONS is None:
            raise unittest.SkipTest('Opt-in frozen R4 cohort: run this file with --output NEW_DIRECTORY')
        if sha256(ENGINE / 'LowLatencyVoiceEngine.h') != EXPECTED_ENGINE:
            raise AssertionError('Frozen R4 header changed; do not silently test another candidate')
        package = toolchain()
        if package.get('editable_install') or package.get('source_commit') != EXPECTED_PIN:
            raise AssertionError('Use the fresh immutable e6 DSP Lab environment for this cohort')
        cls.destination = OPTIONS.output.resolve()
        cls.destination.mkdir(parents=True, exist_ok=False)
        cls.workspace = audio_workspace()
        cls.scratch = Path(cls.workspace.__enter__())
        cls.include = get_include()
        cls.flags = ['-std=c++17', '-O2', '-fvisibility=hidden', '-fvisibility-inlines-hidden',
                     '-ffunction-sections', '-fdata-sections']
        if platform.system() == 'Darwin':
            sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
            cls.flags += ['-isystem', str(sdk / 'usr/include/c++/v1')]
        cls.compiler = os.environ.get('CXX', 'c++')
        cls.binaries = {}
        cls.captures = {}
        cls.sources = {str(p): sha256(p) for p in [PROBE, Path(__file__), *sorted(ENGINE.glob('*.h'))]}
        cls.report = {'schema': 'voxshift-realtime-lifecycle-report-v1', 'status': 'running',
            'policy': POLICY, 'dsp_lab': package, 'installed_include': str(cls.include),
            'source_sha256': cls.sources,
            'shared_header_sha256': {str(p.relative_to(cls.include)): sha256(p) for p in sorted(cls.include.rglob('*.hpp'))},
            'compiler_version': subprocess.check_output([cls.compiler, '--version'], text=True),
            'builds': [], 'captures': [], 'checks': [], 'test_methods': [], 'failures': []}
        write_json(cls.destination / 'policy.json', POLICY)
        cls.save()

    @classmethod
    def save(cls):
        write_json(cls.destination / 'summary.json', cls.report)

    @classmethod
    def tearDownClass(cls):
        cls.report['sources_unchanged'] = {p: sha256(p) for p in cls.sources} == cls.sources
        cls.report['status'] = 'passed' if not cls.report['failures'] and cls.report['sources_unchanged'] else 'failed'
        cls.report['audio_retained'] = False
        cls.save()
        cls.workspace.__exit__(None, None, None)
        print('Lifecycle evidence:', cls.destination / 'summary.json')
        if not cls.report['sources_unchanged']:
            raise AssertionError('Candidate/probe source changed during lifecycle cohort')

    @classmethod
    def build(cls, forced=False):
        if forced not in cls.binaries:
            binary = cls.scratch / ('lifecycle-forced-allocation' if forced else 'lifecycle')
            command = [cls.compiler, *cls.flags, '-DVOXSHIFT_LIFECYCLE_FORCE_ALLOCATION=' + str(int(forced)),
                       '-I' + str(ENGINE), '-I' + str(cls.include), str(PROBE), '-o', str(binary)]
            result = subprocess.run(command, capture_output=True, text=True, timeout=120)
            cls.report['builds'].append({'command': command, 'returncode': result.returncode,
                'stdout': result.stdout, 'stderr': result.stderr,
                'binary_sha256': sha256(binary) if binary.is_file() else None})
            cls.save()
            result.check_returncode()
            cls.binaries[forced] = binary
        return cls.binaries[forced]

    @classmethod
    def capture(cls, scenario='static', rate=48000, block=128, inplace=False, source=None):
        fixture_source, markers = fixture(rate)
        source = fixture_source if source is None else source
        key = (scenario, rate, block, inplace, digest(source))
        if key not in cls.captures:
            name = 'case-' + str(len(cls.captures)).zfill(3)
            meta_path = cls.scratch / (name + '.json')
            command = [cls.build(), scenario, rate, block, int(inplace), meta_path, '-']
            audio = render_float32(command, source)
            meta = json.loads(meta_path.read_text())
            trace_path = Path(str(meta_path) + '.trace.f64')
            trace = np.fromfile(trace_path, '<f8').reshape(-1, len(FIELDS))
            retained = cls.destination / 'traces' / (name + '.f64')
            retained.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(trace_path, retained)
            result = {'audio': audio, 'source': source, 'trace': trace, 'metadata': meta,
                      'markers': markers, 'rate': rate}
            secondary_path = Path(str(meta_path) + '.secondary.f32')
            if secondary_path.is_file():
                result['secondary_audio'] = np.fromfile(secondary_path, '<f4').reshape(-1, 2)
                result['secondary_trace'] = np.fromfile(str(meta_path) + '.secondary.trace.f64', '<f8').reshape(-1, len(FIELDS))
            cls.report['captures'].append({'id': name, 'scenario': scenario, 'sample_rate': rate,
                'command': [str(v) for v in command], 'input_sha256': digest(source), 'output_sha256': digest(audio),
                'observation_trace_sha256': sha256(trace_path), 'retained_nonaudio_trace': str(retained),
                'metadata': meta, 'secondary_audio_sha256': digest(result['secondary_audio']) if 'secondary_audio' in result else None})
            cls.captures[key] = result
            cls.save()
        return cls.captures[key]

    def record(self, name, **values):
        self.report['checks'].append({'name': name, **values})
        self.save()

    def run(self, result=None):
        result = self.defaultTestResult() if result is None else result
        finished = super().run(result)
        if hasattr(type(self), 'report'):
            belongs = lambda case: case is self or getattr(case, 'test_case', None) is self
            failures = [message for case, message in result.failures + result.errors if belongs(case)]
            self.report['test_methods'].append({'name': self._testMethodName, 'status': 'failed' if failures else 'passed'})
            if failures:
                self.report['failures'].append({'test': self._testMethodName, 'errors': failures})
            self.save()
        return finished

    def assert_clean(self, capture):
        meta = capture['metadata']
        self.assertTrue(np.isfinite(capture['audio']).all())
        self.assertTrue(np.isfinite(capture['trace']).all())
        self.assertEqual(meta['latency_samples'], POLICY['reported_delay_samples'])
        for name in ['tick_cpp_allocations', 'tick_cpp_deallocations', 'reset_cpp_allocations', 'reset_cpp_deallocations',
                     'nonfinite_output_frames', 'nonfinite_observation_values', 'maximum_future_read_attempts',
                     'maximum_stale_read_attempts', 'maximum_filter_failures', 'maximum_model_failures']:
            self.assertEqual(meta[name], 0, name)

    def dropout(self, capture):
        rate = capture['rate']
        start = capture['markers']['body_start'] + round(.15 * rate)
        stop = capture['markers']['body_stop'] - round(.02 * rate)
        width = max(1, round(.01 * rate))
        count = (stop - start) // width * width
        delay = POLICY['reported_delay_samples']
        windows = capture['audio'][start + delay:start + delay + count].astype(float).reshape(-1, width, 2)
        minimum = float(np.min(np.sqrt(np.mean(windows ** 2, axis=(1, 2)))))
        reference = rms(capture['source'][start:stop])
        ratio = minimum / reference
        self.assertGreater(ratio, POLICY['active10ms_rms_min_relative_to_fixed_input'])
        return ratio

    def test_01_tick_reset_no_allocation_and_positive_control(self):
        normal = self.capture()
        self.assert_clean(normal)
        source, _ = fixture(48000)
        metadata = self.scratch / 'forced.json'
        with self.assertRaises(subprocess.CalledProcessError) as raised:
            render_float32([self.build(True), 'static', 48000, 128, 0, metadata, '-'], source)
        self.assertEqual(raised.exception.returncode, 23)
        observed = json.loads(metadata.read_text())
        self.assertGreater(observed['tick_cpp_allocations'], 0)
        self.assertGreater(observed['reset_cpp_allocations'], 0)
        self.assertGreater(observed['tick_cpp_deallocations'], 0)
        self.assertGreater(observed['reset_cpp_deallocations'], 0)
        self.record('cpp-allocation-observer-positive-control', normal_zero=True, forced_control=observed,
                    scope=POLICY['allocation_scope'])

    def test_02_partitions_inplace_and_observation_timeline_exact(self):
        reference = self.capture('automation', block=1)
        self.assert_clean(reference)
        for block in POLICY['callback_partitions']:
            for inplace in (False, True):
                with self.subTest(partition=block, inplace=inplace):
                    capture = self.capture('automation', block=block, inplace=inplace)
                    self.assert_clean(capture)
                    self.assertEqual(capture['audio'].tobytes(), reference['audio'].tobytes())
                    self.assertEqual(capture['trace'].tobytes(), reference['trace'].tobytes())
        self.record('partitions-inplace', exact_audio_and_observation_timeline=True,
                    partitions=POLICY['callback_partitions'], sample_rate=48000)

    def test_03_reset_and_rate_reprepare_reproduce_fresh_instance(self):
        source, _ = fixture(48000)
        repeated = np.concatenate((source, source))
        for scenario in ('reset', 'reprepare'):
            with self.subTest(scenario=scenario):
                capture = self.capture(scenario, source=repeated)
                self.assert_clean(capture)
                self.assertEqual(capture['audio'][:len(source)].tobytes(), capture['audio'][len(source):].tobytes())
                self.assertEqual(capture['trace'][-1, FIELDS.index('samples')], len(source))
        self.record('reset-reprepare', repeated_audio_exact=True, setup_allocations_allowed=True)

    def test_04_two_instances_interleaved_and_secondary_lifecycle(self):
        interleaved = self.capture('interleaved', block=37, inplace=True)
        baseline = self.capture('static', block=37, inplace=True)
        source = interleaved['source']
        transformed = np.column_stack((-.25 * source[:, 1], .5 * source[:, 0])).astype(np.float32)
        secondary = self.capture('secondary-lifecycle', block=37, source=transformed)
        for capture in (interleaved, baseline, secondary):
            self.assert_clean(capture)
        self.assertEqual(interleaved['audio'].tobytes(), baseline['audio'].tobytes())
        self.assertEqual(interleaved['trace'].tobytes(), baseline['trace'].tobytes())
        self.assertEqual(interleaved['secondary_audio'].tobytes(), secondary['audio'].tobytes())
        self.assertEqual(interleaved['secondary_trace'].tobytes(), secondary['trace'].tobytes())
        self.record('two-instance-isolation', primary_and_secondary_audio_timeline_exact=True,
                    secondary_reset_at_fraction=.5, secondary_reprepare_at_fraction=.75,
                    scope='Single-thread interleaving; not a parallel-thread safety proof.')

    def test_05_supported_rates_finite_no_dropout_and_safe_tail(self):
        values = []
        for rate in POLICY['rates_hz']:
            with self.subTest(rate=rate):
                capture = self.capture(rate=rate)
                self.assert_clean(capture)
                peak = float(np.max(abs(capture['audio'][-round(.02 * rate):])))
                self.assertLessEqual(peak, POLICY['tail_last20ms_peak_max'])
                values.append({'rate': rate, 'delay_samples': POLICY['reported_delay_samples'],
                               'delay_ms': POLICY['reported_delay_samples'] * 1000 / rate,
                               'tail_last20ms_peak': peak, 'minimum_active10ms_relative_rms': self.dropout(capture)})
        self.record('supported-rates', cases=values, latency_claim=POLICY['latency_claim'])

    def test_06_nonfinite_and_extreme_finite_inputs_are_sanitized(self):
        for rate in (8000, 48000, 192000):
            with self.subTest(rate=rate):
                processed = self.capture('nonfinite', rate=rate)
                self.assert_clean(processed)
                self.assertLessEqual(float(np.max(abs(processed['audio'][-round(.02 * rate):]))), POLICY['tail_last20ms_peak_max'])
                neutral = self.capture('nonfinite-neutral', rate=rate)
                self.assert_clean(neutral)
                sanitized = neutral['source'].copy()
                sanitized[13, 0] = sanitized[17, 1] = sanitized[21, 0] = 0
                sanitized[25, 1] = 8; sanitized[29, 0] = -8
                np.testing.assert_array_equal(neutral['audio'], declared_route(sanitized))
        self.record('nonfinite-inputs', rates=[8000, 48000, 192000], neutral_sanitized_route_exact=True,
                    injected='NaN,+Inf,-Inf,finite+1e20,finite-1e20; finite extremes clamp±8.')

    def test_07_neutral_dry_and_bypass_routes_have_exact_declared_delay(self):
        for rate in POLICY['rates_hz']:
            for scenario in ('neutral', 'dry', 'bypass'):
                with self.subTest(rate=rate, scenario=scenario):
                    capture = self.capture(scenario, rate=rate)
                    self.assert_clean(capture)
                    np.testing.assert_array_equal(capture['audio'], declared_route(capture['source']))
        self.record('exact-delayed-routes', routes=['neutral', 'mix0', 'bypass-on'], samples=POLICY['reported_delay_samples'],
                    rates=POLICY['rates_hz'], latency_claim=POLICY['latency_claim'])

    def test_08_mode_and_control_automation_finite_no_dropout(self):
        capture = self.capture('automation')
        self.assert_clean(capture)
        ratio = self.dropout(capture)
        self.assertGreater(float(np.max(capture['trace'][:, FIELDS.index('targetTableUpdates')])), 0)
        self.record('mode-and-control-automation', minimum_active10ms_relative_rms=ratio,
                    scope='Finite/no-dropout only; correction laws, slew quality and listening remain separate.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--output', type=Path, required=True)
    OPTIONS, remaining = parser.parse_known_args()
    unittest.main(argv=[sys.argv[0], *remaining])
