# Current-curve release85: isolated, uncompiled revision

This revives paused hysteresis03 for diagnosis of choppy/pulsing wet correction.
Only local research files changed. No build, tracker execution, audio render,
device action, production default, dependency or generic infrastructure changed.

[The exact patch](current-curve-release85.patch) applies to the current
near-global source. Its two local headers add the optional release policy and
one setup assignment `adaptive.minimumYinReleaseConfidence=.85`. Entry remains
.90/two stable estimates; render gate110, gain350us, phase false/false and
capture/envelope/table policies remain fixed. An unset release inherits the
final configured entry at prepare; explicit equal-entry retains the ordinary
branch. For an inert-default engine control, use only the candidate tracker
header with the unchanged original engine, omitting the opt-in assignment.

Continuation publishes a frequency from the latest current CMNDF curve, not
the old confirmed frequency. It requires a previously confirmed chain, current
raw voiced/RMS evidence, same raw/release publication clock, publication age
strictly below the existing YIN cadence, and the unchanged 35-cent neighbor
rule. Gradual neighboring motion is allowed and must be scored as such.
Entry and accepted-release crossing diagnostics are separately assessed.

[The prospective plan](PROSPECTIVE_PLAN.json) binds original/candidate hashes,
the finite nine-level noise grid, controls and the future known-synthetic
110-versus220 Hz output observer. The primary confidence witness is selected
by current tracker evidence only; every fixture remains retained, including
inconclusive cases and failures. No natural-audio estimator receives source F0.

[The tracker-only C++ source](confidence_release44.cpp) is prepared, not compiled
or executed. It uses the actual `RealtimeEngine::section`/`Section::tick`
analysis filter, including its float-pi coefficients, and Float input transport.
It declares 68 cases: 17 recipes × two rates × two source phases. Each compares
unset release with release85 on identical analysis input; it counts bitwise
raw-result, CMNDF and entry-resolver differences and current-candidate/clock
violations. Isolated test access exercises stale/future/mismatched publication,
silence/unvoiced, invalid configuration, optional inheritance and reset guards.
The first strong publication after a low-confidence continuation can still use
the release path while ordinary stable count is one. Its high-confidence
frames are counted separately from below-entry continuation, not rejected.

For a later authorized build, retain the existing exact shared58, all32
production runtime defines, compiler/contraction/denormal recipe and include
the local candidate header directory ahead of unchanged production headers.
`VOXSHIFT_HYSTERESIS44_CANDIDATE=1` enables release85 and predicate controls;
`=0` permits compiling the same source against original headers, with both
tracker arms ordinary. This probe is not a full callback, audio-quality,
silence-acceptance, CPU or device qualification. Full-engine/noop exactness,
150 ms harmonic windows, level-change tails and original quality gates remain
prospective, as the plan states. No compile/run command was issued here.
