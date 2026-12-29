# Target-only unity applied-gain diagnostic

Preparation only. This is not a release candidate, amplitude correction,
shared-unity repeat or energy-estimator implementation. The current
target-level58 listening response remains both-pulse/both-pulse. No62 listening
or processing result is claimed.

The baseline is literal current2cd under the already proven full32 definitions,
runtime58/65 headers, production FP, 44.1 kHz/128, pitch-analysis70 Hz–15 kHz and
actual `rollingSettings()` model-gain time constant350 µs.

| Compile selector | Source prediction | Applied target signal |
| --- | --- | --- |
| 0 | W·g·inModel, unchanged | W·g·outModel, unchanged |
| 1 | W·g·inModel, unchanged | W·outModel |

The original correlation, reference and calculated gain recurrences remain
literal. `modelGain` remains observable and unchanged, including its0/4 clamps.
All source and target table reads/construction, tracker, carrier phase, W,
eligibility, capture/generation and downstream Drive/Mix/Output/Bypass laws
remain unchanged. The finite/64 and identity overrides remain in their original
positions. Any safety override reached by this diagnostic is a retained failed
control, not permission to hide changed periodic output.

Only original169 fields periodic L/R, wet L/R and output L/R may change.
Innovation L/R, dry L/R and the other161 fields must be bitexact. In particular,
all calculated gains and their correlation/reference trajectories are exact.
Both source/target Float table files and all clocks/masks must remain exact.

The observer derives from reviewed60 and retains the original169 fields. Its
role-aware reread applies only the changed target multiplier, then the same
safety/identity rules, and compares actual separately narrowed Float stems.
Five per-frame Float64 predictor values are written to `.targetgain62`:
`frame, original_predicted_l, used_predicted_l, original_predicted_r, used_predicted_r`.
Original and used predictions must be exactly equal in both roles. Metadata
records actual `target_gain_selector`0/1 and `predictor_sidecar_columns`5;
actual Bypass is reported. No production shadow-state instrumentation is added.

The intended first cohort reuses original full04/06 Drive0/Mix100 controls,
production FP first, both roles×TRACE0/1: eight private-vocal captures and four
builds. The same binaries can serve four TRACE1 known stationary220/5 Hz AM
captures and six TRACE0 identity/Mix0/Bypass controls,18 captures total, serial
under300 seconds. Use the existing60 fixture/synthetic/control recipes, source
proofs and DSP Lab Float capture/workspaces, not a new ABI host or framework.
The final executor and plan require review and separate execution release;
this source preparation authorizes no compiler or renderer.

Compare the actual target-unity engine output and stems. Do not add exported
components offline and claim that proves the engine. The derived component60
files motivate this intervention but do not replace its invariants, Float
rounding, safety, output-chain or functional-control checks.

The older shared-unity experiment changed both source prediction and target
output and worsened level witnesses. This intervention holds prediction and
innovation exact to separate target-level gain from source subtraction. It
does not repair W/model-valid withdrawals, source phase mismatch or target-table
level errors. Unity can remove useful amplitude tracking or swell noise and
transients, so this remains a diagnostic even if a local dip improves.

No key, device, install, restart, default, Git or pin change is authorized.
