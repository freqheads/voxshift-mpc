# First-lag period-bound experiment

This research copy tests one VoxShift range-boundary policy. It has not been
compiled, rendered, timed, installed or accepted for production. The maintained
`plugins/VoxShift/src/AdaptiveVoiceTracker.h` remains unchanged by this study.

`src/AdaptiveVoiceTracker.h` is copied from the exact adaptive68 frozen header
whose SHA-256 is
`6caeaece5e89748e851f4841f8a81d5ae9444ec901de90939d476cc74475be5e`.
The prospective experiment uses the same frozen engine, settings and shared
runtime, replacing only that header. The new
`VOXSHIFT_RESEARCH_YIN_RANGE_BOUNDARY` switch defaults to `0`; only `0` and `1`
are valid. Its OFF branch retains the original displacement expression
literally. No public API, result field or shared DSP mechanism is added.

## Changed policy and scope

The existing selector searches integer lags beginning at
`first = ceil(sampleRate / 1000)`. It picks the earliest already-eligible
near-global trough using the original integer confidence and gap predicates.
The parabolic numerator and positive-denominator guard stay unchanged. The
original displacement range is `[-0.5, 0.5]` samples.

When the switch is ON, the lower displacement bound is:

```cpp
lag == first
    ? std::min(-.5, std::max(-1., settings_.sampleRate / 1000. - double(first)))
    : -.5
```

The upper bound remains `0.5`; the final period is still clamped to
`sampleRate / 1000 .. sampleRate / 65`. This is a boundary on the existing voice
search policy, not another fitting implementation. It does not change the
shared raw YIN provider, search lags, complete normalized-difference curve,
integer trough predicates, confidence, trough counts/ranking, crossing
mechanism, history, cadence, filters, queue or latency policy. Changed selected
periods may naturally change subsequent stability, confirmation, source
selection and audio. Those downstream changes require measurement.

## Source-level bound argument

For a legal positive sample rate, let `p = sampleRate / 1000` and
`first = ceil(p)`. The existing shared runtime constructs this integer lag
using a long-double division and `ceil`; the stated argument concerns its
mathematical range and the reviewed rates, not a claim of arbitrary floating
point equality. At the reviewed rates the computed values are unambiguous.

Then `-1 < p - first <= 0`, so the new lower bound lies in `[-1, -0.5]`.
The original numerator, denominator and guard are unchanged. When
`lag != first`, the lower bound is exactly the original `-0.5`; when the
denominator is not positive, the displacement is still exactly zero. At the
first lag only an original fit below `-0.5` can change. The final physical
period clamp still prevents a result above 1,000 Hz or below 65 Hz.

| Rate (Hz) | First integer lag | Physical 1,000 Hz period | ON lower bound |
| --- | --- | --- | --- |
| 22,050 | 23 | 22.05 | -0.95 |
| 44,100 | 45 | 44.1 | -0.9 |
| 48,000 | 48 | 48 | -0.5 |
| 88,200 | 89 | 88.2 | -0.8 |

The physical upper-frequency period is therefore reachable by this clamp at
these noninteger boundaries. Reachability does not establish estimator
accuracy: the original near-global selector can still choose a later lag or a
multiple period, including around 1,000 Hz at 22.05 kHz. No new candidate is
admitted and no rank is changed to avoid that outcome.

`source-plan.json` records source identities and a source-only reconstruction
check. It removes only the added macro declaration and enabled branch from
the research copy, recovering the frozen original header byte for byte. This
is not a compiled output or runtime-equivalence result.

## Minimum prospective gates

The validation owner supplies the executable recipe and frozen cohort plan;
root review of their exact hashes is required before compilation or captures.
Use the maintained DSP Lab workspace, host transport, provenance and signal
APIs, with plugin-owned fixtures and acceptance policy. The original 169 trace
fields and complete publication-only trough sidecar remain observable.

1. Compare the original header with the research header when the switch is
   omitted and explicitly `0`, under production and disabled contraction.
   Require exact complete PCM and explicit tracker/curve streams, not only
   hashes of selected fields. Verify an invalid value is rejected at compile
   time. Do not treat source reconstruction as this runtime gate.
2. For OFF versus ON, require unchanged raw-provider fields, publication
   clocks, complete curves, integer trough predicates/counts and selected
   integer lag. For each actual selected first-lag publication, compare the
   new period with the declared original-formula/new-bound expression. For
   other lags, require exact selected period/frequency/confidence. Preserve
   downstream confirmation and output differences rather than masking them.
3. Run the root-reviewed small boundary cohort at 22.05, 44.1, 48 and 88.2 kHz
   with fixed 128-frame callbacks, full cold onset, active body and zero tail.
   The prospective target is absolute median and maximum pitch error below
   5 cents for the declared pure near-1,000 Hz 44.1-kHz first-eligible analysis
   publications. Report coverage, unavailable estimates, later/multiple-lag
   selections and cold/tail behavior separately. Other rates and 22.05-kHz
   later-lag selections stay visible, even if this narrow target passes.
4. Replay all twenty original adaptive68 fixtures at their original 44.1-kHz
   bytes/settings, including the low boundary, weak/missing fundamentals,
   octave changes, dominance, glide/vibrato, AM, noise, silence and reacquisition.
   Report wrong/unavailable pitch, false voicing, confirmation withdrawals,
   source/model behavior and complete audio differences. Never exclude an
   inherited failure or silently redefine its metric as a pass.

This source study makes no CPU, callback-deadline, listening, natural-vocal,
MPC/VST3, mono/stereo adapter, crash or production-readiness claim. No device or
private audio operation belongs to this review phase. Preserve scalar failure
evidence; remove only the validation run's owned disposable bulk through DSP
Lab after that run ends.
