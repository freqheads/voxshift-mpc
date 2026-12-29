# Fractional-period pure-tone nulls

These eighty fixtures were prepared before candidate qualification. They are
not part of the seven-case/42-capture Adaptive73 diagnostic plan; the original
grid record preserves that source-only preparation status. They were later
executed in the separate [Adaptive74 rejection screen](../../evidence/adaptive74/REPORT.md).
Its results retain the false-subharmonic failures. The original in-memory
fixture checks alone are not DSP evidence.

The purpose is to expose false lower-fundamental choices caused by sample-grid
geometry. A pure sinusoid with period `T` is also periodic at integer multiples
of `T`; a smaller residual near `k*T` does not establish a lower F0. Every case
therefore retains the physical pure-tone truth `Fs / (n + phi)` and never uses
`F0/k` as its expected answer.

| Family | Geometry | Rates | Initial phases | Cases |
| --- | --- | --- | --- | ---: |
| Main null grid | `n=80`; `phi=0, 1/2, 1/3, 1/4, 1/5, 1/6, 1/7, 1/8, 3/8` | 44.1/48 kHz | 0, 0.17, 0.37, 0.73 cycles | 72 |
| Quarter-period witness | `n=110`, `phi=1/4` | 44.1/48 kHz | Same four phases | 8 |

For the main grid all longer candidate periods `2*T` through `8*T` remain
inside the 65–1,000 Hz search. The quarter-period witness includes the named
pure400 Hz controls at 44.1 kHz: `T=110.25` and `4*T=441` nominal samples.
Its seventh/eighth multiples fall below the search's 65 Hz frequency floor
and are explicitly marked out of search; nominal integer geometry is still
reported rather than silently omitted.

Rational geometry is descriptive. The generator rounds frequency to Float64
and then packs DSP Lab's sine samples into Float32. It does not assert that
transport samples repeat bit-for-bit after the nominal integer multiples.
The phase expression is fixed and separately hashed; these are new fixtures,
not aliases of earlier integrated-phase pure-tone controls.

## Module API

[`fractional_nulls73.py`](fractional_nulls73.py) exports ordered `SPECS`, `RATES`,
`PHASES`, `PHI_FRACTIONS`, `BLOCK=128` and the four IDs in `PURE400_CASES`.
`generate(spec)` returns:

- Contiguous little-endian Float32 stereo input of shape `(frames, 2)`.
- Contiguous Float64 F0 truth of shape `(frames,)`.
- A finite JSON-ready recipe with source/truth hashes, controls, timing,
  declared events, rational geometry and in-search multiple tags.

Each case has a 1.2-second body, a 0.12-second exact-zero tail and enough zero
padding for full 128-frame callbacks. Peak amplitude is 0.2; the right channel
is 0.81 times the unrounded left source. There is no noise, fade, normalization,
gain/time fitting, plugin state or expected-pitch input to a processor.
DSP Lab owns timestamps, tone generation, stereo packing and RMS; the named
frequency/phase families and interpretation remain VoxShift policy.

The accompanying [`fractional-null-grid73.json`](fractional-null-grid73.json)
records the source identities and in-memory validation. These fixtures
supplement all original74 controls under both FP policies in Adaptive74.
Future candidates must retain them before promotion. Count new false
subharmonics, unavailable/correct coverage,
startup, tails and genuine note-change behavior without favorable exclusions.
An inactive candidate is not evidence of an accuracy gain. Callback deadlines,
listening and production qualification remain separate.
