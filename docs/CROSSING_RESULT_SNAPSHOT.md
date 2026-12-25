# Crossing-result snapshot experiment

`VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT=1` reduces repeated copying in the
rolling adaptive tracker. The default is `0`. The experiment requires runtime
profile 3 and pitch backend 5 with the complete
[four-lag replay composition](INTERLEAVED_PITCH_REPLAY.md).

The crossing helper still receives every analysis sample, before the full-range
tracker. Evidence events, reset and discontinuous clocks synchronize its complete
result, including all eight candidates. Between events, only the two event flags
and sample counter need updating. No analysis history, arithmetic, publication
cadence, audible bandwidth or output queue changes.

This is VoxShift's policy for consuming the pinned DSP Lab result. The shared
helper remains unchanged at commit
`8a2b8359943843c3a99485769f4d340724faedc1`. The optimization adds no members,
processing allocations or reset allocations. It adds no host control or state
field. Reset refreshes the complete cached result before subsequent processing.

## Evidence and limits

The [retained reports and source recipes](../evidence/crossing-snapshot/qualification32/README.md)
record the exact source, compiler and output identities for these checks.

Native checks passed across five sample rates with production and disabled
floating-point contraction and the declared denormal modes. They compare public
tracker results, all candidate slots, estimate curves, reset and directed clock
cases. Complete-engine output and eight stems matched exactly at 44.1 and
48 kHz. The six lifecycle cohorts passed 48 checks covering the existing rates,
callback partitions, automation, reset, tails, nonfinite inputs and allocation
controls. Engine size remains 3,012,384 bytes with alignment 8 on those builds.

Actual Cortex-A55 object inspection confirms that the ordinary path replaces an
unconditional 840-byte copy with updates to the three changing fields. The full
copy remains on guarded paths. Additional guards have a cost; assembly alone
does not establish a CPU improvement or recover a missed deadline.

The candidate-only SDK build passed for native macOS and MPC ARM64 using the
same published shared headers. Its complete metadata dump matches the baseline:
13 parameters and seven programs. That dump does not establish parameter ID
strings or saved-state behavior.

Fresh qualification also passed 80 native and 80 MPC ARM signal captures over
20 declared cases, with exact baseline-to-candidate complete outputs. Native
and actual ARM witnesses preserve output and eight internal stems with both
production and disabled contraction. The native pitch observer's largest
error was 0.243 cents against the unchanged 25-cent limit. These synthetic
checks preserve the tested source's behavior; they do not establish natural
vocal or listening acceptance.

The actual VST3 checks passed all 200 compiled adapter cohorts, 8,624 linked
gestures, 8,192 exact callbacks and 4,276 editor gestures. All six exported-host
methods passed. These checks used the actual SDK32 native oracle and the
published runtime30 headers; the separately pinned tools31 package supplied
capture infrastructure.

## MPC callback result: failed

At 44.1 kHz and 128 frames, the callback deadline is **2.902494 ms**. The first
timed case, a 220 Hz source with Pitch −12 and Formant +12, completed its six
alternating pairs before triggering the declared stop rule:

| Complete-callback wall time | Baseline30 | Snapshot32 |
| --- | ---: | ---: |
| Mean, including startup | 1.053989 ms | 1.036823 ms |
| p99, including startup | 1.185545 ms | 1.187117 ms |
| Maximum, including startup | 4.331665 ms | 4.178827 ms |
| Deadline misses | 5 | **2** |
| Maximum after warmup | 1.278994 ms | 1.285120 ms |

The candidate overruns occurred in callbacks 11 and 12, at 3.891236 and
4.178827 ms. Both also exceeded the budget on the recorded CPU clock. Startup
is part of acceptance, so zero post-warmup misses do not qualify this build.
The other 19 timing cases remain untimed. Neither the small mean difference
nor the lower miss count establishes an accepted CPU improvement.

The outer process exited successfully after stopping and cleaning up; that is
not CPU admission. The failed cohort is retained without a retry. Earlier
fixed-core diagnostics also contain cold overruns, so migration is not an
established cause. The previous replay failure remains in the
[qualification record](INTERLEAVED_PITCH_REPLAY.md). This experiment has no
production-default or hardware-performance admission; Studio remains the
ordinary default. No plugin was installed or MPC application restarted.

Output buffering, pitch acquisition, transformed response, callback execution
and physical monitoring latency are separate measurements. This change targets
callback work. See [renderer selection](api/renderers.md) and
[runtime integration](RUNTIME_DSP.md).
