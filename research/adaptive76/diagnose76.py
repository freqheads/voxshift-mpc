"""Frozen, unchanged-output diagnostic of VoxShift75's proposal verification.

The local adapter owns the 227-field tracker schema, chosen fixtures, source
selection and truth/event interpretation. DSP Lab owns the history, interpolation,
residual mechanism, subprocess execution, provenance and temporary workspaces.
Preparation does not compile or execute tracker/replay programs.
"""
from pathlib import Path
import argparse
from collections import Counter
import importlib.util
import json
import math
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
OWN = ROOT/'evidence/adaptive76'
P75 = ROOT/'evidence/adaptive75/qualification-plan01/plan.json'
R75 = ROOT/'evidence/adaptive75/qualification-run01/result.json'
S75 = ROOT/'evidence/adaptive75/summary.json'
P75_SHA = 'e35911a59dcb1e3ae695cb2fd8b4bf8ba28ed5b076226d1c54e27cf7d1c087c6'
R75_SHA = '2789217958cbf8c277e7f47e0ff80a0c1a4477b3c4cc2a26525246968a908186'
SOURCE75_SHA = '2fb66da4530803f934f04818c0205e550b138514c2a22449159a62a08b2f2122'
PROBE75_SHA = '7d894431103a5f707ee14ea0c7ba9ddf41fc2a6975b27372d106418f45207be4'
TOOLS = '3160e600016fb92effabd4c3dd222598dac817c8'
RUNTIME = '58b0d3df78611089b80d910fad3a3295360c69d2'
RESIDUAL = 'ba56fc26edd4caffe108a98ee1c9f322a1809505'
QUERY_FIELDS = (
    'frame','samples_seen','estimate_sample','earliest_lag','proposed_lag',
    'period_multiple','earliest_period','proposed_long_period','derived_short_period',
    'reference_energy','short_squared_error','long_squared_error','normalized_short',
    'normalized_long','residual_status','residual_read_calls','written_history_samples',
    'maximum_readable_age','reference_pairs','completed_pairs','minimum_tap_age',
    'maximum_tap_age','disposition','proposed_by71','earliest_hz','earliest_confidence',
    'read_requests','successful_reads')
PREFIX = ('frame','samples_seen','estimate_sample','earliest_period','earliest_hz',
    'earliest_confidence','earliest_exact','original32_exact','original_read_requests',
    'original_successful_reads','minimum_tap_age','maximum_tap_age','quarter_sum_energy',
    'quarter_sum_short_error','quarter_sum_long_error','tap_accumulations')
SCORE_FIELDS = ('long_offset_samples','status','pairs','reference_energy','short_squared_error',
    'long_squared_error','normalized_short','normalized_long','mean_reference_energy',
    'pair_count_rms_energy_floor','passes_pair_count_rms_energy','hypothetical_keep_pair_count_rms',
    'literal32_sum_energy_floor','passes_literal32_sum_energy','hypothetical_keep_literal32_sum',
    'read_requests','successful_reads','minimum_tap_age','maximum_tap_age',
    'short_period_samples','long_period_samples','completed_pairs')
SCORE_NAMES = ('original32','nested63','contiguous','offset_minus_half',
    'offset_minus_quarter','offset_plus_quarter','offset_plus_half')
QUARTER_FIELDS = ('reference_energy','short_squared_error','long_squared_error',
    'normalized_short','normalized_long','mean_reference_energy')
OUTPUT_COLUMNS = len(PREFIX)+len(SCORE_NAMES)*len(SCORE_FIELDS)+4*len(QUARTER_FIELDS)+96
MAX_QUERY_ROWS = 4096
MAX_WITNESSES = 8
HYPOTHETICAL_POLICY = dict(normalized_short_floor=1.e-6, long_score_factor=4.,
    pair_count_rms_energy='E > pairs*1e-10, equivalent to mean reference energy >1e-10 (1e-5 RMS)',
    literal32_sum_energy='E >32*1e-10, separately labelled; not the same RMS floor when pairs !=32',
    shipping_policy_changed=False, thresholds_fit_from_diagnostic=False)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def modules():
    source = load(ROOT/'research/adaptive75/qualify75.py','diagnose76_parent75')
    previous, tracker, fixtures, metrics, infrastructure, nulls, gaps, observer, audit = source.modules()
    return source, previous, tracker, fixtures, infrastructure, nulls


def fixture_ids(fixtures):
    """A fixed subset of existing recipes, selected by names, never outcomes."""
    ids = [row['id'] for row in fixtures if row['kind']=='weak_to_absent']
    ids += [row['id'] for row in fixtures if row['kind']=='dominance' and row['id'].startswith('dominance110-')]
    ids += [row['id'] for row in fixtures if row['kind']=='octave' and row['id'].startswith('true-octave-')]
    ids += ['weak-F0-dominant-H4-110','pure-H4-physical440','sine-65',
        'pure400-fs44100-phase0','pure400-fs44100-phase0.37','noise-only','silence']
    need(len(ids)==len(set(ids))==31,'Exact31-fixture prospective subset changed')
    need(all(name in {row['id'] for row in fixtures} for name in ids),'Missing existing fixture')
    return ids


def grids(window):
    need(type(window) is int and 48<=window<=768,'Declared existing window required')
    original = [8+i*(window-17)//31 for i in range(32)]
    nested = sorted(original+[(a+b)//2 for a,b in zip(original,original[1:])])
    dense = list(range(8,window-8))
    need(len(set(original))==32 and len(set(nested))==63 and set(original)<=set(nested)
         and min(nested)==8 and max(nested)==window-9,'Distinct nested support changed')
    return dict(original32=original,nested63=nested,contiguous=dense)


def hypothetical(score, pairs):
    """Scalar accounting only; never called by a tracker or renderer."""
    need(type(pairs) is int and pairs>0,'Positive pair count required')
    usable = score['status']==0
    energy = score.get('reference_energy')
    finite = usable and all(isinstance(score.get(key),(int,float)) and math.isfinite(score[key])
        for key in ('reference_energy','normalized_short','normalized_long'))
    residual = finite and score['normalized_short']>1.e-6 and score['normalized_short']>4.*score['normalized_long']
    return dict(mean_reference_energy=energy/pairs if finite else None,
        pair_count_rms_energy_floor=pairs*1.e-10,literal32_sum_energy_floor=32.*1.e-10,
        passes_pair_count_rms_energy=bool(finite and energy>pairs*1.e-10),
        passes_literal32_sum_energy=bool(finite and energy>32.*1.e-10),
        hypothetical_keep_pair_count_rms=bool(residual and energy>pairs*1.e-10),
        hypothetical_keep_literal32_sum=bool(residual and energy>32.*1.e-10))


def pack_queries(records):
    need(len(records)<=MAX_QUERY_ROWS,'Per-case proposal count exceeds frozen bound')
    array = np.empty((len(records),len(QUERY_FIELDS)),dtype='=f8')
    last = -1
    for index,row in enumerate(records):
        need(type(row['frame']) is int and row['frame']>last,'Proposal rows must be chronological')
        need(row['residual_status']==0 and row['disposition'] in (1,2) and row['reference_pairs']==32,
             'Frozen75 subset has only supported usable proposals')
        need(row['completed_pairs']==32 and row['residual_read_calls']==row['read_requests']==row['successful_reads']==96,
             'Frozen original32 comparison incomplete')
        array[index] = [int(row[name]) if name=='proposed_by71' else row[name] for name in QUERY_FIELDS]
        need(np.isfinite(array[index]).all(),'Original query must contain finite scalar observations')
        last = row['frame']
    return array


def score_dict(row, index):
    first = len(PREFIX)+index*len(SCORE_FIELDS)
    values = row[first:first+len(SCORE_FIELDS)]
    return {key:float(value) if math.isfinite(value) else None for key,value in zip(SCORE_FIELDS,values)}


def finite_json(value):
    if isinstance(value,dict):return {key:finite_json(item) for key,item in value.items()}
    if isinstance(value,(list,tuple)):return [finite_json(item) for item in value]
    if isinstance(value,np.generic):value=value.item()
    return value if not isinstance(value,float) or math.isfinite(value) else None


def correct(hz, truth):
    return truth>0. and hz>0. and math.isfinite(hz) and abs(1200.*math.log2(hz/truth))<=35.


def classify(record, truth):
    if not truth>0.:return 'inactive_truth'
    before,proposal = correct(record['earliest_hz'],truth),correct(record['proposed_hz'],truth)
    if proposal and not before:return 'long_correct_earliest_wrong'
    if before and not proposal:return 'earliest_correct_long_wrong'
    return 'both_correct' if before and proposal else 'both_wrong'


def summarize(records, output, truth, recipe, ages):
    """Descriptive evidence only. No acceptance decision or new tracker choice."""
    need(output.shape==(len(records),OUTPUT_COLUMNS),'Exact bounded replay output schema required')
    need(np.array_equal(output[:,0],np.asarray([row['frame'] for row in records],dtype=float)),'Replay query clocks differ')
    need(not len(output) or (np.all(output[:,6:8]==1.) and np.isfinite(output[:,:16]).all()),
         'Independent original/earliest controls failed')
    classes,contrasts,statuses = Counter(),{name:Counter() for name in SCORE_NAMES},{name:Counter() for name in SCORE_NAMES}
    witness_buckets = dict(false_veto=[],correct_veto=[],accepted_wrong=[],event_context=[])
    taps = 0
    source_events = [row for row in recipe['events'] if row['kind'] not in ('cold_onset','appended_zero_tail')]
    pair_first = len(PREFIX)+len(SCORE_NAMES)*len(SCORE_FIELDS)+4*len(QUARTER_FIELDS)
    for record,row in zip(records,output):
        frame = record['frame']; category = classify(record,float(truth[frame])); veto = record['disposition']==2
        classes[('veto_' if veto else 'accept_')+category] += 1
        alternatives = {}
        for index,name in enumerate(SCORE_NAMES):
            s = score_dict(row,index);pairs=int(s['pairs']);expected=hypothetical(s,pairs)
            expected_pairs=32 if index==0 or index>=3 else 63 if index==1 else int(ages[-1])-int(ages[0])+1
            need(pairs==expected_pairs and s['status'] in range(7),'Alternative grid/status changed')
            need(s['read_requests']>=s['successful_reads']>=0 and s['read_requests']<=3*pairs,
                 'Alternative work counters exceed declared pair cap')
            need(s['completed_pairs']==pairs if s['status']==0 else s['completed_pairs']<=pairs,
                 'Alternative pair accounting changed')
            for key,value in expected.items():
                if key.startswith('hypothetical_') or key.startswith('passes_'):
                    need(s[key]==float(value),'Replay energy/decision accounting changed: '+key)
                else:
                    need(s[key]==value,'Replay mean/floor accounting changed: '+key)
            statuses[name][str(int(s['status']))] += 1
            alternatives[name] = s
            contrasts[name][('veto_' if veto else 'accept_')+category] += 1
            for mode in ('pair_count_rms','literal32_sum'):
                contrasts[name][category+'_'+mode+'_would_keep'] += int(s['hypothetical_keep_'+mode])
        original=alternatives['original32']
        need(all(original[key]==record[key] for key in
             ('reference_energy','short_squared_error','long_squared_error','normalized_short','normalized_long')),
             'Independent original32 scalar payload differs')
        need(original['read_requests']==record['read_requests'] and original['successful_reads']==record['successful_reads']
             and original['minimum_tap_age']==record['minimum_tap_age'] and original['maximum_tap_age']==record['maximum_tap_age'],
             'Independent original32 support/work differs')
        need(alternatives['original32']['hypothetical_keep_pair_count_rms']==float(not veto),
             'Original32 literal keep decision not reconstructed')
        taps += int(row[15])
        oldest = frame+1-int(row[11]);newest = frame+1-int(row[10])
        events = [event for event in source_events if oldest<=event['frame']<=newest]
        bucket = ('false_veto' if veto and category=='long_correct_earliest_wrong' else
                  'correct_veto' if veto and category=='earliest_correct_long_wrong' else
                  'accepted_wrong' if not veto and category=='earliest_correct_long_wrong' else
                  'event_context' if events else None)
        if bucket and len(witness_buckets[bucket])<MAX_WITNESSES//4:
            quarters = row[len(PREFIX)+len(SCORE_NAMES)*len(SCORE_FIELDS):pair_first].reshape(4,6)
            contributions = row[pair_first:].reshape(32,3)
            witness_buckets[bucket].append(dict(frame=frame,truth_hz=float(truth[frame]),category=category,
                original_disposition=record['disposition'],proposed_by71=record['proposed_by71'],
                earliest_hz=record['earliest_hz'],proposed_hz=record['proposed_hz'],
                earliest_period=record['earliest_period'],proposed_long_period=record['proposed_long_period'],
                derived_short_period=record['derived_short_period'],
                support_source_frame_interval=[oldest,newest],authored_events_in_support=events,
                support_event_is_not_filtered_stationarity_certificate=True,
                alternatives=alternatives,
                chronological_age_quarters=[dict(zip(QUARTER_FIELDS,map(float,part))) for part in quarters],
                original32_age_contributions=[dict(age=age,reference_energy=float(part[0]),
                    short_squared_error=float(part[1]),long_squared_error=float(part[2])) for age,part in zip(ages,contributions)]))
    witnesses=[row for bucket in witness_buckets.values() for row in bucket]
    need(len(witnesses)<=MAX_WITNESSES,'Bounded witness retention exceeded')
    return finite_json(dict(proposals=len(records),classes=dict(classes),status_counts={k:dict(v) for k,v in statuses.items()},
        contrasts={k:dict(v) for k,v in contrasts.items()},tap_accumulations=taps,witnesses=witnesses,
        original32_and_earliest_independent_exact=True,policy=HYPOTHETICAL_POLICY,
        interpretation='Offline same-frame35-cent truth categories; no alternative selected by the actual tracker; correlated samples are not independent confidence trials'))


def prepare(args):
    need(toolchain()['source_commit']==TOOLS,'Exact tools316 interpreter required')
    need(sha256(P75)==P75_SHA and sha256(R75)==R75_SHA,'Sealed75 plan/result changed')
    old = json.loads(P75.read_text()); archive = json.loads(R75.read_text());summary=json.loads(S75.read_text())
    need(archive['complete_cohort'] and archive['captures_completed']==924,'Prior75 failures must remain retained')
    need(sha256(ROOT/'research/adaptive75/src/AdaptiveVoiceTracker.h')==SOURCE75_SHA
         and sha256(ROOT/'research/adaptive75/probe75.cpp')==PROBE75_SHA,'Exact75 source/probe required')
    _,previous,tracker,fixtures,m,nulls=modules()
    entries=previous.entries(fixtures,nulls)
    generated={module.generate(spec)[2]['id']:(module,spec,module.generate(spec)[2]) for module,spec in entries}
    need([generated[row['id']][2] for row in old['fixtures']]==old['fixtures'],'All154 immutable recipes changed')
    ids=fixture_ids(old['fixtures']);recipes=[generated[name][2] for name in ids]
    installs=json.loads(args.shared_install.read_text())
    need(installs['base']['toolchain']['source_commit']==RUNTIME and installs['parabolic']['toolchain']['source_commit']==TOOLS
         and installs['extension']['toolchain']['source_commit']==RESIDUAL,'Exact three-origin75 composition required')
    for entry in installs.values():
        if isinstance(entry,dict) and 'toolchain' in entry:
            need(not entry['toolchain'].get('editable_install'),'Published fresh installations required')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned76 plan path required')
    out.mkdir(parents=True)
    include=out/'freeze/include';shutil.copytree(installs['base']['include'],include)
    for origin,name in (('parabolic','runtime_parabolic_minimum.hpp'),('extension','runtime_period_residual.hpp')):
        entry=installs[origin];path=Path(entry['include'])/'dsp_lab'/name
        need(identity(path)==entry['header'],'Fresh installed helper identity changed')
        shutil.copyfile(path,include/'dsp_lab'/name)
    need(m['inv'].inventory(include)==old['header_inventory'],'Exact75 composed66 headers required')
    source=out/'freeze/source';shutil.copytree(ROOT/tracker.SOURCE,source)
    shutil.copyfile(ROOT/'research/adaptive75/src/AdaptiveVoiceTracker.h',source/'AdaptiveVoiceTracker.h')
    need(m['inv'].inventory(source)==old['projects']['candidate']['inventory'],'Exact75candidate source inventory required')
    framework=out/'freeze/framework';shutil.copytree(ROOT/'framework',framework)
    need(m['inv'].inventory(framework)==old['support_inventory']['framework'],'Exact75 framework inventory required')
    bindings=[]
    for fp in old['FP']:
        for name in ids:
            pointer=next(row for row in summary['cases'] if row['id']==name and row['FP']==fp['id'])
            path=ROOT/pointer['raw_case']['path'];need(identity(path)==dict(pointer['raw_case'],path=str(path.resolve())),'Archived75 scalar case changed')
            case=json.loads(path.read_text());role=case['roles'][2]
            need(role['role']=='ON' and case['input']==generated[name][2],'Archived75ON role/recipe changed')
            bindings.append(dict(id=name,FP=fp['id'],case=identity(path),expected={key:role[key] for key in
                ('metadata','complete_fullfield_sha256','complete_curve_sha256','guard_payload_sha256','guard_payload_bytes')},
                proposals=role['metadata']['guard_observation_records']))
    need(len(bindings)==62 and sum(row['proposals'] for row in bindings)==48488,'Fixed62captures/48488proposals changed')
    own_sources=[HERE/name for name in ('diagnose76.py','replay76.cpp','README.md','API.md','test_diagnose76.py')]
    historical=[P75,R75,S75,ROOT/'research/adaptive75/probe75.cpp',ROOT/'research/adaptive75/src/AdaptiveVoiceTracker.h',
        ROOT/'research/adaptive75/qualify75.py',ROOT/'research/adaptive74/qualify74.py',ROOT/'research/adaptive71/tracker71.py',
        *[Path(row['case']['path']) for row in bindings]]
    # Bind all actual module sources used by fixture, inventory and dependency adapters.
    imported=[Path(module.__file__) for module in [previous,tracker,fixtures,nulls,*m.values()]]
    imported += [Path(module.__file__) for module,spec in entries]
    inputs=list(dict.fromkeys([*own_sources,*historical,*imported,args.shared_install]))
    cap=0
    for binding in bindings:
        recipe=generated[binding['id']][2];window=int(binding['expected']['metadata']['guard_reference_ages'][-1])+9
        cap += binding['proposals']*(32+63+len(grids(window)['contiguous'])+4*32)*3*16
    need(cap==2158621824,'Fixed offline tap-work ceiling changed')
    p=dict(schema='voxshift76-unchanged75-observation-plan-v1',status='prepared_no_compile_or_capture',
        inputs=[identity(path) for path in inputs],tools=toolchain(),compiler=old['compiler'],system_include=old['system_include'],
        source=str(source),source_inventory=old['projects']['candidate']['inventory'],framework=str(framework),
        support_inventory=old['support_inventory'],include=str(include),header_inventory=old['header_inventory'],
        shared_composition_id=old['shared_composition_id'],shared_origins=installs,
        flags=old['flags'],FP=old['FP'],fixtures=recipes,bindings=bindings,
        tracker_probe=identity(ROOT/'research/adaptive75/probe75.cpp'),replay_source=identity(HERE/'replay76.cpp'),
        build_count=4,tracker_captures=62,replay_executions=62,proposal_queries=48488,
        query_fields=list(QUERY_FIELDS),output_columns=OUTPUT_COLUMNS,score_fields=list(SCORE_FIELDS),score_names=list(SCORE_NAMES),
        policy=HYPOTHETICAL_POLICY,grids={str(window):grids(window) for window in (704,768)},
        earliest_policy=dict(minimum_yin_confidence=.90,global_minimum_absolute_gap=.01,
            first_lag_minimum_displacement='min(-.5,max(-1,rate/1000-first))',
            other_minimum_displacement=-.5,maximum_displacement=.5,physical_hz=[65,1000],
            denominator_nonpositive_displacement=0.),
        offsets=[-.5,-.25,.25,.5],offset_grid='Original32 only; offset0 reuses original32',
        original_quarters='Four age-ordered8-pair groups; reuse original96reads, no additional read',
        independent_controls=['Complete227trace/curves/guard payload and metadata exact archived75ON',
            'Original32 shared sums/status/readcounts/support and earliest literal policy exact producer',
            'Every proposal once, no changed tracker selection, no truth sent to tracker/replay',
            'Mean E and pairs*1e-10 RMS floor separate from literal32*1e-10 sum floor',
            'No period/support clamp for alternatives; unavailable scores remain unavailable'],
        bounds=dict(whole_seconds=900,compile_seconds=90,capture_seconds=30,replay_seconds=60,serial=True,
            max_frames_per_case=128000,max_queries_per_case=MAX_QUERY_ROWS,
            max_query_bytes_per_case=MAX_QUERY_ROWS*len(QUERY_FIELDS)*8,
            max_replay_bytes_per_case=MAX_QUERY_ROWS*OUTPUT_COLUMNS*8,
            max_retained_witnesses_per_case=MAX_WITNESSES,max_retained_witness_age_rows_per_case=MAX_WITNESSES*32,
            tap_accumulations=cap),
        renderer=False,tracker_policy_changed=False,private_audio=False,device=False,CPU_timing=False,production_acceptance=False,
        cleanup='DSP Lab outer and per-case workspaces own binaries/query bulk/full traces/curves/guard JSONL/replay arrays. Close maps; retain bounded scalar witnesses and failure receipts; remove ended frozen exports after source/metric record is saved.')
    write_json(out/'plan.json',p);print(json.dumps(identity(out/'plan.json')))


def execute(args):
    need(sha256(args.plan)==args.reviewed_plan_sha,'Exact independently reviewed76plan hash required')
    p=json.loads(args.plan.read_text());need(toolchain()==p['tools'],'Bound interpreter changed')
    for row in p['inputs']+[p['compiler']]:need(identity(row['path'])==row,'Bound input changed: '+row['path'])
    _,previous,tracker,fixtures,m,nulls=modules()
    need(m['inv'].inventory(Path(p['source']))==p['source_inventory']
         and m['inv'].inventory(Path(p['framework']))==p['support_inventory']['framework']
         and m['inv'].inventory(Path(p['include']))==p['header_inventory'],'Frozen source/framework/header composition changed')
    need(p['build_count']==4 and p['tracker_captures']==p['replay_executions']==62 and p['proposal_queries']==48488
         and p['output_columns']==OUTPUT_COLUMNS and p['query_fields']==list(QUERY_FIELDS),'Frozen execution accounting changed')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned76 result path required');out.mkdir(parents=True)
    report=dict(schema='voxshift76-unchanged75-observation-result-v1',status='started',plan=identity(args.plan),
        builds=[],cases=[],tracker_captures_started=0,tracker_captures_completed=0,replays_started=0,replays_completed=0,
        proposals_completed=0,tap_accumulations=0,renderer=False,private_audio=False,device=False,CPU_timing=False,
        production_acceptance=False,tracker_policy_changed=False,complete_cohort=False)
    save=lambda:write_json(out/'result.json',report)
    started=time.monotonic();deadline=started+p['bounds']['whole_seconds'];work=None;maps=[]
    old_alarm=signal.getsignal(signal.SIGALRM);core=resource.getrlimit(resource.RLIMIT_CORE)
    def expire(signum,frame):raise TimeoutError('Declared76whole-run bound exhausted')
    def remaining(limit):
        left=deadline-time.monotonic()-2.;need(left>0.,'Declared76whole-run bound exhausted');return min(float(limit),left)
    signal.signal(signal.SIGALRM,expire);signal.alarm(p['bounds']['whole_seconds']);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    save()
    try:
        with audio_workspace() as work:
            report['owned_workspace']=str(work)
            sdk=work/'sdk';source=sdk/tracker.SOURCE;framework=sdk/'framework';include=work/'include'
            for src,dst in ((p['source'],source),(p['framework'],framework),(p['include'],include)):shutil.copytree(src,dst)
            need(m['inv'].inventory(source)==p['source_inventory'] and m['inv'].inventory(framework)==p['support_inventory']['framework']
                 and m['inv'].inventory(include)==p['header_inventory'],'Runtime export changed')
            probe=work/'probe75.cpp';shutil.copyfile(p['tracker_probe']['path'],probe)
            replay=work/'replay76.cpp';shutil.copyfile(p['replay_source']['path'],replay)
            entries={module.generate(spec)[2]['id']:(module,spec) for module,spec in previous.entries(fixtures,nulls)}
            for fp in p['FP']:
                macros=['-D'+tracker.MACRO+'=1','-DVOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION=1','-DVOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD=1']
                flags=[*p['flags'],*fp['flags'],*macros]
                binaries={}
                for role,cpp in (('tracker',probe),('replay',replay)):
                    binary=work/(fp['id']+'-'+role);dep=out/(fp['id']+'-'+role+'.d')
                    argv=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*flags,
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-isystem',p['system_include'],
                        '-I'+str(source),'-I'+str(framework),'-I'+str(include),'-MD','-MF',str(dep),str(cpp),'-o',str(binary)]
                    row=dict(FP=fp['id'],role=role,argv=argv);report['builds'].append(row);save()
                    child=run_case(argv,capture_output=True,text=True,timeout=remaining(p['bounds']['compile_seconds']))
                    row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);save();child.check_returncode()
                    row['binary_sha256']=sha256(binary)
                    dependency_role=m['dependencies'].Role(fp['id']+'-'+role,sdk,include,p['shared_composition_id'],tuple(flags),
                        p['source_inventory'],p['header_inventory'],p['support_inventory'])
                    row['dependencies']=m['dependencies'].prove_dependencies(dep,dependency_role,extra_sources={cpp:sha256(cpp)})
                    binaries[role]=binary;save()
                for recipe in p['fixtures']:
                    binding=next(row for row in p['bindings'] if row['id']==recipe['id'] and row['FP']==fp['id'])
                    module,spec=entries[recipe['id']];audio,truth,actual=module.generate(spec);need(actual==recipe,'Frozen fixture changed')
                    case_path=out/(fp['id']+'-'+recipe['id']+'.json')
                    case=dict(id=recipe['id'],FP=fp['id'],input=recipe,archived_case=binding['case'],status='started')
                    pointer=dict(id=recipe['id'],FP=fp['id'],case_file=str(case_path));report['cases'].append(pointer)
                    write_json(case_path,case);save()
                    with audio_workspace() as scratch:
                        pointer['owned_workspace']=str(scratch);trace=scratch/'tracker.f64';curve=scratch/'tracker.curves';guard=scratch/'tracker.guard.jsonl'
                        report['active_case']=dict(id=recipe['id'],FP=fp['id'],phase='tracker');report['tracker_captures_started']+=1;save()
                        argv=[str(binaries['tracker']),str(recipe['rate']),'128',str(trace),str(curve),str(guard)]
                        child=run_case(argv,input=audio.tobytes(order='C'),capture_output=True,timeout=remaining(p['bounds']['capture_seconds']))
                        case['tracker_child']=dict(returncode=child.returncode,stderr=child.stderr.decode(errors='replace')[-8192:],
                            stdout_suffix=child.stdout.decode(errors='replace')[-8192:]);write_json(case_path,case)
                        need(child.returncode==0,'Unchanged75 capture failed: '+child.stderr.decode(errors='replace'))
                        metadata=json.loads(child.stdout);report['tracker_captures_completed']+=1
                        actual_identity=dict(metadata=metadata,complete_fullfield_sha256=sha256(trace),complete_curve_sha256=sha256(curve),
                            guard_payload_sha256=sha256(guard),guard_payload_bytes=guard.stat().st_size)
                        case['actual_archive_bridge']=actual_identity;case['archive_bridge_passed']=actual_identity==binding['expected']
                        write_json(case_path,case);save()
                        need(actual_identity==binding['expected'],'Full unchanged75 trace/curve/guard/metadata archive bridge failed')
                        need(trace.stat().st_size==recipe['frames']*227*8,'Complete227trace required')
                        records=[json.loads(line) for line in guard.read_text().splitlines()]
                        need(len(records)==binding['proposals']==metadata['guard_observation_records'],'Every original proposal once required')
                        queries=pack_queries(records);query_path=scratch/'queries.f64';queries.tofile(query_path)
                        need(query_path.stat().st_size<=p['bounds']['max_query_bytes_per_case'],'Query transport bound exceeded')
                        output=scratch/'replay.f64';report['active_case']['phase']='replay';report['replays_started']+=1;save()
                        window=int(metadata['guard_reference_ages'][-1])+9
                        argv=[str(binaries['replay']),str(recipe['rate']),str(metadata['minimum_lag']),str(metadata['maximum_lag']),str(window),
                            str(metadata['guard_history_capacity']),str(trace),str(curve),str(query_path),str(output)]
                        child=run_case(argv,capture_output=True,text=True,timeout=remaining(p['bounds']['replay_seconds']))
                        case['replay_child']=dict(returncode=child.returncode,stderr=child.stderr[-8192:],stdout_suffix=child.stdout[-8192:])
                        case['query_transport']=identity(query_path)
                        if output.exists():case['actual_replay_transport']=identity(output)
                        write_json(case_path,case);save()
                        need(child.returncode==0,'Independent replay failed: '+child.stderr)
                        replay_meta=json.loads(child.stdout);report['replays_completed']+=1
                        case['replay_metadata']=replay_meta;write_json(case_path,case);save()
                        need(replay_meta['schema']=='voxshift76-offline-replay-v1' and replay_meta['queries']==len(records)
                             and replay_meta['frames']==recipe['frames'] and replay_meta['columns']==OUTPUT_COLUMNS
                             and not replay_meta['tracker_called'] and not replay_meta['renderer_called'] and not replay_meta['CPU_timing'],
                             'Replay execution metadata changed')
                        need(output.stat().st_size==len(records)*OUTPUT_COLUMNS*8<=p['bounds']['max_replay_bytes_per_case'],'Replay transport size bound exceeded')
                        if records:
                            matrix=np.memmap(output,dtype='=f8',mode='r',shape=(len(records),OUTPUT_COLUMNS));maps.append(matrix)
                        else:matrix=np.empty((0,OUTPUT_COLUMNS))
                        findings=summarize(records,matrix,truth,recipe,metadata['guard_reference_ages'])
                        need(findings['tap_accumulations']==replay_meta['tap_accumulations'],'Replay work accounting differs')
                        case.update(status='complete_unchanged_tracker_offline_diagnostic',archive_bridge=actual_identity,
                            replay_metadata=replay_meta,query_sha256=sha256(query_path),replay_payload_sha256=sha256(output),findings=findings)
                        report['proposals_completed']+=len(records);report['tap_accumulations']+=findings['tap_accumulations']
                        if records:matrix._mmap.close();maps.remove(matrix)
                        write_json(case_path,case);pointer['case_identity']=identity(case_path)
                    pointer['owned_workspace_removed']=not scratch.exists();report['active_case']=None;save()
            need(len(report['builds'])==4 and report['tracker_captures_completed']==report['replays_completed']==62
                 and report['proposals_completed']==48488,'Frozen diagnostic incomplete')
            need(report['tap_accumulations']<=p['bounds']['tap_accumulations'],'Whole offline work bound exceeded')
            for row in p['inputs']:need(identity(row['path'])==row,'Bound input changed during execution')
            report.update(status='complete_unchanged75_observation_only',complete_cohort=True,passed=True,
                quality_acceptance=False,tracker_qualification=False,full154_gates_unchanged=True)
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',passed=False,error_type=type(error).__name__,error=str(error));raise
    finally:
        for matrix in maps:
            if not matrix._mmap.closed:matrix._mmap.close()
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=work is not None and not work.exists());save()


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--shared-install',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B')
    (prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':main()
