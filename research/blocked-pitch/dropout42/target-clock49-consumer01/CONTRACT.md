# Target-clock49 source-only counterfactual

This isolated derivative of frozen handoff48 tests one hypothesis: target
tables should use a carrier tied to each accepted generation's captured source
frequency while the source model retains its established global input clock.
It is a diagnostic, not a combined fix or a production change. Source review
does not establish numerical invariants, sound quality, throughput or hardware
acceptance. No C++ preprocessing, compilation, renderer execution, media access
or device activity is authorized by this source-only contract.

The baseline engine is frozen SHA-256
0955f56604c5afb5525164445c98a4d3773c6c900c8225e3f7d903613f197a1f.
AdaptiveVoiceTracker.h remains byte-identical at
244125e1278c1d916da1e2d544dd45f7021685f03510f5197ef568bb3a747b1d.
The handoff48 seam, frozen sources, production source, DSP Lab/SDK pins, main
branch and installed plugins remain unchanged.

VOXSHIFT_TEST_TARGET_CLOCK49 defaults to 0 and accepts only 0 or 1. Macro1
requires explicit VOXSHIFT_REALTIME_TEST_ACCESS, runtime3/backend6/no hybrid,
certified-periodic0 and settled-generation-reads0. Unsupported compile
configurations fail explicitly. prepare rejects adaptive analysis off or either
stabilizeTargetPhase/scaleSourcePhaseResiduals flag on, before processing.
Macro0 adds no field, setup check, carrier operation or alternate target read.
All original engine lines remain literal and in order.

The qualified caller uses ordinary tick with a null/default external pointer
and analysisOnly=false. External-guidance and analysis-only paths are outside
this counterfactual and must be excluded by the thin runner's source and argv
checks. The engine does not add a new unsupported-call output, sticky state or
termination policy. These alternate paths are not claimed to reject at tick.
prepare/reset/tick/observation remain serialized by the harness.

Each Generation receives one macro1-only double targetPhase49. It is a raw
pre-offset carrier in cycles. At successful capture commit, after tuneTarget
and all other acceptance work, targetPhase49 is anchored to the already
advanced global outputPhase_. Failed tentative captures do not seed it.
The unchanged tableSample reader adds phaseOffset exactly once because both
phase flags are false.

On every ordinary tick, after the unchanged global input/output advancement
and before capture, each valid array slot advances exactly once:

    targetPhase49 = wrapPhase(targetPhase49
        + min(.45, live_P * generation.sourceHz / rate_));

The loop iterates storage slots rather than current/previous references, so
aliasing cannot double advance a slot. A newborn is anchored later in this tick
and first advances on the following tick. Live_P is the current smoothed
control ratio; generation.sourceHz is the frequency saved by its accepted
capture. Retune never resets the carrier. Valid clocks continue during gate
release and when table reads are inaudible or disabled. reset explicitly
clears both carriers along with the established validity reset.

Only the ordinary old/new target tableSample phase arguments change under
macro1. Source table reads still use inputPhase_. Global phases, tracking,
applied48 requests/publication/smoothing, capture timing and representation,
table construction, Nyquist predicate, retune schedule, gain law, blend, drive,
mix and output processing retain their original expressions. In particular,
the target builder still uses live hz_ in its Nyquist predicate; this diagnostic
does not resolve that coupling or other possible capture/representation faults.

The derivative observer copies the original 99-field private snapshot into
an extended 102-field snapshot. Its first 196 trace columns retain the exact
handoff48 names, order and expressions. Three read-only fields are appended:

- h49_new_target_phase: current generation's raw targetPhase49.
- h49_old_target_phase: previous generation's raw targetPhase49.
- h49_clock_available: 1 for macro1; 0 for macro0.

Under macro0 both phase fields are NaN, explicitly unavailable. Under macro1
the existing generation-valid/id/capture fields identify usable clock values.
Global input_phase/output_phase remain existing observations. The observer
adds no table reader, interpolation, FFT or recomputed model call. It also
records target_clock49_compile_enabled in its scalar JSON metadata.

Any later execution requires a separate root grant after source/runner review.
The initial prospective experiment is only script-sine-phase0 with production
floating-point settings, Fs44100/block128, using the existing frozen48 input,
controls, reset, request edges, body, tail and support windows. Roles are
baseline48, target49-disabled and target49-enabled, each TRACE0/1. Baseline48
must match its retained full PCM hash; the macro0 candidate and TRACE roles
must match their required exact controls. Across enabled roles, source reads,
inModel, capture/publication/global/control/blend state, correlation/reference
and model gain remain exact protected invariants. Old/new target reads,
outModel and dependent wet/output values may change and must be reported.
No field exclusions, tolerances, extra cases, listening acceptance or combined
fix are authorized by this source contract. The thin runner owns the exact
prospective selectors, scalar event contexts and metric definitions.
