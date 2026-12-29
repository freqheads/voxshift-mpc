"""Bounded diagnostic observation of unchanged adaptive71 selection.

This is not a new ranker or quality trial. DSP Lab owns processes, hashes and
temporary workspaces. VoxShift owns the seven existing fixture names, source
observer, exact policy-pairing requirements and interpretation of confirmations.
"""
from pathlib import Path
import argparse
from collections import Counter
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
OWN = ROOT / 'evidence/adaptive73'
PARENT_PLAN = ROOT / 'evidence/adaptive71/tracker-plan01/plan.json'
PARENT_RESULT = ROOT / 'evidence/adaptive71/tracker-run01/result.json'
PARENT_PLAN_SHA = '7061ff5d82780e99fdef913eba13852825bbe898c409c2c6ab7ffe35d6c00697'
PARENT_RESULT_SHA = '6ea72a4c8b44610d36f2a309bf474d3cd262218c60efc075a9e9c2f5fdcf37c3'
CASES = ('weak-F0-dominant-H4-110', 'weak110-H4-fs48000-phase0',
         'weak110-H4-fs48000-phase0.37',
         'weak110-to-pure440-noise0.001-fs44100-phase0.37',
         'weak110-to-pure440-noise0-fs44100-phase0.37',
         'pure-H4-physical440', 'pure-440-fs48000-phase0.37')
ROLES = (dict(id='OFF', selector=0, diagnostic=False),
         dict(id='ON', selector=1, diagnostic=False),
         dict(id='DIAG', selector=1, diagnostic=True))
BOOLS = ('original_eligible', 'eligible', 'finite', 'nonnegative', 'near', 'confidence',
         'score_applicable', 'score_pass', 'multiple_range', 'multiple_close',
         'would_accept', 'scan_reached', 'fit_refined', 'fit_positive', 'fit_usable', 'fit_period_exact')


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
    tracker = load(ROOT / 'research/adaptive71/tracker71.py', 'diagnose73_existing_tracker')
    old, fixtures, metrics, infrastructure = tracker.modules()
    generator = load(HERE / 'observer73.py', 'diagnose73_passive_generator')
    return tracker, old, fixtures, metrics, infrastructure, generator


def prepare(args):
    tracker, old, fixtures, metrics, m, generator = modules()
    need(toolchain()['source_commit'] == tracker.TOOLS, 'Exact tools316 required')
    need(sha256(PARENT_PLAN) == PARENT_PLAN_SHA and sha256(PARENT_RESULT) == PARENT_RESULT_SHA,
         'Sealed parent tracker plan/result changed')
    parent = json.loads(PARENT_PLAN.read_text())
    parent_result = json.loads(PARENT_RESULT.read_text())
    need(parent_result['complete_cohort'] and parent_result['captures_completed'] == 444,
         'Complete parent diagnostic cohort required; failed quality gate is retained')
    need((HERE / 'probe73.cpp').read_text() == generator.build(), 'Exact passive observer derivation required')
    by_id = {spec['id']: spec for spec in fixtures.SPECS}
    recipes = [fixtures.generate(by_id[name])[2] for name in CASES]
    bindings = []
    columns = None
    for pointer in parent_result['cases']:
        if pointer['id'] not in CASES:
            continue
        need(identity(pointer['case_file']) == pointer['case_identity'], 'Parent case identity changed')
        case = json.loads(Path(pointer['case_file']).read_text())
        rows = {row['role']: row for row in case['roles']}
        columns = rows['ON']['metadata']['columns'] if columns is None else columns
        bindings.append(dict(id=case['id'], FP=case['FP'], case=pointer['case_identity'],
            expected={name: {key: rows[name][key] for key in
                ('complete_fullfield_sha256', 'complete_curve_sha256')}
                for name in ('OFF', 'ON')}))
    need(len(bindings) == 14 and len(columns) == 227, 'Seven cases/two FP/227 fields required')
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(), 'Fresh73 plan root required')
    out.mkdir(parents=True)
    source = out / 'freeze/source'
    shutil.copytree(ROOT / tracker.SOURCE, source)
    shutil.copyfile(ROOT / 'research/adaptive71/src/AdaptiveVoiceTracker.h', source / 'AdaptiveVoiceTracker.h')
    inventory = m['inv'].inventory(source)
    need(inventory == parent['projects']['candidate']['inventory'], 'Unchanged tracker71 project required')
    need(m['inv'].inventory(Path(parent['include'])) == parent['header_inventory'], 'Runtime58 inventory changed')
    paths = [Path(__file__), HERE/'policy73.hpp', HERE/'observer73.py', HERE/'probe73.cpp',
        ROOT/'research/adaptive71/probe71.cpp', ROOT/'research/adaptive71/tracker71.py',
        ROOT/'research/adaptive71/fixtures71.py', ROOT/'research/adaptive71/metrics71.py',
        ROOT/'research/adaptive68/fixtures68.py', PARENT_PLAN, PARENT_RESULT,
        *[Path(row['case']['path']) for row in bindings],
        tracker.LOAD, tracker.DEPENDENCIES, tracker.HASH_HELPER,
        ROOT/'research/blocked-pitch/opt40/preserve40.py']
    p = dict(schema='voxshift-adaptive73-policy-diagnostic-plan-v1', status='prepared_no_compile_or_capture',
        recipe=identity(__file__), inputs=[identity(path) for path in dict.fromkeys(paths)],
        tools=toolchain(), compiler=parent['compiler'], system_include=parent['system_include'],
        source=str(source), source_inventory=inventory, framework=parent['framework'],
        support_inventory=parent['support_inventory'], include=parent['include'],
        header_inventory=parent['header_inventory'], runtime_source_commit=parent['runtime_source_commit'],
        flags=parent['flags'], FP=parent['FP'], roles=list(ROLES), fixtures=recipes,
        parent_bindings=bindings, columns=columns,
        base_probe=identity(ROOT/'research/adaptive71/probe71.cpp'),
        diagnostic_probe=identity(HERE/'probe73.cpp'), policy_observer=identity(HERE/'policy73.hpp'),
        builds=6, captures=42, case_FP_cells=14, cases=7, block=128,
        objective='Diagnose current predicates and current confirmation withdrawals. No new policy or quality/CPU acceptance.',
        exact_gates=['OFF/ON complete227fields+curves match their sealed parent71 records',
            'DIAG complete227fields+curves exact to uninstrumentedON before interpretation',
            'Every actual raw publication paired once with source/estimate clocks',
            'CPP reconstructed original period exact to measuredOFF period',
            'CPP predicted choice/period/confidence exact to actualON; mismatch is inconclusive failure, never fitted',
            'Passive short-stage reason counts exactly match all six authoritative tracker71 producer counters'],
        interpretation=dict(shared_fit='Actual C++runtime58 helper; unsupported offsets abstain before invocation.',
            predicates='All later trough independent predicates, source-order first-effective exit and not-reached-after-acceptance are separate.',
            score_applicability='Qualified short fit required; refused/default/raw fallback is never a qualified score.',
            witnesses='At most12 per category; normalized score triplets and source-clock/selection context only, no waveform/stem samples.',
            confirmation='Count all withdrawals by exact current gate causes. Retain previous/current/next actual publication context at first12.',
            gap_durations='Confirmed-availability gaps start only after a prior available frame and end at next available or transport end. Cold unconfirmed prefix is separate. Body/tail projections count both started and overlapping runs with clipped durations; crossing-run counts are not additive. Unconfirmed tail is not an audible-silence or active-continuity failure.',
            inherited_quality='All parent71 failures remain failed; this diagnostic neither replaces nor relaxes them.'),
        bounds=dict(outer_seconds=600, compile_seconds=90, capture_seconds=60, serial=True),
        renderer=False, private_audio=False, device=False, CPU_timing=False, policy_changed=False,
        cleanup='DSP Lab contexts remove source/header copies,binaries,227traces,curves and full diagnosticJSONL percase/finally. Retain scalar counts/hashes and bounded witnesses only.')
    shutil.copyfile(__file__, out/'diagnose73.used.py')
    write_json(out/'plan.json', p)
    print(json.dumps(identity(out/'plan.json')))


def confirmation_gaps(available, rate, body):
    """VoxShift confirmed-evidence continuity, without treating cold/tail as failures."""
    available = np.asarray(available, dtype=bool)
    frames = len(available)
    need(frames > 0 and 0 <= body <= frames and rate > 0, 'Actual confirmation geometry required')
    acquired = np.flatnonzero(available)
    prefix = int(acquired[0]) if len(acquired) else frames
    starts = np.flatnonzero(np.r_[False, available[:-1] & ~available[1:]])
    recoveries = np.flatnonzero(available & np.r_[True, ~available[:-1]])
    runs = []
    for start_value in starts:
        start = int(start_value)
        ordinal = int(np.searchsorted(recoveries, start, side='right'))
        recovered = ordinal < len(recoveries)
        stop = int(recoveries[ordinal]) if recovered else frames
        runs.append(dict(start=start, stop=stop, recovered=recovered))
    regions = {}
    for name, lo, hi in (('whole_transport',0,frames),('active_body',0,body),('appended_tail_and_framing',body,frames)):
        overlap = [row for row in runs if row['start'] < hi and row['stop'] > lo]
        lengths = [min(row['stop'],hi)-max(row['start'],lo) for row in overlap]
        total = int(sum(lengths)); maximum = int(max(lengths,default=0))
        regions[name] = dict(start_frame=lo,stop_frame=hi,
            available_frames=int(np.count_nonzero(available[lo:hi])),
            cold_unconfirmed_prefix_overlap_frames=max(0,min(prefix,hi)-lo),
            gap_runs_started_here=sum(lo <= row['start'] < hi for row in runs),
            gap_runs_overlapping_here=len(overlap),
            gap_total_frames=total,gap_maximum_frames=maximum,
            gap_total_ms=total*1000./rate,gap_maximum_ms=maximum*1000./rate,
            runs_continuing_past_partition_end=sum(row['stop'] > hi for row in overlap),
            runs_unavailable_through_partition_end=sum(row['stop'] >= hi for row in overlap),
            runs_recovered_inside_partition=sum(row['recovered'] and row['stop'] < hi for row in overlap))
        need(regions[name]['available_frames']+regions[name]['cold_unconfirmed_prefix_overlap_frames']+total == hi-lo,
             'Every frame must be available, cold-prefix-unconfirmed or in a post-acquisition gap')
    return dict(first_available_frame=prefix if len(acquired) else None,never_acquired=not bool(len(acquired)),
        cold_unconfirmed_prefix_frames=prefix,cold_unconfirmed_prefix_ms=prefix*1000./rate,
        gap_runs_after_prior_availability=len(runs),
        runs_right_censored_at_transport_end=sum(not row['recovered'] for row in runs),
        partitions=regions,
        semantics='Half-open source-frame intervals. Cold prefix ends at first available confirmation regardless of pitch accuracy. Gap start requires a previous available frame. Counts of overlapping body/tail runs are not additive. Appended-tail unavailable evidence is descriptive, not an active-signal failure.',
        gaps_are_not_audio_silence_or_callback_misses=True,quality_acceptance=False)


def summarize_policy(path, off, on, columns, recipe, metadata):
    ix = {name: i for i, name in enumerate(columns)}
    publications = np.flatnonzero(on[:, ix['full_range_updated']] == 1.)
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    need(len(rows) == len(publications) == metadata['publications'], 'Every actual publication required')
    counters, short_reasons, effective, fit_status, long_fit_status = Counter(), Counter(), Counter(), Counter(), Counter()
    witnesses = {name: [] for name in ('unsupported_offset', 'refused_nonpositive_fit', 'fit_period_mismatch',
        'eligible_family_score_rejected', 'actual_rerank', 'no_eligible_family', 'long_fit_refused')}
    def witness(category, row, candidate=None):
        if len(witnesses[category]) < 12:
            fields = ('frame','samples_seen','estimate_sample','original_short_lag','actual_chosen_lag',
                      'actual_selection_hz','confirmed_available','confirmed_hz','stable_estimates',
                      'short_reason','short','global_minimum','predicted_chosen_lag','predicted_period','predicted_confidence')
            value = {name: row[name] for name in fields if name in row}
            value['actual_OFF_period'] = float(off[row['frame'], ix['selection_period_samples']])
            if candidate is not None:
                value['later'] = candidate
            witnesses[category].append(value)
    for row, frame_value in zip(rows, publications):
        frame = int(frame_value)
        need(row['frame'] == frame and row['samples_seen'] == on[frame, ix['samples_seen']]
             and row['estimate_sample'] == on[frame, ix['full_range_estimate_sample']], 'Source-clock pairing differs')
        need(row['original_short_lag'] == off[frame, ix['yin_selected_lag']]
             and row['original_eligible_count'] == off[frame, ix['yin_near_minimum_troughs']],
             'Original winner/count differ from measuredOFF')
        need(row['actual_chosen_lag'] == on[frame, ix['yin_selected_lag']]
             and row['predicted_chosen_lag'] == on[frame, ix['yin_selected_lag']]
             and row['predicted_period'] == on[frame, ix['selection_period_samples']]
             and row['predicted_confidence'] == on[frame, ix['selection_confidence']],
             'Passive C++prediction does not exactly match actualON; no reason inference permitted')
        counters['publications'] += 1
        short_reasons[row['short_reason']] += 1
        if row['original_short_lag']:
            need(row['short']['period'] == off[frame, ix['selection_period_samples']],
                 'Passive original period does not exactly match actualOFF; no inference permitted')
            fit_status[str(row['short']['fit_status'])] += 1
        if row['short_reason'] in witnesses:
            witness(row['short_reason'], row)
        family = []
        for candidate in row['candidates']:
            counters['later_troughs'] += 1
            for name in BOOLS:
                counters[name + '_true'] += int(candidate[name])
            effective[candidate['effective_reason']] += 1
            if candidate['eligible'] and candidate['multiple_range'] and candidate['multiple_close']:
                family.append(candidate)
                counters['eligible_family_candidates'] += 1
                long_fit_status[str(candidate['fit_status'])] += 1
                if candidate['score_applicable'] and not candidate['score_pass']:
                    counters['eligible_family_score_rejected'] += 1
                    witness('eligible_family_score_rejected', row, candidate)
                if not candidate['fit_refined']:
                    counters['eligible_family_long_fit_refused'] += 1
                    witness('long_fit_refused', row, candidate)
        if row['original_short_lag'] and not family:
            counters['publications_without_eligible_family'] += 1
            witness('no_eligible_family', row)
        if row['predicted_chosen_lag'] != row['original_short_lag']:
            counters['actual_rerank_publications'] += 1
            chosen = next(c for c in row['candidates'] if c['lag'] == row['predicted_chosen_lag'])
            witness('actual_rerank', row, chosen)
    need(counters['later_troughs'] == metadata['later_trough_records'], 'All later troughs accounted')
    available = on[:, ix['confirmed_available']] == 1.
    withdrawals = np.flatnonzero(np.r_[False, available[:-1] & ~available[1:]])
    causes, examples = Counter(), []
    for value in withdrawals:
        frame = int(value)
        updated = on[frame, ix['full_range_updated']] == 1.
        voiced = on[frame, ix['selection_voiced']] == 1.
        confidence = on[frame, ix['selection_confidence']]
        stable = on[frame, ix['stable_yin_estimates']]
        cause = 'selection_unvoiced' if not voiced else 'confidence_below_0.90' if confidence < .9 else 'stable_estimates_below2' if stable < 2 else 'unexplained_current_gate'
        causes[cause] += 1
        causes['selection_unvoiced_independent'] += int(not voiced)
        causes['confidence_below_0.90_independent'] += int(confidence < .9)
        causes['stable_estimates_below2_independent'] += int(stable < 2)
        causes['stable_count_exactly1'] += int(stable == 1)
        causes['raw_not_ready_independent'] += int(on[frame, ix['full_range_ready']] != 1.)
        causes['crossing_conflict_observed_not_a_veto'] += int(on[frame, ix['crossing_yin_conflict']] == 1.)
        causes['at_raw_publication' if updated else 'outside_raw_publication'] += 1
        ordinal = int(np.searchsorted(publications, frame))
        previous = rows[ordinal-1] if ordinal > 0 else None
        current = rows[ordinal] if ordinal < len(rows) and rows[ordinal]['frame'] == frame else None
        next_ordinal = ordinal+1 if current is not None else ordinal
        following = rows[next_ordinal] if next_ordinal < len(rows) else None
        switched = bool(current and previous and current['actual_chosen_lag'] != previous['actual_chosen_lag'])
        causes['withdrawals_with_changed_chosen_integer_lag'] += int(switched)
        if current and previous and current['actual_selection_hz'] > 0 and previous['actual_selection_hz'] > 0:
            cents = abs(1200.*np.log2(current['actual_selection_hz']/previous['actual_selection_hz']))
            causes['withdrawals_with_selected_jump_over35c'] += int(cents > 35.)
        if len(examples) < 12:
            names = ('frame','samples_seen','estimate_sample','original_short_lag','actual_chosen_lag',
                     'actual_selection_hz','confirmed_available','confirmed_hz','stable_estimates','short_reason')
            examples.append(dict(frame=frame, cause=cause, on_actual_publication=bool(updated),
                current_conflict=bool(on[frame, ix['crossing_yin_conflict']]),
                conflict_policy='preferStableYinOnCrossingConflict=true; conflict alone is not a veto',
                context={label: {key: entry[key] for key in names} if entry else None
                         for label, entry in (('previous', previous), ('current', current), ('next', following))}))
    return dict(publications=len(rows), counters=dict(counters), short_reasons=dict(short_reasons),
        short_fit_status=dict(fit_status), eligible_family_long_fit_status=dict(long_fit_status),
        first_effective_later_reason=dict(effective), witnesses=witnesses,
        confirmation_withdrawals=dict(total=int(len(withdrawals)), causes=dict(causes), first12=examples),
        confirmation_gap_durations=confirmation_gaps(available,recipe['rate'],recipe['body_frames']),
        exact_current_outputs_verified=True, inherited_quality_acceptance=False,
        waveform_or_dense_curves_retained=False, CPU_timing=False)


def execute(args):
    tracker, old, fixtures, metrics, m, generator = modules()
    need(sha256(args.plan) == args.reviewed_plan_sha, 'Exact reviewed73 plan required')
    p = json.loads(args.plan.read_text())
    need(p['recipe'] == identity(__file__) and p['tools'] == toolchain(), 'Bound recipe/tools changed')
    for item in p['inputs'] + [p['compiler']]:
        need(identity(item['path']) == item, 'Bound73 source changed: ' + item['path'])
    need(p['captures'] == 42 and p['builds'] == 6 and p['roles'] == list(ROLES)
         and tuple(row['id'] for row in p['fixtures']) == CASES, 'Fixed73 diagnostic cohort changed')
    need(m['inv'].inventory(Path(p['source'])) == p['source_inventory']
         and m['inv'].inventory(Path(p['include'])) == p['header_inventory'], 'Frozen73 source/runtime changed')
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(), 'Fresh73 result root required')
    out.mkdir(parents=True)
    report = dict(schema='voxshift-adaptive73-policy-diagnostic-result-v1', status='started', plan=identity(args.plan),
        builds=[], cases=[], checks=[], failures=[], captures_started=0, captures_completed=0,
        renderer=False, policy_changed=False, private_audio=False, device=False, CPU_timing=False)
    save = lambda: write_json(out/'result.json', report)
    def check(value, label, **details):
        row = dict(passed=bool(value), label=label, **details)
        report['checks'].append(row)
        if not value:
            report['failures'].append(row)
        save()
        need(value, label)
    started = time.monotonic()
    deadline = started+600
    previous_alarm = signal.getsignal(signal.SIGALRM)
    core = resource.getrlimit(resource.RLIMIT_CORE)
    work = None
    mappings = []
    def expired(signum, frame):
        raise TimeoutError('Declared73 600second bound exhausted')
    def remaining(limit):
        left = deadline-time.monotonic()-2.
        need(left > 0., 'Declared73 diagnostic bound exhausted')
        return min(float(limit), left)
    signal.signal(signal.SIGALRM, expired);signal.alarm(600)
    resource.setrlimit(resource.RLIMIT_CORE, (0, core[1]))
    try:
        with audio_workspace() as work:
            report['owned_workspace'] = str(work)
            sdk = work/'project'
            shutil.copytree(p['source'], sdk/tracker.SOURCE)
            shutil.copytree(p['framework'], sdk/'framework')
            shutil.copytree(p['include'], work/'include')
            need(m['inv'].inventory(sdk/tracker.SOURCE) == p['source_inventory']
                 and m['inv'].inventory(sdk/'framework') == p['support_inventory']['framework']
                 and m['inv'].inventory(work/'include') == p['header_inventory'],
                 'Exported project/framework/runtime inventory changed')
            probes = work/'probes';probes.mkdir()
            for name in ('base_probe','diagnostic_probe','policy_observer'):
                shutil.copyfile(p[name]['path'], probes/Path(p[name]['path']).name)
            binding_by_case = {(row['FP'], row['id']): row for row in p['parent_bindings']}
            by_id = {spec['id']: spec for spec in fixtures.SPECS}
            for fp in p['FP']:
                binaries = {}
                for role in p['roles']:
                    name = fp['id']+'-'+role['id'];binary = work/name;dep = out/(name+'.d')
                    flags = [*p['flags'], *fp['flags'], '-D'+tracker.MACRO+'='+str(role['selector'])]
                    probe = probes/Path(p['diagnostic_probe' if role['diagnostic'] else 'base_probe']['path']).name
                    argv = [p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*flags,
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-isystem',p['system_include'],
                        '-I'+str(sdk/tracker.SOURCE),'-I'+str(sdk/'framework'),'-I'+str(work/'include'),
                        '-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row = dict(id=name, argv=argv);report['builds'].append(row);save()
                    child = run_case(argv,capture_output=True,text=True,timeout=remaining(90))
                    row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);save();child.check_returncode()
                    binding = m['dependencies'].Role(name,sdk,work/'include',p['runtime_source_commit'],tuple(flags),
                        p['source_inventory'],p['header_inventory'],p['support_inventory'])
                    extras = {probe:sha256(probe)}
                    if role['diagnostic']:
                        extras[probes/'policy73.hpp'] = sha256(probes/'policy73.hpp')
                    row.update(binary_sha256=sha256(binary),dependencies=m['dependencies'].prove_dependencies(dep,binding,extra_sources=extras))
                    binaries[role['id']] = binary;save()
                for recipe in p['fixtures']:
                    audio, truth, generated = fixtures.generate(by_id[recipe['id']])
                    need(generated == recipe, 'Frozen73 fixture changed')
                    case = dict(id=recipe['id'], FP=fp['id'], input=recipe, roles=[])
                    case_path = out/(fp['id']+'-'+recipe['id']+'.json')
                    pointer = dict(id=recipe['id'],FP=fp['id'],case_file=str(case_path));report['cases'].append(pointer)
                    with audio_workspace() as scratch:
                        pointer['owned_workspace'] = case['owned_workspace'] = str(scratch)
                        matrices = {}
                        for role in p['roles']:
                            trace = scratch/(role['id']+'.f64');curve = scratch/(role['id']+'.curves');policy = scratch/'policy.jsonl'
                            argv = [str(binaries[role['id']]),str(recipe['rate']),'128',str(trace),str(curve)]
                            if role['diagnostic']:
                                argv.append(str(policy))
                            report['active_capture'] = dict(id=recipe['id'],FP=fp['id'],role=role['id']);report['captures_started'] += 1;save()
                            child = run_case(argv,input=audio.tobytes(order='C'),capture_output=True,timeout=remaining(60))
                            need(child.returncode == 0, 'Tracker73 child failure: '+child.stderr.decode(errors='replace'))
                            metadata = json.loads(child.stdout);report['captures_completed'] += 1
                            columns = metadata['columns']
                            check(metadata['frames'] == len(audio) and metadata['rate'] == recipe['rate']
                                and metadata['block'] == 128 and columns == p['columns']
                                and metadata['selector'] == role['selector'] and not metadata['truth_input']
                                and not metadata['renderer_called'] and not metadata['CPU_timing']
                                and metadata['actual_engine_Section'] and metadata['stable_energy_reference']
                                and metadata['prefer_stable_YIN_on_crossing_conflict'] and metadata['RNE_each_callback']
                                and metadata['analysis_band_hz'] == [70,15000]
                                and trace.stat().st_size == len(audio)*len(columns)*8,
                                'Complete fixed tracker observations',id=recipe['id'],FP=fp['id'],role=role['id'])
                            row = dict(role=role['id'],metadata=metadata,complete_fullfield_sha256=sha256(trace),
                                complete_curve_sha256=sha256(curve),complete_fullfield_bytes=trace.stat().st_size,
                                complete_curve_bytes=curve.stat().st_size)
                            case['roles'].append(row)
                            if not role['diagnostic']:
                                expected = binding_by_case[(fp['id'],recipe['id'])]['expected'][role['id']]
                                check(all(row[key] == expected[key] for key in expected), 'Current OFF/ON match sealed parent71 payloads',
                                      id=recipe['id'],FP=fp['id'],role=role['id'])
                            else:
                                base = case['roles'][1]
                                check(all(row[key] == base[key] for key in ('complete_fullfield_sha256','complete_curve_sha256')),
                                      'Passive DIAG leaves all227 fields and complete curves exact',id=recipe['id'],FP=fp['id'])
                            matrix = np.memmap(trace,dtype='=f8',mode='r',shape=(len(audio),len(columns)))
                            matrices[role['id']] = matrix;mappings.append(matrix)
                            if role['diagnostic']:
                                row['policy_jsonl_sha256'] = sha256(policy)
                                case['diagnosis'] = summarize_policy(policy,matrices['OFF'],matrices['ON'],columns,recipe,metadata['policy73'])
                                check(case['diagnosis']['exact_current_outputs_verified'], 'ActualOFF period and actualON policy prediction exact',
                                      id=recipe['id'],FP=fp['id'])
                                check(case['diagnosis']['counters'].get('actual_rerank_publications',0)
                                    == metadata['diagnostics']['reranked_publications'],
                                    'Passive accepted-choice count matches tracker71 producer',id=recipe['id'],FP=fp['id'])
                                reasons = case['diagnosis']['short_reasons']
                                observed = dict(eligible_winner_publications=sum(count for name,count in reasons.items() if name != 'no_original_winner'),
                                    unsupported_selected_offset_publications=reasons.get('unsupported_offset',0),
                                    refused_fit_publications=reasons.get('refused_nonpositive_fit',0),
                                    period_mismatch_publications=reasons.get('fit_period_mismatch',0),
                                    supported_fit_publications=reasons.get('supported',0),
                                    reranked_publications=case['diagnosis']['counters'].get('actual_rerank_publications',0))
                                check(observed == metadata['diagnostics'],
                                      'All passive short-stage counts match authoritative tracker71 counters',
                                      id=recipe['id'],FP=fp['id'],passive_counts=observed,producer_counts=metadata['diagnostics'])
                            write_json(case_path,case);save()
                        for matrix in matrices.values():
                            matrix._mmap.close();mappings = [item for item in mappings if item is not matrix]
                    pointer['owned_workspace_removed'] = case['owned_workspace_removed'] = not scratch.exists()
                    write_json(case_path,case);pointer['case_identity'] = identity(case_path);report['active_capture'] = None;save()
            need(len(report['builds']) == 6 and report['captures_completed'] == 42 and len(report['cases']) == 14,
                 'Complete73 fixed diagnostic cohort required')
            for item in p['inputs']:
                need(identity(item['path']) == item, 'Bound73 source changed during run')
            report.update(status='complete_diagnostic_no_policy_change',complete_cohort=True,passed=not report['failures'],
                quality_acceptance=False, inherited_tracker71_quality_gate=False,CPU_acceptance=False)
    except BaseException as error:
        report.update(status='failed_or_incomplete_retained',complete_cohort=False,passed=False,
            error_type=type(error).__name__,error=str(error));raise
    finally:
        for matrix in mappings:
            if not matrix._mmap.closed:
                matrix._mmap.close()
        signal.alarm(0);signal.signal(signal.SIGALRM,previous_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=work is not None and not work.exists());save()


def main():
    parser = argparse.ArgumentParser(description=__doc__);sub = parser.add_subparsers(dest='phase',required=True)
    q = sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True)
    q = sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    args = parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B')
    (prepare if args.phase == 'prepare' else execute)(args)


if __name__ == '__main__':
    main()
