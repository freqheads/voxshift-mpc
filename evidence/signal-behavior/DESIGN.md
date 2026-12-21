# Signal-behavior verification design

Status: source/definition and file-availability review only. No new audio has
been measured or captured for this note. This is a new functional-behavior
question: does the actual installed plugin produce the requested pitch/formant
behavior? Matching Little AlterBoy is not required. Earlier F500 criteria,
reports, sources and environments remain unchanged.

## Expected behavior and separate observations

In Transpose with Link off, `P=2^(Pitch/12)` sets desired harmonic spacing
`P*f0`; `F=2^(Formant/12)` sets desired absolute spectral-envelope displacement
`E(v/F)`. Pitch and Formant each use -12/-6/0/+6/+12 semitones, corresponding to
0.5 / 0.707106781 / 1 / 1.414213562 / 2. Pitch-only processing should move the
harmonic grid while approximately retaining the envelope in absolute Hz.
Formant-only processing should move the broad envelope while retaining the
harmonic spacing. Combined cases should show both changes without duration
scaling.

| Input f0, Hz | Pitch -12 | Pitch -6 | Pitch 0 | Pitch +6 | Pitch +12 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 125 | 62.5 | 88.388348 | 125 | 176.776695 | 250 |
| 250 | 125 | 176.776695 | 250 | 353.553391 | 500 |
| 500 | 250 | 353.553391 | 500 | 707.106781 | 1000 |

The existing public synthetic source defines
`E(v)=.03*exp(-v/9000)+exp(-.5*((v-800)/180)^2)+.7*exp(-.5*((v-1600)/240)^2)+.5*exp(-.5*((v-3200)/360)^2)`.
The Gaussian component centers are 800/1600/3200 Hz. Their nominal centers
become 400/800/1600 Hz at Formant -12 and 1600/3200/6400 Hz at +12, independently
of Pitch. The exact maxima of the composite E include the other components and
background; the nominal centers must not be treated as exact composite peaks.
An ideal expected curve should be generated from the declared E, with no
candidate-derived shape, level or frequency fitting.

The default C++ STFT path explicitly moves input bin `k` to `dest=P*k` and
multiplies its magnitude by `env(dest/F)/env(k)`. This expresses the intended
absolute envelope law above; its finite FFT, smoothing and correction clamp
are approximations. The F500 finalist C++ instead uses synthesis spacing P,
within-grain resampling F and a fixed source cursor. Its final output also
includes inherited input coloration/nonlinearity/startup, blending and fallback.
Counter success or a correct source expression does not substitute for the
contents of the final output signal.

## Independent envelope verification

Do not reuse the old75 envelope descriptor as the independent check. It first
selects a YIN F0 and projects only its harmonics, then estimates displacement
from adjacent harmonic dB differences. Selecting an octave changes the sampled
harmonic set and can omit odd harmonics. Large Pitch also sparsely samples a
narrow envelope peak. Neither a strong line nor the largest spectral line is a
formant-envelope measurement or an unambiguous fundamental estimate.

Use the retained full spectra and a separately declared fixed-frequency
band-energy view from shared DSP Lab `band_energy_db`. Preserve the raw
frequency-band edges, per-channel linear powers, complete STFT time frames and
analysis settings. The broad envelope view must not derive its frequency grid
from selected YIN, snap peaks to the desired shift, fit output gain, or equate
level changes with frequency movement. The 125 Hz/Pitch0/Formant -12/0/+12
curves are the first useful visual check. Pitch-only -12/0/+12 at Formant0
provides the complementary harmonic-spacing check.

Report broad peak locations and their frequency ratios separately from absolute
level/RMS, harmonic spacing, line amplitudes and off-grid energy. Use the known
analytic E and its ideal harmonic-sampled realizations to check descriptor
resolution before reading candidate results. A descriptor that cannot recover
the expected shift from its own ideal fixture is inconclusive for that row.
The source harmonic spacing after Pitch is an explicit resolution limit;
high-f0/high-Pitch rows can have too few lines across a formant to locate it.
Do not turn missing resolution, weak prominence or multiple plausible peaks
into an observed DSP failure or a pass.

Shared `harmonic_components`/`harmonic_levels` may additionally report amplitudes
on the declared expected grid, including odd lines that a doubled YIN estimate
would omit. Keep this explicitly labeled expected-grid evidence. It cannot
prove correct pitch by choosing that grid. Independently inspect the complete
spectrum/spacing and retain YIN alternatives, missing fundamentals, subharmonics
and nonharmonic energy. A physical-octave conclusion requires enough actual
odd/even-line and periodicity evidence; an estimator's selected octave is not
that conclusion.

If the existing three-peak fixture cannot resolve an envelope across the
required controls, a separately predeclared follow-up can use lower-f0 voiced
sources with one broad analytic resonance per fixture. This is preferable to
relaxing an old estimator after observing outputs. Any new generic envelope
measurement mechanism belongs in DSP Lab; VoxShift owns only the resonance
recipes, controls, frequency expectations and acceptance policy. No such extra
fixture or capture is authorized by this design note itself.

## Timing, level and artifact record

The reused75 source contract is finite stereo float32 `(204000,2)` at 48 kHz:
12,000 preroll frames, 144,000 source frames and 48,000 tail frames, total
4.25 seconds. All controls are explicit; fresh process/instance, program zero,
controls before mains-on and block128 follow the existing own-plugin adapter.
No normalization, output fitting or discarded warmup. Measure each processor's
reported latency and neutral impulse peak separately; do not assume the
installed binary has a finalist's delay. Equal buffer length establishes
duration preservation, not every internal source-clock property.

For each channel retain full and steady-region peak, RMS, DC, finite counts,
frame counts, startup/onset and tail peaks, short-time level minima/maxima,
largest sample steps and clipping/full-scale-over counts. Report their exact
definitions and windows. Distinguish floating-point full-scale overs from
proven hard clipping. Inspect silence/gaps, transient smearing/ringing, periodic
amplitude holes, additional tones/noise and channel asymmetry separately from
frequency/envelope behavior. Existing F500 Pitch-12/Formant+12 support gaps and
96k fallback remain known observations, not blanket evidence against the
installed released binary. No perceptual artifact threshold is inferred here.

## Exact processor identity and retained-audio availability

The installed macOS-arm64 VST2 is
`/Users/cnolet/Documents/MPC 3/VST2 Plugins/FreqHeads - VST - VoxShift/VST/macOS-arm64/VoxShift.vst/Contents/MacOS/voxshift`.
Its current SHA-256 is
`576b10d88e23bd293957e17f5d7e194fc1bc8bbd1c4b5a151ae8ef62d8bb4bcb`,
matching `evidence/desktop-install-0.2.0.json`. That record reports 25 audio
checks, but existing scalar `formant frequency` checks measure an unchanged
fundamental rather than an envelope displacement. It does not establish the
new two-control behavior claim.

A metadata-only search of the main checkout's measurement JSON, public evidence,
F500 comparator trees and retained old stereo/level trees found the installed
hash only in the install summary. No retained full75 raw-audio campaign tied to
this installed binary was established by this review. This is a scoped search,
not a claim that no recording exists anywhere. The proposed new installed75
campaign will supply direct evidence for this exact binary without loading a
reference plugin or opening the MPC application.

The distinct known-source original native binary is
`/private/tmp/voxshift-f300-comparators/original/project/build/native/voxshift.dylib`,
SHA-256 `6f2fd82a0a15a3bdd34b68a4a9c5a850d0ce01ed3b49c10b70883bf7483dc46b`.
Its build explicitly defines `VOXSHIFT_EXPERIMENTAL_FORMANT=0`. F500 retains
57 native `candidate.wav` outputs under
`/private/tmp/voxshift-f500-agent096-comparators/original`: 56 Pitch0/Formant
cases plus calibration. Old source-attested original stereo and level audio
also survives, including 100 level F32 outputs. These are useful original-path
evidence, but the binary hash differs from the installed artifact. Do not label
them installed-binary audio. Historical fixture-scoped byte agreement does not
make different executables the same installed binary.

The uninstalled T045/T040/T077 finalists retain 75 joint-control ordinary rows
and calibration each in `/private/tmp/voxshift-f500-final-functional-v2/ordinary75`,
plus separate sample-exact observational outputs. They can support new
behavior-only analysis of their retained public synthetic signals. They do not
establish behavior of the installed original. No private natural recordings or
Little AlterBoy audio are needed for this functional question.

## Requested scalar plot data

Provide anonymous own-plugin rows for installed original and each finalist with
processor/binary identity, input f0, Pitch/Formant, rate, region, frequency-band
edges, absolute per-channel powers/levels, expected harmonic positions and
analytic E(v/F) coordinates. First panels: f0=125/Pitch0/Formant -12/0/+12;
then f0=125/Formant0/Pitch -12/0/+12. Add finite/duration/latency/peak/RMS/DC and
artifact observations. Keep theoretical E's arbitrary units on a clearly
separate scale; do not fit or normalize actual outputs to make curves overlap.
Annotate sparse/ambiguous rows explicitly. A later `docs/SIGNAL_BEHAVIOR.md`
can state what the actual installed audio demonstrates once results exist.

## 2026-12-21 12:35 UTC: pure descriptor-calibration declaration

Before interpreting actual behavior, evaluate the unchanged frozen
`agent093/native75.py:shape_measure` on all 75 ideal grids: input f0
125/250/500 Hz × Pitch -12/-6/0/+6/+12 × Formant -12/-6/0/+6/+12. Let
`h=P*f0`, `v_k=k*h` for `k=1..floor(8000/h)`, and supply ideal line levels
`20*log10(0.1*E(v_k/F))`. The common linear scale 0.1 is fixed across every row;
it is not fitted to an output and is not the varying native input gain.
The descriptor itself retains its original 200..8000 Hz selection, -100 dBFS
floor, shift grid, loss and every confidence threshold. Report whether that
floor is active rather than assuming gain invariance through clamping.

Run only scalar functions in unchanged functional V3: no waveform synthesis,
plugin loading, hosting, capture or native-output measurement. Preserve all
input frequencies/raw ideal levels, complete descriptor results/loss curves,
known shifts/errors, confidence and gate results, and each failing confidence
component (harmonic count, shape RMS, near-optimal width). Count failure reasons
independently because they can overlap. Keep all 75 cases, including the 25
500 Hz rows that the old real-audio envelope gate did not test. Separately
summarize the old 50-row 125/250 Hz subset for comparison of measurement scope.

This is a measurement-resolution calibration, not a replacement measurement
of native audio. It cannot change an earlier failure, threshold or verdict.
Record source/runtime identities before and after, the fixed scaling policy
and the exact V3 interpreter. Write new public scalar evidence and a short
calibration note beside this design; preserve all earlier F500 reports.
