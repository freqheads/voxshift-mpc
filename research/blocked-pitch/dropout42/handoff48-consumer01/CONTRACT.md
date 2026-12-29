# handoff48 applied-target seam: source review

This isolated consumer copy is a causal diagnostic intervention. It is not a
production change, a tracker correction, a sonic fix or an SDK/hardware result.
No compilation, preprocessing or renderer execution is authorized by this
source-only contract. Root must grant the next control phase separately.

`AdaptiveVoiceTracker.h` is byte-identical to frozen consumer47. The only
engine changes are guarded by `VOXSHIFT_TEST_APPLIED_PITCH48`, default `0`.
Enabled builds require explicit `VOXSHIFT_REALTIME_TEST_ACCESS=1`, profile3,
backend6 and no hybrid analysis worker. Macro0 retains the literal original
processing statements, including the original gate confirmation expression.
No production source, SDK, shared pin or frozen47 source is edited.

The existing friend `vox::RealtimeEngineTestAccess` owns the controller and
read-only observer in the sibling profile task. The seam adds no public setter.
The caller serializes prepare/reset/tick/observation, writes private
`appliedPitch48Request_` before each tick and reads `appliedPitch48View_` and
`appliedPitch48Reads_` after it. Requests contain `sampleIndex`, `resetEpoch`,
`sampleRate`, `targetHz` and `enabled`; the friend obtains clock/epoch/rate from
the actual instance, never a guessed counter. `reset()` clears request and
views after incrementing the ordinary epoch. No reset occurs at script switches.

When enabled, a request must match the exact current zero-based sample, reset
epoch and prepared sample rate. Only finite literal110.0 or220.0 targets are
accepted. External-guidance and analysis-only ticks, nonadaptive analysis or
either phase flag enabled reject the synthetic request and retain the existing
natural/external path. Status values are off0, applied1, rejectedSample2,
rejectedEpoch3, rejectedRate4, rejectedTarget5, rejectedExternal6,
rejectedAnalysisOnly7 and rejectedPolicy8. First failed guard wins. Disabled
requests are ignored regardless of other request fields. Rates/epochs/clocks
are not changed to make a request valid.

The hook runs after unchanged local tracking and external arbitration, directly
before the existing estimate.updated pitch path. A valid request substitutes
only effective estimate ready/voiced/frequency/period/confidence and effective
confirmed/non-provisional flags. Synthetic confidence is declared .99. It never
assigns hz_, a phase, history, gate boolean, capture schedule or model state.
The existing initialization/2ms smoother, carrier advance, capture, adaptive N,
retune, blend, gain and render stages consume the effective target normally.
The ordinary inclusive gate remains `evidenceHz >= minimumRenderPitchHz`.
Literal110.0 therefore meets a literal110.0 gate through that comparison.

`estimate.updated`, `samplesSeen` and `estimateSample` remain the natural values;
no synthetic publication cadence is invented. A request is accepted on its
sample, but actual Hz only changes on a natural publication. The view exposes
local, arbitrated and effective estimate copies, natural and effective
confirmation/provisional flags, the current synthetic target/period, and
lastSyntheticPublicationSample plus hasSyntheticPublication. A rejected/off
view has targetHz/period/confidence0; effectiveEstimate is still available.
Do not interpret an accepted request as an immediate exact hz_ override.
This distinction also applies before the first natural publication: effective
evidence can be eligible while the ordinary pitchVoiced_ state has not yet
consumed a publication. Report request target, effective estimate, publication
marker and actual post-tick sourceHz separately.
Raw backend results, selected-local evidence, filters, raw histories,
adaptiveEvidence clocks and lastAdaptivePitchUpdate_ follow their original
updates. Natural pitch evidence diagnostics in observation_ stay natural;
existing downstream effective sourceHz/confidence/pitchReady/voiced fields
continue to describe the renderer path. The applied view makes the intervention
explicit rather than presenting its confirmation as natural evidence.
The view's naturalConfirmedAvailable/naturalProvisional fields are captured
after arbitration. They describe local evidence in the intended external-null
experiment; with external guidance they can describe selected external
evidence, including on a rejected synthetic request. localEstimate and the
raw-local tracker API remain distinct. The controller writes every tick or
explicitly disables the request; a previously enabled stale request rejects.

The read observer copies existing render-loop locals only. It adds no reader,
FFT, interpolation or recomputation call. inModel/outModel and blend weight
are cached; ordinary paths also cache old/new source and target reads. With
settled-generation reads, separateReadsAvailable stays false rather than
reconstructing unavailable per-generation reads. readTables remains explicit,
so zero locals on a nonreading frame are not evidence of a table read. The
profile observer can inspect existing generation/channel metadata and phases
through the same friend without changing shared readers.

Before interpreting forced trajectories, the profile recipe must establish
exact macro-disabled and enabled/request-off PCM against the known production
run01 SDK steady220 and identity-AM captures; for alternate contraction, exact
original-direct versus enabled/off plus own replay. Cross-FP differences are
retained, with no alternate-SDK equivalence claim. Guard/reset/publication
contracts must also pass. Source/static review alone does not establish these.

The prospective enabled controls are physical220 sine/equal-H20, phases0/.25,
and always220/always110/220-to110-to220 applied-target arms with unchanged Deep
House controls, gate110, 350us gain law, 1ms capture deadline, adaptive source
oversampling/natural cubic and both phase flags false. The profile recipe owns
exact script/warmup/tail/window clocks and output thresholds. If switching on
a nonpublication sample, retain and report target-to-publication delay rather
than moving the switch to an observed favorable frame.

A forced110 basis at Pitch-12 has a nominal55 carrier. Physical220 in a2T table
uses H2 and therefore still intends physical110 output; it does not imply an
intended55 output. Observe strict55/110/220 components on common8820-sample
200ms steady supports at44.1kHz (11/22/44 cycles), with separate4410-sample
100ms RMS supports. Event projections remain descriptive with leakage/Gram
information. These offline analysis supports add no algorithmic latency.

No secondary exact post-smoothing Hz override is present. No handoff fault is
yet reproduced and no generation-phase fix is implemented. Existing user
feedback that both local previews pulse remains a failure, not acceptance.
