# Agent 001: identifiable epoch/window model and limits

Read-only source: prior 18-case period/start-phase study; no new captures,
source edits, code-section inspection, or protected-code work.

## Conditional direct/mirrored decomposition

Let the real input be `A sin(w0 t + theta)` and its complex peak component be
`X(theta)=A exp(i(theta-pi/2))`. Under a fixed-state real linear periodically
operating grain model, output harmonic m obeys

`Y_m(theta) = P_m X(theta) + M_m conj(X(theta))`.

The existing phases 0 and pi/2 give the unique conditional coefficients:

`P_m=(Y_m(pi/2)+i Y_m(0))/(2A)`

`M_m=(Y_m(pi/2)-i Y_m(0))/(2A)`.

These fit any two complex observations exactly. They are NOT evidence by
 themselves that the reference is linear or periodically time-varying: the two
phase conditions may seed different internal state. Use a third phase and a
sign-reversal before treating them as an identified transfer model.

At 250 Hz the reference conditional |M/P| values are:

| Formant | H1 | H2 | H3 |
|---|---:|---:|---:|
| -3 | -52.18 dB | -11.97 dB | -16.47 dB |
| +3 | -41.11 dB | -18.39 dB | -9.50 dB |

Across all three carrier frequencies, nonzero-formant H1 has a small mirrored
term (-41 to -53 dB), while H2 is -8.5 to -19.2 dB. Peak-locked PSOLA instead
implies equal H2 direct/mirrored terms (0 dB), the exact two-phase signature of
`Y_2(theta)=Y_2(0) exp(2 i theta)`. The reference is closer to a clock-conditioned
linear response than the peak-equivariant candidate in this test.

Neutral H2 has equal conditional branches, matching the expected phase law of
an even-order nonlinearity. Thus a single clocked-linear model should not be
assumed to cover neutral coloration too.

## A testable grain model

Use period T, formant read ratio r, epoch origin alpha*T, read offset delta*T,
window w of half-support h, overlap scale s, and optional downstream Q(f):

`y(t)=s sum_j w(t-(j+alpha)T) x((j+alpha)T+r[t-(j+alpha)T]+delta T)`.

For a steady sinusoid, with W the Fourier transform of w:

`P_m = s/T * Q(m/T) * exp(i2pi delta) * exp(i2pi(1-m)alpha) * W((m-r)/T)`

`M_m = s/T * Q(m/T) * exp(-i2pi delta) * exp(-i2pi(1+m)alpha) * W((m+r)/T)`.

Consequences:

- Fixed output latency and Q(m/T) cancel in M_m/P_m; do not fit them away.
- For a real symmetric window, arg(M_m/P_m) is constant across m modulo pi:
  `-4pi(alpha+delta)`. Violations, after validating the conditional model, point
  to window asymmetry, additional motifs/branches, or state dependence.
- Only alpha+delta is identifiable from that ratio; do not report independently
  fitted epoch origin and read offset as unique physical parameters.
- Overall overlap scale and downstream gain are confounded without separate
  neutral transfer measurements. Period-scaled timing and fixed-sample delay
  need multiple carrier frequencies to separate.

For Hann `w(t)=.5+.5cos(pi t/h)` on |t|<=h,

`W(v)=h[sinc(2hv)+.5sinc(2hv-1)+.5sinc(2hv+1)]`.

With h=T/r, predicted H2 |M/P| is -24.39 dB at -3 and -42.08 dB at +3. The
reference 250 Hz values are -11.97/-18.39 dB. Its conditional H2/H3 ratio phases
also differ by about .94 rad at -3 and .31 rad at +3, inconsistent with the
simplest symmetric single-window model if fixed-state linearity holds.
A span/gain adjustment alone cannot be called an identified solution.

## Two most informative next experiments

1. **Predict unseen phases before fitting more windows.** At 250 Hz, Formant
   -3/+3, capture phases pi/4, pi and 3pi/2, first with the same cold onset, then
   following an identical long voiced warmup and a declared phase transition.
   Use P/M from existing 0/pi2 cases to predict those new complex harmonics with
   no fitted gain, polarity, phase or delay. A fixed-state linear grain model
   predicts `Y(pi)=-Y(0)`; a peak-equivariant nonlinear model predicts the k-th
   harmonic phase law. Cold/warm differences expose onset-seeded state. Use low
   level as well as -18 dBFS to separate the known neutral even-harmonic term.

2. **Measure a small-signal periodic kernel around a common voiced state.**
   After identical warmup, add/subtract a small known off-harmonic probe
   (e.g. 281.25 Hz around a 250 Hz carrier), repeat at two small amplitudes and
   quadrature phases, and difference the matched captures. Check linear scaling
   before interpreting direct/mirrored sidebands at probe +/- n*f0. This estimates
   the local periodic transfer without conflating it with large phase-reset
   behavior. It cannot identify vendor internals uniquely, but constrains window
   support, asymmetry, and multiple-motif hypotheses much more than a new global
   saturation fit.

All original full-duration unfitted comparisons remain authoritative. These
steady projections are explanatory diagnostics, not a sonic-identity verdict.
Detailed conditional coefficients: phase-transfer.json in this directory.
