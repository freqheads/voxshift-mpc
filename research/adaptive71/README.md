# Harmonic selection after the upper-bound correction

This experiment rebases the [earlier proposal](../adaptive70/HYPOTHESIS.md)
onto the maintained tracker with its qualified 1,000 Hz boundary correction.
The question is whether a weak fundamental beneath a strong harmonic can be
recovered without creating false low notes or delaying genuine note changes.
The [source hypothesis](HYPOTHESIS.md) defines the prospective factor-four
comparison and its refusal conditions. Its threshold is fixed before capture.

The candidate lives in [src/AdaptiveVoiceTracker.h](src/AdaptiveVoiceTracker.h).
It is separate from the shipping header. The compile-time selector
`VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS` defaults to `0` and accepts only
`0` or `1`. It adds no audio queue, tracking history, confidence relaxation or
previous-frequency anchor. This alone establishes no CPU or latency benefit.

The [completed tracker report](../../evidence/adaptive71/REPORT.md) records all
444 comparisons. The 44.1 kHz weak-fundamental correction activates and reduces
errors, while the original strict gate still fails twelve transition cells.
The 48 kHz weak-fundamental and upper-endpoint controls remain unresolved. The
separate whole-engine screen is a diagnostic follow-up; it does not replace the
failed tracker gate or establish listening or callback acceptance.

## Fixture API

[`fixtures71.py`](fixtures71.py) uses DSP Lab signal primitives and the unchanged
adaptive68 fixtures. It exports:

- `BLOCK = 128`, `RATES = (44100, 48000)` and the ordered `SPECS` list.
- `PURE_GRID_ALIASES`, which maps sixteen phase/rate observations to fourteen
  new cases and two exact original cases. Aliases are not extra captures.
- `generate(spec)`, returning a contiguous little-endian Float32 stereo input,
  a contiguous Float64 F0 truth vector and a JSON-compatible recipe. Arrays have
  shapes `(frames, 2)` and `(frames,)`. Truth stays outside the processor.

All 74 physical inputs have distinct hashes. The original twenty input and
truth byte streams remain unchanged. Each new body lasts 1.2 seconds, followed
by 0.12 seconds of zeros and enough zero padding for complete callbacks. The
right channel is 0.81 times the left. No signal normalization or fitted gain,
phase or timing is used.

| Cohort | Cases |
| --- | ---: |
| Original adaptive68 inputs | 20 |
| Additional pure 440/1,000 Hz phase/rate controls | 14 |
| Weak 110 Hz and changing fourth-harmonic dominance | 8 |
| Genuine octave changes in both directions | 8 |
| Weak 110 Hz removed, leaving physical 440 Hz | 12 |
| Genuine 110-to-440 Hz changes | 4 |
| 220 Hz carrier with 23 Hz amplitude modulation | 4 |
| Additional 48 kHz noise and silence | 2 |
| Weak 250 Hz beneath dominant 1,000 Hz | 2 |

The weak-to-absent cases use noise RMS settings `0`, `1e-5` and `1e-3`, with
fixed seed `710002`. Noise is added before Float32 transport. Once the weak
fundamental is removed at 0.6 seconds, the tonal truth becomes 440 Hz; a
persisting 110 Hz estimate is an error. Noise-only inputs have no tonal truth.

## Scope of the first screen

The first screen compares the literal maintained tracker, candidate OFF and
candidate ON under production and disabled floating-point contraction. It
observes complete tracker fields, published normalized-curve identities,
accepted reranks, refusals, pitch errors, unavailable estimates and note-change
response. The original twenty cases include cold onset, silence, glides,
vibrato, noise bursts and reacquisition. None of those frames is dropped as
warmup.

The ON branch must actually activate and improve the weak-fundamental result.
Joint frame masks expose new errors and lost correct estimates even if an
aggregate error count improves. Selected pitch and confirmed pitch are assessed
separately. Missing confirmation is not a correct pitch estimate, and a counter
is not evidence that an audio callback met its deadline.

DSP Lab runtime `58b0d3df78611089b80d910fad3a3295360c69d2` permits three-point
fit offsets only within `[-0.5, 0.5]`. The maintained endpoint correction can
select a wider first-lag offset. The candidate counts and abstains on unsupported
offsets, preserving that endpoint result. Wider-offset harmonic recovery remains
pending shared API support; abstention is not an activation pass.

## Runner API

[`tracker71.py`](tracker71.py) has two explicit phases:

```sh
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive71/tracker71.py prepare \
  --output evidence/adaptive71/new-plan
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive71/tracker71.py execute \
  --plan evidence/adaptive71/new-plan/plan.json \
  --reviewed-plan-sha REVIEWED_PLAN_SHA256 \
  --output evidence/adaptive71/new-run
```

Both output directories must be fresh. Review the prepared plan and replace
`REVIEWED_PLAN_SHA256` with its printed SHA-256 before execution. The driver
requires the separate immutable DSP Lab tools revision
`3160e600016fb92effabd4c3dd222598dac817c8` and the archived runtime58 inventory;
it does not upgrade the ordinary build environment. The local interpreter path
above identifies this experiment's environment, not a shipping dependency.

Preparation freezes both source inventories, framework/runtime identities,
compiler flags, fixture hashes, policy and counts without compiling or running
the tracker. Execution checks those identities, performs six builds and 444
serial captures, then writes per-case scalar reports plus a result ledger.
The whole run is bounded to 600 seconds, with narrower child-process limits.
Quality failures remain recorded while the fixed cohort continues. Protocol,
source or time-limit failures leave the remaining cohort explicitly incomplete.

[`metrics71.py`](metrics71.py) exposes `summarize(trace, columns, truth, recipe)`
and `joint_compare(before, after, columns, truth, recipe)`. Trace matrices have
one Float64 row per transport frame and the exact column names reported by the
compiled probe. `truth` has one authored frequency per row, with zero for no
tonal truth. The summaries contain scalar counts, at most twelve example frame
indices per diagnostic category and event response times. They never retain
sample arrays. `classify(hz, available, truth, where)` provides the explicit
partition counter; an available invalid frequency is separate from an ordinary
missing estimate. Raw and selected YIN readiness mask their voiced flags.

Run the independent in-memory metric checks with:

```sh
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive71/test_metrics71.py -v
```

Those tests validate accounting and rejection behavior, not the pitch detector.
The probe's later-lag assertion establishes that a rerank moves to a larger lag;
eligibility is established by the reviewed candidate predicate, rather than a
second independent reconstruction of the chosen lag's eligibility at runtime.

[`engine71.py`](engine71.py) provides the separately frozen first full-engine
screen with the same `prepare` / `execute` interface and fresh-directory rules.
It reuses the unchanged adaptive69 observer and `metrics68.summarize`. Its 28
44.1 kHz cases retain the original twenty, the six weak-to-absent transitions
and two genuine 110-to-440 transitions. Four roles under both FP policies give
eight builds and 224 captures: literal, candidate OFF, candidate ON without
observation and candidate ON with observation. Full PCM must match between
the two ON observation roles before any candidate observations are interpreted.
Literal/OFF PCM, all 169 fields, current tables and raw sidecar must match.

`render_boundary_summary(trace, columns, truth)` counts the current 110 Hz
render-floor crossings, correct confirmations falling below it, withdrawals
and model activity. Current model activity requires valid/eligible/voiced state
as well as positive audible model weight. A positive release weight or old
periodic stem alone does not establish current model eligibility. These
observations diagnose the existing renderer and do not change its floor.

The original observer reports whether the chosen lag equals the original
earliest eligible lag. A legitimate rerank can make that report false. The
engine runner counts the original producer markers verbatim and leaves the
legacy earliest-choice validator uncalled. It explicitly does not claim an
independent runtime proof of the ON chosen lag's full-curve eligibility.

Passing this tracker screen would still require separate complete-renderer,
original adaptive69 boundary/mode, real-vocal continuity, callback-deadline and
MPC qualification before promotion. The ordinary dependency pin, shipping
defaults and installed MPC plugin are not changed by these research files.

Generated traces, binaries and curves belong in DSP Lab temporary workspaces.
Retain scalar findings and source/input hashes; remove the owned bulk output
after each completed case, including failures. See
[published evidence policy](../../docs/RESEARCH_EVIDENCE.md).

The separate [render-floor proposal](../adaptive72/HYPOTHESIS.md) investigates
the model-boundary problem exposed by corrected low-note tracking. Its
[completed experimental measurements](../../evidence/adaptive72/REPORT.md)
record the gate-policy gains, remaining model-carrier regressions and unrun
qualification gates. They do not change this experiment's source, thresholds
or retained failed tracker gates.
