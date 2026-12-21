#!/usr/bin/env python3
"""Snapshot/build the approved C043 Robot correction; never host or render."""
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from dsp_lab.provenance import write_json
from parameter100_native import build_project, record, runtime


def main():
    runtime()
    project = Path('/private/tmp/voxshift-p100-models/C043/project')
    if project.exists():
        raise FileExistsError(project)
    source = ROOT / 'plugins/VoxShift'
    baseline = Path('/private/tmp/voxshift-p100-baseline-project')
    before = (baseline / 'src/VoiceEngine.h').read_text()
    after = (source / 'src/VoiceEngine.h').read_text()
    anchor = 'shift+=(c.mode==1?std::round(note):72)-note;'
    replacement = 'shift+=(c.mode==1?std::round(note):60)-note;'
    comment = '        // Robot holds MIDI 60 (middle C), then applies the Pitch offset.\n'
    if before.count(anchor) != 1 or before.replace(anchor, replacement) != after.replace(comment, ''):
        raise ValueError('Only the approved Robot target/comment may differ')
    if (source / 'src/VoxShift.cpp').read_bytes() != (baseline / 'src/VoxShift.cpp').read_bytes():
        raise ValueError('Candidate entry must equal verified baseline')
    if (source / 'plugin.json').read_bytes() != (baseline / 'plugin.json').read_bytes():
        raise ValueError('Candidate manifest must equal verified baseline')
    (project / 'src').mkdir(parents=True)
    for name in ('VoiceEngine.h', 'VoxShift.cpp'):
        shutil.copy2(source / 'src' / name, project / 'src' / name)
    shutil.copy2(source / 'plugin.json', project / 'plugin.json')
    definition = {
        'candidate_id': 'C043',
        'algorithm': 'verified-baseline-STFT-only-Robot-MIDI-target-correction',
        'source_law': 'Only Robot target 72 to 60 plus explanatory comment; Transpose/Quantize and ABI/state/presets unchanged.',
        'robot_target_midi_A440': 60,
        'robot_pitch_policy': 'MIDI60 + Pitch, on voiced input; inherited unvoiced behavior',
        'root_authorization': 'Root agent explicit source/build approval in session; no fresh capture authorized by this script',
    }
    provenance = {
        'schema': 'voxshift-p100-native-source-v1', 'status': 'generated_no_hosting',
        'definition': definition, 'project': str(project),
        'build_definitions': {'P100_OBSERVER_EXPORT': 0},
        'build_definition_note': 'Macro is unused in baseline production source; supplied for existing build helper report schema only.',
        'generator': record(__file__), 'template': record(source / 'src/VoiceEngine.h'),
        'parent_build_report': record(ROOT / 'evidence/parameter-100/baseline-build.json'),
        'parent_files': [record(baseline / 'src' / name) for name in ('VoiceEngine.h', 'VoxShift.cpp')],
        'source_files': [record(p) for p in sorted((project / 'src').iterdir())],
        'manifest': record(project / 'plugin.json'),
        'host_loads': 0, 'audio_renders': 0,
    }
    write_json(project / 'model-provenance.json', provenance)
    report = build_project(project, ROOT / 'evidence/parameter-100/agent043-build.json')
    print(json.dumps({'status': report['status'], 'binary': report['binary'],
                      'host_loads': 0, 'audio_renders': 0}))


if __name__ == '__main__':
    main()
