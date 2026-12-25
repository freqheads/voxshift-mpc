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

Fresh SDK signal, state/Link, member and MPC callback qualification remain
separate gates for this candidate. The previous replay candidate's deadline
failure remains in the [qualification record](INTERLEAVED_PITCH_REPLAY.md).
This experiment has no production-default or hardware-performance admission.

Output buffering, pitch acquisition, transformed response, callback execution
and physical monitoring latency are separate measurements. This change targets
callback work. See [renderer selection](api/renderers.md) and
[runtime integration](RUNTIME_DSP.md).
