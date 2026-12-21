# P100 role083: block ordering and reset limits

Source/report audit only; no execution or new audio.

`VoxShift.cpp:80-90` reads controls once before the callback loop; parameter
stores are independent relaxed atomics (`mpc_plugin.h:515-524`), not a
transactional preset snapshot. Automation after that read cannot affect this
callback. The plugin ignores context MIDI, transport and sampleRate; preparation
sets its rate. Both input samples are read before outputs, supporting ordinary
same-channel in-place processing. Missing right input copies left.

`VoiceEngine.h:36,242-248,309,358,372`: H=256. Mix, linear gain, Drive and
Bypass smooth once per stereo sample before either channel, with
alpha=1-exp(-1/(.01*sr)). Pitch then linked Formant smooth sequentially only at
hop completion, after that sample's output, with
alphaH=1-exp(-256/(.01*sr)). At48k the hop is5.333ms; linked Formant uses the
newly updated Pitch. Mode/Link are discrete frame inputs in the default STFT
path. Equal exponential coefficients do not make frame and sample trajectories
identical. Callback subdivision preserves the hop clock only with identical
target sequences and no reset; continuous-time automation delivery can change
those sequences.

`mpc_plugin.h:552-557,587-605,619-622`: declared sample-rate OR block-size
changes mark preparation dirty. Next resume/process prepares; VoxShift prepare
resets, seeding smoothing from current controls and clearing rings/tracker/hop
(`VoxShift.cpp:46-50`, `VoiceEngine.h:317-328`). Resume also resets when already
prepared. An oversized callback only enlarges stored blockSize at589; this is
distinct from a declared block-size change (role070 finding). Rate preparation
clamps engine rate to8..192k; continuity across changes is not established.

A zero-frame callback makes no DSP/meter ticks, but framework preparation,
pending state reset, transport query and MIDI consumption still occur. Queued
MIDI offsets clamp to-1 at602 for zero frames; VoxShift ignores MIDI, so this
is a framework edge, not a demonstrated VoxShift audio failure.

Concrete qualification limit: actual25 checks pass static32-vs512 at44.1k,
Pitch5/Formant-3, error0; legacy16bit exports. They do not qualify live declared
block/rate changes, zero-frame lifecycle, or sample-accurate automation. Full178
matrices are static48k/128. Next authorized gate should hold change indices
fixed across partitions, then separately exercise host-declared changes/reset.

SHA256 bindings (relative links; verified current files):
- [Engine](../../plugins/VoxShift/src/VoiceEngine.h): `0360b2663e9927ced5c9b96cb18a91e69342c14c859cdbf4fb72e3eb40f20ad6`
- [Plugin](../../plugins/VoxShift/src/VoxShift.cpp): `158f1a3b104015ebe899172797d2fa5c63932ab788e75181f4a1d7bf1e22cfb5`
- [Framework](../../framework/mpc_plugin.h): `66855a26332c98e69d9e340c9f2a5d95cb2e5a394c3f034e8aae80f0795de782`
- [Actual25](agent011-production-functional.json): `7beb657786b444c7deccc8a39ab2d1591183f93344cd3c49a1cb918fd89d4504`
