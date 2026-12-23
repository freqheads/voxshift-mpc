# VoxShift API guide

VoxShift exposes a small C++ audio engine and two plugin adapters. Applications
using an installed plugin should use the host's controls and automation; these
guides are for integrations, tests and contributions.

| Task | Guide |
| --- | --- |
| Process audio with the shared C++ engine | [DSP engine](api/engine.md) |
| Map controls, presets and saved state | [Parameters and state](api/parameters.md) |
| Render the actual native plugin or check a change | [Validation tools](api/validation.md) |
| Build either plugin format | [Build guide](BUILD.md) |
| Extend reusable test/runtime components | [DSP Lab integration](DSP_LAB.md) |
| Inspect experimental pitch tracking and qualification | [Pitch guard study](PITCH_GUARD.md) |
| Build and inspect the experimental streaming renderer | [Renderer API and qualification](REALTIME_RENDERER.md) |
| Configure its optional interpolated source envelope | [Natural envelope API and qualification](ROLLING100_NATURAL_ENVELOPE.md) |

The engine lives in [`VoiceEngine.h`](../plugins/VoxShift/src/VoiceEngine.h).
The MPC adapter is [`VoxShift.cpp`](../plugins/VoxShift/src/VoxShift.cpp), using
the bundled SDK. The VST3 adapter lives in [`desktop/`](../desktop/README.md)
and uses JUCE around the canonical MPC processor. Both formats use the same
production engine, normalized control conversion and programs. VST3 keeps a
fixed 2,048-sample delay. Native MPC uses the documented
[adaptive latency policy](api/parameters.md#latency-policies): genuinely neutral
Transpose can start direct, while shifted or tuning processing retains the
original delayed engine.

The core is a source-level C++17 API, not a stable shared-library ABI. Native
parameter IDs, format identities and accepted saved-state formats are
compatibility contracts. Preserve those contracts when changing an adapter.
MPC and VST3 state containers are format-specific and are not interchangeable.

Generic signals, hosting support, file I/O, metrics, browser transport, temporary
storage, provenance and CPU statistics belong in the pinned DSP Lab package.
The [shared API reference](https://github.com/freqheads/dsp-lab/blob/c9708385e89e8054c9dfe0c6010d3214826f5036/docs/API.md)
documents those mechanisms; VoxShift owns its control mappings, composition,
fixtures and acceptance criteria.

See [development](DEVELOPMENT.md) before changing DSP or adapter behavior.
Return to [all documentation](README.md).
