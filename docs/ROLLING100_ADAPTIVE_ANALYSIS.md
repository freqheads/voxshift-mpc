# Rolling100 adaptive analysis integration

This is an opt-in source API experiment in `vox::RealtimeEngine`. It does not
change the installed processor, the default R4 analysis, or the zero-sample
audio-output queue. Synthetic integration checks establish functional behavior;
the retained pitch errors prevent a production pitch-quality claim.

```cpp
vox::RealtimeSettings settings;
settings.adaptivePitchAnalysis = true;
settings.allowProvisionalPitch = true; // Explicit experimental trust decision.
settings.analysisReference = vox::VoiceAnalysisReferencePolicy::stableEnergyChannel;
settings.initializePitchFromFirstEstimate = true;
settings.invalidateModelOnUnvoiced = true;
vox::RealtimeEngine engine;
engine.prepare(48000.f, settings); // Allocates outside processing.
engine.reset(controls);           // Reuses prepared storage.
```

`adaptivePitchAnalysis` and `allowProvisionalPitch` default to `false`;
`analysisReference` defaults to `legacyMid`. The initialization and unvoiced
eligibility guards remain explicit existing settings. Revoking eligibility
retains audible tables so their correction releases through the existing
1 ms voicing law. Reacquisition must create a fresh eligible model.

## Analysis composition

`legacyMid` keeps the `.5*(left+right)` expression followed by one 70 Hz
high-pass and one `min(15000, rate*.475)` low-pass in the current source. Its
default tracker and pitch-update arithmetic remain selected when adaptive
analysis is disabled. The cutoff change keeps the existing section count and
sample cadence; it adds no audio-output queue.

`stableEnergyChannel` gives left and right independent copies of those filters
**before** energy selection. Both chains run continuously. The selector returns
one current, already-filtered sample; the engine does not filter it again.
Full-band audible input and model histories remain separate from analysis.
The reference can be selected independently of the adaptive pitch option.

The retained integration results below were captured with the older 80 Hz /
10 kHz coefficients. Those frozen runs and their limitations remain unchanged.
The current 70 Hz / 15 kHz band requires its own signal and CPU/deadline
qualification; a coefficient change alone does not establish fewer underruns.

The selector uses its existing 10 ms squared-energy time constant, strict 6 dB
advantage and 10 ms consecutive-sample switch hold. Its explicit
`maximumInputMagnitude` setting defaults to 8 for existing raw callers. This
engine declares a filtered domain of 64 to accommodate filter overshoot without
clipping, rescaling, or changing the energy/silence thresholds. Invalid frames
remain counted. This declared domain is not a proof of every filter trajectory.
DC startup transients can initially win selection; filtered DC decays and the
hold still applies. Off-band attenuation is finite. Unrelated stereo pitches
still share one analysis reference, and channel switches can disturb tracking.

Adaptive analysis feeds the **same filtered sample** to crossing-period and
full-range YIN mechanisms from the pinned DSP Lab headers. The full search
remains 65–1,000 Hz even when no crossing candidate exists. Its window is
`max(round(rate*512/48000), ceil((rate/65)/32)*32)`, giving 768 samples at
48 kHz. The legacy-only `minimumPitchWindowPeriods` setting does not replace
this adaptive window floor. Both filters and all tracker storage are prepared
for the actual sample rate outside processing.

The engine selects the helper's confirmed full-range result when available.
Otherwise it selects a provisional crossing result only when
`allowProvisionalPitch` is true. Confirmation follows the helper's two stable
full-range estimates, confidence threshold and crossing-conflict policy; it
does not certify a fundamental or exclude an octave error. Pitch smoothing
uses the actual source-sample interval between accepted evidence publications
with the existing 2 ms time law. No event labels or generator F0 enter the
engine. Tick and reset allocate no storage.

## Observation semantics

The near-global selector's [upper-bound interpolation correction](ROLLING_YIN_BOUNDARY.md)
lets the already-selected first integer lag reach the physical 1,000 Hz period
at fractional sample-rate boundaries. It preserves integer ranking, confidence
and raw-provider observations. This localized precision result does not resolve
harmonic ambiguity, unavailable evidence or callback-budget qualification.

An optional [aggregate evidence cache](ROLLING_EVIDENCE_CACHE.md) can skip
unchanged policy projections between detector publications and candidate
expiries. It keeps the per-sample ages and public update predicate live and
does not change the selection or confirmation rules described above.

| Field | Meaning |
| --- | --- |
| `pitchSource`, `pitchProvisional` | Accepted evidence source; `none` when policy withholds all evidence. |
| `pitchIntegerMultipleAmbiguity`, `pitchLowerFundamentalUnexcluded` | Accepted evidence limitations. Missing detected alternatives never proves that a lower fundamental is absent. |
| `pitchProvisionalAvailable`, `pitchConfirmedAvailable`, `pitchCrossingYinConflict` | Helper availability and conflict, including withheld provisional availability. |
| `confidence` | Existing legacy confidence, or selected full-range YIN confidence. It is zero for adaptive provisional selection. |
| `pitchYinConfidence` | Independent cached full-range selection score, including while provisional evidence is selected. |
| `pitchCrossingConsistency`, `pitchWaveformAgreement` | Separate provisional crossing and waveform scores; never fused into a probability. |
| `pitchEvidenceAgeSamples` | Age of the accepted pitch evidence publication. |
| `pitchEvidenceOldestAgeSamples`, `pitchEvidenceNewestAgeSamples` | Past-support bounds of that accepted pitch evidence, relative to the current input sample. |
| `pitchReady` | Full-range history readiness; can be false during an allowed early provisional model. |
| `analysisReferenceChannel`, `analysisReferenceSwitches`, `analysisReferenceInvalidFrames` | Selected filtered channel, switch count and invalid-frame count. Legacy mid leaves channel `none`. |

`sourceSupportOldestAgeSamples`, `sourceSupportNewestAgeSamples`, and
`analysisWindowEvidenceAgeSamples` retain their existing **audible cycle-model**
meanings. They are not YIN ages. Pitch support, model support, model-table age,
and zero queued audio samples describe different properties.

## Frozen functional checks

Run against the immutable installed DSP Lab pin in a fresh output directory:

```sh
python tests/rolling100_037_adaptive_integration.py \
  --output /absolute/new-directory
python tests/test_voice_analysis_reference.py \
  --output /absolute/another-new-directory -v
```

The integration runner freezes headers before compiling and tests contraction
`off` and `fast`. Its synthetic cohort retains high/low acquisition, one-sided
and antiphase transformation, DC/off-band selection, bounded transients, weak
fundamentals, callback partitions, reset, allocations and past-support checks.
There is no CPU timing, host, hardware, private vocal or listening claim.

At 48 kHz with the explicit initialization/release guards, first correct
supported 800/1,000 Hz models occur at samples 171/138 versus legacy 1,251;
confirmed-only models start at 1,539. The 65 Hz case settles at 65.000024 Hz
but retains 224 initial modelled pitch-state samples outside 20 cents. A weak
110 Hz fundamental with a dominant fourth produces 5,517 wrong selected-state
samples, including 4,217 while full-range evidence is selected. Ambiguity stays
visible. A bounded ±8 transient remains finite with no reference rejection but
acquires no model; no cause is inferred from that observation alone.

The pre-integration bypass-fixed source and integrated source also produce
bitwise identical default/legacy audio, all ten stems and 31 original scalar
observations in the retained five-rate automation/reset cohort under both
contraction policies. That preservation result does not extend to the opt-in
behavior-changing analysis paths.
