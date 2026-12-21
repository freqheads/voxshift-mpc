"""Private C006 observation adapter for a suspended, live own-plugin instance.

This module implements VoxShift's private ABI, not a host or renderer. Pass
``make_observer_callback(...)`` to ``candidate_host.render``; that host stops
processing and suspends the instance before invoking the callback, then closes
it afterwards. No native pointer or mutable ctypes object escapes the callback.

ABI v1 is deliberately tied to an independently compiled C++ layout report and
the exact source/build records. It is not compatible with C007's v2 structure.
The export-off sibling retains all audio-path counter calculations: equal audio
would establish export/query noninterference only, not absence of instrumentation.
"""
from __future__ import annotations

import ctypes as C
import json
from pathlib import Path

from dsp_lab.provenance import sha256

try:
    from .candidate_host import EP, Effect
except ImportError:
    from candidate_host import EP, Effect


_U64_PAIR = C.c_uint64 * 2
_U32_PAIR = C.c_uint32 * 2
_DOUBLE_PAIR = C.c_double * 2


class C006Observation(C.Structure):
    """Exact native-aligned ``vox::P100Observation`` v1, in samples/Hz/ratios.

    Cumulative counters refer to the interval since engine reset. Input-clock
    eligibility counts and delayed-output qualification counts have different
    origins. ``grainContributions`` counts interpolated contributions, including
    those in attempted sums that can subsequently fall back. Grain use therefore
    also requires nonzero ``qualifiedSamples``. Read counts describe stencils;
    generation mismatches count skipped grains rather than stale output samples.
    """

    _fields_ = [
        ('version', C.c_uint32), ('bytes', C.c_uint32),
        ('samples', C.c_uint64), ('sourceTicks', C.c_uint64),
        ('counterOverflowResets', C.c_uint64),
        ('analysisCrossings', _U64_PAIR), ('synthesisCrossings', _U64_PAIR),
        ('seeds', _U64_PAIR), ('grainContributions', _U64_PAIR),
        ('qualifiedSamples', _U64_PAIR), ('fallbackSamples', _U64_PAIR),
        ('acquisitionSamples', _U64_PAIR), ('unvoicedSamples', _U64_PAIR),
        ('unsupportedSamples', _U64_PAIR), ('lowWeightSamples', _U64_PAIR),
        ('divisionGuards', _U64_PAIR), ('staleReads', _U64_PAIR),
        ('futureReads', _U64_PAIR), ('negativePrehistoryReads', _U64_PAIR),
        ('capacityFailures', _U64_PAIR), ('anchorAgeFailures', _U64_PAIR),
        ('invalidRateSamples', C.c_uint64), ('generationMismatches', _U64_PAIR),
        ('sourceTimeDiscontinuities', C.c_uint64),
        ('activeGrains', _U32_PAIR), ('maximumGrains', _U32_PAIR),
        ('historySamples', C.c_uint32),
        ('inputClock', C.c_int64), ('sourceClock', C.c_int64),
        ('minimumRead', C.c_int64), ('maximumRead', C.c_int64),
        ('rate', C.c_double), ('delay', C.c_double), ('halfSupport', C.c_double),
        ('maximumAnchorAge', C.c_double),
        ('minimumQualifiedWeight', _DOUBLE_PAIR), ('maximumWeight', _DOUBLE_PAIR),
        ('latestP', C.c_double), ('latestF', C.c_double),
        ('latestAnalysisHz', _DOUBLE_PAIR), ('latestAnchorAge', _DOUBLE_PAIR),
        ('maximumKernelAbsOffset', C.c_double), ('maximumReadExcursion', C.c_double),
    ]


def _checked(record):
    path = Path(record['path']).resolve(strict=True)
    if sha256(path) != record['sha256']:
        raise ValueError('Observation provenance changed: ' + str(path))
    return path


def validate_layout(layout):
    """Reject a C++ layout that differs from this process before querying native.

    ``layout`` is JSON from the dedicated source-only ABI probe. All field
    offsets, sizes, struct alignment, pointer width and SDK AEffect layout must
    match. This function does not load any shared library or instantiate DSP.
    """
    expected = {
        'pointer_bytes': C.sizeof(C.c_void_p),
        'observation_bytes': C.sizeof(C006Observation),
        'observation_alignment': C.alignment(C006Observation),
        'effect_bytes': C.sizeof(Effect),
        'effect_object_offset': Effect.object.offset,
        'fields': {name: {'offset': getattr(C006Observation, name).offset,
                          'bytes': C.sizeof(kind)}
                   for name, kind in C006Observation._fields_},
    }
    for name, value in expected.items():
        if layout.get(name) != value:
            raise ValueError('C006 native/Python ABI differs: ' + name)
    if layout.get('version') != 1 or layout.get('effect_object_semantics') != 'mpc::Plugin*':
        raise ValueError('Unsupported C006 observation or SDK object semantics')
    return expected


def _detached(observation):
    result = {}
    for name, _kind in observation._fields_:
        value = getattr(observation, name)
        if isinstance(value, C.Array):
            value = list(value)
        result[name] = value
    # Reject invalid floats without retaining their backing ctypes storage.
    return json.loads(json.dumps(result, allow_nan=False))


def make_observer_callback(build_record, layout_record):
    """Return ``callback(library, effect)`` for the existing host's final query.

    Arguments are absolute ``{'path': ..., 'sha256': ...}`` file records for an
    SDK C006 build report and an independently compiled ABI-layout JSON report.
    Files, complete build sources/framework, layout inputs and the callback's
    runtime layout are checked before a callback is returned. The callback only
    calls C006's own documented private export; it never casts ``effect.object``.
    The existing host must call it while the instance is suspended and alive.

    The returned value is finite detached JSON. Unknown version, source change,
    malformed/short native reply, nonfinite field, wrong live effect, wrong
    loaded binary or incompatible pointer/struct layout raises ``ValueError``.
    Native misuse remains unsafe, so this adapter accepts the exact C006 build
    and existing own-plugin lifecycle only; it is not a vendor inspection API.
    """
    build_path, layout_path = _checked(build_record), _checked(layout_record)
    build, layout = json.loads(build_path.read_text()), json.loads(layout_path.read_text())
    if (build.get('definition', {}).get('candidate_id') != 'C006'
            or build.get('observer_export') is not True):
        raise ValueError('Require the exact C006 observer build')
    records = [build['binary'], build['manifest'], build['model_provenance'],
               *build['source_files'], *build['framework_files']]
    for item in records:
        _checked(item)
    for item in layout['source_records']:
        _checked(item)
    header = next(item for item in build['source_files']
                  if Path(item['path']).name == 'Parameter100Engine.h')
    if layout['observation_header'] != header:
        raise ValueError('ABI layout was compiled for a different C006 header')
    validate_layout(layout)
    expected_bytes = C.sizeof(C006Observation)

    def observe(library, effect):
        if (not effect or not effect.contents.object
                or effect.contents.magic != 0x56737450
                or effect.contents.uniqueID != 0x467A6852):
            raise ValueError('Expected suspended live own-plugin AEffect')
        if Path(library._name).resolve() != Path(build['binary']['path']).resolve():
            raise ValueError('Loaded C006 binary path differs from the build')
        _checked(build['binary'])
        query = library.voxshift_p100_observer
        query.argtypes, query.restype = [EP, C.c_void_p, C.c_size_t], C.c_size_t
        size = int(query(effect, None, 0))
        if size != expected_bytes:
            raise ValueError('C006 observation native size differs')
        prefix = (C.c_uint32 * 2)()
        if int(query(effect, C.cast(prefix, C.c_void_p), C.sizeof(prefix))) != size:
            raise ValueError('C006 observation query size changed')
        if list(prefix) != [1, expected_bytes]:
            raise ValueError('C006 observation version/size header differs')
        observation = C006Observation()
        if int(query(effect, C.byref(observation), expected_bytes)) != size:
            raise ValueError('C006 observation copy size changed')
        if observation.version != 1 or observation.bytes != expected_bytes:
            raise ValueError('C006 observation copy version/size differs')
        return {
            'schema': 'voxshift-c006-private-observation-v1',
            'build': dict(build_record), 'layout': dict(layout_record),
            'query_lifecycle': 'existing candidate_host: stopped and suspended; live before close',
            'counter_scope': 'cumulative since reset; input eligibility and delayed output counts differ in origin',
            'exportoff_limit': 'export-off retains all source counter/audio calculations',
            'counters': _detached(observation),
        }

    return observe
