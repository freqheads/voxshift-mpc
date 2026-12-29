# Separate render-floor hysteresis hypothesis

This **default-off source proposal** was created and source reviewed before
compilation or execution, separately from the frozen adaptive71 tracker and
complete-engine experiments. Execution and acceptance status are recorded in
the accompanying experiment report. It changes
the model eligibility gate in a copy of `LowLatencyVoiceEngine.h`; it does not
change pitch detection, the analysis filter, PCM history or either adaptive71
threshold. The shipping source and installed plugin remain unchanged.

## Observed dependency

The maintained renderer requires current confirmed pitch at or above 110 Hz.
An estimate just below 110 revokes model eligibility and clears the model's
capture/initialization state. Re-entry can capture a fresh model. Correct
estimates within the tracker's 35-cent acceptance band can therefore repeatedly
cross the separate exact rendering boundary.

Adaptive71's complete-engine measurements are being recorded separately. Their
production-policy prefix shows that a corrected weak 110 Hz input with additive
noise can expose many correct-but-below-floor confirmations and additional
model withdrawals. The steady noiseless weak-fundamental case does not expose
that failure. These observations support a controlled gate experiment; they do
not prove that every audible pulse comes from this boundary.

## One prospective policy

`VOXSHIFT_RESEARCH_RENDER_FLOOR_HYSTERESIS` defaults to `0`, accepts only `0` or
`1`, and initially permits only synchronous common rolling/profile3/backend6.
OFF retains the original source predicate literally.

ON keeps the configured **entry threshold unchanged**. Once eligible, the gate
uses a separate release threshold computed at preparation:

```text
releaseHz = configuredEntryHz * exp2(-35 / 1200)
```

The 35 cents comes from the existing `AdaptiveVoiceSettings::stableCents`
default, rather than a newly fitted signal threshold. For the current 110 Hz
entry this provides a small interval below the entry boundary. It deliberately
extends eligibility within that interval after entry; it must not be described
as preserving the original strict render-floor behavior.

Every sample still requires **current** ready, voiced, confirmed, finite,
nonprovisional evidence and the original 1,000 Hz upper bound. The previous
eligibility bit chooses a threshold; it does not supply a previous frequency or
confirmation. Losing current confirmation immediately invokes the unchanged
release behavior. Reset clears eligibility, so a newly reset instance must pass
the original entry threshold again. A low note cannot enter by itself merely
because it lies within the release band.

The exponent is evaluated once at setup. There is one prepared double and no
new sample queue, audio history, allocation in processing, smoothing law,
detector cadence, filter or parameter/state field. This is a VoxShift rendering
policy; existing DSP Lab processing and comparison mechanisms remain shared.
A disabled gate retains the original ungated eligibility rule.

## API and required tests

The research-only `renderReleasePitchHz() const noexcept` returns the prepared
release threshold. Query it at a suspended boundary, as for `settings()` and
`renderRoute()`. `renderRoute().minimumPitchHz` continues to report the
configured entry threshold. A test observer must distinguish entry and release
thresholds; it must not label every below-entry estimate as a policy violation
when this research switch is enabled.

Before execution, independently review the source and freeze the recipe. Tests
must include literal/omitted/OFF source and full-output preservation under both
floating-point policies; invalid switch rejection; entry/release equality and
adjacent values; reset/reprepare; unconfirmed/nonfinite evidence; true changes
below the release band; cold notes below entry; and the unchanged upper bound.
Retain the original adaptive71 noise/weak-to-absent/genuine-step cases and all
failed tracker outcomes. Compare actual models, audible output and observer
OFF/ON equality without fitted gain, timing, phase or normalization.

Fewer model withdrawals alone do not establish better sound. Validate audible
continuity on authorized local vocal recordings and preserve any new phase,
gain or transition errors. Keeping a model active longer can add work, so
complete callback deadlines, cold starts, multiple instances and the user's
concurrent MPC workload require separate qualification. No CPU, zero-miss,
latency, listening, format or production-readiness result is claimed here.
