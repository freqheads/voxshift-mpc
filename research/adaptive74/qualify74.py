"""Fixed tracker-only rejection screen for the Adaptive74 refined extension.

DSP Lab owns process/workspace/provenance mechanics. This adapter composes the
immutable tracker71 fixtures, inventory/dependency proof and F0 metrics with
the unchanged73 gap accounting. Only VoxShift selection/acceptance policy lives
here. No renderer, private audio, device action or callback timing is involved.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import resource
import shutil
import signal
import sys
import time

import numpy as np
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OWN = ROOT / 'evidence/adaptive74'
PARENT_PLAN = ROOT / 'evidence/adaptive71/tracker-plan01/plan.json'
PARENT_RESULT = ROOT / 'evidence/adaptive71/tracker-run01/result.json'
PARENT_PLAN_SHA = '7061ff5d82780e99fdef913eba13852825bbe898c409c2c6ab7ffe35d6c00697'
PARENT_RESULT_SHA = '6ea72a4c8b44610d36f2a309bf474d3cd262218c60efc075a9e9c2f5fdcf37c3'
PRIOR_RUN = OWN/'qualification-run01'
MACRO = 'VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION'
ROLES = (dict(id='baseline', project='baseline', extension=0),
         dict(id='OFF', project='candidate', extension=0),
         dict(id='ON', project='candidate', extension=1))
PRIMARY48 = ('weak110-H4-fs48000-phase0', 'weak110-H4-fs48000-phase0.37')
PRIMARY_GAPS = 'weak110-to-pure440-noise0.001-fs44100-phase0.37'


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
    tracker = load(ROOT/'research/adaptive71/tracker71.py', 'qualify74_tracker71')
    old, fixtures, metrics, infrastructure = tracker.modules()
    nulls = load(ROOT/'research/adaptive73/fractional_nulls73.py', 'qualify74_fractional_nulls')
    gap = load(ROOT/'research/adaptive73/diagnose73.py', 'qualify74_existing_gap_policy')
    adapter = load(HERE/'observer74.py', 'qualify74_metadata_adapter')
    return tracker, old, fixtures, metrics, infrastructure, nulls, gap, adapter


def entries(fixtures, nulls):
    return [(fixtures, spec) for spec in fixtures.SPECS] + [(nulls, spec) for spec in nulls.SPECS]


def prepare(args):
    tracker, old, fixtures, metrics, m, nulls, gap, adapter = modules()
    need(toolchain()['source_commit'] == tracker.TOOLS, 'Exact tools316 required')
    need(sha256(PARENT_PLAN) == PARENT_PLAN_SHA and sha256(PARENT_RESULT) == PARENT_RESULT_SHA,
         'Sealed71 plan/result changed')
    parent = json.loads(PARENT_PLAN.read_text())
    previous = json.loads(PARENT_RESULT.read_text())
    need(previous['complete_cohort'] and previous['captures_completed'] == 444,
         'Complete71 cohort required; its failed gates remain failed')
    need((HERE/'probe74.cpp').read_text() == adapter.build(), 'Exact metadata-only derivation required')
    source_plan = json.loads((HERE/'source-plan.json').read_text())
    need(sha256(HERE/'src/AdaptiveVoiceTracker.h') == source_plan['candidate']['sha256']
         and sha256(ROOT/'research/adaptive71/src/AdaptiveVoiceTracker.h') == tracker.CANDIDATE,
         'Reviewed71/74 header identities changed')
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(), 'Fresh74 plan directory required')
    out.mkdir(parents=True)
    projects = {}
    for role, header in (('baseline', ROOT/'research/adaptive71/src/AdaptiveVoiceTracker.h'),
                         ('candidate', HERE/'src/AdaptiveVoiceTracker.h')):
        source = out/'freeze'/role
        shutil.copytree(ROOT/tracker.SOURCE, source)
        shutil.copyfile(header, source/'AdaptiveVoiceTracker.h')
        projects[role] = dict(source=str(source), inventory=m['inv'].inventory(source))
    need(projects['baseline']['inventory'] == parent['projects']['candidate']['inventory'],
         'Literal71 full project inventory must match sealed parent')
    changed = [name for name in projects['baseline']['inventory']
               if projects['baseline']['inventory'][name] != projects['candidate']['inventory'].get(name)]
    need(changed == ['AdaptiveVoiceTracker.h'] and
         projects['baseline']['inventory'].keys() == projects['candidate']['inventory'].keys(),
         'Only isolated74 tracker header may differ')
    need(m['inv'].inventory(Path(parent['include'])) == parent['header_inventory'], 'Runtime58 changed')
    recipes = [module.generate(spec)[2] for module, spec in entries(fixtures, nulls)]
    need(len(recipes) == 154 and len({row['id'] for row in recipes}) == 154,
         'Fixed original74 plus prospective80 required')
    need(recipes[:74] == parent['fixtures'], 'All original74 source/truth recipes must remain exact')
    bindings = []
    columns = None
    for pointer in previous['cases']:
        need(identity(pointer['case_file']) == pointer['case_identity'], 'Sealed71 case changed')
        case = json.loads(Path(pointer['case_file']).read_text())
        row = next(row for row in case['roles'] if row['role'] == 'ON')
        columns = row['metadata']['columns'] if columns is None else columns
        bindings.append(dict(id=case['id'], FP=case['FP'], parent=pointer['case_identity'],
            complete_fullfield_sha256=row['complete_fullfield_sha256'],
            complete_curve_sha256=row['complete_curve_sha256']))
    need(len(bindings) == 148 and len(columns) == 227, 'Fixed71 trace contract required')
    files = [Path(__file__), HERE/'observer74.py', HERE/'probe74.cpp', HERE/'test_gap74.py', HERE/'test_metadata74.py', HERE/'source-plan.json',
        HERE/'HYPOTHESIS.md', HERE/'AdaptiveVoiceTracker.h.patch', HERE/'src/AdaptiveVoiceTracker.h',
        ROOT/'research/adaptive71/tracker71.py', ROOT/'research/adaptive71/probe71.cpp',
        ROOT/'research/adaptive71/fixtures71.py', ROOT/'research/adaptive71/metrics71.py',
        ROOT/'research/adaptive68/fixtures68.py', ROOT/'research/adaptive73/diagnose73.py',
        ROOT/'research/adaptive73/fractional_nulls73.py', ROOT/'research/adaptive73/fractional-null-grid73.json',
        ROOT/'evidence/adaptive73/diagnostic-run01/result.json', PARENT_PLAN, PARENT_RESULT,
        *[Path(row['parent']['path']) for row in bindings], tracker.LOAD, tracker.DEPENDENCIES,
        tracker.HASH_HELPER, ROOT/'research/blocked-pitch/opt40/preserve40.py',
        HERE/'history/qualify74.plan02.py', OWN/'qualification-plan02/plan.json',
        PRIOR_RUN/'result.json', PRIOR_RUN/'production-sine-65.json', PRIOR_RUN/'failure-cleanup-receipt.json']
    p = dict(schema='voxshift-adaptive74-refined-extension-plan-v1', status='prepared_no_compile_or_capture',
        recipe=identity(__file__), inputs=[identity(path) for path in dict.fromkeys(files)],
        tools=toolchain(), compiler=parent['compiler'], system_include=parent['system_include'],
        projects=projects, framework=parent['framework'], support_inventory=parent['support_inventory'],
        include=parent['include'], header_inventory=parent['header_inventory'],
        runtime_source_commit=parent['runtime_source_commit'], flags=parent['flags'], FP=parent['FP'],
        roles=list(ROLES), fixtures=recipes, parent_bindings=bindings, columns=columns,
        observer=identity(HERE/'probe74.cpp'), extension_diagnostic_names=list(adapter.NAMES),
        builds=6, captures=924, case_FP_cells=308, cases=154, block=128,
        independent_truth_mask_gap_tests=6,
        independent_metadata_JSON_tests=2,
        prior_protocol_failure=dict(plan=identity(OWN/'qualification-plan02/plan.json'),
            runner=identity(HERE/'history/qualify74.plan02.py'), result=identity(PRIOR_RUN/'result.json'),
            partial_case=identity(PRIOR_RUN/'production-sine-65.json'), cleanup=identity(PRIOR_RUN/'failure-cleanup-receipt.json'),
            captures_completed=3, role_details_saved=['baseline','OFF'], ON_detail_saved=False,
            retained_ON='Ledger retains completed ON protocol/quality check outcomes including absolute-null failure; detailed ON row was not serialized and cannot be reconstructed from a later capture.',
            repair='Only convert two NumPy equality results to builtin bool for JSON. No DSP/policy/fixture/threshold or capture payload change.',
            incomplete_original_attempt_remains_retained=True),
        metrics_spec=metrics.SPEC, original71_failed_joint_cells=[dict(id=row['id'], FP=row['FP'])
            for row in previous['cases'] if not json.loads(Path(row['case_file']).read_text())['joint']['passed']],
        protocol=dict(baseline_OFF='Literal71ON and74OFF complete227fields/curves exact percase/FP; existing74 baseline matches sealed71 ON hashes.',
            ON_protected='Complete raw/reference/filter/crossing/clocks/curves and original6 counters exact PERFRAME to71ON.',
            old_winners='Every original71 accepted publication retains chosen lag, period, Hz and confidence exactly.',
            extension='Newaccepted metadata equals actual added changed-lag publications. Total relative-to-original reranks=old6reranked+newaccepted. Old6 describe original stage.',
            inert='If newaccepted=0, ON whole227field trace and curves exactly equal baseline.',
            metadata='All13 finite nonnegative integer counters, resetzero, four partitions and exact old-stage route counts; copied before reset. No new dense counter columns; new13 publication-only placement is source-reviewed, not runtime per-publication cadence-proven. Old6 are observed PERFRAME.',
            CPP='Defaultomitted/explicitEXT0 preprocessedTU exact withHD1; EXT2 andEXT1/HD0 rejected before binary builds.'),
        quality=dict(joint='All existing71 wholetransport perframe masks and finite response nonregression, all5streams/all154cases. No net-count cancellation.',
            gaps='Selected AND confirmed truth-active body gap_total/max may not increase; truth-active unavailable counts may not increase. Quality mask=(frame<body_frames)&(truth>0)&(frame>=first_available)&!available. Contiguous masked runs break at truth-inactive frames; coldprefix and appendedtail separate. Unchanged73 helper0..body interval output is descriptive, not truth-active continuity.',
            absolute='All5stream absolute F0 counts retained. Physical pure nulls (sine,H4only,pure,pure_fractional_period) require selected+confirmed nonzero correct body coverage and zero wrong35/invalid body frames; preserving a wrong baseline is not a pass.',
            primary48=dict(cases=list(PRIMARY48), gate='BothFP, accepted>0 and STRICT correctbodycoverage increase in selection+confirmed; no unavailable increase.'),
            primary_noisy=dict(case=PRIMARY_GAPS, gate='BothFP confirmed activebody gap_total STRICTLY decreases and gap_max does not increase; no missing/increased unavailable treated as benefit.'),
            failures='Retain all baselineabsolute failures, all original12 transition failures, new regressions and their causal partitions. No threshold/fixture changes or favorable retries.'),
        bounds=dict(outer_seconds=1200, compile_seconds=90, capture_seconds=30, preprocess_seconds=20, serial=True),
        later_unrun_gates=['Completeengine/rendererPCM', 'All45boundary69controls/modes', 'CallbackCPU/deadlines',
            'Naturalvocal/listening/pulsing', 'Hardware/concurrentproject', 'Mono/stereoadapter/loading', 'Productionpromotion'],
        renderer=False, private_audio=False, device=False, CPU_timing=False, production_edited=False,
        cleanup='DSP Lab contexts remove all source/header copies,binaries,inputbytes,227traces and completecurves percase/finally. Retain scalarJSON/hashes only; all owned runtime roots verified absent.')
    shutil.copyfile(__file__, out/'qualify74.used.py')
    write_json(out/'plan.json', p)
    print(json.dumps(identity(out/'plan.json')))


def extension_checks(trace, baseline, columns, meta, names):
    ix = {name: i for i, name in enumerate(columns)}
    d = meta['extension_diagnostics']
    counts = np.asarray([d[name] for name in names], dtype=np.float64)
    e, abstain, old, inert, refused_s, mismatch_s, qualified_s, eligible, refused_l, mismatch_l, qualified_l, rejected, accepted = counts
    original = meta['diagnostics']
    publication = trace[:, ix['full_range_updated']] == 1.
    old_columns = [ix['harmonic_'+name] for name in original]
    previous = baseline[:, ix['yin_selected_lag']]
    current = trace[:, ix['yin_selected_lag']]
    added = publication & (previous != current)
    old_deltas = np.diff(baseline[:, ix['harmonic_reranked_publications']], prepend=0.)
    old_won = publication & (old_deltas > 0.)
    winner_columns = [ix[name] for name in ('yin_selected_lag','selection_period_samples','selection_hz','selection_confidence')]
    total = publication & (current != trace[:, ix['original_earliest_eligible_lag']])
    tests = dict(reset_zero=meta['extension_initial_reset_zero'] and meta['extension_final_reset_zero'],
        finite_nonnegative_integer=bool(np.isfinite(counts).all() and np.all(counts >= 0.) and np.all(counts == np.floor(counts))),
        original6_perframe_exact=bool(np.array_equal(trace[:, old_columns], baseline[:, old_columns])),
        base_partition=bool(e == abstain+old+inert), short_partition=bool(inert == refused_s+mismatch_s+qualified_s),
        family_partition=bool(eligible == refused_l+mismatch_l+qualified_l), score_partition=bool(qualified_l == rejected+accepted),
        old_routes_exact=bool(e == original['eligible_winner_publications'] and old == original['reranked_publications']
            and abstain == sum(original[name] for name in ('unsupported_selected_offset_publications','refused_fit_publications','period_mismatch_publications'))
            and inert == original['supported_fit_publications']-old),
        accepted_not_above_qualified_short=bool(accepted <= qualified_s),
        original71_winners_exact=bool(np.array_equal(trace[np.ix_(old_won, winner_columns)], baseline[np.ix_(old_won, winner_columns)])),
        accepted_equals_added_publications=bool(int(np.count_nonzero(added)) == accepted),
        added_only_later_than_baseline=bool(np.all(current[added] > previous[added])),
        total_reranks_equal_old_plus_new=bool(int(np.count_nonzero(total)) == old+accepted))
    return dict(passed=all(tests.values()), checks=tests, final_counts=d,
        actual_added_publications=int(np.count_nonzero(added)), original71_winning_publications=int(np.count_nonzero(old_won)),
        first12_added_frames=[int(n) for n in np.flatnonzero(added)[:12]])


def truth_active_gaps(available, truth, recipe):
    """Count this consumer's unavailable evidence on authored active F0 only.

    The first acquisition splits the cold prefix. After that point, an internal
    truth-zero interval is excluded and breaks a contiguous quality gap. This
    is tracker evidence availability, never an audio-silence/deadline measure.
    """
    available = np.asarray(available, dtype=bool)
    truth = np.asarray(truth, dtype=np.float64)
    need(available.ndim == 1 and available.shape == truth.shape and len(truth) == recipe['frames'],
         'Complete matching availability and authored truth required')
    frames = np.arange(len(truth))
    acquired = np.flatnonzero(available)
    first = int(acquired[0]) if len(acquired) else len(truth)
    body_active = (frames < recipe['body_frames']) & (truth > 0.)
    unavailable = body_active & ~available
    cold = unavailable & (frames < first)
    mask = unavailable & (frames >= first)
    starts = np.flatnonzero(mask & ~np.r_[False, mask[:-1]])
    stops = np.flatnonzero(mask & ~np.r_[mask[1:], False])+1
    lengths = stops-starts
    total = int(np.count_nonzero(mask))
    maximum = int(np.max(lengths)) if len(lengths) else 0
    need(total == int(np.sum(lengths)) and int(np.count_nonzero(unavailable)) == total+int(np.count_nonzero(cold)),
         'Every truth-active unavailable body frame must be cold or post-acquisition')
    return dict(first_available_frame=first if len(acquired) else None, never_acquired=not bool(len(acquired)),
        body_truth_active_frames=int(np.count_nonzero(body_active)),
        body_truth_active_unavailable_frames=int(np.count_nonzero(unavailable)),
        cold_prefix_truth_active_unavailable_frames=int(np.count_nonzero(cold)),
        gap_runs=len(starts), gap_total_frames=total, gap_maximum_frames=maximum,
        gap_total_ms=total*1000./recipe['rate'], gap_maximum_ms=maximum*1000./recipe['rate'],
        first12_gap_intervals=[dict(start=int(a),stop=int(b)) for a,b in zip(starts[:12],stops[:12])],
        definition='(frame<body_frames)&(truth>0)&(frame>=first_available)&!available; half-open contiguous masked runs, broken by truth-inactive frames',
        gaps_are_not_audio_silence_or_callback_misses=True)


def gap_summary(trace, columns, truth, recipe, gap):
    ix = {name: i for i, name in enumerate(columns)}
    result = {}
    for name in ('selected','confirmed'):
        available = trace[:,ix[name+'_available']] == 1.
        result[name] = dict(truth_active_quality=truth_active_gaps(available,truth,recipe),
            interval_0_to_body_descriptive=gap.confirmation_gaps(available,recipe['rate'],recipe['body_frames']),
            inherited73_active_body_key_is_interval_not_truth_active=True)
    return result


def null_absolute(quality, recipe):
    applicable = recipe['kind'] in ('sine', 'H4only', 'pure', 'pure_fractional_period')
    streams = {}
    if applicable:
        for name in ('selected', 'confirmed'):
            row = quality['streams'][name]['body']
            streams[name] = dict(correct_frames=row['correct_within35c_frames'], wrong_frames=row['wrong_over35c_frames'],
                invalid_frames=row['invalid_available_frequency_frames'], unavailable_frames=row['pitch_unavailable_on_active_frames'])
    return dict(applicable=applicable, streams=streams,
        passed=not applicable or all(row['correct_frames'] > 0 and row['wrong_frames'] == row['invalid_frames'] == 0 for row in streams.values()))


def execute(args):
    need(sha256(args.plan) == args.reviewed_plan_sha, 'Exact root-reviewed74 plan required')
    p = json.loads(args.plan.read_text())
    need(p['recipe'] == identity(__file__) and p['tools'] == toolchain(), 'Bound74 recipe/tools changed')
    for item in p['inputs']+[p['compiler']]:
        need(identity(item['path']) == item, 'Bound74 input changed: '+item['path'])
    tracker, old, fixtures, metrics, m, nulls, gap, adapter = modules()
    need(p['roles'] == list(ROLES) and p['captures'] == 924 and len(p['fixtures']) == 154,
         'Fixed154/924 cohort changed')
    need(m['inv'].inventory(Path(p['include'])) == p['header_inventory'], 'Bound runtime58 changed')
    for project in p['projects'].values():
        need(m['inv'].inventory(Path(project['source'])) == project['inventory'], 'Frozen source changed')
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(), 'Fresh74 result directory required')
    out.mkdir(parents=True)
    report = dict(schema='voxshift-adaptive74-tracker-rejection-result-v1', status='started', plan=identity(args.plan),
        builds=[], CPP=[], cases=[], checks=[], failures=[], captures_started=0, captures_completed=0,
        renderer=False, private_audio=False, device=False, CPU_timing=False, public_sample_payloads=False)
    save = lambda: write_json(out/'result.json', report)
    def check(ok, label, critical=False, **context):
        row = dict(passed=bool(ok), label=label, critical=critical, **context)
        report['checks'].append(row)
        if not ok:
            report['failures'].append(row)
        save()
        if critical:
            need(ok, label)
    started = time.monotonic()
    deadline = started+1200
    previous_alarm = signal.getsignal(signal.SIGALRM)
    core = resource.getrlimit(resource.RLIMIT_CORE)
    work = None
    mappings = []
    def expire(signum, frame):
        raise TimeoutError('Declared1200second74 window exhausted')
    def remaining(limit):
        left = deadline-time.monotonic()-2.
        need(left > 0., 'Declared74 harness window exhausted')
        return min(float(limit), left)
    signal.signal(signal.SIGALRM, expire)
    signal.alarm(1200)
    resource.setrlimit(resource.RLIMIT_CORE, (0, core[1]))
    try:
        with audio_workspace() as work:
            report['owned_workspace'] = str(work)
            projects = {}
            for name, project in p['projects'].items():
                sdk = work/name
                shutil.copytree(project['source'], sdk/tracker.SOURCE)
                shutil.copytree(p['framework'], sdk/'framework')
                need(m['inv'].inventory(sdk/tracker.SOURCE) == project['inventory'] and
                     m['inv'].inventory(sdk/'framework') == p['support_inventory']['framework'], 'Source/framework export changed')
                projects[name] = sdk
            shutil.copytree(p['include'], work/'include')
            probe = work/'probe74.cpp'
            shutil.copyfile(p['observer']['path'], probe)
            parent = {(row['id'], row['FP']): row for row in p['parent_bindings']}
            for fp in p['FP']:
                binaries = {}
                for role in p['roles']:
                    sdk = projects[role['project']]
                    name = fp['id']+'-'+role['id']
                    binary = work/name
                    dep = out/(name+'.d')
                    common = [p['compiler']['path'], '-std=c++17', '-O2', '-fno-fast-math', '-pthread',
                        *p['flags'], *fp['flags'], '-DVOXSHIFT_REALTIME_TEST_ACCESS=1', '-isystem', p['system_include'],
                        '-I'+str(sdk/tracker.SOURCE), '-I'+str(sdk/'framework'), '-I'+str(work/'include')]
                    if role['id'] == 'OFF':
                        digests = []
                        for label, value, harmonic in (('omitted',None,1),('OFF',0,1),('invalid2',2,1),('missing_HD1',1,0)):
                            argv = [*common, '-D'+tracker.MACRO+'='+str(harmonic)]
                            if value is not None:
                                argv.append('-D'+MACRO+'='+str(value))
                            argv += (['-fsyntax-only'] if label in ('invalid2','missing_HD1') else ['-E','-P'])+[str(probe)]
                            child = run_case(argv, capture_output=True, text=True, timeout=remaining(20))
                            row = dict(FP=fp['id'], role=label, argv=argv, returncode=child.returncode,
                                stdout_sha256=hashlib.sha256(child.stdout.encode()).hexdigest(), stderr=child.stderr)
                            report['CPP'].append(row)
                            if label in ('invalid2','missing_HD1'):
                                expected = 'Refined_harmonic_extension_requires_'+('0_or_1' if label == 'invalid2' else 'harmonic_distinctiveness_1')
                                check(child.returncode != 0 and expected in child.stderr, 'Invalid extension scope rejected', critical=True, FP=fp['id'], role=label)
                            else:
                                child.check_returncode()
                                digests.append(row['stdout_sha256'])
                        check(digests[0] == digests[1], 'Omitted/explicitEXT0 preprocessedTU exact', critical=True, FP=fp['id'])
                    flags = [*p['flags'], *fp['flags'], '-D'+tracker.MACRO+'=1', '-D'+MACRO+'='+str(role['extension'])]
                    argv = [*common, '-D'+tracker.MACRO+'=1', '-D'+MACRO+'='+str(role['extension']),
                            '-MD', '-MF', str(dep), str(probe), '-o', str(binary)]
                    row = dict(id=name, argv=argv)
                    report['builds'].append(row)
                    save()
                    child = run_case(argv, capture_output=True, text=True, timeout=remaining(90))
                    row.update(returncode=child.returncode, stdout=child.stdout, stderr=child.stderr)
                    save()
                    child.check_returncode()
                    binding = m['dependencies'].Role(name, sdk, work/'include', tracker.RUNTIME, tuple(flags),
                        p['projects'][role['project']]['inventory'], p['header_inventory'], p['support_inventory'])
                    row.update(binary_sha256=sha256(binary), dependencies=m['dependencies'].prove_dependencies(dep,binding,extra_sources={probe:sha256(probe)}))
                    binaries[role['id']] = binary
                    save()
                for (module, spec), recipe in zip(entries(fixtures,nulls), p['fixtures']):
                    audio, truth, generated = module.generate(spec)
                    need(generated == recipe, 'Frozen74 input/truth changed')
                    case = dict(id=recipe['id'], FP=fp['id'], input=recipe, roles=[])
                    context = dict(id=recipe['id'], FP=fp['id'])
                    case_path = out/(fp['id']+'-'+recipe['id']+'.json')
                    pointer = dict(**context, case_file=str(case_path))
                    report['cases'].append(pointer)
                    with audio_workspace() as scratch:
                        pointer['owned_workspace'] = str(scratch)
                        baseline = None
                        for role in p['roles']:
                            trace, curve = scratch/(role['id']+'.f64'), scratch/(role['id']+'.curves')
                            argv = [str(binaries[role['id']]),str(recipe['rate']),'128',str(trace),str(curve)]
                            report['active_capture'] = dict(**context, role=role['id'], status='run_case_requested')
                            report['captures_started'] += 1
                            save()
                            child = run_case(argv, input=audio.tobytes(order='C'), capture_output=True, timeout=remaining(30))
                            need(child.returncode == 0, 'Tracker child failure: '+child.stderr.decode(errors='replace'))
                            meta = json.loads(child.stdout.decode())
                            report['captures_completed'] += 1
                            columns = meta['columns']
                            check(meta['schema'] == 'voxshift-adaptive71-tracker-only-v1' and meta['extension_schema'] == 'voxshift-adaptive74-metadata-v1'
                                and meta['extension_selector'] == role['extension'] and meta['selector'] == 1
                                and meta['rate'] == recipe['rate'] and meta['block'] == 128 and meta['frames'] == len(audio)
                                and not meta['truth_input'] and not meta['renderer_called'] and not meta['CPU_timing']
                                and meta['actual_engine_Section'] and meta['stable_energy_reference'] and meta['prefer_stable_YIN_on_crossing_conflict']
                                and meta['RNE_each_callback'] and columns == p['columns'] and len(columns) == 227
                                and trace.stat().st_size == len(audio)*227*8
                                and curve.stat().st_size == meta['curve_records']*(24+(meta['maximum_lag']+2)*8)
                                and meta['complete_curve_queries'] == meta['curve_records']*(meta['maximum_lag']+2),
                                'Complete227fields/curves and74metadata', critical=True, role=role['id'], **context)
                            matrix = np.memmap(trace,dtype='=f8',mode='r',shape=(len(audio),227))
                            mappings.append(matrix)
                            ix = {name:i for i,name in enumerate(columns)}
                            check(np.array_equal(matrix[:,ix['frame']],np.arange(len(audio))) and np.array_equal(matrix[:,ix['samples_seen']],np.arange(1,len(audio)+1)),
                                'Complete chronological tracker clock',critical=True,role=role['id'],**context)
                            protected = tracker.protected_columns(columns)
                            row = dict(role=role['id'],argv=argv,metadata=meta,complete_fullfield_sha256=sha256(trace),complete_curve_sha256=sha256(curve),
                                complete_fullfield_bytes=trace.stat().st_size,complete_curve_bytes=curve.stat().st_size,
                                protected_sha256=m['hashes'].trace_hash(matrix,[ix[name]for name in protected]),protected_columns=protected)
                            row['original_stage_diagnostic_gate'] = tracker.diagnostic_checks(matrix,columns,meta,1)
                            check(row['original_stage_diagnostic_gate']['passed'],'Originalstage reset/publication/partition contract',role=role['id'],**context)
                            case['roles'].append(row)
                            if role['id'] == 'baseline':
                                if (recipe['id'],fp['id']) in parent:
                                    expected = parent[(recipe['id'],fp['id'])]
                                    check(all(row[name] == expected[name] for name in ('complete_fullfield_sha256','complete_curve_sha256')),
                                        'Original74 baseline matches sealed71ON',critical=True,**context)
                                row['quality'] = metrics.summarize(matrix,columns,truth,recipe)
                                row['gaps'] = gap_summary(matrix,columns,truth,recipe,gap)
                                row['absolute_pure_null'] = null_absolute(row['quality'],recipe)
                                baseline = matrix
                            elif role['id'] == 'OFF':
                                check(all(row[name] == case['roles'][0][name] for name in ('complete_fullfield_sha256','complete_curve_sha256')),
                                    'Literal71ON/74OFF whole227fields andcurves exact',critical=True,**context)
                                check(all(value == 0 for value in meta['extension_diagnostics'].values()) and meta['extension_initial_reset_zero'] and meta['extension_final_reset_zero'],
                                    'OFF extension metadata allzero/reset',critical=True,**context)
                            else:
                                check(row['protected_sha256'] == case['roles'][0]['protected_sha256'] and row['complete_curve_sha256'] == case['roles'][0]['complete_curve_sha256'],
                                    'ON rawprovider/reference/filter/crossing/clocks/fullcurves exact',critical=True,**context)
                                row['extension_gate'] = extension_checks(matrix,baseline,columns,meta,p['extension_diagnostic_names'])
                                check(row['extension_gate']['passed'],'Extension partition/accounting and every original71 winner exact',critical=True,**context)
                                if not meta['extension_diagnostics']['accepted_publications']:
                                    check(row['complete_fullfield_sha256'] == case['roles'][0]['complete_fullfield_sha256'],
                                        'InertON whole227fields exact',critical=True,**context)
                                row['quality'] = metrics.summarize(matrix,columns,truth,recipe)
                                row['gaps'] = gap_summary(matrix,columns,truth,recipe,gap)
                                row['absolute_pure_null'] = null_absolute(row['quality'],recipe)
                                case['joint'] = metrics.joint_compare(baseline,matrix,columns,truth,recipe)
                                check(case['joint']['passed'],'Wholetransport jointquality/response gate',**context)
                                check(row['absolute_pure_null']['passed'],'Absolute physicalpure-null gate',**context)
                                gap_tests = {}
                                for name in ('selected','confirmed'):
                                    before,after = (r['gaps'][name]['truth_active_quality'] for r in (case['roles'][0],row))
                                    for field in ('gap_total_frames','gap_maximum_frames'):
                                        gap_tests[name+'_'+field+'_nonincrease'] = after[field] <= before[field]
                                    gap_tests[name+'_unavailable_nonincrease'] = row['quality']['streams'][name]['body']['pitch_unavailable_on_active_frames'] <= case['roles'][0]['quality']['streams'][name]['body']['pitch_unavailable_on_active_frames']
                                case['gap_gate'] = dict(passed=all(gap_tests.values()),checks=gap_tests)
                                check(case['gap_gate']['passed'],'Selected/confirmed bodygap and unavailable nonincrease',**context)
                                if recipe['id'] in PRIMARY48:
                                    passed = meta['extension_diagnostics']['accepted_publications'] > 0 and all(
                                        row['quality']['streams'][name]['body']['correct_within35c_frames'] > case['roles'][0]['quality']['streams'][name]['body']['correct_within35c_frames']
                                        for name in ('selection','confirmed'))
                                    case['primary48_nonvacuity'] = bool(passed)
                                    check(passed,'Both48kweak phases strict selection/confirmed correctcoverage benefit',**context)
                                if recipe['id'] == PRIMARY_GAPS:
                                    before,after = (r['gaps']['confirmed']['truth_active_quality'] for r in (case['roles'][0],row))
                                    passed = after['gap_total_frames'] < before['gap_total_frames'] and after['gap_maximum_frames'] <= before['gap_maximum_frames'] and gap_tests['confirmed_unavailable_nonincrease']
                                    case['primary_noisy_gap_benefit'] = bool(passed)
                                    check(passed,'Noisy44.1k strict confirmedbodygap reduction',**context)
                            write_json(case_path,case)
                            save()
                            if role['id'] != 'baseline':
                                matrix._mmap.close()
                                mappings = [item for item in mappings if item is not matrix]
                                trace.unlink()
                                curve.unlink()
                        baseline._mmap.close()
                        mappings = [item for item in mappings if item is not baseline]
                        for path in scratch.iterdir():
                            path.unlink()
                    pointer['owned_workspace_removed'] = not scratch.exists()
                    write_json(case_path,case)
                    pointer['case_identity'] = identity(case_path)
                    report['active_capture'] = None
                    save()
            need(len(report['builds']) == 6 and report['captures_completed'] == 924 and len(report['cases']) == 308,
                 'Fixed154/bothFP/three-role cohort incomplete')
            for item in p['inputs']:
                need(identity(item['path']) == item,'Bound74 input changed duringexecution')
            report.update(status='complete_tracker_rejection_screen_all_outcomes_retained',passed=not report['failures'],complete_cohort=True,
                production_acceptance=False,later_unrun_gates=p['later_unrun_gates'])
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',passed=False,complete_cohort=False,error_type=type(error).__name__,error=str(error))
        raise
    finally:
        for matrix in mappings:
            if getattr(matrix,'_mmap',None) and not matrix._mmap.closed:
                matrix._mmap.close()
        signal.alarm(0)
        signal.signal(signal.SIGALRM,previous_alarm)
        resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=work is not None and not work.exists())
        save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='phase',required=True)
    q = sub.add_parser('prepare')
    q.add_argument('--output',type=Path,required=True)
    q = sub.add_parser('execute')
    q.add_argument('--plan',type=Path,required=True)
    q.add_argument('--reviewed-plan-sha',required=True)
    q.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B')
    (prepare if args.phase == 'prepare' else execute)(args)


if __name__ == '__main__':
    main()
