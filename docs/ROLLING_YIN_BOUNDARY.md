# Adaptive tracker upper-bound interpolation

The adaptive tracker's near-global selector now lets its existing three-point
period fit reach the physical 1,000 Hz boundary. This changes the adaptive
selector's refinement, with no new control, buffer, thread or dependency.
Studio remains the ordinary renderer default; rolling qualification is separate.

At 44.1 kHz the first integer search lag is `ceil(44100/1000) = 45`.
The previous displacement limit of `-0.5` made the shortest refined period
44.5 samples, or 991.011 Hz. At that first lag the lower displacement limit is
now `min(-0.5, max(-1, sampleRate/1000 - firstLag))`, which is `-0.9`.
Other lags retain `-0.5`. The upper displacement limit remains `+0.5`, and the
final period still stays within the 65–1,000 Hz search range.

The selected integer lag, confidence expression, complete difference curve,
trough admission/ranking, history, publication cadence and confirmation rules
retain their meanings. The raw shared YIN result and the separate
`firstThreshold` selection policy are unchanged. Subsequent confirmation,
carrier state and audio can change when the corrected refined period changes.
The 70 Hz–15 kHz analysis-only filtering and strict 110 Hz render floor remain.

## Measured behavior

The [Adaptive69 record](../research/adaptive69/README.md) combines 270 captures
over 45 fixtures, two contraction policies and three observation/candidate
roles. All 1,516 capture checks pass. The original run stopped at its declared
ten-minute harness limit before launching its final six captures; a separately
reviewed completion ran those six previously unattempted captures. That harness
limit is not an audio callback miss.

For the pure 1,000 Hz input at 44.1 kHz, maximum available confirmed-pitch error
fell from 15.632 cents to 0.459 cents. Each primary mode/policy cell has 1,778
eligible publications: 1,778 selected results and 1,777 confirmed results, with
one unavailable confirmation retained. Independent output estimates for both
channels and policies stayed within 0.553 cents for Transpose, 0.697 cents for
Quantize and 1.727 cents for Robot, using fixed controls and a declared window.

Only the original 1,000 Hz fixture activates the correction in the original
twenty-fixture replay. The other nineteen fixtures retain exact whole audio,
all 169 observer fields, current tables and sidecar data under both policies.
Provider curves, integer decisions and clocks remain exact throughout the
declared full cohort. At 48 kHz, pure 1,000 Hz remains an inactive, exact-output
control.

This is a localized accuracy correction. Weak-fundamental harmonic errors,
amplitude-modulated availability gaps, note acquisition/response time and
audible pulsing remain unresolved. The 22.05 kHz pure 1,000 Hz case still has
later-lag/octave errors; extending this interpolation bound does not change
which integer trough wins. These tests provide no CPU speedup, callback-budget,
listening, MPC hardware or production-readiness acceptance.

## Regression coverage

The maintained tracker and engine probes count every actual eligible
first-lag publication at their declared 1,000 Hz fixtures. They retain
unavailable and invalid results separately and require nonempty valid
populations with maximum available pitch error below five cents at 44.1 and
88.2 kHz. The tracker also retains the 48 kHz integer-period control and checks
that `firstThreshold` copies the original provider result exactly.

The older standalone tracker fixtures keep their declared 80 Hz/10 kHz caller
filter; the complete Adaptive69 renderer cohort uses the current 70 Hz/15 kHz
analysis path. These are distinct recorded fixtures. The maintained integration
record verifies the ordinary published dependency pin separately from the
explicit optimized runtime used for the research cohort.

The [maintained verification](../evidence/adaptive69/maintained-verification.json)
passes six tracker test methods, both FP engine runs and the non-skipped
compiled renderer-selection test. It also requires the integrated full
observer translation unit to preprocess exactly as qualified research ON.
Earlier launcher, compiler-setup and skipped-test attempts remain recorded;
they are not counted as passing renderer checks. All four maintained-test
environments were disposable and have been removed.

See [adaptive analysis](ROLLING100_ADAPTIVE_ANALYSIS.md),
[renderer selection](api/renderers.md) and [validation](VALIDATION.md).
