"""Retained-only fresh52 consistency, entry-level and regression analysis."""
from pathlib import Path
import json
import statistics
import struct
from dsp_lab.provenance import sha256,write_json

REPO=Path(__file__).resolve().parents[4]
OWN=REPO/'evidence/blocked-pitch/dropout42'
SOURCE=OWN/'fresh52-run01/result.json'
SOURCE_SHA='79f5433ca0116ebcc10e55ef2a0486ea1f52c68c4e088f8b0274ca2b8170d2ee'
PLAN=OWN/'fresh52-plan01/plan.json'
PLAN_SHA='e4138dd3da720ba974e86060bc126616ab7aac9a5d20e47fe2b3dfefe37746cc'
OLD=OWN/'natural51-run01/result.json'
OLD_SHA='3020a6fb8cb29c71ffed2402ad9757fc07c450a0a24e6689b195ffa062cea939'
EXEC=OWN/'fresh52-execution01.json'
OUT=OWN/'fresh52-analysis01'
BASE='SDK-oldglobal';OFF='fresh52-disabled';ON='fresh52-enabled';ROLES=(BASE,OFF,ON)


def delta(a,b):return dict(baseline=a,candidate=b,difference=b-a,ratio=b/a if a else None,change_percent=(b/a-1)*100 if a else None)


def expand(t):return {row[0]:dict(zip(t['fields'],row[1])) for row in t['rows']}


def identical(a,b):return a is b if a is None or b is None else struct.pack('>d',float(a))==struct.pack('>d',float(b))


def paired_summary(rows):
    ratios=[x['peak']['ratio'] for x in rows if x['peak']['ratio'] is not None]
    maximum=max(rows,key=lambda x:x['peak']['difference']) if rows else None
    minimum=min(rows,key=lambda x:x['peak']['difference']) if rows else None
    return dict(entries=len(rows),lower_peak=sum(x['peak']['difference']<0 for x in rows),same_peak=sum(x['peak']['difference']==0 for x in rows),
        higher_peak=sum(x['peak']['difference']>0 for x in rows),minimum_ratio=min(ratios) if ratios else None,
        median_ratio=statistics.median(ratios) if ratios else None,maximum_ratio=max(ratios) if ratios else None,
        maximum_absolute_increase=maximum,maximum_absolute_decrease=minimum)


def run():
    assert not OUT.exists() and sha256(SOURCE)==SOURCE_SHA and sha256(PLAN)==PLAN_SHA and sha256(OLD)==OLD_SHA
    r=json.loads(SOURCE.read_text());p=json.loads(PLAN.read_text());old=json.loads(OLD.read_text());ex=json.loads(EXEC.read_text());checks=[];cases=[]
    def check(name,okay):
        checks.append(dict(name=name,passed=bool(okay)))
        if not okay:raise ValueError(name)
    check('Completed reviewed three-role phase',r['status']=='both_full_clips_three_roles_and_compact_observations_complete' and not r['interpretation_blocked'] and r['plan']['sha256']==PLAN_SHA)
    check('Six builds twelvecaptures complete',len(r['builds'])==6 and all(x['status']=='compiled' and x['returncode']==0 for x in r['builds'])
        and sum(len(c['captures']) for c in r['cases'])==12 and all(x['status']=='capture_complete' for c in r['cases'] for x in c['captures']))
    check('Whole wallbound successful',ex['returncode']==0 and ex['wall_seconds']<180 and ex['outer_timeout_seconds']==180)
    check('Owned outer workspace removed independently absent',r['owned_workspace_removed'] and not Path(r['owned_workspace']).exists())
    for case in r['cases']:
        roles=case['roles'];fixture=next(x for x in p['fixtures'] if x['id']==case['id']);oldcase=next(x for x in old['cases'] if x['id']==case['id'])
        baseline_entries=oldcase['roles'][BASE]['chronology']['model_entries']
        gap={e['frame']:e['frame']-e['preceding_model_closed_support'][0] for e in baseline_entries}
        prior_support={e['frame']:e['preceding_model_closed_support'] for e in baseline_entries}
        check(case['id']+' allroles/clip cleanup',set(roles)==set(ROLES) and case['owned_case_workspace_removed'])
        for role,v in roles.items():
            captures=[x for x in case['captures'] if x['role']==role]
            check(case['id']+'/'+role+' TRACE and natural/safety guards',len(captures)==2 and len({x['complete_PCM_sha256'] for x in captures})==1
                and all(v['wholetrace_guidance_zero'].values()) and all(v['natural_estimate_bits'].values()) and all(v['natural_flags'].values())
                and all(x==0 for x in v['numerical_safety'].values()))
        check(case['id']+' SDK and disabled bridges',roles[BASE]['complete_PCM_sha256']==roles[OFF]['complete_PCM_sha256']==fixture['expected_PCM']
            and roles[BASE]['hashes']['first97']==fixture['baseline_first97'] and roles[BASE]['hashes']['common196']==fixture['baseline_common196']
            and roles[BASE]['hashes']['common243']==roles[OFF]['hashes']['common243'])
        check(case['id']+'193 protected/current/newread/capture fields exact',len(p['protected_columns'])==193 and roles[BASE]['hashes']['protected']==roles[ON]['hashes']['protected']
            and roles[BASE]['hashes']['accepted_capture_mask']==roles[ON]['hashes']['accepted_capture_mask'])
        check(case['id']+' unchanged coverage/admission and acceptedcount',all(v['model_entry_frames']==fixture['fixed_model_entry_frames']
            and v['accepted_captures']==roles[BASE]['accepted_captures'] and v['observations']['coverage']==roles[BASE]['observations']['coverage'] for v in roles.values())
            and len({v['hashes']['publication_projection'] for v in roles.values()})==1)
        aliases=roles[ON]['enabled_entry_alias']
        check(case['id']+' nonempty everyentry alias/read coincidence',aliases['entries']>0 and aliases['entries']==len(baseline_entries)
            and aliases['all_previous_current_equal'] and aliases['all_old_new_raw_reads_equal'])
        contexts={role:expand(v['observations']['fixed_context']) for role,v in roles.items()}
        check(case['id']+' retained protected contexts exact',all(identical(contexts[BASE][f][name],contexts[ON][f][name])
            for f in contexts[BASE] for name in p['context_fields'] if name in p['protected_columns']))
        entry={role:{e['frame']:e for e in v['observations']['entry_first128']} for role,v in roles.items()}
        levels={role:{(v['partition'],v['stem'],v['channel']):v for v in q['observations']['raw_stem_levels']} for role,q in roles.items()}
        contrasts=[]
        for key in levels[BASE]:
            a=levels[BASE][key];b=levels[ON][key]
            contrasts.append(dict(partition=key[0],stem=key[1],channel=key[2],baseline=a,candidate=b,
                peak=delta(a['peak'],b['peak']),rms=delta(a['rms'],b['rms'])))
        paired={};gains={};strata={}
        frames=list(entry[BASE])
        for ch in ('l','r'):
            paired[ch]={};gains[ch]={};strata[ch]={}
            for stem in ('output','wet'):
                rows=[]
                for index,frame in enumerate(frames):
                    a=entry[BASE][frame]['channels'][ch]['raw_stems'][stem];b=entry[ON][frame]['channels'][ch]['raw_stems'][stem]
                    label='initial' if index==0 else 'short_closed_le128' if gap[frame]<=128 else 'long_closed_gt128'
                    rows.append(dict(frame=frame,closed_samples=gap[frame],stratum=label,baseline=a,candidate=b,peak=delta(a['peak'],b['peak']),rms=delta(a['rms'],b['rms'])))
                paired[ch][stem]=dict(summary=paired_summary(rows),all_fixed_pairs=rows)
                strata[ch][stem]={label:paired_summary([x for x in rows if x['stratum']==label]) for label in ('initial','short_closed_le128','long_closed_gt128')}
            for role in ROLES:
                es=list(entry[role].values());gains[ch][role]=dict(entry_windows=len(es),windows_with_zero_minimum=sum(e['channels'][ch]['gain_minimum']==0 for e in es),
                    windows_reaching_four_maximum=sum(e['channels'][ch]['gain_maximum']==4 for e in es),
                    smallest_window_minimum=min(e['channels'][ch]['gain_minimum'] for e in es),largest_window_maximum=max(e['channels'][ch]['gain_maximum'] for e in es),
                    four_maximum_frames=[e['frame'] for e in es if e['channels'][ch]['gain_maximum']==4],
                    meaning='Counts entry windows touching a clamp, not sample duration, independent events or auditory dropout counts')
        requested={};additional={}
        examples=(17796,68575,274533)
        regression_frames={paired[ch]['output']['summary']['maximum_absolute_increase']['frame'] for ch in ('l','r')}
        for frame in sorted(set(examples)|regression_frames):
            if frame not in entry[BASE]:continue
            record=dict(frame=frame,closed_support=prior_support[frame],closed_samples=gap[frame],
                entry_window={role:entry[role][frame] for role in (BASE,ON)},
                same_frame_entry={role:contexts[role][frame] for role in (BASE,ON)},
                boundary_contexts={role:[dict(frame=f,values=contexts[role][f]) for f in (frame-1,frame,frame+1,frame+16,frame+32,frame+64,frame+128) if f in contexts[role]] for role in (BASE,ON)})
            (requested if frame in examples else additional)[str(frame)]=record
        cases.append(dict(id=case['id'],model_entries=len(frames),coverage=roles[BASE]['observations']['coverage'],accepted_captures=roles[BASE]['accepted_captures'],
            alias_guards=aliases,all_attempt_seams_unavailable=True,raw_level_contrasts=contrasts,entry_first128_paired=paired,gain_window_clamps=gains,
            gap_strata=dict(policy='Posthoc descriptive initial/closed<=128/>128 samples, using existing callback length and sealedbaselineclosed-supports. All cases retained; not an acceptance gate.',results=strata),
            requested_stale_examples=requested,largest_local_regression_examples=additional,
            recorded_full_trace_hashes={role:v['hashes'] for role,v in roles.items()},
            current_listening_status='FAILED_RETAINED; no new audio was generated or auditioned by this analysis'))
    report=dict(schema='voxshift-fresh52-retained-analysis-v1',status='complete_not_qualified',source=dict(path=str(SOURCE),sha256=SOURCE_SHA),
        plan=dict(path=str(PLAN),sha256=PLAN_SHA),closed_gap_source=dict(path=str(OLD),sha256=OLD_SHA,role=BASE),
        recipe=dict(path=str(Path(__file__)),sha256=sha256(__file__)),execution=dict(path=str(EXEC),sha256=sha256(EXEC),wall_seconds=ex['wall_seconds'],meaning='walltime only, not callback CPU'),
        authorship='Runner author retained-scalar analysis; not an independent-author rerender',checks=checks,check_count=len(checks),cases=cases,
        decision='Fresh52 removes some entry gain-clamp excursions but is not a consistently better/no-regression fix. Wholeclip peaks barely change; local first128 peaks rise by49–50percent on04 and32–33percent on06. Preserve the mechanism and failures, do not promote or audition as fixed.',
        limits=['First128 windows overlap at short gaps; raw peaks/RMS are not independent trials, subjective artifacts or loudness-matched quality scores.',
            'Gap strata are descriptive partitions of all original entries, not favorable exclusions or a new sonic threshold.',
            'Most severe local increases occur after29-frame modelclosed runs with voicing weight still about.518 before and.529 after reentry; modelinvalid does not imply fullysilent/released.',
            'Accepted capture mask is observed; tentative attempt seam remains unavailable inSDKonlyheaders. Zero safety counters do not establish callback deadline performance.',
            'Fulltrace preservation is checked through retained runtimehashes; no removed dense trace was reconstructed. Newarraywrite preservation is source review plus exact new-read/extrema/energy fields, not an independent fullarray snapshot.',
            'No new private audio access, render, compile, device/preview action, fitting, production/default or listening acceptance. Both cases remainfailed.'],
        no_audio_or_trace_reconstruction=True,quality_promotion=False)
    OUT.mkdir();write_json(OUT/'result.json',report)
    lines=['# Fresh52 retained findings','',
        'The stale-side ablation improves entry calibration but is not qualified as a no-regression sound fix. Both cases remain failed; no preview or acceptance is claimed.','',
        '| Clip/channel | SDK whole-body output peak | Fresh52 peak | Change | SDK/Fresh52 output RMS |','| --- | ---: | ---: | ---: | ---: |']
    for case in cases:
        for ch in ('l','r'):
            row=next(x for x in case['raw_level_contrasts'] if x['partition']=='body' and x['stem']=='output' and x['channel']==ch)
            lines.append(f"| {case['id']}/{ch.upper()} | {row['baseline']['peak']:.9f} | {row['candidate']['peak']:.9f} | {row['peak']['change_percent']:+.4f}% | {row['baseline']['rms']:.9f}/{row['candidate']['rms']:.9f} |")
    lines+=['',
        'In fixed first-128-frame entry windows, 04 L peaks are lower/equal/higher in90/2/58 of150 entries;06 L44/3/33 of80. Median ratios are approximately0.99986/0.99989. Gains reaching the4x clamp fall from11to2 windows on04 L and15to2 on06 L; zero-minimum windows fall29to15 and20to11. Remaining clamp windows are retained in JSON.',
        '',
        'The largest local increases are substantial despite unchanged whole-clip maxima: at04 frame464,889 output rises0.318510→0.476065 (+49.47%;right+50.46%); at06 frame838,119 it rises0.244982→0.323295 (+31.97%;right+32.58%). Both follow29-sample closed runs. Voiced weight is still about0.518 immediately before and0.529 at entry; the ablation replaces a still-audible side. These retained stage relationships do not establish an auditory click mechanism by themselves.',
        '',
        'For the requested longer stale gaps (2,697/3,074/12,296samples), frames17,796/68,575/274,533 gain clamps improve. Their left first128 output peaks change0.839147→0.838993,0.525797→0.524474 and0.369660→0.386156. The third rises about4.46%. New current arrays/reads remain protected; altered previous selection is isolated.',
        '',
        'A descriptive128-sample split retains every entry:04 has106short/43long plusinitial;06 has41short/38long plusinitial. Short-gap left peak ratios span0.701–1.495 and0.793–1.320; long-gap ratios span0.833–1.059 and0.721–1.045. These strata diagnose context; they are not a new eligibility or quality threshold.',
        '',
        'All193protected/current/new-read/coverage/capture and natural-publication guards pass. Disabled completePCM/common243 and both TRACE pairs bridge exactly. All150/80 enabled entries alias old/current and read the same new source/target. Accepted capture counts6,964/13,499 and model-entry clocks are unchanged, eligible-without-model exposure is0, numerical safety counters0. Tentative attempts are unavailable, not zero.',
        '',
        'Six builds/twelve captures completed in113.140seconds wall time, not callback CPU time. Perclip cleanup is recorded and outer scratch is independently absent. This analysis read only retained scalar records; no audio, rendering, compiler, device or preview action occurred.',
        '',
        'The next isolated semantic question is fully released reentry versus a brief interruption while voicing remains audible. This report changes no policy and preserves all52failures.']
    (OUT/'FINDINGS.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(dict(status=report['status'],checks=len(checks),path=str(OUT/'result.json'),sha256=sha256(OUT/'result.json'))))


if __name__=='__main__':run()
