# Streaming renderer and historical experiment

Normal builds now select the maintained `RealtimeEngine` with Live on; Live off
uses fixed Studio processing. See [runtime engine selection](api/renderers.md#runtime-live-selection)
for that wrapper contract. This page retains the earlier R4 experiment and its
failed sound/response gates. Runtime availability does not retroactively qualify
those measurements or establish zero callback misses.

R4 removes the fixed audio queue from an experimental pitch/formant renderer.
It is **not the default or installed processor**, and it is not qualified as a
full-quality replacement. The production Studio engine retains its documented
2,048-sample shifted path.

Zero queued samples is narrower than a sub-2 ms sound-quality claim. In the
48 kHz paired-input test, the changed periodic component first responded after
90–125 samples (1.88–2.60 ms) at Pitch −12. Initial note acquisition and model
adaptation can take longer. Natural-vocal pitch estimates also have substantial
coverage and stability flags at extreme settings. These results do not support
a universal sub-2 ms claim.

## Current rolling development

Current canonical rolling builds gate processing on confirmed estimated
fundamentals at or above 110 Hz. Lower notes, startup and uncertainty use
current-sample full-band audio; the prior correction releases smoothly, without
a new queue or buffered fallback. The full 65–1,000 Hz analysis search remains.
See [the 110 Hz route, API and validation](ROLLING_110HZ_ROUTING.md) for exact
semantics and retained boundary-estimation limits. The frozen R4 results below
do not qualify this behavior change.

The ongoing rolling campaign extends this experiment; the R4 results below
remain historical evidence for their exact source and settings. Newer settings
are not qualified by those earlier results. Live off still selects Studio by
default; the current adaptive Live mode is not the frozen R4 binary.

Optional adaptive pitch analysis publishes provisional crossing evidence
separately from confirmed estimates, with a stable stereo reference that avoids
midpoint cancellation. Optional adaptive cycle sizes address a reproduced
high-rate source-aliasing case. Neither proves correct transformed response or
octave certainty. Adaptive tables also increase the engine's bounded storage to
about 2.74 MB, including the fixed-size mode.

The combined 63-case development grid passes steady-note pitch checks but
retains amplitude-modulation, envelope and level failures. Paired input-feature
tests have not confirmed sustained transformed-band recognition under 5 ms.
This recognition policy has calibration and interpretation limits; it is not an
exact measurement of audible latency. A later controlled phase-policy trial
fixes its amplitude-modulation pitch/leakage cases by retaining source origins.
The full source-origin grid has 90 passing calibrated pitch windows, no failures
and 36 dynamic-observer inconclusive windows. Its R4 envelope passes 34 formant
cases, fails one and leaves one ideal-unqualified; all 12 leakage cases pass.
Raw output peaks reach 4.58 FS. These results support further development, not
production or a universal zero-latency quality claim.

| Development task | API and evidence |
| --- | --- |
| Configure a native research build and inspect actual settings | [Native setup and observer versions](ROLLING100_NATIVE_SETTINGS.md) |
| Understand provisional estimates and stereo reference | [Adaptive analysis](ROLLING100_ADAPTIVE_ANALYSIS.md) |
| Select fixed or adaptive source-cycle transforms | [Cycle transform API](ROLLING100_ADAPTIVE_CYCLE_TRANSFORMS.md) |
| Review phase experiments and retained failures | [Source-phase policy](ROLLING100_SOURCE_PHASE.md) |
| Assess actual combined-candidate output | [Pitch/formant grid](ROLLING100_CANDIDATE_GRID.md) and [independent output pitch](ROLLING100_OUTPUT_PITCH.md) |
| Inspect the simpler source-origin candidate and remaining envelope error | [Phase-policy diagnosis](ROLLING100_AM_ENVELOPE_DIAGNOSIS.md) and [source-origin grid](ROLLING100_SOURCE_ORIGINS_GRID.md) |
| Distinguish transport from transformed feature response | [Paired feature study](ROLLING100_FEATURE_RESPONSE.md) |
| Review unvoiced processing and cutoff transients | [U5 study](INNOVATION_FORMANT_U5_STUDY.md) and [F2 cutoff diagnosis](ROLLING100_F2_CUTOFF.md) |
| Prepare local vocal development and reserved validation | [Vocal partitions](ROLLING100_VOCAL_PARTITIONS.md) |

## Processing model

`vox::RealtimeEngine` in
[`LowLatencyVoiceEngine.h`](../plugins/VoxShift/src/LowLatencyVoiceEngine.h)
combines a rolling pitch tracker, past-cycle spectral model and current
innovation. The current source uses a 70 Hz high-pass and a low-pass at
`min(15000 Hz, sampleRate × 0.475)` for pitch detection. The tracker still
searches 65–1,000 Hz. Raw cycle capture, current innovation and audible output
retain the complete input bandwidth. A mono layout uses one filtered analysis
feed. Stereo reference channels each retain their own high-pass and low-pass
section. The filter revision changes coefficients without adding a filter
stage or output queue.

Archived R4 and adaptive-analysis measurements used 80 Hz / 10 kHz analysis
filters. Their source identities, settings, results and failures remain
historical evidence; the new band does not retroactively qualify those runs
or establish CPU/deadline, pitch-quality or hardware performance.

Completed past waveform cycles are read using DSP Lab's checked windowed-sinc
reader and represented by a 2,048-point phase table. This FFT models a waveform
cycle; it does not queue 2,048 live audio samples. Source and target generations
share phase origins and bounded blends. For harmonic index `h`, pitch ratio `P`
and formant ratio `F`, the target law is `C′h = (Ch / E(h)) × E(hP/F)`. VoxShift
owns envelope interpolation and its −60 dB significant-carrier threshold.

The current innovation is the input minus the predicted periodic source. It is
full-band and currently **unshifted**; unvoiced Formant processing is unfinished.
Periodic, innovation and dry samples feed Drive/Mix/Output/Bypass immediately.
R4 physically removes R3's three 64-sample output rings. It has no Studio audio
fallback, final limiter or output normalization.

Past-cycle age, initial pitch acquisition, parameter smoothing, control-table
cadence and changed-material response remain real delays in model information.
An immediate innovation response cannot demonstrate correctly shifted output.
Host buffers, converters and physical monitoring delay require separate tests.

Generic tracking, FFT, interpolation, filters, delay storage, smoothing and
measurement infrastructure belong to [DSP Lab](DSP_LAB.md). VoxShift owns their
composition, coefficients, model policy, controls and acceptance criteria. LPC
helpers added during earlier revisions remain shared, but R4 does not use an
LPC model.

## Build a local native candidate

Install the immutable pinned tools from the [build guide](BUILD.md), then use a
fresh local output directory:

```sh
python comparison/realtime_native.py \
  --output measurements/realtime-native-001
```

The generator freezes the source and selects `RealtimeEngine` in a generated
copy of the canonical native wrapper. The original 13 parameter IDs and
appended Live field, programs, state and meter bindings retain their schema.
This single-engine build does not provide the normal runtime Live selection.
Standard native latency
readback reports the engine's actual zero-sample output queue. The older native
extension that enumerates only 0/2,048-sample policies is not advertised by the
experimental library. The command does not install or restart anything.

For shared-code development only, `--development-runtime` explicitly permits an
editable package and records that limitation. Final checks require a published
immutable dependency. Builds record shared-header hashes and reject a header
change during compilation. Archived source is evidence, never an include fallback.

## Source API and observations

The header requires C++17 and the installed DSP Lab include directory. Use the
same finite control units and linked-offset semantics as the
[production engine](api/engine.md#controls). Prepare before tick or reset.

| API | Contract |
| --- | --- |
| `void prepare(float sampleRate, const RealtimeSettings& settings = {}, unsigned channels = 2)` | Setup only; validates and copies experimental policy, prepares histories, tracker and scratch. Channels must be 1 or 2; invalid counts throw before changing setup. Supply a finite rate matching the audio, 8,000–192,000 Hz. Allocates and resets. See the linked settings guides for units and bounds. |
| `unsigned processingChannels() const noexcept` | Configured processing-lane count; query while processing is suspended. |
| `void reset(const Controls& = Controls{}) noexcept` | Clear histories/model/clocks and initialize controls; retain storage. Serialize with processing. |
| `void tick(float, float, float&, float&, const Controls&) noexcept` | Consume/write one chronological frame. One-channel setup consumes only left and copies the result to both outputs; two-channel setup preserves separate channels. Inputs sanitize nonfinite values to zero and bound finite audio to ±8. Output references must be writable. |
| `int latencySamples() const noexcept` | Returns zero, the explicit audio-output queue length. Does not measure transformed-feature response. |
| `RealtimeObservation observation() const noexcept` | Value snapshot of model ages, counters, pitch/confidence and table generations; serialize with processing. Ages use input sample clocks, frequencies Hz, ratios unitless. |
| `RealtimeSettings settings() const noexcept` | Value copy of the actual prepared setup policy. Query while processing is suspended; editing the copy does not change the engine. |
| `RealtimeRenderRoute renderRoute() const noexcept` | Value snapshot of the threshold in Hz, selected evidence, confirmation/eligibility and correction envelope. See [field units and lifecycle](ROLLING_110HZ_ROUTING.md#source-api). Serialize with processing. |
| `RealtimeStems stems() const noexcept` | Last frame's periodic, innovation, wet, dry and final samples. Mono copies audible right scalars from left. Wet precedes Drive/Mix/Output/Bypass; periodic plus innovation reconstructs wet to the recorded Float arithmetic. |

All controls must be finite and valid. The source API is experimental and has
no concurrent-reader guarantee. Each instance has one serialized processing
owner. Tick/reset allocate no C++ storage; processing performs no I/O or locks.
Construct and prepare its large state outside the audio callback. No worker
thread or automatic multicore scheduling is provided.

Generated candidates expose private `voxshift_realtime_observer` JSON-v1.
`realtime_observation: true` in the native worker configuration requests this
scalar snapshot only at the existing suspended observation boundary. No JSON
formatting runs in audio processing. Model/filter/history counters describe the
implemented checks, not a general proof of sonic correctness.
An explicit version-2 native observer additionally exposes newer diagnostics
and copied runtime settings. Version 1 remains the default for compatibility;
its original scalar fields do not cover every newer failure counter. See the
[native observer API](ROLLING100_NATIVE_SETTINGS.md) before interpreting a
zero-counter result.

## Validation commands

The synthetic adapter freezes fixtures, source qualification, policy and code
identities before building and capturing the actual compiled engine:

```sh
python comparison/realtime_validation.py prepare \
  --output measurements/realtime-freeze-001 --latency-samples 0
python comparison/realtime_validation.py run \
  --freeze measurements/realtime-freeze-001/freeze.json \
  --output measurements/realtime-static-001 --include-timing
python tests/test_realtime_lifecycle.py \
  --output measurements/realtime-lifecycle-001 -v
```

Use fresh output directories. Lifecycle qualification is an explicit CLI run;
ordinary unittest discovery skips it. The separate older guard study retains
its original failing gates under its documented opt-in invocation.

The prospective v2 synthetic freeze requires an explicit expected output queue
(default zero, or 64 for historical engines), checks actual queue/stem readback
and enforces paired-prefix equality before interpreting results. The original
R4 v1 capture retained obsolete 64-sample policy labels; its engine/captures
actually report zero. That discrepancy is preserved in the evidence, not
retroactively repaired. The corrected adapter has focused contract tests; the
historical cohort has not been rerendered against it.

The native-vocal adapter is documented in
[validation APIs](api/validation.md#experimental-streaming-renderer). Vocal
validation and retained audio stay on the Mac. Do not copy recordings or
rendered vocals to the MPC. No private audio belongs in Git.

## R4 results and limits

The [retained scalar evidence](../evidence/realtime-renderer/README.md) includes
source/dependency identities and preserves the rejected R1/R2 results.

| Check | Result | Scope |
| --- | --- | --- |
| Static harmonic/sine P/F grid `{−12,0,+12}²` at 48 kHz | 9/9 pass | Frozen pitch, identifiable formant and original-grid leakage gates. One unidentifiable resonance was excluded by source calibration before candidate capture. |
| Paired changed-input first response | Full wet/output: 0 samples in 9/9; periodic at Pitch −12: 125/90/112 samples for Formant −12/0/+12 | Other nonneutral periodic settings: 0–1 sample; neutral periodic stem is zero. First difference does not establish correct transformation at that instant. |
| Lifecycle/allocation | Eight methods pass; 39 normal captures plus forced-allocation control | 8/44.1/48/96/192 kHz; neutral/Mix0/Bypass exact zero delay; partitions 1/37/128/511, in-place, reset/reprepare, isolation, sanitation and tails. |
| Actual native wrapper | Nine full outputs exactly equal R3 advanced by the removed 64 samples | 72,960 stereo frames per case; controls/13 IDs preserved. Actual Quantize/Robot frequency checks also pass. |
| VST3 | Studio and R4 build/adapter checks pass; R4 has 21 exact exported/native output comparisons | Studio stays default; actual Studio host checks retain their original gates. |
| ARM32/ARM64 | Cross-builds succeed | Not executed, timed or installed on MPC. |
| Natural vocal signal/host safety | 90/90 captures pass frozen checks across ten local clips | Finite output, controls, transport, meters, counters and tails; not sonic acceptance. |

The natural study contains 47 outputs exceeding ±1, with a maximum absolute
peak of **3.76872 FS (~+11.5 dBFS)**. No limiter or normalization concealed these
peaks. Adjacent-sample changes are retained as descriptive evidence rather than
a listening verdict.

An independent input-only selection qualified 449 channel-windows across all
ten recordings. Of 4,041 output window-settings, 3,144 produced voiced F0
estimates and **897 remained inconclusive/unvoiced**. Among voiced estimates,
median absolute error was 2.02 cents and p95 was 23.99 cents; these conditional
figures must stay paired with the missing coverage. At Pitch +12/Formant −12,
only **56/449** windows produced voiced estimates, all below 0.95 confidence.
Other extreme settings also show octave-scale discrepancies or Formant-related
F0 stability flags. Estimator ambiguity may contribute; listening has not
adjudicated them. This is not a natural pitch-quality pass.

Neutral output independently matches input times the actual accepted Float
gain with zero alignment. Its apparent small primary-proxy discrepancy comes
from using different YIN search ranges; a matched-range diagnostic resolves all
449 windows. That diagnostic does not remove the nonneutral flags.

Unvoiced Formant behavior, natural sound quality, note transitions, listening,
and actual MPC CPU/deadlines remain unqualified. Keep this renderer opt-in;
zero fixed buffering alone is insufficient for promotion or a latency promise.

Review also identified a failure-path robustness gap: a rejected target-table
retune can leave partially updated table data marked valid with old metadata.
No retune/model failures occurred in the measured cohort. Fix and inject that
failure in a separately versioned revision before promotion; R4's frozen source
is retained unchanged.

Return to [development](DEVELOPMENT.md) or the [API guide](API.md).

## Experimental VST3 build

The desktop adapter accepts the frozen native candidate's generated
`native/project/src/VoxShift.cpp` through the optional CMake `FILEPATH`
`VOXSHIFT_PROCESSOR_SOURCE`. Empty selects the canonical Studio processor;
invalid explicit files fail configuration. The processor and its native test
oracle include the same selected file. This is a build-time experiment with no
runtime engine selector or automatic source fallback.

Use a fresh build directory and the same immutable DSP Lab environment as the
native candidate:

```sh
cmake -S desktop -B desktop/build-realtime \
  -DJUCE_DIR=/path/to/JUCE \
  -DPython3_EXECUTABLE="$PWD/.venv/bin/python" \
  -DVOXSHIFT_PROCESSOR_SOURCE="$PWD/measurements/realtime-native-001/native/project/src/VoxShift.cpp" \
  -DCMAKE_BUILD_TYPE=Release
cmake --build desktop/build-realtime --config Release \
  --target VoxShift_VST3 VoxShiftAdapterTests --parallel 2
ctest --test-dir desktop/build-realtime -C Release --output-on-failure
```

The VST3 reports its selected wrapper's actual latency after construction and
prepare. Studio remains 2,048 samples; R4 reports zero queued samples. A zero
metadata value does not measure changed-material response, model acquisition or
physical monitoring delay. If the native tail is unspecified, the desktop
adapter retains the previous conservative 2,048-sample estimate.

The default adapter suite retains all Studio-specific latency and legacy
internal-engine sound gates. An explicit candidate instead runs the generic
exact selected-native/adapter cohorts and common state/control/editor checks;
logs clearly identify the Studio-only internal-engine sound oracles as
inapplicable. Qualify the exported VST3 separately with DSP Lab's actual plugin
loader and the matching native library, keeping raw complete output, control
readbacks, reset policy and reported latency. Builds do not install either
format or qualify experimental sound, CPU deadlines, natural voices or MPC
hardware behavior.
