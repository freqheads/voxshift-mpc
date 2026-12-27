"""Opt-in actual native profile preservation checks; no device or timing gate."""
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import unittest

from dsp_lab.cpp import get_include
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
INCLUDE = Path(os.environ.get('VOXSHIFT_HOST_PROFILE_INCLUDE', str(get_include())))
AVAILABLE = (INCLUDE / 'dsp_lab/runtime_thread_observation.hpp').is_file()
ROLLING = ['VOXSHIFT_STUDIO_RENDERER=0', 'VOXSHIFT_GUIDED_STEREO_RENDERER=0',
           'VOXSHIFT_RUNTIME_PROFILE=3', 'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1',
           'VOXSHIFT_RESEARCH_CACHED_READ_SESSION=1', 'VOXSHIFT_RESEARCH_PITCH_BACKEND=6',
           'VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1']


@unittest.skipUnless(AVAILABLE, 'Explicit matching published or development host-profile headers required')
class ActualNativeHostProfile(unittest.TestCase):
    def compile(self, binary, definitions, *, syntax=False):
        command = [*shlex.split(os.environ.get('CXX', 'c++')), '-std=c++17', '-O2', '-fno-fast-math',
                   *shlex.split(os.environ.get('CXXFLAGS', '')), '-I' + str(ROOT / 'framework'),
                   '-I' + str(INCLUDE), *['-D' + value for value in definitions]]
        if syntax:
            command += ['-fsyntax-only', str(ROOT / 'plugins/VoxShift/src/VoxShift.cpp')]
        else:
            command += [str(ROOT / 'tests/host_profile_native_probe.cpp'), '-pthread', '-o', str(binary)]
        result = subprocess.run(command, capture_output=True, text=True, timeout=120)
        return command, result

    def test_actual_entries_pcm_state_fp_allocation_and_reporting(self):
        with audio_workspace() as scratch:
            captures = {}
            for renderer, flags in [('studio', []), ('rolling', ROLLING)]:
                for enabled in (0, 1):
                    directory = scratch / (renderer + '-profiles')
                    binary = scratch / (renderer + '-' + str(enabled))
                    definitions = [*flags, 'VOXSHIFT_HOST_PROFILE=' + str(enabled),
                                   'VOXSHIFT_HOST_PROFILE_TAG="voxshift-host38-test"',
                                   'VOXSHIFT_HOST_PROFILE_DIRECTORY=' + json.dumps(str(directory))]
                    command, compiled = self.compile(binary, definitions)
                    self.assertEqual(compiled.returncode, 0, str(command) + '\n' + compiled.stderr)
                    for entry in ('normal', 'legacy', 'lazy'):
                        result = subprocess.run([str(binary), entry], capture_output=True, timeout=30)
                        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
                        status = json.loads(result.stderr.decode().splitlines()[-1])
                        self.assertTrue(status['passed'])
                        self.assertTrue(status['caller_FP_preserved'])
                        self.assertEqual(status['cpp_callback_allocations'], 0)
                        captures[(renderer, enabled, entry)] = result.stdout
                        if enabled:
                            self.assertEqual(status['unmeasured'], 1 if entry == 'lazy' else 2)
                            self.assertEqual(status['sessions'], 2)
                            self.assertEqual(status['callbacks'], status['recorded'] + status['unmeasured'] + status['dropped'] + status['invalid'])
                for entry in ('normal', 'legacy', 'lazy'):
                    before, after = captures[(renderer, 0, entry)], captures[(renderer, 1, entry)]
                    self.assertEqual(after, before, (renderer, entry, hashlib.sha256(before).hexdigest(), hashlib.sha256(after).hexdigest()))
                metadata = [json.loads(path.read_text()) for path in (scratch / (renderer + '-profiles')).glob('*-metadata.jsonl')]
                self.assertEqual(len(metadata), 6)  # Two sessions in each entry/lazy-prepare witness.
                self.assertTrue(all(value['final'] and value['counter_reconciliation_final'] for value in metadata))
                self.assertTrue(all(value['start_timeout_events_lifetime'] == 0 for value in metadata))
                self.assertTrue(all(value['waveform_data'] is False and value['diagnostic_only'] is True for value in metadata))
                self.assertTrue(any(value['invalid_input_samples_lifetime'] > 0 for value in metadata))
                self.assertTrue(all(value['input_active_frames_lifetime'] > 0 and value['input_quiet_frames_lifetime'] > 0 for value in metadata))
                self.assertTrue(all(sum(row['callbacks'] for row in value['entry_cpu_exposure']) == value['total_callback_invocations'] for value in metadata))
                self.assertTrue(all(value['callback_threads'] for value in metadata))
                self.assertTrue(all(value['schedule_lookups_pending_current_session'] == 0 and
                                    value['all_current_session_observed_tids_queried'] for value in metadata))
                for value in metadata:
                    for thread in value['callback_threads']:
                        self.assertGreater(thread['observed_tid'], 0)
                        self.assertEqual(thread['observed_tid'], thread['first_schedule']['thread_id'])
                        self.assertEqual(thread['observed_tid'], thread['latest_schedule']['thread_id'])
                summaries = [json.loads(path.read_text()) for path in (scratch / (renderer + '-profiles')).glob('*-summary.json')]
                self.assertEqual(len(summaries), 6)
                self.assertTrue(all(value['queue_capacity'] == 2048 and value['context_count'] == 9 and value['retained_windows'] == 128 for value in summaries))
                settings = [row['settings_last_seen'] for value in summaries for row in value['rows'] if row['role'] == 'audio_callback']
                self.assertTrue(settings)
                self.assertTrue(all(len(value) == 11 and 'input_peak_l' in value and 'bypass_normalized' in value for value in settings))

    def test_profile_storage_and_configuration_failures_preserve_audio(self):
        with audio_workspace() as scratch:
            off = scratch / 'off'
            command, compiled = self.compile(off, ['VOXSHIFT_HOST_PROFILE=0'])
            self.assertEqual(compiled.returncode, 0, str(command) + compiled.stderr)
            baseline = subprocess.run([str(off), 'normal'], capture_output=True, timeout=30)
            self.assertEqual(baseline.returncode, 0, baseline.stderr.decode(errors='replace'))
            for kind, definitions in (
                    ('report-failure', ['VOXSHIFT_HOST_PROFILE_DIRECTORY="/dev/null/voxshift-host38-test"']),
                    ('start-failure', ['VOXSHIFT_HOST_PROFILE_DIRECTORY=' + json.dumps(str(scratch / 'unused')),
                                       'VOXSHIFT_HOST_PROFILE_TAG="invalid tag"'])):
                binary = scratch / kind
                command, compiled = self.compile(binary, ['VOXSHIFT_HOST_PROFILE=1', *definitions])
                self.assertEqual(compiled.returncode, 0, str(command) + compiled.stderr)
                result = subprocess.run([str(binary), 'normal', kind], capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
                self.assertEqual(result.stdout, baseline.stdout)
                status = json.loads(result.stderr.decode().splitlines()[-1])
                self.assertGreater(status['report_errors'] if kind == 'report-failure' else status['start_failures'], 0)

    def test_native_only_and_hybrid_combination_guards(self):
        for definitions, message in (
                (['VOXSHIFT_HOST_PROFILE=1', 'JUCE_MAJOR_VERSION=8'], 'Host profiling is native MPC only'),
                ([*ROLLING, 'VOXSHIFT_HOST_PROFILE=1', 'VOXSHIFT_HYBRID_ANALYSIS_WORKER=1'],
                 'Host profiling and hybrid analysis cannot be combined')):
            command, result = self.compile(None, definitions, syntax=True)
            self.assertNotEqual(result.returncode, 0, str(command))
            self.assertIn(message, result.stdout + result.stderr)

    def test_worker_storage_allocation_failure_preserves_audio(self):
        with audio_workspace() as scratch:
            for renderer, flags in [('studio', []), ('rolling', ROLLING)]:
                directory = scratch / (renderer + '-failed-profiles')
                captures = {}
                for enabled in (0, 1):
                    binary = scratch / (renderer + '-allocation-' + str(enabled))
                    definitions = [*flags, 'VOXSHIFT_HOST_PROFILE=' + str(enabled),
                                   'VOXSHIFT_HOST_PROFILE_DIRECTORY=' + json.dumps(str(directory))]
                    command, compiled = self.compile(binary, definitions)
                    self.assertEqual(compiled.returncode, 0, str(command) + '\n' + compiled.stderr)
                    result = subprocess.run([str(binary), 'normal', 'allocation-failure'],
                                            capture_output=True, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
                    captures[enabled] = result.stdout
                    status = json.loads(result.stderr.decode().splitlines()[-1])
                    self.assertTrue(status['passed'] and status['caller_FP_preserved'])
                    self.assertEqual(status['cpp_callback_allocations'], 0)
                    if enabled:
                        self.assertGreater(status['worker_storage_allocation_failures'], 0)
                        self.assertEqual(status['worker_storage_allocation_failures'], status['start_failures'])
                        self.assertEqual(status['unmeasured'], status['callbacks'])
                        self.assertEqual(status['sessions'], 0)
                        self.assertEqual(status['recorded'] + status['dropped'] + status['invalid'] + status['report_errors'], 0)
                self.assertEqual(captures[0], captures[1], renderer)
                self.assertFalse(directory.exists(), 'Failed startup wrote profile reports')


if __name__ == '__main__':
    unittest.main()
