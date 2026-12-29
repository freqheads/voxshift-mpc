# Source-only audit: model gain and model-valid withdrawals

Scope: exact current2cd engine, actual `rollingSettings()` gain time constant
**0.00035 seconds**, 44.1 kHz/128, unchanged source/target construction and
70 Hz–15 kHz pitch-analysis policy. This is a source proposal only. No code,
render, default, key, reference-plugin or device change is made here.

## What is already known

Read the retained `gain-time-native01/README.md` and
`gain-ablation-native01/README.md` before proposing another study. Changing the
common correlation/reference time constant from350 µs to10 ms worsened both
natural clips'10/50 ms level-change tails. Forcing the gain applied to both
prediction and periodic output to unity also worsened the witnesses. Those
results do not exclude gain interaction, but they reject a blanket slower
time constant or shared-unity proposal. The older amplitude54 point peak was
target-table level evidence, not proof of a gain-only defect.

Component60 keeps every periodic sample and all declared model/tracker/gain
recurrences exact while changing only innovation prediction. Its local
derived component separates modelGain from W/target motion. Near5.24s, removing
gain eliminates much of a21 dB periodic-content dip while full wet RMS stays
present; some derived-component motion remains. This is not a listening fix.

## Laws that can suppress or swell shifted content

In `LowLatencyVoiceEngine.h`, the unchanged recurrences are:

```
C <- smooth(C, input * inModel, a350us)
R <- smooth(R, inModel * inModel, a350us)
if R > 1e-12: g <- clamp(C/R, 0, 4)
predicted = W * g * inModel
periodic = W * g * outModel
innovation = input - predicted
```

The signed correlation fit is used for two different jobs. Its sign is
appropriate information about the source prediction fit, but also controls
how much transformed target is audible. Correlation can become negative from
phase mismatch even when source and target have valid energy; g then clamps
to0 and suppresses both subtraction and shifted output. A small reference
near a local zero crossing can produce a large ratio and the upper clamp4.
If R falls below its threshold, g holds its previous value; it does not
automatically return to unity. Correlation/reference continue through model
release and generation blends.

The 350 µs support is about15.4 samples at44.1 kHz, much shorter than the
200.45-sample period of220 Hz. The estimator therefore follows waveform-local
products as well as the intended amplitude envelope. Merely taking absolute
correlation would still have a zero near quadrature and would not fix this.

An independent path acts through W. `AdaptiveVoiceTracker` rebuilds confirmed
evidence from the selected YIN curve, confidence≥.90 and two estimates within
35 cents. The full-range publication cadence rounds to29 samples at44.1 kHz.
The renderer requires confirmed, nonprovisional evidence at least110 Hz.
When that condition is false, it immediately clears cycle/pitch/canonical
eligibility. An unvoiced publication also invalidates the cycle. Provisional
pitch may update analysis but does not satisfy this render gate. W then
releases toward0 under its1 ms law; later reentry captures a fresh model and
raises W. The phase/capture/generation blend and100 ms stale-model timeout are
additional controls. Thus a stable raw RMS does not guarantee a stable
transformed component, even if there is no callback underrun.

Several short model-valid intervals are retained near04 5.13–5.25s, alongside
a longer interval. Their exact confidence/frequency/rejection causes are not
available from the retained scalar context at every boundary. Do not label
each one a tracking error without those observations.

## Separate positive target gain is a distinct candidate

For steady x=A·sin(phi) and a source model B·sin(phi+delta), full-cycle least
squares gives `(A/B)*cos(delta)`. The present nonnegative clamp therefore
suppresses the target at90 degrees or more. A separate positive target gain
`sqrt(E[x*x]/E[inModel*inModel])` does not contain that cosine when its energies
span a complete source period. Source prediction can retain its own
correlation fit, while target amplitude follows energy instead of phase.

This addresses a concrete suppression mechanism, not every artifact. A poor
source predictor still leaves original-pitch residue, and W can still withdraw
the target. Raw input energy also contains breath/consonants; using it as
periodic energy can exaggerate those components. A later signed predictor
variant bounded to[-4,4] is a separate factor: it could reconstruct an inverted
source model, but changing it together with target gain would confound the
first causal comparison. Do not silently change the existing predictor clamp.

The minimal first candidate would retain the original source predictor and
its complete C/R/g trajectory, and change **only applied target gain** to an
explicit positive energy estimate. Leave pitch, W, validity, tables, phase,
capture, Drive/Mix/Bypass and output gain unchanged. This makes innovation an
exact invariant while target amplitude is the sole intervention. It should
only be considered after component60 feedback.

A pair of350 µs squared-energy EMAs is not automatically phase independent:
the2f ripple remains strong. A plain `sqrt(EMA(x²)/EMA(model²))` can pump across
zero crossings and hit its own quiet-signal caps. Energy support, freshness,
partial-cycle startup, generation blends, quiet floor, cap and failure policy
must be explicit. A bounded complete-carrier-cycle statistic with fractional
boundary handling is a plausible next estimator, with current-sample output
and a delayed control estimate; it does not require an audio output queue.
That control settling must be measured separately from output latency.

## DSP Lab reuse and acceptance work

Runtime58 already supplies `smooth` with explicit arithmetic/settling policy,
`asymmetricEnvelope`, compensated addition and prepared history primitives.
Its rolling-YIN implementations contain energy accumulators, but their
analysis-filtered signal and fixed YIN support are not interchangeable with
the renderer's two energy signals. No public, reusable paired complete-cycle
energy-ratio helper was found in the65-header runtime58 inventory.

If that mechanism is needed, implement a parameterized allocation-free
accumulator/support/ratio policy in DSP Lab, with sample type, phase boundary,
reset/freshness, numeric floor/cap, invalid/quiet behavior and update cadence
as explicit inputs. Keep VoxShift's choice of input/model signals, target-only
topology and sound policy local. Do not fork generic rolling-energy plumbing
into the plugin or silently change the immutable runtime pin.

Before integration, use controlled phase offsets including quadrature and
inversion, correct and incorrect F0, stationary and5 Hz AM, intentional attack
and release envelopes, quiet harmonics, true silence/tails, consonants/noise,
stereo level/phase, changing controls, identity/Mix0/Bypass, both FP policies
and full original vocals. Preserve unfitted levels and target/predictor energy
separately. Verify phase/pitch/formant intent and actual rendering throughput;
no smoother envelope alone establishes quality. A short evidence-withdrawal
hold can be a later independent factor, but combining it now would prevent
attributing improvement to target gain versus W/model-valid behavior.
