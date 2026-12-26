"""Retain explicit completed Hybrid37 scalar records, then remove dense JSON.

No audio, hosts, builds, deployment, shared cache sweeps or private media reads.
The existing plugin-specific compactor retains every failure and worst support.
"""
from pathlib import Path
import ast
import copy
import hashlib
import importlib.util
import json
import math
import shutil
import sys

from dsp_lab.provenance import sha256, write_json

REPO = Path(__file__).resolve().parents[3]
TEMP = Path('/private/tmp/voxshift-hybrid37')
OUT = REPO / 'evidence/blocked-pitch/hybrid37'


def compactors():
    adapter = REPO / 'research/blocked-pitch/qualification34/capture/alternative_quality30.py'
    spec = importlib.util.spec_from_file_location('hybrid37_compact_policy', adapter)
    q = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(q)
    source = REPO / 'research/blocked-pitch/qualification34/retain_completed34.py'
    tree = ast.parse(source.read_text())
    dense = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                 and any(isinstance(target, ast.Name) and target.id == 'DENSE_SPECTRAL' for target in node.targets))
    return q.functions(source, ('array_description', 'compact_spectral', 'compact_numeric', 'compact_quality'),
                            dict(copy=copy, math=math, json=json, hashlib=hashlib, DENSE_SPECTRAL=dense))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert not (OUT / 'retention.json').exists(), 'Retained first-candidate evidence is immutable'
    functions = compactors()
    rows = []
    removed = 0
    for attempt in ('local-check01', 'local-check02'):
        directory = TEMP / attempt
        if not directory.exists():
            continue
        for path in sorted(directory.glob('*.json')):
            value = json.loads(path.read_text())
            target = OUT / attempt / path.name
            raw_sha, raw_size = sha256(path), path.stat().st_size
            if path.name.endswith('-quality.json'):
                value = functions['compact_quality'](value)
                write_json(target, value)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
                assert sha256(target) == raw_sha
            rows.append(dict(original=str(path), original_sha256=raw_sha, original_bytes=raw_size,
                             retained=str(target.relative_to(REPO)), retained_sha256=sha256(target), retained_bytes=target.stat().st_size,
                             policy='all failures and scalar/worst support witnesses retained; dense metric matrices replaced by hashes/counts' if path.name.endswith('-quality.json') else 'byte exact'))
            # Remove only these completed, specifically owned scalar scratch
            # files after their retained bytes and raw identities are durable.
            path.unlink()
            removed += raw_size
        directory.rmdir()
    for name in ('tracker-native-results.json', 'lifecycle-qualification.json', 'local-check02-independent-summary.json'):
        path = TEMP / name
        if path.is_file():
            target = OUT / name
            shutil.copyfile(path, target)
            assert sha256(target) == sha256(path)
    write_json(OUT / 'retention.json', dict(schema='voxshift-hybrid37-retention-v1',
        compactor_sha256=sha256(REPO / 'research/blocked-pitch/qualification34/retain_completed34.py'), entries=rows, removed_dense_and_duplicate_bytes=removed,
        untouched='Private vocal paths/audio, environments/toolchains/Git stores and all other owners or prior campaigns',
        performance='unmeasured; first async candidate failed required quality gate'))
    result = json.loads((OUT / 'local-check02/result.json').read_text())
    statuses = result.get('original20_statuses', [])
    write_json(OUT / 'first-candidate-verdict.json', dict(schema='voxshift-hybrid37-first-candidate-verdict-v1',
        raw_result_sha256=sha256(OUT / 'local-check02/result.json'),
        original_result_status_was_descriptive_not_admission=True,
        all20_numeric_spectral_pass=bool(len(statuses) == 20 and all(row['status'] == 'passed' for row in statuses)),
        status='required_quality_failure_not_promotable', passed_quality_cases=sum(row['status'] == 'passed' for row in statuses),
        failed_cases=[row['case'] for row in statuses if row['status'] == 'required_quality_failure'],
        unrun_cases=[row['case'] for row in statuses if row['status'] == 'not_run'],
        smoke_complete_pcm_exact=all(row['default_complete_pcm_exact'] for row in result['cases']),
        smoke_async_exact_own_replay=all(row['captures'][-1]['metadata']['replay_passed'] for row in result['cases']),
        device_timing='not run; no new zero-miss claim', default_or_deployment_changed=False))
    print(OUT)


def retain_source_time():
    directory, target = TEMP / 'source-time01', OUT / 'source-time01'
    target.mkdir(parents=True, exist_ok=False)
    functions = compactors()
    rows = []
    for path in sorted(directory.glob('*.json')):
        raw_hash, size = sha256(path), path.stat().st_size
        destination = target / path.name
        if path.name == 'async-quality.json':
            write_json(destination, functions['compact_quality'](json.loads(path.read_text())))
        else:
            shutil.copyfile(path, destination)
            assert sha256(destination) == raw_hash
        rows.append(dict(name=path.name, raw_sha256=raw_hash, raw_bytes=size,
                         retained_sha256=sha256(destination), retained_bytes=destination.stat().st_size))
        path.unlink()
    directory.rmdir()
    for name in ('tracker-oracle-native-results.json', 'lifecycle-qualification-phase-b.json', 'public-entry-tests.json'):
        source = TEMP / name
        if source.is_file():
            shutil.copyfile(source, OUT / name)
            assert sha256(source) == sha256(OUT / name)
    write_json(target / 'retention.json', dict(schema='voxshift-hybrid37-source-time-retention-v1', entries=rows,
        cleanup='Completed synthetic PCM, binaries, source exports and dense metrics removed; scalar failure/worst support evidence retained',
        trace_limit='Exact complete PCM/stem/observer replay was checked in memory; first captures did not export an independently retained accepted-payload transcript',
        result='Same-sample oracle exact; actual asynchronous case still fails unchanged quality gate; no device timing/default promotion'))
    print(target)


if __name__ == '__main__':
    if sys.argv[1:] == ['--source-time']:
        retain_source_time()
    elif sys.argv[1:]:
        raise SystemExit('usage: retain37.py [--source-time]')
    else:
        main()
