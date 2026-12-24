# Frozen rolling VST3 interoperability harness

This development harness builds the same frozen rolling processor as an MPC
native library and an exported VST3. It checks format, controls, state and audio
transport. It does not install either format, select a production default or
qualify the renderer's sound, transformed-feature response, CPU use or physical
monitoring latency.

The initial cohort uses the source-origin R4 profile from
[Agent056](ROLLING100_SOURCE_ORIGINS_GRID.md), with engine SHA256
`35b1834148c4a2e87a3d44b5e06a2a6619b1d2f12fd301c99280a4bfab34e76d`.
It deliberately predates the crossing-conflict repair and natural-cubic envelope
integration. Its known envelope, level, dynamic-observer and response limits
remain in the corresponding studies. Successful interoperability does not
remove them.

## Source and build boundary

[`rolling100_vst3_harness.py`](../comparison/rolling100_vst3_harness.py) copies
the archived Agent054 observer-v1 project, desktop adapter, SDK, framework and
existing host assertions into a fresh directory. It replaces exactly one
quiescent `prepare` expression with the complete Agent056 profile. Every other
wrapper expression remains unchanged. The freeze records the source, dependency,
profile and driver hashes before compilation or audio capture.

The observer-v1 wrapper is intentional. The desktop adapter's independent native
oracle already renames its v1 export in the second translation unit. An
observer-v2 wrapper would require equivalent v2 symbol isolation. This harness
does not silently edit the desktop source to add it.

The SDK builds the native library. The existing desktop CMake
`VOXSHIFT_PROCESSOR_SOURCE` option selects that exact same wrapper for the VST3
and independent C++ oracle. DSP Lab supplies immutable runtime headers, actual
host loading, native renderer transport, disposable audio, signals and provenance.
This adapter keeps only VoxShift's profile, control semantics and acceptance
policy. JUCE compilation uses at most two requested build workers. The tested
platform is macOS Apple Silicon, with JUCE 8.0.12 at
`29396c22c93392d6738e021b83196283d6e4d850`.

## Acceptance

The new rolling cohort explicitly expects zero reported/output-queue samples.
The historical Studio tests and their 2,048-sample expectations remain untouched.
The exported-host comparison requires complete little-endian Float32 output
bytes to equal the actual native output at offset zero, with identical accepted
normalized controls. There is no fitted gain, phase, polarity or delay,
normalization, compensation or sample trimming.

The static cohort covers nine control settings at 44.1, 48 and 96 kHz with
128-frame calls. Separate checks cover exact zero-queue bypass impulse delivery,
same-value linked coordinates, state replay and mono negotiation. The existing
actual-host editor lifecycle services state/controller feedback in a separate
temporary test host; it does not open or change a user DAW/MPC project. The C++
adapter suite additionally exercises its existing 200 audio cohorts, programs,
state migration, rapid linked gestures and real editor buttons.

## Commands and API

Use a new output path and the published noneditable efad DSP Lab environment:

```sh
python comparison/rolling100_vst3_harness.py prepare \
  --output /private/tmp/NEW-VST3-RUN \
  --archived-project /path/to/agent054/default-after \
  --candidate-freeze /path/to/agent056/r4-freeze001/freeze.json
python comparison/rolling100_vst3_harness.py build \
  --output /private/tmp/NEW-VST3-RUN --juce /path/to/JUCE \
  --cmake /path/to/cmake --ctest /path/to/ctest
python comparison/rolling100_vst3_harness.py host \
  --output /private/tmp/NEW-VST3-RUN
python comparison/rolling100_vst3_harness.py check \
  --output /private/tmp/NEW-VST3-RUN
```

`prepare(output, archived_project, candidate_freeze)` rejects an existing output
directory and unknown core, wrapper, referenced-header or profile identities.
The unrelated detached innovation experiment is excluded from the compile
dependency comparison but its copied bytes are still recorded. It archives the complete source
tree and prospective gates. `build(output, juce, cmake, ctest)` requires the
immutable pin and unchanged prepared source/runtime headers, then records native
compiler arguments, CMake steps, logs and artifact hashes. `host(output)` runs
the actual exported-host cohort; it returns a Boolean and its CLI returns nonzero
on failed assertions, skipped methods or an incomplete five-method run.
`check(output)` verifies every retained source/runtime hash and the exact built
native/VST3 artifacts without rendering. The host performs this preflight too.
It retains scalar checks and failure audio locally while
successful transient audio is disposable.

The output contains `freeze.json`, `build.json`, compilation/test logs, the
frozen snapshot and `host/summary.json`. A later source, profile or dependency
must receive a new prospective freeze and run directory. Do not rewrite this
cohort or present its binaries as validation of a later renderer.

## Initial result

The frozen candidate passes the C++ adapter suite and all five actual exported
host methods. Thirty-five complete native/export or mono comparisons are byte
exact, including 27 static control/rate rows. Native and VST3 report zero samples;
the neutral impulse peaks at frame zero and bypass returns its complete input
exactly. State replay, linked gestures and the bounded temporary host editor
complete successfully. The unchanged C++ suite passes its 200 audio cohorts,
8,624 linked gestures and 4,276 editor gestures.

[Compact evidence](../evidence/rolling100/native-vst3-harness062.json) binds the
full local reports and binaries. Actual execution used the initially archived
driver. Afterward, the maintained driver gained stronger source/artifact
preflights and explicit incomplete/skip rejection. The build body and rendering
assertions are unchanged; a fresh final preparation reproduces all 53 build
source hashes exactly. Local verification retains the initial/final driver hashes
and the dependency-mutation rejection checks. No newer DSP revision is qualified
by this result.
