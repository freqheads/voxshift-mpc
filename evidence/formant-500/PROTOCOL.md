# F500: independent TD-PSOLA pitch, formant and source time

This is a NEW user-requested 100-agent round, based on research commit
9a69337ce1ea06d95eaa67ff705db175c52d78bb. Actual successful agent launches are
recorded after the tool response; resumes never increase the count. Concurrency
is bounded to the coordinator plus three workers.

The objective remains isolated-formant fidelity to normally licensed Little
AlterBoy 5.5.4.18982 VST3. The user's additional explicit requirement is actual
TD-PSOLA separation of Pitch, Formant and input-time progression. A low scalar
score does not establish sonic identity, perceptual equivalence or release/MPC
qualification. Production and installed plugins are outside this experiment.

## TD-PSOLA implementation and knob independence

The native experimental engine must implement separate persistent analysis and
synthesis phase clocks. Analysis follows the observed input period; synthesis
advances at P times that frequency, where P=2^(Pitch/12). The fixed source-time
cursor advances one sample per output sample, with the declared 2048-sample
processing delay; Pitch does not change duration. Formant F=2^(Formant/12)
controls the local within-grain source resampling/window, independently of P.
At P=1 the clocks coincide, preserving coupled source/center phase geometry.
The exact equations, observer grid, confidence, reset/voicing policies, causal
source bounds and minimum-rate ring capacities are declared in
`agent002-proposal.md` before generation. The approved revision has SHA-256
a083e09e67751295b7570ef03ccf60ba4735babde97b613866b5b99344155bad.

Transpose with Link off must use TD-PSOLA for valid voiced Pitch-only,
Formant-only and combined settings. Other modes and intentional Link behavior
must be explicitly documented. Native instrumentation must demonstrate that
the actual compiled path runs. Metadata readback alone is insufficient.
Pitch/formant combination tests must retain input/output duration, measure F0
against P and spectral-envelope behavior against F, and disclose low-confidence
and support-hole corners. No post-result support widening, fitted normalization
or undisclosed fallback may hide an artifact.

The new waveform-conditioned period/relative-phase-velocity observer is motivated
by normal audio I/O, not identified vendor equations. F500's 32 diagnostic pairs
and four explicit repeats reject a simple formant-ratio clock; phase history
remains while the suffix is stationary. Absolute-phase reanchoring would erase
that history. Only readable metadata and normal licensed audio I/O are used;
protected implementation inspection, licensing hooks, unpacking and patching
are outside this work.

## Development data, measurements and storage

ALL F100–F400 inputs, outputs and formerly reserved data are now DEVELOPMENT.
The four suites contain 30 inputs: 22 natural and eight synthetic, each at
Formant -12,-6,-3,0,+3,+6,+12, totaling 210 cases per configuration. Primary
cases are the 22 equally weighted natural inputs at six equally weighted
nonzero formants (132). Neutral and synthetic rows have zero primary weight
and remain reported. Pitch 0, Drive 0, Mix 100%, Link off, Transpose, Output
0 dB and bypass off remain explicit and read back at 48 kHz/block 128.

Use known-source original, B088 and exact S003 binaries and verified existing
reference archives. S003 is an average-error improver, not a qualified release.
Retain both raw and independently calibrated fixed-neutral-offset views; one
offset per processor applies to every case. No per-case gain, delay, phase,
polarity fitting, normalization, silent trimming, missing-case imputation or
hidden retry is allowed. Historical byte agreement retains only its original
fixture scope and does not retroactively prove unknown executable sources.

The primary descriptive score is mean 0.5*(residual RMS dBFS delta + spectral
magnitude RMSE dB delta) versus B088. Lower improves. Keep both means, absolute
metrics, original/S003 results, per-suite/input/direction groups, medians, worst
cases and every regression. Development eligibility is a complete non-control
configuration with a negative mixed mean; it does not imply fresh qualification.

The declared native family has 80 configurations, T005–T084, plus separate
source-exact S003/B088 controls. Full source/manifest/generator/runtime/build
identities and successful native finite/pitch/knob/reset/causality preflight must
precede the scored grid. No historical code or protocol is rewritten.

With limited free disk, SUCCESSFUL broad-search audio is explicitly disposable.
DSP Lab owns each audio workspace. Every case is rendered once and receives
an independent second read of raw/fixed metrics, finite length, physical control
readback and file/input/output/reference identities before cleanup. Keep exact
study/capture manifests, all scalar metrics and hashes, source/build/native
artifacts and the retention decision permanently. Reports must state that
disposed audio is unavailable for later rehash; a digest is not retained audio.
On any error, preserve the entire partial workspace before cleanup, mark the
configuration unrankable and retain its failure. Do not overwrite or silently
repeat it. No prior-round audio is deleted. Fresh and selected diagnostic audio
remain local for auditing/listening.

SDK Builder and DSP Lab provide shared build/host/transport, I/O, hashing,
signals/metrics, workspaces and listening mechanisms. VoxShift keeps its DSP,
ABI/control mappings, case/retention policy and acceptance rules. Reusable
infrastructure must not be copied into a parallel plugin-local harness.

## Selection before new reserved access

Select at most three distinct exact eligible native binaries: lowest primary
mixed mean; smallest worst natural shifted component regression across BOTH
original and B088; and an additional mechanistic alternative. Deduplicate.
The mechanistic slot additionally requires both mean components below zero
against B088, so a phase score cannot justify a mean spectral regression.

Before candidate diagnostic renders, declare a subset as the deduplicated union
of up to eight lowest-primary and eight lowest-worst eligible configurations.
Use the existing F500 diagnostic reference/input board, with no new reference
capture: baseline, three incommensurate gaps and 125/500 Hz conditioning at
Formant +/-3. Compare all 20 H2/H3 condition-minus-baseline phase contrasts
using the same coherent 250 Hz frames144000..240000, channel0. Phase reliability
requires >=-80 dBFS and within60 dB of the strongest measured harmonic.
Missing/unreliable contrasts make a model unrankable; no contrast dropping or
fitting. The diagnostic has zero primary weight and supports only that subset.
If no eligible model/extra alternative exists, do not force a finalist.

## Independent new reservation and unchanged qualification

Only agent003 prepared the new private reservation. Its public manifest digest
is 867cdf7ef9ab7372c7f9b6642132e8f2faf1ab85676139330e2c700cbe982467.
Root/optimizers must not access individual source identities, private contents,
prepared audio or reserved outputs until at most three exact finalists and
complete source archives/binaries/build/compiler/backend/SDK/runtime/reference/
adapter/protocol artifacts are sealed. A public-only independent attestation
must precede private access.

Six new unstacked dry-tagged stems span six unused song groups but FOUR new
collections/conservative broad groups, with TWO within-collection linked pairs.
They do not establish six independent singers, sessions or library origins.
Use the fixed first two seconds at original levels/native silence, explicit
48 kHz stereo float32 resampling, and two fresh seeded diagnostics. No activity
selection, normalization, fades or source edits. All prior raw/canonical PCM,
prepared identities and identifiable families are excluded as documented by003.

One new licensed reference campaign supplies original, B088, secondary S003
and every frozen finalist. All eight inputs use seven formants, fresh instances,
250 ms silence preroll and a one-second tail. No discarded warmup. Retain raw
and fixed offsets, reported/measured delays, readbacks, all failures and before/
after identities. S003 secondary results cannot alter eligibility or tie-breaking.

Fresh primary qualification is unchanged: six natural inputs times six nonzero
formants (36 cases); BOTH component means strictly below zero against BOTH
original and B088, and EVERY natural shifted component regression <=+1.0 dB
against EACH comparator. Missing, nonfinite or failed cases prevent qualification.
No post-access retuning, replacement, reselection, exclusion or relaxed criteria.
S003 comparison remains descriptive. If none qualifies, keep B088 as research
incumbent and the released original as production default. No automatic install,
merge or promotion follows any numerical ranking.

Actual native neutral, two-knob independence, ABI/state/invalid-control, stereo,
transitions/reset, rate/block/resources and level/tail gates remain distinct.
Inherited strict failures remain failures. Blind preparation uses a predeclared
shared case set, unchanged captures and private keys outside public sessions/Git;
without responses there is no listening verdict. Commit code/docs/scalars only,
never audio, vendor binaries, private input identities or blind maps/keys.
