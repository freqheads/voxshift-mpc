"""Source guards for the explicit loading repair; performs no C++ build.

These checks are limited to source/selection contracts. Actual compiler guard,
small-stack preparation and complete-consumer results are separate evidence.
"""
from pathlib import Path
import ast
import hashlib
import json
import re
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[3]
OWN = Path(__file__).resolve().parent
BASE = 'b27b59324434160e18bab48422ba5090aed27d95'
TARGET = 'plugins/VoxShift/src/LowLatencyVoiceEngine.h'


class LoadingRepairSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = json.loads((OWN / 'heap_setup_consumer_plan.json').read_text())
        cls.patch = (OWN / 'heap_setup_consumer.patch').read_text()
        cls.before = subprocess.check_output(['git', '-C', str(ROOT), 'show', BASE + ':' + TARGET]).decode()
        cls.after = (ROOT / TARGET).read_text()

    def test_exact_reviewed_insertion_patch(self):
        self.assertEqual(hashlib.sha256(self.before.encode()).hexdigest(), self.plan['target_before_sha256'])
        self.assertEqual(hashlib.sha256(self.after.encode()).hexdigest(), self.plan['target_after_sha256'])
        self.assertEqual(hashlib.sha256(self.patch.encode()).hexdigest(), self.plan['patch']['sha256'])
        # Reconstruct the reviewed insertion-only patch in memory, using every
        # context line; neither Git nor an external patch tool writes source.
        original = self.before.splitlines(keepends=True)
        edits = self.patch.splitlines(keepends=True)
        actual, cursor, position, added = [], 0, 0, 0
        while position < len(edits):
            match = re.match(r'@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@', edits[position])
            if match is None:
                position += 1
                continue
            start = int(match.group(1)) - 1
            self.assertGreaterEqual(start, cursor)
            actual.extend(original[cursor:start])
            cursor, position = start, position + 1
            while position < len(edits) and not edits[position].startswith('@@ '):
                line = edits[position]
                if line.startswith(' '):
                    self.assertEqual(line[1:], original[cursor])
                    actual.append(original[cursor])
                    cursor += 1
                elif line.startswith('+'):
                    actual.append(line[1:])
                    added += 1
                else:
                    self.fail('Unexpected removal or patch directive: ' + line)
                position += 1
        actual.extend(original[cursor:])
        self.assertEqual(added, 31)
        self.assertEqual(''.join(actual), self.after)

    def test_default_projection_preserves_entire_previous_header(self):
        # Remove only the added declaration preamble, then select each new
        # heap0 #else branch while preserving every nested original directive.
        start = self.after.index('\n// Setup-only heap scratch is an explicit first-trial research selection.')
        end = self.after.index('\n// Optional exact reuse', start)
        projected = self.after[:start] + self.after[end:]
        lines = projected.splitlines(keepends=True)
        result, i = [], 0
        while i < len(lines):
            if lines[i] != '#if VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP\n':
                result.append(lines[i]); i += 1; continue
            depth, keep, i = 1, False, i + 1
            while depth:
                line = lines[i]
                if line.startswith(('#if ', '#ifdef ', '#ifndef ')):
                    depth += 1
                elif line.startswith('#endif'):
                    depth -= 1
                    if depth == 0:
                        i += 1
                        break
                elif line.startswith('#else') and depth == 1:
                    keep = True; i += 1; continue
                if keep:
                    result.append(line)
                i += 1
        self.assertEqual(''.join(result), self.before)

    def test_default_binary_and_first_trial_guards_present(self):
        self.assertIn('#ifndef VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP\n#define VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP 0\n#endif', self.after)
        self.assertIn('#if VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP != 0 && VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP != 1', self.after)
        self.assertIn('#error Heap_staged_setup_first_trial_requires_common_rolling_profile3_backend6_nohybrid', self.after)
        for term in ('VOXSHIFT_RUNTIME_PROFILE != 3', 'VOXSHIFT_RESEARCH_PITCH_BACKEND != 6',
                     'VOXSHIFT_HYBRID_ANALYSIS_WORKER', '!defined(VOXSHIFT_STUDIO_RENDERER)',
                     '!defined(VOXSHIFT_GUIDED_STEREO_RENDERER)'):
            self.assertIn(term, self.after[:self.after.index('// Optional exact reuse')])

    def test_heap_failures_abort_before_success(self):
        for call, error in [
            ('if(!reader_.prepareHeapStaged(1.,dsp_lab::runtime::SincPhaseInterpolation::linear,',
             'throw std::invalid_argument("Cannot prepare heap-staged sinc coefficient differences")'),
            ('if(!reader_.prepareHeapStaged(1.,dsp_lab::runtime::SincPhaseInterpolation::linear))',
             'throw std::invalid_argument("Cannot prepare heap-staged sinc reader")'),
            ('if(!cachedSource_.prepareHeapStaged(sourceHistories(),8.f,reader_))',
             'throw std::invalid_argument("Cannot prepare heap-staged cached source basis")'),
        ]:
            start = self.after.index(call)
            self.assertLess(self.after.index(error, start), self.after.index('        reset();', start))

    def test_runtime_suffix_unmodified(self):
        marker = '    void reset(const Controls& controls=Controls{})noexcept{'
        self.assertEqual(self.before[self.before.index(marker):], self.after[self.after.index(marker):])

    def test_runner_selection_is_explicit_and_plan_only_by_default(self):
        source = (OWN / 'preserve_heap41.py').read_text()
        tree = ast.parse(source)
        arguments = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'add_argument':
                if node.args and isinstance(node.args[0], ast.Constant):
                    arguments[node.args[0].value] = {item.arg: ast.literal_eval(item.value) for item in node.keywords
                        if item.arg in ('choices', 'required', 'action', 'default')}
        self.assertEqual(arguments['--setup-selection']['choices'], ['heap-staged'])
        self.assertTrue(arguments['--setup-selection']['required'])
        self.assertEqual(arguments['--execute']['action'], 'store_true')
        self.assertNotIn('default', arguments['--execute'])
        self.assertIn("approved['binding'] == record['binding']", source)
        self.assertIn("sha256(args.approved_plan) == args.approved_plan_sha256", source)
        self.assertIn('run_compile_guards(args, roles, workspace, output, record)', source)

    def test_new_python_sources_parse_without_import_or_execution(self):
        for name in ('heap_bridge41.py', 'preserve_heap41.py'):
            ast.parse((OWN / name).read_text(), filename=name)

    def test_syntax_guards_bind_exported_sdk_abi_support(self):
        # Hybrid1 must reach the intentional consumer guard instead of failing
        # on an omitted mpc_plugin.h search path before that guard is parsed.
        source = (OWN / 'preserve_heap41.py').read_text()
        function = next(node for node in ast.parse(source).body
                        if isinstance(node, ast.FunctionDef) and node.name == 'run_compile_guards')
        body = ast.get_source_segment(source, function)
        self.assertIn("'-I' + str(selected.sdk / 'framework')", body)
        self.assertIn('bridge.prove_dependencies', body)


if __name__ == '__main__':
    unittest.main(verbosity=2)
