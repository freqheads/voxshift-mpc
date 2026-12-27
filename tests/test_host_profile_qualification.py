"""The opt-in qualification recipe must retain its executable assertions."""
import os
from pathlib import Path
import subprocess
import sys
import unittest

from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
RECIPE = ROOT / 'research/blocked-pitch/lifecycle39/verify39.py'


@unittest.skipUnless(os.name == 'posix', 'Mac/POSIX qualification recipe')
class HostProfileQualificationGuard(unittest.TestCase):
    def test_optimized_python_is_rejected_before_creating_output(self):
        with audio_workspace() as scratch:
            for via_environment in (False, True):
                with self.subTest(via_environment=via_environment):
                    output = scratch / ('environment' if via_environment else 'flag')
                    environment = dict(os.environ)
                    environment.pop('PYTHONOPTIMIZE', None)
                    if via_environment:
                        environment['PYTHONOPTIMIZE'] = '1'
                    command = [sys.executable, '-B'] + ([] if via_environment else ['-O']) + [
                        str(RECIPE), '--output', str(output),
                        '--compiler', str(scratch / 'must-not-run'),
                        '--zig-python', str(scratch / 'must-not-run-either')]
                    result = subprocess.run(command, env=environment, capture_output=True,
                                            text=True, timeout=20)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('qualification assertions are required', result.stderr)
                    self.assertFalse(output.exists(), 'Rejected qualification created an output directory')


if __name__ == '__main__':
    unittest.main()
