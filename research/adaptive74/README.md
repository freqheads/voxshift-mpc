# Refined harmonic extension qualification

This tracker-only experiment tests the source proposal in
[HYPOTHESIS.md](HYPOTHESIS.md). It adds a default-off, positive refined-score
extension after the unchanged Adaptive71 selector. It changes no maintained
plugin source, renderer, history length, device installation or dependency pin.

The [completed report](../../evidence/adaptive74/REPORT.md) and
[all-case scalar summary](../../evidence/adaptive74/summary.json) record the
924-capture result. The target accuracy and noisy-gap improvements are real,
but new pure-tone errors and availability/transition regressions reject this
candidate overall. It remains disabled and is not production-qualified.

`qualify74.py` combines all 74 existing tracker fixtures with the 80 frozen
fractional-period pure-tone nulls. The three roles are literal Adaptive71 ON,
Adaptive74 OFF and Adaptive74 ON, under the established production and
`-ffp-contract=off` policies: six builds, 924 captures and 308 case/policy cells.
All inputs, truths, compiler flags and source inventories are bound before
execution. An independent review and coordinator release of the exact plan
hash are required before compilation or tracker captures.

The adapter uses DSP Lab tools commit
`3160e600016fb92effabd4c3dd222598dac817c8` and the explicit research runtime
`58b0d3df78611089b80d910fad3a3295360c69d2`. The interpreter is the existing
`.sdk-tools/continuity50-env/bin/python`; the ordinary build environment is
not substituted or upgraded. DSP Lab owns process execution, temporary
workspaces and provenance. Existing tracker71 inventory, dependency proofs and
known-F0 metrics remain unchanged.

## Observation API

`observer74.py.build() -> str` mechanically derives `probe74.cpp` from the
immutable tracker71 probe. It refuses a changed base hash or derivation anchor.
Every statement of the processing loop and every original one of the 227
Float64 observation fields remains literal. The command accepts the same
arguments and finite, framed stereo Float32 input as `probe71.cpp`:

```text
probe74 RATE 128 TRACE_PATH CURVE_PATH < input-stereo-f32
```

The JSON metadata retains the original schema and adds
`extension_schema="voxshift-adaptive74-metadata-v1"`, `extension_selector`,
reset results, and all thirteen extension counters copied before reset. The
old six counters remain observed and compared at every transport frame. New
counter reset/final partitions and accepted-publication accounting are checked
at runtime; their placement only on publications is independently reviewed in
source. The metadata-only adapter does not prove new-counter cadence at every
publication. The getter's borrowed reference is serialized with processing,
copied before reset and never retained beyond its owning tracker.

## Rejection rules

Literal71/OFF complete traces and curves must be exact. Original raw evidence,
reference/filter/crossing values, clocks, complete curves and old six counters
must remain exact with ON. Every existing71 accepted publication must retain
its selected lag, period, frequency and confidence. An inert extension must
preserve the entire trace. Added changed-lag publications must equal the new
accepted count; final reranks relative to the original earliest trough must
equal old accepted plus new accepted.

Every fixture retains whole-transport, per-frame newly-wrong, lost-correct,
invalid and inactive-availability masks for all five pitch streams, plus
finite-baseline event recovery checks. No improved frame can cancel a
regression elsewhere. Absolute pure-tone results require nonzero correct
selected/confirmed coverage and zero wrong or invalid body frames; an already
wrong baseline is explicitly reported and does not satisfy this gate.

For selected and confirmed availability, quality gaps cover exactly
`frame<body_frames && truth>0 && frame>=first_available && !available`.
Truth-inactive frames break contiguous quality runs. The cold prefix is
separate, and an unavailable count cannot grow while claiming an improvement.
The unchanged73 helper's `active_body` key means the entire interval from zero
to `body_frames`; its output is retained as descriptive interval accounting,
not used as truth-active continuity for fixtures containing internal silence.
The six authored `test_gap74.py` controls cover this distinction.

Both 48 kHz weak-fundamental phases require actual new acceptances and a strict
selection/confirmation correct-coverage gain. The noisy 44.1 kHz transition
requires a strict confirmed quality-gap total reduction without a larger
maximum gap. Every old failure, baseline absolute error and new regression is
retained. The cohort is never changed or retried to improve a result.

## Commands and ownership

```sh
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive74/test_gap74.py
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive74/test_metadata74.py
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive74/summarize74.py
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive74/qualify74.py prepare \
  --output evidence/adaptive74/new-plan
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive74/qualify74.py execute \
  --plan evidence/adaptive74/new-plan/plan.json \
  --reviewed-plan-sha EXACT_REVIEWED_SHA256 \
  --output evidence/adaptive74/new-run
```

Preparation creates source snapshots and a plan, without compiling or running
the tracker. Execution requires the bound identities and a fresh result path,
runs serially under a 1,200-second outer bound and saves incomplete outcomes
on protocol failure. Quality failures are retained while the fixed cohort
continues. DSP Lab contexts remove generated source/header copies, binaries,
input transport bytes, full traces and curves per case and on exit. Only
scalar records and hashes survive; source snapshots used for a plan may be
removed after completion with their identities retained.

The first execution stopped after three completed captures because two NumPy
boolean comparisons could not be serialized as JSON. Its ledger retains the
ON protocol and quality-check outcomes, including the failing absolute-null
gate; its case file contains only baseline/OFF details. The missing detailed
ON row is not reconstructed from a later capture. The original runner remains
in `history/qualify74.plan02.py`. The separately reviewed replacement converts
those two results to built-in booleans and binds the earlier failure records;
the two metadata tests exercise zero and nonzero routes entirely in memory.

This is not an audio-rendering, listening, callback/deadline, hardware,
concurrent-project or production-acceptance test. Pitch-evidence gaps are not
audio silence or callback misses. No lower algorithmic latency or CPU gain is
claimed by this quality screen.
