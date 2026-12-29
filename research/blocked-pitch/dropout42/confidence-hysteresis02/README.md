# Confidence continuation: isolated source-only proposal

This patch is uncompiled and unexecuted. Root approval is required before
compilation or behavioral checks. Production source, shared pin, defaults,
device state and installed plugin are unchanged.

The protected `original/src/` is the exact 16-file ARM02 source inventory.
`candidate/src/` adds the policy with default release equal to entry, 0.90.
`opt-in85/src/` additionally sets release to 0.85 at the existing quiescent
engine prepare site. The two changes are separately reviewable in
`policy.patch` and `opt-in-release85.patch`.

The prospective source/patch hashes and qualification order are frozen in
`evidence/blocked-pitch/dropout42/confidence-hysteresis-plan02/plan.json`.
`PROSPECTIVE_UNIT_CASES.json` is a test plan, not executed test evidence.

## Why the second draft exists

The first draft changed only downstream confirmation. It would be inert for
the installed earliest-near-global policy: the original entry resolver already
sets `fullRangeSelection.voiced=false` below 0.90. That uncompiled draft remains
retained as a failed source hypothesis; it is not a tested candidate.

V2 leaves the original entry resolver body and its raw result, selected lag,
global minimum and trough counters untouched. An optional separate release
resolver runs only on current YIN publications, with all of these conditions:

- Release is below entry and the immediately preceding actual result was
  confirmed.
- Current raw YIN remains ready, voiced and above the existing silence floor.
- The first trial uses the installed stable-YIN precedence setting; opt-in with
  `preferStableYinOnCrossingConflict=false` is explicitly rejected.

If a fresh entry-selected result exists, it takes priority. Otherwise the
release resolver reuses the current complete CMNDF and already computed global
minimum. It applies the same range, near-global gap, trough and refinement rules
at the release threshold. It computes no new pair differences and does not
reuse an old frequency. It counts relaxed candidates only in separate fields.

## Continuation and evidence

At the original estimate event, the original 35-cent neighbor comparison is
shared between entry stability and continuation. Ordinary samples gain no new
logarithm. The original entry counter still resets below entry; continuing
confirmation does not fabricate two high-confidence entry estimates.

Continuation also requires prior actual confirmation on every sample. Current
candidate confidence below release, missing/unvoiced/silent/numerically invalid
evidence, reset, or a selected neighboring note beyond 35 cents releases it.
After release, a 0.85–below-0.90 candidate cannot acquire confirmation by itself.
The confirmed frequency, confidence and evidence timestamp always come from
the current accepted publication. This is a model qualification policy, not a
guarantee of the physical note or octave.

Default release equal to entry never calls the new resolver and retains the
literal old entry-stability branch. The ordinary constructor starts at
0.90/0.90. A caller changing entry after construction must explicitly choose
release too: equal for ordinary policy, lower for opt-in. Validation requires
finite `0 < release <= entry` and the first-trial precedence restriction.

New public diagnostic fields explicitly expose the release result/lag/troughs,
resolver use, reuse of an entry selection, current continuation qualification
and actual hysteresis use. Raw entry-derived crossing agreement and conflict
fields retain their meaning. For a separate relaxed release candidate,
`confidenceReleaseCrossingAgreementAssessed=false` makes clear that those raw
fields do not constitute a new crossing-agreement measurement. The restricted
stable-YIN precedence prevents silently weakening a crossing veto.

## Required checks before a claim

First review source and validation boundaries, then run the prospective unit
cases. Default equality needs complete original field/curve and consumer-output
comparisons under production and disabled contraction; new diagnostic fields
must be compared separately from the unchanged original schema. Opt-in needs
same-clock trace evidence that eligible confidence-only withdrawal occurs on
the actual inputs, followed by pitch/formant/stereo/response, state/reset,
automation, alias, lifecycle and CPU qualification.

The relaxed scan adds work when invoked. No unchanged-CPU claim is made.
Nothing changes tracker history, estimate cadence, callback size, or output
queue by source intent, but none of those contracts is qualified by a source
proposal alone. This cannot cure a 110 Hz boundary gate or a lost/unvoiced
estimator result merely by retaining an old note. No improvement is promised.
