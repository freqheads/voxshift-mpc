# Rolling tracker loop study

Worker090 prepared one private, behavior-preserving `RollingYin` candidate.
It passes the declared exact tracker and complete-renderer checks. CPU savings
have **not** been measured, and the candidate is not integrated or promoted.

The shared baseline is DSP Lab commit
`c9708385e89e8054c9dfe0c6010d3214826f5036`. The private patch partitions the lag
updates into two prefixes: lags with both a newest and an oldest pair, followed
by lags with only a newest pair. Lags beyond these prefixes have never received
a pair since preparation/reset and already contain cleared state. The oldest
input sample is also read once rather than once per removable lag.

Each lag still adds its rounded newest square before removing its rounded
oldest square. The compensated `Sum::add` expressions, intentional volatile
squared-term rounding, zero-pair clearing, detector settings, update cadence,
history, reset, move, invalid-input policy and class state remain unchanged.
This study did not change either live DSP Lab headers or live plugin DSP.

## Exact checks

The finite cohort and source bindings were frozen before execution. No delay,
gain, phase, polarity, normalization or acceptance tolerance was fitted.

| Check | Result |
| --- | --- |
| Existing tracker contract groups | Eight groups under production, off and fast contraction: 24 executions pass |
| Tracker differential cohort | 30 configurations per contraction policy; exact serialized public fields and complete difference/CMNDF snapshots |
| Differential coverage per policy | 185,494 streamed pushes, 742 complete curve snapshots, plus 30 unprepared push checks |
| Full guided renderer | 70/70 cases exact under production/off contraction at 8/44.1/48/96/192 kHz |
| Full renderer comparison | Complete output, all ten stems, all aggregate/reference/lane snapshots and object size exact |
| Source postchecks | Immutable header tree, frozen consumer source, probe, candidate and patch bindings pass |

The component cohort varies window length and cadence and includes startup,
silence, harmonic/noise signals, note changes, resets, move ownership, NaN and
square-unsafe input. The existing contracts separately check the mathematical
batch oracle, long cancellation/drift and allocation behavior.

The complete renderer uses Worker085's frozen 35-case synthetic cohort at five
rates, including independent notes, phase/antiphase, one-sided inputs, modes,
Drive, Mix, Link, Bypass, reset and tails. Its archived baseline outputs were
reused without rerendering. The candidate was rendered once per case and
compiler policy. These are standalone compiled-core checks, not SDK/VST3 host
or installed-MPC tests.

## ARM assembly and limits

Apple Clang's native ARM64 loop-vectorizer remarks explicitly report that the
two lag loops were **not vectorized**, citing conditional zero-count clearing
and calls. The intentional volatile squared-term materialization remains in
place; the remarks do not establish that it is the sole vectorization blocker.
No SIMD gain or CPU reduction is claimed from removing source-level branches.

Root should first measure the common-tracker profile with the separately
prepared shared delay-wrap optimization. If further optimization is needed,
this candidate is ready for a separately frozen whole-callback timing study.
Any promotion still needs shared packaging and an immutable pin, complete
consumer checks and applicable hardware validation. No vocals, network,
device access, timing window, installation or default change occurred here.

[Scalar evidence and complete private patch](../evidence/rolling100/tracker-efficiency090.json)
record the exact source, build, input and report identities. All detailed
artifacts remain under `/private/tmp/voxshift-rolling100-090`.
