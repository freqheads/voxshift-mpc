# Developing VoxShift

Use the [build guide](BUILD.md) to set up compilers and produce a plugin. The
[API guide](API.md) documents the engine and adapter contracts. For a first
contribution, start with [CONTRIBUTING.md](../CONTRIBUTING.md).

The maintained [VoxShift skill](../SKILL.md) routes agent-assisted usage,
development, installation and qualification through these same guides. Keep it
with the source; installing a skill is separate from installing the plugin.

## Source layout

| Path | Responsibility |
| --- | --- |
| `plugins/VoxShift/src/VoiceEngine.h` | Shared vocal DSP, controls and tracking |
| `plugins/VoxShift/src/VoxShiftRenderer.h` | Build-time Studio/common/guided selection and rolling setup policy |
| `plugins/VoxShift/src/PitchCorrectionGuard.h` | Opt-in automatic-correction trust policy and analysis composition |
| `plugins/VoxShift/src/LowLatencyVoiceEngine.h` | Opt-in streaming cycle-spectrum renderer; experimental and not sound-qualified |
| `plugins/VoxShift/src/GuidedStereoRealtimeEngine.h` | Optional guided independent-note stereo composition |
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
nonfinite/denormal behavior, FFT size/hop and control smoothing cadence. Preserve
the original shifted/fixed path's 2,048-sample latency, stereo history and
mono-sum tracker input. Native direct monitoring is a separate documented
output policy, not a smaller-window substitute for the shifted algorithm.
Prepare/reset and ordinary control automation have different semantics.

Channel layout is a serialized setup choice. VST3 prepares one processing lane
for a mono bus and two for stereo; native MPC keeps its SDK stereo declaration.
Default two-channel core calls retain their existing behavior. Mono processing must
skip the second FFT/envelope/model/render lane, preserve controls and latency,
and ignore the unused right input. It adds no control or saved-state field.
Re-prepare and clear history on layout changes. Keep dry and Bypass consistent
with the selected host layout; do not infer layout from equal sample values.
The guided composition still prepares and resets all three retained engine
owners, keeping their reset epochs synchronized. Only its common engine ticks
in mono; reduced setup cost or memory use is not an acceptance claim.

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

The optional [pitch guard](PITCH_GUARD.md) is a behavior-changing experiment,
separate from preservation work. Its compile-time profile 0 keeps the original
automatic modes. Profile 1 isolates the new estimator/smoother; profile 2 adds
trust and early-instability handling. Freeze synthetic policy before evaluating
natural recordings, retain rejected candidates, and qualify actual native output
alongside core diagnostics. Disabling optional voice-band shaping is a separate
quality/CPU experiment and does not disable mandatory downsampling protection.
Do not describe faster control decisions as lower shifted-audio latency.

The separate [streaming renderer](REALTIME_RENDERER.md) removes the fixed audio
queue in an explicitly selected native/VST3 build. `--renderer rolling` uses one
phase-safe analysis feed for a stereo recording of the same voice;
`rolling-independent` retains the guided independent-note composition. Studio
remains the default. The [selection API](api/renderers.md) documents definitions
and the common tracker's unsupported independent-note criterion. It changes the algorithm and
requires its own qualification; it does not inherit Studio sound acceptance.
Retain the failed candidates and natural-vocal pitch flags. Keep all vocal
captures on the Mac. Cross-compilation is not device execution, and zero
reported samples is not a universal sub-2 ms transformed-content result.

Current common-tracker native/VST3 functional and output-preservation checks
pass for their declared cohorts, but MPC callback measurements still miss their
deadline. Cold/note feature confirmations, raw peaks and listening also retain
unqualified cases. Do not promote either rolling build from a successful
compile, zero queue field or a kernel microbenchmark alone. See
[current validation scope](VALIDATION.md#experimental-rolling-builds).

## Preserve the Studio latency policy

This section applies to Studio builds. Rolling builds have their own zero-queue
transport and omit the Studio latency-policy vendor extension and metadata
worker; never force a 0/2,048-only selector onto another engine.

MPC, VST3 and bare C++ wrapper instances default to `FixedStudio`.
The appended non-automatable `live` control (native index 13, VST3 index 8)
requests `AdaptiveNeutral` at the next callback. State v4 saves it; older states
restore Live off. Presets preserve this workflow choice. A genuinely neutral Transpose reset starts direct with Live enabled. Nonzero effective Pitch/Formant, hidden linked
legacy targets, Quantize and Robot retain the original shifted output. Do not
classify tuning modes from a temporary voiced decision or visible knobs alone.

Adaptive processing ticks the original engine once and then consumes its
immediate output once per sample, keeping both independent DC histories warm.
Reuse the already-updated controls; do not add another control smoother or run
Drive twice on one signal. The optional Engine API leaves existing tick-only
consumers valid. See [engine contracts](api/engine.md#optional-immediate-output).

Entering shifted processing during audio uses a bounded 5 ms unity-sum fade.
It can mix audio from different times and is not universally transparent.
Return to direct requires settled neutral settings plus a long quiet input
interval, quiet outputs and no significant queued work. Keep the actual
sample-grid gates and experimental-grain readiness checks; a zero crossing or
an instantaneous silent meter does not prove that an older hit is absent.
The O(N) queued-state scan runs only at candidate hop boundaries.

Native host latency publication runs outside the audio callback and is
asynchronous. Keep the applied route, SDK metadata and host notifications
consistent, while retaining host-buffer/PDC limits in validation claims. Never
replace the actual transport path by changing reported latency alone. The
native vendor setup ABI, suspended policy selection and its lifecycle are in
[latency policies](api/parameters.md#latency-policies).

Historical comparison renders must explicitly use
`candidate_host.render(..., latency_policy='fixed')`, which is also that
adapter's default. Use `native` to observe the built MPC default and `adaptive`
to require the new capability. Selector-less binaries record
`legacy_as_built`; do not label them fixed merely because it was requested.
Keep policy/readback provenance alongside every capture. Compare current and
delayed outputs only with their declared offset; retain original output hashes
and never fit gain or timing to obtain a pass.

## Keep hosts and state compatible

Preserve the native `FzhR` identity, all 14 MPC parameter IDs/order, seven factory
programs and accepted state envelopes. Indices 0–10 retain their released IDs;
`clip_left` and `clip_right` are appended telemetry at 11/12. Adding those fields
does not change the SDK envelope or extra-state versions. VST3 has its own format identity and
state container, with the same eight sonic control IDs, Live switch and host programs.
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
The Live switch appends native ID `live` at index 13 and VST3 index 8.
SDK envelope version 2 is unchanged; extra-state and VST3 XML versions are 4.
Older states restore Live off. Restoring controls resets the route according to
the saved switch; it does not serialize a partly completed fade.

## Respect real-time boundaries

Each engine is owned by one processing caller. Current DSP runs on the host's
audio callback thread; neither VoxShift nor the shared kernels automatically
start multicore audio workers. UI/parameter synchronization is a separate
concern from parallel processing. Native MPC's latency worker publishes only
metadata after Studio audio has selected a route. It starts after the native host/effect
are established and stops before close; VST3 fixed processing does not use it.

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

For rolling model release/re-entry changes, run
`python tests/test_realtime_reentry.py --output measurements/reentry-001` with
the [declared DSP Lab tools environment and scope](api/validation.md#rolling-model-re-entry).
This focused check reads live engine source and keeps all full/partial-release,
raw-route and legacy-setting cases; it does not replace complete-vocal,
native-wrapper or device qualification.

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
