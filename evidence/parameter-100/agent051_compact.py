#!/usr/bin/env python3
"""Preserve full observations privately and publish their compact whitelist."""
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from dsp_lab.provenance import sha256, write_json


def main():
    public = ROOT / 'evidence/parameter-100/agent051-robot-steady-observations.json'
    private = Path('/private/tmp/voxshift-p100-agent051/full-steady-observations.json')
    if private.exists():
        raise FileExistsError(private)
    original = json.loads(public.read_text())
    if original['schema'] != 'voxshift-p100-robot-steady-observations-v1':
        raise ValueError('Expected completed steady observations')
    digest = sha256(public)
    compact = copy.deepcopy(original)
    for row in compact['rows']:
        for processor in row['processors'].values():
            del processor['full_raw']
            for view in processor['views'].values():
                del view['all_yin_candidate_hz']
                del view['all_yin_grid_statuses']
    compact['private_full_observations_sha256'] = digest
    compact['compact_policy'] = 'Full levels, every original YIN alternative and grid status remain in the hash-bound private observations, core measurement archives and full family diagnostics. Public whitelist retains all30 processor results in both timing views, unresolved statuses and every supported alternative; no case is excluded.'
    compact['compact_source_sha256'] = sha256(__file__)
    # Preserve the exact original report bytes; no capture file is changed.
    public.rename(private)
    write_json(public, compact)
    check = json.loads(public.read_text())
    if check != compact or sha256(private) != digest:
        raise ValueError('Compact/public or exact private report preservation failed')
    print(json.dumps({'public_sha256': sha256(public), 'public_bytes': public.stat().st_size,
        'private_original_sha256': digest},indent=2))


if __name__ == '__main__':
    main()
