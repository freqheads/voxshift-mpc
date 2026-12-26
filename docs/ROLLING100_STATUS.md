# Rolling renderer campaign status

## Latest follow-up

The [100-investigator adaptive CPU follow-up](ROLLING_BUDGET36.md) integrates
exact-output resolver and silent-history optimizations with published DSP Lab
dev36. Its five-version MPC pilot completes all 20 own-output pairs, but no
version passes zero misses plus 20% maximum-cost headroom. CPU placement is a
significant confound; the separate analysis-thread component has its own
coverage and evidence-age limits. Native, ARM, VST3 and adapter checks do not
replace full callback, response or listening admission. Studio stays the default.

The completed [practical lifecycle diagnostic](ROLLING_PRACTICAL35.md) covers
15 scenarios per build with every startup callback included. All 30 complete
ARM output/control/FP comparisons pass against their own oracles, but the
blocked candidate records 1,275 wall-cost misses in 75,817 paced SDK callbacks,
including misses during uninterrupted processing after the initial 242-callback
comparison window. These are standalone SDK measurements, not measured MPC
audio underruns. An ARM64 listening trial is installed on NVMe with all 535
files verified; user-assisted audible and actual-app acceptance remain pending.
Studio remains the ordinary default and rolling is not promoted.

The optional [blocked tracker](BLOCKED_PITCH_BACKEND.md) now has a published
dev32 dependency, native/ARM builds and passing native member checks. Its full
80-capture native signal cohort, independent audit, ARM member study and VST3
format checks pass. Local vocal preservation passes all 54 comparisons and 108
own-replay pairs. All 80 MPC signal preflights also pass, but callback timing
fails on the first case: five warmup misses, maximum 5.430950 ms, leaving 19
cases untimed. The 90-case native response diagnostic completes; cold-note tag
confirmation remains above 5 ms and one 44.1 kHz cold case is unconfirmed.
Grouping updates does not shorten pitch acquisition. This tracker is rejected
for default promotion; Studio remains the default.

The [crossing-snapshot study](CROSSING_RESULT_SNAPSHOT.md) uses published DSP Lab
dev30 for compiled DSP and separately verified tools31 for capture. Its 80
native and 80 MPC ARM signal captures, member witnesses and VST3 checks pass.
CPU admission fails: two startup callbacks exceed the 2.902494 ms deadline at
44.1 kHz/128 frames, with a 4.178827 ms maximum. The prospective stop leaves
19 timing cases untimed. Full output preservation does not establish final
sound, response or listening acceptance. Studio remains the default; no rolling
installation or promotion occurred.

## Original 100-worker baseline

All 100 initial worker assignments are complete. That candidate uses
DSP Lab `9f0ef1e3e25f8ff4f285fbb8b0792a1737a77644` (`1.2.0.dev14`).
At that baseline checkpoint, Studio remained the ordinary build and installed
MPC plugin, and no rolling promotion or installation had occurred. The later
practical trial above is a separate experimental ARM64 installation.

## Available builds

`--renderer rolling` uses one phase-safe pitch-analysis feed and retains stereo
audible output. It targets a stereo recording of one voice. Independent notes
in the two channels remain outside that contract; the original failed test is
retained as false. `rolling-independent` uses guided per-channel rendering.
Both are explicit experimental builds with zero fixed output queue. See
[renderer selection](api/renderers.md).

## Verified on the maintained candidate

- Combined shared-kernel preservation: 70 complete synthetic cases remain
  exact, including stems and diagnostic snapshots. DSP Lab's suite passes
  165 tests with six skips; wheel and CMake installation checks pass.
- Actual native vocals: 24 renders from eight local development recordings
  match their retained earlier outputs byte-for-byte. Neutral signal onset
  remains aligned. Audio and recording fingerprints stay on the Mac.
- Actual native/VST3: 35 complete outputs match each other and the earlier
  revision; four DSP-affected exported host methods and compiled adapter audio,
  state and Link checks pass. The unchanged GUI retains its earlier evidence.
- Compiled native hardening: 224,236 SDK callbacks observe no C++ allocation
  calls in the measured scopes; allocation positive controls pass. State,
  Link, direct-path alignment and meter publication checks pass. ARM32 builds
  but has not executed on the device; the MPC tests use ARM64.

The exact cohorts, source identities and limits are in
[shared integration](ROLLING100_SHARED_HISTORY097.md),
[native vocals](ROLLING100_COMMON_VOCALS092_DEV14.md),
[VST3 validation](ROLLING100_VST3_FINAL_DEV14.md) and
[native hardening](ROLLING100_NATIVE_HARDENING100.md).

## Production blockers

The latest actual MPC standalone-host test averages **4.127 ms** per 128-frame
callback at 48 kHz, against a **2.667 ms** deadline. There are 1,424 deadline
exceedances among 2,048 callbacks, with a 5.649 ms maximum. Every timed output
and complete terminal state matches its own untimed preflight. The earlier
6.151 ms result is a separate study, not a paired percentage attribution.
See [MPC timing](ROLLING100_MPC_CPU_SMOKE.md) and its
[latest scalar evidence](../evidence/rolling100/cpu-common-history-root001.json).

Zero queued output samples does not establish immediate pitch acquisition,
transformed response or physical monitoring latency. The earlier guided
dynamic study retains cold/note feature confirmations of 11–60 ms; it does not
qualify a universal sub-5 ms response for the current common renderer.
Natural-vocal pitch and listening acceptance remain separate from finite
output, preservation and synthetic functional checks. Raw peaks above 1 FS
and failed/inconclusive cases remain in the reports without normalization or
a hidden limiter.

The [local listening packet](ROLLING100_LISTENING098.md) contains the eight
recordings at three settings. It records its original dev13 render provenance;
the dev14 preservation study verifies those complete raw outputs are unchanged.
No listener verdict has been collected in the published evidence.

## Further work

Two source-bound follow-ups investigate exact ARM64 paired-lag SIMD and shared
stereo resampling work. Their single-workload prototype study uses explicit
base-dev14 source overlays and a private SDK include-order patch. All variants
match the original audio and state before timing; the combined prototype still
averages 3.762 ms and misses 1,424 of 2,048 deadlines. Cross-candidate timings
are descriptive rather than paired speedup evidence. These patches are not
part of the maintained runtime or defaults. The short analysis-decimation study is
[rejected](ROLLING100_ANALYSIS_DECIMATION096.md), including an observed octave
error. It is not part of the plugin.

Keep production promotion separate from draft publication. Require actual
callback headroom, final format/state checks and listening review before
changing the default; any device restart also needs current saved-project
confirmation. The [maintained skill](../SKILL.md) routes usage and development.
