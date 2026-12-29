# Current-source generation-owned source clocks

This source-only proposal starts from exact maintained header
`2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e`.
It ports only the generation-owned source-clock mechanism from the isolated
source-clock51 experiment. It does not port that experiment's capture basis,
tracker/refined selector, target clocks, target alignment or gain intervention.

`VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK` defaults to zero and accepts only 0/1.
OFF contains no new generation field or reset/advance work. Removing the six
guarded insertions reproduces the exact maintained source text. A complete
compiled PCM/169-field bridge remains required; this text proof is not a build
or audio result.

The enabled diagnostic requires explicit test access, the common
profile3/backend6/paired1/heap1/no-hybrid composition and ordinary table/reader
storage. The future harness must use the complete frozen definition set, normal
serialized tick with external guidance null and analysisOnly false, and the
unchanged rolling factory's phasefalse/false policy. Other compositions remain
unsupported rather than silently combined.

## Clock lifecycle

Each accepted generation owns one raw pre-offset `sourceReadPhase`, in cycles.
Its captured `sourceHz` remains the existing live/smoothed capture basis.

1. Global input/output phases advance through their unchanged expressions.
2. Every distinct valid array slot advances once using
   `wrapPhase(sourceReadPhase + generation.sourceHz / rate_)`.
3. Ordinary capture selection/construction runs unchanged. Only after all
   acceptance succeeds does a newborn seed `sourceReadPhase = inputPhase_`.
4. That newborn first advances on the following ordinary tick. A target retune
   does not reanchor the source phase. Both valid slots continue through gate
   release and periods when audible source-table reads are suppressed.
5. Reset clears the new phase together with generation validity.

The slot loop prevents aliased current/previous references from advancing the
same generation twice. The stored phase is not an already-offset coordinate:
the existing reader adds `generation.phaseOffset` exactly once. No phase is
reconstructed from elapsed samples, capture time or a wrapped carrier delta.

## Narrow changed dependency

Only the two ordinary source reader phase arguments use these raw generation
phases. Target reads still use global `outputPhase_`. Source/target tables,
capture geometry/start/basis/N, envelopes, source-history/cache, global phases,
tracker/selector, 70 Hz–15 kHz analysis, P/F controls, capture opportunities,
the released56 entry rule and blend scheduling retain their existing code.

The gain **law** remains the same. Changed source reads can change inModel,
correlation/reference, model gain, innovation and therefore the gain-dependent
periodic/wet/output samples. Those trajectories are outcomes, not equality
requirements. Raw target reader values and construction/table bytes must stay
exact. Do not claim that this change isolates target continuity or preserves
every periodic sample.

No extra reader, interpolation or FFT call, output queue, lookahead, thread,
quality parameter, saved-state field, dependency-pin change or automatic
enablement is introduced. A prior natural-vocal failure is not repaired merely
by transplanting this clock, and no quality/latency/CPU claim follows.

## Direct observer

The derived observer keeps the original 169 columns in order and reads source
tables using the actual generation phase when enabled. Its stem reconstruction
uses the unchanged gain/prediction/periodic law, followed by the existing safety
and mode0 identity overrides before separate Float narrowing.

The `.source-clock63` sidecar records exactly 31 native Float64 values per
traced frame: frame/phase-availability/selector, then 14 direct fields before
and after the tick. Those fields include the actual engine clock, global input
phase, current/previous indices and each slot's validity, generation ID,
captured sourceHz, raw source phase and capture sample. See clock-columns.json.
OFF phases are explicitly unavailable NaNs, not fabricated matching zeros.

Future recurrence checks compare direct consecutive snapshots and the one
addition/wrap expression. New IDs require the exact same-tick global seed;
surviving valid slots require one captured-Hz increment. Aliasing, release,
retunes, reset and rejected attempts are reported distinctly. No elapsed-time
product is an oracle. Literal/default-OFF full PCM/common169 and TRACE pairs
must bridge before interpreting ON observations.

This contract authorizes only source preparation. The prospective plan needs
root review and a separate execution instruction before any build or render.
