# Candidate58: optional matched-carrier stereo AC power

This isolated source proposal defines a new target-level design policy. It is
not a demonstrated pulse repair, output loudness guarantee, quality acceptance,
CPU optimization or production-default change. The maintained clean engine and
its ongoing qualification remain untouched. No candidate compile, audio decode,
render, reference host, listening key, device operation or installation is
authorized by this source preparation.

## Intended level objective

For one generation or retune, preserve the original source carrier's **supported
AC spectral energy**, summed across both channels. The reference includes only
the source bins that survive the exact source-significance and physical output
Nyquist checks in the existing target builder. The denominator uses the target
coefficients constructed from those same bins. The policy does not restore
discarded source energy or force the wet/output RMS to equal the input RMS.

For surviving positive harmonics `h`, using the existing common FFT scale:

```
Es = sum(channel, h) 2 * norm(originalSource[channel][h])
Et = sum(channel, h) 2 * norm(originalTarget[channel][h])
alpha = sqrt(Es / Et)
```

The identical source/target FFT convention cancels in this ratio. Full source
AC energy is separately recorded by summing all non-DC source bins. The
diagnostic difference `fullSourceAc - Es` includes significance, source-band,
output-Nyquist and finite-precision symmetry effects. It never enters `alpha`.
Source and target DC coefficient zero is left byte-identical. Every non-DC
target coefficient, in both channels, receives the same real positive scalar
before the inverse transform. Harmonic phases, within-table spectral shape and
the per-generation stereo image are preserved mathematically; their actual
floating-point/Float-table accuracy must be measured.

The existing `targetC1` coefficient and peak-magnitude metadata receive the
same scalar. Source spectrum/table, phase origins, tracker, source admission,
capture clocks, original model gain, voicing and transport remain unchanged.
Target amplitudes and dependent periodic/wet/output stems may change. Source
prediction and innovation must remain exact.

## Explicit setup policy and fallbacks

`RealtimeSettings::targetAcPower58` defaults to
`TargetAcPowerPolicy58::preserveExisting`. The only enabled candidate is
`matchedCarrierStereoMax2`. `prepare()` copies and validates this setup-only
enum; changing a caller's settings later cannot change a running engine.

Exact `P == F` takes precedence, including all linked proportional shifts and
`P == F == 1`: it skips measurement and scaling, preserving the original target
construction. Default-off also skips the measurement and scalar application.
The original target builder remains literal on those paths. Complete audio
and target metadata equality remain required tests, not source-level claims.
Fully settled plugin Bypass remains exact raw audio; its existing transition
smoothing is unchanged.

The maximum requested amplitude boost is prospectively fixed at **2.0**
(+6.020599913 dB), selected by the coordinator before candidate measurements.
It is not fitted to 04/06. Positive normal finite energies with a positive
finite ratio and `alpha <= 2` use `alpha`. Both zero energies keep one and are
qualified quiet. Invalid/nonfinite energies, a single zero energy, subnormal
energy, subnormal ratio, ratio overflow/underflow or requested scale above two keep **exactly
one** and record an unqualified reason. This is fallback to the existing
target, not `min(alpha,2)`, an attenuation-only policy or exact equal power on
fallback cases. Every reason count, boost and fallback must be retained.

## Packed and ordinary execution

The packed adaptive route measures the actual two target spectra already in existing
scratch, then applies the common scalar to those spectra before their existing
inverse. It adds no spectrum buffer or FFT.

The ordinary fixed2048 route owns only one reusable spectrum before it inverses/narrows
each channel. This proposal uses a coefficient-only prepass over both channels
with the exact same literal coefficient policy and mask. It then runs the
original builder, applying the common scalar before each inverse. All called
envelope methods are const/pure in the frozen source. This repeats coefficient,
log/exp and selection work on the enabled ordinary path. That CPU cost is
explicitly unqualified; it must not be described as free or compatible with
the callback deadline before measurement. No new spectrum buffer, setup heap
allocation, callback allocation or extra FFT is introduced.

Both routes retain the original two-channel temporary table validation and
commit. A failed coefficient build, inverse, finite/range check, Float
narrowing or certified-table precheck must preserve the previously audible
target tables and metadata. Power telemetry and its reason count commit only
with both target tables. The same functions handle capture and control retune;
there is no capture-only exception. Added metadata/counters have a small fixed
object-size cost, which is separately measured if this candidate advances.

## Prospective gates

The machine-readable source plan freezes the complete cohorts before a run.
Use DSP Lab tools316 and runtime58 separately, the existing 32 rolling flags,
70 Hz–15 kHz analysis-only filters, `stabilizeTargetPhase=false`,
`scaleSourcePhaseResiduals=false`, zero output queue, block 128 and original
110 Hz render eligibility. Both paths keep the same complete 32 flags, blocked
backend6, heap1 and paired1. Setup `adaptiveSourceOversampled` selects the
packed path; setup `fixed2048` selects the ordinary path. Each gets its own
literal clean baseline because their table geometries differ. The original
adaptive+paired0 proposal hit the baseline's composition guard before ordinary
rendering; its failure remains retained. This revised scope does not qualify
that unsupported combination. Run production contraction and explicit
`-ffp-contract=off`.

1. **Literal preservation:** default-off matches clean2cd complete PCM, source
   and target bytes, original telemetry and timing clocks. Enabled `P == F`,
   identity controls and settled Bypass match their clean baseline exactly.
   Invalid policy rejects in setup. No source/gain/phase/tracker/innovation or
   gate differences are permitted on the enabled path. Phase exactness here is
   scoped to those current false/false phase flags. Other research phase modes
   use absolute C1 qualification thresholds and differently weighted blends;
   they require separate qualification and receive no universal phase claim.
2. **AC/DC/stereo contract:** for qualified matches, reconstruct the exact
   pre-inverse scalar application and energy equality within a prospective
   relative bound `64 * N * epsilon(double)`; no fitted gain or delay. DC is
   exact. Preserve conjugate symmetry, relative stereo gain/phase, targetC1 and
   peak metadata. Report Float narrowing and inverse/table Parseval differences
   separately, without treating the coefficient bound as an output RMS bound.
3. **Numerical/transactional controls:** quiet, DC, tiny normal/subnormal,
   nonfinite, zero denominator, source zero, desired alpha exactly two and
   greater than two, ratio overflow/underflow, one-channel, panned and inverted
   stereo. Inject a second-channel failure and retain both prior tables and
   all committed metadata. Every fallback is visible and stays in the report.
4. **Frequency/formant intent:** stationary known harmonic envelopes, pure
   tone, deliberately discarded high harmonics and the complete frozen P/F
   grid. Existing independent pitch/formant objectives remain 25 cents and
   one semitone where their ideal-target control is identifiable. Shape must
   remain a scalar multiple of the baseline target, with preserved requested
   harmonic spacing and formant mapping. Weaker shifted output is not success.
5. **AM and continuity:** known 5 Hz AM, attack/decay ramps at multiple initial
   phases and continuous-phase note transitions. Retain original windows and
   controls. Existing octave-up source-grid odd leakage objective remains
   -30 dBr where the unchanged ideal-target control qualifies it. Record every
   per-capture/64-sample-retune scalar, first target engagement, sidebands,
   shifted coverage and continuity. Do not adopt a new favorable window,
   normalization or peak-only pass criterion. A known-envelope source-cycle
   division is an identification oracle only and is outside this candidate.
6. **Full 04/06:** original entire bodies, tails, framing, controls, fixed
   anchors and all current 20 ms entry windows. Preserve exact source/tracker/
   gain/voicing/prediction/innovation fields and all failures. Retain raw levels,
   crest, continuity and shifted coverage across the complete signals. Current
   natural vocals have no validated numerical sound-quality pass threshold;
   smaller peaks alone cannot qualify or promote this policy. New listening
   acceptance requires a separately restored session and current feedback.

Callback deadlines, loaded-project headroom, ARM/product-host correctness and
production acceptance remain separate later gates. No CPU/default promotion
or installation follows from a successful source or synthetic check.
