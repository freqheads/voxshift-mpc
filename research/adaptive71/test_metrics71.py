"""Independent in-memory checks of adaptive71 acceptance accounting.

These authored observations test the metric API, not the DSP or pitch detector.
No signals, plugin hosts, compilers, devices or audio files are used.
"""
from pathlib import Path
import importlib.util
import unittest

import numpy as np

SPEC = importlib.util.spec_from_file_location('adaptive71_metrics_under_test',
                                            Path(__file__).with_name('metrics71.py'))
metrics = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(metrics)

COLUMNS = (
    'full_range_ready', 'full_range_voiced', 'full_range_hz',
    'selection_ready', 'selection_voiced', 'selection_hz',
    'provisional_available', 'provisional_hz',
    'confirmed_available', 'confirmed_hz', 'selected_available', 'selected_hz',
)
IX = {name: i for i, name in enumerate(COLUMNS)}


def observation():
    trace = np.zeros((40, len(COLUMNS)), dtype='<f8')
    for name in ('full_range_ready', 'selection_ready'):
        trace[:, IX[name]] = 1.
    for name in ('full_range_voiced', 'selection_voiced',
                 'provisional_available', 'confirmed_available', 'selected_available'):
        trace[:30, IX[name]] = 1.
    for name in ('full_range_hz', 'selection_hz', 'provisional_hz', 'confirmed_hz', 'selected_hz'):
        trace[:, IX[name]] = 220.
    truth = np.r_[np.full(30, 220.), np.zeros(10)]
    recipe = dict(id='authored-metric-control', rate=1000, body_frames=30, frames=40,
                  events=[dict(frame=0, kind='cold_onset', after_hz=220.),
                          dict(frame=30, kind='zero_tail', after_hz=0.)])
    return trace, truth, recipe


class MetricAccounting(unittest.TestCase):
    def compare(self, before, after):
        _, truth, recipe = observation()
        return metrics.joint_compare(before, after, COLUMNS, truth, recipe)

    def selected_whole(self, result):
        return result['streams']['selected']['whole_transport']

    def test_equal_observations_pass(self):
        before, truth, recipe = observation()
        result = self.compare(before, before.copy())
        self.assertTrue(result['passed'])
        summary = metrics.summarize(before, COLUMNS, truth, recipe)
        values = summary['streams']['selected']['whole_transport']
        self.assertEqual(values['correct_within35c_frames'], 30)
        self.assertEqual(values['pitch_available_on_inactive_frames'], 0)

    def test_recovered_fundamental_is_counted(self):
        before, _, _ = observation()
        after = before.copy()
        before[:30, IX['selected_hz']] = 880.
        result = self.compare(before, after)
        self.assertTrue(result['passed'])
        self.assertEqual(self.selected_whole(result)['newly_correct_frames'], 30)

    def test_new_error_cannot_cancel_recovered_frames(self):
        before, _, _ = observation()
        after = before.copy()
        before[:20, IX['selected_hz']] = 880.
        after[25, IX['selected_hz']] = 110.
        result = self.compare(before, after)
        self.assertFalse(result['passed'])
        row = self.selected_whole(result)
        self.assertEqual(row['newly_correct_frames'], 20)
        self.assertEqual(row['newly_wrong_any_frames'], 1)
        self.assertEqual(row['correct_to_wrong_frames'], 1)

    def test_unavailable_to_wrong_is_new_error(self):
        before, _, _ = observation()
        after = before.copy()
        before[8, IX['selected_available']] = 0.
        after[8, IX['selected_hz']] = 440.
        result = self.compare(before, after)
        self.assertFalse(result['passed'])
        self.assertEqual(self.selected_whole(result)['unavailable_to_wrong_frames'], 1)

    def test_correct_to_missing_is_lost_coverage(self):
        before, _, _ = observation()
        after = before.copy()
        after[7, IX['selected_available']] = 0.
        result = self.compare(before, after)
        self.assertFalse(result['passed'])
        self.assertEqual(self.selected_whole(result)['lost_correct_frames'], 1)
        self.assertEqual(self.selected_whole(result)['newly_wrong_any_frames'], 0)

    def test_available_nan_is_invalid(self):
        before, _, _ = observation()
        after = before.copy()
        after[9, IX['selected_hz']] = np.nan
        result = self.compare(before, after)
        self.assertFalse(result['passed'])
        self.assertEqual(self.selected_whole(result)['newly_invalid_frames'], 1)
        self.assertEqual(self.selected_whole(result)['newly_wrong_any_frames'], 0)

    def test_tail_false_voicing_is_retained(self):
        before, _, _ = observation()
        after = before.copy()
        after[35, IX['selected_available']] = 1.
        result = self.compare(before, after)
        self.assertFalse(result['passed'])
        self.assertEqual(self.selected_whole(result)['new_availability_on_inactive_frames'], 1)

    def test_finite_recovery_cannot_become_missing(self):
        before, _, _ = observation()
        after = before.copy()
        after[:30, IX['selected_available']] = 0.
        result = self.compare(before, after)
        self.assertFalse(result['response_gate']['passed'])
        failures = result['response_gate']['failures']
        self.assertTrue(any(row['stream'] == 'selected'
                            and row['metric'] == 'first_correct_offset_frames'
                            and row['OFF_offset_frames'] == 0
                            and row['ON_offset_frames'] is None for row in failures))

    def test_delayed_recovery_is_retained(self):
        before, _, _ = observation()
        after = before.copy()
        before[:2, IX['selected_available']] = 0.
        after[:3, IX['selected_available']] = 0.
        result = self.compare(before, after)
        self.assertFalse(result['response_gate']['passed'])
        failures = result['response_gate']['failures']
        self.assertTrue(any(row['stream'] == 'selected'
                            and row['metric'] == 'first_correct_offset_frames'
                            and row['OFF_offset_frames'] == 2
                            and row['ON_offset_frames'] == 3 for row in failures))

    def test_all_transport_frames_are_accounted(self):
        hz = np.array([220., 440., 0., np.nan, 220.])
        available = np.array([True, True, False, True, True])
        truth = np.array([220., 220., 220., 220., 0.])
        result = metrics.classify(hz, available, truth, np.ones(5, dtype=bool))
        self.assertEqual(result['total_frames'], 5)
        self.assertEqual(result['correct_within35c_frames'], 1)
        self.assertEqual(result['wrong_over35c_frames'], 1)
        self.assertEqual(result['pitch_unavailable_on_active_frames'], 1)
        self.assertEqual(result['invalid_available_frequency_on_active_frames'], 1)
        self.assertEqual(result['pitch_available_on_inactive_frames'], 1)

    def test_unready_voiced_detector_is_unavailable(self):
        trace, truth, recipe = observation()
        trace[4, IX['full_range_ready']] = 0.
        trace[5, IX['selection_ready']] = 0.
        summary = metrics.summarize(trace, COLUMNS, truth, recipe)
        for stream in ('raw', 'selection'):
            values = summary['streams'][stream]['whole_transport']
            self.assertEqual(values['correct_within35c_frames'], 29)
            self.assertEqual(values['pitch_unavailable_on_active_frames'], 1)

    def test_final_stable_recovery_cannot_be_later_or_missing(self):
        for stop, expected in ((18, 18), (25, None)):
            with self.subTest(wrong_stop=stop):
                before, _, _ = observation()
                after = before.copy()
                after[15:stop, IX['selected_hz']] = 440.
                result = self.compare(before, after)
                rows = [row for row in result['response_gate']['failures']
                        if row['stream'] == 'selected'
                        and row['metric'] == 'final_10ms_correct_offset_frames']
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]['OFF_offset_frames'], 0)
                self.assertEqual(rows[0]['ON_offset_frames'], expected)


if __name__ == '__main__':
    unittest.main()
