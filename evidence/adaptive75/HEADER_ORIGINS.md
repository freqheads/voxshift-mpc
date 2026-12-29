# Correction to the historical research header origins

Fresh Git installations found an incomplete dependency label in the earlier
research records. Their effective include inventory contains **65 headers**,
while published DSP Lab commit `58b0d3df78611089b80d910fad3a3295360c69d2`
contains **64**. Every one of those 64 files matches the recorded inventory
byte-for-byte. The remaining file is the parabolic-minimum helper supplied by
published tools commit `3160e600016fb92effabd4c3dd222598dac817c8`.

The recorded source and compiled dependency hashes already identify the exact
helper used. Its published origin was omitted from the whole-tree label; the
measurement bytes were retained. Original local plans, source records, result
ledgers and their hashes are preserved. This addendum corrects attribution;
it does not rerun, replace or change any earlier metric or failed gate.

| Header group | Published commit | Count |
| --- | --- | ---: |
| Historical base runtime | `58b0d3df78611089b80d910fad3a3295360c69d2` | 64 |
| Historical parabolic-minimum helper | `3160e600016fb92effabd4c3dd222598dac817c8` | 1 |
| New period-residual helper for Adaptive75 | `ba56fc26edd4caffe108a98ee1c9f322a1809505` | 1 |

The old parabolic header is
`dsp_lab/runtime_parabolic_minimum.hpp`, 6,962 bytes, SHA-256
`ee4947406d4df89cc49e79071927c1af03705501188c78ceaf8e9085f70f20d8`.
Fresh installation of published316 reproduces that exact file. Its packaged
resource record also matches the previously installed tools environment.

The new independent header is `dsp_lab/runtime_period_residual.hpp`,
6,453 bytes, SHA-256
`439bf91b423198b35fb57a83adc0521ae03af6e5e3a973c39cd27d976e280da0`.
It is reviewed in [DSP Lab draft PR35](https://github.com/freqheads/dsp-lab/pull/35).

Adaptive75 explicitly reconstructs the old65 effective headers and adds only
the new residual header. Its **66-file composition is not a published
whole-tree commit**. Each file has its own origin in a frozen manifest;
the manifest SHA-256 is
`452ebad61538acf2fc68ca9ebdf00e47d77ff198d7a36e8533f7b201e7cff20c`.
All compiled shared dependencies must stay within the resulting frozen tree
and match that inventory. The capture roles still require exact bridges to
the earlier complete observations.

All three installations use separate environments. Existing environments,
ordinary build pins, shipping DSP, plugin defaults and installed devices are
unchanged. Kernel tests, numerical capture checks, listening and callback
deadlines remain distinct acceptance claims.
