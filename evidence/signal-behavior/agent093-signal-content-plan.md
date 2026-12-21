# VoxShift synthetic signal-content measurement plan

Declared before this new audio analysis. This is a descriptive assessment of
VoxShift's own Pitch/Formant behavior, separate from the earlier reference and
functional acceptance reports. Those reports, thresholds, seals, sources,
runtime and captures remain unchanged. No plugin hosting or rerender is planned.

## Expected physical behavior

For controls in semitones, P=2^(Pitch/12), F=2^(Formant/12). The expected
excitation fundamental is input_f0*P. Formant moves the smooth spectral envelope
from E(v) toward E(v/F), independently of excitation frequency. Pitch alone
should change excitation spacing while the envelope remains near its original
absolute frequencies. The source-time cursor and captured duration are fixed.

At Pitch−6, input125/250/500Hz yields88.38835/176.77670/353.55339Hz. At Formant+6,
the input envelope features800/1600/3200Hz move toward1131.37/2262.74/4525.48Hz.
At Pitch0, changing Formant should preserve the input fundamental. A strongest
spectral partial can be a higher harmonic; its frequency alone does not define
the underlying fundamental or perceived pitch. Weak fundamental/odd-harmonic
content and dominant octave periodicity must therefore be reported separately.

## Fixed retained case set and region

Analyze all225 ordinary synthetic static outputs: three public experimental
models T045/T040/T077, input fundamentals125/250/500Hz, Pitch and Formant each
−12,−6,0,+6,+12. Input and output are existing48kHz stereo float32 captures.
Use frames48000..144000, the same two-second stationary region in every case.
This is body0.75..2.75s; no alignment, gain/polarity fit or normalization.
Record full duration, raw steady RMS/peak/DC and channel differences.

Explicitly summarize all isolated-Formant rows (Pitch0) and all Pitch-only rows
(Formant0) for all three input fundamentals. Treat the nine Pitch−6/Formant+6
rows as a separate cross-knob investigation, with matched neutral, Pitch-only
and Formant-only controls and endpoint context. Existing input waveforms are
measured as calibration/context; they are not regenerated for plugin capture.

## Independent spectral and periodicity observations

Use installed DSP Lab/NumPy/SciPy APIs in the existing analysis interpreter.
Create no new estimator package or plugin-local hosting/metric framework.

- Compute a full Hann-window periodogram on the fixed two-second region with
  no detrending. Use fourfold zero padding: frequency sampling0.125Hz, true
  window resolution0.5Hz. Retain calibrated PSD and dominant local spectral
  peaks over30..2200Hz and30..8000Hz. A peak is a partial observation, not an
  automatically selected fundamental. No expected frequency constrains peaks.
- Compute normalized zero-mean waveform autocorrelation over every integer lag
  ceil(48000/2200)..floor(48000/30), retaining local maxima and the complete
  curve. The normalization uses the two actual overlapping segment energies.
  Raw DC/RMS remain reported; DC removal is only inside this periodicity
  descriptor. Integer-lag frequencies and finite-window limits remain explicit.
  Do not choose a maximum by closeness to the expected fundamental.
- Remeasure shared full-range YIN30..2200Hz with its existing0.15/1e-6 settings.
  Preserve its first choice, every alternative and all confidence/difference
  curves. These are candidate-generating analyzer settings, not new functional
  acceptance limits. Expected control frequencies are annotated after analysis.

The independent periodogram, autocorrelation and harmonic-family observations
will determine whether an octave-selected YIN result reflects a dominant
partial, a weak but measurable lower fundamental, genuinely different harmonic
spacing, or unresolved evidence. No target-guided correction is permitted.

## Harmonic amplitudes, envelopes and residual energy

For all rows, shared Hann harmonic measurements at the unconstrained selected
YIN frequency retain actual harmonic frequencies and dBFS magnitudes through
8kHz. The existing broad envelope displacement search (−18..+18st,0.01st grid,
adjacent-harmonic level differences without fitted gain) is descriptive. Report
its estimate, complete objective curve and existing confidence diagnostics,
including sparse/ambiguous500Hz cases; do not replace the old pass flags.

For each of the nine suspect rows, examine up to the first eight YIN period
candidates in their original lag order, without expected-frequency selection.
For every candidate use shared rectangular harmonic_components over the full
fixed region through8kHz, retaining complex peak amplitudes, phases and all
harmonic levels. Quantify first-partial amplitude, odd/even harmonic power
proxies and a Fourier partial-reconstruction residual. Reconstruction uses
only directly measured DC and complex Fourier components at that candidate;
there is no frequency, delay, gain or phase optimization. Noncoherent bases and
leakage mean component power sums are descriptive and need not form an exact
energy partition. Preserve raw total/residual energy and that limitation.

Also use shared band_energy_db with nperseg96000/noverlap0/power-floor1e-30,
with bands centered on each candidate harmonic±1Hz and their complement through
8kHz. Retain line/complement power and every band value. These are descriptive
spectral-energy measurements with leakage and STFT boundary padding retained;
no residual or audibility threshold is invented from these results.

## Interpretation and reporting

Report the three issues separately: physical harmonic spacing/fundamental,
dominant partial/periodicity, and spectral-envelope movement. In particular,
Pitch0 isolated-Formant behavior must receive its own clear measured summary;
a combined-control corner cannot establish that the entire effect is nonworking.

This analysis defines no new pass tolerance, listening verdict or override of
historical gates. State positive behavior, measured deviations and remaining
ambiguity. Strong weak-fundamental evidence does not alone establish perceived
pitch; no listener result is inferred. Bit identity to a reference processor is
not an acceptance condition of this new assessment.

A temporary analysis script and detailed spectral/periodicity arrays stay
outside Git. A new public scalar report may name the three already-public
models and synthetic settings, but contains no audio, private fresh identities,
source paths/hashes or blind-session keys/maps. Do not stage before root review
or strict no-audio/privacy checks. Preserve the exact case set, method settings
and all adverse findings. No source/runtime/parameter retuning or new rendering.
