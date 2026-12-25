# Four-lag pitch replay

This opt-in development build changes the execution order of independent pitch
lag updates. Each lag keeps its original sequence of rounded squared terms,
compensated additions, pair counts and zero clearing. Window length, lag range,
eight-sample batching, first estimate, publication cadence and audio history
remain unchanged. The purpose is to reduce callback compute by overlapping
independent arithmetic chains.

## Build composition and shared API

`VOXSHIFT_RESEARCH_PITCH_BACKEND=5` selects the matching DSP Lab
`NeumaierRollingYin` backend:

```cpp
using Tracker = dsp_lab::runtime::NeumaierRollingYin<
    dsp_lab::runtime::RollingYinBackend::neon4SoATwoSumInterleaved4,
    dsp_lab::runtime::RollingYinLagUpdate::deferred8,
    dsp_lab::runtime::RollingYinStartupLagUpdate::deferred8>;
```

The integration pins shared commit
[`8a2b8359943843c3a99485769f4d340724faedc1`](https://github.com/freqheads/dsp-lab/commit/8a2b8359943843c3a99485769f4d340724faedc1)
(`1.2.0.dev30`), published in [DSP Lab draft #24](https://github.com/freqheads/dsp-lab/pull/24).
The draft depends on the preceding shared development integration in
[DSP Lab #22](https://github.com/freqheads/dsp-lab/pull/22).
It requires runtime
profile 3, common rolling, paired real transforms, cached read sessions and
batched startup 1. Use the complete recorded composition for qualification;
changing only this selector in an unrelated build does not qualify that build.
The published full commit in both requirements files identifies a delivered
integration. An unpublished source checkout is an explicit development input.

On AArch64, `requestedBackend` is 5, `compiledBackend()` reports physical
TwoSum SIMD backend 2, and `requestedReplayOrder` and `compiledReplayOrder()`
report `RollingYinReplayOrder::interleaved4`. Separate high/low/count storage
and the maximum seven pending samples are retained. Contiguous four-lag spans
use two interleaved vector chains; ring seams, startup frontiers and tails
use the established fallback. Other targets report serial replay and require
their own performance qualification.

Existing shared backend numbers 0–4, three-argument template types and their
type identities remain intact. VoxShift's existing selectors keep their
behavior. No host parameter, saved-state field or runtime quality control is
added. Setup and processing retain the existing ownership, allocation and
floating-point contracts described in [runtime integration](RUNTIME_DSP.md).

## Validation scope

The isolated native ARM kernel checks cover direct high/low/count state,
queries, floating-point status, partial batches, tiny windows, wraps, startup,
quiet cancellation, resets, moves and allocation controls. The existing
tracker compatibility suite also checks original type identities. Complete
engine comparisons retain output and eight stems under production-default
and disabled contraction, with stereo cases, control changes, resets and
silence tails.

These checks establish their declared numerical and functional scope.
MPC callback execution, SDK/VST3 integration, complete signal qualification
and production admission are separate gates. The ordinary renderer default
continues to follow [renderer selection](api/renderers.md).

The first API prototype added a fourth template argument. Its compatibility
run correctly rejected changed existing type encodings, so that prototype
was replaced by the appended backend while preserving the failed evidence.
No timing result follows from either smaller dependency chains or assembly
inspection. Added output queue, pitch acquisition, transformed response and
callback execution time remain distinct measurements.
