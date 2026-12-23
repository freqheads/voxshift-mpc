# Shared runtime DSP

VoxShift uses one processing engine for MPC and VST3. Plugin composition and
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

The [engine API](api/engine.md) documents controls, lifecycle and buffer rules.
The [DSP Lab runtime reference](https://github.com/freqheads/dsp-lab/blob/182cac4bebd4c2fe28714a711bcf00e8f22f0a88/docs/RUNTIME_DSP.md)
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

## Real-time behavior

Each instance processes on the host's audio thread. Its left/right spectral
work is sequential. Thread-safe parameter access does not create DSP workers;
shared runtime blocks execute on their calling thread. Keep allocation, file
I/O, locks and logging outside audio processing. The original shifted engine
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
