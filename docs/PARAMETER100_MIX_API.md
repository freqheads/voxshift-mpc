# P100 Mix endpoint API

`comparison/parameter100_mix.py` supplies the Mix-specific interpretation of
the frozen P100 endpoint diagnostic. It reuses `parameter100_features.mix_diagnostics`
for regression and DSP Lab's RMS/dB primitives. It owns no audio reader, files,
host, subprocess, workspace or normalization. The caller uses the existing DSP
Lab capture/reader/provenance APIs and verifies every capture before use.

```python
from parameter100_mix import measure_endpoint_mix, compare_endpoint_mix

# Three unchanged finite stereo float32 (frames,2) recordings of ONE processor.
# All controls/source/host policies apart from Mix match. Use Mix0 and Mix100
# endpoints from the same Pitch+7 context as the adopted P100 Mix cases.
native = measure_endpoint_mix(native_mix0, native_mix50, native_mix100,
                              50, (36000, 96000), neutral_delay=native_impulse_delay)
reference = measure_endpoint_mix(reference_mix0, reference_mix50, reference_mix100,
                                 50, (36000, 96000), neutral_delay=reference_impulse_delay)
comparison = compare_endpoint_mix(reference, native)
```

`measure_endpoint_mix(dry,mixed,wet,mix_percent,source_frames,neutral_delay=0)`
requires equal-shape complete finite stereo float32 recordings. Physical Mix
is percent 0..100; source bounds are a half-open pair of integer frames.
`neutral_delay` is the independently measured nonnegative impulse delay in
frames. The same delay is added once to all three recordings; this function
never finds a separate alignment for an endpoint or case. Invalid input raises
`ValueError`. Inputs are neither mutated nor retained. Returned data are detached
JSON-compatible scalars/containers; the caller owns their storage and retention.

The result retains global and per-channel endpoint coefficients, basis rank and
condition, reconstruction residual, and raw endpoint/output RMS, DC and peaks.
It also reports waveform residuals from two fixed hypotheses: the current native
linear `(1-m,m)` law and a sine/cosine equal-power law. These are explicit model
comparisons; no model is asserted to identify Little AlterBoy's implementation.
The fitted endpoint coefficients are diagnostic and are never applied to audio.
A deficient basis is inconclusive; a full-rank but ill-conditioned basis retains
its condition without inventing a confidence threshold. Per-channel results
keep asymmetric behavior visible. All RMS values use DSP Lab's float64
accumulation and dB amplitude floor 1e-12 (-240dB); linear values retain zero,
and relative residual is `None` when output RMS is at or below that floor.

`mix_hypotheses(mix_percent)` returns the two explicit dry/wet coefficient pairs
without reading data. `compare_endpoint_mix(reference,candidate)` consumes two
measurement results at the same percentage/source window and reports signed
candidate-minus-reference coefficients and raw mixed RMS level deltas. Delays
may differ by processor. Different schema, Mix setting or source windows raise
`ValueError`; missing fields raise `KeyError`. This is a descriptive feature
comparison, with no sonic-identity threshold or listening verdict.

The source-level static native contract is `dry+(wet-dry)*Mix`, followed by
Output gain and then Bypass interpolation. Mix0 therefore bypasses the driven
wet signal, while Bypass1 returns delayed dry irrespective of Output gain.
Controls smooth with a 10ms one-pole time constant; the source primes them from
the initial explicit control state. Dynamic automation needs its own captures.
Endpoints must retain the same delay path and processing context. A rank2 fit
does not excuse mismatched controls, independent nonlinear histories, startup
differences, unreliable timing or omitted transient/tail observations.

Run analytic calibration with:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B -m unittest discover \
  -s tests -p test_parameter100_mix.py -v
```

These tests identify known linear/equal-power coefficients, channel differences,
unconstrained polarity/gain, rank-deficient silence/correlation, additive energy,
fixed-delay handling, absolute levels and malformed inputs. They load no plugin
and establish no actual native/reference behavior.
