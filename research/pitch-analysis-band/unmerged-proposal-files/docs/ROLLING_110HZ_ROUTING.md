# Rolling processing above 110 Hz

Explicit rolling builds now apply pitch/formant processing when the selected,
confirmed vocal fundamental estimate is **at least 110 Hz**. During startup,
lower notes and uncertain estimates, audio uses the current input sample with
the existing Drive, Mix, Output and Bypass behavior. The audible bandwidth stays
full range. This is a whole-voice eligibility decision, not a 110 Hz crossover
or a high-pass filter on the sound.

Studio remains the ordinary build default. This routing change builds on the
completed throughput campaign. Publishing the source does not install a plugin
or qualify rolling as the production default.

## Signal path and timing

The tracker continues searching **65–1,000 Hz**, using the
[70 Hz / 15 kHz detector-only filters](PITCH_ANALYSIS_BAND.md). Keeping the lower search range matters: raising its
minimum to 110 Hz could make a lower fundamental appear to be a higher harmonic.
Provisional crossing evidence alone never opens this route.

Once a confirmed estimate is eligible and a usable waveform model exists, the
engine blends its periodic correction into the full-band current input. If
eligibility is lost, the correction releases toward zero with the existing
1 ms exponential time constant. DSP Lab's explicit absolute-tolerance settling
policy reaches an exact dry endpoint. This is a smoothing time constant, not a
1 ms completion promise: the tested release is below 1% after 5 ms and exactly
dry within 25 ms of withdrawing eligibility.

Ineligible frames do not capture cycle models or retune target tables. Old
tables are read only for the short release. Input histories, the interpolation
cache and pitch analysis stay warm, so re-entry does not require a cold cache
or discard lower-frequency evidence. Normal downstream controls still apply;
for example, Drive can remain audible on a low note, and Bypass retains its
existing unity dry behavior.

There is **no fixed output queue and no automatic buffered fallback**. A cold
impulse appears in the same output frame. Pitch acquisition, detecting a note
change, waveform-model age, transformed response, callback execution and the
host's physical monitoring delay remain distinct. The dry onset can be
immediate while the transformed voice takes longer to become reliable. A new
low note may initially retain the previous confirmed estimate until analysis
recognizes the change.

The threshold applies to an **estimate**, so it cannot guarantee classification
of every true fundamental. Under the earlier 80 Hz / 10 kHz analysis filters,
a retained 109.5 Hz fixture with a 15 kHz component
produces approximately 110.16–110.23 Hz estimates and can become eligible. A
separate clean 109.5 Hz witness stays dry. Frequencies below the tracker's
65 Hz search range, natural-vocal accuracy, boundary chatter and listening
acceptance are not qualified by this synthetic routing check. No guard band or
hysteresis silently changes the inclusive 110 Hz rule.

## Source API

These experimental C++ interfaces are in
[`LowLatencyVoiceEngine.h`](../plugins/VoxShift/src/LowLatencyVoiceEngine.h).
They add no plugin parameter, preset field, saved-state field or native observer
ABI field. Existing parameter IDs and factory programs are unchanged.

| API | Contract |
| --- | --- |
| `RealtimeSettings::minimumRenderPitchHz` | Setup-only `double`, in Hz. Zero disables this new gate for historical core configurations. A positive value must be finite, within `[65,1000]`, and used with `adaptivePitchAnalysis=true`; invalid settings throw `std::invalid_argument` during `prepare`. Canonical `rollingSettings()` sets `110`. |
| `RealtimeEngine::renderRoute() const noexcept` | Returns a detached `RealtimeRenderRoute` value without allocation. Query at a suspended, serialized boundary; it is not a concurrent UI/host transport. Reset clears its evidence and wet weight. |
| `RealtimeRenderRoute::minimumPitchHz` | Copied prepared threshold, in Hz. |
| `evidenceHz` | Selected analysis/guidance frequency, in Hz; zero can indicate unavailable evidence. It is not the smoothed oscillator frequency or independent pitch truth. |
| `confirmed` | Selected evidence is ready and voiced, with confirmed evidence available, and is not provisional. |
| `eligible` | Gate disabled, or confirmed finite evidence within the inclusive threshold-to-1,000 Hz interval. A usable model is additionally required for wet correction. |
| `wetWeight` | Current periodic-correction envelope in `[0,1]`, before downstream Drive/Mix/Output/Bypass. |
| `active` | `wetWeight>0`, including the release after eligibility is lost. This does not assert an audible change when Mix or Bypass suppresses the effect. |

Preparation may allocate; tick/reset and these snapshots do not. Each engine
retains one serialized processing owner. In guided rolling, the synchronized
settings apply to the common reference and both rendering lanes. Read
`common().renderRoute()` and `lane(0/1).renderRoute()` separately; lane-local
evidence can override common guidance under the existing disagreement policy.

The release reuses the pinned DSP Lab
`smooth<double, SmoothingForm::delta, Settle::absoluteTolerance>` with a
per-sample coefficient `1-exp(-1/(0.001*sampleRate))` and tolerance `1e-9`.
VoxShift owns the eligibility decision, topology and threshold. No shared-code
copy, dependency upgrade, output ring or audio worker was added.

## Build and reproduce

Use the published DSP Lab pin from `requirements-build.txt` in the interpreter
running these commands. See [build setup](BUILD.md) and
[runtime composition](api/renderers.md). The tested native build uses explicit
common rolling with the `paired-session` composition:

```sh
python BUILD_VOXSHIFT.py --native --renderer rolling --runtime-profile paired-session
python tests/rolling110_gate.py --output /tmp/voxshift-gate-functional-001
python tests/rolling110_gate.py --runtime-profile strict --output /tmp/voxshift-gate-strict-001
python tests/rolling110_gate.py --fp-contract off --output /tmp/voxshift-gate-off-001
python tests/rolling110_gate.py --sanitize --output /tmp/voxshift-gate-sanitize-001
python tests/throughput_runtime.py --output /tmp/voxshift-gate-runtime-001
```

For the actual native SDK check on macOS, compile its thin SDK-host probe using
the installed shared include directory, then supply that executable and the
built library. Use fresh output directories:

```sh
DSP_INCLUDE="$(python -m dsp_lab cpp --include-dir)"
MAC_SDK="$(xcrun --show-sdk-path)"
c++ -std=c++17 -O2 -I "$DSP_INCLUDE" \
  -isystem "$MAC_SDK/usr/include/c++/v1" \
  -MD -MF /tmp/voxshift-gate-native-probe.d \
  tests/rolling110_native_probe.cpp -o /tmp/voxshift-gate-native-probe
python tests/rolling110_native.py \
  --plugin plugins/VoxShift/build/native/voxshift.dylib \
  --probe /tmp/voxshift-gate-native-probe \
  --control-contract fused --output /tmp/voxshift-gate-native-001
```

`--control-contract` declares the supplied SDK build's normalized-Float Output
arithmetic before capture. The tested Apple Silicon build contracts the
mapping; nominal 0 dB becomes +0.0000007152557 dB and Float gain
1.0000001192092896. The dry oracle requires exact current samples at that
source-derived accepted gain, with no fitted gain or tolerance. A build that
uses separate multiply/add needs `--control-contract separate`.

## Recorded scope

The results in this section were captured before the detector changed from
80 Hz / 10 kHz to 70 Hz / 15 kHz. Current-source filtering and routing checks
are described in [pitch-detection filtering](PITCH_ANALYSIS_BAND.md); the old
binary's timing and audio results remain bound to that original source.

[Scalar evidence](../evidence/rolling110/validation.json) identifies the source,
shared pin, probes, binaries, reports and retained failures. All inputs are
synthetic diagnostics. No private recordings were read or transferred.

| Check | Result and limit |
| --- | --- |
| Complete engine routing | Pass at 44.1/48 kHz with strict and paired-session compositions: inclusive estimated boundary, confirmed/provisional evidence, low/high notes, stereo, threshold crossings, startup, silence recovery and downstream controls. Actual guided lanes also pass low/high, coherent, antiphase and mixed-note route checks. |
| Allocation and partitioning | No tick/reset C++ allocation or free, with interception positive control. Complete emitted streams match when tick calls are grouped as 1 or 128; this grouping is separate from a native callback. |
| Arithmetic and memory checks | Default contraction, contraction off, and AddressSanitizer/UndefinedBehaviorSanitizer pass. |
| Existing public integration | All nine then-current-source runtime comparisons pass, including Studio selection and explicit rolling compositions. This is not the entire research quality matrix. |
| Actual native SDK library | All 17 cases pass: exact timed/untimed streams, actual zero reported queue, same-frame cold impulse, full-band low-note/noise fallback and independent stereo output-pitch observations. The tested shifted tones are within 0.564 cents of their expected steady F0; formant-envelope accuracy is not inferred from pure tones. |
| Mac native callback timing | The final run retains 36,648 complete 44.1 kHz/128-frame callbacks, including cold/warmup; maximum wall time 0.698 ms, zero misses against 2.902494 ms. Earlier runs and their raw timing rows also remain retained. This measures the Mac SDK library, not the MPC device/application or physical latency. |

The earlier parent MPC timing failures remain applicable to their original
ungated binaries. This revision has no new ARM/MPC execution, VST3-host capture,
natural-vocal study, listening acceptance or universal sub-5 ms transformed
response claim. Those gates remain required before production promotion.

Return to [validation](VALIDATION.md#experimental-rolling-builds),
[the source API](REALTIME_RENDERER.md#source-api-and-observations) or
[documentation](README.md).
