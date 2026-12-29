# Verify harmonic proposals against the same analysis samples

This is an **uncompiled, unexecuted source proposal** derived from Adaptive74
header bf858ebe41c9b59811d411143ce24f2e39d6d53a280661644dcb2e0adb2318f0.
Maintained plugin source, controls, formats, production dependency pins and
defaults remain unchanged. A frozen source/runtime/compiler/input plan and
independent review must precede execution. No sound, CPU or latency gain is
established by this source record.

## Why use different evidence?

The [completed74 screen](../../evidence/adaptive74/REPORT.md) improves targeted
weak fundamentals but fails overall. A positive quadratic minimum can favor a
longer pure-tone multiple through interpolation or period-estimation error.
A pure sinusoid has no hidden lower fundamental merely because it repeats at
a longer period.

This proposal treats original71 and extension74 reranks as proposals. Before
either runs, snapshot the original earliest eligible selection and lag. Verify
the one final proposal against chronological filtered-analysis samples.
Refusal or veto restores the complete earliest selection exactly. The new
candidate may reject known-wrong old71 winners; their historical results remain
unchanged rather than requiring preservation of their wrong outputs.

## One prospective policy

VOXSHIFT_RESEARCH_VERIFIED_FAMILY_GUARD defaults to zero, accepts only zero or
one, and requires both harmonic-distinctiveness71 and refined-extension74 ON.
OFF preserves74. ON changes no eligibility/confidence threshold, fit bounds,
search range, detector history, analysis filters, output queue or renderer.

For the final71/74 lag differing from the earliest lag:

1. Derive m=round(longPeriod/earliestPeriod). Require finite voiced periods,
   a genuinely longer proposal and m from two through eight.
2. Derive shortPeriod=longPeriod/m. Do not supply authored truth or use the
   independently fitted earlier period as the verifier's short period.
3. Read the same32 reference ages and both delayed counterparts. DSP Lab
   computes two residuals with the same denominator:

       Es = sum((reference-shortDelayed)^2)/(2*referenceEnergy)
       El = sum((reference-longDelayed)^2)/(2*referenceEnergy)
       referenceEnergy = sum(reference^2)

4. Require usable finite scores and referenceEnergy >32*1e-10. This is an
   additional sparse-support RMS gate, reusing the numeric1e-5 silence level
   on these32 references. It is not the same energy measurement as full-window
   YIN and can refuse a different set of samples.
5. Keep the proposal only when Es>1e-6 AND Es>4*El. Otherwise restore the
   earliest RollingYinResult and lag exactly. Do not try another family.

The floor, factor, pair count, interpolation, ages and support policy are fixed
before capture. **The1e-6 floor is engineering policy, not a mathematical
interpolation-error certificate.** Deriving both periods from one proposal
reduces independent fit bias but does not establish physical F0. Noise,
interpolation error and changing/mixed-period history can still cause errors.
No post-capture floor/factor tuning is allowed in the fixed study.

This guard only accepts or rejects an existing proposal. It cannot advance
when71/74 first proposes that period. In particular, it is not expected to
remove74's extra32 unavailable frames at48kHz merely by retaining its later
correct proposal. Those strict availability gates remain gates, with any
failure visible.

## History, support and arithmetic

The shared DelayLine<double>(0) stores exactly accepted filteredMonoAnalysis.
Write it after incrementing the source clock and before either detector
advances: **age1=current sample**. Age0 is never read. Capacity is the existing
fullRange.requiredHistorySamples()+2. Reset clears its samples and source
clock; reset/unwritten zeros do not qualify as observed data.

Use WindowedSincReader<double,16,256>, cutoff1.0 and linear phase interpolation.
Call prepareHeapStaged outside processing. Its bank occupies32,896bytes and
uses leftSupport7/rightSupport8 around each coordinate.

For the existing YIN window W, prepare32 DISTINCT integer ages:

    first = leftSupport+1 = 8
    last = W-rightSupport-1 = W-9
    age[i] = first + floor(i*(last-first)/31), i=0..31

Reject insufficient geometry; guard unsigned subtraction and multiplication.
Every requested coordinate must have all actual tap ages inside
[1,min(samplesSeen,capacity-2)]. Refuse unsupported/unwritten requests without
clamping, padding or silently extending readiness. The shared scorer separately
preflights periods and coordinate bounds; numerical/refused results remain
unavailable scores, never zero errors.

This grid fits inside ordinary YIN support at its existing readiness boundary.
It introduces no independent warmup and no audible output queue. Unexpected
support refusal after ordinary readiness is a failed control/implementation
check. Unchanged cold acquisition/confirmation time is distinct from having
no added output queue.

Each proposal has at most96 reader requests/1,536 sinc tap MACs. That is a
work-count bound, not callback timing. Complete-callback CPU, setup/reset role
safety, memory and concurrent-project MPC deadlines remain separate checks.

## Shared boundary and qualification

DSP Lab owns the history, sinc reader and new generic
experimental::comparePeriodResiduals<32> operation in
dsp_lab/runtime_period_residual.hpp. The research include tree explicitly
composes the64 byte-exact runtime58 headers, the historical parabolic-fit
header from tools316, and this new std-only residual helper from its own
immutable published commit. Fresh installations, per-header origins
and the composition manifest are bound before execution; no whole-tree
published commit is claimed. This source does not silently
upgrade production pins or copy that helper into VoxShift. VoxShift owns the
age grid, voice floors/factor, proposal restoration and acceptance objectives.
See [the API contract](API.md).

A fresh installation found that earlier plans labelled their entire65-header
effective inventory as runtime58. The64 actual58 files match exactly; the extra
parabolic helper is byte-identical to published316. Original sources, compiled
hashes, raw records and measured results remain unchanged. The new plan records
that origin correction explicitly rather than repeating the old whole-tree label.

The underlying YIN method is de Cheveigne and Kawahara(2002),
DOI [10.1121/1.1458024](https://doi.org/10.1121/1.1458024). This guard is local
engineering, not a claimed algorithm from that paper.

The initial17-signal panel remains unexecuted source-design history. The first
planned screen uses all154 earlier signals including80 fractional-period nulls under both
FP policies for complete tracker qualification. Keep absolute known-F0 outcomes
and per-frame newly-wrong/lost-correct/invalid/inactive-availability masks.
Preserve genuine changes, fundamental removal, AM, noise, silence, cold prefix,
body and tails. Keep all old failures and any new regressions.

Raw providers, curves, filters/reference, clocks, cadence and readiness remain
exact. Old6/new13 counters retain proposal-stage values; guard records must
match actual final selections/restorations. Better aggregate continuity cannot
cancel a slower genuine change. No tracker-only result establishes complete
engine PCM, listening/pulsing repair, formats, ARM/MPC loading, audio latency,
callback-budget capacity or production promotion.
