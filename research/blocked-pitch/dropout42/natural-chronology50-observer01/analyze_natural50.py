"""Read retained natural50 scalars only; never render, decode or alter audio."""
from pathlib import Path
from collections import Counter
import json
import statistics

from dsp_lab.provenance import sha256, toolchain, write_json

REPO = Path(__file__).resolve().parents[4]
SOURCE = REPO/'evidence/blocked-pitch/dropout42/natural50-run01/result.json'
SOURCE_SHA = '612bfcf024896880f3c4d0c96fd135c457ff925cd8509479cae4345c8dfe7596'
OUT = REPO/'evidence/blocked-pitch/dropout42/natural50-analysis01'
RATE = 44100
SNAP = (
    'render_eligible','render_confirmed','model_valid','render_active',
    'h48_effective_ready','h48_effective_voiced','h48_natural_confirmed','h48_natural_provisional',
    'full_range_hz','full_range_confidence','full_range_voiced','full_range_estimate_sample',
    'selection_hz','selection_confidence','selection_voiced','stable_yin_estimates',
    'selected_available','selected_hz','source_hz','render_evidence_hz',
    'voiced_weight','model_gain_l','model_gain_r','h48_correlation_l','h48_correlation_r',
    'h48_reference_l','h48_reference_r','h48_read_in_model_l','h48_read_in_model_r',
    'h48_read_out_model_l','h48_read_out_model_r','n50_output_gain',
    'dry_l','dry_r','periodic_l','periodic_r','innovation_l','innovation_r','wet_l','wet_r','output_l','output_r',
    'h48_new_id','h48_old_id','h48_new_N','h48_old_N','h48_new_period','h48_old_period',
    'h48_new_capture_sample','h48_old_capture_sample',
)


def distribution(values):
    return dict(count=len(values),minimum=min(values) if values else None,
                median=statistics.median(values) if values else None,
                maximum=max(values) if values else None)


def snapshot(values):
    return {name:values[name] for name in SNAP}


def analyze(case):
    q=case['chronology'];body=q['original_body_frames']
    rows={row['frame']:row['values'] for row in q['sparse_rows']}
    events=[event for event in q['events'] if event['frame']<body]
    entries=[event for event in events if 'model_entry' in event['kinds']]
    gate_frames={e['frame'] for e in events if 'gate_open' in e['kinds']}
    first=entries[0];n=first['frame']
    timing={}
    for ch in ('l','r'):
        dry=q['body_first_nonzero']['dry_'+ch]
        periodic=q['body_first_nonzero']['periodic_'+ch]
        active=q['existing_source_active_context'][ch]['first_support']
        timing[ch]=dict(first_nonzero_dry_frame=dry,first_model_entry_frame=n,
            first_nonzero_periodic_frame=periodic,first_source_active_support=active,
            technical_dry_to_periodic_frames=periodic-dry,
            technical_dry_to_periodic_ms=1000*(periodic-dry)/RATE,
            active_support_boundary_to_periodic_ms=[1000*(periodic-active[1])/RATE,1000*(periodic-active[0])/RATE],
            model_entry_to_first_periodic_ms=1000*(periodic-n)/RATE)
    admissions=Counter();ages=[];below=[]
    for entry in entries:
        f=entry['frame'];v=rows[f-1]
        if v['render_confirmed']==1 and v['render_evidence_hz']<110:
            reason='confirmed_below110'
        elif v['h48_natural_provisional']==1:
            reason='provisional_not_admitted'
        elif v['selection_voiced']==1 and v['selection_confidence']>=.9 and v['stable_yin_estimates']<2:
            reason='voiced_curve_stability_below2_no_admitted_selection'
        elif v['full_range_ready']!=1:
            reason='raw_analysis_not_ready'
        elif v['selection_voiced']!=1 or v['selection_confidence']<.9:
            reason='curve_unvoiced_or_below_.9'
        else:
            reason='other'
        admissions[reason]+=1
        if v['selection_voiced']==1 and v['selection_confidence']>=.9 and v['stable_yin_estimates']<2:
            ages.append(f-v['full_range_estimate_sample'])
        state=entry['preceding_state_exposures']['confirmed_below110']
        if state['frames']:
            below.append(dict(model_entry_frame=f,**state,
                last_below_gate_to_entry_frames=f-state['last_frame']))
    gains=[v['n50_output_gain'] for f,v in rows.items() if f<body]
    strict={};strict_examples={}
    for ch in ('l','r'):
        for label in ('gain_zero_to_positive','gain_clip4_entry','reference_update_reentry'):
            kind=label+'_'+ch
            chosen=[e for e in events if kind in e['kinds'] and e['frame']>0 and
                all(rows[e['frame']][z]==rows[e['frame']-1][z]==1. for z in ('render_eligible','model_valid','render_active'))]
            strict[kind]=len(chosen)
            if chosen:
                peak=max(e['channels'][ch]['final_postentry_peak'] for e in chosen)
                event=next(e for e in chosen if e['channels'][ch]['final_postentry_peak']==peak)
                f=event['frame'];p=event['channels'][ch]['final_postentry_peak_frame']
                strict_examples[kind]=dict(event_frame=f,selected_for='first maximum recorded post-event peak within this strict-active event class',
                    previous=snapshot(rows[f-1]),at_event=snapshot(rows[f]),at_peak=snapshot(rows[p]),
                    peak_frame=p,channels=event['channels'])
    selected={}
    for family in ('first_model_entry_after_source_active_l','largest_technical_event_gain_rise_l','largest_technical_event_post_peak_l'):
        which=q['deeper_selected_contexts'][family]
        f=which['frame'] if isinstance(which,dict) else which
        event=next(e for e in events if e['frame']==f)
        p=event['channels']['l']['final_postentry_peak_frame']
        selected[family]=dict(event_frame=f,event_seconds=f/RATE,kinds=event['kinds'],
            context=event['context'],channels=event['channels'],peak_frame=p,
            samples=[dict(frame=at,values=snapshot(rows[at]))
                for at in sorted({f-1,f,f+1,f+16,f+32,f+64,f+128,p-1,p,p+1}) if at in rows])
    return dict(id=case['id'],body_frames=body,body_event_kind_counts=dict(Counter(k for e in events for k in e['kinds'])),
        body_model_entries=len(entries),every_model_entry_coincident_with_gate_open=all(e['frame'] in gate_frames for e in entries),
        initial_timing=timing,immediate_preentry_admission_states=dict(admissions),
        preentry_stable1_last_publication_age_frames=distribution(ages),
        recorded_exposure_masks=q['exposure_masks'],below_gate_in_preceding_model_closed_runs=below,
        retained_sparse_output_gain=distribution(gains),strict_active_event_counts=strict,
        strict_active_selected_examples=strict_examples,selected_entry_examples=selected,
        first_entry_preceding_state_exposures=first['preceding_state_exposures'])


if __name__=='__main__':
    if sha256(SOURCE)!=SOURCE_SHA:
        raise ValueError('Exact completed natural50 scalar result required')
    source=json.loads(SOURCE.read_text())
    if source['status']!='both_full_clips_exact_and_entry_chronology_complete' or not source['owned_workspace_removed']:
        raise ValueError('Completed exact guarded result and cleanup required')
    if OUT.exists():raise FileExistsError(OUT)
    OUT.mkdir()
    result=dict(schema='voxshift-natural50-retained-analysis-v1',source=dict(path=str(SOURCE),sha256=SOURCE_SHA),
        analysis_recipe=dict(path=str(Path(__file__)),sha256=sha256(__file__)),tools=toolchain(),
        cases=[analyze(c) for c in source['cases']],
        audio_or_trace_reconstructed=False,reference_or_private_audio_decoded=False,renderer_run=False,
        new_threshold_or_acceptance=False,device_action=False,
        interpretation='Body technical-stage association only. Effective-unvoiced includes non-admitted raw voiced candidates. Sparse peak samples and 75ms contexts are not auditory proof, source F0 ground truth, first-correct-pitch delay, global extrema or independent trials.')
    write_json(OUT/'analysis.json',result)
    print(json.dumps(dict(status='retained_scalar_analysis_complete',output=str(OUT/'analysis.json'),sha256=sha256(OUT/'analysis.json'))))
