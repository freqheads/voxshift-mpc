# Blocked pitch response diagnostic 34

The released native `prepare` and `production` diagnostic completed: 90 cases,
540 captures and 360 exact own replays. Both parent stages exited zero and
finalized after DSP Lab workspace cleanup. The source remained unchanged and
generated audio scratch was removed. This is completion of a diagnostic,
not response-target or production acceptance. Off-contraction and routing
actions were not run.

The recorded candidate uses current source14, the full 28-definition selector-6
composition and DSP Lab `f3918c06f135b2a4a621f492a584627b6115c55f`
(`1.2.0.dev32`). Exact source/runtime/header/compiler/binary identities,
compiler arguments and pre/post FP control words remain in the
[freeze](freeze/freeze.json), [source binding](bindings-and-processes/source-binding34.pending.json),
[actual parent record](bindings-and-processes/root-native-response-process34.json)
and [production summary](production/summary.json).

| Rate | Cases | Captures | Exact own replays | Scope |
| --- | ---: | ---: | ---: | --- |
| 44.1 kHz | 45 | 270 | 180 | 44 analytically generated tagged mirrors and one tracking-only witness |
| 48 kHz | 44 | 264 | 176 | Historical and additional tagged diagnostics |
| 96 kHz | 1 | 6 | 4 | Tracking-only witness |

The rates remain separate. The 44.1-kHz fixtures were synthesized analytically;
they were not obtained by resampling the 48-kHz output. The two tracking-only
witnesses provide no transformed-tag projection result.

All 42 calibration families and 210 window verdicts are retained. Sixteen
windows are unqualified; their candidate recognition verdicts remain null.
Every case retains every output, periodic and innovation projection-window
verdict, including false, unqualified and inconclusive observations. The
[overview](overview.json) provides counts by rate without changing verdicts.

The complete scalar case records retain raw output peaks, difference levels,
tails, exact pre-event paired-output prefixes, tracker observations and all
replay metadata. All 90 paired output prefixes were exact. The four recorded
ordinary failure counters remain zero, and each capture retains its recorded
round-to-nearest preservation contract. These counters and FP snapshots do not
establish pitch accuracy or observe every internal FP instruction.

The method keeps first raw output difference, first projected recognition,
sustained-run start and the later confirmation endpoint separate. Confirmation
is not backdated. Known input phase defines the projection basis; output gain,
phase, polarity and delay are not fitted. Periodic or innovation evidence
cannot replace final-output confirmation.

This diagnostic does not establish universal latency below 5 ms, arbitrary
ratio behavior, amplitude/phase/formant settling, independent output F0,
natural-voice accuracy, listening quality, callback CPU deadlines, physical
monitoring delay or default promotion. The `production` contraction label
identifies the compiler mode; `production_qualified` remains false.

The [retention index](retention-index.json) maps original/exported hashes,
sizes and transformations. The compact summary preserves all case records;
only dense calibration scan rows are replaced by exact content hashes, counts
and recorded scalar ranges. Each
[candidate window scalar record](production/window-scalars/) likewise keeps
the original scan verdicts, first/sustained endpoints and raw recorded
amplitude/condition ranges while omitting the dense rows. These extrema come
from existing JSON, without audio access or new signal measurements.

All 540 original capture metadata records are retained in
[capture-metadata.json](production/capture-metadata.json) with their original
file hashes. Audio/stems and observation payloads are excluded. Original raw
curve JSON, all summaries and capture metadata remain local and unchanged.
After the initial export, a separate bounded
[trace cleanup](cleanup/verified-cleanup.json) removed exactly 1,080 generated
`.observations`/`.nodes.f64` arrays after each matched its retained capture
hash. This removed 878,138,008 logical bytes; all 1,080 selected paths are
absent. The exact plan/results and finalized cleanup parent record remain in
`cleanup/`. The arrays can be regenerated from the archived response recipe;
raw curve JSON is still retained locally for failure analysis. No other path
was deleted. Binaries, source14/header bodies, environments, caches, keys and
licensed framework payloads are excluded from this bundle.

The [prior publication](history/pre-trace-cleanup/prior-publication.json)
preserves the original reviewed index, scan and both README bodies byte for
byte. Its explicit aliases resolve the earlier README hash references. The
existing source/export scientific maps remain unchanged; the current index
and scan add the documented cleanup transition.

The [source recipes](../../../research/blocked-pitch/response34/) retain the
pre-execution source plan as historical context. Their absolute temporary/SDK
paths identify archived inputs, not a self-contained portable replay command.
Use the maintained [backend guide](../../../docs/BLOCKED_PITCH_BACKEND.md) and
[build guide](../../../docs/BUILD.md) for current development. The completed
[qualification34 bundle](../qualification34/) remains separate and unchanged.
