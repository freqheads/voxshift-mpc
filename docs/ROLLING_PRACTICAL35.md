# Practical rolling lifecycle checks

The completed December 25, 2026 diagnostic does **not** support treating the
remaining deadline misses as startup-only. The blocked candidate misses the
budget during continuous processing as well. Studio remains the ordinary build
default; this study does not qualify rolling for production promotion.

## Results

The MPC ran all 15 declared scenarios for each of the prior snapshot and blocked
builds at 44.1 kHz with 128-frame callbacks. The exact processing budget was
`128 / 44100 = 2.902494331 ms`. No startup callbacks were excluded and timing
misses did not truncate this diagnostic.

| Paced SDK result | Prior snapshot | Blocked candidate |
| --- | ---: | ---: |
| Completed scenarios | 15 | 15 |
| Callback rows | 75,817 | 75,817 |
| Callback wall-cost misses | 395 | 1,275 |
| Maximum callback wall cost | 5.378180 ms | 7.129978 ms |
| Process-CPU cost misses | 393 | 1,000 |
| Cadence arrival deadline misses | 313 | 561 |
| Cadence completion deadline misses | 676 | 3,676 |

Wall cost, process CPU time and cadence deadlines are separate observations.
Cadence completion includes arrival lateness and accumulated backlog. None of
these counts is a measured hardware audio-underrun count. The process CPU
overruns also prevent explaining all the misses as time spent waiting to run.

| Disjoint reporting group | Rows per build | Prior snapshot wall / CPU misses | Blocked wall / CPU misses |
| --- | ---: | ---: | ---: |
| Initial 242 callbacks of each scenario | 3,630 | 71 / 71 | 37 / 35 |
| First 242 callbacks after each declared recovery | 1,694 | 29 / 29 | 26 / 26 |
| All remaining callbacks | 70,493 | 295 / 293 | 1,212 / 939 |

Within the last group, the 42,034 callbacks receiving source zeros account for
844 candidate wall-cost misses and 574 process-CPU misses; the prior snapshot
has none in that phase. This identifies a quiet-input performance concern,
without establishing its cause or whether an actual audio underrun occurred.

Two uninterrupted 20-second cases independently establish that the problem is
not confined to initial acquisition. The first 242 callbacks are shown
separately only for comparison with the older study's reporting window; they
still count in the totals above.

| Continuous case, after callback 241 | Prior snapshot wall / CPU misses | Blocked wall / CPU misses |
| --- | ---: | ---: |
| 220 Hz, Pitch −12, Formant +12; 6,649 callbacks | 42 / 42 | 187 / 184 |
| 110.5 Hz, Pitch +12, Formant −12; 6,649 callbacks | 161 / 159 | 155 / 155 |

Every paced capture's complete float32 output, control checkpoints and caller
floating-point environment matched its own ARM unpaced oracle exactly: 30 of
30 comparisons. The oracle runs recorded operation clocks but skipped elapsed
waits. They were output references, not paced timing qualification. ARM output
was not compared bitwise with Mac output.

The native preflight separately completed 30 combinations and 60 captures,
with all 30 own-replay pairs exact. Its 303,268 rows include 15 unpaced Mac cost
misses; those remain descriptive Mac evidence rather than hardware results.

## Protocol

The primary synthetic source was 220 Hz with Pitch −12, Formant +12, Transpose,
Drive 0, Mix 100%, Output 0 dB, Link off and Bypass off. It covered six fresh
instances, 20 seconds of continuous processing, one- and 60-second processed
silence, a false transport-playing flag while processing zeros, one- and
60-second elapsed pauses with no callbacks, and explicit suspend/resume.
The secondary 110.5 Hz source reversed Pitch and Formant and covered continuous
processing and 60-second processed silence/recovery.

Each ARM unpaced oracle preceded its paced counterpart. The absolute release
cadence used 2,902,495 ns; operation cost was assessed against the exact
`128 / 44100` budget. Waiting occurred outside the measured callback. All 30
cells completed in an outer process lasting 756.430 seconds. Exact-owned remote
scratch, local audio workspaces and the SDK transport were cleaned up.

This is a standalone SDK process under the device's existing scheduling policy.
It does not reproduce the installed MPC application's audio-thread scheduling,
establish how its transport manages plugin lifecycle, measure cumulative audio
xruns, or establish physical monitoring or transformed-signal latency. It is
also a two-pitch diagnostic, not a worst-case survey of every signal or setting.

## Installed MPC trial

A separate supported update installed the blocked ARM64 trial on the MPC's
NVMe drive for user-assisted listening. All 535 installed file hashes and sizes were
verified, with no extras. Only the ARM64 library changed; the other 534 files,
including the approved UI, presets and ARM32 library, remained byte-identical.
The MPC app PID stayed unchanged and no restart or transport action was called.
A complete original rollback package is retained locally.

Audible first-play, five Stop/Play cycles, and 60-second silence/recovery
acceptance remain **pending**. At the last pre-diagnostic mapping check, the app
had not yet loaded VoxShift. Successful installation is not evidence that the
user has auditioned the trial. No audible-glitch or actual-app acceptance is
claimed.

## Evidence and reproduction

The [retained records](../evidence/blocked-pitch/practical35/README.md) contain
lossless callback/control/FP metadata and exported scalar findings without
recordings, device inventory, transport logs or cross-chat coordination records.
The [historical recipes](../research/blocked-pitch/practical35/README.md) preserve
the plugin-specific protocol and original source identities. They use frozen
machine-bound paths and are not a general installation command.

Compiled DSP stays bound to the original SDK32/SDK34 binaries and their runtime
pins. The separate published DSP Lab tools commit
`7d065ec6b8f28619195fbdfe679d56204a999109` supplies the optional callback cadence
and bounded float32 process transport. Its fresh Git installation preserved the
original runtime headers and synthetic input hashes. This tools change did not
rebuild or change either tested DSP library.

The earlier [Blocked34 rejection](BLOCKED_PITCH_BACKEND.md#mpc-callback-result-rejected-for-promotion)
and its five startup misses remain separate evidence. This new paced lifecycle
protocol continues after timing misses to answer a different question; it does
not retry, replace or turn the previous rejection into a pass.
