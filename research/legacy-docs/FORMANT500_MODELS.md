# F500 native TD-PSOLA models

The new experimental Transpose/Link-off voiced path uses independent Pitch and
Formant controls. Pitch sets synthesis-grain spacing; Formant sets resampling
inside a source-period grain. A fixed source cursor advances one sample per
output sample, preserving duration. Production DSP and historical studies are
unchanged.

`P=2^(Pitch/12)` and `F=2^(Formant/12)`. Thus Formant -12, 0 and +12 mean 0.5x,
1x and 2x; intermediate -6/+6 mean approximately 0.7071x/1.4142x. The source-period
snapshot remains independent of Pitch. Quantize, Robot and Link-on retain the
previous STFT path. Unvoiced/acquisition fallback and the inherited zero-extension
blend remain explicit research limitations.

The approved [declaration](../../evidence/formant-500/agent002-proposal.md) records
all equations, observer confidence, phase history, seed/reset policy, causal
bounds and 80 exact configurations. It was hashed before generation. The two
waveform observers are fractional maximum intervals and full-rate local
autocorrelation. Both correct relative phase velocity while retaining phase
history. Separate analysis/synthesis rings store source epochs and synthesis
centers; each synthesis grain copies its source anchor, source period and Pitch
density factor. Constant Pitch zero uses a shared analysis/synthesis crossing
event, preserving the coupled phase geometry.

For source cursor `t=n-2048`, synthesis center `s`, selected source epoch `a` and
source period `Ta`, the local law is:

```text
q = a + F*(t-s) + (F-1)*Ta + 8.75*min(1,abs(smoothed Formant))
w = 1-abs(F*(t-s)/Ta), if abs(F*(t-s)/Ta)<1
y = sqrt(F)*sum(w*x(q)/Pitch_ratio_at_grain_creation)
```

The source epoch is the latest causal persistent analysis epoch within `sr/65`
of `s`. It is never independently snapped to a later waveform maximum. With
Pitch zero from reset, `a=s` exactly. The source bound includes this epoch offset;
the original exact causal/stale cubic guard remains unchanged. The 1024 synthesis
and 512 analysis capacities cover the stated conservative bounds down to the
SDK's 8 kHz minimum. Fidelity development remains 48 kHz. When `F>2P`, short
grain support can create holes; this is a declared artifact to measure.

Generate projects into a new directory using the pinned DSP Lab environment:

```sh
python comparison/formant500_models.py --output /absolute/new/f500-models
```

This writes T005–T084 plus separate source-exact, noneligible S003/B088 controls.
It does not build, render, install or access reserved data. Every project contains
its exact declaration, source hashes, approved-declaration hash and generator
hash in `model-provenance.json`. Existing output directories are rejected.

The model loader returns `(module, manifest, candidate)`:

```python
module, manifest, candidate = formant500_models.load_candidate(
    manifest_path, "T005")
identity = module.validate_project(candidate, manifest)
```

`validate_project` checks the exact approved declaration, parent, generator,
complete ordered grid, source transformation, plugin manifest and project
provenance. The returned identity is JSON-compatible. The common F500 adapter
owns SDK building, 210-case development execution, scoring and audio retention;
this model module contains no parallel hosting or metric framework.

The first native audio preflight passed 82 SDK builds, 400 basic cases and 144
two-control matrix cases. All 240 neutral/dry/bypass comparisons preserve S003
bytes. The maximum measured matrix pitch error was 0.000293 cent, and all 288
predeclared formant-envelope peak checks passed their one-harmonic-spacing plus
5% bound. See [retained scalar evidence](../../evidence/formant-500/agent002-native-audio-preflight.json).
These are own-input functional checks; they do not establish reference fidelity,
perceptual equivalence, unsupported modes, invalid-control safety or hardware
qualification. Agent085's separate compiled audit passes 110 checks covering
actual Formant ratios/source-read slopes, Pitch-only operation, shared zero-Pitch
events and phase/ring behavior at 8/48/192 kHz. The final development freeze and
source-exact control comparison remain root/adapter responsibilities.
