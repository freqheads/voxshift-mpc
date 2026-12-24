# Local common-tracker listening packet

The local page at
`/private/tmp/voxshift-rolling100-098/packet/index.html` contains eight development
recordings, each with three complete native renders:

| Condition | Pitch | Formant |
| --- | ---: | ---: |
| Neutral | 0 st | 0 st |
| Pitch down / Formant up | −12 st | +12 st |
| Pitch up / Formant down | +12 st | −12 st |

All use Transpose, Drive 0%, Mix 100%, Output requested at 0 dB, Link off and
Bypass off. They are the actual canonical common-tracker captures from
[worker092](ROLLING100_COMMON_VOCALS092.md), built with DSP Lab
`4a96611a72a6c5970996d374b3ceb47dae5c351d`. Later runtime changes require their
own preservation evidence; this packet retains its recorded source identity.

Every player uses the same fixed **−24 dB** gain. The frozen operation is a
Float64 multiplication followed by a Float32 conversion, written as stereo
IEEE Float32 WAV at the original sample rate. All 24 saved files match that
operation bit-for-bit. There is no per-file level matching, normalization,
limiter, resampling, alignment or cropping. Raw WAVs remain unchanged and are
linked for separate inspection. The largest raw peak is 2.811230 FS; after the
common audition gain it is 0.177377 FS.

The original 100 ms preroll and one-second tail remain in every file. Those
preparation frames are not plugin latency. Play one version at a time and note
the clip ID, condition, timestamp and any clicks, roughness, sibilants or note
changes that need attention. Offline playback cannot measure live monitoring
delay.

The page uses standard browser audio controls without page JavaScript, autoplay
or external assets. DSP Lab's shared browser driver verified all 24 complete
durations and muted playback, plus a trusted document interaction. A preceding
shape check verified the eight groups and three controls per group. The first
browser launch failed before readiness; the second reached the page but
correctly required interaction before playback. Those attempts remain local.
The successful check used an ordinary shared-driver click without weakening
browser sandbox or autoplay policy. All 48 raw/audition postbinding checks pass.

No new plugin captures were made. No reserved clips were opened, and no audio
was sent to the MPC, a network service or Git. Per-media hashes, original names,
audio and browser artifacts stay on this Mac. Only the
[scalar projection](../evidence/rolling100/listening098.json) is in the repository.

The shared ABX helper was inspected but does not fit this review: the settings
intentionally sound different. This is a static, plugin-specific listening
index rather than a new player framework or an equivalence experiment. These
eight clips already appeared in earlier development studies. No listener
responses or audible-quality verdict have been collected; the packet does not
qualify production promotion.
