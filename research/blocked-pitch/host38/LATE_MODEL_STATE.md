# Late-analysis state review

Source review only; no new correction, benchmark or passing result.

The retained `source-time01` run confirms first model activation at sample 1412
for synchronous processing and its same-source-sample oracle, versus 1537 for
actual asynchronous delivery. The oracle reproduces complete output exactly;
the asynchronous run fails the unchanged quality observer. That experiment did
not implement late phase or full-state catch-up. Do not present its oracle as
a new repair, or claim every possible catch-up policy was experimentally tried.

The 125 already-emitted samples cannot be repaired later. The retained reports
do not isolate their hypothetical residual after a future correction, so they
provide no onset-only passing result. The actual observer includes peak error
at most 0.005 FS, whole-case NRMS at most 0.0031623, residual RMS at most
0.00031623 FS, level difference at most 0.05 dB, active 10-ms NRMS at most 0.01,
active-window envelope difference at most 0.1 dB, adjacent-residual peak at most
0.005 FS and active-window adjacent-residual RMS at most 0.0005 FS, plus spectral,
DC, quiet, dropout and coverage checks. Localizing an error waives none of them.

The changed state extends beyond an oscillator phase:

- Pitch initialization/smoothing, update clocks and evidence eligibility.
- Integrated input/output phases under the actual past frequency, controls,
  Quantize/Robot behavior, caps and intervening observations.
- Model capture timestamps, source/target tables, offsets, selected generations
  and blend progress.
- Voiced weight, per-channel reference/correlation/model gain and DC history.

Advancing phase by `age * latest_frequency` does not reconstruct that trajectory
or restore the other state. Exact catch-up would require a prior checkpoint and
the intervening input/control/evidence sequence, followed by its missed updates.
Such replay can contain sinc reads, table generation and FFT work in addition
to per-sample processing. Its callback cost is unmeasured; a fixed replay cap or
spread schedule can itself change preservation semantics.

A future bounded correction would need new, prospective quality and CPU tests,
including the irreparable emitted prefix and all original cases. Neither this
review nor the unchanged failed asynchronous run qualifies that correction.
The current Host38 package and ordinary source defaults are unchanged.
