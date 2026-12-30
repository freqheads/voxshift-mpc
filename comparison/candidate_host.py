"""Float32 adapter for the actual VoxShift VST2 library, in a fresh process.

No reference-plugin ABI or DSP is implemented here. Reference hosting uses DSP Lab.
"""
import ctypes as C
import json
from pathlib import Path
import sys

import numpy as np
from dsp_lab.provenance import sha256, toolchain, write_json


class Effect(C.Structure):
    pass


EP = C.POINTER(Effect)
Dispatch = C.CFUNCTYPE(C.c_ssize_t, EP, C.c_int32, C.c_int32, C.c_ssize_t, C.c_void_p, C.c_float)
Process = C.CFUNCTYPE(None, EP, C.POINTER(C.POINTER(C.c_float)),
                     C.POINTER(C.POINTER(C.c_float)), C.c_int32)
Set = C.CFUNCTYPE(None, EP, C.c_int32, C.c_float)
Get = C.CFUNCTYPE(C.c_float, EP, C.c_int32)
Effect._fields_ = [
    ('magic', C.c_int32), ('dispatcher', Dispatch), ('process', Process),
    ('setParameter', Set), ('getParameter', Get),
    ('numPrograms', C.c_int32), ('numParams', C.c_int32), ('numInputs', C.c_int32),
    ('numOutputs', C.c_int32), ('flags', C.c_int32), ('resvd1', C.c_ssize_t),
    ('resvd2', C.c_ssize_t), ('initialDelay', C.c_int32), ('realQualities', C.c_int32),
    ('offQualities', C.c_int32), ('ioRatio', C.c_float), ('object', C.c_void_p),
    ('user', C.c_void_p), ('uniqueID', C.c_int32), ('version', C.c_int32),
    ('processReplacing', Process), ('processDoubleReplacing', C.c_void_p),
    ('future', C.c_char * 56),
]

PARAMETERS = [
    ('Output', -24, 12), ('Pitch', -12, 12), ('Formant', -12, 12),
    ('Link', 0, 1), ('Mode', 0, 2), ('Drive', 0, 100), ('Mix', 0, 100), ('Bypass', 0, 1),
]
DEFAULTS = dict(Output=0, Pitch=0, Formant=0, Link=0, Mode=0, Drive=0, Mix=100, Bypass=0)
LATENCY_VENDOR_INDEX = 0x56784C74  # Native effVendorSpecific FOURCC 'VxLt'.
LATENCY_POLICIES = {'fixed': 0, 'adaptive': 1}


def latency_observation(dispatch, get_parameter, parameter_count, reported_samples):
    """Detach VoxShift's accepted latency state at one serialized host boundary.

    This is the existing own-plugin ``VxLt`` ABI, not latency measurement or a
    setter. The appended Live parameter is observed when present; older ABI-1
    libraries can legitimately have no such parameter. Callers deciding to
    qualify the current Live control must explicitly require its presence.
    ``reported_samples`` is the host-facing value at the same observation.
    """
    version = int(dispatch(50, index=LATENCY_VENDOR_INDEX, value=0))
    if version not in (1, 2):
        raise ValueError('Latency observation requires native policy API version 1 or 2')
    policy = int(dispatch(50, index=LATENCY_VENDOR_INDEX, value=1))
    applied = int(dispatch(50, index=LATENCY_VENDOR_INDEX, value=3))
    if policy not in LATENCY_POLICIES.values() or applied not in (0, 2048):
        raise ValueError('Invalid native latency policy observation')
    live = float(get_parameter(13)) if parameter_count > 13 else None
    if live is not None and (not np.isfinite(live) or live not in (0., 1.)):
        raise ValueError('Invalid native Live parameter observation')
    result = {'api_version': version, 'accepted_policy': policy,
            'adaptive_capable': bool(dispatch(50, index=LATENCY_VENDOR_INDEX, value=4)),
            'applied_latency_samples': applied, 'reported_latency_samples': int(reported_samples),
            'live_parameter_index': 13 if parameter_count > 13 else None,
            'live_normalized': live}
    if version == 2:
        engine = int(dispatch(50, index=LATENCY_VENDOR_INDEX, value=5))
        if engine not in (0, 1):
            raise ValueError('Invalid native active-engine observation')
        result.update(engine_policy='fixed_studio_or_adaptive_rolling',
                      active_engine='rolling' if engine else 'studio',
                      active_engine_index=engine)
    return result


def select_latency_policy(dispatch, policy='fixed'):
    """Select VoxShift's native latency policy while the instance is suspended.

    ``fixed`` preserves historical comparison timing. ``adaptive`` explicitly
    requires the new capability. ``native`` observes the actual compiled
    default without a setter. Selector-less legacy libraries remain as built;
    their provenance never claims that an unavailable policy was selected.
    No signal delay, compensation or fallback DSP is implemented here.
    """
    if policy not in (*LATENCY_POLICIES, 'native'):
        raise ValueError('Unknown VoxShift latency policy: ' + str(policy))
    version = int(dispatch(50, index=LATENCY_VENDOR_INDEX, value=0))
    if version == 0:
        if policy == 'adaptive':
            raise ValueError('Adaptive latency policy is unavailable in this library')
        return {'requested': policy, 'api_version': None,
                'selection': 'unsupported', 'effective': 'legacy_as_built'}
    if version not in (1, 2):
        raise ValueError('Unsupported VoxShift latency policy API version: ' + str(version))
    capable = bool(dispatch(50, index=LATENCY_VENDOR_INDEX, value=4))
    if policy == 'adaptive' and not capable:
        raise ValueError('Adaptive latency policy is unavailable in this engine')
    if policy != 'native':
        accepted = dispatch(50, index=LATENCY_VENDOR_INDEX, value=2,
                            opt=float(LATENCY_POLICIES[policy]))
        if accepted != 1:
            raise ValueError('VoxShift rejected the suspended latency policy selection')
    accepted_policy = int(dispatch(50, index=LATENCY_VENDOR_INDEX, value=1))
    applied = int(dispatch(50, index=LATENCY_VENDOR_INDEX, value=3))
    if accepted_policy not in LATENCY_POLICIES.values() or applied not in (0, 2048):
        raise ValueError('Invalid native latency policy readback')
    if policy != 'native' and accepted_policy != LATENCY_POLICIES[policy]:
        raise ValueError('Native latency policy selection did not persist')
    result = {'requested': policy, 'api_version': version, 'adaptive_capable': capable,
            'selection': 'observed_default' if policy == 'native' else 'selected',
            'effective': next(name for name, value in LATENCY_POLICIES.items()
                              if value == accepted_policy),
            'applied_latency_samples_at_selection': applied}
    if version == 2:
        engine = int(dispatch(50, index=LATENCY_VENDOR_INDEX, value=5))
        if engine not in (0, 1):
            raise ValueError('Invalid native active-engine selection readback')
        result.update(engine_policy='fixed_studio_or_adaptive_rolling',
                      active_engine_at_selection='rolling' if engine else 'studio',
                      active_engine_index_at_selection=engine)
    return result


class ControlStateUnavailable(ValueError):
    """The requested static state cannot be represented after coupled setters.

    ``manifest`` retains all requested/actual controls and the applied sequence.
    No audio is processed for this outcome. The ordinary legacy order keeps its
    historical immediate-readback behavior unless an explicit order is supplied.
    """
    def __init__(self, manifest):
        super().__init__('Requested static control state is unavailable')
        self.manifest = manifest


def control_actions(controls, order=None):
    """Resolve VoxShift's explicit static setter order before loading a plugin.

    Names mean their requested values; ``Link=0`` forces the initial unlink,
    ``Link=requested`` applies its final state, and terminal ``read_all`` requests
    a full readback. Every sonic control must end at its requested value.
    This is the VoxShift parameter policy, not a generic host transport.
    """
    if order is None:
        return [(name, controls[name]) for name, _, _ in PARAMETERS]
    if not isinstance(order, list) or not order or order[-1] != 'read_all':
        raise ValueError('Explicit control order must end with read_all')
    actions = []
    final = {}
    for token in order[:-1]:
        if token == 'Link=0':
            name, value = 'Link', 0
        elif token == 'Link=requested':
            name, value = 'Link', controls['Link']
        elif token in controls:
            name, value = token, controls[token]
        else:
            raise ValueError('Unknown control-order token: ' + str(token))
        actions.append((name, value))
        final[name] = value
    if final != controls:
        raise ValueError('Control order must set all eight requested final values')
    return actions


def render(plugin, source, rate, block, controls, *, program=0, telemetry=False,
           control_order=None, observation_callback=None, latency_policy='fixed'):
    if set(controls) != set(DEFAULTS):
        raise ValueError('Every VoxShift control must be explicit')
    if rate <= 0 or block <= 0:
        raise ValueError('Positive sample rate and block size required')
    source = np.asarray(source, dtype=np.float32)
    if source.ndim != 2 or source.shape[1] != 2 or not len(source) or not np.isfinite(source).all():
        raise ValueError('Expected nonempty finite stereo audio')
    if observation_callback is not None and not callable(observation_callback):
        raise ValueError('Observation callback must be callable or None')
    if latency_policy not in (*LATENCY_POLICIES, 'native'):
        raise ValueError('Unknown VoxShift latency policy: ' + str(latency_policy))
    actions = control_actions(controls, control_order)

    meter_trace, rendered_frames = [], [0]

    @Dispatch
    def callback(effect, opcode, index, value, pointer, opt):
        if telemetry and opcode == 0 and index in (8,9):
            meter_trace.append({'frame': rendered_frames[0], 'parameter': index, 'value': float(opt)})
        if opcode == 1: return 2400
        if opcode == 16: return rate
        if opcode == 17: return max(128, block)
        if opcode in (13, 42): return 1  # IOChanged / updateDisplay
        if opcode in (32, 33) and pointer:
            C.memmove(pointer, b'MPC 3\0', 6)
            return 1
        if opcode == 34: return 0x0101
        return 0

    library = C.CDLL(str(Path(plugin).resolve()))
    entry = library.VSTPluginMain
    entry.argtypes, entry.restype = [Dispatch], EP
    effect = entry(callback)
    if not effect:
        raise RuntimeError('VoxShift refused to load')
    e = effect.contents
    dispatch = lambda op, index=0, value=0, ptr=None, opt=0: e.dispatcher(effect, op, index, value, ptr, opt)
    active = False
    manifest = None
    try:
        if (e.magic != 0x56737450 or e.uniqueID != 0x467A6852 or
                (e.numInputs, e.numOutputs) != (2, 2) or e.numParams < 8):
            raise ValueError('Expected the VoxShift stereo VST2 ABI and its original eight controls')
        # Choose before open so fixed historical renders need no latency worker.
        selected_latency = select_latency_policy(dispatch, latency_policy)
        # Match the SDK host's double-open identification, then resume once.
        for announced in (max(32, block), max(128, block)):
            dispatch(10, opt=rate)
            dispatch(11, value=announced)
            dispatch(0)
        if not 0 <= program < e.numPrograms:
            raise ValueError('Unknown program')
        dispatch(2, value=program)
        readback = {}
        descriptions = {}
        for index, (name, lower, upper) in enumerate(PARAMETERS):
            advertised = C.create_string_buffer(64)
            dispatch(8, index=index, ptr=C.cast(advertised, C.c_void_p))
            if advertised.value.decode() != name:
                raise ValueError('Unexpected parameter order: ' + name)
            value = float(controls[name])
            if not np.isfinite(value) or not lower <= value <= upper:
                raise ValueError('Out-of-range control: ' + name)
            if name in ('Link', 'Mode', 'Bypass') and value != round(value):
                raise ValueError('Discrete control requires an integer: ' + name)
            descriptions[name] = (index, lower, upper)
            if control_order is None:
                raw = (value-lower)/(upper-lower)
                e.setParameter(effect, index, raw)
                actual = float(e.getParameter(effect, index))
                if abs(actual-raw) > 1e-6:
                    raise ValueError('Parameter readback failed: ' + name)
                readback[name] = {'normalized': actual, 'units': lower+actual*(upper-lower)}
        application_trace = []
        if control_order is not None:
            for name, value in actions:
                index, lower, upper = descriptions[name]
                raw = (float(value)-lower)/(upper-lower)
                e.setParameter(effect, index, raw)
                application_trace.append({'name': name, 'units': float(value),
                                          'normalized': raw})
            unavailable = []
            for name, (index, lower, upper) in descriptions.items():
                actual = float(e.getParameter(effect, index))
                if not np.isfinite(actual):
                    raise ValueError('Nonfinite parameter readback: ' + name)
                raw = (float(controls[name])-lower)/(upper-lower)
                readback[name] = {'normalized': actual, 'units': lower+actual*(upper-lower)}
                if abs(actual-raw) > 1e-6:
                    unavailable.append(name)
            if unavailable:
                raise ControlStateUnavailable({
                    'status': 'control_state_unavailable', 'settings': controls,
                    'readback': readback, 'unavailable_controls': unavailable,
                    'control_application_order': control_order,
                    'control_application_trace': application_trace,
                    'sample_rate': rate, 'block_size': block, 'frames': len(source),
                    'program': int(dispatch(3)), 'plugin_sha256': sha256(plugin),
                    'dsp_lab': toolchain(), 'audio_processed': False,
                    'latency_policy': selected_latency,
                    'reported_latency_samples': int(e.initialDelay)})
        dispatch(12, value=1)
        active = True
        dispatch(71)  # startProcess
        if selected_latency['api_version'] in (1, 2):
            selected_latency['before_audio'] = latency_observation(
                dispatch, lambda index: e.getParameter(effect, index), e.numParams, e.initialDelay)
        output = np.empty_like(source)
        pointers = C.POINTER(C.c_float) * 2
        for start in range(0, len(source), block):
            frames = min(block, len(source)-start)
            planar = source[start:start+frames].T.copy()
            result = np.zeros((2, frames), dtype=np.float32)
            ins = pointers(*(x.ctypes.data_as(C.POINTER(C.c_float)) for x in planar))
            outs = pointers(*(x.ctypes.data_as(C.POINTER(C.c_float)) for x in result))
            e.processReplacing(effect, ins, outs, frames)
            output[start:start+frames] = result.T
            rendered_frames[0] += frames
        if not np.isfinite(output).all():
            raise ValueError('Nonfinite candidate output')
        snapshot = []
        for index in range(e.numParams):
            entry = {'index': index, 'normalized': float(e.getParameter(effect,index))}
            for key, op in [('name',8),('display',7),('unit',6)]:
                text = C.create_string_buffer(128)
                dispatch(op,index=index,ptr=C.cast(text,C.c_void_p))
                entry[key] = text.value.decode()
            snapshot.append(entry)
        manifest = {'settings': controls, 'readback': readback,
                        'reported_latency_samples': int(e.initialDelay), 'sample_rate': rate,
                        'block_size': block, 'frames': len(source), 'program': int(dispatch(3)),
                        'reset': 'fresh instance; controls before mains-on',
                        'host_latency_compensation': False, 'normalization': 'none',
                        'plugin_sha256': sha256(plugin), 'dsp_lab': toolchain(),
                        'ui_snapshot': snapshot, 'meter_trace': meter_trace}
        manifest['latency_policy'] = selected_latency
        if selected_latency['api_version'] in (1, 2):
            manifest['latency_policy']['applied_latency_samples_after_render'] = int(
                dispatch(50, index=LATENCY_VENDOR_INDEX, value=3))
            manifest['latency_policy']['after_audio'] = latency_observation(
                dispatch, lambda index: e.getParameter(effect, index), e.numParams, e.initialDelay)
        if control_order is not None:
            manifest.update(control_application_order=control_order,
                            control_application_trace=application_trace,
                            requested_state_available=True)
        return output, manifest
    finally:
        try:
            if active:
                dispatch(72)
                dispatch(12, value=0)
            if observation_callback is not None and manifest is not None:
                # Caller owns any own-plugin observer ABI and unit conversion.
                # The instance is suspended but still alive; detach finite JSON
                # so no pointer, mutable C buffer or library lifetime escapes.
                observed = observation_callback(library, effect)
                manifest['native_observation'] = json.loads(json.dumps(observed, allow_nan=False))
        finally:
            dispatch(1)


def observer_from_configuration(config):
    """Select an own-plugin suspended observer; legacy configuration stays v1.

    An explicit version is accepted only with the observation flag enabled.
    Version selection changes neither process transport nor audio processing.
    """
    if not isinstance(config, dict):
        raise ValueError('Native worker configuration must be a JSON object')
    enabled = config.get('realtime_observation', False)
    if 'realtime_observer_version' in config:
        version = config['realtime_observer_version']
        if type(version) is not int or version not in (1, 2, 3) or enabled is not True:
            raise ValueError('Explicit realtime observer requires enabled flag and integer version1,2 or3')
    else:
        version = 1
    if not enabled:
        return None
    from realtime_native import observe
    if version == 1:
        return observe
    from functools import partial
    return partial(observe, observer_version=version)


def main():
    # Private worker protocol: config JSON path, manifest path, float32 stdin/stdout.
    config = json.loads(Path(sys.argv[1]).read_text())
    observer = observer_from_configuration(config)
    raw = sys.stdin.buffer.read()
    if len(raw) % 8:
        raise ValueError('Truncated interleaved stereo float32 input')
    source = np.frombuffer(raw, dtype='<f4').reshape(-1, 2)
    try:
        output, manifest = render(config['plugin'], source, config['rate'], config['block'],
                                  config['controls'], program=config.get('program', 0),
                                  telemetry=config.get('telemetry', False),
                                  control_order=config.get('control_order'),
                                  observation_callback=observer,
                                  latency_policy=config.get('latency_policy', 'fixed'))
    except ControlStateUnavailable as error:
        write_json(sys.argv[2], error.manifest)
        raise SystemExit(3)
    write_json(sys.argv[2], manifest)
    sys.stdout.buffer.write(output.astype('<f4').tobytes())


if __name__ == '__main__':
    main()
