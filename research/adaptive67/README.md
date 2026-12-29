# Aggregate evidence projection cache

This default-off consumer experiment avoids rebuilding unchanged VoxShift
evidence policy between detector events. It does not change either shared
detector, their history/cadence, the full-curve selector, confirmation criteria,
rendering eligibility, waveform comparison, audio queue or sound controls.

`VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE=0` retains the literal projection;
`1` caches its static aggregate fields. Other values are compile errors. The
implementation is in `AdaptiveVoiceTracker.h`, with no new public API or shared
dependency. All original result fields remain observable.

The cache refreshes on a crossing update, a YIN publication, its first use, or
the first frame when an active strong candidate expires. The pinned crossing
API marks accepted/rejected crossing updates and shared evidence expiry with
`updated`. An individual candidate expires at the original `double(age) >
periodSamples` boundary; validated periods are positive and below 3,000 samples,
so its next integer deadline is `floor(periodSamples) + 1`. A relative age avoids
adding that deadline to a near-exhausted absolute source clock.

Provisional and confirmed evidence ages/support ages are recomputed every
sample with the original conversion/addition expressions. The selected result
and original public `updated` predicate remain live. In particular, an expiry
can change ambiguity metadata without inventing an `updated` event when the
original selected availability/source/frequency did not change.

Prepare/reset and invalid-input recovery invalidate the cache. Settings and
the processing floating-point context must remain stable between those
boundaries. Skipped expression exception flags or `errno` side effects are not
replayed; exact qualification concerns explicit values under the declared
rounding, denormal and contraction policies.

## Prospective validation

`checks.py prepare --output <fresh-plan-root>` freezes source, probes, compiler,
the full existing 32-flag rolling composition and runtime headers. Execution
requires the exact reviewed plan hash and a fresh result directory. Use the
declared tools interpreter with `-I -B` and an outer tool timeout at least as
long as the plan's 600-second bound.

The thin recipe uses DSP Lab's `compare_programs`, `run_case`, workspace,
provenance and signal APIs. It reuses existing VoxShift probes rather than
creating another host or transport:

- Complete explicit tracker-result and normalized-curve streams, including
  original tone changes, silence/expiry, reset, invalid samples and cents
  boundaries. Two additional injected policy seams cover exact candidate
  expiry ages, evidence ages, conflict precedence and reset. They are not
  acquired-F0 or listening evidence.
- Complete common-engine PCM and explicit fieldwise observation, stem and
  phase hashes for fourteen existing scenario/rate/partition combinations,
  including automation, reset/reprepare, invalid input and dry/Bypass nulls.
- Frozen literal-to-default-OFF and OFF-to-ON contrasts under production and
  disabled contraction, with both available tracker denormal modes. No struct
  padding, fitted gain, timing alignment or tolerance comparison is used.

The reviewed [first result](../../evidence/adaptive67/run01/summary.json) passes
all twelve comparison pairs and 202 checks with no failures. Twenty-four
compiled executions preserve the complete 186,742,128-byte tracker streams and
the complete fourteen-case engine streams/metadata. Both contraction policies
and both tracker denormal modes pass. The injected ON controls observe 198
cache-eligible frames and four expiry refreshes per execution; those counts
are policy-seam witnesses, not measured natural-vocal cache-hit rates. The
top-level owned workspace is independently absent and DSP Lab removed each
comparison's disposable streams, executables and compiler scratch.

Natural vocal preservation, native-wrapper/format qualification and serial CPU
measurements are separate evidence. A smaller policy loop does not establish
zero callback misses or fix the known confirmation-gap pulsing. The selector
remains default off.
