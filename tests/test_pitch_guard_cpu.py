"""Guard timing comparability is separate from intentional signal differences."""
import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'comparison'))
from pitch_guard_cpu import comparable_states


def state():
    return {'schema':'voxshift-cpu20-sample-v1','case':'robot','sample_rate':48000,
        'block_size':128,'iterations':1500,'warmup_iterations':256,
        'audio_parameters_normalized':[2/3,.5,.5,0,1,.25,1,0],
        'latency_samples':2048,'latency_policy_api':1,'latency_policy':'fixed',
        'latency_policy_readback':0,'applied_latency_samples':2048,
        'last_block_energy':.125,'last_block_peak':.25,'host_notifications':20,
        'timed':True,'wall_seconds':.1,'cpu_seconds':.09}


class GuardCPUPolicy(unittest.TestCase):
    def test_terminal_signal_difference_is_visible_without_becoming_quality_claim(self):
        reference,candidate=state(),state();candidate['last_block_peak']=.3
        original=copy.deepcopy((reference,candidate))
        result=comparable_states(reference,candidate)
        self.assertTrue(result['comparable'])
        self.assertFalse(result['state_diagnostics']['terminal_audio_equal'])
        self.assertFalse(result['quality_claim'])
        self.assertFalse(result['signal_equality_required'])
        self.assertEqual((reference,candidate),original)

    def test_actual_controls_workload_or_fixed_policy_change_rejects_pair(self):
        for field,value in (('sample_rate',96000),('applied_latency_samples',0),
                            ('latency_policy_readback',1),('audio_parameters_normalized',[.5]*8)):
            changed=state();changed[field]=value
            with self.subTest(field=field):
                self.assertFalse(comparable_states(state(),changed)['comparable'])

    def test_callback_counters_and_elapsed_totals_are_retained_not_equalized(self):
        changed=state();changed.update(host_notifications=200,wall_seconds=.11,cpu_seconds=.095)
        self.assertTrue(comparable_states(state(),changed)['comparable'])
        self.assertEqual(changed['host_notifications'],200)

    def test_missing_actual_control_evidence_rejects_old_probe(self):
        changed=state();del changed['audio_parameters_normalized']
        with self.assertRaises(ValueError):comparable_states(state(),changed)

if __name__=='__main__':unittest.main()
