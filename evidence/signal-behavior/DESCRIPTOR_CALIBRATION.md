# Ideal-envelope descriptor calibration

The unchanged old descriptor finds the exact known shift in **all 75 ideal
cases**, but its confidence criterion passes only **56/75**. In its original
125/250 Hz, 50-row audio-envelope scope, ideal confidence passes **41/50**.
This is a theoretical measurement-resolution check, not a native audio result.

| Input f0 | Ideal cases | Exact best shift | Confidence passes | Count failures | Near-optimal-width failures |
| --- | ---: | ---: | ---: | ---: | ---: |
| 125 Hz | 25 | 25 | 17 | 0 | 8 |
| 250 Hz | 25 | 25 | 24 | 0 | 1 |
| 500 Hz | 25 | 25 | 15 | 10 | 0 |
| All | 75 | 75 | 56 | 10 | 9 |

All shape-RMS checks pass. No ideal level reaches the descriptor's -100 dBFS
floor, so clamping does not affect this calibration. Maximum best-shift error
is exactly zero on the 0.01-semitone search grid; tiny nonzero losses are ordinary
floating-point roundoff. All 75 cases and full raw ideal line levels, search
grids and loss curves remain in [descriptor-calibration.json](descriptor-calibration.json).

The ten count failures are all five formants for input500/Pitch+6 (11 harmonics
in band) and input500/Pitch+12 (eight harmonics). These 25 input500 cases are
additional diagnostic scope; the old native envelope gate used input125/250.

The nine width failures have one contiguous near-optimal region each:

| Input f0 | Pitch | Formant | Harmonics | Near-optimal width, semitones |
| --- | ---: | ---: | ---: | ---: |
| 125 | -12 | -12 | 125 | 1.03 |
| 125 | -12 | -6 | 125 | 1.21 |
| 125 | -12 | 0 | 125 | 1.42 |
| 125 | -12 | +6 | 125 | 1.70 |
| 125 | -12 | +12 | 125 | 2.17 |
| 125 | -6 | +6 | 88 | 1.19 |
| 125 | -6 | +12 | 88 | 1.50 |
| 125 | 0 | +12 | 63 | 1.07 |
| 250 | -12 | +12 | 63 | 1.07 |

These are not sparse-harmonic failures: some have 125 harmonics. The old loss
uses adjacent-harmonic dB differences with a fixed 0.25 dB² near-optimal margin.
As spacing becomes denser, adjacent differences become smaller; the same shift
displacement can change that loss less. Confidence width is therefore sensitive
to the harmonic grid even with perfect analytic data. The ideal best shift can
be exact while the original conservative width rule remains false.

The calibration follows the dated [predeclaration](DESIGN.md). Every line is
`0.1*E(v/F)`, sampled at `v=k*P*f0` through 8000 Hz, with the **same fixed 0.1
linear scale in all rows**. It is not a fitted output level or the varying native
input gain. The frozen descriptor itself selects 200..8000 Hz and uses every
original threshold. These dimensionless theoretical amplitudes are converted
to dB for that descriptor; they are not measured candidate dBFS.

Run [calibrate_descriptor.py](calibrate_descriptor.py) with the unchanged V3
interpreter and a new destination:

```sh
/private/tmp/dsp-lab-yin-f500-env-v3/bin/python -B \
  evidence/signal-behavior/calibrate_descriptor.py \
  --output /absolute/new-ideal-descriptor-calibration.json
```

The recorded run checked all 3,448 V3 dependency identities and the frozen
descriptor, runtime record, script and design before and after; all matched.
The script calls only scalar envelope/descriptor functions, and explicitly
blocks waveform generation, native measurement and rendering. There were zero
audio files read, generated waveforms, plugin/host loads, captures or native
audio measurements. It uses shared DSP Lab hashes/runtime/finite JSON and the
existing plugin-owned descriptor, without adding generic infrastructure.

This calibration does not alter the old 32/50 native envelope outcomes or any
historical gate, and does not identify which native failures are explained by
measurement uncertainty. It establishes a limitation that the separate
signal-behavior report must disclose. Actual installed/finalist behavior still
requires its own retained audio, independent spectral observations and stated
resolution limits. Earlier F500 reports, sources, thresholds and environments
remain unchanged.
