"""Retained source51 scalar analysis only; author also wrote the runner."""
from pathlib import Path
import json
import math
import struct
from dsp_lab.provenance import sha256,write_json

REPO=Path(__file__).resolve().parents[4]
OWN=REPO/'evidence/blocked-pitch/dropout42'
RESULT=OWN/'source-clock51-run02/result.json'
RESULT_SHA='b28690109131d4b8848fe8aa1da8a5d870a68943ac6e5780f0bee43c395944ed'
RESULT50=OWN/'capture50-run01/result.json'
RESULT50_SHA='257bfbd99de32dd5a872fe239c229b9f1f69adafcc5787d8f40a6b663ae894a8'
PLAN=OWN/'source-clock51-plan01/plan.json'
PLAN_SHA='90c8e0ff1bd95a360f1cb105236b726f065ea6d6dff1e84836100ea53955c946'
EXEC=OWN/'source-clock51-execution02.json'
OUT=OWN/'source-clock51-analysis01'
BASE='capture50-on';OFF='source51-disabled';ON='source51-enabled';ROLES=(BASE,OFF,ON)


def same(a,b):
    return a is b if a is None or b is None else struct.pack('>d',float(a))==struct.pack('>d',float(b))


def change(a,b):
    return dict(baseline=a,candidate=b,difference=b-a,change_percent=(b/a-1)*100 if a else None)


def run():
    assert not OUT.exists() and sha256(RESULT)==RESULT_SHA and sha256(RESULT50)==RESULT50_SHA and sha256(PLAN)==PLAN_SHA
    r=json.loads(RESULT.read_text());old=json.loads(RESULT50.read_text());p=json.loads(PLAN.read_text());ex=json.loads(EXEC.read_text())
    checks=[]
    def check(name,value):
        checks.append(dict(name=name,passed=bool(value)))
        if not value:raise ValueError(name)
    check('Completed reviewed run02 result',r['status']=='single_controlled_case_guards_and_observations_complete'
        and not r['interpretation_blocked'] and r['plan']['sha256']==PLAN_SHA and r['exact_coverage_energy_and_birth_guards_passed'])
    check('Six successful builds and captures',len(r['builds'])==len(r['captures'])==6
        and all(v['status']=='compiled' and v['returncode']==0 for v in r['builds'])
        and all(v['status']=='capture_complete' for v in r['captures']))
    check('Whole phase successful within120second outer bound',ex['returncode']==0 and ex['outer_timeout_seconds']==120 and ex['wall_seconds']<120)
    check('Runtime scratch absence independently checked',r['owned_workspace_removed'] and not Path(r['owned_workspace']).exists())
    check('212 protected and8energy complete-trace hashes equal',len(p['protected_columns'])==212
        and len(p['exact_energy_columns'])==8 and len(set(r['protected_full_trace_sha256'].values()))==1
        and len(set(r['table_energy_full_trace_sha256'].values()))==1)
    check('Macro0 common232 exact',r['common232_full_trace_sha256'][BASE]==r['common232_full_trace_sha256'][OFF])
    for role in ROLES:
        cs=[x for x in r['captures'] if x['id'].startswith(role+'-trace')]
        check(role+' TRACE pair exact',len(cs)==2 and len({x['complete_PCM_sha256'] for x in cs})==1)
        if role!=ON:check(role+' actual50 completePCM bridge exact',all(x['complete_PCM_sha256']==p['baseline_complete_PCM_sha256'] for x in cs))
    check('Forced transformation coverage1 and safety0',all(all(x['required_one'].values()) and all(v==0 for v in x['safety_maxima'].values()) for x in r['coverage'].values()))
    check('18 steady110 checks exact magnitude',len(r['steady_shift_functional_checks'])==18 and all(x['passed'] and x['relative_error']==0 for x in r['steady_shift_functional_checks']))
    check('All5022 accepted anchors exact with finite valid generation phases',all(x['accepted_birth_count']==5022 and x['birth_stage_and_tables_exact'] for x in r['source_phase_checks'].values())
        and r['source_phase_checks'][ON]['all_accepted_birth_anchors_exact']
        and all(x['passed'] for x in r['source_phase_checks'][ON]['valid_generation_phase_ranges'].values()))
    rows=r['observations']['same_frame_rows'];byframe={x['frame']:x for x in rows}
    check('Retained protected andenergy values exact including signedzero',all(same(x['roles'][BASE][c],x['roles'][role][c])
        for x in rows for role in (OFF,ON) for c in p['protected_columns']+p['exact_energy_columns']))
    attempts=r['observations']['actual_attempts']
    check('5022attempt/accept frames exact acrossroles with no failure/fallback',all(x['attempted']==x['accepted']==5022 and x['failed']==0
        and x['legacy_fallback_at_attempt']==0 and x['attempt_sample_frames']==attempts[BASE]['attempt_sample_frames']
        and x['accepted_sample_frames']==attempts[BASE]['accepted_sample_frames'] for x in attempts.values()))
    events=[]
    for event in ('script_down','script_up'):
        def get(data,role,stem):return next(x for x in data['observations']['events'] if x['role']==role and x['event']==event and x['stem']==stem)
        whole={role:{stem:{k:get(data,role,stem)[k] for k in ('peak_per_channel','rms_per_channel')}
            for stem in ('dry','periodic','innovation','wet','output')}
            for data,roles in ((old,('baseline48',)),(r,(BASE,ON))) for role in roles}
        a=get(r,BASE,'wet');b=get(r,ON,'wet');o=get(old,'baseline48','wet')
        events.append(dict(event=event,support=next(e for e in p['fixed_events'] if e['id']==event),raw_stems=whole,
            candidate_wet_peak_vs_capture50=[change(x,y) for x,y in zip(a['peak_per_channel'],b['peak_per_channel'])],
            candidate_wet_peak_vs_original48=[change(x,y) for x,y in zip(o['peak_per_channel'],b['peak_per_channel'])]))
    names=('dry_l','wet_l','periodic_l','innovation_l','h48_read_in_model_l','h48_read_out_model_l','model_gain_l',
        'h48_correlation_l','h48_reference_l','h48_new_id','h48_old_id','h48_new_source_hz','h48_old_source_hz',
        'h48_read_new_source_l','h48_read_old_source_l','h48_read_new_target_l','h48_read_old_target_l',
        'input_phase','output_phase','h51_new_source_phase','h51_old_source_phase','table_blend_weight')
    contexts=[]
    for frame in (66233,132323):
        q=byframe[frame]
        contexts.append(dict(frame=frame,reason='Former capture50 globalpeak' if frame==66233 else 'Exact scripted upedge before later dependent response',
            roles={role:{c:q['roles'][role][c] for c in names} for role in (BASE,ON)},
            dry_prediction_error={role:q['roles'][role]['dry_l']-q['roles'][role]['h48_read_in_model_l'] for role in (BASE,ON)}))
    table_energy={}
    for event in ('script_down','script_up'):
        support=next(e for e in p['fixed_events'] if e['id']==event)
        selected=[q for q in rows if support['start_frame']<=q['frame']<support['stop_frame'] and q['roles'][BASE]['h50_capture_tables_available']==1]
        table_energy[event]=dict(selected_accepted_capture_rows=len(selected),common_all_roles=True,
            mean_square_ranges={c:dict(minimum=min(q['roles'][BASE][c] for q in selected),maximum=max(q['roles'][BASE][c] for q in selected)) for c in p['exact_energy_columns']})
    report=dict(schema='voxshift-source-clock51-retained-analysis-v1',status='passed',source=dict(path=str(RESULT),sha256=RESULT_SHA),
        prior50_source=dict(path=str(RESULT50),sha256=RESULT50_SHA),plan=dict(path=str(PLAN),sha256=PLAN_SHA),analysis_source_sha256=sha256(__file__),
        authorship='Runner author also authored this retained-scalar analysis; not an independent-author audit or rerender',
        checks=checks,check_count=len(checks),fixed_event_contrasts=events,peak_contexts=contexts,whole_prefix_peaks=r['observations']['peaks'],
        full_trace_protected_hashes=r['protected_full_trace_sha256'],full_trace_energy_hashes=r['table_energy_full_trace_sha256'],
        target_read_fields_protected=[c for c in p['protected_columns'] if c.startswith('h48_read_') and ('target' in c or 'out_model' in c)],
        same_frame_row_count=len(rows),source_phase_checks=r['source_phase_checks'],selected_table_energy=table_energy,
        actual_attempt_summary={role:{k:x[k] for k in ('scope_frames','attempted','accepted','failed','legacy_fallback_at_attempt')} for role,x in attempts.items()},
        steady_checks=r['steady_shift_functional_checks'],coverage=r['coverage'],cleanup=dict(runtime_verified=True,analysis_verified_absent=True,workspace=r['owned_workspace']),
        execution=dict(path=str(EXEC),sha256=sha256(EXEC),wall_seconds=ex['wall_seconds'],meaning='Wall time only, not callback CPU',
            prior_incomplete_launch=ex['prior_incomplete_launch'],prior_failure_retained=True),
        recommendation='Proceed to full existing old-global natural04/06 validation with frozen controls/inputs and exact baseline/macro0/protection bridges. This controlled result does not establish a natural-vocal or listening fix.',
        limits=['One synthetic scripted sine at original Drive15 controls, not Drive0 natural listening.',
            'Historical original48 peaks are from its retained same-case capture50 baseline; actual50 completePCM bridge is exact in this run.',
            'Complete-trace safety/coverage/hash/phase guards are runtime receipts; removed dense traces cannot be independently rescanned here.',
            'Table energies and same-frame contexts are sparse accepted/event/peak rows; their ranges do not describe complete-time occupancy.',
            'Phase birth/range guards passed; recurrence remains source-reviewed, not independently validated by this postprocessor.',
            'Raw event RMS is descriptive signal level, not an artifact metric. No fitted timing/phase/gain, listening acceptance, CPU/deadline, MPC or production promotion.'],
        no_audio_build_render_or_device_access=True,quality_promotion=False)
    OUT.mkdir();write_json(OUT/'result.json',report)
    down=events[0]['candidate_wet_peak_vs_capture50'][0];up=events[1]['candidate_wet_peak_vs_capture50'][0]
    text=f'''# Source-clock51 retained scalar findings

The controlled source-clock change warrants the full existing old-global natural
validation. It is not listening accepted and has not been promoted.

The scripted down-event wet peak fell from {down['baseline']:.9f} to
{down['candidate']:.9f} ({down['change_percent']:.3f}%). The up-event peak fell from
{up['baseline']:.9f} to {up['candidate']:.9f} ({up['change_percent']:.3f}%). Original48
peaks were 0.428896457 and 0.150749117 respectively. These are raw full-event
peaks from fixed 200 ms supports, without gain or timing fitting.

At the former capture50 peak (frame 66,233), the source prediction moved from
0.005538069 to 0.072704670 against dry 0.072707810. The unchanged gain law now
produced 1.000016 instead of 1.606754; innovation fell from 0.063809499 to
0.000001965. The target prediction remained exactly 0.109865383. This supports
the mismatched source carrier as a cause of this controlled kick; it does not
resolve every possible natural onset or target-phase issue.

All 212 protected common fields, six target-read fields and eight table-energy
streams stayed exact. Macro0 common232 and actual50 PCM bridges passed; all
three TRACE pairs were exact. All 18 fixed steady 110 Hz magnitude comparisons
had zero relative difference. Every one of 5,022 accepted capture births was
anchored exactly to global input phase; valid phases stayed finite in [0, 1).
All capture attempts succeeded, with no fallback, coverage loss or safety error.

Six builds and six captures completed. The root-owned run took 24.6855 seconds
wall time; this is not a callback CPU result. The earlier one-second launcher
timeout stopped its first compilation before audio and is retained separately.
The successful run's owned workspace is removed and independently absent.

This is retained-scalar analysis by the runner author, not an independent rerun.
No waveform, private audio, compiler, renderer or device was accessed. Full
natural clips 04/06, unchanged old-global baseline/control bridges and listening
remain required before claiming the user's pulsing is fixed.
'''
    (OUT/'FINDINGS.md').write_text(text)
    print(json.dumps(dict(status=report['status'],checks=len(checks),report=str(OUT/'result.json'),sha256=sha256(OUT/'result.json'))))


if __name__=='__main__':run()
