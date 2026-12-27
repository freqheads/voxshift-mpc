# Opt40 tracker proposal: exact held-argument agreement memoization

Status: source-only proposal, no implementation/build/timing/device/Git change.
Current shared baseline is published DSP Lab `3ef60db5648d3bdf6fcd728e77b0e7751f8469e3`.

`AdaptiveVoiceTracker::tick()` repeats `close(candidate.frequencyHz,
y.frequencyHz)` for each strong, unexpired crossing candidate every sample
(current `AdaptiveVoiceTracker.h:240–249`). `close()` at 348–351 evaluates the
literal division, `log2`, multiplication by 1200, absolute value and cents
comparison. Candidate frequencies and the selected YIN frequency are held
between evidence events. This is a repeated transcendental around the YIN
result, even when the shared YIN estimate is unchanged.

Propose one opt-in consumer composition: a per-candidate-slot
`dsp_lab::runtime::ExactUnaryCache<double>` from the existing pinned package.
Retain the original positive-argument guards and form the same rounded `a/b`
each time. Memoize only the exact finite double value of
`fabs(1200 * log2(ratio))`; retain the original cents threshold comparison on
every use. Keep `strong()`, candidate order/count, per-sample age expiry,
provisional/confirmed rebuilding, all clocks and selected evidence unchanged.
Use a separate cache for each of the at most eight candidate slots, reset on
prepare/reset/context changes. Nonfinite inputs/results use the shared literal
miss path. The generic mechanism is already in DSP Lab; VoxShift keeps its
candidate-slot ownership and acceptance policy local. No shared pin change is
needed for this experiment.

The source bound is up to 8 × 128 = 1,024 agreement `log2` evaluations in one
128-frame callback. For held operands, cache hits avoid those repeated calls;
new crossing/YIN evidence still takes the original function. This is an
operation-count opportunity, not a CPU prediction. The shared YIN pair updates
and normalized-curve arithmetic remain unchanged, so the proposal supplies no
whole-callback or zero-miss admission by itself.

Budget36 investigators 027 and 028 proposed this predicate reuse. Current
source still performs the literal per-sample comparison. The independent
evidence/harness reviewer found no maintained build flag, measured candidate or
rejection result for this mechanism in the scoped Budget36/Hybrid37 records.
The existing global-min confidence guard and rolling-three-value selector are
already integrated and are excluded from this proposal. Prepared37 input
preparation was output-exact but failed deadline admission; Cursor37 was
compiled/preserved but remains unmeasured. This proposal changes neither
mechanism nor estimate publication cadence.

Exact-value scope follows the shared cache contract: stable FP environment and
one pure function/context per cache. Function side effects, including `errno`
and fresh floating exception flags, are not replayed on a hit. Preserve the
declared FP controls, include this limitation in the plan and reject/fallback
if the required consumer contract depends on those per-call side effects. No
ratio-threshold approximation, tolerance relaxation, new hysteresis or skipped
expiry is proposed.

Gate path after approval: first frozen-vs-candidate complete adaptive tracker
traces, including all result fields, curves, reset/invalid/quiet/expiry/cents
boundaries and declared FP modes. Then the existing 17-case actual SDK
complete-PCM/control/FP oracle and unchanged original20 quality policy, with
startup and all failures retained. Qualify full wrapper/native/ARM formats.
Only after those pass, prospectively compare complete 44.1-kHz/128 callbacks
under the existing coordinated pacing/admission policy, all CPUs and outliers
counted. Any hardware work requires its separately authorized window. Root's
model layout candidate stays separate for attribution before combination.
