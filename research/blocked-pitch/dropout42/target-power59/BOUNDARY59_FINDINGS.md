# Guarded selector 2: boundary and schema findings

The isolated source proposal uses a continuous `min(2, requestedScale)` rule
for valid positive finite supported energies. A request above two is reported
as `capLimited` and remains unqualified for exact source-power equality.
Default OFF, invalid-energy safeguards and proportional pitch/formant behavior
remain separate policies. The old selector 1 is retained in these experiments
only as a negative compatibility control.

The completed boundary run is
`evidence/blocked-pitch/dropout42/target-power59-boundary-run01/result.json`
(SHA-256 `1e7ff6b48a8b90d2a0124d186103b6b47d942a9b54645ad2f41a00f7b56540d0`).
Its status is
`schema_rejections_and_boundary_properties_passed_no_audio_qualification`.
The exact plan is `target-power59-boundary-plan02/plan.json`
(SHA-256 `e5e18bb04d6c01f4c30b81dbde3e56d1a77d3feceed5b4c0fb789a8a3f114923`).

Under both production and disabled-contraction policies:

- The incompatible 39-column observer is rejected with the intended schema
  error. Normal nonobserver and explicit version-1 40-column builds succeed.
- Frozen58 selector 1, new59 selector 1, new59 OFF and new59 selector 2 each
  execute 99 normal vectors and 12 safeguard/proportional corners.
- Selector 2 has no algebraic continuity violations. Both selector-1 controls
  reproduce 27 expected violations, and new59 selector 1 reproduces frozen58
  scalar summaries and rows exactly.
- Common stereo scaling, direct output and DC-byte checks pass.

The run completed in 17.73 seconds, executed no audio callbacks and removed
its owned workspace; its absence was independently checked. These are schema,
functional and algebraic findings. They establish neither audible continuity
nor callback throughput.

The separate seven-capture stress331 run repairs the retained identified
odd-source leakage regression: selector 2 measures -57.0223 dBr against the
unchanged -30 dBr objective. Its complete power40 ledger and 591 capped birth
table checks pass. A whole-clip applied-scale jump of approximately 1.8753 near
the low-energy tail remains in that record. No universal continuity claim
follows from the stationary analysis-window result.

The independent source review of `broad59.py` passed for executor SHA-256
`d2e382fdf9b7e6396f8a03cb51ad6597ecf3f75955e31f2d8366f28f83445cad`
and prospective plan01 SHA-256
`71d34da862107c3e3d960a02e22615e051b36175c0599dd7828c67bccd04fbec`.
Every inherited58 recipe, fixture/ideal hash, rate, stage, compiler definition,
objective, threshold, runtime inventory and execution bound matches the
original plan. The review covered explicit selector 2, observer sizing,
protected source equality, OFF complete bytes, independent table/counter
accounting, retained failures, suffix continuation and workspace cleanup.
This source review adds no audio or performance observations.

The maintained engine and every earlier listening session are unchanged.
Listening conclusions cannot transfer to selector 2 until the original04/06
full-PCM preservation bridge is complete under both floating-point policies.
