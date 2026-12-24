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
| Optional rolling pitch analysis | `RollingYin`, `FirF64`, `biquadTransposed`, `DelayLine<double>` | Guard and rolling profiles own their analysis coefficients, cadence, trust/novelty policy and evidence clocks. |

The [engine API](api/engine.md) documents controls, lifecycle and buffer rules.
The [DSP Lab runtime reference](https://github.com/freqheads/dsp-lab/blob/9f0ef1e3e25f8ff4f285fbb8b0792a1737a77644/docs/RUNTIME_DSP.md)
describes each shared block's arithmetic, ownership and preconditions.

## Build dependency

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
same source-level engine for both plugin formats. Normal builds select Studio.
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
retains 2,048 samples through Mix and Bypass. Native MPC can select the separate
immediate path only for genuinely neutral Transpose; VST3 remains fixed.
The [adapter latency policy](api/parameters.md#latency-policies) describes route
changes and host notifications. This does not provide zero-delay shifting at
nonzero Pitch or Formant settings.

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

The opt-in [rolling renderer](REALTIME_RENDERER.md) is a separate research engine,
not a smaller-window setting of Studio. It uses these shared mechanisms:

| Mechanism | Shared block | VoxShift policy |
| --- | --- | --- |
| Rolling pitch | `RollingYin` | 65–1,000 Hz search, rate-scaled 512-sample comparison window at 48 kHz, roughly 1,500 updates/second. |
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

Both selected rolling compositions physically omit output rings and report zero queued samples. This
does not remove source/model age or prove universal sub-2 ms transformed output.
Natural-vocal quality and unvoiced Formant processing are not qualified. Keep
Studio's preservation oracle and the experimental qualification reports
separate; do not apply Studio equality claims to this behavior-changing path.
Current MPC callback measurements still fail their deadline. Native/VST3
compatibility and exact preservation of earlier rolling vocal output do not
qualify CPU headroom, cold transformed response or listening. See
[validation status](VALIDATION.md#experimental-rolling-builds).

## Validate a change

Run the [build and developer checks](BUILD.md), then the existing frozen source
oracle with both production and alternate contraction policies:

```sh
python tests/runtime_reuse.py --component fft --output measurements/runtime-fft.json
python tests/runtime_reuse.py --output measurements/runtime-audio.json
python tests/runtime_reuse.py --fp-contract off --output measurements/runtime-audio-off.json
```

Keep the frozen reference commit available in a shallow checkout; the adapter's
`--help` lists its compiler and reference options. Exact comparisons retain the
original inputs and complete output streams. Add actual format/state/control
checks when changing an adapter; a core check alone does not validate host
parameter delivery. Distinguish native builds, VST3 hosting, MPC hardware,
callback CPU and listening acceptance.

See [validation](VALIDATION.md), [development](DEVELOPMENT.md), and the
[research archive](../research/README.md) for the scope of retained evidence.
