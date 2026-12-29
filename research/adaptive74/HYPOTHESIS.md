# Positive refined-score extension of the existing harmonic policy

This is a separately versioned, default-off **source proposal**. It was prepared
without compiling or capturing audio. The baseline is the isolated Adaptive71
tracker `7bf88cd08b53e2fac8832d98bb2bfe2c28fc0fac05964c506f0101973dd7c615`.
The maintained tracker, Adaptive71/72 sources and their recorded failures remain
unchanged. A new qualification plan must be independently reviewed before
execution; this source record establishes no runtime or production result.

## Observed reason for this experiment

The completed, no-policy-change Adaptive73 diagnostic records 42 captures in
`evidence/adaptive73/diagnostic-run01/result.json`, SHA-256
`b67053ca1eab89cec08bb3291b4e712f0103e634df0c96000e5d9983302a23b1`.
For the two 48 kHz weak-110-Hz phases it observes 1,761 supported short fits and
8,785 eligible longer-family candidates, all failing the existing raw-center
factor-four comparison. Their longer-family quadratic fits report refined
status. This supports testing the score asymmetry; it does not prove that the
longer fitted score will qualify or that it identifies the fundamental.

The first cold witness still fails even with refinement: approximately
`shortFit=.0001799658`, `longFit=.0000604804`, so `shortFit > 4*longFit` is false.
The diagnostic is not a measured gain for this proposal.

The successful 44.1 kHz weak-fundamental case has 1,778 accepted Adaptive71
reranks whose longer fit reports `rawNegativeValue`. Requiring every old winner
to have a refined longer score would discard that supported correction. This
proposal therefore preserves every original71 winner before considering an
extension.

## One prospective policy

`VOXSHIFT_RESEARCH_YIN_REFINED_HARMONIC_EXTENSION` defaults to `0`, accepts only
`0` or `1`, and requires
`VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS=1` when enabled. OFF retains the
Adaptive71 code literally. Neither its raw-center rule nor its thresholds,
ordering, confidence expressions or diagnostics are replaced.

At each actual full-range publication, ON snapshots the original six counters,
calls the original71 policy unchanged, and considers an extension only if that
same call had a supported short fit and accepted no original rerank. An original
unsupported-offset, refused-fit or period-mismatch abstention is never revived.

The extension recomputes the short fit using DSP Lab's existing
`experimental::refineParabolicMinimum3Point(a,b,c,-.5,.5)`. It must report
`refined()`, a finite strictly positive value and a fitted period exactly equal
to the current original selected period. A changed arithmetic result refuses;
there is no fitted tolerance or fallback conversion.

The additional bounded scan considers only later troughs satisfying the same
original integer confidence and absolute near-global predicates. Their literal
existing refined/clipped periods must remain within the existing 35-cent
agreement rule of a rounded multiple 2 through 8 of the short period. Each
longer fit uses the same shared helper and half-sample bounds and must also be
refined, finite, strictly positive and exactly equal to that literal physically
clamped candidate period. Only then compare:

```text
shortFit.value > 4 * longFit.value
```

Keep the earliest new qualifier. The factor remains four, selected confidence
remains `clamp(1-b,0,1)`, and original stability/confirmation is applied afterward.
No factor tuning after capture is allowed. Original71 winners are never replaced
by an earlier or later newly refined candidate.

The shared API owns the quadratic arithmetic, magnitude/denormal/nonfinite
classification and refusal semantics. VoxShift owns this conditional ranking
policy and retains its original period arithmetic for the exact-period check.
No shared implementation is copied. The runtime pin stays
`58b0d3df78611089b80d910fad3a3295360c69d2`; helper offsets remain `[-.5,.5]`.
Zero/negative/refused fits are never clamped optimistically to zero, and bounds
are never shrunk until a score becomes positive. The separate physical-bound
fit idea is not combined with this experiment.

## Diagnostic API

ON only, `RefinedHarmonicExtensionDiagnostics` contains thirteen `uint64_t`
counts since prepare/reset. `refinedHarmonicExtensionDiagnostics() const
noexcept` returns a borrowed const reference: serialize reads with tick/reset
and copy inside the processing role. The counters do not feed selection.

- `baseEligibleWinnerPublications`, `baseAbstainedPublications`,
  `baseRerankedPublications`, `supportedInertPublications` distinguish the
  original71 routes before any new fit is attempted.
- `refusedShortFitPublications`, `shortPeriodMismatchPublications`,
  `qualifiedShortFitPublications` record short-fit revalidation.
- `eligibleFamilyCandidates`, `refusedLongFitCandidates`,
  `longPeriodMismatchCandidates`, `qualifiedLongFitCandidates`,
  `factorFourRejectedCandidates`, `acceptedPublications` record the bounded
  longer-family scan. Candidate counts cover the visited prefix through the
  earliest accepted extension; no unvisited candidates are called evaluated.

Required partitions are:

```text
baseEligible = baseAbstained + baseReranked + supportedInert
supportedInert = refusedShort + shortPeriodMismatch + qualifiedShort
eligibleFamily = refusedLong + longPeriodMismatch + qualifiedLong
qualifiedLong = factorFourRejected + accepted
```

The old six counters keep their original71-stage numeric meanings and must remain
exact against baseline. Under this extension they also serve as required
same-call route witnesses. The original71 comment that they are never policy
inputs applies to71 alone: they must not be optionally elided or independently
reset during74 processing. The new thirteen counters remain purely observational.
Actual final reranks equal old `rerankedPublications` plus new
`acceptedPublications`. A driver must not require the old count alone to equal
the new final changed-lag count.

## Prospective qualification and limits

Retain all original74 cases plus the separately prepared
[80 fractional-period pure-tone nulls](../adaptive73/FRACTIONAL_NULLS.md), under
both floating-point policies. Freeze their actual input/truth hashes and all
source/compiler/runtime identities before execution. Preserve startup, body,
internal silence, tails and callback framing; no favorable event or time trim.

Require exact literal71-to-74-OFF full observations/curves and old six counters;
exact protected raw evidence and curves OFF/ON; zero-reset and publication-only
counter accounting; and unchanged original71 winning lag/period/confidence at
each publication where that policy wins. Whole-stream confirmation may change
after a new earlier publication, so observe it rather than forcing it equal.
When no extension is accepted, require exact whole tracker observations, not
merely equal aggregate counts. Invalid selectors and missing-Harmonic71 scope
must be rejected.

Report absolute outcomes as well as joint newly-wrong, lost-correct, invalid and
inactive-availability masks. The old baseline can already fail newly added pure
nulls; preserving its wrong answer is not proof that the null passed. A pure
tone remains physically its authored F0 even when an integer longer period has
a smaller residual. Require nonzero intended 48 kHz activation and actual weak-
fundamental improvement; an inert candidate is not an accuracy gain.

Preserve weak-to-absent/noise controls, genuine note changes and all earlier71
transition failures. No previous-frequency anchor, lower confidence threshold,
new history, queue or resampling is introduced. The additional scan and shared
fits add work; callback efficiency and zero misses are unmeasured. Complete
engine, local vocal/listening, formant/pitch behavior, plugin formats, hardware
and concurrent-project deadlines remain separate gates before promotion.

This relative-score extension is local engineering. The underlying YIN method
is de Cheveigne and Kawahara (2002), DOI
[10.1121/1.1458024](https://doi.org/10.1121/1.1458024); this proposal is not
attributed to that paper and supplies no probabilistic F0 guarantee.
