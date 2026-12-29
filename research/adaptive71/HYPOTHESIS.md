# Harmonic distinctiveness on the qualified boundary selector

Adaptive71 is a source-only, default-off rebase of adaptive70 onto maintained
tracker `d0534bc85041d82897d0b4c1d97ba974b38f9f1451b6b92e355d7e4ec0aeb6c8`.
It includes the qualified69 first-lag correction literally. All adaptive70
originals remain unchanged. No compilation, capture, timing, listening, device
action, installation, pin change or production edit is claimed by this proposal.

## Unchanged prospective ranking policy

`VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS` defaults to `0` and accepts only
`0` or `1`. OFF retains the current69 selector literally. ON runs one additional
bounded scan only after that selector has chosen an eligible voiced winner.

The short winner must have a successful finite, strictly positive shared
`experimental::refineParabolicMinimum3Point(a,b,c,-.5,.5)` fit. Keep strict
`double(shortLag) + fit.offset == actualSelectedPeriod`; no tolerance, clipping
substitution or optimistic raw fallback supplies evidence after a refusal.

Only later integer troughs already satisfying the original finite, absolute
near-global and integer-confidence predicates are considered. Their raw centers
must also be nonnegative. The short fitted score must be strictly greater than
**4 times** the later raw center. The later originally refined/clipped period
must be within the existing **35-cent** stability tolerance of a rounded integer
multiple **2 through 8** of the original short period. The earliest qualifying
later candidate wins. Confidence stays `clamp(1-b,0,1)`; all subsequent original
stability/confirmation applies. Factor4 is a prospective engineering policy,
not a probability or proven threshold; no post-capture tuning is permitted.

The shared helper owns generic fit arithmetic, input classification and refusal
semantics. VoxShift owns this relative-score/integer-period policy. Raw detector,
full normalized curve, original eligible count, history, filter, estimate cadence,
queue and past-frequency anchors remain unchanged. A chosen lag, confirmation,
carrier/model and PCM can change ON and require separate observation.

## Explicit runtime58 endpoint abstention

The immutable shared helper accepts bounds only within `[-.5,.5]`; larger bounds
return `rawInvalidBounds`. Qualified69 can select a first-lag offset near `-.9`
at44.1k or `-.8` at88.2k. This proposal does not pass those unsupported bounds,
reimplement generic fitting locally, broaden the API, or change a runtime pin.

Before fitting, ON compares the actual selected period's offset with `[-.5,.5]`.
A nonfinite or unsupported offset increments its explicit diagnostic counter and
leaves the current69 result unchanged. Supported first-lag offsets may still be
assessed. A positive fit that does not describe exactly the current selected
period is separately counted and refused; physical clipping and arithmetic
rounding are not fitted away.

Thus weak250Hz with dominant1000Hz H4 may be unsupported near the upper boundary.
Its endpoint activation/benefit gate remains **PENDING**, never a no-op pass.
Future44.1/48k weak250/H4 controls must expose this limitation and count abstention.
A separately reviewed shared API would be needed to qualify wider fit support.

## Diagnostic API

ON only, `AdaptiveVoiceTracker::HarmonicDistinctivenessDiagnostics` contains
uint64 publication counts reset by prepare/reset. The const/noexcept getter
`harmonicDistinctivenessDiagnostics()` borrows instance state: serialize reads
with tick/reset, and copy before releasing that instance's processing role.
No allocation, I/O or new audio history is introduced by the counters.

- `eligibleWinnerPublications`: calls with an original eligible voiced winner.
- `unsupportedSelectedOffsetPublications`: actual offset is nonfinite or outside
  the helper bounds; no shared fit is called and no selection changes.
- `refusedFitPublications`: shared refusal or nonfinite/nonpositive fitted score.
- `periodMismatchPublications`: a positive fit fails exact actual-period equality.
- `supportedFitPublications`: a positive exact-period fit reaches the later scan.
- `rerankedPublications`: a replacement; a subset of supported fits.

Required accounting is
`eligible = unsupported + refused + periodMismatch + supported`.
Observe reset epochs and actual publications. The counters do not feed policy.
ON adds bounded work; no efficiency improvement or callback acceptance is claimed.

## Future acceptance, still unexecuted

Root and independent source/immutable-recipe review must precede execution.
Require literal current69-to-omitted/OFF full field/curve preservation and invalid
switch rejection under production and disabled contraction. Keep all original20
and69 rate/boundary/mode cases, cold/body/tails, safety and no-added-error gates.
Require ON TRACE0/1 PCM identity before interpreting processor observations.

Require nonzero intended weak110/H4 rerank activation and selected/confirmed
fundamental improvement under both FP policies. Preserve pure440/physical-H4
nulls, true octave changes, absent-fundamental controls, held-H4 dominance,
strong F0, missing-H2/H3, glides/vibrato, AM/noise/silence, reset/reacquisition,
near ties, factor4 equality/adjacent sides, integer2/8 limits,35-cent seams,
negative/refused fits and zero centers. Record unsupported endpoint counts and
leave that activation gate pending. No wrong/subharmonic selection, false voicing,
lost correct coverage or delayed genuine note change may be hidden.

Existing68/69 sidecars assume `firstEligibleLag == actualChosenLag`. A valid71
rerank can make that false. A future observer must preserve the original earliest
eligible lag/count separately and validate the new chosen lag against this exact
policy; silently weakening the old assertion would conceal the intended change.

Use DSP Lab for reusable infrastructure. No pulsing repair, universal fundamental
truth, callback deadline/zero misses, transformed response or production readiness
is established. [Adaptive70](../adaptive70/HYPOTHESIS.md) retains original context.
YIN: de Cheveigne and Kawahara (2002), DOI
[10.1121/1.1458024](https://doi.org/10.1121/1.1458024). This relative policy is local
engineering and is not attributed to that paper.
