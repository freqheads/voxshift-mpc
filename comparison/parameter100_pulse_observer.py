"""C010 private ABI v3 adapter for the existing suspended-live-instance host."""
from __future__ import annotations

import ctypes as C
import json
from pathlib import Path

try:
    from . import parameter100_observer as original
except ImportError:
    import parameter100_observer as original


_PAIR = C.c_uint64*2
_DOUBLE_PAIR = C.c_double*2


class C010Observation(C.Structure):
    _fields_ = original.C006Observation._fields_ + [
        ('finalizedGrains', _PAIR), ('pendingGrainVisits', _PAIR),
        ('lateFinalizations', _PAIR), ('supportBoundFailures', _PAIR),
        ('pendingGrains', C.c_uint32*2),
        ('minimumFinalSupport', _DOUBLE_PAIR), ('maximumFinalSupport', _DOUBLE_PAIR),
        ('maximumSynthesisGap', _DOUBLE_PAIR), ('minimumFinalizationLead', _DOUBLE_PAIR),
        ('pulseZeroSamples', _PAIR), ('safetyZeroSamples', _PAIR), ('readRequests', _PAIR),
        ('expiredGrainsRemoved', _PAIR), ('obsoleteGenerationGrainsRemoved', _PAIR),
        ('unsupportedFrequencySamples', _PAIR), ('missingEpochBirths', _PAIR),
        ('minimumPulseGain', _DOUBLE_PAIR), ('maximumPulseGain', _DOUBLE_PAIR),
        ('maximumAbsPulseOutput', _DOUBLE_PAIR),
    ]


def validate_layout(layout):
    expected = {
        'pointer_bytes': C.sizeof(C.c_void_p),
        'observation_bytes': C.sizeof(C010Observation),
        'observation_alignment': C.alignment(C010Observation),
        'effect_bytes': C.sizeof(original.Effect),
        'effect_object_offset': original.Effect.object.offset,
        'fields': {name: {'offset': getattr(C010Observation, name).offset, 'bytes': C.sizeof(kind)}
                   for name, kind in C010Observation._fields_},
    }
    for name, value in expected.items():
        if layout.get(name) != value:
            raise ValueError('C010 native/Python ABI differs: '+name)
    if layout.get('version') != 3 or layout.get('effect_object_semantics') != 'mpc::Plugin*':
        raise ValueError('Unsupported C010 observation ABI')
    return expected


def make_observer_callback(build_record, layout_record):
    """Bind exact C010 build/layout; query stopped+suspended live instance only.

    Returns detached finite JSON. All file hashes and complete native field
    offsets/sizes are verified before returning a callback. The existing host
    owns lifecycle and passes the live library/effect; no object-pointer cast,
    host implementation or generic transport is implemented here.
    """
    build_path, layout_path = original._checked(build_record), original._checked(layout_record)
    build, layout = json.loads(build_path.read_text()), json.loads(layout_path.read_text())
    if build['definition']['candidate_id'] != 'C010' or build.get('observer_export') is not True:
        raise ValueError('Exact C010 observer build required')
    for item in [build['binary'], build['manifest'], build['model_provenance'],
                 *build['source_files'], *build['framework_files'], *layout['source_records']]:
        original._checked(item)
    header = next(item for item in build['source_files'] if Path(item['path']).name == 'Parameter100Engine.h')
    if layout['observation_header'] != header:
        raise ValueError('C010 layout header differs')
    validate_layout(layout)
    size = C.sizeof(C010Observation)

    def observe(library, effect):
        if (not effect or not effect.contents.object or effect.contents.magic != 0x56737450
                or effect.contents.uniqueID != 0x467A6852):
            raise ValueError('Expected suspended live own-plugin AEffect')
        if Path(library._name).resolve() != Path(build['binary']['path']).resolve():
            raise ValueError('Loaded C010 path differs')
        original._checked(build['binary'])
        query = library.voxshift_p100_observer
        query.argtypes, query.restype = [original.EP, C.c_void_p, C.c_size_t], C.c_size_t
        if int(query(effect, None, 0)) != size:
            raise ValueError('C010 native size differs')
        prefix = (C.c_uint32*2)()
        if int(query(effect, C.cast(prefix, C.c_void_p), C.sizeof(prefix))) != size or list(prefix) != [3, size]:
            raise ValueError('C010 version/size prefix differs')
        snapshot = C010Observation()
        if int(query(effect, C.byref(snapshot), size)) != size or snapshot.version != 3 or snapshot.bytes != size:
            raise ValueError('C010 snapshot differs')
        return {'schema': 'voxshift-c010-private-observation-v3',
                'build': dict(build_record), 'layout': dict(layout_record),
                'query_lifecycle': 'existing candidate_host: stopped and suspended; live before close',
                'counter_scope': 'cumulative since reset; input eligibility and delayed output clocks differ',
                'counters': original._detached(snapshot)}

    return observe
