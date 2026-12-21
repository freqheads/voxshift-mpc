#!/usr/bin/env python3
"""Build C010-r2's source-identical query-off sibling without loading it."""
import copy
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
import parameter100_grain_domain as domain
import parameter100_native as native
from dsp_lab.provenance import write_json


def main():
    native.runtime()
    report_path = ROOT / 'evidence/parameter-100/agent023-build.json'
    report = json.loads(report_path.read_text())
    old = json.loads(Path(report['model_provenance']['path']).read_text())
    inputs = [report['binary'], report['manifest'], report['model_provenance'],
              *report['source_files'], old['generator'], old['template']]
    domain._verify(inputs)
    project = Path('/private/tmp/voxshift-p100-models/C010-r2/project-exportoff')
    if project.exists():
        raise FileExistsError(project)
    (project / 'src').mkdir(parents=True)
    for item in report['source_files']:
        shutil.copy2(item['path'], project / 'src' / Path(item['path']).relative_to(Path(report['project']) / 'src'))
    shutil.copy2(report['manifest']['path'], project / 'plugin.json')
    provenance = copy.deepcopy(old)
    provenance.update({'project': str(project), 'generator': native.record(__file__),
                       'query_build_report': native.record(report_path),
                       'query_model_provenance': report['model_provenance'],
                       'source_law': 'C010-r2 DSP/entry/legacy/manifest byte-identical; only P100_OBSERVER_EXPORT=0 differs.'})
    provenance['build_definitions']['P100_OBSERVER_EXPORT'] = 0
    provenance['source_files'] = [native.record(p) for p in sorted((project / 'src').rglob('*')) if p.is_file()]
    provenance['manifest'] = native.record(project / 'plugin.json')
    write_json(project / 'model-provenance.json', provenance)
    built = domain.build_project(project, ROOT / 'evidence/parameter-100/agent023-exportoff-build.json')
    domain._verify(inputs)
    print(json.dumps({'binary': built['binary'], 'plugin_loads': 0, 'audio_renders': 0}))


if __name__ == '__main__':
    main()
