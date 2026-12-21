"""Bounded second read of the four retained P100 native meter outputs; no hosting."""
from pathlib import Path
import json
import sys

import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256, write_json
import agent079_meter_continuation as continuation

frozen, core = continuation.frozen, continuation.core
run, evidence = frozen.RUN, frozen.EVIDENCE


def main():
    original = core.read(core.checked_file(core.record(frozen.PLAN)))
    report_path = run / 'continuation-report.json'
    report = core.read(report_path)
    failed = core.read(core.checked_file(report['original_failed_report']))
    rows, outputs = [], {}
    for row in report['cases']:
        record = row['output']
        values = read_float32_stereo(core.checked_file(record), frozen.RATE)
        core.checked_file(record)
        outputs[row['id']] = values
        if row['id'] == 'left-only':
            trace = failed['accessible_partial_trace']
        else:
            trace = core.read(core.checked_file(row['evidence']))['meter_trace']
        channels = []
        for parameter in (8, 9):
            events = [item for item in trace if item['parameter'] == parameter]
            periodic = events[1:]
            channels.append({'parameter': parameter, 'all_notifications': len(events),
                             'first_notification': events[0], 'subsequent_notifications': len(periodic),
                             'source_1600_frame_grid_wholly_consistent_with_host_intervals': all(
                                 event['consumed_frames_interval'][0] <= index * 1600 <= event['consumed_frames_interval'][1]
                                 for index, event in enumerate(periodic, 1)),
                             'original_157_total_count_screen_pass': len(events) == 157})
        rows.append({'id': row['id'], 'output': record, 'frames': len(values),
                     'finite': bool(np.isfinite(values).all()),
                     'whole_output_peaks': np.max(np.abs(values), axis=0).astype(float).tolist(),
                     'only_meter_indices_notified': set(item['parameter'] for item in trace) == {8, 9},
                     'notifications': channels})
    binding = (np.max(np.abs(outputs['left-only'][:, 1])) == 0 and np.max(np.abs(outputs['right-only'][:, 0])) == 0
               and np.max(np.abs(outputs['left-only'][:, 0])) == .5 and np.max(np.abs(outputs['right-only'][:, 1])) == .5
               and np.max(np.abs(outputs['asymmetric'][:, 0])) == .5 and np.max(np.abs(outputs['asymmetric'][:, 1])) == .125)
    result = {'schema': 'voxshift-p100-native-meter-retained-verification-v1',
              'method': core.record(Path(__file__)), 'retained_report': core.record(report_path),
              'original_failed_report': report['original_failed_report'],
              'source_reset_diagnostic': {'interpretation': 'Existing loaded helper selects program zero before processing. Framework setProgram stores stateLoadPending=true; first internalProcess exchanges this flag and calls reset. Native VoxShift reset publishes an immediate zero meter pair, followed by the process counter every1600 samples at48k. This explains observed158 totals as one reset pair+157 periodic pairs; original157-total screen remains failed.',
                                          'framework': core.record(frozen.ROOT / 'framework/mpc_plugin.h'),
                                          'framework_lines': [556, 587, 588, 822, 830, 831],
                                          'plugin': original['build_records'][3],
                                          'plugin_lines': [10, 13, 50, 89],
                                          'not_a_new_acceptance_gate': True},
              'cases': rows, 'native_channel_binding_pass': bool(binding),
              'asymmetric_audio_sample_identical': bool(np.array_equal(outputs['asymmetric'], outputs['asymmetric-meter-writes'])),
              'native_metadata_state_evidence_cases': ['right-only', 'asymmetric', 'asymmetric-meter-writes'],
              'first_case_lost_snapshots_not_reconstructed': True,
              'plugin_host_loads_in_verification': 0, 'no_retry': True,
              'all_four_full_outputs_retained': all(row['frames'] == frozen.FRAMES and row['finite'] for row in rows),
              'screening_verdict': 'Original exact count screen failed in all4 cases. Other scalar meter screens pass where evidence exists. First-case native metadata/state/final-readback snapshots unavailable.'}
    continuation.finite_json(evidence / 'agent079-retained-verification.json', result)
    print(json.dumps(core.record(evidence / 'agent079-retained-verification.json'), indent=2))


if __name__ == '__main__':
    main()
