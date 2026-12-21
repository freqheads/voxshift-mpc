# Clean TD-PSOLA clock and support contract

This is a prospective design for VoxShift's own native engine. It is not an
identified Little AlterBoy algorithm, an implementation, or native/audio
qualification. No plugin was hosted and no source recording or held-out
manifest was read. The companion geometry script checks only the stated
equations on synthetic numbers.

## Domain, coordinates and controls

Primary sonic acquisition remains 48 kHz. The engineering design domain is
8,000 through 192,000 samples/second, source frequency 65 through 1,000 Hz,
and independent Transpose/Link-off ratios P,F in [0.5,2].

P = 2^(Pitch/12) sets synthesis excitation frequency. F = 2^(Formant/12)
sets local source resampling, so Formant -12/0/+12 maps to 0.5/1/2.
All times and supports below are in samples at the current sample rate.

Use a signed integer input/output processing clock n. Write input sample n
before reading history for that tick. The source-time cursor is t = n-D,
where D is fixed throughout one prepared sample rate and advances by exactly
one when n advances by one. P and F never multiply this cursor.

Analysis phase advances by the accepted source-frequency estimate f_a/sr;
synthesis phase advances by P*f_a/sr. Fractional crossing times are retained.
An analysis epoch records its source coordinate and source-period snapshot
T_a = sr/f_a, independent of Pitch. A synthesis grain records:

    center s, source anchor a, source period T_a, P_birth, F_birth,
    finalized half-support S, source/control generation, validity

At creation, use a confirmed analysis epoch a <= s and enforce
0 <= s-a <= A_max. The simple table in this note assumes A_max=T_max=sr/65
and zero scheduling lag. These are obligations to verify, not facts inherited
from an observer. An observer with confirmation lag must either declare a
larger anchor-age bound or delay scheduling; recompute all budgets accordingly.

Do not represent very large absolute timestamps only as floating point.
Store integer-plus-fraction centers/anchors; subtract integer origins before
forming small fractional distances. Use bounded phase accumulators and an
explicit integer-counter overflow policy.

## Local read and finite support

For a complete grain, let u=t-s:

    q = a + F_birth*u
    w(u,S) = 0.5*(1+cos(pi*u/S)), abs(u)<S; otherwise 0
    W(t) = sum_k w(t-s_k,S_k)
    y_grain(t) = sum_k w(t-s_k,S_k)*interpolate(x,q_k) / W(t)

No arbitrary (F-1)*T phase offset or generative startup term is included.
Common overlap normalization is explicit DSP, not fitted reference gain;
record its denominator and input/output levels. A division guard is required.
A guarded fallback is an observable loss of qualified grain coverage, not
evidence that the TD-PSOLA path worked.

For constant source period and controls, the synthesis interval is T_s=T_a/P.
Choose at least:

    S = max(T_a/F, T_a/P)

This gives both F*S >= T_a (at least a full source-period half-window) and
S >= T_s (synthesis coverage). S=T_a/P alone can truncate source support
when F<P. S=T_a/F alone can leave holes when F>2P.

For an equally spaced stationary train with S=T_s, adjacent Hann weights
sum to one. Increasing S cannot decrease those two weights on their shared
interval, so S>=T_s gives W>=1 once the train is complete. This is a static
coverage proof; it does not prove the intended envelope shape, absence of
alias products, or subjective quality.

The previous F500 support 2*T/F has geometric uncovered fraction
max(0,1-2*P/F); at P=0.5,F=2 this is 0.5. This explains a structural risk,
not the exact historical measured fraction.

## Changing periods and parameters

Local birth snapshots alone do not prove coverage under arbitrary changes.
A clock can run slowly between two fast-frequency endpoints: their centers
can be far apart while both birth supports are short. The companion script
constructs such a bounded-frequency phase trajectory; it is not an audio test.

Two sufficient, distinct implementation options are:

1. **Global support:** set every grain S >= T_s,max = 2*T_max. This also
   meets F*S >= T_a throughout the stated domain. Every adjacent center gap
   is <=T_s,max, so both neighbors span the gap and W>=1. It is simple but
   may keep roughly 126 grains active at once under the conservative global
   density bound; CPU and long-window coloration must be measured.
2. **Neighbor-finalized support:** once the next center is known, set
   S_k >= max(T_a/F_birth, s_k-s_(k-1), s_(k+1)-s_k).
   For each adjacent pair both supports then exceed their separation and
   W>=1. S_max remains 2*T_max, but the support cannot be changed after
   any affected left-edge output has been rendered. Waiting for that next
   center requires the larger lookahead below. This normally has far fewer
   overlapping grains, but that is not a measured resource verdict.

A third option may use a proved frequency/slew constraint, but the constraint
must be explicit and tested. Smooth-looking controls alone are not that proof.
Do not silently widen support after observing a failing case or replace a
coverage failure with a successful finite STFT output.

Snapshot F and its associated support policy for each grain. If F is changed
inside an existing grain, the read derivative becomes
F + (t-s)*dF/dt, not simply F. A different live-warp policy needs its own
equations and safety/quality tests. Pitch can continuously change the synthesis
clock without resetting phase. The resulting control-to-output response,
including scheduling delay and grain tails, must be measured and compared;
this note does not promise zero-delay automation response.

## Read-stencil, history and scheduling bounds

Let delta=s-a. Then:

    q-t = -delta + (F-1)*u

For the stated domain S_max=2*T_max and
E_max=max(abs(F-1)*S)=2*T_max. The future-read bound is E_max, not F*S;
the latter omits the advancing source cursor.

Catmull-Rom interpolation at i=floor(q) reads i-1,i,i+1,i+2. With history
containing absolute samples [n-H+1,n], check every actual stencil against
those bounds before indexing. Negative prehistory may return the declared
zero initial condition without indexing the ring. A positive overwritten
sample is not valid zero extension. Keep its failure/fallback reason visible.

Use a conservative four-sample arithmetic/stencil guard. If L_sched is the
maximum delay before a synthesis center in input-time coordinates is known,
a sufficient static/global-support budget is:

    D >= ceil(max(S_max + L_sched, E_max + 4))
    H >= ceil(D + A_max + E_max + 4) + 1

For neighbor-finalized support, a sufficient stronger scheduling budget is:

    D >= ceil(S_max + T_s,max + L_sched + 4)

The extra future interval finalizes each left edge before it is used. The
source-read bound and H formula remain the same. At a fixed rate choose D
for the entire declared range, not the current note or knob setting.

For A_max=T_max and L_sched=0, candidate round-number delays are:

    D_static = max(2048, ceil(2048*sr/48000))
    D_neighbor = max(2048, ceil(4096*sr/48000))

Both satisfy their respective sufficient budgets; neither is an automatic
quality choice. The generated table records exact per-rate H requirements.
At 192 kHz, even the smaller delay needs more than 16,384 history samples;
the neighbor option needs about 25,251. A 32,768-sample history per channel
covers this conditional domain, whereas the old fixed 16,384 ring does not.
If anchor age or scheduling lag is larger, this table no longer suffices.

Retain synthesis centers back through n-D-S_max, including unfinished future
grains. A conservative capacity is:

    M_s >= ceil((D+S_max+L_sched)/(sr/2000)) + 4

If analysis epochs are retained across the full H horizon, a simple bound is
M_a >= ceil(H/(sr/1000))+4. Across the tabulated rates, 1,024 synthesis and
512 analysis entries suffice for these bounds. Native occupancy and attempted
eviction of still-needed entries must confirm the implementation.

## Alignment, reset and declared path scope

At prepare, allocate/reset histories and report the actual D through the
existing SDK setLatency API. Delay the original 2,048-sample STFT fallback
by D-2048, and delay dry by D. Crossfade only aligned paths. Keep FFT size
unchanged unless its hard-coded eleven-bit reversal is also replaced/tested.
Measure reported delay and neutral impulse peak independently in every rate.

The SDK has a dynamic setLatency method but tailSamples is currently fixed
metadata. Do not keep an underestimated 2,048-sample tail by accident when D
grows; use an honestly conservative/unknown tail declaration until the whole
grain/fallback/Drive tail is qualified. The raw grain support gives a useful
finite tail bound D+A_max+E_max plus stencil margin; the STFT and DC blocker
also need their own tail observations.

Zero input after fresh reset must not create voiced grains or added startup
audio. Clear phase seeds, marks, denominator history, ring validity and
crossfade/observer state on reset and rate change. Preserve a declared
acquisition/unvoiced STFT fallback; classify its samples separately from
qualified grain samples. Do not fade stale grains back in after a gap.

With P=F=1 from reset, use a shared analysis/synthesis crossing and a=s.
Then every q equals t and normalized overlap reconstructs delayed input
where coverage is valid. Returning to P=1 after another Pitch value does
not automatically restore this phase relation; any relock/crossfade needs
an explicit transition contract rather than an abrupt reset.

These P,F bounds cover Transpose/Link-off only. Link can make effective
Formant span [-24,+24], hence F in[0.25,4]. Robot's effective target/source
ratio can exceed 2, and Quantize can slightly exceed the nominal semitone
ratio bounds. A later implementation must either derive those domains
separately or disclose/verify a different path. Finite fallback is not
proof of full-range TD-PSOLA coverage.

Sufficient support is not an antialias filter. At F>1, source content above
sr/(2F) can alias inside each resampled grain. Windowing and resynthesis add
further structure. Declare the bandlimiting/oversampling policy and retain
off-grid/high-band energy; interpolate-only safety cannot establish quality.

## Prospective native observations and tests

Use the existing SDK build and VoxShift host through DSP Lab. Any observation
build must agree with its ordinary own-native build on identical audio before
its private counters are trusted. This own-build check is unrelated to
bit-exact agreement with Little AlterBoy.

| Test | Required observations and scope |
| --- | --- |
| Five-by-five P/F endpoints/intermediates at 65,125,250,500,1000 Hz | Actual P/F, analysis/synthesis crossings, fixed cursor ticks, a/s/T/S snapshots, nonzero grain contribution, W minimum, gap/eviction/read-stencil counters. Test 48 kHz first; extend rate evidence separately. |
| Static spectrum and envelope | Unconstrained period candidates plus spectral-family/odd-line witnesses; known input-envelope movement and absolute levels. Correct clocks alone do not prove correct fundamental or envelope. |
| Support counterexample and abrupt/ramped observer/control changes | Exercise the exact chosen global/neighbor/slew policy, including its future-center finalization and zero-gap obligations. Injected clock fixtures are engineering tests, not ordinary-audio qualification. |
| Zero/reset/dirty reset/rate change | No added startup, no surviving stale grains or input, valid initial prehistory, complete state reset and finite actual output. |
| Modulated or amplitude-coded burst timing | Preserve content-marker spacing and source duration after the single declared D; do not infer this only from buffer length or a cursor counter. Retain raw timing. |
| All interpolation corners and repeated ring wrap | Check every four-point stencil and oldest/newest requested absolute index, at maximum support, source-anchor age and declared rate. Positive stale reads must be zero. |
| Unity since reset and return-to-unity histories | Verify delayed-input reconstruction separately from relock behavior; retain overlap values, output peaks and phase continuity. |
| Voiced/unvoiced/gap/reacquisition and asymmetric stereo | Retain per-channel path use, anchor age, contribution and boundary waveform observations; do not silently accept all-fallback operation. |
| Blocks 1,32,127,128,511 with explicit events | Same declared event sample boundaries and reset policy; distinguish host block snapshots from internally smoothed/grain-snapshotted controls. |
| Dry, wet and Bypass impulse paths | Report actual host delay plus measured path delays, and prove fallback/dry alignment at each supported rate. |
| Aliasing/headroom/resources | Raw harmonic and complementary energy, max peak/DC, active grains, processing time and memory; no invented perceptual or hardware pass follows from geometric safety. |

Prefer compact extrema/counters for broad cases, with selected traces and all
failed audio retained under the round's storage policy. All fallback and
unqualified intervals remain counted. Native measurements, reference closeness,
listening evidence and hardware qualification remain separate claims.
