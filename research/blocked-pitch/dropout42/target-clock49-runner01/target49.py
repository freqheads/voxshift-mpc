"""One-case, source-first target-clock49 causal diagnostic.

The frozen Handoff48 adapter owns source generation, controls, transport,
dependency closure and metric formulas. This thin composition selects one
existing synthetic case and declares VoxShift-specific causal invariants.
Prepare freezes source only. Execute requires the coordinator-reviewed plan
hash and a separate, externally enforced 120-second phase bound.
"""
from pathlib import Path
import argparse
import copy
import importlib.util
import json
import math
import resource
import shutil
import sys

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, write_json
from dsp_lab.signals import time_axis
from dsp_lab.workspace import audio_workspace, run_case


HERE = Path(__file__).resolve().parent
DROP = HERE.parent
REPO = DROP.parents[2]
OWN = REPO / 'evidence/blocked-pitch/dropout42'
HANDOFF = DROP / 'handoff48-observer01/handoff48.py'
HANDOFF_SHA = '06fc43d8c4fb1ee7f00b7da625861ce6b2e845a1b90551548ca451bb86fa65c5'
PLAN48 = OWN / 'handoff48-plan03/plan.json'
PLAN48_SHA = '3bcf69f3a0bf2ea44ae678963ec59f778543b8785d9d97e43d2285861a925f37'
CAPTURES48 = tuple(OWN / ('handoff48-run01/script-sine-phase0-production-trace' + str(i) + '-capture.json')
                   for i in (0, 1))
CAPTURE48_SHA = ('2cf463e073f062638cb95921994118f7c72eaa1fdfe0ead95ba68c3d6c3b163b',
                 '3647012e3659beb79ceb4f3af0c9c7f954bc893734099cf24c46d36f812f2407')
PCM48_SHA = 'c4ab65bd017c6e56990cd447b362ce5cf15dbe97f29e8d4f7151861c9c38aff8'
CONSUMER = DROP / 'target-clock49-consumer01'
ENGINE_SHA = '46c42a698832886258f666e81099247408a9e23bce4a104b3738ef2f2886e546'
TRACKER_SHA = '244125e1278c1d916da1e2d544dd45f7021685f03510f5197ef568bb3a747b1d'
OBSERVER = DROP / 'target-clock49-observer01/observer49.cpp'
OBSERVER_SHA = '8f4510137d382b7f5e447182376f1476a224794380aee3d84b588f2524a285c7'
OBSERVER_GENERATOR = OBSERVER.with_suffix('.py')
OBSERVER_GENERATOR_SHA = '5d1330ae1aa7e5ac939d37201913e99bb0f91ba637c933877528750aa57d386e'
CONTRACT_SHA = '7fe3a28810407ceeb6d8bba7a7918a2aff4c0b549090a336834bb1d207f58524'
SOURCE_PLAN_SHA = '2046e1f47e34f18d14cc90163e489128a8e192d7f876d5c9431dc0c202535448'
MACRO = 'VOXSHIFT_TEST_TARGET_CLOCK49'
ROLE_SPECS = (
    dict(id='baseline48', project='baseline48', probe='observer48', target49=None),
    dict(id='target49-disabled', project='target49', probe='observer49', target49=0),
    dict(id='target49-enabled', project='target49', probe='observer49', target49=1),
)
APPENDED = ('h49_new_target_phase', 'h49_old_target_phase', 'h49_clock_available')
# These exact names, rather than prefixes, are the entire changed-field budget.
CHANGED = (
    'periodic_l', 'periodic_r', 'wet_l', 'wet_r', 'output_l', 'output_r',
    'h48_read_new_target_l', 'h48_read_new_target_r',
    'h48_read_old_target_l', 'h48_read_old_target_r',
    'h48_read_out_model_l', 'h48_read_out_model_r',
)
GENERATION = ('table_generation', 'h48_new_id', 'h48_old_id',
              'h48_current_index', 'h48_previous_index')
EVENTS = (('request_on', 11025), ('script_down', 66167),
          ('script_up', 132323), ('controller_off', 220500))
RADIUS = 4410


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def bindings():
    if sha256(HANDOFF) != HANDOFF_SHA or sha256(PLAN48) != PLAN48_SHA:
        raise ValueError('The exact successful Handoff48 recipe and plan03 are required')
    h = load(HANDOFF, 'target49_frozen_handoff48_composition')
    prior_id, prior, n, g, bridge = h.preflight(PLAN48)
    sidecars = []
    for path, digest in zip(CAPTURES48, CAPTURE48_SHA):
        g.old.require(sha256(path) == digest, 'Retained48 capture sidecar changed')
        sidecar = json.loads(path.read_text())
        g.old.require(sidecar['status'] == 'capture_complete' and sidecar['pcm_sha256'] == PCM48_SHA,
                      'Retained48 complete transport capture is not qualified')
        sidecars.append(sidecar)
    columns = sidecars[1]['metadata']['trace_columns']
    g.old.require(len(columns) == len(set(columns)) == 196 and set(CHANGED) <= set(columns),
                  'Exact common196 schema required; no prefix exclusion is permitted')
    case = next(case for case in prior['forced_cases'] if case['id'] == 'script-sine-phase0')
    g.old.require(case['arm_number'] == 3 and case['frames'] == 229320 and case['transport_frames'] == 229376,
                  'Only the unchanged existing single scripted sine case is allowed')
    return h, prior_id, prior, n, g, bridge, sidecars[1]['metadata'], columns, case


def supports():
    return [dict(id=name, edge_frame=edge, start_frame=edge-RADIUS, stop_frame=edge+RADIUS,
                 primary_causal_contrast=name in ('script_down', 'script_up')) for name, edge in EVENTS]


def prepare(args):
    h, prior_id, prior, n, g, bridge, metadata, columns, case = bindings()
    old = g.old
    old.require(sha256(CONSUMER / 'src/LowLatencyVoiceEngine.h') == ENGINE_SHA and
                sha256(CONSUMER / 'src/AdaptiveVoiceTracker.h') == TRACKER_SHA,
                'Final source-only target49 consumer differs')
    old.require(args.observer_sha == OBSERVER_SHA == sha256(OBSERVER) and
                sha256(OBSERVER_GENERATOR) == OBSERVER_GENERATOR_SHA and
                sha256(CONSUMER/'CONTRACT.md') == CONTRACT_SHA and
                sha256(CONSUMER/'source-plan.json') == SOURCE_PLAN_SHA,
                'Reviewed final49 observer/generator/contract/source plan identities required')
    out = old.output(args.output)
    freeze = out / 'freeze'
    freeze.mkdir()
    include = freeze / 'include'
    shutil.copytree(prior['include'], include)
    base = prior['projects']['seam']
    projects = {}
    for name in ('baseline48', 'target49'):
        sdk = freeze / name
        shutil.copytree(base['sdk'], sdk)
        wanted = copy.deepcopy(base['source_inventory'])
        if name == 'target49':
            target = sdk / n.SOURCE / 'LowLatencyVoiceEngine.h'
            shutil.copyfile(CONSUMER / 'src/LowLatencyVoiceEngine.h', target)
            wanted['LowLatencyVoiceEngine.h'] = {key: n.identity(target)[key] for key in ('sha256', 'bytes')}
        old.require(old.inventory(sdk / n.SOURCE) == wanted and
                    {part: old.inventory(sdk / part) for part in ('framework', 'scripts')} == base['support_inventory'],
                    'Frozen49 composition changed beyond its one isolated engine header')
        projects[name] = dict(sdk=str(sdk), source_inventory=wanted, support_inventory=base['support_inventory'])
    probes = {}
    for name, source in (('observer48', Path(prior['probe']['path'])), ('observer49', OBSERVER)):
        destination = freeze / (name + '.cpp')
        shutil.copyfile(source, destination)
        probes[name] = n.identity(destination)
    normalized = metadata['normalized_controls']
    protected = [name for name in columns if name not in CHANGED]
    old.require(len(protected) == 184 and len(prior['flags']) == 32 and
                '-DVOXSHIFT_RUNTIME_PROFILE=3' in prior['flags'] and
                '-DVOXSHIFT_RESEARCH_PITCH_BACKEND=6' in prior['flags'] and
                '-DVOXSHIFT_RESEARCH_CERTIFIED_PERIODIC=0' in prior['flags'] and
                '-DVOXSHIFT_RESEARCH_SETTLED_GENERATION_READS=0' in prior['flags'] and
                '-DVOXSHIFT_HYBRID_ANALYSIS_WORKER=0' in prior['flags'], 'Narrow reviewed production role required')
    plan = dict(schema='voxshift-target-clock49-source-plan-v1', status='source_only_not_compiled_or_run',
        recipe=n.identity(__file__), handoff_recipe=n.identity(HANDOFF), handoff_plan=prior_id,
        retained_capture_sidecars=[n.identity(path) for path in CAPTURES48],
        retained_complete_transport_pcm_sha256=PCM48_SHA, consumer_engine=n.identity(CONSUMER/'src/LowLatencyVoiceEngine.h'),
        consumer_tracker=n.identity(CONSUMER/'src/AdaptiveVoiceTracker.h'), observer_source=n.identity(OBSERVER),
        observer_generator=n.identity(OBSERVER_GENERATOR), consumer_contract=n.identity(CONSUMER/'CONTRACT.md'),
        consumer_source_plan=n.identity(CONSUMER/'source-plan.json'),
        tools=old.tools(), compiler=prior['compiler'], bridge=prior['bridge'], projects=projects,
        include=str(include), header_inventory=prior['header_inventory'], base_shared_pin=prior['base_shared_pin'],
        flags=prior['flags'], probes=probes, role_specs=list(ROLE_SPECS), FP_modes=['production'],
        case=case, normalized_controls=normalized, settings=prior['settings'],
        common_columns=columns, protected_columns=protected, explicitly_changeable_columns=list(CHANGED),
        appended_columns=list(APPENDED), fixed_event_supports=supports(),
        target49_contract=dict(default_off=True, target_only=True, no_extra_reader_calls=True,
            external_guidance_allowed=False, analysis_only_allowed=False, phase_flags_all_false=True,
            input_source_global_capture_smoothing_gain_unchanged=True,
            scope='Target carrier anchor at successful capture; live ratio times captured sourceHz advances each valid generation once per tick.'),
        qualification=dict(exact_transport_tolerance=0., baseline48_complete_PCM_matches_retained48=True,
            macro0_complete_PCM_and_common196_match_baseline48=True, each_role_TRACE0_TRACE1_exact=True,
            all_roles_all_transport_protected184_exact=True, fail_interpretation_on_any_guard=True),
        scalar_rows=dict(generation_change_fields=list(GENERATION),
            rule='Union all right-owned generation changes inside the four fixed event supports or any role/channel highest-wet-peak context; include each change +/-1 and every selected peak +/-1, clipped to original prefix. Read every role at each identical selected frame.',
            peak_rule='For each role and L/R, first maximum absolute wet value over all229320 original frames; preserve exact tie count. Union clipped +/-4410 contexts from all roles/channels.',
            storage='Globally exact protected184 columns stored once per same-frame row; all roles retain their12 changed columns and separately labelled49 diagnostics. No nearest-time or generation-id join.',
            interpretation='Selected descriptive contexts, not an earliest-cause proof; scripted down/up are the primary causal contrasts.'),
        metric_policy=dict(fixed_event_basis_hz=[55.,110.,220.], harmonic_indices=[1,2,4],
            phase='55*n/44100 cycles, absolute recording frame zero, independent of tracking',
            stems=['periodic','innovation','wet','output'], supports=supports(),
            primitive='Unchanged frozen48 metrics._projection using maintained harmonic_trajectory_projection',
            signed_Gram_rank_conditioning_image_leakage_retained=True, no_fit=True,
            interpretation='Finite nonstationary event observations;55 carrier may be zero. No stationary pitch truth, disjoint energy, AM or sonic acceptance.'),
        metrics=prior['metrics'], execution=dict(root_exact_review_required=True,
            coordinator_outer_timeout_seconds=120, explicit_child_timeout_seconds=30, core_soft_limit=0,
            serial=True, no_callback_CPU_timing=True, no_import_or_execution_before_review=True),
        natural_voice_or_reference_plugin_access=False, private_listening_or_answer_key_access=False,
        device_action=False, default_or_pin_change=False, quality_promotion=False,
        audio_or_dense_trace_retained=False)
    shutil.copyfile(__file__, out/'target49.used.py')
    write_json(out/'plan.json', plan)
    print(json.dumps(dict(status=plan['status'], plan=n.identity(out/'plan.json'))))


def preflight(path):
    h, prior_id, prior, n, g, bridge, metadata, columns, case = bindings()
    plan_id, plan = g.old.read_bound(path)
    g.old.require(plan['schema'] == 'voxshift-target-clock49-source-plan-v1' and
                  plan['recipe'] == n.identity(__file__) and plan['handoff_plan'] == prior_id and
                  plan['case'] == case and plan['common_columns'] == columns and
                  plan['protected_columns'] == [name for name in columns if name not in CHANGED] and
                  plan['explicitly_changeable_columns'] == list(CHANGED) and plan['appended_columns'] == list(APPENDED) and
                  plan['role_specs'] == list(ROLE_SPECS) and plan['FP_modes'] == ['production'] and
                  plan['flags'] == prior['flags'] and plan['tools'] == g.old.tools() and
                  plan['normalized_controls'] == metadata['normalized_controls'] and
                  plan['fixed_event_supports'] == supports(), 'Reviewed one-case source/role policy changed')
    for key in ('handoff_recipe','consumer_engine','consumer_tracker','observer_source','observer_generator',
                'consumer_contract','consumer_source_plan','compiler','bridge','metrics'):
        g.old.require(n.identity(plan[key]['path']) == plan[key], 'Bound49 source/tool changed: '+key)
    for record in [*plan['retained_capture_sidecars'], *plan['probes'].values()]:
        g.old.require(n.identity(record['path']) == record, 'Bound49 evidence/probe changed')
    g.old.require(g.old.inventory(plan['include']) == plan['header_inventory'], 'Frozen shared65 changed')
    for project in plan['projects'].values():
        sdk = Path(project['sdk'])
        g.old.require(g.old.inventory(sdk/n.SOURCE) == project['source_inventory'] and
                      {part:g.old.inventory(sdk/part) for part in ('framework','scripts')} == project['support_inventory'],
                      'Frozen49 full source/support changed')
    return plan_id, plan, h, n, g, bridge


def scalar(value):
    value = float(value)
    return value if math.isfinite(value) else None


def summarize(data, indices, plan, metrics, h):
    """Sparse same-frame rows and fixed event projections after exact gates."""
    frames = plan['case']['frames']
    peaks = []
    contexts = []
    for role, trace in data.items():
        index = indices[role]
        for channel in ('l','r'):
            values = np.abs(trace[:frames,index['wet_'+channel]])
            peak = float(np.max(values))
            ties = np.flatnonzero(values == peak)
            frame = int(ties[0])
            start, stop = max(0,frame-RADIUS), min(frames,frame+RADIUS)
            peaks.append(dict(role=role,channel=channel,frame=frame,absolute_peak=peak,
                              exact_tie_count=len(ties),start_frame=start,stop_frame=stop))
            contexts.append((start,stop))
    contexts += [(item['start_frame'],item['stop_frame']) for item in plan['fixed_event_supports']]
    support = np.zeros(frames,dtype=bool)
    for start,stop in contexts:
        support[start:stop] = True
    changes = np.zeros(frames,dtype=bool)
    for role,trace in data.items():
        for name in GENERATION:
            values = trace[:frames,indices[role][name]]
            changes[1:] |= values[1:] != values[:-1]
    centers = np.flatnonzero(changes & support)
    selected = set()
    for frame in [*centers,*[peak['frame'] for peak in peaks]]:
        selected.update(n for n in (int(frame)-1,int(frame),int(frame)+1) if 0<=n<frames)
    baseline = data['baseline48']
    bi = indices['baseline48']
    rows = []
    for frame in sorted(selected):
        roles = {}
        for role,trace in data.items():
            index = indices[role]
            roles[role] = dict(changed={name:scalar(trace[frame,index[name]]) for name in CHANGED},
                target49={name:scalar(trace[frame,index[name]]) if name in index else None for name in APPENDED})
        rows.append(dict(frame=frame,generation_change=bool(changes[frame]),
            in_context=bool(support[frame]),
            protected_common_exact_all_roles={name:scalar(baseline[frame,bi[name]]) for name in plan['protected_columns']},
            roles=roles))
    phase = 55. * time_axis(h.RATE,frames)
    bases = {}
    projections = []
    for role,trace in data.items():
        index = indices[role]
        for event in plan['fixed_event_supports']:
            for stem in plan['metric_policy']['stems']:
                audio = np.column_stack((trace[:frames,index[stem+'_l']],trace[:frames,index[stem+'_r']]))
                projection = metrics._projection(audio,phase,event['start_frame'],event['stop_frame'],
                    (1,2,4),event['id'],bases)
                projections.append(dict(role=role,event=event['id'],stem=stem,measurement=projection))
    return dict(peaks=peaks,selected_generation_change_frames=[int(v) for v in centers],
                same_frame_rows=rows,event_projections=projections,event_bases=bases,
                interpretation=plan['scalar_rows']['interpretation'])


def execute(args):
    plan_id,plan,h,n,g,bridge = preflight(args.plan)
    old = g.old
    old.require(plan_id['sha256'] == args.reviewed_plan_sha, 'Exact root-reviewed plan hash required')
    out = old.output(args.output)
    report = dict(schema='voxshift-target-clock49-result-v1',status='started',plan=plan_id,
        builds=[],captures=[],interpretation_blocked=True,audio_retained=False,dense_trace_retained=False,
        device_action=False,timing_scored=False,quality_promotion=False)
    previous_core = resource.getrlimit(resource.RLIMIT_CORE)
    work = None
    traces = {}
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,previous_core[1]))
        with audio_workspace() as work:
            report['owned_workspace'] = str(work)
            include = work/'include'
            shutil.copytree(plan['include'],include)
            projects = {}
            for name,project in plan['projects'].items():
                sdk = work/name
                shutil.copytree(project['sdk'],sdk)
                projects[name] = sdk
            probes = {}
            for name,record in plan['probes'].items():
                probes[name] = work/(name+'.cpp')
                shutil.copyfile(record['path'],probes[name])
            metrics = h.load(Path(plan['metrics']['path']),'target49_frozen_metrics48')
            binaries = {}
            for spec in plan['role_specs']:
                project = plan['projects'][spec['project']]
                role = bridge.Role(spec['id'],projects[spec['project']],include,plan['base_shared_pin'],tuple(plan['flags']),
                    project['source_inventory'],plan['header_inventory'],project['support_inventory'])
                for traced in (0,1):
                    label = spec['id']+'-trace'+str(traced)
                    binary = work/label
                    dep = out/(label+'.d')
                    probe = probes[spec['probe']]
                    argv = [plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*plan['flags'],
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-D'+h.MACRO+'=1',
                        *([] if spec['target49'] is None else ['-D'+MACRO+'='+str(spec['target49'])]),
                        '-D'+old.TRACE_MACRO+'='+str(traced),'-I'+str(role.sdk/n.SOURCE),
                        '-I'+str(role.sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row = dict(id=label,role=spec['id'],trace=bool(traced),argv=argv,status='compile_started')
                    report['builds'].append(row)
                    write_json(out/'result.json',report)
                    child = run_case(argv,capture_output=True,text=True,timeout=30)
                    row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
                    child.check_returncode()
                    row.update(status='compiled',executable=n.identity(binary),
                        dependencies=bridge.prove_dependencies(dep,role,extra_sources={probe:sha256(probe)}))
                    binaries[(spec['id'],traced)] = binary
            source = n.source_audio(plan['case'],g)
            transport = np.pad(source,((0,plan['case']['padding_frames']),(0,0)))
            report['source_f32_sha256'] = old.decoded_hash(source)
            report['complete_transport_input_sha256'] = old.decoded_hash(transport)
            captured = {}
            for spec in plan['role_specs']:
                pair = {}
                for traced in (0,1):
                    label = spec['id']+'-trace'+str(traced)
                    metadata_path,trace_path = work/(label+'.json'),work/(label+'.f64')
                    argv = [str(binaries[(spec['id'],traced)]),'44100','128',str(trace_path) if traced else '-',str(metadata_path),
                        *[format(float(np.float32(v)),'.9g') for v in plan['normalized_controls']],'110','.00035','3']
                    row = dict(id=label,role=spec['id'],trace=bool(traced),argv=argv,status='capture_started')
                    report['captures'].append(row)
                    write_json(out/'result.json',report)
                    pcm = render_float32(argv,transport,timeout=30)
                    metadata = json.loads(metadata_path.read_text())
                    row.update(metadata=metadata,pcm_sha256=old.decoded_hash(pcm))
                    g.splice.validate_engine(metadata,traced,plan['settings'],plan['normalized_controls'],len(transport))
                    wanted = plan['common_columns'] + ([] if spec['target49'] is None else list(APPENDED))
                    old.require(metadata['trace_columns'] == wanted and len(wanted) == len(set(wanted)) and
                        metadata['handoff48_arm'] == 3 and metadata['handoff48_compile_enabled'] == 1 and
                        pcm.shape == transport.shape and np.isfinite(pcm).all(), 'Exact role schema/complete finite transport differs')
                    if spec['target49'] is not None:
                        old.require(metadata['target_clock49_compile_enabled'] == spec['target49'],
                                    'Explicit49 compile-role metadata differs')
                    pair[traced] = row['pcm_sha256']
                    if spec['id'] != 'target49-enabled':
                        old.require(pair[traced] == PCM48_SHA,'Baseline48 or macro0 differs from retained48 complete PCM')
                    if traced:
                        old.require(pair[0] == pair[1], 'Role TRACE0/1 complete PCM differs')
                        old.require(trace_path.stat().st_size == len(transport)*len(wanted)*8, 'Detached full trace dimensions differ')
                        traces[spec['id']] = np.memmap(trace_path,dtype='=f8',mode='r',shape=(len(transport),len(wanted)))
                        captured[spec['id']] = metadata
                    row['status'] = 'capture_complete'
                    del pcm
                    write_json(out/'result.json',report)
            indices = {role:{name:i for i,name in enumerate(meta['trace_columns'])} for role,meta in captured.items()}
            baseline = traces['baseline48']
            bi = indices['baseline48']
            report['common_full_trace_sha256'] = {}
            report['protected_full_trace_sha256'] = {}
            base_protected = h.trace_hash(baseline,[bi[name] for name in plan['protected_columns']])
            base_common = h.trace_hash(baseline,[bi[name] for name in plan['common_columns']])
            for role,trace in traces.items():
                index = indices[role]
                old.require(np.array_equal(trace[:,index['frame']],np.arange(len(transport))) and
                    np.array_equal(trace[:,index['observation_samples']],np.arange(1,len(transport)+1)), 'Actual trace clock differs')
                protected = h.trace_hash(trace,[index[name] for name in plan['protected_columns']])
                common = h.trace_hash(trace,[index[name] for name in plan['common_columns']])
                report['protected_full_trace_sha256'][role] = protected
                report['common_full_trace_sha256'][role] = common
                old.require(protected == base_protected,'A protected source/global/capture/gain/analysis field changed')
                if role != 'target49-enabled':
                    old.require(common == base_common,'Macro0 common196 trace differs from baseline48')
                if role != 'baseline48':
                    available = trace[:,index['h49_clock_available']]
                    old.require(np.array_equal(available,np.full(len(trace),float(role=='target49-enabled'))), '49 availability label differs')
                    if role == 'target49-disabled':
                        old.require(np.isnan(trace[:,[index[APPENDED[0]],index[APPENDED[1]]]]).all(), 'Macro0 per-generation clocks must be unavailable')
            report['exact_guards_passed'] = True
            report['observations'] = summarize(traces,indices,plan,metrics,h)
            old.require(preflight(args.plan)[0] == plan_id,'Frozen49 source/plan changed before success')
            report.update(status='single_case_exact_guards_and_descriptive_observations_complete',interpretation_blocked=False)
    except BaseException as error:
        report.update(status='failure_retained_interpretation_blocked',error_type=type(error).__name__,error=str(error))
        raise
    finally:
        traces.clear()
        resource.setrlimit(resource.RLIMIT_CORE,previous_core)
        report['owned_workspace_removed'] = work is not None and not work.exists()
        write_json(out/'result.json',report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='phase',required=True)
    p = sub.add_parser('prepare')
    p.add_argument('--observer-sha',required=True)
    p.add_argument('--output',type=Path,required=True)
    p = sub.add_parser('execute')
    p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--reviewed-plan-sha',required=True)
    p.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise ValueError('Use the lexical pinned tools interpreter with -I -B and assertions enabled')
    (prepare if args.phase == 'prepare' else execute)(args)


if __name__ == '__main__':
    main()
