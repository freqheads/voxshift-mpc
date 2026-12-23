# Rolling100 source-C1 residual phase experiment

`RealtimeSettings::scaleSourcePhaseResiduals` defaults to `false` and only takes
effect with `stabilizeTargetPhase=true`. Existing default rendering and the
established target-phase lock stay selected otherwise. This is a source API
experiment, with no new plugin parameter ID, preset mapping, output queue or
installed-processor change.

```cpp
vox::RealtimeSettings settings;
settings.stabilizeTargetPhase = true;
settings.scaleSourcePhaseResiduals = true;
vox::RealtimeEngine engine;
engine.prepare(48000.f, settings);
engine.reset(controls);
```

The original source FFT C1 and its original non-DC peak scale are recorded before
target processing. Each source observation includes its own prediction offset
and the accepted capture sample clock. The detached `CycleResidualPhasePolicy`
measures consecutive common source residual increments, including the source
offset once. It integrates unwrapped logical `kappa` independently of the
actually audible target blend:

```
deltaKappa = (intervalMeanS - 1) * deltaBeta
targetOffset = wrap(sourceOffset + kappa)
```

Manual Transpose uses the actual smoothed, clamped pitch ratio for `S`.
Quantize/Robot use `S=0`: their selected absolute target clock does not inherit
source residual tracking error. Every source-sample scale is accumulated after
control smoothing and before capture. Between capture clocks `c0` and `c1`, the
mean includes ticks `c0+1 .. c1`. A time mean approximates the integral for
correlated within-interval control and residual-velocity changes; endpoint
captures cannot reconstruct that correlation. Retuning a table changes positive
harmonic amplitudes and never integrates another source increment. From reset,
manual `P=1` keeps kappa exactly zero and targetOffset exactly sourceOffset,
including Formant-only use. Returning to P1 after earlier pitch motion retains
its logical correction history.

The explicit experimental bounds are a 20 ms maximum source-observation gap
(rounded down to samples) and an inclusive .25-cycle maximum observed nearest
increment. They do not certify absence of a hidden turn: the true residual,
including finite-cycle estimation uncertainty, still needs a <half-cycle bound.
Original source and target C1 must independently meet the existing magnitude and
stereo-coherence policies. Antiphase stereo uses per-channel products rather
than a cancelling mono sum. No fundamental or higher-harmonic phase is invented.

Any failed source advance requires an explicit new anchor. Lost voicing, stale
model eligibility, target-C1 loss and any capped output-clock sample also break
tracking. A failed capture keeps the last logical kappa and applies it with the
new generation's own source origin as a counted, **unqualified fallback**. The
next qualified uncapped capture explicitly reseeds while retaining kappa; it
integrates no motion across the lost interval. A capped interval first produces
an unqualified capture before an uncapped recovery anchor. Reset starts a new
history with kappa zero. These choices do not promise continuity over missing
information or during recovery.

The existing source/target table crossfade uses its actual common sample weights
and independent source/target offsets. It does not feed back into logical kappa.
Finite crossfades can change amplitude and instantaneous frequency. Their output
continuity is tested on declared synthetic witnesses, not established for every
source, control trajectory, reference switch or reacquisition. C1 remains a
past-cycle model residual, not a true-F0 oracle.

New `sourcePhase*` observer fields are detached diagnostics. They expose the
original source C1/peaks, source and target offsets, unwrapped kappa, measured
deltaBeta, interval sample count/mean, source capture clock, coherence, channel
count, last capture status, current qualification/recovery/clock/target flags,
and seed/advance/reseed/failure/fallback and reason counters. A last-capture
status may remain `qualified` while a later voicing/clock break clears the
current `sourcePhaseQualified` flag. No existing pitch/model/source-support age
field changes meaning. `sourcePhaseQualified` certifies the policy's observable
checks, not an unobservable unwrap assumption or audio quality.

Run the frozen actual-engine integration and exact inactive-path comparisons:

```sh
python tests/rolling100_040_residual_integration.py \
  --before /absolute/archived-preintegration-src \
  --output /absolute/fresh-directory
```

The runner freezes every actual header and both probes before compiling FP
contraction `off` and `fast` against immutable DSP Lab commit
`efad9cf9ab572b5a75f5a61f5e653a7e1c720c61`. Synthetic controlled tracker
excursions are test-only access to existing state; production has no generator
F0 input or fault hook. The cohort separately checks normal real tracker
voicing/reacquisition, manual .5/1/2 phase witnesses, Formant-only origins,
5 Hz vibrato, absolute Quantize/Robot residual rejection, rapid P with constant
beta, actual output/capture steps, antiphase stereo, explicit source failures and
reseed, wraps, output cap, raw support, reset, callback partitions and C++
allocation hooks with positive controls. It claims no wrapper/native build,
hardware, CPU deadline, listening acceptance or private-vocal qualification.

## Retained result and limits

The final frozen integration passes its functional phase-accounting and failure
contracts under both contraction policies. Constant 200 Hz source produces
100/200/400 Hz target C1 clocks for manual P .5/1/2. Controlled tracker-only and
true-source excursions have final phase errors at numerical roundoff; absolute
Quantize/Robot do not inherit the residual. P1/Formant-only target and source
**model** phases agree within 4.6e-17 cycles in the tested vibrato cases. This is
not a statement that the finite-cycle source model equals current physical F0.

The unchanged .012-cycle current-truth vibrato gate and .06 absolute output-step
gate **fail**. At 48 kHz, controlled 5 Hz vibrato reaches .07399 cycle of error
at P2; the normal-tracker version reaches .04733 cycle. The largest active
sample step is .08053, while capture-adjacent steps remain below .02024 in this
cohort. Additional diagnostics observe the largest steps after the crossfade
has completed, with rapidly changing model gain or captured waveform content.
They do not establish a complete cause or a qualified general transition law.
The existing permanent phase lock has .29557-cycle error on the corresponding
controlled P2 vibrato witness; improvement does not make the new gate pass.
No threshold was relaxed, and the aggregate quality result remains failed.

Exact inactive-path comparisons retain all output/stem bytes and 49 existing
observations across five rates and default, locked and adaptive profiles. The
independent 12 ms held-table release oracle also retains exactly zero output and
periodic error with this option both enabled and disabled at all five rates,
under both contraction settings. Restoring immediate table invalidation fails
its negative controls. Exact settled-bypass witnesses remain exact. These
results preserve the prior release/bypass fixes; they do not qualify this phase
experiment for production use.

An additional active five-rate manual .5/1/2 witness retains one strict endpoint
failure per arithmetic policy: at 44.1 kHz/P2, the tracker-only excursion ends
2.64038e-8 cycle from the baseline, exceeding the unchanged 2e-8-cycle gate.
The other 14 of 15 cases per policy pass. All cases retain clean source history,
zero C++ allocation/deallocation calls and exact P1 origins; constant target
clock errors remain below 1.19e-9 Hz. This small endpoint failure is retained
alongside the larger vibrato/continuity limitations, without broadening the
48 kHz functional result into an all-rate phase qualification.
