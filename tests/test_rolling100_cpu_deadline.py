"""CPU study binding/statistics checks; no plugin processing or timing runs."""
import importlib.util
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from types import ModuleType
import unittest
from unittest import mock

from dsp_lab.provenance import sha256

SOURCE = Path(__file__).resolve().parents[1]/'comparison/rolling100_cpu_deadline.py'
SPEC = importlib.util.spec_from_file_location('rolling100_cpu070_checks', SOURCE)
CPU = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(CPU)
GUIDED = CPU.module(SOURCE.parents[1]/'tests/test_guided_realtime_native.py',
    'rolling100_cpu084_guided_fixture')


class CpuDeadlinePolicy(unittest.TestCase):
    def test_observer_contract_is_explicit_and_legacy_rolling_stays_v2(self):
        self.assertEqual(CPU.observer_version({'kind': 'studio'}), 0)
        self.assertEqual(CPU.observer_version({'kind': 'rolling'}), 2)
        self.assertEqual(CPU.observer_version({'kind': 'rolling', 'channel_policy': 'shared'}), 2)
        self.assertEqual(CPU.observer_version({'kind': 'rolling', 'channel_policy': 'guided'}), 3)
        for variant in ({'kind': 'studio', 'channel_policy': 'guided'},
                        {'kind': 'rolling', 'channel_policy': 'guided', 'observer_version': 2},
                        {'kind': 'rolling', 'channel_policy': 'shared', 'observer_version': 3},
                        {'kind': 'rolling', 'observer_version': True},
                        {'kind': 'rolling', 'channel_policy': 'left'}, {'kind': 'unknown'}):
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                CPU.observer_version(variant)

    def guided_record(self):
        observer = GUIDED.payload()
        record = dict(schema='voxshift-rolling100-callback-probe-v2',
            observer_version=3, observer=observer, reported_latency_samples=0,
            processed_frames=2)
        variant = dict(kind='rolling', channel_policy='guided', observer_version=3,
            expected_latency_samples=0, settings=copy.deepcopy(GUIDED.PROFILE))
        case = dict(rate=48000, block=2, warmup=0, iterations=1)
        return record, variant, case

    def test_complete_guided_readback_is_preserved_including_failure_counters(self):
        record, variant, case = self.guided_record()
        # Timing identity does not relabel a retained DSP failure as success.
        record['observer']['lanes'][1]['snapshot']['observation']['modelFailures'] = 7
        before = copy.deepcopy(record)
        CPU.validate_run_observer(record, variant, case, GUIDED.native)
        self.assertEqual(record, before)

    def test_guided_readback_cannot_hide_right_reference_or_coherent_wrong_workload(self):
        for kind in ('v2_fallback', 'right_missing', 'reference_missing', 'right_settings',
                     'all_settings', 'all_rate', 'all_frames', 'aggregate_frames',
                     'processed_frames', 'latency', 'nonfinite'):
            record, variant, case = self.guided_record()
            value = record['observer'];nodes = [value['reference'], *value['lanes']]
            snapshots = [value['aggregate'], *[node['snapshot'] for node in nodes]]
            if kind == 'v2_fallback': record['observer_version'] = 2
            if kind == 'right_missing': value['lanes'].pop()
            if kind == 'reference_missing': value['reference'] = None
            if kind == 'right_settings': snapshots[-1]['settings']['maxCaptureIntervalMs'] = 5
            if kind == 'all_settings':
                for snapshot in snapshots: snapshot['settings']['maxCaptureIntervalMs'] = 5
            if kind == 'all_rate':
                for node in nodes: node['guidance']['sampleRate'] = 44100
            if kind == 'all_frames':
                for node in nodes: node['guidance']['sampleIndex'] = 2
                for snapshot in snapshots: snapshot['observation']['samples'] = 3
            if kind == 'aggregate_frames': value['aggregate']['observation']['samples'] = 3
            if kind == 'processed_frames': record['processed_frames'] = 3
            if kind == 'latency': record['reported_latency_samples'] = 2048
            if kind == 'nonfinite': nodes[-1]['guidance']['sourceHz'] = float('nan')
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                CPU.validate_run_observer(record, variant, case, GUIDED.native)

    def test_studio_and_legacy_shared_readback_keep_original_settings_policy(self):
        record, variant, case = self.guided_record()
        record['observer_version'] = 2
        record['observer'] = copy.deepcopy(record['observer']['aggregate'])
        variant.pop('channel_policy');variant.pop('observer_version')
        CPU.validate_run_observer(record, variant, case, GUIDED.native)
        record.update(observer=None, observer_version=0, reported_latency_samples=2048)
        variant = dict(kind='studio', expected_latency_samples=2048)
        CPU.validate_run_observer(record, variant, case, GUIDED.native)
        record['observer'] = {}
        with self.assertRaisesRegex(ValueError, 'Studio unexpectedly'):
            CPU.validate_run_observer(record, variant, case, GUIDED.native)

    def sdk_snapshot(self, directory):
        root = Path(directory)
        (root/'comparison').mkdir()
        (root/'sdk/scripts').mkdir(parents=True)
        shutil.copy2(SOURCE.parent/'rolling100_arm_functional.py', root/'comparison/rolling100_arm_functional.py')
        adapter = CPU.module(root/'comparison/rolling100_arm_functional.py', 'rolling100_cpu075_test_policy')
        for name in adapter.SDK_PYTHON_FILES:
            shutil.copy2(SOURCE.parents[1]/'scripts'/name, root/'sdk/scripts'/name)
        return root, adapter

    def test_sdk_closure_imports_in_fresh_isolated_process_despite_parent_cache_and_pythonpath(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            root, adapter = self.sdk_snapshot(directory)
            (Path(outside)/'mpc_discover.py').write_text('raise AssertionError("live fallback")\n')
            cached = ModuleType('mpc_discover'); cached.__file__ = str(Path(outside)/'mpc_discover.py')
            with mock.patch.dict(os.environ, {'PYTHONPATH': outside}), mock.patch.dict(sys.modules, {'mpc_discover': cached}):
                result = CPU.sdk_import_preflight(root)
            self.assertEqual(result['status'], 'passed_import_only', result)
            self.assertEqual(result['returncode'], 0)
            record = result['result']
            self.assertTrue(record['isolated'])
            self.assertEqual(record['initial_sdk_modules'], [])
            self.assertEqual(record['blocked_operations'], [])
            self.assertEqual(record['remote_instances'], 0)
            self.assertEqual(record['plugin_loads'], 0)
            self.assertEqual(set(record['modules']), {Path(n).stem for n in adapter.SDK_PYTHON_FILES})
            for name, row in record['modules'].items():
                self.assertEqual(row['path'], str((root/'sdk/scripts'/(name+'.py')).resolve()))
                self.assertEqual(row['sha256'], sha256(root/'sdk/scripts'/(name+'.py')))

    def test_missing_sdk_dependency_cannot_fall_back_to_pythonpath(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            root, _ = self.sdk_snapshot(directory)
            shutil.move(root/'sdk/scripts/mpc_discover.py', Path(outside)/'mpc_discover.py')
            with mock.patch.dict(os.environ, {'PYTHONPATH': outside}):
                result = CPU.sdk_import_preflight(root)
            self.assertEqual(result['status'], 'failed_import_only')
            self.assertNotEqual(result['returncode'], 0)
            self.assertIn('dependency missing or outside archive: mpc_discover.py', result['result']['error'])
            self.assertEqual(result['result']['blocked_operations'], [])

    def test_sdk_import_policy_rejects_foreign_cached_modules(self):
        with tempfile.TemporaryDirectory() as directory:
            root, adapter = self.sdk_snapshot(directory)
            for name in ('signing', 'presets', 'mpc_remote', 'mpc_discover'):
                cached = ModuleType(name); cached.__file__ = '/outside-live-sdk/'+name+'.py'
                with self.subTest(name=name), mock.patch.dict(sys.modules, {name: cached}), self.assertRaisesRegex(ValueError, 'Cached SDK Python module is outside archive'):
                    adapter.sdk_python_dependencies(root)

    def test_import_preflight_blocks_network_and_child_launches_before_they_happen(self):
        for injected, event in (('socket.create_connection(("192.168.1.20", 22))', 'socket.getaddrinfo'),
                                ('subprocess.run([sys.executable, "-c", "pass"], check=True)', 'subprocess.Popen')):
            with self.subTest(event=event), tempfile.TemporaryDirectory() as directory:
                root, _ = self.sdk_snapshot(directory)
                with (root/'sdk/scripts/mpc_discover.py').open('a') as stream:
                    stream.write('\n'+injected+'\n')
                result = CPU.sdk_import_preflight(root)
                self.assertEqual(result['status'], 'failed_import_only')
                self.assertEqual(result['result']['blocked_operations'], [event])
                self.assertIn('forbids network/process operations', result['result']['error'])

    def test_binary_reuse_requires_identical_complete_compilation_and_protocol_inputs(self):
        files = {name: 'a'*64 for name in ('probe.cpp', 'functional-signal.cpp', 'protocol.json',
            'parents/a/plugins/VoxShift/src/LowLatencyVoiceEngine.h', 'projects/a/plugin.json',
            'projects/a/src/VoxShift.cpp', 'sdk/framework/mpc_plugin.h', 'sdk/scripts/build.py',
            'sdk/scripts/signing.py', 'sdk/scripts/presets.py', 'sdk/scripts/exports.map',
            'sdk/scripts/host-sim/host_sim.cpp', 'sdk/VERSION')}
        parent = dict(files=files, shared_headers={'dsp_lab/runtime.hpp': 'b'*64}, dsp_lab={'source_commit': CPU.PIN})
        fresh = {**parent, 'files': {**files, 'sdk/scripts/mpc_discover.py': 'c'*64,
            'comparison/rolling100_arm_functional.py': 'd'*64, 'driver.py': 'e'*64,
            'sdk-import-preflight.json': 'f'*64}}
        self.assertEqual(CPU.reuse_input_comparison(parent, fresh)['identical_input_sha256'], files)
        for name in files:
            changed = {**fresh, 'files': {**fresh['files'], name: '0'*64}}
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'fresh build required'):
                CPU.reuse_input_comparison(parent, changed)
        for changed in ({**fresh, 'shared_headers': {}}, {**fresh, 'dsp_lab': {'source_commit': '0'*40}}):
            with self.assertRaisesRegex(ValueError, 'fresh build required'):
                CPU.reuse_input_comparison(parent, changed)

    def test_complete_matrix_and_minimum_observation(self):
        rows = CPU.workload()
        self.assertEqual(len(rows), 160)
        self.assertEqual(len({r['id'] for r in rows}), 160)
        self.assertEqual({r['rate'] for r in rows}, set(CPU.RATES))
        self.assertEqual({r['block'] for r in rows}, set(CPU.BLOCKS))
        self.assertEqual({r['case'] for r in rows}, set(CPU.CASES))
        for row in rows:
            self.assertGreaterEqual(row['warmup']*row['block']/row['rate'], .7)
            self.assertGreaterEqual(row['iterations'], 1024)
            self.assertGreaterEqual(row['iterations']*row['block']/row['rate'], 1.4)

    def test_explicit_percentiles_and_no_discarded_cpu_zeros(self):
        case = dict(iterations=4, block=128, rate=48000)
        values = [[.001, 0, 0, 0], [.002, .001, 1, 1], [.003, .002, 4, 5], [.004, .003, 5, 5]]
        result = CPU.describe(dict(callbacks=values, deadline_seconds=128/48000), case)
        self.assertAlmostEqual(result['wall_seconds']['p50'], .0025)
        self.assertAlmostEqual(result['wall_seconds']['p95'], .00385)
        self.assertAlmostEqual(result['wall_seconds']['p99'], .00397)
        self.assertEqual(result['wall_seconds']['max'], .004)
        self.assertAlmostEqual(result['cpu_seconds']['p50'], .0015)
        self.assertEqual(result['observed_wall_deadline_exceedances'], 2)
        self.assertEqual(result['cpu_ids'], [0, 1, 4, 5])
        self.assertEqual(result['cpu_migrations'], 1)
        self.assertEqual(values[0][1], 0)

    def test_malformed_timings_and_wrong_deadline_rejected(self):
        case = dict(iterations=1, block=32, rate=192000)
        for rows in ([], [[0, 0, -1, -1]], [[-1, 1, -1, -1]], [[1, -1, 0, 0]], [[float('nan'), 1, 0, 0]]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                CPU.describe(dict(callbacks=rows, deadline_seconds=32/192000), case)
        with self.assertRaises(ValueError):
            CPU.describe(dict(callbacks=[[1, 1, 0, 0]], deadline_seconds=128/48000), case)

    def test_authorization_bound_to_exact_plan_host_target_and_expiry(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory); plan = directory/'plan.json'; plan.write_text('{"case":"frozen"}\n')
            path = directory/'authorization.json'
            valid = dict(schema='voxshift-rolling100-cpu-deadline-authorization-v1', approved=True,
                plan_sha256=sha256(plan), target='device', host='192.168.1.20',
                quiet_window='Root coordinated serial window; no app changes', expires_unix=time.time()+600)
            path.write_text(json.dumps(valid))
            self.assertEqual(CPU.authorize(path, plan, 'device', '192.168.1.20'), valid)
            for changes in ({'approved': False}, {'approved': 1}, {'expires_unix': time.time()-1},
                            {'expires_unix': True}, {'expires_unix': float('inf')}, {'quiet_window': ''},
                            {'host': '192.168.1.21'}, {'target': 'native'}, {'plan_sha256': '0'*64}):
                path.write_text(json.dumps({**valid, **changes}))
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    CPU.authorize(path, plan, 'device', '192.168.1.20')
            path.write_text(json.dumps(valid)); plan.write_text('{"case":"changed"}\n')
            with self.assertRaises(ValueError):
                CPU.authorize(path, plan, 'device', '192.168.1.20')


if __name__ == '__main__': unittest.main()
