# Candidate58 first-stage results

The optional candidate is still isolated; no maintained DSP source, install or
default changed. Its reviewed header SHA-256 is
`2a624c98366a528a84a2971655a65459b80d7d89788544a04edd9cdb89c71eaf`.
These are first-stage structural/functional controls, not broad sound-quality,
pitch/formant, listening, CPU or production acceptance.

## Complete supported run

`evidence/blocked-pitch/dropout42/target-power58-unit-run02/result.json`
has SHA-256 `807e526aeb26fafcae3fc44e87f50d2187a785c2eada2a580de56f19f204037e`.
The exact prospective unit plan is `target-power58-unit-plan04/plan.json`,
SHA-256 `9a507f29f1c93e7a9ef677d83504e40e75f205816c89b0741a149f6e10c1e16e`.
Execution finished once, exit 0, in 34.69 seconds under the 180-second bound.

All 12 builds completed: packed adaptive / ordinary fixed2048, production /
explicit contraction-off, and literal clean2cd / candidate OFF / candidate ON.
Both paths retain the same original 32 flags, blocked backend6, heap1 and
paired1. Only their setup transform mode differs. The actual-tune property
records confirm N512 for the adaptive fixture and N2048 for the ordinary one.
No unsupported adaptive/paired0 claim follows from the fixed2048 result.

The original 24 actual capture/release/reentry controls pass in every build
(288 case observations). Each ON build passes 31 additional scalar, AC/DC,
independent target-table AC/C1, non-unity coverage and transaction controls
(124 property observations). Actual target retunes occur after real tick
acquisition. They are explicitly friend-triggered controls, not a test of
64-sample automation cadence or arbitrary-vocal tracking.

For each path and arithmetic policy:

- Candidate OFF complete synthetic PCM, emitted model files and complete
  summaries equal its literal clean2cd baseline exactly.
- Candidate ON complete neutral, Mix-zero and Bypass PCM equal the baseline.
  Source bytes in every emitted current-model regression artifact also match.
- Each rate, 44.1 and 48 kHz, has two actual matched **non-unity** target retunes.
  Thus the measured energy check is exercised, rather than passing solely via
  unity or fallback cases.
- The largest independent Float-table AC relative error is `5.044e-9`, below
  the prospectively fixed `32 * epsilon(float)` bound (`3.815e-6`). This is a
  table Parseval/narrowing check, not a wet/output RMS guarantee.
- The finite second-channel DC65 diagnostic passes the AC-power prepass,
  stages channel zero, then fails the existing second-channel inverse-table
  range validation. Both old target tables, C1, all power metadata, P/F ratios,
  timestamp and reason counters remain unchanged.

Each ON property's two-rate actual-retune set also contains two formant-down
cases whose requested boost exceeds two. They retain the exact alpha-one
`boostBound` fallback and explicitly unqualified/null energy result. Across
the four ON builds, all eight such property outcomes remain in the report;
they are not counted as equal-power matches. The unit report retains their
source/target sums and applied scale. Complete per-capture requested-scale and
reason-counter histories for the longer audio cohorts remain a separate
broad/natural observer requirement, not an observation made by this unit test.

All disposable binaries, copied SDK/source/runtime trees, synthetic PCM and
model files were removed by the DSP Lab workspace. The report records
`owned_workspace_removed=true`. Sources, plans, scalar JSON, dependency
receipts and the original failed attempt remain.

## Retained failed attempt

`target-power58-unit-run01/result.json` stopped after 17.43 seconds. Its packed
production/off controls passed, then the literal baseline's ordinary-path
build rejected `paired_real_FFT=0` because the existing blocked backend requires
paired1. No ordinary render occurred in that attempt. Cleanup completed.

No production guard was weakened. The prospective scope was amended before
the fresh supported run: fixed2048 setup reaches the ordinary target builder
with the same complete original flags and its own literal baseline. Earlier
source proposals and executed unit recipes are preserved under `revision01`,
`revision02` and `unit-revision01` through `unit-revision03`.

## Remaining gates

The declared 108 stationary and 168 moving AM/continuity recipes, full 04/06
vocals, complete per-commit telemetry, independent intended pitch/formant and
sideband objectives, listening acceptance, callback headroom, ARM/product-host
qualification and production integration remain separate. Passing these unit
controls does not show that the policy removes vocal pulsing or preserves
perceived shift strength. No threshold or comparison was loosened.
