"""Extend only the isolated observer's accepted null-control reporting.

Preserves the frozen component/composition source plan and its observer. No
compiler, renderer or private data is used. The engine header is unchanged.
"""
from pathlib import Path
import json
import sys

from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
PLAN_SHA = 'c31b3a162ec1b5b4988884cfacec76d470af33cc5b5bc87df3bd24423ae2a5aa'


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def build(original):
    old = '        require(initial.mode==0&&initial.drive==0.&&initial.mix==1.&&!initial.link&&!initial.bypass,"Source-clock diagnostic requires Transpose Drive0 Mix100 Linkoff Bypassoff");'
    new = '        require(initial.mode==0&&initial.drive==0.&&!initial.link&&(initial.mix==0.||initial.mix==1.),"Phase-source diagnostic requires Transpose Drive0 Linkoff and Mix0 or Mix100");'
    if original.count(old) != 1:
        raise ValueError('Exactly one inherited accepted-control guard is required')
    text = original.replace(old, new, 1)
    old = r'<<",\"mix\":"<<initial.mix<<",\"bypass\":false}"'
    new = r'<<",\"mix\":"<<initial.mix<<",\"bypass\":"<<(initial.bypass?"true":"false")<<"}"'
    if text.count(old) != 1:
        raise ValueError('Exactly one actual-Bypass metadata field is required')
    return text.replace(old, new, 1)


def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError('Use the declared interpreter with -I -B')
    path = HERE / 'source-plan.json'
    if sha256(path) != PLAN_SHA:
        raise ValueError('Frozen composition plan changed')
    plan = json.loads(path.read_text())
    for key in ('candidate', 'observer'):
        if identity(plan[key]['path']) != plan[key]:
            raise ValueError('Frozen composition source changed')
    output = HERE / 'observer64-contracts.cpp'
    target = HERE / 'contract-observer-plan.json'
    if output.exists() or target.exists():
        raise ValueError('New observer and plan paths must be unused')
    output.write_text(build(Path(plan['observer']['path']).read_text()))
    write_json(target, dict(schema='voxshift-phase-source64-contract-observer-v1',
        status='prepared_not_compiled_or_rendered', recipe=identity(__file__),
        composition_plan=identity(path), unchanged_engine=plan['candidate'],
        inherited_observer=plan['observer'], observer=identity(output),
        changes=['Allow the existing Mix0 and Bypass null controls in the test observer',
            'Report the actual accepted Bypass value rather than a fixed false'],
        unchanged=['Engine source/DSP, original169 columns, phase/source read reconstruction',
            'Clock sidecar schema31, all original phase/settings/parameter mappings'],
        no_source_plan_overwrite=True, no_build_or_capture=True))
    print(json.dumps(identity(target)))


if __name__ == '__main__':
    main()
