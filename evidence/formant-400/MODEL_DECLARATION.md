# F400 model declaration and explicit pre-render amendment

The first planning draft proposed 80 tracker-only variants: four analysis hops,
four period time constants and five hold durations. It was a draft discussed
between agents, never a frozen generator or rendered grid. Before any candidate
render or new reserved-data access, root explicitly amended it to add a
persistent first-peak-seeded clock, reducing the time-constant axis to two values.
The original draft remains described here; no fabricated historical hash is used.

The amended **80 declarations R005–R084** are the Cartesian product:

- Clock: repeated positive-peak search, or first-valid-positive-peak-seeded
  persistent frequency integration.
- Grain tracker analysis hop:64,128,192,384 decimated samples. At48 kHz with
  decimation4 these are256,512,768,1536 full-rate samples. The unrelated global
  pitch tracker retains its original256-decimated-sample update.
- Period smoothing time constant:0 or15 ms, smoothing periods in samples.
- Voicing hold:0,10,25,50,100 ms following the last raw-voiced sample.

All retain exact P001 wet coloration, triangle support, cubic reads, square-root
ratio density compensation and fixed8.75-sample source advance at48 kHz.
Definitions remain the B088/P001 F100 settings. Source controls are outside the
grid: source-exact B088, source-exact P001, and P001 with availability/pruning
repairs only. No grid row is an unchanged incumbent or fake improvement.

For each grain `m,T_m`, output time `t=clock−2048`, and ratio `r=2^(F/12)`,

```
q = m + r*(t−m) + (r−1)*T_m + 8.75*min(1, abs(smoothed F))
w = 1 − abs(r*(t−m)/T_m), for abs(r*(t−m)/T_m)<1
y_grain = sqrt(r)*sum(w*x(q))
```

The near-zero blend is inherited engineering regularization, not a measured
vendor continuity law. No per-case gain, delay, phase or polarity fit is used.

The grain tracker retains the original YIN-like difference estimator and
threshold, with only its analysis hop parameterized. Raw voiced state persists
between analyses. On first effective acquisition, the period snaps to the valid
estimate; subsequent voiced samples apply `a=1−exp(−1/(tau*sr))`, or `a=1` for
zero tau. During the hold, the last smoothed period is frozen. Once the hold
expires, emission deactivates. Reacquisition after effective deactivation snaps
the period again. Reset clears hold, effective voicing and all phase/mark state.

Repeated-peak mode searches the existing0.7–1.3-period positive-peak window.
It clears the mark sequence on reacquisition, avoiding a chase across an
unvoiced gap shorter than the history buffer.

Persistent mode seeds **once per reset** from the maximum within the first
valid period of history. Its phase starts `(clock−seed)/T`, then increments
`1/T` every full-rate sample, including unvoiced gaps using the bounded last
period. At a crossing, subtract one cycle and emit the fractional timestamp
`clock−phase*T` only if effectively voiced. Mark-list clearing/pruning never
resets persistent phase. No marks are emitted before acquisition or during an
unheld unvoiced gap. This differs from F300's zero-origin global/onset clocks.

For every stored period `T_m<=sr/65`, the read excursion is bounded by
`E=abs(r−1)*(1+1/r)*(sr/65)+8.75`. Require `E+3<2048` and
`2048+E+3<16384`. Every actual read retains the original exact four-sample
causal/stale cubic-stencil rejection. Grain blending additionally requires at
least one stored supported grain and valid stencils for every stored supported
grain, avoiding blending toward an empty or stencil-incomplete sum. This is
**not** a guarantee that every theoretical mark across a full window exists.
This strict all-stored-stencil guard was selected during source preflight,
before any candidate audio or private access.
The mark ring increases to128 and traverses logical oldest-to-newest after
pruning; overwritten histories cannot be treated as retained source samples.

These are predeclared engineering hypotheses motivated by existing phase data
and new normal licensed I/O. They do not identify vendor equations. All previous
F100/F200/F300 material is development data. The F400 reservation remains
unavailable to model development until full source, binary and protocol freeze.
Production DSP and installed MPC plugin remain unchanged.
