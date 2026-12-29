# Forced model-period continuity: source feasibility only

Proposal only. No hook, renderer change, experiment or fix is implemented or
run here. Bound renderer source is consumer47 `LowLatencyVoiceEngine.h`
`5758601d739b4286e52270e171ffda3aae16902e36d7c8c53aefc08ec2bd59ff`;
its tracker is `244125e1278c1d916da1e2d544dd45f7021685f03510f5197ef568bb3a747b1d`.

Existing external guidance cannot reliably force a sustained octave: strong
local confirmation wins immediately at a disagreement of at least 100 cents.
The cold gate probe is only a one-tick boundary check. Its packet has no due
capture by default and uses the phase increment for Pitch +12. It is not a
stationary audio control. An inconsistent estimate=220/sourceHz=110 packet
would evade arbitration but invalidate the proposed evidence/gate control.

A separately reviewed, test-only applied-evidence seam is needed after local
tracking/arbitration. Raw input, filters, tracker results, histories and clocks
must continue unchanged and remain separately observable. Existing friend
access permits inspection but provides no clean mid-tick override. The disabled
seam must preserve the baseline before its enabled outputs are interpreted.

Distinguish two interventions: an estimate-target step before the ordinary
2 ms pitch smoother, versus an exact per-sample model `hz_` override after it.
The latter matches exact current 220/110 states but is explicitly a synthetic
smoothing-bypass state unit, not SDK tracking proof. Do not conflate the two.

For stationary physical-220 sine and equal-H20 inputs, freeze three arms:
always 220, always 110, and 220→110→220 at predeclared sample clocks. Keep the
same input/reset/warm-up, Pitch −12, gate 110, gain time 350 µs, settings and
flags; reset no histories or phases at switches. Apply exact evidence 110.0,
ready/voiced/confirmed and non-provisional. Assert the normal gate stays open;
do not force its boolean. Show raw-local and synthetic-applied evidence apart.

A 2T model can hold physical 220 in harmonic 2. At Pitch −12, its 55 Hz carrier
then produces physical 110, just as harmonic 1 of the T model does. Forcing a
110 basis does not establish an audible 55 Hz output.

The useful continuity hypothesis is that both generations currently read the
same global input/output phases, with only stored offsets. Following a 220→110
carrier step, the old T table can temporarily be read at half its former
physical rate while a new 2T table needs that slower rate. A constant offset
does not rescale phase rate. The 32-sample blend can therefore mix different
representations before model-gain adaptation; this is a hypothesis, not a
reproduced cause.

Record the earliest divergence: target and applied Hz/period, gate/voiced
weight, raw-local proof, phases and offsets, capture clock/support, generation
IDs/N/harmonic range/blend, old/new source and target reads, mixed in/outModel,
correlation/reference/modelGain and clamp/floor hits, predicted/periodic/
innovation, wet-minus-dry and final output. Ordinary capture-schedule counters
can remain zero despite real captures; use generation/capture/model records.

Known coupled changes remain visible. At 44.1 kHz, 220→110 changes period about
200.45→400.91 samples, adaptive N 512→1024 and maximum harmonic 100→200. Physical
lines move to even bins. Crossings can alter captures despite the same 1 ms
deadline. Account for common FFT scale 2048/N, odd-bin leakage, half-table
repetition, significant knots/floor, spline acceptance and corresponding
physical-line source/target ratios. Preserve both phase flags as false: absent
harmonic 1 in an ideal 2T table is expected. Use fullband/cross-term energy and
fixed physical-frequency projections on complete-cycle steady supports;
short transition windows remain descriptive. Stationary RMS-window bias is a
separate bridge analysis.

Only after reproducing this forced-state control, a potential counterfactual is
to let the previous generation retain its own phase/frequency trajectory during
the 32-sample fade while the new generation follows the new trajectory. This
is **not implemented or accepted as a fix**. Distinguish a representational T↔2T
change from a real note jump or knob automation; retaining an old trajectory
can have different consequences for each. Source prediction and target reads
must stay coherent so identity cancellation is preserved. Keep both phase
flags false, preserve ordinary controls, and disclose any phase rebasing or
capture-clock intervention as another factor. Do not add generic phase helpers
or change production behavior before the causal control is reproduced.

No natural-vocal cause/fix, sound acceptance, CPU/deadline or MPC/device result
follows from this source proposal.
