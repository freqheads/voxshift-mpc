"""Retained-only capture50 consistency/stage audit; never loads or renders audio.

The author also wrote the runner. This separate JSON postprocessor is not an
independent-author review or a reconstruction of the removed complete traces.
"""
from pathlib import Path
from collections import Counter
import json
import math
import struct

from dsp_lab.provenance import sha256,write_json

REPO=Path(__file__).resolve().parents[4]
OWN=REPO/'evidence/blocked-pitch/dropout42'
RESULT=OWN/'capture50-run01/result.json'
RESULT_SHA='257bfbd99de32dd5a872fe239c229b9f1f69adafcc5787d8f40a6b663ae894a8'
PLAN=OWN/'capture50-plan02/plan.json'
PLAN_SHA='852993cf7121ae7c825222d76d6cde86b692c60b5fa5ce78db70392e16ef3581'
OUT=OWN/'capture50-audit01'
BASE='baseline48';OFF='capture50-disabled';ON='capture50-enabled'
ROLES=(BASE,OFF,ON)
BASE_PCM='c4ab65bd017c6e56990cd447b362ce5cf15dbe97f29e8d4f7151861c9c38aff8'
EVENTS=(('request_on',11025),('script_down',66167),('script_up',132323),('controller_off',220500))
CONTEXT_FIELDS=('dry_l','dry_r','periodic_l','periodic_r','innovation_l','innovation_r',
    'wet_l','wet_r','output_l','output_r','source_hz','h48_effective_hz',
    'model_gain_l','model_gain_r','h48_correlation_l','h48_correlation_r','h48_reference_l','h48_reference_r',
    'voiced_weight','render_eligible','render_active','model_valid','table_blend_weight',
    'h48_read_new_source_l','h48_read_old_source_l','h48_read_in_model_l',
    'h48_read_new_target_l','h48_read_old_target_l','h48_read_out_model_l',
    'h48_new_id','h48_old_id','h48_new_period','h48_old_period','h48_new_source_hz','h48_old_source_hz',
    'h48_new_capture_sample','h48_old_capture_sample','h48_new_target_sample','h48_old_target_sample')
TABLE_FIELDS=tuple('h50_'+generation+'_'+kind+'_'+bound+'_'+channel
    for generation in ('new','old') for kind in ('source','target')
    for bound in ('minimum','maximum') for channel in ('l','r'))


def identical(a,b):
    if a is None or b is None:return a is None and b is None
    return struct.pack('>d',float(a))==struct.pack('>d',float(b))


def delta(a,b):
    return dict(baseline=a,candidate=b,difference=b-a,
                change_percent=(b/a-1)*100 if a else None,
                ratio_db=20*math.log10(b/a) if a>0 and b>0 else None)


def run():
    assert not OUT.exists()
    assert sha256(RESULT)==RESULT_SHA and sha256(PLAN)==PLAN_SHA
    r=json.loads(RESULT.read_text());p=json.loads(PLAN.read_text())
    checks=[]
    def check(name,value):
        checks.append(dict(name=name,passed=bool(value)))
        if not value:raise ValueError(name)
    check('Completed exact frozen one-case result',r['status']=='single_controlled_case_guards_and_observations_complete'
          and not r['interpretation_blocked'] and r['plan']['sha256']==PLAN_SHA and r['exact_and_coverage_guards_passed'])
    check('Six successful builds and six complete captures',len(r['builds'])==len(r['captures'])==6
          and all(x['status']=='compiled' and x['returncode']==0 for x in r['builds'])
          and all(x['status']=='capture_complete' for x in r['captures']))
    check('Runtime workspace absence independently checked',r['owned_workspace_removed'] and not Path(r['owned_workspace']).exists())
    for role in ROLES:
        pair=[c for c in r['captures'] if c['id'].startswith(role+'-trace')]
        check(role+' TRACE pair recorded exact',len(pair)==2 and len({c['complete_PCM_sha256'] for c in pair})==1)
        if role!=ON:check(role+' retained48 PCM exact',all(c['complete_PCM_sha256']==BASE_PCM for c in pair))
        for c in pair:
            m=c['metadata']
            check(c['id']+' complete controls/schema/FP',m['frames']==229376 and m['rate']==44100 and m['block']==128
                  and m['timed'] is False and m['latency_samples']==0 and m['trace_columns']==p['common_columns']+p['appended_columns']
                  and len(m['trace_columns'])==len(set(m['trace_columns']))==232
                  and m['fp_environment']['caller_controls_preserved'] and m['fp_environment']['callback_controls_stable'])
    check('109 full-trace protected hashes agree',len(p['protected_columns'])==109 and len(set(r['protected_full_trace_sha256'].values()))==1)
    check('Disabled common196 hash agrees',r['common196_full_trace_sha256'][BASE]==r['common196_full_trace_sha256'][OFF])
    check('Every role retains active forced-window processing and numerical safety',all(all(x['required_one'].values())
          and all(v==0 for v in x['safety_maxima'].values()) for x in r['coverage'].values()))
    check('All18 fixed steady physical110 functional checks passed',len(r['steady_shift_functional_checks'])==18
          and all(x['passed'] and x['relative_error']<=.001 for x in r['steady_shift_functional_checks']))
    rows=r['observations']['same_frame_rows'];frames=[q['frame'] for q in rows]
    check('Sparse chronology sorted unique within original prefix',frames==sorted(set(frames)) and all(0<=f<229320 for f in frames))
    check('Sparse fields share same source frames/allroles',all(set(q['roles'])==set(ROLES) for q in rows))
    check('All retained protected109 values exact, preserving finite signed zero',all(identical(q['roles'][BASE][name],q['roles'][role][name])
          for q in rows for role in (OFF,ON) for name in p['protected_columns']))
    check('All retained disabled common196 values exact',all(identical(q['roles'][BASE][name],q['roles'][OFF][name])
          for q in rows for name in p['common_columns']))
    check('All retained baseline/disabled table extrema agree',all(identical(q['roles'][BASE][name],q['roles'][OFF][name])
          for q in rows for name in TABLE_FIELDS+('h50_capture_tables_available',)))
    attempts=r['observations']['actual_attempts']
    for role in (OFF,ON):
        a=attempts[role];at=a['attempt_sample_frames'];ac=a['accepted_sample_frames']
        check(role+' attempt ledgers are consistent',a['available'] and a['scope_frames']==229376
              and len(at)==a['attempted'] and len(ac)==a['accepted']
              and at==sorted(set(at)) and ac==sorted(set(ac)) and set(ac)<=set(at)
              and all(0<=f<229376 for f in at)
              and len(set(at)-set(ac))==a['failed']==len(a['failed_rows']))
    check('Actual disabled/enabled attempt and accept frames agree',attempts[OFF]['attempt_sample_frames']==attempts[ON]['attempt_sample_frames']
          and attempts[OFF]['accepted_sample_frames']==attempts[ON]['accepted_sample_frames'])
    check('Original actualattempt seam remains explicitly unavailable',attempts[BASE]['available'] is False)
    captures={role:{} for role in ROLES}
    for q in rows:
        for role,v in q['roles'].items():
            if v['h50_capture_tables_available']==1.:
                check(role+' capture extrema ownership '+str(q['frame']),v['h48_new_valid']==1.
                      and v['h48_new_capture_sample']==q['frame']
                      and all(v[name] is not None and math.isfinite(v[name]) for name in TABLE_FIELDS))
                captures[role][v['h48_new_id']]=dict(frame=q['frame'],id=v['h48_new_id'],N=v['h48_new_N'],
                    source_hz=v['h48_new_source_hz'],period=v['h48_new_period'],
                    target_sample=v['h48_new_target_sample'],tables={name:v[name] for name in TABLE_FIELDS})
    scope_summary={}
    scopes=[('all_selected',0,229320),('forced_selected',11025,220500)]+[(name,edge-4410,edge+4410) for name,edge in EVENTS]
    for name,a,z in scopes:
        subset=[q for q in rows if a<=q['frame']<z]
        per_role={}
        for role in ROLES:
            per_channel={}
            for channel in ('l','r'):
                v=[q['roles'][role] for q in subset]
                gains=[x['model_gain_'+channel] for x in v]
                per_channel[channel]=dict(selected_rows=len(v),gain_zero_rows=sum(g==0 for g in gains),
                    stem_dry_equivalent_rows=sum(x['periodic_'+channel]==0. and x['innovation_'+channel]==x['dry_'+channel]
                        and x['wet_'+channel]==x['dry_'+channel] for x in v),
                    gain_minimum=min(gains),gain_maximum=max(gains))
            per_role[role]=per_channel
        paired={}
        for channel in ('l','r'):
            paired[channel]=dict(new_gain_zero=sum(q['roles'][BASE]['model_gain_'+channel]!=0. and q['roles'][ON]['model_gain_'+channel]==0. for q in subset),
                lost_gain_zero=sum(q['roles'][BASE]['model_gain_'+channel]==0. and q['roles'][ON]['model_gain_'+channel]!=0. for q in subset))
        scope_summary[name]=dict(start_frame=a,stop_frame=z,selection='Retained same-frame rows only; not all frames or duration',roles=per_role,paired=paired)
    event_tables={}
    for name,edge in EVENTS:
        event_tables[name]={}
        for role in ROLES:
            selected=[q for q in rows if edge-4410<=q['frame']<edge+4410 and q['roles'][role]['h50_capture_tables_available']==1.]
            event_tables[name][role]=dict(retained_accepted_capture_rows=len(selected),
                extrema={name:dict(minimum=min(q['roles'][role][name] for q in selected),maximum=max(q['roles'][role][name] for q in selected))
                         for name in TABLE_FIELDS},
                max_abs_new_target_l=max(max(abs(q['roles'][role]['h50_new_target_minimum_l']),abs(q['roles'][role]['h50_new_target_maximum_l'])) for q in selected),
                max_abs_new_source_l=max(max(abs(q['roles'][role]['h50_new_source_minimum_l']),abs(q['roles'][role]['h50_new_source_maximum_l'])) for q in selected))
    peaks=r['observations']['peaks'];peak_frames=sorted(set(q['frame'] for q in peaks));peak_context=[]
    by_frame={q['frame']:q for q in rows}
    for frame in peak_frames:
        q=by_frame[frame];record=dict(frame=frame,roles={})
        for role,v in q['roles'].items():
            table_origin={}
            for generation in ('new','old'):
                source=captures[role].get(v['h48_'+generation+'_id'])
                valid=source is not None and v['h48_'+generation+'_target_sample']==source['target_sample']
                table_origin[generation]=dict(available=valid,
                    reason='Exactgeneration-id/capture-targetSample ownership, not a nearest-time fit' if valid else 'No matching unchanged capture table retained')
                if valid:table_origin[generation]['capture']=source
            record['roles'][role]=dict(state={name:v[name] for name in CONTEXT_FIELDS},owned_capture_tables=table_origin)
        peak_context.append(record)
    event_contrasts=[]
    events=r['observations']['events']
    for name,_ in EVENTS:
        for stem in ('periodic','innovation','wet','output'):
            a=next(q for q in events if q['role']==BASE and q['event']==name and q['stem']==stem)
            b=next(q for q in events if q['role']==ON and q['event']==name and q['stem']==stem)
            event_contrasts.append(dict(event=name,stem=stem,per_channel=[dict(channel=c,
                peak=delta(a['peak_per_channel'][c],b['peak_per_channel'][c]),
                rms=delta(a['rms_per_channel'][c],b['rms_per_channel'][c]),
                raw_baseline_complex=a['components']['channels'][c]['components'],raw_candidate_complex=b['components']['channels'][c]['components'],
                magnitudes=[delta(x,y) for x,y in zip(a['components']['channels'][c]['magnitudes'],b['components']['channels'][c]['magnitudes'])],
                fixed_basis_residual=delta(a['components']['channels'][c]['fixed_basis_residual_rms'],b['components']['channels'][c]['fixed_basis_residual_rms'])) for c in (0,1)]))
    p0=next(x for x in peaks if x['role']==BASE and x['channel']=='l');p1=next(x for x in peaks if x['role']==ON and x['channel']=='l')
    report=dict(schema='voxshift-capture50-retained-stage-audit-v1',status='passed',source=dict(path=str(RESULT),sha256=RESULT_SHA),
        plan=dict(path=str(PLAN),sha256=PLAN_SHA),audit_source_sha256=sha256(__file__),checks=checks,check_count=len(checks),
        authorship='Runner author also authored this separate retained-scalar postprocessor; not an independent-author review',
        whole_prefix_peak=delta(p0['absolute_peak'],p1['absolute_peak']),peaks=peaks,
        actual_attempts={role:{k:v for k,v in values.items() if k not in ('attempt_sample_frames','accepted_sample_frames')} for role,values in attempts.items()},
        same_frame_row_count=len(rows),scope_summaries=scope_summary,capture_table_extrema=event_tables,peak_coincident_context=peak_context,
        fixed_event_contrasts=event_contrasts,recorded_runtime_protected_hashes=r['protected_full_trace_sha256'],
        recorded_full_PCM_hashes={c['id']:c['complete_PCM_sha256'] for c in r['captures']},
        recorded_steady_functional_checks=r['steady_shift_functional_checks'],
        limits=['No full waveform or dense trace remains; complete-scan peak, trace hashes, safety and coverage are checked from runtime receipts.',
            'Table extrema and gain-zero counts are computed only on retained selected capture/event/peak contexts; not whole-frame counts or durations.',
            'Gain-zero plus zero periodic/exactdry innovation/wet is labelled stem-dry-equivalent, not proof of deliberate bypass or audible dropout.',
            'Captured table lookup uses exact generation id and unchanged targetSample; no interpolation, phase/time fitting or nearest-event matching.',
            'Event projections are finite nonstationary observations; 55Hz magnitude is not stationary pitch truth or a carrier-detection verdict.',
            'The source is one controlled sine case with existing DeepHouse controls; no natural-vocal, listening, CPU, latency-budget, MPC or production acceptance.'],
        audio_or_renderer_or_device_access=False,quality_promotion=False)
    OUT.mkdir();write_json(OUT/'result.json',report)
    print(json.dumps(dict(status=report['status'],checks=len(checks),report=str(OUT/'result.json'),sha256=sha256(OUT/'result.json'))))


if __name__=='__main__':run()
