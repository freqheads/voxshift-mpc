# F2 cutoff transient diagnosis

The remaining early U5 Formant-ratio-2 cutoff peaks are genuine amplification
by the chosen filter transfer. In the four actual production banks examined,
they are not caused by unstable rounded polynomials, a replay-history mismatch,
insufficient replay or insufficient arithmetic precision. U5 remains
unqualified for production; no renderer default or processing policy changed.

This study uses the exact synthetic U1 source and U5 settings, installed DSP Lab
`08e6f0a53e0aeff956e5cfc98a2dee27fa943d75`, and the frozen U5 component header
`7a70d9e5…`. The full stereo output and all terminal counters match the original
U5 study exactly under both production and contraction-off compiler recipes.
The input stops abruptly after frame 96000 at 48 kHz. All indices below are
one-based. This is neither a native-plugin nor a hardware test.

## Actual model and state witnesses

At the first above-unity output, frame 96004, the processor is blending the
previous model captured at 95936 with the new model captured at 96000. The
newest capture alone does not determine the emitted output. The actual output
peaks at frame 96005 for noise and 96010 for the synthetic voiced channel.

All four actual rounded model polynomials are Schur stable at both 50 and 100
decimal digits; their minimum reverse-stage stability margins range from
0.003875 to 0.009372. Replaying the recorded actual input from the original zero
state reproduces every inverse and synthesis state word before frame 96004
exactly. Shared held filtering agrees with the independent existing rational
transfer oracle within the unchanged 1e-6 absolute gate. The original-support
50- and 100-digit oracle outputs convert to identical Float64 samples.

The strict verification predicate additionally compared all diagnostic Schur
margin words between precision settings. One stage-24 margin differs by one
Float64 unit in its last place (1.11e-16), while its reflection and the stable
classifications agree. That combined predicate remains recorded as failed;
the study does not silently substitute a looser gate.

| Channel / capture | Held cutoff peak, 1024 replay | Held cutoff peak, 4096 replay | Transfer-gain witness |
| --- | ---: | ---: | ---: |
| Noise / 95936 | 1.09284126 | 1.09284182 | 59.60 dB at 5978 Hz |
| Noise / 96000 | 1.11367220 | 1.11367108 | 61.00 dB at 6008 Hz |
| Voice / 95936 | 4.54890014 | 4.54890014 | 76.59 dB at 9628 Hz |
| Voice / 96000 | 3.22630706 | 3.22630681 | 72.85 dB at 9565 Hz |

These are separate held-bank diagnostics, not their emitted blend. Dense
double frequency scans selected the listed frequency points; 50- and 100-digit
polynomial evaluation agrees at all four points. This corroborates large gain
at those frequencies, without claiming a certified continuous-frequency maximum.

Reconstructing the exact original blend from the high-precision held outputs
predicts noise peak 1.09479416 and voice peak 4.12379541 at the actual peak
frames. The maximum difference from the actual Float output over frames
96000–96063 is 2.94e-8 for noise and 2.62e-7 for voice. Additional replay history
or a more accurate realization therefore cannot remove these witnessed peaks
while retaining the same transfer.

## Cutoff excitation and identification

The ratio transfer is `A(z⁻¹) / A(Dλ)` with `λ = −1/3`. It can have large
frequency-dependent gain even when the polynomial is stable and DC/Nyquist
gain is unity. Stability alone does not bound an ordinary transient to unity.

A separately declared control holds the known generating order-6 source
polynomial instead of fitting the 24-order model. With the same actual source,
ratio, 1024-sample replay and abrupt cutoff, its high-precision cutoff peaks are
1.199423 for noise and 0.257525 for voice. Thus the noise transient persists
even with exact generating coefficients; the fitted model substantially
exacerbates the voiced case. The existing voiced source still fails its source
formant qualification, so this is a bounded transient witness rather than
voiced formant-quality acceptance.

For the same held models, diagnostic replacement of the zero tail by a held
last sample or linear continuation sharply reduces the voiced first-32-sample
peaks. Those counterfactuals help identify the abrupt input change as excitation.
They do not replace the original fixture, justify discarding its failure, or
propose adding an audible ramp to the plugin.

The next controlled work should examine the intended envelope transfer and
identification: bound unwanted resonance gain or condition model bandwidth
while preserving identifiable formants, measured bandwidth and full audible
input bandwidth. Any explicit gain policy must be declared and tested.
Changing precision, filter realization or replay length alone cannot remove
amplification that those mechanisms already reproduce faithfully. No limiter,
normalization, fitted gain/delay, threshold change or audio gate was added.

The [compact evidence](../evidence/rolling100/innovation-f2-cutoff.json) contains
settings, hashes, per-model supports and checks, including the failed strict
margin-word comparison. Full frozen sources, actual state traces and
declarations are local at `/private/tmp/voxshift-rolling100-049`. No private
vocals, listening, CPU timing, device actions or production promotion occurred.
