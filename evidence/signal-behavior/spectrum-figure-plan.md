# Signal-content figure plan

This new behavior study presents measured VoxShift audio independently of any
Little AlterBoy comparison. It does not change the historical F500 criteria.

The figure uses the existing 125 Hz public synthetic fixture, Pitch=0,
Formant=-12/0/+12, Transpose, Link off, Drive=0, Mix=100%, Output=0 and Bypass off.
Show both the actual installed binary from `installed-plan.json` and experimental
T045 from the retained ordinary matrix. T045 is the previously selected
lowest-development-score finalist; its inclusion is fixed before generating
these plots, not chosen for the appearance of the new spectra. Other finalist
measurements are reported separately.

Use unchanged V3 DSP Lab `harmonic_levels` on channel 0, frames 48000..144000,
48 kHz, 64 harmonics of 125 Hz. Keep the Hann-windowed peak amplitudes in dBFS,
with no output normalization, fitted gain/delay, resampling or audio changes.
Read finite stereo float32 WAVs and check source/manifest/output identities.
Publish full scalar levels and provenance alongside the PNG/SVG figures. Raw
audio stays local. The input spectrum uses the same projection and scale.

Dots sample a declared harmonic grid; this plot does not estimate or prove F0.
The independent broad spectral/periodicity analysis supplies that evidence.
Dashed guides show expected synthetic envelope features at
`[800,1600,3200] * 2^(Formant/12)` Hz, rather than detected peaks. The -110..0 dBFS
display bounds do not remove values from the scalar data. Harmonic sampling,
fixed downstream coloration and finite-window resolution limit interpretation.

Matplotlib runs in a separate plot-only environment. DSP measurements remain
in the unchanged V3 runtime; the plotting step reads scalar JSON and loads no
audio or plugins.
