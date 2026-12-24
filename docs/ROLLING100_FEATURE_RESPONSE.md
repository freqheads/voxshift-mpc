# Paired harmonic-tag response study

This study does **not** qualify the rolling renderer for production or for
sub-5 ms transformed response. All sixteen actual standalone captures report
zero queued samples and all eight paired outputs change immediately. That
immediate difference includes unshifted innovation; it does not establish that
the new input material has already been transformed successfully.

## Inputs and frozen processor

Agent051 used the exact Agent050 candidate: engine `1ef014b…`, 48 kHz, callback
partition 128, capture deadline 1 ms, model-gain time 350 µs, adaptive crossing/YIN
analysis with provisional evidence permitted, stable stereo reference,
source-residual phase, narrow vocal envelope and adaptive cycle size. Controls
remain Transpose, Drive 0, Mix 100%, linear gain 1, Link off and Bypass off.
All setup values and source hashes are retained in the evidence.

The source uses the existing analytic-RMS harmonic fixture at 110, 220 or 800 Hz.
A paired input adds a 0.01-amplitude cosine to one harmonic (9, 5 or 3,
respectively), beginning at an input-only frozen random sample and lasting
150 ms. Event frames are 21524, 23928 and 21139. Pitch is ±12 semitones with
Formant 0; two additional 110 Hz/Pitch +12 cases use Formant ±12. No event time,
tag identity or source frequency is communicated to the processor. Both paths
are identical before the event and have a final silence tail. There is no
output normalization, fitted gain, delay, phase or polarity.

The source, profile, probe, observer and input hashes were frozen before any
calibration, compilation or capture. The study reuses the exact frozen
Agent050 thin probe and the existing capture adapter; DSP Lab owns float
transport, disposable audio, signals, projections and provenance.

## What the observer measures

Paired differences are measured in final output, periodic and innovation
stems. DSP Lab projects each difference onto the original tag frequency and
the intended pitch-shifted tag frequency in one common harmonic basis. Windows
are 1, 2, 5, 10 and 20 ms, advanced in 0.25 ms steps through 60 ms after the
event. Every window includes its actual pre-event support; samples are neither
shifted nor fitted.

The prospective diagnostic recognizer requires rank 5, signed-basis Gram
leakage ≤0.25, condition number ≤10, raw target projection amplitude ≥0.001,
and target amplitude at least twice the unshifted projection. These are explicit
recognition settings, not universal quality or audibility thresholds.

Before any capture, the same observer processes a known target-frequency tag,
an incorrect unshifted tag, silence, and a target tag delayed exactly 480 samples
(10 ms). Thirty-eight of forty case/window combinations calibrate. The two
1 ms low-carrier downshift windows cannot condition the basis adequately and
remain inconclusive. All source/silence controls are rejected and no delayed
control is recognized before its actual onset.

A supplied-frequency projection does not independently select output F0. A
candidate artifact or another altered harmonic can enter the expected band.
These bounded observations therefore retain separate pitch/formant and
listening requirements. Formant-dependent tag amplitude has no qualified
ground-truth model here, so failed recognition can reflect attenuation,
mixture or observer limits and does not identify exact audible latency.

## Observations

All eight output prefixes are exact and every first nonzero and first >0.001
paired difference occurs at the input event. All ordinary model/history/filter
failure counters remain zero. Sparse pre-event observations show voiced,
valid models with tracked frequencies approximately 110.00064, 220.00397 and
800.106 Hz; the source tracker is not at a wrong octave in that context.

The table uses the **same 2 ms analysis window** for first recognition in every
row. The final column reports the earliest confirmation across all declared
windows of a continuous 2 ms run of recognized endpoints. Confirmation is
reported at its actual later endpoint, not backdated to the run's start.

| Source | Pitch / Formant | First recognized band, 2 ms window | Earliest sustained confirmation, any window |
| --- | --- | ---: | ---: |
| 110 Hz | −12 / 0 | 6.00 ms | None through 60 ms |
| 110 Hz | +12 / 0 | 3.50 ms | None through 60 ms |
| 220 Hz | −12 / 0 | 1.25 ms | 9.00 ms, using 2 ms window |
| 220 Hz | +12 / 0 | 3.75 ms | None through 60 ms |
| 800 Hz | −12 / 0 | 2.75 ms | None through 60 ms |
| 800 Hz | +12 / 0 | None | None through 60 ms |
| 110 Hz | +12 / −12 | 3.00 ms | None through 60 ms |
| 110 Hz | +12 / +12 | 8.00 ms | 10.50 ms, using 5 ms window |

Some expected-band detections occur below 5 ms, but they are intermittent.
No case provides a confirmed sustained recognition run below 5 ms under this
policy. An early isolated detection cannot be presented as settled transformed
output. This result also does not prove that every nondetected interval is
untransformed or audible: the fixed detector and amplitude limitations remain.

High-harmonic tags do not qualify response of the fundamental, the complete
spectral envelope, cold acquisition or arbitrary changing voices. These tests
use the standalone `.tick` engine, not the native wrapper, VST3 or MPC hardware.
No natural recordings, listening trials or CPU timings were used. Zero queue,
source-model history, acquisition and physical monitoring latency remain
separate claims. Studio remains the production default.

## Reproduce and API

The adapter accepts a previously frozen Agent050 candidate with the reviewed
header and its exact probe:

```sh
/private/tmp/voxshift-rolling100-pin-env/bin/python \
  comparison/rolling100_feature_response.py prepare \
  --candidate-freeze /private/tmp/voxshift-rolling100-050/freeze001/freeze.json \
  --output /private/tmp/NEW-FEATURE-FREEZE

/private/tmp/voxshift-rolling100-pin-env/bin/python \
  comparison/rolling100_feature_response.py run \
  --freeze /private/tmp/NEW-FEATURE-FREEZE/freeze.json \
  --output /private/tmp/NEW-FEATURE-RUN
```

`prepare(candidate_freeze: Path, output: Path)` requires an existing candidate
freeze with sibling `source/` and `rolling100_050_candidate_probe.cpp`. It copies
them into a fresh destination, verifies the reviewed header and installed
noneditable DSP Lab pin, then records input/source/adapter/probe hashes.

`run(freeze_path: Path, output: Path)` checks those exact bytes and regenerates
the same inputs, calibrates every observer before compilation/capture, builds
the frozen actual engine and writes the scalar report and nonaudio sparse
observation traces. Paths must be new; invalid pins, changed sources/inputs or
an existing destination raise errors. Audio belongs to the shared temporary
workspace and is removed when the run exits. The module imports no native or
device host. Its internal `band_observation` and `scan` implement this plugin's
declared recognition policy and are not general latency-estimation APIs.

[Compact evidence](../evidence/rolling100/feature-response051.json) includes
settings, build arguments, hashes, every case/window summary and calibration
outcomes. The full local report is
`/private/tmp/voxshift-rolling100-051/run001/summary.json`; its complete curves
retain support, Gram conditioning and source/target magnitudes at every endpoint.
Fourteen artifact/reporting checks pass in that directory's parent
`verification.json`. Those checks verify the evidence, not production quality.
