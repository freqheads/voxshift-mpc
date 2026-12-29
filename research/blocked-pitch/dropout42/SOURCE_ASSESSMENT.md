# Dropout42 source assessment and prospective diagnostic

This is a source-only response to an audible interruption reported with one
installed VoxShift instance, an isolated vocal and the Deep House preset. The
user reports that VoxShift's own Bypass button stops it. Inconsistent pitch
detection is a hypothesis. No causal diagnosis, sound fix, performance result or
hardware reproduction follows from this source review.

## Bound installed reference

The reference is the heap-setup loading fix installed under
`evidence/blocked-pitch/worker41/loading-install01/`. The package SHA-256 is
`3c1b9bed46c9b8b70edf75a433d51787e1de823310d1c771d0947672d6536292`;
the independent readback verified all 535 files before the authorized app
restart. Its ARM64 library SHA-256 is
`1970873d6022813ed7aa96264b988e34e789c20b33a2b8b4941bc295456db13d`
and its ARM32 library SHA-256 is
`eab2db2534611f1ada55c8c6e64428726b35f3dddabd3970f15ef1d2a6ca5dba`.

`evidence/blocked-pitch/worker41/loading-arm02/plan.json` binds checkpoint
`b27b59324434160e18bab48422ba5090aed27d95`, the reviewed heap-setup patch,
DSP Lab `58b0d3df78611089b80d910fad3a3295360c69d2` and all 32 role flags.
The role is synchronous common rolling, runtime profile3, blocked pitch6,
power-cache2, heap1, HostProfile0 and Hybrid0. Preserve that complete role;
neither an archived environment nor the repository's ordinary pin substitutes
for this installed experiment.

Root's native SDK baseline library SHA-256 is
`ebe0467f2a55abb46ae9cd5fd3d032d9da87ae7b9dff7d7b3f3dde4b0747c7e4`.
The first observer accepts only 44,100/128. Its attempted use with the original
48,000-Hz vocals failed the guard before audio and is retained as a failed
attempt, with no algorithmic conclusion. Root subsequently qualified the
guard-only 48,000-Hz observer extension in
`evidence/blocked-pitch/dropout42/observer48-native01/` and used it for the
native-rate baseline in `vocals-baseline02/`. The new observer SHA-256 is
`457a21073c516a779f65af2627930e2c504153d6c61a8853a61433375a1a7c19`.
Its controls remain unchanged. This is the same Deep House controls set after
program0, not proof of an actual program1 load.

## Source findings

- Deep House specifies Output −3 dB, Pitch −12 st, Formant −3 st, Link off,
  Transpose, Drive15%, Mix55%, Bypass off. Actual accepted normalized SDK
  readbacks must feed the direct probe. Parameter factories and Float
  arithmetic come from the actual SDK; Drive and Mix are Float parameters
  despite their integer-looking display.
- The own Bypass control is parameter7 in the plugin and installed TUI. The
  synchronous common-rolling callback still calls `engine_.tick()` for every
  sample. Bypass changes the final blend to current dry audio; it does not
  suspend pitch analysis, capture/model work, table reads, drive or DC state.
  The reported improvement therefore motivates wet-path observation. It does
  not by itself exclude a deadline problem or prove a pitch failure.
- Analysis retains 65–1000-Hz support. The installed processed route requires
  confirmed **source** evidence at least110Hz; source110Hz shifted down an
  octave remains eligible. Loss of eligibility invalidates fresh model reuse
  and releases its correction with the existing1ms law. There is no ordinary
  intentional hard mute: innovation remains current input minus prediction.
- Pitch evidence, route eligibility, gain adaptation, phase/table replacement
  and cancellation between dry/innovation/periodic material can each affect
  perceived continuity. Correlated trace events are leads, not causal proof.
- The model-capture condition contains `!cycleValid_` outside its normal
  crossing/deadline condition. A failed capture while invalid can retry every
  sample. Observe model/filter failures and update bursts before proposing a
  cadence change. The canonical capture-schedule counters describe external
  guidance transactions and are normally zero in this synchronous local role;
  model counters/table generations are the relevant local evidence.
- Phase options remain off. Earlier phase-policy trials regressed natural
  source-origin quality; do not enable a phase option as an assumed fix.
  Identity controls also remain an invalid CPU shortcut: their output override
  occurs after substantial work. Historical CPU misses and the successful heap
  bridge do not establish the cause of this new audible report.

## Frozen diagnostic intent

`diagnostic42_probe.cpp` is an engine observer, built with the complete installed
role and the same selected58b0 headers and SDK support. A single source is built
with `VOXSHIFT_DROPOUT42_TRACE=0` and `=1`. Its CLI is:

```text
PROBE RATE 128 TRACE_PATH META_PATH N0 N1 N2 N3 N4 N5 N6 N7 GATE_HZ AM_SECONDS
```

The first native-vocal cohort uses the original files at their actual48,000Hz,
192,000 stereo frames each. There is no resampling, trimming, normalization,
added preroll, tail, prefill, drain or audio queue. A separate44,100-Hz synthetic
cohort can address the MPC rate; native48 evidence does not establish the
44.1-kHz/128 callback budget. No callback timing is scored by this observer.

For each vocal use same Deep House controls, the same controls with Mix100,
and own Bypass1. Root may retain its additional null controls separately. Read
accepted normalized values from the actual SDK metadata with float-roundtrip
precision. Link must be off; no migrated hidden offset is reconstructed.

Mandatory interpretation gates are:

1. Freeze current source/support/header identities, compiler argv, full32 role
   flags, input hashes, actual rates and the qualified SDK/observer receipt.
2. Preserve complete frame counts and finite output. Require complete **bitwise
   PCM equality** between TRACE0 and TRACE1 for each default case.
3. Require complete **bitwise PCM equality** between the actual SDK capture and
   default direct-engine PCM. Stop interpretation on a mismatch and resolve
   setup, mapping, FP or code-generation differences; no fitted comparison.
4. Only after those gates, summarize detached pitch stages, route changes,
   weights/gains, model/table events and periodic/innovation/wet/output stems.
   Keep zero events and failures. Any short-window level/event criterion is
   exploratory and must be stated, not treated as a listening threshold.

The optional private reference is the exact gzip scalar record
`/private/tmp/voxshift-dropout42-input-pitch01/window-rows.jsonl.gz`, SHA-256
`df319a6f770ad341c45177adbe51c3f0db72dbb700f3443c49966d721f485e83`,
schema `voxshift-dropout42-private-input-pitch-window-v1`. It contains393
80ms windows per source/channel at10ms hops, centered at `start+1920` in the
native48k source clock. The plan binds its identity and schema when supplied.
Join it before disposable trace deletion, at those exact frame centers and
over each declared half-open full support, without any delay fitting.

The reference classifies raw full-band window periodicity; it is not true F0 or
a replica of the filtered rolling tracker. Valid references require their
existing `high_confidence_active_periodicity` classification. Count inconclusive
windows and online-unavailable states separately. Never bridge inconclusive
gaps for adjacent-event statistics. Its adjacent large-jump flags are temporal
change markers, not proof of within-window stationarity; absence of a marker
does not establish stationarity. Report numerical comparison counts, cents
percentiles and explicitly bounded octave-disagreement markers by channel.
Full-support sample comparisons overlap across windows and are correlated,
not independent measurements. The reference includes samples later than its
center; this is offline diagnosis and adds no runtime lookahead.

Regardless of severe level-window counts, summarize full-trace run lengths and
transitions for render eligibility, model validity, confirmed evidence and
voiced-weight zero/reset behavior. Keep only aggregate comparison/event
statistics in repository evidence. Reference rows and dense trace/timing
sequences remain private; preserve the root-owned reference until root releases
it and delete only the diagnostic's owned scratch.

The observer calls the actual SDK `ScopedDenormalsOff` once per128-frame group,
records setup/preloop/inside/postloop FP controls, and checks caller preservation
and stable callback controls. The engine is heap-owned. It mirrors this SDK
observer's exact reset sequence: engine prepare/default reset, accepted-control
resets from VoxShift prepare and SDK resume, then the pending program-state
accepted-control reset inside the first callback's denormal scope. Getters
execute serially immediately after the current tick returns,
with no concurrent engine access. Trace0 omits these getter calls. Trace bytes
have native Float64 layout, one row per frame; metadata is authoritative for
column names/count/endianness. The full trace contains audio-equivalent stems
and must remain disposable local scratch, just like PCM.

Controlled local-only ablations may change the existing setup settings to a
**positive confirmed65-Hz gate**, or model-gain time .002s instead of installed
.00035s. They preserve all other settings, especially confirmed semantics and
phase flags. The zero-Hz gate changes confirmation semantics and is excluded.
These axes diagnose mechanism; changed output is expected and provides no
promotion, pitch/formant-quality acceptance or installation authorization.

## Ownership, tooling and limits

Root owns the actual SDK baseline, any subsequent diagnostic build/run approval,
hardware coordination and user communication. This subtask prepares source and
the recipe only until root approves execution. No production source is edited
by the diagnostic, and no new production getter is added.

The thin Python recipe reuses DSP Lab's build/provenance, audio loading,
`render_float32` transport and `audio_workspace()` cleanup. Analysis tools use
the qualified published a788 environment; compiled engine headers independently
use selected58b0. Record these distinct roles rather than changing Python paths
or an archived environment. Original user audio is preserved. PCM, dense trace,
intermediate arrays and temporary builds belong only in owned disposable
workspaces; retain hashes, schemas, scalar summaries and concise failure
receipts. No dense traces/audio enter Git.

The source phase has not compiled or run the new probe. Native scalar evidence
does not reproduce an actual installed MPC interruption or establish ARM
deadline/listening acceptance. Existing acceptance thresholds and retained
failures remain in force.
