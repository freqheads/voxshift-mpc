# Authoritative execution status for release85

The unchanged `README.md` beside this note describes the proposal at its
pre-execution preparation stage. Its statement that the policy is uncompiled
is historical and is no longer the execution status of these exact sources.
The original text remains unchanged, SHA-256
`6d32e4e53530248a985adc58cc27c55c14c7706141d76e307f71c376d1c2515b`.

The current local candidate was compiled and executed in the retained
[tracker04 result](../../../../evidence/blocked-pitch/dropout42/confidence-tracker04-run01/result.json)
and used unchanged in the later
[tracker05 matrix](../../../../evidence/blocked-pitch/dropout42/confidence-tracker05-run01/result.json).
This is verified by exact content identities, not similar directory names:

| Present artifact | SHA-256 | Matching executed-plan binding |
| --- | --- | --- |
| `candidate/src/AdaptiveVoiceTracker.h` | `2e54332f650da7b3f376d84b9a0929b14c88f80ced26d05a0d3f93bd4ec4b83d` | tracker04 `roles.release85.source_inventory`; tracker05 `role.source_inventory` |
| `current-curve-release85.patch` | `d68acf93a2c27f361e7f40f8fa1cbf6063afc1d390af2ee510f1ef7cb86f2e1b` | tracker04 `patch_sha256` |
| `confidence_release44.cpp` | `3a018103c9226ec3074070e7cb8ed68ab2a5865de0f794ecdab53ab96c828695` | tracker04 `probe_sha256`; tracker05 `probe04_sha256` |
| `PROSPECTIVE_PLAN.json` | `3126c86c2df950f6d0adad290ffd973fa228b9dd00bf67cd65b9841e6f92191b` | tracker04 `frozen_policy_sha256`; tracker05 `policy04_sha256` |

The [tracker04 execution plan](../../../../evidence/blocked-pitch/dropout42/confidence-tracker04-run01/execution-plan.json)
has SHA-256 `351813ca30fd03429e7ac0fa503ac856e0cab6c6ae7e963e4ec434a3edaefd4e`.
Its result has SHA-256
`03b0442ac69f6fbedea17490bbf2fd95ac4bd611007cfc0810c602785749a7ad`
and status `all68cases_original_and_release85_completed_both_FP`.

The [tracker05 execution plan](../../../../evidence/blocked-pitch/dropout42/confidence-tracker05-run01/execution-plan.json)
has SHA-256 `a359e30eaa256bbe8c514dded0e4f28b634b1db9c1d64309ac691561055fd739`.
Its result has SHA-256
`76790328cf274bf4463bba87b3e577839618a552488a174a632a4fa79f772ac9`
and status `same68_four_selector_release_arms_completed_production_FP`.

The executed matrix found that global/unset to global/release85 added zero
correctly confirmed samples, 2,175 wrong-by-more-than-35-cent confirmations and
244 confirmations during silent source. First-threshold/release85 gained some
correct samples but also introduced wrong and silent-source confirmations.
See the retained [04 findings](../../../../evidence/blocked-pitch/dropout42/confidence-tracker04-run01/README.md)
and [05 findings](../../../../evidence/blocked-pitch/dropout42/confidence-tracker05-run01/README.md)
for the complete scope, controls and failures. These are tracker decisions,
not audible-error or callback-miss counts.

Consequently this exact current-curve proposal must not be revived as an
untested alternative merely because its source README predates execution.
Historical captures used their declared analysis filters and settings; they do
not constitute a fresh test of the current mono/filter working tree. A new
mechanism needs a separate rationale and prospective checks rather than another
threshold sweep. This note changes no historical artifact, source or policy.
