# Proposed current-source target-crossfade diagnostic

Status: source-only proposal, **not executed or launch-ready**. Freeze the exact
observer/executor, input manifests and shared dependencies, obtain independent
review, and receive the coordinator's execution instruction before running it.
This is one diagnostic, not a phase55 candidate or a new listening acceptance.

## Fixed scope

Use current live header2cd820ee and its existing70Hz–15kHz analysis placement,
runtime58 and supported32 rolling definitions. Preserve the current original
pitch selector: no refined-selector override, capture50 evidence injection,
per-generation clock, phase correction, gain, attack, normalization, queue or
control change. Keep the source/target model laws and original arithmetic.

Use the two complete already-local04/06 vocal fixtures, original padded starts/
suffixes and byte hashes from the completed current-source manifest. Copy no
private audio to a device. Use one fixed Transpose control set, Pitch−12,
Formant−3, Drive0, Mix100%, accepted Output gain0.707945704460144
(approximately−3dB), Link/Bypass off, matching the clean isolated vocal condition.
The concrete plan must bind those exact Float controls explicitly; these
settings do not establish Deep House's separate Drive15/Mix55 behavior.

Freeze production contraction only for this first diagnostic. Two builds
(literal and read-only observer) and three captures per clip (literal,
observer TRACE0, observer TRACE1) make six captures. Require complete PCM
equality across each clip's three captures before interpreting the observer.
Proposed outer bound240seconds, compile bound25seconds, full capture bound
25seconds, serial execution and20seconds reserved for cleanup. Stop and retain
failure/incompletion on any bound or bridge error; no favorable retry. The
executor must independently confirm the actual full clips fit those bounds
before launch. Both-FP, hardware and callback performance remain unqualified.

## Observe the actual target handoff

Use a test-only read-only derivative or existing maintained observer mechanism.
Snapshot after the tick's ordinary global clock advance and **before storage
reuse**; otherwise the would-be old audible mixture can already be destroyed.
At accepted births, retain that old mixture, the accepted candidate and the
actual post-birth blend. Also retain target retunes as a distinct event type.
An observed event must not cause an extra capture or mutate an engine clock.

For both channels, record actual old/new target reader samples and coordinates,
previous/current generation IDs, captured sourceHz/period/table size, global
sourceHz, current P/F, actual pre/post blend weights, and validity/release state.
Record source reads, inModel, model-gain recurrence state, voiced weight,
periodic/innovation/wet and output as context. Preserve their baseline history;
do not replace a predictor or freeze gain in this diagnostic.

Bind every target coefficient snapshot to its accepted generation and retune.
The current2cd posttick observer does not expose preinverse coefficients or
pre-overwrite state. Add explicit test-only read-only instrumentation points
for those snapshots; do not assume a current builder-observer interface exists.
Observe coefficients before inverse/narrowing there; do not infer phase from
C1 alone or from a32-sample RMS window.
Retain complete significant-order support and explicit missing/weak/basis-
ambiguous/stereo-conflict states. For each line retain:

- captured representation label `h*generation.sourceHz`;
- captured-clock target label `h*min(.45,P*generation.sourceHz/Fs)*Fs`;
- actual current render frequency `h*min(.45,P*hz_/Fs)*Fs` and rendered phase.

These are different quantities in the current shared-clock renderer. A matching
captured-clock target label must not be called a matching rendered partial when its
actual frequency differs. Do not force a correspondence or treat unavailable
phase as zero error. Include all accepted births/retunes, the complete original
entry windows and fixed old stress frames04/464889 and06/838119 even if the
current70–15kHz engine has no entry at those exact frames.

## A mechanism measurement, not an artifact score

Across each actual crossfade retain the exact weighted energy terms for samples
`a=oldTarget`, `b=newTarget`, actual weight `w`:

```text
A = sum((1-w)^2 * a^2)
B = sum(w^2 * b^2)
X = 2*sum(w*(1-w)*a*b)
Eaccounting = sum(((1-w)*a+w*b)^2) = A+B+X  [mathematical identity]
Eactual = sum((a+(b-a)*w)^2)                [actual render expression]
```

Retain `Eactual-Eaccounting`, the weighted-energy sum's own rounding residual,
and the difference through actual separate-Float periodic narrowing. Alternate
expressions need not be bit equal under production contraction. The algebra
must not become a false exact-byte rendering gate.

This identifies a destructive cross term when X is negative. `X/(A+B)` may be
reported only with a nonzero finite denominator; zero support is explicitly
undefined. `A+B` is an accounting reference, not a desired perceptual loudness
or physical decomposition of the whole wet signal. A dip or short-window peak
is not itself a pulse verdict. Keep the exact algebra check separate from any
future audio-quality acceptance threshold.

Use actual coefficient/clock phase and maintained DSP Lab harmonic/phase tools
to describe common rendered partials. Optional surrounding signal projections
need at least two actual target periods and explicit rank/leakage qualification;
the32-sample blend alone does not support low-frequency pitch estimation.
Retain unidentifiable projections. Keep the phase/crossfade mechanism and any
reusable weighted-energy helper in DSP Lab, with a separate tools identity if
the pinned runtime lacks it; do not copy a new generic solver into VoxShift or
upgrade production dependencies for an observer.

## What the result could establish

Time-lock actual target cancellation/phase jumps to accepted births/retunes,
compare with periodic-stem envelope dips and the separately observed gain/
innovation behavior, and report all counterexamples. Report whether a dip
already exists in the ungained target blend, rather than assigning every wet
peak to innovation. An unchanged or stable target through a perceived pulse is
useful contrary evidence. The diagnostic does not establish a subjective pulse
timestamp unless the user provides one or a later blinded listening step does.

No correction is applied. A positive association would justify a separately
reviewed phase/clock experiment on current source; it would not establish that
55's failed natural coverage is solved. Negative association, missing coverage,
all prior failures, and both-still-pulse feedback remain explicit.

Generated audio/dense traces/coefficients stay in DSP Lab-owned local scratch.
Retain detached scalar event/accounting records and source/PCM/dependency hashes,
then remove scratch on success, failure or timeout. No reference host, key,
device, installation, restart, Git action or CPU timing is involved.
