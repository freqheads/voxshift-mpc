# Guided rolling renderer: default-readiness candidate

The guided rolling engine now has a concrete build-selection candidate. It is
staged privately as
`/private/tmp/voxshift-rolling100-081/guided-production-default-candidate.patch`;
it has not changed the canonical processor, production default or installed
plugin. [Generated scalar evidence](../evidence/rolling100/default-readiness081.json)
records its hashes and exact scope.

The candidate selects `vox::GuidedStereoRealtimeEngine` through a small
`VoxShiftRenderer.h`. One canonical MPC processor and the existing VST3 adapter
retain their controls, presets, state and UI. Explicit Studio builds retain
`vox::Engine`. The new header is plugin-specific composition and setup policy;
shared DSP algorithms remain in the pinned DSP Lab headers.

## Build-selection API

`VOXSHIFT_STUDIO_RENDERER` accepts only `0` or `1` at compile time. In the
private promotion candidate, an omitted definition selects guided rolling.
`1` selects Studio. It is not a persisted parameter or an audio-thread switch.
Experimental Studio formant models reject rolling selection at compile time.

The header exposes these plugin-internal names:

| Name | Contract |
| --- | --- |
| `voxshift_detail::SelectedEngine` | Complete selected engine type, owned by each processor instance. |
| `initialLatencySamples` | Constructor/native-host latency: zero for guided rolling, 2,048 for embedded Studio. The existing native Studio factory can select its neutral direct policy. |
| `declaredTailSamples` | Zero for guided rolling means **unknown** in the SDK; it does not mean no tail. Studio retains 2,048. The VST3 adapter retains its conservative fallback. |
| `rollingSettings()` | Returns the natural-envelope setup profile by value; no new user controls. |
| `prepareSelectedEngine(engine, rate)` | Quiescent setup, rate in Hz; resets/prepares all selected histories through the engine API. It is not a callback operation. |

Guided setup uses the frozen natural cubic envelope/source-origin profile,
1 ms maximum capture cadence, 350 µs model-gain smoothing, adaptive/provisional
analysis, stable energy-channel reference and stable-YIN conflict preference.
The common analysis engine and two rendering lanes receive identical settings.

After applying the candidate, these select Studio explicitly:

```sh
python BUILD_VOXSHIFT.py --native --renderer studio
cmake -S desktop -B desktop/build-studio \
  -DVOXSHIFT_STUDIO_RENDERER=ON -DJUCE_DIR=/absolute/JUCE \
  -DPython3_EXECUTABLE=/absolute/venv/bin/python
```

Use `--renderer rolling` or CMake `-DVOXSHIFT_STUDIO_RENDERER=OFF` for guided
rolling. The direct SDK builder accepts `--define VOXSHIFT_STUDIO_RENDERER=0`
or `=1`. No renderer state is added to saved projects.

For **selectable support while retaining Studio as the current default**, all
three entrypoint defaults must change from the private promotion candidate:

1. Header default: `#define VOXSHIFT_STUDIO_RENDERER 1`.
2. `BUILD_VOXSHIFT.py`: use `renderer = args.renderer or 'studio'`.
3. CMake: default `option(VOXSHIFT_STUDIO_RENDERER ... ON)`.

A header-only change is insufficient: both build entrypoints pass an explicit
compile definition. The explicit rolling options above continue to work.

## Latency and lifecycle

Guided rolling produces the current sample without a fixed output queue.
Constructor and prepared native delay fields report zero; VST3 already reads
those fields in construction and `prepareToPlay`. The Studio-only VxLt v1
extension is unavailable in rolling, so its existing 0/2,048 contract is not
redefined. The native neutral-handoff notification worker does not start for
rolling because the selected engine does not expose that Studio capability.

Zero fixed output buffering does not establish instantaneous pitch acquisition,
zero transformed-feature settling or zero physical monitoring latency. These
need separate measurements. The SDK's unknown-tail convention and the VST3
conservative tail fallback also require measured tail qualification.

## Actual checks performed

Two actual SDK native libraries compiled on this Mac with the immutable DSP Lab
pin `c9708385e89e8054c9dfe0c6010d3214826f5036`: explicit guided rolling (`=0`)
and explicit Studio (`=1`). A source-including native lifecycle contract passed
for both. It checked all 13 stable native parameter IDs, seven factory programs,
finite processing and reported shifted delay at 8/44.1/48/96/192 kHz. Rolling
reported zero at all five rates and retained one thread through construction,
open, processing and immediate close. Studio reported 2,048 when shifted,
retained VxLt v1 and created its expected worker as the positive control.

The patch applies cleanly to the canonical files at this freeze. Invalid
renderer definitions and Studio research models combined with rolling fail
compilation with their intended diagnostic. Both modified Python entrypoints
parse successfully. Exact source-region comparisons preserve Link/control and
meter logic, parameter/program declarations, state/control methods and the
complete audio callback.

The first private contract failed because its author abbreviated four telemetry
IDs incorrectly. Only that new test's expected names were corrected; the first
source/result remain preserved. No product code was changed to satisfy it.

These are compile/selection/lifecycle checks. The compiled libraries were not
hosted through their exported entrypoints here; no VST3, timing, listening,
private-vocal, network, installation or hardware tests ran in this study. The
existing [VST3 harness](ROLLING100_VST3_HARNESS.md) remains the appropriate
format gate. The [CPU protocol](ROLLING100_CPU_DEADLINE.md) and
[vocal feature policy](ROLLING100_VOCAL_FEATURES.md) define separate evidence.

## Gates before promotion

- Freeze the final guided source, setup, shared pin and native/VST3/ARM binaries.
  Port the active research generator to the selected-wrapper source anchors;
  preserve archived v1/v2/default generated bytes and all old freezes.
- Run ordinary omitted-definition builds as well as both explicit choices.
  Requalify actual exported native/VST3 hosts, parameter/state/Link/presets,
  mono/stereo layouts, editor lifecycle and MPC meter/UI behavior.
- Verify complete-output neutral/dry/bypass timing and causality, transformed
  pitch/formant/mode behavior, independent stereo/phase/rejoin across supported
  rates, automation, block changes, reset, silence/resume and tails.
- Measure the final complete callback's CPU/deadline distribution and callback
  allocations on Mac and MPC. The three-engine object is 9,411,672 bytes;
  that size alone is not a process-memory or CPU-headroom result.
- Retain raw levels and failed/inconclusive cases. Qualify transient/unvoiced
  behavior and listen to frozen real-vocal outputs; sparse natural-vocal
  comparable windows do not establish complete sound acceptance.
- Trial the qualified build on MPC only after fresh saved-project confirmation
  for a restart. Promote the default after those results support it.

The older single-reference selector prototype's independent-stereo failure is
preserved. Its successful host/adapter results do not qualify this newer guided
composition automatically.
