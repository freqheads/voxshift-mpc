# Analysis-rate decimation feasibility

Worker096 tested a private factor-two analysis-rate prototype. It is rejected
for promotion: the short anti-alias filter misses its declared response
targets, and one calibrated full-output pitch case fails by an octave. No
maintained DSP, default, dependency pin or installed plugin changed.

The source snapshot uses DSP Lab
`4a96611a72a6c5970996d374b3ceb47dae5c351d` (`1.2.0.dev13`). The prototype
reuses its `FirF64`, `RollingYin` and crossing helpers; the existing VoxShift
tracker retains its Hz range and selection policy. Only the private mono
analysis feed is decimated. The stereo audible path, raw model history,
rendering rate and full-rate control smoothing remain unchanged.

## Prospective protocol and filter result

The plan and filter design were frozen before compilation or captures. The
single candidate uses a 33-tap linear-phase FIR designed with SciPy `remez`:
passband 0–10 kHz, stopband from one quarter of the source rate to source
Nyquist, and weights 1:10. The declared filter targets were at most 1 dB
peak-to-peak ripple over 80 Hz–10 kHz and at least 40 dB stopband attenuation.
They were not adjusted after measurement.

| Source rate | Analysis rate | Passband ripple | Stopband attenuation |
| --- | --- | ---: | ---: |
| 44.1 kHz | 22.05 kHz | 4.933 dB: fail | 31.124 dB: fail |
| 48 kHz | 24 kHz | 1.574 dB: fail | 40.776 dB: pass |

This is a finite filter, not a brickwall at 10 kHz. A longer filter or a
different design would be a new study with its own response and delay.

## Explicit clock and support contract

`FirF64` consumes two chronological source samples and emits its phase-zero
output. That output becomes available one source sample after its FIR endpoint.
The FIR group delay is 16 source samples; its complete endpoint-to-oldest-tap
support is 32 samples. The additional nominal analysis delay is therefore
17 samples: approximately 0.3855 ms at 44.1 kHz or 0.3542 ms at 48 kHz. These
figures exclude the existing analysis filters, pitch acquisition and any host
or physical audio buffering.

The private `DecimatedVoiceResult096` deliberately differs from the maintained
observer. Its `analysis` member retains the actual lower-rate YIN/crossing
clock, curve indices and crossing brackets. Selected evidence maps publication
counts and period lengths to source units. Its oldest/newest support ages
include every FIR tap and the delivery lag. Evidence is withheld if that
complete support predates written source history. The group-delay value never
replaces the larger support requirement.

An adjacent-sample crossing bracket at the analysis rate cannot simply be
renamed as a full-rate observation. The old native observer ABI is therefore
not a valid interface for this prototype. A future implementation would need
an explicit versioned observer and analysis policy rather than changing units
inside the old schema.

Across 1,547,280 source frames, the candidate performed 773,640 tracker pushes.
All source/analysis clock checks and 1,017,790 available-evidence support checks
passed. That is a mechanism count, not a measured CPU reduction.

## Complete-output observations

The finite cohort contains 48 cases at the two rates: rich 65/110/220/800 Hz
sources at opposite Pitch/Formant extremes and neutral, both automatic modes,
weak/missing fundamentals, noise, phase-inverted and one-sided stereo, changing
notes, and a 9.85 kHz tone. Both baseline and candidate produced all 96
captures once. Full startup, body and tails remain in the local float streams.
No gain, delay, phase, polarity or normalization was fitted.

All captures were finite, the four runtime error counters remained zero, and
all eight neutral candidate cases reproduced the input exactly. Those checks
do not establish pitch or sound quality.

For 44 cases with declared synthetic F0, the existing broad DSP Lab YIN
observer was calibrated on the actual source and ideal target before scoring
the full output. Its search was 25–2,200 Hz, without a target-centered search.
The unchanged acceptance limit was 25 cents:

| Variant | Within 25 cents | Outside 25 cents |
| --- | ---: | ---: |
| Full-rate baseline | 44 | 0 |
| Decimated prototype | 43 | 1 |

At 44.1 kHz with source 800 Hz, Pitch −12 and Formant +12, the source and
ideal-target calibrations qualify. The baseline output estimate is 399.967 Hz;
the candidate estimate is 199.959 Hz against the 400 Hz target, an error of
−1,200.354 cents. The candidate's internal source estimate is about 400.110 Hz.
Its other two 800 Hz controls also retain that internal octave error even
though neutral reconstruction and the upshift output metric pass.

The inherited all-in-one probe flag also demands a modeled voice and no
wrong-source frames throughout its warm interval. Its noise, near-10 kHz and
changing-note failures remain visible for both variants; they are not silently
counted as nominal acceptance. The 9.85 kHz tone is outside the declared
65–1,000 Hz source-F0 cohort, so its vocal-band hypotheses are descriptive.
The largest raw output peaks are 4.597837 FS for the baseline and 4.597916 FS
for the candidate. No limiter or output normalization was added.

## Limits and retained work

Only a compiled standalone engine and one production floating-point recipe
were exercised. There is no CPU timing, MPC execution, native/VST3 observer
integration, natural-vocal capture, listening verdict, formant-spectrum
qualification or production acceptance for this policy. No private recording
or reserved clip was opened.

The first preparation command timed out during cold imports before generating
a freeze or compiling. The first compile then failed because the known macOS
C++ include override was omitted. Both setup failures are retained; the same
declared cohort ran once after setup was corrected.

[Scalar evidence](../evidence/rolling100/analysis-decimation096.json) records
source/build hashes, all cases, filter failures and verification. The private
API patch, coefficients, probe, original failures and complete synthetic float
streams remain under `/private/tmp/voxshift-rolling100-096`.
