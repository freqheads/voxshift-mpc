# Natural source-line envelope

`CycleEnvelopeProfile::sourceLineNaturalCubic` is an opt-in rolling-renderer
profile. It interpolates measured source amplitudes between harmonics, keeping
the significant source knots intact. The production default and installed
plugin are unchanged. This study does not establish natural-vocal, listening,
hardware, CPU or transformed-response acceptance.

The actual 63-case engine grid passes all 90 calibrated pitch windows, all 35
qualified formant cases and all 12 octave-up leakage cases. The 36 vibrato/glide
pitch windows remain inconclusive because the stationary observer rejects their
source calibration; one coarse-grid ideal formant case also remains unqualified.
These cases are retained, not counted as passes.

## Envelope and dependency API

The profile retains R4's significant carrier gate at 0.001 times the largest
non-DC source coefficient (−60 dB amplitude). It copies the significant
source-line log magnitudes, fills any intervening integer harmonic positions
using R4's existing log-linear interpolation, then prepares a uniform natural
cubic spline. The first and last significant amplitudes continue as constant
tails. A single significant harmonic produces a constant envelope without
fitting a spline. Silence clears model validity. No fundamental is injected and
no source or output audio is normalized or limited.

The explicit gap-filling policy matters for real spectra. The earlier held
study used contiguous significant lines; it does not qualify arbitrary gaps.
The actual component tests include a sparse spectrum, comparing the declared
uniform fill and natural spline independently with SciPy. This keeps each
significant source knot exact while smoothing between knots. Unlike the earlier
triangular profiles, it does not average away measured source amplitudes.

The target law remains `C′h = (Ch / E(h)) × E(hP/F)`, using the original complex
source bin, R4's carrier gate and arithmetic. Output Nyquist limits, phase
origins, model refresh, blending, control ranges and the full-band innovation
path remain engine policies. The new profile adds no source history or audio
queue.

Generic fitting and evaluation use DSP Lab
[`UniformNaturalCubicSpline<Capacity,double>`](https://github.com/freqheads/dsp-lab/blob/c9708385e89e8054c9dfe0c6010d3214826f5036/docs/api/spline.md)
at immutable pin `c9708385e89e8054c9dfe0c6010d3214826f5036` (`1.2.0.dev12`).
Both current requirements files select that pin; historical studies keep their
original source and package identities. No runtime spline implementation was
copied into VoxShift. Released native/VST3 plugins need no Python or DSP Lab
installation on the audio device.

The shared fitter invalidates its previous preparation on every attempt.
VoxShift prepares the envelope only in an unpublished capture generation and
publishes a complete accepted stereo model. Target retuning only evaluates the
accepted envelope. Callers must serialize preparation, reset and evaluation.
The policy and spline use bounded instance-owned storage with no callback C++
allocation, I/O, lock or worker thread. Engine storage grows from 2,743,032 to
3,136,288 bytes on this ARM64 Mac, including when an older profile is selected.
Construct large engine state outside the callback stack.

## Actual-engine results

The candidate uses source origins, adaptive source-cycle transforms, stable
channel analysis, provisional evidence and the stable-YIN conflict preference.
Capture attempts are 1 ms apart, model-gain smoothing is 350 µs, initial pitch
initializes from the first accepted estimate, unvoiced observations invalidate
model eligibility, and the legacy internal Formant range remains 24 semitones.
The complete setup is in the [frozen policy](../tests/fixtures/rolling100-natural-grid-policy.json).

The seven original fixtures and nine Pitch/Formant settings remain byte-exact
with the earlier study. At 48 kHz/block128, all four original ordinary
model/history/filter counters remain zero and all seven neutral captures equal
the input Float samples exactly. The formerly failing steady220,
Pitch−12/Formant+12 case has centers 1592.696/3206.939/6398.038 Hz, with errors
−0.0792/+0.0375/−0.0053 semitones against 1600/3200/6400 Hz. These pass the
unchanged one-semitone gate. Raw output peaks remain substantial: the maximum
is 4.59795 FS at steady65, Pitch−12/Formant+12. This result is not a headroom or
level-safety claim.

The grid retains the shared independent YIN selector, source/ideal calibration,
25-cent pitch gate, independent harmonic peak selector and −30 dBr source-grid
leakage gate. No expected pitch is fed to the selector. It is standalone engine
evidence under one production compiler recipe, not an actual plugin host test.
The old scalar probe does not expose every newer phase/tracker counter; native
observer2 and separate lifecycle studies remain necessary.

Both `-ffp-contract=off` and `fast` preservation builds compare the actual
before/after engines over five rates and seven existing profiles, including the
new stable-YIN preference: output, stems and 49 prior observations are exact.
Each build also passes 80 actual capture/size/stereo/reset/fault cases with an
exercised C++ allocation hook and zero callback new/delete calls. The independent
natural-spline/sparse-gap/single-line oracle differs from SciPy by at most
1.78e−15 log units, below its prospectively declared 2e−12 gate. ASan/UBSan and
the older detached envelope contract/control/fixture modes pass. Twenty strict
native settings tests and 17 vocal-adapter boundary tests pass; those Python
tests do not decode vocals or substitute for actual native readback.

## Reproduction

Use the interpreter containing the current immutable pin and fresh directories:

```sh
python tests/rolling100_063_natural_integration.py \
  --before /absolute/frozen/pre063/headers --output /absolute/new/contracts
python comparison/rolling100_natural_grid.py prepare --output /absolute/new/grid-freeze
python comparison/rolling100_natural_grid.py run \
  --freeze /absolute/new/grid-freeze/freeze.json --output /absolute/new/grid-run
```

The new grid entry point supplies only its declared profile and current pin to
the existing grid's transport and measurements; original 050/056 defaults,
policies and reports are unchanged. It freezes source, generated setup, adapter
dependencies, inputs and source-only calibrations before captures, checks their
hashes before/after, and uses DSP Lab's disposable audio workspace. Captured
synthetic audio is not retained. Natural-vocal audio stays on the Mac.

Compact per-case results and provenance are in
[natural-envelope063.json](../evidence/rolling100/natural-envelope063.json).
Full local artifacts are under `/private/tmp/voxshift-rolling100-063`.
