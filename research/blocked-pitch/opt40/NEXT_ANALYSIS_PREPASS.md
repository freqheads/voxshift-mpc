# Same-callback analysis prepass: unmeasured follow-up

Source/design proposal only. This is not implemented, measured or qualified and
is not a replacement for Opt40's declared timing grid.

The rolling engine currently interleaves the full-range tracker, crossings,
model FFT/capture and synthesis for each sample. Large model work can evict the
tracker's history/lag arrays from small CPU caches. A bounded follow-up could
run analysis for the existing host callback first, save detached per-sample
analysis results, then render those same samples in their original order.
There would be no additional output queue or callback of playout delay.

This would preserve the estimator's source-sample update schedule; it would not
replace rolling estimates with one block estimate or change the 128-frame host
buffer. The callback already receives those input frames together. Any benefit
would come from locality/compiler context, not reduced pitch history, later
evidence adoption or a faster note-acquisition claim.

Before implementing, trace every analysis input/state dependency. The staged
row must preserve precisely the values read by the renderer: full-range
readiness and selected estimate, update flag, source/evidence clocks, confidence,
provisional/confirmed/conflict state and crossing diagnostics. The tracker and
its histories must remain exclusively owned. No model/gain/output state may
feed analysis implicitly. Invalid input, reset/discontinuity and API observers
must retain their exact timing semantics.

Capture accepted controls at the existing SDK boundary. Do not sample mutable
UI controls twice or reorder state resets, transport events or reconfiguration.
Copy incoming samples before overwriting supported in-place buffers. Prepare
bounded staging storage outside processing; unsupported block sizes need an
explicit literal sequential fallback, not allocation, truncation or padding.
Keep ordinary Studio and guided/hybrid paths unchanged until independently
qualified.

Reordering floating-point work requires the same rounding/denormal policy and
an explicit exception/errno contract. Do not infer exactness from mathematical
independence: changed inlining/register context has previously changed complete
consumer output. Require the original complete per-sample tracker/curve and
engine/stem/observer streams, actual native automation/reset/state/aliasing
checks, full 17+20 output cohorts and complete callback benchmarks. Keep the
first rejected sample, every failed case and all startup/quiet/re-entry rows.

VoxShift owns this topology and acceptance policy. Reuse DSP Lab's existing
owned storage/transport and profiling mechanisms; any new generic batching or
buffer infrastructure belongs upstream. If measured locality does not reduce
complete callback tails, reject the experiment without changing quality gates.
