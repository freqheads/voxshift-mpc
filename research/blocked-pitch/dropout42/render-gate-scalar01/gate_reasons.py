"""Read-only VoxShift169 eligibility predicates and source-energy accounting.

The caller owns trace storage/provenance/cleanup through DSP Lab. This module
adds only the current plugin gate semantics; it opens no file or media source,
changes no array, and supplies no speech/F0 truth or source-activity threshold.
"""
import math
import numpy as np

SCHEMA='voxshift-render-gate-reasons-v1'
REASONS=('eligible','confirmed_below_floor','confirmed_above_1000','confirmed_nonfinite','unconfirmed')
REQUIRED=('frame','render_minimum_hz','render_evidence_hz','render_confirmed','render_eligible','dry_l','dry_r')
CLOCKS=('pitch_ready','pitch_voiced','pitch_source','pitch_provisional','pitch_evidence_age_samples',
    'pitch_updates','local_updated','full_range_ready','full_range_voiced','full_range_updated',
    'full_range_estimate_sample','selection_hz','selection_voiced','selection_updated','stable_yin_estimates',
    'confirmed_available','confirmed_hz','provisional_available','provisional_hz','selected_available','selected_hz',
    'render_minimum_hz','render_evidence_hz','render_confirmed','render_eligible','render_active','voiced_weight',
    'model_valid','h56_reset_epoch','h56_last_adaptive_update','h56_last_capture','h56_last_retune',
    'model_failures','filter_failures')

class GatePredicateMismatch(ValueError):
    """Fatal interpretation disagreement; preserve .details in caller receipt."""
    def __init__(self,details):
        self.details=details
        super().__init__('Actual render_eligible differs from the exact current gate predicate')

def summarize(trace,index,body_frames,clip_id,rate=44100):
    """Return detached scalar dict; mismatch raises before cause interpretation.

    index is the exact original169 name->column map; body_frames excludes the
    existing padded suffix and starts at original frame0. No source is reopened.
    dry_l/r are the engine-observed finite/clamped full-band current input.
    """
    a=np.asarray(trace);n=len(a)
    if a.ndim!=2 or a.shape[1]!=169 or len(index)!=169 or set(index.values())!=set(range(169)):
        raise ValueError('Complete original169 trace/index required')
    if not all(k in index for k in REQUIRED+CLOCKS) or isinstance(body_frames,bool) or not isinstance(body_frames,(int,np.integer)) or not 0<int(body_frames)<=n or not math.isfinite(rate) or rate<=0:
        raise ValueError('Exact gate columns, positive original body support and sample rate required')
    body_frames=int(body_frames);rate=float(rate)
    col=lambda name:a[:,index[name]]
    if not np.array_equal(col('frame'),np.arange(n,dtype=np.float64)):raise ValueError('Exact zero-based source-frame clock required')
    for name in ('render_confirmed','render_eligible'):
        if not np.isin(col(name),(0.,1.)).all():raise ValueError('Boolean direct gate field required: '+name)
    floor=col('render_minimum_hz');evidence=col('render_evidence_hz');confirmed=col('render_confirmed')==1.;actual=col('render_eligible')==1.
    if not np.all(np.isfinite(floor)&(floor>=0.)&(floor<=1000.)):raise ValueError('Valid current render minimum required')
    finite=np.isfinite(evidence);gated=floor>0.
    expected=(~gated)|(confirmed&finite&(evidence>=floor)&(evidence<=1000.))
    def snapshot(frame):
        return dict(frame=int(frame),**{name:float(a[frame,index[name]]) if np.isfinite(a[frame,index[name]]) else None for name in CLOCKS})
    mismatch=np.flatnonzero(expected!=actual)
    if len(mismatch):raise GatePredicateMismatch(dict(schema=SCHEMA,interpretation_blocked=True,mismatch_count=len(mismatch),
        first_mismatches=[dict(actual=bool(actual[i]),expected=bool(expected[i]),clock=snapshot(int(i))) for i in mismatch[:16]]))
    reason=np.zeros(n,np.int8)
    reason[gated&~confirmed]=4
    reason[gated&confirmed&~finite]=3
    reason[gated&confirmed&finite&(evidence<floor)]=1
    reason[gated&confirmed&finite&(evidence>1000.)]=2
    dry=a[:,[index['dry_l'],index['dry_r']]]
    if not np.isfinite(dry).all():raise ValueError('Finite observed full-band source required')
    energy=dry.astype(np.float64,copy=False)**2;den=np.sum(energy[:body_frames],axis=0,dtype=np.float64)
    def shares(values):
        return [float(values[c]/den[c]) if den[c]>0. else None for c in (0,1)]
    def energy_row(start,stop):
        lo=max(0,start);hi=min(body_frames,stop)
        values=np.sum(energy[lo:hi],axis=0,dtype=np.float64) if hi>lo else np.zeros(2)
        total=float(np.sum(den));pooled=float(np.sum(values))
        return dict(body_overlap_frames=max(0,hi-lo),source_energy_lr=values.astype(float).tolist(),
            source_energy_share_of_body_lr=shares(values),source_energy_pooled=pooled,
            source_energy_share_of_body_pooled=pooled/total if total>0. else None)
    edges=np.r_[0,np.flatnonzero(reason[1:]!=reason[:-1])+1,n]
    timeline=[dict(start=int(lo),stop=int(hi),frames=int(hi-lo),reason=REASONS[int(reason[lo])],
        start_clock=snapshot(int(lo)),last_clock=snapshot(int(hi-1))) for lo,hi in zip(edges[:-1],edges[1:])]
    per_reason={}
    for code,name in enumerate(REASONS):
        selected=reason==code;body=selected[:body_frames];values=np.sum(energy[:body_frames][body],axis=0,dtype=np.float64);total=float(np.sum(den))
        per_reason[name]=dict(transport_frames=int(selected.sum()),transport_seconds=float(selected.sum()/rate),body_frames=int(body.sum()),body_seconds=float(body.sum()/rate),
            reason_runs=sum(row['reason']==name for row in timeline),source_energy_lr=values.astype(float).tolist(),source_energy_share_of_body_lr=shares(values),
            source_energy_share_of_body_pooled=float(np.sum(values))/total if total>0. else None)
    missing=~actual;changes=np.r_[0,np.flatnonzero(missing[1:]!=missing[:-1])+1,n];intervals=[]
    for lo,hi in zip(changes[:-1],changes[1:]):
        if not missing[lo]:continue
        lo=int(lo);hi=int(hi)
        intervals.append(dict(start=lo,stop=hi,frames=hi-lo,seconds=(hi-lo)/rate,
            lost_from_eligible=lo>0 and bool(actual[lo-1]),recovers_to_eligible=hi<n and bool(actual[hi]),
            clip_edge_censored=lo==0 or hi==n,reasons=[dict(start=max(lo,x['start']),stop=min(hi,x['stop']),reason=x['reason']) for x in timeline if x['start']<hi and x['stop']>lo],
            start_clock=snapshot(lo),last_clock=snapshot(hi-1),**energy_row(lo,hi)))
    windows=[]
    if clip_id=='splice-04' and rate==44100.:
        for label,lo,hi in (('retained_gap230018_230888',230018,230888),('fixed5.13_to5.25_seconds',226233,231525)):
            if hi>n:windows.append(dict(id=label,start=lo,stop=hi,available=False,reason='outside complete supplied trace'));continue
            windows.append(dict(id=label,start=lo,stop=hi,available=True,frames=hi-lo,eligible_frames=int(actual[lo:hi].sum()),
                reason_frames={name:int(np.count_nonzero(reason[lo:hi]==code)) for code,name in enumerate(REASONS)},
                reason_clocks=[dict(start=max(lo,x['start']),stop=min(hi,x['stop']),reason=x['reason'],
                    start_clock=snapshot(max(lo,x['start'])),last_clock=snapshot(min(hi,x['stop'])-1)) for x in timeline if x['start']<hi and x['stop']>lo],**energy_row(lo,hi)))
    return dict(schema=SCHEMA,clip_id=clip_id,rate=rate,transport_frames=n,body_frames=body_frames,
        eligibility_reconstruction_exact=True,mismatch_count=0,per_reason=per_reason,reason_clock_timeline=timeline,ineligible_intervals=intervals,
        withdrawal_count_transport=sum(row['lost_from_eligible'] for row in intervals),
        withdrawal_count_body=sum(row['lost_from_eligible'] and row['start']<body_frames for row in intervals),fixed_windows=windows,
        original_body_source_energy_lr=den.astype(float).tolist(),source_energy_definition='sum of squared observed raw finite/clamped dry_l/r; all original body frames; no activity cutoff',
        quiet_zero_denominators_unavailable=True,unconfirmed_subreason_invented=False,
        interpretation='Policy-state accounting only; not ground-truth voicing/F0, tracking error, dropout or artifact scoring.65..render-floor confirmed evidence is a rendering-contract fallback; downstream output processing remains active.')
