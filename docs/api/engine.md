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
| `bypass` | `bool` | Smoothly select latency-aligned dry audio | `false` |

Plugin adapters accept Drive/Mix percentages and Output decibels, then convert
them to this representation. The core does not validate every control range;
callers must supply valid controls. Formant's ratio is `2^(semitones/12)`, so
−12 is 0.5× and +12 is 2×. Quantize rounds the detected note before adding
Pitch. Robot targets MIDI note 60 plus Pitch. The low-level `Controls::link`
field adds Pitch to the supplied Formant offset; it does not add the automatic
pitch correction produced by a mode.

The interactive plugin Link control additionally couples the two visible knobs.
The canonical adapter resolves those visible coordinates to the engine's stored
Formant offset before constructing `Controls`. Visible Pitch/Formant controls
span −12…+12; their difference can therefore span −24…+24. Legacy state
migration can retain an offset whose effective linked shift exceeds the visible
Formant range. Do not pass the visible linked
Formant coordinate as that offset and add Pitch a second time. See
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
| `Engine::latency` | Compile-time reported/dry-path delay: 2,048 samples. |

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
bypassed signal. All modes retain the 2,048-sample delay. Added host buffering
and delay compensation are separate host responsibilities.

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
prepare the same engine concurrently, and do not read its tracking fields from
another thread without an appropriate synchronized snapshot. Neither the core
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
