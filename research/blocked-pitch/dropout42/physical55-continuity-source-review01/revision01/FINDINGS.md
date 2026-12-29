# Source and retained-evidence review

The latest listening feedback remains **both versions still pulse in both
cases**. Target-level normalization is not an accepted repair. This source-only
review identifies a separate target-representation hypothesis; it does not
promote physical55, change a selector, reinterpret failed measurements, or
establish that phase mismatch caused those audible pulses.

## What the existing sources actually change

Current live2cd captures a table at `generation.sourceHz=hz_`, stores its
birth offset, then reads both old and new source tables on the shared
`inputPhase_` and both target tables on shared `outputPhase_`. Those global
clocks advance at live `hz_` and `min(.45,P*hz_/Fs)`. The target blend is
`oldTarget+(newTarget-oldTarget)*weight`, with at most32 samples. Thus captured
representation and the clock used later to read it can differ as estimates
move. A physical partial that changes table order across representations is
not automatically a common-frequency partial under the shared live carrier.
Current2cd already contains the exact fully released-entry correction from56;
that part of55 is not a new treatment to credit or reapply here.

Physical55 is a larger, isolated ancestry, not a drop-in change to current2cd:

- Capture50 constructs the generation on confirmed effective evidence when
  available, rather than the smoothed live basis.
- Source51 seeds each accepted generation from the already-advanced input
  clock, then advances that generation at its captured `sourceHz/Fs`.
- Physical54 similarly gives each target its own clock, advanced at
  `min(.45,P*generation.sourceHz/Fs)`. A newborn first advances next tick.
- Before reusing an inactive slot,54/55 snapshots the old audible target
  mixture at the would-be render weight. It matches physical partials and
  applies a qualified phase-coordinate correction to the new target.
-55 keeps a partially audible old reference even after `cycleValid` becomes
  false, excludes a completely released reference, and adds a bounded
  same-order correspondence route. Its Nyquist exclusion follows the actual
  captured/clamped target clock. None of these is a gain or attack repair.

The strict route retains coprime factors up to4,2-cent agreement, source-lattice
and stereo checks. The added route requires `halfSmallestBase-M*largestStep>0`
using the maximum significant order over the full accepted target array,
including orders beyond its64-line phase cache. This proves unique harmonic
order assignment, not true F0, note identity, equal physical frequencies, or
coherence of every output partial. The solver chooses one qualified common
partial; one phase coordinate cannot generally align arbitrary changes in all
partial phases. Missing C1/common lattice, stereo conflict and ambiguity remain
explicit nonqualifying outcomes. Unqualified births retain the fallback seed.

## What controlled55 proves

The retained controlled result and its independent audit pass the unchanged
scripted220→110→220 representation guards: exact54-on→55-off complete output
and common280 bridge, TRACE equality, protected231/source-cache equality,
twelve original phase rows and202 qualified critical births in every role.
Maximum retained phase error is1.7443e-13cycles; increment error8.9285e-16cycles;
reader error3.0083e-6. Original steady-magnitude checks also pass.

That fixture has **no partial-release entry**. Its one full release is the
initial birth. The two added ordinary-drift alignments occur after the scripted
critical window. Whole-run wet peak is unchanged. These are a narrow clock/
representation proof, not a natural-vocal pulsing or acquisition-time proof.
The separate Nyquist audit passes128 role-specific builder controls, including
captured/live-rate mismatch and significant order100. It does not supply
natural continuity, host mapping, automation or performance evidence.

## What natural55 leaves unresolved

The completed production-contraction run preserves112 tracker/admission/
voicing fields,42 capture/source fields and accepted-birth masks across roles.
Its natural-only derivatives remove exactly the inherited refined-YIN selector
assignment. They must stay removed. The original controlled sources remain
frozen; they are not the natural baseline to overlay on current70–15kHz code.

Coverage is uneven:

| Clip | Births | Qualified | Full release | Partial release | Qualified partial |
| --- | ---: | ---: | ---: | ---: | ---: |
|04|6964|6788|30|120|17|
|06|13499|13289|29|51|8|

Only25/171 partial releases qualify. All59 complete releases appropriately have
no old audible reference. The unresolved short-gap cases remain unanchored:
04/464889 retains ambiguity with prior voiced weight0.518082;06/838119 retains
missing common partial with prior weight0.518001. Candidate and physical54
peaks are identical at both events. The old metadata early return also loses
attempted order/margin details in245 ambiguous records; its separate metadata
patch is not an audio repair or permission to count a rejected birth as good.

Natural execution run01 remains a dependency failure; run02 remains a tracker/
control/gate/coverage failure. Run03 is the corrected descriptive run. Its
execution guards passing do not overwrite either prior failure or qualify its
sound. It uses80Hz–10kHz analysis and production contraction only, rather than
the current70Hz–15kHz source or both natural arithmetic policies.

## Peak observations are not artifact scores

The retained audits already make this distinction correctly. Candidate whole-
body wet peaks fall roughly1.4–3.3%, but original128-sample windows are mixed:
188/300 channel-windows decrease and112 increase on04;88/160 decrease,66
increase and6 are equal on06. The largest relative increases are54.93% and
60.14%; absolute examples are0.237281→0.367610 and0.105426→0.168829.

At04/17922, the large reduction against SDK mostly already exists in54;55's
increment is only about1.25–1.32%. Phase changes naturally redistribute waveform
peaks inside a short window. Such a peak can rise without a louder perceived
envelope, or fall while a cancellation dip remains. Those observations neither
prove nor refute an audible artifact. They prohibit an all-onset-improved
claim; they are not a substitute for phase/coherence evidence and listening.

The failed or unidentifiable target-power objectives also remain failed or
unidentifiable. No peak statistic, reduced normalization error, zero queue or
unchanged eligibility clock resolves the user's persistent pulsing report.

## Next diagnostic

`DIAGNOSTIC_PLAN.md` proposes exactly one bounded, read-only observation on
current2cd/70–15kHz. It would test whether old/new target crossfades show
destructive coherent interference, independently of the periodic/innovation
gain ablations being prepared elsewhere. It does not apply55 or widen its
correspondence rules. No source change, compilation, audio read or render was
performed for this review.
