"""Source/causality gates for the second opt-in formant grid; no vendor hosting."""
from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'comparison'))
import formant200_models as models
from dsp_lab.provenance import sha256


class Formant200Tests(unittest.TestCase):
    def test_grid_is_complete_and_preserves_frozen_anchors(self):
        rows = models.grid()
        self.assertEqual([r['agent_number'] for r in rows], list(range(4, 88)))
        self.assertEqual(len({(r['phase_offset'], r['support_scale'],
                              r['gain_exponent'], r['placement']) for r in rows}), 84)
        before = sha256(ROOT/'plugins/VoxShift/src/VoiceEngine.h')
        frozen = json.loads((ROOT/'evidence/formant-100/finalists-frozen.json').read_text())
        frozen = {r['candidate_id']: r for r in frozen['candidates']}
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory)/'grid'
            manifest = models.generate(output=destination)
            anchors = [r for r in manifest['candidates'] if r['exact_anchor']]
            self.assertEqual({r['exact_anchor'] for r in anchors}, {'B086', 'B088'})
            for row in anchors:
                actual = models.tree_hashes(Path(row['project_dir'])/'src')
                expected = {Path(p).name:h for p,h in frozen[row['exact_anchor']]['source_sha256'].items()}
                self.assertEqual(actual, expected)
            with self.assertRaises(FileExistsError):
                models.generate(output=destination)
        self.assertEqual(sha256(ROOT/'plugins/VoxShift/src/VoiceEngine.h'), before)

    def test_causal_excursion_bound_covers_both_window_edges(self):
        # Independently evaluate the actual source coordinate at both ends of
        # the supported window; m=0,T=1 fixes units without limiting ratios.
        for phase in models.PHASES:
            for scale in models.SUPPORTS:
                for ratio in (0.5, 0.63, 0.79, 1.0, 1.26, 1.59, 2.0):
                    support = scale/ratio
                    bound = abs(ratio-1)*(phase+support)
                    for distance in (-support, 0, support):
                        source = ratio*distance+phase*(ratio-1)
                        self.assertLessEqual(abs(source-distance), bound+1e-12)

    def test_unknown_source_and_out_of_grid_parameters_fail(self):
        with self.assertRaises(ValueError):
            models.patch_grain('unexpected source', 0, .75, 0)
        with self.assertRaises(ValueError):
            models.patch_grain('unexpected source', 1.1, 1, .5)
