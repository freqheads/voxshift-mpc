# Shared pitch analysis for stereo vocals

The explicit `rolling` build now uses the existing `vox::RealtimeEngine`:
one pitch-analysis reference, with separate waveform models and audio output
for the two channels. Studio remains the default build. The independent-note
guided composition remains available as `rolling-independent`.

This selection follows the user's request to prioritize a common tracker for
a stereo recording of the same voice. It adds no DSP algorithm, parameter,
saved-state field, preset or UI control. It does not sum the audible channels.
The stable-energy analysis reference selects a filtered channel with stable
energy rather than blindly averaging L+R, which can cancel opposite-phase
material. It produces one mono analysis feed; both output channels stay stereo.

The source and results in [the 086 guide](ROLLING100_SELECTABLE_BUILD086.md)
remain historical evidence for its guided selection. In that frozen study,
the experimental name `rolling` selected guided stereo. The new explicit
selection is a new source/profile revision; it does not reinterpret the old
measurements or the known independent-note failure of a shared carrier.

## Build selection

| Entry point | Studio, default | Common tracker | Independent guided stereo |
| --- | --- | --- | --- |
| Main script | `--renderer studio` or omit | `--renderer rolling` | `--renderer rolling-independent` |
| SDK definitions | Omit both definitions | `VOXSHIFT_STUDIO_RENDERER=0` | `VOXSHIFT_STUDIO_RENDERER=0` and `VOXSHIFT_GUIDED_STEREO_RENDERER=1` |
| VST3 CMake | Omit both options | `-DVOXSHIFT_STUDIO_RENDERER=OFF` | `-DVOXSHIFT_STUDIO_RENDERER=OFF -DVOXSHIFT_GUIDED_STEREO_RENDERER=ON` |

Use [the build guide](BUILD.md) for dependencies and complete commands. For
example, `python BUILD_VOXSHIFT.py --native --renderer rolling` selects the
common tracker. Neither rolling variant is promoted for production here;
CPU deadlines, transformed response, vocal quality and listening remain
separate acceptance gates. These commands do not install or restart the MPC.

`VOXSHIFT_STUDIO_RENDERER` defaults to 1 and
`VOXSHIFT_GUIDED_STEREO_RENDERER` defaults to 0. Both require exactly 0 or 1.
Selecting guided stereo together with Studio is rejected. The Studio formant
research models still require Studio.

`voxshift_detail::SelectedEngine` aliases `vox::Engine`, `vox::RealtimeEngine`
or `vox::GuidedStereoRealtimeEngine`, respectively.
`voxshift_detail::rendererName` is the corresponding build-selection string.
The existing `prepareSelectedEngine(engine, sampleRate)` API applies the
unchanged natural-envelope settings at quiescent preparation; it may allocate
the selected engine's histories. Processing/reset contracts and ownership
remain those of the engine. The selector adds no audio storage or processing.
Both rolling variants report their actual zero fixed output queue. The
historical Studio latency-policy extension and its notification worker remain
unavailable for them. This does not imply zero acquisition or monitoring time.

## Stereo acceptance policy

One common carrier cannot claim independent pitch tracking for unrelated
left/right notes. The functional verifier continues to render and measure
the original 220/330 Hz independent-note fixture with its original
440/660 Hz, 1 Hz limits. For common rolling it appears as an explicit
non-required observation outside the common-source contract; a failed result
is retained as a failure of that original criterion, never counted as a pass.
Studio and `rolling-independent` retain the original required gate.

The new named policy `common-source-stereo-v1` adds five prospectively
declared common-source checks at 44.1 kHz: equal channels, a 0.7 radian phase
offset with a 0.7 level ratio, opposite phase, left-only and right-only.
The active 220 Hz channels must shift to 440 Hz within 1 Hz. For two active
channels, phase error must stay below 1 degree and relative level-ratio error
below 2%; for one-sided input the inactive output must remain below
`1e-4` full scale. DSP Lab's exact-frequency `harmonic_components` measures
phase and levels in the fixed 1–2 second region. No gain, delay, polarity or
phase correction is applied to either signal.

These are synthetic functional checks, not natural-vocal or stereo-room
quality acceptance. The independent-note limitation, raw source bindings,
native state/Link/meter checks and precise execution status are recorded in
[the 089 evidence](../evidence/rolling100/common-tracker089.json).

## Native results for this source revision

The final actual SDK native builds used immutable DSP Lab commit
`4a96611a72a6c5970996d374b3ceb47dae5c351d` (`1.2.0.dev13`). The canonical
common library passed 32/32 required functional checks and five existing
native state, legacy restoration, rapid Link and meter-resume tests with no
skips. Lifecycle checks preserved all 13 IDs and seven programs, reported zero
shifted delay at 8/44.1/48/96/192 kHz, and started no latency worker.

The five new common-source stereo checks passed. The phase-offset fixture's
phase error was approximately 0.000195 degrees and relative level-ratio error
`4.21e-5`; the inactive channel of each one-sided fixture remained exactly zero
in the host's output. These are results for the declared synthetic fixtures.

The original independent-note criterion **failed** as expected for one common
carrier: the left output remained approximately 220 Hz while the right output
was approximately 660 Hz, against the original 440/660 Hz targets. This result
is retained explicitly and does not qualify common rolling for unrelated
left/right notes. Choose the independent guided research variant when testing
that separate capability.

Twenty-four full float32 native comparisons across the declared controls and
37/128-frame callbacks were byte-exact against a newly compiled research
wrapper using the same common engine/settings and shared pin. Accepted
controls, latency and final UI parameter snapshots also matched. The generated
shared-wrapper C++ remained byte-exact to the archived 086 common research
template. These checks establish wrapper compatibility, not sonic parity to
another effect or production acceptance.

Preliminary selection/type guards used the historical `c9708385...` environment
and remain labeled separately. No historic environment or results were
modified. VST3, ARM/device CPU timing, natural vocals and listening are separate
studies; no installation, restart or default promotion occurred here.
