# P100 role070: Mix cadence and qualification gap

Source/evidence audit; no execution.

`VoiceEngine.h:309,328,358,360-367`: alpha=1-exp(-1/(0.01*sr));
Mix advances once per stereo sample BEFORE the channel loop. Both channels use
the same updated Mix; it is not advanced twice or once per callback. The law is
(dry+(wet-dry)*Mix)*gain, then bypass interpolation. Reset seeds Mix directly
from controls, so reset does not demonstrate a smoothed transition.

For a constant target M, ideal real-arithmetic m[k]=M+(m[0]-M)*exp(-k/(.01*sr)).
After 10/30/50ms it traverses 63.212/95.021/99.326%; 90% takes23.026ms and99%
takes46.052ms. At48k alpha=0.002081165, with480 ticks per10ms (441 at44.1k,
960 at96k). Source-derived, not measured or bit-exact. First changed output sample uses one update.

`VoxShift.cpp:80-90` snapshots controls once per callback, then ticks per sample.
Given identical per-sample target sequences and no reset, subdivision alone
preserves Mix cadence. An automation event arriving after that snapshot waits
until a later callback; nominal callback interval at44.1k is0.726ms for32 and
11.610ms for512 samples (at48k:0.667/10.667ms). Thus a continuous-time event
schedule can become different target sequences. Engine smoothing does not
establish sample-accurate host automation. `mpc_plugin.h:552-557,587` marks
preparation dirty on declared block-size change; next preparation resets engine
(`VoxShift.cpp:46-50`). This differs from merely subdividing callbacks.

Existing actual25check record passes static32-vs512 at44.1k with max error0,
Pitch5/Formant-3/default Mix100 (`verify_audio.py:112-115`). Its stereo check
is fixed Pitch12/LinkOn at220/330Hz, not Mix automation. Legacy exports are16bit.
None of these gates qualifies automated Mix channel
agreement or live block-size-change continuity.

Action: retain static law; next authorized qualification should schedule0→100→0
Mix steps on dissimilar stereo dry/wet signals, fixing target-change sample
indices across callback partitions, then separately measure host-delivery
quantization and declared-block-size reset. Observe shared L/R coefficients,
10ms envelope and raw discontinuity.

SHA256 bindings (relative paths):
- [VoiceEngine.h](../../plugins/VoxShift/src/VoiceEngine.h): `0360b2663e9927ced5c9b96cb18a91e69342c14c859cdbf4fb72e3eb40f20ad6`
- [VoxShift.cpp](../../plugins/VoxShift/src/VoxShift.cpp): `158f1a3b104015ebe899172797d2fa5c63932ab788e75181f4a1d7bf1e22cfb5`
- [mpc_plugin.h](../../framework/mpc_plugin.h): `66855a26332c98e69d9e340c9f2a5d95cb2e5a394c3f034e8aae80f0795de782`
- [verify_audio.py](../../plugins/VoxShift/scripts/verify_audio.py): `8f19b760faa69cc92a74a650de8c1f5ac55678cb8b3ed455b83885335737f665`
- [agent011-production-functional.json](agent011-production-functional.json): `7beb657786b444c7deccc8a39ab2d1591183f93344cd3c49a1cb918fd89d4504`
- [agent011-tracker-build.json](agent011-tracker-build.json): `adfccab5a22c076018dd17b908f81505accbb3bad5ff19c3827c0612a6fc3ed3`
