# P100 stationary pitch-family interpretation

`comparison/parameter100_pitch_family.py` supplies a thin P100 policy layer over
DSP Lab harmonic projections and the existing core YIN/spectral observations.
It opens no files, loads no plugins, changes no audio and fits no frequency.
Callers own complete-capture verification, source-time/control matching and the
independently measured neutral delay added to each analysis window.

`measure_pitch_family(audio, sample_rate, *, pitch_observation,
start_frame=0, stop_frame=None, channel=0, intended_frequency_hz=None)` accepts
finite float32 stereo audio, Hz and integer frame bounds. Supply the matching
existing core stationary `pitch` record, including every DSP Lab YIN candidate
and the existing dominant spectral peaks. It returns detached finite JSON data.
Invalid inputs raise `ValueError`; missing required record fields raise `KeyError`.

Each YIN alternative retains its frequency/period and receives DSP Lab Hann
H1 through floor(8000/f0) peak-amplitude projections. Raw odd (including H1) and
even harmonic energies, their ratio, the prominent harmonic indices and their
greatest common divisor remain visible. Dominant spectral peaks get nearest-grid
harmonic indices and signed Hz/bin/cents residuals. Spectral peak powers are
density observations; their relative weights are never labeled total output
energy. The report retains all alternatives rather than choosing the strongest
partial or automatically accepting the first YIN minimum.

The prospective harmonic floors are -80 dBFS and -40 dB below the strongest
projected harmonic. Retained spectral peaks use -100 dBFS/Hz and -40 dB below the
strongest retained peak. Supported primitive-family evidence requires at least
two prominent projected harmonics with index gcd=1, two matched retained peaks,
95% of retained prominent peak power within 1.5 analysis bins, and weighted RMS
grid residual no greater than 1.25 bins. These are explicit diagnostic thresholds,
not a reference-fidelity or listening threshold. Retained peak selection and
finite-window resolution limit the observations.

A pure even family is nonprimitive on the lower grid and can support the higher
primitive grid. A supported primitive grid with absent or subfloor H1 remains
`unresolved_missing_fundamental`. Multiple supported families more than five
cents apart, unvoiced YIN, sparse evidence and off-grid signals remain unresolved.
Only one supported primitive family with prominent H1 yields a descriptive
`adjudicated_fundamental_hz`. This is not a perceived-pitch guarantee; physically
present components below the declared floors can remain unobserved.

`intended_frequency_hz` creates a separate grid witness after interpretation.
It never enters the candidate roster, ranking or family decision. In particular,
an unchanged 125 Hz family can lie on a requested 62.5 Hz grid while having no
qualified odd harmonics: that is a nonprimitive grid match, not evidence of an
octave-down fundamental. Target-grid odd/even observations and fundamental
presence remain explicit without substituting the target for a measured family.

`compare_pitch_families(reference, candidate)` requires matching rates, channels,
policies and observed window lengths, and returns candidate-minus-reference
cents only when both fundamentals are supported. It retains both full records
and returns `None` for an unresolved comparison. Different absolute window
bounds are permitted for independently calibrated processor delays; source-time
and control matching remain the caller's responsibility.

Run the generated-only calibration with the pinned interpreter:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B tests/test_parameter100_pitch_family.py -v
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent012_reproduce.py
```

Calibration includes a strongest sixth harmonic, attenuated/absent/subfloor
fundamentals, a pure even family, a real subharmonic, an unchanged family on a
half-frequency intended grid, off-grid tones, noise, a single sinusoid and
silence. These mathematical cases establish policy behavior only. Actual native
and reference captures require a separate root-verified followup.
