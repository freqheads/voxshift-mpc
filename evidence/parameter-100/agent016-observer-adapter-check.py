#!/usr/bin/env python3
"""Source-only observer contract checks. No native library is loaded."""
import copy
import ctypes as C
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from candidate_host import Effect
from parameter100_observer import C006Observation, make_observer_callback, validate_layout
from dsp_lab.provenance import sha256, write_json


def record(path):
    return {'path': str(path), 'sha256': sha256(path)}


class Query:
    """Own ABI double: performs only size-bounded copies from Python storage."""
    def __init__(self, observation, reported_size=None):
        self.observation = observation
        self.reported_size = C.sizeof(observation) if reported_size is None else reported_size
        self.calls = []

    def __call__(self, effect, destination, capacity):
        self.calls.append(int(capacity))
        if destination and capacity:
            C.memmove(destination, C.byref(self.observation), min(capacity, C.sizeof(self.observation)))
        return self.reported_size


class Library:
    def __init__(self, name, query):
        self._name = name
        self.voxshift_p100_observer = query


def main():
    build_path = ROOT / 'evidence/parameter-100/agent006-build.json'
    layout_path = ROOT / 'evidence/parameter-100/agent016-abi-layout.json'
    build, layout = json.loads(build_path.read_text()), json.loads(layout_path.read_text())
    callback = make_observer_callback(record(build_path), record(layout_path))
    effect = Effect()
    effect.magic, effect.uniqueID, effect.object = 0x56737450, 0x467A6852, 1
    pointer = C.pointer(effect)
    snapshot = C006Observation()
    snapshot.version, snapshot.bytes = 1, C.sizeof(snapshot)
    snapshot.samples, snapshot.sourceTicks = 128, 128
    snapshot.latestP, snapshot.latestF = 2., .5
    query = Query(snapshot)
    observed = callback(Library(build['binary']['path'], query), pointer)
    assert query.calls == [0, 8, C.sizeof(snapshot)]
    assert observed['counters']['samples'] == 128
    assert observed['counters']['latestP'] == 2.
    snapshot.samples = 999
    assert observed['counters']['samples'] == 128, 'Mutable ctypes storage escaped'
    rows = [{'id': 'detached_finite_valid_snapshot', 'status': 'pass'}]

    def rejects(name, action):
        try:
            action()
        except ValueError:
            rows.append({'id': name, 'status': 'pass'})
        else:
            raise AssertionError('Expected rejection: ' + name)

    snapshot.version = 2
    rejects('unknown_native_version', lambda: callback(Library(build['binary']['path'], Query(snapshot)), pointer))
    snapshot.version = 1
    snapshot.bytes = 8
    rejects('wrong_native_header_size', lambda: callback(Library(build['binary']['path'], Query(snapshot)), pointer))
    snapshot.bytes = C.sizeof(snapshot)
    rejects('wrong_native_reported_size', lambda: callback(Library(build['binary']['path'], Query(snapshot, 8)), pointer))
    snapshot.latestP = float('nan')
    rejects('nonfinite_native_counter', lambda: callback(Library(build['binary']['path'], Query(snapshot)), pointer))
    snapshot.latestP = 1.
    rejects('different_library_path', lambda: callback(Library('/private/tmp/other.dylib', Query(snapshot)), pointer))
    effect.object = None
    rejects('closed_or_missing_own_instance', lambda: callback(Library(build['binary']['path'], Query(snapshot)), pointer))
    changed = copy.deepcopy(layout)
    changed['version'] = 2
    rejects('c007_v2_layout', lambda: validate_layout(changed))
    changed = copy.deepcopy(layout)
    changed['fields']['latestF']['offset'] += 8
    rejects('native_field_offset_drift', lambda: validate_layout(changed))
    result = {'schema': 'voxshift-agent016-source-only-observer-check-v1',
              'status': 'pass', 'checks': rows, 'check_count': len(rows),
              'build': record(build_path), 'layout': record(layout_path),
              'adapter': record(ROOT / 'comparison/parameter100_observer.py'),
              'checker': record(Path(__file__).resolve()),
              'qualification': 'Python ABI doubles and compiled C++ layout only; no native query or signal qualification',
              'plugin_loads': 0, 'audio_renders': 0}
    output = ROOT / 'evidence/parameter-100/agent016-source-only-checks.json'
    write_json(output, result)
    print(json.dumps({'status': result['status'], 'check_count': len(rows), 'report': record(output),
                      'plugin_loads': 0, 'audio_renders': 0}))


if __name__ == '__main__':
    main()
