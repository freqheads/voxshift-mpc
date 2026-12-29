# Adaptive evidence cache: completed evidence

The optional aggregate evidence cache preserves the declared tracker and signal
outputs. Its CPU benefit remains inconclusive, so
`VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE` stays **default off**.

The cache avoids rebuilding unchanged VoxShift evidence metadata between
detector publications and candidate expiry. Both detectors still consume every
sample. The original thresholds, selected pitch, confirmation rule, evidence
ages, expiry boundary and public `updated` predicate remain unchanged. No queue,
thread, control, saved-state field or fixed audio delay was added.

The [consolidated verification](verification.json) binds the exact source,
plans, results, failed attempts and independently checked cleanup. The frozen
candidate header is `6caeaece5e89748e851f4841f8a81d5ae9444ec901de90939d476cc74475be5e`;
its pre-edit baseline is `a049ffc11f0df3211e02a2f65f31b8915202a0562f218420a95a7c8a8c1d49cf`.
The exact [baseline-to-candidate patch](aggregate-cache.patch) is retained.
The experiments use the existing 32-flag rolling composition, runtime
`58b0d3df78611089b80d910fad3a3295360c69d2` and DSP Lab tools
`3160e600016fb92effabd4c3dd222598dac817c8` without changing installed pins.

## Signal preservation

| Scope | Completed result |
| --- | --- |
| Focused native synthetic | 12 exact comparison pairs, 24 compiled executions, 202 checks, zero failures. |
| Tracker fields and curves | All complete 186,742,128-byte streams match for literal-to-OFF and OFF-to-ON comparisons under both contraction policies and tracker flush-to-zero off/on. Serialization names each field and includes every normalized curve value; no struct padding is compared. |
| Engine signals and state | Fourteen scenario/rate/partition cases per execution preserve complete PCM and explicit observation/stem/phase hashes through automation, reset, reprepare, nonfinite containment and null routes. All forty fixed-signal witness cases have positive confirmed/modelled sample counts. |
| Natural vocal bridge | 12 builds, 24 captures, 80 checks, zero failures. Two complete existing development vocals at 44.1 kHz / 128 frames retain exact complete PCM, all 169 observer fields and raw model-table bytes within each contraction policy. |

The focused injected expiry controls observe 198 cache-eligible frames and four
expiry refreshes per enabled execution. These are deliberate policy seams, not
natural-vocal cache-hit rates or evidence of earlier pitch acquisition. The
natural bridge uses the same normalized controls and complete input timelines
for literal, disabled and enabled roles. No gain, timing, polarity or phase
fitting, normalization or numeric tolerance was introduced.

See the [focused summary](run01/summary.json) and
[natural summary](../blocked-pitch/dropout42/evidence-cache66-natural-run02/summary.json).

## CPU observations under concurrent host work

The single executed timing cohort is explicitly `EXPLORATORY_SHARED_HOST`:
other user-authorized local work continued, without a quiet interval or a
controlled competing load. The exact root START receipt requires
`local_mac_quiet:false` and the declared concurrent-host context. Ratios are
descriptive and confounded; they cannot establish a causal optimization gain.

Eight fixed cells combine tracker-only or complete stereo `RealtimeEngine`,
stable or changing-pitch/harmonic/noise input, and cold or warm internal state.
Cold starts with freshly prepared analysis/model state and retains the first
callback; it does not mean a cold OS or CPU cache. Warm processes 256 unmeasured
chronological callbacks before the 256 measured callbacks, with no reset.
Preparation and allocation remain outside the timed loop. Each cell has three
alternating A/B or B/A pairs: **48 captures and 12,288 measured callbacks**,
completed once in 46.54 seconds. Every callback has 128 frames at 44.1 kHz.

Positive percentages mean lower candidate process CPU. These are median
paired observations, not causal speedups:

| Context | Cold stable | Cold changing | Warm stable | Warm changing |
| --- | ---: | ---: | ---: | ---: |
| Tracker | −2.60% | +1.63% | +10.03% | +5.94% |
| Complete engine | +9.80% | +1.52% | −0.89% | −1.63% |

| Raw callback observation | Reference | Candidate |
| --- | ---: | ---: |
| Callbacks retained | 6,144 | 6,144 |
| Wall execution-cost misses | 7 | 12 |
| Process-CPU cost misses | 0 | 0 |
| Scheduled-finish misses | 124 | 172 |
| Arrival-deadline misses | 43 | 91 |

Costs use the fixed `128 / 44100` period and retain every startup callback and
outlier. Scheduled finishes also include late release/scheduling exposure;
these are standalone synthetic host observations, not installed MPC audio
dropout counts. The audit rederived all counts and all eight paired medians
from the complete raw records. Paced batch wall time includes sleep and is not
a processing-throughput measurement.

Both actual binaries first pass the same untimed output oracle for every cell.
Every timed capture reproduces its cell's oracle, has positive tracker evidence
or measured engine model updates/wet correction, and passes recorded safety
checks. This timing probe uses the OS process-startup FP environment with RNE
checked before/after; denormal modes are neither enforced nor observed. It
does not qualify the production FP environment. Read-only process-basename/CPU
snapshots provide context only, without changing priority or affinity.

The [timing summary](../blocked-pitch/dropout42/metadata-cache67-performance-run03/summary.json)
and [raw result](../blocked-pitch/dropout42/metadata-cache67-performance-run03/result.json)
retain all fixed observations. The mixed results and uncontrolled host preclude
default enablement, a zero-miss claim or extrapolation to MPC.

## Retained failures and preparation attempts

The first natural bridge remains failed/incomplete after 13 captures and
41 checks. Its disabled-contraction **literal baseline** hit a metadata gate:
the accepted gain differed from the production-policy expectation by one
Float32 ULP, although normalized controls matched. The
[diagnosis](../blocked-pitch/dropout42/evidence-cache66-natural-run01/fp-control-diagnosis.json)
and original failed result remain unchanged. A separately reviewed plan binds
exact same-policy literal control metadata; it changes no audio/control samples
and retains exact PCM/trace/table equality. Its complete 24-capture result
supplements the earlier failure rather than replacing it.

Two prepared performance attempts also remain recorded. Each finished two
builds and sixteen untimed oracle executions, then stopped while idle, without
a START receipt or timed capture. The first stopped for stronger nonvacuity,
FP-scope and compiler checks. The second stopped when a coordinated quiet
window was unavailable. The shared-host plan was declared before the first
timed capture; no completed timing observation was retried or discarded.

Closure receipts are [prepared attempt 01](../blocked-pitch/dropout42/metadata-cache67-performance-run01/pre-timing-review-abort.json)
and [prepared attempt 02](../blocked-pitch/dropout42/metadata-cache67-performance-run02/quiet-window-cancelled.json).

## Cleanup and release boundary

The audit independently confirms thirteen distinct scratch directories are
absent, supported by fifteen cleanup records, including failed and interrupted
attempts. Shared
DSP Lab contexts removed disposable binaries, raw arrays/audio, dense traces,
model-table dumps and compiler copies. Maintained recipes, frozen sources,
plans, scalar/hash records and raw callback timing rows remain. User originals
and unrelated listening/release material were preserved.

This phase adds no installation, restart, pin/default promotion or device
measurement. It establishes neither MPC wrapper/project admission nor an
audible pulsing repair. The cache intentionally preserves the existing pitch
selection, including its unresolved confirmation-gap behavior.
