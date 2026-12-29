"""First complete-engine rejection screen for the frozen harmonic71 policy.

Reuse observer69, its original169 fields, metrics68.summarize and maintained
DSP Lab transport/workspace/provenance mechanisms.  This screen establishes
protocol/safety and describes signal changes; it cannot overrule the failed
tracker joint gate, establish pitch truth on recordings, or qualify production.
The legacy earliest-lag assertion is reported verbatim, never forced to pass.
"""
from pathlib import Path
import argparse
import importlib.util
import json
import resource
import shutil
import signal
import sys
import time

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OWN = ROOT / 'evidence/adaptive71'
PLAN69 = ROOT / 'evidence/adaptive69/boundary-plan02/plan.json'
PLAN69_SHA = '6640cefa53ab46f2d0c065cb99de3d6ae59aa386783e6fd4bf4d10d0ffc4d8c3'
TRACKER_PLAN = OWN / 'tracker-plan01/plan.json'
TRACKER_PLAN_SHA = '7061ff5d82780e99fdef913eba13852825bbe898c409c2c6ab7ffe35d6c00697'
TOOLS = '3160e600016fb92effabd4c3dd222598dac817c8'
RUNTIME = '58b0d3df78611089b80d910fad3a3295360c69d2'
BASE = 'd0534bc85041d82897d0b4c1d97ba974b38f9f1451b6b92e355d7e4ec0aeb6c8'
CANDIDATE = '7bf88cd08b53e2fac8832d98bb2bfe2c28fc0fac05964c506f0101973dd7c615'
MACRO = 'VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS'
RANGE_MARKER = 'VOXSHIFT_RESEARCH_YIN_RANGE_BOUNDARY'
SOURCE = Path('plugins/VoxShift/src')
OBSERVER = ROOT / 'research/adaptive69/observer69.cpp'
OBSERVER_SHA = 'c660e9640b71006a9836bfb50eb2649621cc012114c2fd4ad25fce2266f6bbe2'
SCHEMA = ROOT / 'research/adaptive68/sidecar-schema.json'
ROLES = (
    dict(id='literal-TRACE1', project='baseline', selector=0, trace=1),
    dict(id='OFF-TRACE1', project='candidate', selector=0, trace=1),
    dict(id='ON-TRACE0', project='candidate', selector=1, trace=0),
    dict(id='ON-TRACE1', project='candidate', selector=1, trace=1),
)


def need(value, message):
    if not value:
        raise ValueError(message)


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def modules():
    tracker = load(HERE / 'tracker71.py', 'engine71_existing_tracker_adapter')
    old, fixtures, _, infrastructure = tracker.modules()
    metrics = load(ROOT / 'research/adaptive68/metrics68.py', 'engine71_existing_metrics68')
    return old, fixtures, metrics, infrastructure


def selected_specs(fixtures):
    specs = [spec for spec in fixtures.SPECS if spec['cohort'] == 'original20'
             or spec['rate'] == 44100 and spec['kind'] in ('weak_to_absent', 'true_to_pure')]
    need(len(specs) == 28 and sum(s['cohort'] == 'original20' for s in specs) == 20
         and sum(s['kind'] == 'weak_to_absent' for s in specs) == 6
         and sum(s['kind'] == 'true_to_pure' for s in specs) == 2,
         'Exactly original20 plus six weak-to-absent and two true-to-pure44.1k cases required')
    return specs


def protected_columns(columns):
    # Raw provider confidence remains invariant. Reranked selection confidence,
    # chosen lag, confirmation and renderer/model state are intentionally absent.
    return [name for name in columns if name.startswith('full_range_')
            or name in ('frame', 'callback', 'callback_offset', 'observation_samples',
                'analysis_reference_channel', 'analysis_reference_switches',
                'analysis_reference_invalid_frames', 'selection_voiced', 'selection_updated',
                'yin_integer_global_minimum', 'yin_refined_global_minimum',
                'yin_near_minimum_troughs', 'h56_pre_clock', 'h56_clock', 'h56_reset_epoch')]


def legacy_choice_diagnostics(path, metadata):
    """Count producer comparisons verbatim, without asserting earliest wins.

    This consumer counts exact emitted wire markers without parsing dense curve
    payloads. It does not validate curves, original trough eligibility or rerank
    policy. These counts are producer observations, not independent rank proof.
    Calling metrics68.trough_summary on reranked ON would assert the old policy;
    it is deliberately never called in this screen, for any role.
    """
    count = different = count_disagreement = 0
    examples = []
    choice_true = '"selected_lag_reconstruction_matches":true'
    choice_false = '"selected_lag_reconstruction_matches":false'
    count_true = '"eligible_count_reconstruction_matches":true'
    count_false = '"eligible_count_reconstruction_matches":false'
    with path.open() as stream:
        for line in stream:
            need(line.count(choice_true) + line.count(choice_false) == 1
                 and line.count(count_true) + line.count(count_false) == 1,
                 'Exactly one emitted earliest/count comparison per publication required')
            count += 1
            different += int(choice_false in line)
            count_disagreement += int(count_false in line)
            if choice_false in line and len(examples) < 12:
                examples.append(count - 1)
    need(count == metadata['publication_records'], 'Every produced legacy comparison must be counted')
    return dict(publications=count, chosen_differs_from_original_earliest_publications=different,
        original_eligible_count_comparison_false_publications=count_disagreement,
        first12_chosen_differs_publication_ordinals=examples,
        accounting='Exact emitted true/false wire markers; no dense curve payload parsing.',
        interpretation='A false earliest comparison can be the intended harmonic rerank; it is retained, not changed to a pass.',
        legacy_trough_summary_called=False, chosen_eligibility_independently_validated=False,
        full_ON_curve_or_rerank_policy_validation='UNRUN in this first complete-engine screen')


def render_boundary_summary(trace, columns, truth):
    """Compact observations around the existing110Hz renderer floor.

    No threshold or DSP behavior changes here. Output/stem peaks and RMS remain
    in metrics68's existing raw_levels; no sample sequences enter this report.
    """
    index = {name: i for i, name in enumerate(columns)}
    c = lambda name: np.asarray(trace[:, index[name]])
    active = truth > 0.
    confirmed = c('confirmed_available') == 1.
    below = confirmed & (c('confirmed_hz') < c('render_minimum_hz'))
    at_or_above = confirmed & (c('confirmed_hz') >= c('render_minimum_hz'))
    eligible, model = c('render_eligible') == 1., c('model_valid') == 1.
    render_active, pitch_voiced = c('render_active') == 1., c('pitch_voiced') == 1.
    weight = c('voiced_weight')
    finite = np.isfinite(weight)
    model_active = model & eligible & pitch_voiced & render_active & (weight > 0.)
    periodic_nonzero = (c('periodic_l') != 0.) | (c('periodic_r') != 0.)
    correct_confirmed = np.zeros(len(truth), dtype=bool)
    valid = active & confirmed & np.isfinite(c('confirmed_hz')) & (c('confirmed_hz') > 0.)
    correct_confirmed[valid] = np.abs(1200. * np.log2(c('confirmed_hz')[valid] / truth[valid])) <= 35.
    correct_below = correct_confirmed & below
    truth110 = truth == 110.
    eligible_release = np.r_[False, eligible[:-1] & ~eligible[1:]]
    model_release = np.r_[False, model[:-1] & ~model[1:]]
    model_active_release = np.r_[False, model_active[:-1] & ~model_active[1:]]
    floor_down = np.r_[False, at_or_above[:-1] & below[1:]]
    floor_up = np.r_[False, below[:-1] & at_or_above[1:]]
    count = lambda mask: int(np.count_nonzero(active & mask))
    first = lambda mask: [int(frame) for frame in np.flatnonzero(active & mask)[:12]]
    return dict(truth_active_frames=int(np.count_nonzero(active)),
        truth_exactly110_frames=count(truth110),
        confirmed_below_actual_render_floor_frames=count(below),
        confirmed_below_floor_model_unavailable_frames=count(below & ~model),
        correct_confirmed_within35c_below_floor_frames=count(correct_below),
        correct_confirmed_below_floor_on_truth110_frames=count(correct_below & truth110),
        correct_confirmed_below_floor_and_render_ineligible_frames=count(correct_below & ~eligible),
        correct_confirmed_below_floor_and_model_inactive_frames=count(correct_below & ~model_active),
        confirmed_at_or_above_floor_frames=count(at_or_above),
        render_eligible_frames=count(eligible), render_ineligible_frames=count(~eligible),
        model_valid_frames=count(model), current_model_active_frames=count(model_active),
        release_weight_positive_while_current_model_inactive_frames=count((weight > 0.) & ~model_active),
        nonzero_periodic_stem_while_current_model_inactive_frames=count(periodic_nonzero & ~model_active),
        render_eligibility_withdrawals=count(eligible_release),
        model_valid_withdrawals=count(model_release),
        current_model_active_withdrawals=count(model_active_release),
        consecutive_confirmed_floor_down_crossings=count(floor_down),
        consecutive_confirmed_floor_up_crossings=count(floor_up),
        voiced_weight_nonfinite_frames=int(np.count_nonzero(~finite)),
        voiced_weight_minimum=float(np.min(weight[finite])) if np.any(finite) else None,
        voiced_weight_maximum=float(np.max(weight[finite])) if np.any(finite) else None,
        active_voiced_weight_zero_frames=count(weight == 0.),
        active_voiced_weight_partial_frames=count((weight > 0.) & (weight < 1.)),
        active_voiced_weight_declining_frames=count(np.r_[False, weight[1:] < weight[:-1]]),
        first12_render_eligibility_withdrawal_frames=first(eligible_release),
        first12_model_valid_withdrawal_frames=first(model_release),
        first12_current_model_active_withdrawal_frames=first(model_active_release),
        first12_correct_confirmed_below_floor_on_truth110_frames=first(correct_below & truth110),
        first12_consecutive_confirmed_floor_down_frames=first(floor_down),
        current_model_active_policy='model_valid AND render_eligible AND pitch_voiced AND render_active AND voiced_weight>0; positive release weight alone is not current-model eligibility.',
        correct_confirmed_policy='Known current-frame source truth within35c, matching existing classification; no fitted timing.',
        observation_only=True, render_floor_changed=False, samples_retained=False)


def prepare(args):
    need(toolchain()['source_commit'] == TOOLS, 'Immutable tools316 required')
    need(sha256(PLAN69) == PLAN69_SHA and sha256(TRACKER_PLAN) == TRACKER_PLAN_SHA,
         'Frozen69 controls/runtime and71 tracker plan required')
    need(sha256(OBSERVER) == OBSERVER_SHA, 'Unchanged original169 observer69 required')
    old, fixtures, metrics, m = modules()
    p69 = json.loads(PLAN69.read_text())
    need(p69['runtime_source_commit'] == RUNTIME and len(p69['flags']) == 33
         and m['inv'].inventory(Path(p69['include'])) == p69['header_inventory'],
         'Exact runtime58/full32 plus explicit cacheOFF required')
    need(sha256(ROOT / SOURCE / 'AdaptiveVoiceTracker.h') == BASE
         and sha256(HERE / 'src/AdaptiveVoiceTracker.h') == CANDIDATE,
         'Reviewed maintained69/isolated71 source required')
    recipes = []
    for spec in selected_specs(fixtures):
        audio, truth, recipe = fixtures.generate(spec)
        need(recipe['rate'] == 44100 and audio.shape == (recipe['frames'], 2)
             and truth.shape == (recipe['frames'],) and recipe['frames'] % 128 == 0
             and audio.dtype == np.dtype('<f4') and np.isfinite(audio).all(),
             'Frozen44.1k stereoFloat32 input geometry changed')
        recipes.append(recipe)
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(), 'Fresh engine71 plan root required')
    out.mkdir(parents=True)
    (out / 'freeze').mkdir()
    projects = {}
    for role in ('baseline', 'candidate'):
        target = out / 'freeze' / role
        shutil.copytree(ROOT / SOURCE, target)
        if role == 'candidate':
            shutil.copyfile(HERE / 'src/AdaptiveVoiceTracker.h', target / 'AdaptiveVoiceTracker.h')
        projects[role] = dict(source=str(target), inventory=m['inv'].inventory(target))
    before, after = (projects[name]['inventory'] for name in ('baseline', 'candidate'))
    need(set(before) == set(after) and [name for name in before if before[name] != after[name]]
         == ['AdaptiveVoiceTracker.h'], 'Only isolated tracker header may differ')
    inputs = [Path(__file__), HERE / 'tracker71.py', HERE / 'fixtures71.py', HERE / 'metrics71.py',
        HERE / 'source-plan.json', HERE / 'HYPOTHESIS.md', HERE / 'src/AdaptiveVoiceTracker.h',
        OBSERVER, ROOT / 'research/adaptive69/observer69.py', SCHEMA, PLAN69, TRACKER_PLAN,
        ROOT / 'research/adaptive68/fixtures68.py', ROOT / 'research/adaptive68/metrics68.py',
        ROOT / 'research/blocked-pitch/worker41/loading41.py',
        ROOT / 'research/blocked-pitch/worker41/heap_bridge41.py',
        ROOT / 'research/blocked-pitch/dropout42/handoff48-observer01/handoff48.py',
        ROOT / 'research/blocked-pitch/opt40/preserve40.py']
    p = dict(schema='voxshift-adaptive71-first-engine-plan-v1', status='prepared_no_compile_or_capture',
        recipe=identity(__file__), inputs=[identity(path) for path in inputs], tools=toolchain(),
        compiler=p69['compiler'], system_include=p69['compiler_system_include'],
        projects=projects, include=p69['include'], header_inventory=p69['header_inventory'],
        runtime_source_commit=RUNTIME, framework=str(ROOT / 'framework'),
        support_inventory=dict(framework=m['inv'].inventory(ROOT / 'framework')),
        flags=p69['flags'], FP=p69['FP'], roles=list(ROLES),
        observer=identity(OBSERVER), observer_schema=identity(SCHEMA), columns=p69['columns'],
        protected_columns=protected_columns(p69['columns']),
        accepted_gain_by_FP=p69['accepted_gain_by_FP'], fixtures=recipes,
        builds=8, captures=224, case_FP_cells=56, cases=28, rate=44100, block=128,
        controls='Unchanged accepted Deep House P-12/F-3, Drive0, Mix100, Linkoff, Bypassoff; normalized Float controls and FP-specific accepted gain from frozen69.',
        range_macro_compatibility=dict(name=RANGE_MARKER, value=1,
            meaning='Observer69 metadata compatibility marker only. Both maintained69 and isolated71 implement the qualified lower bound unconditionally; this is not a production selector.'),
        policy=dict(literal_OFF='Whole completePCM/all169/currenttables/rawJSONL exact perFP before OFF interpretation.',
            ON_TRACE='ONTRACE0/1 completePCM exact before any candidate pitch/stem/sidecar interpretation.',
            hard='Finite output, exact setup/controls/FP metadata and zero model/filter/future/stale diagnostic maxima.',
            raw169='Raw full_range confidence/period/Hz/clocks and filter-reference fields protected; selection confidence/chosenlag and downstream values may change.',
            quality='metrics68.summarize all seven streams/partitions/events/levels, plus compact existing-floor renderEligibility/voicedWeight/model withdrawals, descriptively. No tracker failure is converted to a pass by engine aggregates.',
            legacy_earliest='Original producer booleans retained verbatim and counted. Never call legacy trough_summary or claim reranked ON earliest assertion passed.',
            inherited_tracker_joint_gate='Failed tracker joint/response outcomes remain failed; this first engine screen does not replace or relax them.'),
        later_unrun_gates=['Independent ON fullcurve/choseneligibility/rerank proof', 'All45boundary69controls/modes',
            'Policyarithmeticseams', 'Naturalvocal/listening/pulsing', 'Native/VST3/MPC loading',
            'CallbackCPU/deadlines/concurrentproject', 'Productionpromotion'],
        bounds=dict(outer_seconds=600, compile_seconds=90, capture_seconds=60, serial=True),
        metrics='metrics68.summarize plus compact consumer render-floor counters only; no legacy earliest-lag validation call.',
        renderer=True, private_audio=False, device=False, CPU_timing=False, production_edited=False,
        public_sample_payloads=False,
        cleanup='DSP Lab workspaces/finally own all source copies,binaries,PCM,169traces,tables,sidecars. Retain per-case scalarJSON, hashes and bounded diagnostic frame indices only.')
    shutil.copyfile(__file__, out / 'engine71.used.py')
    write_json(out / 'plan.json', p)
    print(json.dumps(identity(out / 'plan.json')))


def execute(args):
    need(sha256(args.plan) == args.reviewed_plan_sha, 'Exact root-reviewed engine71 plan required')
    p = json.loads(args.plan.read_text())
    need(p['recipe'] == identity(__file__) and p['tools'] == toolchain(), 'Bound engine71 recipe/tools changed')
    for item in p['inputs'] + [p['compiler']]:
        need(identity(item['path']) == item, 'Bound engine71 input changed: ' + item['path'])
    old, fixtures, metrics, m = modules()
    need(p['roles'] == list(ROLES) and p['builds'] == 8 and p['captures'] == 224
         and len(p['fixtures']) == 28 and len(p['FP']) == 2, 'Fixed28/bothFP/four-role cohort changed')
    need(m['inv'].inventory(Path(p['include'])) == p['header_inventory'], 'Frozen runtime58 changed')
    for project in p['projects'].values():
        need(m['inv'].inventory(Path(project['source'])) == project['inventory'], 'Frozen engine source changed')
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(), 'Fresh engine71 result root required')
    out.mkdir(parents=True)
    report = dict(schema='voxshift-adaptive71-first-engine-result-v1', status='started', plan=identity(args.plan),
        builds=[], cases=[], checks=[], failures=[], captures_started=0, captures_completed=0,
        renderer=True, private_audio=False, device=False, CPU_timing=False, public_sample_payloads=False,
        signal_quality_acceptance_claimed=False, tracker_failed_gates_overridden=False)
    save = lambda: write_json(out / 'result.json', report)
    def check(value, label, **context):
        row = dict(passed=bool(value), label=label, **context)
        report['checks'].append(row)
        if not value:
            report['failures'].append(row)
        save()
        need(value, label)
    started = time.monotonic()
    deadline = started + p['bounds']['outer_seconds']
    old_alarm = signal.getsignal(signal.SIGALRM)
    core = resource.getrlimit(resource.RLIMIT_CORE)
    work = mapping = None
    def expired(signum, frame):
        raise TimeoutError('Declared600second engine71 window exhausted')
    def remaining(limit):
        left = deadline - time.monotonic() - 2.
        need(left > 0., 'Declared engine71 harness window exhausted')
        return min(float(limit), left)
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(p['bounds']['outer_seconds'])
    resource.setrlimit(resource.RLIMIT_CORE, (0, core[1]))
    try:
        with audio_workspace() as work:
            report['owned_workspace'] = str(work)
            projects = {}
            for name, project in p['projects'].items():
                sdk = work / name
                shutil.copytree(project['source'], sdk / SOURCE)
                shutil.copytree(p['framework'], sdk / 'framework')
                need(m['inv'].inventory(sdk / SOURCE) == project['inventory']
                     and m['inv'].inventory(sdk / 'framework') == p['support_inventory']['framework'],
                     'Exported engine source/framework differs')
                projects[name] = sdk
            shutil.copytree(p['include'], work / 'include')
            probe = work / 'observer69.cpp'
            shutil.copyfile(p['observer']['path'], probe)
            index = {name: i for i, name in enumerate(p['columns'])}
            protected = [index[name] for name in p['protected_columns']]
            schema = json.loads(Path(p['observer_schema']['path']).read_text())
            for fp in p['FP']:
                binaries = {}
                for role in p['roles']:
                    sdk = projects[role['project']]
                    name = fp['id'] + '-' + role['id']
                    binary, dep = work / name, out / (name + '.d')
                    flags = [*p['flags'], *fp['flags'], '-D' + MACRO + '=' + str(role['selector']),
                             '-D' + RANGE_MARKER + '=1']
                    argv = [p['compiler']['path'], '-std=c++17', '-O2', '-fno-fast-math', '-pthread',
                        *flags, '-DVOXSHIFT_REALTIME_TEST_ACCESS=1', '-DVOXSHIFT_REENTRY56_TRACE=' + str(role['trace']),
                        '-isystem', p['system_include'], '-I' + str(sdk / SOURCE), '-I' + str(sdk / 'framework'),
                        '-I' + str(work / 'include'), '-MD', '-MF', str(dep), str(probe), '-o', str(binary)]
                    row = dict(id=name, FP=fp['id'], role=role, argv=argv)
                    report['builds'].append(row)
                    save()
                    child = run_case(argv, capture_output=True, text=True, timeout=remaining(p['bounds']['compile_seconds']))
                    row.update(returncode=child.returncode, stdout=child.stdout, stderr=child.stderr)
                    save()
                    child.check_returncode()
                    binding = m['dependencies'].Role(name, sdk, work / 'include', RUNTIME, tuple(flags),
                        p['projects'][role['project']]['inventory'], p['header_inventory'], p['support_inventory'])
                    row.update(binary_sha256=sha256(binary), dependencies=m['dependencies'].prove_dependencies(
                        dep, binding, extra_sources={probe: sha256(probe)}))
                    binaries[role['id']] = binary
                    save()
                for spec, recipe in zip(selected_specs(fixtures), p['fixtures']):
                    audio, truth, generated = fixtures.generate(spec)
                    need(generated == recipe, 'Frozen engine71 source/truth/control bytes changed')
                    case_path = out / (fp['id'] + '-' + recipe['id'] + '.json')
                    case = dict(id=recipe['id'], FP=fp['id'], input=recipe, roles=[])
                    pointer = dict(id=recipe['id'], FP=fp['id'], case_file=str(case_path))
                    report['cases'].append(pointer)
                    with audio_workspace() as scratch:
                        pointer['owned_workspace'] = case['owned_workspace'] = str(scratch)
                        for role in p['roles']:
                            traced = role['trace']
                            trace = scratch / (role['id'] + '.f64')
                            tables = Path(str(trace) + '.tables56')
                            sidecar = Path(str(trace) + schema['suffix'])
                            meta = scratch / (role['id'] + '.json')
                            argv = [str(binaries[role['id']]), '44100', '128', str(trace) if traced else '-', str(meta),
                                *[format(float(np.float32(value)), '.9g') for value in recipe['controls']]]
                            report['active_capture'] = dict(id=recipe['id'], FP=fp['id'], role=role['id'], status='before_launch')
                            save()
                            timeout = remaining(p['bounds']['capture_seconds'])
                            report['captures_started'] += 1
                            report['active_capture']['status'] = 'render_float32_requested'
                            save()
                            output = render_float32(argv, audio, timeout=timeout)
                            metadata = json.loads(meta.read_text())
                            row = dict(role=role['id'], selector=role['selector'], TRACE=traced, argv=argv,
                                complete_PCM_sha256=old.digest(output, '<f4'), metadata=metadata)
                            case['roles'].append(row)
                            report['captures_completed'] += 1
                            write_json(case_path, case)
                            expected = dict(gain=p['accepted_gain_by_FP'][fp['id']], pitch=-12, formant=-3,
                                mode=0, drive=0, mix=1, link=False, bypass=False)
                            check(output.shape == audio.shape and np.isfinite(output).all()
                                and metadata['rate'] == 44100 and metadata['block'] == 128 and metadata['frames'] == len(audio)
                                and metadata['latency_samples'] == 0 and metadata['timed'] is False
                                and metadata['trace_enabled'] is bool(traced) and metadata['trace_rows'] == (len(audio) if traced else 0)
                                and metadata['trace_columns'] == p['columns'] and metadata['trace_column_count'] == 169
                                and metadata['range_boundary_selector'] == 1 and metadata['analysis_band_hz'] == [70, 15000]
                                and metadata['minimum_render_pitch_hz'] == 110 and metadata['engine_controls'] == expected
                                and np.asarray(metadata['normalized_controls'], dtype='<f4').tobytes()
                                    == np.asarray(recipe['controls'], dtype='<f4').tobytes()
                                and metadata['fp_environment']['caller_controls_preserved']
                                and metadata['fp_environment']['callback_controls_stable'],
                                'Finite complete actual engine output/setup/FP metadata', id=recipe['id'], FP=fp['id'], role=role['id'])
                            check(metadata['trough68']['enabled'] is bool(traced) and metadata['trough68']['truth_input'] is False
                                and (bool(traced) or not trace.exists() and not tables.exists() and not sidecar.exists()),
                                'TRACE0 observation-free; processor receives no truth', id=recipe['id'], FP=fp['id'], role=role['id'])
                            if role['id'] == 'ON-TRACE1':
                                check(case['roles'][-2]['role'] == 'ON-TRACE0'
                                    and case['roles'][-2]['complete_PCM_sha256'] == row['complete_PCM_sha256'],
                                    'ON TRACE0/1 complete PCM exact before candidate interpretation', id=recipe['id'], FP=fp['id'])
                            del output
                            if traced:
                                need(trace.stat().st_size == len(audio) * 169 * 8, 'Complete original169 trace required')
                                mapping = np.memmap(trace, dtype='=f8', mode='r', shape=(len(audio), 169))
                                row.update(all169_sha256=sha256(trace), current_tables_sha256=sha256(tables),
                                    current_tables_bytes=tables.stat().st_size, raw_sidecar_sha256=sha256(sidecar),
                                    raw_sidecar_bytes=sidecar.stat().st_size,
                                    protected169_sha256=m['hashes'].trace_hash(mapping, protected))
                                if role['id'] == 'OFF-TRACE1':
                                    literal = case['roles'][0]
                                    check(all(row[key] == literal[key] for key in ('complete_PCM_sha256', 'all169_sha256',
                                        'current_tables_sha256', 'current_tables_bytes', 'raw_sidecar_sha256', 'raw_sidecar_bytes')),
                                        'Literal/OFF wholePCM/all169/tables/rawsidecar exact before OFF interpretation',
                                        id=recipe['id'], FP=fp['id'])
                                check(np.array_equal(mapping[:, index['frame']], np.arange(len(audio)))
                                    and np.array_equal(mapping[:, index['h56_clock']], np.arange(1, len(audio) + 1)),
                                    'Chronological complete original169 engine observer', id=recipe['id'], FP=fp['id'], role=role['id'])
                                finite_fields = ('source_hz', 'confirmed_hz', 'provisional_hz', 'selected_hz',
                                    'voiced_weight', 'model_gain_l', 'model_gain_r', 'input_phase', 'output_phase',
                                    'periodic_l', 'periodic_r', 'innovation_l', 'innovation_r', 'wet_l', 'wet_r',
                                    'dry_l', 'dry_r', 'output_l', 'output_r')
                                check(all(np.isfinite(mapping[:, index[name]]).all() for name in finite_fields),
                                    'Finite actual pitch/carrier/voicing/model/stem observations',
                                    id=recipe['id'], FP=fp['id'], role=role['id'])
                                row['quality_descriptive'] = metrics.summarize(mapping, p['columns'], truth, recipe)
                                row['render_boundary_descriptive'] = render_boundary_summary(mapping, p['columns'], truth)
                                check(all(value == 0. for value in row['quality_descriptive']['safety'].values()),
                                    'Actual renderer safety maxima all zero', id=recipe['id'], FP=fp['id'], role=role['id'])
                                row['legacy_choice_diagnostics'] = legacy_choice_diagnostics(sidecar, metadata['trough68'])
                                if role['id'] == 'ON-TRACE1':
                                    check(row['protected169_sha256'] == case['roles'][1]['protected169_sha256'],
                                        'OFF/ON protected raw169 provider/clocks/reference exact', id=recipe['id'], FP=fp['id'])
                                mapping._mmap.close()
                                mapping = None
                                trace.unlink(); tables.unlink(); sidecar.unlink()
                            write_json(case_path, case)
                            save()
                    pointer['owned_workspace_removed'] = case['owned_workspace_removed'] = not scratch.exists()
                    write_json(case_path, case)
                    pointer['case_identity'] = identity(case_path)
                    report['active_capture'] = None
                    save()
            need(len(report['builds']) == 8 and report['captures_completed'] == 224 and len(report['cases']) == 56,
                 'Fixed28/bothFP/four-role engine cohort incomplete')
            for item in p['inputs']:
                need(identity(item['path']) == item, 'Bound engine71 input changed during execution')
            report.update(status='complete_engine_protocol_screen_quality_descriptive', complete_cohort=True,
                passed=not report['failures'], protocol_and_safety_passed=not report['failures'],
                signal_quality_acceptance_claimed=False, tracker_failed_gates_overridden=False,
                production_acceptance=False, later_unrun_gates=p['later_unrun_gates'])
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained', passed=False, complete_cohort=False,
            error_type=type(error).__name__, error=str(error))
        raise
    finally:
        if mapping is not None:
            mapping._mmap.close()
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old_alarm)
        resource.setrlimit(resource.RLIMIT_CORE, core)
        report.update(elapsed_seconds=time.monotonic() - started,
            owned_workspace_removed=work is not None and not work.exists())
        save()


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
