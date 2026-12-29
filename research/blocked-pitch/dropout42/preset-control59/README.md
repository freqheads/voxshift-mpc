# Exact preset control preparation

This preparation supports the required factory Deep House Drive15/Mix55 and
Drive15/Mix100 followups. New experimental58 vocal renders were paused after a
broader controlled test found a release-blocking regression. The separately
authorized SDK mapping-only check below is complete; private audio and PCM
bridges remain unrun. Candidate59 requires its own frozen source, review and
execution plan before those followups.

`sdk_controls.cpp` includes the existing SDK host implementation and uses its
loading/lifecycle functions. It selects actual factory program1 and changes
only Mix through the SDK text setter for the wet profile. It reads normalized
values from `AEffect.getParameter` and plain values through the documented SDK
vendor op3 into `float[14]`. Double-expanded17-digit values and raw32-bit Float
patterns are retained. Display captions or six-digit JSON are never used as
exact control values; inverse-mapped percentages can differ by a Float ULP.

The final gain, Drive and Mix arithmetic also needs an actual-SDK PCM witness.
The prospective execution therefore includes eight complete baseline bridges:
two profiles, two floating-point policies and two original clips. Those SDK
outputs must match the bare clean-engine observer byte-for-byte within each
policy. They supplement the48 role/TRACE captures rather than replacing them.
Four mapping-only queries run before private audio is opened.

The plan is
`evidence/blocked-pitch/dropout42/preset-control59-source-plan01/plan.json`,
SHA-256 `21c2cc2ebbd06bb000365bfa0f9a6d0589ffe3b2a368602cd5ab6797de877a79`.
Preparation reuses the proven2cd source, runtime58/65-header closure and all32
rolling definitions. Generic builds, Float transport, workspaces and process
handling stay in DSP Lab and the SDK; this helper supplies only VoxShift's
preset and parameter acceptance policy.

The later profile observer must add direct20ms output peak/RMS summaries and
descriptive final partial10/50ms-window scalars. Original primary results,
reported limitations and the failed58 policy remain unchanged. Nothing in
this source-preparation plan authorizes execution, installation or promotion.

A separate mapping-only grant has now completed successfully. Execution
plan01 SHA-256 is
`8b468b896fb364d27f5bb457d13eab7f9a36714920d401899df041bceff79b41`;
its result is
`evidence/blocked-pitch/dropout42/preset-control59-mapping-execution-run01/result.json`,
SHA-256 `94055c2481f34c15f2eb1f1621fb15491a47c9def850f40b5dacff9b96e338e5`.
Two actual native builds and all four mapping queries passed the finite/range,
bit-pattern, parameter/program and source/dependency checks. All scratch was
removed. No private audio, PCM bridge or candidate DSP rendering occurred.

The actual plain Drive readback is `15.000000953674316`, while the normalized
Drive is `0.15000000596046448`. Mix normalizes to `0.550000011920929` or `1`.
The normalized controls match across the two policies in this observation;
plain Output differs as expected: `-3.0000007152557373` in production and
`-3` with contraction off. Future role checks must use the exact saved bits
within each policy. Final engine arithmetic and the full vocal followups
remain separate, unrun requirements pending candidate59 qualification.
