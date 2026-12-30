# Experimental nested-family API

This contract applies only to the isolated generated77 tracker. The shipping
processor does not expose it. Read [qualification limits](HYPOTHESIS.md) before
using a source-level observation as evidence about sound or deadlines.

## Selection and lifecycle

`VOXSHIFT_RESEARCH_NESTED_FAMILY_RECHECK` accepts0 or1, default0. Enabled
selection requires `VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD=1`, whose original
71/74 requirements remain in force. Invalid compositions fail preprocessing.
Omitted/0 excludes all77 fields and statements.

`prepare(settings)` follows the original tracker setup contract. When77 is
enabled it additionally requires an integer midpoint strictly inside each
neighboring pair of the32 original reference ages. It throws
`std::invalid_argument` if63 distinct references cannot be formed. It neither
extends the reference endpoints nor requests more history. The prospective
experiment covers44,100 and48,000Hz, not every accepted75 setup.

Prepare and reset are serialized setup operations. Tick, observation access
and diagnostic access allocate and synchronize nothing. The77 getters return
borrowed const references owned by the tracker; they are not safe concurrent
queries of an audio-mutated object. Copy them while owning its processing role.

## Observations

| Method | Result and units |
| --- | --- |
| `nestedFamilyReferenceAges() const noexcept` | Borrowed `array<double,63>` of prepared ages in samples; increasing into history, age1 is the current filtered sample after write. Reset retains geometry. |
| `nestedFamilyRecheckObservation() const noexcept` | Borrowed last full-range-publication observation, described below. |
| `nestedFamilyRecheckDiagnostics() const noexcept` | Borrowed cumulative counts since reset, described below. |

`NestedFamilyRecheckObservation` contains:

- `attempted`: the original75 residual predicate vetoed after its family,
  support, scorer and energy checks passed.
- `rescued`: the extra63-pair score satisfied the fixed recheck predicate.
- `samplesSeen`: the tracker sample clock of that attempt, in samples after
  accepting the current input. Zero when not attempted.
- `readRequests`, `successfulReads`: counts for extra reads only, at most189.
- `residual`: shared `PeriodResidualComparison`; score units, status and failure
  NaNs follow DSP Lab's API. Never treat an unusable result as zero error.

Each full-range publication clears this observation first. Nonpublication ticks
retain the last publication; consult the tracker clocks to establish its age.
Reset clears the observation and its shared score becomes unusable/NaN.

`NestedFamilyRecheckDiagnostics` contains cumulative `attempts`, `rescued`,
`retainedVeto`, `refused`, `readRequests` and `successfulReads`. An unusable
extra score increments `refused` **and** `retainedVeto`; the former is a subset,
not another disjoint disposition. Required identities are
`attempts = rescued + retainedVeto`, `refused <= retainedVeto` and
`successfulReads <= readRequests <= 189 * attempts`.

The original75 disposition and accepted/vetoed counters now describe the final77
decision. Its32-pair residual and read counters remain literal original evidence.
A final accepted record with a failed32 predicate must have a successful77
rescue. The original75 audit cannot validate enabled77 records unchanged.

## Audio and cost limits

The recheck reads the existing filtered analysis history. It does not filter
audible output, alter controls, choose another renderer or add an output queue.
SuccessfulRead counts include no padding or support clamping. The fixed work
bound does not bound callback wall time, establish physical pitch truth or
qualify production use.
