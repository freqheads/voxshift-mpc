#!/usr/bin/env python3
"""Check the exact predeclared neutral impulse samples, with no rendering."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'comparison'))
import formant500_capture as capture
import numpy as np
from dsp_lab.provenance import sha256, write_json


def main():
    local = Path('/private/tmp/voxshift-f500-agent097-calibration-input-identities.json')
    if local.exists() or local.is_symlink():
        raise FileExistsError('Calibration identity report must be new')
    complete = capture.study.read_json(capture.common.checked_file({
        'path': '/private/tmp/voxshift-f500-agent097-complete-fresh-audit.json',
        'sha256': '825b3d42a0e9561bbc3dd95e0c0b93485728c008266e30c3a17f08fa7f818e70'}))
    expected = np.zeros((96000, 2), np.float32)
    expected[12000] = .25
    records = {}
    for name, run in complete['runs'].items():
        path = Path(run['summary']['path']).parent / 'inputs/impulse.wav'
        identity = capture.record(path)
        actual = capture.study.read_float32_stereo(path, 48000)
        if not np.array_equal(actual, expected):
            raise ValueError('Neutral calibration input differs from declared samples')
        records[name] = identity
    for record in records.values():
        capture.common.checked_file(record)
    write_json(local, {'completed': True, 'identities': records,
                      'frames': 96000, 'impulse_frame': 12000, 'amplitude_both_channels': .25,
                      'no_other_nonzero_samples': True, 'rerenders': 0, 'host_loads': 0})
    aggregate = {'completed': True, 'processors': len(records), 'frames': 96000,
                 'impulse_frame': 12000, 'amplitude_both_channels': .25,
                 'every_sample_exactly_matches_declared_impulse': True,
                 'complete_local_calibration_input_file_sha256': sha256(local),
                 'rerenders': 0, 'host_loads': 0}
    write_json(ROOT / 'evidence/formant-500/reproduction/agent097/calibration-input-aggregate.json', aggregate)
    print(aggregate)


if __name__ == '__main__':
    main()
