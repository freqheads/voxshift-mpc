"""Generate an actual MPC native test plugin around RealtimeEngine.

This is a local research build, never an installer. The original wrapper keeps
its controls, state, programs and meters. The generated processor replaces its
DSP type, reports the renderer's real prepared latency, and omits the released
0/2048-only latency-policy extension. SDK/DSP Lab build and host mechanisms are
reused; no sample delay or fallback processing is implemented in this adapter.
"""
from __future__ import annotations

import argparse
import ctypes as C
import json
import math
from pathlib import Path
import shutil
from types import SimpleNamespace

from dsp_lab.provenance import sha256, write_json

from parameter100_native import replace_once
from pitch_guard_vocals import build

ROOT = Path(__file__).resolve().parents[1]
CURRENT_RUNTIME_PIN = 'c9708385e89e8054c9dfe0c6010d3214826f5036'
# This adapter owns the plugin's setup policy. No user-supplied C++ identifiers
# or expressions enter generated source. Bounds mirror RealtimeSettings::prepare.
NUMERIC_SETTINGS = {
    'maxCaptureIntervalMs': (0., 5., True),
    'modelGainTimeSeconds': (0., None, False),
    'minimumPitchWindowPeriods': (0., 2., True),
    'maximumFormantSemitones': (12., 24., True),
}
BOOLEAN_SETTINGS = ('initializePitchFromFirstEstimate', 'invalidateModelOnUnvoiced',
                    'stabilizeTargetPhase', 'scaleSourcePhaseResiduals',
                    'adaptivePitchAnalysis', 'allowProvisionalPitch',
                    'preferStableYinOnCrossingConflict')
ENVELOPE_PROFILES = ('r4SignificantLines', 'vocal180Hz2F0', 'vocal300Hz3F0', 'sourceLineNaturalCubic')
ANALYSIS_REFERENCES = ('legacyMid', 'stableEnergyChannel')
CYCLE_TRANSFORM_MODES = ('fixed2048', 'adaptiveSourceOversampled')
# JSON accepts values only; namespaces and field names stay under source control.
ENUM_SETTINGS = {
    'envelopeProfile': ('CycleEnvelopeProfile', ENVELOPE_PROFILES),
    'analysisReference': ('VoiceAnalysisReferencePolicy', ANALYSIS_REFERENCES),
    'cycleTransformMode': ('CycleTransformMode', CYCLE_TRANSFORM_MODES),
}


def validate_settings(settings):
    """Copy a partial setup JSON object after strict type/range validation.

    Numeric values are finite JSON numbers (booleans excluded), with capture in
    [0,5] ms, gain time >0 seconds, minimum window in [0,2] periods and maximum
    formant in [12,24] semitones. Other fields require actual JSON booleans or an
    exact enum spelling. Omitted fields retain engine defaults. Phase residuals
    require stabilizeTargetPhase to affect rendering; provisional evidence
    requires adaptivePitchAnalysis. These combinations are engine semantics,
    not adapter-side implicit assignments or production qualification.
    """
    if not isinstance(settings, dict):
        raise ValueError('Realtime settings must be a JSON object')
    allowed = set(NUMERIC_SETTINGS) | set(BOOLEAN_SETTINGS) | set(ENUM_SETTINGS)
    if any(not isinstance(key, str) or key not in allowed for key in settings):
        raise ValueError('Unknown realtime setup setting')
    for name, value in settings.items():
        if name in NUMERIC_SETTINGS:
            lower, upper, inclusive = NUMERIC_SETTINGS[name]
            try:
                finite = type(value) in (int, float) and math.isfinite(value)
            except OverflowError:
                finite = False
            if (not finite or value < lower or (not inclusive and value == lower)
                    or (upper is not None and value > upper)):
                raise ValueError('Out-of-range or nonfinite realtime setup number: ' + name)
        elif name in BOOLEAN_SETTINGS:
            if type(value) is not bool:
                raise ValueError('Realtime setup flag requires a JSON boolean: ' + name)
        elif type(value) is not str or value not in ENUM_SETTINGS[name][1]:
            raise ValueError('Unknown realtime setup enum: ' + name)
    return dict(settings)


def load_settings(path):
    """Read one setup JSON object, rejecting duplicate keys before generation."""
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate realtime setup setting: ' + key)
            result[key] = value
        return result
    return validate_settings(json.loads(path.read_text(), object_pairs_hook=unique_object))


def prepare_sequence(settings):
    """Emit only whitelisted assignments at the wrapper's quiescent prepare."""
    if settings is None:
        return 'engine_.prepare(float(sr));setLatency(engine_.latencySamples());'
    settings = validate_settings(settings)
    lines = ['vox::RealtimeSettings realtimeSettings;']
    for name in (*NUMERIC_SETTINGS, *BOOLEAN_SETTINGS, *ENUM_SETTINGS):
        if name not in settings:
            continue
        value = settings[name]
        if name in NUMERIC_SETTINGS:
            literal = format(float(value), '.17g')
            if '.' not in literal and 'e' not in literal:
                literal += '.0'
        elif name in BOOLEAN_SETTINGS:
            literal = 'true' if value else 'false'
        else:
            literal = 'vox::' + ENUM_SETTINGS[name][0] + '::' + value
        lines.append('realtimeSettings.' + name + '=' + literal + ';')
    lines.append('engine_.prepare(float(sr),realtimeSettings);setLatency(engine_.latencySamples());')
    return '\n        '.join(lines)


def observer_export():
    """Project this plugin's suspended diagnostics into a versioned JSON ABI."""
    counts = ('samples modelUpdates modelFailures pitchUpdates voicedSamples '
              'unmodelledSamples templateUpdates futureReadAttempts staleReadAttempts '
              'filterFailures tableGeneration targetTableUpdates').split()
    values = ('sourceHz confidence pitchRatio formantRatio warp templateAgeSamples '
              'maximumTemplateAgeSamples coefficientAgeSamples analysisModelErrorL '
              'analysisModelErrorR modelGainL modelGainR analysisAlpha '
              'analysisWindowEvidenceAgeSamples sourceTableAgeSamples '
              'targetTableAgeSamples controlTableAgeSamples sourceSupportOldestAgeSamples '
              'sourceSupportNewestAgeSamples tableBlendWeight').split()
    integers = ('latencySamples modelOrder modelWindow pitchWindow phaseTableSize pitchReady voiced '
                'modelValid templateValid').split()
    fragments = ['"schema":"voxshift-realtime-observer-v1"']
    arguments = []
    for name in counts:
        fragments.append('"' + name + '":%llu')
        arguments.append('static_cast<unsigned long long>(value.' + name + ')')
    for name in values:
        fragments.append('"' + name + '":%.17g')
        arguments.append('double(value.' + name + ')')
    for name in integers:
        fragments.append('"' + name + '":%d')
        arguments.append('int(value.' + name + ')')
    literal = json.dumps('{' + ','.join(fragments) + '}')
    return '''
// Query only while this actual plugin instance is suspended. No observer
// work, formatting, copying or allocation occurs in the audio callback.
extern "C" __attribute__((visibility("default"))) std::size_t
voxshift_realtime_observer(AEffect* effect,char* destination,std::size_t bytes){
    if(!effect||!effect->object)return 0;
    const auto value=static_cast<VoxShift*>(mpc::detail::self(effect))->realtimeObservation();
    char json[4096];
    const int length=std::snprintf(json,sizeof(json),''' + literal + ',' + ','.join(arguments) + ''');
    if(length<0||std::size_t(length)>=sizeof(json))return 0;
    const auto required=std::size_t(length)+1;
    if(destination&&bytes>=required)std::memcpy(destination,json,required);
    return required;
}
'''


def validate_observer_version(observer_version):
    """Accept only the integer research ABI versions 1 and 2, not booleans."""
    if type(observer_version) is not int or observer_version not in (1, 2):
        raise ValueError('Realtime observer version must be integer 1 or 2')
    return observer_version


def observer_export_v2():
    """Export complete current diagnostics/settings only at suspended boundaries.

    The separate v2 symbol leaves the historical v1 format unchanged. The
    observation is a detached engine snapshot; its counters describe mechanism
    outcomes and do not certify pitch, phase certainty, audibility or latency.
    """
    counts = ('samples modelUpdates modelFailures pitchUpdates voicedSamples '
              'unmodelledSamples templateUpdates futureReadAttempts staleReadAttempts '
              'filterFailures tableGeneration targetTableUpdates targetPhaseAlignments '
              'targetPhaseUnqualified sourcePhaseSeeds sourcePhaseAdvances sourcePhaseReseeds '
              'sourcePhaseFailures sourcePhaseFallbacks sourcePhaseTargetFailures '
              'sourcePhaseGapFailures sourcePhaseIncrementFailures sourcePhaseClockFailures '
              'sourcePhaseMissingFundamental sourcePhaseIncoherent sourcePhaseUnvoicedBreaks '
              'sourcePhaseCappedSamples sourcePhaseCaptureSample sourcePhaseIntervalSamples '
              'pitchEvidenceAgeSamples analysisReferenceSwitches analysisReferenceInvalidFrames '
              'pitchConflictOverrides').split()
    values = ('sourceHz confidence pitchRatio formantRatio warp analysisAlpha '
              'templateAgeSamples maximumTemplateAgeSamples coefficientAgeSamples '
              'analysisWindowEvidenceAgeSamples periodicExcitationL periodicExcitationR '
              'innovationExcitationL innovationExcitationR analysisModelErrorL analysisModelErrorR '
              'modelGainL modelGainR sourcePhaseOffset sourcePhaseTargetOffset '
              'sourcePhaseLogicalKappaCycles sourcePhaseDeltaBetaCycles sourcePhaseIntervalMeanScale '
              'sourcePhaseCoherence sourceTableAgeSamples targetTableAgeSamples controlTableAgeSamples '
              'sourceSupportOldestAgeSamples sourceSupportNewestAgeSamples tableBlendWeight '
              'pitchEvidenceOldestAgeSamples pitchEvidenceNewestAgeSamples pitchYinConfidence '
              'pitchCrossingConsistency pitchWaveformAgreement').split()
    flags = ('sourcePhaseEnabled sourcePhaseQualified sourcePhaseRecoveryRequired '
             'sourcePhaseTargetQualified sourcePhaseClockUncapped pitchProvisional '
             'pitchIntegerMultipleAmbiguity pitchLowerFundamentalUnexcluded '
             'pitchProvisionalAvailable pitchConfirmedAvailable pitchCrossingYinConflict '
             'pitchReady voiced modelValid templateValid '
             'pitchConfirmedDespiteCrossingConflict').split()
    integers = ('sourcePhaseContributingChannels latencySamples modelOrder modelWindow '
                'pitchWindow phaseTableSize sourcePhaseStatus pitchSource analysisReferenceChannel').split()
    fragments, arguments = [], []
    for name in counts:
        fragments.append('"' + name + '":%llu')
        arguments.append('static_cast<unsigned long long>(value.' + name + ')')
    for name in values:
        fragments.append('"' + name + '":%.17g')
        arguments.append('double(value.' + name + ')')
    for name in flags:
        fragments.append('"' + name + '":%s')
        arguments.append('(value.' + name + '?"true":"false")')
    for name in integers:
        fragments.append('"' + name + '":%d')
        arguments.append('int(value.' + name + ')')
    observation = '{' + ','.join(fragments) + '}'
    fragments = []
    for name in NUMERIC_SETTINGS:
        fragments.append('"' + name + '":%.17g')
        arguments.append('double(settings.' + name + ')')
    for name in BOOLEAN_SETTINGS:
        fragments.append('"' + name + '":%s')
        arguments.append('(settings.' + name + '?"true":"false")')
    for name, (namespace, spellings) in ENUM_SETTINGS.items():
        fragments.append('"' + name + '":"%s"')
        # Unknown values are explicit failures of readback, never silently
        # described as a valid enum. prepare() rejects invalid setup values.
        expression = '"INVALID"'
        for spelling in reversed(spellings):
            expression = ('(settings.' + name + '==vox::' + namespace + '::' + spelling +
                          '?"' + spelling + '":' + expression + ')')
        arguments.append(expression)
    settings_json = '{' + ','.join(fragments) + '}'
    c1 = '{"coefficient":[[%.17g,%.17g],[%.17g,%.17g]],"peakMagnitude":[%.17g,%.17g]}'
    for channel in (0, 1):
        for component in ('real', 'imag'):
            arguments.append('value.sourcePhaseC1.coefficient[' + str(channel) + '].' + component + '()')
    for channel in (0, 1):
        arguments.append('value.sourcePhaseC1.peakMagnitude[' + str(channel) + ']')
    literal = json.dumps('{"schema":"voxshift-realtime-observer-v2","observation":' +
                         observation + ',"settings":' + settings_json + ',"sourcePhaseC1":' + c1 + '}')
    return '''
// Explicit v2 research query. Call only while the actual instance is suspended.
// No formatting, allocation, locking or query code enters the audio callback.
extern "C" __attribute__((visibility("default"))) std::size_t
voxshift_realtime_observer_v2(AEffect* effect,char* destination,std::size_t bytes){
    if(!effect||!effect->object)return 0;
    const auto* processor=static_cast<VoxShift*>(mpc::detail::self(effect));
    const auto value=processor->realtimeObservation();
    const auto settings=processor->realtimeSettings();
    char json[16384];
    const int length=std::snprintf(json,sizeof(json),''' + literal + ',' + ','.join(arguments) + ''');
    if(length<0||std::size_t(length)>=sizeof(json))return 0;
    const auto required=std::size_t(length)+1;
    if(destination&&bytes>=required)std::memcpy(destination,json,required);
    return required;
}
'''


def observe(library, effect, observer_version=1):
    """Copy detached finite diagnostics at candidate_host's suspended boundary.

    These private observers are available only in generated research libraries.
    It does not query a running engine concurrently or expose C++ object layout.
    """
    observer_version = validate_observer_version(observer_version)
    query = getattr(library, 'voxshift_realtime_observer' +
                    ('_v2' if observer_version == 2 else ''))
    query.argtypes = [C.c_void_p, C.c_void_p, C.c_size_t]
    query.restype = C.c_size_t
    needed = int(query(C.cast(effect, C.c_void_p), None, 0))
    if not 2 <= needed <= (16384 if observer_version == 2 else 4096):
        raise ValueError('Invalid realtime observer response size')
    buffer = C.create_string_buffer(needed)
    if int(query(C.cast(effect, C.c_void_p), buffer, needed)) != needed:
        raise ValueError('Realtime observer changed while suspended')
    value = json.loads(buffer.value)
    if value.get('schema') != 'voxshift-realtime-observer-v' + str(observer_version):
        raise ValueError('Unknown realtime observer schema')
    json.dumps(value, allow_nan=False)
    if observer_version == 2:
        settings = validate_settings(value.get('settings'))
        if (set(settings) != set(NUMERIC_SETTINGS) | set(BOOLEAN_SETTINGS) | set(ENUM_SETTINGS)
                or not isinstance(value.get('observation'), dict)
                or not isinstance(value.get('sourcePhaseC1'), dict)):
            raise ValueError('Incomplete realtime v2 snapshot')
    return value


def generate(destination, settings=None, observer_version=1):
    """Freeze a fresh SDK project from local source; fail on changed anchors."""
    observer_version = validate_observer_version(observer_version)
    settings = None if settings is None else validate_settings(settings)
    setup = prepare_sequence(settings)
    source = ROOT / 'plugins/VoxShift'
    if not (source / 'src/LowLatencyVoiceEngine.h').is_file():
        raise FileNotFoundError('RealtimeEngine implementation is required')
    destination.mkdir(parents=True, exist_ok=False)
    shutil.copytree(source / 'src', destination / 'src')
    shutil.copyfile(source / 'plugin.json', destination / 'plugin.json')
    wrapper = destination / 'src/VoxShift.cpp'
    text = wrapper.read_text()
    text = replace_once(text, '#include "VoiceEngine.h"', '#include "LowLatencyVoiceEngine.h"')
    text = text.replace('vox::Engine', 'vox::RealtimeEngine')
    text = replace_once(text, 'public:\n    enum class LatencyPolicy',
                        'public:\n    auto realtimeObservation()const noexcept{return engine_.observation();}\n    enum class LatencyPolicy')
    if observer_version == 2:
        text = replace_once(text, '    auto realtimeObservation()const noexcept{return engine_.observation();}',
                            '    auto realtimeObservation()const noexcept{return engine_.observation();}\n'
                            '    auto realtimeSettings()const noexcept{return engine_.settings();}')
    text = replace_once(text, 'i.latencySamples=vox::N;i.tailSamples=vox::N;',
                        'i.latencySamples=0;i.tailSamples=0;')
    text = replace_once(text, 'engine_.prepare(float(sr));',
                        setup)
    # The released VxLt v1 contract enumerates0/2048. A different renderer
    # must not advertise that contract; standard VST latency stays observable.
    text = replace_once(text,
                        'if(opcode==effVendorSpecific&&index==latencyPolicyMagic){',
                        'if(false&&opcode==effVendorSpecific&&index==latencyPolicyMagic){')
    wrapper.write_text(text + observer_export() +
                       (observer_export_v2() if observer_version == 2 else ''))
    record = {
        'schema': 'voxshift-realtime-native-project-v1',
        'purpose': 'Experimental actual audio-latency and sound validation; no installed-plugin change.',
        'dsp_class': 'vox::RealtimeEngine', 'initial_latency_samples_at_48k': 0,
        'prepared_latency': 'RealtimeEngine::latencySamples(), applied at quiescent prepare',
        'setup_settings': settings,
        'setup_cpp': setup,
        'setup_policy': 'Setup-only partial RealtimeSettings; omitted fields retain engine defaults; no parameter, state or UI change.',
        'expected_runtime_pin': CURRENT_RUNTIME_PIN,
        'latency_policy_extension': 'Released0/2048-onlyVxLt not advertised; standard native initialDelay is measured.',
        'parent_wrapper_sha256': sha256(source / 'src/VoxShift.cpp'),
        'source_sha256': {p.name: sha256(p) for p in sorted((destination / 'src').iterdir()) if p.is_file()},
        'generator_sha256': sha256(__file__),
        'no_audio_fallback_in_adapter': True,
        'observer': 'Suspended-only voxshift_realtime_observer JSON v1; no processing callback instrumentation.',
    }
    if observer_version == 2:
        record['observer_version'] = 2
        record['observer'] = ('Suspended-only voxshift_realtime_observer JSON v1 and '
                              'voxshift_realtime_observer_v2 JSON v2; no processing callback instrumentation.')
    write_json(destination / 'renderer-provenance.json', record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='Fresh research output directory')
    parser.add_argument('--settings', type=Path,
                        help='Optional setup-only RealtimeSettings JSON object; omitted fields keep engine defaults')
    parser.add_argument('--observer-version', type=int, choices=(1, 2), default=1,
                        help='Suspended research observer ABI; v2 adds full diagnostics and copied setup readback')
    parser.add_argument('--development-runtime', action='store_true',
                        help='Explicitly allow the editable shared prototype; never a final qualification')
    args = parser.parse_args()
    settings = None if args.settings is None else load_settings(args.settings.resolve(strict=True))
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    project = folder / 'project'
    generated = generate(project, settings, observer_version=args.observer_version)
    if args.settings is not None:
        generated['settings_file'] = str(args.settings.resolve(strict=True))
        generated['settings_file_sha256'] = sha256(args.settings)
        write_json(project / 'renderer-provenance.json', generated)
    build(SimpleNamespace(output=folder / 'native', source_project=project,
                          profile=0, voice_band=1, skip_guard_probe=True,
                          allow_development_runtime=args.development_runtime),
          expected_pin=CURRENT_RUNTIME_PIN)
    record = json.loads((folder / 'native/build.json').read_text())
    record['renderer'] = generated
    record['schema'] = 'voxshift-realtime-native-build-v1'
    write_json(folder / 'build.json', record)
    print(folder / 'build.json')


if __name__ == '__main__':
    main()
