#!/usr/bin/env python3
"""Generate/build C006 opt-in native VoxShift source; never host a plugin.

The SDK Builder owns native compilation. DSP Lab owns hashes/provenance. This
module owns VoxShift's generated DSP, ABI-preserving glue and exact source law.
No reference binary or audio is accessed. Existing outputs are never replaced.
"""
from __future__ import annotations
import argparse
import contextlib
import datetime
import importlib.util
import json
from pathlib import Path
import shutil
import sys

from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'comparison/native_templates/Parameter100Engine.h'
DEFAULT_SOURCE = ROOT / 'plugins/VoxShift'
CONTRACT = ROOT / 'evidence/parameter-100/agent005-clock-support-contract.md'
DSP_LAB_COMMIT = '63643e8aa908042e96864ad5cbc1815e4a34211c'
DEFINITION = {
    'candidate_id': 'C006',
    'algorithm': 'independent-clock-global-support-own-source-tdpsola',
    'support_policy': 'S=2*sample_rate/65 for every grain',
    'qualified_domain': {'rate_hz': [8000, 192000], 'analysis_hz': [65, 1000],
                         'P': [.5, 2.], 'F': [.5, 2.], 'mode': 'Transpose', 'link': False},
    'fallback': 'original own-source STFT; acquisition, unvoiced, unsupported modes/ratios, incomplete coverage',
    'latency_samples': 'max(2048,ceil(2048*sample_rate/48000))',
    'tail_samples': 0,
    'tail_policy': 'SDK unknown tail; includes DC blocker, not just finite grains',
    'antialias_policy': 'Catmull-Rom only; no antialias qualification; high-band alias energy remains a required test',
    'maximum_anchor_age_samples': 'sample_rate/65+1',
    'scheduling_lag_samples': 1,
    'history_samples': 32768,
    'grain_capacity_per_channel': 1024,
    'epoch_capacity_per_channel': 512,
    'control_smoothing': '10 ms one-pole semitones per sample; birth snapshots P/F/S',
    'startup': 'zero history, no voiced startup or added/generated noise; declared original STFT fallback',
    'phase_policy': 'analysis and synthesis persistent during qualified voiced generation; reset together on reacquisition',
    'relock_policy': 'no reset when returning to P=1; exact neutral reconstruction claim only for unity since reset',
    'out_of_domain': ['Link effective F may span [.25,4]', 'Quantize effective ratio may exceed nominal bounds',
                      'Robot target/source ratio may exceed 2'],
}


def record(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def runtime():
    identity = toolchain()
    if identity.get('source_commit') != DSP_LAB_COMMIT:
        raise ValueError('Use the published DSP Lab pin from requirements-dsp-lab.txt')
    return identity


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Expected exactly one source anchor: ' + old[:100])
    return text.replace(old, new)


def generate_project(output, *, source_project=DEFAULT_SOURCE, observer=True):
    """Create a new standalone SDK project and return its source provenance.

    ``output`` must not exist. Inputs are this repo's own source/project only.
    The returned dictionary contains no audio or hosted-plugin observation.
    ``observer`` controls only the private exported query; audio/counters are
    otherwise compiled from identical source. The query requires a suspended
    live instance and copies at most the caller-supplied bytes, returning the
    complete struct size. The caller owns its output storage.
    """
    runtime()
    output, source_project = Path(output).resolve(), Path(source_project).resolve(strict=True)
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    parents = [source_project / 'src/VoiceEngine.h', source_project / 'src/VoxShift.cpp', source_project / 'plugin.json']
    legacy = parents[0].read_text()
    legacy = replace_once(legacy, 'class Engine {', 'class LegacyEngine {')
    plugin = parents[1].read_text()
    plugin = replace_once(plugin, '#include "VoiceEngine.h"', '#include "Parameter100Engine.h"')
    plugin = replace_once(plugin, 'i.latencySamples=vox::N;i.tailSamples=vox::N;',
                          'i.latencySamples=vox::N;i.tailSamples=0;')
    plugin = replace_once(plugin, 'engine_.prepare(float(sr));',
                          'engine_.prepare(float(sr));setLatency(engine_.latency());')
    plugin = replace_once(plugin, 'public:\n    VoxShift()',
                          'public:\n    vox::P100Observation p100Observation()const{return engine_.observation();}\n    VoxShift()')
    plugin += '''\n#if P100_OBSERVER_EXPORT
// Query only while the instance is suspended. Version/size live in the struct.
extern "C" __attribute__((visibility("default"))) std::size_t
voxshift_p100_observer(AEffect* effect,void* destination,std::size_t bytes){
    if(!effect||!effect->object)return 0;
    const auto value=static_cast<VoxShift*>(static_cast<mpc::Plugin*>(effect->object))->p100Observation();
    if(destination&&bytes)std::memcpy(destination,&value,std::min(bytes,sizeof(value)));
    return sizeof(value);
}
#endif
'''
    (output / 'src').mkdir(parents=True)
    (output / 'src/LegacyEngine.h').write_text(legacy)
    (output / 'src/Parameter100Engine.h').write_bytes(TEMPLATE.read_bytes())
    (output / 'src/VoxShift.cpp').write_text(plugin)
    shutil.copy2(parents[2], output / 'plugin.json')
    definitions = {'VOXSHIFT_EXPERIMENTAL_FORMANT': 0, 'P100_OBSERVER_EXPORT': int(observer)}
    provenance = {'schema': 'voxshift-p100-native-source-v1', 'status': 'generated_no_hosting',
                  'definition': DEFINITION, 'build_definitions': definitions,
                  'generator': record(__file__), 'template': record(TEMPLATE),
                  'geometry_contract': record(CONTRACT), 'parent_files': [record(p) for p in parents],
                  'source_files': [record(p) for p in sorted((output / 'src').rglob('*')) if p.is_file()],
                  'manifest': record(output / 'plugin.json'), 'project': str(output),
                  'source_law': 'LegacyEngine is original source with only class name changed; generated entry preserves 11 parameters/presets/meters and changes prepare latency, unknown tail, query export only.',
                  'host_loads': 0, 'audio_renders': 0, 'reference_accesses': 0}
    write_json(output / 'model-provenance.json', provenance)
    return provenance


def build_project(project, report_path=None):
    """Build a generated project with SDK Builder; produce source-complete proof.

    This is a thin target-specific integration of the existing SDK, not a
    compiler/host framework. No SDK host test or plugin load is performed.
    """
    runtime()
    project = Path(project).resolve(strict=True)
    provenance_path = project / 'model-provenance.json'
    provenance = json.loads(provenance_path.read_text())
    for item in [*provenance['source_files'], provenance['manifest'], provenance['generator'], provenance['template']]:
        if sha256(item['path']) != item['sha256']:
            raise ValueError('Generated source/provenance input changed: ' + item['path'])
    if (project / 'build').exists():
        raise FileExistsError('Build directory must be new')
    sys.path.insert(0, str(ROOT / 'scripts'))
    spec = importlib.util.spec_from_file_location('p100_sdk_build', ROOT / 'scripts/build.py')
    sdk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sdk)
    definitions = [f'{key}={value}' for key, value in sorted(provenance['build_definitions'].items())]
    arguments = [str(project), '--target', 'native', '--toolchain', 'gcc', '--native-toolchain', 'system', '--no-ui',
                 *[entry for definition in definitions for entry in ('--define', definition)]]
    suffix = '.dylib' if sys.platform == 'darwin' else '.dll' if sys.platform == 'win32' else '.so'
    binary = project / 'build/native' / ('voxshift' + suffix)
    commands = []
    with (project / 'build.log').open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
        builder = sdk.Builder(sdk.parse_args(arguments), str(project), sdk.load_manifest(str(project)))
        compile_native = builder.compile
        def tracked_compile(label, argv, output, *args, **kwargs):
            commands.append({'label': label, 'argv': list(argv), 'output': str(output)})
            return compile_native(label, argv, output, *args, **kwargs)
        builder.compile = tracked_compile
        if not builder.build_native(str(binary)):
            raise RuntimeError('SDK Builder native build failed')
    report = {'schema': 'voxshift-p100-native-build-v1', 'status': 'built_no_audio_capture',
              'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'project': str(project), 'binary': record(binary), 'manifest': record(project / 'plugin.json'),
              'source_files': [record(p) for p in sorted((project / 'src').rglob('*')) if p.is_file()],
              'framework_files': [record(ROOT / 'framework' / name) for name in
                                  ('mpc_plugin.h', 'mpc_vst2_abi.h', 'mpc_mpe.h', 'mpc_resources.h')],
              'sdk_builder': {**record(ROOT / 'scripts/build.py'), 'arguments': arguments, 'compile_commands': commands},
              'dsp_lab': runtime(), 'build_definitions': definitions,
              'model_provenance': record(provenance_path), 'definition': provenance['definition'],
              'observer_export': bool(provenance['build_definitions']['P100_OBSERVER_EXPORT']),
              'production_or_installed_artifact_changed': False, 'host_loads': 0, 'audio_renders': 0}
    write_json(Path(report_path) if report_path else project / 'build-provenance.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--source-project', type=Path, default=DEFAULT_SOURCE)
    parser.add_argument('--without-observer', action='store_true')
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    generated = generate_project(args.project, source_project=args.source_project, observer=not args.without_observer)
    result = build_project(args.project, args.report) if args.build else generated
    print(json.dumps({'status': result['status'], 'project': result['project'],
                      'binary': result.get('binary'), 'host_loads': 0, 'audio_renders': 0}))


if __name__ == '__main__':
    main()
