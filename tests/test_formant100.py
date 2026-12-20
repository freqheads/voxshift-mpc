"""F100 declaration and generated-source compatibility gates (no vendor hosting)."""
from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'comparison'))
import formant100
import formant100_wet as wet


class Formant100Tests(unittest.TestCase):
    def test_grid_covers_declared_product_once(self):
        manifest = ROOT/'evidence/formant-100/candidates.json'
        rows = json.loads(manifest.read_text())['candidates']
        self.assertEqual(len(rows), 72)
        definitions = []
        for row in rows:
            item = formant100.load_candidate(manifest, row['candidate_id'])
            definitions.append(tuple(sorted(item['definitions'].items())))
        self.assertEqual(len(set(definitions)), 72)
        with self.assertRaises(ValueError):
            formant100.load_candidate(manifest, 'B999')

    def test_generator_reproduces_frozen_engine_and_actual_abi_latency(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = wet.generate(22, output=Path(directory))
            self.assertEqual(len(rows), 8)
            for row in rows:
                project = Path(row['project_dir'])
                engine = (project/'src/VoiceEngine.h').read_text()
                abi = (project/'src/VoxShift.cpp').read_text()
                self.assertIn('static constexpr int latency=2417;', engine)
                self.assertIn('i.latencySamples=vox::Engine::latency;', abi)
                self.assertIn('static constexpr int latency=N;', engine)
                self.assertEqual(row['qualified_sample_rate'], 48000)
            self.assertEqual([r['parent'] for r in rows], ['A009']*4+['A022']*4)
            self.assertEqual(rows, wet.generate(22, output=Path(directory)))
            with self.assertRaises(ValueError):
                wet.generate(40, output=Path(directory))

    def test_patch_rejects_unknown_source_layout(self):
        with self.assertRaises(ValueError):
            wet.patch('unknown engine')


if __name__ == '__main__':
    unittest.main()
