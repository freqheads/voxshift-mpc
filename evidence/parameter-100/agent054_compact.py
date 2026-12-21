#!/usr/bin/env python3
"""Preserve Agent054 full diagnostics and publish an exact scalar whitelist."""
import copy
import json
from pathlib import Path

from dsp_lab.provenance import sha256

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / 'evidence/parameter-100/agent054-robot-envelope.json'
PRIVATE = Path('/private/tmp/voxshift-p100-runs/agent054-full-observations.json')
MARKDOWN = ROOT / 'evidence/parameter-100/agent054-report.md'
SHAPE = ('shift_st', 'postfit_shift_minus_expected_zero_st', 'harmonic_count', 'fit_rms_db',
         'near_minimum_width_st', 'near_minimum_intervals_st', 'next_local_minimum',
         'profiled_common_level_offset_db', 'raw_harmonic_level_range_dbfs',
         'raw_harmonic_cells_below_shape_floor', 'selected_cells_at_projection_floor',
         'selected_cells_below_family_absolute_floor', 'selected_cells_more_than_40db_below_peak',
         'best_at_search_boundary')
LEVEL = ('rms_per_channel', 'dc_per_channel', 'peak_per_channel', 'at_or_above_unit_full_scale_samples')


def main():
    if PRIVATE.exists():
        raise FileExistsError(PRIVATE)
    original = json.loads(PUBLIC.read_text())
    if original['schema'] != 'voxshift-p100-agent054-robot-envelope-v1':
        raise ValueError('Expected full Agent054 audit')
    digest = sha256(PUBLIC)
    compact = copy.deepcopy(original)
    del compact['rows']
    compact['full_capture_columns'] = ['source_hz', 'pitch_st', 'processor', 'full_raw_levels']
    compact['full_captures'] = []
    compact['view_columns'] = ['source_hz', 'pitch_st', 'processor', 'view', 'family_status',
                               'observed_fundamental_hz', 'supported_alternatives_hz',
                               'steady_frames', 'body_frames', 'steady_levels', 'body_levels', 'shape']
    compact['level_columns'] = list(LEVEL)
    compact['shape_columns'] = list(SHAPE)
    compact['views'] = []
    for row in original['rows']:
        for processor, data in row['processors'].items():
            compact['full_captures'].append([row['source_hz'], row['pitch_st'], processor, data['full']])
            for view, cell in data['views'].items():
                compact['views'].append([row['source_hz'], row['pitch_st'], processor, view,
                                        cell['family_status'], cell['observed_fundamental_hz'],
                                        cell['supported_alternatives_hz'], cell['steady_frames'], cell['body_frames'],
                                        [cell['steady_levels'][k] for k in LEVEL],
                                        [cell['body_levels'][k] for k in LEVEL],
                                        [cell['shape'][k] for k in SHAPE] if cell['shape'] is not None else None])
    compact['provenance']['local_full_observations'] = {'path': str(PRIVATE), 'sha256': digest}
    compact['provenance']['compact_script_sha256'] = sha256(__file__)
    compact['compact_policy'] = 'Columnar scalar whitelist; all30full captures,60views,48fits and12unresolved views retained. Exact original observations and all raw levels/full curves stay local and hash-bound. No measurement, family, fit, floor or source/Pitch case is removed or recomputed.'
    # This preserves exact draft bytes, following the existing Agent051 policy.
    PUBLIC.rename(PRIVATE)
    PUBLIC.write_text(json.dumps(compact, separators=(',', ':'), allow_nan=False) + '\n')
    if sha256(PRIVATE) != digest or json.loads(PUBLIC.read_text()) != compact:
        raise ValueError('Exact original preservation or compact write failed')
    text = MARKDOWN.read_text()
    for old, new in (('actual15steady-pair', 'actual 15 steady-pair'), ('for10/15native', 'for 10/15 native'),
                     ('and14/15reference', 'and 14/15 reference'), ('Formant0', 'Formant 0'), ('shift0', 'shift 0'),
                     ('reach0.15st', 'reach 0.15 st'), ('are65Hz', 'are 65 Hz'), ('and110/220Hz at+12', 'and 110/220 Hz at +12'),
                     ('is65Hz/+12', 'is 65 Hz/+12'), ('All5synthetic', 'All 5 synthetic'),
                     ('and30output', 'and 30 output'), (';60compact', '; 60 compact'),
                     ('JSON:`', 'JSON: `'), ('SHA256:`', 'SHA256: `'), ('digest:`', 'digest: `'),
                     ('curves:`', 'curves: `')):
        text = text.replace(old, new)
    text += f'\nThe public JSON uses named column lists for compact scalar rows. Exact full observations SHA256: `{digest}`; retained locally at `{PRIVATE}`. The public whitelist preserves all 30 captures and 60 timing views, including all unresolved states.\n'
    MARKDOWN.write_text(text)
    numbered = [PUBLIC, MARKDOWN, Path(__file__), ROOT / 'evidence/parameter-100/agent054_robot_envelope.py']
    print(json.dumps({'public_sha256': sha256(PUBLIC), 'public_bytes': PUBLIC.stat().st_size,
                      'numbered_artifact_total_bytes': sum(p.stat().st_size for p in numbered),
                      'full_observations_sha256': digest, 'views': len(compact['views']),
                      'fits': sum(v[-1] is not None for v in compact['views'])}))


if __name__ == '__main__':
    main()
