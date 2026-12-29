"""Plan-only thin adapter for the full04/06 target-power58 experiment.

Preparation copies source/header snapshots and reads existing JSON/source only.
It never decodes audio, builds, renders, opens a listening key or uses a device.
The full56/transient57 observer, transport and DSP Lab APIs remain the execution
mechanisms. This phase freezes the natural-signal metric contract in advance.
"""
from pathlib import Path
import argparse,copy,importlib.util,json,shutil,sys
import numpy as np
from dsp_lab.provenance import sha256,toolchain,write_json

HERE=Path(__file__).resolve().parent;DROP=HERE.parent;ROOT=DROP.parents[2]
OWN=ROOT/'evidence/blocked-pitch/dropout42'
FULL=DROP/'production-released-entry56-vocals';TRANSIENT=DROP/'transient57'
PLAN56=OWN/'production-entry56-vocals-plan03/plan.json'
RESULT56=OWN/'production-entry56-vocals-run02/result.json'
RESULT57=OWN/'transient57-run01/result.json'
FIRSTSTAGE=OWN/'target-power58-unit-run02/result.json'
FIRSTSTAGE_SHA='807e526aeb26fafcae3fc44e87f50d2187a785c2eada2a580de56f19f204037e'
SOURCE_PLAN=HERE/'source-plan.json';CONTRACT=HERE/'CONTRACT.md'
BASE=HERE/'baseline/LowLatencyVoiceEngine.h';CANDIDATE=HERE/'src/LowLatencyVoiceEngine.h'
BASE_SHA='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'
CANDIDATE_SHA='2a624c98366a528a84a2971655a65459b80d7d89788544a04edd9cdb89c71eaf'
SOURCE_PLAN_SHA='1d334d947a8b4d1c9f3af2e0c0a803902023f8277053270af923249b24906486'
CONTRACT_SHA='15accc460a7eb6465750dbf23941c810410b83ec1fb2be65b7ecd77302e3cb49'
ALLOWED_ON=[stem+'_'+channel for stem in ('periodic','wet','output','h56_read_new_target','h56_read_old_target','h56_read_out_model') for channel in ('l','r')]
WIDTHS=(441,2205)
ALLOWANCES=dict(p99_absolute_adjacent_change_db=.10,max_absolute_adjacent_change_db=.25)
MATCH_MINIMUM=dict(matched_qualified_active_commits=10,matched_fraction_of_positive_energy_active_commits=.10,
                   materially_changed_scale_commits=1,material_applied_scale_absolute_delta=1.e-6)
ANCHORS=[17918,18112,674066,674232]


def need(ok,message):
    if not ok:raise ValueError(message)


def identity(path):
    p=Path(path).resolve();return dict(path=str(p),sha256=sha256(p),bytes=p.stat().st_size)


def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m


def metric_summary(rows):
    """Summarize existing gain-study rows, preserving its active-pair policy.

    Each channel is separate and a third distribution pools both channels.
    Empty cells are explicitly inconclusive; no missing observation becomes0.
    """
    result={}
    for stem,key in [('wet','wet_relative_level_change_db'),('output','output_relative_level_change_db')]:
        channels=[[abs(float(row[key][ch])) for row in rows if row[key][ch] is not None] for ch in (0,1)]
        result[stem]={}
        for label,values in [('l',channels[0]),('r',channels[1]),('pooled',channels[0]+channels[1])]:
            x=np.asarray(values,dtype=np.float64)
            result[stem][label]=dict(count=len(x),p99=float(np.quantile(x,.99,method='linear')) if len(x) else None,
                maximum=float(np.max(x)) if len(x) else None,all_finite=bool(np.isfinite(x).all()))
    return result


def nonregression(baseline,candidate):
    """Apply the frozen cellwise +0.10dB p99/+0.25dB maximum allowances."""
    cells=[]
    for stem in ('wet','output'):
        for channel in ('l','r','pooled'):
            b,c=baseline[stem][channel],candidate[stem][channel]
            valid=b['count']>0 and c['count']==b['count'] and b['all_finite'] and c['all_finite']
            cells.append(dict(stem=stem,channel=channel,baseline=b,candidate=c,conclusive=valid,
                p99_nonregression=bool(valid and c['p99']<=b['p99']+ALLOWANCES['p99_absolute_adjacent_change_db']),
                max_nonregression=bool(valid and c['maximum']<=b['maximum']+ALLOWANCES['max_absolute_adjacent_change_db'])))
    return dict(cells=cells,passed=all(x['conclusive'] and x['p99_nonregression'] and x['max_nonregression'] for x in cells))


def bindings():
    need(toolchain()['source_commit']=='3160e600016fb92effabd4c3dd222598dac817c8' and not toolchain().get('editable_install'),'Immutable tools316 required')
    need(sha256(BASE)==BASE_SHA and sha256(CANDIDATE)==CANDIDATE_SHA and sha256(SOURCE_PLAN)==SOURCE_PLAN_SHA
        and sha256(CONTRACT)==CONTRACT_SHA,'Exact revised58 source/contract required; no silent revision substitution')
    p=json.loads(PLAN56.read_text());r=json.loads(RESULT56.read_text());t=json.loads(RESULT57.read_text());s=json.loads(SOURCE_PLAN.read_text())
    need(r['status']=='full_current70_15_vocals_exact_invariants_and_raw_signals_complete' and r['owned_workspace_removed']
        and r['plan']==identity(PLAN56) and not r['interpretation_blocked'],'Completed full56 controls required')
    need(t['transient57_exact_completed56'] and t['owned_workspace_removed'],'Completed read-only transient57 bridge required')
    need(sha256(FIRSTSTAGE)==FIRSTSTAGE_SHA,'Exact completed first-stage result required')
    unit=json.loads(FIRSTSTAGE.read_text());need(unit['all_firststage_gates_passed'] and unit['owned_workspace_removed']
        and unit['candidate_source_sha256']==CANDIDATE_SHA and unit['status']=='firststage_unit_controls_passed_broad_quality_unqualified','Completed same-source first-stage controls required')
    need(p['runtime_source_commit']==s['runtime_source_commit']=='58b0d3df78611089b80d910fad3a3295360c69d2'
        and len(p['header_inventory'])==65 and p['flags']==s['flags'] and len(p['flags'])==32,'Actual65-header58/full32 composition required')
    need(s['source_base_sha256']==BASE_SHA and s['setup']['stabilize_target_phase'] is False
        and s['setup']['scale_source_phase_residuals'] is False,'Revised58 phasefalse/false scope required')
    full=load(FULL/'vocals56.py','natural58_existing_full56');observer=load(TRANSIENT/'observer57.py','natural58_existing_transient57_observer')
    inv=load(full.LOADING,'natural58_existing_inventory')
    need(inv.inventory(Path(p['include']))==p['header_inventory'],'Durable runtime58 snapshot changed')
    need((TRANSIENT/'observer57.cpp').read_text()==observer.build((FULL/'observer56.cpp').read_text()),'Exact existing transient57 observer required')
    columns=p['columns'];need(len(columns)==169 and len(ALLOWED_ON)==12 and set(ALLOWED_ON)<=set(columns),'Fixed169-column ON exclusion schema required')
    return p,r,t,s,full,observer,inv


def prepare(args):
    p,r,t,s,full,observer,inv=bindings();out=args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned natural58 plan root required');out.mkdir()
    freeze=out/'freeze';source=freeze/'source';shutil.copytree(p['source_snapshot'],source);shutil.copyfile(BASE,source/'LowLatencyVoiceEngine.h')
    need(inv.inventory(source)==p['fixed_inventory'],'Clean2cd source/support closure differs from completed56')
    include=freeze/'include';shutil.copytree(p['include'],include);need(inv.inventory(include)==p['header_inventory'],'Copied58 runtime differs')
    candidate=freeze/'candidate/LowLatencyVoiceEngine.h';candidate.parent.mkdir();shutil.copyfile(CANDIDATE,candidate)
    candidate_inventory=copy.deepcopy(p['fixed_inventory']);candidate_inventory['LowLatencyVoiceEngine.h']={k:identity(candidate)[k] for k in ('sha256','bytes')}
    inputs=[Path(__file__),HERE/'observer58.py',HERE/'execute_natural58.py',FULL/'vocals56.py',FULL/'observer56.py',FULL/'observer56.cpp',FULL/'columns.json',
        TRANSIENT/'transient57.py',TRANSIENT/'observer57.py',TRANSIENT/'observer57.cpp',DROP/'confidence_release42.py',DROP/'gain_time42.py',
        full.LOADING,full.BRIDGE,full.HASHER,PLAN56,RESULT56,RESULT57,FIRSTSTAGE,SOURCE_PLAN,CONTRACT,BASE,CANDIDATE]
    generator=load(HERE/'observer58.py','natural58_observer_generator');probe=freeze/'observer58.cpp'
    probe.write_text(generator.build((TRANSIENT/'observer57.cpp').read_text()))
    fixtures=[]
    for f in p['fixtures']:
        fixtures.append(copy.deepcopy(f))
    plan=dict(schema='voxshift-target-power58-full-natural-prospective-plan-v1',status='plan_only_no_build_render_or_audio_decode',
        recipe=identity(__file__),executor=identity(HERE/'execute_natural58.py'),sources=[identity(x) for x in inputs],tools=toolchain(),source_proposal=identity(SOURCE_PLAN),source_contract=identity(CONTRACT),
        completed56=identity(RESULT56),completed57=identity(RESULT57),accepted_firststage=identity(FIRSTSTAGE),base56_plan=identity(PLAN56),
        source_snapshot=str(source),baseline_inventory=p['fixed_inventory'],candidate=identity(candidate),candidate_inventory=candidate_inventory,
        include=str(include),runtime_source_commit=p['runtime_source_commit'],header_inventory=p['header_inventory'],flags=p['flags'],
        compiler=p['compiler'],compiler_system_include=p['compiler_system_include'],base_sdk=p['base_sdk'],support_inventory=p['support_inventory'],
        probe=identity(probe),columns=p['columns'],trace_dtype='native_float64',columns_count=169,
        roles=[dict(id='clean2cd',candidate=False,observer_API=0,explicit_ON=0),
            dict(id='candidate58defaultOFF',candidate=True,observer_API=1,explicit_ON=0),
            dict(id='candidate58explicitON',candidate=True,observer_API=1,explicit_ON=1)],
        observer_only_definitions=['VOXSHIFT_TARGET_POWER58_OBSERVER_API','VOXSHIFT_TARGET_POWER58_EXPLICIT_ON'],
        source_policy='Only header2cd→revised58 and explicit setup enum for ON; OFF leaves new member at default. No production mutation or macro replacement DSP.',
        runtime=p['runtime'],fixtures=fixtures,
        FP=[dict(id='production',extra_flags=[]),dict(id='off',extra_flags=['-ffp-contract=off'])],
        FP_policy='Every role/TRACE runs both policies; exact baselines and metrics compare WITHIN policy only. No cross-policy byte equality claim.',TRACE_variants=[0,1],
        execute_reuse=dict(full56_runner=identity(FULL/'vocals56.py'),transient57_runner=identity(TRANSIENT/'transient57.py'),
            summaries='Existing full56.summarize plus transient57 entry20ms/sidecar source; preserve original169-field trace and original table format',
            levels='Existing confidence_release42.level_windows, LEVEL_WINDOWS(441,2205), unchanged',
            dependency_proof='Existing heap_bridge41.Role/prove_dependencies',
            shared_APIs=['dsp_lab.audio.read_stereo','dsp_lab.hosts.render_float32','dsp_lab.metrics.rms','dsp_lab.workspace.audio_workspace','dsp_lab.workspace.run_case','dsp_lab.provenance'],
            no_native56_bindings=True,no_a788_dependency=True),
        invariants=dict(each_role_TRACE0_TRACE1_complete_padded_PCM_exact=True,
            production_clean2cd_matches_completed56_fixed=['complete_PCM_sha256','protected_hash','accepted_birth_mask','model_table_bytes','safety'],
            off_clean2cd='Fresh literal clean2cd counterfactual; no comparison to historical productionPCM bytes',
            OFF_exact=['complete paddedPCM','all169 original trace columns including explicitquietNaN bits','all current source+target Float table bytes and headers','acceptedbirth+entry+targetcommit clocks'],
            ON_exact_columns=[x for x in p['columns'] if x not in ALLOWED_ON],ON_intentional_columns=ALLOWED_ON,
            ON_exact=['all original source tables+headers','tracker/publication/gate/sourcephase/targetphase/capture/retune clocks','modelGain/correlation/reference/voicing/controls','input model reads/source prediction/innovation','accepted births/entry times'],
            ON_allowed='Only target amplitudes/targetC1/target peakmetadata/powertelemetry and dependent periodic/wet/output; no broad audio or gain exclusions',
            safety_counters_zero=['model_failures','filter_failures','future_read_attempts','stale_read_attempts'],
            readonly_reader_success_and_actual_Float_stems_exact=True),
        contexts=dict(all_model_entry_windows_samples=882,entry_window_definition='[entry,min(entry+882,transport_frames)), every model_valid rising edge from any role, bothchannels/allstems',
            original_all_fixed_context_frames=True,additional_known_anchors=ANCHORS,union_peak_contexts=True,
            no_selected_window_can_replace_complete_metrics=True),
        continuity=dict(primary_partition='entire original body, no crop; tail+framing+transport separately retained',
            window_frames=list(WIDTHS),window_ms=[10,50],alignment_frame=0,full_nonoverlapping_windows=True,
            partial_body_window='retain separately, excluded only from adjacent full-window gate consistently for all roles',
            source_relative_db='20log10(max(stemRMS,1e-30)/max(sourceRMS,1e-30)); Float64RMS',
            stems=['pre-drive wet','final output'],channels=['L','R','pooledL+R'],
            active_pair='EXACT existing gain-time rule: both neighboring original source windows in the samechannel RMS>=10**(-45/20); target/output level never selects support',
            summary='abs difference of adjacent source-relative dB; p99 linear quantile and exactmaximum, all valid pairs',
            prospective_allowances_db=ALLOWANCES,
            gate='WITHIN EACH FP policy, BOTH clips × BOTH widths × BOTH stems × L/R/pooled: candidateON p99<=clean2cd p99+0.10dB AND candidateON max<=clean2cd max+0.25dB; equal supportcounts, finite and nonempty. All48cells/96checks must pass; empties are inconclusive/blocking.',
            raw_reporting=['levels','RMS','crest','peak+frame','adjacent rawsample step','wet-minus-dry correction energy'],
            no_gain_phase_delay_polarity_or_loudness_fit=True,no_posthoc_support_or_threshold_change=True),
        shifted_coverage=dict(exact_masks=['render_active','render_eligible','render_confirmed','model_valid','voiced_weight>0'],
            exact_clock_series=['all acceptedbirthframes','all modelentryframes','all committedtargetframes'],
            first_engagement='Exact first render_active/model_valid/voiced_weight>0 frame globally and first nonzero periodic frame perchannel at each modelentry before the next invalidation; None must matchNone',
            generation_coverage='Every baseline nonzeroAC target at each corresponding acceptedbirth remains nonzeroAC; same validbirth/targetcommit ledger; perchannel targetAC presence hash/count retained',
            periodic_innovation_energy='Retain rawsumSquares/RMS for periodic,innovation,dry,wet-minus-dry in eachchannel over fullbody/tail/transport, plus periodicEnergy/innovationEnergy and ON/clean ratios; zero denominators explicitinconclusive/null, neverfitted',
            known_harmonic_intent='Require existing controlled known-signal pitch/formant/spacing/sideband gates when completed; these natural clips have NO validated F0groundtruth and no inferred harmonic pass',
            interpretation='Lower wet peaks, weaker shift, removed sections or fewer shifted frames cannot qualify the policy'),
        power_telemetry=dict(schema=generator.POWER_FIELDS,availability_explicit=True,all_target_commits=True,
            rows='Read-only targetSample==currentframe for every valid generation slot; retain accepted birth/retune ledger and all applied/requested scales,reason counts/fallbacks',
            required_ON_reason_counts_complete=True,OFF_disabled_measurements_skipped=True,alpha_max=2.,fallback_applied_scale_exact=1.,
            per_frame_event_coverage='Every ON cumulative reasoncounter increment must have a literal corresponding committed generation row at thatframe; overwritten/multiple unobservable commits block completeness, never guessed',
            actual_ON_minimum=MATCH_MINIMUM,
            actual_ON_denominator='Perclip/FP: every measured commit in original body inside a FULL source-aligned441sample window with either sourcechannelRMS>=10**(-45/20), and finitepositive sourceSupportedAc+targetSupportedAc. Boost/invalid-ratio fallbacks remainin denominator when those energies qualify.',
            actual_ON_numerator='reasonmatched(3),qualified=true, and positive finite appliedScale; at least10 AND10% denominator. At leastone countedmatch must have abs(appliedScale-1)>=1e-6. Emptydenominator or insufficientcounts blocksacceptance; allothercommits/partials stillreported.',
            masked_reference=True,DC_unchanged=True,phase_flags_false_false=True,
            nonfinite_requested_values='JSON null plus explicit isfinite flags; never silentlyzero or omitfallback'),
        result_schema=dict(schema='voxshift-target-power58-full-natural-result-v1',required_sections=['plan','builds','cases','exact_invariants','coverage','quality_cells','power_policy','all_failures','cleanup'],
            quality_statuses=['pass_named_signal_gates','fail_named_signal_gates','incomplete_or_inconclusive'],
            failure_policy='Record every failed cell/invariant with raw scalar values; no favorable retry/relabel/reduced cohort; incomplete blocks acceptance'),
        execute_prerequisite=dict(root_exact_plan_review=True,
            firststage_schema='voxshift-target-power58-firststage-unit-result-v1',
            firststage_expected_path=str(FIRSTSTAGE),
            firststage_alone_sufficient=False,
            firststage_scope='Actual24 reentry controls plus current frozen policy properties; no broad108stationary/168moving quality inference. Supported ordinary path uses fixed2048 geometry with SAME full32/paired1; natural remains actual adaptive packed.',
            broad_quality_requirement='Accepted controlled58 numerical/frequency/AM/transactional result bound to SAME candidate/contract and cleanup, OR explicit root-authorized bounded exploratory natural run retaining all broad cohorts asUNRUN and blocking qualitypromotion',
            execution_adapter='Frozen plugin-specific execute_natural58.py reuses full56/transient57/DSP Lab APIs; accepted same-source firststage identity required, explicit exploratory flag retains all broad cohorts asUNRUN'),
        bounds=dict(outer_seconds=300,compile_seconds=30,render_seconds=60,serial=True,core_soft_limit=0,
            prospective_revision='Root authorized300s for complete doubleFP cohort before any build/render; supersedes original180s proposal'),
        privacy=dict(private_audio_stays_local=True,no_reference_or_listening_key_access=True,no_private_audio_transfer=True,
            no_audio_dense_trace_or_table_bytes_retained=True,retained='source hashes, scalar summaries, per-targetcommit telemetry and selected fixed/entrycontexts only'),
        claims_excluded=['listening acceptance','all pulsing fixed','CPU/callback/miss/headroom acceptance','ARM/MPC/host qualification','installed artifact','production/default/release promotion'],
        prohibited_in_this_plan_only_phase=['build','render','decode audio','device','install','restart','Git','network','dependency installation'],
        cleanup='DSP Lab audio_workspace owns later source/build/runtime/audio/table/trace/cache scratch; durable only plans/source/hashes/scalars/logs; original clips untouched')
    prior_plan=OWN/'target-power58-natural-plan01/plan.json'
    prior=json.loads(prior_plan.read_text())
    need(all(plan[key]==prior[key] for key in ('continuity','shifted_coverage','power_telemetry','invariants','contexts','FP','bounds')),
        'Frozen plan01 quality/coverage/exclusion/cohort bounds must remain unchanged')
    plan['quality_origin_plan']=identity(prior_plan)
    plan['additional_executor_observability']=dict(
        target_C1='At every same-clock commit, ON real/imag/peak targetC1 equals clean targetC1×appliedScale within absError<=64*N*epsilon(double)*max(abs(expected),abs(clean),tinyNormal); no fit',
        reason_counters='Every within-frame row has same cumulative counters; vector delta from prior frame equals exact histogram of committed reasons at this frame',
        unit_closure='Frozen completed first-stage identity, unit plan identity, tools/runtime/header inventory/source plan/contract all match before build')
    plan['required_later_profiles']=dict(status='prospectively_declared_unrun_not_part_of_primary',
        order=['primaryDrive0Mix100','factoryDeepHouseDrive15Mix55','wetDrive15Mix100'],
        profiles=[dict(id='factoryDeepHouseDrive15Mix55',plain_drive_percent=15,plain_mix_percent=55),dict(id='wetDrive15Mix100',plain_drive_percent=15,plain_mix_percent=100)],
        original_full04_06_and_both_FP=True,original_other_controls_unchanged=True,
        accepted_mapping='Before either followup, bind actual SDK normalized/plain/engine metadata for Drive15/Mix55 or Drive15/Mix100; no assumed Float mapping, normalization, fit or source change',
        observer_followup='Later explicit control-profile derivative must retain primary observer/quality policy; primary runs FIRST and is not expanded/retried for favorable outcome',
        counts='Primary24 captures now; two later profiles add48, total72 across all three profiles. Separate bounded reviewed subruns only after primary.',
        production_decision='Both later real-preset profiles required before a production decision; primary exploratory success alone insufficient')
    if args.completion_prior_result:
        previous=json.loads(args.completion_prior_result.read_text());previous_plan=json.loads(Path(previous['plan']['path']).read_text())
        need(previous['status']=='failure_or_incomplete_retained' and previous['error']=='Actual Float controls/transport/FP/schema failed'
            and previous['owned_workspace_removed'] and not previous['all_failures'],'Exact retained harness-only interrupted run required')
        need(identity(Path(previous['plan']['path']))==previous['plan'],'Retained prior plan changed')
        need(len(previous['cases'])==3 and all(c['arithmetic']=='production' and len(c['captures'])==6 and len(c['roles'])==3
            and all(q['passed'] for q in c['quality_cells']) for c in previous['cases'][:2]),'Both passing production cases must be preserved')
        partial=previous['cases'][2];need(partial['arithmetic']=='off' and partial['id']=='splice-04' and len(partial['captures'])==1,'Exactly one retained off TRACE0 required')
        capture=partial['captures'][0];meta=capture['metadata'];need(capture['role']=='clean2cd' and capture['trace'] is False,'Retained literal clean off TRACE0 only')
        need(all(plan[key]==previous_plan[key] for key in ('continuity','shifted_coverage','power_telemetry','invariants','contexts','FP','bounds','flags','runtime','roles','columns','header_inventory','baseline_inventory','candidate_inventory'))
            and plan['probe']['sha256']==previous_plan['probe']['sha256'],'Completion must keep every C++/quality/FP/source policy unchanged')
        need(all(np.asarray(f['normalized_controls'],dtype='<f4').tobytes()==np.asarray(meta['normalized_controls'],dtype='<f4').tobytes() for f in fixtures),'Both fixtures must use the same original normalized control bits')
        plan['completion']=dict(prior_result=identity(args.completion_prior_result),prior_plan=previous['plan'],arithmetic=['off'],reused_clip='splice-04',
            reused_off_TRACE0_capture=copy.deepcopy(capture),off_engine_controls=meta['engine_controls'],off_plain_controls=meta['plain_controls'],
            new_capture_count=11,expected_build_count=6,passing_production_captures_preserved=12,completed_capture_retry=False,
            mapping_policy='Original normalizedFloat bits exact for ALL policies. Historical physical metadata only for production. OFF/ON plain+engine metadata exactly equal retained literal baseline WITHIN off policy; no gain normalization/fit.',
            reused_PCM_witness='Retained hash/metadata from the original successful Float host return; original C++ requires complete finite PCM before returning0. Fresh TRACE1 must match this exact hash. No original observation repeated.')
        plan['harness_assumption_failure']=dict(kind='cross_FP_metadata_assumption',prior_error=previous['error'],
            production_physical=fixtures[0]['accepted_physical_controls'],off_physical=meta['engine_controls'],
            production_plain=fixtures[0]['accepted_plain_controls'],off_plain=meta['plain_controls'],
            interpretation='Same original normalized Float inputs have different exact Float conversion rounding under contraction-off. This is an invalid cross-policy harness comparison, not a measured DSP regression. Original failure remains retained.')
        plan['sources'].append(identity(args.completion_prior_result));write_json(out/'harness-assumption.json',plan['harness_assumption_failure'])
    shutil.copyfile(__file__,out/'natural58.used.py');write_json(out/'plan.json',plan);print(json.dumps(identity(out/'plan.json')))


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='phase',required=True);q=sub.add_parser('prepare');q.add_argument('--output',required=True,type=Path);q.add_argument('--completion-prior-result',type=Path)
    q=sub.add_parser('execute');q.add_argument('--plan',required=True,type=Path);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--accepted-firststage-result',required=True,type=Path);q.add_argument('--exploratory-broad-unrun',action='store_true');q.add_argument('--output',required=True,type=Path)
    a=p.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B')
    if a.phase=='prepare':prepare(a)
    else:load(HERE/'execute_natural58.py','natural58_profile_executor').execute(sys.modules[__name__],a)


if __name__=='__main__':main()
