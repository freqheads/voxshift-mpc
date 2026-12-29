# Source review: captured clocks and phase at representation changes

A target carrier tied to each captured generation would remove one remaining
rate mismatch in Capture50 + Source51, under the stationary, uncapped conditions
below. It would not by itself make the phases of successive generations agree
at birth. The existing C1 policies do not match old harmonic 1 to new harmonic 2.
This is a source analysis only, not an implementation or a request to run a new
experiment.

For the controlled physical 220 Hz input at Pitch −12, both representations can
produce the intended physical 110 Hz output:

| Captured cycle rate | Occupied source bin | Target cycle rate | Physical output |
| --- | ---: | ---: | ---: |
| 220 Hz | 1 | 110 Hz | 1 × 110 = 110 Hz |
| 110 Hz | 2 | 55 Hz | 2 × 55 = 110 Hz |

This requires an actual coherent integer-subharmonic representation, not merely
an internal frequency label. Nonstationary or incorrectly captured material can
still produce the wrong signal. Tracker frequency alone therefore cannot decide
the rendered octave in this witness. Existing wrong-note, ambiguity, signal and
listening failures remain failures under their original objectives; nothing here
waives them or supplies natural-vocal F0 ground truth.

Capture50 changes the raw cycle grid and stored `generation.sourceHz` together.
Source51 reads that table with its own captured-rate source carrier. Its target
reads still use global `outputPhase_`, whose derivative follows live smoothed
`hz_`: see [capture origin, line 954](source-clock51-consumer01/src/LowLatencyVoiceEngine.h#L954),
[carrier advance, line 1844](source-clock51-consumer01/src/LowLatencyVoiceEngine.h#L1844)
and [target reads, line 1925](source-clock51-consumer01/src/LowLatencyVoiceEngine.h#L1925).
An occupied bin `m` then plays at `m * P * liveHz`, while its intended captured
rate is `m * P * capturedHz`. A captured-rate target carrier would correct that
slope when those rates differ, provided the output cap is inactive and the
captured component is valid. It would not resolve all target coupling: both
target builders still use `h * P * hz_` for Nyquist, at lines 722 and 821, while
envelope/target interpretation also needs its existing functional checks.

Target49 is not a test of that combined state. It derives from old geometry and
retains the global source predictor. It anchors a newborn target carrier to
global `O(c)` and thereafter advances by `P * capturedHz / Fs`
([birth, line 1100](target-clock49-consumer01/src/LowLatencyVoiceEngine.h#L1100),
[advance, line 1711](target-clock49-consumer01/src/LowLatencyVoiceEngine.h#L1711)).
Its [retained result](../../../evidence/blocked-pitch/dropout42/target-clock49-audit01/FINDINGS.md)
passed preservation guards but left the excursion: wet peak 0.428896457 →
0.421709478, only 1.67569% lower; the protected gain excursion remained. This
neither qualifies Target49 nor establishes the result of corrected raw geometry
with both captured clocks. Source51's strong controlled improvement likewise
did not carry over to the [natural cases](../../../evidence/blocked-pitch/dropout42/natural51-analysis01/FINDINGS.md).

Correct slope leaves an origin problem. With phase flags false, the existing
source offset is `offset = (c - start) * capturedHz - I(c)` modulo one. A target
carrier born at `O(c)` reads `O(c) + offset`. For a stationary component in bin
`m`, its physical phase at birth consequently contains `m * (O(c) - I(c))` in
addition to the captured source phase. Changing representation from bin 1 to
bin 2 changes that factor. A correct subsequent frequency does not force the
new component to meet the already audible old component at the same phase.
Repeated global anchoring can therefore retain a birth-phase discontinuity.
This is a conditional coordinate argument, not a measured cause of every peak.

The existing phase policy cannot supply the missing correspondence:

- Source metadata stores only `model.spectrum[1]`
  ([Source51 line 1139](source-clock51-consumer01/src/LowLatencyVoiceEngine.h#L1139));
  target metadata stores only `h == 1` (lines 751 and 850).
  [CyclePhasePolicy::align](../../../plugins/VoxShift/src/CyclePhasePolicy.h#L82)
  correlates those C1 values across channels. It has no cross-bin physical-frequency
  matching or dominant-harmonic mapping.
- In an ideal 110 Hz / bin-2 representation of a 220 Hz sine, C1 is absent.
  Its [reliability test](../../../plugins/VoxShift/src/CyclePhasePolicy.h#L138)
  must remain unqualified; it does not infer bin-2 phase from `arg(0)`. Matching
  a lone bin 2 leaves a half-cycle ambiguity in the table origin. Those origins
  are equivalent for an entirely even-harmonic table, but do not determine a
  common origin for other components. A weak C1 from leakage is not proof of
  the required physical correspondence.
- The existing audible-C1 composition includes offsets and blend weights but
  has no per-generation carrier argument
  ([line 63](../../../plugins/VoxShift/src/CyclePhasePolicy.h#L63)). Its common
  carrier can be factored out in the established path. Independently clocked
  generations would not automatically preserve that assumption. Target49 and
  Source51 explicitly require both phase flags false; the policies are not
  already integrated into those experiments.

[CycleResidualPhasePolicy](../../../plugins/VoxShift/src/CycleResidualPhasePolicy.h#L123)
also depends on reliable consecutive source C1. It cannot bridge this missing-C1
case or certify an unknown phase turn. Its reseed/fallback semantics explicitly
leave lost intervals unqualified. The [retained phase study](../../../docs/ROLLING100_SOURCE_PHASE.md)
also keeps its failed quality gates: P2 vibrato error 0.07399 cycles against
0.012, maximum step 0.08053 against 0.06, and the 44.1 kHz endpoint miss
2.64038e-8 against 2e-8. Functional phase accounting did not make those passes.

The unresolved questions are therefore separate: captured-rate playback,
physical-component correspondence, and the phase origin at generation birth.
No existing result justifies merging those claims, enabling a failed phase
policy, normalizing a burst away or promoting a combined renderer. This review
read source and retained scalar reports only; it ran no compiler, test, metric,
renderer, media, browser or device operation.
