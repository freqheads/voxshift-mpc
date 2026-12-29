"""Retained-only released53 analysis; no audio, render, compiler or device."""
from pathlib import Path
import json
import statistics
import struct
from dsp_lab.provenance import sha256,write_json

REPO=Path(__file__).resolve().parents[4]
OWN=REPO/'evidence/blocked-pitch/dropout42'
SOURCE=OWN/'released53-run01/result.json'
SOURCE_SHA='97df55af5d29f6dd77cd8afb38589339561d30ef39f035d79c7a4d43d77d579f'
PREVIOUS=OWN/'fresh52-run01/result.json'
PREVIOUS_SHA='79f5433ca0116ebcc10e55ef2a0486ea1f52c68c4e088f8b0274ca2b8170d2ee'
PLAN=OWN/'released53-plan01/plan.json'
PLAN_SHA='e59a5a031d2f07a7cc350e9f6210fa4d539e4ab76c68b7e79390ebab4660076e'
EXEC=OWN/'released53-execution01.json'
OUT=OWN/'released53-analysis01'
BASE='SDK-oldglobal';OFF='released53-disabled';ON='released53-enabled';OLDON='fresh52-enabled';ROLES=(BASE,OFF,ON)


def delta(a,b):return dict(baseline=a,candidate=b,difference=b-a,ratio=b/a if a else None,change_percent=(b/a-1)*100 if a else None)


def expand(t):return {row[0]:dict(zip(t['fields'],row[1])) for row in t['rows']}


def identical(a,b):return a is b if a is None or b is None else struct.pack('>d',float(a))==struct.pack('>d',float(b))


def paired_summary(rows):
    ratios=[x['candidate_vs_SDK']['ratio'] for x in rows if x['candidate_vs_SDK']['ratio'] is not None]
    return dict(entries=len(rows),lower_peak=sum(x['candidate_vs_SDK']['difference']<0 for x in rows),
        equal_peak=sum(x['candidate_vs_SDK']['difference']==0 for x in rows),higher_peak=sum(x['candidate_vs_SDK']['difference']>0 for x in rows),
        minimum_ratio=min(ratios) if ratios else None,median_ratio=statistics.median(ratios) if ratios else None,
        maximum_ratio=max(ratios) if ratios else None,
        largest_absolute_increase=max(rows,key=lambda x:x['candidate_vs_SDK']['difference']) if rows else None,
        largest_absolute_decrease=min(rows,key=lambda x:x['candidate_vs_SDK']['difference']) if rows else None)


def run():
    assert not OUT.exists() and sha256(SOURCE)==SOURCE_SHA and sha256(PREVIOUS)==PREVIOUS_SHA and sha256(PLAN)==PLAN_SHA
    r=json.loads(SOURCE.read_text());old=json.loads(PREVIOUS.read_text());p=json.loads(PLAN.read_text());ex=json.loads(EXEC.read_text());checks=[];cases=[]
    def check(name,okay):
        checks.append(dict(name=name,passed=bool(okay)))
        if not okay:raise ValueError(name)
    check('Reviewed phase complete',r['status']=='both_full_clips_three_roles_and_compact_observations_complete'
        and not r['interpretation_blocked'] and r['plan']['sha256']==PLAN_SHA)
    check('Six builds and twelvecaptures complete',len(r['builds'])==6 and all(x['status']=='compiled' and x['returncode']==0 for x in r['builds'])
        and sum(len(c['captures']) for c in r['cases'])==12 and all(x['status']=='capture_complete' for c in r['cases'] for x in c['captures']))
    check('Wallbound complete, noCPUclaim',ex['returncode']==0 and ex['outer_timeout_seconds']==180 and ex['wall_seconds']<180 and not r['timing_scored'])
    check('Owned outer scratch removed independently absent',r['owned_workspace_removed'] and not Path(r['owned_workspace']).exists())
    for case in r['cases']:
        roles=case['roles'];oldcase=next(c for c in old['cases'] if c['id']==case['id']);fixture=next(c for c in p['fixtures'] if c['id']==case['id'])
        check(case['id']+' allroles/clipcleanup',set(roles)==set(ROLES) and case['owned_case_workspace_removed'])
        for role,v in roles.items():
            cs=[x for x in case['captures'] if x['role']==role]
            check(case['id']+'/'+role+' TRACE/natural/safety',len(cs)==2 and len({x['complete_PCM_sha256'] for x in cs})==1
                and all(v['wholetrace_guidance_zero'].values()) and all(v['natural_estimate_bits'].values()) and all(v['natural_flags'].values())
                and all(x==0 for x in v['numerical_safety'].values()))
        check(case['id']+' SDK/macro0 complete bridges',roles[BASE]['complete_PCM_sha256']==roles[OFF]['complete_PCM_sha256']==fixture['expected_PCM']
            and roles[BASE]['hashes']['common243']==roles[OFF]['hashes']['common243']==oldcase['roles'][BASE]['hashes']['common243']
            and roles[BASE]['hashes']['first97']==fixture['baseline_first97'] and roles[BASE]['hashes']['common196']==fixture['baseline_common196'])
        check(case['id']+'193protected/capture/coverage exact',len(p['protected_columns'])==193
            and roles[BASE]['hashes']['protected']==roles[ON]['hashes']['protected']
            and roles[BASE]['hashes']['accepted_capture_mask']==roles[ON]['hashes']['accepted_capture_mask']
            and all(v['model_entry_frames']==fixture['fixed_model_entry_frames'] and v['accepted_captures']==roles[BASE]['accepted_captures']
                and v['observations']['coverage']==roles[BASE]['observations']['coverage'] for v in roles.values()))
        witness=roles[ON]['conditional_entry_choice'];choices={role:{x['frame']:x for x in v['entry_choice_observations']} for role,v in roles.items()}
        check(case['id']+' exactzero/nonzero conditional branchwitnesses',witness['fully_released_entries']>0 and witness['still_audible_entries']>0
            and all(witness[k] for k in ('all_prior_weights_exact_to_baseline','all_released_previous_current_equal','all_released_old_new_raw_reads_equal','all_nonzero_prior_weights_keep_baseline_previous_choice'))
            and all(v['prior_voiced_weight']==choices[BASE][f]['prior_voiced_weight'] for f,v in choices[ON].items()))
        contexts={role:expand(v['observations']['fixed_context']) for role,v in roles.items()}
        check(case['id']+' retained protected newcurrent contexts exact',all(identical(contexts[BASE][f][name],contexts[ON][f][name]) for f in contexts[BASE]
            for name in p['context_fields'] if name in p['protected_columns']))
        entry={role:{e['frame']:e for e in v['observations']['entry_first128']} for role,v in roles.items()}
        previous_entry={e['frame']:e for e in oldcase['roles'][OLDON]['observations']['entry_first128']}
        levels={role:{(x['partition'],x['stem'],x['channel']):x for x in v['observations']['raw_stem_levels']} for role,v in roles.items()}
        previous_levels={(x['partition'],x['stem'],x['channel']):x for x in oldcase['roles'][OLDON]['observations']['raw_stem_levels']}
        raw=[]
        for key,a in levels[BASE].items():
            b=levels[ON][key];z=previous_levels[key]
            raw.append(dict(partition=key[0],stem=key[1],channel=key[2],SDK=a,released53=b,fresh52=z,
                candidate_peak_vs_SDK=delta(a['peak'],b['peak']),candidate_rms_vs_SDK=delta(a['rms'],b['rms']),candidate_peak_vs52=delta(z['peak'],b['peak'])))
        pairs={};gain={};endpoint={}
        frames=list(entry[BASE])
        for ch in ('l','r'):
            pairs[ch]={};endpoint[ch]={}
            for stem in ('wet','output'):
                rows=[]
                for frame in frames:
                    a=entry[BASE][frame]['channels'][ch]['raw_stems'][stem];b=entry[ON][frame]['channels'][ch]['raw_stems'][stem];z=previous_entry[frame]['channels'][ch]['raw_stems'][stem]
                    condition='fully_released' if choices[ON][frame]['prior_voiced_weight']==0. else 'still_audible'
                    rows.append(dict(frame=frame,endpoint=condition,prior_voiced_weight=choices[ON][frame]['prior_voiced_weight'],SDK=a,released53=b,fresh52=z,
                        candidate_vs_SDK=delta(a['peak'],b['peak']),candidate_vs52=delta(z['peak'],b['peak'])))
                pairs[ch][stem]=dict(summary=paired_summary(rows),all_pairs=rows)
                endpoint[ch][stem]={group:paired_summary([x for x in rows if x['endpoint']==group]) for group in ('fully_released','still_audible')}
            gain[ch]={}
            for role in (BASE,OFF,ON,OLDON):
                es=list(previous_entry.values()) if role==OLDON else list(entry[role].values())
                gain[ch][role]=dict(entry_windows=len(es),zero_minimum_windows=sum(e['channels'][ch]['gain_minimum']==0. for e in es),
                    four_maximum_windows=sum(e['channels'][ch]['gain_maximum']==4. for e in es),
                    maximum_of_window_maxima=max(e['channels'][ch]['gain_maximum'] for e in es),
                    four_maximum_entry_frames=[e['frame'] for e in es if e['channels'][ch]['gain_maximum']==4.],
                    meaning='Overlapping first128 windows touching clamp, not frame counts/durations or auditory dropout counts')
        examples={}
        interesting={17796,68575,274533,464889,838119}
        interesting.update(pairs[ch]['output']['summary']['largest_absolute_increase']['frame'] for ch in ('l','r'))
        for frame in sorted(interesting):
            if frame not in entry[BASE]:continue
            examples[str(frame)]=dict(frame=frame,condition=choices[ON][frame],baseline_condition=choices[BASE][frame],
                entry_window={BASE:entry[BASE][frame],ON:entry[ON][frame],OLDON:previous_entry[frame]},
                entry_state={role:contexts[role][frame] for role in (BASE,ON)},
                fixed_boundary_states={role:[dict(frame=f,values=contexts[role][f]) for f in (frame-1,frame,frame+1,frame+16,frame+32,frame+64,frame+128) if f in contexts[role]] for role in (BASE,ON)})
        repaired=[]
        for frame in (464889,838119):
            if frame not in entry[BASE]:continue
            equal=entry[BASE][frame]['channels']==entry[ON][frame]['channels']
            check(case['id']+'52problem'+str(frame)+' first128allstem/gain exactSDK',equal)
            repaired.append(dict(frame=frame,all_first128_stem_level_peak_RMS_gain_ranges_exact_to_SDK=equal,condition=choices[ON][frame]))
        cases.append(dict(id=case['id'],model_entries=len(frames),accepted_captures=roles[BASE]['accepted_captures'],coverage=roles[BASE]['observations']['coverage'],
            conditional_witnesses=witness,raw_level_comparisons=raw,first128_paired=pairs,endpoint_groups=endpoint,gain_clamp_windows=gain,
            repaired52_problem_frames=repaired,selected_examples=examples,
            recorded_full_trace_hashes={role:v['hashes'] for role,v in roles.items()},
            current_listening_status='FAILED_RETAINED until a separately rendered diagnostic candidate is heard; no solved-pulsing claim'))
    report=dict(schema='voxshift-released53-retained-analysis-v1',status='complete_limited_diagnostic_listening_reasonable_not_accepted',
        source=dict(path=str(SOURCE),sha256=SOURCE_SHA),previous52=dict(path=str(PREVIOUS),sha256=PREVIOUS_SHA),plan=dict(path=str(PLAN),sha256=PLAN_SHA),
        recipe=dict(path=str(Path(__file__)),sha256=sha256(__file__)),execution=dict(path=str(EXEC),sha256=sha256(EXEC),wall_seconds=ex['wall_seconds'],meaning='wall time only, not callback CPU'),
        authorship='Runner author retained-scalar analysis; not an independent-author rerender',checks=checks,check_count=len(checks),cases=cases,
        decision='The exact released endpoint preserves the52 calibration benefit while removing its major short-gap regressions. A limited diagnostic listening comparison is reasonable to assess audibility, with all remaining +4–5percent entry-peak increases retained. Meaningful audible pulsing improvement and overall sound acceptance are not established; main04latepeak remains.',
        limits=['Both complete clips remain failed until a meaningful validated candidate is heard. This report does not create audio or a preview.',
            'Raw first128 peak/RMS comparisons and clamp-window counts are overlapping descriptive stage observations, not independent quality trials or auditory artifact labels.',
            'Whole-body peaks staying fixed does not establish an absence of local regression; remaining first128 rises reach4.42percent04R/5.15percent06R.',
            'Protected streams and branch witnesses are retained runtime facts; no removed dense trace is independently rescanned.',
            'Accepted capture counts are observed. Tentative attempt seam remains unavailable in allSDK-onlyroles, not zero.',
            'No fitted gain/phase/timing, new numerical threshold, production/default, CPU/deadline, hardware or monitoring-latency claim.'],
        no_audio_compile_renderer_browser_device_access=True,quality_promotion=False)
    OUT.mkdir();write_json(OUT/'result.json',report)
    lines=['# Released53 retained findings','',
        'The exact-zero release endpoint retains the entry-calibration benefit and removes Fresh52’s major short-gap regressions. A limited diagnostic listening comparison is reasonable; audible pulsing improvement remains unproven and both cases remain failed pending listening.','',
        '| Clip/channel | SDK body output peak | Released53 peak | Change | SDK/Released53 RMS |','| --- | ---: | ---: | ---: | ---: |']
    for case in cases:
        for ch in ('l','r'):
            row=next(x for x in case['raw_level_comparisons'] if x['partition']=='body' and x['stem']=='output' and x['channel']==ch)
            lines.append(f"| {case['id']}/{ch.upper()} | {row['SDK']['peak']:.9f} | {row['released53']['peak']:.9f} | {row['candidate_peak_vs_SDK']['change_percent']:+.5f}% | {row['SDK']['rms']:.9f}/{row['released53']['rms']:.9f} |")
    lines+=['',
        'At the prior52 problem entries464,889 and838,119, every retained first128 stem peak/RMS and gain range is exactlySDK again. Their prior voicing weights are0.51808/0.51800; the previous-generation choice is preserved. The53 endpoint is existing exact0, with no epsilon or gap-duration cutoff.',
        '',
        'The branch witnesses are30fullyreleased/120still-audible entries on04 and29/51 on06. All intended previous-index and old/new raw-read conditions pass. Left first128 output peaks are lower/equal/higher at26/120/4 of150 entries on04 and21/53/6 of80 on06. Remaining largest increases are04 frame484,116 (+4.28%L/+4.42%R) and06 frame274,533 (+4.46%L/+5.15%R). Whole-body maxima do not hide these retained local increases.',
        '',
        'Left gain-clamp windows reaching4 fall11→2 on04 and15→2 on06; zero-minimum windows fall29→16 and20→12. Requested long-gap entry17,796 still peaks0.838993 againstSDK0.839147;68,575 improves0.525797→0.524474;274,533 rises0.369660→0.386156 while its gain range improves from0.916–4 to0.898–1.119. Calibrated gain therefore does not prove lower output peaks.',
        '',
        'All193current/new-read/tracker/gate/coverage fields, accepted capture masks, macro-zero completePCM/common243 and TRACE guards pass. Model-entry clocks remain unchanged; accepted captures remain6,964/13,499, eligible-without-model exposure0 and numerical safety0. Actual tentative attempts remain unavailable rather than favorable zeros.',
        '',
        'Six builds/twelve captures completed in116.544seconds wall time, not callback CPU time. Clip cleanup is recorded and outer scratch independently absent. Analysis accessed retained scalars only: no audio, new render, compile, browser, preview or device action.',
        '',
        'The main04late peak is essentially unchanged. This is a narrower entry-behavior candidate for diagnostic listening, not a demonstrated full volume-kick or tracking/acquisition fix and not production acceptance.']
    (OUT/'FINDINGS.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(dict(status=report['status'],checks=len(checks),path=str(OUT/'result.json'),sha256=sha256(OUT/'result.json'))))


if __name__=='__main__':run()
