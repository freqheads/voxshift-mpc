# Minimal implementation map and observer compatibility

This lists specific reuse sites for a future mechanical port. It deliberately
does not supply an unreviewed, half-ported engine header. Literal2cd and all55
sources remain unchanged. The voice-specific policy copy is byte identical;
the generic DSP Lab solver is referenced by identity, not copied.

## Source sites

1. **Test-only setup guards and generation state.** Reuse55's ordinary-table,
   ordinary-reader, profile3/backend6/no-hybrid restrictions and current
   heap-staged setup. Define explicit default-OFF component selection in a
   future source recipe. Do not copy55's blanket rejection of released53:
   current2cd already contains the correct released56 predicate and keeps it.
   Add generation-owned raw source/target carriers only for their components,
   the existing64-line target cache, source peak/lattice, full significant
   target maximum and detached birth result. Use member/owned heap storage,
   not a new large callback/automatic object. Reset fields with validity.

2. **Target builders.** Reuse the exact target-line observation and full-array
   maximum-significant-order scan from natural55. Stage them with existing
   inverse/table validation and commit together only after both channels
   succeed. For an own-target-clock role, both packed and ordinary Nyquist
   predicates must use the actual captured/clamped playback law
   `h*min(.45,P*generation.sourceHz/Fs)*Fs`. Source bandwidth, envelope law,
   significance, ratio controls and rollback semantics remain separate.
   A target retune changes its coefficients/metadata without resetting an
   already valid generation clock.

3. **Clock lifecycle.** Immediately after unchanged global phase advancement,
   and before ordinary capture decisions, iterate each valid storage slot once.
   Reuse source51's `wrap(sourcePhase+sourceHz/Fs)` and physical54's
   `wrap(targetPhase+min(.45,P*sourceHz/Fs))`. Array slots, not old/current
   aliases, determine once-per-tick advancement. Seed a successful newborn
   only at final commit from that tick's already-advanced global phases; it
   first advances next tick. Failed tentative captures never seed or publish
   a valid phase. Valid clocks continue through temporary inaudibility.

4. **Birth reference and matching.** Before inactive storage reuse, snapshot
   both old target views at the would-be old render weight after clocks advance.
   The old mixture is audible exactly when prior voiced weight is positive,
   including a partial release. Reuse the existing55 `reference(...,true)`
   ordinary-correspondence option and `align` result with unchanged bounds.
   Build the candidate View from accepted coefficients, captured sourceHz,
   `targetPhase+phaseOffset`, lattice and complete maximum order. Apply only a
   qualified returned delta to the new target carrier. Keep all nonqualified
   fallbacks as such. Preserve `previous_=fullyReleasedEntry?next:current_`
   and the existing live-`hz_` blend length/capture interval limit literally.

5. **Actual reads.** In generation-owned source roles, replace only the old/new
   source phase arguments with their corresponding source carriers. In
   generation-owned target roles, replace only old/new target phase arguments
   with their target carriers. The existing reader adds the generation offset
   once. Preserve the actual `a+(b-a)*weight` expression, original gain
   recurrence, predictor, Float stems and output chain. Do not reconstruct a
   generation phase as elapsed-time-times-frequency or advance it twice.

6. **Explicit full corrected55 option.** Port capture50's basis choice and all
   its coupled geometry/analysis sites as a named separate option, using the
   current confirmed evidence and tracker. Do not replace current
   AdaptiveVoiceTracker or copy any refined/early-admission assignment. Use
   current released56 and70–15kHz unchanged. This full option has the larger
   declared source/capture/gain/innovation/voicing dependency budget; the
   smaller clock-attribution variants do not inherit its representation law.

## Current observer/oracle adaptation

Prediction60's observer preserves169 columns and reconstructs actual reads
with `selectedReader().readPeriodicWithPolicy<float32Fma,neon4>`. Its `reads`
helper currently assumes shared `inputPhase_`/`outputPhase_` for both
generations. It **cannot** be reused unchanged after this port: a successful
read at the wrong coordinate is not a successful stem proof.

The future observer must dispatch source and target phase arguments by the
actual component selection, while retaining the exact existing interpolation,
offset-once, posttick blend-weight reconstruction, prediction formula,
finite/64/identity overrides and separate-Float stem checks. Record actual
component selection and verify it after setup. Preserve the169-column order
and availability semantics; append a separately versioned bounded sidecar
for source/target carriers, birth/reference status and correspondence metadata.
Do not reuse the old39/40 target-power sidecars or old55's312-column observer
as an unchecked current ABI.

The actual current observer has no pre-overwrite or preinverse-coefficient
hook. Add explicit test-only read-only points there to retain the would-be old
audible target and actual accepted coefficient/cache lineage. Snapshot attempted
Reference status/order/margin before `align`'s early return, without changing
the original policy or its rejection. Bound rows/counters at compile time and
check the complete accepted-birth/retune ledger. An unavailable correspondence
or source phase is unavailable, never a favorable zero.

For crossfade accounting retain mathematical A+B+X, the actual
`a+(b-a)*weight` result, and their rounding residual; also retain separate-Float
periodic/innovation residuals. Alternate expressions are not required to be
byte equal under production contraction. A negative target cross term is
descriptive mechanism evidence, not a perceptual artifact score.

## Field and byte budgets to freeze before execution

| Role | Exact requirements | Dependent observations |
| --- | --- | --- |
|Literal/default/OFF observer|Complete PCM and original169, all original tables/metadata except explicitly new keys|New fields unavailable or explicit observer-only data|
|Target-only attribution|Tracker, controls, global clocks, source tables/reads, inModel, gain statistics and innovation; accepted geometry/voicing must stay exact or block interpretation|Target coefficients affected by corrected Nyquist, target reads/outModel, periodic/wet/output, new phase/reference metadata|
|Coupled clocks/current basis|Tracker, controls, global clocks, original capture geometry/opportunities and source tables; unchanged accepted geometry/voicing must be checked|Source/target reads, inModel, correlation/reference/modelGain, predictor, innovation/periodic/audio and new phase metadata|
|Full corrected55 composition|Tracker/selector/admission laws, control mapping/smoothing, global phases and raw-input/history ownership|Capture basis/N/start/period/support/spectra/envelopes/target tables, actual acceptance/timing and dependent model-valid/voicing/gain/audio histories|

All laws remain original unless listed as the chosen component. No protected
set is inherited blindly from55's231 or112 columns or prediction60's163-field
cross-role budget. Compute exact named fields for the new version, retain
every unexpected difference and stop interpretation on a failed bridge.

Initial physical comparisons use predictor60 selector0 only. Combining
selectors1/2 later requires a separately frozen cross-product and role-aware
stem proof. Do not read listening keys, overwrite sessions or transfer either
old55 or prediction60 listening conclusions to an unexecuted composition.
