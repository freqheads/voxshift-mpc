# C++ DSP engine

Include [`VoiceEngine.h`](../../plugins/VoxShift/src/VoiceEngine.h) and add the
installed DSP Lab include directory to your compiler's include paths. The
[build guide](../BUILD.md) configures the packaged plugins for you.
The public API is in namespace `vox` and requires C++17.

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
| `void prepare(float sampleRate)` | Prepares coefficients/window/tracker and resets history. Supply a finite rate matching the audio; the supported core range is 8,000…192,000 Hz. |
| `void reset(const Controls& controls = Controls{})` | Clears audio, phase and tracking history; starts control smoothing from the supplied snapshot. Perform at a serialized lifecycle boundary. |
| `void tick(float left, float right, float& outLeft, float& outRight, const Controls& controls)` | Consumes one stereo frame and writes one stereo frame. Output references must refer to valid writable floats. |
| `float trackedHz() const` | Returns the tracker's last frequency estimate in Hz; interpret only together with `voiced()`. |
| `bool voiced() const` | Indicates whether the current tracking result is voiced. |
| `Engine::latency` | Original `tick()` output/dry-path delay: 2,048 samples. |
| `void immediateOutput(float& left, float& right) noexcept` | Optional current-frame output, called exactly once after each `tick()` when using this API. Advances its own DC history, not the engine clock or control smoothers. |
| `static bool neutralTransposeTargets(const Controls&) noexcept` | True only for Transpose with exact zero Pitch and effective Formant targets, including the linked offset. |
| `bool neutralTransposeSettled(const Controls&) const noexcept` | Also requires the internal Pitch/Formant smoothers to be within the existing identity threshold; experimental grain mixing must be inactive. Does not establish empty queued audio. |
| `float queuedAudioPeak() const noexcept` | Conservative maximum across analysis input, future overlap/add and both DC histories, before output gain. An O(N) scan; nonfinite state or active experimental grain work returns infinity. |

`prepare` and `reset` invalidate prior signal history. They are setup/state
operations, not controls to call for every block. In ordinary processing, reuse
one prepared engine and feed samples in their original chronological order.
The engine does no file I/O and owns fixed arrays rather than a heap allocator.
Its large object belongs in an owner allocated during setup, not as a temporary
on a small audio-thread stack.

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

The native MPC adapter uses this output under `AdaptiveNeutral`; VST3 and bare
C++ wrapper instances keep `FixedStudio`. Direct output has no added buffering
delay, but switching between current and delayed audio is not transparent
retiming. See [adapter latency policies](parameters.md#latency-policies).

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
prepare the same engine concurrently, or call immediate/readiness/tracking APIs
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
