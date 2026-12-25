# Bounded magnitude25 callback failure

Full25 failed the declared cold callback deadline gate on its first timed case,
`rich-110.5-p+12`. Six AB/BA pairs completed;19 declared cases were not timed.
The candidate had2 wall/2 CPU misses; reference had4 wall/3 CPU misses.
All20 numerical/spectral/quiet-HF/applicable harmonic cases, exact old17-to-pin25
reference bridges,60 own preflights, calibration and12 independent output pitch
gates passed before any timing. Those output checks do not admit untimed cases.

The target is44100Hz/128frames: `128/44100` seconds, or2.9024943310657597ms.
Misses use inclusive `>=`. Each process retained242 cold/warmup+2048 measured
callbacks. The audit covers12 timed+60 preflight files and27,480 timed rows,
13,740 callbacks per side including every cold row:1,741 checks,0 mismatches.
All overall deadline-count/comparative/headroom flags remain false. The narrower
deadline-count comparison among the one timed case passed; it is not admission.

Candidate pair0 callback11 was4.428516ms wall/4.419625ms CPU (CPU0→4).
Pair4 callback11 was4.653688/4.630209ms (CPU0→5). Reference pair0 callbacks
11–14 were5.830310,6.520416,5.969732,2.919093ms wall; the final row was wall-only.
CPU endpoints occur outside clocks and do not establish migration timing,
per-core frequency/load or scheduling cause. No row is excluded or retried.
The candidate measured cohort alone had0 misses, mean1.351491ms,p991.508548ms,
max1.688804ms; that does not remove either cold failure. Do not pool this quiet
window with24 or claim a cumulative speedup.19 untimed cases remain unqualified.

FP snapshots all observed caller RNE and FPCR0 at recorded outside-callback
endpoints. The source/build/pin audit passed118 checks. Both source functional
variants passed5,078,198 checks with0 processing allocations/frees; complete
cross-output equality was false and is reported. These preservation diagnostics
are not independent natural formant accuracy, listening, automation, exhaustive
worst-case stability, installed MPC audio-underrun counts or physical delay.
Static controls only were measured. No internal execution counters are claimed.

The published shared pin is`b4796fbdd031515a6bb59392d12bafedd94d8603`
(`1.2.0.dev25`). Local pinned install/build/functional/device evidence is retained;
this archive performs no network/CI query and makes no cross-platform CI claim.

[Scalar summary](summary.json) · [all6 misses](all-misses.json) ·
[paired neighbor excerpts](miss-excerpts.json) · [raw audit](audit/audit-result.json) ·
[quality scalars](quality-scalar-summary.json) · [local full records](local-retained-records.json) ·
[commands](commands.json) · [source and privacy recipe](../../research/bounded-magnitude/README.md).

The complete raw callback streams, dense quality/calibration/context arrays and
recorded output digests remain local and hash-indexed. Archived±2 neighbors and
same-index opposite-side paired rows are excerpts, never replacements. Original
procedural synthetic output audio was discarded and cannot be rehashed now.
The reviewed private vocal workflow remains source-only in this archive.

[Cleanup candidates](cleanup-candidates.json) list only exact owned25 build/cache
paths, for separate owner review. Nothing was deleted, built, timed, rendered,
installed, restarted, transferred, pushed or deployed by this archival task.
