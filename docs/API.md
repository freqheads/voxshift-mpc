# VoxShift API guide

VoxShift exposes a small C++ audio engine and two plugin adapters. Applications
using an installed plugin should use the host's controls and automation; these
guides are for integrations, tests and contributions.

| Task | Guide |
| --- | --- |
| Process audio with the shared C++ engine | [DSP engine](api/engine.md) |
| Map controls, presets and saved state | [Parameters and state](api/parameters.md) |
| Select Studio, common rolling or guided stereo | [Renderer selection](api/renderers.md) |
| Render the actual native plugin or check a change | [Validation tools](api/validation.md) |
| Build either plugin format | [Build guide](BUILD.md) |
| Extend reusable test/runtime components | [DSP Lab integration](DSP_LAB.md) |
| Inspect experimental pitch tracking and qualification | [Pitch guard study](PITCH_GUARD.md) |
| Select the optional tracker that groups rolling sums | [Blocked pitch analysis](BLOCKED_PITCH_BACKEND.md) |
| Inspect experimental analysis-worker ownership and expiry | [Adaptive CPU follow-up](ROLLING_BUDGET36.md#threading-boundary) |
| Inspect local crossings with a detached YIN worker | [Hybrid analysis API and qualification](ROLLING_HYBRID37.md) |
| Observe the actual installed MPC callback thread and CPU | [Native callback diagnostic](ROLLING_HOST38.md) |
| Inspect opt-in synchronous agreement caching and FFT indexing | [Opt40 API and qualification](ROLLING_OPT40.md) |
| Build and inspect the experimental streaming renderer | [Renderer API and qualification](REALTIME_RENDERER.md) |
| Configure its optional interpolated source envelope | [Natural envelope API and qualification](ROLLING100_NATURAL_ENVELOPE.md) |

The engine lives in [`VoiceEngine.h`](../plugins/VoxShift/src/VoiceEngine.h).
The MPC adapter is [`VoxShift.cpp`](../plugins/VoxShift/src/VoxShift.cpp), using
the bundled SDK. The VST3 adapter lives in [`desktop/`](../desktop/README.md)
and uses JUCE around the canonical MPC processor. Both formats use the same
normalized control conversion, programs and runtime engine selection. Normal
builds contain both engines: Live off selects fixed Studio processing with
2,048 samples; Live on selects adaptive rolling with zero fixed output buffering
for shifted settings and tuning modes too. The
[engine-selection API](api/parameters.md#latency-policies) documents switching,
state migration and host latency publication.

Explicit rolling builds select a different processing algorithm and report its
actual zero fixed output queue. They do not advertise the dual-engine runtime
policy extension or start its notification worker. They retain the control IDs
and state schema, but require separate CPU, sound, latency and listening
qualification. See [renderer contracts](api/renderers.md).

The core is a source-level C++17 API, not a stable shared-library ABI. Native
parameter IDs, format identities and accepted saved-state formats are
compatibility contracts. Preserve those contracts when changing an adapter.
MPC and VST3 state containers are format-specific and are not interchangeable.

Generic signals, hosting support, file I/O, metrics, browser transport, temporary
storage, provenance and CPU statistics belong in the pinned DSP Lab package.
The [shared API reference](https://github.com/freqheads/dsp-lab/blob/58b0d3df78611089b80d910fad3a3295360c69d2/docs/API.md)
documents those mechanisms; VoxShift owns its control mappings, composition,
fixtures and acceptance criteria.

See [development](DEVELOPMENT.md) before changing DSP or adapter behavior.
Return to [all documentation](README.md).
