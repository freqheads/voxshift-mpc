# Current-source oracle54 diagnostic

This default-off, source-only ablation derives from frozen Capture50+Source51
engine `3a44f5c2…`. It changes one ordinary-render-loop binding:

```cpp
const double inModel=input[channel];
```

Macro zero keeps the literal original blended-source expression. The new macro
`VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54` requires explicit test access, APPLIED48
views, runtime3/backend6, no hybrid, enabled capture50/source51 and ordinary
tables/reads. It rejects active physical54 and fresh/released entry52/53. There
is no production/default change, new state, delay, allocation or new reader.

The already-sanitized current input is a deliberately perfect **total current
source** predictor. Existing raw source reads still execute as the ordinary
source expressions and remain observable; the existing inModel cache reports
the actual oracle input, not a fictitious table prediction. Target arrays,
source/target read clocks, captured geometry and opportunities, tracker/gates,
controls and the existing gain estimator/voicing/output laws remain unchanged.

With x=input, s=source prediction, t=target prediction, w=voiced weight and g=the
unchanged model gain, the ordinary double expression is x+w*g*(t-s), followed
by the established Float narrowing and output processing. The oracle makes
s=x. Correlation and reference then receive the same x*x value through their
unchanged equal-cadence smoothers; zero-reset states can therefore produce g=1
exactly. This is a consequence of the oracle, not a new gain policy. The wet
result tends to (1-w)*x+w*t before the original narrowing.

The intervention also removes unvoiced noise/residual content while fully
voiced. It is **not a shippable source model or sound-quality fix**. A lower
peak or smoother output is not acceptance: it may merely show that discarded
residual content was contributing. No normalization, fitted gain, slow attack,
compressor/limiter or additional confidence threshold is proposed.

A future separately reviewed controlled pilot must bridge macro zero to the
frozen51 PCM, keep TRACE pairs exact, protect raw source/target reads and all
construction/capture/tracker/gate clocks, and identify actual oracle inModel
with current input. A stationary known-frequency witness is a functional null;
an explicitly fixed amplitude-modulated/noisy known-F0 witness can expose a
one-cycle source-model mismatch without pretending natural vocals provide F0
truth. Keep raw levels and failure cases. Physical54 remains a separate role
and must prove physical110 carrier progression, not only lower peaks.

This package performs only text preparation and provenance writes. No C++
preprocessing, compilation, audio reading/rendering, device/browser/preview,
main/Git, deployment or production acceptance is included.
