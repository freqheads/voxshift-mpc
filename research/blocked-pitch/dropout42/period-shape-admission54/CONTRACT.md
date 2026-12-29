# Period-shape admission54: a bounded period-support route, not lower confidence

This is a source-only, component-first proposal on SDK-oldglobal natural50
`bcf60804...` / tracker `244125e1...`. It is isolated from Capture50, Source51,
Fresh52, Released53 and physical-phase54. No C++ compilation, rendering, audio
decoding, device/production/pin or Git change is part of this preparation.
The shared API is a **proposed DSP Lab patch**, not a plugin-local fallback.
An explicitly reviewed, hash-bound isolated DSP Lab source experiment may
precede publication for the local component gate. Maintained consumer
integration requires the published immutable shared pin and its normal checks.

## What prior evidence rules out

The last two-publication stability step is only 29 samples (0.658 ms). In the
two natural clips the first raw voiced estimates precede admission by only
6.576/5.261 ms; most of the earlier 78–262 ms source-active-to-periodic interval
also fails raw periodicity. That interval is not proven voiced-onset latency.
The new route therefore cannot be sold as a guaranteed fix for those gaps.

Retain confidence-tracker04/05 failures. Global release85 added **0 correct,
2,175 wrong and 244 silent-source confirmed frames** in the fixed component
grid. First-threshold release85 added some correct frames but also wrong and
silent confirmations. Neighboring candidates can prolong a wrong anchor or
drift indefinitely. This proposal adds no release85 threshold or renewable
confirmed-frequency chain. Short-gap46 only retained smoother initialization;
it did not supply current independent period evidence or change admission.

## Different current evidence

YIN's current squared-difference score penalizes unequal cycle amplitude as
well as unequal shape. A pair of repeated shapes with different positive
amplitudes can still have high centered correlation. This proposal measures
that statistic on the **already observed analysis history**, without fitting
or normalizing the audible signal.

The DSP Lab-owned `CrossingPeriodHints::periodShapeEvidence(period,maxPairs)`
is a const, allocation-free, explicitly bounded query. It uses the existing
configured one-period comparison span, fractional delayed-sample interpolation
and owned history. Insufficient history/budget, constant/zero variance or
invalid arguments return unavailable. It returns source clock, compared-pair
count, full support, separate centered RMS values and correlation. Three
bounded passes compute scale, separate means and covariance/variances; scale
is only numerical protection in a metric. Existing push/reset/verifier methods
and class storage remain literal. There is no audio queue or new input stream.
Serialize the query with prepare/reset/push on that instance: it reads the
same live ring across three passes, and `const` does not permit a concurrent
writer. The proposed tracker performs the query in its ordinary serialized tick.

The VoxShift policy evaluates at most eight **new crossing-supported** candidate
periods, with the existing two supporting intervals, crossing consistency at
least 0.75 and full 65–1000 Hz competition. Both compared centered RMS values
must exceed the existing `1e-5` energy floor, and positive correlation must be
at least `1 - maximumWaveformDifference`, presently 0.975. Choose the greatest
correlation; exact ties keep the earlier candidate. A best period below 110 Hz
vetoes the alternative instead of hiding low-note competition. No YIN trough,
confidence, search window, selected curve or stability rule is changed.
That veto sees only available passing candidates: a longer low-fundamental
period can still lack history while a shorter overtone qualifies. It cannot
exclude a missing/weak lower fundamental. The weak80/240 and weak220/440
negative controls must block false shorter-period support, not excuse it.

**This is a new statistic and admission rule.** Reusing the numerical 0.025
setting does not calibrate it to the old waveform-error rule or prove safety.
It needs the prospective negative controls, not just favorable examples.

## Bounded lifetime and truthful meaning

Only a fresh `crossingDetected && updated` event at the current source clock
can create/renew support. A rejecting crossing clears it immediately. Otherwise
it expires strictly when age reaches its observed period; admitted frequencies
110–1000 Hz therefore have a maximum cached horizon below 9.091 ms at the low
end. This is source-sample evidence age, not added output delay. Reset/invalid
input clears it with the original tracker state. No old confirmed frequency is
carried, and a sequence of small changes is not an independent renewal source.
The query's written support is approximately two observed periods plus its
fractional/crossing bounds; that is distinct from the later cached age below
one period. A short cache lifetime is not a short cold-acquisition guarantee.

The dedicated `shapePeriod54` evidence always retains integer-multiple/lower-
fundamental uncertainty. Its `yinConfidence` is zero, never a manufactured
0.90 score. Legacy `fullRange`, chosen curve, stable count, `provisional`,
`confirmed` and ordinary `selected` remain unchanged. Separate shape statistics
may describe the last query after support expires; only `shapePeriod54.available`
is live eligibility. The per-tick query count makes extra work visible.
The old result's `updated` flag retains its old meaning and need not announce
an intervening shape expiry. The proposed engine reads the dedicated support
on every tick and independently detects availability/source/evidence changes;
a future consumer must not cache it solely behind the old `updated` flag.

Only **Transpose** may use the new route when legacy confirmation is absent.
Quantize and Robot keep the original path. Existing confirmed evidence, even
below the render gate, retains precedence. The engine marks the new source as
`periodShapeSupport54` and provisional, not confirmed F0. A separate explicit
period-supported render branch may open the unchanged 110–1000 Hz gate while
`renderConfirmed_` stays false. Actual selected waveform agreement for this
source is correlation, not legacy normalized-difference confidence. The legacy
tracker's `selected` field is not relabelled as the new engine period route.

The proxy can become ready from complete period-pair history before the
full-range YIN window is ready. That is an alternative evidence contract, not
a claim that YIN acquired earlier. The default-off macro makes the new route
visible and explicit; no published or production default changes.
The original capture guard still requires a period plus sinc/guard support;
especially at high notes it can leave eligible samples without a new model.
Retain that interval separately from period support, model entry and audible
transformed response rather than assigning them one onset timestamp.

## Representation is not fundamental truth or a sound pass

A source with fundamental F0 is also periodic at integer multiples of its
fundamental period. A longer physical period can represent the same signal
without being a correct F0 label. Conversely a shorter harmonic period can
omit a weak fundamental. Keep nominal-F0 error counts **and** separate physical-
period validity; never call the former correct by relabelling an octave error.
Include a weak fundamental/strong second harmonic and a truly absent fundamental
as distinct controls. No source F0 or fixture identity is supplied to the policy.

Even a physically valid representation does not prove the existing capture,
formant mapping, source/target phases or output are correct. Those need a later
known-signal complete-render check. Physical-phase54 addresses a different
dependency and is not silently combined here. Existing phase/grain/gain and
late-peak failures remain relevant.

## Required first gate and limits

`PROSPECTIVE_CONTROLS.json` defines a tiny component-first matrix. It keeps
wrong/silent/noise/reset/note-change counterexamples; it must report every
rejection, support age and added physically invalid period, not count all
provisional support as useful coverage. No benefit means stop this candidate,
not lower correlation or discard a case. The full old68 grid remains required
before any quality claim; the first subset cannot replace it.

Macro0 consumer output/old trace and patched shared methods' ordinary behavior
must bridge exactly. Enabled raw YIN/CMNDF/curve/stability/confirmed-F0 outputs
must remain exact. Newly selected period support has separate error/lifetime
and signal-level acceptance. Negative controls with extra wrong, silent or
noise support block promotion; a physically valid subharmonic only licenses a
further rendered-signal investigation, not F0 or audio acceptance.

Cost is not free: up to eight additional three-pass queries per crossing read
configured pairs (at most 679 per query at 44.1 kHz). The default has no query
calls. Component success would still require full callback/deadline tests under
concurrent project load and all prior CPU gates. No zero-miss or listening
acceptance follows from a const query or a shorter history.

No extra delay, slower attack, output normalization, drive/gain clamp or
confidence hysteresis is introduced. No additional timestamp/listen is needed
to continue investigation. This source proposal uses elementary centered
correlation and existing code; it makes no unverified published-research claim.
