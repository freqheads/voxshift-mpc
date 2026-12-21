# Agent085: independent TD-PSOLA architecture review

Status: mathematical review and predeclaration only, 2026-12-20. No source was
generated, compiled or edited, and no audio was generated or rendered. No F500
reserved input or protected implementation was opened. This review makes no
claim about a reference vendor's algorithm or sonic identity.

Read: agent002's initial pending proposal; exact F400 S003 `VoiceEngine.h` and
`VoxShift.cpp`; F500 runner/API; consumer DSP Lab pin/guide; shared DSP Lab signal,
metric and native transport APIs. Discussed the revised two-control proposal
directly with agent002 before its declaration. The observations below are
requirements for that revision, not approval of an unreviewed final declaration.

## Independent controls and fixed time

Use semitone-derived ratios P=2^(Pitch/12), F=2^(Formant/12), each in [0.5,2],
Link off, Transpose. At every native input sample n, render the one corresponding
output sample using the fixed source-time cursor t=n-N, N=2048. Neither control
may change that cursor's speed or the number of output frames.

Maintain an analysis phase A advancing at observed source frequency f in
[65,1000] Hz and a synthesis phase S advancing at P*f. Analysis crossings create
source epochs a_i; synthesis crossings create timestamps s_j. A synthesis mark
stores its selected analysis anchor a_i and analysis period T_i, rather than
looking them up again during rendering. Select a retained, eligible a_i<=s_j
with 0<=s_j-a_i<=Tmax, Tmax=sr/65. Do not use the synthesis interval T_i/P as
the local grain's period. That would make Pitch rescale the formant envelope.

For the proposed S003-derived local law, one grain is

```
u = t-s_j
q = a_i + F*u + (F-1)*T_i + A_F
w = max(0, 1-abs(F*u/T_i))
A_F = 8.75*min(1, abs(smoothed_formant_semitones))
y = g(P,F) * sum_j w*x(q)
```

For a stationary periodic source, all analysis anchors have equivalent source
phase. Changing P changes the repetition frequency P/T and the spacing at which
the fixed local grain spectrum is sampled. Changing F changes the local
resampling and grain spectrum. Thus the two controls occupy distinct places in
the time-domain law. At F=1 the local waveform spectrum is independent of P;
at P=1 every grain train remains periodic at the source fundamental, regardless
of F. This structural result does not guarantee artifact-free or exact measured
formants on nonstationary or sparse-harmonic inputs.

Added synthesis density scales with P. A proposed density compensation
g(P,F)=sqrt(F)/P recovers the inherited sqrt(F) law at P=1. Gain law must be
declared before rendering and evaluated without fitting. Instantaneous
sum-of-weights normalization would change the inherited pulse modulation and
cannot be introduced as a supposedly neutral implementation detail.

The triangle has duration 2*T/F while synthesis spacing is T/P. There are
unsupported intervals when F>2P. The P=-12 st, F=+12 st corner is therefore an
explicit quality diagnostic. A wider support, different taper or fallback would
be a new declared mechanism; it cannot be chosen after hearing this corner.

## Preserving the P=1 harmonic-history constraint

For source x(t)=exp(i*omega*t), shifting a common analysis/synthesis origin by
delta gives output harmonic-h phase contrast (1-h)*omega*delta at P=1. H1 is
invariant and higher-harmonic contrasts scale with h-1, with the sign determined
by contrast orientation. This is the wanted constraint.

Independently snapping a_i to physical waveform maxima while retaining a shifted
synthesis origin instead gives a fundamental phase change. It is not an
acceptable source-anchor policy. Source epochs must be persistent phase-derived
epochs, initially seeded from the waveform, with later waveform measurements
correcting frequency rather than replacing absolute phase.

At P=1, analysis and synthesis must produce the identical timestamp stream,
including fractional crossings, first seed, inactivity, reacquisition and
floating-point update order; select a_i=s_j in that case. Two independently
rounded oscillators with nominally equal frequency are insufficient evidence.
The resulting q law then reduces algebraically to the inherited common-origin
law. A separately exact S003 control remains necessary; this algebra does not
claim source-exact S003 startup or full output bytes for the new architecture.

Agent002's relative innovation

```
e_j = wrap_half(-(A(a_j)-A(a_previous)))
c_j = kappa * e_j * sr/T_observed
```

is invariant under A->A+constant and can retain history. It adjusts phase
velocity, not absolute phase. Do not replace it with an error between A(a_j)
and a preferred zero phase. Observations must use consecutive accepted epochs
from one active run. The first accepted observation after inactivity stores a
phase but creates no innovation. Rejected observations must not silently form
a new interval across a gap.

Phase history needs explicit validity beginning at first seed, independent of
the audio ring's validity. Interpolate with the wrapped neighbor difference and
require both endpoints to be seeded and retained. A fractional pre-seed epoch
cannot read zero-initialized phase as a real observation. At the 8 kHz minimum,
analysis increments are at most 0.125 cycles/sample and synthesis increments at
most 0.25, permitting unambiguous local cyclic interpolation.

First acquisition must declare exact A/S phase initialization and which
backdated marks, if any, are admitted. Seeding at a past observed peak may put
multiple P=2 synthesis crossings between that peak and n; a promise of one
crossing per ordinary sample does not specify how these initial events exist.
Subsequent reacquisition must not reseed either phase if history is to persist.

## Causality and retention

For |F*(t-s_j)/T_i|<1 and |a_i-s_j|<=Tmax,

```
|q-t| <= Tmax + |F-1|*(1+1/F)*Tmax + A_F
       <= 2.5*Tmax + 8.75 = E
```

At 48 kHz, E=1854.903846 samples. E+3<N and N+E+3<16384 hold. These are
conservative sufficient bounds; still retain the exact four-point cubic
floor/stencil tests for every read. Observer waveform, energy and phase-history
stencils require their own causal/retained checks. A valid global audio bound
does not establish that an analysis epoch or phase observation exists.

With N fixed, the uniform full-range source bound holds only below 52942.5 Hz.
It fails at 88.2/96/192 kHz. A 48 kHz experiment must not be reported as general
sample-rate support; higher-rate fallback behavior needs explicit disclosure.

At time n, active synthesis timestamps may be as old as n-N-Tmax/Fmin. Fast
marks can arrive every sr/(Pmax*fmax) samples. A conservative retention count is

```
ceil((N+Tmax/Fmin)/(sr/(Pmax*fmax))) + 2
```

For Pmax=2, Fmin=0.5 and fmax=1000 this is 149 marks at 48 kHz, 157 at 44.1 kHz
and 576 at 8 kHz. The inherited 128-entry mark ring is insufficient. These
figures include two boundary/interpolation margins and are independently
recorded in `agent085-bounds.json`. A 256-entry synthesis ring is conservative
for the 48 kHz experiment; 1024 covers this count across the inherited minimum
rate. Allocation alone is insufficient: prune in timestamp order, retain every
still-supported mark, and instrument overwrite attempts after slow-to-fast
frequency/Pitch automation. Separate analysis-epoch storage must retain any
anchor needed at synthesis-mark construction, or snapshot the anchor directly.

On inactive freeze, a previous physical-time source epoch can become arbitrarily
old. The <=Tmax anchor-age test must remain explicit. Do not let a synthesis
crossing after resume reuse a pre-gap anchor just because its array slot exists.
Declare whether analysis crossings continue as held-frequency predictions
during emission hold; apply the same inactive-clock rule to A and S at P=1.

## Reset, fallback and transition review targets

Reset clears seeded flags, A/S phase, observer/correction/interval state, all
phase-valid tags, analysis epochs, synthesis marks, counters and channel state.
Native reset replay must establish this, including after nonzero Pitch and a
silent interval. Smoothed Pitch changes synthesis velocity without resetting S;
Formant changes local reads without rewriting past marks or advancing t.

S003 computes `grainAvailableNow` but does not use it for activation. Its
current-input voicing and >=3 marks may fade toward a zero grain sum while the
delayed output cursor has no supported grain. Therefore inherited
zero-extension, complete-grain readiness and STFT fallback are materially
different policies. The revised declaration must name its policy. Measure
silent-to-voiced onset, aperiodic input, missed observations, gap reacquisition,
and delayed release rather than inferring fallback correctness from finite
output. Keep actual grain contribution/readiness telemetry alongside normal
native audio; an STFT fallback can otherwise make a two-knob audio test pass
without exercising TD-PSOLA.

All new observer, phase and mark state is per channel. The old shared tracker
may still affect STFT fallback/mode logic; native differing-channel inputs must
separate those behaviors. Link-off Transpose is the scope here. Link, Quantize
and Robot need separately declared behavior and may not silently enter this
two-control claim.

## Review of the subsequently approved declaration

After writing the analysis above, reviewed agent002's approved declaration
SHA-256 `a083e09e67751295b7570ef03ccf60ba4735babde97b613866b5b99344155bad`.
It adopts fixed t, independent A/S velocities, stored a/Ta/Pj, sqrt(F)/Pj,
the exact common-event P1 branch until Pitch first differs, first-seed-only
history, explicit zero-extension, hole diagnostics and high-rate fallback.
The 512-analysis/1024-synthesis rings are sufficient for its conservative
pruning formula. Including its four-sample pruning margin changes the required
capacity bounds to synthesis 577 at 8 kHz / 150 at 48 kHz and analysis 305 at
8 kHz; `agent085-bounds.json` records the slightly tighter support-only formula
without that extra pruning margin. These are consistent bounds, not a capacity
disagreement.

Its seed condition 0<=n-a0<Tobs permits at most two P<=2 initial synthesis
centers, anchored to a0. Analysis crossings must be created before selecting
source anchors for same-sample synthesis crossings. The common-event P1 branch
must copy the event period as well as its timestamp and bypass a separately
rounded latest-analysis lookup. First seed must replace the ordinary phase
advance and write valid phase history at that sample; later observations cannot
read the pre-seed interval. These remain native implementation/preflight checks.
This document is a mathematical review, not a report that those checks ran.
