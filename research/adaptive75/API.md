# Verified-family guard API

This describes the uncompiled [source proposal](HYPOTHESIS.md). The
VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD macro defaults to0; ON requires HD1 and
EXT1. The tracker still accepts chronological caller-filtered mono analysis;
no truth, expected-pitch, renderer or output queue is added.

## Lifecycle and geometry

prepare(settings) allocates history and prepares the fixed32-age grid and
16-tap/256-phase sinc reader only in the suspended setup role. Heap-staged
preparation avoids a large setup coefficient array on the MPC audio stack.
Invalid/insufficient geometry, overflow or preparation failure throws. Failed
prepare need not preserve the previous preparation.

On a valid tick, increment the source clock and store the exact filtered input
before either detector advances. The history disables write-side magnitude
zeroing. **Age1 is the just-written input.** Future/unwritten support is refused.
reset clears samples, clocks, counters and the last observation without
allocating; prepared capacity, coefficient bank and reference ages remain.
Serialize all instance operations and borrowed queries.

Prepared-geometry queries and fixed policy constants are:

    std::size_t verifiedFamilyHistoryCapacity() const noexcept;
    const std::array<double,32>& verifiedFamilyReferenceAges() const noexcept;
    static constexpr double verifiedFamilyMinimumReferenceEnergy() noexcept; //32*1e-10
    static constexpr double verifiedFamilyMinimumNormalizedShort() noexcept; //1e-6
    static constexpr double verifiedFamilyScoreFactor() noexcept; //4

The age array borrows instance state. These expose prepared geometry and
constants, not independent readiness or user controls.

## Counter meanings

Original71's six and extension74's thirteen counters describe **proposal
stages** under guard75 ON. Do not require their old sum to equal final reranks.
Existing74 still uses old-six same-call route snapshots internally. The new75
guard instead uses selection snapshots and actual scores; none of its new
cumulative counters is a policy input.

    const VerifiedFamilyGuardDiagnostics&
        verifiedFamilyGuardDiagnostics() const noexcept;

Copy this borrowed state in the serialized processing role before reset.
Fields since prepare/reset are uint64_t:

| Field | Meaning |
| --- | --- |
| proposedPublications | Final71/74 lag differs from the pre71 earliest lag |
| proposed71Publications | Original71 supplied the final proposal |
| proposed74Publications | Original71 did not rerank;74 supplied the proposal |
| acceptedPublications | Finite usable evidence passes both fixed predicates |
| vetoedPublications | Usable/non-silent evidence fails floor or factor |
| refusedPublications | Evidence cannot be used safely |
| refusedFamilyPublications | Unvoiced/nonfinite/nonlonger or invalid m |
| refusedSupportPublications | Declared past support is unavailable |
| refusedScorerPublications | Shared scorer/read/numerical result is unusable |
| refusedReferenceEnergyPublications | Usable score's sparse reference energy fails32*1e-10 |
| readRequests | Actual shared scorer reader invocations |
| successfulReads | Those returning supported finite samples |

periodMultipleProposals is an array of seven counts, indexed by m-2.
Partitions are:

    proposed = proposed71 + proposed74
    proposed = accepted + vetoed + refused
    refused = refusedFamily + refusedSupport + refusedScorer + refusedReferenceEnergy
    sum(periodMultipleProposals) = proposed - refusedFamily
    successfulReads <= readRequests <=96*(proposed-refusedFamily-refusedSupport)

Usable comparisons have32 completed pairs and96 successful reads. Refused
comparisons retain actual partial work, never claiming all pairs completed.
The sparse energy condition is additional to full-window YIN silence handling.
A shared zeroReferenceEnergy failure is classified as refusedScorer; the
refusedReferenceEnergy route requires a usable finite but insufficient energy.

## Last-publication observation

    const VerifiedFamilyGuardObservation&
        verifiedFamilyGuardObservation() const noexcept;

This borrowed state describes the **last full-range publication**, not every
subsequent tick. Explicit samplesSeen/estimateSample identify that publication.
At every publication the record is cleared and its flag/clocks initialized.
Reset clears ordinary fields and sets the shared residual unavailable with
NaN score fields. Unavailable values are not zero errors.

The record retains earliest/proposed lags, periods, frequencies and confidence,
proposedBy71, integer
multiple, derived short period, pair count, written sample count, reference-age
endpoints, maximum readable age, actual read counts and successful minimum/
maximum tap ages. Its shared PeriodResidualComparison contains status, common
energy, short/long squared errors and normalized values, completedPairs and
readCalls.

Disposition order is fixed:

    0 notProposed
    1 accepted
    2 vetoedResidual
    3 refusedFamily
    4 refusedSupport
    5 refusedScorer
    6 refusedReferenceEnergy

Only disposition1 keeps the proposal. Dispositions2..6 restore the exact
earliest RollingYinResult/lag. No second family is tried.

## Probe adapter

observer75.py.build() derives probe75.cpp from the frozen74 source hash.
All original227 field expressions, calculations, curve writes and loop
statements remain. The one added statement logs guard observations after the
existing curve write; removing it recovers the original74 loop byte-exact.

    probe75 RATE 128 TRACE_PATH CURVE_PATH GUARD_PATH < input-stereo-f32

Use the common CLI for baseline/OFF/ON at44.1/48kHz and128frames, with original
finite Float32 input/frame bounds. The tracker receives actual engine70Hz–15kHz
filtered/reference-selected analysis, not truth or the audible full-band
signal. Guard OFF produces an empty GUARD_PATH. ON writes one JSONL row per
actual proposal with source/estimate/frame clocks, stage, disposition, periods,
pair/support/read geometry and shared scores/status. Every nonfinite score is
JSON null, never zero. Aggregate these local records and remove them using the
runner's DSP Lab workspace; do not publish dense publication sequences.

Final metadata keeps71/74 schemas and adds guard_schema
"voxshift-adaptive75-metadata-v1", guard_selector, initial/final reset checks,
guard_observation_records, guard_history_capacity, guard_reference_ages,
guard_diagnostics and guard_period_multiple_proposals. It records disposition/
status names, sinc16/256/cutoff1.0/pair32 policy and prior proposal-stage meaning.
Counter/geometry state is copied before reset. These passive observations
provide no callback CPU or latency result.
