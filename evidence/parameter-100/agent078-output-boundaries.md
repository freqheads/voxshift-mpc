# P100 agent078: Output boundaries (source audit)

Result: the declared Output range is -24..+12 dB, but native Output has no
explicit NaN rejection. Ordered-comparison clamps bound finite out-of-range
values and infinities; NaN survives. This is a source finding, not an executed
malformed-control/state failure or passed safety gate.

`plugins/VoxShift/src/VoxShift.cpp:25` declares the linear float parameter;
`:16` computes `pow(10,get(Output)/20)`. In `framework/mpc_plugin.h:69`, NaN
fails both clamp comparisons. `toPlain`/`toNormalised` (:197-235) and
`setNormalised` (:519-526) have no finite check. Thus a direct normalized NaN
can remain in readback and become a NaN gain. `VoiceEngine.h:328,358,367`
copies/smooths that gain and multiplies the mixed signal without a final finite
fallback. Under these equations a subsequent finite target alone does not
clear NaN smoothing state; reset with finite controls does. The input defense
at :332 replaces nonfinite audio with zero and bounds finite audio to +/-8;
it does not validate Output. No native behavior was measured here.

State boundary: `mpc_plugin.h:652-689` rejects null/short/bad-magic headers and
checks record lengths, but applies preceding records before a later failure.
Its stored-normalized agreement check otherwise falls back to plain mapping:
NaN normalized plus finite plain can recover through that fallback; NaN plain
can propagate through the Output float mapping. Therefore neither clamp nor
fallback establishes general malformed-state safety. Agent082's boundary
audit is explicitly source-only; its valid restoration pairs do not qualify
malformed state, live restoration, or nonfinite automation.

Evidence scope: agent076 reports 24 static valid native rows, including both
endpoints, with 282 measurable channel/scope gains within 0.05 dB and 54
zero-reference observations inconclusive. No malformed Output/state rows were
adopted. `tests/test_parameter100_output.py` has nine analytic helper tests;
its invalid-control/audio checks reject nonfinite data in Python diagnostics,
without calling the native setter/loader. Those checks cannot prove the native
boundary. No tests, builds, plugin loads, audio reads or captures were run here.

Hash verification: all 11 agent076 `source_sha256` links match current files;
its baseline-report digest matches the retained report bytes. Agent082 plan's
framework and source-boundary-audit links also match (14/14 checks total).
SHA-256 bindings for this audit:

- agent076-output-baseline.json: `97bd1e267f8c8cbc790701663bda298e43fb536051ae6280e7a9b3ecf5f4c7d2`
- framework/mpc_plugin.h: `66855a26332c98e69d9e340c9f2a5d95cb2e5a394c3f034e8aae80f0795de782`
- agent082-state-boundary-audit.md: `2107e3841e6dc8b5b381269800ba27fa5897efdc70b639eac28f6bc45a5164f5`

Remaining limit: explicit native finite-value policy and malformed-state
qualification are still absent; preserve the measured valid-range gain law.
