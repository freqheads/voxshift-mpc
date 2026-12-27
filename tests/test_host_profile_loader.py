"""Untimed actual-library loader checks; no device or deadline qualification."""
import contextlib
import io
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import unittest

from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.provenance import sha256, toolchain
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_host_profile_native import AVAILABLE, ROLLING


@unittest.skipUnless(AVAILABLE and sys.platform == 'darwin', 'Matching headers and macOS native SDK required')
class NativeHostProfileLoader(unittest.TestCase):
    def test_actual_libraries_open_suspend_close(self):
        # A qualification driver can retain these scalar identities after the
        # workspace closes; ordinary test discovery writes no durable reports.
        self.run_records = []
        with audio_workspace() as scratch:
            # The SDK owns library loading, ABI dispatch and close transport.
            sdk = scratch / 'sdk'
            for name in ('framework', 'scripts'):
                shutil.copytree(ROOT / name, sdk / name,
                                ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            shutil.copyfile(ROOT / 'VERSION', sdk / 'VERSION')
            compiler = shlex.split(os.environ.get('CXX', 'c++'))
            probe = scratch / 'loader-probe'
            command = [*compiler, '-std=c++17', '-O2', '-fno-fast-math',
                       '-I' + str(ROOT / 'framework'),
                       str(ROOT / 'tests/host_profile_loader_probe.cpp'), '-pthread', '-o', str(probe)]
            compiled = subprocess.run(command, text=True, capture_output=True, timeout=90)
            self.assertEqual(compiled.returncode, 0, str(command) + '\n' + compiled.stderr)
            for renderer, flags in [('studio', []), ('rolling', ROLLING)]:
                for enabled in (0, 1):
                    with self.subTest(renderer=renderer, enabled=enabled):
                        project = scratch / (renderer + str(enabled))
                        reports = scratch / (renderer + str(enabled) + '-reports')
                        shutil.copytree(ROOT / 'plugins/VoxShift/src', project / 'src')
                        shutil.copyfile(ROOT / 'plugins/VoxShift/plugin.json', project / 'plugin.json')
                        definitions = ['-D' + value for value in flags] + [
                            '-DVOXSHIFT_HOST_PROFILE=' + str(enabled),
                            '-DVOXSHIFT_HOST_PROFILE_DIRECTORY=' + json.dumps(str(reports))]
                        arguments = [str(project), '--target', 'native', '--toolchain', 'gcc',
                                     '--native-toolchain', 'system', '--no-presets', '--no-ui', '--no-validate']
                        row = dict(renderer=renderer, enabled=enabled, tools=toolchain(), stage='building',
                            host_profile_sha256=sha256(project / 'src/VoxShiftHostProfile.h'),
                            probe_sha256=sha256(probe),
                            probe_source_sha256=sha256(ROOT / 'tests/host_profile_loader_probe.cpp'),
                            sdk_host_sha256=sha256(ROOT / 'scripts/host-sim/host_sim.cpp'),
                            build_arguments=arguments, build_definitions=definitions)
                        self.run_records.append(row)
                        build_log = io.StringIO()
                        try:
                            with contextlib.redirect_stdout(build_log), contextlib.redirect_stderr(build_log):
                                code = run_mpc_build(sdk, arguments, extra_flags=definitions)
                        finally:
                            row['build_log'] = build_log.getvalue()
                        row['build_returncode'] = code
                        self.assertEqual(code, 0, build_log.getvalue())
                        previous = set(reports.glob('*-metadata.jsonl'))
                        library = project / 'build/native/voxshift.dylib'
                        row.update(library_sha256=sha256(library), stage='running')
                        try:
                            result = subprocess.run([str(probe), str(library), str(enabled)],
                                                    text=True, capture_output=True, timeout=60)
                        except subprocess.TimeoutExpired as error:
                            row.update(stage='timeout',
                                probe_stdout=error.stdout.decode(errors='replace') if isinstance(error.stdout, bytes) else error.stdout,
                                probe_stderr=error.stderr.decode(errors='replace') if isinstance(error.stderr, bytes) else error.stderr)
                            raise
                        row.update(stage='returned', probe_returncode=result.returncode,
                                   probe_stdout=result.stdout, probe_stderr=result.stderr)
                        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                        status = json.loads(result.stdout.splitlines()[-1])
                        row['probe_status'] = status
                        self.assertTrue(status['passed'] and status['sdk_loader_used'])
                        self.assertEqual(status['cycles'], 32)
                        self.assertEqual(status['audio_callbacks'], 0)
                        self.assertFalse(status['hardware_or_timing_claim'])
                        new = set(reports.glob('*-metadata.jsonl')) - previous
                        row['final_metadata_files_checked'] = len(new)
                        self.assertEqual(len(new), status['expected_final_sessions'])
                        for path in new:
                            row['metadata_text_under_check'] = path.read_text()
                            metadata = json.loads(row['metadata_text_under_check'])
                            row['metadata_under_check'] = dict(name=path.name, value=metadata)
                            self.assertTrue(metadata['final'] and metadata['counter_reconciliation_final'])
                            self.assertEqual(metadata['total_callback_invocations'], 0)
                            self.assertEqual(metadata['start_failures_lifetime'], 0)
                            self.assertEqual(metadata['start_timeout_events_lifetime'], 0)
                            self.assertEqual(metadata['lifecycle_collisions_lifetime'], 0)
                            self.assertEqual(metadata['service_failures_lifetime'], 0)
                            row.pop('metadata_under_check')
                            row.pop('metadata_text_under_check')
                        row['stage'] = 'passed'


if __name__ == '__main__':
    unittest.main()
