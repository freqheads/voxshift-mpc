# Common-tracker rolling VST3 format validation

The explicit common-tracker rolling build passes the declared native/VST3
format checks on macOS Apple Silicon with DSP Lab
`4a96611a72a6c5970996d374b3ceb47dae5c351d` (`1.2.0.dev13`). This validates
format integration, controls and transport. Studio remains the default; CPU,
vocal quality, transformed-feature response and production promotion are
separate gates.

This study freezes the canonical wrapper and the
[common-tracker selection](ROLLING100_COMMON_TRACKER089.md), not a generated
replacement processor. Both audible channels retain their waveform models;
one phase-safe reference supplies pitch analysis. Independent notes in the
two input channels are outside this profile's quality claim.

## Build and source boundary

The native SDK library and JUCE VST3 use the same frozen canonical source with
`VOXSHIFT_STUDIO_RENDERER=0` and `VOXSHIFT_GUIDED_STEREO_RENDERER=0`. The
default selection and historical Studio DSP were not changed by this study.
The source freeze records 61 paths and all 32 installed runtime headers before
compilation. JUCE is 8.0.12 at
`29396c22c93392d6738e021b83196283d6e4d850`.

The SDK recipe uses `-O2`. Existing JUCE recommended configuration appends
`-O3` after the adapter's explicit `-O2`, so the effective desktop optimization
is `-O3`; `-fno-fast-math` remains in force. This established recipe was
recorded rather than changed during verification. Complete native/export
output equality passes under those actual settings.

The ordinary explicit common build is:

```sh
cmake -S desktop -B /private/tmp/NEW-COMMON-VST3 \
  -DJUCE_DIR=/path/to/JUCE \
  -DPython3_EXECUTABLE=/path/to/pinned-environment/bin/python \
  -DVOXSHIFT_STUDIO_RENDERER=OFF \
  -DVOXSHIFT_GUIDED_STEREO_RENDERER=OFF \
  -DCMAKE_BUILD_TYPE=Release
cmake --build /private/tmp/NEW-COMMON-VST3 --config Release \
  --target VoxShift_VST3 VoxShiftAdapterTests --parallel 2
ctest --test-dir /private/tmp/NEW-COMMON-VST3 -C Release --output-on-failure
```

The source-bound experiment and driver are retained at
`/private/tmp/voxshift-rolling100-091/run001`. Its `study.py` supplies the new
source/pin/selection to the existing
[062 actual host/check implementation](ROLLING100_VST3_HARNESS.md). It does
not modify the historical 062 source, thresholds, fixtures or evidence. The
native SDK builder, CMake adapter, DSP Lab host transport and existing host
assertions are reused.

## Executed gates

| Gate | Result |
| --- | --- |
| Actual exported VST3 host methods | All five distinct methods pass; no skips |
| Complete native/export or mono comparisons | 35 byte-exact outputs at offset zero |
| Static controls | Nine settings at 44.1, 48 and 96 kHz, 128-frame calls |
| Declared latency | Zero samples in both formats |
| Neutral impulse and complete bypass | Peak at frame zero; bypass exactly returns the input |
| Parameter schema | 13 native IDs; eight desktop audio controls and the host Program controller |
| State and Link | Actual edited-state replay, equal-coordinate snap and uneven serialized gestures pass |
| C++ adapter audio | 200 exact selected-native/adapter cohorts, including mono/stereo, nonfinite input and tails |
| C++ Link/editor | 8,624 uneven Link gestures, 8,192 audio callbacks and 4,276 editor slider gestures pass |
| Package identity | Frozen sources/headers/native/VST3 unchanged after execution; strict ad-hoc signature verification passes |

All waveform comparisons retain their complete Float32 outputs. No gain,
delay, phase, polarity or normalization is fitted. The C++ adapter explicitly
marks Studio-only internal-engine sound oracles inapplicable to rolling; its
selected-native comparisons, state and controls still run.

The first actual-host process passed methods 01, 02 and 04, then macOS aborted
in `___RegisterApplication`/`GetCurrentProcess` while the public editor
lifecycle was starting. Its incomplete report remains unchanged. A fresh
GUI-capable process completed only methods 05 and 06 with the same source and
binaries. Successful static methods were not repeated, and no individual
assertion was relaxed. The aggregate five-method result is bound to both
retained reports.

A separate small compiled-adapter probe checks the actual meter getter from
the same frozen `PluginProcessor.cpp`: asymmetric stereo levels, exact zero
after three seconds of simulated silence, resumed levels, then program/state
reset and resumed levels. It passes at 48 kHz/128 frames. This is not an
exported editor pixel/animation check or a hardware-meter claim.

## Bundled notices

The build now includes the existing FreqHeads MIT notice as
`Contents/Resources/Content/VoxShift-LICENSE.txt`, alongside the distinct
inMusic SDK notice in `VoxShift-MPC-SDK-LICENSE.txt`. Both packaged files match
their source bytes exactly. DSP Lab, JUCE and the corrected third-party notices
also remain in the bundle. This fixes the prior omission of VoxShift's own
copyright notice; it does not change JUCE's separate license requirements.

[Scalar evidence and artifact hashes](../evidence/rolling100/vst3-common091.json)
bind the build, two host reports, meter probe, notices and postchecks. The
study uses synthetic fixtures only. It performs no private-vocal reads,
network/device access, plugin installation, user-project change, CPU benchmark,
listening test or default promotion. Zero fixed output buffering does not
establish zero acquisition time, transformed response or physical monitoring
latency.
