# AM phase and formant-envelope diagnosis

This study identifies two separate causes of failures in the frozen combined
candidate. It does not qualify a production default. No runtime source, public
control, original fixture or acceptance threshold changed.

The source is the released adaptive-transform engine `1ef014b2…`, captured by
Agent050. Setup remains capture 1 ms, gain smoothing 350 µs, adaptive stereo
analysis, the narrow vocal envelope and adaptive cycle transforms. Pitch and
Formant use ±12 semitones. All fixtures and Float bytes match Agent050.

## AM failures originate in periodic synthesis

The AM110 input has constant 110 Hz pitch and a known 5 Hz amplitude envelope.
The input-minus-predicted innovation is already **56.66 dB below the input RMS**.
At Pitch +12, source-grid odd components are predominantly in the periodic
stem, not the innovation. Internal source-C1 phase nevertheless varies over
0.6503 cycle. A C1-only phase correction can interpret amplitude-dependent
spectral leakage as actual source phase motion.

A prospective phase-only control changes the two existing setup flags, keeping
the waveform capture, tracker, gain, envelope and every audible control equal:

| Phase profile | Stabilize target | Scale source residuals | Passing AM pitch windows | Octave-up odd leakage, Formant −12 / 0 / +12 |
| --- | --- | --- | ---: | --- |
| Current residual experiment | true | true | 3/12 | −18.20 / −16.59 / −14.80 dBr |
| Prior audible-C1 lock | true | false | 4/12 | −18.41 / −12.50 / −10.06 dBr |
| Source origins only | false | false | **12/12** | **−34.70 / −43.39 / −46.65 dBr** |

The unchanged gates are 25 cents and −30 dBr source-grid odd power relative to
wet RMS for octave-up cases. The successful source-origins output still has a
strongly varying internal C1 phase diagnostic. That scalar therefore cannot
replace independently selected final-output pitch for this rich AM waveform.

Two controls rule out a simple stationary-observer explanation: known harmonic
targets with the same AM envelope pass all four calibrated pitch windows, and
the actual steady-source render multiplied by the known AM envelope also passes.
Neither control fits output gain, timing, phase or polarity.

An identification oracle divides captured cycle samples by the exact known AM
envelope. It repairs all 12 pitch windows and lowers octave-up leakage to roughly
−58 through −62 dBr, while leaving raw input, tracker and gain estimation intact.
This confirms that within-cycle AM contamination matters, but an oracle is not
a production algorithm. A causal prior-cycle AM-slope prototype also repairs
pitch, yet still fails two leakage rows and adds an entire period of model
evidence. The simpler source-origins profile requires neither mechanism.

**Next step:** qualify the existing source-origins setup on independently
measured vibrato/glides, full formant grids and transformed-feature response.
Innovation suppression or a new multi-harmonic phase algorithm is not justified
as the first AM repair by these results.

## Broad smoothing leaves original formant structure

At a steady220 snapshot, measured source FFT magnitudes for harmonics 1–30
match the known generating envelope within 0.040%. The smoothed source-envelope
division leaves carrier magnitudes around 0.60–1.40 in the low harmonics, rather
than removing that envelope. Source and shifted envelope peaks then compete.

Six previously problematic rows were frozen before measurement. Five are
qualified by Agent050's unchanged ideal-target calibration; the sixth remains
unqualified because its output harmonic spacing cannot identify the requested
centers using that observer.

| Envelope identification | Qualified formant rows passing |
| --- | ---: |
| Narrow triangular log smoothing | 0/5 |
| Broader triangular log smoothing | 0/5 |
| Existing R4 significant-line interpolation | 4/5 |
| Known generating-envelope oracle | 5/5 |

The tracker and source samples are unchanged in these controls. Increasing
smoothing is contradicted by this source. The supported next experiment is
unsmoothed log-line interpolation with sub-bin peak reconstruction, followed by
the complete source-calibrated formant grid. The exact-envelope oracle is a
diagnostic bound, not a viable identifier for unknown voices.

## Reproduction and API

[The adapter](../comparison/rolling100_am_envelope_diagnosis.py) accepts only
explicit paths and one named study. Use the noneditable DSP Lab efad pin and a
fresh output directory:

```sh
python comparison/rolling100_am_envelope_diagnosis.py \
  --candidate-freeze /absolute/050-freeze \
  --candidate-report /absolute/050-run/summary.json \
  --study phase --output /absolute/NEW-PHASE-STUDY
```

Choose `--study identification` for the six identification/control profiles.
The candidate freeze must contain `source/`, its frozen Agent050 probe and
`freeze.json`. It must identify engine `1ef014b2…`; all seven regenerated input
hashes must match. Missing files, a changed engine or fixture, an existing
destination, compilation/capture failure, changed baseline streams or an
inexact innovation reconstruction stop the command with an error.

Each invocation writes the source/settings policy and copies every candidate
header before building or measuring. DSP Lab provides installed include
discovery, input fixtures' signal primitives, Float transport, scratch ownership,
F0/harmonic metrics and provenance. The adapter owns only VoxShift profiles,
test access and acceptance interpretation. Outputs, stems, sparse observations
and binary/source hashes are retained as scalar evidence; scratch audio and
per-sample test rows are removed by the shared workspace.

The maintained adapter reproduced all 60 original study cases exactly. Twelve
baseline identification cases and six baseline phase cases match Agent050's
output, stem and observation hashes. Six plain source-origins builds using the
unmodified engine also match their detailed test-accessor versions exactly.
Fourteen verification predicates pass. An initial manual old-lock failure
count was corrected from nine to eight by the executable check; all failures
and thresholds remain unchanged.

[Compact evidence](../evidence/rolling100/am-envelope-diagnosis052.json) retains
every case, controls, gates, build commands and provenance. Full local artifacts
are at `/private/tmp/voxshift-rolling100-052`. These are 48 kHz standalone
measurements under one macOS compiler recipe. They make no native/VST3,
multi-rate, CPU, physical MPC, natural-vocal, listening or sub-5 ms response
claim. No device installation, production-default change or commit was made by
this study.
