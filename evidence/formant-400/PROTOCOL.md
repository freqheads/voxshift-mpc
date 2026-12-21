# F400: tracker, acquisition and retained epoch phase

Objective: improve isolated shifted-formant fidelity to the installed normally
licensed Little AlterBoy VST3. Pitch 0, Drive 0, Mix 100%, Link off, Transpose,
Output 0 dB and bypass off remain explicit, with checked physical readback. A low
metric does not establish sonic identity or listening/hardware acceptance.
The production processor and installed MPC plugin remain unchanged.

F300's global/onset zero-origin clock variants failed development. Its P001
read advance improved mean error but failed individual-case bounds. This round
tests grain-only tracker update rate, period smoothing, voiced-state hold and
a persistent clock initially seeded from the first valid waveform peak. Public
metadata motivates hypotheses without identifying vendor equations. Protected
vendor implementation, licensing internals, decryption/unpacking and hooks or
patches are outside this work. Licensed audio I/O and readable metadata suffice.

## Development data and unchanged measurement meaning

All F100/F200/F300 inputs and outputs, including former reservations, are now
DEVELOPMENT. The combined matrix has22 inputs:16 natural and6 diagnostics, each at
formants -12,-6,-3,0,+3,+6,+12, for154 cases at48 kHz/block128. Each natural input
and each of six NONZERO formants receives equal primary weight (96 cases).
Neutral and diagnostic cases have zero primary weight and remain separately
reported. Raw and independently calibrated fixed-neutral-offset views are
retained, including every absolute component and individual regression.

The descriptive primary mixed score is the mean of changes in residual RMS
dBFS and spectral magnitude RMSE dB against known-source B088. Lower improves;
the two component means remain separate. Preserve means by suite/input/sign,
medians, worst cases, improvement/regression counts, all failures and the full
original-comparator results. P001 and the new availability-only P001 control
separately identify inherited timing and safety-correction effects.

Use complete existing known-source original/B088 builds and archives; do not
substitute historical unlinked binaries. Their196 development-case sample
agreement has its original fixture scope, with no retroactive source proof.
F300's comparator 56-case summaries use those same exact binaries. Every new
candidate uses all three unchanged reference archives and exact input hashes.
DSP Lab owns capture/reuse/metrics/workspaces/provenance; the existing SDK
Builder owns compilation. Plugin-specific matrix, source controls, meanings
and thresholds stay here. Do not copy shared transport/metric infrastructure.

No gain, phase, polarity or per-case delay fitting, output normalization,
silent trimming, failure replacement, hidden retries or threshold substitution.
One independently measured neutral-impulse offset per processor applies across
all formants/inputs; cross-suite offsets must agree. Preserve raw discrepancies.

## Model declarations and selection

The model author records an explicit pre-render amendment from the tracker-only
draft to 80 variants: 2 epoch policies × 4 grain-tracker hops × 2 period-smoothing
times × 5 voiced-hold times. Exact B088/P001 source controls and availability-only
P001 are outside the grid. No exact control is presented as an improvement.
Generator/source hashes, equations, reset/state semantics, causal/stale sample
bounds and native synthetic checks precede candidate evaluation. Production
sources stay unchanged. Later adaptive development amendments must precede
new outputs, retain earlier declarations/outcomes and avoid reserved access.

Development eligibility requires a non-control candidate's primary mixed mean
against B088<0; this is not fresh qualification. Select at most three distinct
exact finalists: lowest primary mixed mean, smallest worst shifted component
regression among eligible candidates, and an additional eligible mechanistic
alternative supported by declared harmonic/phase diagnostics. Deduplicate slots;
do not force a third, relabel controls, or claim unmeasured harmonic superiority.
Report development component means and case guards regardless of selection.

## Independent reservation and gates

Agent 003 alone prepares new unused material and publishes only broad metadata,
schema and private-manifest hash before freeze. Source/family independence
limits are explicit. Root/optimizers do not see source names/hashes/audio until
at most three complete finalist source archives/binaries, comparators,
compiler/SDK/runtime code, input-manifest hash and protocol are sealed. Missing
mandatory artifacts block reserved execution. No post-result retuning,
replacement, exclusions, reselection or relaxed criteria. New tuning after
access makes those inputs development and requires another reservation.

Fresh qualification retains F300's criterion: six natural inputs × six nonzero
formants (36 cases); BOTH mean residual and mean spectral deltas strictly<0
against BOTH known-source original and B088, and EVERY natural shifted
component regression<=+1dB against EACH comparator. Any missing/nonfinite/error
case prevents qualification. Neutral and two diagnostics remain secondary.
Rank qualifying finalists descriptively against B088; if none qualifies,
retain B088 for research and the released original in production. No automatic
default promotion or deployment follows from a metric ranking.

Functional ABI/state/invalid-control, neutral/latency, stereo, transition,
rate/block/resource and level/tail gates remain distinct. Preserve inherited
NaN-control/startup issues rather than masking them. Blind preparation uses
unchanged captures and private answer keys outside public sessions; without
listener responses there is no listening verdict. Keep audio/vendor binaries
and private keys local, and commit only code/docs/scalar evidence. Record 100
distinct actual agents; resumes are not additional agents. Concurrency is
bounded to root plus three workers.
