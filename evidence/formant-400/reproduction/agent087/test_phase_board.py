"""Behavioral checks for the declared sixteen-contrast diagnostic objective."""
import copy
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import phase_board as board


def measurement(phases, good=(True, True, True)):
    return {'raw_phase_rad': list(phases), 'phase_reliable': list(good)}


def rows(error=0., common_delay_phase=0.):
    result = []
    for identifier in board.CASE_IDS:
        baseline = identifier.startswith('baseline-')
        # Cross the principal-angle boundary in both directions. The absolute
        # phase differs substantially; condition-minus-baseline cancels it.
        ref = [0., 3.1, -3.1] if baseline else [0., -3.1, 3.1]
        cand = [v + common_delay_phase * (i + 1) + (0. if baseline else error)
                for i, v in enumerate(ref)]
        result.append({'id': identifier,
                       'measurements': {'reference': measurement(ref), 'candidate': measurement(cand)}})
    return result


class ContrastChecks(unittest.TestCase):
    def test_exact_sixteen_and_wrap(self):
        score = board.contrast_score(rows(.2))
        self.assertTrue(score['rankable'])
        self.assertEqual(score['contrast_count'], 16)
        self.assertEqual(score['reliable_contrast_count'], 16)
        self.assertAlmostEqual(score['phase_score_rad'], .2, places=13)
        expected = {f'{c}-F{f:+d}/H{h}' for c in board.CONDITIONS for f in (-3, 3) for h in (2, 3)}
        self.assertEqual({c['id'] for c in score['contrasts']}, expected)

    def test_each_processor_constant_phase_delay_cancels(self):
        first = board.contrast_score(rows(.13, 0.))
        second = board.contrast_score(rows(.13, 1.9))
        self.assertAlmostEqual(first['phase_score_rad'], second['phase_score_rad'], places=13)

    def test_one_unreliable_condition_keeps_sixteen_and_blocks_score(self):
        data = rows()
        data[2]['measurements']['candidate']['phase_reliable'][1] = False
        score = board.contrast_score(data)
        self.assertEqual(len(score['contrasts']), 16)
        self.assertEqual(score['reliable_contrast_count'], 15)
        self.assertFalse(score['rankable'])
        self.assertIsNone(score['phase_score_rad'])
        bad = [v for v in score['contrasts'] if not v['reliable']]
        self.assertEqual(len(bad), 1)
        self.assertEqual(bad[0]['raw_absolute_wrapped_error_rad'], 0.)
        self.assertIsNone(bad[0]['scored_error_rad'])

    def test_unreliable_baseline_invalidates_all_four_corresponding_conditions(self):
        data = rows()
        data[0]['measurements']['reference']['phase_reliable'][2] = False
        score = board.contrast_score(data)
        self.assertEqual(score['reliable_contrast_count'], 12)
        self.assertFalse(score['rankable'])
        self.assertEqual(len(score['contrasts']), 16)

    def test_missing_capture_keeps_missing_contrasts(self):
        data = rows()
        del data[2]['measurements']['candidate']
        score = board.contrast_score(data)
        self.assertFalse(score['rankable'])
        self.assertEqual(score['reliable_contrast_count'], 14)
        self.assertEqual(len(score['contrasts']), 16)
        self.assertEqual(sum(bool(v['missing']) for v in score['contrasts']), 2)

    def test_duplicate_or_extra_capture_rejected(self):
        data = rows()
        with self.assertRaises(ValueError):
            board.contrast_score(data + [copy.deepcopy(data[0])])
        data[0]['id'] = 'undeclared'
        with self.assertRaises(ValueError):
            board.contrast_score(data)


class ProjectionChecks(unittest.TestCase):
    def test_absolute_and_relative_floors_and_zero(self):
        t = np.arange(288000) / 48000
        # H1 is -10 dBFS, H2 -75 dBFS (fails relative threshold),
        # H3 -85 dBFS (fails absolute and relative threshold).
        y = sum(10 ** (db / 20) * np.cos(2 * np.pi * 250 * h * t)
                for h, db in ((1, -10), (2, -75), (3, -85)))
        audio = np.column_stack((y, y)).astype('float32')
        measured = board.measure(audio)
        self.assertEqual(measured['phase_reliable'], [True, False, False])
        self.assertAlmostEqual(measured['dbfs'][1], -75, places=3)
        self.assertIsNone(measured['phase_rad'][1])
        silence = board.measure(np.zeros((288000, 2), dtype='float32'))
        self.assertEqual(silence['phase_reliable'], [False, False, False])
        self.assertTrue(all(math.isfinite(v) for v in silence['dbfs']))


class SelectionChecks(unittest.TestCase):
    @staticmethod
    def outcomes():
        return [{'candidate_id': f'T{i:02d}', 'rankable': True,
                 'development_eligible': True, 'separate_control': False,
                 'score_db': -.01 * (20 - i), 'worst_shifted_component_db': 20 - i}
                for i in range(20)]

    def test_declared_union_eight_plus_eight_deduplicated(self):
        result = board.select_subset(self.outcomes())
        self.assertEqual(result['primary_eight'], [f'T{i:02d}' for i in range(8)])
        self.assertEqual(result['worst_component_eight'], [f'T{i:02d}' for i in range(19, 11, -1)])
        self.assertEqual(len(result['selected_ids']), 16)

    def test_controls_ineligible_and_unrankable_excluded(self):
        data = self.outcomes()
        for index, key in ((0, 'separate_control'), (1, 'development_eligible'), (2, 'rankable')):
            data[index][key] = key == 'separate_control'
        result = board.select_subset(data)
        self.assertFalse({'T00', 'T01', 'T02'} & set(result['selected_ids']))
        self.assertLessEqual(len(result['selected_ids']), 16)

    def test_ties_resolve_primary_then_id(self):
        data = self.outcomes()[:10]
        for value in data:
            value['score_db'] = -.1
            value['worst_shifted_component_db'] = 1.
        result = board.select_subset(data[::-1])
        self.assertEqual(result['primary_eight'], [f'T{i:02d}' for i in range(8)])
        self.assertEqual(result['selected_ids'], result['primary_eight'])

    def test_incomplete_declaration_blocks_before_audio_access(self):
        with tempfile.TemporaryDirectory(dir=board.HERE) as tmp:
            p = Path(tmp) / 'declaration.json'
            p.write_text('{"status":"pending_S"}')
            with patch.object(board, 'existing_board', side_effect=AssertionError('audio reached')):
                with self.assertRaisesRegex(ValueError, 'complete combined'):
                    board.selection(p, Path(tmp) / 'selection.json')

    def test_missing_ready_signal_blocks_before_render(self):
        with tempfile.TemporaryDirectory(dir=board.HERE) as tmp:
            p = Path(tmp) / 'ready.json'
            p.write_text('{"status":"waiting"}')
            with patch.object(board, 'candidate_capture', side_effect=AssertionError('render reached')):
                with self.assertRaisesRegex(ValueError, 'combined-ready'):
                    board.render(Path(tmp) / 'selection.json', p, Path(tmp) / 'output')


if __name__ == '__main__':
    unittest.main()
