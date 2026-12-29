# Synthesized-voice component diagnostic

The persistent local player is at
`measurements/listening/component60-01/session/index.html`. It compares only
two synthesized-voice components per full clip. Both omit the original-signal
remainder; missing breaths/consonants are expected. It is not a full-plugin
candidate comparison.

Four existing audited WAVs were copied byte-for-byte through DSP Lab prepare_ab.
Full durations are 716160 and 1327104 frames at 44.1 kHz, including the original
prefixes/tails/framing. No new render, crop, normalization or fitting occurred.
The fresh key remains unread and outside the public tree. Earlier sessions and
key metadata are preserved.

All eight fully muted local browser checks passed. Whole stage/browser commands
took 0.694 s / 2.502 s, each exited 0, and browser scratch was removed. Durable scalar
receipts are `component60-listening-stage01.json` and
`component60-listening-browser01.json` under
`evidence/blocked-pitch/dropout42`.

The subsequently reported feedback is that both components still pulse in both
cases. No key decoding is needed for that result. This does not establish that
gain motion alone explains the remaining sound. Keep the player/key until the
user finishes this diagnostic; it is separate from every older audition.
