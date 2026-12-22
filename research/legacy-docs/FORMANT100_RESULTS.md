# Isolated-formant investigation: 100-agent round

This round evaluates 72 grain variants and eight wet-coloration variants against
Little AlterBoy through normal licensed audio I/O. It does not establish sonic
identity. The released DSP remains the default; the installed MPC plugin is
unchanged. Research binaries are native desktop experiments.

All recordings from the earlier investigation became development data. The
predeclared grid, full per-case scalar results, provenance, selection manifest
and independent audit are in `evidence/formant-100/`. Large audio, generated
binaries and the vendor plugin are local only. DSP Lab supplies hosting,
archive verification, metrics, scheduling, provenance and blind listening.
Plugin-specific models, controls and ranking remain in this repository.

## Selection

The development objective averages the signed changes in residual RMS dBFS and
spectral magnitude RMSE dB, with equal weight to natural voices and diagnostics.
Lower is better; this mixed dB objective is not a perceptual distance.
All 80 candidates have regressions on some cases.

| Frozen finalist | Selection reason | Development score |
| --- | --- | ---: |
| B088 | Lowest class-balanced mean | −5.271855 dB |
| B086 | Smallest worst individual metric regression | −4.793532 dB |
| B087 | Additional harmonic/phase finalist with improving vocal mean | −4.403833 dB |

B088's nonzero-formant mean change is −3.484305 dB. Its worst spectral regression
is +3.161874 dB. B086's worst spectral regression is +1.025308 dB and its worst
residual regression is +0.724483 dB. Improved neutral behavior must not obscure
shifted-formant failures. The third selection uses complex H1–H8 projections on
12 shifted-tone cases, with raw and one neutral-calibrated phase view; it is
still development evidence. Exact source/binary hashes and the freeze time are
in `finalists-frozen.json`, sealed before fresh validation.

## Functional findings and limits

Actual native tests cover ABI/state/presets, latency, routing, block consistency,
control transitions, rates, resource observations, levels, onset and silence.
At 48 kHz the B ABI reports 2,417 samples; neutral wet impulse peak is 2,419 and
dry delay is 2,417. The default reports 2,048. Other rates remain unqualified.
The current default binary reproduced prior default audio byte for byte for six
control configurations. Binaries are not hardware-qualified on MPC.

All tested finite-control audio outputs were finite. The inherited default and
research engines can produce nonfinite output for NaN Output/Drive/Mix controls;
strict invalid-control safety therefore does not pass. B084/B088 showed larger
delayed steps after Formant returned to zero. Small startup/silence residues,
nonlinear polarity asymmetry and level-dependent behavior are retained in the
reports. Shared stereo pitch tracking creates cross-channel influence in the
default as well. No routing-equivalence or automation-equivalence verdict follows.

Desktop adapter-inclusive timing increased relative to the original; it is not
an MPC CPU measurement. Float full-scale overs occurred in original and research
outputs and do not prove hard clipping. There is no universal perceptual pass
threshold in this study.

## Reproduce and extend

Install `requirements-dsp-lab.txt` into the interpreter running the study. See
[API documentation](FORMANT100_API.md) for explicit archive/input/source paths and
portable Track B generation. Historical archive audio is required to repeat the
development scores; it is deliberately not distributed in Git.

Use DSP Lab for every reusable infrastructure component. New model equations,
VoxShift control policy and comparison objectives belong here. Preserve failed
runs and raw metrics. Do not tune on this round's fresh validation inputs or
rewrite the frozen evidence. A later research round needs new reserved data and
new source/binary identities.

Audit coverage differs by exact binary; family evidence does not qualify an
untested finalist:

| Audit | Exact variants tested, in addition to original default |
| --- | --- |
| 089 ABI, state, presets, invalid-control checks | B082-v2, B084 |
| 091 stereo/routing | B082-v2, B084, B086 |
| 092 control transitions | B082-v2, B084, B086, B088 |
| 093 rate/block/resource | B082-v2, B084, B086, B088 |
| 094 level/onset/tail | B086, B088 |
| 097 harmonic development board | All 80 candidates |

B087 has less targeted functional coverage. No finalist passed every audit.
The fresh validation matrix is a reference-fidelity measurement, not a replacement
for these checks. Blind sessions compare full raw processors, including neutral
coloration, delay and startup cues. Four distinct vocal stems do not establish
four distinct singers.

## Fresh validation and listening handoff

One new licensed reference/baseline campaign captured six reserved inputs at seven
formants, plus neutral calibration. The three frozen binaries then rendered 42
cases each against that archive, without tuning or selection changes. Four inputs
are dry vocal stems and two are seeded synthetic diagnostics; singer diversity
is unverified. The classes receive equal total weight, then equal probe/formant
weight inside each class. Historical split names are overridden explicitly.

| Frozen finalist | All-formant fixed score change | Nonzero-formant fixed score change |
| --- | ---: | ---: |
| B088 | −6.145825 dB | −4.264957 dB |
| B086 | −5.443227 dB | −3.445260 dB |
| B087 | −5.648240 dB | −4.172408 dB |

These are candidate-minus-original changes in the declared mixed dB objective,
not percentages or perceptual equivalence. Every finalist retains individual
regressions. Worst SNR changes are −0.631994/−0.767298/−0.636973 dB respectively;
worst spectral changes are +0.863125/+0.935789/+0.853341 dB. Full raw/fixed rows,
class means and nonzero results are in `fresh-validation.json`. Each B calibration
has offset zero relative to the reference peak; original offset is −371 frames.
A launch timeout occurred before any candidate render; that partial attempt was
preserved. No successfully rendered validation case was repeated.

Three local blind ABX sessions each contain 32 trials over the same eight
preselected natural-vocal cases (four stems, Formant −6/+6). All copied stimulus
hashes and counterbalancing were verified. Private answer keys remain outside
the public session directories. No listener completed trials in this study, so
there is no listening verdict or powered equivalence result. Raw delay, neutral
coloration and startup cues remain part of this full-processor discrimination.
Promotion remains a separate decision requiring appropriate functional, listening
and hardware evidence; the working plugin remains unchanged.
