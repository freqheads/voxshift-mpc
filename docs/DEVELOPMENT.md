# Developing VoxShift

Use the [build guide](BUILD.md) to set up compilers and produce a plugin. The
[API guide](API.md) documents the engine and adapter contracts. For a first
contribution, start with [CONTRIBUTING.md](../CONTRIBUTING.md).

## Source layout

| Path | Responsibility |
| --- | --- |
| `plugins/VoxShift/src/VoiceEngine.h` | Shared vocal DSP, controls and tracking |
| `plugins/VoxShift/src/VoxShift.cpp` | MPC adapter, parameters, presets, state and meter publication |
| `desktop/` | JUCE VST3 adapter, editor and desktop build |
| `framework/`, `scripts/` | Bundled MPC SDK snapshot and documented local extensions |
| `mpc-skin/` | Editable MPC artwork, skin generators, previews and UI checks |
| `tests/`, `comparison/` | VoxShift-specific fixtures, actual-plugin adapters and acceptance |
| `research/`, `evidence/` | Historical studies and retained scalar records |

The VST3 adapter wraps the canonical MPC processor, reusing its engine, control
conversion, programs and meter publication. Keep format handling,
parameter delivery, editor interaction and host state inside their adapters.
Do not fork a second copy of the audio algorithm for VST3.

## Use DSP Lab for reusable components

Use the pinned [FreqHeads DSP Lab](https://github.com/freqheads/dsp-lab) for
**all custom reusable infrastructure**: signal generation, hosting support,
audio/file I/O, process transport, metrics, provenance, temporary storage,
case scheduling, browser checks and reusable build/test/report support.
Parameterized common DSP kernels belong there too.

The MPC SDK, JUCE, CMake and standard plotting tools remain established external
dependencies. VoxShift owns its sound design and topology, controls, parameter
mapping, source artwork, named fixture recipes, hardware-specific policy and
acceptance criteria. Thin adapters can compose shared mechanisms; they should
not duplicate a generic framework locally.

If a reusable capability is missing, implement and test it in DSP Lab first,
then integrate its published full commit. Keep both requirements files aligned,
verify a clean installation and rerun affected consumer checks. Historical
experiments keep their original pins and semantics. See [DSP Lab setup](DSP_LAB.md).

## Preserve audio behavior

Keep the engine's sample precision, arithmetic grouping, contraction policy,
nonfinite/denormal behavior, FFT size/hop, control smoothing cadence and reported
2,048-sample latency. Preserve stereo history and the mono-sum tracker input.
Prepare/reset and ordinary control automation have different semantics.

Do not introduce fast-math, a smaller window/hop, reduced quality, different
Drive transfer or extra buffering as an unmeasured optimization. For a
behavior-preserving change, require exact unfitted output in the declared
same-platform/compiler cohort and test the complete adapter as well as isolated
kernels. Include parameter transitions, reset, silence/tails, stereo and rate/
block extremes. Keep failures and original metrics; do not fit away gain,
delay or polarity to turn a failure into a pass.

The shared FFT uses the qualified Clang indexing path while retaining its
original loop for other compilers. The experimental minimum-phase profile also
retains its complete original frame method on non-Clang compilers. Those
compiler boundaries preserve numerical context; changing only integer loop
structure can still affect floating-point optimization. See
[runtime integration](RUNTIME_DSP.md).

## Keep hosts and state compatible

Preserve the native `FzhR` identity, all 13 MPC parameter IDs/order, seven factory
programs and accepted state envelopes. Indices 0–10 retain their released IDs;
`clip_left` and `clip_right` are appended telemetry at 11/12. Adding those fields
does not change the SDK envelope or extra-state versions. VST3 has its own format identity and
state container, with the same eight sonic control IDs and host programs.
Do not repurpose an existing ID to mean a different control. Link snaps Formant
to Pitch on enable and mirrors either changed gesture into the exact same
normalized value on both controls, including both range endpoints. The canonical
adapter preserves legacy static-state sound separately until a changed linked
gesture or actual Link-off transition. Keep program/state bulk restore separate from interactive setters. See
[parameters and state](api/parameters.md).

State recall restores controls and initializes DSP history; it does not resume
private phase/delay history. Test edited-program save/restore as well as stock
presets. Exercise automation and state through the actual format adapter:
a direct `Engine` render cannot validate host parameter delivery or notifications.

## Respect real-time boundaries

Each engine is owned by one processing caller. Current DSP runs on the host's
audio callback thread; neither VoxShift nor the shared kernels automatically
start multicore audio workers. UI/parameter synchronization is a separate
concern from parallel processing.

Do not allocate, lock, wait, log or perform file I/O in audio processing. Prepare
buffers and immutable resources before the callback. Serialize lifecycle/state
changes as required by the adapter, and use explicit safe handoff for editor
telemetry. A worker optimization must earn its place through callback-deadline,
total-CPU and multi-instance measurements, while preserving audio and latency.

## Work on the MPC skin

Source assets and generators live in [mpc-skin/](../mpc-skin/README.md). Generate
from source rather than editing cached output in `plugins/VoxShift/skins/`:

```sh
python mpc-skin/scripts/generate_skin.py
python -m unittest discover -s mpc-skin/tests -v
```

Preserve control IDs, touch targets, Q-Link direction, selected-mode feedback,
knob ticks and meter zero/clip geometry. UI previews are useful checks; actual
MPC touch/display behavior still requires device verification. The VST3 editor
has its own host presentation and does not change the MPC artwork contract.

The MPC meters use native image-reveal Sliders for normal levels 8/9 and
independent boolean clip outputs 11/12. Each clip flag reveals the existing
normal material over the native peak cap, then the red clip material ending at
the measured 0 dBFS boundary. A final transparent, actionless component consumes
meter touches. Preserve this order and the separate channel bindings; focus
settings alone do not prevent Slider editing.

Normal fill and peak position are continuous firmware transforms, while the
25 whole-cell raster states remain reference functions for material checks.
Do not report their exact reference pixels as proof of production animation or
touch handling. The cache contains 527 PNGs, 1,653,150 encoded bytes and
5,178,472 unique decoded RGBA bytes, with unchanged encoding policy. See the
[skin guide](../mpc-skin/README.md) for generation and artwork APIs, and
[platform status](VALIDATION.md) for current hardware acceptance.

## Validate the changed layer

```sh
python -m unittest discover -s tests -v
python -m unittest discover -s mpc-skin/tests -v
python tests/runtime_reuse.py --component fft --output build/runtime-fft.json
python tests/runtime_reuse.py --output build/runtime-audio.json
python tests/runtime_reuse.py --fp-contract off --output build/runtime-audio-off.json
python -m dsp_lab check-no-audio --repo .
```

The frozen source commit must be available locally; fetch it when using a
shallow clone. [Validation APIs](api/validation.md) describe host checks,
rendering, exact-output objectives, browser checks and CPU measurement.
Use the [desktop guide](../desktop/README.md) for VST3-specific build/tests.
After building both formats, `python -m unittest discover -s tests -p test_vst3_host.py -v`
checks the exported bundle through the real shared host; this is separate from
the C++ adapter test.
MPC package validation, a Mac host render, on-device timing and listening are
separate evidence; report which you actually performed.

## Optional research profiles

The default `original` model is the production path. Optional profiles are
native-only development builds, not packaged MPC variants:

```sh
python BUILD_VOXSHIFT.py --native --formant-model minimum-phase
python BUILD_VOXSHIFT.py --native --formant-model psola
```

These commands replace the native test library. Restore a production native
build before packaging or using it as a baseline:

```sh
python BUILD_VOXSHIFT.py --native --formant-model original
```

Retain separately named libraries if a test needs several models at once. Keep
research history in the [archive](../research/README.md), with its original
source and metric identities. Current user guides describe the production
plugin rather than development campaign milestones.
