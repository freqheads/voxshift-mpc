# F500 approved TD-PSOLA model declaration v1

Coordinator approved this architecture before source generation or candidate audio.
This replaces the earlier pitch-zero-only draft in response to the user's explicit
requirement for independent Pitch and Formant knobs. All F100–F400 inputs/results
are DEVELOPMENT. No F500 reserved manifest, content or audio was accessed.

## Parent, scope and 80 configurations

Exact parent: evidence/formant-400/sources/S003. VoiceEngine.h SHA-256:
9d74f91724597b638f1ef059c51c3c1a5fee56dbca0866e409cbd70e67a58933.
ReferenceWet.h: 821a79e1c2e91ac55683b5a0083f01057ef7cd9e7f73b2fa9144a795076962cb.
VoxShift.cpp: ab199ff8d1ed92cc9f3d0bcd422676861f0d74456fa5cd935bfb3c338e4bd15f.
plugin.json: 3f784e682141fe121de9f36013aa565b5ebc9b719c9444d3981d3bcc5536bbf5.
These match the F400 finalist source seal. S003-control and B088-control are
separate source-exact noneligible controls; no new grid row is an unchanged anchor.

Protocol: f500-tdpsola-waveform-velocity-dual-clock-v1. IDs T005–T084 follow the
Cartesian product order: observer, phase-velocity gain, frequency tau, inactive mode.

| Axis | Values |
|---|---|
| Full-rate waveform observer | quadratic maximum intervals; local normalized autocorrelation |
| Relative phase-velocity gain kappa | 0, 1/256, 1/64, 1/16, 1/4 |
| Frequency tau, ms | 0, 10, 40, 160 |
| Inactive dual clocks | advance held frequency; freeze/resume retained phases |

Only the experimental voice engine, new generator/tests/docs are changed. Keep
all historical modules, production source and framework immutable. Transpose
with Link off must use actual two-control voiced TD-PSOLA, including Pitch-only
and combined controls. Quantize, Robot and Link-on retain the S003 STFT path.
Neutral, dry, bypass, ABI/presets/state, wet color/startup and latency are preserved.
New controls/modes or a hardware/release/fidelity claim are outside this work.

## Independent analysis/synthesis clocks and source law

The source-time cursor is t=n-2048 and advances exactly one per input/output
sample. P=2^(clamp(smoothed Pitch,-12,12)/12) and
F=2^(clamp(smoothed Formant,-12,12)/12), so both lie in [0.5,2]. With Link off
P contains no Formant term and F contains no Pitch term. Keep inherited smoothing.
The waveform observer emits bounded base frequency f in [65,1000] Hz. Separate
persistent modulo-one phases advance by dpA=f/sr and dpS=P*f/sr. Thus analysis
spacing is T=sr/f and synthesis spacing is T/P, with unchanged output duration.
Formant affects neither clock; Pitch affects neither analysis nor its observer.

At each synthesis center s choose the latest retained persistent ANALYSIS CLOCK
epoch a<=s, require 0<=s-a<=Tmax=sr/65, and copy source-period snapshot Ta plus
creation-time pitch Pj into that synthesis mark. Do not snap a to a waveform
maximum, use current period retrospectively, or replace Ta with Ta/P.
For d=t-s, support is abs(F*d/Ta)<1, and:

    w = 1-abs(F*d/Ta)
    q = a+F*d+(F-1)*Ta+8.75*min(1,abs(smoothed Formant semitones))
    y_grain = sqrt(F)*sum(w*x(q)/Pj)

The fixed 1/Pj compensates synthesis density; it is not fitted gain. Pitch changes
line spacing while F changes the fixed local grain spectrum. For constant Pitch
zero from reset, use the SAME analysis/synthesis crossing event and a=s exactly,
including seed/gaps, until P first differs from one. Never reanchor when automated
Pitch later returns to zero. P1 then reduces exactly to the previous coupled
geometry, consistent with unchanged H1 and harmonic-order-minus-one phase history.

Predeclared corner: support length 2Ta/F and spacing Ta/P produce holes when
F>2P, e.g. Pitch -12/Formant +12. Measure the artifact/levels; do not silently widen
support, switch law or exclude the corner after results.

## New full-rate waveform observer, confidence and fallback

Keep S003 coarse YIN, 64-decimated hop and effective 100 ms voicing hold.
1. Maximum-interval observer: use causal positive-maximum search over 0.7–1.3
coarse periods, refine an interior maximum by three-point quadratic displacement
clamped to +/-0.5 sample. Consecutive maxima give Tobs; accept only [sr/1000,sr/65],
within [0.7,1.3] of coarse T, finite mean-square waveform energy >=1e-8.
2. Local-autocorrelation observer: at that same maximum-search cadence minimize
normalized squared difference over a two-coarse-period window, lags within
+/-6.25% of coarse T and the legal source-period domain. Denominator is the sum
of both segments' energies. Require finite energy >=1e-8 and Dmin<0.3, with a
bounded quadratic minimum refinement. Every window/neighbor has an independent
causal/retained read check. Reject unavailable observations rather than fill zeros.

On acceptance set f_target=sr/Tobs. Use two consecutive accepted waveform epoch
timestamps within one activity run for RELATIVE phase-velocity innovation:

    e = wrap_half(-(pA(a_j)-pA(a_previous)))
    c = kappa*e*(sr/Tobs)
    f_base += alpha*(f_target-f_base)
    alpha = 1 if tau=0 else 1-exp(-1/(0.001*tau_ms*sr))
    f = clamp(f_base+c,65,1000)

This is never absolute-phase locking. Stable pA at waveform epochs has zero
relative innovation for every retained history offset. Agent001's new suffix
windows show essentially no differential drift; absolute locking would erase
that evidence. No numerical gap drift, ratio clock, recording labels or target
output fitting is used. The new incommensurate gaps do not identify a unique law.

A running mean square over W=round(Tcoarse), clipped [1,ceil(sr/65)], gates at
1e-8; recompute only when W changes, guarding all reads. Observed-active is raw
YIN voiced AND this signal gate. Inactive invalidates interval/phase pairs,
clears c, freezes f_base, and advances both clocks at held f or freezes both
according to the declared axis. Effective voicing separately gates emission.
If active with no accepted observation for 3*Tcoarse samples, target bounded
coarse YIN frequency and clear c without resetting phase. Rejecting one fresh
observation otherwise retains the accepted target/correction. Before first trusted
observation the inherited STFT supplies wet audio and no new grains are emitted.

## Seed, sample order and phase-history validity

Reset clears all new observer, history, clock, target/correction and first-seed
state along with the inherited reset. First trusted Tobs seeds only once from
latest observed maximum a0, requiring 0<=n-a0<Tobs. Set pA=(n-a0)/Tobs and
pS=frac(P*(n-a0)/Tobs); add analysis a0 and synthesis a0+k*Tobs/P<=n, at most two
initial synthesis centers for P<=2. At P1 use exactly the a0 event. Later onset
clears live mark/observation pairing as declared but never reseeds clocks.

Per sample: store input/update tracking and energy gate; advance seeded clocks
using prior accepted targets; create analysis then synthesis crossings; store
pA history; process due observations/update targets for next sample. Seed replaces
that sample's normal advance. Normal crossing timestamp is n-remainder/increment,
within (n-1,n]; at most one crossing per clock/sample. Both phase arrays stay
modulo one; max synthesis increment is 0.25 at 8 kHz.

Phase history starts ONLY at the actual seed sample. Cyclic interpolation uses
a wrapped neighbor difference and requires both neighboring timestamps at/after
seed, retained and <=n. Both waveform epochs in any relative innovation require
complete valid stencils. Reject unseeded/unavailable pairs; never interpolate
pre-seed zero state. Each channel has independent new state.

## Causal bounds and rings across SDK 8–192 kHz

Use separate 512-analysis and 1024-synthesis rings with logical traversal.
Prune synthesis centers only once s<n-N-2*Tmax-4, beyond the largest possible
support under F>=0.5. Prune analysis epochs only before n-N-3*Tmax-4. Existing
synth marks copy a/Ta/Pj; newly created s is within one sample of n (or Tmax at
seed), and accepted a is at most Tmax older. Thus pruned analysis cannot be needed.

Minimum synth spacing is sr/2000. Capacity bound:
ceil((N+2*Tmax+4)/(sr/2000))+2 <=577 at 8 kHz; <=150 at 48 kHz.
Analysis bound ceil((N+3*Tmax+4)/(sr/1000))+2 <=305 at 8 kHz.
The chosen rings cover abrupt slow-to-fast and P2 transitions, not only steady
pitch. Test these bounds against actual native stored/active marks.

For abs(t-s)<Ta/F and 0<=s-a<=Tmax:
E=Tmax+abs(F-1)*(1+1/F)*Tmax+8.75 bounds abs(q-t).
Require E+3<N and N+E+3<History=16384 before grain activation; worst E at 48 kHz
is1854.903847 samples. Keep the exact existing independent four-sample causal/
stale cubic rejection. Observer window+lag <3.0625*Tmax+neighbors fits History
even at192 kHz, but its individual retention check remains mandatory. Higher-rate
source-bound failure explicitly uses inherited STFT. Fidelity study is48 kHz.

Keep S003 zero-extension activation: effective current voicing, source bound and
at least3 synth marks, without a new delayed-support gate. Unsupported acquisition
can blend toward zero before delayed t has marks. Measure it; observer confidence
and scalar bounds do not imply robust onset or reference automation equivalence.

## Required actual native preflight before broad development

Seal fixture recipe, regions and formant measurement bands in preflight code
before first candidate audio. Use SDK Builder and existing DSP Lab transport/
disposable workspace; no copied generic harness or installation. Required checks:

- All80 native builds, finite bounded-input renders, exact neutral/dry/bypass,
  deterministic replay and meaningful variable blocks/state/history.
- Instrument phase/observer/source guards; no pre-seed phase reads or future
  crossings; exact P1 A/S seed/normal/gap/reacquisition timestamp identity;
  first-seed-only behavior and independent channel state.
- Actual8/48/192 kHz fast/slow plus P0.5/P2 transitions: no overwritten active
  marks; legal periods/counts; independently verify pruning and source bounds.
- Pitch {-12,0,+12} x Formant {-12,0,+12} actual tone/vowel audio: expected
  fundamental within5 cents; pitch spread across Formant <=2 cents. Measure
  steady regions after acquisition, retain all absolute scalars.
- A declared harmonic vowel with known broad resonances: F moves envelope peaks
  by its requested ratio/direction; changing Pitch at fixed F preserves their
  positions within one output harmonic spacing plus5% of expected center.
  Include the F>2P hole corner and report levels without gain fitting.
- Fixed input/output length/time cursor and block identity; explicit acquisition,
  release, silence and tail observations. Preserve every failure and declare any
  substantive correction before new output, with no hidden successful-case retry.

Agent004 owns210-case development (22 natural/132 primary shifted) and the new
thin adapter. Success audio cleanup requires independent two-pass metric/manifest
verification; retain all scalars/hashes and failure audio. Model API:
load_candidate(path,id)->(module,manifest,row), validate_project(row,manifest)->
stable source identity. Separate exact controls are noneligible. No primary grid
render begins until generator identities and required native preflight pass.

No model generation, build or candidate audio preceded this declaration.
