# VoxShift documentation

Choose the guide for what you want to do. VoxShift is a vocal pitch and formant
effect for MPC standalone and VST3, with an optional MPC desktop build.

## Use VoxShift

| Goal | Guide |
| --- | --- |
| Understand the controls and find a starting sound | [User guide](USER_GUIDE.md) |
| Install, update or remove a plugin | [Installation](INSTALL.md) |
| Check format support, latency and tested platforms | [Validation](VALIDATION.md) |

## Build and contribute

| Goal | Guide |
| --- | --- |
| Build MPC, native test or VST3 binaries | [Build from source](BUILD.md) |
| Understand the code, state and threading | [Development](DEVELOPMENT.md) |
| Submit a fix or improvement | [Contributor guide](../CONTRIBUTING.md) |
| Integrate the engine or use the adapters | [API index](API.md) |
| Set up shared developer tools | [DSP Lab](DSP_LAB.md) |
| Understand the shared processing blocks | [Runtime DSP](RUNTIME_DSP.md) |
| Evaluate the optional early pitch guard | [Pitch guard study](PITCH_GUARD.md) |
| Select Studio or evaluate a rolling build | [Renderer selection API](api/renderers.md) |
| Review rolling qualification and remaining blockers | [Rolling campaign status](ROLLING100_STATUS.md) |
| Review the latest adaptive DSP and analysis-thread measurements | [Adaptive CPU follow-up](ROLLING_BUDGET36.md) |
| Review the adaptive 1,000 Hz interpolation correction | [Upper-bound pitch accuracy](ROLLING_YIN_BOUNDARY.md) |
| Find published summaries and local archive identities | [Research evidence](RESEARCH_EVIDENCE.md) |
| Check startup, continuous processing and silence/resume timing | [Practical rolling lifecycle checks](ROLLING_PRACTICAL35.md) |
| Evaluate the optional analysis worker and source-time replay | [Hybrid analysis experiment](ROLLING_HYBRID37.md) |
| Observe actual MPC callback scheduling without changing DSP | [Installed callback diagnostic](ROLLING_HOST38.md) |
| Review synchronous agreement caching and FFT indexing | [Opt40 API and qualification](ROLLING_OPT40.md) |
| Review callback efficiency and current low-frequency limits | [Rolling efficiency qualification](THROUGHPUT100_STATUS.md) |
| Evaluate immediate dry fallback below an estimated 110 Hz | [Rolling 110 Hz routing](ROLLING_110HZ_ROUTING.md) |
| Follow the next latency and callback study | [Rolling latency follow-on study](ROLLING_LATENCY_ROUND2.md) |
| Inspect retained startup callback failures | [Startup batching results](../evidence/rolling-startup/REPORT.md) |
| Review the bounded-magnitude experiment | [Magnitude results and remaining misses](../evidence/bounded-magnitude/REPORT.md) |
| Evaluate deferred SoA TwoSum pitch analysis | [Optional pitch backend](TWOSUM_PITCH_BACKEND.md) |
| Evaluate four-lag pitch execution order | [Interleaved replay](INTERLEAVED_PITCH_REPLAY.md) |
| Evaluate crossing-result copy reduction | [Crossing snapshots](CROSSING_RESULT_SNAPSHOT.md) |
| Read the sources behind interpolation and tracker experiments | [Efficiency research](THROUGHPUT100_RESEARCH.md) |
| Investigate output buffering and transformed response | [Streaming renderer experiment](REALTIME_RENDERER.md) |
| Change the MPC artwork and bindings | [Skin development](../mpc-skin/README.md) |

## SDK reference and research

The bundled SDK references cover the [host contract](host-contract.md),
[real-time DSP rules](dsp-cookbook.md), [UI design](ui-design.md),
[UI generator](ui-guide.md) and [Sample Knob FX](knob-fx.md).
The [research archive](../research/README.md) holds historical studies,
source-specific results and earlier engineering notes. Use the guides above
for current behavior and setup.

Normal builds start in Studio with Live off; Live on selects adaptive rolling
with zero fixed output buffering. Explicit rolling-only builds remain developer
choices. A zero fixed output queue alone does not establish pitch-acquisition
speed, callback headroom, listening acceptance or physical monitoring latency.

Return to the [project overview](../README.md).
