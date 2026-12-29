# Adaptive pitch range-boundary result

Publication note: reviewed summaries and audits below are checked in. Full
capture results, plans and snapshots remain immutable local artifacts; see the
[research evidence guide](../../docs/RESEARCH_EVIDENCE.md) and its hash catalog.

The first-lag correction reduced the 44.1 kHz, 1,000 Hz endpoint error from
15.632 cents to a median 0.450 cents and maximum 0.459 cents. The complete
declared synthetic cohort finished: **270 captures, 90 case/FP cells, 1,516
checks and no failed gates**. Nine binaries were built across the original run
and its completion. This qualifies the narrow boundary correction; inherited
harmonic errors and unavailable pitch remain visible below.

The combined [scalar summary](../../evidence/adaptive69/summary.json) binds the
original result, setup failure and separately reviewed completion. The correction
is integrated into the maintained tracker, and the
[maintained verification](../../evidence/adaptive69/maintained-verification.json)
passes the ordinary-runtime tracker, engine and actual renderer-selection checks.
Studio remains the
ordinary default renderer. This study does not promote the rolling renderer,
change a dependency pin or enable the optional evidence cache.

## What changed

The selector begins at `ceil(sampleRate / 1000)`. At 44.1 kHz this is lag 45,
while the physical 1,000 Hz period is 44.1 samples. The old quadratic
displacement floor of `-0.5` limited that selected lag to 991.011 Hz. The
correction lets only the already-selected first lag reach its physical upper
frequency boundary:

```cpp
lag == first
    ? std::min(-.5, std::max(-1., sampleRate / 1000. - double(first)))
    : -.5
```

The upper displacement limit remains `0.5`, and the final period remains
bounded to 65–1,000 Hz. Integer admission, ranking, confidence, raw YIN curves,
history, update cadence, analysis filtering and output-queue policy are
unchanged. This is a local range-boundary policy, not a new pitch detector.

The frozen [source review](SOURCE_REVIEW.md) and [source plan](source-plan.json)
are pre-execution records; their prospective wording is deliberately retained.
The isolated experiment used `VOXSHIFT_RESEARCH_YIN_RANGE_BOUNDARY`, default
`0`, to compare literal OFF and corrected ON source. The maintained integration
is owned by root and is separate from that immutable research copy.

## Cohort and evidence

The 45 named waveform/control cases ran under normal production contraction
and `-ffp-contract=off`, with fixed 128-frame callbacks:

- All 20 adaptive68 cases at their exact original 44.1 kHz bytes and controls.
- Pure 995, 1,000, 1,005, 1,020 and 2,000 Hz at 22.05, 44.1, 48 and 88.2 kHz.
  The 44.1 kHz pure-1,000 input aliases the original case; it is not a duplicate
  physical capture.
- Weak 250 Hz plus dominant 1,000 Hz, and genuine 500→1,000 Hz transitions, at
  44.1 and 48 kHz.
- Quantize and Robot at 44.1 kHz using the exact original pure-1,000 waveform.

Each cell has OFF/TRACE1, ON/TRACE0 and ON/TRACE1 captures. Inputs are coherent
stereo, with right-channel gain 0.81; they contain a 1.2-second body, 0.12-second
zero tail and complete-callback padding. Transpose uses Pitch −12/Formant −3;
the mode controls use Pitch/Formant zero. Drive is zero, Mix is 100%, Link and
Bypass are off. Accepted output gain retains its exact FP-specific Float.
Truth is confined to analysis and never supplied to the processor.

The checks require:

- Exact ON TRACE0/TRACE1 whole PCM **before** candidate interpretation.
- Original20 OFF whole PCM, all 169 observations, tables and raw sidecars exact
  to the sealed adaptive68 result.
- Exact OFF/ON raw curves, clocks, integer confidence, trough predicates and
  ranking; actual selected Hz/period exact on every non-first-lag frame.
- Finite, physically bounded first-lag periods, with ON period no greater than
  OFF; complete PCM/state/table/sidecar equality where refinement is inactive.
- No increase in original20 wrong-over-35-cent, inactive-availability or
  invalid-frequency counts; all four renderer safety maxima zero.
- Selected and confirmed eligible first-lag median and maximum absolute error
  below five cents, with availability counted separately.

The omitted switch and explicit `0` produce byte-identical `-E -P` observer
translation units within each FP policy. Invalid value `2` is rejected with
`Yin_range_boundary_requires_0_or_1`. Runtime OFF original20 bridges the sealed
baseline. There is **no separate runtime omitted-switch capture**. Python's
recomputed quadratic period is diagnostic under compiler contraction; no
invented rounding tolerance substitutes for the actual-state checks.

| Retained attempt | Builds | Captures | Checks | Outcome |
| --- | ---: | ---: | ---: | --- |
| [Original run](../../evidence/adaptive69/boundary-run01/result.json) | 6 | 264 | 1,476 | Harness bound stopped before the next capture |
| [Completion setup failure](../../evidence/adaptive69/completion-run01/result.json) | 0 | 0 | 0 | Path-join typo before preprocessing/build/render |
| [Corrected completion](../../evidence/adaptive69/completion-run02/result.json) | 3 | 6 | 40 | Both never-attempted mode cells completed |
| Combined completed cohort | 9 | 270 | 1,516 | No failed gates |

The original run stopped at 598.751 seconds under its declared 600-second
overall harness limit. `remaining()` rejected the next Quantize capture before
`render_float32` launched it. Its empty case marker and planned
`active_capture` metadata are preserved. **This was a harness wall-time stop,
not a measured callback miss, audio dropout or warmup exclusion.**

The first completion attempt exposed `sdk[key]` instead of `sdk/key` during
setup. Its evidence remains unchanged. Root reviewed the single-line fix and
new plan before the successful 20.411-second completion. That completion ran
only the six never-attempted contraction-off Quantize/Robot captures. No
completed audio observation was rerun, discarded or replaced.

## Precision and coverage

Both FP policies and all three primary modes produced the same endpoint result
to the displayed precision:

| Measurement | OFF | ON |
| --- | ---: | ---: |
| Selected eligible-publication median absolute error | 15.632016 cents | 0.449893 cents |
| Selected eligible-publication maximum absolute error | 15.632016 cents | 0.458572 cents |
| Available selected eligible publications | 1,778/1,778 | 1,778/1,778 |
| Available confirmed eligible publications | 1,777/1,778 | 1,777/1,778 |

The one unavailable confirmation is retained and is not counted correct. No
publication is dropped for its error, phase or startup time. These are
eligible-first-lag precision figures, not whole-stream availability figures.
For each primary ON cell, the 52,920 active frames include 125 frames without
selected pitch and 1,411 without confirmed pitch. The first raw full-range
ready observation is frame 1,382, zero-based, or 31.361 ms after the first
sample. Provisional availability, acquisition, confirmed availability and the
zero-tail states remain separate in the summary. None of these numbers is a
measurement of a fixed audio-queue delay.

Independent `dsp_lab.pitch.yin_f0` estimates use the unchanged 0.6–1.1-second
output support and broad 35–4,000 Hz range. Expected labels are compared only
after the estimator runs. All 12 mode/channel/FP estimates pass five cents:

| Mode | Expected output | Observed output, approximately | Maximum absolute error |
| --- | ---: | ---: | ---: |
| Transpose, Pitch −12 | 500 Hz | 500.160 Hz | 0.553 cents |
| Quantize, MIDI 83 | 987.767 Hz | 988.164 Hz | 0.697 cents |
| Robot, MIDI 60 | 261.626 Hz | 261.887 Hz | 1.727 cents |

All below-threshold alternatives are retained; the independent estimator does
not establish unique F0 or octave certainty. The original result retains its
dense independent-YIN arrays in immutable JSON. The new completion replaces
only those dense arrays with typed counts and hashes after estimation, keeping
all scalar fields, settings and candidate alternatives.

## Remaining limits

- Weak 110 Hz with dominant fourth harmonic still has **52,696** selected body
  frames wrong by more than 35 cents, in both FP policies. Its PCM is unchanged.
- Weak 250 Hz with dominant 1,000 Hz still has **52,820** wrong selected body
  frames. Making the selected 1,000 Hz partial more accurate does not make it
  the correct fundamental.
- At 22.05 kHz, pure 1,000 Hz retains **25,754** wrong selected body frames.
  First-lag reachability does not repair later-lag/octave admission.
- At 48 kHz the lower bound remains −0.5. The pure-1,000 cell is exactly
  unchanged and already has zero selected wrong-over-35-cent body frames.
- Inputs above 1,000 Hz are descriptive controls. Generic numerical
  near-target counters do not certify tracking outside the declared search.

The nineteen unaffected original cases retain exact whole output. Their
inherited weak-F0, AM, noise, acquisition and coverage limitations are not
reclassified as successes by the boundary result.

No callback CPU/deadline, zero-miss, natural-vocal listening, audible-pulsing,
MPC/VST3 adapter, loading/crash, multi-instance or concurrent-project acceptance
is claimed. There was no private-audio, hardware, installation or restart
operation. All **94** recorded owned temporary roots are physically absent;
generated audio, binaries, full traces, tables and publication sidecars are
removed. Maintained source, plans, scalar evidence and existing source/runtime
snapshots remain.

## Maintained integration

The maintained header removes the experiment's macro wrapper and applies only
the qualified ON displacement bound. Its complete observer translation unit
preprocesses byte-for-byte identically to qualified research ON under both
floating-point policies, using identical staging paths and research runtime58.
The [integrated header patch](integrated-header.patch) preserves the separate
default-off evidence cache and all other existing source changes.

Ordinary consumer tests use fresh installations of the existing published
`a78841f89c93baeea496ae19b5ce8a5354c995ee` dependency:

- Six tracker Python methods pass, including two compiled FP runs, 27 cases
  per setting, publication-level boundary precision/coverage and exact
  `firstThreshold` provider-copy checks.
- The actual engine passes 27 cases and 29 checks per FP setting, including
  the new confirmed-only 44.1/88.2 kHz cases and existing safety, allocation,
  reset, partition and zero-queue contracts.
- The renderer-selection test actually executes and passes. Default Studio,
  explicit rolling choices and invalid combinations are compiled checks.
  This is not an installed-host or hardware check.

The shared [consumer test helper](../../tests/adaptive_upper_boundary_checks.h)
holds the VoxShift-specific publication population and five-cent policy once.
Both probes retain unavailable and invalid frequencies. Their drivers record
the helper hash; the engine runner copies it with its frozen probe. The
[test patch](integrated-tests.patch) also fixes compiler detection to inspect
the first word of a `CXX` command, matching the existing shlex-based invocation.

The maintained verification retains its unsuccessful setup attempts: a launcher
`cwd` argument conflict before tests; a renderer compilation without the macOS
standard-library path after tracker/engine passed; and a subsequently skipped
renderer check. The skipped run is **not** accepted. Final acceptance combines
the valid run02 tracker/engine results with the non-skipped run04 renderer
result. The launcher now rejects a skipped renderer check. All four recorded
maintained-test workspaces and disposable installed environments are absent.
The [independent audit](../../evidence/adaptive69/maintained-independent-audit02.json)
passes all 42 checks and retains the earlier audit's skip finding.

## Identities and recorded commands

| Input | Immutable identity |
| --- | --- |
| Frozen baseline tracker | `6caeaece5e89748e851f4841f8a81d5ae9444ec901de90939d476cc74475be5e` |
| Isolated candidate tracker | `864d966f2cfc56628806bfee0aa52a780adc1925d31e60d130259e41046beede` |
| Integrated tracker | `d0534bc85041d82897d0b4c1d97ba974b38f9f1451b6b92e355d7e4ec0aeb6c8` |
| DSP Lab tools | `3160e600016fb92effabd4c3dd222598dac817c8` |
| Actual research runtime | `58b0d3df78611089b80d910fad3a3295360c69d2` |
| Original plan | `6640cefa53ab46f2d0c065cb99de3d6ae59aa386783e6fd4bf4d10d0ffc4d8c3` |
| Original result | `b9425a70f37c024f88ddcb2d2bf2e09f577e215df774c80b0ed1da142fb2ce8b` |
| Completion plan | `b5042b85105bbeb1e2ae393d01ac14fd6ae6d5a2c2a616ca85367ca3853b2f18` |
| Completion result | `c38e3d20efbab5d626c4d456d7f3e864d4436d0d9f4df9b47a9d65d67b0aa6f5` |

The ordinary maintained dependency pin is
`a78841f89c93baeea496ae19b5ce8a5354c995ee`; it was not silently substituted for
the explicit runtime58 experiment. The original plan records all 65 runtime
headers, compiler identity, full engine inventory, 32 composition flags plus
explicit cache OFF, input/control hashes and FP policy. The
[default-metrics regression](../../evidence/adaptive69/metrics-default-regression02.json)
contains 14 fabricated-only compatibility checks; it is separate from engine
validation.

These are the executed commands, retained as records:

```sh
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive69/boundary69.py execute \
  --plan evidence/adaptive69/boundary-plan02/plan.json \
  --reviewed-plan-sha 6640cefa53ab46f2d0c065cb99de3d6ae59aa386783e6fd4bf4d10d0ffc4d8c3 \
  --output evidence/adaptive69/boundary-run01

.sdk-tools/continuity50-env/bin/python -I -B research/adaptive69/completion69.py execute \
  --plan evidence/adaptive69/completion-plan02/plan.json \
  --reviewed-plan-sha b5042b85105bbeb1e2ae393d01ac14fd6ae6d5a2c2a616ca85367ca3853b2f18 \
  --output evidence/adaptive69/completion-run02
```

Existing output paths are intentionally rejected. Reproduction requires a fresh
output path and every bound source/tool identity, including historical helper
and test inputs; later maintained-source changes are not automatically accepted.
The archived `prepare` commands required the then-current 6cae baseline and
must not be presented as instructions to revert the maintained tracker.

The separate [adaptive70 harmonic-distinctiveness hypothesis](../adaptive70/HYPOTHESIS.md)
is source-only, uncompiled and unexecuted. Its proposal uses the original
baseline and has not been combined with this correction. It makes no measured
improvement, efficiency or production-readiness claim.
