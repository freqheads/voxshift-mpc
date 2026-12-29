# Refined harmonic extension: useful target gains, rejected overall

The fixed Adaptive74 tracker screen completed **924 captures, 308 case/FP
cells and six builds**. It improves the intended weak-fundamental examples,
but **fails the declared accuracy and availability gates**. The extension
remains research-only and disabled by default. Maintained DSP, renderer,
plugin defaults, dependency pins and the installed MPC plugin were not changed.

The [machine-readable summary](summary.json) retains every case/FP outcome,
absolute baseline/ON body classifications for all five pitch streams, thirteen
extension counts, truth-active gaps and every joint mask/response failure.
Full scalar partitions, event tables and source/artifact hashes remain in the
local case records identified by that summary. No waveform, stem, curve or
dense per-frame frequency sequence is published.

## Completed fixed cohort

The three roles were literal Adaptive71 ON, Adaptive74 OFF and Adaptive74 ON.
All original 74 fixtures and all 80 predeclared fractional-period pure nulls
ran under production contraction and `-ffp-contract=off`, at their frozen
44.1/48 kHz rates and 128-frame framing. There were no fixture, confidence,
score-factor, fit-bound, history or threshold changes after capture.

| Result | Case/FP cells |
| --- | ---: |
| Complete cohort | 308 |
| Protocol/source-preservation failures | 0 |
| Whole-transport joint accuracy/response failures | 166 |
| Response-regression failures, overlapping joint failures | 128 |
| Absolute physical-pure-null failures | 160 of 200 applicable |
| Selected/confirmed gap or unavailable-count failures | 160 |
| Extension accepted at least once | 184 |
| Inert extension with exact whole trace | 124 |

The harness recorded 5,212 checks, including 486 failed quality checks. Failure
categories overlap and must not be added as distinct failed cells. Its
541.98-second total duration includes compilation, capture and analysis; it
is **not a CPU benchmark or callback execution measurement**.

Literal71/OFF complete 227-field traces and curves were exact. ON retained
protected raw analysis, reference/filter/crossing values, clocks, complete
curves and all six original-stage counters at every transport frame. Every
original71 winning publication retained its lag, period, frequency and
confidence. Additional acceptances matched actual added changed-lag
publications and original-plus-extension totals. Across the full cohort there
were 52,000 additional accepted publications. All 124 inert cells retained
the complete trace exactly.

The thirteen new counters were copied before reset. Final partitions,
reset-zero behavior and acceptance totals passed. Their publication-only
placement was independently reviewed in source; their runtime cadence was
not observed at every publication. Preserving original71 winning selections
does not force downstream confirmation history to stay identical after new
accepted publications.

## Intended improvements and their remaining failures

Both floating-point policies produced the same target counts below. Correct
means the available estimate is within 35 cents of authored physical F0;
unavailable evidence is counted separately.

| 48 kHz weak 110 Hz case | Baseline → ON selection correct frames | Baseline → ON confirmed correct frames | Confirmed unavailable frames |
| --- | ---: | ---: | ---: |
| Phase 0 | 0 → 56,062 | 0 → 56,030 | 1,538 → 1,570 |
| Phase 0.37 | 0 → 56,030 | 0 → 55,998 | 1,538 → 1,570 |

The extension accepted 1,752 and 1,751 publications respectively. These are
strict accuracy/activation gains, so the numeric `primary48_nonvacuity`
predicate passes. **Full qualification fails:** confirmed unavailable
evidence grows by 32 frames (0.666667 ms) in each case. At phase 0 that is a
longer cold prefix; at phase 0.37 it is a new 32-frame post-acquisition gap.
Neither is hidden by the correct-coverage gain or interpreted as an audio
dropout measurement.

For the noisy 44.1 kHz weak-110-to-physical-440 transition at phase 0.37:

| Confirmed evidence metric | Baseline | ON |
| --- | ---: | ---: |
| Post-acquisition truth-active gap runs | 36 | 2 |
| Total gap frames / ms | 1,276 / 28.934240 | 58 / 1.315193 |
| Maximum gap frames / ms | 58 / 1.315193 | 29 / 0.657596 |
| Cold prefix frames | 1,411 | 1,411 |
| Body correct frames | 49,298 | 51,067 |
| Body wrong frames | 935 | 384 |

This passes the strict gap-reduction target and introduces 50 new acceptances.
It still **fails joint accuracy and response** after the genuine fundamental
removal: selection, confirmed and selected each have 145 newly wrong and
lost-correct frames. Those are the same overlapping source frames, not six
independent errors. Recovery is 145 frames (3.287982 ms) later: selection
152 → 297 frames after the event and confirmation 181 → 326 frames. Better
aggregate continuity does not cancel that delayed correction. All twelve
earlier71 transition case/FP failures remain failed.

## Existing errors versus new errors

There are 200 applicable pure-null case/FP cells. Their absolute selected and
confirmed pass criterion requires nonzero correct body coverage and zero wrong
or invalid available body frames. Cold acquisition unavailability is reported
separately.

| Absolute pure-null outcome | Cells |
| --- | ---: |
| Baseline passes, ON passes | 40 |
| Baseline fails, ON fails | 148 |
| Baseline passes, ON newly fails | 12 |
| Baseline fails, ON passes | 0 |

The failing absolute status of 148 cells predates this extension; preserving
that status does not establish preservation of their errors. Of those 148,
88 also acquire new joint regressions, and 44 have increased wrong confirmed
and selected body-frame counts. All these effects remain attributed to the
candidate through the joint masks. The twelve newly failing absolute cells
are additional regressions. For example, the physical
440 Hz `pure-H4-physical440` control gains 1,774 new acceptances and 51,393
newly wrong confirmed frames in each floating-point policy. It supplies no
hidden 110 Hz fundamental for the selector to recover.

These controls reject the premise that a smaller finite, positive quadratic
residual at a longer integer-family period alone establishes a lower
fundamental. The study does not identify a safe replacement threshold. No
factor or fit-bound tuning followed these observations. A separately reviewed
future experiment could compare candidate periods against the same raw-signal
support with interpolation-error null controls, using shared DSP Lab mechanisms;
that direction has not been implemented or measured here.

## Gap meaning, failure history and cleanup

The quality mask is exactly
`frame<body_frames && truth>0 && frame>=first_available && !available`.
Truth-inactive frames break contiguous quality gaps. The cold prefix and
appended tail remain separate. The unchanged73 helper's `active_body` means
the interval from zero to `body_frames`; its results are retained locally as
descriptive interval accounting, not used as truth-active continuity for
fixtures containing internal silence. Evidence gaps are not audio silence,
callback misses, fixed buffering or physical monitoring delay.

An earlier run under plan02 stopped after three completed captures because
two NumPy comparison booleans were not JSON-serializable. Its original runner,
result and failure receipt remain intact. The case file saved baseline/OFF
details only; the completed ON capture's ledger retains protocol/quality
checks, including its absolute-null failure, but **the detailed ON row was
not serialized**. It was not regenerated or filled from the later run.
The replacement changed only the two equality-result casts to built-in bool
in executed code; a separately frozen plan03 and independent/coordinator
reviews preceded the complete run. Two in-memory metadata-serialization and
six truth-mask interval tests pass. Neither attempt or any quality failure
was discarded in favor of a better result.

All **309 completed-run runtime roots** were independently absent after DSP
Lab cleanup. The failed attempt's two runtime roots were also absent. Exact
inventories were verified before removing duplicate source snapshots from
ended Adaptive74 plans02/03 and the three ended Adaptive73 preparations;
Adaptive74 plan01's interrupted preparation copies were already removed.
Unique source, historical/used runners, plans, scalar results, case records,
hashes and cleanup receipts remain. No other owner's files, user originals,
installed plugins or device files were touched. No DSP job remains active.

| Artifact | SHA-256 / commit |
| --- | --- |
| Executed plan03 | `929dcb16049cafd613bb586eb834af094205a312f94aca3279ba807867c8275a` |
| Complete result | `dc948b9f85ad1fda5db66a38cccecc5998154cb17b0d1d4b590da105fe010dd4` |
| Executed runner | `2c5bf47ea6d17732806613ff80779b1595c631ed918563fe64937a32cd9c8217` |
| Candidate header | `bf858ebe41c9b59811d411143ce24f2e39d6d53a280661644dcb2e0adb2318f0` |
| DSP Lab tools | `3160e600016fb92effabd4c3dd222598dac817c8` |
| Explicit research runtime | `58b0d3df78611089b80d910fad3a3295360c69d2` |
| Runtime/source cleanup | `f132cbabca90c1047843c8a326cfa681530c471c47ec38cae867fe1e371df2a2` |
| Ended-preparation cleanup | `9fef74d0f0d184c7cc1bc2dc7c40a72576b5200e8615f6de6ecb5d1ec2690ee0` |
| Prior incomplete result | `faa250b5a38afba65cd34c41b65c5ac51fa302daba170813c85b4ea612de9239` |

Complete-engine PCM, natural-vocal/listening continuity, mono/stereo adapters,
ARM/MPC loading, callback deadlines under concurrent projects and audio latency
remain unrun for this candidate. No zero-miss, CPU, listening or production
acceptance is established by this tracker-only screen.

## Dependency-origin addendum

The historical whole-tree runtime58 label above omits one additional header.
[Fresh installation and origin verification](../adaptive75/HEADER_ORIGINS.md)
identify the byte-exact parabolic helper as published tools316. Original
source, result hashes, measurements and failed gates remain unchanged.
