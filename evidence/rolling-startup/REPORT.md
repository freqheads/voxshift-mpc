# Startup24 callback evidence

Both candidates failed absolute cold callback admission and stopped by their
prospective case gate. All 20 untimed numerical/quiet-HF/applicable harmonic
quality cases, the exact old17-to-pin24 reference bridge, all 60 own preflights,
and the declared independent pitch checks passed before timing. No remaining
untimed case is admitted by those output checks.

| Study | Timed cases | Untimed cases | Timed + preflight records | Callbacks per side, cold included | Candidate / reference wall misses | Candidate wall max, ms | Audit checks / mismatches |
| --- | --- | --- | --- | --- | --- | --- | --- |
| simple24 | 7/20 | 13 | 84 + 60 | 96,180 | 2 / 0 | 6.015218 | 5,983 / 0 |
| full24 | 11/20 | 9 | 132 + 60 | 151,140 | 1 / 3 | 3.045054 | 9,538 / 0 |

The deadline is `128/44100 = 2.9024943310657597 ms`: actual SDK processing at
44.1 kHz and 128 frames, 242 cold/warmup plus 2048 measured callbacks per
process, six alternating AB/BA pairs per completed case. All callback rows,
including cold failures, remain in the independent audits and raw local files.
Untimed preflight rows have timing disabled and do not add deadline evidence.
Observed SDK callback durations do not count installed MPC app/audio underruns.

Simple24 stopped after `rich-110.5-p-12` with 7 timed and 13 untimed cases.
Candidate pair 0 callback 11 was 6.015218 ms wall / 5.978875 ms process CPU
(CPU 0→0); callback 12 was 5.814545 / 5.783459 ms (CPU 0→6). Reference had
zero misses in this window. The reference process reached CPU 6 by callback 6.
CPU 0 maps to Cortex-A55 and CPU 6 to Cortex-A76 in the retained cpuinfo. These
boundary samples do not establish migration timing, per-core frequency/load,
or a scheduling cause, and they justify no exclusion or revised threshold.

Full24 stopped after `rich-110.5-p+12` with 11 timed and 9 untimed cases.
Candidate pair 0 callback 11 was 3.045054 ms wall / 2.976458 ms CPU (CPU 0→6).
Three reference cold misses are also retained: callbacks 11/12 of
`rich-110.5-p-12` and callback 11 of `rich-110.5-p+12`. The candidate still
failed the absolute zero-miss gate. Zero measured-cohort misses per side
(86,016 callbacks for simple; 135,168 for full) does not erase cold failures.

The full candidate/plan prospectively prioritized `rich-110.5-p-12`,
`recovery110.5-p+12`, `recovery220-p-12`, `rich220-hf-robot-drive100`, then
the remaining original IDs once in original order. Its all60 preflights
retained original order. This is a different candidate in a separate quiet
window; do not pool the studies or attribute a cumulative speedup to them.
The exact remaining/timed IDs, all case/cohort wall and CPU statistics,
paired reductions and comparative gate failures are in each study's summary
and `per-case-callbacks.json`. Both comparative readiness and absolute
headroom outcomes remain false. Full's aggregate deadline-count comparison
among its timed cases alone passed; that narrower fact is not full admission.

Simple's 20/20 complete preflight outputs were byte-exact, and its native
functional source comparison was exact. Full passed 20/20 numerical gates
with 8/20 complete outputs byte-exact; its complete native source comparison
was nonexact. Both passed the unchanged source routing/lifecycle fixture.
These diagnostics are unfitted preservation checks under the recorded policy,
not independent formant accuracy, listening, automation or universal stability.
Static modes/controls only were measured; presets, per-callback automation and
Link changes were not part of this declared cohort. No backend execution
counters or exhaustive 61-case / worst-case bound is claimed.

Telemetry records wall/process CPU seconds and CPU before/after columns.
CPU sampling occurs outside the clocks. FP snapshots before load, after
prepare and after the loop all observed round-to-nearest and preserved caller
FPCR. They are outside callbacks. Existing SDK `ScopedDenormalsOff` sets FZ
bit 24 inside `internalProcess` and restores caller FPCR according to the bound
source; this is a source inference, not an internal FPCR measurement.

The published DSP Lab pin is `279796c2c4cf8f6195e7198a7105fdbc92a2ae02`
(`1.2.0.dev24`). Pin24 macOS CI failed in `tests/test_adaptive_runtime.py`.
The coordinator diagnosed mixed hardcoded Command Line Tools libc++ and Xcode
26.6 SDK headers, rather than a startup-kernel failure. A locally passing
harness correction remains unpublished dev25 source and still needs fresh CI.
This is a coordinator-reported diagnosis, not a CI rerun by the archivist.
Local installed-header/build/device evidence does not certify shared
cross-platform CI or promote that pin/defaults.

[Combined scalar summary](summary.json) · [all misses](all-misses.json) ·
[simple audit](simple/audit-result.json) · [full audit](full/audit-result.json) ·
[source and recipes](../../research/rolling-startup/README.md) ·
[commands](commands.json) · [local retention index](local-retained-records.json).

Small neighbor and same-index paired raw excerpts are in each study's
`miss-excerpts.json`; the complete raw streams, full numerical arrays and
recorded OWN output/control/FP identities remain at their indexed local paths.
Discarded synthetic audio cannot be independently rehashed now. Archived
hashes verify the retained records and their recorded output identities.
No audio, binaries, caches, environments or private payloads were copied.
[Cleanup candidates](cleanup-candidates.json) are a report only: nothing was
deleted, rebuilt, rendered, timed, merged, installed or deployed by this task.
