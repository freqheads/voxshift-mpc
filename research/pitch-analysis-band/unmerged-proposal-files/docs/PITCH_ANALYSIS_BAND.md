# Pitch-detection filtering

Rolling builds use a **70 Hz high-pass and 15 kHz low-pass for pitch detection
only**. The audible stereo input, cycle-model histories, processed signal and
output are not passed through these filters. Changing the detector feed can
change the pitch decisions and therefore the resulting effect, but it does
not apply a 70 Hz–15 kHz EQ to the sound.

The existing second-order Butterworth sections provide approximately −3 dB at
each cutoff and 12 dB/octave asymptotic attenuation. Energy outside the band
is attenuated rather than eliminated. The low-pass cutoff is
`min(15000, 0.475*sampleRate)` Hz, keeping it below Nyquist at lower rates.
Coefficients are prepared outside processing, and reset clears the filter
histories. The change adds no sections, lookahead or output queue.

Both adaptive and ordinary rolling pitch trackers receive the filtered feed.
With `legacyMid`, it follows the existing half-sum of the stereo input. With
`stableEnergyChannel`, each channel is filtered continuously before reference
selection; the selected sample is not filtered a second time. Guided stereo
uses the same policy for its common tracker and both rendering lanes.

The pitch search remains **65–1,000 Hz**, and confirmed estimated pitch must
still reach **110 Hz** to open canonical rolling's processed route. The filter
cutoffs, detectable fundamental and render threshold serve different purposes.
In-band harmonics can identify a fundamental below 70 Hz, and filtering does
not guarantee a correct estimate. The existing off-band/boundary failure
fixtures remain part of validation.

This updates the rolling renderer's previous 80 Hz / 10 kHz detector filters.
Studio and the archived optional Studio pitch-guard/source-filter studies keep
their existing algorithms. Historical measurements retain their original
sources, input hashes and results; they do not establish quality or CPU
qualification for this changed feed. Studio remains the ordinary build
default pending rolling's complete qualification.

## Functional checks

Run with the interpreter containing the published DSP Lab requirements pin:

```sh
python -m unittest discover -s tests -p test_pitch_analysis_band.py -v
python tests/rolling110_gate.py --output /absolute/fresh-routing-report
python tests/throughput_runtime.py --output /absolute/fresh-runtime-report
```

The three focused tests pass at 8, 22.05, 32, 44.1, 48, 96 and 192 kHz. They
measure the actual filter sections, reference selection and reset/reprepare
behavior. Exact full-band history and neutral/Mix-zero/Bypass output checks
include 40 Hz and, where supported, 18 kHz. The routing tests also pass with
strict and paired-session compositions and with contraction disabled; all nine
public runtime comparisons pass. These are engine checks, not an installed
MPC/VST3 host, listening or callback timing qualification.

## CPU and underruns

The change replaces coefficients in the existing sections. It adds no filters
or per-sample processing stages. Pitch decisions can nevertheless change model
capture and rendering work, so section counts alone cannot establish unchanged
callback cost. Compare complete callbacks against the old detector settings,
including low notes, routing boundaries, bright inputs, mode extremes and
silence recovery. At 44.1 kHz and 128 frames, the deadline is 2.902494 ms.
Retain every deadline miss and timing outlier. Standalone SDK callback timing
and the installed MPC application's audio-device underrun count are separate
measurements.

The implementation uses DSP Lab's existing `biquadTransposed` kernel; VoxShift
owns the cutoff policy and signal-chain placement. See
[runtime integration](RUNTIME_DSP.md), [adaptive analysis](ROLLING100_ADAPTIVE_ANALYSIS.md)
and [110 Hz routing](ROLLING_110HZ_ROUTING.md).
