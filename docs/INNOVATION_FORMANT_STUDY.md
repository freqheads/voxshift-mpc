# Innovation-formant U1/U2 component study

The single declared U2 candidate **fails adaptive unvoiced formant quality**.
It passes the compiled component's functional and signal-safety cohort. U1's
original failure remains unchanged, with exact output hashes and all original
spectral/terminal-state metrics reproduced by the maintained probe. Neither
candidate is qualified for promotion or integration.

This study compiles the actual `InnovationFormantPolicy.h`, using immutable
DSP Lab `e6f2cd33f65ef3605825783325dd7b4bb6aed670`. The component header and
`LowLatencyVoiceEngine.h` were not edited by this study. This is a standalone
sample adapter, not an actual native/VST3/device host or whole-engine test.

## Declared comparison

The [U2 policy](../tests/fixtures/innovation-u2-policy.json) declares one new
candidate, before its builds or renders. No second candidate was attempted.
The original [U1 policy](../tests/fixtures/innovation-u1-policy.json) and
[U1 raw report](../evidence/rolling100/innovation-u1-reference.json) are retained
unchanged. Source hashes, fixture qualification, compiler arguments, binary
hashes, raw peaks, all failures and scalar observations are in the
[U2 raw report](../evidence/rolling100/innovation-u2.json) and its
[prospective freeze](../evidence/rolling100/innovation-u2-freeze.json).

| Profile | Past fitting window | LPC order | Hop | Replay | Output fade |
|---|---:|---:|---:|---:|---:|
| U1 preservation control | 128 | 16 | 32 | 512 | 32 |
| U2, only candidate | 512 | 24 | 64 | 1024 | 64 |

All counts are samples. Both profiles use the existing symmetric Hann window,
0.001 diagonal load, 0.98 reflection limit, 1e-12 minimum windowed energy,
analysis-only 80 Hz/10 kHz rolloffs and magnitude-64 filter rejection policy.
The audible input remains full-band innovation. There is no output
normalization, gain/alignment fit, limiter or audio output bandpass.

The unchanged 48 kHz synthetic fixture has 96,000 source frames and 48,000
zero-tail frames. Its fixed gain is 0.00002. The left channel uses seed-15015
white noise and the right uses the original 110 Hz harmonic excitation. Both
feed the same six-pole source with 800/1600/3200 Hz pole centers and
180/220/320 Hz bandwidths. Input Float SHA256 is
`1b8969e5292d418afe9e81fddd2d5080f1633365f22d5387d0acad529399b3ab`;
raw channel peaks are 0.1761942357 and 0.0268886592.

The original Welch-16384, 50 Hz Gaussian smoothing in dB, prominence-at-least-1
dB, within-5-semitone peak selector and 1-semitone literal gate are unchanged.
Source-only analytic smoothed maxima are 805.2063/1569.6716/3141.8152 Hz.
The measured noise source qualifies; the voiced source fails its first center
and remains inconclusive for transformation quality. No voiced row is removed.

## Adaptive output findings

Both arithmetic builds produce the following peak locations and quality
failures. Their nonneutral sample hashes are retained separately; equality
between contraction modes is not claimed. The literal target is the original
analytic source maximum multiplied by the formant ratio.

| Profile | Ratio | Noise peaks, Hz | Literal error, semitones | Raw noise peak |
|---|---:|---|---|---:|
| U1 | 0.5 | missing / 758.8 / missing | missing / -0.584 / missing | 0.1560082 |
| U1 | 1 | 805.7 / 1567.4 / 3102.5 | +0.010 / -0.025 / -0.218 | 0.1761942 |
| U1 | 2 | 1640.6 / 3181.6 / 8384.8 | +0.322 / +0.232 / +4.994 | 0.4126036 |
| U2 | 0.5 | 442.4 / 767.6 / missing | +1.631 / -0.385 / missing | 0.1364812 |
| U2 | 1 | 805.7 / 1567.4 / 3102.5 | +0.010 / -0.025 / -0.218 | 0.1761942 |
| U2 | 2 | 1608.4 / 3164.1 / 8162.1 | -0.022 / +0.136 / +4.528 | 0.4311502 |

The declared all-pass map is
`target = rate/pi * atan(F * tan(pi*source/rate))`, with
`lambda = (1-F)/(1+F)`. It is not uniform frequency multiplication. The report
retains U1's original literal-selected peaks and their original warp errors,
and adds a separately selected peak search around the declared warped targets.
That independent warped-target gate also fails: U2 ratio 0.5 has errors
+1.619/-0.431/missing semitones; ratio 2 has errors +0.026/+0.316/+3.528.
The warped-target third peak for ratio 2 is 7403.3 Hz, distinct from the
literal-target selector's 8162.1 Hz. This is a frozen additional diagnostic,
not a replacement for the literal acceptance gate.

U2 raw voiced peaks for ratios 0.5/1/2 are
0.02685598/0.02688866/0.04759888. All voiced peak selections, errors and missing
peaks remain in the report despite the source-qualification failure.

Each U2 channel/ratio accepts 1513 models and rejects 730 quiet fits, with
zero replay/audio failures. Nonneutral startup returns 511 raw fallback
samples. Raw fallback is counted as unsuccessful transformation, never as
successful zero-delay formant output. The last model age is 46,720 samples;
this is time since the last accepted late-tail model publication, not evidence
of fresh source material. The final 2048 output samples are zero. Prediction
error and residual MSE are terminal model snapshots, not aggregate source MSE.

## Functional evidence and timing limits

Both production-default contraction and `-ffp-contract=off` pass compiled
lifecycle checks: exact neutral Float samples, antisymmetry, opposite-channel
zero, reset, caller partition equivalence, detached snapshots, quiet whole-model
hold, invalid setup preservation, invalid ratio fallback, injected synthesis
failure after inverse success, coordinated nonfinite reset and C++ processing
allocation/deallocation hooks with a positive control. C allocator and library
internals are not intercepted.

The actual sample adapter also passes finite automation/tails, exact neutral
automation, reset and opposite-channel silence at 8/44.1/48/96/192 kHz with
1/37/128/511-sample caller scheduling. This tests component behavior under
caller scheduling, not a plugin wrapper's processBlock implementation.
`dsp_lab.hosts.render_float32` validates returned sample length and finiteness.

The independent 50-digit rational-transfer oracle checks a held six-pole
source model against actual compiled startup/full-band noise/impulse and
2048-sample tails. The largest absolute sample error is 1.6436e-9, below the
unchanged 1e-6 gate. Exact ratio-1 output equals input Float bytes for the full
source and tail. Held-model correctness does not establish adaptive envelope
identification quality.

Both settings have zero explicit output queue. A 512-sample past analysis
window spans 10.667 ms at 48 kHz; it is **not audio queue latency**. Relative
to U1 it uses older source evidence and starts model acquisition later. Its
symmetric Hann weighting is centered 255.5 samples (5.323 ms) behind the newest
analysis sample, before accounting for analysis-filter state or subsequent
model hold. The 64-sample hop/fade and 1024-sample replay remain separate policy
counts. First model publication requires 512 input samples and blends over 64
samples; these facts do not measure the arrival or settling of a correct new
transformed feature. No universal sub-5 ms transformed-response claim follows.

There were no CPU timings, private/natural vocal inputs, listening trials,
hardware/ARM/device work, network/install actions or production default changes.
No natural vocal, changing-envelope identification, actual host callback,
transformed-feature onset/settling or deadline acceptance is claimed.

## Reproduce

Use the interpreter with the immutable installed pin from `requirements-dsp-lab.txt`.
No historical environment upgrade is necessary. Run from the repository root,
using fresh output directories:

```sh
python comparison/innovation_formant_study.py prepare --output /absolute/new/declaration
python comparison/innovation_formant_study.py run \
  --freeze /absolute/new/declaration/freeze.json --output /absolute/new/qualification
python tests/test_innovation_formant_policy.py \
  --report /absolute/new/qualification/summary.json -v
```

The maintained [C++ probe](../tests/innovation_formant_policy_probe.cpp) and
[thin study adapter](../comparison/innovation_formant_study.py) replace dependence
on scratch-only source files. Shared `analyzeLpc`, `LpcInverse`, `WarpedAllPole`,
delay/filter kernels, signal generation, render transport and provenance stay
in DSP Lab. VoxShift owns the fixture, profile settings, target transfer,
peak-selection policy and gates; SciPy provides numerical primitives. Audio is
not retained. Five opt-in evidence tests pass on the completed actual study.

An initial migrated-probe build failed from a local variable name collision,
before any component render. Its complete
[failure report](../evidence/rolling100/innovation-u2-preflight-build-failure.json)
and [initial freeze](../evidence/rolling100/innovation-u2-preflight-freeze.json)
are retained. Renaming the copied test-settings variable and adding explicit
compiled-settings readback corrected the harness. The same single U2 settings,
source bytes, levels and gates were then declared in a new freeze and run once
successfully. No candidate was retuned after a quality result.
