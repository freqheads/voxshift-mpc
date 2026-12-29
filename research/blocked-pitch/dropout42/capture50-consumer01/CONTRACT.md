# Capture-representation50 source-only diagnostic

This isolated derivative of frozen handoff48 engine `0955f566...` tests whether
constructing cycle tables from an in-between smoothed pitch contributes to the
controlled transition excursion. It is not a scalar-period-only experiment, a
sonic fix, a production change, or the target-clock49 intervention. No C++
preprocessing, compilation, rendering, media access or device action has run.
Root must separately review and grant execution of a concrete runner.

## Selection and unchanged controls

`VOXSHIFT_TEST_CAPTURE_REPRESENTATION50` defaults to 0 and accepts only 0/1.
Enabled code requires explicit realtime test access, runtime3/backend6/no hybrid,
ordinary periodic storage and ordinary generation reads. `prepare` rejects
adaptive analysis off or either phase flag on. Ordinary serialized tick with
null/default external guidance and `analysisOnly=false` is the harness scope;
there is no new unsupported-call mute, sticky state or termination behavior.

At an actual `captureCycle` call, the candidate selects the existing effective
`renderEvidenceHz_` only when `renderConfirmed_` is true and this value is finite
and inside inclusive 65..1000 Hz. This field was assigned from the effective
estimate, not `hz_`; the estimate is not modified by the original smoothing.
Synthetic48 targets remain explicitly synthetic. Natural confirmation, evidence
age, publication/updated fields and arbitration are the existing policies. A
failed qualification falls back to legacy `hz_`; it does not manufacture a new
confirmation, suppress the call, reject history, or change the gate. The stage
observation labels qualified evidence, use of it, and a candidate legacy
fallback separately. Macro0 always uses the original `hz_` statements.

## Coupled capture representation

The selected frequency supplies period, adaptive table N, history-support bound
through that period, source-window start/grid, captured `Generation::sourceHz`,
maximum source harmonic, and every envelope-analysis source-frequency argument
(including configured compact-factor and peak-reuse branches). Source tables,
spectra and envelope metadata are therefore interpreted with one capture basis.
The existing raw sample histories, cache/readers, FFTs and target-coefficient
implementations are unchanged. Target phase offset still derives from the
chosen period and the unchanged global input carrier.

This changes coupled representation geometry; a result cannot be attributed to
one division or one scalar period alone. Longer periods can change a tentative
history/transform acceptance. Those outcomes must be reported, not forced to
match by skipping unfavorable attempts.

The global/playback `hz_`, 2 ms smoothing, global input/output phases, crossing
and deadline/canReplace expressions, confirmation/render gates and gain law
remain literal. Canonical capture scheduling is unchanged. Crucially, capture
blend length continues to use the original `rate_/hz_` quarter-period policy,
not the new representation period, so this experiment does not deliberately
change replacement timing. Last-capture/retune clocks still move only at the
original successful commit. Source tables can change prediction and therefore
measured correlation, reference, model gain, innovation and output; those are
outcomes, not protected invariants or separate gain interventions.

## Target-frequency interpretation and remaining coupling

Both target builders retain literal `h*P*hz_ >= Fs/2` output-Nyquist predicates:
the target reader still advances on the live global output carrier, so replacing
this predicate with captured sourceHz would misdescribe actual playback alias
frequency. The original dimensionless P/F coefficient laws, target builder,
retune trigger/cadence and control smoothing are also unchanged. Envelope models
now carry the new captured physical source-frequency analysis; no
`P*liveHz/capturedHz` compensation is introduced.

These distinctions are intentional. Capture-only representation does not make
a new table's phase continuous with the old audible target and does not give
old/new generations independent read clocks. During a live/captured-frequency
mismatch, physical formant/carrier interpretation and source-predictor phase
can remain imperfect. This diagnostic is not a whole physical-mapping fix.
It must not be combined with own clocks, phase alignment, attack smoothing or
ratio compensation and called a single-axis result.

## Test-only stage observations

When explicit realtime test access is compiled, this derivative defines
`VOXSHIFT_CAPTURE_STAGE50_AVAILABLE=1`; without test access it defines 0.
The original0955 header has no marker. Both derivative macro0 and macro1 roles
contain the test-only `captureRepresentation50Observation_` struct; the original
baseline observer must report these new stage fields unavailable. Macro0 full
PCM/common-trace equality is required to qualify this added instrumentation.

Each ordinary tick clears the detached stage view and labels its zero-based
sample. On an actual capture-function entry it records attempt serial, prior
current-generation id/validity/N/period and last-capture clock, smoothed Hz,
effective Hz, chosen basis, qualification/use/fallback and derived period.
Selected N is recorded after successful size selection. `accepted` and the
new generation id are set only at final successful capture commit. A failed
attempt remains attempted/nonaccepted; no old model is relabeled accepted.
Reset clears the view and attempt serial. These are observation writes only,
not a second capture scheduler or estimator publication clock.

The exact private interface is listed in `source-plan.json`. The sibling runner
owns its observer derivative. Source/target table extrema should be taken there
from existing finite accepted arrays only at accepted-capture frames, with an
explicit availability flag. No extra tableSample, interpolation or FFT call is
needed. Macro0/TRACE guards remain zero tolerance; raw NaN/unavailable states
must not be converted to favorable zeros.

## Planned first execution gate

One existing production-FP script-sine-phase0 case at 44100/128 is the initial
causal diagnostic. Baseline0955 and derivative macro0 must reproduce retained48
full PCM; TRACE0/1 must match in each role. Tracking/effective publication,
global carriers, controls/gates and canonical capture opportunities stay
protected. Capture representation, acceptance/construction, source predictor,
gain outcomes and dependent audio are observed differences. The exact field
budget belongs in the root-reviewed runner before execution. No natural-vocal,
listening, callback-CPU, hardware or production acceptance follows from this
single controlled case.
