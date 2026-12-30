# Renderer selection and qualification

VoxShift defines build variants in
[`VoxShiftRenderer.h`](../../plugins/VoxShift/src/VoxShiftRenderer.h).
The normal build contains fixed Studio and canonical common rolling engines.
The existing Live switch selects Studio when off, the default, and adaptive
rolling when on. The explicit rolling-only variants below remain build-time
choices; selecting one adds no parameter, preset or state field.
The fourteen native IDs preserve the original thirteen-ID prefix and
append `live` at index 13. VST3 retains its eight audio-control IDs plus `live`
at index 8; renderer selection does not change this
[compatibility contract](parameters.md).

## Build choices

| Renderer | Main build script | SDK definitions | VST3 CMake options |
| --- | --- | --- | --- |
| Normal dual-engine build | Omit `--renderer`, or `--renderer studio` | Defaults: Studio `1`, guided `0` | Defaults: Studio `ON`, guided `OFF` |
| Common rolling | `--renderer rolling` | `VOXSHIFT_STUDIO_RENDERER=0` | `-DVOXSHIFT_STUDIO_RENDERER=OFF` |
| Independent guided rolling | `--renderer rolling-independent` | Studio `0`, `VOXSHIFT_GUIDED_STEREO_RENDERER=1` | Studio `OFF`, `-DVOXSHIFT_GUIDED_STEREO_RENDERER=ON` |

The full names of the two definitions are `VOXSHIFT_STUDIO_RENDERER` and
`VOXSHIFT_GUIDED_STEREO_RENDERER`. Each accepts only `0` or `1`; guided stereo
with Studio enabled is rejected. The optional Studio formant research models
require Studio. Use separate CMake build directories and separately named
native artifacts when comparing selections. Complete commands and dependencies
are in [the build guide](../BUILD.md#experimental-rolling-builds).

The separate experimental pitch selector
`VOXSHIFT_RESEARCH_PITCH_BACKEND=3` is guarded to common rolling/profile 3 and
uses the experimental API introduced in shared dev27 and retained in the
current development pin. It adds no renderer menu or
default choice. Neumaier batched startup 1 and legacy negative repair reject
for this FFT tracker. See the [setup owner, diagnostics and prospective policy](../FFT_PITCH_BACKEND.md)
before preparing a new explicitly bound trial; existing pins are not upgraded.

The separate opt-in `VOXSHIFT_RESEARCH_PITCH_BACKEND=4` uses the API introduced
in published DSP Lab `a565afbbbfeeaeebe193451c12f1a19dc6deb69a` (`1.2.0.dev29`)
and retained by the current pin.
It requires common rolling, profile 3, paired FFT/read sessions 1 and
`VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP=1`; the public renderer entry rejects
selector 4 with Studio or guided rolling before its include split. The exact
shared alias is `NeumaierRollingYin<neon4SoATwoSum, deferred8, deferred8>`.
Requested backend 4 reports arithmetic backend 2 on qualified AArch64 builds,
separate storage and both deferred schedules; other targets use the shared
scalar fallback 0. This adds no renderer choice, controls/state or output queue.
Selectors 0–3 and ordinary Studio defaults remain unchanged. See the
[alias, complete composition guards, units and validation scope](../TWOSUM_PITCH_BACKEND.md).

`VOXSHIFT_RESEARCH_PITCH_BACKEND=5` requests the optional shared four-lag
replay backend introduced in dev30. It has the same common-rolling/profile-3,
paired FFT/read-session and batched-startup requirements; Studio and guided
entry points reject it. Its exact alias, routing traits and remaining
qualification are in [four-lag pitch replay](../INTERLEAVED_PITCH_REPLAY.md).
This selector adds no output queue or host parameter.

`VOXSHIFT_RESEARCH_PITCH_BACKEND=6` selects the distinct experimental shared
`BlockedRollingYin8` class from dev32. It requires common rolling, profile 3,
paired FFT/read sessions and startup 1. Crossing snapshots also admit this
selector. Grouped accumulation deliberately changes rounding while retaining
the complete history and estimate clocks. Use the complete qualification
composition; this remains opt-in. See [API and acceptance scope](../BLOCKED_PITCH_BACKEND.md).

`VOXSHIFT_PROCESSOR_SOURCE` remains a separate explicit-wrapper override for
frozen research projects. Leaving it empty uses the canonical selected wrapper.
See [desktop builds](../../desktop/README.md#experimental-processor-builds).

## Runtime Live selection

In a normal build, Live off runs `vox::Engine` with its fixed 2,048-sample
timeline. Live on runs canonical `vox::RealtimeEngine` with zero fixed output
buffering for all controls, including nonzero Pitch/Formant and Quantize/Robot.
The wrapper prepares both for the same rate and channel layout before audio;
only the selected engine processes frames. A change at a block boundary resets
the incoming prepared engine and switches directly, so changing it while sound
plays can click or interrupt an attack. No delayed/current-audio crossfade or
neutral-only eligibility gate controls this selection.

The native vendor API is version 2 for this meaning of Live. Historical version 1
selected `AdaptiveNeutral`, whose shifted settings stayed in Studio. Saved
version 4 Live-on values now select adaptive rolling; older states without Live
restore off. See [parameters and state](parameters.md#latency-policies).

Zero fixed buffering is distinct from pitch acquisition, transformed-feature
response, callback execution and host/device monitoring latency. The rolling
quality and deadline failures remain in the recorded studies. Runtime
availability is not a zero-miss or universal sound-quality result.

## Source-level selector

The internal `voxshift_detail` namespace supplies these setup-time facilities:

| Name | Contract |
| --- | --- |
| `SelectedEngine` | Core build alias for `vox::Engine`, `vox::RealtimeEngine` or `vox::GuidedStereoRealtimeEngine`; normal wrapper owns its additional Live engine separately. |
| `rendererName` | Compile-time build name `studio`, `rolling` or `rolling-independent`; not a runtime Live-state observation. |
| `initialLatencySamples` | Initial latency metadata in samples. |
| `declaredTailSamples` | Tail metadata using the SDK convention described below. |
| `prepareSelectedEngine(SelectedEngine&, float sampleRate, unsigned channels = 2)` | Setup-only preparation with rate in Hz and 1 or 2 processing lanes; returns `void`. An invalid count throws before changing setup. |

Minimal source integration, with selection supplied by compiler definitions:

```cpp
#include "VoxShiftRenderer.h"
#include <memory>

int main() {
    auto engine = std::make_unique<voxshift_detail::SelectedEngine>();
    voxshift_detail::prepareSelectedEngine(*engine, 48000.f);
    vox::Controls controls;
    engine->reset(controls);
    float left = 0, right = 0;
    engine->tick(.1f, .1f, left, right, controls);
    return 0;
}
```

This uses the core engine's own timeline. Normal wrapper ownership and runtime
Live selection are supplied by the full plugin, not by this minimal core call.

The names are source-level integration details, not a stable binary ABI.
`prepareSelectedEngine` accepts the audio sample rate in Hz and delegates to
the selected engine. Supply a finite supported rate matching processing; call
at a serialized, suspended lifecycle boundary. Rolling preparation can allocate
its histories and can throw on invalid setup or allocation failure. Construct
and prepare the large engine object outside the callback and retain one owner
for chronological processing. Reset, tick and threading contracts remain those
of [the Studio engine](engine.md) or [the rolling engine](../REALTIME_RENDERER.md#source-api-and-observations).

VST3 forwards its negotiated input-bus count to this helper. A mono layout
consumes the left input only and runs one processing lane; the internal
two-reference output API copies that result to both references. Stereo retains
both audio channels. Callers that omit `channels` retain the previous two-lane
behavior. Re-prepare on a layout change; `reset()` keeps the chosen layout.
The fixed native MPC declaration remains two inputs/two outputs. Layout does
not add a parameter, preset or saved-state field.

For runtime Live and explicit common rolling builds, `rollingSettings()` returns
the canonical setup snapshot:
the natural source-line envelope, adaptive cycle transform and stable-energy
analysis reference with provisional/stable-YIN policy, plus a 110 Hz confirmed
estimated-fundamental rendering threshold. Analysis still searches 65–1,000 Hz;
startup, lower notes and uncertainty use current-sample full-band audio with a
smooth correction release. See [routing and source API](../ROLLING_110HZ_ROUTING.md).
Both formats call the
same setup helper. Its 1 ms maximum capture interval is a refresh policy, not
a promise of 1 ms pitch acquisition or transformed output. Inspect the source
when freezing all settings; partial generated-project settings otherwise retain
`RealtimeSettings` defaults and do not implicitly copy this canonical profile.

Both rolling engines return zero fixed queued samples. A normal wrapper starts
with 2,048 samples for Live-off Studio, then reports 0 for Live-on rolling.
A rolling tail metadata value of zero uses
the SDK's unspecified-tail convention; it does not promise a zero-length tail.
The desktop adapter retains its conservative tail estimate for that case.

When `SelectedEngine` resolves to `vox::RealtimeEngine`, losing model eligibility retains the
old tables while their correction releases. On successful recapture after
`!cycleValid_ && voicedWeight_ == 0.`, the new model supplies both sides of the
initial blend. A partial release, including a positive weight below `1e-9`,
keeps the previous model in that blend. This internal ownership rule adds no
control, state field, allocation or queued delay; it does not change pitch
confirmation or establish that all transition artifacts are resolved. The
focused regression is documented in [validation APIs](validation.md#rolling-model-re-entry).

## Stereo policy

Common rolling selects `vox::RealtimeEngine`. A phase-safe stable-energy
reference supplies one mono analysis feed, avoiding cancellation from blindly
averaging L+R. Waveform models and audible output remain separate stereo
channels. This selection is intended for two channels carrying the same vocal
pitch; it cannot establish independent left/right-note tracking.

Guided rolling selects `vox::GuidedStereoRealtimeEngine`: a common analysis
reference plus two local rendering lanes. It retains independent-note and
coherent-phase checks at a higher compute/storage cost. Its complete reference
and lane diagnostics must remain visible when validating it.

The common-source functional policy retains the original independent-note
measurement and unchanged criterion as a non-required observation. A false
criterion stays false and is never counted as a common-source pass. Required
common-source tests separately check equal, phase-offset, antiphase and
one-sided vocal-like input. See [the declared stereo objectives](../ROLLING100_COMMON_TRACKER089.md#stereo-acceptance-policy).

## Guided engine access

`vox::GuidedStereoRealtimeEngine` has one processing owner and these interfaces:

| Method | Contract |
| --- | --- |
| `prepare(float rate, const RealtimeSettings& settings = {}, unsigned channels = 2)` | Setup at a finite supported rate in Hz. Prepares all three engine owners to keep their reset epochs synchronized; only the common engine renders mono audio. Channels must be 1 or 2. Can allocate. |
| `unsigned processingChannels() const noexcept` | Configured host channel count; query at a serialized lifecycle boundary. |
| `reset(const Controls& controls = {}) noexcept` | Clears all three engine owners' histories and advances their synchronized reset epochs; serialized against processing. Inactive stereo lanes do no per-frame work in mono. |
| `tick(float left, float right, float& outLeft, float& outRight, const Controls&) noexcept` | Consumes one chronological frame and writes caller-owned output floats. Stereo publishes current-frame guidance internally. Mono consumes left only and copies the result to both outputs. |
| `latencySamples() const noexcept` | Returns `0` fixed queued samples. |
| `settings() const noexcept` | Returns a copied common `RealtimeSettings` snapshot; all prepared lanes use it. |
| `common() const noexcept` | Returns a borrowed const reference to the stereo analysis engine or sole mono renderer. |
| `lane(std::size_t channel) const noexcept` | Stereo diagnostics only: returns a borrowed const reference to lane `0` or `1`. Both lanes are inactive in mono, so use `common()` for current mono diagnostics. Inactive lanes remain at their last setup/reset state. |
| `stems() const noexcept` | Returns the audible left/right `RealtimeStems` value snapshot. |
| `observation() const noexcept` | Returns a conservative compatibility projection; use the common and both lane observations for complete evidence. |

Tick, reset and getters allocate nothing. The large owned engine belongs
outside a small callback stack. Borrowed references do not outlive the parent
engine, and const getters do not authorize concurrent queries while audio
mutates history. Query at a serialized suspended boundary or publish a detached
snapshot through a suitable handoff.

Aggregate event counters sum the engines, frame age fields use conservative
maxima, and carrier selection comes from the reference. Audible channel fields
come from their actual lanes. This projection is not a substitute for all
three component snapshots and cannot prove that either channel's pitch is
correct. Current-frame guidance packets are tied to sample/rate/reset clocks;
do not reuse one after its frame or across preparation/reset. Prefer the
maintained composition to assembling those packets manually.

In mono mode, `stems()` and `observation()` return the active common renderer's
values, with audible right-channel scalars copied from left. Neither inactive
lane contributes processing or aggregate counters. This selects no new pitch
estimator or confirmation rule.

## Native metadata and research observers

Explicit rolling-only builds omit the dual-engine `VxLt` extension and its
notification worker. Query capability before selecting a runtime policy; do not
replace real transport by changing reported latency. The native comparison
adapter can observe a selector-less binary as built, recording
`legacy_as_built` rather than claiming a policy was selected.

Canonical builds do not export private research diagnostics. The generated
native adapter supports historical observer v1/v2 for a shared engine and
explicit v3 for guided stereo. V3 retains the aggregate, common reference,
both lanes, full settings and sample/rate/reset clocks. Observer formatting
occurs only while suspended. Its detached validator checks schema and clock
consistency; it does not certify pitch certainty, sound quality or latency.
See [validation APIs](validation.md#experimental-streaming-renderer) and the
[guided ABI study](../ROLLING100_GUIDED_NATIVE077.md).

## Production gates

The optional build-runtime mappings are in
[`plugins/VoxShift/runtime-policies.json`](../../plugins/VoxShift/runtime-policies.json).
`--runtime-profile` and CMake's `VOXSHIFT_RUNTIME_POLICY` use those same names.
Profiles0–4 retain their existing meanings; `paired-double` is profile3 with
`VOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1`, and `paired-session` also sets
`VOXSHIFT_RESEARCH_CACHED_READ_SESSION=1`. These are explicit common-rolling
compositions. `paired-periodic` adds `VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC=1`;
its measured MPC CPU regression is retained in the validation report. These are
build compositions, not audio controls or a new profile5. Unsupported renderer
or replacement-source combinations fail before building. Ordinary Studio/strict
build definitions stay unchanged. Requested-setting receipts are explicitly
separate from actual compiler macro/dependency/class/backend verification.

For selector 4, shared29 and local consumer correctness plus final Studio
native/VST3 compatibility checks passed their declared scopes. All 60 native
synthetic preflights and five maintained compile tests also pass; the
[archived report](../../evidence/twosum-pitch/REPORT.md) separates those untimed
checks from the failed ARM/device deadline gate: one cold miss after fourteen
cases and six cases untimed. Local vocal preservation and the actual rolling
VST3 adapter/host scope pass; broader response/listening and natural
pitch/formant accuracy remain separate. The
[TwoSum validation summary](../TWOSUM_PITCH_BACKEND.md#validation-scope)
separates actual tracker/layout witnesses from Studio preservation and from
the remaining whole-consumer gates.

Zero fixed output buffering, pitch acquisition, past model support,
transformed-feature response, callback deadline and physical monitoring latency
are separate claims. The rolling native/VST3 functional and preservation
checks are useful evidence, but earlier MPC cohorts and the selector-4 screen
retain deadline misses. Cold/note response and listening
remain unqualified. Live off remains the default; the availability of adaptive
processing does not erase those failures. Use [current validation scope](../VALIDATION.md#experimental-rolling-builds)
and source-bound reports rather than inferring acceptance from an engine name
or a zero latency field.

Return to [API guide](../API.md).
