# Integer-lag ranking hypothesis

This is an independent mathematical hypothesis, not a diagnosis of an observed
vocal, a production rolling-tracker curve, or the rejected study096.

The installed `AdaptiveVoiceTracker::selectFullCurve()` first finds the minimum
integer CMNDF, then selects the earliest trough with `b <= minimum + .01` and
literal `1-b >= .90`. Only after choosing that trough does it refine the period.
For a true period between integers, an integer sample near a later multiple can
have a lower score than the integer nearest the first period. Rich upper
harmonics increase the trough curvature and can make this difference exceed
the fixed `.01` gap.

For a quadratic through `a,b,c` at `-1,0,+1`, let `d=a-2*b+c`. When `d>0`, its
unconstrained vertex is `delta=.5*(a-c)/d`. The value is
`b+.5*(c-a)*delta+.5*d*delta*delta`, reducing to `b-.25*(a-c)*delta` only at that
unconstrained vertex. Offset clipping requires the full polynomial.

The retained script evaluates the stationary phase/period-average model

```text
D(lag) = sum_k A[k]^2 * (1-cos(2*pi*k*f0*lag/fs))
CMNDF(lag) = lag*D(lag) / sum_{j=1..lag} D(j).
```

It includes the complete cumulative prefix below the pitch search interval.
No audio samples, tracker, native DSP, plugin or filter are executed. Equal
harmonic amplitudes can be scaled arbitrarily without changing these scores;
they are not a claim about a typical post-filter voice or the current W704
finite comparison window. The exact retained source and scalar output are
`analytic_cmndf47.py` and `analytic-result.json` beside this note.

| Stationary model | First-period integer trough | Later qualifying trough | Integer ranking | Refined-value ranking |
| --- | --- | --- | --- | --- |
| 44,100 Hz, F0 220 Hz, equal harmonics 1–20 | lag200: `b=.01447001786`, confidence `.9855299821`, refined value `.0008170068` | lag401: `b=.00058262274`, refined value `.00002029922` | about110 Hz | about220.0029 Hz |
| 22,050 Hz, F0 800 Hz, equal harmonics 1–5 | lag28: `b=.05465099859`, confidence `.9453490014`, refined value `.0075094691` | lag55: `b=.00445069327`, refined value `.0014099890` | about400.1233 Hz | about799.9540 Hz |

In the second model the refined global minimum is at another multiple,
`.0001683431`, so the first-period refined value still lies within `.01`.
Both examples retain the original integer-confidence gate. Their fitted
vertices are interior and nonnegative, so the shortcut and full polynomial
have the same mathematical value; their last floating-point bits need not
match. These are prospective counterexamples to integer-only ranking, not
measured improvements to an existing plugin.

The retained eight-harmonic 800 Hz model also shows a limit: the true-period
integer confidence is only `.8762475306`, so refined ranking correctly cannot
rescue it while `.90` stays unchanged. The weak-fundamental 200 Hz model with
amplitudes `.02` and `1` on harmonics1/2 still selects about400 Hz under both
rankings. A pure220 Hz null already selects the first period under both.

Bounds do not ensure a valid score. The nonnegative triplet `(1,.01,.02)` has
vertex offset `.49` and fitted value `-.11005`. The shared API prototype uses
the original center on negative/nonfinite fits or unsupported curvature; it
never clamps a failed fit to an optimistic zero. Noise and finite-window
asymmetry can produce valid but misleading fits even after those safeguards.

Any future consumer axis must retain original raw minimum diagnostics and
integer-confidence/period arithmetic, with separate refined-ranking
diagnostics. Its refined global-reference domain and raw fallback must be
declared consistently. A fitted score over the half-sample interval does not
necessarily score the final period after independent65–1000 Hz clamping;
endpoint fallback must be explicit. This note does not select new thresholds,
introduce hysteresis, shorten history or establish a CPU benefit.

The inspected shared58/a788 `runtime_yin_curve_resolver.hpp`, rolling trackers
and Python `pitch.py` expose refined period but retain integer `1-b` confidence;
no public generic refined-value helper was found. A generic primitive belongs
in DSP Lab. VoxShift retains the selection/gap/endpoint policy. The prototype
is an additive explicit include in an isolated DSP Lab branch; no installed
pin or plugin default changes here.

The [study096 record](../../../../docs/ROLLING100_ANALYSIS_DECIMATION096.md)
retains its failed anti-alias response and 800→400 internal octave error. No
curve from that run was inspected here; similarity to a model result does not
establish its cause or rehabilitate its filter. A future decimator would need
qualified filtering, complete source-clock/support semantics and separate
full-consumer sound and callback evidence.

Background: de Cheveigné and Kawahara, “YIN, a fundamental frequency estimator
for speech and music,” *JASA*111(4),1917–1930(2002),
[doi:10.1121/1.1458024](https://doi.org/10.1121/1.1458024), already cited in the
repository. The derivation above is independent; the original paper was not
consulted to attribute this specific ranking modification to its authors.
