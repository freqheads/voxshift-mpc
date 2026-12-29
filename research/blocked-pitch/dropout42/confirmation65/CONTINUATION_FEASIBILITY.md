# One-interval continuation feasibility from retained scalars

The proposed 35-cent guarded continuation cannot bridge any of the observed
one-publication confirmation gaps in the retained baseline04/06 records. This
is an admission-feasibility result, not a render, listening verdict or vocal-F0
accuracy result. No tracker, engine, threshold or installed plugin changed.

## Source and method

Read only baseline role `00` from
[`phase-source64-attribution-run01/result.json`](../../../../evidence/blocked-pitch/dropout42/phase-source64-attribution-run01/result.json),
SHA-256 `22345bccaface20ce85e5af9d7aad193e448551a8aa5ed36ce9992b4149fc6f6`.
These are historical captures of the maintained pre-mono source, not new
executions of the current working tree. Phase/source interventions were not
used. The separate
[`gate-window audit`](../../../../evidence/blocked-pitch/dropout42/phase-source64-gate-window-audit01/review.json)
has SHA-256 `79a174df335aa9abfb0a1d26fe8524faef5578f81e5d29ce17d84f3b59a1f0f2`.

For each complete `gate_reasons.reason_clock_timeline`, select unconfirmed
intervals with `0 < frames <= round(rate / 1500)`. Both captures are at
44,100 Hz, so the allowance is 29 frames, about 0.658 ms. Every selected gap
is exactly 29 frames. Use the immediately preceding interval's `last_clock`
only when its stop equals the gap start and its reason is `eligible`.
Compare that row's available `confirmed_hz` with the gap's `start_clock`
voiced `selection_hz`:

`difference_cents = 1200 * log2(new_selected_hz / prior_confirmed_hz)`.

This evaluates a guard against the last confirmed evidence frequency. It does
not substitute for a guard against the renderer's separately smoothed carrier,
whose exact value is not present in these retained clock rows.

## Whole-record counts

| Baseline clip | All one-interval unconfirmed gaps | Immediate prior eligible model and new voiced selection available | Within 35 cents | Outside 35 cents | Previous interval confirmed below the render floor |
| --- | ---: | ---: | ---: | ---: | ---: |
| 04 | 128 | 125 | 0 | 125 | 3 |
| 06 | 124 | 118 | 0 | 118 | 6 |
| Total | 252 | 243 | 0 | 243 | 9 |

There are no missing prior/new-frequency pairs among the 243 immediately
prior-eligible candidates, and no selected-unvoiced short gaps in this scope.
All 252 have selected-voiced/stable-count-one bookends, a new selected
publication at the first row, matching first/last selected frequencies and
matching first/last full-range publication stamps. Every preceding last row is
exactly one sample before its gap's first row.

The smallest absolute paired difference in clip04 is **40.510335 cents** at
frame478142: 481.467141679367 to492.866168984138 Hz. In clip06 it is
**35.354936 cents** at frame1142909: 484.332994399726 to474.542348684314 Hz.
Thus none passes even the pitch guard at entry. The nine other gaps cannot
start a hold from an immediately preceding eligible model because a confirmed
below-floor decision has already closed it. No low-signal or conflict guard
needs to be relaxed to reach this zero-admission conclusion.

## Previously highlighted 04 window

| Gap [start, stop) | Previous reason | Prior confirmed Hz | New selected Hz | Signed difference in cents |
| --- | --- | ---: | ---: | ---: |
| 226654–226683 | eligible | 247.427157486 | 495.897117186 | +1203.644376 |
| 226828–226857 | eligible | 495.430408383 | 247.832781555 | −1199.178469 |
| 226915–226944 | eligible | 247.967307648 | 165.290452280 | −702.175841 |
| 227176–227205 | eligible | 165.290399641 | 123.853281422 | −499.645008 |
| 227292–227321 | eligible | 123.793221502 | 82.582253867 | −700.834345 |
| 227379–227408 | confirmed below floor | 82.557675341 | 247.459358378 | +1900.460820 |
| 227524–227553 | eligible | 164.605976751 | 246.997303236 | +702.574284 |
| 227930–227959 | eligible | 245.429235525 | 490.235984223 | +1197.803126 |

Several movements resemble harmonic-ratio switches, but these scalar pairs do
not identify which frequency, if either, is the true vocal fundamental. The
below-floor selected82.58-Hz case would also fail the unchanged rendering range.

The separate870-frame gap `[230018,230888)` is outside a one-interval allowance.
Its first selected evidence is unvoiced, so a prior/new selected-frequency
comparison is unavailable there. Only first/last reason-context rows survive;
interior confidence, selected periods and voicing cannot be reconstructed.
The much later448.97-Hz stable-one bookend cannot be used to justify holding
through the preceding19.73 ms.

## Next diagnostic

Do not implement or widen a 35-cent hold as a claimed repair for these short
gaps: its expected admission count here is zero, consistently with the existing
stability rule that creates them. Keep the exact CPU metadata-cache work as a
separate behavior-preserving change.

A useful next source/trace diagnostic would distinguish near-threshold pitch
motion from competing harmonic troughs at each rejected transition. Retain the
previous accepted evidence, selected/raw frequencies and confidence, global
minimum and selected-lag CMNDF, relevant competing lag values, crossing support,
and the actual renderer carrier at the preceding and loss publications. Add
known pitch-step, octave-step, vibrato and fixed-F0 changing-harmonic controls
before considering a different admission rule. Such a diagnostic needs its own
prospective plan; this note runs none and proposes no threshold widening.

Only existing JSON scalar records were read. No audio, listening key, new render,
temporary build, device action or benchmark was used or created.
