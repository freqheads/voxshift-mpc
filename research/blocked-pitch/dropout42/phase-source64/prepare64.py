"""Compose two independently reviewed VoxShift interventions; text only.

No renderer, compiler, private audio, player key or dependency acquisition is
used. DSP Lab supplies provenance. The two source recipes remain immutable.
"""
from pathlib import Path
import difflib
import importlib.util
import json
import sys

from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
DROP = HERE.parent
ROOT = DROP.parents[2]
BIRTH = DROP / 'birth-c1-phase61'
SOURCE = DROP / 'source-clock-current63'
EXPECTED_BIRTH = '1161e91a1615241011f77173685a2a479f992f446aaebe6fe60459aee88325ff'
EXPECTED_SOURCE = 'a8b91bd459071130ad07ed8d4bcaeb3454bf515f134938ab5c9fb696740d5b57'


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def bound_plan(directory, expected):
    path = directory / 'source-plan.json'
    if sha256(path) != expected:
        raise ValueError('The independently reviewed component plan changed')
    plan = json.loads(path.read_text())
    for name in ('baseline', 'candidate', 'generator'):
        value = plan[name]
        if identity(value['path']) != value:
            raise ValueError('Bound component source changed: ' + name)
    return plan


def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError('Use the declared interpreter with -I -B')
    birth = bound_plan(BIRTH, EXPECTED_BIRTH)
    source = bound_plan(SOURCE, EXPECTED_SOURCE)
    if any(birth['baseline'][key] != source['baseline'][key] for key in ('sha256', 'bytes')):
        raise ValueError('Both components must start from the same current2cd')
    spec = importlib.util.spec_from_file_location('phase_source64_birth_recipe', birth['generator']['path'])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # Reuse the exact reviewed plugin-specific edits. Change only their input
    # hash guard to the separately reviewed source-clock derivative; its own
    # reverse-text proof must recover that complete derivative exactly.
    module.BASE = source['candidate']['sha256']
    original = Path(source['candidate']['path']).read_text()
    combined, sites = module.build(original)
    target = HERE / 'src/LowLatencyVoiceEngine.h'
    target.parent.mkdir(parents=True, exist_ok=False)
    target.write_text(combined)
    observer = Path(source['observer']['path'])
    text = observer.read_text()
    old = '            const double offset=target&&e.settings_.stabilizeTargetPhase?g.targetPhaseOffset:g.phaseOffset;'
    if text.count(old) != 1:
        raise ValueError('Exactly one source-aware observer offset site is required')
    text = text.replace(old, '''#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
            const double offset=target?g.targetPhaseOffset:g.phaseOffset;
#else
''' + old + '\n#endif', 1)
    guard = '''#if !defined(VOXSHIFT_TEST_BIRTH_C1_PHASE61) || (VOXSHIFT_TEST_BIRTH_C1_PHASE61 != 0 && VOXSHIFT_TEST_BIRTH_C1_PHASE61 != 1)
#error Combined_observer_requires_explicit_birth_phase0_or1
#endif
'''
    text = guard + text
    observer_out = HERE / 'observer64.cpp'
    observer_out.write_text(text)
    patch = HERE / 'composition.patch'
    patch.write_text(''.join(difflib.unified_diff(original.splitlines(True), combined.splitlines(True),
        fromfile='source-clock63/LowLatencyVoiceEngine.h', tofile='phase-source64/LowLatencyVoiceEngine.h')))
    plan = dict(schema='voxshift-phase-source64-text-composition-v1', status='prepared_not_compiled_or_rendered',
        recipe=identity(__file__), baseline=birth['baseline'], candidate=identity(target),
        observer=identity(observer_out), inherited_observer=identity(observer), patch=identity(patch),
        component_plans=[identity(BIRTH / 'source-plan.json'), identity(SOURCE / 'source-plan.json')],
        component_recipes=[birth['generator'], source['generator']], exact_reversal_to_source63=True,
        birth_edit_sites=sites, selectors={'birth': 'VOXSHIFT_TEST_BIRTH_C1_PHASE61',
            'source': 'VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK'}, defaults=[0, 0],
        proposed_roles=[[0, 0], [1, 0], [0, 1], [1, 1]],
        invariant_scope=['Tracker/admission/70-15k analysis and raw inputs',
            'Controls/global carriers/capture geometry/schedule and table bytes',
            'Original gain/voicing laws, released56 rule and output chain'],
        dependent_scope=['Source reads, correlation/reference/gain and innovation when source clock is enabled',
            'Target offsets/raw reads/outModel when birth phase is enabled',
            'Periodic/wet/output and detached phase metadata as implied by each role'],
        observer_policy='Actual generation source carrier and target offset each enter once; original169 columns and source63 direct clock sidecar retained. Birth selector comes from frozen build argv; no new sidecar schema is claimed.',
        prohibited=['Execution before separate reviewed bounded plan', 'Private audio/key access in this preparation',
            'Production/default/runtime-pin or device changes', 'Claiming an audible pulsing fix from text composition'])
    write_json(HERE / 'source-plan.json', plan)
    print(json.dumps(identity(HERE / 'source-plan.json')))


if __name__ == '__main__':
    main()
