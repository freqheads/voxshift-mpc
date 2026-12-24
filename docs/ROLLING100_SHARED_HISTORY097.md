# Shared checked history and rolling tracker integration

Worker097 integrates the checked integral history cursor from094 and the
lag-prefix tracker update from090 into DSP Lab development version14. The
source base is published dev13; this record does not publish a pin or change
a VoxShift default.

The cursor validates integer-age support and borrows existing history while
preserving legacy interpolation, including nonfinite and signed-zero behavior.
The sinc reader uses it only for matching actual/declared capacities, retaining
the fractional fallback otherwise. The tracker keeps its compensated rounded
newest-add then oldest-remove sequence. Neither block changes sample rate,
precision, model cadence or output buffering.

The prospectively frozen combined study passes all70 complete consumer cases
across8/44.1/48/96/192kHz under production and contraction-off settings. Complete
outputs, all10stems, aggregate/reference/both-lane snapshots, capture/guidance
schedules and object size match the archived085 baselines exactly. Those
baselines were not rendered again.

The shared suite passes165tests with6skips (159executedpasses). Focused cursor
regressions run in the existing resampling/noallocation program. Wheel/sdist
resources, a fresh offline wheel installation and a CMake prefix each retain
all32runtime headers exactly. Installed functional contracts and the packaged
public API example pass. Ordinary DelayLine<int> usage remains valid; the new
cursor requires a floating sample type.

No CPU timing, native SDK/VST3/MPC execution or vocal/listening acceptance is
claimed here. Root still needs a published immutable pin, fresh Git install and
actual complete-consumer/device checks before any promotion.

[Scalar evidence](../evidence/rolling100/shared-history097.json) records the
bindings. Shared source/API documentation and validation are maintained in
DSP Lab `docs/RUNTIME_DSP.md` and
`docs/validation/history-tracker-integration.json`. Local detailed artifacts
remain under `/private/tmp/voxshift-rolling100-097`.
