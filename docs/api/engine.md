# C++ DSP engine

Include [`VoiceEngine.h`](../../plugins/VoxShift/src/VoiceEngine.h) and add the
installed DSP Lab include directory to your compiler's include paths. The
[build guide](../BUILD.md) configures the packaged plugins for you.
The public API is in namespace `vox` and requires C++17.

This page describes the production Studio engine. The separate opt-in
[`RealtimeEngine` API](../REALTIME_RENDERER.md#source-api-and-observations)
documents the zero-output-queue experiment, its different processing model and
remaining quality/latency limits. It is not selected by a normal plugin build.
The [renderer-selection API](renderers.md) selects Studio, a common rolling
tracker or guided independent stereo without adding plugin parameters.

The rolling-only [cycle-envelope helper API](cycle-envelope.md) specifies
accepted capture peaks, exact original-magnitude reuse and the optional Natural
roundoff approximation. These compile-time helpers do not alter Studio's API.

## Controls

`vox::Controls` is a value snapshot. Give it finite values in these units:

| Field | Type | Range / meaning | Default |
| --- | --- | --- | --- |
| `pitch` | `float` | −12…+12 semitones | `0` |
| `formant` | `float` | Semitone shift when unlinked; internal Formant−Pitch offset when linked | `0` |
| `drive` | `float` | `0`…`1`, saturation amount | `0` |
| `mix` | `float` | `0`…`1`, wet proportion | `1` |
| `gain` | `float` | Linear gain, `10^(Output dB / 20)` | `1` |
| `mode` | `int` | `0` Transpose, `1` Quantize, `2` Robot | `0` |
| `link` | `bool` | Add the Pitch control to the Formant offset | `false` |
| `bypass` | `bool` | Smoothly select dry audio in the selected output timeline | `false` |

Plugin adapters accept Drive/Mix percentages and Output decibels, then convert
them to this representation. The core does not validate every control range;
callers must supply valid controls. Formant's ratio is `2^(semitones/12)`, so
−12 is 0.5× and +12 is 2×. Quantize rounds the detected note before adding
Pitch. Robot targets MIDI note 60 plus Pitch. The low-level `Controls::link`
field adds Pitch to the supplied Formant offset; it does not add the automatic
pitch correction produced by a mode.

The interactive plugin Link control snaps Formant to Pitch and keeps both
visible values equal. The canonical adapter normally supplies zero Formant
offset while linked, so the unchanged engine applies Pitch once. Imported
legacy states can retain an offset for static sound, including targets outside
the visible range, until the first changed linked gesture or real Link-off
transition. Do not pass the visible linked Formant coordinate as the engine
offset and add Pitch a second time. See
[linked parameter semantics](parameters.md#linked-pitch-and-formant).

## Lifecycle

| API | Contract |
| --- | --- |
| `Engine()` | Constructs fixed storage and FFT tables. Construct outside processing. |
| `void prepare(float sampleRate, unsigned channels = 2)` | Prepares coefficients/window/tracker and resets history. `channels` must be 1 or 2; another value throws `std::invalid_argument` before changing the prepared state. Supply a finite rate matching the audio; the supported core range is 8,000…192,000 Hz. Opt-in pitch-guard profiles also allocate their analysis histories here, outside processing. |
| `unsigned processingChannels() const noexcept` | Returns the configured processing-lane count. Query at a serialized lifecycle boundary. |
| `void reset(const Controls& controls = Controls{})` | Clears audio, phase and tracking history; starts control smoothing from the supplied snapshot. Perform at a serialized lifecycle boundary. |
| `void tick(float left, float right, float& outLeft, float& outRight, const Controls& controls)` | Consumes one chronological frame. With one prepared channel, only `left` is consumed and the result is copied to both output references. With two, left/right remain separate. Output references must refer to valid writable floats. |
| `float trackedHz() const` | Returns the original envelope tracker's last frequency estimate in Hz; interpret only together with `voiced()`. Opt-in automatic-correction diagnostics are separate. |
| `bool voiced() const` | Indicates whether the original envelope tracker's current result is voiced. |
| `static constexpr int pitchCorrectionProfile() noexcept` | Compile-time automatic-correction profile: default `0` legacy, `1` estimator/smoothing control, or `2` guarded candidate. |
| `PitchCorrectionDiagnostics pitchCorrectionDiagnostics() const noexcept` | Returns an allocation-free value snapshot of analysis/trust and the last automatic frame correction. Units, sample clocks and inactive-profile behavior are specified in the [pitch-guard guide](../PITCH_GUARD.md#diagnostics). |
| `Engine::latency` | Original `tick()` output/dry-path delay: 2,048 samples. |
| `void immediateOutput(float& left, float& right) noexcept` | Optional current-frame output, called exactly once after each `tick()` when using this API. Advances its own DC history, not the engine clock or control smoothers. |
| `static bool neutralTransposeTargets(const Controls&) noexcept` | True only for Transpose with exact zero Pitch and effective Formant targets, including the linked offset. |
| `bool neutralTransposeSettled(const Controls&) const noexcept` | Also requires the internal Pitch/Formant smoothers to be within the existing identity threshold; experimental grain mixing must be inactive. Does not establish empty queued audio. |
| `float queuedAudioPeak() const noexcept` | Conservative maximum across analysis input, future overlap/add and both DC histories, before output gain. An O(N) scan; nonfinite state or active experimental grain work returns infinity. |

`prepare` and `reset` invalidate prior signal history. They are setup/state
operations, not controls to call for every block. In ordinary processing, reuse
one prepared engine and feed samples in their original chronological order.
The engine does no file I/O. Default profile 0 uses the existing fixed arrays;
opt-in pitch-guard profiles additionally own shared analysis buffers allocated
by `prepare`. Tick, reset and diagnostic readback do not allocate. Its large
object belongs in an owner allocated during setup, not as a temporary on a
small audio-thread stack.

Channel count is setup state, not a control or saved preset field. Call
`prepare(rate, 1)` for a genuine mono processing lane; supplying identical
left/right samples to a two-channel engine does not select it. Re-prepare when
changing layouts so old channel histories are discarded. `reset()` retains the
prepared channel count. Mono `immediateOutput()` also copies its result to both
references. Existing callers omitting the argument retain two-channel behavior.

The production algorithm uses an FFT size of 2,048 and hop of 256 samples.
Pitch/Formant smoothing updates at the hop cadence. Mix, gain, Drive and Bypass
smoothing updates per sample. The MPC adapter takes one parameter snapshot per
audio callback; a different delivery cadence can alter an automation result.

Nonfinite audio input becomes zero; finite input is bounded to ±8 for stability.
There is no final limiter, so valid output can exceed ±1. Drive includes DC
filtering. Mix uses aligned dry audio; Bypass selects aligned dry audio after
the processed output gain, so the Output control does not scale the fully
bypassed signal. Existing callers using only `tick()` retain the original
2,048-sample timeline in every mode, including Bypass. Added host buffering
and delay compensation are separate host responsibilities.

## Optional immediate output

The immediate output uses that tick's conditioned current input and the same
already-updated Drive/Mix/Gain/Bypass smoothers. It applies Drive/DC once with
separate per-channel DC history. It does not transpose Pitch or Formant and
cannot replace Quantize/Robot processing at zero knob positions.

Start using both calls after a serialized `prepare`/`reset`, and keep calling
`immediateOutput` once after **every** tick, even while its output is inactive:

```cpp
float delayedL, delayedR, immediateL, immediateR;
engine->tick(inputL, inputR, delayedL, delayedR, controls);
engine->immediateOutput(immediateL, immediateR);
```

Both outputs use caller-owned writable floats. Do not call `immediateOutput`
twice for one tick or start it midway through processing with cold DC history.
Reset clears both DC histories. Tick-only consumers remain supported and need
not compute the extra output.

The readiness queries select nothing and send no host notifications. Raw
neutral targets can coexist with settled-shift or overlap/add tails. The
settled query uses the original `1e-5` Pitch/Formant identity threshold and,
for experimental profile 2, the actual `1e-7` grain activity threshold.
`queuedAudioPeak()` scans fixed storage without allocating; call it sparingly
at a candidate quiet handoff, serialized with processing. Its pre-output units
are not a universal audible-silence threshold. The caller owns the threshold,
quiet duration, route and host latency policy.

This optional output supported the historical `AdaptiveNeutral` policy. It is
not the current Live-on renderer: the normal MPC and VST3 wrappers select a
separate adaptive rolling engine for Live. The helper remains a source API
for explicit consumers; it does not transpose its current input or establish
zero-delay pitch/formant shifting. See
[adapter engine selection](parameters.md#latency-policies).

## Experimental automatic-correction guard

`VOXSHIFT_PITCH_GUARD_PROFILE` selects a development experiment at compile time;
the default remains `0`. Profile 1 adds a separate rolling pitch estimator and
light logarithmic smoothing. Profile 2 adds early novelty advice, pending and
trusted pitch decisions, confidence/innovation hysteresis and a smooth trust
weight. They affect only Quantize/Robot automatic correction. The original
tracker remains responsible for envelope shaping in all profiles; Transpose,
manual Pitch/Formant/Link, Drive, Mix and the audio timeline are retained.
Exact manual-path preservation is a qualification requirement, not a substitute
for checking the final compiled consumer.

The separate `VOXSHIFT_PITCH_GUARD_VOICE_BAND` flag defaults to `1` and enables
80 Hz/10 kHz analysis-only rolloffs. Setting it to `0` omits those optional
biquads while retaining mandatory anti-alias filtering when downsampling.
Neither setting high-passes or low-passes the audible signal. Profiles 1/2
keep analysis warm in Transpose, so their added CPU work must be measured even
when automatic correction is inactive. Profile 0 compiles that work out.

The automatic path models each pitch observation's comparison-pair midpoint,
including known FIR age, and smooths that source clock with the logarithmic
pitch value. A frame selects the newest pitch snapshot whose modeled evidence
center does not postdate the STFT center, `N/2` samples before its endpoint.
Early-advisory weight uses the actual center-time decision. This avoids a
redundant full-window lookback but is not proof of exact acoustic alignment:
filter phase, acquisition and confidence gating still affect control age.
Diagnostics expose the recording, modeled-evidence and applied clocks
separately. This does not reduce the existing 2,048-sample shifted-audio path or promise
sub-millisecond detection or audible correction. No parameter IDs, saved-state
schema, native latency policy or host notification API is added.

See [the pitch-guard guide](../PITCH_GUARD.md) for the fixed candidate policy,
diagnostics, source/build provenance and separate synthetic, natural-vocal and
CPU qualification adapters.

## Minimal use

```cpp
#include "VoiceEngine.h"
#include <cmath>
#include <memory>

int main() {
    // Setup, outside an audio callback.
    auto engine = std::make_unique<vox::Engine>();
    vox::Controls controls;
    engine->prepare(48000.f);
    engine->reset(controls);

    for (int frame = 0; frame < 16384; ++frame) {
        const float input = .1f * std::sin(2.f * vox::pi * 220.f * frame / 48000.f);
        float left = 0, right = 0;
        engine->tick(input, input, left, right, controls);
        if (!std::isfinite(left) || !std::isfinite(right)) return 1;
        // Store/use left and right in caller-owned output buffers.
    }
    return 0;
}
```

To locate the shared headers, run:

```sh
python -m dsp_lab cpp --include-dir
```

Use the printed directory and `plugins/VoxShift/src` as include paths. Keep the
production compiler and floating-point policy when comparing results; do not
add fast-math or change contraction flags to repair a mismatch.

## Threading and ownership

One caller owns each engine's mutable audio state. Do not process, reset or
prepare the same engine concurrently, or call immediate/readiness/tracking/guard diagnostic APIs
from another thread without an appropriate synchronized snapshot. Neither the core
nor the shared FFT starts audio workers. Separate instances have separate
histories; scheduling those instances is the host's responsibility.

The callback must not allocate, block, lock, perform I/O or log. Prepare any
adapter buffers and editor handoff storage before processing. Use DSP Lab for
reusable synchronization/storage mechanisms rather than copying a new generic
framework into VoxShift.

Experimental compile profiles are development-only choices. They are not a
runtime quality menu or a different public plugin identity. See
[development](../DEVELOPMENT.md) before using them.

Return to [API guide](../API.md).

## Optional exact control-ratio reuse

`VOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO` is a compile-only research policy:
`0` retains the ordinary expressions, `1` reuses `exp2` for repeated complete
argument bits, and `2` reuses division by 12 plus `exp2` for repeated clamped
semitone bits. The default is zero. Nonzero modes require profile3 and reject
fast-math/finite-only builds. Both still form the clamped control input every
sample; changed keys execute the original pure function immediately. Control
smoothing, mode handling, Link, capture cadence and sample history stay the same.

Two dedicated `ExactUnaryCache<double>` owners in DSP Lab retain Pitch/Formant
ratios independently. Prepare calls reset, and reset clears both caches. Their
function and context must remain stable between resets. Every processing thread
must retain `FE_TONEAREST` and the declared FP environment throughout use; setup
on another thread does not establish that lifetime contract. They preserve
finite function-result bits under that contract;
they do not reproduce skipped libm errno/exception/trap side effects. There is
no lock, processing allocation, delayed control update or added audio queue.
The tested engine grows by 48 bytes; this is not a host ABI/state-format change.
See the [shared cache API](https://github.com/freqheads/dsp-lab/blob/14408a8869c6dcfd449c7cda8c153b2607a7a13a/docs/api/exact-unary-cache.md)
for signed-zero/nonfinite behavior and ownership. Finite core preservation is
separate from callback/response/host and production qualification.
