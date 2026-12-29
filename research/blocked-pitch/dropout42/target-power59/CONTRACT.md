# Candidate59: continuous bounded target AC policy

This is a separate source-only proposal derived from frozen candidate58
`2a624c98366a528a84a2971655a65459b80d7d89788544a04edd9cdb89c71eaf`.
All58 source, plans, outputs, failed gates and listening sessions remain
unchanged. No compile, render, source/header integration, device action or
answer-key read is part of this preparation. Execution requires a reviewed
prospective runner and explicit coordinator approval.

## Retained failure and causal hypothesis

Original broad ordinal331 is 48 kHz, equal-H20 / 440 Hz, Pitch +12 semitones,
Formant -12 semitones, actual adaptive packed renderer. Its full input is 55200
frames: original50 ms prefix,1 s body and100 ms tail, including original5 ms
edge fades. The fixed analysis is frames21600..45600. Its source-generated
fixture, original source/table/protected hashes and existing independent
leakage objective must not change.

The literal clean2cd negative witness has complete PCM SHA-256
`10df4e6136c7fb9149fac0dd45b9b0d8d6a672b4e8da75cd91c27660e5b49baf`.
The failed58 ON witness has complete PCM SHA-256
`c1a3355a4dad41ac109de391b71daad7ceb4d1880925f9d491657f72fdc630d9`.
Their retained case JSON SHA-256 is
`d87f94654c15137f721a24832c7329cced5eb5a4b61a895cd904a288dbf59d95`.
The original odd-source-grid leakage changes from approximately -49.776 dBr
to -13.970 dBr against the unchanged -30 dBr gate. This remains a release
blocker, not a threshold to waive.

Within the fixed analysis support, the retained event ledger contains518
updates:220 matched approximately-two scalars and298 old alpha-one boost-bound
fallbacks, with220 transitions each way and a maximum step near0.999949.
Absolute per-update Es/Et sums were not retained in that broad trace, so their
exact values are unavailable. Ratios derived from matched scalars are only
derived diagnostics. The proposed causal intervention removes the finite valid
upper-bound jump; it does not establish that this is the only source of error.

## Explicit new setup policy

The isolated59 header temporarily retains the historical research API prefix
`TargetAcPowerPolicy58` for source comparison. Its new ON selector is
`boundedCarrierStereoMax2=2`. **Every59 ON harness must explicitly select and
assert value2.** Default `preserveExisting=0` remains off. Old
`matchedCarrierStereoMax2=1` remains only as an isolated negative-control
compatibility path; it must not enter any eventual maintained release.
The independent frozen58 header remains the authoritative old-policy control.
There are no new user parameters or parameter IDs.

Source/target support and all energy arithmetic retain58 exactly: supported
positive source harmonics use the same significance/output-Nyquist mask as
target construction; sum both channels' paired AC coefficient energies, and
keep full/removed source AC separately as diagnostics. With normal positive
finite Es,Et and their normal positive finite ratio:

```
requested = sqrt(Es / Et)
applied   = min(2, requested)
```

Requested values at or below2 remain `matched`, qualified for exact supported
AC equal power within the existing rounding bound. Requested values above2
use exact applied2 and new reason `capLimited` (numeric10), with
`qualified=false`. They are not alpha-one fallbacks and must never be counted
as exact equal power. Cap-limited target energy is `4 * Et`, with its remaining
deficit relative to Es reported. This is an explicit new bounded design policy,
not a hidden change to58's old gate.

All prior invalid/nonfinite/one-zero/subnormal-energy/subnormal-ratio/ratio
overflow/underflow policies retain exact applied1 and their original reasons.
Both-zero quiet remains unchanged. These boundaries can still be discontinuous;
continuous capping fixes only the valid finite upper boundary. Exact `P == F`,
including linked proportional shifts and identity, skips measurement/scaling.
DC remains exact; the common real scalar applies to both channels' non-DC
coefficients and target C1/peak metadata before the inverse. Transactional
two-channel commit, phasefalse/false scope, source/gain/voicing/tracker/prediction/
innovation/control clocks and zero output queue retain58.

The appended reason increases the reason-counter array from10 to11 entries.
A59 observer must use an explicit40-double per-commit schema, preserve reason
indices0..9 and append `capLimited`, and verify complete per-frame counter
ledgers. An old39-double58 observer is incompatible and must fail rather than
silently dropping the new reason. Source59 rejects an enabled old
`VOXSHIFT_TARGET_POWER58_OBSERVER_API` unless
`VOXSHIFT_TARGET_POWER59_OBSERVER_VERSION=1` is explicitly defined before the
engine include. This is a compile-time error, never a runtime overflow test.
The concrete old observer source declares `array<double,39>` and then pushes
every `targetAcPowerReasonCounts58_` element. Old58 has10 counters and is safe
with that observer; new59 has11, so the old body would write a40th value before
its runtime `at != row.size()` check. The header guard rejects that combination
before any body executes. No runtime undefined-behavior rejection is permitted.
Normal non-observer builds require no new macro. The new
`power59_observer.inc` statically checks11 source59 counters and40 output
columns before writing. It observes the actual prepared selector value;59 ON
must be2. Independent frozen58 negatives statically check10 counters and
append an explicit impossible-cap count0 in the new40-column wrapper; this
does not change their original46-column trace or old output hashes.

The prospective syntax controls are `reject_old39_observer.cpp` (must reject
with the explicit version/schema error), `accept_nonobserver.cpp` (must compile
without the new macro) and `accept_observer40.cpp` (must compile with explicit
version1/static shape checks). They are source-only here and require a reviewed
syntax-only execution plan; no diagnostic body runs as a rejection test.

## Mandatory prospective controls before any run

1. Boundary sweeps use predeclared normal Es/Et vectors around requested2,
   including exact2 and several representable values on each side, in ascending,
   descending and alternating order. Test several overall energy scales and
   stereo balances. Record requested/applied/reason/qualification. Applied
   scalars must be monotone/nonexpansive up to the declared floating-point
   rounding bound; valid requested>2 must always apply2 with capLimited,
   never1. Preserve exact DC and common stereo scaling. Do not invent a smoothing
   attack, hysteresis, fitted epsilon or output limiter. Compare the actual
   computed requested scale, not just the nominal input to a constructed sweep:
   Es/Et/sqrt can round a neighboring nominal value onto2. Include every valid
   capLimited row in continuity checks even though its exact-power qualified
   flag is false; invalid-energy fallback controls remain separate.
2. All prior invalid/quiet/zero/subnormal/overflow controls retain their exact
   alpha-one behavior and original reason. Exact2 remains matched; requested>2
   is explicitly unqualified for exact power. Both target paths and retune
   transaction/C1 checks remain required with each path's own baseline.
3. The original331 input and the clean/failed58 negative witnesses must be
   reproduced exactly before interpreting59. Candidate59 must satisfy the same
   independently calibrated -30 dBr odd-source-grid leakage gate, original
   25-cent pitch objective, unchanged protected source/gain/phase/eligibility,
   and unchanged first engagement. Retain all old failures and all new outcomes.
   Lower output peak/RMS alone cannot pass it. Both floating-point policies and
   the supported fixed2048 ordinary control are later declared controls, never
   replacements for the exact original48 kHz adaptive production witness.
4. Re-run every original full04/06 Drive0/Mix100 capture at both arithmetic
   policies with identical accepted SDK Float controls. Candidate59 ON must
   match completed58 ON **complete PCM bytes** before any existing audition
   conclusion may be reused. The prior58 review saw100% matched scalars below2
   there, but that observation is not a substitute for this direct gate.
   Preserve full startup/body/tails, all20 ms entries, source tables, clocks,
   metadata and original continuity thresholds. No listening key is read.
5. The remaining broad276 recipes, Drive15/Mix55 and Drive15/Mix100 full-vocal
   followups, actual SDK mapping/PCM bridges, CPU headroom, ARM/product hosts
   and human listening acceptance remain separate. A passing boundary scalar
   unit test or repaired331 does not establish universal artifact removal.

No59 result exists at source freeze. The existing58 audition remains an
unchanged58 comparison until the exact-PCM preservation gate succeeds.
