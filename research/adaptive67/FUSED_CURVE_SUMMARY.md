# Possible shared normalized-curve summary

Source review only: no shared code, dependency pin, compiler output or consumer
selection changed. This is independent of the completed aggregate-cache trial.

`AdaptiveVoiceTracker::selectFullCurve()` scans the supported normalized lags
for finiteness and their minimum, then scans again to apply VoxShift's trough,
confidence and near-minimum policy. At 44.1 kHz the first pass reads lags 45–678:
634 values per eligible publication, usually four or five publications per
128-frame callback after readiness.

DSP Lab's `BlockedRollingYin8` already visits and validates normalized values
while producing the published curve. An optional generic summary could collect
the finite minimum over exactly the requested selection bounds during that
existing normalization pass. This could remove the consumer's repeated loads
and checks. Minimum comparisons would move into normalization; their work does
not disappear. CPU benefit is unmeasured.

Neither the frozen runtime58 headers nor tools316 expose that summary. The
existing confidence early return and sliding trough-triplet loop are already
implemented; repeating Budget36 investigators 023/030 adds no optimization.

Any implementation belongs in DSP Lab. Its API needs exact lag bounds,
finite/available status, minimum and estimate source clock. It must preserve:

- The normalization prefix starting at lag 1 and the existing expressions and
  arithmetic order. Only `first…last` contributes to the minimum; interpolation
  neighbors `first−1` and `last+1` stay outside it.
- Original ordered-minimum tie/signed-zero behavior, valid silent all-ones
  curves, rejected/invalid curves and held publication clocks between updates.
- Reset, invalid-input, transactional prepare, move and swap semantics. A
  summary describes the last published curve, not current per-sample time.

VoxShift must keep its RMS guard, confidence threshold, trough ranking and
confirmation rules. A lazy getter that performs the same scan only relocates
the work. Before integration, compare complete curves/results and consumer
output exactly under both FP policies and relevant compilers, then measure
complete callback cost. Shared publication and an explicit immutable consumer
pin are required for a production integration.
