#!/usr/bin/env python3
"""Create/build C010's source-identical export-off sibling, never host it."""
import copy
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'comparison'))
import parameter100_native as native
from dsp_lab.provenance import write_json


def main():
    native.runtime()
    report_path = ROOT/'evidence/parameter-100/agent010-build.json'
    report = json.loads(report_path.read_text())
    old = json.loads(Path(report['model_provenance']['path']).read_text())
    for item in [report['binary'], report['manifest'], report['model_provenance'],
                 *report['source_files'], old['generator'], old['template']]:
        if native.record(item['path']) != item:
            raise ValueError('C010 input changed')
    project = Path('/private/tmp/voxshift-p100-models/C010-exportoff/project')
    if project.exists():
        raise FileExistsError(project)
    (project/'src').mkdir(parents=True)
    source = Path(report['project'])
    for item in report['source_files']:
        shutil.copy2(item['path'], project/'src'/Path(item['path']).relative_to(source/'src'))
    shutil.copy2(report['manifest']['path'], project/'plugin.json')
    provenance = copy.deepcopy(old)
    provenance.update({'project': str(project), 'generator': native.record(__file__),
                       'query_build_report': native.record(report_path),
                       'query_model_provenance': report['model_provenance'],
                       'source_law': 'Every C010 DSP/entry/legacy source byte identical; only P100_OBSERVER_EXPORT=0 differs.'})
    provenance['build_definitions']['P100_OBSERVER_EXPORT'] = 0
    provenance['source_files'] = [native.record(p) for p in sorted((project/'src').rglob('*')) if p.is_file()]
    provenance['manifest'] = native.record(project/'plugin.json')
    write_json(project/'model-provenance.json', provenance)
    build = native.build_project(project, ROOT/'evidence/parameter-100/agent010-exportoff-build.json')
    print(json.dumps({'binary': build['binary'], 'plugin_loads': 0, 'audio_renders': 0}))


if __name__ == '__main__':
    main()
