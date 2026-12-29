"""Consumer-only floor72 configuration of the unchanged engine71 runner.

All roles use tracker71 ON.  Only the copied rendering header and its floor72
selector differ.  DSP Lab transport/workspaces and engine71.execute are reused;
the adapter adds threshold metadata, actual branch checks and parent hashes.
Preparing a plan performs no compilation or audio capture.
"""
from pathlib import Path
import argparse
import copy
import importlib.util
import json
import shutil
import sys

import numpy as np
from dsp_lab.hosts import render_float32 as shared_render_float32
from dsp_lab.provenance import sha256, toolchain, write_json as shared_write_json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OWN = ROOT / 'evidence/adaptive72'
RUNNER = ROOT / 'research/adaptive71/engine71.py'
RUNNER_SHA = 'ceb705d348f09bd06b5c1316b12326870bab4a3c322e6ef44de316f5fb9f4ca6'
PARENT_PLAN = ROOT / 'evidence/adaptive71/engine-plan01/plan.json'
PARENT_PLAN_SHA = 'b2a4c085dfdfff800e0a23b5ae62b11537941e6f8ebd0d3ae2d7ac4a5d6d0640'
PARENT_RESULT = ROOT / 'evidence/adaptive71/engine-run01/result.json'
PARENT_RESULT_SHA = '1aedf4a06d788bc60a11adfa3af4b050959f63e9fc0534b731f657849d30bb77'
SOURCE_PLAN_SHA = 'cc9ec72927e2a30bc89d55b31ae8eef887a72133bfddaa370cc27b9938772a7d'
ENGINE_BASE = 'eae77c548c5c4c4675f9be63e9fbe2bf039c47b89435d5dc980645d8e62c5440'
ENGINE_CANDIDATE = '263cbf7f67d47507b7417445593971ad8c1230202cc8de07d91094371e1571ff'
MACRO = 'VOXSHIFT_RESEARCH_RENDER_FLOOR_HYSTERESIS'
TRACKER_MACRO = 'VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS'
PAYLOAD_KEYS = ('complete_PCM_sha256', 'all169_sha256', 'current_tables_sha256',
                'current_tables_bytes', 'raw_sidecar_sha256', 'raw_sidecar_bytes')


def need(value, message):
    if not value:
        raise ValueError(message)


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def runner():
    need(sha256(RUNNER) == RUNNER_SHA, 'Unchanged reviewed engine71 runner required')
    spec = importlib.util.spec_from_file_location('adaptive72_reused_engine71', RUNNER)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def observer_source(e71):
    """Add suspended threshold metadata; retain every169 expression/tick byte."""
    need(sha256(e71.OBSERVER) == e71.OBSERVER_SHA, 'Original observer69 changed')
    original = e71.OBSERVER.read_text()
    source = original
    def replace(old, new):
        nonlocal source
        need(source.count(old) == 1, 'Expected one observer72 metadata site: ' + old)
        source = source.replace(old, new, 1)
    replace('        const auto preloopFp=fp();',
        '#if VOXSHIFT_RESEARCH_RENDER_FLOOR_HYSTERESIS\n'
        '        const double actualPreparedRelease72=engine->renderReleasePitchHz();\n'
        '#else\n'
        '        const double actualPreparedRelease72=settings.minimumRenderPitchHz;\n'
        '#endif\n'
        '        const auto preloopFp=fp();')
    replace('        meta<<"{\\"schema\\":\\"voxshift-clean-entry56-trace-v1\\",\\"rate\\":"<<rate',
        '        meta<<"{\\"schema\\":\\"voxshift-clean-entry56-trace-v1\\",\\"render_floor_hysteresis_selector\\":"<<VOXSHIFT_RESEARCH_RENDER_FLOOR_HYSTERESIS\n'
        '            <<",\\"tracker71_selector\\":"<<VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS\n'
        '            <<",\\"configured_render_entry_hz\\":"<<settings.minimumRenderPitchHz\n'
        '            <<",\\"actual_prepared_render_release_hz\\":"<<actualPreparedRelease72\n'
        '            <<",\\"rate\\":"<<rate')
    need([line for line in source.splitlines() if line.startswith(' X(')] ==
         [line for line in original.splitlines() if line.startswith(' X(')], 'Original169 expressions changed')
    tick = '                engine->tick(source[2*frame],source[2*frame+1],output[2*frame],output[2*frame+1],current);'
    need(source.count(tick) == original.count(tick) == 1, 'Original actual PCM tick changed')
    return '// Generated metadata-only floor72 adapter by research/adaptive72/engine72.py.\n' + source


def protected_columns(e71, columns):
    # Identical tracker71 ON is upstream of both floor roles.  Model-carrier
    # source_hz is deliberately absent: floor resets may change its smoothing.
    end = columns.index('selected_hz')
    names = set(columns[:end + 1]) - {'source_hz'}
    names.update(e71.protected_columns(columns))
    names.update(('render_minimum_hz', 'render_evidence_hz', 'render_confirmed',
                  'yin_selected_integer_lag', 'selection_period_samples', 'selected_period_samples'))
    return [name for name in columns if name in names]


def parent_bindings(e71):
    need(sha256(PARENT_PLAN) == PARENT_PLAN_SHA and sha256(PARENT_RESULT) == PARENT_RESULT_SHA,
         'Sealed parent71 plan/result changed')
    result = json.loads(PARENT_RESULT.read_text())
    need(result['passed'] and result['captures_completed'] == 224 and len(result['cases']) == 56,
         'Complete parent71 protocol screen required')
    rows = []
    for pointer in result['cases']:
        need(identity(pointer['case_file']) == pointer['case_identity'], 'Sealed parent71 case changed')
        case = json.loads(Path(pointer['case_file']).read_text())
        role = next(row for row in case['roles'] if row['role'] == 'ON-TRACE1')
        rows.append(dict(id=pointer['id'], FP=pointer['FP'], case=pointer['case_identity'],
                         expected={key: role[key] for key in PAYLOAD_KEYS}))
    need(len({(row['id'], row['FP']) for row in rows}) == 56, 'Unique parent56 cells required')
    return rows


def prepare(args):
    e71 = runner()
    need(toolchain()['source_commit'] == e71.TOOLS, 'Immutable tools316 required')
    need(sha256(HERE / 'source-plan.json') == SOURCE_PLAN_SHA, 'Reviewed floor72 source plan changed')
    need(sha256(ROOT / e71.SOURCE / 'LowLatencyVoiceEngine.h') == ENGINE_BASE
         and sha256(HERE / 'src/LowLatencyVoiceEngine.h') == ENGINE_CANDIDATE
         and sha256(ROOT / 'research/adaptive71/src/AdaptiveVoiceTracker.h') == e71.CANDIDATE,
         'Reviewed rendering/tracker sources changed')
    parent = parent_bindings(e71)
    old, fixtures, _, infrastructure = e71.modules()
    p = copy.deepcopy(json.loads(PARENT_PLAN.read_text()))
    need(infrastructure['inv'].inventory(Path(p['include'])) == p['header_inventory'], 'Runtime58 inventory changed')
    for spec, recipe in zip(e71.selected_specs(fixtures), p['fixtures']):
        need(fixtures.generate(spec)[2] == recipe, 'Original28 fixture recipe changed')
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(), 'Fresh floor72 plan directory required')
    observer = HERE / 'observer72.cpp'
    generated = observer_source(e71)
    if observer.exists():
        need(observer.read_text() == generated, 'Existing observer72 differs from metadata-only derivation')
    else:
        observer.write_text(generated)
    out.mkdir(parents=True)
    projects = {}
    for name in ('baseline', 'candidate'):
        target = out / 'freeze' / name
        shutil.copytree(ROOT / e71.SOURCE, target)
        shutil.copyfile(ROOT / 'research/adaptive71/src/AdaptiveVoiceTracker.h', target / 'AdaptiveVoiceTracker.h')
        if name == 'candidate':
            shutil.copyfile(HERE / 'src/LowLatencyVoiceEngine.h', target / 'LowLatencyVoiceEngine.h')
        projects[name] = dict(source=str(target), inventory=infrastructure['inv'].inventory(target))
    before, after = (projects[name]['inventory'] for name in ('baseline', 'candidate'))
    need(before == p['projects']['candidate']['inventory'], 'Baseline72 must inventory-match parent71 candidate')
    need(set(before) == set(after) and [key for key in before if before[key] != after[key]] == ['LowLatencyVoiceEngine.h'],
         'Only the isolated renderer header may differ')
    paths = [Path(row['path']) for row in p['inputs']]
    paths += [Path(__file__), HERE / 'source-plan.json', HERE / 'HYPOTHESIS.md',
              HERE / 'LowLatencyVoiceEngine.h.patch', HERE / 'src/LowLatencyVoiceEngine.h', observer,
              PARENT_PLAN, PARENT_RESULT, *[Path(row['case']['path']) for row in parent]]
    paths = list(dict.fromkeys(paths))
    p.update(schema='voxshift-adaptive72-render-floor-plan-v1', status='prepared_no_compile_or_capture',
        adapter_recipe=identity(__file__), reused_runner=identity(RUNNER),
        recipe=identity(RUNNER), inputs=[identity(path) for path in paths], projects=projects,
        flags=[*p['flags'], '-D' + TRACKER_MACRO + '=1'], observer=identity(observer),
        protected_columns=protected_columns(e71, p['columns']), parent71_ON_bindings=parent,
        parent71_baseline_policy='Every literal72 fullPCM/all169/tables/rawsidecar must exactly match sealed parent71 ONTRACE1 for the same case/FP before interpretation; metadata additions excluded.',
        source_roles='Every role uses identical tracker71 ON. Literal uses maintained engine; floorOFF/ON use the isolated72 engine.',
        selector=MACRO,
        observer_derivation=dict(base=identity(e71.OBSERVER), generator=identity(__file__),
            original169_expressions_identical=True, original_PCM_tick_identical=True,
            changes='Suspended actual prepared release getter (ON), configured entry for OFF/literal, and selector metadata only.'),
        policy=dict(literal_OFF='Whole completePCM/all169/currenttables/rawJSONL exact perFP before OFF interpretation.',
            ON_TRACE='ONTRACE0/1 completePCM exact before candidate interpretation.',
            hard='Inherited finite/setup/FP/safety gates plus exact current-evidence eligibility reconstruction using actual producer release getter, not Python exp2.',
            raw169='Identical tracker71 ON requires all raw provider, confidence, confirmed/provisional/selected/selection/evidence fields and clocks/reference exact; source_hz model carrier may change.',
            legacy_earliest='All roles intentionally use tracker71 ON, so original earliest comparison false is expected where reranked. Producer markers retained, never asserted zero.',
            entry_vs_release='Below configured entry after legitimate entry is allowed until actual prepared release; current confirmation remains mandatory. Entry observations are descriptive.',
            quality='Measure actual eligibility/model withdrawals and descriptive complete streams/events/levels without overriding failed tracker71 quality/response gates.',
            inherited_tracker_joint_gate='All failed tracker71 joint/response outcomes stay failed; this floor screen cannot replace or relax them.'),
        metrics='Unchanged metrics68.summarize + inherited entry observations + floor72 actual-decision policy/withdrawal counters.',
        later_unrun_gates=['Entry/release equality and nextafter arithmetic seams', 'Eligible110 to below-release true change',
            'Invalid selector/scope rejection and omitted/OFF full-TU projection', 'Independent fullcurve/choseneligibility/rerank proof',
            'All45boundary69controls/modes', 'Naturalvocal/listening/pulsing', 'Native/VST3/MPC loading',
            'CallbackCPU/deadlines/concurrentproject', 'Productionpromotion'])
    shutil.copyfile(__file__, out / 'engine72.used.py')
    shared_write_json(out / 'plan.json', p)
    print(json.dumps(identity(out / 'plan.json')))


def execute(args):
    e71 = runner()
    p = json.loads(args.plan.read_text())
    need(sha256(args.plan) == args.reviewed_plan_sha and p['adapter_recipe'] == identity(__file__)
         and p['schema'] == 'voxshift-adaptive72-render-floor-plan-v1' and p['selector'] == MACRO,
         'Exact reviewed floor72 adapter/plan required')
    parent = {(row['FP'], row['id']): row for row in p['parent71_ON_bindings']}
    recipes = {row['id']: row for row in p['fixtures']}
    old = e71.modules()[0]
    context = dict(active=None, metadata=None, parent=None)
    adapter_checks = []
    original_summary = e71.render_boundary_summary

    def require(value, label, **details):
        adapter_checks.append(dict(passed=bool(value), label=label, **details))
        need(value, label + ': ' + json.dumps(details, sort_keys=True))

    def write72(path, data):
        # Tag the report from its first write.  Keep the runner's schema honest
        # and expose the explicit active-capture context without stack tricks.
        if Path(path).name == 'result.json' and 'captures_started' in data:
            context['active'] = data.get('active_capture')
            data.update(schema='voxshift-adaptive72-render-floor-result-v1',
                reused_runner_schema='voxshift-adaptive71-first-engine-result-v1',
                adapter_recipe=p['adapter_recipe'], reused_runner=p['reused_runner'],
                adapter72_checks=adapter_checks,
                all_roles_tracker71_ON=True, listening_fix_claimed=False)
        if 'roles' in data and data['roles'] and context['active'] is not None:
            data.update(schema='voxshift-adaptive72-render-floor-case-v1')
            row = data['roles'][-1]
            active = context['active']
            if data['id'] == active['id'] and data['FP'] == active['FP'] and row['role'] == active['role']:
                row['adapter72_metadata_checks_passed'] = context['metadata'] is not None
                if context['parent'] is not None:
                    row['parent71_ON_baseline_exact'] = context['parent']
        shared_write_json(path, data)

    def render72(argv, audio, **kwargs):
        # The maintained transport runs unchanged.  Read its freshly produced
        # metadata only after completion and before any trace interpretation.
        context.update(metadata=None, parent=None)
        active = context['active']
        require(active is not None and Path(argv[0]).name == active['FP'] + '-' + active['role'],
                'Explicit capture role matches reused runner launch')
        output = shared_render_float32(argv, audio, **kwargs)
        metadata = json.loads(Path(argv[4]).read_text())
        selector = int(active['role'].startswith('ON-'))
        entry = metadata['configured_render_entry_hz']
        release = metadata['actual_prepared_render_release_hz']
        require(metadata['render_floor_hysteresis_selector'] == selector and metadata['tracker71_selector'] == 1
            and entry == 110 and np.isfinite(release) and (0 < release < entry if selector else release == entry),
            'Actual producer entry/release/selector metadata valid', **active)
        context['metadata'] = metadata
        if active['role'] == 'literal-TRACE1':
            require(old.digest(audio, '<f4') == recipes[active['id']]['source_Float32_sha256'],
                    'Parent comparison uses exact frozen input', **active)
            trace = Path(argv[3]); tables = Path(str(trace) + '.tables56')
            sidecar = Path(str(trace) + '.trough68.jsonl')
            actual = dict(complete_PCM_sha256=old.digest(output, '<f4'),
                all169_sha256=sha256(trace), current_tables_sha256=sha256(tables), current_tables_bytes=tables.stat().st_size,
                raw_sidecar_sha256=sha256(sidecar), raw_sidecar_bytes=sidecar.stat().st_size)
            bound = parent[(active['FP'], active['id'])]
            require(actual == bound['expected'], 'Literal72 matches sealed parent71 ON full payloads', **active)
            context['parent'] = dict(passed=True, expected_role='ON-TRACE1', parent_case=bound['case'], **actual)
        return output

    def summary72(trace, columns, truth):
        metadata = context['metadata']
        require(metadata is not None, 'Fresh producer metadata precedes threshold interpretation')
        ix = {name: i for i, name in enumerate(columns)}
        c = lambda name: np.asarray(trace[:, ix[name]])
        eligible = c('render_eligible') == 1.
        previous = np.r_[False, eligible[:-1]]  # Positive-entry reset is in observer69, before frame0.
        entry, release = metadata['configured_render_entry_hz'], metadata['actual_prepared_render_release_hz']
        selector = metadata['render_floor_hysteresis_selector']
        require(np.all(c('render_minimum_hz') == entry), 'Original route reports configured entry threshold',
                **context['active'])
        threshold = np.where(previous, release, entry) if selector else np.full(len(trace), entry)
        evidence = c('render_evidence_hz')
        current_confirmed = c('render_confirmed') == 1.
        expected = current_confirmed & np.isfinite(evidence) & (evidence >= threshold) & (evidence <= 1000.)
        mismatch = eligible != expected
        require(not np.any(mismatch), 'Actual eligibility exactly follows current-evidence entry/release branch',
                mismatch_frames=int(np.count_nonzero(mismatch)), **context['active'])
        confirmation_without_current = eligible & ((c('confirmed_available') != 1.) | (c('pitch_provisional') != 0.)
            | (c('pitch_ready') != 1.) | (c('pitch_voiced') != 1.) | ~current_confirmed)
        require(not np.any(confirmation_without_current), 'Eligible always has current ready voiced confirmed nonprovisional evidence',
                mismatch_frames=int(np.count_nonzero(confirmation_without_current)), **context['active'])
        inherited = original_summary(trace, columns, truth)
        inherited.pop('render_floor_changed')
        inherited.update(field_name_semantics='Every inherited floor key compares configured ENTRY route.minimumPitchHz, not hysteretic decision threshold.',
                         below_entry_is_policy_violation=False)
        count = lambda mask: int(np.count_nonzero(mask))
        first = lambda mask: [int(n) for n in np.flatnonzero(mask)[:12]]
        retained = eligible & previous & (evidence < entry)
        return dict(configured_entry_observations=inherited,
            floor_selector=selector, configured_entry_hz=entry, actual_prepared_release_hz=release,
            threshold_source='Producer getter at suspended boundary for ON; configured entry for OFF/literal. No Python exp2 or boundary tolerance.',
            actual_decision_policy_mismatch_frames=count(mismatch),
            eligible_without_current_confirmation_frames=count(confirmation_without_current),
            eligible_below_actual_decision_threshold_frames=count(eligible & (evidence < threshold)),
            ineligible_to_eligible_below_configured_entry_frames=count(eligible & ~previous & (evidence < entry)),
            eligible_retained_below_entry_after_previous_eligibility_frames=count(retained),
            first12_eligible_retained_below_entry_frames=first(retained),
            release_branch_selected_frames=count(previous) if selector else 0,
            entry_branch_selected_frames=count(~previous) if selector else len(trace),
            actual_policy_checks_passed=True, observation_only=True,
            current_model_activity_is_not_positive_release_weight=True, listening_fix_claimed=False,
            seam_and_true_below_release_transition_gates='UNRUN; fixed28cohort is not expanded by this adapter')

    # Configure only explicit consumer extension points in this isolated process.
    # __file__/HERE/modules and the execute function remain unchanged and bound.
    e71.OWN, e71.MACRO = OWN, MACRO
    e71.write_json, e71.render_float32, e71.render_boundary_summary = write72, render72, summary72
    e71.execute(args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='phase', required=True)
    q = sub.add_parser('prepare'); q.add_argument('--output', type=Path, required=True)
    q = sub.add_parser('execute'); q.add_argument('--plan', type=Path, required=True)
    q.add_argument('--reviewed-plan-sha', required=True); q.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode, 'Use -I -B')
    (prepare if args.phase == 'prepare' else execute)(args)


if __name__ == '__main__':
    main()
