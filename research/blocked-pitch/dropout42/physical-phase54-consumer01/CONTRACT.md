# Physical-phase54: captured target rate and observable birth phase

This source-only, default-off candidate derives from frozen Capture50 +
Source51 engine `3a44f5c2...`, not Released53, Fresh52 or an admission change.
The source tracker remains `244125e1...`. No production source, default, pin,
installed plugin, Git state, media or device is changed. No C++ preprocessing,
compilation, witness execution or rendering has occurred in this source task.

## Physical equation and scope

For a component at source harmonic h of captured cycle rate f, target playback
at cycle rate P*f produces physical component frequency h*P*f when uncapped.
The same physical 220 Hz input may occupy h1/f220 or h2/f110. At P=.5 both must
produce physical 110 Hz. Source51 already uses captured-rate source prediction;
its target still uses the smoothed global output carrier.

Physical54 gives each accepted generation an independent raw target carrier.
It advances once per distinct valid storage slot, after original global/source
clock advancement and before capture, by `min(.45, P*sourceHz/Fs)`. A newborn is
seeded later on its capture tick and first advances next tick. Retune never
reanchors it; valid clocks continue through release/inaudible reads; reset
clears it. Global carriers and source51's clock remain literal.

At birth, let Aold[ch] be the old target-model complex partial at this sample,
including its own carrier, unchanged offset and actual would-be blend weight.
For a matched physical component and new harmonic h, choose a phase adjustment d
such that:

    arg(Cnew[h]) + 2*pi*h*(O(c) + offsetNew + d) = arg(Aold) modulo 2*pi

The shared pure solver computes the common stereo physical delta and divides
it by h, choosing the integer root nearest the declared seed O(c)+offsetNew.
The raw newborn carrier becomes wrap(O(c)+d); the reader still adds offsetNew
exactly once. For a pure even-harmonic table, the h2 half-cycle root ambiguity
is unobservable. Significant incompatible harmonics must not be silently
rotated under that assumption.

The first controlled objective is physical-phase/frequency continuity across
the original forced 220↔110 representation changes. The existing 51 wet peak
is already near the correct tone level; lower peak alone is not success.
There is no claim that an internal subharmonic label alone proves correct
rendered pitch, natural F0 or sound quality. Prior wrong-note/signal failures
remain failures.

## Observable correspondence, stereo and fallback

VoxShift owns these explicit, untrained policy choices:

- Retain the first 64 non-DC actual target coefficients per generation/channel.
  They are in common2048 FFT scale across every N. Physical positive-partial
  amplitude is 2*C/2048, never 2*C/N. The old mixture uses common coefficients
  directly, so changing N does not change its relative weights.
- Captured bases must admit a lowest-cost coprime ratio with factors 1..4,
  agreeing within 2 cents. Every nonzero-weight old generation must support
  that same physical lattice. Unrelated notes are not coerced into a match.
- A generation's supported source lattice is the gcd of every source FFT bin
  above max(1e-12, .001*its channel source peak), across nonquiet channels and
  the full accepted source harmonic range. A selected harmonic must divide
  that lattice in every contributing old/new generation. Thus old h1/new h2
  can match a coherent two-cycle representation, while a genuine new strong
  110 Hz fundamental plus 220 Hz harmonic cannot masquerade as that case.
- Among supported common partials, select the strongest qualified normalized
  stereo product; ties retain the lower physical harmonic. The shared solver
  uses explicit magnitude1e-12, relative magnitude.001, coherence.99 and
  maximum channel discrepancy1/36 cycle bounds. Per-channel products preserve
  coherent antiphase stereo; conflicting channels remain unqualified.

These checks describe finite captured spectra, not a true-F0 oracle or proof
of stationarity. A source with no supported common partial, a weak fundamental,
incompatible stereo, unrelated basis or capped output clock remains explicitly
unqualified. No fallback frequency or phase is invented.

The old mixture is snapshotted before tentative inactive-slot reuse. It uses
the existing blendWeight() for what the old model would render on this tick,
with already-advanced own carriers. It is eligible only while cycleValid_ is
true AND voicedWeight_>0. A fully released or invalid/stale model never supplies
an audible phase anchor. On any unqualified birth, the raw carrier keeps the
declared global-O seed and the status remains visible. This preserves a clear
fallback, not a continuity/quality certificate. The reference is the target
model before later gain/innovation/drive/mix/bypass processing.

## Source changes and atomic metadata

`VOXSHIFT_TEST_PHYSICAL_PHASE54` and the separate read-only coefficient-cache
flag `VOXSHIFT_OBSERVE_PHYSICAL_PHASE54` both default0 and accept0/1. Clock54
requires observe54, Capture50=1, Source51=1, explicit realtime/APPLIED48 test
access, runtime3/backend6, no hybrid and ordinary table storage/reads. Other
target clocks, entry policies and current-input oracle are separate experiments.

The coefficient cache stages the actual accepted target-loop values, without
recomputing FFTs, envelopes or readers. These are the constructed coefficients
before inverse FFT and Float32 table narrowing, not a recomputed transform of
the stored table. Both target channels must pass their
original construction checks before cache metadata replaces a generation's
cache, including retunes. The original source/target arrays and arithmetic
expressions, geometry, capture/retune cadence, controls/P/F law, detector/gates,
source51 clocks, gain, blend, release, drive/mix and output queue remain literal.
Only target reader phase arguments change under the active clock flag.

There is no callback allocation, lock, I/O or thread in this code. Added bounded
coefficient/lattice work and transcendental cost have NOT been timed. This is
not a callback-budget or concurrent-project qualification.

The reusable stereo root solver is authored in the DSP Lab experimental source
root recorded in source-plan.json, with its API guide and durable unified patch.
It is not vendored into VoxShift includes, installed, published or selected by
a production pin. The consumer keeps only this voice correspondence policy and
topology. Future production integration requires the maintained published DSP
Lab pin and complete-consumer verification.

## Required controlled pilot and important safety limit

Root/runner must review the exact source and separate execution plan first.
Use only the existing single scripted physical220 sine, unchanged original
controls/requests/source clocks, 44.1 kHz/128 and production arithmetic. Proposed
roles are frozen51, physical54 header clock0/observe1, and clock1/observe1, each
TRACE0/1. Observation-only must bridge frozen51 complete PCM/common243 and
TRACE pairs exactly before interpreting the new coefficient fields.

Protect source prediction/reads, gain/innovation, detector/global/capture state,
actual construction/arrays/target energies and controls. Target phases/reads,
outModel/periodic/wet/output may change. Every unqualified/undefined phase is
retained as such. Record actual C_h real/imaginary, h, own/global carrier,
offset, sourceHz, current P and birth status/harmonics/coherence/delta.

For each role/edge use a predeclared fixed pre-switch frame, take the actual
old target complex partial there as a causal anchor and continue at110/Fs.
No fitted phase, delay, polarity or gain is permitted. Preserve raw unfitted
outputs separately. Ideal coefficient/carrier phase does not certify inverse,
Float32 or sinc-reader waveform error. The mathematical positive/null witnesses are source in
witness54.cpp and WITNESSES.md; neither has been executed by this author.

The FIRST LOW-TONE PILOT deliberately preserves the original live-hz Nyquist
predicates to isolate rate/origin and keep target arrays exact. That bound does
not describe general per-generation playback after a basis jump. Before any
all-parameter/production claim, a separately qualified coherent bound must use
the actual captured-rate/clamped playback frequency, with above/below-Nyquist,
Pitch±12, high-band and output-cap controls. The current candidate is not safe
to promote across all parameters merely because a low-tone witness passes.

Both phase flags remainfalse; absolute Quantize/Robot, independent-note stereo,
natural-vocal onset, earlier admission gaps, released53, hardware, listening and
zero-miss performance are outside this first pilot. All prior failed phase and
natural quality results remain retained. No default change, install or audition
is authorized by this source package.
