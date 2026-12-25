# Optional render FFT plan policies

This is the historical dev28 study. Both policies failed qualification and
were removed from the current consumer and shared dev29 pin. The flags, APIs
and test filenames below describe the immutable
[dev28 consumer snapshot](https://github.com/freqheads/voxshift-mpc/tree/d30195e499e843f816aba2f721e18a1a74b5959f)
and its original shared dependency. Use the [current runtime guide](RUNTIME_DSP.md)
for present build choices; retain the [failed results](../evidence/render-fft-runs/REPORT.md)
when comparing future candidates.

Two separate opt-ins default to0:

| Flag | Adaptive render plan | Suspended shared counters |
| --- | --- | --- |
| `VOXSHIFT_RESEARCH_FINITE_RENDER_FFT=1` | `FinitePreparedRadix2FFT<8192,double>` | `finiteRuns`, `fallbackRuns`, `rejectedCalls` |
| `VOXSHIFT_RESEARCH_RENDER_FFT_BANK=1` | `PreparedRadix2FFTBank<64,8192,double>` | `runsBySize` in ascending64..8192 order, `rejectedCalls` |

Enabling both is rejected until separately qualified. The [prospective policy](validation/render-fft-trial-policy.json) freezes distinct `finite_only` and `bank_only` rows. Each retains all27 prior full26 definitions, backend2/startup1, plus explicit values for both new flags: exactly one1 and one0. No other research option is enabled implicitly.

Only `CycleTransformPolicy`'s adaptive plan type and its exact paired-plan type change. The default branch retains the literal original prepared member and paired calls. The ordinary fixed `Radix2FFT`, size selection, common2048/N scaling, pair ratio, fallback call order and caller arguments stay unchanged. Pitch tracking, histories, cadence, analysis filters, routing, gain, controls, state, programs and UI are untouched. This is render-plan research, not another pitch algorithm.

## Shared boundary and setup

Finite mode includes `<dsp_lab/runtime_finite_prepared_fft.hpp>`. Its checked arithmetic selection, nonmutating decline and original prepared fallback remain wholly shared. Bank mode includes `<dsp_lab/runtime_prepared_fft_bank.hpp>`. It reuses ordinary shared FFT arithmetic/tables through a bank of actual logical-size plans prepared outside processing. It exposes no finite/fallback traits. The consumer copies neither butterflies, guard logic nor table-generation mechanisms.

Both opt-ins pass their selected `AdaptivePlan` to `PairedRealFFT<8192,double,AdaptivePlan>`. Existing setup still calls `prepare(8192)` outside processing. Shared bank setup prepares the supported children; transforms select their logical-size plan through the shared prefix API. Fixed-mode calls stay on the original fixed FFT and do not count as adaptive-plan runs.

Compilation requires common rolling, profile3, paired renderFFT1, cached session1 and the narrow first-trial backend2/startup1 composition. Invalid flag values, both enabled, and unsafe FP assumptions reject. Preserve production SDK O2, Cortex-A55 ISA, existing contraction and scoped FZ behavior; do not combine this comparison with fast-math, LTO, PGO or a tuning change.

Both requirements select published shared dev28, commit `6fd999b8fa89183fc27d8815918e4b2e60a3b5ca`; a fresh noneditable Git installation verified all61 headers. The linked prospective policy retains its original `PENDING_IMMUTABLE_PIN28` text as a frozen prerequisite. Each executable study has a separate final binding to the published commit and keeps pre/post hashes of the proposal. That binding changes no definitions, input, threshold, source14, history or cadence. A skipped test against older headers is not qualification.

For an explicit isolated SDK trial, read the selected policy row's complete `compile_definitions` and pass its `-Dname=value` tokens through existing `dsp_lab.cpp.run_mpc_build(..., extra_flags=...)`. Keep the original release optimization/target arguments and fresh owned build/dependency/cache paths. Do not append an optimization override, infer flags from a UI/build alias, or combine the two rows. Root owns the actual build receipt, immutable shared binding and executions.

## Truthful suspended statistics

Under finite mode, `CycleTransformPolicy::suspendedFiniteRenderFftStatistics()` returns its actual shared adaptive finite-plan statistics by value. Under bank mode, `suspendedRenderFftBankStatistics()` returns the shared bank's actual per-size run counters by value. `RealtimeEngine` forwards the corresponding snapshot. Off mode exposes neither getter. All access must be suspended and serialized with processing/setup/reset.

There is no per-sample observer, logging, I/O or separate consumer counter structure. The shared plan owns its real counters, so an opt-in can change the owning engine size; record that truthfully. Shared preparation clears its counters; ordinary engine reset retains the prepared plan/counters. The getters do not describe the unchanged fixed FFT or pretend that bank runs are finite/fallback events.

## Prepared source checks

`tests/test_render_fft_policies.py` prepares poison-header checks for default/explicit off isolation, exact shared plan/getter type checks for each mode, and rejection of unsupported/mutually enabled compositions. It follows existing CXX/CXXFLAGS and DSP Lab include discovery without hardcoded SDK headers.

`tests/render_fft_policy_probe.cpp` reuses the existing lifecycle allocation interception. Each declared rich220 actual-engine route must build model/target tables and emit finite output. Finite mode additionally requires actual engine `finiteRuns>0`; bank mode requires actual engine `runsBySize` sum>0. Counter getters are read after processing, with no fabricated off-mode observations.

A separate direct consumer-policy witness supplies one huge finite coefficient at N64. Finite mode must record an actual shared fallback and finite original-route output. Bank mode must record exactly one actual N64 run, with no finite/fallback claim. Both require zero C++ allocation/free during transform processing and reset. This direct plan witness does not assert an audio-domain engine fallback.

Each policy's functional comparison retains its own original-plan reference output. Cross-output equality is descriptive at this stage. These checks do not replace original20 unfitted scalar/local/band/quiet-HF/applicable harmonic checks,12 independent pitch gates, all60 preflights/OWN identities or the exact old17→fresh-reference bridge. The complete cold44100/128 six-pair timing cohort retains inclusive misses, mean≤2ms/p99≤2.4ms and the original prospective stop. Natural54, response, stereo/automation/state, listening and physical monitoring remain separate requirements.

Both trials completed native/ARM builds, actual usage/allocation checks and all60 native/all60 MPC preflights. The complete callback screens failed: finite retained3 cold misses with5.260030ms worst wall time; bank retained7 with5.690842ms. Each stopped after2 six-pair cases, leaving18 untimed. Shared Linux default-contraction strict-bit tests also failed. These candidates remain rejected for promotion; [the complete report](../evidence/render-fft-runs/REPORT.md) preserves source, failed outcomes and all limits. Source/default compatibility, sound quality and callback admission remain separate claims.
