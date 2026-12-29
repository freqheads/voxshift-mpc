# Phase and source-model continuity experiment

This isolated composition investigates the pulsing that remains audible in
both target-level58 and component60 listening cases. It is not a production
renderer or an accepted sound repair. The maintained engine and installed MPC
plugin are unchanged.

`prepare64.py` composes two reviewed changes over maintained source2cd820:

- Birth61 aligns the new target's first harmonic to the old audible mixture at
  the current render tick. It reuses `CyclePhasePolicy`, preserves weak/stereo
  rejection, and changes target read offsets only.
- Source63 advances each valid generation's source-read phase from its captured
  source frequency. It preserves capture geometry and target carriers. Source
  prediction and the resulting gain/innovation can change; their original laws
  remain intact.

Both compile selectors default to0. The four explicit test roles are00,10,01
and11, with the birth selector first. No normalization, predictor replacement,
tracking override, worker, output queue or render-threshold change is included.
The analysis-only70Hz–15kHz filter and released56 entry rule remain unchanged.

The original `source-plan.json` and `observer64.cpp` are frozen. The separate
`prepare_contract_observer.py` adds an observer supporting the existing Mix0 and
Bypass null controls and reporting actual Bypass state. It does not modify the
engine or the original169 trace columns. Actual generation source phases and
target offsets enter the reconstructed reads once each; the inherited31-field
sidecar observes source clock lifecycle directly.

`attribution64.py` uses the pinned DSP Lab transport/workspaces/provenance and
the frozen60/63 experiment adapters. Its reviewed plan declares36 captures:
full local04/06 vocals with both trace settings for each role, stationary and
5Hz-AM synthetic controls, and identity/Mix0/Bypass controls. Captures use
44.1kHz/128, production arithmetic and accepted Float controls. The runtime58
header pin is distinct from the tools316 pin. No media is transferred off this
Mac or checked into Git.

Checks separate unchanged tracking/geometry/table/voicing fields from each
intervention's dependent fields. The gate classifier verifies the exact render
eligibility predicate before reporting reason counts and source energy. These
are policy observations, not speech ground truth or an artifact score. Output
harmonic projections are unfitted observations; the known source-pitch gate
does not certify output fidelity.

Controlled61 and63 passed their declared synthetic scopes. Full attribution,
listening, other arithmetic/settings/formats, hardware deadlines, concurrent
project load and production acceptance are separate gates. Use immutable
plan/result receipts under `evidence/blocked-pitch/dropout42`; do not rerun an
archived command into an existing output directory or replace failed captures.
