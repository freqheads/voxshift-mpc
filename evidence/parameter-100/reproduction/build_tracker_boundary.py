"""Snapshot/build the measured C011 tracker correction through the SDK helper."""
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100_native import build_project, record, replace_once, runtime
from dsp_lab.provenance import write_json


def main():
    runtime()
    project = Path('/private/tmp/voxshift-p100-models/C011-tracker/project')
    parent = Path('/private/tmp/voxshift-p100-models/C043/project')
    source = ROOT / 'plugins/VoxShift'
    if project.exists():
        raise FileExistsError(project)
    before = (parent / 'src/VoiceEngine.h').read_text()
    expected = replace_once(before, 'std::min(250,int(sr_/(decimation_*65)))',
                            'std::min(250,int(std::ceil(sr_/(decimation_*65)))+1)')
    after = (source / 'src/VoiceEngine.h').read_text()
    if expected != after.replace('        // Include the 65 Hz threshold crossing and its parabolic neighbour.\n', ''):
        raise ValueError('Only the independently tested tracker boundary/comment may differ from C043')
    for name in ('src/VoxShift.cpp', 'plugin.json'):
        if (parent / name).read_bytes() != (source / name).read_bytes():
            raise ValueError('Unchanged entry/manifest required')
    (project / 'src').mkdir(parents=True)
    for name in ('src/VoiceEngine.h', 'src/VoxShift.cpp', 'plugin.json'):
        shutil.copy2(source / name, project / name)
    definition = {'candidate_id': 'C011-tracker', 'algorithm': 'C043-STFT-with-65Hz-tracker-boundary-correction',
                  'source_law': 'Only ceil+1 tracker maximum-lag expression and comment differ from C043; original transparent neutral and all control laws retained.',
                  'robot_target_midi_A440': 60, 'tracker_search_minimum_hz': 65,
                  'scope_limit': 'Does not change C010 experimental grain eligibility bounds or qualify either grain endpoint.'}
    write_json(project / 'model-provenance.json', {
        'schema': 'voxshift-p100-native-source-v1', 'status': 'generated_no_hosting',
        'definition': definition, 'project': str(project), 'build_definitions': {'P100_OBSERVER_EXPORT': 0},
        'generator': record(__file__), 'template': record(source / 'src/VoiceEngine.h'),
        'parent_build_report': record(ROOT / 'evidence/parameter-100/agent043-build.json'),
        'parent_files': [record(parent / name) for name in ('src/VoiceEngine.h', 'src/VoxShift.cpp', 'plugin.json')],
        'source_files': [record(path) for path in sorted((project / 'src').iterdir())],
        'manifest': record(project / 'plugin.json'), 'host_loads': 0, 'audio_renders': 0})
    report = build_project(project, ROOT / 'evidence/parameter-100/agent011-tracker-build.json')
    print(json.dumps({'status': report['status'], 'binary': report['binary']}))


if __name__ == '__main__':
    main()
