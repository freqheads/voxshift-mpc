# Opt40 paired-FFT mirror-index admission

The isolated four-expression modulo-to-mask candidate passes focused native exact preservation and production-context ARM64 codegen admission. This is not a CPU-performance or complete-consumer qualification result.

The Cortex-A55 production translation unit retains five paired-FFT UDIV instruction sites in the baseline (four forward, one inverse). None remains in the candidate. All other UDIV function counts remain unchanged. See the two retained complete paired-function assembly excerpts, command/provenance JSON, and `mirror-index.patch`.

Each contraction setting produced 152,964,136 bytes per role from 389 snapshots of complete kernel arrays/work scratch and scoped fenv. Baseline and candidate transcript SHA256 hashes match exactly within each setting. All 886,660 existing numerical/transactional checks per run passed, with every power-of-two size 2 through8192, nine signal kinds, default/scaled inverse, overlap, invalid inputs and reset. Existing focused shared tests/example also pass. This test uses the active double sample type; no ARM runtime result is claimed.

Two setup/harness failures are retained. The first exact harness overwrote its own reference scratch, failed the baseline, and never ran the candidate. Separate scaled-inverse scratch corrected it while preserving the original tests/tolerances. The generated production assembly contains non-UTF8 DWARF data; byte-preserving decoding replaced the failed UTF8 inspection.

Root owns the pending complete-consumer gate and any later timing/publication. Source remains active at `/private/tmp/voxshift-opt40-mirror` on `codex/voxshift-opt40-mirror`, based on immutable3ef60db5648d3bdf6fcd728e77b0e7751f8469e3. No installed headers or consumer pin changed. No timing, device, install, merge or push occurred.

Bulk transcripts, generated executables, full translation-unit assembly and compiler caches are disposable after their hashes/excerpts and exact source/commands are verified here. The isolated Git worktree is retained for integration as instructed by root.
