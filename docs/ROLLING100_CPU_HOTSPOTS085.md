# Detached CPU efficiency candidates

Worker085 prepared two independent implementation candidates after actual MPC
callback measurements found the rolling renderers too expensive. Neither
candidate was timed in this study. Exact output preservation and a smaller
object establish useful implementation properties, not CPU deadline readiness.

The baseline is the guided stereo core from worker077: core SHA-256
`0f98563c5576017191911d2df8e0501689dd05a86ff75c09b201d55f95d62207`,
guided composition SHA-256
`f8930510c1b776ef73cfa6e2c1f47b15b9dee766832357b4d8a9a81fb9ff8dd5`,
and immutable DSP Lab pin `c9708385e89e8054c9dfe0c6010d3214826f5036`.

## Shared delay-index wrap

`WindowedSincReader::readHistory` calls `DelayLine::read` for every sinc tap.
The delay line computes its second index with `(first + 1) % capacity`, even
though `first` is already in range. The private shared-header candidate uses
`next == capacity ? 0 : next` and retains the original fractional interpolation
expression, finite handling and clamp policy.

At a captured 110 Hz cycle and 48 kHz, the adaptive transform has 1,024 points.
One two-channel capture therefore requests 131,072 history taps before its
FFTs and envelope work. This illustrates why work inside that tap loop matters;
it is not a measured capture count or CPU estimate.

ARM64 Apple Clang disassembly confirms that the candidate removes the `udiv`
instruction from the history-reader tap loop. The unrelated division sites in
crossing acceptance and periodic-reader setup remain. This is static compiler
evidence; elapsed CPU savings require a separate source-bound measurement.

The generic block check compared 1,675,344 reads under each compiler policy,
including float/double, unprepared/prepared/reset state, nine requested
capacities, integer/fractional/clamped/nonfinite delays, two write floors,
signed zero, subnormals, maximum finite values and stored NaN/infinity. All
3,350,688 reads matched bit for bit, including NaN representations.

This mechanism belongs in DSP Lab. The private header copy is an experiment,
not a plugin-local replacement or a change to the immutable installation.

## Duplicated mono rendering lanes

The guided composition supplies `(left,left)` to one lane and `(right,right)`
to the other. Each lane nevertheless resamples, transforms, models and renders
both identical channels. The private specialization parameterizes the number
of render channels, computes one realization per lane, and mirrors its stereo
stems, C1 values and logical diagnostics. The common analyzer and both local
pitch trackers remain unchanged. Model/capture/control cadence, interpolation,
source bandwidth and zero fixed output buffering are preserved.

The guided engine's inline object size changes from 9,411,672 to 7,314,008
bytes: 2,097,664 fewer bytes, about 22.3%. This excludes prepared heap storage
and does not establish a CPU reduction. Existing logical model-update counters
remain stereo diagnostics rather than instrumentation of executed operations.

Before integrating this specialization, the observer-v3 C++ node helper must
accept either engine specialization. Its current `const vox::RealtimeEngine&`
signature cannot accept the new mono lane type. The existing test fault hooks
and heterogeneous pointer lists also need type-generic handling. The historical
two-channel alias's rendering profiles and optional residual-phase policies
need their own preservation checks. These are concrete remaining gates.

## Exact complete-stream checks

A prospective synthetic cohort compared each candidate and their combination
with the original guided engine. Each candidate passed 70 complete runs:
35 cases under production `-O2` and under the same recipe with
`-ffp-contract=off`.

| Gate, per candidate | Exact runs |
| --- | ---: |
| Full stereo output, including startup and tail | 70 / 70 |
| All ten periodic/innovation/wet/dry/output stems | 70 / 70 |
| Aggregate, reference and both lane snapshots, clocks and schedules | 70 / 70 |

The cohort uses 8, 44.1, 48, 96 and 192 kHz; independent 220/330 Hz notes;
antiphase and quarter-cycle phase relationships; left-only/right-only inputs;
both pitch/formant extremes; Robot; and a prospective sequence exercising
Drive, Link, Mix, Quantize, Robot, Bypass, reset and a silent tail. Snapshot
formatting reuses the native adapter's v2 formatter. No gain, phase, polarity,
delay alignment, normalization or output fitting was applied.

These are actual standalone engine executions on this Mac. The mono
specialization has not passed native SDK/VST3 wrapper, GCC, ARM or MPC CPU
qualification. Natural vocal/listening acceptance and transformed-response
limits are separate. Earlier failed hardware deadlines remain unchanged.

## Common pitch analysis

The existing `RealtimeEngine` with `stableEnergyChannel` already provides one
phase-safe common pitch tracker and stereo rendering. Testing that existing
composition with the shared wrap candidate avoids another parallel engine.
Its single shared pitch carrier retains the documented independent-note
limitation. The guided mono specialization preserves a separate path for
independent stereo notes, at the cost of three trackers.

Concrete private patches, source/binary/report hashes, all scalar gates and
the complete diff text are retained in
[the worker085 evidence](../evidence/rolling100/cpu-hotspots085.json).
Local sources, synthetic streams, snapshots and assembly are in
`/private/tmp/voxshift-rolling100-085`. No live runtime source, pin, production
default, plugin installation or private vocal audio changed in this study.
