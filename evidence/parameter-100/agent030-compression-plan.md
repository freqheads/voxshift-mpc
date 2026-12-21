# Agent 030: prospective Drive level-response policy

This policy is written before any P100 native/reference signal capture. It
interprets the adopted core D220 records at the seven physical Drive values
0, 5, 10, 25, 50, 75 and 100 percent. The input is the existing 220 Hz ladder
with peak plateaus -30, -18 and -6 dBFS and the fixed final 400 ms windows
(88 cycles) in `protocol-v2.json`. No input, window, normalization, threshold,
latency or capture behavior is changed here. Only completed, verified records
from the approved framework may support native/reference conclusions.

## Questions and evidence

For each Drive setting, keep three distinct observations:

1. **Input-referred fundamental gain:** measured channel-0 H1 peak dBFS minus
   input peak dBFS. This measures the known 220 Hz excitation response; it is
   not an F0 estimator and is not overall loudness.
2. **Overall level response:** both channel RMS values, converted to output
   RMS dBFS, minus the known input RMS level (`input peak - 3.0102999566 dB`).
   Generated harmonics, nonharmonic energy and DC may affect this observation.
3. **Level-dependent harmonic ratios:** raw H1..H8 peak dBFS, H2..H8 relative
   to H1 in dBc, and the existing H2..H8 power-ratio proxy. These do not measure
   all THD+N, intermodulation, aliasing or listening acceptance.

For each of the adjacent input intervals and the complete 24 dB span, report
`output_level_change / input_level_change` separately for H1 and both RMS
channels. Also report gain reduction from the lower to higher input level:
`low_input_gain - high_input_gain`; positive values mean compressive growth.
Slope 1 means proportional growth, slope 0 means constant output, a slope
between 0 and 1 means compression, above 1 means expansion, and below 0 means
decreasing output. These labels are descriptive, with no new slope pass limit.
The ladder is ascending and uses one fresh instance per Drive, not per level;
these three steady windows cannot identify attack, release or hysteresis.

## Comparisons and fit policy

Use `parameter100_drive.interpret_core_d220` for existing feature records.
Do not reread audio, rerun RMS/H1/band descriptors, fit a delay, normalize a
recording, apply fitted gain, or treat a fit as native output. Preserve the
source/observed frame windows and raw values. The caller is responsible for
capture, control/readback, input, binary and runtime attestation; this helper
does not upgrade unverified feature dictionaries into qualified evidence.

The adopted H1 floor is -80 dBFS. Below it, H1 gain, compression and harmonic
ratios are inconclusive. Harmonics H2..H8 are prominent only when they meet
both the adopted -80 dBFS absolute and -40 dBc relative floors. Compare the
union of prominent harmonics from the two processors, preserving candidate-only
and reference-only energy. Keep absolute harmonic dBFS differences and dBc
ratio differences separate. Raw below-floor ratios remain visible but do not
create an active harmonic. Keep existing absolute band descriptors visible;
they are not converted into an independent compression measurement.

At matched physical settings and levels, report candidate-minus-reference H1
gain, RMS gain, interval slopes and gain reduction, plus the union harmonic
errors. Retain per-level values rather than pooling over input level. Existing
screening budgets (1.5 dB RMS level difference and 3 dB prominent harmonic RMS
difference) can be displayed only as their adopted *proposed screening* status,
not a new sonic identity pass. No compression-specific tolerance is invented.
This preparation introduces no candidate tuning or parameter optimization.

If actual baseline evidence later motivates a source change or control-taper
candidate, retain its source/build identity and evaluate every declared level,
all seven settings, fixed H125 and natural-material sentinels through the
approved framework. Do not choose a different baseline level or suppress a
harmonic because a candidate fits it poorly. Three amplitudes cannot identify
a unique nonlinear transfer function, high-pass law, oversampling factor or
vendor algorithm. Agent 029 owns the distinct SS220 infinitesimal-gain probe.

## Own-source expectation and limits

The current VoxShift source has a biased rational shaper and two Drive blends;
the unity-high-pass static limit weights its nonlinear branch by `amount**2`.
Finite amplitude therefore need not retain the positive infinitesimal gain
derived by agent 029. The rational branch's slope falls as its argument grows,
and bias creates even as well as odd harmonics. These are source predictions,
not measured native behavior, defects, or facts about Little AlterBoy.

The helper and analytic fixtures will be tested on known proportional,
compressive, expansive, asymmetric and missing/floored records before actual
baseline interpretation. No plugin is hosted by those checks, and no protected
vendor, licensing, encryption or cryptographic implementation is inspected.
