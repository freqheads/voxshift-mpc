C010-r4-uncompensated is compiled and unpromoted. Frozen C010-r2 changes
only `pulseGain=F/P` to `pulseGain=1.0`. Full source-tree/manifest comparison,
query/off sibling proof and the unchanged ABI3 (800 bytes, every field) pass.
SDK Builder and pinned DSP Lab supplied compilation/provenance. No plugin
hosting, Engine tick, audio/PCM, reference or held-out access occurred.

The exact r2 matrix report and all 67 retained case-result hashes were checked.
Its 71 actual outputs remain measurement evidence; broad successful audio was
disposed after approved independent rereads. Only JSON was opened here. For
H125 and H250 at isolated octave controls, r2 candidate-minus-reference RMS
error follows neutral + 20log10(F/P) within 0.220 and 0.339 dB respectively.
The actual neutral offsets are +2.7867 and +2.3715 dB. Removing that explicit
amplitude factor predicts off-neutral errors near those offsets; these are
prospective projections, not r4 audio measurements. No neutral pad is applied.

The three frozen laws serve different models: A=F/P preserves coherent pulse
area, A=sqrt(F/P) preserves incoherent per-time grain energy when cross terms
vanish, and A=1 preserves source pulse physical amplitude. Support S=T/F,
density P/T, periods, clocks, source cursor, fallback, window and all other DSP
stay identical. A=1 can still produce coherent overlap/energy/headroom changes.
Every law gives A=1 at unity. Common-offset spectral shape cannot choose among
stationary scalar laws; native levels, failures and transients remain required.

The prospective plan reuses r3's nine exact query/off public pulse pairs with
gain checks changed to exactly 1. It preserves input levels, timing, masks,
48 kHz/128-frame setup and retention. Root authorization of its exact hash is
required before execution. It does not directly test the distinct H125/H250
matrix projection. No promotion, pitch/envelope/alias fix or sonic identity
follows from this bounded compile and retained-measurement interpretation.
