"""Retained natural51 scalars only; runner author analysis, not a rerender."""
from pathlib import Path
from collections import Counter
import json
import math
import statistics
import struct
import numpy as np
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256,write_json

REPO=Path(__file__).resolve().parents[4]
OWN=REPO/'evidence/blocked-pitch/dropout42'
SOURCE=OWN/'natural51-run01/result.json'
SOURCE_SHA='3020a6fb8cb29c71ffed2402ad9757fc07c450a0a24e6689b195ffa062cea939'
PLAN=OWN/'natural51-plan05/plan.json'
PLAN_SHA='1955cd157c8e811fcb6867e8dbea752df4ebfb60b81f3fe5e6de7433c2b458a3'
EXEC=OWN/'natural51-execution01.json'
OUT=OWN/'natural51-analysis01'
BASE='SDK-oldglobal';OFF50='capture50-disabled-oldglobal';ON50='capture50-on-oldglobal'
OFF51='source51-disabled-oldglobal';ON51='source51-on-oldglobal';ROLES=(BASE,OFF50,ON50,OFF51,ON51)


def delta(a,b):
    return dict(baseline=a,candidate=b,difference=b-a,change_percent=(b/a-1.)*100 if a else None)


def bit_equal(a,b):
    return a is b if a is None or b is None else struct.pack('>d',float(a))==struct.pack('>d',float(b))


def expand(table):return {row[0]:dict(zip(table['fields'],row[1])) for row in table['rows']}


def summary(values):
    return dict(count=len(values),minimum=min(values) if values else None,median=statistics.median(values) if values else None,
        maximum=max(values) if values else None,rms=rms(np.asarray(values,dtype=np.float64),dtype=np.float64) if values else None)


def publication(q):
    table=q['publication_to_first_entry'];rows=expand(table);pubs=[v for v in rows.values() if v['full_range_updated']==1.]
    snap=('frame','full_range_hz','full_range_confidence','full_range_ready','full_range_voiced','full_range_rms',
        'selection_hz','selection_confidence','selection_voiced','stable_yin_estimates','confirmed_available','provisional_available',
        'render_evidence_hz','render_confirmed','render_eligible','model_valid','render_active','yin_integer_global_minimum')
    def first(predicate):
        row=next((v for v in pubs if predicate(v)),None)
        return {k:row[k] for k in snap} if row else None
    categories=Counter()
    for v in pubs:
        if v['full_range_rms']<=1e-5:categories['existing_energy_threshold_not_exceeded']+=1
        elif v['full_range_confidence']<.90:categories['raw_confidence_below_existing_confirmed_selection_threshold']+=1
        elif v['stable_yin_estimates']<2:categories['selected_stable_count_below_two']+=1
        else:categories['confirmed_gate_admitted']+=1
    return dict(first_model_entry=table['first_model_entry'],retained_rows=len(rows),publication_rows=len(pubs),
        ordered_observation_categories=dict(categories),
        first_ready=first(lambda v:v['full_range_ready']==1.),first_energy_above_existing_threshold=first(lambda v:v['full_range_rms']>1e-5),
        first_raw_voiced=first(lambda v:v['full_range_voiced']==1.),first_selected_voiced=first(lambda v:v['selection_voiced']==1.),
        first_admitted=first(lambda v:v['render_eligible']==1.),
        provisional_available_rows=sum(v['provisional_available']==1. for v in rows.values()),
        semantics='Existing thresholds categorize retained public observations in source order, not uniquely reconstructed internal early-return reasons or natural F0 truth. Raw voiced and confirmed selected admission are distinct.')


def run():
    assert not OUT.exists() and sha256(SOURCE)==SOURCE_SHA and sha256(PLAN)==PLAN_SHA
    r=json.loads(SOURCE.read_text());p=json.loads(PLAN.read_text());ex=json.loads(EXEC.read_text());checks=[]
    def check(name,ok):
        checks.append(dict(name=name,passed=bool(ok)))
        if not ok:raise ValueError(name)
    check('Completed exact reviewed result',r['status']=='both_full_clips_five_roles_and_compact_observations_complete'
        and not r['interpretation_blocked'] and r['plan']['sha256']==PLAN_SHA)
    check('Ten compiled binaries and twenty complete captures',len(r['builds'])==10 and all(v['status']=='compiled' and v['returncode']==0 for v in r['builds'])
        and sum(len(c['captures']) for c in r['cases'])==20 and all(v['status']=='capture_complete' for c in r['cases'] for v in c['captures']))
    check('Successful240second bound is wall only',ex['returncode']==0 and ex['outer_timeout_seconds']==240 and ex['wall_seconds']<240 and r['timing_scored'] is False)
    check('Outer workspace removed and independently absent',r['owned_workspace_removed'] and not Path(r['owned_workspace']).exists())
    cases=[]
    for case in r['cases']:
        roles=case['roles'];fixture=next(f for f in p['fixtures'] if f['id']==case['id'])
        check(case['id']+' completed allfive roles and clip cleanup',set(roles)==set(ROLES) and case['owned_case_workspace_removed'])
        for role in ROLES:
            v=roles[role];pair=[x for x in case['captures'] if x['role']==role]
            check(case['id']+'/'+role+' TRACE pair exact',len(pair)==2 and len({x['complete_PCM_sha256'] for x in pair})==1)
            check(case['id']+'/'+role+' no synthetic guidance/FP/safety failure',all(v['whole_trace_natural_zero_checks'].values())
                and all(v['natural_effective_estimate_bit_checks'].values()) and all(v['natural_effective_flag_checks'].values())
                and all(x==0 for x in v['numerical_safety_maxima'].values())
                and all(x['metadata']['fp_environment']['caller_controls_preserved'] and x['metadata']['fp_environment']['callback_controls_stable'] for x in pair))
        check(case['id']+' actualSDK and macro0 bridges',roles[BASE]['complete_PCM_sha256']==roles[OFF50]['complete_PCM_sha256']==fixture['expected_PCM']
            and roles[BASE]['hashes']['first97']==fixture['retained_natural50']['first97']
            and roles[BASE]['hashes']['common196']==roles[OFF50]['hashes']['common196']
            and roles[ON50]['complete_PCM_sha256']==roles[OFF51]['complete_PCM_sha256']
            and roles[ON50]['hashes']['common232']==roles[OFF51]['hashes']['common232'])
        check(case['id']+'109 tracker/global/gate and transformationcoverage exact',roles[ON50]['hashes']['protected50']==roles[BASE]['hashes']['protected50']
            and len({v['hashes']['transformation_coverage'] for v in roles.values()})==1
            and all(v['transformation_coverage_exposures']==roles[BASE]['transformation_coverage_exposures'] for v in roles.values()))
        check(case['id']+'212 source51 protection and8energy exact',roles[ON50]['hashes']['protected51']==roles[ON51]['hashes']['protected51']
            and roles[ON50]['hashes']['energy']==roles[OFF51]['hashes']['energy']==roles[ON51]['hashes']['energy']
            and roles[BASE]['hashes']['energy']==roles[OFF50]['hashes']['energy'])
        anchor=roles[ON51]['source_phase'];attempt=roles[ON51]['actual_capture_attempts']
        check(case['id']+' every accepted sourcebirth exact nonempty/finite',anchor['accepted_birth_count']>0 and anchor['all_birth_anchors_exact']
            and anchor['accepted_birth_count']==attempt['accepted'] and all(x['passed'] for x in anchor['valid_generation_ranges'].values()))
        check(case['id']+' all observed capture attempts accepted nofallback',all(v['actual_capture_attempts']['attempted']==v['actual_capture_attempts']['accepted']
            and v['actual_capture_attempts']['failed']==v['actual_capture_attempts']['legacy_fallback']==0
            and not v['actual_capture_attempts']['failed_context_rows'] for role,v in roles.items() if role!=BASE))
        contexts={role:expand(v['chronology']['fixed_baseline_entry_context']) for role,v in roles.items()}
        baseframes=tuple(contexts[BASE]);check(case['id']+' frozen context frames same allroles',all(tuple(v)==baseframes for v in contexts.values()))
        check(case['id']+' retained protected targets/energies source51 exact',all(bit_equal(contexts[ON50][f][name],contexts[ON51][f][name])
            for f in baseframes for name in p['context_fields'] if name in set(p['protected51_columns']+p['energy_columns'])))
        publication_fields=[name for name in p['publication_fields'] if name not in ('model_gain_l','model_gain_r','h48_correlation_l','h48_correlation_r','h48_reference_l','h48_reference_r')]
        pubs={role:expand(v['chronology']['publication_to_first_entry']) for role,v in roles.items()}
        check(case['id']+' all saved detector/gate publication projections exact',all(tuple(v)==tuple(pubs[BASE]) for v in pubs.values())
            and all(bit_equal(pubs[BASE][f][name],pubs[role][f][name]) for role in ROLES for f in pubs[BASE] for name in publication_fields))
        entrymap={role:{e['frame']:e for e in v['chronology']['model_entries']} for role,v in roles.items()}
        check(case['id']+' model entry/admission times/exposures exact',all(tuple(v)==tuple(entrymap[BASE]) for v in entrymap.values())
            and all(entrymap[role][f]['preceding_model_closed_support']==entrymap[BASE][f]['preceding_model_closed_support']
                and entrymap[role][f]['preceding_state_exposures']==entrymap[BASE][f]['preceding_state_exposures'] for role in ROLES for f in entrymap[BASE]))
        levels={role:{(v['partition'],v['stem'],v['channel']):v for v in q['chronology']['raw_stem_levels']} for role,q in roles.items()}
        contrasts=[]
        for partition in ('body','zero_suffix','whole_transport'):
            for stem in ('dry','periodic','innovation','wet','output'):
                for channel in ('l','r'):
                    key=(partition,stem,channel);values={role:levels[role][key] for role in ROLES}
                    contrasts.append(dict(partition=partition,stem=stem,channel=channel,raw=values,
                        source51_vs_SDK_peak=delta(values[BASE]['peak'],values[ON51]['peak']),
                        source51_vs_capture50_peak=delta(values[ON50]['peak'],values[ON51]['peak']),
                        source51_vs_SDK_rms=delta(values[BASE]['rms'],values[ON51]['rms'])))
        paired=[];pairedsummary={}
        for channel in ('l','r'):
            ds=[];rows=[]
            for frame,baseentry in entrymap[BASE].items():
                vals=[entrymap[role][frame]['channels'][channel]['final_postentry_peak'] for role in ROLES]
                rows.append([frame,*vals]);ds.append(vals[-1]-vals[0])
            paired.append(dict(channel=channel,columns=['entry_frame',*ROLES],rows=rows))
            pairedsummary[channel]=dict(entries=len(rows),lower_raw_peak=sum(x<0 for x in ds),identical_raw_peak=sum(x==0 for x in ds),higher_raw_peak=sum(x>0 for x in ds),
                differences=summary(ds),meaning='Overlapping fixed postentry windows; raw peak comparisons are not independent auditory trials or artifact labels.')
        sameframe={};error_summary={}
        for role in ROLES:
            selected=[v for v in contexts[role].values() if v['model_valid']==v['render_active']==1.]
            error_summary[role]={}
            for channel in ('l','r'):
                raw=[v['dry_'+channel]-v['h48_read_in_model_'+channel] for v in selected]
                gained=[v['dry_'+channel]-v['model_gain_'+channel]*v['h48_read_in_model_'+channel] for v in selected]
                error_summary[role][channel]=dict(selected_rows=len(selected),raw_source_prediction_error=summary(raw),gained_source_prediction_error=summary(gained),
                    gain=summary([v['model_gain_'+channel] for v in selected]),selected_gain_zero_rows=sum(v['model_gain_'+channel]==0 for v in selected),
                    selected_gain_four_rows=sum(v['model_gain_'+channel]==4 for v in selected))
        example_frames=[entrymap[BASE][f]['frame'] for f in list(entrymap[BASE])[:2]]
        example_frames+=[levels[BASE][('body','output',channel)]['first_peak_frame'] for channel in ('l','r')]
        # Baseline wholebody maxima are not necessarily entry-context rows. Keep
        # each available predetermined baseline example, never nearest-time fit.
        state_names=[name for name in p['context_fields'] if name not in ('h50_stage_available',)]
        for frame in sorted(set(example_frames)):
            if frame not in contexts[BASE]:continue
            sameframe[str(frame)]={role:{name:contexts[role][frame][name] for name in state_names} for role in (BASE,ON50,ON51)}
        q0=roles[BASE]['chronology']
        caseout=dict(id=case['id'],body_frames=q0['original_body_frames'],transport_frames=q0['full_input_frames'],
            model_entry_count=len(entrymap[BASE]),coverage_all_roles_identical=roles[BASE]['transformation_coverage_exposures'],
            first_entry_publications=publication(q0),first_nonzero_periodic_and_correction={role:dict(periodic={ch:v['chronology']['body_first_nonzero']['periodic_'+ch] for ch in ('l','r')},correction=v['chronology']['body_first_nonzero_correction']) for role,v in roles.items()},
            existing_source_active_context=q0['existing_source_active_context'],
            role_guard_summaries={role:{k:v[k] for k in ('hashes','source_phase','numerical_safety_maxima')} for role,v in roles.items()},
            actual_capture_attempts={role:{k:v['actual_capture_attempts'][k] for k in ('available','attempted','accepted','failed','legacy_fallback')} for role,v in roles.items()},
            raw_level_contrasts=contrasts,fixed_entry_paired_peaks=paired,fixed_entry_peak_summary=pairedsummary,
            selected_context_source_error_and_gain=error_summary,same_frame_baseline_examples=sameframe,
            accepted_table_mean_square_ranges={role:v['chronology']['accepted_table_mean_square_ranges'] for role,v in roles.items()},
            current_listening_status='FAILED_RETAINED: candidate has not been auditioned and scalar observations do not establish a meaningful fix')
        cases.append(caseout)
    report=dict(schema='voxshift-natural51-retained-analysis-v1',status='complete_no_sound_acceptance',source=dict(path=str(SOURCE),sha256=SOURCE_SHA),
        plan=dict(path=str(PLAN),sha256=PLAN_SHA),analysis_recipe=dict(path=str(Path(__file__)),sha256=sha256(__file__)),
        execution=dict(path=str(EXEC),sha256=sha256(EXEC),wall_seconds=ex['wall_seconds'],meaning='Wall time only,238.328s under240s; no callback CPU claim'),
        authorship='Runner author retained-scalar analysis, not an independent rerender; parallel publication/admission projection checked by natural50_chronology agent',
        checks=checks,check_count=len(checks),cases=cases,all_case_workspaces_recorded_removed=True,outer_workspace_independently_absent=True,
        decision='Controlled sine success does not establish a meaningful natural pulsing fix. Source51 changes natural output only modestly; combined50+51 increases clip06 wholebody peaks versus SDK. Both cases remain failed pending a meaningful validated candidate and listening.',
        limits=['No private audio, renderer, compiler, device or preview was accessed by this analysis.',
            'Complete trace hashes and runtime guard reports are retained facts; removed full traces cannot be independently rescanned.',
            'Source-error/gain summaries use frozen sparse contexts only, not whole-signal errors, durations, pitch truth or an artifact detector.',
            'Perentry peak windows overlap. Peak/RMS reductions are not audible-quality acceptance and increases are level regressions, not uniquely diagnosed artifacts.',
            'Raw full-range voiced estimates precede selected confirmed admission. Existing field categories do not uniquely expose every internal confidence/curve early-return.',
            'Source51 target reads and all8storedtableenergies remain exact to capture50-on; target construction and natural nonstationary source-model limitations remain unresolved.',
            'No gain/phase/time fit, new quality threshold, listening acceptance, MPC/deadline/CPU or production promotion.'],
        no_audio_or_trace_reconstruction=True,quality_promotion=False)
    OUT.mkdir();write_json(OUT/'result.json',report)
    def peak(case,role,channel):return next(x['raw'][role]['peak'] for x in case['raw_level_contrasts'] if x['partition']=='body' and x['stem']=='output' and x['channel']==channel)
    lines=['# Natural51 retained findings','',
        'The natural recordings do not establish a meaningful pulsing fix. Both cases remain failed; no new listening preview or acceptance is claimed.','',
        '| Clip / channel | SDK output peak | Capture50 on | Source51 on | Source51 vs SDK |','| --- | ---: | ---: | ---: | ---: |']
    for case in cases:
        for channel in ('l','r'):
            a,b,z=(peak(case,role,channel) for role in (BASE,ON50,ON51))
            lines.append(f"| {case['id']} / {channel.upper()} | {a:.9f} | {b:.9f} | {z:.9f} | {(z/a-1)*100:+.3f}% |")
    lines+=['',
        'Clip04’s former left peak at frame17,922 remains 0.837006 (SDK0.839147). At that frame target prediction is1.048141 and gain1.048897, with periodic1.037667 plus innovation0.144635 before output trim. Source51 improves the raw source prediction error there only from0.142437 to0.141896 against Capture50. This is far smaller than the controlled sine improvement. The stored target/source mean-squares are0.175289/0.097764; target reads and energies are exact against Capture50.',
        '',
        'The clip06 combined candidate has a larger wholebody output peak than SDK, although Source51 slightly reduces Capture50’s peak. Fixed post-entry windows contain both larger and smaller peaks, so the change is not a consistent natural improvement. These are raw levels, not artifact detections.',
        '',
        'Every role preserves detector/gate/coverage and admission timing. Clip04 first raw voiced estimate is frame13,040 at397.614Hz/confidence0.8538, first selected voiced is13,301 at401.695Hz/0.9080, and confirmed model entry is13,330 at402.089Hz/0.9106 (stable count2). Clip06 corresponding frames are31,890,32,093 and32,122. Selected-to-confirmed delay is29samples (0.658ms) in each; earlier raw voiced is not confirmed admission. Source51 does not move any of these clocks.',
        '',
        'All fixed coverage/109/212/energy, actual-SDK/macro0 and TRACE bridges passed. All6,964/13,499 accepted source births anchor exactly, all available capture attempts succeed without fallback, and safety counters remain zero. Eligible-without-model exposure is zero in both clips. The1,478 saved publication rows per role preserve the earliest confidence/stability evidence without new curve observations.',
        '',
        'All ten builds and twenty captures completed in238.328seconds wall time, not callback CPU time. Perclip cleanup is recorded and the outer workspace is independently absent. Analysis used only retained scalars; no audio, new render, compile, device or preview action occurred.',
        '',
        'A narrower next causal test can examine fresh model-entry generation selection, where the old generation survives a gate closure. Current results do not justify a target normalizer, gain compensation, threshold relaxation or production promotion.']
    (OUT/'FINDINGS.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(dict(status=report['status'],checks=len(checks),report=str(OUT/'result.json'),sha256=sha256(OUT/'result.json'))))


if __name__=='__main__':run()
