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
import hashlib
import json
import math
from pathlib import Path
import shutil
from types import SimpleNamespace

from dsp_lab.provenance import sha256, write_json

from parameter100_native import replace_once
from pitch_guard_vocals import build

ROOT = Path(__file__).resolve().parents[1]
CURRENT_RUNTIME_PIN = '9f0ef1e3e25f8ff4f285fbb8b0792a1737a77644'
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


def validate_observer_version(observer_version, *, allow_guided=False):
    """Keep existing callers at v1/v2; v3 requires explicit guided permission."""
    allowed = (1, 2, 3) if allow_guided else (1, 2)
    if type(observer_version) is not int or observer_version not in allowed:
        raise ValueError('Unsupported realtime observer version')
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


def observer_export_v3():
    """Complete guided composition readback; reuse the unchanged v2 snapshot.

    The compatibility aggregate is accompanied by the FFT-free reference and
    both audible lanes. Per-engine settings, failures, sample/reset/carrier and
    capture clocks remain explicit. All JSON work is quiescent-only.
    """
    helper = observer_export_v2()
    start = helper.index('extern "C"')
    helper = helper[start:]
    helper = helper.replace('extern "C" __attribute__((visibility("default"))) std::size_t\n'
                            'voxshift_realtime_observer_v2(AEffect* effect,char* destination,std::size_t bytes){\n'
                            '    if(!effect||!effect->object)return 0;\n'
                            '    const auto* processor=static_cast<VoxShift*>(mpc::detail::self(effect));\n'
                            '    const auto value=processor->realtimeObservation();\n'
                            '    const auto settings=processor->realtimeSettings();',
                            'static std::size_t voxshift_realtime_snapshot_v3(\n'
                            '    const vox::RealtimeObservation& value,const vox::RealtimeSettings& settings,\n'
                            '    char* destination,std::size_t bytes){')
    return helper + r'''
static bool voxshift_realtime_node_v3(const vox::RealtimeEngine& engine,char* destination,std::size_t bytes){
    char snapshot[16384];
    if(!voxshift_realtime_snapshot_v3(engine.observation(),engine.settings(),snapshot,sizeof(snapshot)))return false;
    const auto packet=engine.pitchGuidance();const auto capture=engine.captureSchedule();
    const int length=std::snprintf(destination,bytes,
        "{\"snapshot\":%s,\"guidance\":{\"accepted\":%llu,\"rejected\":%llu,\"localDecisions\":%llu,\"used\":%s,"
        "\"sampleIndex\":%llu,\"resetEpoch\":%llu,\"sampleRate\":%.17g,\"sourceHz\":%.17g,\"inputPhase\":%.17g,\"outputPhase\":%.17g,\"valid\":%s,\"crossing\":%s,"
        "\"capture\":{\"due\":%s,\"serial\":%llu,\"intervalSamples\":%llu,\"blendSamples\":%u}},"
        "\"schedule\":{\"attempts\":%llu,\"commits\":%llu,\"missedBusy\":%llu,\"failures\":%llu,\"lastSerial\":%llu,\"lastCaptureSample\":%llu,\"blendPosition\":%d,\"blendLength\":%d}}",
        snapshot,static_cast<unsigned long long>(engine.guidanceAccepted()),static_cast<unsigned long long>(engine.guidanceRejected()),
        static_cast<unsigned long long>(engine.guidanceLocalDecisions()),engine.guidanceUsed()?"true":"false",
        static_cast<unsigned long long>(packet.sampleIndex),static_cast<unsigned long long>(packet.resetEpoch),packet.sampleRate,
        packet.sourceHz,packet.inputPhase,packet.outputPhase,packet.valid?"true":"false",packet.crossing?"true":"false",
        packet.capture.due?"true":"false",static_cast<unsigned long long>(packet.capture.serial),
        static_cast<unsigned long long>(packet.capture.intervalSamples),packet.capture.blendSamples,
        static_cast<unsigned long long>(capture.attempts),static_cast<unsigned long long>(capture.commits),
        static_cast<unsigned long long>(capture.missedBusy),static_cast<unsigned long long>(capture.failures),
        static_cast<unsigned long long>(capture.lastSerial),static_cast<unsigned long long>(capture.lastCaptureSample),capture.blendPosition,capture.blendLength);
    return length>=0&&std::size_t(length)<bytes;
}
// Explicit guided v3 research query. The caller must suspend this instance.
extern "C" __attribute__((visibility("default"))) std::size_t
voxshift_realtime_observer_v3(AEffect* effect,char* destination,std::size_t bytes){
    if(!effect||!effect->object)return 0;
    const auto& engine=static_cast<VoxShift*>(mpc::detail::self(effect))->realtimeGuidedEngine();
    char aggregate[16384],reference[20000],left[20000],right[20000],json[81920];
    if(!voxshift_realtime_snapshot_v3(engine.observation(),engine.settings(),aggregate,sizeof(aggregate))
       ||!voxshift_realtime_node_v3(engine.common(),reference,sizeof(reference))
       ||!voxshift_realtime_node_v3(engine.lane(0),left,sizeof(left))
       ||!voxshift_realtime_node_v3(engine.lane(1),right,sizeof(right)))return 0;
    const int length=std::snprintf(json,sizeof(json),
        "{\"schema\":\"voxshift-realtime-observer-v3\",\"renderer_family\":\"causal-cycle\",\"channel_policy\":\"guided\","
        "\"latency_samples\":%d,\"engine_instances\":3,\"render_lanes\":2,\"engine_bytes\":%zu,\"aggregate\":%s,\"reference\":%s,\"lanes\":[%s,%s]}",
        engine.latencySamples(),sizeof(engine),aggregate,reference,left,right);
    if(length<0||std::size_t(length)>=sizeof(json))return 0;
    const auto required=std::size_t(length)+1;
    if(destination&&bytes>=required)std::memcpy(destination,json,required);
    return required;
}
'''


def _validate_complete_v2(value):
    if not isinstance(value, dict) or value.get('schema') != 'voxshift-realtime-observer-v2':
        raise ValueError('Invalid nested realtime v2 snapshot')
    settings = validate_settings(value.get('settings'))
    if (set(settings) != set(NUMERIC_SETTINGS) | set(BOOLEAN_SETTINGS) | set(ENUM_SETTINGS)
            or not isinstance(value.get('observation'), dict)
            or not isinstance(value.get('sourcePhaseC1'), dict)):
        raise ValueError('Incomplete realtime v2 snapshot')
    return settings


def _validate_guided_node(node, settings):
    if (not isinstance(node, dict) or _validate_complete_v2(node.get('snapshot')) != settings
            or not isinstance(node.get('guidance'), dict)
            or not isinstance(node.get('schedule'), dict)):
        raise ValueError('Incomplete or inconsistent guided engine readback')
    observation = node['snapshot']['observation']
    for name in ('samples', 'modelFailures', 'filterFailures', 'futureReadAttempts',
                 'staleReadAttempts', 'sourcePhaseFailures', 'analysisReferenceInvalidFrames',
                 'modelUpdates', 'targetTableUpdates'):
        if type(observation.get(name)) is not int or observation[name] < 0:
            raise ValueError('Missing guided observation counter: ' + name)
    guidance, schedule = node['guidance'], node['schedule']
    for name in ('accepted', 'rejected', 'localDecisions', 'sampleIndex', 'resetEpoch'):
        if type(guidance.get(name)) is not int or guidance[name] < 0:
            raise ValueError('Missing guided packet counter: ' + name)
    for name in ('used', 'valid', 'crossing'):
        if type(guidance.get(name)) is not bool:
            raise ValueError('Missing guided packet flag: ' + name)
    for name in ('sampleRate', 'sourceHz', 'inputPhase', 'outputPhase'):
        if type(guidance.get(name)) not in (int, float) or not math.isfinite(guidance[name]):
            raise ValueError('Missing guided packet value: ' + name)
    capture = guidance.get('capture')
    if not isinstance(capture, dict) or type(capture.get('due')) is not bool:
        raise ValueError('Missing guided capture packet')
    for name in ('serial', 'intervalSamples', 'blendSamples'):
        if type(capture.get(name)) is not int or capture[name] < 0:
            raise ValueError('Missing guided capture value: ' + name)
    for name in ('attempts', 'commits', 'missedBusy', 'failures', 'lastSerial',
                 'lastCaptureSample', 'blendPosition', 'blendLength'):
        if type(schedule.get(name)) is not int or schedule[name] < 0:
            raise ValueError('Missing guided schedule value: ' + name)
    samples = observation['samples']
    if samples and (not guidance['valid'] or guidance['sampleIndex'] != samples - 1
                    or guidance['sampleRate'] <= 0 or guidance['resetEpoch'] == 0
                    or not 65 <= guidance['sourceHz'] <= 1000
                    or not 0 <= guidance['inputPhase'] < 1 or not 0 <= guidance['outputPhase'] < 1):
        raise ValueError('Inconsistent guided current-frame clock')
    return samples, guidance['resetEpoch'], guidance['sampleRate']


def observe(library, effect, observer_version=1):
    """Copy detached finite diagnostics at candidate_host's suspended boundary.

    These private observers are available only in generated research libraries.
    It does not query a running engine concurrently or expose C++ object layout.
    """
    observer_version = validate_observer_version(observer_version, allow_guided=True)
    query = getattr(library, 'voxshift_realtime_observer' +
                    ('_v' + str(observer_version) if observer_version > 1 else ''))
    query.argtypes = [C.c_void_p, C.c_void_p, C.c_size_t]
    query.restype = C.c_size_t
    needed = int(query(C.cast(effect, C.c_void_p), None, 0))
    if not 2 <= needed <= {1: 4096, 2: 16384, 3: 81920}[observer_version]:
        raise ValueError('Invalid realtime observer response size')
    buffer = C.create_string_buffer(needed)
    if int(query(C.cast(effect, C.c_void_p), buffer, needed)) != needed:
        raise ValueError('Realtime observer changed while suspended')
    return validate_observation(json.loads(buffer.value), observer_version)


def validate_observation(value, observer_version=1):
    """Validate an already detached JSON value without native/ctypes access.

    Return the same object without modifying it. This lets offline consumers
    enforce exactly the suspended observer's schema/settings/clock contract.
    Validation does not certify pitch accuracy, confidence or audio quality.
    """
    observer_version = validate_observer_version(observer_version, allow_guided=True)
    if not isinstance(value, dict) or value.get('schema') != 'voxshift-realtime-observer-v' + str(observer_version):
        raise ValueError('Unknown realtime observer schema')
    json.dumps(value, allow_nan=False)
    if observer_version == 2:
        settings = validate_settings(value.get('settings'))
        if (set(settings) != set(NUMERIC_SETTINGS) | set(BOOLEAN_SETTINGS) | set(ENUM_SETTINGS)
                or not isinstance(value.get('observation'), dict)
                or not isinstance(value.get('sourcePhaseC1'), dict)):
            raise ValueError('Incomplete realtime v2 snapshot')
    if observer_version == 3:
        if (value.get('renderer_family') != 'causal-cycle' or value.get('channel_policy') != 'guided'
                or value.get('engine_instances') != 3 or value.get('render_lanes') != 2
                or value.get('latency_samples') != 0
                or type(value.get('engine_bytes')) is not int or value['engine_bytes'] <= 0
                or not isinstance(value.get('reference'), dict)
                or not isinstance(value.get('lanes'), list) or len(value['lanes']) != 2):
            raise ValueError('Incomplete guided renderer readback')
        settings = _validate_complete_v2(value.get('aggregate'))
        clocks = [_validate_guided_node(node, settings)
                  for node in [value['reference'], *value['lanes']]]
        if clocks[1:] != clocks[:1] * 2:
            raise ValueError('Guided engines have inconsistent sample/rate/reset clocks')
    return value


# This identity is updated only after review of the complete canonical bytes.
# It is never read dynamically from the checkout: an edit cannot make itself
# an implicitly accepted historical source input.
LIVE_ENGINE_WRAPPER_SHA256 = '01f15d2810d9bc17762a897de3a9d81befcc88838357087fc112fbc74f6fc407'
PRE_LIVE_ENGINE_WRAPPER_SHA256 = 'a81fe4131b93f1e570716a04b01b122efbd1e913a63bf28eb67c313db1c76ae9'


def _research_pre_live_engine_wrapper_source(text):
    """Recover the reviewed pre-runtime-engine wrapper by exact identities.

    Runtime Live routing belongs to the current product. Historical generated
    research plugins keep their original single-engine wrapper and output
    decisions. Only one explicitly reviewed current source revision maps to the
    unchanged previous wrapper; unknown revisions fail before any generation.
    This does not reinterpret the current Live control or edit old captures.
    """
    if 'AdaptiveRolling' not in text:
        return text
    if hashlib.sha256(text.encode()).hexdigest() != LIVE_ENGINE_WRAPPER_SHA256:
        raise ValueError('Unexpected runtime-Live engine wrapper revision')
    frozen = (ROOT / 'comparison/templates/VoxShift.pre-live-switch.cpp').read_bytes()
    if hashlib.sha256(frozen).hexdigest() != PRE_LIVE_ENGINE_WRAPPER_SHA256:
        raise ValueError('Pre-runtime-Live wrapper freeze changed')
    return frozen.decode()


def _research_pre_mono_wrapper_source(text):
    """Recover the exact pre-mono Live wrapper from its one known revision.

    Current native/VST3 layout setup belongs to production. Historical research
    generation deliberately keeps its frozen stereo wrapper and thirteen-parameter
    native ABI. This is an exact source projection, not a general C++ rewrite:
    both the input revision and the recovered Live wrapper are hash-checked.
    """
    text = _research_pre_live_engine_wrapper_source(text)
    if 'void prepareForChannels(double sr,int maxFrames,unsigned channels){' not in text:
        return text
    if hashlib.sha256(text.encode()).hexdigest() != 'a81fe4131b93f1e570716a04b01b122efbd1e913a63bf28eb67c313db1c76ae9':
        raise ValueError('Unexpected mono-layout wrapper revision')
    replacements = (
        ('#include <stdexcept>\n', ''),
        ('    // Serialized host setup, not a sound parameter or saved-state field.\n'
         '    // Native MPC advertises stereo; explicit mono hosts prepare one DSP lane.\n'
         '    unsigned processingChannels_=2;\n', ''),
        ('    void renderUnavailablePitchAnalysis(mpc::ProcessContext& ctx)const noexcept{',
         '    static void renderUnavailablePitchAnalysis(mpc::ProcessContext& ctx)noexcept{'),
        ('            // The prepared layout remains authoritative even if a caller\n'
         '            // supplies an unused second pointer during failure containment.\n'
         '            const float inputR=processingChannels_==1?inputL:\n'
         '                (ctx.inputs&&ctx.numInputs>1&&ctx.inputs[1]?ctx.inputs[1][i]:inputL);',
         '            const float inputR=ctx.inputs&&ctx.numInputs>1&&ctx.inputs[1]?ctx.inputs[1][i]:inputL;'),
        ('            plugin->renderUnavailablePitchAnalysis(ctx);return;',
         '            renderUnavailablePitchAnalysis(ctx);return;'),
        ('    unsigned processingChannels()const noexcept{return processingChannels_;}\n'
         '    // Call only with processing suspended. sr is Hz; maxFrames is the host\'s\n'
         '    // maximum callback size; channels is exactly1 or2. Invalid channel counts\n'
         '    // throw before changing state. A successful call prepares/resets the DSP,\n'
         '    // route and meters; callbacks never select layouts from transient pointers.\n'
         '    void prepareForChannels(double sr,int maxFrames,unsigned channels){\n'
         '        if(channels!=1&&channels!=2)throw std::invalid_argument("VoxShift requires one or two processing channels");',
         '    void prepare(double sr,int maxFrames)override{'),
        ('        voxshift_detail::prepareSelectedEngine(engine_,float(sr),channels);\n'
         '        processingChannels_=channels;',
         '        voxshift_detail::prepareSelectedEngine(engine_,float(sr));'),
        ('    void prepare(double sr,int maxFrames)override{\n'
         '        // New SDK instances retain stereo. An SDK lazy rate reprepare after\n'
         '        // explicit mono preparation must retain that configured layout.\n'
         '        prepareForChannels(sr,maxFrames,processingChannels_);\n'
         '    }\n', ''),
        ('            const float r=processingChannels_==1?l:\n'
         '                (ctx.inputs&&ctx.numInputs>1&&ctx.inputs[1]?ctx.inputs[1][i]:l);',
         '            const float r=ctx.inputs&&ctx.numInputs>1&&ctx.inputs[1]?ctx.inputs[1][i]:l;'),
        ('            if(processingChannels_==1)b=a;\n', ''),
        ('            if(processingChannels_==1)directR=directL;\n', ''),
        ('            if(ctx.outputs&&ctx.numOutputs>0&&ctx.outputs[0])ctx.outputs[0][i]=a;',
         '            if(ctx.numOutputs>0&&ctx.outputs[0])ctx.outputs[0][i]=a;'),
        ('            if(ctx.outputs&&ctx.numOutputs>1&&ctx.outputs[1])ctx.outputs[1][i]=b;',
         '            if(ctx.numOutputs>1&&ctx.outputs[1])ctx.outputs[1][i]=b;'),
    )
    for before, after in replacements:
        text = replace_once(text, before, after)
    if hashlib.sha256(text.encode()).hexdigest() != '07d5682eb1fed33cb30010e7ad435d07e237490d975ba1c8a53ff740efc6607f':
        raise ValueError('Unexpected pre-mono Live wrapper projection')
    return text


def research_host_macro0_wrapper_source(text):
    """Remove only the known ten flat native host38 diagnostic sections."""
    text = _research_pre_mono_wrapper_source(text)
    # Production Live/state-v4 controls must not alter historical research
    # generation. Admit this exact revision, then use the explicit old freeze.
    if 'auto live=mpc::boolParam("live","Live",false);' in text:
        if hashlib.sha256(text.encode()).hexdigest() != '07d5682eb1fed33cb30010e7ad435d07e237490d975ba1c8a53ff740efc6607f':
            raise ValueError('Unexpected Live-switch wrapper revision')
        frozen = (ROOT / 'comparison/templates/VoxShift-pre-live-switch.cpp').read_bytes()
        if hashlib.sha256(frozen).hexdigest() != 'af2f2e8532998957e83175b517bc284248302623021a10c615c112904e3ea779':
            raise ValueError('Historical wrapper freeze changed')
        text = frozen.decode()
    if 'VOXSHIFT_HOST_PROFILE' not in text:
        return text
    guard = '#if VOXSHIFT_HOST_PROFILE\n'
    if text.count(guard) != 10:
        raise ValueError('Unexpected host-profile wrapper guard revision')
    sections = text.split(guard)
    projected = [sections[0]]
    for section in sections[1:]:
        excluded, closing, remainder = section.partition('#endif\n')
        if not closing or any(line.lstrip().startswith('#') and line != '#include "VoxShiftHostProfile.h"'
                              for line in excluded.splitlines()):
            raise ValueError('Expected flat host-profile wrapper section')
        projected.append(remainder)
    text = ''.join(projected)
    if hashlib.sha256(text.encode()).hexdigest() != '4ee9a188646c415c353f5267c58114b5d2e43e3b48674fe091a28d9d59e15e1d':
        raise ValueError('Unexpected host-profile macro-zero wrapper revision')
    return text


def research_macro0_wrapper_source(text):
    """Project only VoxShift's known hybrid37 adapter revision to macro zero.

    This is the plugin's source compatibility boundary, not a C++ preprocessor.
    The twelve known flat opt-in sections contribute no macro-zero source.
    Reject nested/alternative directives, changed outer source or unknown
    spelling anchors rather than generate a mixed historical policy.
    """
    text = research_host_macro0_wrapper_source(text)
    if 'VOXSHIFT_HYBRID_ANALYSIS_WORKER' not in text:
        return text
    guard = '#if VOXSHIFT_HYBRID_ANALYSIS_WORKER\n'
    if text.count(guard) != 12:
        raise ValueError('Unexpected hybrid wrapper guard revision')
    sections = text.split(guard)
    projected = [sections[0]]
    for section in sections[1:]:
        excluded, closing, remainder = section.partition('#endif\n')
        if not closing or any(line.lstrip().startswith('#') for line in excluded.splitlines()):
            raise ValueError('Expected flat hybrid wrapper section')
        projected.append(remainder)
    text = ''.join(projected)
    text = replace_once(text,
                        '    ~VoxShift()override{\n        stopNativeLatencyWorker();\n    }',
                        '    ~VoxShift()override{stopNativeLatencyWorker();}')
    text = replace_once(text, 'void prepare(double sr,int maxFrames)override{',
                        'void prepare(double sr,int)override{')
    expected = 'fb6bcaa1684e6c576197c3e26675cc5869de1b5a501b2052f36e094cdee31dc9'
    if hashlib.sha256(text.encode()).hexdigest() != expected:
        raise ValueError('Unexpected macro-zero selected wrapper revision')
    return text


def research_wrapper_source(text):
    """Return the historical wrapper template for fresh research generation.

    The canonical wrapper can select its DSP at build time. Research projects
    instead pin one concrete engine and keep their established source boundary.
    Normalize only the known selector revision, with exact replacement anchors;
    an unexpected wrapper revision fails rather than silently mixing policies.
    Historical wrapper text passes through unchanged. No archived project,
    generated source, provenance record or existing result is modified.
    """
    text = research_macro0_wrapper_source(text)
    if '#include "VoxShiftRenderer.h"' not in text:
        return text
    replacements = (
        ('#include "VoxShiftRenderer.h"', '#include "VoiceEngine.h"'),
        ('std::atomic<int> appliedLatency_{voxshift_detail::initialLatencySamples},publishedLatency_{voxshift_detail::initialLatencySamples};',
         'std::atomic<int> appliedLatency_{vox::N},publishedLatency_{vox::N};'),
        ('i.latencySamples=voxshift_detail::initialLatencySamples;i.tailSamples=voxshift_detail::declaredTailSamples;',
         'i.latencySamples=vox::N;i.tailSamples=vox::N;'),
        ('        if(!supportsAdaptiveLatency())return false;\n', ''),
        ('if(supportsAdaptiveLatency()&&opcode==effVendorSpecific&&index==latencyPolicyMagic){',
         'if(opcode==effVendorSpecific&&index==latencyPolicyMagic){'),
        ('voxshift_detail::prepareSelectedEngine(engine_,float(sr));\n'
         '#if !VOXSHIFT_STUDIO_RENDERER\n'
         '        setLatency(engine_.latencySamples());\n'
         '#endif\n        ', 'engine_.prepare(float(sr));'),
    )
    for before, after in replacements:
        text = replace_once(text, before, after)
    if text.count('voxshift_detail::SelectedEngine') != 5:
        raise ValueError('Unexpected selected-engine wrapper revision')
    return text.replace('voxshift_detail::SelectedEngine', 'vox::Engine')


def generate(destination, settings=None, observer_version=1, channel_policy='shared'):
    """Freeze a fresh SDK project from local source; fail on changed anchors."""
    observer_version = validate_observer_version(observer_version, allow_guided=True)
    if type(channel_policy) is not str or channel_policy not in ('shared', 'guided'):
        raise ValueError('Realtime channel policy must be shared or guided')
    if (channel_policy == 'guided') != (observer_version == 3):
        raise ValueError('Guided channel policy requires explicit observer version 3')
    settings = None if settings is None else validate_settings(settings)
    setup = prepare_sequence(settings)
    source = ROOT / 'plugins/VoxShift'
    if not (source / 'src/LowLatencyVoiceEngine.h').is_file():
        raise FileNotFoundError('RealtimeEngine implementation is required')
    destination.mkdir(parents=True, exist_ok=False)
    shutil.copytree(source / 'src', destination / 'src')
    shutil.copyfile(source / 'plugin.json', destination / 'plugin.json')
    wrapper = destination / 'src/VoxShift.cpp'
    text = research_wrapper_source(wrapper.read_text())
    selected_class = 'GuidedStereoRealtimeEngine' if channel_policy == 'guided' else 'RealtimeEngine'
    selected_header = 'GuidedStereoRealtimeEngine.h' if channel_policy == 'guided' else 'LowLatencyVoiceEngine.h'
    text = replace_once(text, '#include "VoiceEngine.h"', '#include "' + selected_header + '"')
    text = text.replace('vox::Engine', 'vox::' + selected_class)
    text = replace_once(text, 'public:\n    enum class LatencyPolicy',
                        'public:\n    auto realtimeObservation()const noexcept{return engine_.observation();}\n    enum class LatencyPolicy')
    if observer_version >= 2:
        text = replace_once(text, '    auto realtimeObservation()const noexcept{return engine_.observation();}',
                            '    auto realtimeObservation()const noexcept{return engine_.observation();}\n'
                            '    auto realtimeSettings()const noexcept{return engine_.settings();}')
    if channel_policy == 'guided':
        text = replace_once(text, '    auto realtimeSettings()const noexcept{return engine_.settings();}',
                            '    auto realtimeSettings()const noexcept{return engine_.settings();}\n'
                            '    const auto& realtimeGuidedEngine()const noexcept{return engine_;}')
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
                       (observer_export_v2() if observer_version >= 2 else '') +
                       (observer_export_v3() if observer_version == 3 else ''))
    record = {
        'schema': 'voxshift-realtime-native-project-v1',
        'purpose': 'Experimental actual audio-latency and sound validation; no installed-plugin change.',
        'dsp_class': 'vox::' + selected_class, 'initial_latency_samples_at_48k': 0,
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
    if channel_policy == 'guided':
        record.update(renderer_family='causal-cycle', channel_policy='guided', observer_version=3,
                      prepared_latency='GuidedStereoRealtimeEngine::latencySamples(), applied at quiescent prepare',
                      observer='Suspended-only v1/v2 conservative aggregate; explicit v3 reference and both lanes/settings/clocks.')
    write_json(destination / 'renderer-provenance.json', record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='Fresh research output directory')
    parser.add_argument('--settings', type=Path,
                        help='Optional setup-only RealtimeSettings JSON object; omitted fields keep engine defaults')
    parser.add_argument('--observer-version', type=int, choices=(1, 2, 3), default=1,
                        help='Suspended research ABI; v3 is required for explicit guided channel policy')
    parser.add_argument('--channel-policy', choices=('shared', 'guided'), default='shared',
                        help='Explicit optional guided composition; shared retains historical default generation')
    parser.add_argument('--development-runtime', action='store_true',
                        help='Explicitly allow the editable shared prototype; never a final qualification')
    args = parser.parse_args()
    settings = None if args.settings is None else load_settings(args.settings.resolve(strict=True))
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    project = folder / 'project'
    generated = generate(project, settings, observer_version=args.observer_version, channel_policy=args.channel_policy)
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
