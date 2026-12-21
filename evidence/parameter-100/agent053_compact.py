#!/usr/bin/env python3
"""Scalar whitelist only; full frame/alternative evidence remains local."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('input', 'detail', 'output', 'verification'):
        p.add_argument('--' + key, type=Path, required=True)
    a = p.parse_args()
    if a.output.exists() or a.verification.exists():
        raise FileExistsError('Fresh public output names required')
    obj = json.loads(a.input.read_text())
    if sha(a.detail) != obj['private_full_curve_compressed_sha256']:
        raise ValueError('Full alternative evidence digest differs')
    counts, frames, candidates, seen = {}, Counter(), Counter(), set()
    with gzip.open(a.detail, 'rt') as stream:
        for line in stream:
            r = json.loads(line)
            if r['type'] != 'frame':
                continue
            key = (r['profile'], r['series'])
            ident = (*key, r['frame_index'])
            if ident in seen:
                raise ValueError('Duplicate frame')
            seen.add(ident)
            counts.setdefault(key, Counter())[r['family']['status']] += 1
            frames[key] += 1
            candidates[key] += len(r['family']['yin_observation']['candidates'])
            if r['family']['intended_grid_witness'] is not None:
                raise ValueError('Unexpected target-guided witness')
    for row in obj['profiles']:
        for name, summary in [('source', row['source'])] + [
                (v + '_' + proc, row['processors'][proc]['views'][v])
                for v in ('raw', 'fixed_neutral_time') for proc in ('native', 'reference')]:
            key = (row['profile'], name)
            if (frames[key] != 96 or counts[key] != summary['family_statuses']
                    or candidates[key] != summary['all_yin_alternatives_total']):
                raise ValueError('Complete full-curve/public scalar counts differ')
    def whitelist(x):
        if isinstance(x, list):
            return [whitelist(v) for v in x]
        if not isinstance(x, dict):
            return x
        dropped = {'first_yin_observation_hz_not_family_verdict', 'rms_left_per_frame',
                   'supported_primitive_alternative_hz_not_assigned_f0'} if 'resolved_minus_MIDI60_cents' in x else set()
        return {k: whitelist(v) for k, v in x.items() if k not in dropped}
    compact = whitelist(obj)
    compact['full_scalar_draft_sha256'] = sha(a.input)
    compact['whitelist_source_sha256'] = sha(Path(__file__))
    a.output.write_text(json.dumps(compact, sort_keys=True, separators=(',', ':')) + '\n')
    verification = {'status': 'all1920full_frame_records_and_public_counts_verified',
        'source_frames': sum(v for (profile, name), v in frames.items() if name == 'source'),
        'output_frames_both_views': sum(v for (profile, name), v in frames.items() if name != 'source'),
        'series': len(frames), 'all_series_frames': 96,
        'full_scalar_draft_sha256': sha(a.input), 'public_scalar_sha256': sha(a.output),
        'private_full_curve_compressed_sha256': sha(a.detail),
        'retained': 'All statuses, missing/unvoiced/ambiguous counts, YIN reasons and candidate grid counts; raw RMS/DC/peaks, source f0 range, source coverage, and both views.',
        'omitted_only_from_public_output_summaries': 'Duplicated first-YIN frequency, per-frame RMS and unresolved primitive-alternative frequency distributions; all remain in the bound full scalar draft and full frame curves.',
        'new_family_estimations': 0, 'new_renders': 0}
    a.verification.write_text(json.dumps(verification, indent=2) + '\n')
    print(json.dumps({'public_scalar_bytes': a.output.stat().st_size,
        'verification': verification}, indent=2))


if __name__ == '__main__':
    main()
