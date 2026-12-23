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
| `preferStableYinOnCrossingConflict` | Boolean, default false. In adaptive analysis, allow a stable high-confidence full-range YIN estimate to remain eligible when provisional crossings disagree. Contradiction and integer-multiple ambiguity remain visible; this is estimator precedence, not octave certainty. |
| `analysisReference` | `"legacyMid"` or `"stableEnergyChannel"`. Select the legacy midpoint or a stable energy-selected, independently filtered channel for pitch analysis. |
| `stabilizeTargetPhase` | Boolean. Enable target-phase policy. |
| `scaleSourcePhaseResiduals` | Boolean. Enable the incremental source-C1 residual experiment when target-phase stabilization is enabled. See [phase policy](ROLLING100_SOURCE_PHASE.md). |
| `envelopeProfile` | `"r4SignificantLines"`, `"vocal180Hz2F0"`, `"vocal300Hz3F0"` or `"sourceLineNaturalCubic"`. Select the periodic envelope policy. The natural profile interpolates significant source lines using the pinned shared spline; see [its API and qualification](ROLLING100_NATURAL_ENVELOPE.md). |
| `cycleTransformMode` | `"fixed2048"` or `"adaptiveSourceOversampled"`. Select fixed cycle size or a source-rate/pitch-dependent cycle transform; this does not by itself guarantee output alias suppression. |

Omitted fields retain the C++ engine defaults. The adapter does not enable a
related policy implicitly: specifying `allowProvisionalPitch` alone does not
enable adaptive analysis, and specifying `scaleSourcePhaseResiduals` alone does
not enable target-phase stabilization. Keep the exact settings and source
snapshot together when interpreting a capture.

`generate(destination: Path, settings: dict | None = None, observer_version: int = 1)` freezes a fresh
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

## Explicit v2 diagnostics and runtime setup readback

The optional `--observer-version 2` additionally exports
`voxshift_realtime_observer_v2`. For example:

```sh
python comparison/realtime_native.py --settings profile.json \
  --observer-version 2 --output /absolute/new/native-study
```

The default version is 1. Both `True` and `2.0` are invalid Python version
arguments: use integer `1` or `2`. Validation occurs before project creation.
Version 1's generated wrapper and observer source remain byte-identical to the
preceding generator. Its provenance gains no new fields; accurate generator
and copied-source hashes change when those sources change. Version 2 records
`observer_version: 2` explicitly and retains the original v1 export as well.

`observe(library, effect, observer_version=2)` returns a detached dictionary:

```json
{
  "schema": "voxshift-realtime-observer-v2",
  "observation": {"samples": 12288, "sourcePhaseFailures": 0},
  "settings": {"maxCaptureIntervalMs": 1},
  "sourcePhaseC1": {
    "coefficient": [[0, 0], [0, 0]],
    "peakMagnitude": [0, 0]
  }
}
```

The example abbreviates `observation` and `settings`. Actual v2 settings contain
every field in the table above, copied from the prepared engine, including
defaults for omitted assignments. They are runtime setup readback rather than
the generator's requested partial JSON. Enum settings use the exact documented
spellings and flags use JSON booleans. The C++ getter
`RealtimeSettings RealtimeEngine::settings() const noexcept` returns a value;
modifying a returned copy cannot change the prepared policy.

The nested `observation` retains every current scalar from
`RealtimeObservation`. This includes the prior v1 data and:

| Fields | Units and interpretation |
| --- | --- |
| `sourcePhaseSeeds`, `sourcePhaseAdvances`, `sourcePhaseReseeds`, `sourcePhaseFailures`, `sourcePhaseFallbacks`, `sourcePhaseTargetFailures`, `sourcePhaseGapFailures`, `sourcePhaseIncrementFailures`, `sourcePhaseClockFailures`, `sourcePhaseMissingFundamental`, `sourcePhaseIncoherent`, `sourcePhaseUnvoicedBreaks`, `sourcePhaseCappedSamples` | Literal event or source-sample counters. An expected unvoiced break is distinct from a failed target update; retain each counter separately. |
| `targetPhaseAlignments`, `targetPhaseUnqualified` | Counts for the earlier audible-target phase policy. |
| `sourcePhaseCaptureSample`, `sourcePhaseIntervalSamples`, `pitchEvidenceAgeSamples`, `pitchEvidenceOldestAgeSamples`, `pitchEvidenceNewestAgeSamples` | Source-sample coordinates, durations or ages, without converting them to output latency. |
| `sourcePhaseOffset`, `sourcePhaseTargetOffset`, `sourcePhaseLogicalKappaCycles`, `sourcePhaseDeltaBetaCycles` | Cycles, following the [source-phase policy](ROLLING100_SOURCE_PHASE.md). |
| `sourcePhaseIntervalMeanScale`, `sourcePhaseCoherence`, `sourcePhaseContributingChannels` | Dimensionless interval scale, coherence and channel count. |
| `sourcePhaseEnabled`, `sourcePhaseQualified`, `sourcePhaseRecoveryRequired`, `sourcePhaseTargetQualified`, `sourcePhaseClockUncapped` | Boolean mechanism state; qualification is local model qualification, not true-F0 certainty or listening acceptance. |
| `pitchYinConfidence`, `pitchCrossingConsistency`, `pitchWaveformAgreement` | Dimensionless diagnostic scores, not calibrated probabilities. |
| `pitchProvisional`, `pitchIntegerMultipleAmbiguity`, `pitchLowerFundamentalUnexcluded`, `pitchProvisionalAvailable`, `pitchConfirmedAvailable`, `pitchCrossingYinConflict` | Explicit provisional evidence and ambiguity flags. |
| `pitchConfirmedDespiteCrossingConflict`, `pitchConflictOverrides` | The optional precedence policy selected stable YIN despite contrary crossing evidence; the count records selected evidence publications, not audio samples. A nonzero count is an explicit conflict outcome, not proof of a correct estimate. |
| `analysisReferenceSwitches`, `analysisReferenceInvalidFrames` | Literal reference-selection event/frame counts. |
| `periodicExcitationL/R`, `innovationExcitationL/R` | Current linear sample amplitudes before final Drive/Mix/Output/Bypass. |
| `phaseTableSize` | Actual current phase-table length in samples; [adaptive transforms](ROLLING100_ADAPTIVE_CYCLE_TRANSFORMS.md) may select a different length per generation. |

Observation enums are integer codes in declaration order: `pitchSource` is
`none=0`, `crossingProvisional=1`, `fullRangeYin=2`; `analysisReferenceChannel`
is `none=0`, `left=1`, `right=2`. `sourcePhaseStatus` is `qualified=0`,
`unseeded=1`, `reseedRequired=2`, `invalidState=3`, `invalidBounds=4`,
`invalidInput=5`, `missingFundamental=6`, `incoherentChannels=7`,
`nonMonotonicClock=8`, `excessiveGap=9`, `excessivePhaseIncrement=10`,
`arithmeticFailure=11`.

`sourcePhaseC1` contains two original-source complex FFT coefficients as
`[real, imaginary]` pairs and the corresponding largest non-DC bin magnitudes.
They share the engine's common 2048-point coefficient scale, including adaptive
transforms. They are not independently measured full-output F0 or formants.

Both native exports have signature
`std::size_t query(AEffect*, char* destination, std::size_t bytes)`. A null
effect returns zero. A valid query returns the required byte count including
the terminating NUL. A null or undersized destination is untouched. Pass at
least that count to copy the complete JSON; the Python adapter permits at most
4096 bytes for v1 or 16384 for v2 and rejects schema, nonfinite or incomplete
v2 setup snapshots. No pointer to engine-owned storage is exposed.

All queries require the instance to be suspended and alive, with prepare/reset
and audio processing stopped. The exports do not lock or synchronize an audio
thread. JSON formatting and the detached getter run only when explicitly
queried, outside processing; this adds no callback logging, allocation or audio
queue. Version 2 is a private research ABI, not an automatable parameter or
serialized preset extension.

Agent054 built the actual native adapter with the complete combined candidate
settings, including adaptive transforms. Four synthetic native captures match
standalone output exactly; runtime settings match every requested setting,
v1 values match their v2 observation counterparts, and IDs, controls and zero
queue remain intact. Actual native buffer-boundary checks pass for both exports.
These tests cover only the stated synthetic/native cohort. They do not qualify
natural-vocal sound, physical hardware, listening or transformed-feature latency.
