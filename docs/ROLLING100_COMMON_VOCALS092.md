# Common-tracker native development vocals

Worker092 tested the actual canonical common-tracker MPC-format native library
on macOS with eight locally copied development vocal clips. The prospective
freeze preceded every recording read in this study. This is a finite functional
and output-preservation study, not listening or natural-pitch acceptance.

The common tracker uses the existing phase-safe analysis reference while the
audible signal stays stereo. Each clip ran once at each Pitch/Formant pair
`(-12,+12)`, `(+12,-12)` and `(0,0)`, in Transpose mode with Drive0%, Mix100%,
Output0dB, Link off and Bypass off. All eight sonic controls were explicitly
set and read back. Each capture used a fresh process, program0, 128-frame
callbacks, the original sample rate, 100ms of silence before and 1s after the
complete clip. No crop, resampling, channel mixing, normalization, limiting,
host compensation or fitted gain/delay/phase/polarity was applied.

| Development clip | Rate, Hz | Signal/host checks | Exact prior full output | Largest raw peak |
| --- | ---: | ---: | ---: | ---: |
| splice-01 | 44100 | 3/3 | 3/3 | 2.487695 |
| splice-02 | 44100 | 3/3 | 3/3 | 2.568658 |
| splice-03 | 44100 | 3/3 | 3/3 | 2.811230 |
| splice-04 | 44100 | 3/3 | 3/3 | 2.152779 |
| splice-05 | 44100 | 3/3 | 3/3 | 1.804739 |
| splice-06 | 44100 | 3/3 | 3/3 | 2.668431 |
| existing-vocal-0 | 48000 | 3/3 | 3/3 | 0.923728 |
| existing-vocal-1 | 48000 | 3/3 | 3/3 | 0.618000 |

All 24/24 captures pass the declared signal and host checks.
All 24/24 map to the earlier shared-profile study's
explicit input, decoded transport, controls, accepted readback and lifecycle;
24/24 complete raw float32 outputs are exact. The
older study used core39 and DSP Labdev12; this study uses the current canonical
common selection and published DSP Labdev13 commit
`4a96611a72a6c5970996d374b3ceb47dae5c351d`. The original reports and recordings remain
unchanged. The new installed delay-header optimization was included.

The eight neutral cases report zero delay and preserve the first signal frame
above the fixed1e-4FS threshold. Their largest unfitted input/output difference
is 1.19209289551e-07FS. The accepted Float Output0
mapping has its existing small residue; no corrective gain is fitted.
Both native meter callback streams are finite and nonzero in every case.
No active10ms dropout windows are flagged, and the last20ms of every1s tail
has peak at most 0FS. This checks native
telemetry rather than the installed MPC skin.

Raw output peaks are retained: 6/24 cases
exceed1FS, with maximum 2.81122994FS. There are
18551 adjacent sample changes above0.5FS;
the largest is 1.9372167FS. These witnesses are not
automatically interpreted as audible clicks, clipping or a quality pass.

The canonical production ABI does not export the research observer. Model,
filter and history failure counters, pitch-model ages and setup readback are
therefore unavailable here. Functional signal checks and exact preservation
do not establish natural-vocal F0/formant ground truth, transformed-feature
response time, universal sub5ms performance or listening acceptance. Separate
CPU, VST3 and hardware studies retain their own scope and source bindings.

Only splice01–06 and the two existing development vocals were opened. Reserved
splice07/08 audio was not resolved or opened. All ten clips have older R4
exposure; this development cohort is not an unseen holdout. All source audio,
full renders, raw meter traces, input/output fingerprints and private paths
remain on this Mac. No network, device, install, restart or Git action occurred.

[Scalar evidence](../evidence/rolling100/common-vocals092.json) omits recording
filenames, original paths, waveform data and private audio fingerprints.
The private artifacts are in `/private/tmp/voxshift-rolling100-092`.
All24 retained WAVs were decoded once after capture and matched their complete
captured float32 hashes; all24 native observation files passed hash postchecks.

See also [the common-selector study](ROLLING100_COMMON_TRACKER089.md),
[development-vocal partitions](ROLLING100_VOCAL_PARTITIONS.md), and
[the earlier vocal-feature limits](ROLLING100_VOCAL_FEATURES.md).
