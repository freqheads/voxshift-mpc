"""Local policy adapter: frozen58 objectives plus explicit power40 telemetry.

No additional acceptance threshold, fitting or normalization is introduced.
Absolute energy values are observations from this new capture, never inferred
from the historical alpha-only witness. Capped power remains unqualified for
the exact source-power claim even when its scaled target-table check passes.
"""
import numpy as np

FIELDS=['frame','slot','generation','table_size','capture_sample','target_sample',
    'observer_API','selector','source_supported_ac','target_supported_ac','source_full_ac',
    'source_removed_ac','requested_scale','applied_scale','reason','measured','qualified',
    'source_c1_L_real','source_c1_L_imag','source_c1_L_peak','source_c1_R_real','source_c1_R_imag','source_c1_R_peak',
    'target_c1_L_real','target_c1_L_imag','target_c1_L_peak','target_c1_R_real','target_c1_R_imag','target_c1_R_peak',
    *['reason_count_'+str(i) for i in range(11)]]

def observe(raw,selector):
    if raw.size%40:raise ValueError('Complete version1 power40 rows required')
    rows=raw.reshape(-1,40)
    if not len(rows) or not np.isfinite(rows).all():raise ValueError('Nonempty finite commit telemetry required')
    if not np.all(rows[:,6]==1.) or not np.all(rows[:,7]==selector):raise ValueError('Actual observer/selector mismatch')
    frames=rows[:,0]
    if not np.all(frames==frames.astype(np.int64)) or np.any(np.diff(frames)<0):raise ValueError('Ordered integer commit frames required')
    if np.any(rows[:,29:]<0.) or not np.all(rows[:,29:]==rows[:,29:].astype(np.int64)):raise ValueError('Nonnegative integer cumulative counters required')
    if not np.all(rows[:,14]==rows[:,14].astype(np.int64)) or np.any(rows[:,14]<0) or np.any(rows[:,14]>=11):raise ValueError('Known reason ledger required')
    previous=np.zeros(11);counter_mismatches=[]
    frame_values,starts,counts=np.unique(frames,return_index=True,return_counts=True)
    for frame,start,count in zip(frame_values,starts,counts):
        group=rows[start:start+count];current=group[-1,-11:]
        expected=np.bincount(group[:,14].astype(np.int64),minlength=11) if selector else np.zeros(11)
        if not np.all(group[:,-11:]==current) or not np.array_equal(current-previous,expected):counter_mismatches.append(int(frame))
        previous=current
    events=[]
    for row in rows:
        r={k:float(v) for k,v in zip(FIELDS,row)}
        r['requested_minus_applied']=float(row[12]-row[13])
        r['requested_power_minus_applied_power']=float(row[8]-row[9]*row[13]**2)
        r['exact_power_claim']=bool(row[16] and row[14]==3)
        r['cap_limited_exact_power_unqualified']=bool(row[14]==10 and not row[16])
        events.append(r)
    alpha=rows[:,13];reason=rows[:,14].astype(int);cap=reason==10
    return dict(schema='voxshift-stress59-power40-v1',version=1,columns=40,reasons=11,selector=selector,
        commit_count=len(rows),events=events,reason_counts={str(i):int(np.count_nonzero(reason==i)) for i in range(11)},
        minimum_applied_scale=float(alpha.min()),maximum_applied_scale=float(alpha.max()),
        maximum_consecutive_applied_jump=float(np.abs(np.diff(alpha)).max()) if len(alpha)>1 else 0.,
        capped_count=int(cap.sum()),all_caps_exact2_and_unqualified=bool(np.all(alpha[cap]==2.) and np.all(rows[cap,16]==0.)),
        complete_commit_counter_ledger=not counter_mismatches,counter_mismatch_frames=counter_mismatches,
        frame_groups=len(frame_values),final_cumulative_counters=previous.astype(int).tolist(),
        historical_absolute_energies_reconstructed=False,exact_power_claim_excludes_capped=True,
        audible_continuity_acceptance=None)

def capped_table_checks(births,trace):
    """Check applied target scaling; this is not an Es equality claim."""
    rows=births[births[:,4]==10]
    errors=[]
    for b in rows:
        actual=b[8];unscaled_target_ac=trace[int(b[0]),37]
        expected=unscaled_target_ac*b[3]**2/2048.**2
        errors.append(abs(actual-expected)/max(expected,1.e-30))
    tolerance=32.*np.finfo(np.float32).eps
    return dict(checks=len(rows),relative_tolerance=float(tolerance),
        maximum_relative_error=max(errors) if errors else None,
        passed=all(x<=tolerance for x in errors),
        claim='Independently measured capped table AC equals Et*appliedScale^2/2048^2; does not claim equality to Es')
