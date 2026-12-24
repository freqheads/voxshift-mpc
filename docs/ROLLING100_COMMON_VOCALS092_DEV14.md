# Dev14 common-tracker native vocal preservation

This follow-up validates the new published DSP Labdev14 runtime in the actual
canonical common-tracker MPC-format native library on macOS. It repeats the
same24 declared development-vocal cases against a **new compiled binary**,
with the earlier092dev13 captures retained as the immutable sample reference.
The new prospective source/binary freeze preceded every recording read in the
follow-up. No new DSP profile, input, threshold or listening claim is introduced.

The new runtime pin is `9f0ef1e3e25f8ff4f285fbb8b0792a1737a77644`. Its checked history
cursor and exact tracker-prefix optimization change reusable implementation
work. The plugin's common-tracker topology, phase-safe analysis reference,
controls, parameter IDs, state and audible stereo path remain unchanged.
The canonical native binary is SHA256`40a299c52b74c36e99a6697aedf7ef89a929f9af9006ba0492dc8d1c4f7c2bfd`.

Each of the same eight development clips ran once at Pitch/Formant pairs
`(-12,+12)`, `(+12,-12)` and `(0,0)`: Transpose, Drive0%, Mix100%, Output0dB,
Link off and Bypass off. All eight controls were explicitly set in the same
order and read back. Every case used a fresh process, program0,128-frame
callbacks, the original rate,100ms silence before and1s after the full clip.
The frozen previous092 transport and metric adapters are byte-identical.
No crop, resampling, channel mixing, normalization, limiting, compensation or
fitted gain/delay/phase/polarity was applied.

| Development clip | Rate, Hz | Signal/host checks | Exact previous092 full output | Largest raw peak |
| --- | ---: | ---: | ---: | ---: |
| splice-01 | 44100 | 3/3 | 3/3 | 2.487695 |
| splice-02 | 44100 | 3/3 | 3/3 | 2.568658 |
| splice-03 | 44100 | 3/3 | 3/3 | 2.811230 |
| splice-04 | 44100 | 3/3 | 3/3 | 2.152779 |
| splice-05 | 44100 | 3/3 | 3/3 | 1.804739 |
| splice-06 | 44100 | 3/3 | 3/3 | 2.668431 |
| existing-vocal-0 | 48000 | 3/3 | 3/3 | 0.923728 |
| existing-vocal-1 | 48000 | 3/3 | 3/3 | 0.618000 |

The declared signal/host checks pass in 24/24 cases.
All 24/24 map to the previous092 input transport,
controls, accepted readback and lifecycle. Complete raw float32 output is exact
in 24/24 cases; no fitted correction is used.
Both the new and retained old WAV payloads are independently checked against
their captured hashes, then directly compared as complete float32 bytes.
The older092/065 freezes, reports, input files and WAVs remain unchanged.

The eight neutral cases preserve the first signal frame above1e-4FS with
offset0. Their largest raw input/output difference remains
1.19209289551e-07FS, including the unchanged small
accepted Float Output0 mapping residue. Every case reports delay0 and has
finite, nonzero native meter callbacks on both sides. No active10ms dropout
windows are flagged; the maximum final20ms tail peak is
0FS. This checks native telemetry rather
than the installed MPC skin.

Raw levels remain visible: 6/24 cases peak
above1FS, maximum 2.81122994FS. There are
18551 adjacent changes above0.5FS, maximum
1.9372167FS. These descriptive witnesses are retained
without normalization or limiting and do not constitute a listening verdict.

The canonical ABI still has no research observer: native model/filter/history
failure counters, pitch-model ages and runtime setup readback are unavailable
here. This source-preservation result does not establish natural-vocal F0 or
formant ground truth, transformed response below5ms, CPU deadlines, physical
monitoring latency, installed hardware behavior or listening acceptance.
It establishes the exact relevance of the corresponding old092 raw renders
to these new24 native cases; any audition-player processing has separate
provenance and acceptance requirements.

Only splice01–06 and the two existing development vocals were opened. Reserved
splice07/08 audio was not resolved or opened. All clips have previous R4
exposure; this is not an unseen holdout. Audio, original filenames/paths,
raw traces and recording/output content hashes remain on this Mac. No network,
device, install, restart or Git action occurred.

[Filtered scalar evidence](../evidence/rolling100/common-vocals092-dev14.json)
records the new source bindings and case counts. Private full artifacts are
in `/private/tmp/voxshift-rolling100-092-dev14`.

See [the original092 native study](ROLLING100_COMMON_VOCALS092.md),
[common-tracker selection](ROLLING100_COMMON_TRACKER089.md) and
[the vocal-feature limits](ROLLING100_VOCAL_FEATURES.md).
