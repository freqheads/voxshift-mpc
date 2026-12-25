# Failed dev26 cache-span callback study

The candidate failed absolute cold callback admission at 44.1 kHz / 128 frames
(`128/44100 = 2.902494331 ms`). It completed 12 of 20 cases with six alternating
AB/BA pairs each, then stopped prospectively after `rich-220-p-12`; 8 cases
remain untimed. Every process retained 242 cold/warmup plus 2048 measured
callbacks. The archive retains 144 timed and 60 untimed preflight identities;
329,760 timed rows remain local and hash-indexed.

The candidate has one cold wall+CPU miss: `rich-220-p-12`, pair 5, zero-based
callback 11, 4.296645 ms wall / 4.279334 ms process CPU, CPU 0→4. The reference has
nine cold wall+CPU misses; all ten rows, neighboring callbacks and same-index
paired records are preserved. Both measured cohorts have zero misses among
147,456 callbacks per side. Those zeros do not erase cold failures. CPU boundary
IDs do not prove a scheduling cause or justify exclusions.

All 20 exact candidate complete-output/accepted-control preflights match dev25;
all 72 timed candidate span checks also pass. All 60 own preflights, independent
pitch checks, all 20 unchanged numerical/local/quiet-HF/applicable harmonic
gates and the old17-to26 reference bridge passed before timing. Exact span
preservation is a comparison with dev25; the bounded Natural magnitude policy
already inherited from25 remains an explicit approximation relative to the
older reference. These checks are not listening or universal formant evidence.

The independent raw audit passed 12,279 checks with zero mismatches, and its
parent validation passed. Candidate deadline-count comparison among the timed
cases passed, while comparative readiness, absolute headroom and all 20 timing
completion flags remain false. Each per-case/cohort wall and processCPU
distribution and all six-pair differences remain in the retained scalar report.
Do not combine this window with earlier windows into a cumulative CPU claim.
These SDK observations do not count installed MPC app/audio-device underruns.

Immutable shared pin: `6dc91ba3e5f86f51a395425db09dfcb7249752be`.
The tested 14 source files per role and 27 definitions are exactly dev25.
The sole changed shared header is `runtime_cached_chebyshev_history.hpp`;
the shared implementation remains in its immutable package, without a local
fallback. The public native runtime default/off summaries each passed all 9
declared comparisons, including their emitted stream and independent probe
assertions. Their duplicated SDK dependency maps are factored losslessly and
original summary byte reconstruction is SHA-verified. Those finite native
checks do not qualify this failed MPC callback or untimed cases.

The initial unexecuted plan and blocked reviews are retained. Its old driver
source is reconstructed and SHA-verified. The reporting correction ensures a
failed span observation is persisted before raising; the fresh plan binds that
reviewed correction. No actual span mismatch occurred, so only source review
supports that failure-retention branch. FPCR/rounding snapshots are outside
callbacks: observed caller FPCR preservation does not directly measure internal
FPCR. SDK FZ scope remains a bound-source inference.

[Scalar summary](summary.json) · [all misses](all-misses.json) ·
[raw excerpts](miss-excerpts.json) · [all 92 span checks](all-span-preservation-records.json) ·
[independent audit](audit/audit-result.json) · [parent validation](audit/parent-validation.json) ·
[per-case/pair data](per-case-callbacks.json) · [quality scalars](quality-scalar-summary.json) ·
[public runtime reconstruction](public-runtime/reconstruction.json) ·
[source recipes](../../research/cache-span-runs/README.md) ·
[local raw index](local-retained-records.json) · [cleanup candidates](cleanup-candidates.json).

The discarded generated audio cannot be rehashed here; recorded OWN output
identities are verified against retained preflights and indexed raw records.
No audio/private recording manifests, binaries, caches or environments are
archived. Nothing was deleted, built, rendered, timed, installed, merged or
deployed by this archival task. Cleanup entries are candidates only.
