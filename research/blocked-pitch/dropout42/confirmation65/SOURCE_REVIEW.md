# Confirmation withdrawal: source-law review

Source only. No tracker, threshold, rendering policy, defaults or installed
plugin changed. The full-output64 audition is pending; no key was opened and
no new render or prototype plan is introduced here. The scalar-gap audit is
owned separately by `phase-source64-gate-window-audit01/review.json`.

## Raw voiced and confirmed are different predicates

The actual full32/backend6 path uses DSP Lab's `BlockedRollingYin8`. Its raw
first-trough decision requires CMNDF below0.15, valid complete history and
non-silent energy. Numerical rejection clears the entire normalized curve and
returns raw voiced=false.

VoxShift then copies that result into `fullRangeSelection`, clears its voiced
flag and applies the maintained `earliestNearGlobalMinimum` policy: choose an
integer trough within0.01 of the complete-curve global minimum and with
`1-b >= .90`. Parabolic interpolation refines the selected period but does not
replace that integer confidence or global ranking. Therefore raw voiced=true
does not promise that the stricter selected result is voiced.

At each new selected publication, a voiced result meeting.90 updates the
neighbor-stability counter. It reaches2 only after neighboring selected
frequencies are within35 cents. A different neighbor starts at1; missing or
below-entry selection resets the counter and previous frequency to0. Confirmed
evidence is reconstructed from that selected result and stable count every
tick. It is not withdrawn by an independent age timeout.

The actual factory sets `preferStableYinOnCrossingConflict=true`; crossing
disagreement is reported but cannot veto an otherwise confirmed result here.
Multiple-trough/integer-multiple ambiguity and `lowerFundamentalUnexcluded`
are diagnostic flags, not additional direct confirmation vetoes. Provisional
crossing evidence can supply analysis selection, but the renderer still requires
confirmed, nonprovisional evidence in110–1000 Hz. No earlier admission is
justified by this review.

## Match to the retained04 gap

The exact scalar audit records[230018,230888) as870 unconfirmed frames, not a
below-floor or nonfinite-evidence interval:

| Frame | Raw full-range | Selected curve | Stability | Confirmation |
| --- | --- | --- | ---: | --- |
| 230018 | ready/voiced/new publication | unvoiced,0 Hz | 0 | unavailable |
| 230887 | ready/voiced; last publication230860 | voiced,448.9716 Hz | 1 | unavailable |
| 230888 | new publication | voiced,448.4003 Hz | 2 | available |

For the fresh230018 record, backend raw voiced=true proves its normalized
curve finite and RMS above silence. Under the frozen default selector, a
finite global minimum meeting.90 would necessarily supply a qualifying trough
(including its supported endpoints). Thus selected=false localizes this
first withdrawal to the stricter consumer curve-confidence rejection. This is
a source implication, not a recovered numerical confidence value. The exact
raw/selected confidence values were not retained in gate boundary snapshots.

At the last record, selection has recovered but the deliberate second stable
publication has not yet arrived. The next publication confirms a nearby value.
Interior states across the870-frame run are not retained; do not label the
entire interval confidence-only, assume continuous low confidence, or invent
an interior pitch sequence.

The eight separately audited29-sample unconfirmed spans retain selected
voiced=true and stable1 at both bookends. They are consistent with the explicit
neighbor-stability guard, rather than loss of raw detector readiness. A
transition from actual prior confirmation to selected-voiced/stable1 must
follow the source's reset-to-one branch for a changed neighboring period.
Exact previous/new frequencies should be read from retained boundary rows
where available; do not assume every such movement is an octave mistake.

At44.1 kHz the publication cadence is29 samples, about0.658 ms. The unchanged
1 ms W release can lose about48% of its previous correction weight during one
such interval. The870-frame gap lasts19.73 ms; its observed W falls from
0.9775794 to about2.706e-9. Full-band innovation remains active, so this can
change transformed content toward dry audio without a silent output gap.
This is distinct from cold tracker warmup and is not a callback timing result.

## Conditional next mechanism, not an implementation

If listening64 still identifies the same chopping, an independent diagnostic
could preserve only an **already confirmed audible model** across at most one
missing-confirmation publication interval. Raw tracker selection, confirmed
flags,35-cent/two-publication guards, render-floor decisions and evidence
timestamps must remain truthful and unchanged. Such a hold must not admit a
new estimate, capture/retune from provisional evidence, renew itself on further
uncertainty, reacquire after expiry, survive reset/failure/staleness, or bridge
a confirmed below110/above1000 decision. Its deadline and audibility state
must be separate from actual confirmation and source evidence.

The renderer currently clears `cycleValid_`, `pitchInitialized_` and canonical
eligibility on withdrawal. Holding W alone without explicitly addressing this
retained-model lifecycle would be incomplete. Conversely, marking the model
confirmed or allowing capture merely to keep W high would weaken the existing
guards. A future intervention needs a narrowly declared audible-continuation
state, with the normal capture/retune permission still gated by actual evidence.

This can address one-publication transitions; it cannot repair a19.73 ms
uncertainty run with a0.658 ms allowance. Genuine note changes, silence/noise,
weak fundamentals, ambiguity, attacks, quiet tails, reset/expiry and current
energy need explicit tests before any claim. Any retained old pitch is a
bounded response tradeoff even though it adds no audio output queue.

The earlier early-admission54/55 routes failed their negative gates and remain
rejected. Refined-ranking changes and first-threshold substitution are not
revived. Existing uncompiled confidence-continuation proposals are a separate
axis; this review does not authorize a lower confidence cutoff or another
time-constant sweep. Hold all implementation until the current audition result
and a separate root instruction.
