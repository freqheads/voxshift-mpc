# Experimental cycle-envelope helpers

These C++17 APIs belong to VoxShift's optional rolling engine. Include
[`CycleEnvelopePolicy.h`](../../plugins/VoxShift/src/CycleEnvelopePolicy.h).
They add no plugin parameter or saved-state field. Studio remains the default.
The [study](../ROLLING_LATENCY_ROUND2.md#final-local-composition) records the
finite qualification scope; the [shared runtime reference](https://github.com/freqheads/dsp-lab/blob/6dc91ba3e5f86f51a395425db09dfcb7249752be/docs/RUNTIME_DSP.md)
provides generic tracker, cache and spline contracts.

The optional `VOXSHIFT_RESEARCH_BOUNDED_COMPLEX_MAGNITUDE=1` composition changes
Natural magnitude measurements in the extended capacity4095 engine only. It
uses DSP Lab's explicit `experimental::boundedNormalHypot` with a stable binary64
round-to-nearest, masked-trap caller promise; ARM FZ0/FZ1 are supported. Its
normal-domain result is approximate, with literal library fallback outside the
shared bounds. It does not promise library `errno` or FP-status/trap parity.
The source analysis, source-bin reuse and accepted target-peak observations all
use the same selected measurement. Other profiles and capacity1023 analysis
retain literal `std::abs`. Their callers must supply that literal measurement.
The ordinary `targetCoefficient` entry point also remains literal. This switch
requires profile3 and the complete capture/magnitude reuse composition and
defaults to zero; isolated helper tests alone do not qualify plugin sound or CPU.

## Units and lifecycle

`BasicCycleEnvelopePolicy<Capacity>` owns fixed storage; `Complex` is
`std::complex<double>`. `maximumHarmonics == Capacity` excludes DC/Nyquist.
Prepare, reset, analysis and queries are serialized with their owning generation.
Keep large owners outside the callback stack. No method below allocates, locks,
performs I/O, starts a worker or adds an audio queue.

| Argument | Units and bounds |
| --- | --- |
| `spectrum`, `bins`, `maximum` | Unnormalized complex cycle-FFT bins; any common finite scale. Read indices `1..maximum`, where `1 <= maximum <= Capacity` and `bins >= maximum+1`. The pointer must address that many live bins. |
| `sourceHz` | Captured source-cycle frequency, inclusive `65..1000` Hz; finite. It is not output F0 or a later tracker estimate. |
| `h` | Original source harmonic index, inclusive `1..Capacity`, and at most the accepted model's maximum when valid. |
| `P`, `F` | Finite dimensionless pitch and formant ratios, inclusive `P=[0.125,8]`, `F=[0.25,4]`. Target-envelope coordinate is `h*P/F` in source harmonics. Physical output Nyquist and spectrum packing remain caller policies. |
| `magnitude`, `originalMagnitude`, `acceptedPeak` | Linear complex-bin magnitude in the source FFT's scale, not dB, normalized time-domain level or an envelope floor. |

`prepare(profile)` accepts the four declared `CycleEnvelopeProfile` values and
resets the policy. A rejected profile leaves it unchanged. `reset()` clears
validity. A target query on an invalid/silent model succeeds with complex zero
after source/control/index validation; it does not inspect supplied magnitude.

## Accepted capture peak

With `VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE=1` and a nonzero runtime
profile, the ordinary four-argument `analyse` remains available and an overload
adds `double& acceptedPeak` as its fifth argument. It publishes the exact maximum
of `std::abs(spectrum[h])` over `1..maximum` only on success. A silent capture
(`peak <= 1e-12`) succeeds, clears validity and publishes that actual peak.
On `false`, the caller's `acceptedPeak` is untouched; it must not be consumed.
There is no retained peak member or new peak-query API.

Bad bounds, frequency or nonfinite input reject before model publication.
Natural-spline preparation can fail after changing working arrays and invalidates
the working policy. Analyse into an unpublished generation; a false result is
not a universal rollback guarantee for the policy's private working state.
The engine retains its original peak scan on analysis rejection, then follows
the original failure accounting and publication path. R4 keeps its original
scan. Successful reuse is restricted to the same capture/channel/generation.

## Exact original-magnitude reuse

With `VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE=1` and a nonzero runtime profile:

```cpp
bool targetCoefficientWithOriginalMagnitude(
    const Complex& source, double originalMagnitude,
    int h, double P, double F, Complex& output) const noexcept;
```

Pass the exact `std::abs(source)` result already measured from the original
same-channel/same-index bin in the same serialized operation and rounding
environment. Do not mutate, rescale or replace its phase, change model/profile,
or reuse a stale magnitude between measurement and call. Finite nonnegative
values alone cannot prove that relation: the helper deliberately does not repeat
`abs`. Finite mismatches are outside its contract, with no automatic detection
or fallback. The ordinary `targetCoefficient(source,h,P,F,output)` remains the
entry point when this relation is unavailable.

The helper retains the accepted policy's own validity, floor, profile and target
arithmetic. For a valid model, negative or nonfinite supplied magnitudes reject.
The measured result may be passed even if nonfinite so the rejection can run.
Invalid controls/source/index or nonfinite result return `false` with `output`
untouched. Success writes a staged result and never changes the accepted model.
R4/Natural keep their `>= floor` gate and divide-then-multiply expression;
vocal profiles keep zero-carrier and `P==F` identity behavior. The engine's
existing R4 branch remains local and does not dispatch through this helper.

## Natural analysed-source approximation

`VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE=1` exposes:

```cpp
bool targetCoefficientFromAnalysedSource(
    const Complex& source, double magnitude,
    int h, double P, double F, Complex& output) const noexcept;
```

This option requires runtime profile 3 and rejects fast-math/finite-only builds.
The caller must retain `FE_TONEAREST` throughout analysis and use, on every
processing thread; the helper neither checks nor changes the rounding mode.
In addition to the exact-magnitude relation above, `source` must be the unchanged
`spectrum[h]` from this policy's most recent successful analysis. No arbitrary
carrier, other channel, later source generation or recomputed magnitude with a
different rounding environment satisfies this contract.

The shortcut applies only to a valid `sourceLineNaturalCubic` model with supplied
magnitude in inclusive `[2^-48,2^48]` and `magnitude >= magnitudeFloor()`. At a
significant original integer bin, the Natural spline retains the exact
`log(magnitude)` knot. The helper replaces the original denominator
`max(exp(logEnvelope(h)), floor)` with the supplied magnitude. The target query,
`exp`, complex division and target multiplication retain their order. This is a
declared roundoff approximation, even when a finite float32 output cohort is
byte-identical; detached coefficient/state differences are retained.

Outside this eligibility, it calls `targetCoefficientWithOriginalMagnitude`
when exact reuse is enabled, otherwise the ordinary `targetCoefficient`.
Eligible Natural bins bypass the exact helper, so the two options do not imply
two separate removals of the same magnitude evaluation. Fallback does not repair
a violated source/magnitude precondition. Source/control/index/result rejection
and output-on-failure rules remain as above; neither helper publishes a model.

## Floating-point and acceptance limits

Keep the production precision, contraction and denormal policies. No helper
changes global FP state. Fewer `abs`/`exp` evaluations and earlier analysis can
change errno, floating-point exceptions, traps or their event order; equivalence
of those observations is not qualified. Alternate rounding and FTZ transitions
also need separate qualification. Finite numerical tests are not a universal
libm bound, bitwise algorithm promise or interval certificate.

The [backend guide](../ROLLING100_PITCH_BACKENDS073.md#current-published-composition)
separates eager TwoSum from SoA/deferred8. Complete native/VST3 state/control
checks, absolute pitch/formant/response, listening and physical monitoring remain
separate gates. Complete callbacks at 44.1 kHz/fixed 128 frames must retain
headroom and all tails against 2.902494 ms. These helpers establish no callback
saving, source-age reduction or production admission by themselves.

## Further Natural optimizations

All three selectors below default to zero and add no host parameter, saved-state
field, capture interval, sample history or audio queue. They require the APIs introduced in dev22, available in the current
published pin. Core preservation does not establish a callback speedup.

With `VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS=1`, profile3 exposes
`NaturalSplineFactors` and `analyseWithCompactRneFactors(factors, spectrum,
bins, maximum, sourceHz)`; the accepted-peak overload adds `double& acceptedPeak`.
The ordinary typed entry points remain available. The engine constructs one
immutable factor owner outside processing and lends it only for the two Natural
spline preparation sites. No pointer survives analysis. A missing or not-ready
owner uses ordinary spline preparation. The owner needs native double precision,
round-to-nearest and consistent compiler/contraction/denormal policy throughout
use; setup does not certify another processing thread's lifetime. Precomputing
factors changes FP exception/flag timing. See the
[shared spline API](https://github.com/freqheads/dsp-lab/blob/6dc91ba3e5f86f51a395425db09dfcb7249752be/docs/api/spline-compact.md).

`VOXSHIFT_RESEARCH_NATURAL_SINGLE_DIVIDE=1` requires Natural source-magnitude
mode. Within that helper's existing original-bin/magnitude contract, a target
envelope in inclusive `[2^-48,2^48]` selects
`source * (targetEnvelope / magnitude)` instead of
`(source / magnitude) * targetEnvelope`. Outside that additional domain, the
prior expression remains. The scalar ratio stays in `[2^-96,2^96]`; source
components can underflow differently. This is a bounded numerical approximation,
not FP identity. Invalid/nonfinite results preserve the caller's output.

`VOXSHIFT_RESEARCH_BOUNDED_NATURAL_EXP=1` requires profile3 and Natural source
magnitude mode. Only the target-envelope `exp(logEnvelope(h*P/F))` tries
`experimental::tryNormalDomainExp<9>`; rejection invokes the original `std::exp`
on the unchanged argument. Pitch tracking, control smoothing, other profiles and
all other exponential calls retain their original expressions. The shared helper
requires native IEEE binary64 at entry and checks a finite normal-or-zero
argument in `[-64,64]`, nearest rounding and masked traps; its explicitly supported normal-domain path
permits ARM FZ0/1. Subnormal arguments and unsupported environments fall back.
It makes no errno, exception-flag or trap-timing equivalence promise. Read the
[shared bounded-exp contract](https://github.com/freqheads/dsp-lab/blob/6dc91ba3e5f86f51a395425db09dfcb7249752be/docs/api/bounded-exp.md)
for entry preconditions and the corrected FZ proof.
