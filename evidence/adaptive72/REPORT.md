# Adaptive72 render-floor hysteresis measurements

The isolated, default-off render-gate experiment completed **224 captures**.
All **1,120 inherited protocol/safety checks and 1,232 adapter checks pass**.
Current-model withdrawals decrease in 30 of 56 case/FP cells, remain equal in
26 and increase in none. This is a supported gating result, not signal-quality,
listening, callback-deadline or production acceptance. The noisiest displayed
transition still has **36 current-model withdrawals during active truth**.

All roles use the same Adaptive71 tracker with harmonic selection enabled.
Adaptive72 changes only the renderer's eligibility threshold after legitimate
entry. It does not repair Adaptive71's twelve failed transition cells, its
uncorrected 48 kHz weak-fundamental cases or its approximately 32 ms cold
confirmation in the original weak-110 fixture.

The public [scalar summary](summary.json) records the controls, counts,
descriptive gains, retained regressions and artifact hashes. The
[execution plan](engine-plan01/plan.json), [complete result](engine-run01/result.json),
[scalar categorization](engine-run01/scalar-categorization.json),
[remaining-withdrawal witnesses](engine-run01/remaining-withdrawals.json) and
per-case records are **local research archives only**, not public Git payloads.
Those links resolve in the original checkout. Public evidence contains reviewed
scalar counts, hashes and bounded frame indices, without audio or stem samples.

## Policy and controls

The [source hypothesis](../../research/adaptive72/HYPOTHESIS.md) preserves the
configured **110 Hz entry threshold**. While already eligible, the renderer
uses the prepared release threshold, **107.79848159931173 Hz**. Its design is
`entryHz * exp2(-stableCents / 1200)`, using the existing 35-cent stability
setting; the report uses the actual producer getter value rather than a
Python recomputation or a tolerance around the boundary.

Every sample still requires current ready, voiced, confirmed, finite,
nonprovisional evidence and the unchanged 1,000 Hz upper bound. Previous
eligibility chooses the threshold; it supplies no old frequency or confirmation.
Any eligibility loss requires a fresh entry at 110 Hz, even if the current
confirmed estimate is above the release threshold. Reset also clears
eligibility. An initially low note cannot enter through the release band.
The switch defaults off and is scoped to synchronous common rolling,
profile 3 and backend 6. The experiment adds no detector history, audio queue,
filter, processing allocation or parameter/state field.

The fixed cohort contains the original twenty authored inputs, six
weak-110-to-pure-440 inputs and two true-110-to-pure-440 inputs: **28 recipes,
56 case/FP cells and eight builds**, all at 44.1 kHz with 128-frame callbacks.
The four roles under production and disabled contraction are literal-TRACE1,
OFF-TRACE1, ON-TRACE0 and ON-TRACE1. OFF/ON in this report mean the floor switch;
the Adaptive71 tracker is ON throughout.

The Deep House isolation controls are Pitch −12, Formant −3, Drive 0%,
Mix 100%, Link off, Bypass off and Output −3 dB. Accepted output gains remain
`0.707945704460144` with production contraction and `0.7079457640647888`
with contraction disabled. Inputs are coherent stereo, without gain, delay,
phase fitting or trimming. No private recordings are used.

## What the completed checks establish

Every literal Adaptive72 capture matches the sealed parent Adaptive71 ON
complete PCM, all 169 observer columns, current tables and raw sidecars for
the same input and FP policy. Literal/OFF payloads also match, and ON
TRACE0/TRACE1 complete PCM matches in every cell. All **54 declared upstream
fields** remain exact across floor OFF/ON, including provider, confidence,
confirmed/provisional/selected evidence, clocks and reference selection.
The detector therefore supplies identical evidence to both floor policies.

The adapter reconstructs the actual current-evidence entry/release branch
using the prepared producer threshold. It observes zero decision mismatches,
zero eligible frames without current confirmation, zero eligible frames below
the applicable decision threshold and zero fresh entries below 110 Hz in the
declared cohort. Inherited keys containing “below floor” are observations
relative to the configured entry threshold, not the active release threshold;
remaining below entry after legitimate entry is intentional under this policy.

The observer retains the original 169 expressions and PCM tick. As all roles
use the Adaptive71 correction, old earliest-choice mismatch markers can be
nonzero; they remain descriptive and are not turned into selection passes.
Twenty-six cells retain exact floor OFF/ON complete PCM, all 169 columns,
tables and raw sidecars. The [independent audit](independent-audit01.json)
passes all 56 parent bridges, trace/upstream invariants, 26 inert cells and
30 policy-active cells. Runtime workspace cleanup records all 57 roots
physically absent. The cold-65-Hz null controls remain model-inactive, with
51,451 correctly confirmed below-entry frames still ineligible per FP cell;
the release band does not permit fresh entry in those controls.

## Model continuity gains and remaining interruptions

The following counts are identical under both FP policies. “Withdrawals”
counts current-model loss inside active source truth; positive release weight
or a residual periodic sample does not count as an active current model.

| Fixture | Active model frames OFF → ON | Model withdrawals OFF → ON |
| --- | ---: | ---: |
| Pure 110 Hz | 51,074 → 51,451 | 2 → 0 |
| Clean weak 110 Hz, dominant fourth harmonic | 51,509 → 51,509 | 0 → 0 |
| Held 110 Hz, varying fourth-harmonic dominance | 41,533 → 51,190 | 156 → 6 |
| Weak 110 → pure 440 Hz, noise RMS 0.001, phase 0 | 41,098 → 50,900 | 50 → 9 |
| Same noisy transition, phase 0.37 | 39,677 → 50,088 | 79 → 36 |

The gate retains 9,657, 9,802 and 10,411 additional below-entry frames in the
last three fixtures, respectively, after previous eligibility. Confirmed
below-entry model-unavailable frames fall from 9,802 to 145, from 10,121 to
319 and from 10,556 to 145. These counts support the narrow gate intervention;
they do not establish that all audible pulses come from that boundary.

Confirmation interruptions remain unchanged. The held varying-harmonic case
has seven confirmation withdrawals over the whole transport, including its
tail, versus six active-truth model withdrawals. The noisy phase-0 case has
ten versus nine; phase 0.37 has 37 versus 36. The saved first-twelve model-loss
witness indices coincide with saved confirmation-loss indices in the reviewed
examples. Only those bounded witnesses were retained; they do not prove the
cause of every model loss. Existing below-entry/inactive counts also combine
cold acquisition and possible re-entry waits, which the saved scalars do not
separate per frame.

## Retained quality costs

Fewer withdrawals are not a complete quality pass. Aggregate active
model-carrier frames wrong by more than 35 cents **increase in ten cells**:
five fixtures under both FP policies.

| Fixture | Active model frames OFF → ON | Wrong model-carrier frames OFF → ON |
| --- | ---: | ---: |
| True 110 → 220 → 110 Hz | 48,957 → 49,885 | 362 → 391 |
| 220 Hz tone with noise burst | 38,401 → 38,430 | 58 → 87 |
| Weak 110 → pure 440 Hz, phase 0.37, noise 0 | 51,277 → 51,451 | 268 → 355 |
| Same transition, noise RMS 0.00001 | 51,277 → 51,451 | 268 → 355 |
| Same transition, noise RMS 0.001 | 39,677 → 50,088 | 812 → 935 |

The upstream tracker remains exact while the model is active for more frames.
These are aggregate model-carrier count increases, not newly wrong detector
estimates. Exact per-frame newly-wrong masks are unavailable after disposable
traces were cleaned, so the evidence does not isolate every contribution from
expanded coverage or downstream smoothing.

The missing-H2/H3-110 fixture also keeps the model available longer into the
appended zero tail. First model unavailability moves from 24 to 285 frames
after the tail starts; the first and final stable 10 ms unavailable-run offsets
move from 256 to 285 frames, under both FP policies. This is an observed
tail-response cost, not a fixed audio-output queue or a callback miss.
Model-carrier truth metrics are not independent proof of audible output F0,
transient level, continuity or perceived sound.

## Unrun gates and publication limits

Entry/release equality and adjacent-value arithmetic seams, a genuine
eligible-110-to-below-release transition, invalid selector/scope rejection,
omitted/OFF full-translation-unit projection, independent full-curve selection
proof and the complete boundary/mode cohort remain **unrun**. Local vocal,
listening and pulsing checks; native/VST3/MPC loading; complete callback CPU,
deadlines, multiple instances and the user's concurrent project also remain
unqualified. Keeping models active longer may add processing work.

The inherited Adaptive71 tracker quality gate stays **false**. Its twelve
weak-fundamental-removal transition failures, the uncorrected 48 kHz cases and
the 1,411-frame/31.995 ms cold correct-confirmation offset remain. This floor
study does not override or retest them. Wrong-pitch frames and model withdrawals
are not callback misses. The 252.527-second harness duration is not a CPU
measurement; this study measures neither callback deadlines nor physical
monitoring delay. There is no zero-miss, audible-repair or production-readiness
claim. Shipping source, dependency pins and the installed plugin are unchanged.

| Artifact | SHA-256 / commit |
| --- | --- |
| Isolated engine | `263cbf7f67d47507b7417445593971ad8c1230202cc8de07d91094371e1571ff` |
| Unchanged Adaptive71 tracker | `7bf88cd08b53e2fac8832d98bb2bfe2c28fc0fac05964c506f0101973dd7c615` |
| Execution plan | `d7edf4cb7d96ecf604fe4a2cc8ee22c9527ceb14d4231a23fce5205a39182cbb` |
| Complete result | `9ed1337e8eded5f99998c7b5acc74de5603d333cc9c4e6f8f17a41a158a90e50` |
| Scalar categorization | `3e4201f1a05d29c667fc69eb8c888eb3f6c43541c9b68ff96c6c1e8dc26893f2` |
| Remaining-withdrawal witnesses | `3e222f0e8b2890fa42212a47292e380c063b7e947d76874d27ff5e50cec10965` |
| Independent protocol/policy/hash/cleanup audit | `b9a1777ff6ca74ba25743c2b80e160e9bb275fa956b577bd43f1cb7ac1693d02` |
| Duplicate-source cleanup receipt | `78aa82aaacc30797b6bb606d549dc07448684857ac49b9ccfa29ff113871f138` |
| DSP Lab tools | `3160e600016fb92effabd4c3dd222598dac817c8` |
| Explicit research runtime | `58b0d3df78611089b80d910fad3a3295360c69d2` |

The fixed inputs, controls, thresholds, hashes and failures are retained.
No completed observation was replaced by a favorable rerun. Duplicate frozen
source copies are disposable; reproduce through a fresh prepare from maintained
Adaptive71/Adaptive72 source and baseline Git revision
`d1b90b013ba8c431f11a0bb952126fcebc6a7c5c`, then bind a new plan. The recorded
two duplicate source freezes are removed after inventory verification;
maintained source, patch, plans, tools and scalar evidence remain. Direct
re-execution of the historical frozen plan is not promised after cleanup.

## Dependency-origin addendum

The historical whole-tree runtime58 label above omits one additional header.
[Fresh installation and origin verification](../adaptive75/HEADER_ORIGINS.md)
identify the byte-exact parabolic helper as published tools316. Original
source, result hashes, measurements and failed gates remain unchanged.
