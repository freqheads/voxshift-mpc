"""Fixed closed-form CMNDF illustrations; no audio, tracker or native execution.

For orthogonal harmonics averaged over source phase, the squared difference
is proportional to sum_k A_k^2*(1-cos(2*pi*k*f0*lag/fs)). Common amplitude and
comparison length cancel in CMNDF. This is a stationary/period-average model,
not a measured production finite-window curve or a reproduction of study096.
"""
from pathlib import Path
import json
import math


CASES=(
    ('full220-equal20',44100.,220.,[1.]*20),
    ('analysis800-equal5',22050.,800.,[1.]*5),
    ('analysis800-equal8-gate-limit',22050.,800.,[1.]*8),
    ('weak200-fundamental',48000.,200.,[.02**2,1.]),
    ('pure220-null',44100.,220.,[1.]),
)


def illustration(name,rate,f0,powers):
    first,last=math.floor(rate/1000.),math.floor(rate/65.)
    q=[1.];cumulative=0.
    for lag in range(1,last+2):
        difference=math.fsum(power*(1.-math.cos(2.*math.pi*k*f0*lag/rate))
                             for k,power in enumerate(powers,1))
        cumulative+=difference
        q.append(lag*difference/cumulative if cumulative>0. else 1.)
    minimum=min(q[first:last+1]);troughs=[]
    for lag in range(first,last+1):
        a,b,c=q[lag-1:lag+2]
        if not ((lag==first or b<=a) and (lag==last or b<c)):
            continue
        curvature=a-2.*b+c
        free=.5*(a-c)/curvature if curvature>0. else 0.
        delta=max(-.5,min(.5,free))
        shortcut=b-.25*(a-c)*delta
        quadratic=b+.5*(c-a)*delta+.5*curvature*delta*delta
        period=max(rate/1000.,min(rate/65.,lag+delta))
        troughs.append(dict(lag=lag,a=a,b=b,c=c,curvature=curvature,free_displacement=free,
            bounded_displacement=delta,integer_confidence=1.-b,confidence90_pass=1.-b>=.90,
            shortcut_vertex=shortcut,bounded_polynomial_value=quadratic,period=period,frequency_hz=rate/period))
    raw=[t for t in troughs if t['b']<=minimum+.01 and t['confidence90_pass']]
    all_refined=min(t['shortcut_vertex'] for t in troughs)
    strong=[t for t in troughs if t['confidence90_pass']]
    strong_refined=min(t['shortcut_vertex'] for t in strong) if strong else None
    refined=[t for t in strong if t['shortcut_vertex']<=all_refined+.01]
    selected=raw[0] if raw and 1.-minimum>=.90 else None
    selected_refined=refined[0] if refined and 1.-minimum>=.90 else None
    return dict(id=name,analysis_rate_hz=rate,source_f0_hz=f0,harmonic_power_weights=powers,
        true_period=rate/f0,search_lag_bounds=[first,last],integer_global_minimum=minimum,
        refined_global_minimum_all_troughs=all_refined,refined_global_minimum_confidence_pass_troughs=strong_refined,
        integer_selection=selected,refined_ranking_selection=selected_refined,
        nearest_true_period_trough=min(troughs,key=lambda t:abs(t['lag']-rate/f0)),
        confidence_pass_troughs=strong,
        statement='Independent stationary-mean math; raw confidence subtraction,90% gate and.01 gap unchanged. Refined-global trough reference is a declared prospective policy axis.')


def main():
    a,b,c=1.,.01,.02
    curvature=a-2.*b+c;delta=.5*(a-c)/curvature
    report=dict(schema='voxshift-parabolic-ranking47-analytic-illustrations-v1',
        scope='Math only; no generated audio arrays/files, plugin/tracker execution, native compile, CPU timing or device action.',
        formula='D(lag)=sum_k(power_k*(1-cos(2*pi*k*f0*lag/fs))); q(lag)=lag*D(lag)/sum_j<=lag(D(j))',
        cases=[illustration(*case) for case in CASES],
        negative_overshoot_triplet=dict(a=a,b=b,c=c,curvature=curvature,displacement=delta,
            score=b-.25*(a-c)*delta,all_observed_values_nonnegative=True,integer_confidence=1.-b),
        limits=['Stationary phase-average is not current W704/finite-window/post-filter evidence.',
            'No curve from096 was inspected; no cause of its octave failure is established.',
            'Offset clipping alone does not bound an interpolated value to nonnegative.',
            'Shortcut vertex formula is only valid at the unconstrained stationary point; bounded endpoints need full polynomial evaluation or a separately declared fallback.',
            'Integer confidence must remain1-b; a refined value cannot rescue integer confidence below.90.',
            'Weak/missing fundamentals and noise can produce competing hypotheses that interpolation cannot resolve.'])
    path=Path(__file__).with_name('analytic-result.json')
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps([dict(id=c['id'],integer_hz=c['integer_selection']['frequency_hz'] if c['integer_selection'] else None,
        refined_hz=c['refined_ranking_selection']['frequency_hz'] if c['refined_ranking_selection'] else None,
        true_integer_confidence=c['nearest_true_period_trough']['integer_confidence']) for c in report['cases']]))


if __name__=='__main__':main()
