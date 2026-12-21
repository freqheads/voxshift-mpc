# Agent073 — Bypass recovery audit

**Finding:** Plugin Bypass preserves running DSP state; existing static dry-path success does not qualify a live toggle or its recovery. Source/scalar audit only.

Source inference: [VoiceEngine.h](../../plugins/VoxShift/src/VoiceEngine.h) lines305–310,328–372 and [VoxShift.cpp](../../plugins/VoxShift/src/VoxShift.cpp) lines79–91. Each processed sample advances Tracker, input/dry rings, OLA consumption, Drive/DC state and counters; every256 samples still calls `frame(c)`. Bypass never gates those operations or resets the engine. Pitch/Formant frame smoothing and Mix/Output/Drive sample smoothing therefore continue while bypassed. Releasing Bypass reveals current processing state rather than initiating a new STFT/Tracker acquisition. This applies while the host continues calling process; host suspension is outside the proof.

`coef=1-exp(-1/(0.01*sr))`; Bypass updates once per stereo frame before either channel, then `effect=(dry+(wet-dry)*mix)*gain; out=effect+(dry-effect)*bypass`. In real arithmetic a target step leaves fraction `exp(-t/10ms)` of the old state:10ms means63.2% progress,30ms95.0%,46.05ms99%. It is an exponential time constant, not a10ms completed crossfade; floating rounding/settling is unmeasured here. Controls are sampled once per process callback, so delivery of a change depends on host callback/event ordering.

Direct delayed dry takes full precedence over Mix/Drive/Output only when internal `bypass_` is1, including reset with Bypass On. Setting the boolean On starts convergence; during the ramp the prior effect contribution remains weighted by `1-bypass_`. Dry is the continuously refreshed2048-sample ring of sanitized input. Reset clears history and copies control values immediately, so reset behavior differs from a live toggle.

Observed evidence: [agent072](agent072-bypass-dry.json),48kHz/block128, has16 static logical rows, including8 Bypass-on. Audible-path delays are native2048/reference2417; reference neutral uses2419 separately. Its onset/end100ms and50ms descriptors concern input timing in fixed states. Agent072 explicitly leaves switching/automation/state history unresolved; these records cannot measure toggle clicks, recovery time or hidden-state continuity.

Smallest prospective qualification: continuous voiced input then BURST/gap, both toggle directions at recorded positions, with nonneutral Pitch/Drive/Mix/Output; preserve raw levels and fixed latency, inspect discontinuity/derivative, ramp residual and recovery versus an uninterrupted wet companion. Include edits made during Bypass; distinguish host suspend/reset. No such sequence is claimed executed.

Verified SHA256 bindings (current sources equal072's bindings):
- VoiceEngine.h: `0360b2663e9927ced5c9b96cb18a91e69342c14c859cdbf4fb72e3eb40f20ad6`
- VoxShift.cpp: `158f1a3b104015ebe899172797d2fa5c63932ab788e75181f4a1d7bf1e22cfb5`
- agent072 JSON: `0d6953c78702f1e6c99157aa6aa859934a810939375657645e510785600850b2`
