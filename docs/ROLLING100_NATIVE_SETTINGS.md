# Native rolling-renderer setup profiles

The experimental native generator accepts an optional JSON object through
`comparison/realtime_native.py --settings profile.json --output FRESH_DIRECTORY`.
The command builds a local research library; it does not install a plugin or
change the production default. Use the immutable DSP Lab environment required
by the [renderer guide](REALTIME_RENDERER.md).

For example:

```json
{
  "maxCaptureIntervalMs": 1,
  "modelGainTimeSeconds": 0.00035,
  "minimumPitchWindowPeriods": 1,
  "maximumFormantSemitones": 24,
  "initializePitchFromFirstEstimate": true,
  "invalidateModelOnUnvoiced": true,
  "adaptivePitchAnalysis": true,
  "allowProvisionalPitch": true,
  "analysisReference": "stableEnergyChannel",
  "stabilizeTargetPhase": true,
  "scaleSourcePhaseResiduals": true,
  "envelopeProfile": "vocal180Hz2F0",
  "cycleTransformMode": "adaptiveSourceOversampled"
}
```

These are experimental policies, not a production recommendation or a
transformed-response latency guarantee. Zero output queue, pitch acquisition,
model age and correctly transformed output response describe different things.

| Field | Accepted JSON value and meaning |
| --- | --- |
| `maxCaptureIntervalMs` | Finite number in `[0,5]` milliseconds. Zero retains phase-crossing capture; a positive value bounds capture attempts, without guaranteeing their acceptance. |
| `modelGainTimeSeconds` | Finite positive number in seconds for model-gain smoothing. |
| `minimumPitchWindowPeriods` | Finite number in `[0,2]` periods. Zero retains the legacy window; this setting applies to legacy pitch analysis. Adaptive analysis uses its own full-range window floor. |
| `maximumFormantSemitones` | Finite number in `[12,24]` semitones. Setup range policy; it does not change the public knob mapping. |
| `initializePitchFromFirstEstimate` | Boolean. Opt into first-estimate initialization rather than the established initial smoothing behavior. |
| `invalidateModelOnUnvoiced` | Boolean. Invalidate model eligibility on unvoiced analysis while retaining material needed for release. |
| `adaptivePitchAnalysis` | Boolean. Select adaptive crossing/YIN analysis and its separately reported provisional evidence. |
| `allowProvisionalPitch` | Boolean. Permit provisional adaptive evidence; requires adaptive analysis to affect rendering. This permission does not establish the fundamental's octave. |
| `analysisReference` | `"legacyMid"` or `"stableEnergyChannel"`. Select the legacy midpoint or a stable energy-selected, independently filtered channel for pitch analysis. |
| `stabilizeTargetPhase` | Boolean. Enable target-phase policy. |
| `scaleSourcePhaseResiduals` | Boolean. Enable the incremental source-C1 residual experiment when target-phase stabilization is enabled. See [phase policy](ROLLING100_SOURCE_PHASE.md). |
| `envelopeProfile` | `"r4SignificantLines"`, `"vocal180Hz2F0"` or `"vocal300Hz3F0"`. Select the periodic envelope policy. |
| `cycleTransformMode` | `"fixed2048"` or `"adaptiveSourceOversampled"`. Select fixed cycle size or a source-rate/pitch-dependent cycle transform; this does not by itself guarantee output alias suppression. |

Omitted fields retain the C++ engine defaults. The adapter does not enable a
related policy implicitly: specifying `allowProvisionalPitch` alone does not
enable adaptive analysis, and specifying `scaleSourcePhaseResiduals` alone does
not enable target-phase stabilization. Keep the exact settings and source
snapshot together when interpreting a capture.

`generate(destination: Path, settings: dict | None = None)` freezes a fresh
project. `validate_settings(settings)` validates and returns a shallow copy;
`load_settings(path: Path)` additionally rejects duplicate JSON keys.
`prepare_sequence(settings)` emits only source-controlled field and enum names.
Unknown keys, numeric booleans, nonfinite or out-of-range numbers, invalid enum
spellings and incorrect types raise `ValueError`. Invalid settings are rejected
before a destination is created. An existing destination is an error.

Assignments appear only at the wrapper's quiescent `prepare` call. These fields
are setup policy, not additional parameters, automation, serialized preset
state or a concurrent control API. `settings=None` preserves the original
generated wrapper bytes; `{}` explicitly constructs default settings at prepare.

Generated provenance records the supplied partial settings, emitted C++, source
hashes and expected immutable DSP Lab pin. This record is the requested setup,
not a runtime settings-query ABI. The existing suspended-only JSON observer
reports supported scalar engine diagnostics and native controls remain
available through their original 13 parameter IDs. Querying the observer while
the engine processes concurrently is unsupported.

Agent047 tested the strict boundaries and four actual native/standalone
synthetic cases using the pre-adaptive-transform engine snapshot. Those output
comparisons include adaptive pitch, stable stereo reference, residual phase and
the narrow envelope; they do not qualify the later adaptive transform, natural
voice quality, physical MPC latency or production readiness.
