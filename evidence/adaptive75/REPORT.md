# Verified-family guard: fewer false lower pitches, remaining transition failures

Adaptive75 completed **924 captures, 308 case/policy combinations and six
builds**, with all protocol checks passing. The guard repairs most false
lower-pitch choices in the previous experiments: absolute pure-tone failures
fall from **160 to 16 of 200 applicable combinations** versus Adaptive74, with
no previously passing pure-tone combination newly failing.

**The complete quality gate still fails.** Weak/noisy changes, some dominance
and octave controls, evidence availability and zero-tail behavior retain
regressions. This is a research candidate; shipping DSP, build pins, defaults
and the installed MPC plugin are unchanged. No callback-deadline or audible
latency result is established by this tracker screen.

The [reviewed scalar summary](summary.json) retains all 308 outcomes, five
pitch-stream body partitions for three roles, both strict comparisons, response
failures, gap counts, proposal/guard counts and source identities. Full traces,
curves and publication JSONL are not published or retained as bulk payloads.

## Fixed experiment and exact controls

All 154 existing signals ran under ordinary and disabled FP contraction, at
their original 44.1/48 kHz rates and 128-frame framing. No separate 17-signal
screen ran; those designed cases were included in the full cohort. There was
no fixture, floor, score-factor,
interpolation, confidence, history or threshold tuning after capture.

The roles were literal Adaptive71, Adaptive75 OFF and Adaptive75 ON. OFF
retains Adaptive74 ON. Every baseline and OFF complete 227-field trace and
complete curve matches the respective sealed74 payload exactly. ON retains
the original raw providers, filtered/reference streams, clocks, curves and
six original counters per frame; the thirteen Adaptive74 counters retain their exact
proposal-stage totals. The additional guard's records match actual publication
clocks, decisions, restorations, support geometry and final counters.

| Check | Result |
| --- | ---: |
| Total checks | 6,866 |
| Critical/protocol failures | 0 |
| Joint quality/response failures versus71 | 168 |
| Joint quality/response failures versus74 | 192 |
| Gap/unavailability failures versus both references | 24 |
| Absolute pure-null failures | 16 |

These categories overlap. Their 400 failed checks are not 400 distinct failed
signals or measured audio dropouts. Of 168 joint failures versus71, 24 contain
active-signal regressions and 144 concern extra availability on the zero tail.
Of 192 versus74, 24 contain active regressions and 168 concern zero-tail
availability. These categories are disjoint within each comparison in this
cohort. Tail-only differences remain failed gates; they are not labelled new
active-pitch errors or silently waived. Complete-renderer checks are needed
before concluding what those evidence changes do to audible tails. Most affected
comparisons add 29 or 32 frames. One adds 64 confirmed-evidence frames at 48 kHz
(1.333333 ms total); that exception is retained. These retained counts do not
independently establish that each addition is one contiguous interval.

## Accuracy gain and remaining pure-tone errors

| Applicable absolute pure-null outcomes | Reference71 | Reference74 |
| --- | ---: | ---: |
| Previously failing, now passing | 132 | 144 |
| Previously failing, still failing | 16 | 16 |
| Previously passing, still passing | 52 | 40 |
| Previously passing, newly failing | 0 | 0 |

The table shows ordinary contraction. Disabled contraction has 64 more correct
and 64 fewer unavailable frames in each role; wrong and invalid totals are
identical. These are sums of active-body **confirmed pitch-estimate frames**
across 154 signals for one FP policy,
not distinct error events, audio samples classified as dropouts or a CPU metric.

| Confirmed body classification | Adaptive71 | Adaptive74 | Adaptive75 |
| --- | ---: | ---: | ---: |
| Correct within35c | 3,558,391 | 3,393,211 | 7,724,530 |
| Wrong over35c | 4,303,687 | 4,462,247 | 137,124 |
| Invalid available estimate | 0 | 0 | 0 |
| Unavailable on active truth | 365,227 | 371,847 | 365,651 |

The gain is not obtained by globally withdrawing confirmations. Nevertheless,
improved totals cannot cancel newly wrong, lost-correct or late responses at
individual source frames. Those strict masks remain failed where applicable.

The physical 440 Hz control illustrates the intended repair:74 has 51,393 wrong
confirmed body frames;75 has zero, matching71. It no longer interprets that
pure tone as a hidden 110 Hz fundamental.

The residual 16 absolute failures are eight fixtures under both FP policies.
The 65 Hz sine retains 58 wrong selected/confirmed body frames; the 1,000 Hz/48 kHz
phase0 control retains 48 wrong selected frames and zero wrong confirmed ones.
Six phase0 fractional-period controls each retain **one** wrong selected body
frame and zero wrong confirmed frames. Their formerly large false-subharmonic
errors are removed, but the unchanged zero-wrong absolute criterion still
fails. No pure-null control gains a new active wrong-frame mask versus either
reference in any of the five streams.

## Noisy transitions still prevent acceptance

For weak 110 Hz changing to physical 440 Hz with noise RMS 0.001 at 44.1 kHz, the
two phases must be considered separately:

| Phase and confirmed metric | Adaptive71 | Adaptive74 | Adaptive75 |
| --- | ---: | ---: | ---: |
| Phase0: gap runs | 9 | 2 | 16 |
| Phase0: total gap frames | 290 | 58 | 754 |
| Phase0: wrong body frames | 384 | 326 | 384 |
| Phase0: unavailable body frames | 1,701 | 1,469 | 2,165 |
| Phase0.37: gap runs | 36 | 2 | 17 |
| Phase0.37: total gap frames | 1,276 | 58 | 928 |
| Phase0.37: wrong body frames | 935 | 384 | 297 |
| Phase0.37: unavailable body frames | 2,687 | 1,469 | 2,339 |

Thus phase0.37 improves versus71 on some counts while phase0 becomes worse;
both lose continuity versus74. Cold confirmed prefixes remain 1,411 frames.
For phase0.37 after fundamental removal, first correct selection occurs at
152/297/181 frames and confirmation at181/326/297 frames for71/74/75.
75 improves that particular74 response but confirmation remains 116 frames
(2.630385 ms) later than71. Late final-stability offsets in the summary describe
intermittent wrong estimates within a segment, not fixed audio buffering.

All twelve weak-to-absent fixtures have an active-frame regression versus71.
The twelve active-regression fixtures versus74 include noisy removals and
some harmonic-dominance and octave changes. All individual masks and finite
response comparisons are retained. A smaller aggregate wrong-frame count is
not a pass for those cases.

The 48 kHz weak-fundamental cases retain74's exact body counts, including its
extra 32 unavailable confirmed frames versus71. All 1,752/1,751 corresponding
proposals are kept. This was a predeclared limitation: a guard that only rejects
existing proposals cannot make the first proposal arrive earlier.

## What the guard verifies

The original71/74 stages supply one proposal. The guard derives its short
period from that same long period and integer family, avoiding two independently
biased period fits. A shared16-tap/256-phase sinc reader compares32 fixed
reference ages on the actual70Hz–15kHz filtered analysis feed. Both residuals
use the same reference energy. Fixed sparse-energy, residual-floor and
factor-four predicates either keep the proposal or restore the original
earliest selection. The floors are engineering policy, not a physical
interpolation or period-error certificate.

Across both FP policies,329,638 proposals comprise277,638 original71 and52,000
extension74 proposals. The guard keeps43,718 and vetoes285,920, with **zero
refusals or additional support waits**. All31,645,248 reader requests succeed.
The declared bound is96 reads/1,536 tap accumulations per proposal. Operation
counts are not measured callback cost or whole-plugin CPU headroom.

The JSONL audit checks producer scores, support and restoration snapshots
against public clocks, decisions and counters. Only the earliest lag has the
independent existing trace bridge. Sinc samples and the earliest fitted
period are not independently recomputed. This tracker-only observer establishes
neither an uninstrumented renderer result nor listening acceptance.

## Provenance, cleanup and next work

[Fresh header-origin verification](HEADER_ORIGINS.md) corrects the old65-header
whole-tree label while retaining all original bytes and records. The new
66-file research composition explicitly contains64 published58 headers,
the historical parabolic helper from316 and the new residual helper from
ba56fc26. Each origin is bound independently; it is not a published whole-tree
commit and does not upgrade the ordinary plugin dependency.

| Artifact | SHA-256 |
| --- | --- |
| Executed plan | `e35911a59dcb1e3ae695cb2fd8b4bf8ba28ed5b076226d1c54e27cf7d1c087c6` |
| Complete result | `2789217958cbf8c277e7f47e0ff80a0c1a4477b3c4cc2a26525246968a908186` |
| Candidate tracker | `2fb66da4530803f934f04818c0205e550b138514c2a22449159a62a08b2f2122` |
| Shared residual header | `439bf91b423198b35fb57a83adc0521ae03af6e5e3a973c39cd27d976e280da0` |
| Runtime cleanup receipt | `0fd3fd38f7702e4f3af1745878dd02d41310ace21c46a54620bd5f157cef3fc8` |
| Duplicate-export cleanup receipt | `4178202e76977cae5e4f206559c4bf26289bc7570a7c8c943a31141cf615c62a` |

All309 runtime roots are physically absent. The two source exports and composed
header export were inventory-verified and removed:98 files,1,385,469 bytes.
Plans, manifests, unique source, patches, scalar cases, failure records and the
three isolated verification environments remain. Generated audio transport,
traces, curves, JSONL, executables and temporary builds were removed. Prepare
a fresh plan to reconstruct deleted exports; the old plan's paths are provenance,
not a promise of direct replay after cleanup.

The shared helper passes200 local tests with six optional-tool skips and exact
wheel/sdist resource checks. Prior environment/checker failures remain recorded.
DSP Lab PR35 also retains generated-API and macOS SDK-test setup failures;
the follow-up changes documentation and test SDK selection, leaving the exact
helper used here unchanged.

The next causal question is whether a failed32-pair comparison supplies strong
negative evidence or merely uncertain period/noise evidence. That calls for a
separate frozen diagnostic of the known false-veto contexts before adding any
bounded extra work. No threshold tuning, longer warmup or output smoothing was
used to hide these failures. Complete-engine PCM, vocal/listening continuity,
format/loading tests and callback deadlines under the user's concurrent MPC
project remain unqualified. There is no zero-miss or sub5ms processing claim.
