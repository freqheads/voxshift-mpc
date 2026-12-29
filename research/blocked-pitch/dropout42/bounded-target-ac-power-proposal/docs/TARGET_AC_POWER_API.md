# Rolling target-carrier AC power API draft

This API belongs to the optional source proposal. It is not a released engine
contract and has not passed prototype-to-clean preservation checks.

## Setup policy

```cpp
enum class vox::TargetAcPowerPolicy {
    preserveExisting = 0,
    boundedCarrierStereo = 1
};

vox::RealtimeSettings settings;
settings.targetAcPowerPolicy = vox::TargetAcPowerPolicy::preserveExisting;
```

`RealtimeEngine::prepare(sampleRate, settings)` copies the policy at a serialized
setup boundary and resets the engine. Changing the caller's settings afterward
does not change the prepared engine. `reset()` clears policy observations and
counters but retains the prepared policy. Invalid enum values cause
`std::invalid_argument` during preparation.

`preserveExisting` is the default. No maintained renderer selects the new
policy. An isolated qualification harness may explicitly supply
`boundedCarrierStereo`, using the complete recorded composition in
`source-proposal.json`. No host parameter, saved-state field or runtime menu
selects this policy.

## Calculation

For a target generation with different exact pitch and formant ratios, the
bounded policy measures supported non-DC source coefficient energy `Es` and
corresponding unscaled target coefficient energy `Et`, pooled across both
channels. Support follows the existing significance, source-harmonic and
physical output-Nyquist rules. Full source AC energy is recorded separately;
removed harmonics are not treated as target-supported energy.

For positive finite normal energies and a positive finite normal `Es / Et`:

```cpp
requestedScale = std::sqrt(Es / Et);
appliedScale = requestedScale > 2. ? 2. : requestedScale;
```

This describes the policy. The implementation retains the prototype's original
arithmetic expressions, accumulation order and explicit guards. A common
positive scalar multiplies all non-DC target coefficients in both channels and
their target-C1 metadata. Bin zero remains unchanged. No additional FFT, output
queue, lookahead, sample-rate change or processing thread is introduced.

These are spectral coefficient energies, not final-output RMS or perceived
loudness. The existing common coefficient normalization is 2048 even when the
adaptive table length differs. Actual capped target-table AC is compared with
`Et * appliedScale * appliedScale / (2048 * 2048)` by the independent test
observer. The audible result still includes the existing model gain, voicing,
periodic/innovation sum, Drive, Mix, Output and Bypass.

## Observation semantics

`TargetAcPowerObservation` stores `sourceSupportedAc`, `targetSupportedAc`,
`sourceFullAc`, `sourceRemovedAc`, `requestedScale`, `appliedScale`, `status`,
`measured` and `qualified`. Energy fields use squared coefficient units;
scales are dimensionless. The per-generation observation and cumulative
status counts remain private engine state accessed only by the existing
test-friend mechanism. This proposal adds no concurrent observer API.

| `TargetAcPowerStatus` | Applied behavior |
| --- | --- |
| `disabled` | Existing coefficient path; no measurement, scale 1. |
| `proportional` | Exact pitch ratio equals formant ratio; existing bytes, scale 1. |
| `quiet` | Both measured supported energies are zero; scale 1. |
| `matched` | Valid requested scale at most 2; apply it, `qualified=true`. |
| `nonfinite` | A measured energy is nonfinite or negative; safe scale 1. |
| `sourceZero` | Only source supported energy is zero; safe scale 1. |
| `targetZero` | Only target supported energy is zero; safe scale 1. |
| `subnormalEnergy` | A positive energy is subnormal; safe scale 1. |
| `invalidRatio` | Ratio/square-root validity guard fails; safe scale 1. |
| `capLimited` | Valid requested scale exceeds 2; apply exactly 2, `qualified=false`. |

`qualified` alone is not an audible-quality verdict. An exact supported-energy
matching claim requires `status == matched`. The proportional and quiet paths
are qualified null policies. Capped and invalid-energy outcomes do not claim
equality to source power. Continuity at the valid scale-2 boundary does not
establish continuity across silence, subnormal or other safeguard transitions.

## Ownership, allocation and timing

One serialized owner prepares, resets and processes an engine. Do not query or
change private state concurrently with processing. Policy storage is fixed
engine/generation state; target updates use the existing scratch storage and
allocation-free commit path. Existing heap preparation remains a separate
default-off setup option.

The packed path measures alongside target coefficient construction. The
ordinary path repeats coefficient/envelope evaluation for measurement; it does
not add FFTs, but its additional CPU cost requires independent qualification.
Neither a zero output queue nor this API promises a callback deadline or faster
pitch acquisition.

The private diagnostic opt-in is
`VOXSHIFT_TARGET_AC_POWER_OBSERVER_API=1`, with explicit
`VOXSHIFT_TARGET_AC_POWER_OBSERVER_VERSION=1` before engine inclusion. A writer
must assert the actual ten-status array and its own complete row size before
writing. Historical numbered prototype writers cannot be reused unchanged.
