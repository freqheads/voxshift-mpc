"""Native verifier latency policy, without running its audio-script body."""
import argparse
import ast
import contextlib
import io
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'plugins/VoxShift/scripts/verify_audio.py'


class VerifyAudioPolicy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The existing verifier is an executable script. Load only its actual
        # parser function so this unit test needs no audio/host imports, files
        # or subprocess doubles, and never starts its signal-verification body.
        tree = ast.parse(SCRIPT.read_text(), filename=str(SCRIPT))
        functions = [node for node in tree.body
                     if isinstance(node, ast.FunctionDef) and node.name == 'parse_args']
        if len(functions) != 1:
            raise AssertionError('Exactly one verifier parse_args function required')
        namespace = dict(argparse=argparse, Path=Path, ROOT=ROOT,
                         PROJECT=ROOT / 'plugins/VoxShift', __doc__='Verifier policy test')
        exec(compile(ast.Module(body=functions, type_ignores=[]), str(SCRIPT), 'exec'), namespace)
        cls.parse_args = staticmethod(namespace['parse_args'])

    def test_default_build_uses_studio_live_off_delay(self):
        args = self.parse_args([])
        self.assertEqual(args.renderer, 'studio')
        self.assertEqual(args.expected_neutral_latency, 2048)

    def test_renderer_defaults_match_each_declared_output_timeline(self):
        for renderer, expected in [('studio', 2048), ('rolling', 0), ('rolling-independent', 0)]:
            with self.subTest(renderer=renderer):
                self.assertEqual(self.parse_args(['--renderer', renderer]).expected_neutral_latency, expected)

    def test_explicit_policy_is_preserved_including_zero(self):
        for renderer in ['studio', 'rolling', 'rolling-independent']:
            for override in [0, 128, 2048]:
                with self.subTest(renderer=renderer, override=override):
                    args = self.parse_args(['--renderer', renderer,
                                            '--expected-neutral-latency', str(override)])
                    self.assertEqual(args.expected_neutral_latency, override)

    def test_negative_delay_and_unknown_renderer_are_rejected(self):
        for argv in [['--expected-neutral-latency', '-1'], ['--renderer', 'unknown']]:
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    self.parse_args(argv)
                self.assertEqual(error.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
