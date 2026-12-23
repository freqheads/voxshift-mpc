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
from pathlib import Path
import shutil
from types import SimpleNamespace

from dsp_lab.provenance import sha256, write_json

from parameter100_native import replace_once
from pitch_guard_vocals import build

ROOT = Path(__file__).resolve().parents[1]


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


def observe(library, effect):
    """Copy detached finite diagnostics at candidate_host's suspended boundary.

    This private v1 observer is available only in generated research libraries.
    It does not query a running engine concurrently or expose C++ object layout.
    """
    query = library.voxshift_realtime_observer
    query.argtypes = [C.c_void_p, C.c_void_p, C.c_size_t]
    query.restype = C.c_size_t
    needed = int(query(C.cast(effect, C.c_void_p), None, 0))
    if not 2 <= needed <= 4096:
        raise ValueError('Invalid realtime observer response size')
    buffer = C.create_string_buffer(needed)
    if int(query(C.cast(effect, C.c_void_p), buffer, needed)) != needed:
        raise ValueError('Realtime observer changed while suspended')
    value = json.loads(buffer.value)
    if value.get('schema') != 'voxshift-realtime-observer-v1':
        raise ValueError('Unknown realtime observer schema')
    json.dumps(value, allow_nan=False)
    return value


def generate(destination):
    """Freeze a fresh SDK project from local source; fail on changed anchors."""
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
    text = replace_once(text, 'i.latencySamples=vox::N;i.tailSamples=vox::N;',
                        'i.latencySamples=0;i.tailSamples=0;')
    text = replace_once(text, 'engine_.prepare(float(sr));',
                        'engine_.prepare(float(sr));setLatency(engine_.latencySamples());')
    # The released VxLt v1 contract enumerates0/2048. A different renderer
    # must not advertise that contract; standard VST latency stays observable.
    text = replace_once(text,
                        'if(opcode==effVendorSpecific&&index==latencyPolicyMagic){',
                        'if(false&&opcode==effVendorSpecific&&index==latencyPolicyMagic){')
    wrapper.write_text(text + observer_export())
    record = {
        'schema': 'voxshift-realtime-native-project-v1',
        'purpose': 'Experimental actual audio-latency and sound validation; no installed-plugin change.',
        'dsp_class': 'vox::RealtimeEngine', 'initial_latency_samples_at_48k': 0,
        'prepared_latency': 'RealtimeEngine::latencySamples(), applied at quiescent prepare',
        'latency_policy_extension': 'Released0/2048-onlyVxLt not advertised; standard native initialDelay is measured.',
        'parent_wrapper_sha256': sha256(source / 'src/VoxShift.cpp'),
        'source_sha256': {p.name: sha256(p) for p in sorted((destination / 'src').iterdir()) if p.is_file()},
        'generator_sha256': sha256(__file__),
        'no_audio_fallback_in_adapter': True,
        'observer': 'Suspended-only voxshift_realtime_observer JSON v1; no processing callback instrumentation.',
    }
    write_json(destination / 'renderer-provenance.json', record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='Fresh research output directory')
    parser.add_argument('--development-runtime', action='store_true',
                        help='Explicitly allow the editable shared prototype; never a final qualification')
    args = parser.parse_args()
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    project = folder / 'project'
    generated = generate(project)
    build(SimpleNamespace(output=folder / 'native', source_project=project,
                          profile=0, voice_band=1, skip_guard_probe=True,
                          allow_development_runtime=args.development_runtime))
    record = json.loads((folder / 'native/build.json').read_text())
    record['renderer'] = generated
    record['schema'] = 'voxshift-realtime-native-build-v1'
    write_json(folder / 'build.json', record)
    print(folder / 'build.json')


if __name__ == '__main__':
    main()
