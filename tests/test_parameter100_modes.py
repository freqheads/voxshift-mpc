"""Mode semantics and unresolved evidence preservation; no hosted audio claim."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'comparison'))
from parameter100_modes import intended_note, interpret_mode_window
from parameter100_pitch_family import SCHEMA


class ModeSemantics(unittest.TestCase):
    def test_declared_chromatic_boundaries_and_pitch_offset(self):
        notes = [56.65, 57.35, 57.45, 57.55, 60.2, 64.65]
        self.assertEqual([intended_note(n, 1, 0) for n in notes], [57,57,57,58,60,65])
        self.assertEqual([intended_note(n, 1, 7) for n in notes], [64,64,64,65,67,72])
        self.assertEqual(intended_note(57.5, 1, 0), 58)
        self.assertEqual(intended_note(-1.5, 1, 0), -2)
        self.assertEqual(intended_note(57.45, 0, 7), 64.45)
        self.assertEqual(intended_note(57.45, 2, 7), 67)
        self.assertEqual(intended_note(57.45, 2, 7, robot_note=72), 79)

    def test_intended_target_cannot_resolve_missing_or_ambiguous_family(self):
        for status in ('unresolved_missing_fundamental', 'unresolved_multiple_primitive_families'):
            family = {'schema': SCHEMA, 'status': status, 'adjudicated_fundamental_hz': None,
                      'observed_frames': [0,9600], 'supported_primitive_family_candidates_hz': [220.],
                      'yin_observation': {'frequency_hz': 880., 'candidates': [{'frequency_hz': 220.}]},
                      'prominent_retained_spectral_peaks': [], 'all_yin_candidate_grids': [], 'limits': 'test'}
            original = copy.deepcopy(family)
            result = interpret_mode_window(family, 57, 1, 0)
            self.assertEqual(result['family_status'],status)
            self.assertIsNone(result['adjudicated_midi_A440'])
            self.assertIsNone(result['adjudicated_minus_intended_cents'])
            result['yin_observation']['candidates'][0]['frequency_hz'] = 1
            self.assertEqual(family,original)

    def test_nonfinite_notes_and_invalid_discrete_mode_rejected(self):
        for source,mode,pitch in ((float('nan'),0,0),(57,True,0),(57,.5,0),(57,3,0),(57,0,float('inf'))):
            with self.assertRaises(ValueError):
                intended_note(source,mode,pitch)


if __name__ == '__main__':
    unittest.main()
