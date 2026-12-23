# Cycle-boundary and gain-transition diagnosis

This is a synthetic development study, not production qualification. Studio
remains the default. The renderer has zero added fixed audio buffering, but
these results do not establish instantaneous pitch acquisition or transformed
feature response.

The independent phase review identified two different output-step failures in
the frozen `2572b014…` engine. A detached test accessor reproduced every original
output, stem and observation byte exactly, then recorded the table coordinates:

- The tracker-excursion jump at frame 8825 occurs inside the target table. Its
  large gain-product term is consistent with the earlier decomposition.
- The true-excursion jump at frame 9064 crosses the periodic target boundary:
  coordinate 0.9995768 becomes 0.0016601. The captured source has unequal
  endpoints, and the transformed table has its largest cyclic slope there.
  The output step is −0.0687247. This is a concrete waveform-boundary witness;
  it does not attribute every output jump to that mechanism.

A separate prospective 2×2 study examined two changes independently and
together. The source-cycle candidate combines two consecutive past cycles with
`w(q) = (1 + cos(πq))/2`: `recent(q)*w(q) + older(q)*(1-w(q))`. Both endpoints
approach the same source boundary with matching first derivative. The other
factor changes the explicit model-gain smoothing time from 150 to 350 µs.
These are prototype copies of the frozen engine, not active plugin changes.
No gain, delay, phase or polarity was fitted and no output limiter was added.

| Profile | Tracker-excursion max step | True-excursion max step | Vibrato sub-octave max step |
| --- | ---: | ---: | ---: |
| Original | 0.080534 | 0.068725 | 0.064095 |
| Two-cycle overlap | 0.126709 | 0.045018 | 0.049327 |
| 350 µs gain only | 0.100439 | 0.068723 | 0.029714 |
| Overlap and 350 µs gain | 0.052477 | 0.012833 | 0.010855 |

The combined candidate passes the original 0.06 absolute-step gate in all eight
retained fixtures. Neither factor alone fixes all three failures. This gate is
specific to those fixed-level fixtures; it is not an audibility or sonic-quality
verdict.

Every candidate still fails the original anchored 0.012-cycle phase gate. The
overlap also increases the oldest model support by one source period and makes
the controlled P2 vibrato phase error worse (0.073992 → 0.100294 cycles). The
prototype's inherited age counters do not include that extra support and must
not be used as timing evidence. These costs prevent promoting the candidate on
step improvement alone. Independently selected final-output pitch, known
formants, transformed response and listening remain necessary.

The original sources and failures remain intact. Compact settings, build
arguments, raw hashes and per-case results are in
[cycle-transitions.json](../evidence/rolling100/cycle-transitions.json). Full
local artifacts are `/private/tmp/voxshift-root-seam-001` and
`/private/tmp/voxshift-root-overlap-001`; the latter contains the policy and exact
source copies frozen before compilation and measurements. There were no
natural-vocal captures, device actions or production-default changes.

## Single-cycle follow-up

A second prospective study kept one cycle and removed its value mismatch with
`Δvalue*(q−1/2)`. Another candidate also removed half the endpoint-slope mismatch
times `(q²−q+1/6)`. Slopes use symmetric one-sample differences in the raw
history. These boundary corrections introduce no additional full-period history;
the slope version needs half a sample of extra support on each end, all in the
past. They can alter timbre and are not neutral waveform transformations.

Both corrections with explicit 350 µs model-gain smoothing pass the original
step gate across the eight fixtures. The quadratic combination measures
0.021167, 0.014227 and 0.013371 maximum steps in the three formerly failing cases.
Its controlled P2 vibrato phase error is 0.074413 cycles, much closer to the
original than the two-cycle overlap, but still fails the unchanged phase gate.
The linear combination likewise fails that gate. None has final-output pitch,
formant, natural-vocal or response qualification. The prototype redundantly
computes endpoints inside its sampling loop; no CPU-efficiency claim follows.

[Single-cycle evidence](../evidence/rolling100/single-cycle-closure.json) retains
the full five-profile results, pre-render settings/source freeze and build/raw
hashes. Exact local copies are at `/private/tmp/voxshift-root-polynomial-001`.
The live engine has not adopted these corrections.
