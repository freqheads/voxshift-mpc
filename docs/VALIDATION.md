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
96 kHz. Raw impulse measurements of the current native build confirm a
2,048-sample delay for neutral, dry Mix and Bypass at 48 kHz: **42.667 ms**,
without host delay compensation. This delay remains unresolved for live
playing. Lower-latency prototypes are isolated research and have not been
installed or accepted. Host compensation and monitoring paths also affect the
timing you hear in a session.

The user also reports unacceptable pad delay with both Pitch and Formant at
zero. The current meter update does not resolve that monitoring delay.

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

Earlier optimization records are linked below and qualify their identified
binaries and workloads. The current meter update has no new CPU-performance
claim. Real input, modes, sample rate, host load and instance count affect
headroom; test the whole project at its intended monitoring buffer. ARM32 build
and ABI checks alone establish no ARM32 CPU measurement.

## Platform and format scope

MPC XL is the hardware used for the current trials. Earlier trials confirmed
buttons and linked movement; the same-value Link behavior has separate native
and desktop checks.

The user confirms that both original-art meter bars work on the final installed
update and resume after about one minute of silence. All 535 plugin files were
verified before MPC restarted. Separate manual observations of peak markers,
independent clipping and touch protection remain unqualified. The temporary
test panel is absent from this package.

The current native/skin suite passes 47 checks with one historical-binary skip.
It checks the original materials, cache budget, control delivery, state and
meter bindings. Continuous native fill and peak position are firmware
transforms; exact whole-cell reference rasters do not prove their animation.
Separately, 48 current/baseline audio comparisons preserve complete output
bytes without fitted gain, timing or tolerances. The bitmap cache contains
527 PNGs: 1,653,150 encoded bytes and 5,178,472 unique decoded RGBA bytes.

The retained isolated ARM-host check identifies an older binary and is
historical evidence. It does not qualify the newly installed library or the
live MPC meter display.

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

The freshly rebuilt exported VST3 also passes all five DSP Lab/Pedalboard host
tests and 94 check records, including 89 exact native comparisons. Its 81
static cohorts cover nine settings, three rates and three block sizes, with
further impulse, Link and mono checks. These compare complete float32 output
bytes without fitted gain or timing.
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

- [Current controls, meters, audio, latency and installation verification](../evidence/visible-controls/verification.json)
- [Native control, state and skin test results](../evidence/visible-controls/native-and-skin.json)
- [Historical isolated ARM functional check](../evidence/visible-controls/installed-arm-functional.json)
- [Earlier VST3 integration verification](../evidence/vst3/verification.json)
- [Earlier exported VST3 scalar results](../evidence/vst3/actual-host.json)
- [Historical CPU integration record](../evidence/cpu20/verification.json)
- [Exact-output qualification](../evidence/cpu20/quality.json)
- [Raw callback timing pairs](../evidence/cpu20/timing.json)
- [Historical signal and development reports](../research/README.md)

For new work, follow the [developer guide](DEVELOPMENT.md) and
[DSP Lab setup](DSP_LAB.md). Reusable hosting, measurement and report machinery
belongs in DSP Lab; VoxShift owns its control mappings, fixtures and acceptance
criteria. Keep measured delay, raw output and declared numerical thresholds
explicit when assessing a change.
