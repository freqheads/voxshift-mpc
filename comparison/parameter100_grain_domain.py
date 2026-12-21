#!/usr/bin/env python3
"""Build isolated C010-r2: C010 pulse law with an accepted-estimate margin.

No hosting, audio, reference access, source retuning or production edits.
The existing native helper owns SDK Builder integration and provenance hashes.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import shutil

from dsp_lab.provenance import sha256, write_json

try:
    from . import parameter100_native as builder
    from . import parameter100_pulse as pulse
except ImportError:
    import parameter100_native as builder
    import parameter100_pulse as pulse

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'comparison/native_templates/Parameter100QualifiedPulseEngine.h'
PARENT_REPORT = ROOT / 'evidence/parameter-100/agent010-build.json'
TRACKER_REPORT = ROOT / 'evidence/parameter-100/agent011-tracker-build.json'
PARENT_BINARY_SHA = 'af4357d504b8a1f3f5e503649cbbb55ee774e1a1334448f5040463886b10ace4'
TRACKER_BINARY_SHA = 'adfe5b1fc3c09027dde6115e9957209a8436a7ab6889d1c50e01e6965fb8b1ec'
DEFINITION = copy.deepcopy(pulse.DEFINITION)
DEFINITION.update({
    'revision': 'C010-r2',
    'source_law': 'Original C010 source with only C011 ceil+1 tracker search, Robot MIDI 72->60, and accepted grain-estimate domain/bounds changed.',
    'qualified_domain': {'rate_hz': [8000, 192000], 'analysis_hz': [60, 1100],
                         'P': [.5, 2.], 'F': [.5, 2.], 'mode': 'Transpose', 'link': False},
    'target_fixture_frequency_hz': [65, 1000],
    'estimate_domain_policy': 'Internal accepted tracker estimate [60,1100] Hz is engineering margin; it makes no true-audio detection or continuous-frequency qualification claim.',
    'tracker_search_minimum_hz': 65,
    'tracker_search_policy': 'min(250,ceil(sr/(decimation*65))+1); original tracker search target remains 65 Hz',
    'robot_target_midi_A440': 60,
    'support_bound_samples': '2*sample_rate/60',
    'maximum_anchor_age_samples': 'sample_rate/60+1',
    'minimum_delay_bound': 'D>=2*sample_rate/60+1+4',
    'source_excursion_bound': 'abs(q-t)<=2*sample_rate/60+1',
    'minimum_history_samples': 'ceil(D+2*sample_rate/60+1+4)+1',
    'maximum_analysis_increment': '1100/8000=.1375',
    'maximum_synthesis_increment': '2*1100/8000=.275',
    'persistent_generation_grain_capacity_bound': 'ceil((D+2*sample_rate/60+1)/(sample_rate/(2*1100)))+4',
    'epoch_queue_policy': 'Only current synthesis-center anchors are queried; at most the newest analysis epoch can be later than that center, so the preceding epoch is retained. No history-horizon retention claim.',
    'capacity_limit': '1024-grain bound covers a persistent generation; arbitrarily fast forced generation toggles can add seeds and are not qualified.',
    'fallback': 'C011-corrected original own-source STFT for acquisition, unvoiced, unsupported modes/control ratios/rates or actual accepted tracker estimate outside [60,1100] Hz',
})


def _verify(records):
    for record in records:
        if sha256(record['path']) != record['sha256']:
            raise ValueError('Source/provenance input changed: ' + record['path'])


def _build_inputs(report_path, candidate, binary_sha):
    report_path = Path(report_path).resolve(strict=True)
    report = json.loads(report_path.read_text())
    if report['definition']['candidate_id'] != candidate or report['binary']['sha256'] != binary_sha:
        raise ValueError('Unexpected source-attested parent build: ' + candidate)
    if report['dsp_lab']['source_commit'] != builder.DSP_LAB_COMMIT:
        raise ValueError('Unexpected parent DSP Lab pin')
    records = [builder.record(report_path), report['binary'], report['manifest'],
               report['model_provenance'], *report['source_files'], *report['framework_files'],
               {key: report['sdk_builder'][key] for key in ('path', 'sha256')}]
    _verify(records)
    return report, records


def generate_project(output, *, parent_report=PARENT_REPORT, tracker_report=TRACKER_REPORT):
    """Create a fresh three-source project; identify binaries without loading them."""
    builder.runtime()
    output = Path(output).resolve()
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    original, original_inputs = _build_inputs(parent_report, 'C010', PARENT_BINARY_SHA)
    tracker, tracker_inputs = _build_inputs(tracker_report, 'C011-tracker', TRACKER_BINARY_SHA)
    old = json.loads(Path(original['model_provenance']['path']).read_text())
    chain_inputs = [old[key] for key in ('generator', 'template', 'geometry_contract',
                                        'parent_build_report', 'parent_model_provenance',
                                        'parent_generator', 'parent_template', 'builder_helper')]
    chain_inputs += old['parent_files']
    _verify(chain_inputs)
    source = Path(original['project'])
    legacy_path = source / 'src/LegacyEngine.h'
    legacy = legacy_path.read_text()
    legacy = builder.replace_once(legacy,
        '        const int hi=std::min(250,int(sr_/(decimation_*65))),lo=',
        '        // Include the 65 Hz threshold crossing and its parabolic neighbour.\n'
        '        const int hi=std::min(250,int(std::ceil(sr_/(decimation_*65)))+1),lo=')
    legacy = builder.replace_once(legacy,
        '        if(tracker_.voiced&&c.mode){float note=69+12*std::log2(tracker_.hz/440);shift+=(c.mode==1?std::round(note):72)-note;}',
        '        // Robot holds MIDI 60 (middle C), then applies the Pitch offset.\n'
        '        if(tracker_.voiced&&c.mode){float note=69+12*std::log2(tracker_.hz/440);shift+=(c.mode==1?std::round(note):60)-note;}')
    verified_tracker = next(Path(item['path']) for item in tracker['source_files']
                            if Path(item['path']).name == 'VoiceEngine.h')
    production = ROOT / 'plugins/VoxShift/src/VoiceEngine.h'
    if production.read_bytes() != verified_tracker.read_bytes():
        raise ValueError('Current production differs from source-attested C011')
    expected = builder.replace_once(verified_tracker.read_text(), 'class Engine {', 'class LegacyEngine {')
    if legacy != expected:
        raise ValueError('Two authorized LegacyEngine edits differ from verified C011')
    source_inputs = [*original_inputs, *tracker_inputs, *chain_inputs, builder.record(production)]
    (output / 'src').mkdir(parents=True)
    for item in original['source_files']:
        destination = output / 'src' / Path(item['path']).relative_to(source / 'src')
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item['path'], destination)
    shutil.copy2(original['manifest']['path'], output / 'plugin.json')
    (output / 'src/LegacyEngine.h').write_text(legacy)
    (output / 'src/Parameter100Engine.h').write_bytes(TEMPLATE.read_bytes())
    provenance = {
        'schema': 'voxshift-p100-native-source-v1', 'status': 'generated_no_hosting',
        'definition': DEFINITION, 'build_definitions': old['build_definitions'],
        'generator': builder.record(__file__), 'template': builder.record(TEMPLATE),
        'geometry_contract': old['geometry_contract'],
        'parent_files': source_inputs, 'parent_build_report': builder.record(parent_report),
        'tracker_build_report': builder.record(tracker_report),
        'builder_helper': builder.record(builder.__file__),
        'source_files': [builder.record(p) for p in sorted((output / 'src').rglob('*')) if p.is_file()],
        'manifest': builder.record(output / 'plugin.json'), 'project': str(output),
        'source_law': DEFINITION['source_law'],
        'legacy_equals_current_verified_C011_except_class_name': True,
        'entry_and_manifest_byte_identical_to_original_C010': True,
        'host_loads': 0, 'audio_renders': 0, 'reference_accesses': 0,
    }
    _verify(source_inputs)
    write_json(output / 'model-provenance.json', provenance)
    return provenance


def build_project(project, report_path=None):
    """Use unchanged SDK Builder wrapper; verify complete derivation before/after."""
    project = Path(project).resolve(strict=True)
    provenance = json.loads((project / 'model-provenance.json').read_text())
    inputs = [*provenance['parent_files'], provenance['geometry_contract'], provenance['builder_helper']]
    _verify(inputs)
    report = builder.build_project(project, report_path)
    _verify(inputs)
    report.update({'grain_domain_generator': builder.record(__file__),
                   'grain_domain_template': builder.record(TEMPLATE),
                   'parent_build_report': provenance['parent_build_report'],
                   'tracker_build_report': provenance['tracker_build_report'],
                   'builder_helper': provenance['builder_helper'],
                   'derivation_input_records_verified_before_after': len(inputs)})
    write_json(Path(report_path) if report_path else project / 'build-provenance.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = generate_project(args.project)
    if args.build:
        result = build_project(args.project, args.report)
    print(json.dumps({'status': result['status'], 'project': result['project'],
                      'binary': result.get('binary'), 'host_loads': 0, 'audio_renders': 0}))


if __name__ == '__main__':
    main()
