"""Source-bound offline Host38 lifecycle reproductions, including retained failures.

The expected child termination documents unsupported destruction with a live
callback scope. A passing probe is not host-contract, loader or device admission.
"""
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import unittest

from dsp_lab.cpp import get_include
from dsp_lab.provenance import toolchain
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
HEADER = Path(os.environ.get('VOXSHIFT_HOST_PROFILE_LIFECYCLE_HEADER',
                            ROOT / 'plugins/VoxShift/src/VoxShiftHostProfile.h')).resolve()
KNOWN_HEADERS = {
    '3e980e7ac681f4cc0b0b43faef184738f1e8fe1c9d632aaf271e74c147838eb4':
        dict(label='frozen-f5-baseline', has_timeout_counter=False, expected_timeout_failures=0),
    '9d2a28dbf20dab3b7458ec135df07bd0e64052483e6e1aa54316f89766186359':
        dict(label='candidate-lifecycle39', has_timeout_counter=True, expected_timeout_failures=1),
}
INCLUDE = Path(get_include())
AVAILABLE = (INCLUDE / 'dsp_lab/runtime_thread_observation.hpp').is_file()
CASES = ('serial', 'stop-active-scope', 'stop-during-start', 'start-during-stop',
         'startup-timeout', 'destroy-active-scope', 'timeout-then-setup-exception',
         'creation-allocation-failure')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@unittest.skipUnless(AVAILABLE, 'Matching published Host38 shared headers required')
class FrozenHostProfileLifecycle(unittest.TestCase):
    def test_controlled_lifecycle_boundaries_and_expected_failure(self):
        header_sha256 = digest(HEADER)
        self.assertIn(header_sha256, KNOWN_HEADERS,
                      'Source-bound reproduction requires explicit review for a changed header')
        expected = KNOWN_HEADERS[header_sha256]
        evidence = os.environ.get('VOXSHIFT_HOST_PROFILE_LIFECYCLE_EVIDENCE_DIR')
        retained = Path(evidence).resolve() if evidence else None
        if retained:
            retained.mkdir(parents=True, exist_ok=False)
        record = dict(schema='voxshift-host38-frozen-lifecycle-reproduction-v1',
                      scope='Offline synthetic lifecycle only; no SDK/audio engine, loader, device or timing qualification',
                      header_sha256=header_sha256, header_expectation=expected,
                      probe_sha256=digest(Path(__file__).with_name('host_profile_lifecycle_probe.cpp')),
                      driver_sha256=digest(__file__), shared_toolchain=toolchain(), cases=[])
        try:
            with audio_workspace() as scratch:
                copied = scratch / 'VoxShiftHostProfile.h'
                shutil.copyfile(HEADER, copied)
                self.assertEqual(digest(copied), header_sha256)
                binary = scratch / 'host-profile-lifecycle39'
                dependency = scratch / 'lifecycle39.d'
                argv = [*shlex.split(os.environ.get('CXX', 'c++')), '-std=c++17', '-O2', '-fno-fast-math',
                        '-I' + str(scratch), '-I' + str(INCLUDE),
                        '-DVOXSHIFT_HOST_PROFILE_DIRECTORY=' + json.dumps(str(scratch / 'reports')),
                        '-DVOXSHIFT_HOST_PROFILE_TAG="voxshift-lifecycle39"',
                        '-DVOXSHIFT_LIFECYCLE_HAS_TIMEOUT_COUNTER=' + str(int(expected['has_timeout_counter'])),
                        '-DVOXSHIFT_LIFECYCLE_EXPECT_TIMEOUT_FAILURES=' + str(expected['expected_timeout_failures']),
                        '-MD', '-MF', str(dependency),
                        str(Path(__file__).with_name('host_profile_lifecycle_probe.cpp')), '-pthread', '-o', str(binary)]
                built = subprocess.run(argv, capture_output=True, text=True, timeout=120)
                record['build'] = dict(argv=argv, returncode=built.returncode,
                                       stdout=built.stdout, stderr=built.stderr)
                self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
                self.assertIn(str(copied), dependency.read_text())
                record['included_header_dependency_verified'] = True
                record['binary_sha256'] = digest(binary)
                if retained:
                    shutil.copyfile(copied, retained / copied.name)
                    shutil.copyfile(dependency, retained / dependency.name)
                for case in CASES:
                    result = subprocess.run([str(binary), case], capture_output=True, text=True, timeout=15)
                    row = dict(case=case, argv=[str(binary), case], returncode=result.returncode,
                               stdout=result.stdout, stderr=result.stderr)
                    record['cases'].append(row)
                    if retained:
                        (retained / 'result.json').write_text(json.dumps(record, indent=2) + '\n')
                    if case == 'destroy-active-scope':
                        self.assertEqual(result.returncode, 86, row)
                        self.assertIn('UNSUPPORTED_OWNER_DESTRUCTION_WITH_ACTIVE_SCOPE', result.stderr)
                        self.assertIn('EXPECTED_UNSUPPORTED_DESTRUCTION_TERMINATE', result.stderr)
                        self.assertNotIn('UNEXPECTED_DESTRUCTOR_RETURN', result.stderr)
                        row['expected_unsupported_failure_observed'] = True
                    else:
                        self.assertEqual(result.returncode, 0, row)
                        status = json.loads(result.stdout.splitlines()[-1])
                        self.assertTrue(status['passed'], row)
                        self.assertEqual(status['core_limit'], 0)
                        self.assertFalse(status['sdk_or_audio_engine_called'])
                        if case == 'startup-timeout':
                            self.assertEqual(status['start_failures'], expected['expected_timeout_failures'])
                            self.assertEqual(status['start_timeouts'], 1 if expected['has_timeout_counter'] else None)
                        elif case == 'timeout-then-setup-exception':
                            self.assertEqual(status['injected_setup_allocation_failures'], 1)
                            self.assertEqual(status['start_failures'], expected['expected_timeout_failures'] + 1)
                            self.assertEqual(status['start_timeouts'], 1 if expected['has_timeout_counter'] else None)
                            self.assertEqual(status['sessions'], 0)
                        elif expected['has_timeout_counter']:
                            self.assertEqual(status['start_timeouts'], 0)
                        row['status'] = status
                record['status'] = 'all_frozen_observations_reproduced_expected_failure_retained'
                self.assertEqual(digest(HEADER), header_sha256, 'Selected header changed during probe')
            record['owned_binary_reports_workspace_removed'] = not scratch.exists()
        finally:
            if retained:
                (retained / 'result.json').write_text(json.dumps(record, indent=2) + '\n')


if __name__ == '__main__':
    unittest.main()
