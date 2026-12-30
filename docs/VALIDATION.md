# Validation and performance

VoxShift is intended for creative processing of a single vocal line. Its
validation checks that the controls behave consistently, saved settings return
correctly, output stays finite and supported builds retain the expected signal
path. Measurements describe specific inputs, builds and hosts; they do not
predict how every recording or DAW will behave.

The retained experimental [adaptive CPU follow-up](ROLLING_BUDGET36.md) completes
100 investigator assignments and all 20 MPC output/control/FP pairs. All five
versions still miss some standalone SDK callback deadlines; none qualifies for
default promotion. Its exact-output changes pass the native and format checks,
while changed estimate schedules and asynchronous pitch evidence retain
separate sound, timing and coverage limits.

## Pitch, formant and latency

Normal builds start in fixed Studio with Live off. Live on selects the adaptive
rolling engine with zero fixed output buffering for every control setting and
tuning mode. The engine switch and its sound/deadline qualification are separate
questions: historical rolling misses and listening failures remain visible below.

The signal checks cover neutral reconstruction, octave shifts, independent
formant movement, chromatic snapping, the Robot target, dry/wet alignment,
bypass, stereo handling and silence.

Pitch and Formant each span −12 to +12 semitones. Formant's intended frequency
scale is `2^(Formant/12)`: 0.5× at −12, 1× at zero and 2× at +12. Isolated
synthetic-vocal measurements show envelope movement in that direction while
retaining the source fundamental when Pitch is zero. Combined extreme settings
can make pitch and envelope estimates ambiguous; clean monophonic input is the
most useful starting point.

The original shifted engine retains **2,048 samples**: about 46.4 ms at
44.1 kHz, 42.7 ms at 48 kHz and 21.3 ms at 96 kHz. All formats default to this fixed timeline (Live off), including dry Mix and Bypass.

### Historical neutral-only policy

The following direct-route measurements and installation status describe the
pre-0.2.1 `VxLt` API version 1 implementation. They are retained as historical
evidence and do not validate the new adaptive Live engine or its transitions.
Existing version 4 Live-on state now selects adaptive rolling; its state shape
and IDs are unchanged.

In that implementation, the opt-in Live switch selected `AdaptiveNeutral` on MPC and VST3. A reset in genuinely neutral
Transpose starts with no added buffering delay. Shifted targets, Quantize,
Robot and retained nonzero legacy formant targets use the original path.
After shifting, direct output returns only once neutral settings have settled
and input, outputs and queued work are quiet. A live entry to the shifted path
can use a 5 ms blend of the two timelines; this is not transparent retiming.
Native latency publication is asynchronous and outside audio processing.

Actual native-library measurements include **36 direct-route captures with
zero-sample onset/peak** and **72 fixed-path comparisons preserving complete
output bytes**. A separate actual-wrapper check covers both complete vocal
recordings in 18 native-versus-fixed pairs: only the declared 2,048-sample
advance is removed, with no gain or delay fitting. Worst SNR is 129.39 dB,
maximum absolute RMS-level difference is below 0.000001 dB and maximum
spectral-magnitude RMSE is below 0.000012 dB. Accepted float32 control values,
rather than rounded display values, are retained in the reports.

An isolated ARM64 SDK-host process on MPC XL also passes all 20 native host
checks. At 48 kHz its neutral impulse output has zero added samples and is
byte-identical across block sizes 37, 128 and 511; a linked +12 st tone measures
440 Hz from a 220 Hz source. Only generated impulses and tones were transferred.
This offline process does not exercise the live MPC application or pads.

**The neutral-latency update is not yet installed in the MPC application**,
and end-to-end pad timing and hardware listening remain unqualified. The earlier
installed build still had the reported neutral pad delay. Host buffers,
converters and compensation add separate timing behavior; zero added plugin
delay is not zero total monitoring delay.

## Actual-host control delivery

An actual Pedalboard 0.9.26 ordering probe on Studio consumer `db261ca` reproduced
the retained Link CI failure. After independent Pitch `.75`/Formant `.875`, a
later controller copy delivered after Link ON produced `.875/.875`. Completing
that provider dispatcher on the main thread before relinking produced the
required `.75/.75`. The failed CI record is retained; it is not replaced by a
passing duplicate job or a tolerance change.

The host checks now distinguish main-thread control/state transactions, exact
public state replay and visible editor-loop feedback. The 90 Pitch/six Formant
burst keeps every 128-frame callback and its full fixture/tail. Its live cache is
diagnostic; state replay is the exact per-step oracle. Separate fresh-instance
single-primary editor checks retain one-second exact feedback, ten-second cold
readiness and the twenty-second total watchdog. The 81 static native/export
cohort, audio equality, native 13 parameter IDs and production adapter are
unchanged. [Host API details](api/validation.md#exported-vst3-host-checks) describe
provider flush/input-queue boundaries and the limits of state-replay evidence.

The main-state check uses explicit public setup restores to synchronize the live
controller/cache after factory selection and before independent unequal-pair
setup. These request a next-callback history reset and are recorded as setup.
Reading state alone does not refresh stale values: the retained first correction
failed when requested Mode 0 still matched the stale host cache while factory
state held Mode .5. The 96-gesture burst applies no state or reset to its live
instance; only the separate probe instance receives replayed state.

The local ordering probe used Python 3.13.5; failed hosted CI used Python 3.12.10.
Both used Pedalboard 0.9.26. Local reproduction alone does not qualify the revised
check on Python 3.12, other hosts, GUI touch or hardware.

## Experimental rolling builds

The maintained adaptive [upper-bound interpolation correction](ROLLING_YIN_BOUNDARY.md)
passes its 270-capture synthetic cohort under both FP policies. It improves the
44.1 kHz/1,000 Hz endpoint while preserving raw curves and integer selection.
Harmonic errors, unavailable evidence, listening and callback-budget acceptance
remain separate; this result does not promote rolling to the default renderer.

The separate [harmonic-selection diagnosis](../evidence/adaptive73/REPORT.md)
and [refined-score experiment](../evidence/adaptive74/REPORT.md) examine known-F0
accuracy and pitch-evidence continuity. Their source and failed quality gates
remain in the research archive. They do not change the shipping selector or
establish fewer callback misses, lower monitoring delay or an audible repair.

The later [proposal-verification experiment](../evidence/adaptive75/REPORT.md)
reduces absolute pure-tone failure combinations from 160 to 16 in its fixed
screen. No previously passing pure-tone combination newly fails. Strict
transition and availability gates still fail, and complete-engine sound and
concurrent-project callback deadlines remain unqualified; shipping DSP and
defaults are unchanged.

The [unchanged-tracker follow-up](../evidence/adaptive76/REPORT.md) reproduces
all62 archived captures in its declared subset and independently reconstructs
48,488 comparisons. Denser sampling helps some noisy evidence but also accepts
stale pitch after real source changes; two proposed rescue rules are rejected.
This diagnosis adds no production algorithm or callback-deadline claim.

The earlier [Studio Live comparison](../evidence/reference76/REPORT.md)
completes 24 local vocal captures of the old API version 1 policy with accepted
controls checked before and after audio. All six shifted Live off/on pairs are
identical in that historical build; neutral timelines differ as intended. Level
and envelope differences remain unresolved. Those captures do not test the new
adaptive Live engine, concurrent MPC load or physical monitoring latency.

The current rolling source limits pitch analysis to **70 Hz–15 kHz** while
preserving the audible signal's bandwidth. Its model re-entry correction starts
from a newly captured model when the previous correction has fully released;
any positive release weight retains the existing generation crossfade. It adds
no output queue and does not change pitch acquisition, eligibility or attack
timing.

The [current actual-engine regression](../evidence/reentry56-maintained58-run01/result.json)
passes all 24 cases at 44.1/48 kHz under ordinary and disabled FP contraction,
with explicitly recorded DSP Lab runtime headers. It covers fully released,
partial, tiny-positive and valid-cycle boundaries, silence/reacquisition,
sample-exact neutral/Mix0/Bypass routes and the legacy settings path. Arranged
internal boundary cases do not measure natural pitch acquisition.

The [complete local vocal check](../evidence/blocked-pitch/dropout42/production-entry56-vocals-run02/result.json)
compares two full development clips at 44.1 kHz/128 frames, with Pitch −12,
Formant −3, Drive 0 and Mix 100%, under ordinary FP contraction. Tracker and
capture decisions, current model tables and the declared protected fields
remain exact; all 64 fully released entries select the fresh model, while all
356 partial entries retain their previous generation. Observed safety counters
are zero. These checks validate the specific state correction; audible pulsing
and late transformed onsets remain unresolved. Raw wet peaks still reach
1.429 FS, and some local peaks increase. Lower peaks alone do not establish
better continuity or sound.

Neither the unit check nor the vocal check alone establishes format or ARM
qualification, callback deadline capacity, installed-project performance or
listening acceptance. Studio remains the default.

Separate [current Mac native qualification](../evidence/blocked-pitch/dropout42/production-entry56-native-run04/result.json)
passes four Studio/rolling builds under ordinary and disabled FP contraction,
12 SDK host cells with 20 checks each and no warnings/failures, plus 28 Studio
and 32 rolling functional signal checks under ordinary contraction. Both
[current VST3 builds and compiled adapter tests](../evidence/blocked-pitch/dropout42/reentry56-vst3-run03/result.json)
also pass. The receipts verify the selected source, runtime headers and all 32
rolling compile definitions. These are separate format checks; they do not
establish exported VST3 hosting, ARM/device operation, callback CPU capacity or
listening acceptance.

Separate [current rolling ARM32/ARM64 cross-compiles](../evidence/blocked-pitch/dropout42/production-entry56-arm-run02/result.json)
pass the declared architecture, ELF entry-export and actual dependency checks,
with a native control build confirming the 14-parameter/seven-preset contract.
The ARM artifacts were neither executed nor installed; compilation does not
establish hardware loading, sound or callback deadlines.

The earlier diagnostics below retain their original sources, installed-trial
status and acceptance limits; they do not qualify the current source or
establish its present hardware installation.

The separate [practical lifecycle diagnostic](ROLLING_PRACTICAL35.md) completes
all 30 paced ARM scenario/build combinations and their own output oracles.
Output, control and caller-FP comparisons are exact, but the candidate has
1,275 wall-cost misses in 75,817 callbacks and misses persist during continuous
processing after the first 242 callbacks. These SDK process timings do not
measure actual MPC audio underruns. A fully verified ARM64 trial is installed
for listening; actual-app Stop/Play and audible acceptance remain pending.
The ordinary build default remains Studio.

The optional [blocked rolling tracker](BLOCKED_PITCH_BACKEND.md) is being
qualified against the prior snapshot build. Native member, allocation and
numerical checks and the full 80-capture native signal cohort pass their scope.
The ARM member study, local VST3 format checks, 54 local vocal-preservation
comparisons and all 80 MPC signal preflights also pass. MPC callback timing
fails: five warmup misses on the first timed case, maximum 5.430950 ms, leave
19 cases untimed. The completed native response diagnostic does not establish
sub-5-ms transformation. The tracker changes accumulation order while retaining
history and estimate timing, and is rejected for default promotion. Studio
remains the default; listening and unvoiced-Formant acceptance remain open.

The latest [crossing-snapshot qualification](CROSSING_RESULT_SNAPSHOT.md)
preserves the tested baseline's complete output in 80 native and 80 MPC ARM
synthetic captures. Its native/ARM member witnesses and VST3 compatibility
checks pass. Its **CPU qualification fails**: the first 44.1 kHz/128-frame case
records two startup callbacks above the 2.902494 ms deadline, with a 4.178827 ms
maximum. The prospective stop leaves 19 timing cases untimed. Those results
do not qualify the complete matrix, natural-vocal behavior, installed MPC
operation or default promotion. Studio remains the default. Earlier studies
below retain their own sources and scope.

The current source adds an inclusive **110 Hz confirmed-fundamental eligibility
gate** to explicit rolling builds. Startup, lower notes and uncertain estimates
use full-band current-sample audio with smooth release of the previous
correction and the existing downstream controls. This adds no output queue.
The [routing API and source-bound checks](ROLLING_110HZ_ROUTING.md) record the
boundary-estimation limitation and new Mac SDK results. Earlier results below
remain tied to their original sources; they do not validate this new routing.

Studio remains the default. Explicit `rolling` builds use one phase-safe pitch
analysis feed for stereo recordings of the same voice; the audible channels
remain stereo. `rolling-independent` adds guided local tracking for different
left/right notes. The common build's original independent-note criterion is
retained as false, outside its declared common-source contract, and is not
counted as a passing stereo test.

The common build has source-bound native functional, state, Link and
common-source stereo checks. The dev14 macOS follow-up passes four DSP-affected
exported VST3 host methods, with all 35 complete outputs equal to matching
native renders and the archived dev13 results. The earlier dev13 build passes
all five distinct host methods, including the unchanged editor check; that GUI
test was not repeated for dev14. Twenty-four actual dev14 native renders of
eight local development vocals preserve their dev13 outputs exactly. These
establish specific format and preservation properties, not natural-vocal
ground truth or listening acceptance. Raw peaks remain visible; the vocal
study reaches 2.811 FS without a fitted gain or limiter.

Both rolling variants have zero fixed output buffering. Source acquisition,
model age and transformed-feature confirmation remain separate: cold/note
change tests retain cases above 5 ms. Host buffers and physical monitoring add
their own latency. A zero latency field does not establish any of those other
timing claims.

The common build with the dev14 shared-history/tracker optimization averages
4.127 ms per callback in the measured MPC synthetic 48 kHz/128-frame workload,
against a 2.67 ms callback deadline; 1,424 of 2,048 measured callbacks exceed
that budget. This is a temporary standalone SDK host on the MPC, not its
installed audio application's scheduler. It is a production blocker, not a
successful low-latency release. Larger matrices and private optimization
prototypes do not inherit acceptance from this result.

Source-bound details: [common native checks](ROLLING100_COMMON_TRACKER089.md),
[dev14 VST3 checks](ROLLING100_VST3_FINAL_DEV14.md),
[dev14 development vocals](ROLLING100_COMMON_VOCALS092_DEV14.md),
[dev14 native hardening](ROLLING100_NATIVE_HARDENING100.md),
[dynamic response](ROLLING100_GUIDED_RESPONSE087.md), and
[MPC timing evidence](../evidence/rolling100/cpu-common-history-root001.json).
See [build selection](BUILD.md#experimental-rolling-builds) for the explicit
choices; none of these checks installs, restarts or promotes a rolling build.

## Sound and level

Drive adds harmonics without an oversampling setting. Strong saturation can
produce aliasing, and pitch/formant processing can change the output peak level.
There is no final limiter. Adjust Output for headroom, and use level-matched
Bypass comparisons when judging a setting.

The default Studio pitch tracker operates from the stereo input's mono sum. Opposite-phase
stereo, chords, noisy or breathy sources, and effects printed into a vocal can
make pitch detection less reliable. Quantize is chromatic; it has no key/scale
selector. Robot uses middle C plus the Pitch offset. Insert-effect MIDI melody
control is not part of the current processing engine.

## CPU behavior

VoxShift processes one instance on the host's audio-callback thread. Its DSP
does not create a pool of audio workers. Scheduling separate tracks and plugin
instances across cores belongs to the host. The Studio native metadata worker only
publishes latency changes; it does not process audio on another core.

Earlier optimization records are linked below and qualify their identified
binaries and workloads. The current meter/neutral-latency update has no new
CPU-performance claim: the original shifted engine continues running while
direct output is active. Real input, modes, sample rate, host load and instance
count affect headroom; test the whole project at its intended monitoring buffer. ARM32 build
and ABI checks alone establish no ARM32 CPU measurement.

## Platform and format scope

MPC XL is the hardware used for the current trials. Earlier trials confirmed
buttons and linked movement; the same-value Link behavior has separate native
and desktop checks.

The user confirms that both meter bars work on the earlier installed meter
update and resume after about one minute of silence. All 535 plugin files were
verified before that MPC restart. This acceptance is separate from the new,
not-yet-installed neutral-latency build. Manual observations of peak markers,
independent clipping and touch protection remain unqualified. The temporary
test panel is absent from this package.

The earlier Studio native/skin record has **57 tests: 56 pass and one historical-binary
check is skipped**.
It checks the original materials, cache budget, control delivery, state and
meter bindings. Continuous native fill and peak position are firmware
transforms; exact whole-cell reference rasters do not prove their animation.
The native fixed-path preservation and direct-route captures above qualify
audio separately from firmware behavior. The bitmap cache contains
527 PNGs: 1,653,150 encoded bytes and 5,178,472 unique decoded RGBA bytes.

The earlier isolated ARM-host record identifies its older binary and remains
historical evidence. The new synthetic checks above identify the pending
neutral-latency binary; neither offline check qualifies the live meter display.

Native checks additionally exercise rapid uneven control delivery, programs,
legacy/current state recall, in-place processing, silence/resume, block/rate
changes and finite output. A preview or successful offline render does not
verify firmware touch, routing or liveness on every MPC model.

The earlier Studio macOS Apple Silicon VST3 record passes 200 exact adapter/native audio
cohorts over five sample rates, four block sizes and mono/stereo buses. These
checks also cover factory programs, edited-state recall, invalid-state rejection,
Link audio behavior, latency, silence tails and nonfinite input. Actual JUCE
editor tests check Link/Bypass toggles, mode lights, preset arrows and numeric
readouts.

That Studio exported VST3 also passes all five DSP Lab/Pedalboard host
tests and 94 check records, including 89 exact native comparisons. Its 81
static cohorts cover nine settings, three rates and three block sizes, with
further impulse, Link and mono checks. These compare complete float32 output
bytes without fitted gain or timing.
Saved-state replay is a separate same-host check with explicit callback delivery
and matching public reset behavior; see the [validation API](api/validation.md).
Program delivery and coupled controller feedback are tested with the host's
normal message loop rather than assuming immediate controller readbacks prove
processor delivery.

The Studio bundle in that record was built separately from the native library and
keeps fixed 2,048-sample latency. Its bounded editor check requires a macOS GUI
session: the first sandboxed attempt aborted during AppKit application
registration; the unchanged suite passed with GUI access. This does not
establish compatibility with every desktop host.
Other operating systems and architectures remain unqualified. Use the
[build guide](BUILD.md) for the current desktop build procedure and the
[installation guide](INSTALL.md) for available formats. MPC results do not
establish compatibility with every VST3 host or operating system.

## Mono and stereo layouts

The current channel-layout update passes 440 focused checks across fourteen
builds/runs, including exact stereo preservation and mono-to-stereo reprepare.
Studio, common rolling and guided VST3 builds each pass their full compiled
adapter suite. The exported bundles also pass 63 actual-host routing captures
and 252 checks across mono and stereo wet, dry and Bypass paths.

VST3 mono buses execute one audible processing lane. Stereo buses preserve
their separate channels; the native MPC SDK insert remains stereo. These checks
do not establish a CPU percentage, callback deadline or fix for audible pulsing.
See the [layout verification report](../evidence/mono/REPORT.md) for source
identities, the corrected guided lifecycle defect, retained failed attempts and
cleanup. These builds have not been installed by this validation run.

## Evidence for contributors

- [Neutral latency policies and current build verification](../evidence/neutral-latency/verification.json)
- [Earlier accepted controls, meters and installation verification](../evidence/visible-controls/verification.json)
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
