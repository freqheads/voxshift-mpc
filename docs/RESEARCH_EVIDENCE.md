# Published validation and local research archives

The repository contains maintained source, experiment recipes and reviewed
validation summaries. Immutable capture archives remain local when they contain
audio-derived sample values, large event ledgers, generated builds or rollback
packages. A JSON report can contain waveform samples even when its filename
does not use an audio extension.

The [archive catalog](../evidence/publication/rolling69-local-archive.json)
records relative artifact paths, sizes and SHA-256 identities without copying
their contents or private source-audio paths. Original local files stay at their
recorded paths and are ignored by Git. Reviewed summaries are published
separately. No raw result was rewritten to make a test pass.

Current published records include:

- [Mono processing and format verification](../evidence/mono/REPORT.md).
- [Analysis-only filter audit](../evidence/analysis-band70-15k-audit01/FINDINGS.md).
- [Evidence-cache preservation and timing limits](../evidence/adaptive67/REPORT.md).
- [Known-source tracking baseline](../evidence/adaptive68/baseline-run01/FINDINGS.md).
- [Adaptive endpoint summary](../evidence/adaptive69/summary.json),
  [independent cohort audit](../evidence/adaptive69/combined-independent-audit.json)
  and [maintained integration](../evidence/adaptive69/maintained-verification.json).
- [Maintained integration audit](../evidence/adaptive69/maintained-independent-audit02.json),
  which distinguishes executed checks from retained setup failures and a
  skipped renderer attempt.
- [CI compatibility closure](../evidence/publication/rolling69-ci-repair.json),
  including exact GCC stereo preservation, the current Live schema, actual
  macOS VST3 host checks and a separately retained local suite timeout.
- [Adaptive harmonic-selection measurements](../evidence/adaptive71/REPORT.md),
  which retain the weak-fundamental accuracy gain, failed transition gates,
  rate-specific limitations and separate renderer/CPU qualification status.
- [Low-note model-gate experiment](../evidence/adaptive72/REPORT.md), which
  separates fewer model interruptions from remaining carrier errors, tail
  timing and unqualified listening/CPU behavior.
- [Harmonic-rejection and confirmation-gap diagnosis](../evidence/adaptive73/REPORT.md),
  which observes the unchanged tracker, identifies the tested 48 kHz rejection
  predicate and separates unavailable pitch evidence from audio or callback
  interruptions.
- [Refined harmonic-score extension](../evidence/adaptive74/REPORT.md), which
  tests an isolated selector against known fundamentals and fractional-period
  pure tones. Absolute errors, continuity regressions and the reporting-only
  failed attempt remain visible; this is not production or deadline acceptance.
- [Harmonic proposal verification](../evidence/adaptive75/REPORT.md), which
  substantially reduces false lower-pitch choices while retaining failed
  transition, availability and zero-tail gates. The accompanying
  [header-origin correction](../evidence/adaptive75/HEADER_ORIGINS.md) identifies
  the historical parabolic helper's published source without changing earlier
  measurements or raw records.
- [Unchanged-tracker residual diagnosis](../evidence/adaptive76/REPORT.md),
  which reproduces62 archived captures exactly and identifies mixed-history
  counterexamples to two proposed rescue policies. Neither is promoted.
- [Studio Live continuity comparison](../evidence/reference76/REPORT.md),
  which records24 local captures, verifies accepted Live settings and retains
  the remaining level/envelope differences. It does not qualify rolling,
  listening or callback deadlines.

Historical recipes and reports can refer to full local plans, source snapshots,
captures or result files listed in the catalog. Those references establish
provenance; they do not promise that every local artifact is downloadable from
GitHub. Replaying an immutable research plan requires its matching archived
inputs and tools. Ordinary builds and maintained tests use the published source
and pinned dependencies described in the build guide.

Keep private recordings and rendered audio local. Before publishing new evidence,
review its contents as well as its filename: exclude waveform/stem samples,
dense observer matrices, credentials and private recording paths. Publish the
question, settings, source/input hashes, scalar outcomes, failures, limits and
cleanup status. Do not infer listening or callback-budget acceptance from a
build, numerical test or small aggregate metric.

See [validation](VALIDATION.md), [development](DEVELOPMENT.md) and
[DSP Lab integration](DSP_LAB.md).
