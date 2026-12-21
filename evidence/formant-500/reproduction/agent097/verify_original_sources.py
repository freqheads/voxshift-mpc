#!/usr/bin/env python3
"""Read-only supplementary identity check, with no audio transformation."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'comparison'))
import formant500_capture as capture
from dsp_lab.provenance import sha256, write_json


def main():
    local = Path('/private/tmp/voxshift-f500-agent097-original-source-identities.json')
    if local.exists() or local.is_symlink():
        raise FileExistsError('Source verification destination must be new')
    public = ROOT / 'evidence/formant-500'
    authorization = capture.study.read_json(capture.common.checked_file({
        'path': str(public / 'root-fresh-execution-authorization.json'),
        'sha256': '37bfa33f99ae55aefabcd3696b1515ab0435f66b1616d313358847178bd783b3'}))
    frozen = capture.study.read_json(capture.common.checked_file(authorization['execution_seal']))
    capture.common.checked_file(authorization['independent_public_attestation'])
    before = capture.attest(frozen)
    reserved, inputs, identities, probes, labels = capture.reserved_inputs(frozen)
    records = [{'path': e['source_path'], 'sha256': e['source_sha256']} for e in reserved['inputs'][:6]]
    for record in records:
        capture.common.checked_file(record)
    for record in records:
        capture.common.checked_file(record)
    if capture.attest(frozen) != before:
        raise ValueError('Frozen public artifacts changed')
    result = {'completed': True, 'original_source_files_rehashed_twice': len(records),
              'records': records, 'prepared_inputs': identities,
              'private_manifest_sha256': capture.PRIVATE_SHA256,
              'rerenders': 0, 'host_loads': 0,
              'scope': 'Exact original-file bytes only; no source transformation or re-preparation.'}
    write_json(local, result)
    aggregate = {'completed': True, 'original_source_files_rehashed_twice': len(records),
                 'complete_local_source_identity_file_sha256': sha256(local),
                 'rerenders': 0, 'host_loads': 0,
                 'scope': result['scope']}
    write_json(public / 'reproduction/agent097/source-identity-aggregate.json', aggregate)
    print(aggregate)


if __name__ == '__main__':
    main()
