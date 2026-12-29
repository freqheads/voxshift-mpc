# Adaptive71 harmonic-selection measurements

The tracker screen completed, and its **original quality gate fails**:
12 of 148 case/FP cells introduce incorrect estimates after a weak fundamental
disappears. The same candidate corrects a substantial 44.1 kHz harmonic error.
These are separate findings; neither is discarded or fitted away.

A separate whole-engine screen also completed: **224 captures and 1,120
protocol/safety checks pass**. Its descriptive observations show the correction
reaching the active model in the clean fixture, but also expose repeated model
withdrawal at the unchanged 110 Hz render floor in noisy fixtures. This does
not override the failed tracker gate or establish a pulsing repair.

There were **74 synthetic recipes, 444 captures, six builds and 1,782 checks**:
1,770 checks passed and 12 quality checks failed. All 149 recorded owned
workspaces are physically absent. The twelve independent metric tests use
fabricated observations; they are not additional DSP captures.

The public [scalar summary](summary.json) keeps the two stages and their gates
separate. It binds the complete results and the
[transition categorization](transition-categorization01.json). The
[raw plan](tracker-plan01/plan.json), [raw result](tracker-run01/result.json)
and per-case records are **local research archives**, not public Git payloads.
Those links resolve in the original checkout. Their full hashes remain in the
summary; no waveform, stem samples or dense curves are published here.

## What was tested

The default-off candidate rebases the [Adaptive70 hypothesis](../../research/adaptive70/HYPOTHESIS.md)
onto the qualified [Adaptive69 boundary correction](../../docs/ROLLING_YIN_BOUNDARY.md).
It compares a positive short-period fitted residual with four times an already
eligible longer-period raw center, within an integer family of two through
eight periods and the existing 35-cent agreement rule. The earliest qualifying
longer candidate wins. The confidence expression and thresholds remain; actual
selection confidence can change when a different trough wins.

The first screen compares literal, OFF and ON trackers at 44.1/48 kHz with
128-frame partitions under production and disabled contraction. It preserves
the original twenty authored inputs, adds pure-tone phase/rate nulls, weak and
changing harmonic dominance, ordinary note steps, weak-to-absent fundamentals,
AM, noise/silence and upper-endpoint controls. Truth stays outside the tracker.
The actual analysis feed uses the current engine's 70 Hz high-pass and 15 kHz
low-pass sections plus its stable-energy reference policy.

Literal/OFF complete observations and curves match exactly. OFF/ON protected
raw-provider, filter/reference and clock fields and complete curves match.
Counter publication, partition and reset checks pass. The unchanged strict
quality gate checks individual newly wrong, lost-correct, newly invalid and
newly voiced inactive frames over the whole transport, plus event recovery.
Improved frames cannot cancel new errors elsewhere.

## Supported correction and retained limits

For the original weak-110-Hz/dominant-fourth fixture at 44.1 kHz, both FP
policies produce 1,778 accepted reranks and the same body counts:

| Metric | OFF | ON |
| --- | ---: | ---: |
| Selected frames wrong by more than 35 cents | 52,696 | 1,187 |
| Confirmed frames wrong by more than 35 cents | 51,509 | 0 |
| Newly correct selected/confirmed frames | — | 51,509 each |
| Newly wrong or lost-correct frames in this fixture | — | 0 |

The remaining early selected errors and unavailable evidence are retained.
First correct selected/confirmed evidence in this cold fixture is at offset
1,411 frames, approximately **31.995 ms**; the final correct run starts there
too. Zero wrong confirmed frames does not mean immediate confirmation.

All **32 phase/rate pure-440/1,000-Hz cells** pass, with no reranks or observed
new false subharmonics. Aliased original inputs are counted once. The separate
physical-440-Hz original control also passes. The 24 added ordinary octave-step
and true-110-to-pure-440 case/FP cells pass without delayed recovery. There are
no new invalid frequencies or newly available inactive estimates in any cell.
These finite controls do not establish universal fundamental certainty.

At **48 kHz**, the two weak-110 phases remain wrong: all four case/FP cells
have 1,761 supported short fits but **zero reranks and no improvement**. This
is not an unsupported-offset or exact-fit mismatch. The remaining longer-trough
policy needs a separate diagnosis; the retained scalars do not prove which
condition prevents the correction. A no-regression pass is not a benefit.

The weak-250/dominant-1,000 endpoint controls expose different abstentions:

- At 44.1 kHz, all 1,794 eligible publications per FP have offsets outside the
  shared helper's supported half-sample range and explicitly abstain.
- At 48 kHz, 1,770 positive fits per FP fail exact selected-period matching.
  These counters do not distinguish physical clipping from rounding.

Both remain uncorrected. A wider-offset API alone cannot be claimed to solve
the separate 48 kHz weak-110 policy failure.

## Why the twelve transition cells fail

Every failed cell removes the weak 110 Hz component at 0.6 seconds while the
dominant 440 Hz component continues. Authored physical F0 changes to 440 Hz.
OFF was already estimating 440 Hz incorrectly before the event, so it becomes
coincidentally correct at the event without making a tracking decision. ON
corrects the prior fundamental and then needs finite current-history time to
switch. Its newly wrong and lost-correct frames remain genuine failures under
the original instantaneous-truth/no-new-error gate.

Both FP policies show these recovery offsets:

| Initial phase | Added noise RMS | Selected recovery | Confirmed recovery |
| --- | ---: | ---: | ---: |
| 0 | 0 or 0.00001 | 268 frames / 6.077 ms | 297 frames / 6.735 ms |
| 0.37 | 0 or 0.00001 | 297 frames / 6.735 ms | 326 frames / 7.392 ms |
| 0 or 0.37 | 0.001 | 152 frames / 3.447 ms | 181 frames / 4.104 ms |

In all twelve cells the first-correct, first ten-millisecond correct run and
final ten-millisecond correct run have the same offset. The categorization
proves that the failed frames form the post-event settling prefix; no later
steady-pure false-subharmonic episode is observed in these controls. The
confirmed stream additionally withholds evidence for one publication interval.
No event window, error mask or threshold was changed to obtain this finding.

This supports preserving the narrow correction for further work while retaining
its unresolved response cost. It does not authorize promotion or relabel the
failed gate as passing.

## Separate whole-engine findings

The completed engine screen contains **28 recipes, 56 case/FP cells, eight
builds, 224 captures and 1,120 passing protocol/safety checks**. These are
separate counts from the tracker stage. The cohort is the original twenty
inputs plus six weak-110-to-pure-440 and two true-110-to-pure-440 inputs, at
44.1 kHz with 128-frame callbacks. Four roles run under each FP policy:
literal-TRACE1, OFF-TRACE1, ON-TRACE0 and ON-TRACE1.

The controls isolate the Deep House pitch/formant settings: Pitch −12,
Formant −3, Drive 0%, Mix 100%, Link off, Bypass off and Output −3 dB.
The accepted output gains are `0.707945704460144` with production contraction
and `0.7079457640647888` with contraction disabled. Coherent stereo inputs
are used without fitting or trimming. The unchanged Adaptive69 observer uses
`metrics68.summarize`; it does not use the old `trough_summary` assertion that
the earliest eligible trough must be the selected trough. Raw earliest-choice
mismatch markers remain descriptive, rather than becoming quality passes.
`VOXSHIFT_RESEARCH_YIN_RANGE_BOUNDARY=1` is an observer metadata compatibility
marker; the qualified current bounds are unconditional.

For the clean original weak-110/dominant-fourth fixture, both FP policies show:

| Model observation | OFF | ON |
| --- | ---: | ---: |
| Active model-carrier frames | 51,509 | 51,509 |
| Active model-carrier frames wrong by more than 35 cents | 51,509 | 0 |
| Model unavailable on active-truth frames | 1,411 | 1,411 |
| Confirmed below-floor unavailable frames | 0 | 0 |
| Eligibility/model withdrawals inside active truth | 0 | 0 |

The correction therefore reaches the actual active model without reducing
coverage in this fixture. This observer model-carrier error is not an
independent measurement that the audible output F0 or sound is correct.

The noisy weak-110-to-pure-440 fixtures expose a connected limit. With noise
RMS 0.001, the following counts are identical under both FP policies:

| Observation | Phase 0 OFF → ON | Phase 0.37 OFF → ON |
| --- | ---: | ---: |
| Active model-carrier frames | 51,509 → 41,098 | 51,509 → 39,677 |
| Model-carrier frames wrong by more than 35 cents | 25,049 → 384 | 25,049 → 812 |
| Model unavailable on active-truth frames | 1,411 → 11,822 | 1,411 → 13,243 |
| All confirmed below-floor unavailable frames | 0 → 10,121 | 0 → 10,556 |
| Correct confirmed below-floor frames on true 110 Hz | 0 → 10,121 | 0 → 10,433 |
| Eligibility/model/current-active withdrawals | 0 → 50 | 0 → 79 |
| Consecutive confirmed floor down/up crossings | 0/0 → 41/43 | 0/0 → 44/44 |

More accurate confirmation near 110 Hz repeatedly crosses the unchanged
strict 110 Hz render floor, where the model becomes ineligible. The improved
pitch-error counts coexist with reduced model coverage and repeated release;
they do not establish a complete quality pass. Those releases could contribute
to pulsing, but actual audible pulsing remains unqualified. Here, current model
activity requires valid and eligible voiced rendering with positive voiced
weight. Positive release weight or residual periodic samples alone do not
establish current model eligibility.

The unchanged `sine-110` control also has 435 accurate below-floor frames and
two eligibility withdrawals under OFF and ON. In the varying-H4-dominance
fixture, active model frames change from 42,084 to 41,533, wrong model frames
from 17,487 to 1,943, correct below-floor frames from 9,338 to 9,802, and
eligibility/model withdrawals from 146 to 156. These observations support
separate diagnosis of the boundary rather than discarding the supported
harmonic correction. The separate [Adaptive72 floor-hysteresis
experiment](../adaptive72/REPORT.md) has now completed its protocol/safety
screen. It reduces model withdrawals while retaining remaining confirmation
interruptions and model-carrier quality costs. It does not override any
Adaptive71 result or establish listening, timing or production acceptance.

The [independent engine audit](engine-inert-audit01.json) verifies all 56 case
identities, literal/OFF equality and ON TRACE0/TRACE1 complete-PCM equality.
For the 40 cells with unchanged producer chosen-lag markers, OFF/ON complete
PCM, all 169 observer columns, current tables and raw sidecars are exact.
The other 16 cells contain reranks. Producer markers do not replace an
independent full-curve chosen-eligibility proof. All 57 recorded engine
workspaces are physically absent.

## Remaining qualification and provenance

Wrong-pitch **frames are not callback misses**. The engine stage calls the
audio renderer; neither stage measures CPU, underruns, deadlines, an
audio-output queue or physical monitoring delay. The recorded 304.763-second
engine harness duration is not a CPU result. Rolling's existing zero fixed
queue does not make evidence acquisition or note confirmation instantaneous.
There was no private audio, hardware, installation, restart or production
change. The candidate remains isolated and default off.

Natural-vocal/listening and pulsing acceptance, independent ON full-curve
selection proof, the complete boundary/mode and arithmetic-seam cohorts,
native/VST3/MPC loading, callback deadlines and concurrent-project behavior
remain unqualified. The engine protocol/safety pass does not reverse the
twelve tracker quality failures.

| Artifact | SHA-256 / commit |
| --- | --- |
| Frozen maintained tracker | `d0534bc85041d82897d0b4c1d97ba974b38f9f1451b6b92e355d7e4ec0aeb6c8` |
| Isolated candidate tracker | `7bf88cd08b53e2fac8832d98bb2bfe2c28fc0fac05964c506f0101973dd7c615` |
| DSP Lab tools | `3160e600016fb92effabd4c3dd222598dac817c8` |
| Explicit research runtime | `58b0d3df78611089b80d910fad3a3295360c69d2` |
| Frozen execution plan | `7061ff5d82780e99fdef913eba13852825bbe898c409c2c6ab7ffe35d6c00697` |
| Complete tracker result | `6ea72a4c8b44610d36f2a309bf474d3cd262218c60efc075a9e9c2f5fdcf37c3` |
| Transition categorization | `3850adb5d17f9c67eaf76c1f0662acd2cd1777d0ac3827e752d094ad4cc224c9` |
| Engine execution plan | `b2a4c085dfdfff800e0a23b5ae62b11537941e6f8ebd0d3ae2d7ac4a5d6d0640` |
| Complete engine result | `1aedf4a06d788bc60a11adfa3af4b050959f63e9fc0534b731f657849d30bb77` |
| Independent engine inert/hash/cleanup audit | `5deb467bda7c7ddfa843d3f8fdf288e545916e71981a1c0a68bdd6a4f0384283` |

The two FP policies, all failure cells and raw identities are retained. No
gain, phase, delay or truth alignment was fitted, and no completed observation
was replaced by a favorable rerun.

The [engine plan](engine-plan01/plan.json),
[engine result](engine-run01/result.json) and per-case records are local
research archives, not public Git payloads. Historical plans retain their
identities after disposable duplicate frozen source copies are removed.
Reproduction uses a fresh prepare from maintained `research/adaptive71`
source and baseline Git revision
`d1b90b013ba8c431f11a0bb952126fcebc6a7c5c`, creating a new bound plan; direct
re-execution of the historical frozen plans is not promised after cleanup.

## Dependency-origin addendum

The historical whole-tree runtime58 label above omits one additional header.
[Fresh installation and origin verification](../adaptive75/HEADER_ORIGINS.md)
identify the byte-exact parabolic helper as published tools316. Original
source, result hashes, measurements and failed gates remain unchanged.
