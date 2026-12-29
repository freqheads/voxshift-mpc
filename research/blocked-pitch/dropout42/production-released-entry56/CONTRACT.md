# Fully released generation entry

This proposal changes two sites in the current production engine header. At
capture entry, record `fullyReleasedEntry = !cycleValid_ && voicedWeight_ == 0.`.
After a successful capture, set the previous generation to the new generation
only for that condition. A strictly positive residual weight, including1e-12,
retains the existing crossfade. No test flag, alternate algorithm or public API
is added. Failed captures retain their existing behavior.

The defect is a stale source in the first re-entry crossfade. After the old
model has completely faded out, its valid stored tables can remain allocated.
The next capture previously blended from those tables into the new model. A
new audible model should start from its own tables at that boundary. Partial
release still contains audible old material, so its previous generation stays.

The exact predicate is the qualified released53 rule, without its research
macro. The live baseline frozen here already contains the31 heap setup repair
and70 Hz–15 kHz analysis-only coefficients. Both remain literal, together with
capture history, pitch confirmation, gain/attack, source/target phase, allocation,
tables, controls and reported delay. Physical phase55, capture50/source51 and
the rejected early pitch-admission routes are not combined.

The proposed regression compiles the actual baseline and fixed engines under
the current rolling/backend6/heap composition and both FP policies. It uses
the existing friend hook only in the probe, not in production. Explicitly
arranged full/partial/tiny-partial and valid-cycle zero/full-weight boundaries invoke actual capture construction
and the actual table reader/blend. Real sample ticks also test220 Hz input,
true silence and330 Hz reacquisition; neutral, Mix0 and Bypass must remain
sample-exact raw routes. A nonadaptive ungated legacy-settings stream must stay
byte-exact. Partial-tick loss is explicitly injected and makes no acquisition
claim. All current-model source/target bytes must remain exact; no gain fitting,
normalization or masking is allowed. The old baseline must expose the full
release defect while retaining partial/legacy/raw behavior.

Source and execution plans need root review before compilation or processing.
The24-case probe uses the established one-low-note-period window setting required
by the blocked backend's preparation, without changing the live engine default.
The source author has not executed the probe. Keep failed/incomplete cases and
clean DSP Lab-owned scratch. Test bounds are30 seconds per build,60 per program,
360 seconds overall, serial execution and core dumps disabled.

Historical released53 full04/06 results used80 Hz–10 kHz analysis and recorded
59 fully released plus171 partial entries. They support this mechanism, but
do not qualify the new70/15 combination. Root must compare the two complete
current vocal inputs with original controls/tails and unchanged exact tracker,
capture and safety guards before installation. Unit success would not establish
all audible pulses fixed, transformed-audio onset, CPU deadlines under project
load, ARM/native-wrapper safety, listening acceptance or readiness of the other
phase/tracker experiments.
