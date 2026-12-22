# Validation and performance

VoxShift is intended for creative processing of a single vocal line. Its
validation checks that the controls behave consistently, saved settings return
correctly, output stays finite and supported builds retain the expected signal
path. Measurements describe specific inputs, builds and hosts; they do not
predict how every recording or DAW will behave.

## Pitch, formant and latency

The signal checks cover neutral reconstruction, octave shifts, independent
formant movement, chromatic snapping, the Robot target, dry/wet alignment,
bypass, stereo handling and silence.

Pitch and Formant each span −12 to +12 semitones. Formant's intended frequency
scale is `2^(Formant/12)`: 0.5× at −12, 1× at zero and 2× at +12. Isolated
synthetic-vocal measurements show envelope movement in that direction while
retaining the source fundamental when Pitch is zero. Combined extreme settings
can make pitch and envelope estimates ambiguous; clean monophonic input is the
most useful starting point.

The engine reports **2,048 samples of latency** in every mode, including dry
Mix and Bypass: about 46.4 ms at 44.1 kHz, 42.7 ms at 48 kHz and 21.3 ms at
96 kHz. A measured neutral impulse in the native desktop plugin arrived at the
reported delay in both channels. Host delay compensation and monitoring paths
still affect the timing you hear in a session.

## Sound and level

Drive adds harmonics without an oversampling setting. Strong saturation can
produce aliasing, and pitch/formant processing can change the output peak level.
There is no final limiter. Adjust Output for headroom, and use level-matched
Bypass comparisons when judging a setting.

The pitch tracker operates from the stereo input's mono sum. Opposite-phase
stereo, chords, noisy or breathy sources, and effects printed into a vocal can
make pitch detection less reliable. Quantize is chromatic; it has no key/scale
selector. Robot uses middle C plus the Pitch offset. Insert-effect MIDI melody
control is not part of the current processing engine.

## CPU behavior

VoxShift processes one instance on the host's audio-callback thread. Its DSP
does not create a pool of audio workers. Scheduling separate tracks and plugin
instances across cores belongs to the host.

A measured MPC ARM64 callback workload at 48 kHz with 128-frame blocks showed
about **22% lower process CPU in neutral** and **4% lower process CPU during
pitch/formant shifting** after the current optimizations, compared with the
preceding build. These are six-pair median callback measurements on a fixed
synthetic workload, rather than a guarantee for the MPC's overall CPU meter.
Real input, modes, sample rate, host load and the number of instances affect
available headroom. Test the whole project at its intended monitoring buffer.

The optimization qualification recorded 255 exact preservation comparisons
across declared native and ARM output/state checks. That study's final ARM64
library retained the measured binary's bytes. These are historical qualification
results, not new CPU timings for VST3 or the linked-control update. ARM32 has
build and ABI checks; those checks alone establish no ARM32 CPU measurement.

## Platform and format scope

Hardware qualification currently covers MPC XL. Earlier trials confirmed the
buttons and bidirectional linked movement, then prompted the current change to
snap Formant to Pitch and keep both values equal. The same-value update is
tested separately from that earlier hardware acceptance.

A later live MPC trial reported frozen meters and no audible processing after
idle. The exact installed ARM64 library responds correctly in a separate SDK
host on the same MPC: presets change the signal, octave controls move a 220 Hz
tone to 110/440 Hz, Bypass restores dry output, and meters rise and decay. That
isolated test does not establish recovery of the affected live MPC instance.
The current native adapter removes redundant UI page rebuild requests from
program/state handling and publishes completed control values directly. A
fresh hardware idle/resume trial of this update is pending.

Native checks additionally exercise rapid uneven control delivery, programs,
legacy/current state recall, in-place processing, silence/resume, block/rate
changes and finite output. A preview or successful offline render does not
verify firmware touch, routing or liveness on every MPC model.

The macOS Apple Silicon VST3 builds and passes 200 exact adapter/native audio
cohorts over five sample rates, four block sizes and mono/stereo buses. These
checks also cover factory programs, edited-state recall, invalid-state rejection,
Link audio behavior, latency, silence tails and nonfinite input. Actual JUCE
editor tests check Link/Bypass toggles, mode lights, preset arrows and numeric
readouts.

The exported VST3 is additionally checked through DSP Lab's actual Pedalboard
host against the native library: 81 static cohorts cover nine settings, three
rates and three block sizes, with further impulse, Link and mono checks.
These compare complete float32 output bytes without fitted gain or timing.
Saved-state replay is a separate same-host check with explicit callback delivery
and matching public reset behavior; see the [validation API](api/validation.md).
Program delivery and coupled controller feedback are tested with the host's
normal message loop rather than assuming immediate controller readbacks prove
processor delivery.

Other operating systems and architectures remain unqualified. Use the
[build guide](BUILD.md) for the current desktop build procedure and the
[installation guide](INSTALL.md) for available formats. MPC results do not
establish compatibility with every VST3 host or operating system.

## Evidence for contributors

- [Visible controls and MPC installation verification](../evidence/visible-controls/verification.json)
- [Native control, state and skin test results](../evidence/visible-controls/native-and-skin.json)
- [Isolated installed ARM functional check](../evidence/visible-controls/installed-arm-functional.json)
- [VST3 host, adapter and regression verification](../evidence/vst3/verification.json)
- [Actual exported VST3 scalar results](../evidence/vst3/actual-host.json)
- [Current CPU integration record](../evidence/cpu20/verification.json)
- [Exact-output qualification](../evidence/cpu20/quality.json)
- [Raw callback timing pairs](../evidence/cpu20/timing.json)
- [Historical signal and development reports](../research/README.md)

For new work, follow the [developer guide](DEVELOPMENT.md) and
[DSP Lab setup](DSP_LAB.md). Reusable hosting, measurement and report machinery
belongs in DSP Lab; VoxShift owns its control mappings, fixtures and acceptance
criteria. Keep measured delay, raw output and declared numerical thresholds
explicit when assessing a change.
