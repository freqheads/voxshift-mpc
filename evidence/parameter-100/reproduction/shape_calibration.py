#!/usr/bin/env python3
"""P100 ideal-envelope/level-offset calibration, with no audio or hosting."""
import sys
sys.dont_write_bytecode = True
import argparse
import json
from pathlib import Path

import numpy as np
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'comparison'))
import parameter100_features as features


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--policy', type=Path, required=True)
    parser.add_argument('--local-complete', type=Path, required=True)
    parser.add_argument('--public-report', type=Path, required=True)
    args = parser.parse_args()
    for path in (args.local_complete, args.public_report):
        if path.exists() or path.is_symlink():
            raise FileExistsError('Calibration outputs must be new')
    policy = json.loads(args.policy.read_text())
    source_hash = sha256(features.__file__)
    rows, compact = [], []
    steps = (-12, -9, -6, -3, 0, 3, 6, 9, 12)
    for source_f0 in (125, 250, 500):
        source_harmonics = np.arange(1, int(.45 * 48000 // source_f0) + 1)
        input_gain = 10 ** (-18 / 20) / np.sqrt(.5 * np.sum(features.envelope(source_harmonics * source_f0) ** 2))
        for pitch in steps:
            output_f0 = source_f0 * 2 ** (pitch / 12)
            frequencies = np.arange(1, int(8000 // output_f0) + 1) * output_f0
            for formant in steps:
                for gain_db in (-12, 0, 12):
                    levels = 20 * np.log10(input_gain * features.envelope(frequencies / 2 ** (formant / 12))) + gain_db
                    result = features.shape_fit(frequencies, levels, policy)
                    expected_offset = float(20 * np.log10(input_gain) + gain_db)
                    item = {'source_f0_hz': source_f0, 'theoretical_sparse_stress': source_f0 == 500,
                            'pitch_st': pitch, 'formant_st': formant, 'common_level_db': gain_db,
                            'expected_output_f0_hz': output_f0,
                            'expected_profiled_level_offset_db': expected_offset,
                            'shift_error_st': None if result['shift_st'] is None else result['shift_st'] - formant,
                            'offset_error_db': None if result['profiled_level_offset_db'] is None else result['profiled_level_offset_db'] - expected_offset,
                            'input_level_floor_active': bool(np.any(levels < policy['analysis']['bands']['shape_floor_dbfs'])),
                            'descriptor': result}
                    rows.append(item)
                    compact.append({**{key: value for key, value in item.items() if key != 'descriptor'},
                                    'harmonic_count': result['harmonic_count'],
                                    'shift_st': result['shift_st'], 'fit_rms_db': result['fit_rms_db'],
                                    'near_minimum_width_st': result['near_minimum_width_st']})
    if sha256(features.__file__) != source_hash:
        raise ValueError('Descriptor source changed during calibration')
    full = {'status': 'complete_analytic_descriptor_calibration', 'policy_sha256': sha256(args.policy),
            'descriptor_source_sha256': source_hash, 'script_sha256': sha256(__file__),
            'evaluations': len(rows), 'rows': rows, 'audio_reads': 0, 'audio_renders': 0, 'host_loads': 0}
    write_json(args.local_complete, full)
    public = {key: value for key, value in full.items() if key != 'rows'}
    public.update(rows=compact, unique_harmonic_shift_grids=243,
                  max_abs_shift_error_st=max(abs(row['shift_error_st']) for row in compact if row['shift_error_st'] is not None),
                  max_abs_profiled_offset_error_db=max(abs(row['offset_error_db']) for row in compact if row['offset_error_db'] is not None),
                  max_fit_rms_db=max(row['fit_rms_db'] for row in compact if row['fit_rms_db'] is not None),
                  near_minimum_width_st_range=[min(row['near_minimum_width_st'] for row in compact if row['near_minimum_width_st'] is not None), max(row['near_minimum_width_st'] for row in compact if row['near_minimum_width_st'] is not None)],
                  input_floor_active_cases=sum(row['input_level_floor_active'] for row in compact),
                  complete_local_result_sha256=sha256(args.local_complete),
                  interpretation='Exact-model descriptor and common-offset calibration only. Near-minimum widths are descriptive, with no new pass/confidence threshold; no native functional or sonic-equivalence conclusion.')
    write_json(args.public_report, public)
    print(json.dumps({key: public[key] for key in ('evaluations', 'max_abs_shift_error_st', 'max_abs_profiled_offset_error_db', 'near_minimum_width_st_range', 'input_floor_active_cases')}))


if __name__ == '__main__':
    main()
