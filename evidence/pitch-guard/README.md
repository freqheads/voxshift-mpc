# Pitch guard qualification

This study evaluates the opt-in automatic-correction guard described in
[the development guide](../../docs/PITCH_GUARD.md). Profile 0 remains the default
until the complete consumer meets its declared gates. Faster pitch decisions do
not reduce the shifted engine's 2,048-sample audio delay.

The [original synthetic policy](../../tests/fixtures/pitch-correction-guard-policy.json)
was frozen before testing natural vocals. Its accuracy, glide, step and stability
thresholds have not been relaxed. A separate
[addendum](../../tests/fixtures/pitch-correction-guard-policy-addendum-v1.json)
distinguishes a genuinely induced short-period error from an inconclusive input.
The natural-vocal and paired CPU studies have their own explicit scopes.

## Rejected candidates

These scalar reports retain failed results and source/binary identities. Their
source is immutable evidence; it is not necessarily the current implementation.
No natural recordings were used to tune these candidates.

| Candidate | Result that blocked qualification | Evidence |
| --- | --- | --- |
| A | Periodic vocal-style crests repeatedly dropped trust; glide coverage 1% and stationary correction range about 996 cents. | [Report](candidate-A.json) |
| B | Steady/glide behavior passed, but a brief input perturbation caused a high-confidence subharmonic to be trusted for 3 ms. | [Report](candidate-B.json) |
| C | Requiring 5 ms persistence universally rejected that subharmonic, but reduced glide coverage to about 74%. | [Report](candidate-C.json) |

Audio and dense control traces remain in ignored local measurement workspaces.
No listening verdict, hardware CPU result or sub-1 ms audio claim follows from
these diagnostic measurements.
