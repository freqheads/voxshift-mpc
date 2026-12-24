# Final dev14 rolling native/VST3 follow-up

The common-tracker rolling build passes the declared DSP dependency follow-up
with DSP Lab `9f0ef1e3e25f8ff4f285fbb8b0792a1737a77644`
(`1.2.0.dev14`). All 35 complete native/exported-VST3/mono output comparisons
also remain byte-exact to their archived dev13 results. The old baseline audio
was not rendered again.

This is a new prospective freeze. The earlier
[dev13 format and editor study](ROLLING100_VST3_COMMON091.md) remains unchanged.
The canonical processor, desktop adapter, selector, SDK, CMake recipe, fixture
and host assertion sources are identical to that study. The dependency changes
are confined to `runtime_delay.hpp`, `runtime_pitch.hpp` and
`runtime_resampling.hpp`; the other 29 runtime headers remain exact.

## Executed scope

| Gate | Final dev14 result |
| --- | --- |
| Actual exported host methods 01, 02, 04 and 06 | Four pass; no selected-method skips |
| Complete native/exported-VST3/mono comparisons | 35 exact within dev14 and against archived dev13 hashes/readbacks |
| Static controls | Nine settings at 44.1, 48 and 96 kHz with 128-frame calls |
| Declared output queue and impulse | Zero samples; neutral peak at frame zero; complete bypass equals input |
| Compiled adapter DSP prefix | 200 exact audio cohorts, controls/state, nonfinite input, tails and mono/stereo pass |
| Linked automation with audio | 8,624 gestures and 8,192 exact callbacks at 1/37/128/511 frames pass |
| Artifact postcheck | 61 source paths, 32 runtime headers and both binaries unchanged |
| Package | Strict ad-hoc signature verification and exact bundled license copies pass |

No gain, delay, phase, polarity or normalization is fitted. The source-bound
fixture and actual-host assertions are byte-identical to dev13. Native and
VST3 normalized control delivery is checked by the existing assertions.

The public editor/feedback method 05 and the final C++ Mac editor/screenshot
suffix were deliberately not repeated for this DSP-only change. The private
compiled test copy retains every assertion before that suffix byte-for-byte
and prints the exclusion explicitly. The product adapter and build flags are
unchanged. The prior dev13 editor/button/gesture result remains separate
evidence; this follow-up does not claim a new dev14 GUI or meter-animation
qualification. Studio-only internal-engine sound oracles remain inapplicable
to the explicitly selected rolling profile.

The SDK uses its established `-O2` recipe. JUCE's existing configuration makes
desktop optimization effectively `-O3` after `-O2`, with `-fno-fast-math`
retained. These actual settings are recorded rather than changed during the
study.

## Reproduction and artifacts

The frozen source, private DSP-only test copy, driver, logs and binary bindings
are retained under `/private/tmp/voxshift-rolling100-091-final-dev14/run001`.
The `native-ready.json` manifest is immutable and was published to the local
vocal-validation worker immediately after SDK compilation, before the longer
desktop build. That worker can reuse the exact library without compiling it
again.

With the immutable dev14 environment, the retained `study.py` accepts the same
`prepare`, `build`, `host` and `check` phases described by the earlier study.
`host` selects the four declared DSP-affected methods and compares the 35
complete rows with archived dev13 metadata. The inherited five-method helper
therefore returns false for its full-cohort count; the separate result records
the explicit four-method gate and unchanged excluded GUI scope. No individual
assertion or numerical threshold is relaxed.

[Scalar results and exact artifact bindings](../evidence/rolling100/vst3-final-dev14-091.json)
include every preservation row. This follow-up reads synthetic fixtures and
scalar baseline reports only. It performs no private-vocal reads, network or
device access, installation, Git writes, CPU benchmark or default promotion.
It does not establish production readiness, low transformed-feature response,
physical monitoring latency, listening acceptance or ARM performance.
