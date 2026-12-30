# Shared runtime DSP

Normal Studio builds use one processing engine for MPC and VST3. Plugin composition and
sound controls live in `plugins/VoxShift/src/VoiceEngine.h`; low-level reusable
blocks come from the pinned [FreqHeads DSP Lab](DSP_LAB.md) headers.

## Processing boundaries

| Mechanism | Shared block | VoxShift policy |
| --- | --- | --- |
| Forward/inverse transforms | `dsp_lab::runtime::Radix2FFT<2048, float>` | Fixed 2,048-sample window, 256-sample hop, local windowing and overlap/add. |
| Control smoothing | `smooth` | Float delta smoothing at the existing per-sample or per-hop cadence. |
| Saturation | `rationalDrive` | Local asymmetric transfer settings and input sanitation. |
| DC rejection | `dcBlock` | Local 10 Hz pole and channel history. |
| Dry alignment | `exchangeDelay` | Separate channel rings and 2,048-sample alignment. |
| Optional rolling pitch analysis | `RollingYin`, `NeumaierRollingYin`, experimental `BlockedRollingYin8`, `FirF64`, `biquadTransposed`, `DelayLine<double>` | Guard and rolling profiles own their analysis coefficients, cadence, trust/novelty policy and evidence clocks. |

The [engine API](api/engine.md) documents controls, lifecycle and buffer rules.
The [DSP Lab runtime reference](https://github.com/freqheads/dsp-lab/blob/58b0d3df78611089b80d910fad3a3295360c69d2/docs/RUNTIME_DSP.md)
describes each shared block's arithmetic, ownership and preconditions.

## Mono processing

Host channel count is VoxShift composition policy, selected during preparation.
Mono runs one spectral/model/output lane; stereo runs two. The experimental
paired rolling transform remains a two-channel optimization, so mono uses the
existing ordinary transform. No shared FFT, filter, smoothing or interpolation
implementation is copied or replaced for mono.

The optional Power9 source cache keeps its existing two SIMD lanes. Mono passes
the same certified history owner in both read-only slots and consumes lane 0.
DSP Lab permits duplicate concurrent const borrows; normal owner/epoch/session
validation remains active. This broadcasts one mono history and does not write
or synthesize a second audio channel. It requires no shared API or pin change.
The same mechanism is tested through actual cache-session and consumer output
checks. One processing lane does not imply a measured 50% whole-plugin CPU gain.

The guided composition prepares and resets all three retained engine owners
even in mono, preserving synchronized reset epochs across layout changes. Only
the common engine processes mono frames; the two stereo lanes remain idle.
This does not establish reduced allocation or setup cost.

Layouts and source APIs are documented in [renderer selection](api/renderers.md)
and the [engine guide](api/engine.md).

Both current requirements select DSP Lab commit
`58b0d3df78611089b80d910fad3a3295360c69d2` (`1.2.0.dev36`). Its heap-staged
interpolation coefficient-bank and source-cache preparation supports safe setup
of the Live engine without placing those temporaries on the device stack. Engine construction and
preparation stay outside processing; Live switches reset a prepared owner.
The current same-platform pin-preservation check matches all three Studio
formant profiles under production and disabled contraction: 4,320,040 output
bytes per profile and FP policy. Adaptive routing, sound and deadline qualification remain
separate.

The preceding `a78841f89c93baeea496ae19b5ce8a5354c995ee` pin preserved the
paired-FFT's mirror indices with masks in place of four integer remainders.
The [Opt40 report](ROLLING_OPT40.md) separates its exact kernel and complete
consumer checks from the failed standalone ARM callback gate. The optional
[blocked tracker](BLOCKED_PITCH_BACKEND.md) uses a distinct shared class and
VoxShift selector 6. Its grouped sums intentionally change rounding; it does
not shorten history or estimate clocks. Shared kernel, package, installation
and native member checks pass their declared scope. Complete signal, format,
MPC callback, response and listening acceptance remain separate. Dev36 skips
redundant lag work only after the complete physical tracker history is exactly
zero, while keeping clocks and ordinary publications. Its optional estimate
grids deliberately change publication times. The separate bounded-worker API
owns fixed-capacity transport and explicit suspended lifecycle; VoxShift still
owns sample epochs, result expiry, resets and rendering. No worker is enabled
by upgrading this pin.

The preceding `3ef60db` pin added optional thread/CPU identity queries, worker-side
Linux scheduling snapshots and fixed-session profiling metadata. These are
used only by the separately enabled [native callback diagnostic](ROLLING_HOST38.md).
Its `8ab2dd6` audio kernels were unchanged. The current pin includes the Opt40
mirror-index change; neither Prepared37 kernel variant is included, and ordinary
builds enable no profiling.

Dev30 introduced the optional [four-lag replay](INTERLEAVED_PITCH_REPLAY.md),
selected by pitch selector 5. That API remains available with backend values
0–4, existing three-argument types and ordinary defaults preserved. Its
historical qualification keeps its original immutable pin and failed CPU result.

The original dev29 integration used
`a565afbbbfeeaeebe193451c12f1a19dc6deb69a`. Its explicit
[pitch selector 4](TWOSUM_PITCH_BACKEND.md) composes shared separate-storage
TwoSum with deferred8 updates and deferred8 startup. Selector 0 and ordinary
Studio remain the defaults; selectors 0–3 retain their existing policies.
VoxShift's capture/target helper contracts and acceptance remain local. See the
[cycle-envelope API](api/cycle-envelope.md) and
[current backend composition](ROLLING100_PITCH_BACKENDS073.md#current-published-composition-dev29).
That source-bound macOS shared validation records 233 Python tests (three
optional external-header skips), 65 CMake tests, 77 native example invocations
and fresh wheel/sdist checks. See the [shared validation receipt](https://github.com/freqheads/dsp-lab/blob/a565afbbbfeeaeebe193451c12f1a19dc6deb69a/docs/validation/neumaier-soa-twosum29-validation.json).
Consumer correctness and final Studio native/VST3 compatibility also passed
their declared local scopes. All 60 native synthetic preflights and five
maintained compile tests now pass; the [archived report](../evidence/twosum-pitch/REPORT.md)
and [independent audit](../evidence/twosum-pitch/native-review/native-audit.json)
retain the 20 quality cases, 12 stereo pitch gates, 20 exact reference bridges
and 137,400 untimed callback rows. All 60 MPC preflights and the separate
54-case local vocal preservation cohort also pass. The full27 rolling VST3
passes its adapter and six-method actual-host scope. The MPC callback screen
retained one cold 3.921559 ms wall / 3.914750 ms CPU miss after fourteen cases,
leaving six untimed; complete CPU/deadline admission remains false. Broader
response/listening and natural pitch/formant accuracy remain separate. Those scopes are separated in the
[selector guide](TWOSUM_PITCH_BACKEND.md#validation-scope).

The checked finite and per-size prepared-plan FFT additions from dev28 were
removed after failed qualification. Their original
[`6fd999b8fa89183fc27d8815918e4b2e60a3b5ca` API](https://github.com/freqheads/dsp-lab/blob/6fd999b8fa89183fc27d8815918e4b2e60a3b5ca/docs/RUNTIME_DSP.md),
[consumer trial policy](RENDER_FFT_POLICIES.md) and
[rejected render trials](../evidence/render-fft-runs/REPORT.md) remain historical
records. Native/MPC preflights passed for those trials, but cold callback timing
and shared GCC default-contraction checks failed. They are absent from the
current shared API and are not admitted for a default upgrade. Historical
studies below retain their original pin, environment and measurement scope.

The [startup batching study](../evidence/rolling-startup/REPORT.md) keeps the
original 80 Hz–10 kHz detector and confirmed 110 Hz rendering gate. The proposed
[70 Hz–15 kHz detector-only band](../evidence/pitch-analysis-band/REPORT.md)
increased observed cold deadline misses and remains rejected. Neither filter
acts on the audible signal. Startup batching changes the schedule of lag work,
with unchanged readiness, history and publication cadence. Its simplest tested
composition had two misses; the full composition had one across eleven timed
cases, with nine cases left untimed by the prospective stop rule. All cold
callbacks remain in the result; no default promotion follows from these runs.

The [bounded-magnitude follow-up](../evidence/bounded-magnitude/REPORT.md)
passed all twenty output-quality cases but retained two cold callback misses
on its first timed case. Nineteen cases remained untimed. Its optional Natural
measurements use the shared bounded hypotenuse API, with literal library
fallback outside the declared domain and explicit rounding/environment rules.

The current pin also traverses the cache's existing checked history spans in
contiguous runs. Tap, channel, conversion and FMA order, ownership checks,
layout and publication remain unchanged. The complete public runtime matrix
passes all nine comparisons under both production and disabled contraction.
On the MPC, all twenty candidate outputs and controls exactly matched the
previous candidate, but the first complete callback screen still stopped on
one cold miss after twelve timed cases; eight cases remained untimed. Numerical
preservation and zero measured-cohort misses do not remove that cold failure.

## Build dependency

The opt-in [four-lag replay integration](INTERLEAVED_PITCH_REPLAY.md) uses
`VOXSHIFT_RESEARCH_PITCH_BACKEND=5` with common rolling/profile 3, paired real
FFT, cached read sessions and batched startup 1. Its shared backend 5 preserves
the existing TwoSum arithmetic and per-lag chronology, with separate storage
and no added members or audio queue. Contiguous AArch64 spans interleave two
independent vector chains; existing paths handle seams and frontier/tail lags.
The current API and tests preserve selectors 0–4 and reject unsupported
compositions. A complete callback measurement remains necessary before a CPU
or default-promotion claim.

The opt-in [deferred SoA TwoSum integration](TWOSUM_PITCH_BACKEND.md) uses
`VOXSHIFT_RESEARCH_PITCH_BACKEND=4`, profile 3, common rolling, paired real FFT,
cached read sessions and batched pitch startup 1. Its public renderer guard
rejects Studio and guided rolling. It changes only the selected paired lag
residual policy relative to selector 2 with the same deferred8/startup8
composition; filters, tracker configuration, controls, state, capture and
publication cadence remain unchanged. The shared request is ordinal 4, with
compiled arithmetic backend 2 on qualified AArch64 builds and scalar fallback
0 on other targets. This receipt does not prove per-lag SIMD execution or CPU
benefit.

The [experimental FFT pitch integration](FFT_PITCH_BACKEND.md)
appends consumer selector `VOXSHIFT_RESEARCH_PITCH_BACKEND=3`; selector 0 remains
the default and 0/1/2 bodies remain. Its API was introduced in shared dev27. The consumer requires
common rolling/profile 3 and Neumaier startup 0, and rejects legacy negative
repair. Its setup owner derives rate geometry through the shared helper and
retains double analysis. The [frozen trial policy](validation/fft-pitch-trial-policy.json)
sets diagnostic uncertified-curve use and explicit algorithm/work guards,
including 16384 literal pairs/query at W704 and `ceil(16384*W/704)` elsewhere.
Those values do not change frozen consumer quality gates. The frozen dev27 trial
used its published pin with all 59 installed headers verified. The
native/ARM SDK builds, lifecycle checks and native/MPC full-output preflights
passed. Backend3 hardware timing failed with three cold misses
(maximum 8.285034 ms) after two timed cases; 18 cases remain untimed. Default
profiles are unchanged. See the [complete failed trial](../evidence/fft-pitch-runs/REPORT.md)
for raw-miss excerpts, quality receipts and remaining untimed cases.

Both requirements files select the same immutable DSP Lab commit. Build tools
obtain the include directory from that installed package, or CMake resolves
`DSPLab::runtime` through an explicit native package. There is no fallback to a
sibling checkout or a copied runtime. Compiled plugins embed the C++ code and
need no Python or DSP Lab installation on the MPC or in a DAW.

Rebuild after changing the pin. Keep production floating-point flags, precision,
contraction, denormal behavior and normalization unchanged. A mathematically
equivalent rewrite can change rounding in a complete plugin.

## Renderer selection

[`VoxShiftRenderer.h`](../plugins/VoxShift/src/VoxShiftRenderer.h) selects the
same build variant for both plugin formats. Normal builds contain fixed Studio
and common rolling engines, selected at runtime by Live. Live off is the default.
The explicit `rolling` build uses `RealtimeEngine`: one phase-safe mono
analysis reference with separate audible stereo models and output.
`rolling-independent` selects `GuidedStereoRealtimeEngine`, which adds local
trackers for independent left/right notes. It costs more compute and storage.
The selector adds no parameter, saved-state field or runtime quality menu.

See the [renderer API](api/renderers.md) for compile definitions, preparation,
metadata and unsupported common-source inputs. Common-source and independent
stereo checks are different declared objectives; an independent-note failure
must remain visible rather than becoming a common-source pass.

## Real-time behavior

Each instance processes on the host's audio thread. Its left/right spectral
work is sequential. Thread-safe parameter access does not create DSP workers;
shared runtime blocks execute on their calling thread. Keep allocation, file
I/O, locks and logging outside audio processing. The Studio shifted engine
retains 2,048 samples through Mix and Bypass with Live off. Live on selects
adaptive rolling with zero fixed output buffering in both formats, including
nonzero Pitch/Formant and tuning modes. Only the selected engine ticks; both
are prepared for the same rate/layout outside audio. The
[adapter selection policy](api/parameters.md#latency-policies) describes incoming
engine reset, direct timeline handoff and host notifications. Pitch acquisition,
transform response and physical monitoring latency remain separate.

Neutral frames skip only scratch and synthesis work that would be overwritten.
Tracking, phase/frequency history and overlap/add remain active for later
parameter changes. Qualified Clang builds use stage-invariant FFT indexing;
other compilers retain the original combined loop. The optional minimum-phase
research profile also retains its original full frame on non-Clang compilers.
These policies preserve numerical context without changing quality settings.

The [pitch guard study](PITCH_GUARD.md) is opt-in. Profile 0 retains the original
automatic correction and does no new analysis work. Profiles 1/2 prepare
dynamic tracker/filter storage outside processing, then update without
allocation. Their optional 80 Hz high-pass and 10 kHz low-pass affect analysis
only; disabling those two biquads leaves required anti-alias filtering intact.
None of these choices reduces the shifted audio path's 2,048-sample delay.

## Experimental rolling composition

The [rolling renderer](REALTIME_RENDERER.md), used by Live and by explicit
rolling-only builds, is a different algorithm, not a smaller-window setting of
Studio. It uses these shared mechanisms:

| Mechanism | Shared block | VoxShift policy |
| --- | --- | --- |
| Rolling pitch | `RollingYin` / optional `NeumaierRollingYin` | 65–1,000 Hz search; adaptive window includes the configured low-note period floor. At 44.1 kHz the current composition uses 704 comparison samples and a 29-sample estimate cadence, with 678 as the maximum search lag plus interpolation lag 679. |
| Analysis shaping | `biquadTransposed` | 80 Hz high-pass and 10 kHz low-pass on mono analysis only; audible input stays full-band. |
| Past samples | `DelayLine<double>` | Prepared history bounds cover completed waveform cycles and all sinc taps. |
| Interpolation | `WindowedSincReader<double,64,1024>` | Prepared cutoff 1, linear phase-table interpolation; checked real past support and cyclic phase-table reads. |
| Cycle spectrum | `Radix2FFT<2048,double>`, `PreparedRadix2FFT<8192,double>` | Historical R4 fixed phase tables or the selected natural profile's source-adaptive phase tables; common spectral scale and no STFT audio queue. |
| Optional source-line envelope | `UniformNaturalCubicSpline<Capacity,double>` | Log amplitudes at significant source lines, R4 log-linear fill for missing integer positions, exact retained knots and constant endpoint tails. See the [profile and actual-engine results](ROLLING100_NATURAL_ENVELOPE.md). |
| Controls/output | `smooth`, `rationalDrive`, `dcBlock` | Local double precision, cadence, coefficients and current-frame Drive/Mix/Gain/Bypass composition. |

The envelope/carrier mapping, generation transitions and full-band unshifted
innovation remain VoxShift policy. It does not use the shared LPC helpers added
during the earlier source/filter study. The immutable package provides both
those helpers and the sinc reader without requiring copied headers.

Canonical rolling now requires confirmed selected fundamental evidence of at
least 110 Hz before rendering; the tracker retains its 65–1,000 Hz search. The
fallback uses current full-band samples and the existing downstream controls.
Its correction release reuses shared `smooth<double, SmoothingForm::delta,
Settle::absoluteTolerance>` with the existing per-sample 1 ms coefficient and
`1e-9` tolerance, reaching an exact dry endpoint before table reads stop.
The threshold/topology stay local; shared headers and the immutable pin are
unchanged. See [routing and qualification](ROLLING_110HZ_ROUTING.md).

The [follow-on latency study](ROLLING_LATENCY_ROUND2.md) adds an optional
caller for `NeumaierRollingYin::applyNegativeDifferencePolicy`. Its default is
disabled. The shared method stages literal current-window repairs for finite
negative lag differences; VoxShift supplies fixed scratch, a per-application
pair-work budget and the adaptive tracker eligibility guard. It retains the
same estimate clock and does not shorten analysis history. Suspended getters
expose detached counters without changing the native observer schema.

The same pin includes `PreparedFloatDeltaSincReader`, a separate opt-in owner
with setup-prepared float coefficient differences. Its lifetime requires
round-to-nearest and its setup can change floating-point exception timing.
Availability in the shared package does not qualify either API's complete
consumer sound, response or callback cost. Ordinary rolling and Studio builds
retain their existing selections until an explicit build policy opts in.

Both selected rolling compositions physically omit output rings and report zero queued samples. This
does not remove source/model age or prove universal sub-2 ms transformed output.
Natural-vocal quality and unvoiced Formant processing are not qualified. Keep
Studio's preservation oracle and the experimental qualification reports
separate; do not apply Studio equality claims to this behavior-changing path.
Earlier MPC callback cohorts retain their deadline failures; the selector-4
[screen](../evidence/twosum-pitch/REPORT.md) also retained one cold miss and six
untimed cases. Native/VST3
compatibility and exact preservation of earlier rolling vocal output do not
qualify CPU headroom, cold transformed response or listening. See
[validation status](VALIDATION.md#experimental-rolling-builds).

## Optional common-rolling runtime profiles

The explicit mappings in
[`runtime-policies.json`](../plugins/VoxShift/runtime-policies.json) compose
maintained shared blocks. They add no audio control, parameter ID or state field.
See [`VoxShiftRuntimePolicy.h`](../plugins/VoxShift/src/VoxShiftRuntimePolicy.h)
for the exact template arguments and [build selection](api/renderers.md).

| Runtime profile | Shared mechanisms and precision |
| --- | --- |
| `strict` /0 | Original rolling tracker, double history and original interpolation arithmetic. |
| `eager` /1 | `NeumaierRollingYin` with eager updates; certified float32 raw history and float-stored sinc tables with explicit mixed arithmetic. |
| `deferred8` /2 | The same history/reader composition, carrying at most seven chronological lag updates before a flush at eight or the next original estimate. |
| `cached-double` /3 | Deferred tracker plus degree-nine `CachedChebyshevHistory` using double FMA basis/evaluation policy. |
| `cached-float` /4 | The same cache composition with float32 FMA basis storage/arithmetic; a measured memory tradeoff, with retained CPU regression. |

Raw history remains the sole sample owner. Cached FIR bases are derived data,
prepared and updated under the shared owner/epoch contract. A missing, invalid,
stale or unsupported cache read uses the complete original reader; it does not
change coordinates, capture interval, source-table size or model geometry.
Rolling differences, energies, model and phase state retain their declared
double precision. ARM backends are selected through the explicit shared policies;
portable semantic fallbacks still need their own complete-consumer qualification.

`paired-double` adds `PairedRealFFT<8192,double>` with caller-owned workspace and
prepared plans. Two real channels share a complex transform; the source-adaptive
N and original common2048 coefficient scale stay unchanged. The local magnitude
ratio limit is2^24, exact zero channels have explicit handling, and rejected
inputs use the full original transform route. `paired-session` also borrows one
cache read session per capture and validates its complete owner/mutation epoch
before any FFT or model publication; failure falls back for the whole prefill.
These choices are bounded numerical optimizations, not universal bit-exact
kernel identities.

The optional prepared binary-coordinate and certified-periodic mechanisms keep
explicit arithmetic/range/ownership guards and complete fallbacks. Their measured
CPU regressions are retained; binary coordinates and periodic certification are
disabled in the preferred measured composition. The named `paired-periodic`
build exists for reproducibility and adds no numeric profile5.

Prepare tables, caches and history capacity outside processing. Serialize
prepare/reset/processing and retain each large owner outside the callback stack;
borrowed sessions cannot outlive or race their owners. Processing adds no new
audio queue or allocation. Fixed queue, capture refresh, pitch acquisition,
transformed response and callback compute remain distinct. The
[qualification report](THROUGHPUT100_STATUS.md) records source-bound numerical,
format, callback and response outcomes; no profile promotes itself to default.

## Validate a change

The [Opt40 synchronous study](ROLLING_OPT40.md) independently qualifies shared
paired-FFT mirror indexing and optional per-candidate agreement-value reuse.
Its complete native preservation results and exact ARM output do not establish
callback deadlines: all three standalone ARM roles fail that gate.
The agreement macro remains disabled by default and Studio remains ordinary.

Run the [build and developer checks](BUILD.md), then the existing frozen source
oracle with both production and alternate contraction policies:

```sh
python tests/runtime_reuse.py --component fft --output measurements/runtime-fft.json
python tests/runtime_reuse.py --output measurements/runtime-audio.json
python tests/runtime_reuse.py --fp-contract off --output measurements/runtime-audio-off.json
```

The [public current-source runtime matrix](THROUGHPUT_RUNTIME_CHECK.md) also
runs from a clean checkout and the installed full pin, without campaign files or
private recordings. It checks default selection and explicit rolling runtime
compositions, including reset/automation/tails/stereo, with actual binary and
compiler dependency provenance. It complements the frozen extraction oracle.

Keep the frozen reference commit available in a shallow checkout; the adapter's
`--help` lists its compiler and reference options. Exact comparisons retain the
original inputs and complete output streams. Add actual format/state/control
checks when changing an adapter; a core check alone does not validate host
parameter delivery. Distinguish native builds, VST3 hosting, MPC hardware,
callback CPU and listening acceptance.

See [validation](VALIDATION.md), [development](DEVELOPMENT.md), and the
[research archive](../research/README.md) for the scope of retained evidence.
