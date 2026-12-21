# Retained-audio timing check

Before measuring activity, fix this supplementary behavior descriptor on all
75 installed and all 225 ordinary experimental rows. No new capture or historical
criterion change is involved. Equal buffer length alone does not prove preserved
signal duration, so also measure the active burst in the actual output.

Use channelwise RMS in consecutive 480-frame (10 ms) nonoverlapping windows over
the whole 48 kHz recording. An active window exceeds the greater of 1e-5 linear
RMS (-100 dBFS) and 1% of that channel's RMS in frames 48000..144000 (-40 dB
relative to the steady region). Keep raw audio/levels unchanged. Record first
active-window start, last active-window stop, their span and inactive internal
windows. This is an explicitly relative activity detector, not audio gain fitting.

Apply the same rule to each of the three retained inputs. Compare output spans
descriptively with the known three-second source body. Retain boundaries both
raw and relative to the source body plus reported latency. Window quantization,
10 ms fades, processing startup and ringing can move activity boundaries; no new
strict latency/duration tolerance or all-properties pass is introduced. This
coarse detector cannot resolve within-cycle support holes or establish tracking
of arbitrary nonstationary material. Retain every row and recheck WAV hashes.
