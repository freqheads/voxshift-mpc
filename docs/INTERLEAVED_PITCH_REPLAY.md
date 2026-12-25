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

The maintained selector-5 SDK build has since passed its complete native
qualification at **44.1 kHz with 128-frame callbacks**: 80 captures across the
20 declared synthetic cases, all 12 stereo pitch checks, all 20 original
reference preservation checks and all 20 selector-4/selector-5 complete-output
byte comparisons. The maximum observed pitch error in the declared pitch
checks was 0.243 cents against the unchanged 25-cent limit. These are
functional and signal-preservation results; the native captures were untimed.

The actual MPC ARM member checks also passed under production and disabled
contraction. Both implementations produced identical complete witness output,
retained the declared layout and made no processing/reset allocations. All
80 ARM signal captures subsequently passed their quality, pitch and complete
output-preservation gates. The local 54-case vocal-preservation suite also
passed its existing policy; this does not establish natural pitch ground truth
or listening acceptance.

The MPC callback screen stopped after the second of 20 declared cases. Each
completed case includes six alternating baseline/candidate pairs and every
cold, warmup and measured callback. Candidate results, including cold callbacks:

| Input and controls | Mean | p99 | Maximum | Deadline misses |
| --- | ---: | ---: | ---: | ---: |
| 220 Hz, Pitch −12 / Formant +12 | 1.031 ms | 1.182 ms | 1.287 ms | 0 |
| 110.5 Hz, Pitch +12 / Formant −12 | 1.263 ms | 1.429 ms | 2.984 ms | 1 |

The deadline is **128/44100 seconds (2.902494 ms)**. The second case's miss
occurred in callback 11 of its first candidate run. The 18 remaining cases
were not timed, and the complete CPU gate did not pass. The renderer therefore
remains opt-in. No failed run was retried or excluded. Execution time is separate
from output buffering, pitch acquisition and transformed-response delay.

The first API prototype added a fourth template argument. Its compatibility
run correctly rejected changed existing type encodings, so that prototype
was replaced by the appended backend while preserving the failed evidence.
No timing result follows from either smaller dependency chains or assembly
inspection. Added output queue, pitch acquisition, transformed response and
callback execution time remain distinct measurements.
