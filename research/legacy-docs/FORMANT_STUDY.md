# Isolated formant study

`comparison/formant_study.py` owns VoxShift's formant experiment policy. Capture,
ABI transport, finite waveform comparisons, hashing and reports use the existing
VoxShift adapters and DSP Lab. It does not install or change the MPC plugin.

All cases explicitly hold Pitch=0 semitones, Drive=0, Mix=100%, Link=off,
Mode=Transpose, Output=0 dB and Bypass=off. The only varied control is Formant.
The standard grid is −12, −6, −3, 0, +3, +6 and +12 semitones. Additional selected
values (for example −9, −1.5, +1.5 and +9) test interpolation.

```sh
python comparison/formant_study.py --output measurements/formant-baseline \
  --input /absolute/path/vocal-0.wav --input /absolute/path/vocal-1.wav \
  --split all --plan
python comparison/formant_study.py --output measurements/formant-baseline \
  --input /absolute/path/vocal-0.wav --input /absolute/path/vocal-1.wav --split all
python comparison/formant_study.py --output measurements/formant-candidate \
  --input /absolute/path/vocal-0.wav --input /absolute/path/vocal-1.wav --split all \
  --reuse-reference measurements/formant-baseline --candidate /absolute/path/voxshift.dylib
```

Use the interpreter containing the pinned `requirements-dsp-lab.txt` and licensed
reference-host dependencies. The reference defaults to the installed LittleAlterBoy
VST3. `--reference`, `--candidate`, `--rate`, `--block`, `--probes` and `--formants`
make target and experiment choices explicit. `--plan` creates no output directory
and loads no plugins. Each real run requires a new directory. WAVs and proprietary
binaries remain local; commit scalar summaries and provenance only.

Development probes are the historical frozen tone/burst, synthetic vowel glide,
and first user input. Held-out probes are frozen independent stereo and the second
user input. `--input` order determines that assignment. A single run can acquire
both splits; fitting code must select only `split=development`. An explicit
`--probes` selection overrides selection but preserves membership labels. Keep
held-out results separate when deciding whether an improvement generalizes.

Both processors receive identical finite stereo float32 samples, 250 ms preroll
and one-second tails. Fresh-process reference capture uses the existing adapter's
readback checks and uncompensated timing. One neutral impulse calibration selects
a single fixed candidate offset for every case. Reports retain both raw and
fixed-delay comparisons. No per-case alignment, gain fitting, polarity fitting,
normalization, tail trimming or startup exclusion is applied. `index.html` provides
raw A/B listening. This is a measurement baseline, not a sonic-identity verdict.

Reference reuse supports both this runner and archived `comparison/run.py` results.
It regenerates the exact probe WAV, then checks its hash, the reference output hash,
all reference-bundle file hashes, settings/final readback, rate/block, reset policy,
normalization and compensation policy. The archived reference is copied with its
original manifest; new source/binary identities and the old summary hash are recorded
separately. A missing or ambiguous archived setting fails rather than capturing a
substitute. Existing archives remain untouched. Calibration is rendered again for
the new candidate against the archived neutral reference; it is never fitted per
case. Source revisions may differ intentionally between reference acquisition and
candidate evaluation, and both are retained.

Include separate level, phase, harmonic and neutral-relative diagnostics when
interpreting the formant response. LittleAlterBoy's neutral wet path already differs
from VoxShift, so an envelope-only change cannot establish absolute identity. Retain
absolute comparisons when exploring neutral-relative changes. A claim of improvement
requires declared metric gains without hidden held-out regressions; sonic identity
also needs independent, appropriately designed listening-equivalence evidence.

## Current outcome and isolation

Twenty agents completed the initial investigation. **Neither candidate is
sonically identical to LittleAlterBoy.** The working MPC installation is unchanged.
The source defaults to the released envelope path; research algorithms are opt-in
native builds, and the build wrapper refuses to package an experimental model.

```sh
python BUILD_VOXSHIFT.py --native --formant-model minimum-phase
python BUILD_VOXSHIFT.py --native --formant-model psola
python BUILD_VOXSHIFT.py --native                 # return to the released path
```

The compile definitions are `VOXSHIFT_EXPERIMENTAL_FORMANT=1` and `=2` respectively.
Keep each binary before the next build and record its actual definition with
`formant_study.py --candidate-define VOXSHIFT_EXPERIMENTAL_FORMANT=2`.
`--candidate-source` records external candidate source hashes separately from
the harness checkout. These declarations are provenance, not automatic proof
that an arbitrary binary was built from the named source.

The minimum-phase model derives a complex envelope correction by causal cepstral
liftering; it adds two FFTs per channel/frame. The PSOLA model repeats windowed,
resampled waveform grains at estimated pitch epochs, with per-channel tracking,
fixed history/mark storage, square-root overlap-density compensation, voiced
crossfades and a latency-constrained fallback to the existing STFT. It activates
only for zero Pitch, Transpose and Link off. Drive, Mix and Output remain later
stages; their fixed settings isolate measurements rather than act as artificial
runtime gates. A stale-history guard reseeds overwritten pitch marks after long
unvoiced gaps. Low-frequency/high-rate cases can use the STFT fallback. CPU and
interaction behavior of these research algorithms is not hardware-qualified.

For the integrated PSOLA candidate, 42 full-duration pairs cover six inputs at
seven formant settings. On the twelve nonzero cases reserved for validation,
mean fixed-delay SNR improves about 2.29 dB and nine improve, but the worst SNR
regresses about 0.78 dB and one spectral error regresses 0.82 dB. Absolute errors
remain substantial. Minimum phase also improves selected cases but regresses
others. The repeated reference output is byte-identical in the tested cases;
these residuals exceed that measured repeat discrepancy.

The second vocal was reserved from candidate fitting, but its historical
baseline was inspected during diagnosis. Call this a **reserved validation
split**, not never-seen statistical evidence. A final equivalence claim needs
fresh material, a predeclared listening procedure and adequate power. No human
listening verdict has been recorded.

The [research evidence](../../evidence/formant-research) preserves scalar metrics,
frozen source/build identities, rejected-variant results, rate/block repeats and
source snapshots. Historical reports keep their original dependency and source
identities. Local audio and vendor binaries are not checked in.

## Binary evidence and next model questions

Read-only ordinary bundle metadata identifies LittleAlterBoy 5.5.4.18982,
with x86_64 and arm64 slices. Public exports are wrapper factories rather than
named DSP routines. Plaintext field labels group into `GrainShift`,
`GrainShiftVoice`, and `PitchDetect`, with fractional periods, confidence,
epoch/window/FIR tables, motif tables, grain delay and formant-ratio/slew state.
These are directional evidence for pitch-conditioned grains, not recovered
source code or proof of a particular formula. No code protection was bypassed
and no protected implementation was extracted.

Normal licensed audio probes supply the stronger tests. Formant +3 introduces
about −10 dBc second harmonic on a pure sine even with Drive=0, nearly invariant
across a 24 dB input-level span. A real-valued envelope warp cannot reproduce it.
At extreme formant settings, the reference can suppress the original sine or
emphasize its octave; those behaviors must be compared with the reference,
not rejected solely because a simplistic fundamental-preservation rule fails.

A further eighteen-case study uses 100/250/500 Hz sines, initial phases 0/π2,
and Formant −3/0/+3. At 250 Hz/+3, the reference's harmonic-relative phase changes
with input start phase and remains stable within each steady recording. The
peak-locked candidate lacks this behavior. This motivates an independently
clocked/frequency-integrated epoch experiment and independently declared grain
support/taper tests. These remain hypotheses, not vendor implementation claims.

## Blind listening preparation

The VoxShift adapter selects verified isolated cases; DSP Lab owns randomization,
unchanged opaque WAV copies, counterbalancing, playback and a separate private key.

```sh
python comparison/formant_listening.py measurements/FROZEN-RUN \
  --split heldout --seed 20261220 --trials-per-pair 4 \
  --output measurements/blind-001 \
  --answer-key measurements/private/blind-001-key.json
```

Keep the key/seed/source recordings with an independent facilitator. Export
responses before closing the page. These raw full-capture trials include latency,
neutral coloration and startup; they test processor discrimination and do not
isolate the perceptual contribution of the incremental formant transformation.
Four trials per pair provide functional counterbalancing, not a powered study.
A failed discrimination test alone does not prove identity.

## Agent work

Agents ran in batches under the available concurrency limit, with prototype
source ownership isolated from the working plugin.

| Agent | Focus | Result |
| --- | --- | --- |
| 01 | Engine audit | Envelope/phase, floors, boundary and tracker limitations |
| 02 | Archived baseline | Measured harmonic/phase/level gap |
| 03 | Experiment design | Frozen controls, split and interpretation policy |
| 04 | Phase/model evidence | Nonlinear/time-varying behavior; exposed DSP-label groups |
| 05 | Isolated campaign | Actual capture and verified-reference rerender adapter |
| 06 | Harmonic stability | Stable harmonics; rejected static polynomial explanation |
| 07 | Grain design/probes | PSOLA equations, latency limits, period/start-phase study |
| 08 | Envelope candidates | Two compiled smoothers failed to generalize |
| 09 | Complex-envelope candidate | Minimum-phase prototype and phase-strength tests |
| 10 | Initial PSOLA | Harmonics appeared; normalization/phase defects remained |
| 11 | Shared archive APIs | Typed policy/byte validation moved into DSP Lab |
| 12 | Compatibility | 63 actual comparisons across controls/rates |
| 13 | Stereo/extremes | 156 safety cases and fallback/discontinuity diagnosis |
| 14 | Reference level scaling | Nine fresh captures distinguish waveform behavior |
| 15 | Grain refinement | Three overlap variants; fractional/window/clock follow-ups |
| 16 | Phase range | Three controlled alternatives failed broad promotion gate |
| 17 | Shared listening | Counterbalanced ABX engine and thin VoxShift adapter |
| 18 | Reserved validation | Frozen candidates; neither meets identity/promotion claim |
| 19 | Repeat/rates | Twelve fresh pairs; repeat/block outputs identical |
| 20 | Independent review | Hold recommendation; provenance/onset/listening caveats |

## Follow-up from the binary labels and phase probe

The frequency-driven epoch prototype reproduces the newly observed phase
phenomenon better: at 250 Hz/+3, reference H2 relative phase changes −1.366 rad
between the two onset/carrier-phase conditions, the peak-locked prototype changes
approximately zero, and the free clock changes −1.526 rad. This is evidence for
testing persistent onset-seeded clock state. Changing carrier phase without
shifting the onset gate does **not** prove a time-varying vendor implementation.

Three further frozen development variants test fractional epochs/cubic reads,
wider squared-Hann grains and a frequency-driven epoch clock. Across the same
28 development cases, their mean SNR changes versus released VoxShift are
+2.484/+3.084/+2.109 dB, with mean spectral errors changing
−1.053/−0.605/−0.982 dB. All have regressions. The wider window wins the declared
combined development objective, while free clock better explains the phase
probe. None is selected on the reserved vocal or promoted to the default path.
Sources, all-case metrics and hashes are archived in the evidence directory.

Reproduce the eighteen-case normal-I/O profile with:

```sh
python comparison/formant_period_phase.py \
  --candidate .sdk-tools/formant-models/psola.dylib \
  --candidate-define VOXSHIFT_EXPERIMENTAL_FORMANT=2 \
  --candidate-source plugins/VoxShift/src/VoiceEngine.h \
  --output measurements/period-phase-001
```

Use `.so` on Linux. Add `--plan` to inspect the fixed profile without captures.
The complex harmonic projection lives in DSP Lab, with absolute recording-time
phase and a rectangular window; all 36 recorded reference/candidate projections
were reproduced exactly by the published shared API. Capture data and source
identities remain attached to their original runs.

When changing full commit pins without changing a package's development version,
pip can retain the older installed implementation. After installing dependencies,
force the selected package revision if necessary and check its actual identity:

```sh
python -m pip install --force-reinstall --no-deps -r requirements-dsp-lab.txt
python -c 'from dsp_lab.provenance import toolchain; print(toolchain())'
```

The research environment was verified at the published full commit; the main
workspace's environment and the working MPC installation were not upgraded.

## Follow-up 100-agent round

The subsequent fixed 72-grain/eight-wet-model investigation is documented in
[FORMANT100_RESULTS.md](FORMANT100_RESULTS.md), with portable commands and APIs in
[FORMANT100_API.md](FORMANT100_API.md). Its prior recordings are all development
data, including the historical heldout cases described above. The released
algorithm remains the default and the MPC installation is unchanged.

The next fixed phase/support/gain investigation is covered in
[FORMANT200_RESULTS.md](FORMANT200_RESULTS.md) and
[FORMANT200_API.md](FORMANT200_API.md). All F100 audio became development data;
new reserved inputs and exact model/validation-code hashes distinguish F200.

The [third 100-agent round](FORMANT300_RESULTS.md) tests fractional clocks and
fixed sample advances, with [API and attestation docs](FORMANT300_API.md).
Neither fresh finalist qualifies. The [public-source and binary-clue record](LITTLE_ALTERBOY_REFERENCES.md)
distinguishes documented lineage from unproved implementation hypotheses.

The [fourth 100-agent round](FORMANT400_RESULTS.md) measures retained phase
history and tests 106 new tracker/clock/activation configurations. It retains
all earlier material as development data and seals three exact finalists before
new reserved capture. See the [development API](FORMANT400_API.md) and
[fresh-capture contract](FORMANT400_CAPTURE_API.md) for reproducible controls,
source/runtime attestation and unchanged qualification criteria.

The [fifth round](FORMANT500_RESULTS.md) implements separate native TD-PSOLA
analysis/synthesis clocks and source-time progression across 80 fixed
configurations. No fresh finalist qualifies, and strict native failures and
missing raw-retention limits remain visible. The [functional/build companion](FORMANT500_FUNCTIONAL_API.md)
documents the final adapters and exact unpublished local YIN runtime without
changing the earlier frozen APIs or production plugin.
