# Installed VoxShift signal-content supplement

Declared UTC: 2026-12-21T12:43:29.331678+00:00

This is a new, separate read-only supplement. The earlier225-case research
plan, measurements, historical criteria and captures remain unchanged. Analyze
only retained synthetic installed-plugin captures; no hosting or rerender.

The six fixed cases are input250Hz with(Pitch,Formant)=(+12,−12),(0,0),
(+12,0),(0,−12), plus125Hz and500Hz at(+12,−12). At the primary250Hz
case, the expected fundamental is500Hz and envelope features800/1600/3200Hz
move toward400/800/1600Hz. A dominant1500Hz partial would be a third harmonic
of500Hz; it must not automatically be called the fundamental. The endpoint
inputs have expected fundamentals250Hz and1000Hz.

Use the same fixed48kHz frames48000..144000, Hann2s periodogram, fourfold
zero padding(0.125Hz grid,0.5Hz window resolution), broad30–2200Hz YIN
and all integer-lag normalized autocorrelation as the declared research-signal
analysis. No target-guided frequency selection, gain/delay/phase fitting or
new pass tolerance. Retain dominant partials and all YIN candidates.

For every case evaluate up to the first eight YIN candidates in original lag
order, symmetrically. Shared harmonic_components/harmonic_levels quantify
all harmonic amplitudes through8kHz, measured first-partial amplitude,
odd/even power, and harmonic-order power groups modulo3. Compare the complete
series with the subgroup at3,6,9,... to distinguish a strong third harmonic
from absent lower-series evidence. Keep unfitted Fourier reconstruction
residuals and shared line/complement STFT band energy, with finite-window
leakage/nonorthogonality caveats. Annotate expected controls only after the
measurements; do not force a candidate to the target.

Record full/steady peak,RMS,DC and above-unit sample counts as headroom
observations. Floating-point samples above1 alone do not prove hard clipping.
Installed reported2048-sample latency is separate from the research build's
2417; no alignment or waveform-reference matching is performed.

Detailed arrays and script stay outside Git. A separate public scalar report
contains synthetic settings and installed/research labels, no audio/private
fresh identities, source paths/hashes or blind-session maps. Preserve prior
reports and source/runtime bytes. No staging before review/privacy checks.
